"""The last gate decisions of a thread, from its run log: `why <thread> --decisions [--last n]` (LGD-B1 to LGD-B6).

Read-only (OVR-B15): it reads the run log and the kept judgement files, loads no package and reads no checkpoint.
A gate decision is one `gate` record with the attempt it closed (RDD-B9) and where the thread went.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from tempergraph.observe.detail import _add_evidence, _Fold
from tempergraph.run.events import records
from tempergraph.run.gate import _finding_line
from tempergraph.security.scrub import clip, scrub
from tempergraph.store.layout import run_dir

DEFAULT_LAST = 5
LINE_CLIP = 200


def _failed(recs: list[dict[str, Any]], att: Mapping[str, Any], unit: str, child: str | None) -> list[str]:
    """LGD-B1: the ids of the criteria the attempt's check failed and its judge left unmet, once each, in that order."""
    ids: list[str] = []
    for r in recs:
        if r.get("kind") != "check" or r.get("unit") != unit or (r.get("child") or None) != child:
            continue
        if r.get("attempt") not in (att.get("attempt"), None) or r.get("item") != att.get("item"):
            continue
        ids = [str(i) for i in r.get("failed") or []]  # the newest check record of the attempt
    for c in (att.get("judge") or {}).get("criteria") or []:
        if c.get("status") not in ("MET", "N/A"):
            name = str(c.get("id") if c.get("id") else c.get("n"))
            if name not in ids:
                ids.append(name)
    return ids


def _blocker(b: Mapping[str, Any]) -> str:
    """LGD-B6: one line as STD-B10 shapes it, the criterion id alone when no text is recorded."""
    if not b.get("evidence") and not b.get("fix"):
        return str(b["id"])
    line = _finding_line({"criterion": b["id"], "problem": b.get("evidence"), "fix": b.get("fix")})
    return clip(scrub(" ".join(line.split())), LINE_CLIP)


def build(root: Path, tid: str, last: int = DEFAULT_LAST) -> dict[str, Any]:
    """The last `last` gate decisions of the thread, newest first, and the number left out."""
    workflow, _, task = tid.partition("/")
    folder = run_dir(root, workflow, task)
    log = folder / "run.jsonl"
    try:
        recs = records(log) if log.exists() else []
    except Exception:  # noqa: BLE001 - an unreadable run log holds no decision
        recs = []
    folds: dict[str | None, _Fold] = {}
    made: list[tuple[str | None, str, Mapping[str, Any]]] = []  # scope, unit, the attempt the gate closed
    for r in recs:
        child = r.get("child") if isinstance(r.get("child"), str) and r.get("child") else None
        fold = folds.setdefault(child, _Fold({}))
        fold.feed(r)
        unit = r.get("unit")
        if r.get("kind") == "gate" and isinstance(unit, str):
            att = fold._open(unit, r.get("item"))
            if att is not None and att.get("gate"):
                made.append((child, unit, att))
    for fold in folds.values():
        for name, held in fold.units.items():
            _add_evidence(held, {}, folder / "evidence" / "judgements", name)
    out = []
    for child, unit, att in reversed(made):
        gate = att["gate"]
        out.append({"unit": f"{child}/{unit}" if child else unit, "attempt": att.get("attempt"),
                    "verdict": gate.get("verdict"), "failed": _failed(recs, att, unit, child),
                    "blockers": [_blocker(b) for b in (att.get("judge") or {}).get("blockers") or []],
                    "went_to": gate.get("route_target")})
    shown = out[:last]
    return {"thread_id": tid, "decisions": shown, "left_out": len(out) - len(shown)}


def text(doc: Mapping[str, Any], tid: str) -> str:
    """LGD-B1, LGD-B3, LGD-B4: a block for each decision, the left-out line, and the command for the whole texts."""
    shown = doc["decisions"]
    if not shown:
        return f"no gate decision was made on {tid}"
    lines = []
    for n, d in enumerate(shown, 1):
        attempt = f"#{d['attempt']}" if d.get("attempt") is not None else ""
        lines.append(f"{n}. {d['unit']}{attempt}: {d['verdict']}" + (f" -> {d['went_to']}" if d.get("went_to") else ""))
        if d["failed"]:
            lines.append(f"   failed: {', '.join(d['failed'])}")
        lines += [f"   blocker: {b}" for b in d["blockers"]]
    if doc["left_out"]:
        lines.append(f"{doc['left_out']} older decisions left out; --last <n> prints more")
    lines.append(f"the whole texts of the blockers: tempergraph why {tid} --full")
    return "\n".join(lines)


def to_json(doc: Mapping[str, Any]) -> str:
    """LGD-B5: `schema_version` first."""
    return json.dumps({"schema_version": 1, "thread_id": doc["thread_id"], "decisions": doc["decisions"],
                       "left_out": doc["left_out"]}, ensure_ascii=False, indent=2)
