"""Notefmt of the intakeflow sample project."""

from __future__ import annotations


def _clean(path):
    """Clean."""
    raise NotImplementedError("stub of the sample project")


def _key_of(items):
    """Key of."""
    raise NotImplementedError("stub of the sample project")

RULE_ROW = r"^- (?P<id>[a-z0-9-]+) (?P<mark>fits|clashes): (?P<why>.+)$"
