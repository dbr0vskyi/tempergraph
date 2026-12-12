"""One finding for each criterion id a failing check names (CFF-B1, CFF-AC1; AC 3 of task l4): every finding here is
made by a fixture run of the stand-in executor and read back from the thread's findings file."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from tempergraph.constants import ExitCode
from tempergraph.executors.standins import standin
from tempergraph.improve import causes
from tempergraph.improve.record import read_findings
from tempergraph.store.layout import state_root_path

from .test_filing_rule_from_runs import CANARY, DRAFT, REVIEW, checked_draft, failing_check_run, judge, run
from .test_gate_back import PASS, _state_file, fail, finding, plan  # noqa: F401


def check_findings(repo: Path, task: str = "T-1") -> list[dict[str, Any]]:
    lines = read_findings(state_root_path(repo), "demo", task)
    return sorted((x for x in lines if x["cause"] == "check_fail:draft"), key=lambda x: str(x.get("failed")))


def test_a_check_that_fails_two_ids_leaves_two_findings_of_count_one(repo: Path) -> None:
    # CFF-AC1, AC 3
    failing_check_run(repo)
    first, second = check_findings(repo)
    assert (first["failed"], second["failed"]) == (["c-x"], ["c-y"])
    assert (first["count"], second["count"]) == (1, 1)
    assert first["fingerprint"] != second["fingerprint"]
    assert first["unit"] == second["unit"] == "draft"
    assert CANARY not in str([first, second])


def test_two_findings_of_one_check_share_one_cause_key(repo: Path) -> None:
    # CFF-AC1, AC 3: the cause, hence the issue key, stays `check_fail:draft` for both
    failing_check_run(repo)
    found = check_findings(repo)
    assert {x["cause"] for x in found} == {"check_fail:draft"} and len(found) == 2


def test_a_second_check_that_fails_one_id_again_counts_two_and_one(repo: Path) -> None:
    # CFF-AC1, AC 3
    plan(fail(finding("c-x", CANARY), finding("c-y", CANARY)), fail(finding("c-x", CANARY)), PASS)
    ex = standin("claude", steps=[DRAFT, DRAFT, DRAFT, REVIEW], judges=[judge(), judge(), judge()])
    assert run(repo, checked_draft(), ex, "T-1").exit_code is ExitCode.FINISHED
    by_id = {x["failed"][0]: x for x in check_findings(repo)}
    assert (by_id["c-x"]["count"], by_id["c-y"]["count"]) == (2, 1)


def test_a_check_that_fails_one_id_leaves_one_finding_with_its_old_fingerprint(repo: Path) -> None:
    # CFF-AC1, AC 3: the id enters the fingerprint only when two or more ids are named
    plan(fail(finding("c-x", CANARY)), PASS)
    ex = standin("claude", steps=[DRAFT, DRAFT, REVIEW], judges=[judge(), judge()])
    assert run(repo, checked_draft(), ex, "T-1").exit_code is ExitCode.FINISHED
    (only,) = check_findings(repo)
    assert only["failed"] == ["c-x"] and only["count"] == 1 and "check_id" not in only
    side = only["side"]
    assert only["fingerprint"] == causes_fingerprint(side, only["cause"], only["unit"], only)


def causes_fingerprint(side: str, cause: str, unit: str, line: dict[str, Any]) -> str:
    from tempergraph.improve.record import fingerprint
    return fingerprint(side, str(line.get("workflow") or "demo"), cause, unit)


def test_a_check_that_names_no_id_leaves_one_finding(repo: Path) -> None:
    # CFF-AC1, AC 3
    plan(fail(), PASS)
    ex = standin("claude", steps=[DRAFT, DRAFT, REVIEW], judges=[judge(), judge()])
    assert run(repo, checked_draft(), ex, "T-1").exit_code is ExitCode.FINISHED
    (only,) = check_findings(repo)
    assert "failed" not in only and "check_id" not in only


def test_derive_gives_one_finding_for_each_failed_id() -> None:
    # CFF-AC1, AC 3
    recs = [{"kind": "check", "unit": "u", "result": "FAIL", "failed": ["a", "b"]},
            {"kind": "check", "unit": "u", "result": "FAIL", "failed": ["a"]}]
    got = {f["failed"][0]: f for f in causes.derive(recs) if f["cause"] == "check_fail:u"}
    assert (got["a"]["count"], got["b"]["count"]) == (2, 1)
    one = [f for f in causes.derive(recs[1:]) if f["cause"] == "check_fail:u"]
    assert len(one) == 1 and one[0]["failed"] == ["a"] and "check_id" not in one[0]
