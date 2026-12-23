"""Upload changed items."""

from __future__ import annotations

from pantry.settings import RETRIES


def upload(send, items: list[dict]) -> list[str]:
    """Send each item; return the names that failed every try."""
    failed = []
    for item in items:
        for _ in range(RETRIES):
            if send(item):
                break
        else:
            failed.append(item["name"])
    return failed
