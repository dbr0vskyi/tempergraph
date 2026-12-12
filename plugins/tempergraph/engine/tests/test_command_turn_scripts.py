"""A script's commands take the machine's turn as a check's do (TRN-B1, TRN-B8, TRN-B15); a spent wait pauses (SCR-B13)."""
from __future__ import annotations

import dataclasses
import json
import threading
import time
from pathlib import Path
from typing import Any

import pytest

from tempergraph.api import Gate, Judge, Routing, Script, Step, Workflow
from tempergraph.constants import ExitCode
from tempergraph.executors.standins import standin
from tempergraph.run.commands import ResolvedCommand
from tempergraph.run.runner import start

from .fixtures.workflows import crit, named
from .test_command_turn_gate import BOUND, _held
from .test_command_turn_runs import _commit_naps, _seed, _setup
from .test_gate_back import A_DONE
from .test_run import NO_SLEEP, judge, records, registry

SEEN: list[Any] = []  # what the callables below saw, in this process


def _cmd(name: str) -> ResolvedCommand:
    return ResolvedCommand(argv=("python", "nap.py", name), prefix="python")


def asking_callable(ctx: Any) -> dict[str, str]:
    """Asks for a command with no record, as a script's callable does."""
    SEEN.append(ctx.run(_cmd("c1"), timeout_s=20))
    return {}


def deadline_callable(ctx: Any) -> dict[str, str]:
    """Sets its own clock near its end before it asks for a command."""
    began = time.monotonic()
    ctx.deadline_at = began + 15
    got = ctx.run(_cmd("c1"), timeout_s=20)
    left = ctx.deadline_s
    SEEN.append((got, left, time.monotonic() - began))
    return {}


def _flow(unit: Any, before: tuple[Any, ...] = (), after: tuple[Any, ...] = ()) -> Any:
    """Step `a`, then the unit `s` (a script unit) or, when a `before` or `after` list is given, `a` carries it."""
    a = Step(prompt="Do {request}", tools=["read"], before=list(before), after=list(after),
             gate=Gate(judge=Judge(stance="V."), criteria=[crit("c-a")]))
    units: dict[str, Any] = {"a": a}
    order = ["a"]
    if unit is not None:
        units["s"] = unit
        order.append("s")
    return named(Workflow(order=order, units=units, issue_repository="acme/x",
                          routing=Routing(description="A step and a script whose commands take the turn"),
                          allow_commands=["python"]))


def _run(repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, spec: Any, names: dict[str, str],
         seeded: dict[str, float] | None = None, bound: bool = False, hold: bool = True,
         hold_s: float = 1.0, declared: bool | None = None) -> tuple[Any, Any, Path, Any]:
    """`declared` commits the repository's declaration that `python nap.py` is long (TRN-B27); by default it does when no
    row is seeded, since a command with no row and no declaration is not long."""
    _commit_naps(repo, names, declared=not seeded if declared is None else declared)
    for n, secs in (seeded or {}).items():
        _seed(repo, "T-1", n, secs)
    log = _setup(tmp_path, monkeypatch, {}, {})
    lock = _held(tmp_path) if hold else None
    ex = standin("claude", steps=[A_DONE] * 4, judges=[judge()] * 4)
    settings = dataclasses.replace(NO_SLEEP, flags=BOUND) if bound else NO_SLEEP
    holder = {"lock": lock}
    if lock is not None and not bound:
        threading.Timer(hold_s, lock.release).start()  # the holder's run ends after `hold_s` seconds
    out = start(spec, "T-1", {"request": "r1"}, repo, registry(ex), settings)
    return out, ex, log, holder["lock"]


def _waits(repo: Path) -> list[dict[str, Any]]:
    return [r for r in records(repo) if r["kind"] == "turn_wait"]


def test_trn_ac1_a_script_units_command_waits_for_the_turn(
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # TRN-AC1 (TRN-B1, TRN-B27), AC 1: a declared command with no record waits; the script's own limit is under the wait
    spec = _flow(Script(run=["python", "nap.py", "r1"], gate=Gate(), timeout_s=3))
    t0 = time.monotonic()
    out, _, log, _ = _run(repo, tmp_path, monkeypatch, spec, {"r1": "0.2"}, hold_s=4.0)
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert time.monotonic() - t0 >= 4.0
    assert log.read_text().splitlines() == ["r1 start", "r1 end"]  # not killed at 3 s: the wait (4 s) counts against no limit
    waits = _waits(repo)
    assert [w["state"] for w in waits] == ["waiting", "taken"]
    assert all(w["prefix"] == "python" for w in waits)


def test_scr_ac9_a_script_command_with_no_record_and_no_declaration_starts_at_once(
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # SCR-AC9 (SCR-B13), TRN-AC1 (TRN-B2, TRN-B25), AC 1: beside a holder that stays, no wait, no spent wait, no pause
    spec = _flow(Script(run=["python", "nap.py", "r1"], gate=Gate(), timeout_s=20))
    out, _, log, lock = _run(repo, tmp_path, monkeypatch, spec, {"r1": "0.1"}, declared=False, bound=True)
    lock.release()
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert log.read_text().splitlines() == ["r1 start", "r1 end"]
    assert _waits(repo) == []
    assert not [r for r in records(repo) if r.get("turn_spent")]  # and the run finished: no pause


def test_trn_ac1_a_script_command_recorded_short_starts_at_once(
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # TRN-AC1 (TRN-B2, TRN-B25), AC 3: a row of 0.1 s of a limit of 20 s makes the command short
    spec = _flow(Script(run=["python", "nap.py", "r1"], gate=Gate(), timeout_s=20))
    out, _, log, lock = _run(repo, tmp_path, monkeypatch, spec, {"r1": "0.1"}, {"r1": 0.1}, bound=True)
    lock.release()
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert log.read_text().splitlines() == ["r1 start", "r1 end"]
    assert _waits(repo) == []


def test_trn_ac1_a_lone_run_starts_its_script_command_at_once(
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # TRN-AC1 (TRN-B1), AC 3 and AC 4: no other run holds the turn, so no wait record
    spec = _flow(Script(run=["python", "nap.py", "r1"], gate=Gate(), timeout_s=20))
    out, _, log, _ = _run(repo, tmp_path, monkeypatch, spec, {"r1": "0.1"}, hold=False)
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert log.read_text().splitlines() == ["r1 start", "r1 end"]
    assert _waits(repo) == []


def test_trn_ac5_a_callables_context_takes_the_turn(
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # TRN-AC5 (TRN-B5, TRN-B15), AC 3: the callable's `ctx.run` waits, starts after the holder ends, and is recorded
    SEEN.clear()
    out, _, log, _ = _run(repo, tmp_path, monkeypatch, _flow(Script(call=asking_callable, gate=Gate())),
                          {"c1": "0.1"}, hold_s=6.0)  # the holder outlasts a slow start of the run on a loaded machine
    assert out.exit_code is ExitCode.FINISHED, out.message
    (got,) = SEEN
    assert got.finished and got.exit_code == 0 and got.waited_s > 0
    assert log.read_text().splitlines() == ["c1 start", "c1 end"]
    assert [w["state"] for w in _waits(repo)] == ["waiting", "taken"]


def test_trn_ac5_a_callable_that_set_its_own_deadline_keeps_the_seconds_after_a_wait(
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # TRN-AC5 (TRN-B5, TRN-B8, TRN-B15), AC 3: the wait moves the callable's own clock, so its seconds are not spent
    SEEN.clear()
    out, _, _, _ = _run(repo, tmp_path, monkeypatch, _flow(Script(call=deadline_callable, gate=Gate())),
                        {"c1": "0.1"}, hold_s=6.0)  # the holder outlasts a slow start of the run on a loaded machine
    assert out.exit_code is ExitCode.FINISHED, out.message
    ((got, left, took),) = SEEN
    assert got.waited_s > 0 and not got.timed_out
    # 15 s were set; only the seconds not spent waiting are gone, however long the command took on a loaded machine
    assert left > 15 - (took - got.waited_s) - 0.25
    assert [w["state"] for w in _waits(repo)] == ["waiting", "taken"]


def _spent_checks(out: Any, repo: Path, log: Path) -> None:
    assert out.exit_code is ExitCode.PAUSED, out.message
    assert out.payload["kind"] == "escalation" and out.payload["reason"] == "environmental"
    assert not [r for r in records(repo) if r["kind"] == "budget"]
    (blocker,) = out.payload["blockers"]
    assert blocker["criterion"] == "script" and blocker["place"] == "python" and "1" in blocker["problem"]
    assert "nap.py" not in json.dumps(out.payload)
    assert [w["state"] for w in _waits(repo)][-1] == "spent"
    assert not log.exists()  # no process was started


@pytest.mark.parametrize("unit", [Script(run=["python", "nap.py", "r1"], gate=Gate()),
                                  Script(call=asking_callable, gate=Gate())], ids=["command", "callable"])
def test_scr_ac9_a_script_whose_wait_is_spent_pauses_environmental(
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, unit: Any) -> None:
    # SCR-AC9 (SCR-B13), AC 3: the wait is spent: nothing starts, one blocker, no budget
    SEEN.clear()
    out, _, log, lock = _run(repo, tmp_path, monkeypatch, _flow(unit), {"r1": "0.1", "c1": "0.1"}, bound=True)
    lock.release()
    _spent_checks(out, repo, log)


def test_trn_ac5_before_and_after_scripts_take_the_turn(
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # TRN-AC5 (TRN-B8, SCR-B13), AC 3: a spent `before` script fails the attempt with no session; two long commands in
    # the list leave the second not started with no second wait record
    two = (Script(run=["python", "nap.py", "r1"]), Script(run=["python", "nap.py", "r2"]))
    out, ex, log, lock = _run(repo, tmp_path, monkeypatch, _flow(None, before=two), {"r1": "0.1", "r2": "0.1"},
                              bound=True)
    lock.release()
    _spent_checks(out, repo, log)
    assert ex.calls == []  # no session
    assert len(_waits(repo)) == 2  # `waiting` and `spent` of the first only


def test_trn_ac5_an_after_script_whose_wait_is_spent_pauses_after_the_session(
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # TRN-AC5 (SCR-B13), AC 3
    out, ex, log, lock = _run(repo, tmp_path, monkeypatch, _flow(None, after=(Script(run=["python", "nap.py", "r1"]),)),
                              {"r1": "0.1"}, bound=True)
    lock.release()
    _spent_checks(out, repo, log)
    assert [c.kind for c in ex.calls] == ["step"]  # the session ran, nothing judged it


def test_trn_ac5_a_before_command_that_finds_the_turn_free_runs_and_frees_it(
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # TRN-AC5 (TRN-B1, TRN-B3), AC 3
    from tempergraph.run import command_turn
    from tempergraph.store.layout import home_path

    out, _, log, _ = _run(repo, tmp_path, monkeypatch, _flow(None, before=(Script(run=["python", "nap.py", "r1"]),)),
                          {"r1": "0.1"}, hold=False)
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert log.read_text().splitlines() == ["r1 start", "r1 end"]
    assert _waits(repo) == []
    assert not (home_path() / "locks" / "command-turn" / "turn.json").exists()
    assert command_turn is not None
