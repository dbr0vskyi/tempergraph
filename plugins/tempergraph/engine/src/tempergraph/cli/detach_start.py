"""The command side of a detached `run` or `resume` (DTR-B1 to DTR-B7).

The command refuses first (the probe and the checks the command itself gives), writes the ticket, starts the process
through the launcher and returns once the process has written its `run_started` or has ended without it.
"""

from __future__ import annotations

import argparse
import json
import time
from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING, Any

from tempergraph.cli import detached, detached_ticket
from tempergraph.constants import ExitCode
from tempergraph.durability.lock import is_held
from tempergraph.store.layout import ensure_state_root, home_path, lock_path, run_dir

if TYPE_CHECKING:
    from tempergraph.run.runner import RunOutcome

POLL_SECONDS = 0.05
SILENT_SECONDS = 120.0  # a free lock with no `run_started` and no result for this long: the process is gone


def _words(env: Any, a: argparse.Namespace) -> list[str]:
    """The command's words after its verb, without `--detach` or an abbreviation the parser takes for it (`--det`):
    the process replays these words and must not detach again. A top-level option before the verb stays out, and
    nothing after a bare `--` is an option."""
    given = list(env.argv)
    at = given.index(a.verb) if a.verb in given else -1
    words: list[str] = []
    options = True
    for w in given[at + 1:]:
        if options and w == "--":
            options = False
        elif options and len(w) > 2 and "--detach".startswith(w):  # the parser took it for `--detach`: it is unique
            continue
        words.append(w)
    return words


def _files(env: Any, words: list[str], verb: str) -> dict[str, str]:
    """The contents of the files the command read, which the process gets through the ticket, by the full option name:
    the same words the process replaces (an abbreviation spells its option, nothing after a bare `--` is one)."""
    files: dict[str, str] = {}
    for _, name, _, val in detached.file_words(words, verb):
        try:
            files[name] = (env.cwd / val).read_text(encoding="utf-8")
        except OSError:
            continue
    return files


def start_detached_ended(ticket: str) -> int | None:
    """The exit code of the process this command started for the ticket, once it has ended (see `detach.ended`)."""
    from tempergraph import detach

    return detach.ended(ticket)


def _report(env: Any, a: argparse.Namespace, thread: str) -> int:
    """DTR-B3."""
    wait = f"tempergraph wait {thread}"
    read = [f"tempergraph status {thread} --detail", f"tempergraph logs {thread} --kind process"]
    if a.json:
        env.out.write(json.dumps({"schema_version": 1, "thread_id": thread, "detached": True, "wait": wait,
                                  "read": read}, indent=2) + "\n")
        return 0
    env.err.write(f"{thread}: started in the background\n  wait: {wait}\n  read: {read[0]}\n        {read[1]}\n")
    return 0


def detach(env: Any, a: argparse.Namespace, verb: str, thread: str, probe: Callable[[], RunOutcome | None]) -> int:
    from tempergraph.cli import main as cli_main
    from tempergraph.run.runner import RunOutcome

    refused = probe()
    if refused is not None:  # DTR-B4: the refusal of the same call without `--detach`
        return cli_main._report(env, refused, a.json)
    root = cli_main._root(env)
    words = _words(env, a)
    caller = env.caller(a)
    ensure_state_root(root)
    ticket = detached_ticket.write(root, {"verb": verb, "words": words, "caller": caller, "cwd": str(env.cwd),
                                          "thread": thread, "files": _files(env, words, verb)})
    starter = env.starter
    if starter is None:
        from tempergraph.detach import start_detached

        starter = start_detached
    if not starter(ticket, home_path(), cwd=env.cwd):  # DTR-B6
        detached_ticket.discard(root, ticket)
        return cli_main._report(env, RunOutcome(exit_code=ExitCode.BUDGET_OR_INFRA, reason="launch_failed",
                                                message="the run's process could not be started"), a.json)
    workflow, _, task = thread.partition("/")
    call_id = str(caller.get("call_id") or "")
    folder = run_dir(root, workflow, task)
    lock = lock_path(root, workflow, task)
    result = detached_ticket.result_path(root, ticket)
    quiet_since = time.monotonic()
    while True:
        if call_id and detached._called(folder / "run.jsonl", call_id):
            return _report(env, a, thread)
        if result.is_file():
            return _ended(env, root, ticket, result)
        gone = start_detached_ended(ticket)
        if gone is not None:  # the process ended; it may have written its result just before, so look once more
            if call_id and detached._called(folder / "run.jsonl", call_id):
                return _report(env, a, thread)
            if result.is_file():
                return _ended(env, root, ticket, result)
            detached_ticket.discard(root, ticket)
            return cli_main._report(env, RunOutcome(
                exit_code=ExitCode.BUDGET_OR_INFRA, reason="launch_failed",
                message=f"the run's process ended (exit {gone}) before the run started"), a.json)
        if is_held(lock):
            quiet_since = time.monotonic()
        elif time.monotonic() - quiet_since > SILENT_SECONDS:
            detached_ticket.discard(root, ticket)
            return cli_main._report(env, RunOutcome(exit_code=ExitCode.BUDGET_OR_INFRA, reason="launch_failed",
                                                    message="the run's process ended before the run started"), a.json)
        time.sleep(POLL_SECONDS)


def _ended(env: Any, root: Path, ticket: str, result: Path) -> int:
    """DTR-B5: what the process wrote before its `run_started`, and its exit code."""
    try:
        doc = json.loads(result.read_text(encoding="utf-8"))
        code, text = int(doc["exit_code"]), str(doc["text"])
    except (OSError, ValueError, KeyError, TypeError):
        time.sleep(POLL_SECONDS)  # the file may still be being written
        try:
            doc = json.loads(result.read_text(encoding="utf-8"))
            code, text = int(doc["exit_code"]), str(doc["text"])
        except (OSError, ValueError, KeyError, TypeError):
            code, text = int(ExitCode.BUDGET_OR_INFRA), "the run's process ended before the run started\n"
    detached_ticket.discard(root, ticket)
    env.err.write(text)
    return code
