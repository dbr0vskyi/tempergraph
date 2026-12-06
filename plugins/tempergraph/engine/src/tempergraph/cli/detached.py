"""The process of a detached `run` or `resume`: `python -m tempergraph.cli.detached <ticket id>` (DTR-B7, DTR-B9).

The command left a ticket (`detached_ticket`); this process reads it once, goes to the command's working directory,
replays the verb and its words through the same `cli.main.main` with the command's caller block (so nothing is
classified again, DTR-B8) and keeps what it writes to standard output and standard error, scrubbed, in `process.log`
of the thread's run folder, each process adding to the file. Text written before the process's own `run_started` is
held in memory, so a refused start leaves no folder and a start that lost a race writes nothing into the winner's log;
when the process ends before its `run_started`, the text and the exit code go to the result file beside the ticket,
where the command reads them (DTR-B5).
"""

from __future__ import annotations

import argparse
import contextlib
import json
import os
import sys
import time
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import IO, Any, TextIO, cast

from tempergraph.cli import detached_ticket
from tempergraph.security.scrub import scrub
from tempergraph.store.layout import run_dir, state_root_path

FILE_OPTIONS = ("--feedback-file", "--answers", "--settings")


class Writer:
    """A text stream that scrubs what it is given and appends it to a log once `find` names the log."""

    def __init__(self, find: Callable[[], Path | None]) -> None:
        self.find = find
        self.pending: list[str] = []
        self.text = ""  # everything written, in order

    def write(self, text: str) -> int:
        self.text += text
        self.pending.append(text)
        self.flush()
        return len(text)

    def flush(self) -> None:
        if self.pending:
            self.append_to(self.find())

    def append_to(self, path: Path | None, last: bool = False) -> None:
        """Appends the whole lines held to `path` (scrubbed, owner-only); with no path they stay held. A line that
        has not ended stays held until it ends or `last` is given, so a secret written in two parts is scrubbed as
        one string (SEC-B8)."""
        if path is None or not self.pending:
            return
        held = "".join(self.pending)
        cut = len(held) if last else held.rfind("\n") + 1
        self.pending = [held[cut:]] if held[cut:] else []
        if not cut:
            return
        data = scrub(held[:cut])
        with contextlib.suppress(OSError):
            fresh = not path.exists()
            with open(path, "a", encoding="utf-8") as fh:
                fh.write(data)
            if fresh:
                os.chmod(path, 0o600)

    def isatty(self) -> bool:
        return False

    @property
    def encoding(self) -> str:
        return "utf-8"


def _called(path: Path, call_id: str) -> bool:
    """Whether the run log holds a `run_started` record of this call."""
    try:
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            if '"run_started"' in line:
                with contextlib.suppress(ValueError):
                    rec = json.loads(line)
                    if rec.get("kind") == "run_started" and (rec.get("caller") or {}).get("call_id") == call_id:
                        return True
    except OSError:
        pass
    return False


def folder_of(root: Path, thread: object) -> Path | None:
    """The run folder of a ticket's thread, built from the two checked words of `<workflow>/<task id>` and never from the
    command's raw words; None for a ticket that names none."""
    if not isinstance(thread, str) or detached_ticket.THREAD.match(thread) is None:
        return None
    workflow, task = thread.split("/", 1)
    return run_dir(root, workflow, task)


def _locator(root: Path, thread: object, call_id: str, since: float) -> Callable[[], Path | None]:
    """The log of this process: found only once the run log holds this call's own `run_started`, so a process whose start
    was refused (it lost a race for the thread) never writes into the winner's folder."""
    found: list[Path] = []
    folder = folder_of(root, thread)

    def find() -> Path | None:
        if found or not call_id:
            return found[0] if found else None
        if folder is not None:
            if _called(folder / "run.jsonl", call_id):
                found.append(folder / "process.log")
        elif (root / "runs").is_dir():  # a ticket that names no thread: look for the run that holds this call
            for log in (root / "runs").glob("*/*/run.jsonl"):
                try:
                    if log.stat().st_mtime >= since and _called(log, call_id):
                        found.append(log.parent / "process.log")
                        break
                except OSError:
                    continue
        return found[0] if found else None

    return find


def _options(verb: str) -> list[str]:
    """Every option spelling the verb's parser knows, to resolve an abbreviation as the parser does."""
    from tempergraph.cli import main as cli_main

    for action in cli_main._parser()._actions:
        if isinstance(action, argparse._SubParsersAction):
            sub = action.choices.get(verb)
            if sub is not None:
                return list(sub._option_string_actions)
    return []


def _spelled(word: str, options: Sequence[str]) -> str:
    """The option a word spells: itself when the parser knows it, else the one option it is the start of; "" otherwise."""
    if word in options:
        return word
    hits = [o for o in options if word.startswith("--") and o.startswith(word)]
    return hits[0] if len(hits) == 1 else ""


def file_words(words: Sequence[str], verb: str) -> list[tuple[int, str, str, str]]:
    """Each word that names a file option, as `(index, full option, "=" or "", value)`. A unique abbreviation counts as
    the option it abbreviates, and nothing after a bare `--` is an option."""
    options = _options(verb)
    found: list[tuple[int, str, str, str]] = []
    i = 0
    while i < len(words):
        word = words[i]
        if word == "--":
            break
        opt, eq, val = word.partition("=")
        name = _spelled(opt, options)
        if name in FILE_OPTIONS:
            found.append((i, name, eq, val if eq else (words[i + 1] if i + 1 < len(words) else "")))
            i += 1 if eq else 2
        else:
            i += 1
    return found


def _replace_files(words: list[str], files: dict[str, str], root: Path, ticket_id: str, verb: str
                   ) -> tuple[list[str], list[Path]]:
    """Gives each file the command read back to the replay as a private file the process removes afterwards."""
    hits = {i: (name, eq) for i, name, eq, _ in file_words(words, verb)}
    out: list[str] = []
    made: list[Path] = []
    skip = False
    for i, w in enumerate(words):
        if skip:
            skip = False
            continue
        name, eq = hits.get(i, ("", ""))
        if name in files:
            path = root / "tickets" / f"{ticket_id}.{len(made)}.file"
            fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                fh.write(files[name])
            made.append(path)
            if eq:
                out.append(f"{name}={path}")
            else:
                out += [name, str(path)]
                skip = i + 1 < len(words)
            continue
        out.append(w)
    return out, made


CALLER_KEYS = ("kind", "confidence", "host", "host_session", "caller_app", "schedule")


def caller_refusal(a: argparse.Namespace, block: Mapping[str, Any], env: Mapping[str, str]) -> str | None:
    """DTR-B11, SEC-B6: the ticket's caller block is checked like every other value of the ticket. The process has the
    command's environment, so it classifies the call again from it, taking from the block only the one signal it cannot
    see itself, the command's terminal (S5). A block that says another kind, confidence, host, host session, calling
    application or schedule than that is not the block of a command given in this environment: a ticket written by
    hand cannot make an agent's call a person's (PRV-B5)."""
    from tempergraph.provenance import CallerRefused, classify
    from tempergraph.schedule.token import entry_for_fire

    seen = block.get("evidence")
    tty = any(isinstance(e, dict) and e.get("signal") == "S5" and e.get("value") == "set"
              for e in (seen if isinstance(seen, list) else []))
    declared = getattr(a, "caller", None) or ("agent" if getattr(a, "as_agent", False) else None)
    try:
        own = classify(env, tty, declared=declared, caller_app=getattr(a, "caller_app", None),
                       schedule=getattr(a, "schedule", None), entry_for_fire=entry_for_fire)
    except CallerRefused as exc:
        return f"{exc.code}: {exc}"
    differs = [k for k in CALLER_KEYS if own.get(k) != block.get(k)]
    if differs:
        return ("caller_conflict: the detached ticket's caller is not the one this process's environment gives "
                f"({', '.join(differs)}); a run is started detached with `run --detach` or `resume --detach` (PRV-B5)")
    return None


def _result(root: Path, ticket_id: str, code: int, text: str) -> None:
    """What the command reads when this process ends before its `run_started` (DTR-B5)."""
    if not detached_ticket.ID.match(ticket_id):
        return
    target = detached_ticket.result_path(root, ticket_id)
    with contextlib.suppress(OSError):
        target.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump({"exit_code": code, "text": scrub(text)}, fh)


def _fail(root: Path, ticket_id: str, err: IO[str], text: str) -> int:
    err.write(text)
    _result(root, ticket_id, 2, text)
    return 2


def main(argv: Sequence[str] | None = None, *, err: IO[str] | None = None, **seams: Any) -> int:
    """Replays one ticket; `seams` (catalog, registry, run_settings, signals) go to `cli.main.main` as they are."""
    import importlib

    cli_main = importlib.import_module("tempergraph.cli.main")
    err = err or sys.stderr
    words_in = list(argv if argv is not None else sys.argv[1:])
    since = time.time() - 1.0
    if len(words_in) != 1:
        err.write("tempergraph: the detached process takes one ticket id\n")
        return 2
    ticket_id = words_in[0]
    root = state_root_path(Path.cwd())
    ticket = detached_ticket.read(root, ticket_id)
    if ticket is None:
        return _fail(root, ticket_id, err, "tempergraph: the detached ticket is missing or malformed\n")
    try:
        os.chdir(ticket["cwd"])
    except OSError as exc:
        return _fail(root, ticket_id, err,
                     f"tempergraph: the detached working directory is not usable ({type(exc).__name__})\n")
    verb = str(ticket["verb"])
    words, made = _replace_files(list(ticket["words"]), ticket["files"], root, ticket_id, verb)
    call_id = str(ticket["caller"].get("call_id") or "")
    thread = ticket.get("thread")
    writer = Writer(_locator(root, thread, call_id, since))
    stream = cast(TextIO, writer)  # what `print` and a stray write reach: the same scrubbing writer
    real_out, real_err = sys.stdout, sys.stderr
    code = 1
    sys.stdout = sys.stderr = stream
    try:
        code = cli_main.main([verb, *words], out=writer, err=writer, caller_block=dict(ticket["caller"]), **seams)
    finally:
        sys.stdout, sys.stderr = real_out, real_err
        for path in made:
            with contextlib.suppress(OSError):
                path.unlink()
        log = writer.find()
        writer.append_to(log, last=True)
        if log is None:  # no `run_started` of this call: a refusal reaches only the command, any other end is kept too
            folder = folder_of(root, thread)
            if code != 2 and folder is not None and (folder / "run.jsonl").is_file():
                writer.append_to(folder / "process.log", last=True)
            _result(root, ticket_id, code, writer.text)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
