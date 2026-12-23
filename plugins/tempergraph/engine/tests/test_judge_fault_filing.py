"""A judge-fault finding is decided by the pattern rule alone (JFF-AC3).

Against a fake code host and a stand-in friction judge; no live session, no real code host."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from tempergraph.executors.standins import answer, standin
from tempergraph.improve import causes, child, record
from tempergraph.improve.codehost import MemoryCodeHost
from tempergraph.improve.record import findings_path, read_findings, write_findings
from tempergraph.store.layout import state_root_path

from .test_run import registry

WF = "demo"


def line(task: str, crit: str, request: int, unit: str = "draft") -> dict[str, Any]:
    cause = f"judge_unread_place:{crit}"
    return {"kind": "finding", "thread": f"{WF}/{task}", "workflow": WF, "workflow_version": "v1", "machine": "m1",
            "segment_exit": 3, "unit": unit, "cause": cause, "class": "fault", "side": "workflow", "count": 1,
            "remedy": causes.cause_of(cause).remedy, "failed": [crit], "request_digest": f"r{request}",
            "fingerprint": record.fingerprint("workflow", WF, cause, unit),
            "at": datetime.now(UTC).isoformat(timespec="seconds")}


def run_loop(repo: Path, runs: int, crits: tuple[str, ...], cap: int | None = None,
             ) -> tuple[list[dict[str, Any]], MemoryCodeHost, list[str]]:
    """`runs` threads each record one finding for each criterion; the loop child reads the last thread's exit."""
    root = state_root_path(repo)
    for n in range(1, runs + 1):
        write_findings(root, WF, f"R-{n}", f"{WF}/R-{n}", [line(f"R-{n}", c, n) for c in crits])
    task = f"R-{runs}"
    lines = read_findings(root, WF, task)
    asked: list[str] = []

    def friction_judge(req: Any) -> Any:  # would answer `not attributed` for everything it is asked
        asked.append(req.prompt)
        return answer("```json\n{\"findings\": []}\n```", session_id="loop")

    ticket: dict[str, Any] = {"ticket_id": f"w-{task}", "thread": f"{WF}/{task}", "workflow": WF, "task_id": task,
                              "state_root": str(root), "issue_repository": "team/notes", "dry_run": False,
                              "executor": "claude", "fingerprints": sorted({x["fingerprint"] for x in lines}),
                              "lenses": {"friction": True, "outcome": False},
                              **({"issue_cap": cap} if cap is not None else {})}
    host = MemoryCodeHost()
    out = child.process(ticket, registry(standin("claude", judges=[friction_judge])), host)
    assert findings_path(root, WF, task).is_file()
    return out["results"], host, asked


def test_jff_ac3_three_runs_under_three_requests_file_one_issue_with_no_judge_asked(repo: Path) -> None:
    """AC 9, JFF-AC3: three runs file one issue and the friction judge is asked nothing."""
    results, host, asked = run_loop(repo, 3, ("c1",))
    assert len(host.issues) == 1
    assert asked == []  # no friction judge session, so its prompt lists none of these findings
    assert [r["op"] for r in results] == ["filed"]


def test_jff_ac3_two_runs_file_none_and_are_recorded_below_count(repo: Path) -> None:
    """JFF-AC3: the same findings of two runs file none."""
    results, host, asked = run_loop(repo, 2, ("c1",))
    assert not host.issues and asked == []
    assert [(r["op"], r["reason"]) for r in results] == [("recorded", "below_count")]


def test_jff_ac3_findings_of_five_criteria_file_no_more_than_the_daily_cap(repo: Path) -> None:
    """JFF-AC3, ICAP-B3: five criteria that pass the rule, a cap of two."""
    results, host, asked = run_loop(repo, 3, ("c1", "c2", "c3", "c4", "c5"), cap=2)
    assert len(host.issues) <= 2 and asked == []
    assert sum(1 for r in results if r["op"] == "capped") >= 1
