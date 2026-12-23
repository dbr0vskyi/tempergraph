"""What an `otlp` sink keeps in the home folder's `outbox/`: its secret key (CST-B32)."""

from __future__ import annotations

import contextlib
import os
import secrets
import tempfile
from pathlib import Path


class KeyUnavailable(Exception):
    """The sink's key can be neither made nor read; the sink is disabled."""

    reason = "failed"


def sink_key(home: Path, name: str) -> bytes:
    """The key of this machine for the sink `name`, made once and owner-only. It is written whole and then linked
    into place, so of two processes that make it one wins and the other reads it."""
    path = home / "outbox" / f"{name}.key"
    try:
        if not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
            fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.")  # mode 0600
            try:
                with os.fdopen(fd, "w", encoding="ascii") as fh:
                    fh.write(secrets.token_hex(32))
                with contextlib.suppress(FileExistsError):
                    os.link(tmp, path)
            finally:
                os.unlink(tmp)
        key = bytes.fromhex(path.read_text(encoding="ascii").strip())
    except (OSError, ValueError) as exc:
        raise KeyUnavailable(f"sink {name}: its key cannot be made or read ({type(exc).__name__})") from exc
    if len(key) != 32:
        raise KeyUnavailable(f"sink {name}: its key file does not hold a key")
    return key
