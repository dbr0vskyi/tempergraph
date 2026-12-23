"""The remote side of a sync."""

from __future__ import annotations

from datetime import datetime


def newer(local: dict, remote: dict) -> dict:
    """The record that wins when both sides changed the same item."""
    mine = datetime.fromisoformat(local["changed"])
    theirs = datetime.fromisoformat(remote["changed"])
    return local if mine > theirs else remote


def merge(local: list[dict], remote: list[dict]) -> list[dict]:
    by_name = {r["name"]: r for r in remote}
    out = []
    for item in local:
        other = by_name.pop(item["name"], None)
        out.append(item if other is None else newer(item, other))
    return out + list(by_name.values())
