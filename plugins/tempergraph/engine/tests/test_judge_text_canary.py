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
from tempergraph.improve.record import read_findings
from tempergraph.run.runner import start
from tempergraph.store.layout import state_root_path

from .fixtures.workflows import two_step
from .test_cli import cli
from .test_judge_grades_kept import block, met
from .test_repeated_block_pause import review_spec
from .test_run import DRAFT, NO_SLEEP, REVIEW, judge, registry

CANARY = "canaryzq7"
WF = "demo"


def graded(row: dict[str, Any], *rest: dict[str, Any]) -> str:
    """A judge's answer whose first criterion, evidence, place, fix and summary hold the canary."""
    texts = {"evidence": f"{CANARY}-evidence", "place": f"{CANARY}.py:1", "fix": f"{CANARY}-fix"}
    return block([{**texts, **row}, *rest]).replace("one line", f"{CANARY}-summary")


def run(repo: Path, spec: Any, ex: Any, task: str) -> Any:
    """A real run under a request of its own, as the pattern rule counts requests."""
    return start(spec, task, {"request": f"Release notes of {task}"}, repo, registry(ex), NO_SLEEP)


def unread_pause(repo: Path, task: str = "T-1") -> list[dict[str, Any]]:
    """A real run that pauses for an unread place; the findings its exit wrote."""
    text = graded({"status": "PARTIAL", "unread": True})
    out = run(repo, two_step(), standin("claude", steps=[DRAFT], judges=[judge(text)] * 3), task)
    assert out.payload["reason"] == "unread_place", out.message
    return read_findings(state_root_path(repo), WF, task)


def repeated_pause(repo: Path, task: str) -> list[dict[str, Any]]:
    """A real run that pauses for a repeated block citing a file named by the canary; the findings its exit wrote."""
    text = graded({"status": "UNMET", "defect_in": "notes"}, met())

    def step(req: Any) -> Any:
        return REVIEW if req.session_key.startswith("review") else DRAFT

    def grade(req: Any) -> Any:
        return judge(text) if req.session_key.startswith("review") else judge()

    out = run(repo, review_spec(), standin("claude", steps=[step] * 6, judges=[grade] * 10), task)
    assert out.payload["reason"] == "block_repeat", out.message
    return read_findings(state_root_path(repo), WF, task)


def test_jff_ac7_no_canary_reaches_a_finding_an_issue_a_comment_or_a_report(repo: Path) -> None:
    """AC 8, JFF-AC7: a pause for an unread place and a repeat that cites a file named by the canary."""
    (repo / f"{CANARY}.py").write_text("x = 1\n", encoding="utf-8")
    for args in (["add", f"{CANARY}.py"], ["commit", "-q", "-m", "a file the judge cites"]):
        subprocess.run(["git", "-C", str(repo), *args], check=True)  # a run's workspace holds committed files only
    root = state_root_path(repo)
    unread, repeated = ("U-1", "U-2", "U-3"), ("P-1", "P-2", "P-3")  # three requests each, so the pattern rule files
    for task in unread:
        assert "judge_unread_place:c-file" in {f["cause"] for f in unread_pause(repo, task)}
    for task in repeated:
        (repeat,) = [f for f in repeated_pause(repo, task) if f["cause"] == "judge_repeated_block:c1"]
        assert repeat["repeat_facts"]["files"] == {"unchanged": 1}  # the cited file was read, its name is not held

    def friction_judge(req: Any) -> Any:
        return answer("```json\n{\"findings\": []}\n```", session_id="loop")

    def file_threads(threads: tuple[str, ...], own: str) -> tuple[MemoryCodeHost, list[Any]]:
        """The loop's child for threads of their own, with the repository the run worked in named `own`."""
        host, done = MemoryCodeHost(), []
        for task in threads:
            ticket: dict[str, Any] = {"ticket_id": f"w-{task}", "thread": f"{WF}/{task}", "workflow": WF,
                                      "task_id": task, "state_root": str(root), "issue_repository": "team/notes",
                                      "own_repository": own, "dry_run": False, "executor": "claude",
                                      "fingerprints": sorted({x["fingerprint"] for x in read_findings(root, WF, task)}),
                                      "lenses": {"friction": True, "outcome": False}}
            done.append(child.process(ticket, registry(standin("claude", judges=[friction_judge])), host))
        return host, done

    # JFF-B12, LRRP-B3, LRRP-B4: a path of `places` may show in a report to the run's own repository, never a text
    host, out = file_threads((unread[-1], repeated[-1]), "team/notes")
    other_host, other_out = file_threads((unread[-2], repeated[-2]), "someone/else")
    assert "judge_unread_place" in json.dumps(host.issues) and "judge_repeated_block" in json.dumps(host.issues)
    assert "judge_unread_place" in json.dumps(other_host.issues)
    for held in (host, other_host):
        text = json.dumps([held.issues, held.comments])
        assert not [w for w in (f"{CANARY}-evidence", f"{CANARY}-fix", f"{CANARY}-summary") if w in text]
    assert CANARY not in json.dumps([other_host.issues, other_host.comments, other_out])  # another repository: no path
    code, loop_text, err = cli(repo, None, "report", "--loop", "all")
    assert code == 0, err
    code, loop_json, err = cli(repo, None, "report", "--loop", "all", "--json")
    assert code == 0, err
    kept = [json.dumps(read_findings(root, WF, task)) for task in (*unread, *repeated)]
    seen = [*kept, json.dumps(other_host.issues), json.dumps(other_host.comments), json.dumps(other_out), str(loop_text),
            json.dumps(loop_json), json.dumps(proposals.clusters(root, WF))]
    assert not [s for s in seen if CANARY in s]
