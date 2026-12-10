"""The stop document's account of the run that led to the stop (STD-B26 to STD-B35, STD-AC18 to STD-AC22).

Each criterion has a test on state a real run wrote through the stand-in executors; the shapes a run does not easily
produce (many units, many attempts, a map item) are fed to `assemble` as records.
"""

from __future__ import annotations

import dataclasses
import json
from pathlib import Path
from typing import Any

from tempergraph.api import CheckResult
from tempergraph.catalog import Catalog
from tempergraph.constants import ExitCode
from tempergraph.durability import engine_file
from tempergraph.durability.checkpoint import Snapshot
from tempergraph.durability.status import Selector, status
from tempergraph.executors.standins import standin
from tempergraph.observe import stop_document
from tempergraph.observe.stop_document import build
from tempergraph.store.layout import run_dir, state_root_path

from .fixtures.workflows import two_step
from .test_cli import cli
from .test_run import DRAFT, REVIEW, go, judge, verdict_block
from .test_stop_at_pause import paused_on_retries, stop
from .test_stop_document import (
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


def stopped_thread(repo: Path, task: str = "T-1") -> dict[str, Any]:
    """A real thread: `draft` judged UNMET three times, paused with its retries spent, then stopped by a person."""
    ex = paused_on_retries(repo, task)
    assert stop(repo, task, ex).exit_code is ExitCode.STOPPED
    return build(state_root_path(repo), two_step(), f"demo/{task}")


def log_of(repo: Path, task: str = "T-1", workflow: str = "demo") -> list[dict[str, Any]]:
    path = run_dir(state_root_path(repo), workflow, task) / "run.jsonl"
    return [json.loads(ln) for ln in path.read_text().splitlines()]


def text_of(model: dict[str, Any]) -> str:
    return stop_document.to_text(stop_document.fit(model))


# -- STD-AC19: budgets, cost by unit, engine, segment, records ---------------------------------------------------


def test_std_ac19_a_real_stopped_thread_gives_its_budget_cost_engine_segment_and_records(repo: Path) -> None:
    # STD-AC19 (STD-B27, STD-B28, STD-B29, STD-B30), task AC 1
    doc = stopped_thread(repo)
    recs = log_of(repo)
    assert doc["budgets"] == [{"name": "draft.retries", "used": 2, "limit": 2, "cause": "blockers"}]
    assert doc["units"] == [{"name": "draft", "cost": 0.06, "sessions": 6}] and doc["cost"]["sessions"] == 6
    started_recs = [r for r in recs if r["kind"] == "run_started"]
    assert doc["run"]["engine_version"] == started_recs[-1]["engine_version"] and doc["run"]["segment"] == 1
    assert doc["run"]["last_seq"] == recs[-1]["seq"]
    events = doc["events"]
    assert len(events) == 6 and "exited 4 (person)" in events[0]
    assert any("decision at draft: stop" in e for e in events) and any("paused at draft" in e for e in events)
    text = text_of(doc)
    assert "budgets:\n  draft.retries: 2 of 2, cause blockers" in text
    assert "cost by unit (largest first):\n  draft: 0.06 over 6 sessions" in text and "sessions 6" in text
    assert f"engine: {started_recs[-1]['engine_version']}, segment 1, last record {recs[-1]['seq']}" in text
    read_on = doc["run"]["read_on"]
    assert read_on.startswith("tempergraph events demo/T-1 --since ") and f"read on with: {read_on}" in text
    code, printed, err = cli(repo, None, *read_on.split()[1:])
    assert code == 0, err
    for line in events:
        assert " ".join(line.split(" ", 2)[:2]) in printed  # its sequence number and instant


def test_std_ac19_six_costly_units_give_the_four_costliest_first_and_count_the_rest() -> None:  # STD-AC19
    recs = [started()]
    for n, cost in enumerate((0.1, 0.6, 0.3, None, 0.5, 0.2), 1):
        recs.append(rec("attempt_start", 10 * n, unit=f"u{n}", attempt=1, session_key=f"u{n}.1.step",
                        session_kind="step"))
        recs.append(rec("agent_run", 10 * n + 1, unit=f"u{n}", attempt=1, session_key=f"u{n}.1.step",
                        usage={"reported_cost_usd": cost}))
    recs.append(exited(4, "person"))
    doc = made(status_row(state="stopped"), None, recs)
    assert [u["name"] for u in doc["units"]] == ["u2", "u5", "u3", "u6"]
    assert doc["left_out"]["units"] == 2 and doc["cost"]["sessions"] == 6
    assert "units 2" in text_of(doc).splitlines()[-1]
    costless = made(status_row(state="stopped"), None, recs[:7] + recs[7:9])
    assert costless["units"][-1] == {"name": "u4", "cost": None, "sessions": 1}  # not recorded, after those with a cost


def test_std_ac19_a_log_with_no_segment_start_gives_the_engine_and_segment_as_not_recorded() -> None:  # STD-AC19
    doc = made(status_row(state="stopped"), None, [rec("unit_entered", 1, unit="draft", visit=1)])
    assert doc["run"]["engine_version"] is None and doc["run"]["segment"] is None and doc["run"]["last_seq"] == 1
    assert "engine: not recorded, segment not recorded, last record 1" in text_of(doc)
    assert doc["budgets"] == [] and "budgets: none recorded" in text_of(doc)


# -- STD-AC20: the gate, the earlier attempts and the last answered pause ------------------------------------------


def test_std_ac20_a_real_stopped_thread_gives_the_gate_repeat_cause_earlier_attempts_and_last_pause(
        repo: Path) -> None:  # STD-AC20 (STD-B31, STD-B32, STD-B33), task AC 2
    doc = stopped_thread(repo)
    att = doc["attempt"]
    assert att["number"] == 3
    assert att["gate"] == {"verdict": "RETRY", "token": "ESCALATE", "route": "human"}
    assert att["repeat_cause"] == "blocker:c-file"
    assert att["earlier"] == [
        {"number": n, "check": "PASS", "failed": [], "met": 0, "total": 1, "gate": "RETRY"} for n in (2, 1)]
    assert doc["last_pause"] == {"unit": "draft", "kind": "budget", "reason": "retry_budget"}
    text = text_of(doc)
    assert "gate: RETRY, token ESCALATE, routed to human" in text and "repeat cause: blocker:c-file" in text
    assert ("earlier attempts (newest first):\n  attempt 2: check PASS; judged 0 of 1 met; gate RETRY\n"
            "  attempt 1: check PASS; judged 0 of 1 met; gate RETRY") in text
    assert "last answered pause: draft, budget, reason retry_budget" in text


def test_std_ac20_a_real_finished_thread_with_no_pause_says_none(repo: Path) -> None:  # STD-AC20
    assert go(repo, standin("claude", steps=[DRAFT, REVIEW], judges=[judge(), judge()])).exit_code == 0
    doc = build(state_root_path(repo), two_step(), "demo/T-1")
    assert doc["last_pause"] is None and "last answered pause: none" in text_of(doc)


def test_std_ac20_a_paused_thread_gives_no_last_answered_pause(repo: Path) -> None:  # STD-AC20 (STD-B33)
    paused_on_retries(repo, "T-1")
    doc = build(state_root_path(repo), two_step(), "demo/T-1")
    assert doc["last_pause"] is None and "last answered pause" not in text_of(doc)


def five_attempts() -> list[dict[str, Any]]:
    recs = [started(), rec("unit_entered", 2, unit="review", visit=1)]
    for n in range(1, 6):
        recs += [rec("attempt_start", 10 * n, unit="review", attempt=n, session_key=f"review.{n}.step",
                     session_kind="step"),
                 rec("check", 10 * n + 1, unit="review", result="FAIL", environmental=False, failed=["c1", "c2"]),
                 rec("judgement", 10 * n + 2, unit="review", attempt=n, statuses=[{"n": 1, "id": "c1", "status": "UNMET"}]),
                 rec("gate", 10 * n + 3, unit="review", verdict="RETRY", token="RETRY", route_target="review.step")]
    return [*recs, exited(5, "retry_budget", 99)]


def test_std_ac20_a_visit_of_five_attempts_gives_two_earlier_lines_and_counts_the_rest() -> None:  # STD-AC20
    doc = made(status_row(state="stopped"), None, five_attempts())
    att = doc["attempt"]
    assert att["number"] == 5 and [e["number"] for e in att["earlier"]] == [4, 3]
    assert att["earlier"][0] == {"number": 4, "check": "FAIL", "failed": ["c1", "c2"], "met": 0, "total": 1,
                                 "gate": "RETRY"}
    assert att["repeat_cause"] == "check:FAIL"  # the judgement named no blocker; the check failed
    assert doc["left_out"]["earlier"] == 2
    text = text_of(doc)
    assert "attempt 4: check FAIL failed c1 c2; judged 0 of 1 met; gate RETRY" in text
    assert "earlier 2" in text.splitlines()[-1]
    check_same_facts(doc)


# -- STD-AC21: a command for every check output, and none that names another ------------------------------------


def listing_check(ctx: Any) -> CheckResult:
    """An outcome check that runs one command and passes."""
    ctx.run("git status")
    return CheckResult(result="PASS", evidence="listed")


def gate_only_with_command() -> Any:
    """`two_step` with an outcome gate (a gate with no step) whose own check runs a command; a person verifies it."""
    from tempergraph.run.outcome import gate_criteria, parse_outcome

    from .test_outcome import MINIMAL

    data = json.loads(json.dumps(MINIMAL))
    data["deliverables"] = [{"key": "verdict", "kind": "value", "where": "review"}]
    data["intermediate"]["draft"]["criteria"][0]["verified_by"] = "judge"
    data["final"][0]["verified_by"] = "person"
    data["final"][0]["verifier"] = {"role": "release manager", "question": "Safe to publish?"}
    data["check"] = f"{__name__}:listing_check"
    o = parse_outcome(data)
    spec = dataclasses.replace(two_step(), outcome=o)
    units = {n: dataclasses.replace(u, gate=dataclasses.replace(u.gate, criteria=tuple(gate_criteria(o, n))))
             for n, u in spec.units.items()}
    return dataclasses.replace(spec, units=units)


def test_std_ac21_a_real_gate_with_no_step_gives_the_command_that_prints_its_checks_output(repo: Path) -> None:
    # STD-AC21 (STD-B34), task AC 3
    spec = gate_only_with_command()
    ex = standin("claude", steps=[DRAFT, REVIEW], judges=[judge(verdict_block("MET", "MET")), judge()])
    assert go(repo, ex, spec, task="O-1").exit_code is ExitCode.PAUSED
    doc = stop_document.fit(build(state_root_path(repo), spec, "demo/O-1"))
    assert doc["unit"] == "outcome" and doc["attempt"]["number"] is None
    output = doc["attempt"]["check"]["output"]
    assert output == "tempergraph logs demo/O-1 --kind check --session outcome.1"
    assert f"output: {output}" in stop_document.to_text(doc)
    code, printed, err = cli(repo, None, *output.split()[1:], catalog=Catalog(specs={"demo": spec}))
    assert code == 0 and "On branch" in printed, (printed, err)


def test_std_ac21_a_real_pause_inside_a_child_names_no_command_beside_a_parent_folder_of_the_same_name(
        tmp_path: Path, repo: Path) -> None:  # STD-AC21 (STD-B35), task AC 3
    from .fixtures.subworkflows import home_dir, register_workflow
    from .test_subworkflow_run import NOTHING, parent
    from .test_subworkflow_run import go as go_parent

    register_workflow(home_dir(), tmp_path / "pkgs", "child", produces=["overview"])
    ex = standin("claude", steps=[DRAFT, NOTHING], judges=[judge(), judge()])
    out = go_parent(repo, ex, parent())
    assert out.exit_code is ExitCode.PAUSED and (out.payload or {}).get("unit") == "setup/outcome", out.message
    planted = run_dir(state_root_path(repo), "deliver", "T-1") / "checks" / "outcome" / "1"
    planted.mkdir(parents=True, exist_ok=True)
    (planted / "1.out").write_text("another check's output\n")
    doc = stop_document.fit(build(state_root_path(repo), parent(), "deliver/T-1"))
    assert doc["unit"] == "setup/outcome" and doc["attempt"]["check"]["result"] == "FAIL"
    assert doc["attempt"]["check"]["output"] is None
    text = stop_document.to_text(doc)
    assert "output: none available" in text and "tempergraph logs" not in text


def test_std_ac21_a_map_items_check_names_no_command(tmp_path: Path) -> None:  # STD-AC21 (STD-B35)
    for folder in ("review/1", "review.i2/1"):
        (run_dir(tmp_path, "demo", "T-1") / "checks" / folder).mkdir(parents=True)
        (run_dir(tmp_path, "demo", "T-1") / "checks" / folder / "1.out").write_text("x")
    recs = [started(), *attempt_records(item="i2", failed=["c1"]), exited(3, "paused")]
    doc = made(status_row(gate("review.i2", item="i2")), None, recs, root=tmp_path)
    assert doc["attempt"]["number"] == 1 and doc["attempt"]["check"]["output"] is None
    plain = made(status_row(state="stopped"), None, [started(), *attempt_records(failed=["c1"]), exited(5, "x")],
                 root=tmp_path)
    assert plain["attempt"]["check"]["output"] == "tempergraph logs demo/T-1 --kind check --session review.1"


# -- STD-AC22: the bound with the additions, and the same facts in both forms -------------------------------------

STOP_KINDS = [("person", 4, "stopped"), ("retry_budget", 5, "stopped"), ("loop_budget", 5, "stopped"),
              ("infrastructure", 5, "stopped"), ("attempt_cap", 5, "stopped"), ("cost_cap", 5, "stopped"),
              ("stopped_by_request", 4, "unfinished"), ("paused", 0, "finished")]


def crowded(reason: str, code: int) -> list[dict[str, Any]]:
    recs = [rec("run_started", 1, segment=0, engine_version="9.9.9")]
    for n in range(30):
        recs.append(rec("budget", 2 + n, unit=f"unit-{n:02d}-" + "u" * 40, counter="retries", used=2, limit=2,
                        cause="blockers " + "x" * 80))
    for n in range(10):
        recs += [rec("attempt_start", 100 + 2 * n, unit=f"cost-{n}", attempt=1, session_key=f"cost-{n}.1.step",
                     session_kind="step"),
                 rec("agent_run", 101 + 2 * n, unit=f"cost-{n}", attempt=1, session_key=f"cost-{n}.1.step",
                     usage={"reported_cost_usd": 0.1 * (n + 1)})]
    for n in range(1, 6):
        recs += [rec("attempt_start", 200 + 10 * n, unit="review", attempt=n, session_key=f"review.{n}.step",
                     session_kind="step"),
                 rec("check", 201 + 10 * n, unit="review", result="FAIL", failed=[f"c{i}" for i in range(300)],
                     evidence="e" * 1000),
                 judged(n=n, statuses=[{"n": i, "id": f"c{i}", "status": "UNMET"} for i in range(300)]),
                 rec("gate", 203 + 10 * n, unit="review", verdict="RETRY", token="RETRY",
                     route_target="review.step")]
        recs[-2]["seq"] = 202 + 10 * n
    recs += [rec("stop_requested", 300 + n, mode="drain " + "m" * 300) for n in range(10)]
    return [*recs, exited(code, reason, 400)]


def test_std_ac22_a_crowded_document_of_each_stop_kind_fits_4000_characters_and_counts_what_it_leaves_out() -> None:
    # STD-AC22 (STD-B27, STD-B28, STD-B30, STD-B32, STD-B21, STD-B22), task AC 5
    for reason, code, state in STOP_KINDS:
        extra = {"next": ["review"], "resume": "tempergraph resume demo T-1"} if state == "unfinished" else {}
        model = made(status_row(state=state, cost={"reported": 1.5, "estimated": None, "incomplete": False},
                                **extra), None, crowded(reason, code))
        fitted = stop_document.fit(model)
        text = stop_document.to_text(fitted)
        assert len(text) <= BOUND, (reason, len(text))
        assert len(fitted["budgets"]) + fitted["left_out"].get("budgets", 0) == 30
        assert len(fitted["units"]) + fitted["left_out"].get("units", 0) == 11  # ten costly units and `review`
        assert len(fitted["events"]) + fitted["left_out"].get("events", 0) == 6
        if state != "finished":
            earlier = fitted["attempt"]["earlier"]
            assert len(earlier) + fitted["left_out"].get("earlier", 0) == 4
        check_same_facts(model)


def test_std_ac22_the_json_of_a_real_stopped_thread_holds_every_fact_of_its_text(repo: Path) -> None:
    # STD-AC22, task AC 5
    check_same_facts(stopped_thread(repo))


# -- STD-AC4 (STD-B7): the unit the stop recorded ---------------------------------------------------------------------


def test_std_ac4_a_stop_in_a_parallel_block_names_the_unit_the_stop_recorded() -> None:  # STD-AC4, task AC 4
    snap = Snapshot(exists=True, values={"run": {"stopped": {"reason": "budget", "unit": "draft"}}})
    recs = [started(), *attempt_records(unit="draft"), rec("unit_entered", 50, unit="review", visit=1),
            exited(5, "budget")]
    doc = made(status_row(state="stopped"), snap, recs)
    assert doc["unit"] == "draft" and doc["item"] is None and doc["attempt"]["number"] == 1


def test_std_ac4_a_real_stop_keeps_its_unit_when_a_later_record_names_another(repo: Path) -> None:
    # STD-AC4, task AC 4: a record of a parallel unit written after the stop's own records
    stopped_thread(repo)
    log = run_dir(state_root_path(repo), "demo", "T-1") / "run.jsonl"
    last = log_of(repo)[-1]
    with log.open("a") as fh:
        fh.write(json.dumps({**rec("unit_entered", last["seq"] + 1, unit="review", visit=1),
                             "thread_id": "demo/T-1", "segment": 1}) + "\n")
    doc = build(state_root_path(repo), two_step(), "demo/T-1")
    assert doc["unit"] == "draft" and doc["attempt"]["number"] == 3


# -- STD-AC7 (STD-B15): N/A is counted apart ----------------------------------------------------------------------


def test_std_ac7_a_criterion_graded_na_is_counted_apart_and_not_listed_as_unmet() -> None:  # STD-AC7, task AC 3
    rows = [{"n": 1, "id": "c1", "status": "MET"}, {"n": 2, "id": "c2", "status": "N/A"},
            {"n": 3, "id": "c3", "status": "UNMET"}]
    doc = made(status_row(state="stopped"), None, [started(), *attempt_records(), judged(statuses=rows),
                                                   exited(5, "retry_budget")])
    assert doc["attempt"]["judge"] == {"met": 1, "total": 3, "not_applicable": 1,
                                       "unmet": [{"id": "c3", "status": "UNMET"}]}
    assert "judged: 1 of 3 met, 1 not applicable" in text_of(doc)


def test_std_ac7_a_real_judgement_with_na_lists_only_the_unmet_criterion(repo: Path) -> None:  # STD-AC7, task AC 3
    from .test_run import with_outcome_spec

    spec = with_outcome_spec("person")
    verdict = judge(verdict_block("UNMET", "N/A"))
    out = go(repo, standin("claude", steps=[DRAFT] * 3, judges=[verdict] * 3), spec, task="N-1")
    assert out.exit_code is ExitCode.PAUSED and (out.payload or {}).get("unit") == "draft", out.message
    doc = build(state_root_path(repo), spec, "demo/N-1")
    j = doc["attempt"]["judge"]
    assert j["not_applicable"] == 1 and [u["status"] for u in j["unmet"]] == ["UNMET"], j


# -- STD-AC18 (STD-B26): an unreadable checkpoint ---------------------------------------------------------------------


def test_std_ac18_why_on_a_real_thread_whose_checkpoint_cannot_be_read_reports_it_and_exits_0(repo: Path) -> None:
    # STD-AC18, task AC 4
    paused_on_retries(repo, "T-1")
    root = state_root_path(repo)
    engine_file.checkpoint_of(root, "demo", "T-1").write_bytes(b"not a database " * 100)
    row = status(root, {"demo": two_step()}, Selector(value="demo/T-1"))["threads"][0]
    assert row["state"] == "unreadable"
    code, text, err = cli(repo, None, "why", "demo/T-1")
    assert code == 0 and "Traceback" not in err, err
    assert text.strip() == f"demo/T-1 (demo) is unreadable ({row['error']}): no stop document"
    code, doc, err = cli(repo, None, "why", "demo/T-1", "--json")
    assert code == 0 and "Traceback" not in err, err
    assert doc == {"schema_version": 1, "thread_id": "demo/T-1", "workflow": "demo", "state": "unreadable",
                   "error": row["error"]}
