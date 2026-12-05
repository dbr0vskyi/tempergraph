"""The dry run counts creates against the cap from reads only (ICAP-AC11; task AC 9)."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from tempergraph.improve import filing
from tempergraph.improve.codehost import LOOP_LABEL, MemoryCodeHost
from tempergraph.improve.filing import Outbox, decide

from .test_filing import friction
from .test_loop_issue_cap import causes

REPO = "team/notes"
NOW = datetime(2026, 11, 24, 12, 0, tzinfo=UTC)


@dataclass
class Recorder(MemoryCodeHost):
    calls: list[str] = field(default_factory=list)

    def open_issues(self, repo: str) -> list[dict[str, Any]]:
        self.calls.append("open_issues")
        return super().open_issues(repo)

    def loop_issues(self, repo: str, state: str) -> list[dict[str, Any]]:
        self.calls.append(f"loop_{state}")
        return super().loop_issues(repo, state)

    def create(self, repo: str, title: str, body: str, labels: list[str]) -> str:
        self.calls.append("create")
        return super().create(repo, title, body, labels)

    def comment(self, repo: str, number: int, body: str) -> str:
        self.calls.append("comment")
        return super().comment(repo, number, body)

    def reopen(self, repo: str, number: int) -> None:
        self.calls.append("reopen")
        super().reopen(repo, number)


def dry(ds: list[Any], host: MemoryCodeHost, tmp_path: Path, cap: int | None) -> list[dict[str, Any]]:
    return filing.file(ds, host, Outbox.at(tmp_path), dry_run=True, issue_cap=cap, now=NOW)


def test_icap_ac11_no_cap_marks_nothing_capped(tmp_path: Path) -> None:  # ICAP-AC11; AC 3
    host = Recorder()
    res = dry(causes(5), host, tmp_path, None)
    assert [r["op"] for r in res] == ["would_file"] * 5 and all("capped" not in r for r in res)
    for name, rec in (("closed", Recorder(fail_closed=2)), ("open", Recorder(fail_search=2))):
        res = dry(causes(2), rec, tmp_path / name, None)
        assert all("capped" not in r and "count_unreadable" not in str(r.get("note")) for r in res)
        assert not rec.issues and not Outbox.at(tmp_path / name).path.exists()
    assert not host.issues and not Outbox.at(tmp_path).path.exists()


def test_icap_ac19_a_dry_run_under_no_cap_says_none_on_each_create(tmp_path: Path) -> None:  # ICAP-AC19; AC 3
    res = dry(causes(5), Recorder(), tmp_path, None)
    assert [r["op"] for r in res] == ["would_file"] * 5
    assert all(r["issue_cap"] == "none" and "capped" not in r for r in res)  # the word, never a number
    for name, rec in (("closed", Recorder(fail_closed=2)), ("open", Recorder(fail_search=2))):
        res = dry(causes(2), rec, tmp_path / name, None)
        assert all(r["issue_cap"] == "none" for r in res)
    for cap in (0, 2, 3):  # a set cap shows as it did: no `issue_cap` on a `would_file`
        res = dry(causes(3), Recorder(), tmp_path / f"cap{cap}", cap)
        assert all("issue_cap" not in r for r in res), cap


def test_icap_ac11_creates_over_the_cap_show_capped_and_nothing_is_written(tmp_path: Path) -> None:  # ICAP-AC11; AC 9
    host = Recorder()
    res = dry(causes(5), host, tmp_path, 2)
    assert [r["op"] for r in res] == ["would_file"] * 5
    assert [r.get("capped") for r in res] == [None, None, True, True, True]
    assert not {"create", "comment", "reopen"} & set(host.calls) and not host.issues
    assert not Outbox.at(tmp_path).path.exists()


def test_icap_ac11_an_unreadable_count_shows_the_note(tmp_path: Path) -> None:  # ICAP-AC11; AC 9
    host = Recorder(fail_closed=2)
    res = dry(causes(2), host, tmp_path, 3)
    assert all(r["op"] == "would_file" and r["capped"] is True and "count_unreadable" in r["note"] for r in res)
    assert not host.issues


def test_icap_ac11_an_unreadable_open_list_shows_the_note(tmp_path: Path) -> None:  # ICAP-AC11; AC 9
    host = Recorder(fail_search=2)
    res = dry(causes(2), host, tmp_path, 3)
    assert all(r["op"] == "would_file" and r["capped"] is True and "count_unreadable" in r["note"] for r in res)
    assert not {"create", "comment", "reopen"} & set(host.calls) and not host.issues
    assert not Outbox.at(tmp_path).path.exists()


def test_icap_ac11_a_pre_bound_cause_counts_as_no_create(tmp_path: Path) -> None:  # ICAP-AC11, PBD-AC8; AC 9
    host = Recorder()
    host.create(REPO, "slow_step", "x\ntempergraph:bind=demo/slow_step", ["bug"])
    host.add_comment(REPO, 1, "hello", "person", "2026-01-01T00:00:00Z")
    host.calls.clear()
    ds = [decide(friction(cause="slow_step", fingerprint="0" * 16), [], REPO), *causes(2)]
    res = dry(ds, host, tmp_path, 2)
    assert [r["op"] for r in res] == ["would_bind", "would_file", "would_file"]
    assert all("capped" not in r for r in res)
    assert "create" not in host.calls and len(host.issues) == 1


def test_icap_ac11_a_cause_that_a_filing_would_mute_takes_no_place_under_the_cap(tmp_path: Path) -> None:  # ICAP-AC11
    host = Recorder()
    ds = causes(3)
    host.create(REPO, "old", filing.body([ds[0]], None, []), [LOOP_LABEL])
    host.issues[0].update(created_at=(NOW - timedelta(days=3)).isoformat())
    host.close(REPO, 1, "not_planned", (NOW - timedelta(days=1)).isoformat())
    host.calls.clear()
    res = dry(ds, host, tmp_path, 2)
    assert [r["op"] for r in res] == ["would_file"] * 3
    assert all("capped" not in r for r in res)  # the muted cause is not counted, so both others fit a cap of 2
    assert not {"create", "comment", "reopen"} & set(host.calls) and len(host.issues) == 1
