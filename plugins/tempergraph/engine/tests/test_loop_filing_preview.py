"""The preview of the filing of stored findings (PVW-AC1 to PVW-AC5; task dc1 AC 10).

Every test drives the verb `improve preview` over a scratch state root and a memory code host that records its writes;
the numbers are compared with those of a real filing of the same findings.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest

from tempergraph.cli import improve as cli_improve
from tempergraph.executors.standins import standin
from tempergraph.improve import child, filing, record
from tempergraph.improve.codehost import LOOP_LABEL, MemoryCodeHost
from tempergraph.store.layout import state_root_path

from .test_loop_report_reads import run
from .test_run import registry

REPO = "acme/notes"


@dataclass(kw_only=True)
class RecordingHost(MemoryCodeHost):
    """A memory code host that notes every write request it is sent."""

    writes: list[str] = field(default_factory=list)

    def create(self, repo: str, title: str, body: str, labels: list[str]) -> str:
        self.writes.append("create")
        return super().create(repo, title, body, labels)

    def comment(self, repo: str, number: int, body: str) -> str:
        self.writes.append("comment")
        return super().comment(repo, number, body)

    def edit_comment(self, repo: str, number: int, comment_id: int, body: str) -> None:
        self.writes.append("edit_comment")
        super().edit_comment(repo, number, comment_id, body)

    def reopen(self, repo: str, number: int) -> None:
        self.writes.append("reopen")
        super().reopen(repo, number)


def at(minutes: float = 0) -> str:
    return (datetime.now(UTC) - timedelta(minutes=minutes)).isoformat(timespec="seconds")


def finding(task: str, cause: str, *, unit: str = "draft", failed: tuple[str, ...] = ("c-file",),
            events: list[int] | None = None, minutes: float = 30) -> dict[str, Any]:
    return {"kind": "finding", "thread": f"demo/{task}", "workflow": "demo", "workflow_version": "v1", "machine": "m1",
            "unit": unit, "cause": cause, "class": "fault", "side": "workflow", "lens": "defect", "count": 1,
            "remedy": "r", "fingerprint": record.fingerprint("workflow", "demo", cause, unit), "at": at(minutes),
            "failed": list(failed), **({"events": events} if events is not None else {})}


def store(root: Path, task: str, lines: list[dict[str, Any]]) -> None:
    record.write_findings(root, "demo", task, f"demo/{task}", lines)


def seed(host: MemoryCodeHost, f: dict[str, Any], *, closed: str | None = None, plain_only: bool = False) -> int:
    """An issue of the loop that holds the finding's fingerprint and cause lines (the plain line alone with `plain_only`)."""
    key = filing.cause_key({**f, "failed": []}) if plain_only else filing.cause_key(f)
    body = ("" if plain_only else f"<!-- {filing.marker(f['fingerprint'])} -->\n") + f"<!-- tempergraph:cause={key} -->\n"
    n = len(host.issues) + 1
    host.issues.append({"repo": REPO, "number": n, "title": "old", "body": body, "labels": [LOOP_LABEL], "state": "open",
                        "url": f"https://example.test/{REPO}/issues/{n}", "created_at": datetime.now(UTC).isoformat()})
    if closed:
        host.close(REPO, n, closed, (datetime.now(UTC) - timedelta(days=5)).isoformat())
    return n


def snapshot(root: Path) -> dict[str, bytes]:
    return {str(p.relative_to(root)): p.read_bytes() for p in sorted(root.rglob("*")) if p.is_file()}


def preview(repo: Path, host: MemoryCodeHost, monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    monkeypatch.setattr(cli_improve, "_host", lambda: host)
    code, out, err = run(repo, "improve", "preview", "--json")
    assert code == 0, err
    got = json.loads(out)
    assert isinstance(got, dict)
    return got


def real_filing(root: Path, host: MemoryCodeHost, tasks: list[str]) -> None:
    """What an exit of each thread files, in the order given, against `host` (the loop child, no model session)."""
    for task in tasks:
        lines = record.read_findings(root, "demo", task)
        child.process({"ticket_id": f"t-{task}", "thread": f"demo/{task}", "workflow": "demo", "task_id": task,
                       "state_root": str(root), "issue_repository": REPO, "dry_run": False, "executor": "claude",
                       "fingerprints": sorted({x["fingerprint"] for x in lines}),
                       "lenses": {"friction": False, "defect": True}},
                      registry(standin("claude")), host)


def two_threads(root: Path) -> None:
    for task, minutes in (("T-1", 60), ("T-2", 30)):
        store(root, task, [finding(task, "retry_burst", minutes=minutes), finding(task, "idle_burn", minutes=minutes)])


def cause_rows(got: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {r["cause"]: r for r in got["causes"]}


def test_pvw_ac1_pvw_ac5_the_counts_equal_a_filing_and_the_second_count_leaves_out_the_loops_issues(
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # PVW-AC1, PVW-AC5; AC 10
    root = state_root_path(repo)
    two_threads(root)
    unread = root / "runs" / "demo" / "T-3"
    unread.mkdir(parents=True)
    (unread / "findings.json").write_text("{not json", encoding="utf-8")
    host = MemoryCodeHost()
    seed(host, finding("T-1", "idle_burn"))
    before = snapshot(root)
    got = preview(repo, host, monkeypatch)
    assert snapshot(root) == before
    assert got["threads_not_read"] == ["demo/T-3"]
    assert got["to_open"] == 1  # `retry_burst` seen in two threads is one issue
    assert got["would_have_made"] == 2  # `idle_burn` has an open loop issue of its own
    real = MemoryCodeHost()
    seed(real, finding("T-1", "idle_burn"))
    real_filing(root, real, ["T-1", "T-2"])
    assert len(real.issues) - 1 == got["to_open"]


def test_pvw_ac2_each_cause_names_its_issue_and_rule_or_the_cause_that_leads_it(
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # PVW-AC2; AC 10
    root = state_root_path(repo)
    for task, minutes in (("T-1", 60), ("T-2", 30)):
        store(root, task, [
            finding(task, "idle_burn", minutes=minutes),  # an open issue holds its cause line
            finding(task, "tool_repeat", minutes=minutes),  # muted by a close
            finding(task, "no_change", failed=("c-file",), events=[1], minutes=minutes),  # two key ids, one plain line
            finding(task, "no_change", failed=("c-review",), events=[2], minutes=minutes),
            finding(task, "judge_blocked:c-review", unit="review", failed=("c-review",), events=[9], minutes=minutes),
            finding(task, "trip_back:c-review", unit="review", failed=("c-review",), events=[9], minutes=minutes),
            finding(task, "retry_burst", minutes=minutes),  # no issue at all
        ])
    host = MemoryCodeHost()
    n_open = seed(host, finding("T-1", "idle_burn"))
    n_muted = seed(host, finding("T-1", "tool_repeat"), closed="not_planned")
    n_plain = seed(host, finding("T-1", "no_change"), plain_only=True)
    got = preview(repo, host, monkeypatch)
    rows = cause_rows(got)
    assert (rows["idle_burn"]["outcome"], rows["idle_burn"]["number"]) == ("meets", n_open)
    assert rows["idle_burn"]["rule"] == "cause_line"
    assert (rows["tool_repeat"]["number"], rows["tool_repeat"]["rule"]) == (n_muted, "mute")
    assert [(r["number"], r["rule"], r["outcome"]) for r in got["causes"] if r["cause"] == "no_change"] == \
        [(n_plain, "cause_without_key_ids", "meets")] * 2
    assert got["to_open"] == 2  # `retry_burst`, and the failed check that leads the trip back
    assert rows["retry_burst"]["outcome"] == "open"
    assert "trip_back:c-review" in rows, [(r["cause"], r["outcome"], r.get("reason")) for r in got["causes"]]
    assert rows["trip_back:c-review"]["outcome"] == "follows"
    assert rows["trip_back:c-review"]["leads"] == ["judge_blocked:c-review"]


def test_pvw_ac3_no_write_request_is_sent_and_the_state_root_is_unchanged(
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # PVW-AC3; AC 10
    root = state_root_path(repo)
    two_threads(root)
    host = RecordingHost()
    seed(host, finding("T-1", "idle_burn"))
    before, issues = snapshot(root), [dict(i) for i in host.issues]
    got = preview(repo, host, monkeypatch)
    assert got["to_open"] == 1
    assert host.writes == [] and host.issues == issues and not host.comments
    assert snapshot(root) == before


def test_pvw_ac1_artifact_findings_of_different_cited_standards_are_counted_apart(
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # PVW-AC1, PVW-AC5; AC 10: artifact findings that cite different standards are one issue each, as a filing opens them
    root = state_root_path(repo)
    for task, minutes in (("T-1", 60), ("T-2", 30)):
        store(root, task, [
            finding(task, "no_change", unit="review", failed=("style.md#aaaa",), minutes=minutes),
            finding(task, "no_change", unit="review", failed=("style.md#bbbb",), minutes=minutes),
        ])
    got = preview(repo, MemoryCodeHost(), monkeypatch)
    rows = [r for r in got["causes"] if r["cause"] == "no_change"]
    assert len(rows) == 2 and {r["outcome"] for r in rows} == {"open"}
    assert got["to_open"] == 2
    real = MemoryCodeHost()
    real_filing(root, real, ["T-1", "T-2"])
    assert len(real.issues) == got["to_open"]


def test_pvw_ac4_a_cause_that_needs_a_failed_read_is_not_decided_and_not_counted(
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # PVW-AC4; AC 10
    root = state_root_path(repo)
    two_threads(root)
    host = MemoryCodeHost(fail_closed=2)
    seed(host, finding("T-1", "idle_burn"))
    got = preview(repo, host, monkeypatch)
    rows = cause_rows(got)
    assert rows["retry_burst"]["outcome"] == "not_decided" and rows["retry_burst"]["unread"] == "closed"
    assert rows["idle_burn"]["outcome"] == "meets"
    assert got["to_open"] == 0


def test_pvw_ac6_the_preview_reads_proposals_fixes_and_running_comments_of_the_root(
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # PVW-AC6
    from tempergraph.improve import prebinding

    root = state_root_path(repo)
    two_threads(root)
    (root / "improve" / "proposals").mkdir(parents=True)
    (root / "improve" / "proposals" / "p1.json").write_text(json.dumps({"proposal_id": "p1"}), encoding="utf-8")
    (root / "improve" / "fixes.jsonl").write_text("", encoding="utf-8")
    (root / "improve" / "seen-again-comments.json").write_text("{}", encoding="utf-8")
    seen: dict[str, bool] = {}
    real_sources = prebinding.proposal_sources

    def spy(scratch: Path, workflow: str, events: Any = None) -> Any:
        seen["proposal"] = (scratch / "improve" / "proposals" / "p1.json").is_file() or seen.get("proposal", False)
        seen["fixes"] = (scratch / "improve" / "fixes.jsonl").is_file() or seen.get("fixes", False)
        seen["comments"] = (scratch / "improve" / "seen-again-comments.json").is_file() or seen.get("comments", False)
        return real_sources(scratch, workflow, events)

    monkeypatch.setattr(prebinding, "proposal_sources", spy)
    host = RecordingHost()
    before = snapshot(root)
    preview(repo, host, monkeypatch)
    assert seen == {"proposal": True, "fixes": True, "comments": True}
    assert snapshot(root) == before and not host.writes


def test_pvw_ac7_the_clusters_are_computed_once_and_the_document_is_the_same(
        repo: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:  # PVW-AC7
    from tempergraph.improve import proposals as prp

    root = state_root_path(repo)
    for n, task in enumerate(("T-1", "T-2", "T-3", "T-4")):
        store(root, task, [finding(task, "retry_burst", minutes=60 - n), finding(task, "idle_burn", minutes=60 - n)])
    calls: list[str] = []
    real = prp._clusters

    def counting(root_: Path, workflow: str, now: Any = None, *, reads: Any = None) -> Any:
        calls.append(workflow)
        return real(root_, workflow, now, reads=reads)

    monkeypatch.setattr(prp, "_clusters", counting)
    with_memo = preview(repo, MemoryCodeHost(), monkeypatch)
    assert len(calls) <= 1 and "preview: thread 4 of 4" in capsys.readouterr().err
    calls.clear()
    monkeypatch.setattr(prp, "memo_clusters", lambda: __import__("contextlib").nullcontext())
    without = preview(repo, MemoryCodeHost(), monkeypatch)
    assert len(calls) > 1  # a pass with no memo computes them again and again
    assert with_memo == without
