"""Every finished command leaves a duration row that a call with no reuse never gets back (KIL-AC15, TRN-AC13; AC 2)."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any
from unittest import mock

from tempergraph.run import checks
from tempergraph.run.checks import CheckContext, run_alone

from .test_check_at_base import make
from .test_commands_left_to_the_gate import _record, _rows, base_repo  # noqa: F401


def _ctx(repo: Path, tmp_path: Path, base: str, store: Path, tag: str = "a", unit: str = "draft") -> CheckContext:
    ctx = make(repo, tmp_path, base, store=store, base_dir=tmp_path / f"bases-{tag}", tag=tag)
    ctx.unit = unit
    ctx.allow = (*ctx.allow, "sleep")
    return ctx


def _hashed() -> Any:
    return mock.patch.object(checks, "reuse_key", side_effect=AssertionError("a tree was hashed"))


def test_kil_ac15_a_finished_command_without_reuse_leaves_a_row_with_no_key(
        base_repo: tuple[Path, str], tmp_path: Path) -> None:  # noqa: F811
    # KIL-AC15 (KIL-B22), AC 2
    repo, base = base_repo
    store = tmp_path / "runs.jsonl"
    ctx = _ctx(repo, tmp_path, base, store)
    with _hashed():
        r = ctx.run("sleep 0.1")
    assert r.finished
    rows = _rows(store)
    assert len(rows) == 1
    row = rows[0]
    assert row["key"] == "" and row["no_reuse"] is True and row["at_base"] is False
    assert row["run"]["exit_code"] == 0 and row["run"]["finished"] is True and "duration_s" in row["run"]
    ctx.cleanup()


def test_kil_ac15_a_script_commands_context_leaves_the_same_row(
        base_repo: tuple[Path, str], tmp_path: Path) -> None:  # noqa: F811
    # KIL-AC15, SCR-B13, AC 2
    repo, base = base_repo
    store = tmp_path / "runs.jsonl"
    ctx = _ctx(repo, tmp_path, base, store, unit="build")
    assert ctx.run("sleep 0.1", reuse=False).finished
    rows = _rows(store)
    assert len(rows) == 1 and rows[0]["no_reuse"] is True and rows[0]["key"] == ""
    ctx.cleanup()


def test_kil_ac15_a_preview_leaves_a_row_with_none_of_the_preview_fields(
        base_repo: tuple[Path, str], tmp_path: Path) -> None:  # noqa: F811
    # KIL-AC15, AC 2
    repo, base = base_repo
    store = tmp_path / "runs.jsonl"
    ctx = _ctx(repo, tmp_path, base, store)
    ctx.preview = True
    with _hashed():
        assert ctx.run("sleep 0.1").finished
    rows = _rows(store)
    assert len(rows) == 1 and rows[0]["no_reuse"] is True
    assert not {"preview", "item", "visit"} & set(rows[0])
    assert rows[0].get("unit") is None  # CLRD-B6: a command with no gate holds a null unit, not the preview's own unit
    ctx.cleanup()


def test_kil_ac15_a_command_at_the_base_leaves_a_row(base_repo: tuple[Path, str], tmp_path: Path) -> None:  # noqa: F811
    # KIL-AC15, AC 2
    repo, base = base_repo
    store = tmp_path / "runs.jsonl"
    ctx = _ctx(repo, tmp_path, base, store)
    with _hashed():
        r = ctx.run("pwd", at_base=True)
    assert r.finished and r.at_base
    rows = _rows(store)
    assert len(rows) == 1 and rows[0]["at_base"] is True and rows[0]["no_reuse"] is True and rows[0]["key"] == ""
    ctx.cleanup()


def test_kil_ac15_a_run_alone_leaves_a_row(base_repo: tuple[Path, str], tmp_path: Path) -> None:  # noqa: F811
    # KIL-AC15, AC 2
    repo, base = base_repo
    store = tmp_path / "runs.jsonl"
    ctx = _ctx(repo, tmp_path, base, store)
    r = run_alone(ctx, {"argv": ["sleep", "0.1"], "cwd": None}, tmp_path / "alone.out", 30)
    assert r is not None and r.finished
    assert len(_rows(store)) == 1
    ctx.cleanup()


def test_kil_ac15_a_call_with_reuse_leaves_a_row_with_its_key_and_is_answered_from_it(
        base_repo: tuple[Path, str], tmp_path: Path) -> None:  # noqa: F811
    # KIL-AC15, AC 2
    repo, base = base_repo
    store = tmp_path / "runs.jsonl"
    first = _ctx(repo, tmp_path, base, store, tag="1").run("sleep 0.1", reuse=True)
    rows = _rows(store)
    assert first.finished and len(rows) == 1 and rows[0]["key"] != "" and not rows[0].get("no_reuse")
    second = _ctx(repo, tmp_path, base, store, tag="2").run("sleep 0.1", reuse=True)
    assert second.reused
    assert len(_rows(store)) == 1  # a command answered from an earlier run leaves no row


def test_kil_ac15_a_listed_exit_code_leaves_a_row_that_is_never_returned(
        base_repo: tuple[Path, str], tmp_path: Path) -> None:  # noqa: F811
    # KIL-AC15 (KIL-B23), AC 2
    repo, base = base_repo
    store = tmp_path / "runs.jsonl"
    cmd = "git show HEAD:absent.txt"
    for n in (1, 2):
        ctx = _ctx(repo, tmp_path, base, store, tag=str(n))
        ctx.no_reuse_exit_codes = {"git show": (128,)}
        r = ctx.run(cmd, reuse=True)
        assert r.exit_code == 128 and not r.reused
    rows = _rows(store)
    assert len(rows) == 2 and all(x["no_reuse"] is True for x in rows)


def test_kil_ac15_a_no_reuse_row_is_never_returned_to_a_later_reuse_call(
        base_repo: tuple[Path, str], tmp_path: Path) -> None:  # noqa: F811
    # KIL-AC15 (KIL-B23), AC 2
    repo, base = base_repo
    store = tmp_path / "runs.jsonl"
    for at_base in (False, True):
        _ctx(repo, tmp_path, base, store, tag=f"a{at_base}").run("pwd", at_base=at_base)
        again = _ctx(repo, tmp_path, base, store, tag=f"b{at_base}").run("pwd", reuse=True, at_base=at_base)
        assert again.finished and not again.reused, at_base
        assert checks._stored(store, "", at_base=at_base) is None


def test_kil_ac15_a_preview_that_leaves_a_command_to_the_gate_leaves_no_row(
        base_repo: tuple[Path, str], tmp_path: Path) -> None:  # noqa: F811
    # KIL-AC15, AC 2
    repo, base = base_repo
    store = tmp_path / "runs.jsonl"
    ctx = _ctx(repo, tmp_path, base, store)
    ctx.preview = True
    r = ctx.run("sleep 1", timeout_s=60, min_start_s=500)
    assert r.left_to_gate and not r.finished
    assert not store.exists() or _rows(store) == []


def test_trn_ac13_a_one_second_run_is_not_long_and_one_over_the_share_is(
        base_repo: tuple[Path, str], tmp_path: Path) -> None:  # noqa: F811
    # TRN-AC13 (TRN-B25), AC 2: the rows come from calls without reuse, not seeded
    repo, base = base_repo
    store = tmp_path / "runs.jsonl"
    ctx = _ctx(repo, tmp_path, base, store)
    ctx.turn_home, ctx.turn_lock = tmp_path / "home", tmp_path / "me.lock"
    cmd = ctx.resolve("sleep 0.1")
    assert not isinstance(cmd, checks.CommandRefusal)
    assert not ctx._long(cmd, 100)  # no record, no declaration
    assert ctx.run(cmd).finished
    assert not ctx._long(cmd, 100)  # it ran for well under a quarter of 100 s
    assert ctx._long(cmd, 0.05)  # the same record is over the share of a smaller limit
    # a record over the share, written by a call of the context with a limit it exceeds
    other = _ctx(repo, tmp_path, base, store, tag="o")
    other.turn_home, other.turn_lock = tmp_path / "home", tmp_path / "me.lock"
    other.run("sleep 0.5")
    c2 = other.resolve("sleep 0.5")
    assert not isinstance(c2, checks.CommandRefusal)
    assert other._long(c2, 1.0)
    rows = [json.loads(ln) for ln in store.read_text().splitlines()]
    assert all(r["no_reuse"] for r in rows)
    _ = _record  # the seeding helper is deliberately unused: no row here is seeded
