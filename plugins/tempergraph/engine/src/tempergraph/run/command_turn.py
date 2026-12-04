"""The machine's turn for long commands (TRN-B1 to TRN-B4, TRN-B6, TRN-B17).

One file, `locks/command-turn/turn.json` of the home folder, names the run that holds the turn. It changes only
inside a short exclusive lock on `turn.lock` beside it. No socket and no daemon: a waiter polls the file. The
turn is free when there is no file, when the file is unreadable, or when the holder's run lock is not held.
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


def _held_by_another(state: dict[str, object] | None) -> bool:
    """TRN-B4: the turn is held only while its holder's run lock is held."""
    if state is None or not isinstance(state.get("run_lock"), str):
        return False
    return lock.is_held(Path(str(state["run_lock"])))


def _write(path: Path, doc: dict[str, object]) -> None:
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(doc), encoding="utf-8")
    os.replace(tmp, path)


def try_acquire(home: Path, thread: str, run_lock: Path, prefix: str) -> Turn | None:
    """Take the turn only if it is free (TRN-B16). None when it is held; a home folder that cannot be written
    gives a taken turn with no token (TRN-B17)."""
    path, lock_file = _paths(home)
    try:
        with lock.exclusive(lock_file, timeout_s=10.0):
            if _held_by_another(_read(path)):
                return None
            token = secrets.token_hex(8)
            _write(path, {"thread": thread, "run_lock": str(run_lock), "token": token, "prefix": prefix,
                          "since": time.time()})
            return Turn("taken", token)
    except lock.LockHeld:
        return None
    except OSError:
        return Turn("taken", None)


def acquire(home: Path, thread: str, run_lock: Path, prefix: str, wait_s: float,
            on_wait: Callable[[str], None] | None = None, clock: Callable[[], float] = time.monotonic,
            sleep: Callable[[float], None] = time.sleep) -> Turn:
    """Take the turn, polling every half second for at most `wait_s` seconds (TRN-B6). `on_wait("waiting")` is
    called once, when the turn is first found held. A wait that reaches its bound returns `spent` and takes nothing."""
    t0 = clock()
    announced = False
    while True:
        got = try_acquire(home, thread, run_lock, prefix)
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


def release(home: Path, token: str | None) -> None:
    """Give the turn up, only when the file still holds this token (TRN-B3)."""
    if not token:
        return
    path, lock_file = _paths(home)
    with contextlib.suppress(OSError, lock.LockHeld), lock.exclusive(lock_file, timeout_s=10.0):
        state = _read(path)
        if state is not None and state.get("token") == token:
            path.unlink()
