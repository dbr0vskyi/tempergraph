"""The process of a detached `run` or `resume`: `python -m tempergraph.cli.detached <ticket id>` (DTR-B7, DTR-B9).

The command left a ticket (`detached_ticket`); this process reads it once, goes to the command's working directory,
replays the verb and its words through the same `cli.main.main` with the command's caller block (so nothing is
classified again, DTR-B8) and keeps what it writes to standard output and standard error, scrubbed, in `process.log`
of the thread's run folder, each process adding to the file. Text written before the run folder exists is held in
memory, so a refused start leaves no folder; when the process ends before its `run_started`, the text and the exit
code also go to the result file beside the ticket, where the command reads them (DTR-B5).
"""

from __future__ import annotations

import contextlib
import json
import os
import sys
import time
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import IO, Any

from tempergraph.cli import detached_ticket
from tempergraph.security.scrub import scrub
from tempergraph.store.layout import state_root_path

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
        if not self.pending:
            return
        path = self.find()
        if path is None:
            return
        data = scrub("".join(self.pending))
        self.pending = []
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


def _direct(root: Path, verb: str, words: list[str]) -> Path | None:
    """The run folder the words name, when they name it plainly."""
    if not words:
        return None
    if verb == "resume" and len(words) > 1:
        task = words[1].split("/", 1)[-1]
    elif verb == "run" and "--task-id" in words and words.index("--task-id") + 1 < len(words):
        task = words[words.index("--task-id") + 1]
    else:
        return None
    return root / "runs" / words[0] / task


def _locator(root: Path, verb: str, words: list[str], call_id: str, since: float) -> Callable[[], Path | None]:
    found: list[Path] = []

    def find() -> Path | None:
        if found:
            return found[0]
        folder = _direct(root, verb, words)
        if folder is not None and (folder / "run.jsonl").is_file():
            found.append(folder / "process.log")
        elif call_id and (root / "runs").is_dir():
            for log in (root / "runs").glob("*/*/run.jsonl"):
                try:
                    if log.stat().st_mtime >= since and _called(log, call_id):
                        found.append(log.parent / "process.log")
                        break
                except OSError:
                    continue
        return found[0] if found else None

    return find


def _replace_files(words: list[str], files: dict[str, str], root: Path, ticket_id: str) -> tuple[list[str], list[Path]]:
    """Gives each file the command read back to the replay as a private file the process removes afterwards."""
    out: list[str] = []
    made: list[Path] = []
    skip = False
    for i, w in enumerate(words):
        if skip:
            skip = False
            continue
        opt, eq, _val = w.partition("=")
        if opt in files:
            path = root / "tickets" / f"{ticket_id}.{len(made)}.file"
            fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                fh.write(files[opt])
            made.append(path)
            if eq:
                out.append(f"{opt}={path}")
            else:
                out += [w, str(path)]
                skip = i + 1 < len(words)
            continue
        out.append(w)
    return out, made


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
        err.write("tempergraph: the detached ticket is missing or malformed\n")
        return 2
    try:
        os.chdir(ticket["cwd"])
    except OSError as exc:
        err.write(f"tempergraph: the detached working directory is not usable ({type(exc).__name__})\n")
        return 2
    words, made = _replace_files(list(ticket["words"]), ticket["files"], root, ticket_id)
    call_id = str(ticket["caller"].get("call_id") or "")
    writer = Writer(_locator(root, ticket["verb"], list(ticket["words"]), call_id, since))
    real_out, real_err = sys.stdout, sys.stderr
    code = 1
    sys.stdout = sys.stderr = writer  # type: ignore[assignment]
    try:
        code = cli_main.main([ticket["verb"], *words], out=writer, err=writer, caller_block=dict(ticket["caller"]), **seams)
    finally:
        sys.stdout, sys.stderr = real_out, real_err
        for path in made:
            with contextlib.suppress(OSError):
                path.unlink()
        writer.flush()
        log = writer.find()
        started = log is not None and call_id != "" and _called(log.parent / "run.jsonl", call_id)
        if not started:
            doc = {"exit_code": code, "text": scrub(writer.text)}
            target = detached_ticket.result_path(root, ticket_id)
            fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                json.dump(doc, fh)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
