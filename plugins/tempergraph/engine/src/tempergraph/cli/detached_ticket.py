"""The ticket of a detached `run` or `resume` (DTR-B7, SEC-B5, SEC-B6).

A person's text (the request, a feedback, the contents of an answers file) never goes on a command line or in an
environment variable: the command writes it here, owner-only, and the detached process reads it once and removes it.
The ticket lives in `<state root>/tickets/`, beside it the result file the process writes when it ends before its
run has started (DTR-B5).
"""

from __future__ import annotations

import contextlib
import json
import os
import re
import uuid
from pathlib import Path
from typing import Any

VERBS = ("run", "resume")
ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,100}$")
THREAD = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,100}/[A-Za-z0-9][A-Za-z0-9._-]{0,100}$")  # `<workflow>/<task id>`


def _folder(root: Path) -> Path:
    return root / "tickets"


def _path(root: Path, ticket_id: str) -> Path:
    return _folder(root) / f"{ticket_id}.json"


def write(root: Path, doc: dict[str, Any]) -> str:
    """Writes the ticket owner-only through a temporary file and returns its id."""
    folder = _folder(root)
    folder.mkdir(parents=True, exist_ok=True, mode=0o700)
    os.chmod(folder, 0o700)
    ticket_id = uuid.uuid4().hex
    body = {"schema_version": 1, "id": ticket_id, **doc}
    tmp = folder / f".{ticket_id}.tmp"
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        json.dump(body, fh)
    os.chmod(tmp, 0o600)
    os.replace(tmp, _path(root, ticket_id))
    return ticket_id


def _valid(doc: Any, ticket_id: str) -> bool:
    return (isinstance(doc, dict) and doc.get("id") == ticket_id and doc.get("verb") in VERBS
            and isinstance(doc.get("words"), list) and all(isinstance(w, str) for w in doc["words"])
            and isinstance(doc.get("caller"), dict) and isinstance(doc.get("cwd"), str)
            and isinstance(doc.get("files"), dict)
            and all(isinstance(k, str) and isinstance(v, str) for k, v in doc["files"].items())
            and (doc.get("thread") is None or (isinstance(doc["thread"], str) and THREAD.match(doc["thread"]) is not None)))


def read(root: Path, ticket_id: str, remove: bool = True) -> dict[str, Any] | None:
    """The validated ticket, removed once read; None for a missing, malformed or foreign ticket."""
    if not ID.match(ticket_id):
        return None
    path = _path(root, ticket_id)
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        doc = None
    else:
        if remove:
            with contextlib.suppress(OSError):
                path.unlink()
    return doc if _valid(doc, ticket_id) else None


def result_path(root: Path, ticket_id: str) -> Path:
    """The file the process writes, beside the ticket: its exit code and the text it wrote before `run_started`."""
    return _folder(root) / f"{ticket_id}.result.json"


def discard(root: Path, ticket_id: str) -> None:
    """Removes the ticket and its result file; quiet when they are gone."""
    if not ID.match(ticket_id):
        return
    for path in (_path(root, ticket_id), result_path(root, ticket_id)):
        with contextlib.suppress(OSError):
            path.unlink()
