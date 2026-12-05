"""The machine's turn for long commands (TRN-B1 to TRN-B4, TRN-B6, TRN-B17, TRN-B18).

One file, `locks/command-turn/turn.json` of the home folder, names the run that holds the turn. It changes only
inside a short exclusive lock on `turn.lock` beside it. No socket and no daemon: a waiter polls the file. The
turn is free when there is no file, when the file is unreadable, or when the holder's run lock is not held. Items of
the holding run itself (same thread, same run lock: map items, contest slots) share the turn and each holds its own
token; the file goes when the last token is released.
"""

from __future__ import annotations

import contextlib
import json
import os
import secrets
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from tempergraph.durability import lock

POLL_S = 0.5
_DIR = ("locks", "command-turn")


@dataclass(frozen=True)
class Turn:
    state: str  # "taken" or "spent"
    token: str | None  # None when nothing was taken (a spent wait, or a home folder that cannot be written)
    waited_s: float = 0.0


def _paths(home: Path) -> tuple[Path, Path]:
    d = home.joinpath(*_DIR)
    return d / "turn.json", d / "turn.lock"


def _read(path: Path) -> dict[str, object] | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def _runner_pid(run_lock: Path) -> int | None:
    """The process that holds the run lock now, as the lock's holder file names it; None when it does not say."""
    pid = lock.read_holder(run_lock).get("pid")
    return pid if isinstance(pid, int) else None


def _held(state: dict[str, object] | None) -> bool:
    """TRN-B4: the turn is held only while the runner that took it holds its run lock. A thread resumed after its
    runner was lost holds the same lock file with another process, so the old file does not hold the turn."""
    if state is None or not isinstance(state.get("run_lock"), str):
        return False
    run_lock = Path(str(state["run_lock"]))
    if not lock.is_held(run_lock):
        return False
    then, now = state.get("runner_pid"), _runner_pid(run_lock)
    return not (isinstance(then, int) and now is not None and then != now)


def _tokens(state: dict[str, object]) -> list[str]:
    """The tokens of the commands of the holding run that hold the turn now (a state written with one token only
    holds that one)."""
    many = state.get("tokens")
    if isinstance(many, list):
        return [t for t in many if isinstance(t, str)]
    one = state.get("token")
    return [one] if isinstance(one, str) else []


def _own(state: dict[str, object], thread: str, run_lock: Path) -> bool:
    """The live holder is the requesting run itself: parallel items of one run (map items, contest slots) share one
    thread and one run lock, and the turn is for runs, so they do not wait for each other (TRN-B1, TRN-B18)."""
    return state.get("thread") == thread and state.get("run_lock") == str(run_lock)


def held_by_other(home: Path, thread: str, run_lock: Path) -> bool:
    """KIL-B19: whether a run other than the given thread and run lock holds the turn now. Read-only: it writes no
    file and makes no lock file; False when the turn file is missing or unreadable."""
    state = _read(_paths(home)[0])
    return state is not None and _held(state) and not _own(state, thread, run_lock)


def _write(path: Path, doc: dict[str, object]) -> None:
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(doc), encoding="utf-8")
    os.replace(tmp, path)


def try_acquire(home: Path, thread: str, run_lock: Path, prefix: str, token: str | None = None) -> Turn | None:
    """Take the turn only if it is free (TRN-B16). None when it is held; a home folder that cannot be written
    gives a taken turn with no token (TRN-B17). `token` is the one the caller will release it by, when it has one."""
    path, lock_file = _paths(home)
    try:
        with lock.exclusive(lock_file, timeout_s=10.0):
            state = _read(path)
            token = token or secrets.token_hex(8)
            if state is not None and _held(state):
                if not _own(state, thread, run_lock):
                    return None
                tokens = [*_tokens(state), token]  # another item of the holding run joins: the turn is shared
                _write(path, {**state, "token": tokens[0], "tokens": tokens})
                return Turn("taken", token)
            _write(path, {"thread": thread, "run_lock": str(run_lock), "runner_pid": _runner_pid(run_lock),
                          "token": token, "tokens": [token], "prefix": prefix, "since": time.time()})
            return Turn("taken", token)
    except lock.LockHeld:
        return None
    except OSError:
        return Turn("taken", None)


def acquire(home: Path, thread: str, run_lock: Path, prefix: str, wait_s: float,
            on_wait: Callable[[str], None] | None = None, clock: Callable[[], float] = time.monotonic,
            sleep: Callable[[float], None] = time.sleep, token: str | None = None) -> Turn:
    """Take the turn, polling every half second for at most `wait_s` seconds (TRN-B6). `on_wait("waiting")` is
    called once, when the turn is first found held. A wait that reaches its bound returns `spent` and takes nothing."""
    t0 = clock()
    announced = False
    while True:
        got = try_acquire(home, thread, run_lock, prefix, token)
        if got is not None:
            return Turn("taken", got.token, clock() - t0 if announced else 0.0)
        if not announced:
            announced = True
            if on_wait is not None:
                on_wait("waiting")
        left = wait_s - (clock() - t0)
        if left <= 0:
            return Turn("spent", None, clock() - t0)
        sleep(min(POLL_S, left))


TAIL_BYTES = 262_144


def open_wait(run_log: Path) -> dict[str, object] | None:
    """DUR-B21: `{prefix, cwd, since}` of the oldest `waiting` record with no `taken` or `spent` record naming it by
    `waiting_seq`, from the tail of the run log, leaving out every wait that began before the last `run_started`
    record (the runner that waited was lost and the thread resumed); None when none is open or the file cannot be
    read. Read-only."""
    try:
        with run_log.open("rb") as f:
            size = f.seek(0, os.SEEK_END)
            f.seek(max(0, size - TAIL_BYTES))
            raw = f.read()
    except OSError:
        return None
    waiting: dict[int, dict[str, object]] = {}
    ended: set[int] = set()
    for line in raw.splitlines():
        try:
            rec = json.loads(line)
        except ValueError:
            continue
        if isinstance(rec, dict) and rec.get("kind") == "run_started":
            waiting.clear()  # a runner that started after the wait began is not the one that waited: its wait is over
            ended.clear()
            continue
        if not isinstance(rec, dict) or rec.get("kind") != "turn_wait":
            continue
        if rec.get("state") == "waiting" and isinstance(rec.get("seq"), int):
            waiting[rec["seq"]] = rec
        elif isinstance(rec.get("waiting_seq"), int):
            ended.add(rec["waiting_seq"])
    for seq in sorted(waiting):
        if seq not in ended:
            w = waiting[seq]
            return {"prefix": w.get("prefix"), "cwd": w.get("cwd"), "since": w.get("ts")}
    return None


def release(home: Path, token: str | None) -> None:
    """Give the turn up, only when the file still holds this token (TRN-B3)."""
    if not token:
        return
    path, lock_file = _paths(home)
    if not path.exists():
        return  # no turn was taken in this home folder: nothing to give up, and the lock file is not made (LOS-B20)
    with contextlib.suppress(OSError, lock.LockHeld), lock.exclusive(lock_file, timeout_s=10.0):
        state = _read(path)
        if state is None or token not in _tokens(state):
            return
        rest = [t for t in _tokens(state) if t != token]
        if rest:  # another item of the holding run still has its command: the turn stays taken
            _write(path, {**state, "token": rest[0], "tokens": rest})
        else:
            path.unlink()
