"""The thread ids of one checkpoint database, read without the graph library (RVL-B3).

A read that lists threads needs the ids and nothing of their state, so it asks the database itself: the file opens
read-only as `checkpoint.open_readonly` opens it (no write-ahead log present: `immutable`, else `mode=ro`) and no
file is created. This module imports no LangGraph module.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

BUSY_TIMEOUT_S = 60.0


def thread_ids_of(path: Path) -> list[str]:
    """Every thread id in the database at `path`, sorted; empty for a missing file or a query that fails."""
    if not path.exists():
        return []
    mode = "mode=ro" if path.with_name(path.name + "-wal").exists() else "mode=ro&immutable=1"
    try:
        conn = sqlite3.connect(f"file:{path}?{mode}", uri=True, timeout=BUSY_TIMEOUT_S, check_same_thread=False)
    except sqlite3.Error:
        return []
    try:
        rows = conn.execute("SELECT DISTINCT thread_id FROM checkpoints ORDER BY thread_id").fetchall()
    except sqlite3.Error:
        return []
    finally:
        conn.close()
    return [r[0] for r in rows]
