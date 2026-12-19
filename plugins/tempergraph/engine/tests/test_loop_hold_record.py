"""A held finding is recorded with its reason, sent nowhere, and files once at the first later exit that meets the rule
(HLF-AC6, HLF-AC7)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from tempergraph.executors.standins import standin
from tempergraph.improve import child, filing, hold, record
from tempergraph.improve.codehost import MemoryCodeHost

from .test_answer_filing import seed
from .test_filing import finding
from .test_loop_child import judge_says, loop_rows
from .test_loop_remedy_rules import DECLARED
from .test_run import registry

CAUSE = "judge_blocked:c1"
FP = {"a": "aa00000000000001", "b": "aa00000000000002"}
NOW = datetime(2026, 12, 15, tzinfo=UTC)
AT = (NOW - timedelta(days=2)).isoformat(timespec="seconds")


def go(root: Path, host: MemoryCodeHost, n: int, cause: str = CAUSE, rows: int = 1, **ticket: Any) -> dict[str, Any]:
    t = {**seed(root, n, cause, rows=rows, side="engine" if cause == "resume_no_progress" else "workflow"), **ticket}
    return child.process(t, registry(standin("claude", judges=[judge_says(0.9)] * 2)), host)


def summary(root: Path, task: str) -> dict[str, Any]:
    return [r for r in loop_rows(root, task) if r["kind"] == "loop_summary"][0]


def test_hlf_ac6_held_findings_are_counted_by_reason_and_send_nothing(tmp_path: Path) -> None:  # HLF-AC6
    root, host = tmp_path / ".tempergraph", MemoryCodeHost()
    out = go(root, host, 1)
    assert [r["reason"] for r in out["results"]] == ["one_run"]
    assert summary(root, "F-1")["held_back"] == {"one_run": 1}
    assert len(record.read_findings(root, "demo", "F-1")) == 1
    out = go(root, host, 2, "answer_overrode:check")
    assert summary(root, "F-2")["held_back"] == {"never_filed": 1}
    assert not host.issues and not host.comments and not filing.Outbox.at(root).entries()


def test_hlf_ac6_a_dry_run_writes_nothing_for_a_held_finding(tmp_path: Path) -> None:  # HLF-AC6
    root, host = tmp_path / ".tempergraph", MemoryCodeHost()
    out = go(root, host, 1, dry_run=True)
    assert [r["reason"] for r in out["results"]] == ["one_run"]
    assert not host.issues and not host.comments and not filing.Outbox.at(root).entries()
    assert summary(root, "F-1")["held_back"] == {"one_run": 1}


def test_hlf_ac7_the_second_thread_files_the_third_comments_and_the_first_is_never_filed(tmp_path: Path) -> None:
    # HLF-AC7
    root, host = tmp_path / ".tempergraph", MemoryCodeHost()
    go(root, host, 1)
    out = go(root, host, 2)
    assert [r["op"] for r in out["results"]] == ["filed"] and len(host.issues) == 1
    out = go(root, host, 3)
    assert [r["op"] for r in out["results"]] == ["commented"] and len(host.issues) == 1
    assert not [r for r in loop_rows(root, "F-1") if r["kind"] in ("issue_filed", "issue_commented")]


def test_hlf_ac7_with_the_cap_reached_the_create_waits_in_the_outbox(tmp_path: Path) -> None:  # HLF-AC7
    root, host = tmp_path / ".tempergraph", MemoryCodeHost()
    go(root, host, 1, issue_cap=0)
    out = go(root, host, 2, issue_cap=0)
    assert [r["op"] for r in out["results"]] == ["capped"] and not host.issues
    assert len(filing.Outbox.at(root).entries()) == 1


def test_hlf_ac7_a_later_thread_whose_own_decision_is_below_count_leaves_the_earlier_one_held(tmp_path: Path) -> None:
    # HLF-AC7
    root, host = tmp_path / ".tempergraph", MemoryCodeHost()
    child.process(seed(root, 1, "resume_no_progress", count=2, side="engine"),
                  registry(standin("claude", judges=[judge_says(0.9)])), host)
    out = go(root, host, 2, "resume_no_progress")
    assert [r["reason"] for r in out["results"]] == ["below_count"] and not host.issues
    assert summary(root, "F-1")["held_back"] == {"one_run": 1}


def test_hlf_ac7_one_group_of_two_units_files_the_first_and_keeps_the_second_held(tmp_path: Path) -> None:
    # HLF-AC7
    def one(unit: str, thread: str) -> dict[str, Any]:
        return finding(cause=CAUSE, unit=unit, thread=thread, at=AT, fingerprint=FP[unit], request_digest=thread)

    earlier = one("a", "demo/T-0")
    decisions = []
    for f in (one("a", "demo/T-1"), one("b", "demo/T-1")):
        c = filing.Candidate(finding=f, confidence=0.9, attributed=True, request_digest=f["request_digest"],
                             threads_final=50, declared={**DECLARED, "units": ["a", "b"],
                                                                      "criteria": [*DECLARED["criteria"], "c-fixture"]})
        decisions.append(hold.apply(filing.decide(c, [earlier], "team/notes", NOW), [earlier], {}, NOW))
    assert [d.action for d in decisions] == ["file", "record"] and decisions[1].reason == "one_run"
    host = MemoryCodeHost()
    results = filing.file(decisions, host, filing.Outbox.at(tmp_path), now=NOW)
    assert [r["op"] for r in results].count("filed") == 1 and len(host.issues) == 1
    assert FP["a"] in str(host.issues[0]["body"]) and FP["b"] not in str(host.issues[0]["body"])


def test_hlf_ac6_an_exit_at_level_record_writes_autonomy_record_for_each_decision(tmp_path: Path) -> None:  # HLF-AC6
    root, host = tmp_path / ".tempergraph", MemoryCodeHost()
    out = go(root, host, 1, autonomy="record")
    assert [r["reason"] for r in out["results"]] == ["autonomy_record"] and not host.issues
