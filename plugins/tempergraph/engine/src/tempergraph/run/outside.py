"""Asking a declared outside source for a command's result and tying its answer to the tree (OCR-B5 to OCR-B11,
OCR-B16, OCR-B18).

This module starts no process of its own: the source starts through `run_command` (SEC-B7). It reads git only and
writes nothing in the repository.
"""

from __future__ import annotations

import contextlib
import json
import math
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
from typing import Any

from tempergraph import git as gitmod
from tempergraph.run.commands import (
    TAIL_CHARS,
    TAIL_LINES,
    CommandRefusal,
    CommandRun,
    OutsideSource,
    ResolvedCommand,
    run_command,
)
from tempergraph.security.scrub import DROPPED, head_tail, scrub

READ_BYTES = 4_194_304  # the last bytes of the source's output the engine reads
ISOLATED = "base layout"  # OSO-B15: the closed word of the record's `isolation`
WORDS = ("not asked", "no base layout", "unavailable", "unreadable", "other command", "not finished", "commit unknown", "tree differs",
         "other commit", "changed while asked", "answered", "no base commit", "source program changed")  # OCR-B16: the closed list


@dataclass
class Asked:
    """What came of a source: a word of the closed list, the commit it was asked about (empty when it was not
    started) and, for `answered`, the command's run."""
    word: str
    commit_asked: str = ""
    run: CommandRun | None = None
    seconds_used: float = 0.0  # the seconds the source's process took, to count against the check's limit
    isolation: str = ""  # `base layout` exactly when the source's process was started (OSO-B15)
    key: str = ""  # OCR-B10: the reuse key of the tree the answer was tied to (read before and after the source ran)
    reason: str = ""  # OSS-B2: `no room` for a call left `not asked` because the limit cannot hold its seconds
    bound_s: float | None = None  # OSS-B3: the seconds given, set only for a call that ended at its bound
    usual_s: float | None = None  # OSS-B3: the usual time, None when none was known
    used_s: float | None = None  # OSS-B3: the seconds from the start of the call to its end


def command_text(cmd: ResolvedCommand) -> str:
    """OCR-B8: the command's words, led by `cd` into its folder if it has one."""
    words = " ".join(cmd.argv)
    return f"cd {cmd.cwd} && {words}" if cmd.cwd else words


def _bound(source: OutsideSource, usual_s: float | None) -> float:
    """OCR-B7: the smaller of the declaration's bound and the source's usual time (the bound when none is known),
    rounded up to a whole number of seconds and at least 1."""
    raw = float(source.bound_s) if usual_s is None else min(float(source.bound_s), usual_s)
    return float(max(1, math.ceil(raw)))


def _need(min_start_s: float, recorded_s: float | None) -> float:
    """OSS-B2: the larger of the minimum start and 1.25 times the recorded duration, the product taken on the number
    as written."""
    times = float(Decimal("1.25") * Decimal(str(recorded_s))) if recorded_s is not None else 0.0
    return max(min_start_s, times)


def _no_room(bound: float, left_s: float, min_start_s: float, recorded_s: float | None) -> bool:
    """OSS-B2: the seconds left less the larger of the minimum start and the need of the recorded duration are below
    the seconds the source would be given."""
    return bound <= 0 or left_s - _need(min_start_s, recorded_s) < bound


def room_s(source: OutsideSource, usual_s: float | None, min_start_s: float, recorded_s: float | None) -> float:
    """OSS-B7: the seconds the check's limit has to leave at a call for the source to be asked: the bound of OCR-B7
    plus the need of OSS-B2, rounded up to a whole second."""
    return float(math.ceil(Decimal(str(_bound(source, usual_s))) + Decimal(str(_need(min_start_s, recorded_s)))))


def _note(out_dir: Path, number: int, name: str, bound: float, usual_s: float | None, used: float) -> None:
    """OSS-B4: the one line of a call that ended at its bound, in its own file beside the command's `<n>.out`."""
    known = "usual time not known" if usual_s is None else f"usual time {round(usual_s)} s"
    line = f"outside source {name} ended at its bound: given {round(bound)} s, {known}, used {round(used)} s\n"
    with contextlib.suppress(OSError):  # a source never raises the check (OCR-B13)
        (out_dir / f"{number}.outside.note").write_text(line, encoding="utf-8")


def _last_line(path: Path) -> str | None:
    try:
        with open(path, "rb") as fh:
            fh.seek(0, 2)
            size = fh.tell()
            fh.seek(max(0, size - READ_BYTES))
            data = fh.read()
    except OSError:
        return None
    for line in reversed(data.decode("utf-8", errors="replace").splitlines()):
        if line.strip():
            return line
    return None


def _number(value: object) -> bool:
    return isinstance(value, int | float) and not isinstance(value, bool) and math.isfinite(value)


def _parse(line: str | None) -> dict[str, Any] | None:
    """OCR-B9: the answer object, or None when the line is not one the engine can read."""
    if line is None:
        return None
    try:
        doc = json.loads(line)
    except ValueError:
        return None
    if not isinstance(doc, dict):
        return None
    commit, exit_code, seconds = doc.get("commit"), doc.get("exit_code", "missing"), doc.get("seconds")
    if not (isinstance(commit, str) and gitmod.is_commit_id(commit) and isinstance(doc.get("command"), str)
            and isinstance(doc.get("finished"), bool) and isinstance(doc.get("tail"), str)
            and isinstance(doc.get("output"), str)):
        return None
    if exit_code == "missing" or not (exit_code is None or (isinstance(exit_code, int)
                                                            and not isinstance(exit_code, bool))):
        return None
    if seconds is None or not _number(seconds) or seconds < 0:
        return None
    return doc


def _tie(doc: dict[str, Any], text: str, workdir: Path, leave_out: Sequence[str], asked: str) -> str:
    """OCR-B10: the word for an answer that is not used, or `answered` when it is tied to the tree and names the
    commit `asked` (the change while the source worked is read by the caller)."""
    from tempergraph.run.checks import _left_out_of  # checks calls this module; the import waits for the call

    if doc["command"] != text:
        return "other command"
    if not doc["finished"] or doc["exit_code"] is None:
        return "not finished"
    commit = str(doc["commit"])
    try:
        if not gitmod.commit_exists(workdir, commit):
            return "commit unknown"
        paths = gitmod.paths_differing(workdir, commit)
    except gitmod.GitError:
        return "commit unknown"
    for path in paths:
        if path.startswith(".tempergraph") or _left_out_of(path, list(leave_out)):
            continue
        return "tree differs"
    if commit != asked:
        return "other commit"
    return "answered"


def _keep(text: str, scrubber: Callable[[str], str]) -> str:
    try:
        return scrubber(text)
    except Exception:
        return DROPPED


def ask(source: OutsideSource, cmd: ResolvedCommand, workdir: Path, *, leave_out: Sequence[str] = (),
        left_s: float, min_start_s: float, recorded_s: float | None, out_dir: Path, number: int,
        resolve: Callable[[str], ResolvedCommand | CommandRefusal], python_path: Sequence[str] = (),
        scrubber: Callable[[str], str] = scrub, lay_out: Callable[[float], Path | None] | None = None,
        key_of: Callable[[], str | None] | None = None, usual_s: float | None = None,
        announce: Callable[[float], None] | None = None) -> Asked:
    """Ask `source` for the result of `cmd` on the workspace's head commit (OCR-B5, OCR-B8) and tie the answer to the
    tree (OCR-B10). `key_of` gives the call's reuse key as it stands now, None when it cannot be told; by default the
    key of the tree alone. `usual_s` is the source's usual time (OSS-B1), None when none is known; `announce` gets the
    seconds the source is given just before it starts. Never raises for a source's failure: the word says what came
    of it (OCR-B16)."""
    from tempergraph.run.checks import reuse_key  # see `_tie`

    bound = _bound(source, usual_s)
    if _no_room(bound, left_s, min_start_s, recorded_s):
        return Asked("not asked", reason="no room")
    try:
        commit = gitmod.head_commit(workdir)
        if not gitmod.workspace_clean(workdir):
            return Asked("not asked")
        tree = gitmod.tree_id(workdir, commit)
    except (gitmod.GitError, OSError):
        return Asked("not asked")
    text = command_text(cmd)
    started = time.monotonic()
    resolved = resolve(source.command)
    if isinstance(resolved, CommandRefusal):
        return Asked("unavailable", commit)
    if lay_out is None:  # OSO-B12: a source never starts in the workspace
        return Asked("no base layout")
    try:
        start = lay_out(bound)  # OSO-B9: the layout's seconds are bounded by the first bound and counted
    except Exception:
        start = None
    laid = time.monotonic() - started
    if start is None:
        return Asked("no base layout", seconds_used=laid)
    if _no_room(bound, left_s - laid, min_start_s, recorded_s):
        return Asked("not asked", seconds_used=laid, reason="no room")
    named = sorted(set(leave_out))
    current = key_of or (lambda: reuse_key(cmd, workdir, python_path, named))
    if announce is not None:
        announce(bound)
    before = current()
    own = out_dir / f"{number}.outside.out"
    try:
        run = run_command(resolved, start, own, bound, confine=workdir, env_extra={
            "TEMPERGRAPH_OUTSIDE_COMMAND": text, "TEMPERGRAPH_OUTSIDE_COMMIT": commit,
            "TEMPERGRAPH_OUTSIDE_TREE": tree, "TEMPERGRAPH_OUTSIDE_SECONDS": str(int(bound))})
        used = time.monotonic() - started
        iso = "" if run.not_started else ISOLATED  # OSO-B15: set when the source's process was started
        if run.timed_out and not run.not_started:  # OSS-B3, OSS-B4: the call ended at its bound
            _note(out_dir, number, source.name, bound, usual_s, used)
            return Asked("unavailable", commit, seconds_used=used, isolation=iso, bound_s=bound, usual_s=usual_s,
                         used_s=used)
        if run.not_started or run.exit_code != 0:
            return Asked("unavailable", commit, seconds_used=used, isolation=iso)
        line = _last_line(own)
        if line is None:
            return Asked("unavailable", commit, seconds_used=used, isolation=iso)
        doc = _parse(line)
        if doc is None:
            return Asked("unreadable", commit, seconds_used=used, isolation=iso)
        word = _tie(doc, text, workdir, named, commit)
        if word == "answered" and (before is None or current() != before):
            word = "changed while asked"
        if word != "answered":
            return Asked(word, commit, seconds_used=used, isolation=iso)
        tail = "\n".join(str(doc["tail"]).splitlines()[-TAIL_LINES:])
        answer = CommandRun(
            argv=cmd.argv, exit_code=int(doc["exit_code"]), finished=True, reused=True, duration_s=float(doc["seconds"]),
            output_path=str(out_dir / f"{number}.out"), tail=head_tail(_keep(tail, scrubber), TAIL_CHARS),
            python_path=list(python_path), outcome="finished", prefix=cmd.prefix, cwd=cmd.cwd, source=source.name,
            outside_result="answered", commit_asked=commit, reported_s=float(doc["seconds"]), left_out=named,
            isolation=iso)
        try:
            Path(answer.output_path).write_text(_keep(str(doc["output"]), scrubber), encoding="utf-8")
            Path(answer.output_path).chmod(0o600)
        except OSError:  # a source never raises the check (OCR-B13): the command runs on the machine
            return Asked("unavailable", commit, seconds_used=used, isolation=iso)
        return Asked("answered", commit, answer, used, iso, before or "")
    finally:
        own.unlink(missing_ok=True)  # it holds the answer unscrubbed (OCR-B18)
