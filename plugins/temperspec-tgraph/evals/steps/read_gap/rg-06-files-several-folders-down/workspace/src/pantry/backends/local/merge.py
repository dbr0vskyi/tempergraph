"""The local side of a sync."""

from __future__ import annotations


def pending(items: list[dict], last_sync: str) -> list[dict]:
    """The items changed since the last sync."""
    return [i for i in items if i["changed"] > last_sync]
