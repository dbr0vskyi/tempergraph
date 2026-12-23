"""No text a judge wrote leaves the state root in a finding, an issue, a comment or a report (JFF-AC7).

A canary word is planted in each text of a scripted judge; a fake code host stands in for the code host."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from tempergraph.constants import ExitCode
from tempergraph.executors.standins import answer, standin
from tempergraph.improve import causes, child, proposals, record
from tempergraph.improve.codehost import MemoryCodeHost
from tempergraph.improve.record import read_findings, write_findings
from tempergraph.store.layout import run_dir, state_root_path

from .fixtures.workflows import two_step
from .test_cli import cli
from .test_judge_grades_kept import block
from .test_run import DRAFT, go, judge

CANARY = "canaryzq7"
WF = "demo"


def paused_run(repo: Path) -> list[dict[str, Any]]:
    """A real run whose scripted judge puts the canary in evidence, place, fix and summary, and whose gate pauses."""
    text = block([{"status": "UNVERIFIABLE", "evidence": f"{CANARY}-evidence", "place": f"{CANARY}-file.md:1",
                   "fix": f"{CANARY}-fix", "unread": True}], gap=True, gap_unread=True)
    text = text.replace("one line", f"{CANARY}-summary")
    out = go(repo, standin("claude", steps=[DRAFT], judges=[judge(text)] * 3), two_step())
    assert out.exit_code is ExitCode.PAUSED, out.message
    log = run_dir(state_root_path(repo), WF, "T-1") / "run.jsonl"
    return [json.loads(ln) for ln in log.read_text(encoding="utf-8").splitlines() if ln.strip()]


def test_jff_ac7_no_canary_reaches_a_finding_an_issue_a_comment_or_a_report(repo: Path) -> None:
    """AC 8, JFF-AC7: a pause for an unread place and a repeat that cites a file named by the canary."""
    records = paused_run(repo)
    found = causes.derive(records)
    assert found
    root = state_root_path(repo)
    for n in range(1, 4):  # three requests, so the pattern rule files
        lines = [{**f, "kind": "finding", "thread": f"{WF}/R-{n}", "workflow": WF, "workflow_version": "v1",
                  "machine": "m1", "segment_exit": 3, "request_digest": f"r{n}",
                  "side": causes.cause_of(f["cause"]).side, "class": causes.cause_of(f["cause"]).klass,
                  "remedy": causes.cause_of(f["cause"]).remedy,
                  "fingerprint": record.fingerprint(causes.cause_of(f["cause"]).side, WF, f["cause"], f["unit"]),
                  "at": "2026-12-01T00:00:00+00:00"} for f in found]
        write_findings(root, WF, f"R-{n}", f"{WF}/R-{n}", lines)
    repeat = {"kind": "finding", "thread": f"{WF}/R-9", "workflow": WF, "side": "workflow", "unit": "g",
              "cause": "judge_repeated_block:c1", "class": "fault", "count": 1, "failed": ["c1"], "machine": "m",
              "request_digest": "r9", "fingerprint": record.fingerprint("workflow", WF, "judge_repeated_block:c1", "g"),
              "at": "2026-12-01T00:00:00+00:00",
              "repeat_facts": {"text": {"same": 1}, "files": {"changed": 1}, "answers": {"not given": 1}}}
    write_findings(root, WF, "R-9", f"{WF}/R-9", [repeat])
    kept = [json.dumps(read_findings(root, WF, f"R-{n}")) for n in (1, 2, 3, 9)]
    ticket: dict[str, Any] = {"ticket_id": "w-R-3", "thread": f"{WF}/R-3", "workflow": WF, "task_id": "R-3",
                              "state_root": str(root), "issue_repository": "team/notes", "dry_run": False,
                              "executor": "claude",
                              "fingerprints": sorted({x["fingerprint"] for x in read_findings(root, WF, "R-3")}),
                              "lenses": {"friction": True, "outcome": False}}
    host = MemoryCodeHost()

    def friction_judge(req: Any) -> Any:
        return answer("```json\n{\"findings\": []}\n```", session_id="loop")

    from .test_run import registry
    out = child.process(ticket, registry(standin("claude", judges=[friction_judge])), host)
    code, loop_text, err = cli(repo, None, "report", "--loop", "all")
    assert code == 0, err
    code, loop_json, err = cli(repo, None, "report", "--loop", "all", "--json")
    assert code == 0, err
    clusters = json.dumps(proposals.clusters(root, WF))
    seen = [*kept, json.dumps(host.issues), json.dumps(host.comments), json.dumps(out), str(loop_text),
            json.dumps(loop_json), clusters]
    assert not [s for s in seen if CANARY in s]
    assert set(repeat["repeat_facts"]["files"]) <= {"changed", "unchanged", "not recorded"}
