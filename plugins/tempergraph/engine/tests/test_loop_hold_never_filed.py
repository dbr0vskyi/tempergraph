"""A finding of a never-filed cause is held whatever the count (HLF-AC5, AC 2)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

import pytest

from tempergraph.improve import filing, hold

from .test_filing import finding
from .test_loop_remedy_rules import DECLARED, START, checked, judged

NOW = datetime(2026, 12, 15, tzinfo=UTC)
AT = (NOW - timedelta(days=2)).isoformat(timespec="seconds")
NEVER = ("answer_overrode:check", "upstream_confirmed:draft", "retry_same_failure", "agent_decided", "pushback:draft",
         "pushback", "retry_passed_unchanged:retry_budget")


def seen(cause: str, runs: int, **kw: Any) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """A finding of `cause` and the findings of `runs - 1` other threads under distinct requests."""
    def one(n: int) -> dict[str, Any]:
        return finding(cause=cause, thread=f"demo/T-{n}", at=AT, request_digest=f"r{n}", fingerprint="fp-" + cause,
                       machine="m1", **kw)
    return one(1), [one(n) for n in range(2, runs + 1)]


def verdict(cause: str, runs: int, confidence: float = 0.9, records: Any = (), **kw: Any) -> Any:
    own, history = seen(cause, runs, **kw)
    c = filing.Candidate(finding=own, confidence=confidence, attributed=True, request_digest=own["request_digest"],
                         records=list(records), declared=DECLARED, threads_final=50)
    d = filing.decide(c, history, "team/notes", NOW)
    return d, hold.apply(d, history, {}, NOW)


@pytest.mark.parametrize("cause", NEVER)
def test_hlf_ac5_each_never_filed_cause_of_three_runs_is_held_never_filed(cause: str) -> None:  # HLF-AC5; AC 2
    d, held = verdict(cause, 3)
    assert d.action == "file"  # the loop's own rules would file it
    assert (held.action, held.reason) == ("record", "never_filed")


def test_hlf_ac5_a_pushback_of_one_run_attributed_at_0_9_is_never_filed_not_one_run() -> None:  # HLF-AC5; AC 2
    _, held = verdict("pushback", 1, 0.9)
    assert (held.action, held.reason) == ("record", "never_filed")


def test_hlf_ac5_budget_and_retry_findings_file_from_one_run_when_a_rule_holds() -> None:  # HLF-AC5; AC 2
    _, held = verdict("retries_spent", 1, records=[START, checked("a"), judged("b")])
    assert held.action == "file"
    _, held = verdict("loop_budget_spent", 1, records=[
        START, {"kind": "budget", "unit": "draft", "counter": "loops:draft", "used": 1, "limit": 1},
        judged("c1"), judged("c2")])
    assert held.action == "file"


def test_hlf_ac5_budget_and_retry_findings_that_meet_no_rule_are_never_filed_from_four_runs() -> None:  # HLF-AC5; AC 2
    for cause in ("retries_spent", "loop_budget_spent"):
        d, held = verdict(cause, 4, records=[START])
        assert d.action == "file"
        assert (held.action, held.reason) == ("record", "never_filed")


def test_hlf_ac5_a_retry_passed_unchanged_finding_of_another_detail_files_from_three_runs() -> None:  # HLF-AC5; AC 2
    d, held = verdict("retry_passed_unchanged:blocked", 3)
    assert d.action == "file" and held.action == "file"


def test_hlf_ac5_resume_no_progress_of_count_two_in_one_thread_is_held_one_run() -> None:  # HLF-AC5; AC 2
    own = finding(cause="resume_no_progress", side="engine", count=2, at=AT, fingerprint="fp-r")
    d = filing.decide(filing.Candidate(finding=own), [], "team/notes", NOW)
    assert (d.action, d.counted["count"]) == ("file", 2)
    held = hold.apply(d, [], {}, NOW)
    assert (held.action, held.reason, held.counted["runs"]) == ("record", "one_run", 1)
