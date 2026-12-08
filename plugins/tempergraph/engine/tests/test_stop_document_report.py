"""The stop document's report facts (STD-B7, STD-B14, STD-B15, STD-B17, STD-B23, STD-B26 to STD-B32): what an
operator reads to answer a pause or report an end, without a second read.

Each criterion has a test on state a real run of the engine wrote (a run through the stand-in executors); the shapes a
run does not easily produce (a parallel block's later record, a child's check folder, long lists) are fed to
`assemble` as values.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from tempergraph.constants import ExitCode
from tempergraph.durability import engine_file
from tempergraph.durability.checkpoint import Snapshot
from tempergraph.executors.standins import answer, standin
from tempergraph.observe import stop_document
from tempergraph.observe.stop_document import build
from tempergraph.store.layout import home_path, run_dir, state_root_path

from .conftest import hash_tree
from .fixtures.workflows import Gate, Judge, Step, Value, crit, draft_check, two_step
from .test_cli import cli, happy
from .test_run import DRAFT, REVIEW, go, judge, verdict_block
from .test_stop_at_pause import paused_on_retries, stop
from .test_stop_document import (
    NOW,
    attempt_records,
    check_same_facts,
    exited,
    gate,
    judged,
    made,
    rec,
    started,
    status_row,
)

BOUND = 4000


def stopped_on_retries(repo: Path, task: str = "T-1") -> dict[str, Any]:
    """A real thread: `draft` retried twice on a blocker, paused on its spent retry budget, then stopped by a person."""
    ex = paused_on_retries(repo, task)
    assert stop(repo, task, ex).exit_code is ExitCode.STOPPED
    return build(state_root_path(repo), two_step(), f"demo/{task}", now=NOW)


def log_of(repo: Path, task: str = "T-1") -> list[dict[str, Any]]:
    lines = (run_dir(state_root_path(repo), "demo", task) / "run.jsonl").read_text().splitlines()
    return [r for r in map(json.loads, lines) if isinstance(r.get("seq"), int)]


# -- criterion 1: report the end and check it before a resume ----------------------------------------------------------


def test_std_ac18_a_real_stopped_thread_gives_budgets_cost_by_unit_sessions_engine_and_place(repo: Path) -> None:
    # STD-AC18 (task criterion 1, on state a real run wrote)
    doc = stopped_on_retries(repo)
    assert doc["budgets"] == [{"name": "draft.retries", "used": 2, "limit": 2, "cause": "blockers"}]
    assert doc["units"] == [{"unit": "draft", "cost": 0.06, "sessions": 6}] and doc["cost"]["sessions"] == 6
    recs = log_of(repo)
    starts = [r for r in recs if r["kind"] == "run_started"]
    assert doc["run"] == {"engine": starts[-1]["engine_version"], "segment": 1, "last_seq": recs[-1]["seq"]}
    assert doc["run"]["engine"]
    text = stop_document.to_text(stop_document.fit(doc))
    assert "draft.retries: 2 of 2, cause blockers" in text and "draft: 0.06 USD, 6 sessions" in text
    assert f"run: engine {doc['run']['engine']}, segment 1, newest record {recs[-1]['seq']}" in text


def test_std_ac18_the_last_records_and_the_command_that_prints_the_log_from_just_before_them(repo: Path) -> None:
    # STD-AC18 (task criterion 1, on state a real run wrote)
    doc = stopped_on_retries(repo)
    assert len(doc["events"]) == 6 and "decision at draft: stop" in doc["events"][0]  # newest first
    assert doc["left_out"]["events"] > 0
    since = int(doc["events_since"].rsplit(" ", 1)[1])
    assert doc["events_since"] == f"tempergraph events demo/T-1 --since {since}"
    code, out, _ = cli(repo, None, *doc["events_since"].split()[1:])
    assert code == 0 and isinstance(out, str)
    printed = out.strip().splitlines()
    assert printed[0].split(" ", 1)[0] == doc["events"][-1].split(" ", 1)[0]  # it starts at the oldest record shown
    assert printed[-1].split(" ", 1)[0] == str(log_of(repo)[-1]["seq"])


def test_std_ac18_a_fact_not_recorded_reads_not_recorded_and_four_units_are_shown_largest_first() -> None:
    # STD-AC18 (task criterion 1)
    recs = [rec("run_started", 1, segment=0)]  # no engine version
    for n, cost in enumerate((0.1, 0.5, None, 0.3, 0.2, 0.05), 2):
        usage = {"reported_cost_usd": cost} if cost is not None else {"input_tokens": 1}
        recs.append(rec("agent_run", n, unit=f"u{n}", session_key=f"u{n}.1.step", usage=usage))
    recs.append(rec("budget", 20, unit="review", counter="retries", used=1, limit=2))  # no cause
    doc = made(status_row(state="stopped"), None, recs)
    assert [u["unit"] for u in doc["units"]] == ["u3", "u5", "u6", "u2"] and doc["left_out"]["units"] == 2
    assert doc["budgets"] == [{"name": "review.retries", "used": 1, "limit": 2, "cause": None}]
    assert doc["run"] == {"engine": None, "segment": 0, "last_seq": 20} and doc["cost"]["sessions"] is None
    text = stop_document.to_text(stop_document.fit(doc))
    assert "run: engine not recorded" in text and "cause not recorded" in text and "sessions not recorded" in text
    bare = made(status_row(state="stopped"), None, [])
    assert bare["events"] == [] and bare["events_since"] is None and bare["units"] == [] and bare["budgets"] == []
    assert "last records: none" in stop_document.to_text(bare)


def test_std_ac18_a_run_cost_cap_is_a_budget_with_the_cost_spent() -> None:  # STD-AC18
    import dataclasses

    spec = dataclasses.replace(two_step(), run_cost_cap_usd=1.0)
    recs = [started(), rec("agent_run", 2, unit="draft", session_key="draft.1.step",
                           usage={"reported_cost_usd": 0.25})]
    doc = made(status_row(state="stopped"), None, recs, spec=spec)
    assert doc["budgets"] == [{"name": "run_cost_cap", "used": 0.25, "limit": 1.0, "cause": None}]


# -- criterion 2: why the unit ran again and whether its failure repeats -----------------------------------------------


def test_std_ac19_a_real_stopped_thread_gives_the_gate_the_repeat_cause_and_the_earlier_attempts(repo: Path) -> None:
    # STD-AC19 (task criterion 2, on state a real run wrote)
    doc = stopped_on_retries(repo)
    att = doc["attempt"]
    assert att["number"] == 3
    assert att["gate"] == {"verdict": "RETRY", "route": "human"} and att["repeat_cause"] == "blocker:c-file"
    assert att["earlier"] == [
        {"number": 2, "check": "PASS", "failed": [], "met": 0, "total": 1, "gate": "RETRY"},
        {"number": 1, "check": "PASS", "failed": [], "met": 0, "total": 1, "gate": "RETRY"}]
    assert doc["last_pause"] == {"unit": "draft", "kind": "budget", "reason": "retry_budget"}
    text = stop_document.to_text(stop_document.fit(doc))
    assert "gate: RETRY, routed to human; repeat cause blocker:c-file" in text
    assert "attempt 2: check PASS; judged 0 of 1 met; gate RETRY" in text
    assert "last answered pause: draft, kind budget, reason retry_budget" in text
    check_same_facts(doc)


def test_std_ac19_a_real_finished_thread_had_no_answered_pause(repo: Path) -> None:  # STD-AC19
    assert go(repo, standin("claude", steps=[DRAFT, REVIEW], judges=[judge(), judge()])).exit_code == 0
    doc = build(state_root_path(repo), two_step(), "demo/T-1", now=NOW)
    assert doc["last_pause"] is None and "last answered pause: none" in stop_document.to_text(doc)


def test_std_ac19_two_earlier_attempts_are_shown_newest_first_and_the_rest_counted() -> None:  # STD-AC19
    recs = [started()]
    for n in (1, 2, 3, 4):
        recs += attempt_records(n=n, failed=[f"c{n}"])
        recs.append(judged(n=n, statuses=[{"n": 1, "id": "c1", "status": "UNMET"}]))
        recs.append(rec("gate", 40 + n, unit="review", verdict="RETRY", route_target="review.step"))
    for i, r in enumerate(recs):
        r["seq"] = i + 1
    doc = made(status_row(state="stopped"), None, [*recs, exited(5, "retry_budget", seq=200)])
    att = doc["attempt"]
    assert att["number"] == 4 and att["gate"] == {"verdict": "RETRY", "route": "review"}
    assert att["repeat_cause"] == "check:FAIL"
    assert [e["number"] for e in att["earlier"]] == [3, 2] and att["earlier"][0]["failed"] == ["c3"]
    assert doc["left_out"]["earlier"] == 1
    assert "attempt 3: check FAIL failed c3; judged 0 of 1 met; gate RETRY" in stop_document.to_text(doc)


# -- criterion 3: no noise and no dead end -----------------------------------------------------------------------------


def with_two_draft_criteria() -> Any:
    units = {
        "draft": Step(prompt="Write the notes for {request} into notes.md", tools=["read", "write", "shell"],
                      commands=["pytest"], produces={"notes": "file"},
                      gate=Gate(check=draft_check, judge=Judge(stance="Verify.", brief="Read notes.md"),
                                criteria=[crit("c-file"), crit("c-extra")])),
        "review": Step(prompt="Review {notes} for {task_id}", tools=["read"],
                       produces={"verdict": Value(choices=["ok", "redo"])},
                       gate=Gate(judge=Judge(stance="Verify.", references=["notes"]), criteria=[crit("c-review")],
                                 back_targets=["draft"])),
    }
    return two_step(units=units)


def test_std_ac20_a_criterion_a_real_judge_marked_na_is_counted_apart_and_not_unmet(repo: Path) -> None:
    # STD-AC20 (task criterion 3, on state a real run wrote)
    spec = with_two_draft_criteria()
    work = answer("Wrote notes.md\nARTIFACT notes: notes.md", tools=("Read",), session_id="s-draft")
    ex = standin("claude", steps=[work] * 3, judges=[judge(verdict_block("UNMET", "N/A"))] * 3)
    assert go(repo, ex, spec).exit_code is ExitCode.PAUSED
    doc = build(state_root_path(repo), spec, "demo/T-1", now=NOW)
    jdg = doc["attempt"]["judge"]
    assert jdg["unmet"] == [{"id": "c-file", "status": "UNMET"}] and jdg["not_applicable"] == 1
    assert "judged: 0 of 2 met, 1 not applicable" in stop_document.to_text(stop_document.fit(doc))
    check_same_facts(doc)


def test_std_ac20_a_real_gate_with_no_step_gives_the_command_that_prints_its_check_output(repo: Path) -> None:
    # STD-AC20 (task criterion 3, on state a real run wrote; the output file stands for a command the check ran)
    from .test_run import MET, with_outcome_spec

    spec = with_outcome_spec("person")
    ex = standin("claude", steps=[DRAFT, REVIEW], judges=[judge(verdict_block("MET", "MET")), judge(MET)])
    assert go(repo, ex, spec, task="O-1").exit_code is ExitCode.PAUSED
    root = state_root_path(repo)
    assert build(root, spec, "demo/O-1", now=NOW)["attempt"]["check"]["output"] is None  # no command ran
    folder = run_dir(root, "demo", "O-1") / "checks" / "outcome" / "1"
    folder.mkdir(parents=True)
    (folder / "pytest.out").write_text("12 passed\n")
    doc = build(root, spec, "demo/O-1", now=NOW)
    assert doc["unit"] == "outcome" and doc["attempt"]["number"] is None
    command = doc["attempt"]["check"]["output"]
    assert command == "tempergraph logs demo/O-1 --kind check --session outcome.1"
    code, out, _ = cli(repo, None, *command.split()[1:])
    assert code == 0 and "12 passed" in str(out)
    assert doc["attempt"]["gate"]["verdict"] == "PROCEED"
    old = log_of(repo, "O-1")[0]["ts"]
    then = stop_document._when(old).timestamp() - 3600  # type: ignore[union-attr]
    os.utime(folder / "pytest.out", (then, then))  # an output an earlier visit left
    assert build(root, spec, "demo/O-1", now=NOW)["attempt"]["check"]["output"] is None


def child_records(*others: dict[str, Any]) -> list[dict[str, Any]]:
    child = {"child": "setup"}
    return [started(),
            rec("attempt_start", 2, unit="survey", attempt=1, session_key="setup/survey.1.step", session_kind="step",
                **child),
            rec("attempt_start", 3, unit="survey", attempt=2, session_key="setup/survey.2.step", session_kind="step",
                **child),
            rec("check", 4, unit="survey", result="FAIL", environmental=False, failed=["c1"], evidence="x", **child),
            *others, exited(3, "paused")]


def test_std_ac20_a_pause_inside_a_child_names_the_childs_check_output_or_none(tmp_path: Path) -> None:  # STD-AC20
    from .test_detail_pause_block import interrupt, payload

    folder = run_dir(tmp_path, "demo", "T-1") / "checks" / "survey" / "2"
    folder.mkdir(parents=True)
    (folder / "out.log").write_text("child output")
    row = status_row(gate("setup/survey"))
    snap = interrupt(payload(unit="setup/survey"), "setup/survey")
    doc = made(row, snap, child_records(), root=tmp_path)
    assert doc["attempt"]["check"]["output"] == "tempergraph logs demo/T-1 --kind check --session survey.2"
    assert doc["attempt"]["check"]["failed"] == ["c1"]
    shared = rec("attempt_start", 5, unit="survey", attempt=2, session_key="other/survey.2.step", session_kind="step",
                 child="other")  # another child has a unit of that name: the folder is not the child's alone
    doc = made(row, snap, child_records(shared), root=tmp_path)
    assert doc["attempt"]["check"]["output"] is None
    assert "output: none available" in stop_document.to_text(doc)


# -- criterion 4: right, or says it cannot be built --------------------------------------------------------------------


def test_std_ac21_a_stopped_thread_names_the_unit_its_stop_recorded_not_a_later_records(repo: Path) -> None:
    # STD-AC21 (task criterion 4, on state a real run wrote; one record of a parallel branch added after the stop)
    stopped_on_retries(repo)
    log = run_dir(state_root_path(repo), "demo", "T-1") / "run.jsonl"
    last = log_of(repo)[-1]
    later = {**last, "kind": "unit_entered", "seq": last["seq"] + 1, "unit": "review", "visit": 1,
             "entered_from": "start"}
    with log.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(later) + "\n")
    doc = build(state_root_path(repo), two_step(), "demo/T-1", now=NOW)
    assert doc["state"] == "stopped" and doc["unit"] == "draft" and doc["attempt"]["number"] == 3


def test_std_ac21_the_unit_of_the_stop_wins_over_the_newest_record_naming_a_unit() -> None:  # STD-AC21
    snap = Snapshot(exists=True, values={"run": {"stopped": {"reason": "budget", "unit": "a"}}})
    recs = [started(), rec("attempt_start", 2, unit="a", attempt=1, session_key="a.1.step", session_kind="step"),
            rec("attempt_start", 3, unit="b", attempt=1, session_key="b.1.step", session_kind="step"),
            exited(5, "retry_budget")]
    assert made(status_row(state="stopped"), snap, recs)["unit"] == "a"
    assert made(status_row(state="stopped"), None, recs)["unit"] == "b"  # no stop recorded: the newest record's unit


def test_std_ac21_a_thread_whose_checkpoint_cannot_be_read_is_reported_unreadable_with_exit_1(repo: Path) -> None:
    # STD-AC21 (task criterion 4, on state a real run wrote, its checkpoint then overwritten)
    assert cli(repo, happy(), "run", "demo", "notes", "--task-id", "T-1")[0] == 0
    root = state_root_path(repo)
    engine_file.checkpoint_of(root, "demo", "T-1").write_bytes(b"not a checkpoint" * 64)
    code, st, _ = cli(repo, None, "status", "demo/T-1")
    row = st["threads"][0]
    assert row["state"] == "unreadable"
    before = (hash_tree(root), hash_tree(home_path()))
    code, text, err = cli(repo, None, "why", "demo/T-1")
    assert code == ExitCode.INTERNAL and "Traceback" not in err
    assert text.strip() == f"demo/T-1 (demo) is unreadable: {row['error']}: no stop document"
    code, doc, err = cli(repo, None, "why", "demo/T-1", "--json")
    assert code == ExitCode.INTERNAL and "Traceback" not in err
    assert list(doc) == ["schema_version", "thread_id", "workflow", "state", "error"]
    assert doc["state"] == "unreadable" and doc["error"] == row["error"]
    assert (hash_tree(root), hash_tree(home_path())) == before  # STD-B3


# -- criterion 5: the bound, the two forms, nothing written -------------------------------------------------------------


def crowded(state: str = "stopped", code: int = 5, reason: str = "retry_budget") -> dict[str, Any]:
    """Every list long: 300 failed and unmet criteria, 5 earlier attempts, 12 budgets, 10 units, 30 narrated records."""
    recs = [started()]
    recs += [rec("budget", 0, unit=f"unit-{'x' * 60}-{i}", counter="retries", used=1, limit=2, cause="c" * 150)
             for i in range(12)]
    recs += [rec("agent_run", 0, unit=f"unit-{'y' * 80}-{i}", session_key=f"k{i}", usage={"reported_cost_usd": i})
             for i in range(10)]
    recs += [rec("check", 0, unit="other", result="PASS", evidence="e", failed=[]) for _ in range(30)]
    for n in range(1, 7):
        recs += attempt_records(n=n, failed=[f"c{i}" for i in range(300)])
        recs[-1]["evidence"] = "e" * 1000
        recs.append(judged(n=n, statuses=[{"n": i, "id": f"c{i}", "status": "UNMET"} for i in range(300)]))
        recs.append(rec("gate", 0, unit="review", verdict="RETRY", route_target="review.step"))
    for i, r in enumerate(recs):
        r["seq"] = i + 1
    extra = {"next": ["review"], "resume": "tempergraph resume demo T-1"} if state == "unfinished" else {}
    return made(status_row(state=state, cost={"reported": 1.5, "estimated": 2.0, "incomplete": False}, **extra), None,
                [*recs, exited(code, reason, seq=len(recs) + 1)])


def test_std_ac12_with_every_report_list_full_each_stop_kind_fits_and_counts_what_it_leaves_out() -> None:
    # STD-AC12 (task criterion 5)
    for reason, code, state in (("person", 4, "stopped"), ("retry_budget", 5, "stopped"),
                                ("stopped_by_request", 4, "unfinished"), ("paused", 0, "finished")):
        model = crowded(state, code, reason)
        fitted = stop_document.fit(model)
        text = stop_document.to_text(fitted)
        assert len(text) <= BOUND, reason
        assert fitted["left_out"]["events"] + len(fitted["events"]) == 30 + 6 + 6 + 12, reason  # checks, gates, budgets
        assert fitted["left_out"]["units"] + len(fitted["units"]) == 10
        assert len(fitted["budgets"]) + fitted["left_out"].get("budgets", 0) == 12
        for name, n in fitted["left_out"].items():
            assert f"{name} {n}" in text.splitlines()[-1]
        check_same_facts(model)
        if state == "stopped":
            att = fitted["attempt"]
            assert len(att["earlier"]) + fitted["left_out"]["earlier"] == 5


def test_std_ac12_why_on_a_real_stopped_thread_writes_nothing_and_both_forms_hold_the_same_facts(
        repo: Path) -> None:  # STD-AC12, STD-AC2 (task criterion 5, on state a real run wrote)
    doc = stopped_on_retries(repo)
    check_same_facts(doc)
    root = state_root_path(repo)
    before = (hash_tree(root), hash_tree(home_path()))
    ex = standin("claude", steps=[], judges=[])
    code, text, _ = cli(repo, ex, "why", "demo/T-1")
    assert code == 0 and len(text) <= BOUND
    code, raw, _ = cli(repo, ex, "why", "demo/T-1", "--json")
    assert code == 0 and raw["attempt"]["earlier"] and raw["budgets"] and raw["events"]
    assert (hash_tree(root), hash_tree(home_path())) == before and ex.calls == []
