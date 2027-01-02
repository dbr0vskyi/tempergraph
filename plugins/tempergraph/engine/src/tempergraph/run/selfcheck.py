"""The check preview a step may run from inside its attempt (CHK-B17).

A step that declares `self_check` gets a random ticket for one attempt. The ticket file holds the check
worker's input document, so the `self-check` verb needs no checkpoint and no catalog: it refreshes the git
facts, runs the unit's check in the check worker with `preview = true`, prints what the gate's check would
find and notes the call on the ticket. It writes no verdict, fact, artifact or state and spends no budget;
the engine writes one `self_check` record a call when the attempt ends, and removes the ticket.
"""

from __future__ import annotations

import contextlib
import dataclasses
import json
import re
import secrets
import time
from pathlib import Path
from typing import IO, Any

from tempergraph.contracts import GateSpec
from tempergraph.docs import write_json
from tempergraph.run import checks as checkmod
from tempergraph.run.check_worker import context_doc, run_doc

TICKET_RE = re.compile(r"^[0-9a-f]{32}$")
DEFAULT_LIMIT = 3
EVIDENCE_CHARS = 2_000
COMMAND = "tempergraph self-check"


def ticket_path(state_root: Path, ticket: str) -> Path:
    return state_root / "tickets" / f"{ticket}.json"


def command(ticket: str) -> str:
    return f"{COMMAND} {ticket}"


def issue(state_root: Path, gate: GateSpec, ctx: checkmod.CheckContext, *, thread: str, limit: int,
          base_branch: str = "") -> str:
    """A ticket for one attempt of one unit; `close` ends it. It holds the run's base branch so that a preview reads
    that branch's head again when it runs (CHK-B22)."""
    ticket = secrets.token_hex(16)
    path = ticket_path(state_root, ticket)
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    write_json(path, {"schema_version": 1, "thread": thread, "unit": ctx.unit, "item": ctx.item,
                      "attempt": ctx.attempt, "limit": int(limit), "calls": [], "base_branch": base_branch,
                      "normalise": [{"name": k.name, "artifact": k.artifact,
                                     "repair": {"module": k.repair.module, "qualname": k.repair.qualname},
                                     "extract": {"module": k.extract.module, "qualname": k.extract.qualname}}
                                    for k in gate.normalise if k.repair is not None and k.extract is not None],
                      "doc": context_doc(gate, dataclasses.replace(ctx, preview=True))})
    return ticket


def _repair_lines(t: dict[str, Any], c: dict[str, Any], workdir: Path, timeout_s: int) -> list[str]:
    """NRM-B11, NRM-B12: one line for each repair or refusal the gate's normalising step would make on the files the
    unit's artifacts named when the attempt began; nothing is applied, written or counted."""
    from tempergraph.contracts import CallableRef, NormaliseKind
    from tempergraph.run import repairs

    kinds = [NormaliseKind(name=str(k["name"]), artifact=str(k["artifact"]),
                           repair=CallableRef(module=k["repair"]["module"], qualname=k["repair"]["qualname"]),
                           extract=CallableRef(module=k["extract"]["module"], qualname=k["extract"]["qualname"]))
             for k in t.get("normalise") or []]
    held = (c.get("artifacts") or {}).get(c.get("unit")) or {}
    named = {k.artifact for k in kinds}
    paths = {k: v for k, v in held.items() if k in named and isinstance(v, str)} if isinstance(held, dict) else {}
    if not kinds or not paths:
        return []
    res = repairs.preview(kinds, paths, workdir, timeout_s=timeout_s)
    lines: list[str] = []
    for key in paths:
        one = res.artifacts.get(key)
        for o in one.outcomes if one is not None else ():
            tail = f"{o.kind} | {key} | place {o.place if o.place is not None else '-'} | count {o.count}"
            lines.append(f"repair: {tail}" if o.outcome == "repaired" else f"repair refused ({o.reason}): {tail}")
    return lines


def close(state_root: Path, ticket: str) -> list[dict[str, Any]]:
    """End the ticket and return its calls, for the engine's `self_check` records."""
    path = ticket_path(state_root, ticket)
    try:
        calls = list(json.loads(path.read_text(encoding="utf-8")).get("calls") or [])
    except (OSError, ValueError, AttributeError):
        calls = []
    with contextlib.suppress(OSError):
        path.unlink()
    return calls


def _secs(x: Any) -> str:
    return f"{round(float(x), 1):g} s"


def _unfinished_line(e: dict[str, Any]) -> str:
    """LTG-B5: one command a preview killed or left, with its facts and no argument text. The line holds the words
    the prompt section uses for such a command, "left to the gate" (PRM-B15), for a kill and for a command not started."""
    last = _secs(e["last_finished_s"]) if e.get("last_finished_s") is not None else "none recorded"
    how = "left to the gate" if e.get("left") else "killed at its limit and left to the gate"
    text = (f"not finished, {how}: `{e['prefix']}` in `{e.get('cwd') or '.'}`: {_secs(e.get('limit_s') or 0)} given, "
            f"{_secs(e.get('elapsed_s') or 0)} ran, last finished {last}")
    if e.get("left") and e.get("recorded_s") is not None:
        text += f", recorded run {_secs(e['recorded_s'])}"
    return text + "; the gate runs it after you end, do not wait for it"


def run(state_root: Path, ticket: str, out: IO[str]) -> int:
    """The `self-check <ticket>` verb. Exit 2 for an unknown or expired ticket and at the limit, else 0."""
    path = ticket_path(state_root, ticket) if TICKET_RE.match(ticket) else None
    try:
        t = json.loads(path.read_text(encoding="utf-8")) if path is not None else None
    except (OSError, ValueError):
        t = None
    if not isinstance(t, dict) or not isinstance(t.get("doc"), dict):
        out.write("self-check: unknown or expired ticket; nothing was run\n")
        return 2
    calls = list(t.get("calls") or [])
    if len(calls) >= int(t.get("limit") or DEFAULT_LIMIT):
        out.write(f"self-check: the limit of {t.get('limit')} previews for this attempt is reached; "
                  "the gate's own check runs when you end\n")
        return 2
    doc = t["doc"]
    c = doc["context"]
    workdir = Path(c["workdir"])
    g = checkmod.git_facts(workdir, str((c.get("git") or {}).get("base") or ""), str(t.get("base_branch") or ""))
    c["git"] = None if g is None else {
        "branch": g.branch, "base": g.base, "head": g.head, "base_head": g.base_head, "own_base": g.own_base,
        "clean": g.clean, "pushed": g.pushed, "changed_paths": list(g.changed_paths),
        "commits_since_base": list(g.commits_since_base)}
    if g is not None:
        c["changed_paths"] = list(g.changed_paths)
    c["preview"] = True
    t0 = time.monotonic()
    res, _ = run_doc(doc, workdir, int(doc.get("check_timeout_s") or 1800), f"preview-{c['unit']}-{c.get('attempt')}")
    counts = {s: sum(1 for f in res.findings if f.status == s) for s in ("pass", "fail", "maybe")}
    store = Path(c["reuse_store"]) if c.get("reuse_store") else None
    calls.append({"result": res.result, "findings": counts, "failed": checkmod.failed_ids(res),
                  "duration_s": round(time.monotonic() - t0, 3),
                  "environmental": bool(res.environmental), "commands": checkmod.command_counts(res.runs)})
    if path is not None and path.exists():  # an attempt that ended meanwhile keeps its ticket closed
        write_json(path, {**t, "calls": calls})
    out.write(f"self-check {len(calls)} of {t.get('limit')}: {res.result}\n")
    for f in res.findings:
        parts = [f.status, f.criterion or "-", f.place or "-", f.message or "-"]
        out.write("  " + " | ".join(parts) + (f" | fix: {f.fix}" if f.fix else "") + "\n")
    for line in _repair_lines(t, c, workdir, int(doc.get("check_timeout_s") or 1800)):
        out.write(line + "\n")
    for e in checkmod.unfinished_commands(res.runs, store):
        out.write(_unfinished_line(e) + "\n")
    no_room = {(str(r.get("source") or ""), str(r.get("prefix") or ""), str(r.get("cwd") or ".")): r["room_s"]
               for r in res.runs if r.get("outside_reason") == "no room" and r.get("room_s") is not None}
    for (name, prefix, cwd), seconds in no_room.items():  # OSS-B6, OSS-B7: once for each source, prefix and folder
        out.write(f"source `{name}` for `{prefix}` in `{cwd}`: not asked, no room: the limit would have to leave "
                  f"{_secs(seconds)} at the call for the source to be asked\n")
    before = dict.fromkeys((str(r.get("prefix") or ""), str(r.get("cwd") or ".")) for r in res.runs
                           if r.get("before_work"))
    for prefix, cwd in before:  # CRR-B19
        out.write(f"`{prefix}` in `{cwd}`: judged the commit before the work; the gate judges the work itself\n")
    if res.evidence:
        out.write(res.evidence[:EVIDENCE_CHARS].rstrip() + "\n")
    out.write("This is a preview. The gate's own check runs after you end.\n")
    return 0
