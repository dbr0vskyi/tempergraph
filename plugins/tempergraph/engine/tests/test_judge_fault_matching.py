"""A named judge-fault finding matches the issue of its pause's catch-all finding (JFF-AC6).

Against a fake code host; no live session, no real code host."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest

from tempergraph.executors.standins import answer, standin
from tempergraph.improve import causes, child, filing, record
from tempergraph.improve.codehost import LOOP_LABEL, MemoryCodeHost
from tempergraph.improve.record import read_findings, write_findings
from tempergraph.store.layout import state_root_path

from .test_run import registry

WF = "demo"
REPO = "team/notes"
CATCH_ALL = {"judge_unread_place": "escalation:unread_place", "judge_unverifiable": "gap_escalation",
             "judge_repeated_block": "escalation:block_repeat"}


def finding(task: str, cause: str, request: int, unit: str = "draft") -> dict[str, Any]:
    return {"kind": "finding", "thread": f"{WF}/{task}", "workflow": WF, "workflow_version": "v1", "machine": "m1",
            "segment_exit": 3, "unit": unit, "cause": cause, "class": "fault", "side": "workflow", "count": 1,
            "remedy": causes.cause_of(cause).remedy, "failed": [cause.partition(":")[2]] if ":" in cause else [],
            "request_digest": f"r{request}", "fingerprint": record.fingerprint("workflow", WF, cause, unit),
            "at": datetime.now(UTC).isoformat(timespec="seconds")}


def seeded(base: str, *, closed_days_ago: int | None = None) -> MemoryCodeHost:
    """A host holding the loop issue of the catch-all finding of `base`'s pause, open or closed as not planned."""
    f = finding("X", CATCH_ALL[base], 0)
    body = (f"<!-- {filing.marker(f['fingerprint'])} -->\n<!-- tempergraph:cause={filing.cause_key(f)} -->\n")
    host = MemoryCodeHost()
    host.issues.append({"repo": REPO, "number": 1, "title": "catch-all", "body": body, "labels": [LOOP_LABEL],
                        "state": "open", "url": f"https://example.test/{REPO}/issues/1",
                        "created_at": datetime.now(UTC).isoformat()})
    if closed_days_ago is not None:
        host.close(REPO, 1, "not_planned", (datetime.now(UTC) - timedelta(days=closed_days_ago)).isoformat())
    return host


def run_loop(repo: Path, host: MemoryCodeHost, base: str, dry_run: bool = False) -> list[dict[str, Any]]:
    root = state_root_path(repo)
    cause = f"{base}:c1"
    for n in range(1, 4):
        write_findings(root, WF, f"R-{n}", f"{WF}/R-{n}", [finding(f"R-{n}", cause, n)])
    lines = read_findings(root, WF, "R-3")
    ticket: dict[str, Any] = {"ticket_id": "w-R-3", "thread": f"{WF}/R-3", "workflow": WF, "task_id": "R-3",
                              "state_root": str(root), "issue_repository": REPO, "dry_run": dry_run,
                              "executor": "claude", "fingerprints": sorted({x["fingerprint"] for x in lines}),
                              "lenses": {"friction": True, "outcome": False}}

    def friction_judge(req: Any) -> Any:
        return answer("```json\n{\"findings\": []}\n```", session_id="loop")

    return child.process(ticket, registry(standin("claude", judges=[friction_judge])), host)["results"]


def test_jff_ac6_the_catch_all_finding_of_each_pause_reason_sits_beside_the_named_one() -> None:
    """JFF-AC6: the three pause reasons keep their catch-all causes."""
    recs = [{"kind": "judgement", "unit": "u", "item": None, "attempt": 1, "blockers": ["c1"],
             "statuses": [{"n": 1, "id": "c1", "status": "UNVERIFIABLE"}]}]
    for reason, base in (("unresolved_gap", "judge_unverifiable"), ("unread_place", "judge_unread_place"),
                         ("block_repeat", "judge_repeated_block")):
        pause = {"kind": "pause", "unit": "u", "item": None, "pause_kind": "escalation", "reason": reason,
                 "block_repeat": [{"criterion": "c1", "visits": [{"visit": 1}, {"visit": 2}]}]}
        found = {f["cause"] for f in causes.derive([*recs, pause])}
        assert CATCH_ALL[base] in found and f"{base}:c1" in found


@pytest.mark.parametrize("base", sorted(CATCH_ALL))
def test_jff_ac6_a_named_finding_comments_on_the_open_issue_of_its_catch_all(repo: Path, base: str) -> None:
    """AC 7, JFF-AC6: no second issue opens."""
    host = seeded(base)
    run_loop(repo, host, base)
    assert len(host.issues) == 1
    assert [c["number"] for c in host.comments] == [1]


def test_jff_ac6_a_named_finding_is_muted_by_the_catch_all_issue_closed_as_not_planned(repo: Path) -> None:
    """JFF-AC6: closed 10 days before, the finding is recorded muted with that issue's URL."""
    host = seeded("judge_unread_place", closed_days_ago=10)
    results = run_loop(repo, host, "judge_unread_place")
    assert len(host.issues) == 1 and not host.comments
    assert [r["op"] for r in results] == ["muted"]
    assert results[0]["url"] == f"https://example.test/{REPO}/issues/1"


def test_jff_ac6_with_no_catch_all_issue_the_named_finding_opens_one_with_its_own_lines(repo: Path) -> None:
    """JFF-AC6: its own fingerprint and cause lines are in the new issue."""
    host = MemoryCodeHost()
    run_loop(repo, host, "judge_unread_place")
    (issue,) = host.issues
    f = finding("R-3", "judge_unread_place:c1", 3)
    assert filing.marker(f["fingerprint"]) in issue["body"] and filing.cause_key(f) in issue["body"]


def test_jff_ac6_a_dry_run_decides_the_same(repo: Path) -> None:
    """JFF-AC6: the dry run says it would comment, and writes nothing."""
    host = seeded("judge_unread_place")
    results = run_loop(repo, host, "judge_unread_place", dry_run=True)
    assert len(host.issues) == 1 and not host.comments
    assert not any(r.get("op") == "would_file" for r in results)
    assert any(r.get("op") == "would_comment" for r in results)
