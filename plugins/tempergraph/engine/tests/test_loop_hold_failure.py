"""A hold that raises holds each finding it could have held, files nothing and fails no run (HLF-AC11, HLF-AC12,
HLF-AC13; task f14, AC 1 to AC 3 and AC 9)."""

from __future__ import annotations

import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

import tempergraph.improve as improve_pkg
from tempergraph.executors.standins import standin
from tempergraph.improve import child, filing, held, hold, record
from tempergraph.improve.codehost import MemoryCodeHost

from .test_answer_filing import seed
from .test_loop_child import judge_says, loop_rows
from .test_run import registry

CAUSE = "judge_blocked:c1"
CANARY = "CANARY-hold-failure-7f3a"


def broken(monkeypatch: pytest.MonkeyPatch, message: str = "hold down") -> None:
    def boom(*a: Any, **k: Any) -> Any:
        raise RuntimeError(message)

    monkeypatch.setattr(hold, "apply", boom)


def go(root: Path, host: MemoryCodeHost, n: int, cause: str = CAUSE, **ticket: Any) -> dict[str, Any]:
    t = {**seed(root, n, cause), **ticket}
    return child.process(t, registry(standin("claude", judges=[judge_says(0.9)] * 2)), host)


def with_engine_fault(root: Path, t: dict[str, Any]) -> dict[str, Any]:
    """The ticket also carries one outcome-lens engine fault (HLF-B2), which the hold never holds."""
    fp = record.fingerprint("engine", "demo", "outcome_fault", "outcome")
    row = {"kind": "finding", "thread": t["thread"], "workflow": "demo", "unit": "outcome", "lens": "outcome",
           "cause": "outcome_fault", "class": "fault", "side": "engine", "count": 1, "remedy": "r", "fingerprint": fp,
           "at": datetime.now(UTC).isoformat(timespec="seconds"), "request_digest": "r-o", "machine": "m"}
    record.append_findings(root, "demo", t["task_id"], t["thread"], [row])
    return {**t, "fingerprints": [*t["fingerprints"], fp], "lenses": {"friction": True, "outcome": True},
            "outcome_calibrated": True}


def rows_text(root: Path, task: str) -> str:
    return child.loop_log(root, "demo", task).read_text()


def test_hlf_ac11_a_failing_hold_holds_each_finding_it_could_have_held(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # HLF-AC11; AC 1
    root, host = tmp_path / ".tempergraph", MemoryCodeHost()
    t = with_engine_fault(root, seed(root, 1, CAUSE))
    broken(monkeypatch)
    out = child.process(t, registry(standin("claude", judges=[judge_says(0.9)] * 2)), host)
    assert sorted(r["op"] for r in out["results"]) == ["filed", "recorded"]
    held_rows = [r for r in loop_rows(root, "F-1") if r["kind"] == "loop_result" and r.get("reason") == "hold_unavailable"]
    assert len(held_rows) == 1 and "runs" not in held_rows[0]
    assert len(host.issues) == 1  # only the engine fault opened an issue (HLF-B2)
    assert "outcome_fault" in str(host.issues[0]["title"] + host.issues[0]["body"])
    assert not host.comments and not filing.Outbox.at(root).entries()
    summary = [r for r in loop_rows(root, "F-1") if r["kind"] == "loop_summary"][0]
    assert summary["held_back"] == {"hold_unavailable": 1}


def test_hlf_ac11_a_finding_with_an_open_issue_is_held_not_commented(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # HLF-AC11; AC 1
    root, host = tmp_path / ".tempergraph", MemoryCodeHost()
    go(root, host, 1)
    out = go(root, host, 2)
    assert [r["op"] for r in out["results"]] == ["filed"] and len(host.issues) == 1
    broken(monkeypatch)
    out = go(root, host, 3)
    assert [r.get("reason") for r in out["results"]] == ["hold_unavailable"]
    assert not host.comments and len(host.issues) == 1 and not filing.Outbox.at(root).entries()


def test_hlf_ac11_a_dry_run_with_a_failing_hold_drafts_and_would_write_nothing(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # HLF-AC11; AC 1
    root, host = tmp_path / ".tempergraph", MemoryCodeHost()
    go(root, host, 1)
    broken(monkeypatch)
    out = go(root, host, 2, dry_run=True)
    assert [(r["op"], r.get("reason")) for r in out["results"]] == [("recorded", "hold_unavailable")]
    assert not host.issues and not host.comments and not filing.Outbox.at(root).entries()


def test_hlf_ac12_a_failing_hold_fails_no_run_and_records_no_error_text(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # HLF-AC12; AC 2, AC 9
    root, host = tmp_path / ".tempergraph", MemoryCodeHost()
    broken(monkeypatch, f"{CANARY} in the error")
    out = go(root, host, 1)
    assert out["results"]  # the child ends as it ends today
    assert len(record.read_findings(root, "demo", "F-1")) == 1
    log = rows_text(root, "F-1")
    assert CANARY not in log and "hold down" not in log
    # LOP-AC5: the proposal step says why it drafted nothing; no filing step is skipped
    assert {r.get("step") for r in loop_rows(root, "F-1") if r["kind"] == "loop_skipped"} <= {"propose"}
    assert CANARY not in str(host.issues) + str(host.comments) + str(filing.Outbox.at(root).entries())
    assert CANARY not in held.text(held.listing([root]))
    out = go(root, host, 2, autonomy="record")  # at the level `record` the decisions stay as they were
    assert [r["reason"] for r in out["results"]] == ["autonomy_record"]
    assert "hold_unavailable" not in rows_text(root, "F-2")


def test_hlf_ac15_a_dry_run_marks_its_recorded_row_and_a_filing_does_not(tmp_path: Path) -> None:  # HLF-AC15
    root, host = tmp_path / ".tempergraph", MemoryCodeHost()
    go(root, host, 1, dry_run=True)
    go(root, host, 2, "judge_blocked:c9")
    dry = [r for r in loop_rows(root, "F-1") if r["kind"] == "loop_result" and r.get("op") == "recorded"]
    plain = [r for r in loop_rows(root, "F-2") if r["kind"] == "loop_result" and r.get("op") == "recorded"]
    assert dry and all(r.get("dry_run") is True and r["reason"] == "one_run" for r in dry)
    assert plain and all("dry_run" not in r for r in plain)


def test_hlf_ac13_a_finding_held_unavailable_is_decided_again_once(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # HLF-AC13; AC 3
    root, host = tmp_path / ".tempergraph", MemoryCodeHost()
    with monkeypatch.context() as m:
        broken(m)
        go(root, host, 1)
    assert not host.issues
    out = go(root, host, 1)  # the same thread, a working hold, no rule: one run saw it
    assert [r["reason"] for r in out["results"]] == ["one_run"] and not host.issues
    out = go(root, host, 2)
    assert [r["op"] for r in out["results"]] == ["filed"] and len(host.issues) == 1
    out = go(root, host, 3)
    assert [r["op"] for r in out["results"]] == ["commented"] and len(host.issues) == 1
    assert not [r for r in loop_rows(root, "F-1") if r["kind"] in ("issue_filed", "issue_commented")]


def test_hlf_ac11_a_hold_that_cannot_be_imported_or_converted_still_files_nothing(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # HLF-AC11; AC 1 (landing review: fail closed twice)
    root, host = tmp_path / "import" / ".tempergraph", MemoryCodeHost()
    with monkeypatch.context() as m:
        m.delattr(improve_pkg, "hold")
        m.setitem(sys.modules, "tempergraph.improve.hold", None)  # `from tempergraph.improve import hold` fails
        out = go(root, host, 1)
    assert [(r["op"], r.get("reason")) for r in out["results"]] == [("recorded", "hold_unavailable")]
    assert not host.issues and not host.comments and not filing.Outbox.at(root).entries()
    root = tmp_path / "convert" / ".tempergraph"

    def boom(*a: Any, **k: Any) -> Any:
        raise RuntimeError("down")

    monkeypatch.setattr(hold, "apply", boom)
    monkeypatch.setattr(filing, "unavailable", boom)  # even the conversion fails: what would file does not go on
    out = go(root, host, 1)
    assert not host.issues and not host.comments and not filing.Outbox.at(root).entries()
    assert not [r for r in out["results"] if r["op"] in ("filed", "commented", "queued")]
