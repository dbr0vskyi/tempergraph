"""The one running comment of the loop on an open issue, against a fake code host (SAC-AC1 to SAC-AC9)."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from tempergraph.improve import filing, running_comment
from tempergraph.improve.codehost import CodeHostError, MemoryCodeHost
from tempergraph.improve.filing import Candidate, Outbox, decide

from .test_filing import finding

REPO = "team/notes"
NOW = datetime(2026, 11, 24, 12, 0, tzinfo=UTC)
LINE_PREFIX = "<!-- tempergraph:seen_again="
CANARY = "CANARYWORD"


def sighting(i: int, unit: str | None = None, cause: str = "retry_burst", version: str = "1") -> Candidate:
    f = finding(thread=f"demo/T-{i}", unit=unit or f"unit{i}", fingerprint=f"ab12cd34ef56ab{i:02d}", cause=cause,
                workflow_version=version)
    return Candidate(finding=f, confidence=0.9, attributed=True)


def file_one(host: MemoryCodeHost, tmp: Path, i: int, unit: str | None = None, *, cause: str = "retry_burst",
             version: str = "1", now: datetime = NOW, **kw: Any) -> list[dict[str, Any]]:
    c = sighting(i, unit, cause, version)
    return filing.file([decide(c, [], REPO)], host, Outbox.at(tmp), now=now, **kw)


def seen_again(host: MemoryCodeHost, number: int = 1) -> list[dict[str, Any]]:
    return [c for c in host.issue_comments(REPO, number) if LINE_PREFIX in c["text"]]


def only(host: MemoryCodeHost, number: int = 1) -> str:
    (mine,) = seen_again(host, number)
    return str(mine["text"])


def line(text: str, start: str) -> str:
    (row,) = [ln for ln in text.splitlines() if ln.startswith(start)]
    return row


def count_of(text: str) -> int:
    return int(line(text, "Sightings: ").split(": ", 1)[1])


def opened(host: MemoryCodeHost, tmp: Path) -> MemoryCodeHost:
    """A host with the loop's open issue of the cause, older loop comments and a person's comment."""
    file_one(host, tmp, 0)
    assert len(host.issues) == 1
    for k in range(3):
        host.add_comment(REPO, 1, f"older loop comment {k}", "other", "2026-11-01T00:00:00+00:00")
    host.add_comment(REPO, 1, "a person's remark", "person", "2026-11-02T00:00:00+00:00")
    return host


def recorded(tmp: Path, number: int = 1) -> dict[str, Any]:
    assert not (tmp / "seen-again-comments.json").exists()  # LOS-B19: not a top-level file of the state root
    data = json.loads((tmp / "improve" / "seen-again-comments.json").read_text(encoding="utf-8"))
    return dict(data[REPO][str(number)])


def test_the_first_sighting_adds_one_comment_and_changes_nothing_else(tmp_path: Path) -> None:  # SAC-AC1
    host = opened(MemoryCodeHost(), tmp_path)
    body = host.issues[0]["body"]
    before = host.issue_comments(REPO, 1)
    (res,) = file_one(host, tmp_path, 1, "a")
    assert res["op"] == "commented"
    after = host.issue_comments(REPO, 1)
    assert [c["text"] for c in after[:4]] == [c["text"] for c in before] and len(after) == 5
    text = only(host)
    assert f"{LINE_PREFIX}{filing.cause_key(sighting(1).finding)} -->" in text.splitlines()
    assert count_of(text) == 1 and "demo/T-1" in text and "`a`" in line(text, "**Seen again**")
    assert "2026-11-24T12:00:00+00:00" in line(text, "Since: ")
    assert "`retry_burst`" in line(text, "Causes: ") and "`1`" in line(text, "Workflow versions: ")
    assert host.issues[0]["body"] == body and host.issues[0]["state"] == "open"


def test_a_persons_issue_that_a_bind_line_names_gets_the_comment(tmp_path: Path) -> None:  # SAC-AC1
    host = MemoryCodeHost()
    host.create(REPO, "bug: retry_burst", "it retries\ntempergraph:bind=demo/retry_burst", ["bug"])
    (first, res) = file_one(host, tmp_path, 1, "a")
    assert (first["op"], res["op"]) == ("prebound", "commented")
    assert count_of(only(host)) == 1 and "demo/T-1" in only(host)
    assert [r["op"] for r in file_one(host, tmp_path, 2, "b")] == ["prebound", "comment_edited"]
    assert count_of(only(host)) == 2 and len(host.issue_comments(REPO, 1)) == 1


def test_five_sightings_of_two_causes_leave_one_comment(tmp_path: Path) -> None:  # SAC-AC2
    host = MemoryCodeHost()
    host.create(REPO, "bug", "tempergraph:bind=demo/retry_burst\ntempergraph:bind=demo/slow_step", ["bug"])
    plan = [(1, "a", "retry_burst", "1"), (2, "b", "slow_step", "1"), (3, "a", "retry_burst", "2"),
            (4, "b", "slow_step", "2"), (5, "c", "retry_burst", "1")]
    for i, unit, cause, version in plan:
        file_one(host, tmp_path, i, unit, cause=cause, version=version, now=NOW + timedelta(days=i))
    text = only(host)
    assert len(host.issue_comments(REPO, 1)) == 1 and count_of(text) == 5
    assert "demo/T-5" in text and "demo/T-4" not in text
    assert all(line(text, "**Seen again**").count(f"`{u}`") == 1 for u in "abc")
    assert line(text, "Causes: ").count("`retry_burst`") == 1 and line(text, "Causes: ").count("`slow_step`") == 1
    versions = line(text, "Workflow versions: ")
    assert versions.count("`1`") == 1 and versions.count("`2`") == 1
    assert "2026-11-25T12:00:00+00:00" in line(text, "Since: ")
    sections = [ln for ln in text.splitlines() if ln.startswith("## ")]
    assert sections == ["## Environment", "## Run", "## Steps to reproduce", "## Run log", "## Evidence"]
    # one report of two findings adds one to the count
    both = [decide(sighting(i, u), [], REPO) for i, u in ((6, "d"), (7, "e"))]
    filing.file(both, host, Outbox.at(tmp_path), now=NOW)
    assert count_of(only(host)) == 6


def test_a_refused_edit_waits_and_adds_no_comment(tmp_path: Path) -> None:  # AC 5, SAC-AC3
    host = opened(MemoryCodeHost(), tmp_path)
    file_one(host, tmp_path, 1)
    host.fail_edit = 1
    (res,) = file_one(host, tmp_path, 2)
    assert res["op"] == "queued" and count_of(only(host)) == 1
    assert [e["op"] for e in Outbox.at(tmp_path).entries()] == ["edit_comment"]
    filing.file([], host, Outbox.at(tmp_path), now=NOW)  # the next filing delivers it
    assert count_of(only(host)) == 2 and "demo/T-2" in only(host)
    assert len(host.issue_comments(REPO, 1)) == 5 and not Outbox.at(tmp_path).entries()


@dataclass(kw_only=True)
class RefusingAddHost(MemoryCodeHost):
    """A host that refuses the next `refuse` comments it is asked to add."""

    refuse: int = 0

    def comment(self, repo: str, number: int, body: str) -> str:
        if self.refuse:
            self.refuse -= 1
            raise CodeHostError("add refused")
        return super().comment(repo, number, body)


def test_every_comment_the_loop_adds_edits_or_delivers_is_recorded(tmp_path: Path) -> None:  # SAC-AC5
    host = RefusingAddHost()
    file_one(host, tmp_path, 0)
    file_one(host, tmp_path, 1, "a")
    (mine,) = seen_again(host)
    got = recorded(tmp_path)
    assert (got["comment_id"], got["number"], got["count"], got["units"]) == (mine["id"], 1, 1, ["a"])
    assert got["since"] == "2026-11-24T12:00:00+00:00" and got["causes"] == ["retry_burst"]
    assert got["workflow_versions"] == ["1"]
    file_one(host, tmp_path, 2, "b", version="2")
    got = recorded(tmp_path)
    assert (got["count"], got["units"], got["workflow_versions"]) == (2, ["a", "b"], ["1", "2"])
    file_one(host, tmp_path, 3, "c", dry_run=True)
    assert recorded(tmp_path) == got  # a dry run writes no record
    # a first comment the host refused waits, is delivered by a later filing and is then the one that is edited
    other = RefusingAddHost()
    root = tmp_path / "other"
    file_one(other, root, 0)
    other.refuse = 1
    assert file_one(other, root, 1, "a")[0]["op"] == "queued" and not seen_again(other)
    filing.file([], other, Outbox.at(root), now=NOW)
    (delivered,) = seen_again(other)
    assert recorded(root)["comment_id"] == delivered["id"] and recorded(root)["count"] == 1
    assert file_one(other, root, 2, "b")[0]["op"] == "comment_edited"
    assert len(other.issue_comments(REPO, 1)) == 1 and count_of(only(other)) == 2
    # a cause a bind line sent holds its workflow, units and which of the two sent it
    bound = MemoryCodeHost()
    bound.create(REPO, "bug", "tempergraph:bind=demo/retry_burst", ["bug"])
    file_one(bound, tmp_path / "bound", 1, "a")
    (sent,) = recorded(tmp_path / "bound")["sent"]
    assert (sent["workflow"], sent["units"], sent["via"]) == ("demo", ["a"], "bind")


def foreign_text() -> str:
    key = filing.cause_key(sighting(1).finding)
    return "\n".join([filing.seen_again_line(key), "Sightings: 9", "**Seen again**: `x` at `foreignunit`.", CANARY])


def test_only_the_recorded_comment_is_the_loops_own(tmp_path: Path) -> None:  # SAC-AC6
    host = MemoryCodeHost()
    file_one(host, tmp_path, 0)
    host.add_comment(REPO, 1, foreign_text(), "person", "2026-11-02T00:00:00+00:00")
    host.add_comment(REPO, 1, foreign_text(), "bot", "2026-11-03T00:00:00+00:00")
    foreign = [c["text"] for c in host.issue_comments(REPO, 1)]
    (res,) = file_one(host, tmp_path, 1, "a")
    assert res["op"] == "commented"
    mine = host.issue_comments(REPO, 1)[2]
    assert count_of(mine["text"]) == 1
    assert not any(w in mine["text"] for w in ("foreignunit", CANARY, "Sightings: 9"))
    (res,) = file_one(host, tmp_path, 2, "b")
    assert res["op"] == "comment_edited" and count_of(host.issue_comments(REPO, 1)[2]["text"]) == 2
    assert [c["text"] for c in host.issue_comments(REPO, 1)[:2]] == foreign
    # a recorded comment that is gone is replaced by one added comment
    host.thread[:] = [c for c in host.thread if c["id"] != mine["id"]]
    assert file_one(host, tmp_path, 3, "c")[0]["op"] == "commented"
    assert count_of(host.issue_comments(REPO, 1)[2]["text"]) == 1 and len(host.issue_comments(REPO, 1)) == 3
    files = (tmp_path / "improve" / "seen-again-comments.json").read_text(encoding="utf-8")
    assert CANARY not in files and not Outbox.at(tmp_path).entries()
    assert CANARY not in (tmp_path / "filing-outbox.jsonl").read_text() if (tmp_path / "filing-outbox.jsonl").exists() \
        else True


def test_a_record_of_the_old_shape_under_another_cause_key_gets_a_new_comment_with_its_figures(tmp_path: Path) -> None:  # SAC-AC6
    host = MemoryCodeHost()
    file_one(host, tmp_path, 0)
    host.add_comment(REPO, 1, "an older comment", "other", "2026-11-01T00:00:00+00:00")
    cid = host.thread[-1]["id"]
    path = tmp_path / "improve" / "seen-again-comments.json"
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps({REPO: {"0123456789abcdef": {"number": 1, "comment_id": cid, "count": 4,
                                                           "units": ["old"]}}}), encoding="utf-8")
    assert file_one(host, tmp_path, 1, "a")[0]["op"] == "commented"  # SAC-B12: no digest, so a person's
    assert host.issue_comments(REPO, 1)[0]["text"] == "an older comment"
    text = str(host.issue_comments(REPO, 1)[-1]["text"])
    assert count_of(text) == 5 and "`old`" in text and "`a`" in text
    assert "2026-11-24T12:00:00+00:00" in line(text, "Since: ")


def test_the_figures_come_from_the_record_not_the_host_text(tmp_path: Path) -> None:  # SAC-AC7, SAC-AC10
    host = MemoryCodeHost()
    file_one(host, tmp_path, 0)
    file_one(host, tmp_path, 1, "a")
    file_one(host, tmp_path, 2, "b")
    (mine,) = seen_again(host)
    for c in host.thread:
        if c["id"] == mine["id"]:
            c["text"] = foreign_text()
    edited = [c["text"] for c in host.thread if c["id"] == mine["id"]][0]
    assert file_one(host, tmp_path, 3, "c")[0]["op"] == "commented"  # SAC-B12: left as the person made it
    assert [c["text"] for c in host.thread if c["id"] == mine["id"]][0] == edited
    text = host.thread[-1]["text"]
    assert count_of(text) == 3 and "demo/T-3" in text and all(f"`{u}`" in text for u in "abc")
    assert not any(w in text for w in ("foreignunit", CANARY, "Sightings: 9"))
    assert file_one(host, tmp_path, 4, "a")[0]["op"] == "comment_edited"  # the added comment is the running one
    assert count_of(host.thread[-1]["text"]) == 4 and CANARY not in host.thread[-1]["text"]
    assert len(host.thread) == 2


def queued_edit(tmp: Path) -> tuple[MemoryCodeHost, dict[str, Any]]:
    """A host whose comment shows count 1 and an outbox holding the refused edit for count 2."""
    host = MemoryCodeHost()
    file_one(host, tmp, 0)
    file_one(host, tmp, 1, "a")
    host.fail_edit = 1
    assert file_one(host, tmp, 2, "b")[0]["op"] == "queued"
    (mine,) = seen_again(host)
    return host, mine


def show(host: MemoryCodeHost, comment_id: int, text: str, root: Path) -> None:
    """The loop's own later edit: the text on the host and the digest in its record change together (SAC-B12)."""
    for c in host.thread:
        if c["id"] == comment_id:
            c["text"] = text
    path = root / "improve" / "seen-again-comments.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    for by_repo in data.values():
        for rec in by_repo.values():
            if rec.get("comment_id") == comment_id:
                rec["digest"] = running_comment.digest_of(text)
    path.write_text(json.dumps(data), encoding="utf-8")


def test_a_late_edit_never_lowers_the_shown_count(tmp_path: Path) -> None:  # SAC-AC8
    host, mine = queued_edit(tmp_path)
    later = mine["text"].replace("Sightings: 1", "Sightings: 3")
    show(host, mine["id"], later, tmp_path)
    res = filing.file([], host, Outbox.at(tmp_path), now=NOW)
    assert not Outbox.at(tmp_path).entries() and not any(r["op"] == "outbox_dropped" for r in res)
    assert only(host) == later and len(host.issue_comments(REPO, 1)) == 1
    host, mine = queued_edit(tmp_path / "equal")  # the same count as the comment shows: delivered
    show(host, mine["id"], mine["text"].replace("Sightings: 1", "Sightings: 2"), tmp_path / "equal")
    filing.file([], host, Outbox.at(tmp_path / "equal"), now=NOW)
    assert not Outbox.at(tmp_path / "equal").entries() and "demo/T-2" in only(host)
    host, mine = queued_edit(tmp_path / "down")  # the comment cannot be read: the entry stays
    host.down = True
    filing.file([], host, Outbox.at(tmp_path / "down"), now=NOW)
    assert [e["op"] for e in Outbox.at(tmp_path / "down").entries()] == ["edit_comment"]


def test_waiting_sightings_are_counted_by_the_next(tmp_path: Path) -> None:  # SAC-AC9
    host = MemoryCodeHost()
    file_one(host, tmp_path, 0)
    file_one(host, tmp_path, 1, "a")
    file_one(host, tmp_path, 2, "b")
    host.fail_edit = 2  # the edit at `c` and its next delivery are refused
    assert file_one(host, tmp_path, 3, "c")[0]["op"] == "queued"
    assert file_one(host, tmp_path, 4, "d")[0]["op"] == "comment_edited"
    text = only(host)
    assert count_of(text) == 4 and "`c`" in text and "`d`" in text
    filing.file([], host, Outbox.at(tmp_path), now=NOW)
    assert count_of(only(host)) == 4 and len(host.issue_comments(REPO, 1)) == 1 and not Outbox.at(tmp_path).entries()
    # a refused first comment waits while a second sighting files: one running comment with the count 2
    first = RefusingAddHost()
    root = tmp_path / "first"
    file_one(first, root, 0)
    first.refuse = 2
    assert file_one(first, root, 1, "a")[0]["op"] == "queued"
    file_one(first, root, 2, "b")
    filing.file([], first, Outbox.at(root), now=NOW)
    assert len(first.issue_comments(REPO, 1)) == 1 and count_of(only(first)) == 2
    assert not Outbox.at(root).entries()


def test_a_recorded_comment_that_cannot_be_read_waits_as_an_edit(tmp_path: Path) -> None:  # SAC-AC3, SAC-AC8
    host = MemoryCodeHost()
    file_one(host, tmp_path, 0)
    file_one(host, tmp_path, 1, "a")
    host.fail_comments = 1
    assert file_one(host, tmp_path, 2, "b")[0]["op"] == "queued" and len(host.issue_comments(REPO, 1)) == 1
    (mine,) = seen_again(host)
    host.thread[:] = [c for c in host.thread if c["id"] != mine["id"]]  # gone: the entry becomes an added comment
    filing.file([], host, Outbox.at(tmp_path), now=NOW)
    assert count_of(only(host)) == 2 and len(host.issue_comments(REPO, 1)) == 1 and not Outbox.at(tmp_path).entries()


def test_a_dry_run_shows_an_edit_as_would_comment_with_its_draft(tmp_path: Path) -> None:  # SAC-AC3, LFS-AC8
    host = opened(MemoryCodeHost(), tmp_path)
    file_one(host, tmp_path, 1)
    drafts = filing.Drafts(tmp_path / "run", "exit")
    (res,) = file_one(host, tmp_path, 2, dry_run=True, drafts=drafts)
    assert res["op"] == "would_comment" and res["number"] == 1
    draft = json.loads((tmp_path / "run" / res["draft"]).read_text(encoding="utf-8"))
    assert draft["op"] == "comment" and count_of(draft["body"]) == 2
    assert count_of(only(host)) == 1 and not Outbox.at(tmp_path).entries()  # nothing was written


def test_line_ends_do_not_make_a_comment_a_persons(tmp_path: Path) -> None:  # SAC-AC10
    host = MemoryCodeHost()
    file_one(host, tmp_path, 0)
    file_one(host, tmp_path, 1, "a")
    for c in host.thread:
        c["text"] = c["text"].replace("\n", "\r\n") + "\n"
    assert file_one(host, tmp_path, 2, "b")[0]["op"] == "comment_edited" and len(host.thread) == 1


def test_a_person_who_appended_a_line_is_not_overwritten(tmp_path: Path) -> None:  # SAC-AC10
    host = MemoryCodeHost()
    file_one(host, tmp_path, 0)
    file_one(host, tmp_path, 1, "a")
    host.thread[0]["text"] += "\nmy own note"
    assert file_one(host, tmp_path, 2, "b")[0]["op"] == "commented"
    assert host.thread[0]["text"].endswith("my own note") and len(host.thread) == 2


def test_a_host_that_rewrites_the_text_does_not_make_the_comment_a_persons(tmp_path: Path) -> None:  # SAC-AC10
    host = MemoryCodeHost()
    host.rewrite = lambda t: t.replace("<", "&lt;").replace("`", "'")[:4000] + "\n"
    file_one(host, tmp_path, 0)
    file_one(host, tmp_path, 1, "a")
    assert file_one(host, tmp_path, 2, "b")[0]["op"] == "comment_edited"
    assert file_one(host, tmp_path, 3, "c")[0]["op"] == "comment_edited" and len(host.thread) == 1
