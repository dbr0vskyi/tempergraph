"""The `list` command of pantry."""

from __future__ import annotations

DEFAULT_LIMIT = 50


def select(items: list[dict], limit: int | None = None) -> list[dict]:
    """The items `pantry list` prints, newest first."""
    ordered = sorted(items, key=lambda i: i["added"], reverse=True)
    if limit is None:
        return ordered[:DEFAULT_LIMIT]
    if limit <= 0:
        return ordered
    return ordered[:limit]


def render(items: list[dict]) -> str:
    return "\n".join(f"{i['name']}\t{i['qty']}" for i in items)
