"""The machine's turn for long commands (TRN-B1 to TRN-B4, TRN-B6, TRN-B17, TRN-B18).

One file, `locks/command-turn/turn.json` of the home folder, names the run that holds the turn. It changes only
inside a short exclusive lock on `turn.lock` beside it. No socket and no daemon: a waiter polls the file. The
turn is free when there is no file, when the file is unreadable, or when the holder's run lock is not held. Items of
the holding run itself (same thread, same run lock: map items, contest slots) share the turn and each holds its own
token; the file goes when the last token is released.

Short commands (TRS-B3 to TRS-B5) do not take the turn. They hold one of a few slots in `short.json` beside it, under
the same lock, so that only a bounded number of them run beside a long command of another run.
"""

from __future__ import annotations

import contextlib
import json
import os
import secrets
import signal
import sys
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from tempergraph.durability import lock

POLL_S = 0.5
LOCK_WAIT_S = 10.0  # how long a look waits for the lock on the turn's file before it gives up (TRH-B3)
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


def _run_alive(run_lock: Path, runner_pid: object) -> bool:
    """TRN-B4: a run is alive while the runner that wrote its entry holds its run lock. A thread resumed after its
    runner was lost holds the same lock file with another process, so the old entry names a run that is gone."""
    if not lock.is_held(run_lock):
        return False
    now = _runner_pid(run_lock)
    return not (isinstance(runner_pid, int) and now is not None and runner_pid != now)


def _proc_stat(pid: int) -> tuple[str, int] | None:
    """The state letter and the start time (clock ticks) of a process from `/proc/<pid>/stat`; None where the file
    cannot be read or parsed."""
    try:
        raw = Path(f"/proc/{pid}/stat").read_text(encoding="utf-8")
        rest = raw.rsplit(")", 1)[1].split()
        return rest[0], int(rest[19])
    except (OSError, IndexError, ValueError):
        return None


def _start_time(pid: int) -> int | None:
    stat = _proc_stat(pid)
    return stat[1] if stat else None


def _proc_entry(pid: int) -> dict[str, object]:
    return {"pid": pid, "start": _start_time(pid)}


def _proc_live(entry: object) -> bool:
    """TRH-B2: a process stands behind a token while it exists, is no zombie and is the one that was recorded (a
    recorded start time that differs from the process now at that id is a reused id). A process that cannot be
    tested counts as live."""
    if not isinstance(entry, dict):
        return True
    pid = entry.get("pid")
    if not _pid_alive(pid):
        return False
    if not isinstance(pid, int) or pid <= 0:
        return True
    stat = _proc_stat(pid)
    if stat is None:
        return True
    state, start = stat
    if state in ("Z", "X"):
        return False
    recorded = entry.get("start")
    return not (isinstance(recorded, int) and recorded != start)


def _tokens(state: dict[str, object]) -> list[str]:
    """The tokens of the commands of the holding run that hold the turn now (a state written with one token only
    holds that one)."""
    many = state.get("tokens")
    if isinstance(many, list):
        return [t for t in many if isinstance(t, str)]
    one = state.get("token")
    return [one] if isinstance(one, str) else []


def _procs(state: dict[str, object]) -> dict[str, object]:
    procs = state.get("procs")
    return procs if isinstance(procs, dict) else {}


def _live_tokens(state: dict[str, object]) -> list[str]:
    """The tokens with a live process behind them; a token with no `procs` entry (a file of an earlier engine)
    counts as live (TRH-B1)."""
    procs = _procs(state)
    return [t for t in _tokens(state) if t not in procs or _proc_live(procs[t])]


def _held(state: dict[str, object] | None) -> bool:
    """TRN-B4, TRH-B1: the turn is held while the runner that took it holds its run lock and a live process stands
    behind at least one token."""
    if state is None or not isinstance(state.get("run_lock"), str):
        return False
    if not _run_alive(Path(str(state["run_lock"])), state.get("runner_pid")):
        return False
    return bool(_live_tokens(state))


def no_live_command(home: Path) -> bool:
    """DUR-B22: whether the turn file names a run that lives while no live process stands behind any token. Read-only:
    it writes no file and makes no lock file; False when the file is missing or unreadable."""
    state = _read(_paths(home)[0])
    if state is None or not isinstance(state.get("run_lock"), str):
        return False
    return _run_alive(Path(str(state["run_lock"])), state.get("runner_pid")) and not _live_tokens(state)


def _with_tokens(state: dict[str, object], tokens: list[str], extra: dict[str, object] | None = None) -> dict[str, object]:
    """The state holding exactly `tokens`, with the `procs` of the others dropped."""
    procs = {t: p for t, p in {**_procs(state), **(extra or {})}.items() if t in tokens}
    return {**state, "token": tokens[0], "tokens": tokens, "procs": procs}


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
    try:
        return _step(home, thread, run_lock, prefix, token or secrets.token_hex(8), wait=False)[0]
    except lock.LockHeld:
        return None
    except OSError:
        return Turn("taken", None)


@dataclass(frozen=True)
class _Find:
    """What a waiter learns at one poll: its place, who holds the turn, and how often the turn has passed."""
    place: int
    ahead: int
    holder: str | None
    holder_prefix: str | None
    passes: int


def _queue_path(home: Path) -> Path:
    return home.joinpath(*_DIR) / "queue.json"


def _load_queue(path: Path) -> dict[str, Any]:
    """The queue file as `{seq, passes, runs}`; a file that is missing, unreadable or not JSON is an empty queue."""
    raw: dict[str, Any] = _read(path) or {}
    listed = raw.get("runs")
    runs = [r for r in listed if isinstance(r, dict) and isinstance(r.get("waiters"), list)
            and isinstance(r.get("thread"), str) and isinstance(r.get("run_lock"), str)] \
        if isinstance(listed, list) else []
    seq, passes = raw.get("seq"), raw.get("passes")
    return {"seq": seq if isinstance(seq, int) else 0, "passes": passes if isinstance(passes, int) else 0,
            "runs": runs}


def _pid_alive(pid: object) -> bool:
    if not isinstance(pid, int) or pid <= 0 or sys.platform == "win32":
        return True
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except OSError:
        return True
    return True


def _prune(queue: dict[str, Any], mine: tuple[str, str], token: str) -> None:
    """TRQ-B6: drop every run other than the caller's whose run lock is not held, and every waiter whose process is
    gone; the caller's own waiter is alive by being here."""
    runs = []
    for run in queue["runs"]:
        if (run["thread"], run["run_lock"]) != mine and not _run_alive(Path(run["run_lock"]), run.get("runner_pid")):
            continue
        run["waiters"] = [w for w in run["waiters"] if isinstance(w, dict) and isinstance(w.get("seq"), int)
                          and (w.get("token") == token or _pid_alive(w.get("pid")))]
        if run["waiters"]:
            runs.append(run)
    queue["runs"] = runs


def _ordered(queue: dict[str, Any]) -> list[dict[str, Any]]:
    """TRQ-B1, TRQ-B2: the runs by the lowest sequence number of their live waiters."""
    return sorted(queue["runs"], key=lambda r: min(w["seq"] for w in r["waiters"]))


def _save_queue(path: Path, queue: dict[str, Any], before: str) -> None:
    if queue["runs"]:
        if json.dumps(queue, sort_keys=True) != before:
            _write(path, queue)
    elif path.exists():
        path.unlink()


def _step(home: Path, thread: str, run_lock: Path, prefix: str, token: str, wait: bool) -> tuple[Turn | None, _Find | None]:
    """One look at the turn under its lock. A run takes a free turn only as the first of the queue; a waiter that
    does not get it is entered in the queue (`wait`), and what it learns is returned."""
    path, lock_file = _paths(home)
    qpath = _queue_path(home)
    mine = (thread, str(run_lock))
    with lock.exclusive(lock_file, timeout_s=LOCK_WAIT_S):
        state, queue = _read(path), _load_queue(qpath)
        before = json.dumps(queue, sort_keys=True)
        _prune(queue, mine, token)
        held = state is not None and _held(state)
        own = state is not None and held and _own(state, thread, run_lock)
        order = _ordered(queue)
        others = [r for r in order if (r["thread"], r["run_lock"]) != mine]
        if own or (not held and (not others or (order[0]["thread"], order[0]["run_lock"]) == mine)):
            if state is not None and own:
                # another item of the holding run joins: the turn is shared; tokens with no live process are dropped
                tokens = [*_live_tokens(state), token]
                _write(path, _with_tokens(state, tokens, {token: _proc_entry(os.getpid())}))
            else:
                _write(path, {"thread": thread, "run_lock": str(run_lock), "runner_pid": _runner_pid(run_lock),
                              "token": token, "tokens": [token], "prefix": prefix, "since": time.time(),
                              "procs": {token: _proc_entry(os.getpid())}})
                if others:
                    queue["passes"] += 1
            for run in queue["runs"]:
                run["waiters"] = [w for w in run["waiters"] if w.get("token") != token]
            queue["runs"] = [r for r in queue["runs"] if r["waiters"]]
            _save_queue(qpath, queue, before)
            return Turn("taken", token), None
        if not wait:
            _save_queue(qpath, queue, before)
            return None, None
        entry = next((r for r in queue["runs"] if (r["thread"], r["run_lock"]) == mine), None)
        if entry is None:
            entry = {"thread": thread, "run_lock": str(run_lock), "runner_pid": _runner_pid(run_lock), "waiters": []}
            queue["runs"].append(entry)
        if not any(w.get("token") == token for w in entry["waiters"]):
            queue["seq"] += 1
            entry["waiters"].append({"token": token, "pid": os.getpid(), "seq": queue["seq"]})
        place = next(i for i, r in enumerate(_ordered(queue)) if (r["thread"], r["run_lock"]) == mine) + 1
        _save_queue(qpath, queue, before)
        h_thread = state.get("thread") if held and state is not None else None
        h_prefix = state.get("prefix") if held and state is not None else None
        return None, _Find(place, place - 1, h_thread if isinstance(h_thread, str) else None,
                           h_prefix if isinstance(h_prefix, str) else None, queue["passes"])


def release_wait(home: Path, token: str | None) -> None:
    """TRQ-B5: take a waiter out of the queue by its token; the file goes with its last waiter. Writes nothing when
    no queue exists."""
    qpath = _queue_path(home)
    if not token or not qpath.exists():
        return
    with contextlib.suppress(OSError, lock.LockHeld), lock.exclusive(_paths(home)[1], timeout_s=LOCK_WAIT_S):
        queue = _load_queue(qpath)
        before = json.dumps(queue, sort_keys=True)
        for run in queue["runs"]:
            run["waiters"] = [w for w in run["waiters"] if w.get("token") != token]
        queue["runs"] = [r for r in queue["runs"] if r["waiters"]]
        _save_queue(qpath, queue, before)


def acquire(home: Path, thread: str, run_lock: Path, prefix: str, wait_s: float,
            on_wait: Callable[[str], None] | None = None, clock: Callable[[], float] = time.monotonic,
            sleep: Callable[[float], None] = time.sleep, token: str | None = None, *,
            on_place: Callable[[int, int, str | None, str | None], None] | None = None) -> Turn:
    """Take the turn in the order of the asks, polling every half second (TRQ-B1). A wait ends after `wait_s`
    seconds in which the turn passed to no other run, counted from the ask or from the last time it passed (TRN-B7),
    and returns `spent`, taking nothing. `on_wait("waiting")` is called once, when the turn is first found held or
    asked for by an earlier run; `on_place(place, ahead, holder, holder_prefix)` when the place is first known and
    whenever it changes."""
    token = token or secrets.token_hex(8)
    t0 = bound_from = clock()
    announced, taken = False, False
    last_passes: int | None = None
    last_place: tuple[int, int, str | None, str | None] | None = None
    try:
        while True:
            try:
                got, find = _step(home, thread, run_lock, prefix, token, wait=True)
            except lock.LockHeld:
                got, find = None, None
            except OSError:
                taken = True
                return Turn("taken", None)
            if got is not None:
                taken = True
                return Turn("taken", got.token, clock() - t0 if announced else 0.0)
            if find is not None:
                if last_passes is not None and find.passes != last_passes:
                    bound_from = clock()  # the turn passed to another run: the bound counts from now
                last_passes = find.passes
                here = (find.place, find.ahead, find.holder, find.holder_prefix)
                if here != last_place:
                    last_place = here
                    if on_place is not None:
                        on_place(*here)
            if not announced:
                announced = True
                if on_wait is not None:
                    on_wait("waiting")
            left = wait_s - (clock() - bound_from)
            if left <= 0:
                return Turn("spent", None, clock() - t0)
            sleep(min(POLL_S, left))
    finally:
        if not taken:
            release_wait(home, token)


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
    latest: dict[int, dict[str, object]] = {}
    for line in raw.splitlines():
        try:
            rec = json.loads(line)
        except ValueError:
            continue
        if isinstance(rec, dict) and rec.get("kind") == "run_started":
            waiting.clear()  # a runner that started after the wait began is not the one that waited: its wait is over
            ended.clear()
            latest.clear()
            continue
        if not isinstance(rec, dict) or rec.get("kind") != "turn_wait":
            continue
        if rec.get("state") == "waiting" and isinstance(rec.get("seq"), int):
            waiting[rec["seq"]] = rec
        elif rec.get("state") == "moved" and isinstance(rec.get("waiting_seq"), int):
            latest[rec["waiting_seq"]] = rec  # a move names its wait and never ends it
        elif isinstance(rec.get("waiting_seq"), int) and rec.get("state") in ("taken", "spent"):
            ended.add(rec["waiting_seq"])
    for seq in sorted(waiting):
        if seq not in ended:
            w = waiting[seq]
            out: dict[str, object] = {"prefix": w.get("prefix"), "cwd": w.get("cwd"), "since": w.get("ts")}
            place = latest.get(seq, w)
            out.update({k: place[k] for k in ("place", "ahead", "holder", "holder_prefix") if k in place})
            return out
    return None


def _run_of(run_lock: str) -> tuple[Path, Path]:
    """The state root and the run log of a run, from its run lock `<root>/locks/<workflow>/<task>.lock`."""
    p = Path(run_lock)
    root = p.parent.parent.parent
    return root, root / "runs" / p.parent.name / p.stem / "run.jsonl"


def _instant(value: object) -> str | None:
    if isinstance(value, bool) or not isinstance(value, int | float):
        return None
    from datetime import UTC, datetime

    try:
        return datetime.fromtimestamp(float(value), UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    except (OverflowError, OSError, ValueError):
        return None


def read_turn(home: Path) -> dict[str, Any]:
    """TRR-B1, TRR-B2: `{holder, waiting}` of the machine's turn, each run with `thread_id`, `state_root`, `prefix` and
    `since` (a waiting run also `place`). Read-only: it takes no lock, writes nothing and drops a run that is gone in
    memory only. The wait start of a waiting run is that of its oldest open wait in its own run log, None where the
    log cannot be found."""
    state = _read(_paths(home)[0])
    holder: dict[str, Any] | None = None
    if state is not None and _held(state):
        root, _ = _run_of(str(state["run_lock"]))
        prefix = state.get("prefix")
        holder = {"thread_id": state.get("thread"), "state_root": str(root),
                  "prefix": prefix if isinstance(prefix, str) else None, "since": _instant(state.get("since"))}
    queue = _load_queue(_queue_path(home))
    live = []
    for run in queue["runs"]:
        if not _run_alive(Path(run["run_lock"]), run.get("runner_pid")):
            continue
        if any(isinstance(w, dict) and isinstance(w.get("seq"), int) and _pid_alive(w.get("pid"))
               for w in run["waiters"]):
            live.append({**run, "waiters": [w for w in run["waiters"] if isinstance(w, dict)
                                            and isinstance(w.get("seq"), int) and _pid_alive(w.get("pid"))]})
    waiting = []
    for place, run in enumerate(_ordered({"runs": live}), 1):
        root, log = _run_of(run["run_lock"])
        pending = open_wait(log)
        waiting.append({"place": place, "thread_id": run["thread"], "state_root": str(root),
                        "prefix": pending.get("prefix") if pending else None,
                        "since": pending.get("since") if pending else None})
    return {"holder": holder, "waiting": waiting}


def _short_path(home: Path) -> Path:
    return home.joinpath(*_DIR) / "short.json"


def _short_entries(home: Path) -> list[dict[str, Any]]:
    doc = _read(_short_path(home))
    raw = doc.get("entries") if doc else None
    return [e for e in raw if isinstance(e, dict) and isinstance(e.get("token"), str)
            and isinstance(e.get("run_lock"), str) and isinstance(e.get("thread"), str)] if isinstance(raw, list) else []


def _short_alive(entry: dict[str, Any]) -> bool:
    """TRS-B3: a slot is held while its run lives and a live process stands behind it."""
    return _run_alive(Path(entry["run_lock"]), entry.get("runner_pid")) and _proc_live(entry.get("proc"))


def _short_save(home: Path, entries: list[dict[str, Any]]) -> None:
    path = _short_path(home)
    if entries:
        _write(path, {"entries": entries})
    elif path.exists():
        path.unlink()


def _short_take(home: Path, thread: str, run_lock: Path, slots: int, token: str) -> bool:
    """One look at the slots under the turn's lock: the slot is taken unless `slots` short commands of other runs hold
    one now. A command of the caller's own run never waits for a slot (TRN-B18)."""
    with lock.exclusive(_paths(home)[1], timeout_s=LOCK_WAIT_S):
        live = [e for e in _short_entries(home) if _short_alive(e)]
        others = [e for e in live if (e["thread"], e["run_lock"]) != (thread, str(run_lock))]
        if len(others) >= slots:
            _short_save(home, live)
            return False
        live = [e for e in live if e["token"] != token]
        live.append({"token": token, "thread": thread, "run_lock": str(run_lock), "runner_pid": _runner_pid(run_lock),
                     "proc": _proc_entry(os.getpid())})
        _short_save(home, live)
        return True


def try_short(home: Path, thread: str, run_lock: Path, slots: int, token: str | None = None) -> Turn | None:
    """TRS-B5: take a short command's slot only if one is free; None when none is. A home folder that cannot be written
    gives a taken slot with no token (TRN-B17)."""
    token = token or secrets.token_hex(8)
    try:
        return Turn("taken", token) if _short_take(home, thread, run_lock, slots, token) else None
    except lock.LockHeld:
        return None
    except OSError:
        return Turn("taken", None)


def acquire_short(home: Path, thread: str, run_lock: Path, slots: int, wait_s: float,
                  on_wait: Callable[[str], None] | None = None, clock: Callable[[], float] = time.monotonic,
                  sleep: Callable[[float], None] = time.sleep, token: str | None = None) -> Turn:
    """TRS-B3, TRS-B4: take a short command's slot, polling every half second; after `wait_s` seconds returns `spent`
    and takes nothing. `on_wait("waiting")` is called once, when no slot is free."""
    token = token or secrets.token_hex(8)
    t0 = clock()
    announced = False
    while True:
        try:
            if _short_take(home, thread, run_lock, slots, token):
                return Turn("taken", token, clock() - t0 if announced else 0.0)
        except lock.LockHeld:
            pass
        except OSError:
            return Turn("taken", None)
        if not announced:
            announced = True
            if on_wait is not None:
                on_wait("waiting")
        left = wait_s - (clock() - t0)
        if left <= 0:
            return Turn("spent", None, clock() - t0)
        sleep(min(POLL_S, left))


def _short_edit(home: Path, token: str, change: Callable[[list[dict[str, Any]], dict[str, Any]], list[dict[str, Any]]]) -> None:
    """Apply `change(entries, the entry of token)` under the lock when the token holds a slot; never raises."""
    if not _short_path(home).exists():
        return
    with contextlib.suppress(OSError, lock.LockHeld), lock.exclusive(_paths(home)[1], timeout_s=LOCK_WAIT_S):
        entries = _short_entries(home)
        mine = next((e for e in entries if e["token"] == token), None)
        if mine is not None:
            _short_save(home, change(entries, mine))


def _short_proc(home: Path, token: str) -> dict[str, Any] | None:
    mine = next((e for e in _short_entries(home) if e["token"] == token), None)
    return mine


def attach(home: Path, token: str | None, pid: int) -> None:
    """TRH-B2: name the command's process as the one that stands behind the token, in place of the process that took
    the turn. A missing file, a missing token or a locked file changes nothing; it never raises."""
    if not token:
        return
    _short_edit(home, token, lambda es, mine: [{**e, "proc": _proc_entry(pid)} if e is mine else e for e in es])
    path, lock_file = _paths(home)
    if not path.exists():
        return
    with contextlib.suppress(OSError, lock.LockHeld), lock.exclusive(lock_file, timeout_s=LOCK_WAIT_S):
        state = _read(path)
        if state is None or token not in _tokens(state):
            return
        _write(path, {**state, "procs": {**_procs(state), token: _proc_entry(pid)}})


def release_ended(home: Path, token: str | None) -> None:
    """Give a token up only when no process stands behind it (TRH-B2): a worker that returned or was signalled leaves
    the hold of a command that still lives."""
    if not token:
        return
    held = _short_proc(home, token)
    if held is not None and not _proc_live(held.get("proc")):
        release(home, token)
    state = _read(_paths(home)[0])
    if state is None or token not in _tokens(state):
        return
    entry = _procs(state).get(token)
    if entry is not None and _proc_live(entry):
        return
    release(home, token)


def end_commands(home: Path, token: str | None) -> None:
    """CHK-B15: the engine ended the worker, so its command goes with it: end the process group of the live command
    named for the token (a command leads its own session, so its id is its group id) and give the token up. A process
    that is not a group leader is left alone and its token stays. Never raises."""
    if not token:
        return
    held = _short_proc(home, token)
    state = _read(_paths(home)[0])
    if held is None and (state is None or token not in _tokens(state)):
        return
    entry = held.get("proc") if held is not None else _procs(state or {}).get(token)
    if isinstance(entry, dict) and isinstance(entry.get("pid"), int) and entry["pid"] > 0 and _proc_live(entry):
        pid = int(entry["pid"])
        if sys.platform == "win32":
            return
        try:
            if os.getpgid(pid) != pid:
                return
            if pid != os.getpid() and pid != os.getpgrp():  # before `attach` the entry is the taker: never signal our own
                os.killpg(pid, signal.SIGKILL)
        except OSError:
            pass
    release(home, token)


def release(home: Path, token: str | None) -> None:
    """Give the turn up, only when the file still holds this token (TRN-B3)."""
    if not token:
        return
    _short_edit(home, token, lambda es, mine: [e for e in es if e is not mine])
    path, lock_file = _paths(home)
    if not path.exists():
        return  # no turn was taken in this home folder: nothing to give up, and the lock file is not made (LOS-B20)
    with contextlib.suppress(OSError, lock.LockHeld), lock.exclusive(lock_file, timeout_s=LOCK_WAIT_S):
        state = _read(path)
        if state is None or token not in _tokens(state):
            return
        live = _live_tokens(state)
        rest = [t for t in _tokens(state) if t != token and t in live]  # a token with no live process goes too
        if rest:  # another item of the holding run still has its command: the turn stays taken
            _write(path, _with_tokens(state, rest))
        else:
            path.unlink()
