"""The stop document holds what an operator reads to answer a pause or report an end (STD-B7, STD-B26 to STD-B30;
STD-AC18 to STD-AC22). The real-run tests read the state a run of the engine wrote."""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any

from tempergraph.constants import ExitCode
from tempergraph.durability import engine_file
from tempergraph.durability.checkpoint import Snapshot
from tempergraph.durability.status import row
from tempergraph.executors.standins import standin
from tempergraph.observe import stop_document
from tempergraph.observe.stop_document import build
from tempergraph.run.events import records
from tempergraph.store.layout import run_dir, state_root_path

from .fixtures.workflows import two_step
from .test_cli import cli, happy
from .test_run import DRAFT, REVIEW, go, judge, verdict_block
from .test_stop_at_pause import paused_on_retries, stop
from .test_stop_document import NOW, attempt_records, exited, judged, made, rec, started, status_row
from .test_subworkflow_pause import paused  # noqa: F401 - the fixture of a pause inside a child
from .test_subworkflow_run import parent


def doc_of(repo: Path, task: str, spec: Any = None, workflow: str = "demo") -> dict[str, Any]:
    return stop_document.fit(build(state_root_path(repo), spec or two_step(), f"{workflow}/{task}", now=NOW))


# -- STD-AC18: what an operator reports an end from -------------------------------------------------------------------


def test_std_ac18_a_real_paused_thread_gives_budgets_cost_run_and_the_records_before_the_stop(repo: Path) -> None:
    paused_on_retries(repo, "T-1")
    doc = doc_of(repo, "T-1")
    assert {"name": "draft.retries", "used": 2, "limit": 2, "cause": "blockers"} in doc["budgets"]
    assert doc["units"][0]["unit"] == "draft" and doc["units"][0]["sessions"] == 6 and doc["units"][0]["cost"] > 0
    log = records(run_dir(state_root_path(repo), "demo", "T-1") / "run.jsonl")
    assert doc["run"] == {"engine": row(state_root_path(repo), two_step(), "demo/T-1")["engine"], "segment": 0,
                          "last_seq": log[-1]["seq"], "sessions": 6}
    assert len(doc["events"]) == 6 and doc["left_out"]["events"] > 0
    since = int(doc["events_since"].rsplit(" ", 1)[1])
    code, out, _ = cli(repo, None, "events", "demo/T-1", "--since", str(since))
    assert code == 0
    first_shown = int(doc["events"][0].split(" ", 1)[0])
    assert records(run_dir(state_root_path(repo), "demo", "T-1") / "run.jsonl", since)[0]["seq"] <= first_shown
    text = stop_document.to_text(doc)
    assert "budgets used:\n  draft.retries 2 of 2, cause blockers" in text
    assert "cost by unit:\n  draft " in text and "sessions 6" in text and doc["events_since"] in text


def test_std_ac18_what_a_run_did_not_record_is_not_recorded_and_costs_are_largest_first() -> None:
    recs = [started(), rec("run_started", 2, segment=1), *attempt_records(), exited(5, "x")]
    doc = made(status_row(state="stopped"), None, recs)
    assert doc["run"]["engine"] is None and doc["run"]["segment"] == 1
    assert "engine not recorded" in stop_document.to_text(doc)
    assert doc["budgets"] == [] and "budgets used: none" in stop_document.to_text(doc)
    costly = [started(), *[rec("attempt_start", 2 + i, unit=u, attempt=1, session_key=f"{u}.1.step",
                               session_kind="step") for i, u in enumerate(("draft", "review"))]]
    costly += [rec("agent_run", 10 + i, unit=u, attempt=1, session_key=f"{u}.1.step",
                   usage={"reported_cost_usd": c}) for i, (u, c) in enumerate((("draft", 0.1), ("review", 0.5)))]
    assert [u["unit"] for u in made(status_row(state="stopped"), None, costly)["units"]] == ["review", "draft"]


# -- STD-AC19: why the unit ran again --------------------------------------------------------------------------------


def test_std_ac19_a_real_thread_with_spent_retries_gives_its_gate_repeat_cause_and_earlier_attempts(repo: Path) -> None:
    paused_on_retries(repo, "T-1")
    doc = doc_of(repo, "T-1")
    att = doc["attempt"]
    assert att["number"] == 3 and att["gate"] == {"verdict": "RETRY", "route": "human"}
    assert att["repeat_cause"] == "blocker:c-file"
    assert [e["number"] for e in att["earlier"]] == [2, 1]  # the nearest first
    assert att["earlier"][0] == {"number": 2, "check": "PASS", "failed": [], "met": 0, "total": 1, "gate": "RETRY"}
    text = stop_document.to_text(doc)
    assert "gate: RETRY -> human; repeat cause: blocker:c-file" in text
    assert "attempt 2: check PASS; 0 of 1 met; gate RETRY" in text
    assert "last answered pause" not in text  # the thread is paused


def test_std_ac19_a_real_stopped_thread_names_the_pause_that_was_answered_and_a_never_paused_one_says_none(
        repo: Path) -> None:
    paused_on_retries(repo, "T-1")
    assert stop(repo, "T-1", standin("claude", steps=[], judges=[])).exit_code is ExitCode.STOPPED
    doc = doc_of(repo, "T-1")
    assert doc["state"] == "stopped" and doc["last_pause"] == {"unit": "draft", "kind": "budget",
                                                               "reason": "retry_budget"}
    assert "last answered pause: draft, budget, reason retry_budget" in stop_document.to_text(doc)
    assert cli(repo, happy(), "run", "demo", "notes", "--task-id", "T-3")[0] == 0
    fin = doc_of(repo, "T-3")
    assert fin["last_pause"] is None and "last answered pause: none" in stop_document.to_text(fin)


# -- STD-AC20: no noise and no dead end -----------------------------------------------------------------------------


def test_std_ac20_a_criterion_the_judge_marked_not_applicable_is_counted_apart_in_a_real_run(repo: Path) -> None:
    import dataclasses

    from .fixtures.workflows import crit

    spec = two_step()
    draft = spec.units["draft"]
    units = {**spec.units, "draft": dataclasses.replace(draft, gate=dataclasses.replace(
        draft.gate, criteria=(crit("c1"), crit("c2"))))}
    spec = dataclasses.replace(spec, units=units)
    ex = standin("claude", steps=[DRAFT], judges=[judge(verdict_block("N/A", "UNVERIFIABLE"))])
    assert go(repo, ex, spec, task="T-1").exit_code is ExitCode.PAUSED
    doc = doc_of(repo, "T-1", spec)
    j = doc["attempt"]["judge"]
    assert j["not_applicable"] == 1 and [c["status"] for c in j["unmet"]] == ["UNVERIFIABLE"]
    assert "not applicable: 1" in stop_document.to_text(doc)


def test_std_ac20_a_gate_with_no_step_whose_check_left_output_gives_a_command_that_prints_it(repo: Path) -> None:
    from .test_run import MET, with_outcome_spec

    spec = with_outcome_spec("person")
    ex = standin("claude", steps=[DRAFT, REVIEW], judges=[judge(verdict_block("MET", "MET")), judge(MET)])
    assert go(repo, ex, spec, task="O-1").exit_code is ExitCode.PAUSED
    unit = doc_of(repo, "O-1", spec)["unit"]
    folder = run_dir(state_root_path(repo), "demo", "O-1") / "checks" / unit / "1"
    folder.mkdir(parents=True)
    (folder / "1.out").write_text("the full output\n")
    doc = doc_of(repo, "O-1", spec)
    assert doc["attempt"]["number"] is None
    cmd = doc["attempt"]["check"]["output"]
    assert cmd == f"tempergraph logs demo/O-1 --kind check --session {unit}"
    code, out, _ = cli(repo, None, *cmd.split()[1:])
    assert code == 0 and "the full output" in out


def test_std_ac20_a_pause_inside_a_childs_unit_names_no_other_checks_output(
        paused: tuple[Path, Any]) -> None:  # noqa: F811
    repo, _ = paused
    other = run_dir(state_root_path(repo), "deliver", "T-1") / "checks" / "work" / "1"
    other.mkdir(parents=True)
    (other / "1.out").write_text("another unit's output")  # a parent's unit of the same name
    doc = stop_document.fit(build(state_root_path(repo), parent(), "deliver/T-1", now=NOW))
    assert doc["unit"] == "setup/work"
    check = (doc["attempt"] or {}).get("check")
    assert check is None or check["output"] is None
    assert "another unit" not in stop_document.to_text(doc) and "--session work" not in stop_document.to_text(doc)


# -- STD-AC21: right, or says it cannot be built ----------------------------------------------------------------------


def test_std_ac21_a_stopped_thread_gives_the_unit_its_checkpoint_recorded_also_when_a_later_record_names_another(
        ) -> None:
    snap = Snapshot(exists=True, values={"run": {"stopped": {"reason": "budget", "unit": "draft"}}})
    recs = [started(), *attempt_records(unit="draft"), *attempt_records(unit="review", n=1), exited(5, "budget")]
    doc = made(status_row(state="stopped"), snap, recs)
    assert doc["unit"] == "draft"
    assert made(status_row(state="stopped"), None, recs)["unit"] == "review"  # no recorded stop: the newest record


def test_std_ac21_a_real_run_stopped_by_a_spent_budget_gives_the_unit_the_checkpoint_recorded(repo: Path) -> None:
    import dataclasses

    from tempergraph.observe.detail import _snapshot

    spec = two_step()
    units = dict(spec.units)
    units["draft"] = dataclasses.replace(units["draft"], gate=dataclasses.replace(units["draft"].gate,
                                                                                  on_budget_spent="stop"))
    spec = dataclasses.replace(spec, units=units)
    fail = verdict_block("UNMET")
    out = go(repo, standin("claude", steps=[DRAFT] * 3, judges=[judge(fail)] * 3), spec, task="T-1")
    assert out.exit_code is ExitCode.BUDGET_OR_INFRA
    recorded = _snapshot(state_root_path(repo), spec, "demo/T-1").values["run"]["stopped"]["unit"]
    assert doc_of(repo, "T-1", spec)["unit"] == recorded == "draft"


def test_std_ac21_a_thread_whose_checkpoint_cannot_be_read_is_reported_with_exit_1_and_no_traceback(
        repo: Path) -> None:
    paused_on_retries(repo, "T-1")
    db = engine_file.checkpoint_of(state_root_path(repo), "demo", "T-1")
    db.write_bytes(b"this is not a database" * 400)
    code, text, err = cli(repo, None, "why", "demo/T-1")
    assert code == int(ExitCode.INTERNAL) and "unreadable" in text and "no stop document" in text
    assert "Traceback" not in text + err and err == ""
    code, doc, err = cli(repo, None, "why", "demo/T-1", "--json")
    assert code == 1 and doc["state"] == "unreadable" and doc["error"] and list(doc)[0] == "schema_version"
    assert sqlite3  # the file is a store the engine cannot open


# -- STD-AC22: the size bound holds with the additions ---------------------------------------------------------------


def test_std_ac22_the_text_stays_within_the_bound_and_counts_what_it_leaves_out() -> None:
    recs = [started(), *attempt_records(n=1), *attempt_records(n=2), *attempt_records(n=3), judged(n=3)]
    recs += [rec("budget", 60 + i, unit="review", counter=f"c{i}", used=1, limit=2, cause="x" * 150) for i in range(20)]
    recs += [rec("gate", 90, unit="review", attempt=3, verdict="RETRY", token="RETRY", route_target="review.step")]
    recs += [exited(5, "retry_budget")]
    doc = stop_document.fit(made(status_row(state="stopped"), None, recs))
    text = stop_document.to_text(doc)
    assert len(text) <= stop_document.BOUND
    shown = len(doc["budgets"])
    assert shown + doc["left_out"].get("budgets", 0) == 20
    assert "left out: " in text.splitlines()[-1] and f"budgets {doc['left_out']['budgets']}" in text
    assert len(doc["events"]) == 6 and len(doc["attempt"]["earlier"]) == 2 and doc["left_out"]["events"] > 0
