"""The spans of one thread, built from its records and nothing else (TTM-B1 to TTM-B11, TEL-B14 to TEL-B24).

The builder reads a run folder's `run.jsonl` and each session's `activity.jsonl`, never a checkpoint or a current
setting file, so a live export and a stored one give the same trace. A value a record lacks is named in the span's
missing list and never filled in. No record field that holds text is read into a span.
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, cast

from tempergraph.constants import ENGINE_VERSION
from tempergraph.identity import machine_id
from tempergraph.observe import sinks
from tempergraph.observe.rows import session_outcome
from tempergraph.observe.telemetry import names as n
from tempergraph.observe.telemetry.config import OtlpSink
from tempergraph.run.events import records, route_unit
from tempergraph.run.log import family, split_session_key
from tempergraph.run.outcome_record import PASSED
from tempergraph.security.scrub import scrub

MAX_VALUE = 256  # TEL-B40
CLOUDS = {"bedrock": "aws.bedrock", "vertex": "gcp.vertex_ai", "foundry": "azure.ai.inference"}  # TEL-B24
MET_STATUSES = frozenset({"MET", "N/A"})
# kinds whose key names a reader, a member or a group and not an item of a map
HELPERS = frozenset({"reader", "member", "member_reask", "chair", "grouping"})

WITHHELD = "withheld"  # the fixed word for a value that is no declared name and no closed word (TCL-B1)
_ENUM = re.compile(r"[A-Za-z][A-Za-z_/]{0,31}")  # an engine word: `PROCEED`, `met_with_open`, `N/A`
_NAME = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_.:/+-]{0,127}")  # a name the author, a server or a vendor declared
_HEX = re.compile(r"[0-9a-f]{8,64}")
_VERSION = re.compile(r"[0-9][0-9A-Za-z.+_-]{0,63}")
_FINAL = re.compile(r"[a-z][a-z_]{0,31}")
BARE_DECISIONS = frozenset({"proceed", "retry", "stop", "deadline"})
COMPOUND_DECISIONS = frozenset({"back", "rewind", "answer", "event"})  # `back:<unit>`; the others carry a person's text
_ENUMS = {n.OPERATION, n.ORIGIN, n.EXIT_REASON, n.PAUSE_KIND, n.CHECK_RESULT, n.VERDICT, n.OUTCOME_VERDICT,
          n.SCORE_LABEL, n.EFFORT_DECLARED, n.EFFORT_APPLIED, n.EXECUTOR, n.OUTCOME, n.CAPABILITY, n.OI_KIND,
          n.FINISH_REASONS}
_NAMES = {n.WORKFLOW_NAME, n.UNIT, n.ROUTE_TARGET, n.AGENT_NAME, n.TOOL_NAME, n.OI_TOOL_NAME, n.REQUEST_MODEL,
          n.RESPONSE_MODEL, n.OI_MODEL, n.ALIAS, n.EVALUATION_NAME, n.PROVIDER, n.OI_PROVIDER, n.MISSING}
_DIGESTS = {n.PROMPT_DIGEST, n.BRIEF_DIGEST, n.CRITERIA_DIGEST, n.THREAD_HASH}
_VERSIONS = {n.CLI_VERSION, n.WORKFLOW_VERSION}
_SETTLED = {n.DECISION, n.DECISIONS, n.ENTERED_FROM, n.CHECK_FAILED}  # made closed where the record is read


def _shaped(attribute: str, value: Any) -> Any:
    """A string attribute value as it may leave: of the shape of its kind, else the fixed word. An attribute no
    table lists is withheld, so a field added later cannot send text before it is named here."""
    if isinstance(value, list | tuple):
        return [_shaped(attribute, x) for x in value]
    if not isinstance(value, str) or attribute in _SETTLED:
        return value
    if attribute in _ENUMS:
        ok = _ENUM.fullmatch(value) is not None
    elif attribute in _NAMES:
        ok = _NAME.fullmatch(value) is not None
    elif attribute in _DIGESTS:
        ok = _HEX.fullmatch(value) is not None
    elif attribute in _VERSIONS:
        ok = _VERSION.fullmatch(value) is not None
    else:
        ok = False
    return value if ok else WITHHELD


def _word(value: Any) -> str:
    """An engine word of a record (a session kind, an entry word): of the shape of one, else the fixed word."""
    return value if isinstance(value, str) and _FINAL.fullmatch(value) else WITHHELD



@dataclass(kw_only=True)
class Event:
    name: str
    time: float
    attributes: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True, kw_only=True)
class Link:
    trace_id: str
    span_id: str


@dataclass(kw_only=True)
class Span:
    name: str
    kind: str
    trace_id: str
    span_id: str
    parent_id: str | None
    start: float  # seconds since the epoch
    end: float
    segment: int | None  # None for the thread's span
    attributes: dict[str, Any] = field(default_factory=dict)
    events: list[Event] = field(default_factory=list)
    links: list[Link] = field(default_factory=list)
    closed: bool = False  # nothing about it can still change
    missing: set[str] = field(default_factory=set)


@dataclass(kw_only=True)
class Trace:
    resource: dict[str, Any]
    spans: list[Span]


@dataclass(kw_only=True)
class _Attempt:
    span: Span
    sessions: list[_Session] = field(default_factory=list)


@dataclass(kw_only=True)
class _Session:
    span: Span
    seq: int
    segment: int
    kind: str
    key: str
    unit: str | None
    start: Mapping[str, Any]
    model: str | None = None
    run: Mapping[str, Any] | None = None
    opened: bool = False
    brief_digest: str | None = None
    criteria_digest: str | None = None


def _ts(text: Any) -> float | None:
    try:
        return datetime.fromisoformat(str(text).replace("Z", "+00:00")).timestamp()
    except ValueError:
        return None


def _bounded(value: Any) -> Any:
    """One attribute value, credential-shaped parts replaced and then cut (TCL-B5, TEL-B40)."""
    if isinstance(value, str):
        return scrub(value)[:MAX_VALUE]
    if isinstance(value, list | tuple):
        return [_bounded(x) for x in value]
    return value


def _name(record: Mapping[str, Any], unit: Any) -> str | None:
    """A unit's name; inside a sub-workflow it is named under the unit that runs the child."""
    if not unit:
        return None
    child = record.get("child")
    text = str(unit)
    return f"{child}/{text}" if child and not text.startswith(f"{child}/") else text


def _put(span: Span, attribute: str, value: Any, into: dict[str, Any] | None = None) -> None:
    if value is None or value == "":
        span.missing.add(attribute)
    else:
        (span.attributes if into is None else into)[attribute] = value


class _Builder:
    def __init__(self, folder: Path, key: bytes, sink: OtlpSink, dropped: Mapping[int, int] | None) -> None:
        self.folder = folder
        self.key = key
        self.both = sink.conventions == "both"
        self.dropped = dropped or {}
        self.workflow = folder.parent.name
        self.thread_id = f"{folder.parent.name}/{folder.name}"
        self.spans: list[Span] = []
        self.by_id: dict[str, Span] = {}
        self.first_ts = ""
        self.trace_id = ""
        self.thread: Span
        self.segments: dict[int, Span] = {}
        self.versions: dict[int, Any] = {}
        self.exited: set[int] = set()
        self.units: dict[tuple[int, str], tuple[int, Span]] = {}  # the latest span of a unit in a segment
        self.visits: dict[str, tuple[int, Any]] = {}
        self.attempts: dict[tuple[int, str, int, str | None, int], _Attempt] = {}
        self.current: dict[tuple[str, int, str | None], int] = {}  # the latest attempt a session named
        self.gates: dict[tuple[str, int, str | None], int] = {}
        self.sessions: dict[str, list[_Session]] = {}
        self.judged: dict[tuple[str, str | None], Mapping[str, Any]] = {}
        self.last_gate: dict[str, Span] = {}
        self.pauses: dict[str, tuple[float, Span | None]] = {}
        self.early: dict[int, list[Mapping[str, Any]]] = {}
        self.breaks: list[tuple[int, str, float]] = []  # operator breakpoints not yet answered: segment, unit, time
        self.outcome: Mapping[str, Any] | None = None
        self.known: set[str] = set()  # the unit names the records mention
        self.criteria: set[str] = set()  # the criterion ids the records so far mention (a build is a replay)
        self.failing: list[tuple[Span, str, list[Any]]] = []  # checks whose failed list waits for a gate

    def prepare(self, recs: list[dict[str, Any]]) -> None:
        """The names the records declare, so that a decision or a failed list names only those."""
        for r in recs:
            for field_ in ("unit", "child"):
                if isinstance(r.get(field_), str):
                    self.known.add(route_unit(r[field_]) or "")
            if isinstance(r.get("unit"), str):
                self.known.add(_name(r, r["unit"]) or "")

    def decision(self, text: Any) -> str:
        """A decision as it may leave: a closed word, or the keyword of a compound one (`answer`, `event` carry a
        person's text and keep nothing after the colon; `back` and `rewind` keep a unit the records mention)."""
        head, colon, rest = str(text).partition(":")
        if not colon:
            return head if head in BARE_DECISIONS else WITHHELD
        if head not in COMPOUND_DECISIONS:
            return WITHHELD
        unit = rest.partition("=")[0]
        return f"{head}:{unit}" if head in ("back", "rewind") and unit in self.known else head

    def entry(self, text: Any) -> str | None:
        """Where a unit was entered from: `start`, a word, or `back:<unit>` of a unit the records mention."""
        if text is None or text == "":
            return None
        head, colon, rest = str(text).partition(":")
        if colon:
            return f"{head}:{rest}" if head in ("back", "rewind") and rest in self.known else _word(head)
        return _word(head)

    # -- spans ------------------------------------------------------------------------------------------------

    def span(self, row: str, name: str, path: tuple[str, ...], parent: Span | None, start: float,
             end: float | None = None) -> Span:
        spec = n.ROWS[row]
        span_id = sinks.digest(self.key, "\0".join((self.thread_id, self.first_ts, *path)))[:16]
        out = Span(name=name, kind=spec.kind, trace_id=self.trace_id, span_id=span_id,
                   parent_id=parent.span_id if parent else None, start=start, end=start if end is None else end,
                   segment=None if parent is None else parent.segment)
        if spec.operation:
            out.attributes[n.OPERATION] = spec.operation
        if self.both and spec.openinference:
            out.attributes[n.OI_KIND] = spec.openinference
        self.spans.append(out)
        self.by_id[span_id] = out
        return out

    def unit(self, segment: int, unit: str, at: float) -> tuple[int, Span]:
        visit, source = self.visits.get(unit, (1, None))
        held = self.units.get((segment, unit))
        if held is not None and held[0] == visit:
            return held
        span = self.span("unit", n.ROWS["unit"].name.format(name=unit), ("unit", str(segment), unit, str(visit)),
                         self.segments[segment], at)
        span.attributes[n.UNIT] = unit
        span.attributes[n.VISIT] = visit
        _put(span, n.ENTERED_FROM, self.entry(source))
        self.units[(segment, unit)] = (visit, span)
        return visit, span

    def attempt(self, segment: int, unit: str, item: str | None, number: int, at: float) -> _Attempt:
        visit, parent = self.unit(segment, unit, at)
        key = (segment, unit, visit, item, number)
        if key not in self.attempts:
            path = ("attempt", str(segment), unit, str(visit), item or "", str(number))
            span = self.span("attempt", n.ROWS["attempt"].name.format(n=number), path, parent, at)
            span.attributes[n.ATTEMPT] = number
            self.attempts[key] = _Attempt(span=span)
        return self.attempts[key]

    def attempt_of(self, segment: int, unit: str, item: str | None, at: float) -> _Attempt:
        """The attempt a check or a gate belongs to; a unit with no session counts its gates."""
        visit = self.visits.get(unit, (1, None))[0]
        number = self.current.get((unit, visit, item))
        if number is None:
            sessions = [v for (u, seen, _), v in self.current.items() if u == unit and seen == visit]
            number = max(sessions) if sessions else 1 + self.gates.get((unit, visit, item), 0)
        return self.attempt(segment, unit, item, number, at)

    # -- records ----------------------------------------------------------------------------------------------

    def read(self, recs: list[dict[str, Any]]) -> None:
        for r in recs:
            kind, at = r.get("kind"), _ts(r.get("ts"))
            segment = r.get("segment")
            if at is None or not isinstance(segment, int):
                continue
            if kind == "run_started":
                self.started(r, segment, at)
            if segment not in self.segments:
                if kind == "human":  # a `stop` of a breakpoint is written before the segment that follows it starts
                    self.early.setdefault(segment, []).append(r)
                continue
            seg = self.segments[segment]
            if kind != "export":  # written after the live export's last build, so it moves no end (TSX-B1)
                seg.end = max(seg.end, at)
            handler = getattr(self, f"on_{kind}", None)
            if handler is not None:
                handler(r, segment, at, _name(r, r.get("unit")))

    def started(self, r: Mapping[str, Any], segment: int, at: float) -> None:
        if not self.segments:
            self.first_ts = str(r.get("ts"))
            self.trace_id = sinks.digest(self.key, "\0".join(("trace", self.thread_id, self.first_ts)))
            self.thread = self.span("thread", n.ROWS["thread"].name.format(workflow=self.workflow), ("thread",), None,
                                    at)
            self.thread.attributes[n.WORKFLOW_NAME] = self.workflow
            self.thread.attributes[n.THREAD_HASH] = sinks.digest(self.key, self.thread_id)
            _put(self.thread, n.ORIGIN, r.get("origin"))
        for earlier in self.segments.values():
            earlier.closed = True
        span = self.span("segment", n.ROWS["segment"].name.format(n=segment), ("segment", str(segment)), self.thread,
                         at)
        span.segment = segment
        span.attributes[n.SEGMENT] = segment
        _put(span, n.SPANS_DROPPED, self.dropped.get(segment))
        self.segments[segment] = span
        self.versions[segment] = r.get("workflow_version")
        for held in self.early.pop(segment, []):
            when = _ts(held.get("ts"))
            if when is not None:
                self.on_human(held, segment, when, _name(held, held.get("unit")))

    def on_run_exit(self, r: Mapping[str, Any], segment: int, at: float, unit: str | None) -> None:
        span = self.segments[segment]
        span.closed = True
        self.exited.add(segment)
        _put(span, n.EXIT_CODE, r.get("exit_code"))
        _put(span, n.EXIT_REASON, r.get("reason"))

    def on_unit_entered(self, r: Mapping[str, Any], segment: int, at: float, unit: str | None) -> None:
        if unit is None:
            return
        for (_, other), (_, span) in self.units.items():
            if other == unit:
                span.closed = True
        self.visits[unit] = (int(r.get("visit") or 1), r.get("entered_from"))
        self.unit(segment, unit, at)

    def on_attempt_start(self, r: Mapping[str, Any], segment: int, at: float, unit: str | None) -> None:
        key = str(r.get("session_key") or "")
        kind = _word(r.get("session_kind") or "step")
        parent = self.segments[segment]
        attempt: _Attempt | None = None
        _, item, number = split_session_key(key)
        number = r.get("attempt") or number
        if unit is not None and isinstance(number, int):
            visit = self.visits.get(unit, (1, None))[0]
            if kind in HELPERS:
                item = next((i for (s, u, v, i, a) in self.attempts
                             if (s, u, v, a) == (segment, unit, visit, number) and i is not None
                             and str(item).startswith(f"{i}-")), None)
            else:
                self.current[(unit, visit, item)] = number
            attempt = self.attempt(segment, unit, item, number, at)
            parent = attempt.span
        seq = int(r.get("seq") or 0)
        span = self.span("session", n.ROWS["session"].name.format(kind=kind), ("session", str(seq)), parent, at)
        session = _Session(span=span, seq=seq, segment=segment, kind=kind, key=key, unit=unit, start=r)
        self.sessions.setdefault(key, []).append(session)
        if attempt is not None:
            attempt.sessions.append(session)

    def _waiting(self, r: Mapping[str, Any], segment: int, done: Callable[[_Session], bool]) -> _Session | None:
        """The first session of the record's key, in the record's own segment, that the record has not reached. A
        process killed inside a session leaves its start with no run and the resume starts the key again in a later
        segment, so a record never belongs to a session of another segment."""
        return next((s for s in self.sessions.get(str(r.get("session_key") or ""), [])
                     if s.segment == segment and not done(s)), None)

    def on_session_opened(self, r: Mapping[str, Any], segment: int, at: float, unit: str | None) -> None:
        if (session := self._waiting(r, segment, lambda s: s.opened)) is not None:
            session.opened, session.model = True, r.get("model")

    def on_agent_run(self, r: Mapping[str, Any], segment: int, at: float, unit: str | None) -> None:
        if (session := self._waiting(r, segment, lambda s: s.run is not None)) is not None:
            session.run = r
            session.span.end = max(session.span.start, at)

    def on_check(self, r: Mapping[str, Any], segment: int, at: float, unit: str | None) -> None:
        if unit is None:
            return
        duration = r.get("duration_s")
        start = at - float(duration) if isinstance(duration, int | float) else at
        attempt = self.attempt_of(segment, unit, r.get("item"), start)
        span = self.span("check", n.ROWS["check"].name.format(unit=unit), ("check", str(r.get("seq"))), attempt.span,
                         start, at)
        _put(span, n.CHECK_RESULT, r.get("result"))
        _put(span, n.CHECK_ENVIRONMENTAL, r.get("environmental"))
        if isinstance(r.get("failed"), list):  # free strings: only the criterion ids known by the gate
            span.attributes[n.CHECK_FAILED] = []
            if r["failed"]:
                self.failing.append((span, unit, list(r["failed"])))

    def on_judgement(self, r: Mapping[str, Any], segment: int, at: float, unit: str | None) -> None:
        if unit is None:
            return
        item, number = r.get("item"), r.get("attempt")
        self.judged[(unit, item)] = r
        self.criteria.update(str(s["id"]) for s in r.get("statuses") or [] if isinstance(s, Mapping) and s.get("id"))
        visit = self.visits.get(unit, (1, None))[0]
        attempt = self.attempts.get((segment, unit, visit, item, int(number or 0)))
        if attempt is None:
            return
        mine = [s for s in attempt.sessions if s.key.rsplit(".", 1)[-1] != "audit"]
        judges = [s for s in mine if s.kind == "judge"] or [s for s in mine if s.kind == "judge_reask"]
        statuses = [(str(s.get("id") or s.get("n")), s.get("status")) for s in r.get("statuses") or []
                    if isinstance(s, Mapping)]
        reread = r.get("reread")
        again = {str(x) for x in reread.get("criteria") or []} if isinstance(reread, Mapping) else set()
        targets = [(judges[-1], statuses)] if judges else []
        targets += [(s, [x for x in statuses if x[0] in again]) for s in mine if s.kind == "judge_reread"]
        for session, listed in targets:
            session.brief_digest, session.criteria_digest = r.get("brief_digest"), r.get("criteria_digest")
            for criterion, status in listed:
                event = Event(name=n.EVALUATION_EVENT, time=at)
                _put(session.span, n.EVALUATION_NAME, criterion, event.attributes)
                _put(session.span, n.SCORE_LABEL, status, event.attributes)
                session.span.events.append(event)

    def settle_failed(self, unit: str | None = None) -> None:
        for held in [h for h in self.failing if unit is None or h[1] == unit]:
            self.failing.remove(held)
            held[0].attributes[n.CHECK_FAILED] = [x if isinstance(x, str) and x in self.criteria else WITHHELD
                                                  for x in held[2]]

    def on_gate(self, r: Mapping[str, Any], segment: int, at: float, unit: str | None) -> None:
        if unit is None:
            return
        self.settle_failed(unit)
        item = r.get("item")
        judgement = self.judged.pop((unit, item), None)
        judged_at = _ts(judgement.get("ts")) if judgement is not None else None
        start = at if judged_at is None else judged_at
        attempt = self.attempt_of(segment, unit, item, start)
        span = self.span("gate", n.ROWS["gate"].name.format(unit=unit), ("gate", str(r.get("seq"))), attempt.span,
                         start, at)
        verdict = r.get("verdict") or r.get("token")
        _put(span, n.VERDICT, verdict)
        target = route_unit(r.get("route_target"))
        _put(span, n.ROUTE_TARGET, target if target in ("human", "end") else _name(r, target))  # the plan's own name
        statuses = [s.get("status") for s in (judgement or {}).get("statuses") or [] if isinstance(s, Mapping)]
        _put(span, n.MET, None if judgement is None else sum(1 for s in statuses if s in MET_STATUSES))
        _put(span, n.TOTAL, None if judgement is None else len(statuses))
        event = Event(name=n.EVALUATION_EVENT, time=at)
        _put(span, n.SCORE_VALUE, (judgement or {}).get("confidence"), event.attributes)
        _put(span, n.SCORE_LABEL, verdict, event.attributes)
        span.events.append(event)
        visit, parent = self.unit(segment, unit, start)
        token = r.get("token")
        # the unit goes on after a retry and after a map's item (`NEXT`); a script unit sent back runs again with no
        # `unit_entered` of its own, so a `BACK` does not close it either; an item's pause or stop leaves it to the others
        if token not in ("RETRY", "NEXT", "BACK") and (item is None or token == "PROCEED"):
            parent.closed = True
        attempt.span.closed = True
        self.gates[(unit, visit, item)] = self.gates.get((unit, visit, item), 0) + 1
        self.last_gate[unit] = span

    def on_pause(self, r: Mapping[str, Any], segment: int, at: float, unit: str | None) -> None:
        span = self.segments[segment]
        event = Event(name=n.PAUSE_EVENT, time=at)
        _put(span, n.PAUSE_KIND, r.get("pause_kind"), event.attributes)
        decided = r.get("decisions")
        _put(span, n.DECISIONS, [self.decision(d) for d in decided] if isinstance(decided, list) else None,
             event.attributes)
        span.events.append(event)
        if unit is not None:
            self.pauses[unit] = (at, self.last_gate.get(unit))
            if r.get("pause_kind") == "breakpoint":
                self.breaks.append((segment, unit, at))

    def on_human(self, r: Mapping[str, Any], segment: int, at: float, unit: str | None) -> None:
        if unit is None or segment == min(self.segments):
            return
        held = next((b for b in self.breaks if b[1] == unit and b[0] < segment), None)
        if held is not None:  # the record answers a breakpoint (a `stop`); no span is made up for it at the end
            self.breaks.remove(held)
        parent = self.segments[segment]
        span = self.span("answer", n.ROWS["answer"].name.format(unit=unit), ("answer", str(r.get("seq"))), parent,
                         parent.start, max(at, parent.start))
        span.closed = True
        word = str(r.get("decision") or "")
        _put(span, n.DECISION, self.decision(word) if word else None)  # a value after a colon is a person's text
        paused = self.pauses.get(unit)
        _put(span, n.WAIT_S, round(at - paused[0], 3) if paused else None)
        if paused and paused[1] is not None:
            span.links.append(Link(trace_id=self.trace_id, span_id=paused[1].span_id))

    def answered_breakpoints(self) -> None:
        """A resume of an operator's `--pause-before` breakpoint writes no `human` record when it goes on: the
        thread's next segment is the answer, with the decision `proceed`, the only word besides `stop` (TTM-B6)."""
        for paused, unit, at in self.breaks:
            later = min((s for s in self.segments if s > paused), default=None)
            if later is None:
                continue
            parent = self.segments[later]
            span = self.span("answer", n.ROWS["answer"].name.format(unit=unit),
                             ("answer", "breakpoint", unit, str(paused)), parent, parent.start, parent.start)
            span.closed = True
            span.attributes[n.DECISION] = "proceed"
            span.attributes[n.WAIT_S] = round(max(parent.start - at, 0), 3)

    def on_outcome(self, r: Mapping[str, Any], segment: int, at: float, unit: str | None) -> None:
        self.outcome = r
        self.criteria.update(str(c["id"]) for c in r.get("criteria") or [] if isinstance(c, Mapping) and c.get("id"))

    # -- sessions, requests, tools ----------------------------------------------------------------------------

    def finish_session(self, s: _Session) -> None:
        span, start, run = s.span, s.start, s.run or {}
        usage = run.get("usage") or {}
        if s.run is None:
            span.end = max(span.start, self.segments[cast(int, span.segment)].end)
        executor = run.get("executor") or start.get("executor")
        ladder = start.get("ladder") or {}
        applied = run.get("effort") if "effort" in (run.get("applied_options") or ()) else None
        provider = "gcp.gemini" if executor == "antigravity" else \
            CLOUDS.get(str(run.get("provider")), "anthropic") if executor else None
        response = _response_model(s.model, usage.get("by_model") or {})
        _put(span, n.AGENT_NAME, f"{self.workflow}.{s.unit}.{s.kind}" if s.unit else None)
        _put(span, n.PROVIDER, provider)
        _put(span, n.REQUEST_MODEL, s.model)
        _put(span, n.RESPONSE_MODEL, response)
        _put(span, n.INPUT_TOKENS, usage.get("input_tokens"))
        _put(span, n.OUTPUT_TOKENS, usage.get("output_tokens"))
        _put(span, n.CACHE_READ_TOKENS, usage.get("cache_read_tokens"))
        _put(span, n.CACHE_WRITE_TOKENS, usage.get("cache_write_tokens"))
        _put(span, n.ALIAS, run.get("alias") or start.get("alias"))
        _put(span, n.EFFORT_DECLARED, run.get("effort") or ladder.get("effort"))
        _put(span, n.EFFORT_APPLIED, applied)
        _put(span, n.EXECUTOR, executor)
        _put(span, n.CLI_VERSION, run.get("cli_version"))
        _put(span, n.COST_ESTIMATED, usage.get("estimated_cost_usd"))
        if usage.get("reported_cost_usd") is not None:  # an executor that reports none lacks nothing
            span.attributes[n.COST_REPORTED] = usage["reported_cost_usd"]
        _put(span, n.PROMPT_DIGEST, start.get("prompt_digest"))
        _put(span, n.WORKFLOW_VERSION, self.versions.get(cast(int, span.segment)))
        _put(span, n.OUTCOME, session_outcome(dict(run)) if s.run is not None else None)
        if s.kind in ("judge", "judge_reread") and s.key.rsplit(".", 1)[-1] != "audit" or s.brief_digest:
            _put(span, n.BRIEF_DIGEST, s.brief_digest)
            _put(span, n.CRITERIA_DIGEST, s.criteria_digest)
        if self.both:
            self.llm(span, response or s.model, usage)
            if provider:
                span.attributes[n.OI_PROVIDER] = provider
        for index, request in enumerate(run.get("requests") or []):
            self.request(s, index, request, response or s.model)

    def llm(self, span: Span, model: str | None, usage: Mapping[str, Any]) -> None:
        for attribute, value in ((n.OI_MODEL, model), (n.OI_PROMPT_TOKENS, usage.get("input_tokens")),
                                 (n.OI_COMPLETION_TOKENS, usage.get("output_tokens"))):
            if value is not None:
                span.attributes[attribute] = value

    def request(self, s: _Session, index: int, request: Mapping[str, Any], model: str | None) -> None:
        low, high = s.span.start, s.span.end
        start, end = _ts(request.get("start")), _ts(request.get("end"))
        start = low if start is None else min(max(start, low), high)
        end = high if end is None else min(max(end, start), high)
        model = _shaped(n.REQUEST_MODEL, model) if model else model
        span = self.span("request", n.ROWS["request"].name.format(model=model or "").strip(),
                         ("request", str(s.seq), str(index)), s.span, start, end)
        _put(span, n.INPUT_TOKENS, request.get("input_tokens"))
        _put(span, n.OUTPUT_TOKENS, request.get("output_tokens"))
        _put(span, n.FINISH_REASONS, request.get("finish_reasons"))
        if self.both:
            self.llm(span, model, request)

    def tools(self, key: str, sessions: list[_Session]) -> None:
        tries = _journal(self.folder / "sessions" / key / "activity.jsonl")
        if tries is None:
            for s in sessions:
                if (s.run or {}).get("tools"):
                    s.span.missing.add(n.TOOL_NAME)
            return
        done = [s for s in sessions if s.run is not None]
        if len(tries) < len(sessions) and len(tries) == len(done):
            sessions = done  # a killed session whose buffered journal never reached the disk has no try of its own
        for s, lines in zip(sessions, tries, strict=False):
            calls: dict[str, tuple[int, Mapping[str, Any], list[Mapping[str, Any]]]] = {}
            found: list[tuple[int, Mapping[str, Any], list[Mapping[str, Any]]]] = []
            for line in lines:
                if line.get("ev") == "tool_started":
                    call: tuple[int, Mapping[str, Any], list[Mapping[str, Any]]] = (len(found), line, [])
                    found.append(call)
                    calls[str(line.get("call_id", ""))] = call
                elif line.get("ev") == "tool_finished" and (held := calls.pop(str(line.get("call_id", "")), None)):
                    held[2].append(line)
            for index, started, finished in found:
                self.tool(s, index, started, finished[0] if finished else None)

    def tool(self, s: _Session, index: int, started: Mapping[str, Any], finished: Mapping[str, Any] | None) -> None:
        low, high = s.span.start, s.span.end
        base = _ts(s.start.get("ts")) or low

        def when(line: Mapping[str, Any] | None, floor: float) -> float:
            t = (line or {}).get("t")
            return min(max(base + float(t), floor), high) if isinstance(t, int | float) else high

        start = when(started, low)
        name = str(started.get("name") or "")
        name = name if _NAME.fullmatch(name) else (WITHHELD if name else "")
        span = self.span("tool", n.ROWS["tool"].name.format(name=name).strip(), ("tool", str(s.seq), str(index)),
                         s.span, start, when(finished, start))
        _put(span, n.TOOL_NAME, name)
        _put(span, n.CAPABILITY, started.get("capability"))
        _put(span, n.TOOL_OK, (finished or {}).get("ok"))
        if self.both and name:
            span.attributes[n.OI_TOOL_NAME] = name

    # -- the end ----------------------------------------------------------------------------------------------

    def finish(self) -> list[Span]:
        self.answered_breakpoints()
        self.settle_failed()
        for key, sessions in self.sessions.items():
            for session in sessions:
                self.finish_session(session)
            self.tools(key, sessions)
        _put(self.thread, n.WORKFLOW_VERSION, self.versions.get(max(self.segments)))
        for number, span in self.segments.items():
            if number not in self.exited:  # a killed process, or one still running
                span.missing.update((n.EXIT_CODE, n.EXIT_REASON))
        if self.outcome is not None:
            criteria = [c for c in self.outcome.get("criteria") or [] if isinstance(c, Mapping)]
            event = Event(name=n.OUTCOME_EVENT, time=_ts(self.outcome.get("ts")) or self.thread.start)
            _put(self.thread, n.OUTCOME_VERDICT, self.outcome.get("verdict"), event.attributes)
            _put(self.thread, n.MET, sum(1 for c in criteria if c.get("status") in PASSED), event.attributes)
            _put(self.thread, n.TOTAL, len(criteria), event.attributes)
            self.thread.events.append(event)
        for span in reversed(self.spans):  # a parent covers its children
            if span.parent_id:
                parent = self.by_id[span.parent_id]
                parent.start, parent.end = min(parent.start, span.start), max(parent.end, span.end)
        for span in self.spans:  # a parent is made before its children
            if span.parent_id and span.parent_id != self.thread.span_id:
                span.closed = span.closed or self.by_id[span.parent_id].closed
        self.thread.closed = all(s.closed for s in self.segments.values())
        for span in self.spans:
            if span.missing:
                span.attributes[n.MISSING] = sorted(span.missing)
            span.name = str(_bounded(span.name))
            span.attributes = {k: _bounded(_shaped(k, v)) for k, v in span.attributes.items()}
            for event in span.events:
                event.attributes = {k: _bounded(_shaped(k, v)) for k, v in event.attributes.items()}
        return self.spans


def _response_model(requested: str | None, by_model: Mapping[str, Any]) -> str | None:
    """The dated model of the requested family, the one with the most output tokens among several."""
    if not requested:
        return None
    wanted = family(requested)
    found = [m for m in by_model if (family(m) == wanted if wanted else m == requested)]
    return max(found, key=lambda m: (by_model[m] or {}).get("output_tokens") or 0) if found else None


def _journal(path: Path) -> list[list[dict[str, Any]]] | None:
    """The lines of a session's journal, split into its tries (the line number starts again); None with no journal."""
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    tries: list[list[dict[str, Any]]] = []
    last: Any = None
    for raw in text.splitlines():
        try:
            line = json.loads(raw)
        except ValueError:
            continue
        if not isinstance(line, dict):
            continue
        number = line.get("n")
        if not tries or isinstance(number, int) and isinstance(last, int) and number <= last:
            tries.append([])
        last = number
        tries[-1].append(line)
    return tries


def _resource(state_root: Path, key: bytes, sink: OtlpSink, home: Path) -> dict[str, Any]:
    who = sinks._who(str(state_root))
    user = (sinks.digest(key, who.email) if who.email else None) if sink.user == "hash" \
        else who.name if sink.user == "name" else None
    values = {n.SERVICE_NAME: "tempergraph", n.SERVICE_VERSION: ENGINE_VERSION, n.MACHINE_ID: machine_id(home),
              n.SEMCONV_USED: sink.semconv, n.USER: user, n.REPO_ID: sinks._repo_id(cast(Any, sink), key, who)}
    return {k: _bounded(v) for k, v in values.items() if v}


def build(folder: Path, *, key: bytes, sink: OtlpSink, home: Path, dropped: Mapping[int, int] | None = None) -> Trace:
    """The trace of the thread whose run folder is `folder`; `dropped` holds the spans dropped by segment."""
    builder = _Builder(folder, key, sink, dropped)
    recs = records(folder / "run.jsonl")
    builder.prepare(recs)
    builder.read(recs)
    found = builder.finish() if builder.segments else []
    return Trace(resource=_resource(folder.parents[2], key, sink, home), spans=found)
