"""`status --turn`: who holds the machine's turn and which runs wait for it (TRR-B1 to TRR-B4). Read-only; the
document holds no command's arguments."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from tempergraph.run import command_turn

SCHEMA_VERSION = 1


def document(home: Path) -> dict[str, Any]:
    read = command_turn.read_turn(home)
    return {"schema_version": SCHEMA_VERSION, "holder": read["holder"], "waiting": read["waiting"]}


def _shown(value: object) -> str:
    return "-" if value is None else str(value)


def text(doc: dict[str, Any]) -> list[str]:
    holder = doc["holder"]
    if holder is None:
        out = ["no run holds the turn"]
    else:
        out = [f"holder: {holder['thread_id']} root={holder['state_root']} prefix={_shown(holder['prefix'])} "
               f"since={_shown(holder['since'])}"]
    for w in doc["waiting"]:
        out.append(f"waiting {w['place']}: {w['thread_id']} root={w['state_root']} prefix={_shown(w['prefix'])} "
                   f"since={_shown(w['since'])}")
    return out
