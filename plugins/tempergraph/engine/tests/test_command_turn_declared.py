"""Only a command recorded long or declared long takes the machine's turn; two real runs show it (TRN-B2, TRN-B25 to TRN-B27).

A holder run runs a declared long command (`python nap.py r1`) while a second run, started once the holder's command is
running, runs commands the repository did not declare: they start at once, with no wait, no spent turn and no pause.
"""
from __future__ import annotations

import json
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from tempergraph.api import Gate, Judge, Routing, Script, Step, Workflow
from tempergraph.constants import ExitCode
from tempergraph.executors.standins import standin
from tempergraph.run.checks import store_rows
from tempergraph.run.runner import start
from tempergraph.store.layout import run_dir, state_root_path

from .fixtures.killing_checks import NAPPLAN_ENV, scenario_check
from .fixtures.workflows import crit, named
from .test_command_killed import limit  # noqa: F401  (the calibrated room of the time tests)
from .test_command_turn_checks import _ctx, _declare, _long_store
from .test_command_turn_overlap import _no_kill, _pair
from .test_command_turn_runs import _commit_naps, _drive, _flow, _no_overlap, _second_repo, _setup
from .test_commands_left_to_the_gate import _record, base_repo  # noqa: F401
from .test_gate_back import A_DONE
from .test_run import NO_SLEEP, judge, records, registry


def _scenario_flow(lim: int) -> Any:
    """Step `a`, then step `b` whose check runs the calls of the plan file `NAPPLAN`."""
    units = {"a": Step(prompt="Do {request}", tools=["read"], gate=Gate(judge=Judge(stance="V."), criteria=[crit("c-a")])),
             "b": Step(prompt="Then {request}", tools=["read"],
                       gate=Gate(check=scenario_check, judge=Judge(stance="V."), criteria=[crit("c-b")],
                                 back_targets=["a"], check_timeout_s=lim))}
    return named(Workflow(order=["a", "b"], units=units, issue_repository="acme/x",
                          routing=Routing(description="A step whose check runs quick commands"),
                          allow_commands=["python"]))


def _script_flow(name: str) -> Any:
    return named(Workflow(
        order=["a", "s"], issue_repository="acme/x", allow_commands=["python"],
        routing=Routing(description="A step and a script whose command is quick"),
        units={"a": Step(prompt="Do {request}", tools=["read"], gate=Gate(judge=Judge(stance="V."), criteria=[crit("c-a")])),
               "s": Script(run=["python", "nap.py", name], gate=Gate())}))


def _waited_for(log: Path, text: str, seconds: float = 90) -> None:
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if log.exists() and text in log.read_text().splitlines():
            return
        time.sleep(0.05)
    raise AssertionError(f"{text!r} never reached {log}")


def _beside_a_holder(repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, second: Callable[[int], Any],
                     naps: dict[str, str],
                     calls: list[dict[str, Any]], holder_nap: str) -> tuple[Path, Any, Path]:
    """Run 1 (`T-1`, its repository declares `python nap.py` long) holds the turn with `nap.py r1`; once that command
    runs, run 2 (`T-2`, a repository with no declaration) starts and ends. Returns the log, run 2's outcome and its root."""
    other = _second_repo(tmp_path)
    _commit_naps(repo, {"r1": holder_nap})
    _commit_naps(other, naps, declared=False)
    log = _setup(tmp_path, monkeypatch, {}, {"r1": [{"cmd": "python nap.py r1", "limit": 20}]})
    plan = tmp_path / "napplan.json"
    plan.write_text(json.dumps({"calls": calls}))
    monkeypatch.setenv(NAPPLAN_ENV, str(plan))
    lim = limit(20)
    ex1 = standin("claude", steps=[A_DONE] * 4, judges=[judge()] * 4)
    ex2 = standin("claude", steps=[A_DONE] * 4, judges=[judge()] * 4)
    t1, b1 = _drive(lambda: start(_flow(lim), "T-1", {"request": "r1"}, repo, registry(ex1), NO_SLEEP))
    t1.start()
    _waited_for(log, "r1 start")  # the holder's command runs: its run holds the turn
    out2 = start(second(lim), "T-2", {"request": "r2"}, other, registry(ex2), NO_SLEEP)
    t1.join(timeout=240)
    assert b1 and b1[0].exit_code is ExitCode.FINISHED, b1 and b1[0].message
    return log, out2, other


def _calm(other: Path) -> list[Any]:
    """Run 2 recorded no wait, marked no run `turn_spent`, paused for no `machine_busy`; returns its rows of commands."""
    recs = records(other, "T-2")
    assert not [r for r in recs if r["kind"] == "turn_wait"], recs
    assert not [r for r in recs if r["kind"] == "check" and r.get("reason")]
    assert not [r for r in recs if r.get("turn_spent") or r.get("escalate") == "machine_busy"]
    rows = store_rows(run_dir(state_root_path(other), "demo", "T-2") / "command_runs.jsonl")
    assert not [r for r in rows if r["run"].get("turn_spent") or r["run"].get("waited_s")]
    return rows


def _calls(name: str, count: int = 1) -> list[dict[str, Any]]:
    return [{"cmd": f"python nap.py {name}", "limit": 20} for _ in range(count)]


def test_trn_ac13_an_undeclared_short_command_in_a_check_starts_at_once_beside_a_holder(
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # TRN-AC13 (TRN-B2), AC 1: two real runs; the second's check command has no record and no declaration
    log, out2, other = _beside_a_holder(repo, tmp_path, monkeypatch, _scenario_flow, {"q": "0"}, _calls("q"), "6")
    assert out2.exit_code is ExitCode.FINISHED, out2.message
    lines = log.read_text().splitlines()
    assert lines.index("q start") < lines.index("r1 end"), lines  # it started while the holder's command ran
    assert _calm(other)


def test_scr_ac9_an_undeclared_short_script_command_starts_at_once_beside_a_holder(
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # SCR-AC9 (SCR-B13), TRN-AC13 (TRN-B2), AC 1: the same for the command of a script unit
    log, out2, other = _beside_a_holder(repo, tmp_path, monkeypatch, lambda lim: _script_flow("q"), {"q": "0"}, [], "6")
    assert out2.exit_code is ExitCode.FINISHED, out2.message
    lines = log.read_text().splitlines()
    assert lines.index("q start") < lines.index("r1 end"), lines
    _calm(other)


def test_trn_ac13_twenty_quick_calls_of_a_check_cause_no_wait_and_no_pause(
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # TRN-AC13 (TRN-B2), AC 4: a stand-in for the git and gh calls of a check, while the turn is held for a declared command
    log, out2, other = _beside_a_holder(repo, tmp_path, monkeypatch, _scenario_flow, {"q": "0"}, _calls("q", 20), "8")
    assert out2.exit_code is ExitCode.FINISHED, out2.message
    lines = log.read_text().splitlines()
    assert lines.count("q end") == 20 and lines.index("r1 end") > lines.index("q start"), lines
    rows = _calm(other)
    assert len([r for r in rows if r["run"]["argv"][-1] == "q"]) == 20  # each call left its row (KIL-B22), none waited


@pytest.mark.parametrize("shared_root", [True, False], ids=["one-state-root", "two-state-roots"])
def test_trn_ac14_two_runs_with_declared_commands_take_turns_at_their_first_start(
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, shared_root: bool) -> None:
    # TRN-AC14 (TRN-B27), TRN-AC1, AC 1: no record in either thread; the declaration alone makes them take turns
    log, o1, o2, other = _pair(tmp_path, monkeypatch, repo, shared_root, ())
    assert o1.exit_code is ExitCode.FINISHED and o2.exit_code is ExitCode.FINISHED, (o1.message, o2.message)
    _no_overlap(log, "r1", "r2")
    _no_kill(repo, other)
    waits = [r["state"] for root, task in ((repo, "T-1"), (other, "T-2")) for r in records(root, task)
             if r["kind"] == "turn_wait"]
    assert sorted(waits) == ["taken", "waiting"]


def test_trn_ac13_a_command_that_ran_for_one_second_without_reuse_starts_at_once_at_its_next_start(
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # TRN-AC13 (TRN-B25), AC 2: the row comes from the first call of the check, not from a seed
    log, out2, other = _beside_a_holder(repo, tmp_path, monkeypatch, _scenario_flow, {"q1": "1"}, _calls("q1", 2), "10")
    assert out2.exit_code is ExitCode.FINISHED, out2.message
    lines = log.read_text().splitlines()
    assert lines.count("q1 end") == 2 and lines.index("r1 end") > max(i for i, ln in enumerate(lines) if ln == "q1 end"), lines
    rows = _calm(other)
    assert len(rows) == 2 and all(0.5 < r["run"]["duration_s"] < 5 for r in rows)


def test_trn_ac13_a_command_whose_recorded_run_took_more_than_the_share_waits_at_its_next_start(
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # TRN-AC13 (TRN-B25), AC 2: 6 s of a limit of 20 s is over the share of 0.25; its row was left by a call with no reuse
    log, out2, other = _beside_a_holder(repo, tmp_path, monkeypatch, _scenario_flow, {"s": "6"}, _calls("s", 2), "11")
    assert out2.exit_code is ExitCode.FINISHED, out2.message
    lines = log.read_text().splitlines()
    # the first start overlapped the holder (no record); the second waited until the holder's command ended
    assert lines == ["r1 start", "s start", "s end", "r1 end", "s start", "s end"], lines
    assert [r["state"] for r in records(other, "T-2") if r["kind"] == "turn_wait"] == ["waiting", "taken"]
    assert not [r for r in records(other, "T-2") if r["kind"] == "check" and r.get("reason")]


def _preview(based: tuple[Path, str], tmp_path: Path, store: Path, **kw: Any) -> Any:
    repo, base = based
    ctx, calls, held = _ctx(repo, tmp_path, base, store=store, holder=True, **kw)
    ctx.preview = True
    return ctx, calls, held


def test_trn_ac10_a_preview_starts_no_long_command_while_another_run_holds_the_turn(
        base_repo: tuple[Path, str], tmp_path: Path) -> None:  # noqa: F811
    # TRN-AC10 (TRN-B16), LTG-AC8, AC 3: recorded long, then declared long; each is left to the gate with no wait
    ctx, calls, held = _preview(base_repo, tmp_path, _long_store(tmp_path, seconds=90.0))
    recorded = ctx.run("sleep 0.2", timeout_s=100)
    assert recorded.left_to_gate and recorded.not_started and recorded.recorded_s == 90.0 and calls == []
    repo = base_repo[0]
    _declare(repo, "sleep 0.3")
    declared = ctx.run("sleep 0.3", timeout_s=100)
    assert declared.left_to_gate and declared.not_started and calls == []
    assert held is not None
    held[0].release()
    ctx.cleanup()


def test_trn_ac10_a_preview_starts_a_command_that_is_not_long_beside_a_holder(
        base_repo: tuple[Path, str], tmp_path: Path) -> None:  # noqa: F811
    # TRN-AC10 (TRN-B16, TRN-B25), AC 3: no record and no declaration; and recorded short
    ctx, calls, held = _preview(base_repo, tmp_path, _long_store(tmp_path, seconds=5.0))
    plain = ctx.run("sleep 0.1", timeout_s=100)  # no record, no declaration
    short = ctx.run("sleep 0.2", timeout_s=100)  # recorded at 5 s of 100 s
    assert plain.finished and short.finished and not plain.left_to_gate and not short.left_to_gate and calls == []
    assert held is not None
    held[0].release()
    ctx.cleanup()


def test_ltg_ac8_the_previews_heavy_decision_follows_the_latest_record_and_the_defer_share_only(
        base_repo: tuple[Path, str], tmp_path: Path) -> None:  # noqa: F811
    # LTG-AC8 (LTG-B3, LTG-B8), TRN-AC10, AC 3: a declared command with a 1 s record is left for the turn, not as heavy;
    # a command heavy by the defer share but not long for the turn is left with its recorded seconds
    repo = base_repo[0]
    _declare(repo, "sleep 0.2")
    ctx, calls, held = _preview(base_repo, tmp_path, _long_store(tmp_path, seconds=1.0))
    got = ctx.run("sleep 0.2", timeout_s=100)
    assert got.left_to_gate and got.recorded_s is None and calls == []
    ctx.short_share, ctx.defer_share = 0.95, 0.5  # 60 s of 100 s: not long (under 0.95), heavy (over 0.5)
    heavy = ctx.run("sleep 0.4", timeout_s=100)
    assert heavy.finished  # no row yet: starts
    _record(tmp_path / "runs.jsonl", ("sleep", "0.5"), 60.0)
    left = ctx.run("sleep 0.5", timeout_s=100)
    assert left.left_to_gate and left.recorded_s == 60.0 and calls == []
    assert held is not None
    held[0].release()
    ctx.cleanup()
