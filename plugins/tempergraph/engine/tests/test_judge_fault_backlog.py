"""A cluster of repeated blocks shows the sums of their facts (JFF-AC5)."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from tempergraph.improve import proposals, record
from tempergraph.improve.record import write_findings

WF = "demo"


def finding(task: str, cause: str, facts: dict[str, Any] | None) -> dict[str, Any]:
    return {"kind": "finding", "thread": f"{WF}/{task}", "workflow": WF, "side": "workflow", "unit": "g",
            "cause": cause, "class": "fault", "count": 1, "failed": [cause.split(":")[1]], "machine": "m",
            "request_digest": task, "fingerprint": record.fingerprint("workflow", WF, cause, "g"),
            "at": datetime.now(UTC).isoformat(timespec="seconds"), **({"repeat_facts": facts} if facts else {})}


def test_jff_ac5_a_cluster_holds_the_sums_of_its_findings_facts_and_another_cause_holds_none(tmp_path: Path) -> None:
    """AC 6, JFF-AC5: two findings of one cluster sum their counts; a cluster of another cause holds no `repeat_facts`."""
    block = "judge_repeated_block:c1"
    write_findings(tmp_path, WF, "R-1", f"{WF}/R-1", [
        finding("R-1", block, {"text": {"same": 2}, "files": {"changed": 1}, "answers": {"request": 2}}),
        finding("R-1", "judge_unread_place:c1", None)])
    write_findings(tmp_path, WF, "R-2", f"{WF}/R-2", [
        finding("R-2", block, {"text": {"same": 1, "different": 1}, "files": {"not recorded": 1},
                               "answers": {"request": 1, "not answered": 1}})])
    got = {c["cause"]: c for c in proposals.clusters(tmp_path, WF)}
    assert got[block]["repeat_facts"] == {
        "text": {"same": 3, "different": 1}, "files": {"changed": 1, "not recorded": 1},
        "answers": {"request": 3, "not answered": 1}}
    assert "repeat_facts" not in got["judge_unread_place:c1"]
