"""The files a finding cites and the files a judge session opened (JUO-B1, JUO-B2, JUO-B3, JUO-B8).

Pure functions: the callers give the workspace, the recorded calls and the changed paths.
"""

from __future__ import annotations

import fnmatch
import os
import posixpath
import re
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

_TOKEN = re.compile(r"[\w./\\\-*?\[\]~]+")
_LINE_SUFFIX = re.compile(r":\d+(?:-\d+)?$")
_GLOB = frozenset("*?[]")


def _relative(token: str, workspace: Path) -> str | None:
    """The workspace-relative posix path a token names, or None when it names a place outside the workspace."""
    token = token.strip()
    if not token:
        return None
    if os.path.isabs(token):
        try:
            rel = os.path.relpath(token, workspace)
        except ValueError:
            return None
    else:
        rel = token
    rel = posixpath.normpath(rel.replace(os.sep, "/"))
    if rel in ("", ".") or rel == ".." or rel.startswith("../"):
        return None
    return rel


def _skipped(path: str, patterns: Sequence[str]) -> bool:
    return any(fnmatch.fnmatchcase(path, posixpath.normpath(p)) for p in patterns)


def cited_files(place: str, fix: str, workspace: Path, skip: Sequence[str] = ()) -> list[str]:
    """JUO-B1: the workspace files a finding's `place` and `fix` name, in the order named, each once.

    A token is a whole path (never part of a longer one), with or without a line suffix. A folder, a glob pattern,
    a missing file, a path outside the workspace and a file a `judge_may_skip` pattern leaves out cite nothing.
    """
    out: list[str] = []
    for text in (place or "", fix or ""):
        for m in _TOKEN.finditer(text):
            token = m.group(0).rstrip(".,;")
            token = _LINE_SUFFIX.sub("", token)
            if not token or _GLOB & set(token):
                continue
            rel = _relative(token, workspace)
            if rel is None or rel in out or _skipped(rel, skip):
                continue
            try:
                if (workspace / rel).is_file():
                    out.append(rel)
            except OSError:
                continue
    return out


def opened_files(calls: Sequence[Mapping[str, Any]] | None, workspace: Path, *, can_read: bool,
                 changed: Sequence[str] | None) -> frozenset[str] | None:
    """JUO-B2, JUO-B3: the files a judge session opened, or None (no count, never an empty set) when its calls are
    not recorded, name no target, its tools include none that reads, or no changed paths are recorded."""
    if not calls or not can_read or changed is None:
        return None
    if not any(isinstance(c.get("target"), str) and c.get("target") for c in calls):
        return None
    opened: set[str] = set()
    for c in calls:
        target = c.get("target")
        if c.get("capability") != "read" or c.get("ok") is not True or not isinstance(target, str):
            continue
        rel = _relative(_LINE_SUFFIX.sub("", target), workspace)
        if rel is not None:
            opened.add(rel)
    return frozenset(opened)


def counted(cited: Sequence[str], opened: frozenset[str]) -> dict[str, int]:
    """JUO-B8: how many files a blocker cites and how many of them the session opened."""
    return {"files": len(cited), "opened": sum(1 for f in cited if f in opened)}
