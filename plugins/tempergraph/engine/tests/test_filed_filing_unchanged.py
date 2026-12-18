"""A recorded fix changes no filing result: a finding seen after it files, comments or is muted as with no record, and
the code host and the loop's `loop.jsonl` rows are the same (FFR-AC7; task lr1 AC 4)."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

from tempergraph.executors.standins import standin
from tempergraph.improve import child, fixes
from tempergraph.improve.codehost import MemoryCodeHost
from tempergraph.improve.record import read_findings

from .test_loop_child import blocked_run, judge_says, second_thread, tickets
from .test_run import registry

REPO = "team/notes"


def drain_once(host: MemoryCodeHost) -> None:
    (t,) = tickets()
    doc = json.loads(t.read_text())
    doc["issue_repository"] = REPO
    t.write_text(json.dumps(doc))
    child.drain(registry=registry(standin("claude", judges=[judge_says(0.9)])), host=lambda: host)


def rows_of(root: Path, task: str) -> list[dict[str, Any]]:
    """The thread's `loop.jsonl` rows that name a filing, with times and links dropped."""
    log = root / "runs" / "demo" / task / "loop.jsonl"
    rows = [json.loads(ln) for ln in log.read_text().splitlines() if ln.strip()]
    keep = ("kind", "op", "reason", "fingerprint")
    return [{k: r.get(k) for k in keep} for r in rows if r.get("kind") in ("issue_filed", "issue_commented", "loop_result")]


# what a second sighting does to the issue the first one filed, by the issue's state; the expected rows are what the
# filing does with no record, and the run with a record must give the same rows and the same host calls
BASELINE = {
    "open": {"close": None, "kinds": ["issue_commented"], "issues": [("open", None)], "comments": 1},
    "completed": {"close": "completed", "kinds": ["issue_filed"], "issues": [("closed", "completed"), ("open", None)],
                  "comments": 0},
    "muted": {"close": "not_planned", "kinds": [], "issues": [("closed", "not_planned")], "comments": 0},
}


@pytest.mark.parametrize("with_fix", [False, True])
@pytest.mark.parametrize("state", sorted(BASELINE))
def test_ffr_ac7_a_finding_seen_after_a_fix_files_and_comments_as_with_none(  # FFR-AC7; AC 4
        repo: Path, monkeypatch: pytest.MonkeyPatch, state: str, with_fix: bool) -> None:
    root = repo / ".tempergraph"
    want = BASELINE[state]
    host = MemoryCodeHost()
    blocked_run(repo, "F-1", monkeypatch)
    second_thread(repo, "F-1")
    (fp,) = {str(f["fingerprint"]) for f in read_findings(root, "demo", "F-1")}
    if with_fix:  # the record sits in the state root the filing reads, before the finding is filed
        _, added = fixes.record(root, fp, "a" * 40, None, datetime.now(UTC))
        assert added
    drain_once(host)
    first = rows_of(root, "F-1")
    assert [r["kind"] for r in first if r["kind"] != "loop_result"] == ["issue_filed"] and len(host.issues) == 1
    if want["close"]:
        host.close(REPO, host.issues[0]["number"], str(want["close"]), datetime.now(UTC).isoformat())
    blocked_run(repo, "F-2", monkeypatch)  # the same finding again, after the fix
    second_thread(repo, "F-2")
    drain_once(host)
    second = rows_of(root, "F-2")
    assert [r["kind"] for r in second if r["kind"] != "loop_result"] == want["kinds"]
    assert [(i["state"], i.get("state_reason")) for i in host.issues] == want["issues"]
    assert len(host.comments) == want["comments"]
    assert all(r["fingerprint"] == fp for r in first + second if r["kind"] != "loop_result")
