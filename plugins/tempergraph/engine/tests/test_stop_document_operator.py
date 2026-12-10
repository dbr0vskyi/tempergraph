"""What an operator reads from the stop document alone (STD-B26 to STD-B33, STD-B7, STD-B14, STD-B22).

Each criterion has a test on a thread a real run of the engine wrote (stand-in executors), beside tests that feed
`assemble` the shapes a run does not easily produce.
"""

from __future__ import annotations

import dataclasses
import json
from pathlib import Path
from typing import Any

from tempergraph.catalog import Catalog
from tempergraph.constants import ENGINE_VERSION, ExitCode
from tempergraph.contracts import CallableRef, CheckFinding, CheckResult
from tempergraph.durability import engine_file
from tempergraph.durability.checkpoint import Snapshot
from tempergraph.executors.standins import standin
from tempergraph.observe import stop_document
from tempergraph.observe.stop_document import build
from tempergraph.run.events import records
from tempergraph.store.layout import run_dir, state_root_path

from .conftest import hash_tree
from .fixtures.workflows import two_step
from .test_cli import cli, happy
from .test_detail_pause_block import interrupt, payload
from .test_run import DRAFT, REVIEW, go, judge, verdict_block
from .test_stop_at_pause import paused_on_retries, stop
from .test_stop_document import NOW, check_same_facts, exited, gate, judged, made, rec, started, status_row

BOUND = 4000


def doc_of(repo: Path, task: str = "T-1", spec: Any = None) -> dict[str, Any]:
    return stop_document.fit(build(state_root_path(repo), spec or two_step(), f"demo/{task}", now=NOW))


def outcome_runs_a_command(ctx: Any) -> CheckResult:
    """An outcome check that runs one command, so a gate with no step leaves a check output in the run folder."""
    run = ctx.run("git status")
    return CheckResult(result="PASS", evidence=f"git status exited {run.exit_code}",
                       findings=[CheckFinding(status="pass", criterion="rn-complete")])


# -- STD-AC18: budgets, cost by unit, engine, segment, sequence number, last records (criterion 1) -----------------


def test_std_ac18_a_real_finished_run_gives_cost_by_unit_sessions_engine_segment_and_last_records(
        repo: Path) -> None:  # STD-AC18
    assert go(repo, standin("claude", steps=[DRAFT, REVIEW], judges=[judge(), judge()])).exit_code == 0
    recs = records(run_dir(state_root_path(repo), "demo", "T-1") / "run.jsonl")
    doc = doc_of(repo)
    agent_runs = [r for r in recs if r["kind"] == "agent_run"]
    assert doc["cost"]["sessions"] == len(agent_runs) == 4
    assert [u["unit"] for u in doc["units"]] == ["draft", "review"] and all(u["sessions"] == 2 for u in doc["units"])
    costs = [u["cost"] for u in doc["units"]]
    assert costs == sorted(costs, reverse=True) and all(isinstance(c, float) for c in costs)
    assert doc["run"]["engine"] == ENGINE_VERSION and doc["run"]["segment"] == 0
    assert doc["run"]["last_seq"] == recs[-1]["seq"]
    assert len(doc["events"]) == 6 and doc["events"][-1].startswith(f"{recs[-1]['seq']} ")
    assert doc["left_out"] == {"events": len(recs) - 6}
    first = recs[-6]["seq"]
    assert doc["run"]["read_on"] == f"tempergraph events demo/T-1 --since {first - 1}"
    code, out, err = cli(repo, None, *doc["run"]["read_on"].split()[1:])
    assert code == 0, err
    assert str(out).splitlines()[0].startswith(f"{first} ")  # the command prints from the first record shown
    text = stop_document.to_text(doc)
    assert f"engine: {ENGINE_VERSION}, segment 0, last record {recs[-1]['seq']}" in text
    assert "sessions 4" in text and f"read on: {doc['run']['read_on']}" in text


def test_std_ac18_a_real_spent_retry_budget_gives_its_counter_with_limit_and_cause(repo: Path) -> None:  # STD-AC18
    paused_on_retries(repo, "T-1")
    doc = doc_of(repo)
    assert {"name": "draft.retries", "used": 2, "limit": 2, "cause": "blockers"} in doc["budgets"]
    assert "draft.retries: 2 of 2, cause blockers" in stop_document.to_text(doc)


def test_std_ac18_the_largest_unit_first_a_cost_cap_and_what_is_not_recorded() -> None:  # STD-AC18
    def session(unit: str, n: int, usage: Any) -> list[dict[str, Any]]:
        key = f"{unit}.{n}.step"
        return [rec("attempt_start", 10 * n, unit=unit, attempt=n, session_key=key, session_kind="step"),
                rec("agent_run", 10 * n + 1, unit=unit, session_key=key, usage=usage)]

    recs = [started(), *session("a", 1, {"reported_cost_usd": 0.1}), *session("b", 2, {"reported_cost_usd": 0.5}),
            *session("c", 3, None), rec("budget", 40, unit="a", counter="retries", used=1, limit=2),
            exited(5, "retry_budget")]
    spec = two_step(run_cost_cap_usd=2.0)
    doc = made(status_row(state="stopped"), recs=recs, spec=spec)
    assert doc["units"] == [{"unit": "b", "cost": 0.5, "sessions": 1}, {"unit": "a", "cost": 0.1, "sessions": 1},
                            {"unit": "c", "cost": None, "sessions": 1}]
    assert {"name": "a.retries", "used": 1, "limit": 2, "cause": None} in doc["budgets"]
    assert {"name": "run_cost_cap", "used": 0.6, "limit": 2.0, "cause": None} in doc["budgets"]
    text = stop_document.to_text(stop_document.fit(doc))
    assert "c: not recorded in 1 sessions" in text and "a.retries: 1 of 2, cause not recorded" in text
    bare = made(status_row(state="stopped"), recs=[])
    assert bare["run"] == {"engine": None, "segment": None, "last_seq": None, "read_on": None}
    assert bare["cost"]["sessions"] is None and bare["events"] == [] and bare["units"] == []
    assert "engine: not recorded, segment not recorded, last record not recorded" in stop_document.to_text(bare)


def test_std_ac18_only_the_four_costliest_units_are_shown_and_the_rest_counted() -> None:  # STD-AC18
    recs = [started()]
    for n, unit in enumerate("abcdef", 1):
        key = f"{unit}.1.step"
        recs += [rec("attempt_start", 10 * n, unit=unit, attempt=1, session_key=key, session_kind="step"),
                 rec("agent_run", 10 * n + 1, unit=unit, session_key=key, usage={"reported_cost_usd": n / 10})]
    doc = made(status_row(state="stopped"), recs=[*recs, exited(4, "person")])
    assert [u["unit"] for u in doc["units"]] == ["f", "e", "d", "c"] and doc["left_out"]["units"] == 2
    assert doc["cost"]["sessions"] == 6


# -- STD-AC19: the gate, the repeat cause, earlier attempts and the last answered pause (criterion 2) --------------


def test_std_ac19_a_real_pause_on_spent_retries_gives_the_gate_the_cause_and_the_earlier_attempts(
        repo: Path) -> None:  # STD-AC19
    paused_on_retries(repo, "T-1")
    att = doc_of(repo)["attempt"]
    assert att["number"] == 3 and att["gate"]["verdict"] == "RETRY" and att["repeat_cause"] == "blocker:c-file"
    assert [e["number"] for e in att["earlier"]] == [2, 1]  # newest first
    assert att["earlier"][0] == {"number": 2, "check": "PASS", "failed": [], "met": 0, "total": 1, "gate": "RETRY",
                                 "route": "draft", "repeat_cause": "blocker:c-file"}
    text = stop_document.to_text(doc_of(repo))
    assert "#2: check PASS; judged 0 of 1 met; gate RETRY -> draft, repeat cause blocker:c-file" in text
    assert "last answered pause" not in text  # a paused thread


def test_std_ac19_a_real_thread_stopped_at_a_pause_gives_that_answered_pause(repo: Path) -> None:  # STD-AC19
    ex = paused_on_retries(repo, "T-1")
    assert stop(repo, "T-1", ex).exit_code is ExitCode.STOPPED
    doc = doc_of(repo)
    assert doc["last_pause"] == {"unit": "draft", "kind": "budget", "reason": "retry_budget"}
    assert "last answered pause: draft, budget, reason retry_budget" in stop_document.to_text(doc)


def test_std_ac19_a_real_thread_with_no_answered_pause_says_none(repo: Path) -> None:  # STD-AC19
    assert go(repo, happy()).exit_code == 0
    doc = doc_of(repo)
    assert doc["last_pause"] is None and "last answered pause: none" in stop_document.to_text(doc)


def test_std_ac19_two_earlier_attempts_are_shown_and_the_rest_counted_with_failed_ids() -> None:  # STD-AC19
    recs = [started(), rec("unit_entered", 2, unit="review", visit=1, entered_from="start")]
    for n in range(1, 6):
        recs += [rec("attempt_start", 10 * n, unit="review", attempt=n, session_key=f"review.{n}.step",
                     session_kind="step"),
                 rec("check", 10 * n + 1, unit="review", attempt=n, result="FAIL", environmental=False,
                     failed=[f"c{n}"], evidence="x"),
                 rec("gate", 10 * n + 2, unit="review", verdict="RETRY", route_target="review.step")]
    doc = made(status_row(state="stopped"), recs=[*recs, exited(5, "retry_budget")])
    att = doc["attempt"]
    assert att["number"] == 5 and [e["number"] for e in att["earlier"]] == [4, 3]
    assert att["earlier"][0]["failed"] == ["c4"] and att["earlier"][0]["met"] is None
    assert doc["left_out"]["earlier"] == 2 and att["repeat_cause"] == "check:FAIL"
    assert "#4: check FAIL failed c4; nothing was judged; gate RETRY -> review" in stop_document.to_text(doc)


def test_std_ac19_an_answered_pause_inside_a_child_names_the_child_and_a_paused_thread_has_none() -> None:  # STD-AC19
    recs = [started(), rec("pause", 2, unit="survey", child="setup", pause_kind="escalation", reason="judge_unresolved"),
            rec("human", 3, unit="survey", child="setup", decision="stop"), exited(4, "person")]
    assert made(status_row(state="stopped"), recs=recs)["last_pause"] == {
        "unit": "setup/survey", "kind": "escalation", "reason": "judge_unresolved"}
    unanswered = [started(), rec("pause", 2, unit="review", pause_kind="approval", reason="approval")]
    assert made(status_row(state="stopped"), recs=unanswered)["last_pause"] is None
    assert made(status_row(gate()), interrupt(payload()), recs)["last_pause"] is None


# -- STD-AC20: no noise and no dead end (criterion 3) -----------------------------------------------------------------


def test_std_ac20_a_criterion_marked_na_is_not_unmet_and_is_counted_apart() -> None:  # STD-AC20
    rows = [{"n": 1, "id": "c1", "status": "MET"}, {"n": 2, "id": "c2", "status": "N/A"},
            {"n": 3, "id": "c3", "status": "UNMET"}, {"n": 4, "id": "c4", "status": "N/A"}]
    recs = [started(), rec("attempt_start", 2, unit="review", attempt=1, session_key="review.1.step",
                           session_kind="step"), judged(statuses=rows), exited(5, "retry_budget")]
    doc = made(status_row(state="stopped"), recs=recs)
    assert doc["attempt"]["judge"] == {"met": 1, "total": 4, "unmet": [{"id": "c3", "status": "UNMET"}],
                                       "not_applicable": 2}
    assert "judged: 1 of 4 met, 2 not applicable" in stop_document.to_text(doc)
    check_same_facts(doc)


def test_std_ac20_a_real_gate_with_no_step_whose_check_ran_a_command_gives_the_command_of_its_output(
        repo: Path) -> None:  # STD-AC20
    from .test_run import MET, with_outcome_spec

    spec = with_outcome_spec("person")
    outcome = spec.outcome
    assert outcome is not None
    spec = dataclasses.replace(spec, outcome=dataclasses.replace(
        outcome, check=CallableRef(module=__name__, qualname="outcome_runs_a_command")))
    ex = standin("claude", steps=[DRAFT, REVIEW], judges=[judge(verdict_block("MET", "MET")), judge(MET)])
    assert go(repo, ex, spec, task="O-1").exit_code is ExitCode.PAUSED
    doc = doc_of(repo, "O-1", spec)
    att = doc["attempt"]
    assert att["number"] is None and att["check"]["result"] == "PASS", doc
    command = att["check"]["output"]
    assert command and command.startswith(f"tempergraph logs demo/O-1 --kind check --session {doc['unit']}")
    code, out, err = cli(repo, None, *command.split()[1:], catalog=Catalog(specs={"demo": spec}))
    assert code == 0, err
    folder = run_dir(state_root_path(repo), "demo", "O-1") / "checks" / doc["unit"]
    printed = [p.read_text() for p in sorted(folder.rglob("*")) if p.is_file()]
    assert printed and str(out).strip() == "\n".join(printed).strip()


def test_std_ac20_a_gate_with_no_step_and_two_check_folders_names_the_units_whole_folder(tmp_path: Path) -> None:  # STD-AC20
    for name in ("1", "1-alone"):
        folder = run_dir(tmp_path, "demo", "T-1") / "checks" / "review" / name
        folder.mkdir(parents=True)
        (folder / "1.out").write_text(name)
    recs = [started(), rec("unit_entered", 2, unit="review", visit=1),
            rec("check", 3, unit="review", result="FAIL", failed=["c1"]), exited(3, "escalation")]
    doc = made(status_row(gate()), recs=recs, root=tmp_path)
    assert doc["attempt"]["check"]["output"] == "tempergraph logs demo/T-1 --kind check --session review"


def child_records(parent_check: bool) -> list[dict[str, Any]]:
    child = {"child": "setup"}
    out = [started(),
           rec("attempt_start", 2, unit="survey", attempt=1, session_key="setup/survey.1.step", session_kind="step",
               **child),
           rec("check", 3, unit="survey", attempt=1, result="FAIL", environmental=False, failed=["s1"],
               evidence="x", **child)]
    if parent_check:  # a unit of the parent with the child unit's name: the output folder is shared
        out += [rec("attempt_start", 4, unit="survey", attempt=1, session_key="survey.1.step", session_kind="step"),
                rec("check", 5, unit="survey", attempt=1, result="PASS", environmental=False, failed=[])]
    return [*out, exited(3, "paused")]


def test_std_ac20_a_pause_inside_a_child_names_the_childs_output_or_says_none_is_available(
        tmp_path: Path) -> None:  # STD-AC20
    folder = run_dir(tmp_path, "demo", "T-1") / "checks" / "survey" / "1"
    folder.mkdir(parents=True)
    (folder / "1.out").write_text("child output")
    row = status_row(gate("setup/survey"))
    snap = interrupt(payload(unit="setup/survey"), "setup/survey")
    own = made(row, snap, child_records(False), root=tmp_path)
    assert own["attempt"]["check"]["failed"] == ["s1"]
    assert own["attempt"]["check"]["output"] == "tempergraph logs demo/T-1 --kind check --session survey.1"
    shared = made(row, snap, child_records(True), root=tmp_path)
    assert shared["attempt"]["check"]["result"] == "FAIL" and shared["attempt"]["check"]["output"] is None
    assert "output:" not in stop_document.to_text(shared)


def test_std_ac20_an_items_check_names_no_output_of_the_joined_check(tmp_path: Path) -> None:  # STD-AC20
    folder = run_dir(tmp_path, "demo", "T-1") / "checks" / "review" / "1"  # the joined check of the map
    folder.mkdir(parents=True)
    (folder / "1.out").write_text("joined")
    recs = [started(), rec("attempt_start", 2, unit="review", item="i1", attempt=1, session_key="review.i1.1.step",
                           session_kind="step"),
            rec("check", 3, unit="review", item="i1", attempt=1, result="FAIL", environmental=False, failed=["c1"])]
    doc = made(status_row(gate("review.i1", item="i1")), interrupt(payload(item="i1"), "review.i1"),
               [*recs, exited(3, "paused")], root=tmp_path)
    assert doc["attempt"]["check"]["result"] == "FAIL" and doc["attempt"]["check"]["output"] is None


# -- STD-AC21: the unit the stop recorded and an unreadable checkpoint (criterion 4) -------------------------------


def test_std_ac21_a_stopped_thread_names_the_unit_its_stop_recorded_though_a_later_record_names_another() -> None:  # STD-AC21
    recs = [started(), rec("attempt_start", 2, unit="a", attempt=1, session_key="a.1.step", session_kind="step"),
            rec("attempt_start", 3, unit="b", attempt=1, session_key="b.1.step", session_kind="step"),
            exited(5, "retry_budget")]
    snap = Snapshot(exists=True, values={"run": {"stopped": {"reason": "budget", "unit": "a"}}})
    doc = made(status_row(state="stopped"), snap, recs)
    assert doc["unit"] == "a" and doc["attempt"]["number"] == 1
    assert made(status_row(state="stopped"), None, recs)["unit"] == "b"  # no stop recorded: the newest record's


def test_std_ac21_a_real_stopped_thread_names_the_unit_of_its_checkpoint(repo: Path) -> None:  # STD-AC21
    ex = paused_on_retries(repo, "T-1")
    assert stop(repo, "T-1", ex).exit_code is ExitCode.STOPPED
    from tempergraph.observe.detail import _snapshot

    stopped = ((_snapshot(state_root_path(repo), two_step(), "demo/T-1").values or {}).get("run") or {})["stopped"]
    assert doc_of(repo)["unit"] == stopped["unit"] == "draft"


def test_std_ac21_why_on_a_real_thread_whose_checkpoint_is_unreadable_reports_it_with_exit_1(repo: Path) -> None:  # STD-AC21
    assert cli(repo, happy(), "run", "demo", "notes", "--task-id", "T-4")[0] == 0
    checkpoint = engine_file.checkpoint_of(state_root_path(repo), "demo", "T-4")
    checkpoint.write_bytes(b"not a database " * 100)
    code, status, _ = cli(repo, None, "status", "demo/T-4")
    assert status["threads"][0]["state"] == "unreadable"
    before = hash_tree(repo)
    code, text, err = cli(repo, None, "why", "demo/T-4")
    assert code == ExitCode.INTERNAL and "Traceback" not in err and err == ""
    assert text == f"demo/T-4 (demo) is unreadable ({status['threads'][0]['error']}): no stop document\n"
    code, doc, err = cli(repo, None, "why", "demo/T-4", "--json")
    assert code == ExitCode.INTERNAL and err == ""
    assert doc == {"schema_version": 1, "thread_id": "demo/T-4", "workflow": "demo", "state": "unreadable",
                   "error": status["threads"][0]["error"]}
    assert hash_tree(repo) == before


# -- STD-AC22: the bound, the two forms and the counts with the additions (criterion 5) ---------------------------


def test_std_ac22_a_document_full_of_every_list_fits_and_counts_what_it_leaves_out() -> None:  # STD-AC22
    recs = [started(), rec("unit_entered", 2, unit="review", visit=1, entered_from="start")]
    for n in range(1, 40):
        unit = f"u{n}" + "x" * 150
        recs += [rec("attempt_start", 100 + n, unit=unit, attempt=1, session_key=f"{unit}.1.step", session_kind="step"),
                 rec("agent_run", 200 + n, unit=unit, session_key=f"{unit}.1.step", usage={"reported_cost_usd": 0.1}),
                 rec("budget", 300 + n, unit=unit, counter="retries", used=1, limit=1, cause="c" * 300)]
    for n in range(1, 30):
        recs += [rec("attempt_start", 400 + n, unit="review", attempt=n, session_key=f"review.{n}.step",
                     session_kind="step"),
                 rec("check", 500 + n, unit="review", attempt=n, result="FAIL", failed=[f"c{i}" for i in range(80)]),
                 rec("gate", 600 + n, unit="review", verdict="RETRY", route_target="review.step", item="y" * 300)]
    recs += [rec("stop_requested", 700 + n, mode="z" * 400) for n in range(10)]
    model = made(status_row(state="stopped", cost={"reported": 1.0, "estimated": None, "incomplete": False}),
                 recs=[*recs, exited(5, "retry_budget")])
    fitted = stop_document.fit(model)
    text = stop_document.to_text(fitted)
    assert len(text) <= BOUND
    for name, shown in (("units", len(fitted["units"])), ("budgets", len(fitted["budgets"])),
                        ("events", len(fitted["events"]))):
        held = {"units": 40, "budgets": 39, "events": len(recs) + 1}[name]
        assert shown + fitted["left_out"].get(name, 0) == held, name
    earlier = fitted["attempt"]["earlier"]
    assert len(earlier) + fitted["left_out"].get("earlier", 0) == 28
    check_same_facts(model)


def test_std_ac22_a_real_document_holds_the_same_facts_in_both_forms_and_why_writes_nothing(repo: Path) -> None:  # STD-AC22
    ex = paused_on_retries(repo, "T-1")
    check_same_facts(build(state_root_path(repo), two_step(), "demo/T-1", now=NOW))
    assert stop(repo, "T-1", ex).exit_code is ExitCode.STOPPED
    model = build(state_root_path(repo), two_step(), "demo/T-1", now=NOW)
    check_same_facts(model)
    log = run_dir(state_root_path(repo), "demo", "T-1") / "run.jsonl"
    lines = log.read_text()
    before = hash_tree(repo)
    code, text, err = cli(repo, None, "why", "demo/T-1")
    assert code == 0, err
    assert len(text) <= BOUND
    code, doc, _ = cli(repo, None, "why", "demo/T-1", "--json")
    assert {"budgets", "units", "run", "events", "last_pause"} <= set(doc)
    assert {"gate", "repeat_cause", "earlier"} <= set(doc["attempt"])
    assert hash_tree(repo) == before and log.read_text() == lines
    assert json.loads(json.dumps(doc))["left_out"] == stop_document.fit(model)["left_out"]
