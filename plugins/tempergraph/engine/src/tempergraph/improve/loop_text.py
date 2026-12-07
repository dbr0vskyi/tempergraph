"""The fixed first line of what the loop writes on a code host (LIT-B1) and the one place that decides where it goes.
It holds no writer and imports nothing."""

from __future__ import annotations

AGENT_MARKER = "<!-- tg-agent:"  # CONTRIBUTING.md 5.1: the hidden first line of an agent comment


EARLIER_LINES = ("Filed by tempergraph's improvement loop, sent with no confirmation.",
                 "Filed by tempergraph's improvement loop, sent after a confirmation.")  # LIT-B1: still read, never written


def first_line(confirmation: str | None = None) -> str:
    """LIT-B1: the visible first line of an issue body and of a comment. Two fixed sentences; no value of the run is in
    it. `confirmation` is none for a run's own filing and set for a write a person or an agent sends by hand."""
    return ("Written by tempergraph's improvement loop (confirmed)." if confirmation
            else "Written by tempergraph's improvement loop (unconfirmed).")


def noat(value: object) -> str:
    """LIT-B2: the value as text, or "" (left out) when it holds `@`."""
    text = "" if value is None else str(value)
    return "" if "@" in text else text


def place_line(text: str, confirmation: str | None = None) -> str:
    """LIT-B1: the text with the visible line in its place, for every text the loop writes. The line is the first
    line; a text that starts with the hidden agent marker (CONTRIBUTING.md 5.1) keeps the marker first and takes the
    line second, so the marker still starts the comment and the loop still reads it as its own. A line already in
    place, the earlier pair included, is kept as it is; with a confirmation it is replaced by the confirmed one."""
    line = first_line(confirmation)
    head, rest = "", text
    if text.lstrip().startswith(AGENT_MARKER):
        marker, _, rest = text.partition("\n")
        head = marker + "\n"
    for held in (first_line(), first_line("confirmed"), *EARLIER_LINES):
        if rest == held or rest.startswith(held + "\n"):
            return head + (line + rest[len(held):] if confirmation else rest)
    return head + line + ("\n" + rest if rest else "")
