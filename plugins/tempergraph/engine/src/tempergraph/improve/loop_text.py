"""The fixed first line of what the loop writes on a code host (LIT-B1). It holds no writer and imports nothing."""

from __future__ import annotations


def first_line(confirmation: str | None = None) -> str:
    """LIT-B1: the visible first line of an issue body and of a comment. Two fixed sentences; no value of the run is in
    it. `confirmation` is none for a run's own filing and set for a write a person or an agent sends by hand."""
    return ("Filed by tempergraph's improvement loop, sent after a confirmation." if confirmation
            else "Filed by tempergraph's improvement loop, sent with no confirmation.")
