"""The read of an open call to an outside source (ORD-B3). Read-only."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

TAIL_BYTES = 262_144


def open_asked(run_log: Path) -> dict[str, Any] | None:
    """`{source, prefix, since}` of the oldest `outside_wait` `asked` record that no `ended` record names by
    `waiting_seq` and that no `run_started` record follows, from the tail of the run log; None when none is open or
    the file cannot be read."""
    try:
        with run_log.open("rb") as f:
            size = f.seek(0, os.SEEK_END)
            f.seek(max(0, size - TAIL_BYTES))
            raw = f.read()
    except OSError:
        return None
    asked: dict[int, dict[str, Any]] = {}
    ended: set[int] = set()
    for line in raw.splitlines():
        try:
            rec = json.loads(line)
        except ValueError:
            continue
        if not isinstance(rec, dict):
            continue
        if rec.get("kind") == "run_started":  # the runner that asked was lost and the thread resumed
            asked.clear()
            ended.clear()
        elif rec.get("kind") == "outside_wait":
            if rec.get("state") == "asked" and isinstance(rec.get("seq"), int):
                asked[rec["seq"]] = rec
            elif rec.get("state") == "ended" and isinstance(rec.get("waiting_seq"), int):
                ended.add(rec["waiting_seq"])
    for seq in sorted(asked):
        if seq not in ended:
            w = asked[seq]
            return {"source": w.get("source"), "prefix": w.get("prefix"), "since": w.get("ts")}
    return None
