"""The one rule that says a command is long (LTG-B8), read by the preview and by the turn."""
from __future__ import annotations

from pathlib import Path

from tempergraph.run.checks import command_counts, is_long, is_short, store_rows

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
    # the preview's rule is unchanged: no record leaves nothing to the gate
    store = tmp_path / "r.jsonl"
    _record(store, ("other",), 500.0)
    assert is_long(_rows(store), ARGV, None, 100.0, 0.8) is None
    assert is_long([], ARGV, None, 100.0, 0.8) is None


def test_ltg_ac8_the_preview_reads_is_long_and_the_turn_reads_is_short(base_repo: tuple[Path, str],  # noqa: F811
                                                                        tmp_path: Path) -> None:  # LTG-AC8 (LTG-B8), TRN-AC14
    repo, base = base_repo
    store = tmp_path / "runs.jsonl"
    _record(store, ("sleep", "9"), 90.0)
    ctx = _preview(repo, tmp_path, base, store, share=0.8)
    ctx.turn_home, ctx.turn_lock = tmp_path / "home", tmp_path / "me.lock"
    cmd = ctx.resolve("sleep 9")
    heavy = ctx._recorded_heavy(cmd, 100.0)  # type: ignore[arg-type]
    assert heavy == (90.0,)
    assert ctx._long(cmd, 100.0) is True  # type: ignore[arg-type]
    other = ctx.resolve("sleep 8")  # no record, no declaration: not long, not heavy
    assert ctx._recorded_heavy(other, 100.0) is None  # type: ignore[arg-type]
    assert ctx._long(other, 100.0) is False  # type: ignore[arg-type]
    (repo / "tempergraph.commands.json").write_text('{"schema_version": 1, "long_commands": ["sleep 8"]}')
    assert ctx._long(other, 100.0) is True  # type: ignore[arg-type]  # declared: long for the turn
    assert ctx._recorded_heavy(other, 100.0) is None  # type: ignore[arg-type]  # not heavy for the preview
    assert ctx._long(cmd, 100.0) is True  # type: ignore[arg-type]  # recorded long stays long
    ctx.turn_home = None  # a context with no turn takes none
    assert ctx._long(other, 100.0) is False  # type: ignore[arg-type]
    ctx.cleanup()


def test_trn_ac1_a_command_is_short_only_when_its_records_show_it(tmp_path: Path) -> None:  # TRN-AC1 (TRN-B25)
    store = tmp_path / "r.jsonl"
    assert not is_short([], ARGV, None, 100.0, 0.25)  # no record: not short
    _record(store, ("other",), 1.0)
    assert not is_short(_rows(store), ARGV, None, 100.0, 0.25)  # another command's row counts for nothing
    _record(store, ARGV, 10.0)
    assert is_short(_rows(store), ARGV, None, 100.0, 0.25)
    _record(store, ARGV, 60.0)
    _record(store, ARGV, 5.0)
    assert not is_short(_rows(store), ARGV, None, 100.0, 0.25)  # the longest decides, not the latest
    assert not is_short(_rows(store), ARGV, "sub", 100.0, 0.25)  # another folder


def test_trn_ac1_a_killed_run_or_a_run_at_half_the_limit_is_not_short(tmp_path: Path) -> None:  # TRN-AC1 (TRN-B25)
    killed, half, late = tmp_path / "k.jsonl", tmp_path / "h.jsonl", tmp_path / "l.jsonl"
    _record(killed, ARGV, 1.0, killed=True)
    _record(half, ARGV, 50.0)
    _record(late, ARGV, 50.0)
    _record(late, ARGV, 80.0)
    assert not is_short(_rows(killed), ARGV, None, 100.0, 0.25)
    assert not is_short(_rows(half), ARGV, None, 100.0, 0.25)
    assert not is_short(_rows(late), ARGV, None, 100.0, 0.25)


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
