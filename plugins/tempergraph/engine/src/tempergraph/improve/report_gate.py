"""The gate over the built report (spec loop-report-gate LRG-B2, loop-report-fields LRF-B8).

The writers of a report call `Collector.emit` for each field they write, with the section, the field and the value as
they render it. `check` reads those emissions in report order and names the first problem: a field the table does not
declare in its section, or a value its type does not admit or that is shaped like a credential. The result holds the
field and the section, never a part of the value. This module imports `report_fields`, not `filing`.
"""

from __future__ import annotations

from collections.abc import Collection, Mapping
from dataclasses import dataclass
from typing import Any

from tempergraph.improve import report_fields


@dataclass(frozen=True)
class _Emission:
    section: str
    field: str
    value: Any
    allowed: Collection[str] | None
    scan: bool = False
    kind: str | None = None  # the type a cause's code declares for its detail, where it is not the table's (LRF-B9)


class Collector:
    """The fields and values the writers of one report emitted, in report order, and the one set of names an `id` of
    the report may hold: what the workflow declares plus what the engine assigns (LRF-B3). `other_repository` says the
    report goes to a repository other than the one the run worked in: no `path` field may be written there (LRRP-B2)."""

    def __init__(self, names: frozenset[str], other_repository: bool = False) -> None:
        self.names = names
        self.other_repository = other_repository
        self.emissions: list[_Emission] = []

    def emit(self, section: str, field: str, value: Any = None, allowed: Collection[str] | None = None,
             kind: str | None = None) -> None:
        """One field of the report. A `value` of None says the field is written and holds no single value to read (the
        parts of a line are scanned with `scan`). A `kind` reads the value as that type in place of the table's: the
        detail of a cause has the type its code declares (LRF-B9)."""
        self.emissions.append(_Emission(section, field, value, allowed, kind=kind))

    def scan(self, section: str, field: str, text: str) -> None:
        """A line of fixed words that holds typed parts: the line is read for a credential shape."""
        self.emissions.append(_Emission(section, field, text, None, scan=True))


def _problem(e: _Emission, names: frozenset[str], other_repository: bool = False) -> str | None:
    kind = report_fields.FIELDS.get((e.section, e.field))
    if kind is None:
        return "undeclared_field"
    kind = e.kind or kind
    if kind == "path" and other_repository:
        return "refused_value"  # LRRP-B2: a path is in no report to another repository, whatever its value
    if e.value is None:
        return None
    if e.scan:
        # a word of the line that has the form of a digest is read as one (LRG-B3): a hash is no credential
        words = [w.strip("`,;.()") for w in str(e.value).split()]
        bad = any(report_fields.credential_shaped(w) and report_fields.admit("digest", w) is None for w in words)
        return "refused_value" if bad else None
    if kind in ("engine text", "package text") and isinstance(e.value, str) and not (
            kind == "package text" and e.allowed is not None):  # a declared text is read by `admit` (LRF-B17)
        # fixed words with no value of the run inside; a sentence of the engine's own is read for a credential shape
        return "refused_value" if report_fields.credential_shaped(e.value) or "@" in e.value else None
    return None if report_fields.admit(kind, e.value, names, e.allowed) is not None else "refused_value"


def _text_shaped(text: str) -> bool:
    """A word of the built text shaped like a credential; a word of the digest form is no credential (LRG-B3)."""
    words = [w.strip("`,;.()[]<>\"'*|") for w in text.split()]
    return any(report_fields.credential_shaped(w) and report_fields.admit("digest", w) is None for w in words)


def check(collector: Collector, text: Mapping[str, str] | None = None) -> tuple[str, str, str] | None:
    """The first problem in report order as `(op, field, section)`, or None when every emission passes. `text` is the
    built title, labels, body and comment as strings, keyed by the part; a credential shape in one is refused with
    the field `text` and the part as the section, and no part of the value (LRG-B2)."""
    for e in collector.emissions:
        op = _problem(e, collector.names, collector.other_repository)
        if op is not None:
            return op, e.field, e.section
    for part, value in (text or {}).items():
        if _text_shaped(value):
            return "refused_value", "text", part
    return None
