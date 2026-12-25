"""The report of a defect record's finding names no check or judge that failed it (LRF-B24, LRF-B13, LRF-B15)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from tempergraph.improve import filing
from tempergraph.improve.codehost import MemoryCodeHost
from tempergraph.improve.filing import Candidate, Outbox, decide

from .test_filing import finding
from .test_loop_issues import NOW, REPO, section

RECORDS: list[dict[str, Any]] = [
    {"kind": "run_started", "ts": "2026-11-25T04:00:00+00:00", "engine_version": "0.3.0", "workflow_version": "v1"},
    {"kind": "agent_run", "ts": "2026-11-25T04:01:00+00:00", "unit": "draft", "executor": "claude", "ok": True},
    {"kind": "run_exit", "ts": "2026-11-25T04:02:00+00:00", "exit_code": 0, "reason": "done",
     "cost_so_far": {"reported": 1.25, "estimated": 0.5, "completeness": "estimated"}},
]
DECLARED = {"workflow": "demo", "units": ["draft"], "criteria": ["cites-sources"]}


def test_lrf_ac13_a_defect_report_names_the_criterion_and_no_judge_or_check(tmp_path: Path) -> None:  # LRF-AC13
    c = Candidate(finding=finding(fingerprint="ab12cd34ef56ab78", thread="demo/T-9", unit="draft",
                                  cause="defect:judge_missed:cites-sources", failed=[], writer="engine"),
                  confidence=0.9, attributed=True, records=RECORDS, declared=DECLARED, lens="defect")
    host = MemoryCodeHost()
    filing.file([decide(c, [], REPO)], host, Outbox.at(tmp_path), now=NOW)
    (issue,) = host.issues
    body = issue["body"]
    requirement = next(ln for ln in section(body, "## Summary").splitlines() if ln.startswith("**Against which requirement**"))
    assert "cites-sources" in requirement and "not recorded" not in requirement
    assert "Blocked by" not in body and "Failed by a check" not in body
    cost = next(ln for ln in section(body, "## Summary").splitlines() if ln.startswith("**What it cost**"))
    assert "1.25" in cost and "0.5" in cost and "USD" in cost and "reported" in cost and "estimated" in cost
    assert "{" not in cost and "{" not in section(body, "## Run")
    assert "1.25" in section(body, "## Run")
