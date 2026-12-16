"""The loop records what trunk records: every failed id of the id form stays in the findings file and the cause
record, whether or not the workflow declares it. Restrictions apply where the report is built (FFD-B20, FFD-B17)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from tempergraph.improve import causes as causemod
from tempergraph.improve.record import read_findings

from .test_friction_replay import run_records_through_the_loop

UNDECLARED = "zq-undeclared-7"


def _records(*failed: str) -> list[dict[str, Any]]:
    return [{"kind": "unit_entered", "unit": "a"},
            {"kind": "check", "unit": "a", "result": "FAIL", "environmental": False, "failed": list(failed)},
            {"kind": "pause", "unit": "a", "pause_kind": "escalation", "reason": "check"}]


def test_ffd_ac21_a_failed_id_no_declaration_names_is_recorded_whole_and_equals_the_derived_cause(
        tmp_path: Path) -> None:  # FFD-AC21, AC 1
    recs = _records(UNDECLARED)
    found, got, host = run_records_through_the_loop(tmp_path, recs)
    derived = [c for c in causemod.derive(recs, [], (), starter={}) if c["cause"] == "check_fail:a"]
    assert derived and derived[0]["failed"] == [UNDECLARED]  # nothing cut
    assert found["check_fail:a"]["failed"] == derived[0]["failed"]
    wf = found["check_fail:a"]["workflow"]
    on_disk = [f for f in read_findings(tmp_path / ".tempergraph", wf, "R-1") if f["cause"] == "check_fail:a"]
    assert on_disk and on_disk[0]["failed"] == [UNDECLARED]


def test_ffd_ac17_a_finding_of_an_undeclared_id_is_filed_and_the_id_is_in_no_text(tmp_path: Path) -> None:
    # FFD-AC17, LRF-AC10, AC 1, AC 3
    found, got, host = run_records_through_the_loop(tmp_path, _records(UNDECLARED))
    assert got["check_fail:a"]["op"] == "filed"
    assert got["check_fail:a"].get("reason") != "no_failing_thing"
    assert len(host.issues) == 1
    issue = host.issues[0]
    assert UNDECLARED not in json.dumps([issue["title"], issue.get("labels"), issue["body"], host.comments])
    assert "not recorded" in issue["body"]


def test_ffd_ac21_a_declared_and_an_undeclared_id_are_both_kept_in_the_record(tmp_path: Path) -> None:
    # FFD-AC21, AC 1
    found, _, _ = run_records_through_the_loop(tmp_path, _records("c-file", UNDECLARED))
    both = [f for f in read_findings(tmp_path / ".tempergraph", found["check_fail:a"]["workflow"], "R-1")
            if f["cause"] == "check_fail:a"]  # CFF-B1: a finding for each id, each kept in the record
    assert sorted(i for f in both for i in f["failed"]) == sorted(["c-file", UNDECLARED])


def test_ffd_ac21_a_blocker_no_declaration_names_is_kept_by_a_spent_retry_budget_and_is_in_no_text(
        tmp_path: Path) -> None:  # FFD-AC21, FFD-AC17, LRF-AC10, AC 1, AC 3
    blocker = "zq-blocker-9"
    recs: list[dict[str, Any]] = [
        {"kind": "unit_entered", "unit": "c"},
        {"kind": "check", "unit": "c", "result": "FAIL", "environmental": False, "failed": ["c-file"]},
        {"kind": "judgement", "unit": "c", "blockers": [blocker]},
        {"kind": "pause", "unit": "c", "pause_kind": "budget", "reason": "retries"},
    ]
    found, got, host = run_records_through_the_loop(tmp_path, recs)
    assert found["retries_spent"]["failed"] == sorted(["c-file", blocker])
    # HLF-B5: the spent budget meets no rule of the remedy table, so it is held; the failed check's issue is filed
    assert (got["retries_spent"]["op"], got["retries_spent"]["reason"]) == ("recorded", "never_filed")
    assert host.issues
    texts = json.dumps([[i["title"], i.get("labels"), i["body"]] for i in host.issues] + [host.comments])
    assert blocker not in texts
