"""A gate's readers: one read-only session for each item of a list, run after the gate's check and before its judge
(RDR-B3 to RDR-B9, RDR-B12). A reader gives no verdict: it returns the standing of its item and the text it reported."""

from __future__ import annotations

import contextlib
import json
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from tempergraph import git as gitmod
from tempergraph.contracts import MapItem, SessionOptions, SessionRequest, SessionResult
from tempergraph.docs import write_json
from tempergraph.run import mapping
from tempergraph.run.council_run import _digest, dump_result, load_result
from tempergraph.run.guard import guard
from tempergraph.run.judging import ReaderOutcome
from tempergraph.security.scrub import scrub
from tempergraph.store.layout import session_dir

KIND: Any = "reader"
READER_FILE = "reader_result.json"
LIST_FILE = "reader_list.json"

BRIEF = ("You are a reader session of a gate. You read and change nothing: open what the item below names and "
         "report what you saw, plainly and briefly. Your report goes to a judge as evidence.")


class ReadersFault(Exception):
    """The list cannot be used: the run stops before any reader (RDR-B4). `detail` names the unit, the list, the
    value and the problem."""

    def __init__(self, detail: str) -> None:
        super().__init__(detail)
        self.detail = detail


@dataclass(kw_only=True)
class ReaderContext:
    """What a reader shares with its gate's judge: its executor's capabilities, views, alias and folders."""

    caps: Any
    views: Any
    alias: str
    plugin_dir: Path | None
    idle_s: Any
    session: Callable[[SessionRequest], SessionResult]
    workspace_mode: str
    step_session_id: str | None


@dataclass(kw_only=True)
class ReaderRun:
    outcomes: list[ReaderOutcome] = field(default_factory=list)
    limited: SessionResult | None = None  # a reader that ended on a usage limit (RDR-B15): no further reader starts


def prompt_of(instruction: str, item: Any) -> str:
    return f"{BRIEF}\n\n## Instruction\n{instruction.strip()}\n\n## Item {item.id}\n{item.text}\n"


def standing(res: SessionResult, discarded: bool) -> str:
    """RDR-B12: `read`, or the reason the item was not read."""
    if not res.ok:
        return "timed_out" if res.timed_out else "failed"
    if discarded:
        return "outside_call"
    if not (res.text or "").strip():
        return "empty"
    return "read"


def run_readers(engine: Any, unit: str, state: Mapping[str, Any], att: Mapping[str, Any], workdir: Path,
                ctx: ReaderContext) -> ReaderRun:
    """The readers of `unit`'s gate, one after another in the order of the list. Raises `ReadersFault`."""
    spec = engine.ctx.spec
    r = spec.units[unit].gate.readers
    assert r is not None
    out = ReaderRun()
    attempt = int(att.get("attempt", 1))
    held = att.get("item")
    list_dir = session_dir(engine.ctx.state_root, spec.name, engine.ctx.task_id,
                           engine._skey(unit, attempt, "reader_list", item=str(held) if held else None))
    items = _kept_list(list_dir)  # RDR-B3, RDR-B16: the attempt reads its list once; a resume takes it from here
    if items is None:
        try:
            items = mapping.read_list(r.items_from, r.extract, r.max_items, state, workdir)
        except mapping.MapFault as exc:
            problem = "missing" if exc.code == "map_list_missing" else "unusable"
            raise ReadersFault(f"{unit}: {r.items_from[0]} {r.items_from[1]} {problem}: {exc}") from None
        if items:
            with contextlib.suppress(OSError):
                list_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
                write_json(list_dir / LIST_FILE, [{"id": i.id, "text": i.text} for i in items], mode=0o600)
    for item in items:
        key = engine._skey(unit, attempt, "reader", item=f"{held}-{item.id}" if held else item.id)
        req = SessionRequest(
            kind=KIND, prompt=prompt_of(r.instruction, item), workdir=workdir, alias=ctx.alias, session_key=key,
            timeout_s=r.timeout_s, idle_s=ctx.idle_s, options=r.session_options or SessionOptions(),
            plugin_dir=ctx.plugin_dir, session_dir=session_dir(engine.ctx.state_root, spec.name, engine.ctx.task_id, key))
        before = gitmod.fingerprint(workdir)
        kept = _kept(req)  # RDR-B16: a reader that ended under this key and prompt is taken, not started again
        if kept is None:
            res = ctx.session(req)
            if not res.ok and res.usage_limit:
                out.limited = res
                return out
            discarded = guard(ctx.views, res.tool_calls, before, gitmod.fingerprint(workdir),
                              workspace_mode=ctx.workspace_mode, step_session_id=ctx.step_session_id,
                              judge_session_id=res.session_id, reports_actions=ctx.caps.reports_actions,
                              launcher_owned_paths=ctx.caps.launcher_owned_paths).status == "discarded"
            _keep(req, res, discarded)
        else:  # the guard's window was the session's own: the discard it gave then stands now
            res, discarded = kept
        how = standing(res, discarded)
        out.outcomes.append(ReaderOutcome(item=item.id, standing=how, text=scrub(res.text) if how == "read" else ""))
        engine.ctx.log.write("reader", unit=unit, attempt=attempt, reader=item.id, standing=how, session_key=key)
    return out


def _kept_list(folder: Path) -> list[MapItem] | None:
    try:
        rows = json.loads((folder / LIST_FILE).read_text(encoding="utf-8"))
        return [MapItem(id=str(d["id"]), text=str(d.get("text") or "")) for d in rows]
    except (OSError, ValueError, KeyError, TypeError):
        return None


def _kept(req: SessionRequest) -> tuple[SessionResult, bool] | None:
    try:
        doc = json.loads(((req.session_dir or Path()) / READER_FILE).read_text(encoding="utf-8"))
        if doc.get("key") == req.session_key and doc.get("digest") == _digest(req.prompt):
            return load_result(doc["result"]), bool(doc.get("discarded"))
    except (OSError, ValueError, KeyError, TypeError):
        return None
    return None


def _keep(req: SessionRequest, res: SessionResult, discarded: bool) -> None:
    """A result that ended with no infrastructure cause is kept, a timed-out or failed one too, with the guard's
    discard: a resume starts only the readers that have not ended (RDR-B16). Any other reader starts again."""
    if req.session_dir is None or res.infra_cause is not None:
        return
    with contextlib.suppress(OSError):
        req.session_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
        write_json(req.session_dir / READER_FILE, {"key": req.session_key, "digest": _digest(req.prompt),
                                                   "discarded": discarded, "result": dump_result(res)}, mode=0o600)
