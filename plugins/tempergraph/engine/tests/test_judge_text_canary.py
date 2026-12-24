"""No text a judge wrote leaves the state root in a finding, an issue, a comment or a report (JFF-AC7).

A canary word is planted in each text of a scripted judge; a fake code host stands in for the code host."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

from tempergraph.executors.standins import answer, standin
from tempergraph.improve import child, proposals
from tempergraph.improve.codehost import MemoryCodeHost
from tempergraph.improve.record import read_findings, write_findings
from tempergraph.store.layout import state_root_path

from .fixtures.workflows import two_step
from .test_cli import cli
from .test_judge_grades_kept import block, met
from .test_repeated_block_pause import review_spec
from .test_run import DRAFT, REVIEW, go, judge, registry

CANARY = "canaryzq7"
WF = "demo"


def graded(row: dict[str, Any], *rest: dict[str, Any]) -> str:
    """A judge's answer whose first criterion, evidence, place, fix and summary hold the canary."""
    texts = {"evidence": f"{CANARY}-evidence", "place": f"{CANARY}.py:1", "fix": f"{CANARY}-fix"}
    return block([{**texts, **row}, *rest]).replace("one line", f"{CANARY}-summary")


def unread_pause(repo: Path) -> list[dict[str, Any]]:
    """A real run that pauses for an unread place; the findings its exit wrote."""
    text = graded({"status": "PARTIAL", "unread": True})
    out = go(repo, standin("claude", steps=[DRAFT], judges=[judge(text)] * 3), two_step())
    assert out.payload["reason"] == "unread_place", out.message
    return read_findings(state_root_path(repo), WF, "T-1")


def repeated_pause(repo: Path) -> list[dict[str, Any]]:
    """A real run that pauses for a repeated block citing a file named by the canary; the findings its exit wrote."""
    text = graded({"status": "UNMET", "defect_in": "notes"}, met())

    def step(req: Any) -> Any:
        return REVIEW if req.session_key.startswith("review") else DRAFT

    def grade(req: Any) -> Any:
        return judge(text) if req.session_key.startswith("review") else judge()

    out = go(repo, standin("claude", steps=[step] * 6, judges=[grade] * 10), review_spec(), task="T-2")
    assert out.payload["reason"] == "block_repeat", out.message
    return read_findings(state_root_path(repo), WF, "T-2")


def test_jff_ac7_no_canary_reaches_a_finding_an_issue_a_comment_or_a_report(repo: Path) -> None:
    """AC 8, JFF-AC7: a pause for an unread place and a repeat that cites a file named by the canary."""
    (repo / f"{CANARY}.py").write_text("x = 1\n", encoding="utf-8")
    for args in (["add", f"{CANARY}.py"], ["commit", "-q", "-m", "a file the judge cites"]):
        subprocess.run(["git", "-C", str(repo), *args], check=True)  # a run's workspace holds committed files only
    root = state_root_path(repo)
    unread = unread_pause(repo)
    repeated = repeated_pause(repo)
    assert "judge_unread_place:c-file" in {f["cause"] for f in unread}
    (repeat,) = [f for f in repeated if f["cause"] == "judge_repeated_block:c1"]
    assert repeat["repeat_facts"]["files"] == {"unchanged": 1}  # the cited file was read, its name is not held

    for n in range(1, 4):  # the run's own findings under three requests, so the pattern rule files
        lines = [{**f, "thread": f"{WF}/R-{n}", "request_digest": f"r{n}"} for f in unread]
        write_findings(root, WF, f"R-{n}", f"{WF}/R-{n}", lines)
    ticket: dict[str, Any] = {"ticket_id": "w-R-3", "thread": f"{WF}/R-3", "workflow": WF, "task_id": "R-3",
                              "state_root": str(root), "issue_repository": "team/notes", "dry_run": False,
                              "executor": "claude",
                              "fingerprints": sorted({x["fingerprint"] for x in read_findings(root, WF, "R-3")}),
                              "lenses": {"friction": True, "outcome": False}}
    host = MemoryCodeHost()

    def friction_judge(req: Any) -> Any:
        return answer("```json\n{\"findings\": []}\n```", session_id="loop")

    out = child.process(ticket, registry(standin("claude", judges=[friction_judge])), host)
    assert "judge_unread_place" in json.dumps(host.issues)
    code, loop_text, err = cli(repo, None, "report", "--loop", "all")
    assert code == 0, err
    code, loop_json, err = cli(repo, None, "report", "--loop", "all", "--json")
    assert code == 0, err
    kept = [json.dumps(read_findings(root, WF, task)) for task in ("T-1", "T-2", "R-1", "R-2", "R-3")]
    seen = [*kept, json.dumps(host.issues), json.dumps(host.comments), json.dumps(out), str(loop_text),
            json.dumps(loop_json), json.dumps(proposals.clusters(root, WF))]
    assert not [s for s in seen if CANARY in s]
