"""The verb `aggregate` (spec RSA-B2, RSA-B19, RSA-B20; PRR-B1 to PRR-B14): the run statistics aggregate of published
run rows, written as JSON to a file or to standard output. Read-only: it reads its source and the commit id it is
given, and nothing else (no run store, network or clock). A refusal (including an output that cannot be written) exits 2 with no output and no file written.
"""

from __future__ import annotations

import argparse
import os
import re
import tempfile
from pathlib import Path
from typing import Any

from tempergraph.constants import ExitCode
from tempergraph.observe.published_rows import SourceError, load
from tempergraph.observe.run_aggregate import build, render

_HEX = re.compile(r"[0-9A-Fa-f]+")


def add_parsers(sub: Any) -> None:
    p = sub.add_parser("aggregate", help="the run statistics aggregate from published rows")
    p.add_argument("source", help="a rows file, or a checkout of the stats branch (its accumulated/runs.jsonl is read)")
    p.add_argument("--out", metavar="FILE", default=None,
                   help="the file to write, its folder made; by default the aggregate goes to standard output")
    p.add_argument("--commit", metavar="HEX", default=None,
                   help="the stats-branch commit id the rows were taken from (hexadecimal)")


def _path(env: Any, name: str) -> Path:
    p = Path(name)
    return p if p.is_absolute() else env.cwd / p


def _write(path: Path, data: bytes) -> None:
    """Write the whole file to a temporary name in its folder, then move it into place."""
    path.parent.mkdir(parents=True, exist_ok=True)
    handle, temporary = tempfile.mkstemp(dir=path.parent, prefix=".aggregate-", suffix=".tmp")
    try:
        with os.fdopen(handle, "wb") as out:
            out.write(data)
        os.chmod(temporary, 0o644)
        os.replace(temporary, path)
    except BaseException:
        if os.path.exists(temporary):
            os.unlink(temporary)
        raise


def cmd_aggregate(env: Any, a: argparse.Namespace) -> int:
    if a.commit is not None and _HEX.fullmatch(a.commit) is None:
        env.err.write("tempergraph: refused: --commit holds a character that is not a hexadecimal digit\n")
        return int(ExitCode.USAGE)
    try:
        loaded = load(_path(env, a.source))
    except SourceError as exc:
        env.err.write(f"tempergraph: refused: {exc}\n")
        return int(ExitCode.USAGE)
    if loaded.problems:
        for problem in loaded.problems:
            env.err.write(f"tempergraph: refused: {problem}\n")
        env.err.write(f"tempergraph: refused: {len(loaded.problems)} problem(s); no file written\n")
        return int(ExitCode.USAGE)
    data = render(build(loaded, a.commit))
    if a.out is None:
        env.out.write(data.decode("utf-8"))
        return 0
    try:
        _write(_path(env, a.out), data)
    except OSError as exc:
        env.err.write(f"tempergraph: refused: {a.out} cannot be written ({type(exc).__name__})\n")
        return int(ExitCode.USAGE)
    return 0
