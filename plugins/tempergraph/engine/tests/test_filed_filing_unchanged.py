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


def seen(host: MemoryCodeHost) -> list[Any]:
    return [(i["repo"], i["title"], i["state"], sorted(i["labels"])) for i in host.issues] + \
           [(c["number"], c["body"].count("seen")) for c in host.comments]


@pytest.mark.parametrize("with_fix", [False, True])
def test_ffr_ac7_a_finding_seen_after_a_fix_files_and_comments_as_with_none(  # FFR-AC7; AC 4
        repo: Path, monkeypatch: pytest.MonkeyPatch, with_fix: bool) -> None:
    root = repo / ".tempergraph"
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
    blocked_run(repo, "F-2", monkeypatch)  # the same finding again, after the fix: the open issue gets the comment
    second_thread(repo, "F-2")
    drain_once(host)
    second = rows_of(root, "F-2")
    assert [r["kind"] for r in second if r["kind"] != "loop_result"] == ["issue_commented"]
    assert len(host.issues) == 1
    # the same expectation holds with and without the record: one filed row, one comment row, one open issue
    assert [(r["kind"], r["fingerprint"]) for r in first if r["kind"] == "issue_filed"] == [("issue_filed", fp)]
    assert [(r["kind"], r["fingerprint"]) for r in second if r["kind"] == "issue_commented"] == [("issue_commented", fp)]
    assert [i["state"] for i in host.issues] == ["open"] and len(host.comments) == 1 and seen(host)
