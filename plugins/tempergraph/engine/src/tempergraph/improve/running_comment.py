"""The loop's one running comment on an open issue (SAC-B1 to SAC-B11): its record, its figures and its body.

The record is kept in the state root by repository and issue number (`improve/seen-again-comments.json`); the figures
of a comment come from that record, the writes that wait in the outbox and the sighting at hand, never from the text of
a comment on the code host. A comment is `head` (the cause, the count and what was seen) and the context of the latest
sighting, the text `filing` built for it.
"""

from __future__ import annotations

import contextlib
import hashlib
import json
from collections.abc import Iterable, Mapping, Sequence
from pathlib import Path
from typing import Any

from tempergraph.docs import write_json
from tempergraph.improve import bindings, prebinding
from tempergraph.improve.loop_text import first_line

FILE = "improve/seen-again-comments.json"  # LOS-B19: a file in the state root's `improve/` folder
_LISTS = ("units", "engine_versions", "workflow_versions", "causes", "followed", "failed_with")  # `followed`: OEV-B8, causes that followed


def seen_again_line(key: str) -> str:
    """SAC-B1: the hidden line that marks the running comment, holding the cause key of the report that wrote it."""
    return f"<!-- tempergraph:seen_again={key} -->"


def _records(root: Path) -> dict[str, Any]:
    try:
        data = json.loads((root / FILE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _usable(rec: Any) -> bool:
    return isinstance(rec, dict) and isinstance(rec.get("comment_id"), int) and isinstance(rec.get("count"), int)


def state_of(raw: Mapping[str, Any]) -> dict[str, Any]:
    """The figures of a record or of a waiting write, whatever it holds of them (an entry of the old shape holds the
    count and the units alone, and takes since when from the next sighting)."""
    out: dict[str, Any] = {"count": int(raw.get("count") or 0), "since": str(raw.get("since") or ""),
                           "sent": [dict(s) for s in raw.get("sent") or [] if isinstance(s, Mapping)]}
    for key in _LISTS:
        out[key] = [str(v) for v in raw.get(key) or [] if isinstance(v, str)]
    for key in ("followed", "failed_with"):
        if not out[key]:
            del out[key]  # a record or write of a report that held no such finding has none
    counts = raw.get("failed_counts")
    if isinstance(counts, Mapping):
        out["failed_counts"] = {str(k): int(v) for k, v in counts.items() if isinstance(v, int)}
    return out


def record(root: Path, repo: str, number: int) -> dict[str, Any] | None:
    """SAC-B7, SAC-B8: the loop's record of its comment on this issue, with `comment_id`; None when it has none. A
    record of the old shape is keyed by a cause key and holds the issue's `number`."""
    by_repo = _records(root).get(repo)
    if not isinstance(by_repo, dict):
        return None
    got = by_repo.get(str(number))
    if not _usable(got):
        old = [r for r in by_repo.values() if _usable(r) and r.get("number") == number]
        got = max(old, key=lambda r: int(r["count"])) if old else None
    if got is None:
        return None
    return {**state_of(got), "comment_id": int(got["comment_id"]),
            **({"digest": got["digest"]} if isinstance(got.get("digest"), str) else {})}


def digest_of(text: str) -> str:
    """SAC-B12: a digest of the text of a comment, line ends and trailing blanks aside."""
    return hashlib.sha256(text.replace("\r\n", "\n").rstrip().encode("utf-8")).hexdigest()


def is_own(rec: Mapping[str, Any] | None, comment: Mapping[str, Any] | None) -> bool:
    """SAC-B12: the comment on the host is still what the loop last wrote: its text has the recorded digest. A record
    with no digest cannot tell, and the comment is taken as a person's."""
    return bool(rec and comment and rec.get("digest") and digest_of(str(comment.get("text") or "")) == rec["digest"])


def write(root: Path, repo: str, number: int, comment_id: int, state: Mapping[str, Any], body: str | None = None) -> None:
    """SAC-B7: ids, numbers, times and names only; a failed write never stops a filing (the comment is then foreign)."""
    from tempergraph.durability import lock

    try:  # OVL-B3: a second writer of the record waits, so neither update is lost
        with lock.exclusive(root / "improve" / "seen-again-comments.lock", timeout_s=10):
            _update(root, repo, number, comment_id, state, body)
    except (lock.LockHeld, OSError):
        _update(root, repo, number, comment_id, state, body)


def _update(root: Path, repo: str, number: int, comment_id: int, state: Mapping[str, Any], body: str | None) -> None:
    data = _records(root)
    by_repo = data.get(repo)
    kept = {k: v for k, v in (by_repo if isinstance(by_repo, dict) else {}).items()
            if not (isinstance(v, dict) and v.get("number") == number)}
    kept[str(number)] = {**state_of(state), "number": int(number), "comment_id": int(comment_id),
                         **({"digest": digest_of(body)} if body is not None else {})}
    data[repo] = kept
    with contextlib.suppress(Exception):
        write_json(root / FILE, data)


def waiting(entries: Iterable[Mapping[str, Any]], repo: str, number: int) -> list[dict[str, Any]]:
    """SAC-B11: the figures of each write of the issue's running comment that waits."""
    return [state_of(e["seen_again"]) for e in entries
            if e.get("op") in ("comment", "edit_comment") and isinstance(e.get("seen_again"), Mapping)
            and str(e.get("repo")) == repo and int(e.get("number") or 0) == number]


def _union(*lists: Iterable[str]) -> list[str]:
    return list(dict.fromkeys(v for got in lists for v in got))


def merge(states: Sequence[Mapping[str, Any]], sighting: Mapping[str, Any]) -> dict[str, Any]:
    """SAC-B2, SAC-B9: the highest count among the record and the waiting writes, plus one for this sighting; each
    unit, version and cause once; the first since when."""
    seen = sorted(states, key=lambda s: int(s.get("count") or 0))
    since = sorted(str(s["since"]) for s in seen if s.get("since"))
    state: dict[str, Any] = {"count": (int(seen[-1]["count"]) if seen else 0) + 1,
                             "since": since[0] if since else str(sighting.get("at") or "")}
    for key in _LISTS:
        mine = [sighting["cause"]] if key == "causes" else sighting.get(key) or []
        state[key] = _union(*(s.get(key) or [] for s in seen), [str(v) for v in mine if v])
        if key in ("followed", "failed_with") and not state[key]:
            del state[key]
    if state.get("failed_with"):  # OEV-B18: the sightings each failure at the same time was seen in
        counts: dict[str, int] = {}
        for label in state["failed_with"]:
            counts[label] = max((int((s.get("failed_counts") or {}).get(label, 0)) for s in seen), default=0)
        for label in dict.fromkeys(sighting.get("failed_with") or []):
            counts[label] = counts.get(label, 0) + 1
        state["failed_counts"] = counts
    sent: dict[str, dict[str, Any]] = {}
    via = sighting.get("via")
    mine_sent = [{k: sighting.get(k) for k in ("cause_key", "cause", "workflow", "units", "via", "source")}] \
        if via else []
    for entry in [*(e for s in seen for e in s.get("sent") or []), *mine_sent]:
        key = str(entry.get("cause_key"))
        old = sent.get(key)
        sent[key] = {**entry, "units": _union((old or {}).get("units") or [], entry.get("units") or [])}
    state["sent"] = list(sent.values())
    return state


def _clean(value: Any) -> str:
    """LIT-B2: a value of the record as text, "" (left out) when it holds `@`."""
    text = "" if value is None else str(value)
    return "" if "@" in text else text


def _quoted(values: Iterable[str]) -> str:
    return ", ".join(f"`{v}`" for v in (_clean(x) for x in values) if v)


def _sentences(sent: Sequence[Mapping[str, Any]]) -> list[str]:
    """BND-B4: one sentence for each cause a named duplicate sent here; PBD-B17: one for all a bind line sent."""
    out = [bindings.opening_sentence(_clean(s.get("workflow")), _clean(s.get("cause")),
                                     [u for u in map(_clean, s.get("units") or []) if u], int(s.get("source") or 0))
           for s in sent if s.get("via") == "duplicate"]
    bound = [s for s in sent if s.get("via") == "bind"]
    if len(bound) == 1:
        (s,) = bound
        out.append(prebinding.opening_sentence(_clean(s.get("workflow")), _clean(s.get("cause")),
                                               [u for u in map(_clean, s.get("units") or []) if u]))
    elif bound:
        named = "; ".join(f"`{_clean(s.get('cause'))}` of workflow `{_clean(s.get('workflow'))}` at "
                          f"{_quoted(s.get('units') or []) or 'no recorded unit'}" for s in bound)
        out.append("This comment comes from tempergraph's improvement loop: it sends here, because this open issue "
                   f"names them, the causes {named}.")
    return out


def render(state: Mapping[str, Any], sighting: Mapping[str, Any]) -> str:
    """SAC-B1 to SAC-B3: the comment of `state` with the context of `sighting` once."""
    units = _quoted(state.get("units") or [])
    figures = [f"{label}: {text}" for label, text in (
        ("Since", _quoted([state["since"]] if state.get("since") else [])),
        ("Causes", _quoted(state.get("causes") or [])),
        ("Followed from the leading cause", _quoted(state.get("followed") or [])),
        ("Failed at the same time", ", ".join(
            f"`{label}` (sightings: {int((state.get('failed_counts') or {}).get(label, 1))})"
            for label in state.get("failed_with") or [] if "@" not in label)),
        ("Engine versions", _quoted(state.get("engine_versions") or [])),
        ("Workflow versions", _quoted(state.get("workflow_versions") or []))) if text]
    rows = [first_line(), *_sentences(state.get("sent") or []),
            *(f"<!-- tempergraph:fp={fp} -->" for fp in sighting.get("markers") or []),
            seen_again_line(str(sighting.get("cause_key"))), "", *figures, "",
            f"**Seen again**: `{sighting.get('cause')}`" + (f" at {units}" if units else "") + ".",
            f"Sightings: {int(state['count'])}"]
    context = str(sighting.get("context") or "")
    return "\n".join([*rows, context] if context else rows)


def context_of(comment: str) -> str:
    """The context part of a comment's text: what follows its `Sightings:` line, else its `**Seen again**` line."""
    lines = comment.split("\n")
    for start in ("Sightings: ", "**Seen again**"):
        at = next((i for i, ln in enumerate(lines) if ln.startswith(start)), None)
        if at is not None:
            return "\n".join(lines[at + 1:])
    return ""
