"""The one rule that says a command is long (LTG-B8), read by the preview and by the turn."""
from __future__ import annotations

from pathlib import Path

from tempergraph.run.checks import command_counts, is_long, store_rows

from .test_commands_left_to_the_gate import _preview, _record, base_repo  # noqa: F401

ARGV = ("sleep", "9")


def _rows(store: Path):  # type: ignore[no-untyped-def]
    return store_rows(store)


def test_ltg_ac8_a_killed_record_and_a_record_over_the_share_are_long(tmp_path: Path) -> None:  # LTG-AC8 (LTG-B8)
    killed, over, within = tmp_path / "k.jsonl", tmp_path / "o.jsonl", tmp_path / "w.jsonl"
    _record(killed, ARGV, 100.0, killed=True)
    _record(over, ARGV, 90.0)
    _record(within, ARGV, 60.0)
    assert is_long(_rows(killed), ARGV, None, 100.0, 0.8) == 100.0
    assert is_long(_rows(over), ARGV, None, 100.0, 0.8) == 90.0
    assert is_long(_rows(within), ARGV, None, 100.0, 0.8) is None


def test_ltg_ac8_a_command_with_no_record_is_not_long(tmp_path: Path) -> None:  # LTG-AC8 (LTG-B8)
    store = tmp_path / "r.jsonl"
    _record(store, ("other",), 500.0)
    assert is_long(_rows(store), ARGV, None, 100.0, 0.8) is None
    assert is_long([], ARGV, None, 100.0, 0.8) is None


def test_ltg_ac8_the_preview_and_the_turn_read_the_same_answer(base_repo: tuple[Path, str],  # noqa: F811
                                                                tmp_path: Path) -> None:  # LTG-AC8 (LTG-B8)
    repo, base = base_repo
    store = tmp_path / "runs.jsonl"
    _record(store, ("sleep", "9"), 90.0)
    ctx = _preview(repo, tmp_path, base, store, share=0.8)
    heavy = ctx._recorded_heavy(ctx.resolve("sleep 9"), 100.0)  # type: ignore[arg-type]
    assert heavy == (90.0,)
    assert is_long(_rows(store), ARGV, None, 100.0, 0.8) == 90.0
    ctx.cleanup()


def test_ltg_ac8_a_command_left_for_the_turn_counts_under_left_to_gate(base_repo: tuple[Path, str],  # noqa: F811
                                                                         tmp_path: Path) -> None:  # LTG-AC8 (LTG-B7)
    repo, base = base_repo
    store = tmp_path / "runs.jsonl"
    _record(store, ("sleep", "9"), 90.0)
    ctx = _preview(repo, tmp_path, base, store, share=0.8)
    r = ctx.run("sleep 9", timeout_s=100)
    ctx.cleanup()
    assert r.left_to_gate
    assert command_counts([r.to_json()])["left_to_gate"] == 1
