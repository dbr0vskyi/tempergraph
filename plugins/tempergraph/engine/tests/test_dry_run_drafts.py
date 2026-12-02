"""A dry run keeps a draft of each write a filing would send (LFS-AC8 to LFS-AC10, LFS-AC12, LFS-AC13, PBD-AC8)."""

from __future__ import annotations

import json
import os
import stat
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest

from tempergraph import docs
from tempergraph.improve import filing
from tempergraph.improve.codehost import LOOP_LABEL, MemoryCodeHost
from tempergraph.improve.filing import Outbox, decide

from .test_filing import friction
from .test_loop_issue_cap import causes

REPO = "team/notes"
NOW = datetime(2026, 11, 24, 12, 0, tzinfo=UTC)


@dataclass
class Recorder(MemoryCodeHost):
    writes: list[str] = field(default_factory=list)

    def create(self, repo: str, title: str, body: str, labels: list[str]) -> str:
        self.writes.append("create")
        return super().create(repo, title, body, labels)

    def comment(self, repo: str, number: int, body: str) -> str:
        self.writes.append("comment")
        return super().comment(repo, number, body)

    def reopen(self, repo: str, number: int) -> None:
        self.writes.append("reopen")
        super().reopen(repo, number)


def dry(ds: list[Any], host: MemoryCodeHost, tmp_path: Path, cap: int = 10, stem: str = "t1",
        keeper: bool = True) -> list[dict[str, Any]]:
    drafts = filing.Drafts(tmp_path / "run", stem) if keeper else None
    return filing.file(ds, host, Outbox.at(tmp_path / "box"), dry_run=True, issue_cap=cap, now=NOW, drafts=drafts)


def real(ds: list[Any], host: MemoryCodeHost, tmp_path: Path, cap: int = 10) -> list[dict[str, Any]]:
    return filing.file(ds, host, Outbox.at(tmp_path / "realbox"), issue_cap=cap, now=NOW, home=tmp_path / "home")


def draft_of(tmp_path: Path, rec: dict[str, Any]) -> dict[str, Any]:
    return json.loads((tmp_path / "run" / rec["draft"]).read_text(encoding="utf-8"))


def seeded(ds: list[Any]) -> Recorder:
    host = Recorder(clock=lambda: NOW)
    host.create(REPO, "old", filing.body([ds[0]], None, []), [LOOP_LABEL])
    host.writes.clear()
    return host


def prebind_host() -> Recorder:
    host = Recorder(clock=lambda: NOW)
    host.create(REPO, "slow_step", "x", ["bug"])
    host.add_comment(REPO, 1, "hello", "person", "2026-01-01T00:00:00Z")
    host.writes.clear()
    return host


def test_lfs_ac8_a_new_issue_group_leaves_would_file_records_and_a_create_draft(tmp_path: Path) -> None:  # LFS-AC8
    host = Recorder(clock=lambda: NOW)
    ds = causes(2)
    res = dry(ds, host, tmp_path)
    assert [r["op"] for r in res] == ["would_file", "would_file"]
    d = draft_of(tmp_path, res[0])
    assert d["op"] == "create" and d["repo"] == REPO
    assert d["title"] == filing.title(ds[0].candidate.finding)
    assert d["labels"] and d["body"]
    assert not host.writes and not host.issues


def test_lfs_ac8_a_matched_group_leaves_would_comment_records_and_a_comment_draft(tmp_path: Path) -> None:  # LFS-AC8
    two_units = [decide(friction(cause="same", fingerprint=f"{i:016x}", unit=f"u{i}"), [], REPO) for i in range(2)]
    host = seeded(two_units)
    res = dry(two_units, host, tmp_path)
    assert [r["op"] for r in res] == ["would_comment", "would_comment"]
    for r, d in zip(res, two_units, strict=True):
        assert r["repo"] == REPO and r["number"] == 1 and r["reason"] == d.reason
        assert r["fingerprint"] == str(d.candidate.finding["fingerprint"]) and "title" not in r
    assert res[0]["draft"] == res[1]["draft"]
    c = draft_of(tmp_path, res[0])
    assert c["op"] == "comment" and c["repo"] == REPO and c["number"] == 1
    assert c["body"] == filing.comment_body(two_units)
    assert not host.writes


def test_pbd_ac8_a_pre_bind_leaves_would_bind_and_a_draft_of_its_comment(tmp_path: Path) -> None:  # PBD-AC8
    host = prebind_host()
    ds = [decide(friction(cause="slow_step", fingerprint="0" * 16), [], REPO)]
    res = dry(ds, host, tmp_path)
    assert [r["op"] for r in res] == ["would_bind"] and res[0]["number"] == 1
    c = draft_of(tmp_path, res[0])
    assert c["op"] == "comment" and c["number"] == 1 and c["repo"] == REPO
    assert c["body"].endswith(filing.comment_body(ds)) and "\n" in c["body"]
    assert not host.writes


def test_lfs_ac9_the_create_draft_equals_what_a_filing_sends(tmp_path: Path) -> None:  # LFS-AC9
    ds = causes(2)
    old = Recorder(clock=lambda: NOW)
    old.create(REPO, "old", "b", [LOOP_LABEL])
    old.close(REPO, 1, "completed", (NOW - timedelta(days=2)).isoformat())
    old.issues[0]["body"] = filing.body([ds[0]], None, [])
    ds_dry = dry(ds, old, tmp_path)
    sent = Recorder(clock=lambda: NOW)
    sent.create(REPO, "old", old.issues[0]["body"], [LOOP_LABEL])
    sent.close(REPO, 1, "completed", (NOW - timedelta(days=2)).isoformat())
    real(ds, sent, tmp_path)
    created = [i for i in sent.issues if i["number"] > 1]
    assert len(created) == 2
    for r, i in zip(ds_dry, created, strict=True):
        d = draft_of(tmp_path, r)
        assert (d["repo"], d["title"], d["labels"], d["body"]) == (i["repo"], i["title"], i["labels"], i["body"])
    assert created[0]["body"] == filing.body([ds[0]], 1, [])  # the regression link of the closed completed issue


def test_lfs_ac10_the_comment_drafts_equal_what_a_filing_sends(tmp_path: Path) -> None:  # LFS-AC10
    matched = [decide(friction(cause="same", fingerprint="a" * 16), [], REPO)]
    bound = [decide(friction(cause="slow_step", fingerprint="0" * 16), [], REPO)]
    for ds, make in ((matched, lambda: seeded(matched)), (bound, prebind_host)):
        res = dry(ds, make(), tmp_path)
        d = draft_of(tmp_path, res[0])
        host = make()
        real(ds, host, tmp_path)
        assert [c["body"] for c in host.comments] == [d["body"]]
        assert (host.comments[0]["repo"], host.comments[0]["number"]) == (d["repo"], d["number"])


def test_lfs_ac9_a_capped_create_and_a_noted_would_file_have_drafts(tmp_path: Path) -> None:  # LFS-AC9
    res = dry(causes(3), Recorder(clock=lambda: NOW), tmp_path, cap=1)
    assert [r.get("capped") for r in res] == [None, True, True]
    assert all(draft_of(tmp_path, r)["op"] == "create" for r in res)
    res = dry(causes(2), Recorder(clock=lambda: NOW, fail_closed=2), tmp_path, stem="t2")
    assert all("count_unreadable" in r["note"] and draft_of(tmp_path, r)["op"] == "create" for r in res)
    res = dry(causes(2), Recorder(clock=lambda: NOW, fail_search=2), tmp_path, stem="t3")
    assert all(draft_of(tmp_path, r)["op"] == "create" for r in res)
    res = dry(causes(1), Recorder(clock=lambda: NOW, fail_open_issues=2), tmp_path, stem="t4")
    assert "prebind_search_failed" in res[0]["note"] and draft_of(tmp_path, res[0])["op"] == "create"


def test_lfs_ac9_a_cause_a_filing_would_mute_has_no_draft(tmp_path: Path) -> None:  # LFS-AC9
    ds = causes(2)
    host = Recorder(clock=lambda: NOW)
    host.create(REPO, "old", filing.body([ds[0]], None, []), [LOOP_LABEL])
    host.close(REPO, 1, "not_planned", (NOW - timedelta(days=1)).isoformat())
    res = dry(ds, host, tmp_path)
    assert "draft" not in res[0] and "draft" in res[1]
    assert sorted(p.name for p in (tmp_path / "run" / "loop" / "drafts").iterdir()) == ["t1-1.json"]


def test_lfs_ac9_a_muted_cause_with_one_candidate_issue_is_not_pre_bound_and_has_no_draft(
        tmp_path: Path) -> None:  # LFS-AC9, PBD-AC8
    ds = [decide(friction(cause="slow_step", fingerprint="0" * 16), [], REPO)]

    def muted_host() -> Recorder:
        host = prebind_host()
        host.create(REPO, "old", filing.body(ds, None, []), [LOOP_LABEL])
        host.close(REPO, 2, "not_planned", (NOW - timedelta(days=1)).isoformat())
        host.writes.clear()
        return host

    res = dry(ds, muted_host(), tmp_path)
    assert [r["op"] for r in res] == ["would_file"] and "draft" not in res[0]
    assert not (tmp_path / "run" / "loop" / "drafts").exists()
    sent = muted_host()
    real(ds, sent, tmp_path)
    assert not sent.comments and len(sent.issues) == 2  # a filing mutes the cause: no comment, no create


def test_lfs_ac12_a_draft_is_an_owner_only_file_in_owner_only_folders(tmp_path: Path) -> None:  # LFS-AC12
    host = Recorder(clock=lambda: NOW)
    res = dry(causes(1), host, tmp_path)
    assert res[0]["draft"] == "loop/drafts/t1-1.json"
    path = tmp_path / "run" / res[0]["draft"]
    if os.name == "posix":
        assert stat.S_IMODE(path.stat().st_mode) == 0o600
        for folder in (tmp_path / "run", tmp_path / "run" / "loop", path.parent):
            assert stat.S_IMODE(folder.stat().st_mode) == 0o700
    assert list(draft_of(tmp_path, res[0])) == ["op", "repo", "title", "labels", "body"]
    assert not host.writes


def test_lfs_ac12_findings_of_one_cause_name_the_same_file(tmp_path: Path) -> None:  # LFS-AC12
    ds = [decide(friction(cause="same", fingerprint=f"{i:016x}", unit=f"u{i}"), [], REPO) for i in range(3)]
    res = dry(ds, Recorder(clock=lambda: NOW), tmp_path)
    assert len({r["draft"] for r in res}) == 1 and len(list((tmp_path / "run" / "loop" / "drafts").iterdir())) == 1


def test_lfs_ac13_a_later_exit_leaves_earlier_drafts_as_they_were(tmp_path: Path) -> None:  # LFS-AC13
    first = dry(causes(1), Recorder(clock=lambda: NOW), tmp_path)
    path = tmp_path / "run" / first[0]["draft"]
    before = path.read_bytes()
    second = dry(causes(2), Recorder(clock=lambda: NOW), tmp_path)
    assert first[0]["draft"] == "loop/drafts/t1-1.json"
    assert [r["draft"] for r in second] == ["loop/drafts/t1-2.json", "loop/drafts/t1-3.json"]
    assert path.read_bytes() == before


def test_lfs_ac12_with_no_keeper_nothing_is_written_and_no_record_holds_draft(tmp_path: Path) -> None:  # LFS-AC12
    res = dry(causes(2), Recorder(clock=lambda: NOW), tmp_path, keeper=False)
    assert all("draft" not in r for r in res) and not (tmp_path / "run").exists()


def test_lfs_ac13_an_unwritable_draft_leaves_no_draft_and_stops_no_later_group(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # LFS-AC13
    real_write = docs.write_json
    seen: list[int] = []

    def flaky(path: Path, data: Any, **kw: Any) -> None:
        seen.append(1)
        if len(seen) == 1:
            raise OSError("disk full")
        real_write(path, data, **kw)

    monkeypatch.setattr(docs, "write_json", flaky)
    res = dry(causes(2), Recorder(clock=lambda: NOW), tmp_path)
    assert [r["op"] for r in res] == ["would_file", "would_file"]
    assert "draft" not in res[0] and "draft" in res[1]
