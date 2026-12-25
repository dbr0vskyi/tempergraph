"""The loop child keeps the drafts of a thread's dry run and names them in its records
(LFS-AC11, LFS-AC12, LFS-AC13, ISS-B10, ICAP-AC11), through `child.process`."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

import pytest

from tempergraph.improve import child
from tempergraph.improve.codehost import MemoryCodeHost
from tempergraph.store.layout import run_dir

from .test_cause_bindings_run import CANARY, REPO, rows_of, run_one, seed
from .test_cause_prebinding import _person

DRY = {"dry_run": True}
CAUSES = ("slow_step", "other_step", "third_step")
TEXT_KEYS = {"body", "text", "comment", "labels"}


class NoWrites(MemoryCodeHost):
    """A host that fails the test on any write once `armed` (after the fixture has seeded it)."""

    armed = False

    def create(self, repo: str, title: str, body: str, labels: list[str]) -> str:
        assert not self.armed, "a create was sent"
        return super().create(repo, title, body, labels)

    def comment(self, repo: str, number: int, body: str) -> str:
        raise AssertionError("a comment was sent")

    def reopen(self, repo: str, number: int) -> None:
        raise AssertionError("a reopen was sent")


def mixed_host(host: NoWrites) -> None:
    """slow_step: an open loop issue (would_comment); other_step: one person's issue (would_bind); third_step: new."""
    seed(host, [], closed_days_ago=None)
    _person(host, f"bug: other_step {CANARY}", f"it is slow {CANARY}\ntempergraph:bind=demo/other_step")
    host.armed = True


def write_run_log(root: Path, n: int) -> None:
    """A run log with free text in it (ISS-B10)."""
    path = run_dir(root, "demo", f"F-{n}") / "run.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    rows = [{"kind": "run_started", "ts": "2026-11-25T04:00:00+00:00", "unit": "", "label": CANARY},
            {"kind": "task", "ts": "2026-11-25T04:00:01+00:00", "unit": "", "request": f"Write the notes {CANARY}"},
            {"kind": "check", "ts": "2026-11-25T04:01:01+00:00", "unit": "draft", "attempt": 1, "result": "fail",
             "notes": f"pytest said {CANARY}", "evidence": CANARY}]
    path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")


def would_rows(root: Path, n: int) -> list[dict[str, Any]]:
    return [r for r in rows_of(root, n) if str(r.get("op")).startswith("would_")]


def test_lfs_ac11_every_record_names_its_draft_and_holds_no_text(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # LFS-AC11, ISS-B10, PBD-AC8
    host = NoWrites()
    mixed_host(host)
    root = tmp_path / ".tempergraph"
    write_run_log(root, 1)
    run_one(tmp_path, monkeypatch, host, 1, root=root, causes=CAUSES, ticket=DRY)
    rows = would_rows(root, 1)
    assert sorted(r["op"] for r in rows) == ["would_bind", "would_comment", "would_file"]
    folder = run_dir(root, "demo", "F-1")
    for r in rows:
        assert "draft" in r, r
        assert (folder / r["draft"]).is_file() and not Path(r["draft"]).is_absolute() and ".." not in r["draft"]
        assert not TEXT_KEYS & set(r), r
        # a candidate is a reference, a source kind and field names; a source searched or unread is a kind (PBD-B14)
        assert all(isinstance(v, str | int | bool) for k, v in r.items() if k not in ("related", "searched", "unread"))
        assert all(isinstance(r.get(k, []), list) for k in ("related", "searched", "unread"))
    # the findings of one cause hold the same path: one file each, three causes, three files
    assert len({r["draft"] for r in rows}) == 3
    # a canary of the run log and of the fixture's issues is in no record and no draft
    assert CANARY not in child.loop_log(root, "demo", "F-1").read_text(encoding="utf-8")
    for p in (folder / "loop" / "drafts").glob("*.json"):
        assert CANARY not in p.read_text(encoding="utf-8")
    kinds = {json.loads(p.read_text())["op"] for p in (folder / "loop" / "drafts").glob("*.json")}
    assert kinds == {"comment", "create"}


def test_lfs_ac12_drafts_sit_in_the_run_folder_owner_only_and_no_write_reaches_the_host(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # LFS-AC12
    host = NoWrites()
    mixed_host(host)
    root = tmp_path / ".tempergraph"
    run_one(tmp_path, monkeypatch, host, 1, root=root, causes=CAUSES, ticket=DRY)  # a write would raise
    folder = run_dir(root, "demo", "F-1")
    files = sorted((folder / "loop" / "drafts").glob("*.json"))
    assert [p.name for p in files] == ["f1-1.json", "f1-2.json", "f1-3.json"]
    assert {r["draft"] for r in would_rows(root, 1)} == {f"loop/drafts/{p.name}" for p in files}
    if os.name == "posix":
        for p in files:
            assert p.stat().st_mode & 0o777 == 0o600
        d = folder / "loop" / "drafts"  # the folders above it are the run's own, made before the child wrote
        assert d.stat().st_mode & 0o777 == 0o700, d
    docs = [json.loads(p.read_text()) for p in files]
    assert all({"op", "repo", "body"} <= set(d) for d in docs)
    assert all({"title", "labels"} <= set(d) for d in docs if d["op"] == "create")
    assert all("number" in d for d in docs if d["op"] == "comment")
    assert not [i for i in host.issues if i["title"].startswith("[loop] demo: third_step")]


def test_lfs_ac13_a_second_exit_of_the_thread_leaves_the_first_exits_drafts(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # LFS-AC13
    host = NoWrites()
    mixed_host(host)
    root = tmp_path / ".tempergraph"
    run_one(tmp_path, monkeypatch, host, 1, root=root, causes=CAUSES, ticket=DRY)
    folder = run_dir(root, "demo", "F-1") / "loop" / "drafts"
    first = {p.name: p.read_bytes() for p in folder.glob("*.json")}
    first_paths = {r["draft"] for r in would_rows(root, 1)}
    run_one(tmp_path, monkeypatch, host, 1, root=root, causes=CAUSES, ticket=DRY)
    assert all((folder / name).read_bytes() == data for name, data in first.items())
    second = {p.name for p in folder.glob("*.json")} - set(first)
    assert len(second) == 3
    all_paths = [r["draft"] for r in would_rows(root, 1)]
    assert set(all_paths[3:]) == {f"loop/drafts/{n}" for n in second}
    assert set(all_paths[:3]) == first_paths and not first_paths & set(all_paths[3:])


def test_a_real_filing_keeps_no_draft(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # LFS-B13
    host = MemoryCodeHost()
    root = tmp_path / ".tempergraph"
    run_one(tmp_path, monkeypatch, host, 1, root=root, causes=("slow_step",))
    assert not (run_dir(root, "demo", "F-1") / "loop" / "drafts").exists()


def test_icap_ac11_the_summary_and_the_cap_keep_their_figures(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # ICAP-AC11
    host = NoWrites()
    mixed_host(host)
    root = tmp_path / ".tempergraph"
    causes = (*CAUSES, "fourth_step", "fifth_step")
    run_one(tmp_path, monkeypatch, host, 1, root=root, causes=causes, ticket={**DRY, "issue_cap": 1})
    rows = would_rows(root, 1)
    assert sorted(r["op"] for r in rows) == ["would_bind", "would_comment", *["would_file"] * 3]
    creates = [r for r in rows if r["op"] == "would_file"]
    assert sorted(bool(r.get("capped")) for r in creates) == [False, True, True]  # only creates take a place
    summary = [r for r in child.loop_log(root, "demo", "F-1").read_text().splitlines() if '"loop_summary"' in r]
    s = json.loads(summary[-1])
    assert s["kind"] == "loop_summary" and s["filed"] == 0 and s["capped"] == 0 and s["issue_cap"] == 1
    assert len(host.issues) == 3 and all(i["repo"] == REPO for i in host.issues)  # nothing was written
