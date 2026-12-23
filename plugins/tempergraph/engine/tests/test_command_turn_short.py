"""A short command does not wait for the machine's turn, takes a bounded slot, and its row names the tree it ran on
(TRS-B1 to TRS-B8; TRN-B25, TRN-B27)."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from tempergraph.durability.lock import RunLock
from tempergraph.run import command_turn
from tempergraph.run.checks import (
    CheckContext,
    _store,
    command_entries,
    command_run_from,
    reuse_key,
    store_rows,
)
from tempergraph.run.commands import CommandRun, ResolvedCommand

from .test_command_turn_checks import Fake, _ctx, _long_store
from .test_command_turn_checks import _declare as _declare_prefix
from .test_commands_left_to_the_gate import _record, base_repo  # noqa: F401
from .test_settings import go, row, spec


def _declare(repo: Path, prefix: str = "sleep") -> None:
    """`prefix` is declared long, and the files `0.2` and `0.3` exist, so `sleep 0.2` names a path (TRS-B1)."""
    _declare_prefix(repo, prefix)
    for name in ("0.2", "0.3"):
        (repo / name).write_text("x")


def _failed(store: Path, argv: tuple[str, ...], seconds: float, *, killed: bool = False) -> None:
    """A record of a run that failed fast (exit code 1), or was killed at its limit."""
    r = CommandRun(argv=argv, exit_code=-9 if killed else 1, finished=not killed, timed_out=killed,
                   outcome="killed" if killed else "finished", limit_s=100, duration_s=seconds, prefix=argv[0])
    _store(store, "k", r)


def _forms(repo: Path, *entries: str, long: str = "sleep") -> None:
    """The repository declares `long` long and `entries` as the forms that take test files (TRS-B2)."""
    (repo / "tempergraph.commands.json").write_text(json.dumps(
        {"schema_version": 1, "long_commands": [long], "test_file_commands": list(entries)}), encoding="utf-8")


def _word(ctx: CheckContext, text: str, limit: float = 100.0) -> str:
    cmd = ctx.resolve(text)
    assert isinstance(cmd, ResolvedCommand), cmd
    return ctx._turn_word(cmd, limit)


def _states(calls: list[dict[str, Any]]) -> list[str]:
    return [c["state"] for c in calls]


# -- a command the records show short does not wait (TRS-AC1, N1 a) ---------------------------------------------

def test_trs_ac1_a_command_the_records_show_short_starts_beside_another_runs_long_command(
        base_repo: tuple[Path, str], tmp_path: Path) -> None:  # noqa: F811
    repo, base = base_repo
    _declare(repo)
    ctx, calls, held = _ctx(repo, tmp_path, base, store=_long_store(tmp_path, seconds=5), holder=True, wait_s=2,
                            fake=Fake())
    r = ctx.run("sleep 0.2", timeout_s=100)
    assert r.finished and not r.turn_spent and calls == []
    assert r.turn == "recorded_short" and r.to_json()["turn"] == "recorded_short"
    assert held is not None and command_turn.held_by_other(tmp_path / "home", "wf/me", tmp_path / "me.lock")
    held[0].release()
    ctx.cleanup()


def test_trs_ac1_a_declared_command_with_no_record_waits_and_the_record_says_why(
        base_repo: tuple[Path, str], tmp_path: Path) -> None:  # noqa: F811
    repo, base = base_repo
    _declare(repo)
    ctx, calls, held = _ctx(repo, tmp_path, base, store=tmp_path / "none.jsonl", holder=True, wait_s=2, fake=Fake())
    r = ctx.run("sleep 0.2", timeout_s=100)
    assert r.turn_spent and _states(calls) == ["waiting", "spent"]
    assert {c["why"] for c in calls} == {"declared"} and r.turn == "declared"
    assert held is not None
    held[0].release()
    ctx.cleanup()


def test_trs_ac1_a_command_recorded_short_that_runs_past_the_threshold_is_long_at_its_next_start(
        base_repo: tuple[Path, str], tmp_path: Path) -> None:  # noqa: F811
    repo, base = base_repo
    _declare(repo)
    store = tmp_path / "runs.jsonl"
    _record(store, ("sleep", "0.3"), 0.01)  # one quick run on record: 0.01 s of a threshold of 0.1 s
    ctx, calls, held = _ctx(repo, tmp_path, base, store=store, holder=True, wait_s=2, fake=Fake())
    ctx.short_share = 0.001  # the threshold is 0.001 of the 100 s it can be given
    first = ctx.run("sleep 0.3", timeout_s=100)
    assert first.finished and first.turn == "recorded_short" and calls == []  # nothing is killed or held up
    assert first.duration_s > 0.1  # it ran past the threshold; its row says so (KIL-B22)
    assert _word(ctx, "sleep 0.3") == "recorded_long"
    second = ctx.run("sleep 0.3", timeout_s=100)
    assert second.turn_spent and second.turn == "recorded_long" and _states(calls) == ["waiting", "spent"]
    assert {c["why"] for c in calls} == {"recorded_long"}
    assert held is not None
    held[0].release()
    ctx.cleanup()


def test_trs_ac1_a_declared_prefix_alone_is_a_whole_suite_and_takes_the_turn_whatever_its_records_say(
        base_repo: tuple[Path, str], tmp_path: Path) -> None:  # noqa: F811
    repo, base = base_repo
    _declare(repo)
    store = tmp_path / "runs.jsonl"
    _record(store, ("sleep",), 1.0)
    ctx, calls, held = _ctx(repo, tmp_path, base, store=store, holder=True, wait_s=2, fake=Fake())
    assert _word(ctx, "sleep") == "declared"
    (repo / "tempergraph.commands.json").unlink()
    assert _word(ctx, "sleep") == ""  # nothing declares it: not long (TRN-B25)
    _declare(repo)
    r = ctx.run("sleep", timeout_s=100)
    assert r.turn_spent and _states(calls) == ["waiting", "spent"]
    assert held is not None
    held[0].release()
    ctx.cleanup()


# -- a declared form that names only test files (TRS-AC2, N1) -----------------------------------------------------

def test_trs_ac2_a_command_naming_only_existing_files_of_a_declared_form_is_short(
        base_repo: tuple[Path, str], tmp_path: Path) -> None:  # noqa: F811
    repo, base = base_repo
    _forms(repo, "sleep")
    (repo / "0.2").write_text("x")
    ctx, calls, held = _ctx(repo, tmp_path, base, store=tmp_path / "none.jsonl", holder=True, wait_s=2, fake=Fake())
    r = ctx.run("sleep 0.2", timeout_s=100)  # no record, the turn is held by another run
    assert r.finished and r.turn == "listed_files" and calls == []
    assert held is not None
    held[0].release()
    ctx.cleanup()


def test_trs_ac2_every_other_shape_of_a_declared_command_is_long(base_repo: tuple[Path, str], tmp_path: Path) -> None:  # noqa: F811
    repo, base = base_repo
    _forms(repo, "sleep", "cd sub && sleep")
    for name in ("a.t", "b.t", "c.t"):
        (repo / name).write_text("x")
    (repo / "sub").mkdir(exist_ok=True)
    (repo / "sub" / "d.t").write_text("x")
    ctx, _, _ = _ctx(repo, tmp_path, base, store=tmp_path / "none.jsonl")
    assert _word(ctx, "sleep a.t b.t c.t") == "listed_files"
    assert _word(ctx, "sleep a.t::one") == "listed_files"  # a test of a file
    assert _word(ctx, "cd sub && sleep d.t") == "listed_files"
    assert _word(ctx, "sleep d.t") == "declared"  # a file of another folder
    assert _word(ctx, "sleep a.t -x") == "declared"  # an option
    assert _word(ctx, "sleep sub") == "declared"  # a folder
    assert _word(ctx, "sleep missing.t") == "declared"  # a file that is not there
    ctx.short_files = 2
    assert _word(ctx, "sleep a.t b.t") == "listed_files" and _word(ctx, "sleep a.t b.t c.t") == "declared"
    (repo / "tempergraph.commands.json").write_text("not json")
    assert _word(ctx, "sleep a.t") == ""  # no declaration at all
    _declare(repo)
    assert _word(ctx, "sleep a.t") == "declared"  # long_commands alone lists no form
    ctx.cleanup()


def test_trs_ac2_a_command_of_a_form_that_a_record_shows_long_is_long(
        base_repo: tuple[Path, str], tmp_path: Path) -> None:  # noqa: F811
    repo, base = base_repo
    _forms(repo, "sleep")
    (repo / "a.t").write_text("x")
    store = tmp_path / "runs.jsonl"
    ctx, _, _ = _ctx(repo, tmp_path, base, store=store)
    assert _word(ctx, "sleep a.t") == "listed_files"
    _record(store, ("sleep", "a.t"), 60.0)
    assert _word(ctx, "sleep a.t") == "recorded_long"
    _record(store, ("sleep", "a.t"), 100.0, killed=True)
    assert _word(ctx, "sleep a.t") == "recorded_long"
    ctx.cleanup()


# -- the bound on short commands (TRS-AC3, N2) ---------------------------------------------------------------------

def _slots(tmp_path: Path, runs: int) -> list[RunLock]:
    """`runs` other runs that each hold one short slot now."""
    held = []
    for i in range(runs):
        lock = RunLock(tmp_path / f"other{i}.lock").acquire()
        got = command_turn.try_short(tmp_path / "home", f"wf/other{i}", lock.path, 99)
        assert got is not None and got.token
        held.append(lock)
    return held


def test_trs_ac3_a_short_command_waits_while_the_slots_are_held_by_other_runs_and_starts_when_one_ends(
        base_repo: tuple[Path, str], tmp_path: Path) -> None:  # noqa: F811
    repo, base = base_repo
    _declare(repo)
    others = _slots(tmp_path, 2)
    fake = Fake(release_at=3, on_release=others[0].release)
    ctx, calls, _ = _ctx(repo, tmp_path, base, store=_long_store(tmp_path, seconds=5), wait_s=60, fake=fake)
    fake.ctx = ctx
    r = ctx.run("sleep 0.2", timeout_s=100)
    assert r.finished and not r.turn_spent and r.turn == "recorded_short"
    assert _states(calls) == ["waiting", "taken"] and calls[1]["waited_s"] >= 3 and {c["why"] for c in calls} == {"recorded_short"}
    assert r.waited_s >= 3
    others[1].release()
    ctx.cleanup()


def test_trs_ac3_a_wait_for_a_slot_that_reaches_its_bound_is_a_spent_turn(
        base_repo: tuple[Path, str], tmp_path: Path) -> None:  # noqa: F811
    repo, base = base_repo
    _declare(repo)
    others = _slots(tmp_path, 2)
    ctx, calls, _ = _ctx(repo, tmp_path, base, store=_long_store(tmp_path, seconds=5), wait_s=2, fake=Fake())
    r = ctx.run("sleep 0.2", timeout_s=100)
    assert r.turn_spent and r.not_started and _states(calls) == ["waiting", "spent"]
    for lock in others:
        lock.release()
    ctx.cleanup()


def test_trs_ac3_the_bound_is_the_setting_and_commands_of_its_own_run_never_wait(
        base_repo: tuple[Path, str], tmp_path: Path) -> None:  # noqa: F811
    repo, base = base_repo
    _declare(repo)
    others = _slots(tmp_path, 1)
    ctx, calls, _ = _ctx(repo, tmp_path, base, store=_long_store(tmp_path, seconds=5), wait_s=2, fake=Fake())
    ctx.short_slots = 2  # one other run holds a slot of two: it starts
    assert ctx.run("sleep 0.2", timeout_s=100).finished and calls == []
    ctx.short_slots = 1  # one of one: it waits
    assert ctx.run("sleep 0.2", timeout_s=100).turn_spent and _states(calls) == ["waiting", "spent"]
    others[0].release()
    mine = RunLock(tmp_path / "me.lock").acquire()  # slots of the context's own run are not counted
    own = command_turn.try_short(tmp_path / "home", "wf/me", mine.path, 1)
    assert own is not None
    ctx2, calls2, _ = _ctx(repo, tmp_path, base, store=_long_store(tmp_path, seconds=5), wait_s=2, fake=Fake(), tag="b")
    ctx2.short_slots = 1
    assert ctx2.run("sleep 0.2", timeout_s=100).finished and calls2 == []
    mine.release()
    ctx.cleanup()
    ctx2.cleanup()


def test_trs_ac3_a_slot_goes_when_the_command_ends_and_when_its_run_is_gone(
        base_repo: tuple[Path, str], tmp_path: Path) -> None:  # noqa: F811
    repo, base = base_repo
    _declare(repo)
    home = tmp_path / "home"
    ctx, _, _ = _ctx(repo, tmp_path, base, store=_long_store(tmp_path, seconds=5))
    assert ctx.run("sleep 0.2", timeout_s=100).finished
    assert not (home / "locks" / "command-turn" / "short.json").exists()  # released when the command ended
    gone = _slots(tmp_path, 1)
    other = RunLock(tmp_path / "x.lock").acquire()
    assert command_turn.try_short(home, "wf/x", other.path, 1) is None  # the slot of a live run is held
    gone[0].release()
    got = command_turn.try_short(home, "wf/x", other.path, 1)
    assert got is not None and got.token  # a run that is gone frees its slot (TRS-B3)
    other.release()
    ctx.cleanup()


def test_trs_ac3_a_preview_leaves_a_short_command_to_the_gate_when_no_slot_is_free(
        base_repo: tuple[Path, str], tmp_path: Path) -> None:  # noqa: F811
    repo, base = base_repo
    _declare(repo)
    others = _slots(tmp_path, 2)
    ctx, calls, _ = _ctx(repo, tmp_path, base, store=_long_store(tmp_path, seconds=5))
    ctx.preview = True
    left = ctx.run("sleep 0.2", timeout_s=100)
    assert left.left_to_gate and left.not_started and calls == []
    others[0].release()
    started = ctx.run("sleep 0.2", timeout_s=100)
    assert started.finished and not started.left_to_gate
    others[1].release()
    ctx.cleanup()


# -- the key names the tree the command ran on (TRS-AC4, N3) --------------------------------------------------------

def test_trs_ac4_a_file_changed_during_the_wait_gives_a_row_that_names_the_tree_the_command_ran_on(
        base_repo: tuple[Path, str], tmp_path: Path) -> None:  # noqa: F811
    repo, base = base_repo
    _declare(repo)
    store = tmp_path / "runs.jsonl"
    fake = Fake(release_at=5)
    ctx, calls, held = _ctx(repo, tmp_path, base, store=store, holder=True, fake=fake)
    assert held is not None

    def change() -> None:
        (repo / "extra.txt").write_text("changed while the command waited\n")
        command_turn.release(tmp_path / "home", held[1])

    fake.on_release = change
    cmd = ctx.resolve("sleep 0.2")
    assert isinstance(cmd, ResolvedCommand)
    before = reuse_key(cmd, repo, [], [])
    r = ctx.run("sleep 0.2", timeout_s=100, reuse=True)
    after = reuse_key(cmd, repo, [], [])
    assert before != after and r.finished and r.waited_s >= 5 and r.tree_moved
    keys = [row_["key"] for row_ in store_rows(store)]
    assert keys == [after]  # the stored key is that of the tree it ran on, not of the tree at the ask
    assert r.to_json()["tree_moved"] is True
    entry = command_entries([r.to_json()])[0][0]
    assert entry["tree_moved"] is True and entry["turn"] == "declared" and entry["waited_s"] >= 5
    held[0].release()
    ctx.cleanup()


def test_trs_ac4_a_tree_that_did_not_change_during_the_wait_is_not_marked(
        base_repo: tuple[Path, str], tmp_path: Path) -> None:  # noqa: F811
    repo, base = base_repo
    _declare(repo)
    store = tmp_path / "runs.jsonl"
    fake = Fake(release_at=5)
    ctx, calls, held = _ctx(repo, tmp_path, base, store=store, holder=True, fake=fake)
    assert held is not None
    fake.on_release = lambda: command_turn.release(tmp_path / "home", held[1])
    cmd = ctx.resolve("sleep 0.2")
    assert isinstance(cmd, ResolvedCommand)
    r = ctx.run("sleep 0.2", timeout_s=100, reuse=True)
    assert r.finished and not r.tree_moved and "tree_moved" not in r.to_json()
    assert [row_["key"] for row_ in store_rows(store)] == [reuse_key(cmd, repo, [], [])]
    assert command_run_from(r.to_json()).tree_moved is False
    held[0].release()
    ctx.cleanup()


# -- records say what waited and why (TRS-AC5, N4) ------------------------------------------------------------------

def test_trs_ac5_a_command_that_took_no_turn_has_its_closed_word_and_one_nothing_declares_has_none(
        base_repo: tuple[Path, str], tmp_path: Path) -> None:  # noqa: F811
    repo, base = base_repo
    store = _long_store(tmp_path, seconds=5)
    ctx, calls, _ = _ctx(repo, tmp_path, base, store=store)
    r = ctx.run("sleep 0.2", timeout_s=100)  # nothing declares it and its record is short
    assert r.finished and r.turn == "" and "turn" not in r.to_json()
    _declare(repo)
    short = ctx.run("sleep 0.2", timeout_s=100)
    assert short.turn == "recorded_short"
    entries = command_entries([r.to_json(), short.to_json()])[0]
    assert "turn" not in entries[0] and entries[1]["turn"] == "recorded_short" and "waited_s" not in entries[1]
    ctx.cleanup()


# -- the settings (TRS-AC6, N2) ---------------------------------------------------------------------------------------

def test_trs_ac6_the_two_settings_have_their_defaults_and_bounds() -> None:
    res, findings = go(spec())
    assert findings == []
    assert res.values["run.command_turn_short_files"] == 40 and res.values["run.command_turn_short_slots"] == 2
    for key, bad, good in (("run.command_turn_short_files", (0, 1001), (1, 1000)),
                           ("run.command_turn_short_slots", (0, 17), (1, 16))):
        for value in bad:
            assert [f.code for f in go(spec(), {key: value})[1]] == ["setting_value"]
        for value in good:
            assert go(spec(), {key: value})[1] == []
    res, _ = go(spec(), {"run.command_turn_short_slots": 3})
    assert row(res, "run.command_turn_short_slots")["layer"] == "flag"


# -- options alone are the whole suite (TRS-AC1) ------------------------------------------------------------------

def test_trs_ac1_a_prefix_with_options_alone_is_long_whatever_its_records_say(
        base_repo: tuple[Path, str], tmp_path: Path) -> None:  # noqa: F811
    repo, base = base_repo
    _declare(repo)
    store = tmp_path / "runs.jsonl"
    for argv in (("sleep", "-q"), ("sleep", "-q", "-x"), ("sleep", "-k", "0.2"), ("sleep", "-q", "0.2")):
        _failed(store, argv, 2.0)  # a failed run of 2 s proves nothing for a command that names no path
    ctx, calls, held = _ctx(repo, tmp_path, base, store=store, holder=True, wait_s=2, fake=Fake())
    for text in ("sleep -q", "sleep -q -x", "sleep -k 0.2", "sleep -q 0.2"):
        assert _word(ctx, text) == "declared", text
    r = ctx.run("sleep -q -x", timeout_s=100)
    assert r.turn_spent and _states(calls) == ["waiting", "spent"]
    assert held is not None
    held[0].release()
    ctx.cleanup()


def test_trs_ac1_a_command_that_names_a_path_is_short_by_a_failed_fast_record_and_never_by_a_killed_one(
        base_repo: tuple[Path, str], tmp_path: Path) -> None:  # noqa: F811
    repo, base = base_repo
    _declare(repo)
    store = tmp_path / "runs.jsonl"
    _failed(store, ("sleep", "0.2", "-q"), 2.0)  # base proofs fail fast by design: a failed record counts
    ctx, calls, held = _ctx(repo, tmp_path, base, store=store, holder=True, wait_s=2, fake=Fake())
    assert _word(ctx, "sleep 0.2 -q") == "recorded_short"
    r = ctx.run("sleep 0.2 -q", timeout_s=100)  # a path first, then an option: starts beside the holder
    assert r.turn == "recorded_short" and not r.turn_spent and calls == []
    _failed(store, ("sleep", "0.3", "-q"), 2.0, killed=True)
    assert _word(ctx, "sleep 0.3 -q") == "recorded_long"
    assert held is not None
    held[0].release()
    ctx.cleanup()
