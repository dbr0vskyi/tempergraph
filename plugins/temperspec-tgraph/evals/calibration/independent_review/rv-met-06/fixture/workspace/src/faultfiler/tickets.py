"""Tickets of the faultfiler sample project."""

from __future__ import annotations


def _load_rows(value, limit=None):
    """Load rows."""
    raise NotImplementedError("stub of the sample project")

COUNTED_KINDS = ("stalled_job", "same_error", "passed_unchanged")

NAMING_KINDS = ("reading_failed", "tool_refused", "tool_unknown", "grant_missing")


def names_something(rows, now):
    """Names something."""
    raise NotImplementedError("stub of the sample project")
