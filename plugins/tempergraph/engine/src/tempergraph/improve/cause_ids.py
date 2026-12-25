"""The key ids of a finding: what failed joins its cause (CID-B1 to CID-B4).

Key ids are the ids of criteria, checks and standards a finding holds as failed by a check, named by a decision or a
pause or cited by an artifact observation. A finding with none has the cause of its side, workflow and code alone, so
everything made before key ids keeps its meaning. Publishing code: ids and digests only.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Collection, Iterable, Mapping, Sequence
from typing import Any

from tempergraph.improve import causes

LINE = "<!-- tempergraph:cause="
_UNIT_DETAILS = frozenset({"check_fail", "trip_back"})  # the detail of these codes is a unit, never a failing thing
_CATCH_ALL_CAUSES = frozenset(causes.CATCH_ALL.values())  # JFF-B13: a catch-all's key ids are its `named` criteria


def key_ids(f: Mapping[str, Any]) -> tuple[str, ...]:
    """CID-B1: the finding's key ids in text order; none when it holds none or its cause already names each."""
    cause = str(f.get("cause") or "")
    ids: set[str] = set()
    for name in ("named",) if cause in _CATCH_ALL_CAUSES else ("failed", "named"):
        got = f.get(name)
        if isinstance(got, list | tuple):
            ids.update(str(x) for x in got)
    criteria = f.get("criteria")
    if cause not in _CATCH_ALL_CAUSES:
        if isinstance(criteria, Mapping):
            ids.update(str(x) for x in criteria)
        ids.update(str(f[name]) for name in ("check_id", "criterion", "standard") if f.get(name))
    ids -= {"", "none"}
    base, _, detail = cause.partition(":")
    if base not in _UNIT_DETAILS and ids <= set(detail.split(":")):
        return ()
    return tuple(sorted(ids))


def _digest(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()[:16]


def plain_key(f: Mapping[str, Any]) -> str:
    """ISS-B7: the key of the cause without key ids: side, workflow and cause."""
    return _digest(f"{f.get('side')}|{f.get('workflow')}|{f.get('cause')}")


def cause_key(f: Mapping[str, Any]) -> str:
    """CID-B2: the cause key, with the key ids when the finding has any."""
    ids = key_ids(f)
    return _digest(f"{f.get('side')}|{f.get('workflow')}|{f.get('cause')}|{json.dumps(ids)}") if ids else plain_key(f)


def counts(record_ids: Collection[str], ids: Collection[str]) -> bool:
    """CID-B4: a record counts for a finding when it holds the same key ids or none."""
    return not record_ids or tuple(record_ids) == tuple(ids)


def counted(records: Iterable[Mapping[str, Any]], f: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    """CID-B4: the records that count for the finding."""
    ids = key_ids(f)
    return [r for r in records if counts(key_ids(r), ids)]


def cause_lines(issue: Mapping[str, Any]) -> set[str]:
    return {ln for ln in str(issue.get("body") or "").splitlines() if ln.startswith(LINE)}


def line(key: str) -> str:
    return f"{LINE}{key} -->"


def match(issues: Sequence[Mapping[str, Any]], marks: Sequence[str], key: str, plain: str,
          companions: Sequence[tuple[str, str, str]] = (), *, pooled: bool = False) -> list[Mapping[str, Any]]:
    """CID-B3, ISS-B7, JFF-B13: the issues of the first tier that holds any, in the order given; with `pooled` a
    finding with no key ids takes every match of all tiers, so that the latest close of them decides. `marks` are the
    finding's fingerprint lines; `companions` are `(fingerprint line, cause key, key without ids)` of the causes that
    share its issue. A finding with no key ids takes its fingerprint line whatever cause line the issue holds; one with
    key ids takes it only beside no cause line but its own. A companion's fingerprint line always needs that."""
    keyed = key != plain
    own = {line(key), line(plain)}
    allowed = own | {line(k) for c in companions for k in c[1:]}

    def first(issue: Mapping[str, Any]) -> bool:
        body = set(str(issue.get("body") or "").splitlines())
        lines = cause_lines(issue)
        if any(m in body for m in marks) and (not keyed or lines <= own):
            return True
        return any(c[0] in body for c in companions) and lines <= allowed

    def holds(wanted: set[str]) -> list[Mapping[str, Any]]:
        return [i for i in issues if cause_lines(i) & wanted]

    tiers = ([i for i in issues if first(i)], holds({line(key)} | {line(c[1]) for c in companions}),
             holds({line(plain)} | {line(c[2]) for c in companions}))
    if pooled and not keyed:
        return [i for i in issues if any(i in tier for tier in tiers)]
    return next((tier for tier in tiers if tier), [])
