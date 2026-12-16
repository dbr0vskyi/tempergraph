"""The one edited "seen again" comment of an open loop issue, against a fake code host (SAC-AC1 to SAC-AC4; task f12 AC 4)."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from tempergraph.improve import filing
from tempergraph.improve.codehost import MemoryCodeHost
from tempergraph.improve.filing import Candidate, Outbox, decide

from .test_filing import finding

REPO = "team/notes"
NOW = datetime(2026, 11, 24, 12, 0, tzinfo=UTC)
LINE_PREFIX = "<!-- tempergraph:seen_again="


def sighting(i: int, unit: str | None = None) -> Candidate:
    f = finding(thread=f"demo/T-{i}", unit=unit or f"unit{i}", fingerprint=f"ab12cd34ef56ab{i:02d}")
    return Candidate(finding=f, confidence=0.9, attributed=True)


def file_one(host: MemoryCodeHost, tmp: Path, i: int, unit: str | None = None, **kw: Any) -> list[dict[str, Any]]:
    c = sighting(i, unit)
    return filing.file([decide(c, [], REPO)], host, Outbox.at(tmp), now=NOW, **kw)


def opened(host: MemoryCodeHost, tmp: Path) -> MemoryCodeHost:
    """A host with the loop's open issue of the cause, older loop comments and a person's comment."""
    file_one(host, tmp, 0)
    assert len(host.issues) == 1
    for k in range(3):
        host.add_comment(REPO, 1, f"older loop comment {k}", "other", "2026-11-01T00:00:00+00:00")
    host.add_comment(REPO, 1, "a person's remark", "person", "2026-11-02T00:00:00+00:00")
    return host


def seen_again(host: MemoryCodeHost) -> list[dict[str, Any]]:
    return [c for c in host.issue_comments(REPO, 1) if LINE_PREFIX in c["text"]]


def count_of(text: str) -> int:
    (row,) = [ln for ln in text.splitlines() if ln.startswith("Sightings: ")]
    return int(row.split(": ", 1)[1])


def test_the_first_sighting_adds_one_comment_and_changes_nothing_else(tmp_path: Path) -> None:  # SAC-AC1; AC 4
    host = opened(MemoryCodeHost(), tmp_path)
    body = host.issues[0]["body"]
    before = host.issue_comments(REPO, 1)
    (res,) = file_one(host, tmp_path, 1, "a")
    assert res["op"] == "commented"
    after = host.issue_comments(REPO, 1)
    assert [c["text"] for c in after[:4]] == [c["text"] for c in before]  # no older or person's comment changed
    assert len(after) == 5
    (mine,) = seen_again(host)
    key = filing.cause_key(sighting(1).finding)
    assert f"{LINE_PREFIX}{key} -->" in mine["text"].splitlines()
    assert count_of(mine["text"]) == 1 and "demo/T-1" in mine["text"] and "`a`" in mine["text"]
    assert host.issues[0]["body"] == body and host.issues[0]["state"] == "open"


def test_five_sightings_leave_one_comment_with_count_5(tmp_path: Path) -> None:  # SAC-AC2; AC 4
    host = opened(MemoryCodeHost(), tmp_path)
    ops = [file_one(host, tmp_path, i, "ab"[i % 2] if i < 4 else "c")[0]["op"] for i in range(1, 6)]
    assert ops == ["commented"] + ["comment_edited"] * 4
    (mine,) = seen_again(host)
    assert len(host.issue_comments(REPO, 1)) == 5  # four older ones and one of the loop's seen again
    text = mine["text"]
    assert count_of(text) == 5 and "demo/T-5" in text and "demo/T-4" not in text
    seen_row = [ln for ln in text.splitlines() if ln.startswith("**Seen again**")]
    assert len(seen_row) == 1 and all(seen_row[0].count(f"`{u}`") == 1 for u in "abc")
    sections = [ln for ln in text.splitlines() if ln.startswith("## ")]
    assert sections == ["## Environment", "## Run", "## Steps to reproduce", "## Run log", "## Evidence"]


def test_a_refused_edit_waits_and_adds_no_comment(tmp_path: Path) -> None:  # SAC-AC3; AC 4
    host = opened(MemoryCodeHost(), tmp_path)
    file_one(host, tmp_path, 1)
    host.fail_edit = 1
    (res,) = file_one(host, tmp_path, 2)
    assert res["op"] == "queued"
    assert len(seen_again(host)) == 1 and count_of(seen_again(host)[0]["text"]) == 1
    waiting = [e for e in Outbox.at(tmp_path).entries() if e.get("op") == "edit_comment"]
    assert len(waiting) == 1
    filing.file([], host, Outbox.at(tmp_path), now=NOW)  # the next filing delivers it
    (mine,) = seen_again(host)
    assert count_of(mine["text"]) == 2 and "demo/T-2" in mine["text"]
    assert len(host.issue_comments(REPO, 1)) == 5 and not Outbox.at(tmp_path).entries()


def test_edits_are_not_counted_toward_the_days_bound(tmp_path: Path) -> None:  # SAC-AC4; AC 4
    host = MemoryCodeHost()
    file_one(host, tmp_path, 0)
    today: dict[tuple[str, int], int] = {}
    results: list[dict[str, Any]] = []
    for i in range(1, 6):
        (res,) = file_one(host, tmp_path, i, comments_today=dict(today))
        results.append(res)
        if res["op"] == "commented":  # the loop's log counts a comment that was added, never an edit
            today[(REPO, 1)] = today.get((REPO, 1), 0) + 1
    assert [r["op"] for r in results] == ["commented"] + ["comment_edited"] * 4
    assert not any(r["op"] == "comment_capped" for r in results)
    assert count_of(seen_again(host)[0]["text"]) == 5
    # an issue with no such comment where the loop already commented that day: no comment, one capped record
    fresh = MemoryCodeHost()
    file_one(fresh, tmp_path / "fresh", 0)
    res = file_one(fresh, tmp_path / "fresh", 1, comments_today={(REPO, 1): 1})
    assert [r["op"] for r in res] == ["comment_capped"] and res[0]["number"] == 1
    assert not fresh.issue_comments(REPO, 1)


def test_a_comment_to_an_issue_the_loop_did_not_open_stays_one_per_sighting(tmp_path: Path) -> None:  # AC 4
    host = MemoryCodeHost()
    host.create(REPO, "bug: retry_burst", "it retries\ntempergraph:bind=demo/retry_burst", ["bug"])
    host.issues[-1]["author_kind"] = "bot"
    ops = [r["op"] for i in (1, 2) for r in file_one(host, tmp_path, i)]
    assert [o for o in ops if o.startswith("comment")] == ["commented", "commented"]
    assert len(host.issues) == 1
    texts = [c["text"] for c in host.issue_comments(REPO, 1)]
    assert len(texts) == 2
    for t in texts:
        first = t.splitlines()[1]  # the visible line first, then the opening sentence
        assert "`demo`" in first and "`retry_burst`" in first


def test_a_dry_run_says_would_edit_and_keeps_a_draft(tmp_path: Path) -> None:  # SAC-AC3; AC 4
    host = opened(MemoryCodeHost(), tmp_path)
    file_one(host, tmp_path, 1)
    drafts = filing.Drafts(tmp_path / "run", "exit")
    (res,) = file_one(host, tmp_path, 2, dry_run=True, drafts=drafts)
    assert res["op"] == "would_edit" and res.get("draft")
    assert count_of(seen_again(host)[0]["text"]) == 1  # nothing was written
    assert not Outbox.at(tmp_path).entries()

