"""The one edited "seen again" comment of an open loop issue, against a fake code host (SAC-AC1 to SAC-AC4; task f12 AC 4)."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from tempergraph.improve import filing
from tempergraph.improve.codehost import CodeHostError, MemoryCodeHost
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
    key = filing.cause_key(sighting(1).finding)  # a comment that carries the line but that no record names is no bar
    fresh.add_comment(REPO, 1, f"{filing.seen_again_line(key)}\nSightings: 4", "person", "2026-11-02T00:00:00+00:00")
    res = file_one(fresh, tmp_path / "fresh", 1, comments_today={(REPO, 1): 1})
    assert [r["op"] for r in res] == ["comment_capped"] and res[0]["number"] == 1
    assert len(fresh.issue_comments(REPO, 1)) == 1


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


@dataclass(kw_only=True)
class RefusingAddHost(MemoryCodeHost):
    """A host that refuses the next `refuse` comments it is asked to add."""

    refuse: int = 0

    def comment(self, repo: str, number: int, body: str) -> str:
        if self.refuse:
            self.refuse -= 1
            raise CodeHostError("add refused")
        return super().comment(repo, number, body)


def recorded(tmp: Path) -> dict[str, Any]:
    """The loop's record of its comment for the one cause of these tests."""
    assert not (tmp / "seen-again-comments.json").exists()  # LOS-B19: not a top-level file of the state root
    data = json.loads((tmp / "improve" / "seen-again-comments.json").read_text(encoding="utf-8"))
    key = filing.cause_key(sighting(1).finding)
    return data[REPO][key]


def foreign_text(canary: str) -> str:
    key = filing.cause_key(sighting(1).finding)
    return "\n".join([filing.seen_again_line(key), "Sightings: 9", "**Seen again**: `x` at `foreignunit`.", canary])


def test_every_comment_the_loop_adds_edits_or_delivers_is_recorded(tmp_path: Path) -> None:  # SAC-AC5; f14 AC 5
    host = RefusingAddHost()
    file_one(host, tmp_path, 0)
    (res,) = file_one(host, tmp_path, 1, "a")
    assert res["op"] == "commented"
    (mine,) = seen_again(host)
    assert recorded(tmp_path) == {"number": 1, "comment_id": mine["id"], "count": 1, "units": ["a"]}
    file_one(host, tmp_path, 2, "b")
    assert recorded(tmp_path) == {"number": 1, "comment_id": mine["id"], "count": 2, "units": ["a", "b"]}
    before = recorded(tmp_path)
    file_one(host, tmp_path, 3, "c", dry_run=True)
    assert recorded(tmp_path) == before  # a dry run writes no record
    # a first comment the host refused waits, is delivered by a later filing and is then the one that is edited
    other = RefusingAddHost()
    root = tmp_path / "other"
    file_one(other, root, 0)
    other.refuse = 1
    assert file_one(other, root, 1, "a")[0]["op"] == "queued"
    assert not seen_again(other)
    filing.file([], other, Outbox.at(root), now=NOW)
    (delivered,) = seen_again(other)
    assert recorded(root) == {"number": 1, "comment_id": delivered["id"], "count": 1, "units": ["a"]}
    (res,) = file_one(other, root, 2, "b")
    assert res["op"] == "comment_edited"
    assert len(other.issue_comments(REPO, 1)) == 1 and count_of(seen_again(other)[0]["text"]) == 2


def test_only_the_recorded_comment_is_the_loops_own(tmp_path: Path) -> None:  # SAC-AC6; AC 4, AC 6, AC 9
    canary = "CANARYWORD"
    host = MemoryCodeHost()
    file_one(host, tmp_path, 0)
    host.add_comment(REPO, 1, foreign_text(canary), "person", "2026-11-02T00:00:00+00:00")
    host.add_comment(REPO, 1, foreign_text(canary), "bot", "2026-11-03T00:00:00+00:00")
    foreign = [c["text"] for c in host.issue_comments(REPO, 1)]
    (res,) = file_one(host, tmp_path, 1, "a")
    assert res["op"] == "commented"
    mine = host.issue_comments(REPO, 1)[2]
    assert count_of(mine["text"]) == 1
    assert not any(w in mine["text"] for w in ("foreignunit", canary, "Sightings: 9"))
    (res,) = file_one(host, tmp_path, 2, "b")
    assert res["op"] == "comment_edited" and count_of(host.issue_comments(REPO, 1)[2]["text"]) == 2
    assert [c["text"] for c in host.issue_comments(REPO, 1)[:2]] == foreign
    # a recorded comment that is no longer among the issue's comments is replaced by one added comment
    host.thread[:] = [c for c in host.thread if c["id"] != mine["id"]]
    (res,) = file_one(host, tmp_path, 3, "c")
    assert res["op"] == "commented"
    assert count_of(host.issue_comments(REPO, 1)[2]["text"]) == 1 and len(host.issue_comments(REPO, 1)) == 3
    assert canary not in (tmp_path / "improve" / "seen-again-comments.json").read_text(encoding="utf-8")
    assert not Outbox.at(tmp_path).entries()
    # a comment with the line that no record names: the day's bound applies, and a dry run is a would_comment
    fresh = MemoryCodeHost()
    root = tmp_path / "fresh"
    file_one(fresh, root, 0)
    fresh.add_comment(REPO, 1, foreign_text(canary), "other", "2026-11-02T00:00:00+00:00")
    res = file_one(fresh, root, 1, comments_today={(REPO, 1): 1})
    assert [r["op"] for r in res] == ["comment_capped"] and res[0]["number"] == 1
    assert [r["op"] for r in file_one(fresh, root, 1, dry_run=True)] == ["would_comment"]
    assert len(fresh.issue_comments(REPO, 1)) == 1


def test_count_and_units_come_from_the_record_not_the_host_text(tmp_path: Path) -> None:  # SAC-AC7; AC 5, AC 9
    host = MemoryCodeHost()
    file_one(host, tmp_path, 0)
    for i, unit in ((1, "a"), (2, "b")):
        file_one(host, tmp_path, i, unit)
    (mine,) = seen_again(host)
    for c in host.thread:
        if c["id"] == mine["id"]:
            c["text"] = foreign_text("CANARYWORD")
    (res,) = file_one(host, tmp_path, 3, "c")
    assert res["op"] == "comment_edited"
    (mine,) = seen_again(host)
    text = mine["text"]
    assert count_of(text) == 3 and "demo/T-3" in text
    assert all(f"`{u}`" in text for u in "abc")
    assert not any(w in text for w in ("foreignunit", "CANARYWORD", "Sightings: 9"))
    for c in host.thread:
        if c["id"] == mine["id"]:
            c["text"] = "CANARYWORD, no count here"
    file_one(host, tmp_path, 4, "a")
    assert count_of(seen_again(host)[0]["text"]) == 4 and "CANARYWORD" not in seen_again(host)[0]["text"]


def queued_edit(tmp: Path) -> tuple[MemoryCodeHost, dict[str, Any]]:
    """A host whose comment shows count 1 and an outbox holding the refused edit for count 2."""
    host = MemoryCodeHost()
    file_one(host, tmp, 0)
    file_one(host, tmp, 1, "a")
    host.fail_edit = 1
    assert file_one(host, tmp, 2, "b")[0]["op"] == "queued"
    (mine,) = seen_again(host)
    return host, mine


def show(host: MemoryCodeHost, comment_id: int, text: str) -> None:
    for c in host.thread:
        if c["id"] == comment_id:
            c["text"] = text


def test_a_late_edit_never_lowers_the_shown_count(tmp_path: Path) -> None:  # SAC-AC8; AC 8
    # a later sighting raised the shown count: the waiting edit sends nothing and leaves the outbox
    host, mine = queued_edit(tmp_path)
    later = mine["text"].replace("Sightings: 1", "Sightings: 3")
    show(host, mine["id"], later)
    res = filing.file([], host, Outbox.at(tmp_path), now=NOW)
    assert not Outbox.at(tmp_path).entries() and not any(r["op"] == "outbox_dropped" for r in res)
    assert seen_again(host)[0]["text"] == later and count_of(later) == 3
    assert len(host.issue_comments(REPO, 1)) == 1
    # an edit of the same count as the comment shows is delivered
    host, mine = queued_edit(tmp_path / "equal")
    show(host, mine["id"], mine["text"].replace("Sightings: 1", "Sightings: 2"))
    filing.file([], host, Outbox.at(tmp_path / "equal"), now=NOW)
    assert not Outbox.at(tmp_path / "equal").entries()
    assert "demo/T-2" in seen_again(host)[0]["text"] and count_of(seen_again(host)[0]["text"]) == 2
    # a comment that shows no count: the entry is delivered as queued
    host, mine = queued_edit(tmp_path / "nocount")
    show(host, mine["id"], "no count here")
    filing.file([], host, Outbox.at(tmp_path / "nocount"), now=NOW)
    assert not Outbox.at(tmp_path / "nocount").entries() and count_of(seen_again(host)[0]["text"]) == 2
    # the host is down when the comments are read: the entry stays
    host, mine = queued_edit(tmp_path / "down")
    host.down = True
    filing.file([], host, Outbox.at(tmp_path / "down"), now=NOW)
    assert [e["op"] for e in Outbox.at(tmp_path / "down").entries()] == ["edit_comment"]

