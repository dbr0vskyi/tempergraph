"""Filing findings to the repository that owns the fault (SIL-B2, B3, B6, B7, SIL-B18, SIL-B19, SIL-B20, SIL-B35,
ISS-B7 to B10, ISS-B12).

Publishing code: it reads findings (metadata) and the context the loop child built from the run log's ids, enums
and numbers (`issue_context`), and never imports or opens the evidence file. An issue's title and body are built
from cause codes, counts, ids, versions and the cause's fixed remedy text; no request text.
"""

from __future__ import annotations

import contextlib
import hashlib
import json
import os
import re
import shutil
import tempfile
from collections.abc import Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from tempergraph.improve import (
    analysis_result,
    bindings,
    cause_ids,
    causes,
    events,
    mutes,
    params,
    prebinding,
    remedy_rules,
    report_fields,
    report_gate,
    report_sets,
    running_comment,
)
from tempergraph.improve.codehost import LOOP_LABEL, CodeHost, CodeHostError
from tempergraph.improve.loop_text import first_line, place_line

seen_again_line = running_comment.seen_again_line  # SAC-B1: the line that marks the running comment
ENGINE_REPOSITORY = "dbr0vskyi/tempergraph"  # engine and executor findings (SIL-B11)
MACHINE_LABEL = "machine-filed"  # ISS-B1: every new issue carries it beside `tempergraph-loop`
DEFAULT_LABELS = [LOOP_LABEL, "needs-triage"]  # ISS-B1: the engine's own `issue_labels`
COUNT_CAUSES = frozenset({"retry_passed_unchanged"})  # FFD-B7: files by the pattern rule alone, with no judge answer
ANSWER_SECTION_CAUSES = frozenset({"answer_overrode", "upstream_confirmed", "retry_passed_unchanged",
                                   "retry_same_failure", "resume_no_progress"})  # ISS-B19: `## What was answered`
JUDGE_FAULT_CAUSES = frozenset({"judge_unread_place", "judge_unverifiable", "judge_repeated_block", "judge_flip"})
# JFF-B4: a judge's fault is decided by the pattern rule alone; the friction judge is never asked about it
NAMING_CAUSES = frozenset({"judge_blocked", "tool_access", "unknown_tool_name", "grant_missing",
                           *JUDGE_FAULT_CAUSES})  # FFD-B17: the detail names the failing thing
THREAD_COUNT_CAUSE = "resume_no_progress"  # FFD-B8: files on a count of 2 in the thread
CAUSE_HOLD_FOLDER = (Path(os.environ.get("PROGRAMDATA") or r"C:\ProgramData") / "tempergraph" / "loop-issue-cause"
                     if os.name == "nt" else Path("/tmp/tempergraph-loop-issue-cause"))
"""ICAP-B17: the machine's folder of cause holds, one for every engine home folder and state root on the machine;
made world-writable with the sticky bit."""


def marker(fp: str) -> str:
    return f"tempergraph:fp={fp}"


def _marker_line(fp: str) -> str:
    return f"<!-- {marker(fp)} -->"


def cause_key(f: Mapping[str, Any]) -> str:
    """ISS-B7, CID-B2: the finding's side, workflow, cause and key ids, without the unit: one issue holds a cause at
    every unit."""
    return cause_ids.cause_key(f)


def _cause_line(key: str) -> str:
    return f"<!-- tempergraph:cause={key} -->"


@dataclass(kw_only=True)
class Candidate:
    """A finding the loop's judge has seen: its lens, confidence, attribution and calibration."""

    finding: Mapping[str, Any]
    lens: str = "friction"  # friction | outcome
    confidence: float | None = None
    attributed: bool = False  # the judge attributed the fault to this side
    calibrated: bool = False  # the outcome judge has a calibration score for this gate
    request_digest: str | None = None
    issue_labels: Sequence[str] | None = None  # the workflow's `improvement.issue_labels` (ISS-B1)
    review_categories: frozenset[str] = frozenset()  # the review catalog's category codes, so a body names only those
    records: Sequence[Mapping[str, Any]] = ()  # the run log's records, read for ISS-B8 to ISS-B10 through issue_context
    mode: str | None = None  # the workflow's improvement mode (ISS-B8)
    judge_executor: str | None = None  # the loop's judge executor (ISS-B8)
    earlier_answers: Sequence[bool] = ()  # the attributed flags already recorded for the fingerprint in the window
    facts: Mapping[str, str] = field(default_factory=dict)  # what answered the finding's pause (SIL-B37), ids and enums
    threads_final: int | None = None  # FFD-B14: the workflow's threads that reached a final exit; None counts as none
    declared: Mapping[str, Any] | None = None  # the ticket's declared names: workflow, units, criteria, checks, aliases (LRF-B3)
    own_repository: str | None = None  # the repository the run worked in (SIL-B57); a report to any other withholds text and path (LRRP-B1)
    rates_root: Path | None = None  # the state root whose run logs the rate rows are read from (LRC-B8); none reads `not recorded`
    rates_spec: Any = None  # the workflow's spec, for its current version (CRV-B9); none reads `rates_version`
    rates_version: str | None = None  # the current version the ticket carries (CRV-B9) when no spec is at hand; none reads `not recorded`


@dataclass(kw_only=True)
class Decision:
    action: str  # file | record
    reason: str
    candidate: Candidate
    repo: str | None = None
    counts: dict[str, int] = field(default_factory=dict)  # the pattern figures an issue body shows
    counted: Mapping[str, int | float] = field(default_factory=dict)  # runs, requests, machines of a judged friction fault


def repository(finding: Mapping[str, Any], issue_repository: str) -> str | None:
    side = str(finding.get("side") or "")
    if side == "host":
        return None  # host findings are recorded only
    if side == "engine" or side.startswith("executor:"):
        return ENGINE_REPOSITORY
    if finding.get("child"):  # SWF-B9: a finding about a child's unit files to the child's own repository, never the parent's
        return str(finding.get("issue_repository") or "") or None
    return issue_repository or None


def _pattern(c: Candidate, history: Iterable[Mapping[str, Any]], now: datetime | None) -> tuple[dict[str, int], bool]:
    """SIL-B3: the runs, distinct requests and machines that record the candidate's fingerprint inside the window,
    and whether they meet the pattern rule. Both lenses count here (SIL-B18). Only history lines of class `fault`
    count (SIL-B46)."""
    f = c.finding
    now = now or datetime.now(UTC)
    since = (now - timedelta(days=int(params.value("pattern_rule.window_days")))).isoformat()
    same = [h for h in cause_ids.counted(history, f)  # CID-B4
            if h.get("fingerprint") == f.get("fingerprint") and h.get("class") == "fault"
            and str(h.get("at") or "") >= since
            and h.get("repeat_class") not in ("polish", "undecided")]  # FFD-B15: a line with none counts
    runs = {str(h.get("thread")) for h in same} | {str(f.get("thread"))}
    first: dict[str, str] = {}  # SIL-B3: a thread counts its request once, by the first digest it recorded
    for h in sorted(same, key=lambda h: str(h.get("at") or "")):
        t = str(h.get("thread"))
        if h.get("request_digest") and t not in first:
            first[t] = str(h["request_digest"])
    if c.request_digest:
        first[str(f.get("thread"))] = c.request_digest  # the exit's run counts by its own digest
    reqs = set(first.values())
    counts = {"runs": len(runs), "requests": len(reqs),
              "machines": len({str(h.get("machine")) for h in same} | {str(f.get("machine"))})}
    met = len(runs) >= params.value("pattern_rule.min_runs") and len(reqs) >= params.value(
        "pattern_rule.min_distinct_requests")
    return counts, met


def _machines(c: Candidate, history: Iterable[Mapping[str, Any]], now: datetime | None) -> int:
    """ENC-B4: the machines that recorded the candidate's fingerprint inside the window, the exit's own included,
    over history lines of any class."""
    f = c.finding
    now = now or datetime.now(UTC)
    since = (now - timedelta(days=int(params.value("pattern_rule.window_days")))).isoformat()
    same = [h for h in cause_ids.counted(history, f)  # CID-B4, ENC-B4
            if h.get("fingerprint") == f.get("fingerprint") and str(h.get("at") or "") >= since]
    return len({str(m) for m in [*(h.get("machine") for h in same), f.get("machine")] if m})  # a line with none counts none


def _when(value: Any) -> datetime | None:
    try:
        at = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    return at if at.tzinfo else at.replace(tzinfo=UTC)


def ids_at(findings: Sequence[Mapping[str, Any]], fp: str, ts: Any) -> tuple[str, ...]:
    """CID-B4: the key ids of an answer: those of the thread's latest finding of the fingerprint at or before it."""
    at = _when(ts)
    held = [(t, f) for f in findings if str(f.get("fingerprint")) == fp
            and (t := _when(f.get("at"))) is not None and (at is None or t <= at)]
    return cause_ids.key_ids(max(held, key=lambda h: h[0])[1]) if held else ()


def recorded_answers(root: Path, workflow: str, now: datetime | None = None,
                     exclude: Path | None = None) -> dict[str, list[bool]]:
    """SIL-B18, SIL-B36: the `attributed` flags of the `loop_judged` answers of the workflow's runs in the state
    root, per fingerprint, inside `pattern_rule.window_days` by the record's time, oldest first. `exclude` is a loop
    log left out: the loop child leaves out its own thread's, whose one answer for a fingerprint `decide` adds itself
    (SIL-B49, FFD-B1)."""
    return {fp: [flag for _, flag in got] for fp, got in answers_by_ids(root, workflow, now, exclude).items()}


def answers_by_ids(root: Path, workflow: str, now: datetime | None = None,
                   exclude: Path | None = None) -> dict[str, list[tuple[tuple[str, ...], bool]]]:
    """The answers of `recorded_answers`, each with the key ids it counts for (CID-B4)."""
    from tempergraph.improve.record import read_findings

    now = now or datetime.now(UTC)
    since = now - timedelta(days=int(params.value("pattern_rule.window_days")))
    rows: list[tuple[datetime, str, tuple[str, ...], bool]] = []
    for path in sorted((root / "runs" / workflow).glob("*/loop.jsonl")):
        if exclude is not None and path == exclude:
            continue
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except OSError:
            continue
        findings = read_findings(root, workflow, path.parent.name)
        for ln in lines:
            try:
                rec = json.loads(ln)
                if rec.get("kind") != "loop_judged":
                    continue
                at = datetime.fromisoformat(str(rec.get("ts")).replace("Z", "+00:00"))
                at = at if at.tzinfo else at.replace(tzinfo=UTC)
                if at < since:
                    continue
                for a in rec.get("answers") or []:
                    fp = str(a["fingerprint"])
                    rows.append((at, fp, ids_at(findings, fp, rec.get("ts")), bool(a["attributed"])))
            except (ValueError, TypeError, KeyError, AttributeError):
                continue
    out: dict[str, list[tuple[tuple[str, ...], bool]]] = {}
    for _, fp, ids, flag in sorted(rows, key=lambda r: r[0]):
        out.setdefault(fp, []).append((ids, flag))
    return out


def final_threads(root: Path, workflow: str, own_task: str, now: datetime | None = None) -> int:
    """FFD-B14: the workflow's threads that reached a final exit inside `pattern_rule.window_days`, each once, by a
    `loop_summary` record in its loop log; a thread whose every segment started as a trial, a scenario or an eval is
    left out, and the exit's own thread is added."""
    from tempergraph.improve.promotion import EXCLUDED_ORIGINS

    now = now or datetime.now(UTC)
    since = now - timedelta(days=int(params.value("pattern_rule.window_days")))
    threads: set[str] = set()
    for path in sorted((root / "runs" / workflow).glob("*/loop.jsonl")):
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except OSError:
            continue
        inside = False
        for ln in lines:
            try:
                rec = json.loads(ln)
                if rec.get("kind") != "loop_summary":
                    continue
                at = datetime.fromisoformat(str(rec.get("ts")).replace("Z", "+00:00"))
                at = at if at.tzinfo else at.replace(tzinfo=UTC)
                inside = inside or at >= since
            except (ValueError, TypeError, AttributeError):
                continue
        if not inside:
            continue
        origins: list[Any] = []
        try:
            run_lines = (path.parent / "run.jsonl").read_text(encoding="utf-8").splitlines()
        except OSError:
            run_lines = []
        for ln in run_lines:
            try:
                rec = json.loads(ln)
                if rec.get("kind") == "run_started":
                    origins.append(rec.get("origin"))
            except (ValueError, TypeError, AttributeError):
                continue
        if origins and all(o in EXCLUDED_ORIGINS for o in origins):
            continue
        threads.add(path.parent.name)
    threads.add(own_task)
    return len(threads)


def decide(c: Candidate, history: Iterable[Mapping[str, Any]], issue_repository: str,
           now: datetime | None = None) -> Decision:
    """Whether a candidate files, or is only recorded, and why (SIL-B12 to SIL-B16, B3, B7). A friction finding
    files only when its judge attributed it and either its confidence is at or above the floor or its fingerprint
    meets the pattern rule on a majority of the recorded answers (SIL-B18); one that does not file carries one of
    `not_judged` (SIL-B35), `not_attributed`, `few_answers` or `below_count`. A finding of a class other than
    `fault` is recorded under its class word (`designed` among them, FFD-B18). A friction finding that would file,
    by its judge's answers or by its count alone (FFD-B7, FFD-B8), but names no unit or no failing thing (a failed
    id, a criterion, or a naming cause's detail) is recorded `no_failing_thing` (FFD-B17). A decision to file is
    then held or passed by `hold.apply` (HLF-B1): the hold sits above this function."""
    f = c.finding
    repo = repository(f, issue_repository)
    if f.get("class") == "infra":  # ENC-B2, ENC-B3: a cause of the environment is local or recurring
        if f.get("side") == "host" or repo is None:
            return Decision(action="record", reason="host" if f.get("side") == "host" else "no_repository", candidate=c)
        machines = _machines(c, history, now)
        counted = {"machines": machines}
        if machines < params.value("environment.min_machines"):
            return Decision(action="record", reason="local", candidate=c, counted=counted)
        if not _names_failing_thing(f):  # FFD-B17
            return Decision(action="record", reason="no_failing_thing", candidate=c, counted=counted)
        return Decision(action="file", reason="recurring", candidate=c, repo=repo, counts=counted, counted=counted)
    if f.get("class") != "fault":
        return Decision(action="record", reason=str(f.get("class")), candidate=c)
    if repo is None:
        return Decision(action="record", reason="host" if f.get("side") == "host" else "no_repository", candidate=c)
    if c.lens in ("review", "artifact"):  # SRV-B28, ALN-B34: its thresholds and corroboration were met when recorded
        return Decision(action="file", reason="review_repeat" if c.lens == "review" else "corroborated", candidate=c,
                        repo=repo)
    if c.lens == "cost":  # LCR-B6: a cost rule decides by its own figures; no judge and no count
        return Decision(action="file", reason="cost_rule", candidate=c, repo=repo) if f.get("files") else \
            Decision(action="record", reason="below_floor", candidate=c)
    if f.get("repeat_class") in ("polish", "undecided"):  # FFD-B11: recorded before the count and attribution rules
        counts, _ = _pattern(c, history, now)
        return Decision(action="record", reason=str(f["repeat_class"]), candidate=c, counted=counts)
    escape = str(f.get("cause") or "").split(":", 1)[0] == "outcome_escape"  # SIL-B34: the pattern rule alone
    if c.lens == "outcome" and not c.calibrated and not escape:
        return Decision(action="record", reason="uncalibrated", candidate=c)  # SIL-B7
    base = str(f.get("cause") or "").split(":", 1)[0]
    if c.lens == "friction":
        d = _counted(c, base, repo, history, now) or _judged(c, base, repo, history, now)
        if d.action == "file" and not _names_failing_thing(f):  # FFD-B17: no unit or no failing thing is held back
            return Decision(action="record", reason="no_failing_thing", candidate=c, counted=d.counted)
        return d
    if c.lens == "outcome" and f.get("side") == "workflow":  # SIL-B3; one clear engine fault is enough
        counts, met = _pattern(c, history, now)
        if not met:
            return Decision(action="record", reason="pattern_not_met", candidate=c, repo=repo,
                            counts={**counts, "scope_local": 1})
        return Decision(action="file", reason="pattern_met", candidate=c, repo=repo, counts=counts)
    if c.lens == "defect" and f.get("writer") == "agent" and not params.value("defects.agent_may_file"):
        return Decision(action="record", reason="agent_record", candidate=c)  # PPD-B21: counted and clustered, not filed
    return Decision(action="file", reason="fault", candidate=c, repo=repo)


def _counted(c: Candidate, base: str, repo: str, history: Iterable[Mapping[str, Any]],
             now: datetime | None) -> Decision | None:
    """The decision of a friction finding that files by its count alone, whatever its judge answered (FFD-B7, FFD-B8),
    or None for a finding its judge's answers decide."""
    f = c.finding
    if base in COUNT_CAUSES or base in JUDGE_FAULT_CAUSES:  # FFD-B7, JFF-B4: files by the pattern rule alone
        counts, met = _pattern(c, history, now)
        if met:
            return Decision(action="file", reason="pattern_met", candidate=c, repo=repo, counts=counts, counted=counts)
        return Decision(action="record", reason="below_count", candidate=c, counted=counts)
    if base == THREAD_COUNT_CAUSE:  # FFD-B8: the thread's own count
        n = int(f.get("count") or 0) + sum(
            int(h.get("count") or 0) for h in cause_ids.counted(history, f)  # CID-B4
            if h.get("fingerprint") == f.get("fingerprint") and h.get("thread") == f.get("thread"))
        if n >= 2:
            return Decision(action="file", reason="fault", candidate=c, repo=repo, counted={"count": n})
        return Decision(action="record", reason="below_count", candidate=c, counted={"count": n})
    return None


def _names_failing_thing(f: Mapping[str, Any]) -> bool:
    """FFD-B17: the finding names a unit and a failing thing: a failed id, a criterion, or a cause that carries a
    criterion id, tool name, refusal class or capability after its code."""
    if not f.get("unit"):
        return False
    if f.get("failed") or f.get("criteria") or f.get("errors"):
        return True
    base, _, detail = str(f.get("cause") or "").partition(":")
    return (base in NAMING_CAUSES or base == "infra") and bool(detail)  # `infra:<cause>` names the failed session cause


def _judged(c: Candidate, base: str, repo: str, history: Iterable[Mapping[str, Any]],
            now: datetime | None) -> Decision:
    """The decision of a friction finding by its judge's answers (SIL-B18, FFD-B10 to FFD-B13, FFD-B16)."""
    if c.confidence is None:
        return Decision(action="record", reason="not_judged", candidate=c)  # SIL-B35
    counts, met = _pattern(c, history, now)
    if not c.attributed:
        return Decision(action="record", reason="not_attributed", candidate=c, counted=counts)
    answers = [*c.earlier_answers, True]
    majority = len(answers) >= 2 and 2 * sum(answers) > len(answers)  # SIL-B18: more than half, two or more
    if causes.cause_of(base).rate:  # FFD-B10 to FFD-B13, FFD-B16: the count files only under a share of threads
        threads = c.threads_final or 0
        share = counts["runs"] / threads if threads else 0.0
        counted: dict[str, int | float] = {**counts, "threads_with": counts["runs"], "threads_final": threads,
                                           "share": share}
        enough = threads >= params.value("base_rate.min_threads")
        if met and majority and enough and share < params.value("base_rate.max_share"):
            return Decision(action="file", reason="pattern_met", candidate=c, repo=repo, counts=counts,
                            counted=counted)
        if c.confidence >= params.value("friction.file_confidence"):
            return Decision(action="file", reason="fault", candidate=c, repo=repo, counted=counted)
        if met and majority:
            reason = "base_rate_unknown" if not enough else "base_rate"
            return Decision(action="record", reason=reason, candidate=c, counted=counted)
        reason = "few_answers" if met and len(answers) == 1 else "not_attributed" if met else "below_count"
        return Decision(action="record", reason=reason, candidate=c, counted=counted)
    if met and majority:  # the count files at any confidence
        return Decision(action="file", reason="pattern_met", candidate=c, repo=repo, counts=counts, counted=counts)
    if c.confidence >= params.value("friction.file_confidence"):
        return Decision(action="file", reason="fault", candidate=c, repo=repo, counted=counts)
    if met:
        reason = "few_answers" if len(answers) == 1 else "not_attributed"
        return Decision(action="record", reason=reason, candidate=c, counted=counts)
    return Decision(action="record", reason="below_count", candidate=c, counted=counts)


REDACTED = "redacted"  # LIT-B3: the word shown for a cause detail that holds `@` or is no id


def _noat(v: Any) -> str:
    """LIT-B2: the value as text, or "" (left out) when it holds `@`."""
    text = "" if v is None else str(v)
    return "" if "@" in text else text


def _id(v: Any, names: frozenset[str]) -> str:
    """LRF-B3: the value when the `id` type admits it (the run declares or records the name), else "" (left out)."""
    return str(report_fields.admit("id", v, names) or "")


def _kind(v: Any, kind: str, key: str | None = None) -> str:
    """The value when the type `kind` admits it (an `enum` also when the closed list of `key` holds it), else ""
    (left out)."""
    return str(report_fields.admit(kind, v, allowed=report_sets.closed(key) if key else None) or "")


Gate = report_gate.Collector | None
SECTION_FIGURES = "evi" "dence"  # the section of the figures; its name is spelled apart (IMD-B2 keeps the word out)


def _emit(c: Gate, section: str, field: str, value: Any = None, allowed: Any = None, kind: str | None = None) -> None:
    """LRG-B2: hand the gate the field and the value a writer renders. The gate checks an `id` against its own set of
    names; a writer never names its own value (LRF-B3)."""
    if c is not None:
        if isinstance(value, str) and value in ("", "-"):  # no value, or the engine's own word for "no unit"
            value = None
        if kind is None:
            c.emit(section, field, value, allowed)
        else:
            c.emit(section, field, value, allowed, kind=kind)


def _ds_names(ds: Sequence[Decision]) -> frozenset[str]:
    """What an `id` of a report of these decisions may name: the ticket's declared names, the run's records' names and
    the findings' own (LRF-B3)."""
    from tempergraph.improve import issue_context

    c = ds[0].candidate
    return issue_context.names_of(c.records, c.declared, findings=[d.candidate.finding for d in ds])


def _cand_names(c: Candidate) -> frozenset[str]:
    from tempergraph.improve import issue_context

    return issue_context.names_of(c.records, c.declared, findings=[c.finding])


def _cause_shown(cause: Any, names: frozenset[str] | None = None) -> str:
    """LIT-B3, LRF-B9: the cause as a title, summary or comment shows it: `<code>:redacted` when the detail is not
    admitted by the type its code declares (`causes.cause_of(code).detail`) or the code has no entry; a cause with no
    `:` as it is. With no `names` the text is one already checked (a queued payload): its detail must be a word of the
    `enum` form. The fingerprint and the cause key read the cause as it is."""
    text = "" if cause is None else str(cause)
    code, sep, detail = text.partition(":")
    if not sep:
        return _noat(text)
    if "@" in code:
        return ""
    kind = causes.cause_of(text).detail
    heads = causes.DETAIL_HEADS.get(code)
    if heads is not None:  # PPD-B24: `<head>:<rest>`; `none` is the engine's word, another rest is read by the type
        head, _, rest = detail.partition(":")
        if head not in heads:
            return f"{code}:{REDACTED}"
        ok = rest == "none" or (report_fields.admit("enum", rest) is not None if names is None
                                else report_fields.admit(kind, rest, names) is not None)
        return f"{code}:{head}:{rest if ok else REDACTED}"
    words = causes.DETAIL_WORDS.get(code) if kind == "enum" else None
    tools = report_sets.tool_catalog() if kind == "tool name" else None
    if names is None:
        shown = report_fields.admit("enum", detail, allowed=words if code in causes.CAUSES else None) is not None
    elif code not in causes.CAUSES:
        shown = False  # a code with no entry: its code and the fixed word (LRF-B18)
    else:
        shown = report_fields.admit(kind, detail, names, words if kind == "enum" else tools) is not None
    return f"{code}:{detail if shown else REDACTED}"


def _emit_cause(c: Gate, section: str, shown: str) -> None:
    """The cause as shown: its code, and its detail when it has one (`redacted` is the engine's own word)."""
    code, sep, detail = shown.partition(":")
    _emit(c, section, "cause_code", code)
    heads = causes.DETAIL_HEADS.get(code)
    if sep and heads is not None and detail != REDACTED:  # PPD-B24: two parts, each admitted by a type of its own
        head, _, rest = detail.partition(":")
        _emit(c, section, "cause_detail", head, heads, "enum")
        if rest == "none":
            _emit(c, section, "cause_detail", rest, ("none",), "enum")
        else:
            _emit(c, section, "cause_detail", None if rest == REDACTED else rest)
    elif sep:
        kind = causes.cause_of(shown).detail  # LRF-B9: the detail has the type its code declares
        words = causes.DETAIL_WORDS.get(code) if kind == "enum" else report_sets.tool_catalog() if kind == "tool name" else None
        _emit(c, section, "cause_detail", None if detail == REDACTED else detail, words,
              kind if kind in ("enum", "tool name") else None)


def title(f: Mapping[str, Any], names: frozenset[str] | None = None, collector: Gate = None) -> str:
    """ISS-B7: the cause, not the unit: the issue holds the cause at every unit, listed in its body. LIT-B2, LIT-B3:
    a workflow name the `id` type does not admit is left out and the cause detail is shown as the checked cause."""
    from tempergraph.improve import issue_context

    names = issue_context.finding_names(f) if names is None else names
    workflow = _id(f.get("workflow"), names)
    shown = _cause_shown(f.get("cause"), names)
    if workflow:
        _emit(collector, "title", "workflow", workflow)
    _emit_cause(collector, "title", shown)
    _emit(collector, "title", "prefix", "[loop]")
    head = f"[loop] {workflow}: {shown}" if workflow else f"[loop] {shown}"
    return head[:200 - len(_key_suffix(f, names, None))] + _key_suffix(f, names, collector)


KEY_ID_ROOM = 60  # CID-B8: the characters of ids a title shows before it cuts them


def _key_suffix(f: Mapping[str, Any], names: frozenset[str], collector: Gate) -> str:
    """CID-B8: the key ids that tell the causes of one code apart, as ` (a, b)`; each id the `id` type admits, else `~`
    and 8 characters of its digest; ids that do not fit are cut and the digest of them all ends the list."""
    ids = cause_ids.key_ids(f)
    if not ids:
        return ""
    parts: list[tuple[str, Any]] = []
    for i in ids:
        got = _id(i, names)
        parts.append(("key_id", got) if got else ("key_digest", hashlib.sha256(i.encode()).hexdigest()[:8]))
    shown = [t if k == "key_id" else "~" + t for k, t in parts]
    keep = 0
    while keep < len(shown) and len(", ".join(shown[:keep + 1])) <= KEY_ID_ROOM:
        keep += 1
    kept, fields = shown[:keep], list(parts[:keep])
    if keep < len(shown):
        whole = hashlib.sha256(json.dumps(list(ids)).encode()).hexdigest()[:8]
        kept += [f"+{len(shown) - keep}", whole]
        fields += [("key_more", len(shown) - keep), ("key_digest", whole)]
    for kind, text in fields:
        _emit(collector, "title", kind, text)
    return " (" + ", ".join(kept) + ")"


def _unit(f: Mapping[str, Any], names: frozenset[str] | None = None) -> str:
    """The finding's unit as the loop writes it; "" (left out) when the `id` type does not admit it; "-" for a
    finding that names no unit."""
    from tempergraph.improve import issue_context

    if not f.get("child") and not f.get("unit"):
        return "-"
    names = issue_context.finding_names(f) if names is None else names
    return _id(f"{f['child']}/{f.get('unit') or '-'}" if f.get("child") else str(f.get("unit")), names)


def _units(ds: Sequence[Decision], names: frozenset[str] | None = None) -> list[str]:
    names = _ds_names(ds) if names is None else names
    return [u for u in dict.fromkeys(_unit(x.candidate.finding, names) for x in ds) if u]


def _context(ds: Sequence[Decision]) -> dict[str, Any]:
    from tempergraph.improve import issue_context

    c = ds[0].candidate
    return issue_context.build(c.records, [d.candidate.finding for d in ds], mode=c.mode,
                               judge_executor=c.judge_executor,
                               segment_started=str(c.finding.get("segment_started") or "") or None, facts=c.facts,
                               declared=c.declared, repo=ds[0].repo, own_repository=c.own_repository)


def _other_repository(ds: Sequence[Decision]) -> bool:
    """LRRP-B4: the report goes to a repository other than the run's own; an unknown own repository counts as another."""
    repo, own = ds[0].repo, ds[0].candidate.own_repository
    return not (repo and own and repo.lower() == own.lower())


def _fmt(v: Any) -> str:
    if isinstance(v, list):
        return ", ".join(f"`{x}`" for x in v)
    if isinstance(v, dict):
        return ", ".join(f"`{k}` {x}" for k, x in v.items())
    return f"`{v}`"


ENV_NAMES = (("engine_version", "Engine version (run)"), ("loop_engine_version", "Engine version (loop)"),
             ("workflow_version", "Workflow version"), ("parent_version", "Parent workflow version"), ("executors", "Executor"), ("executor_cli", "Executor CLI"),
             ("models", "Models"), ("aliases", "Model aliases"), ("efforts", "Effort"),
             ("judge_executor", "Loop judge executor"), ("improvement_mode", "Improvement mode"),
             ("python", "Python"), ("os", "OS"), ("os_release", "OS release"), ("arch", "Architecture"))
RUN_NAMES = (("thread", "Run"), ("started", "Segment started (UTC)"), ("exit_code", "Exit code"),
             ("exit_reason", "Exit reason"), ("facts", "What answered the pause"), ("run_cost_usd", "Run cost so far (USD)"),
             ("unit_cost_usd", "Cost of these units' sessions (USD)"), ("attempts", "Attempts per unit"),
             ("request_digest", "Request digest"), ("rerun_of", "Rerun of"), ("machine", "Machine id"))


def _env_rows(ctx: Mapping[str, Any], f: Mapping[str, Any], collector: Gate = None) -> list[str]:
    env = _env_values(ctx, f)
    rows = []
    for k, name in ENV_NAMES:
        if env.get(k) in (None, "", []):
            continue
        rows.append(f"- {name}: {_fmt(env[k])}")
        allowed = report_sets.machine_words() if k in ("os", "arch") else report_sets.closed(k)
        if k == "models":  # LRF-B5: the names an executor reported in this run
            allowed = (ctx.get("closed") or {}).get("models", frozenset())
        for v in env[k] if isinstance(env[k], list) else [env[k]]:
            _emit(collector, "environment", k, v, allowed=allowed)
    return rows + _condition_rows(ctx, collector)


def _setting_part(e: Mapping[str, Any], collector: Gate) -> str:
    """LRC-B2: a differing setting's key, and its value when it is a number, a flag or a word of a closed list."""
    _emit(collector, "environment", "setting_key", e["key"])
    kind, value = e.get("kind"), e.get("value")
    if kind == "flag":
        _emit(collector, "environment", "setting_flag", value)
        return f"`{e['key']}` {'true' if value else 'false'}"
    if kind == "number":
        _emit(collector, "environment", "setting_number", value)
        return f"`{e['key']}` {value}"
    if kind == "word":
        _emit(collector, "environment", "setting_word", value, allowed=e.get("allowed"))
        return f"`{e['key']}` `{value}`"
    return f"`{e['key']}`"


def _condition_rows(ctx: Mapping[str, Any], collector: Gate = None) -> list[str]:
    """LRC-B1 to LRC-B3, LRC-B11: the settings that differ from their default and the workspace mode, each
    `not recorded` where the run log lacks the record and `none` where it holds no differing setting."""
    env = ctx.get("environment") or {}
    got = env.get("settings")
    label = "Settings that differ from the default"
    if isinstance(got, list) and got:
        rows = [f"- {label}: " + ", ".join(_setting_part(e, collector) for e in got)]
        if env.get("settings_left_out"):
            _emit(collector, "environment", "setting_left_out", env["settings_left_out"])
            rows.append(f"- Settings left out: `{env['settings_left_out']}`")
    else:
        rows = [f"- {label}: {got if got == 'none' else 'not recorded'}"]
    mode = env.get("workspace_mode")
    if mode in (report_sets.closed("workspace_mode") or frozenset()):
        _emit(collector, "environment", "workspace_mode", mode, allowed=report_sets.closed("workspace_mode"))
        rows.append(f"- Workspace mode: `{mode}`")
    else:
        rows.append("- Workspace mode: not recorded")
    return rows


def _secs(name: str, field: str, v: Any, collector: Gate) -> str:
    if v is None:
        return f"{name} not recorded"
    _emit(collector, "run", field, v)
    return f"{name} `{v}` s"


def _killed_rows(ctx: Mapping[str, Any], collector: Gate = None) -> list[str]:
    """LRC-B4, LRC-B5, LRC-B11: one row for each killed command of the segment's pause: the seconds given, run, of
    the last finished run and waited, whether another run held the turn, and the declared prefix."""
    rows = []
    for n, e in enumerate((ctx.get("run") or {}).get("killed") or [], 1):
        turn = e.get("overlapped")
        if turn is None:
            held = "not recorded"
        else:
            _emit(collector, "run", "command_turn_held", turn)
            held = f"`{'true' if turn else 'false'}`"
        prefix = e.get("prefix")
        if prefix:
            _emit(collector, "environment", "command_prefix", prefix,
                  allowed=(ctx.get("closed") or {}).get("tools") or frozenset())  # LRF-B22: a declared prefix is granted
        parts = [_secs("given", "command_limit_s", e.get("limit_s"), collector),
                 _secs("ran", "command_ran_s", e.get("elapsed_s"), collector),
                 _secs("last finished run", "command_last_finished_s", e.get("last_finished_s"), collector),
                 _secs("waited", "command_waited_s", e.get("waited_s"), collector),
                 f"another run held the turn {held}",
                 f"prefix `{prefix}`" if prefix else "prefix not recorded"]
        rows.append(f"- Killed command {n}: " + ", ".join(parts))
    return rows


def _env_values(ctx: Mapping[str, Any], f: Mapping[str, Any]) -> dict[str, Any]:
    env = dict(ctx.get("environment") or {})
    own = _kind(f.get("workflow_version"), "version")
    if own:  # the finding's own workflow: a sub-workflow child's version, not its parent's
        if f.get("child") and env.get("workflow_version") not in (None, own):
            env["parent_version"] = env["workflow_version"]
        env["workflow_version"] = own
    cli = _kind(f.get("executor_version"), "version")
    if cli:
        env["executor_cli"] = sorted({*(env.get("executor_cli") or []), cli})
    return env


NO_RUN_RECORD = "No run record was found when the loop ran."


def _emit_facts(c: Gate, line: str) -> None:
    """One `fact_<key>` field for each `key=word` pair of the line that says what answered the pause."""
    for pair in line.split():
        key, _, words = pair.partition("=")
        for w in words.split(","):
            if key == "unit":
                _emit(c, "run", "fact_unit", w)
            else:
                _emit(c, "run", f"fact_{key}")
                if c is not None:
                    c.scan("run", f"fact_{key}", w)


MAX_OTHER_CAUSES = 20  # LRC-B14


def _other_rows(others: Sequence[str] | None, collector: Gate = None) -> list[str]:
    """LRC-B14: the cause keys of the pause's other causes, `none` when there is no other; with `others` None (a
    segment that ended in an exit) no row."""
    if others is None:
        return []
    for k in others:
        _emit(collector, "run", "other_cause_key", k)
    return ["- Other causes of this pause: " + (", ".join(f"`{k}`" for k in others) if others else "none")]


def _run_rows(ctx: Mapping[str, Any], collector: Gate = None, others: Sequence[str] | None = None) -> list[str]:
    """ISS-B11: the `## Run` rows; with none, the one line that says no run record was found."""
    run = ctx.get("run") or {}
    rows = [f"- {name}: {_fmt(run[k])}" for k, name in RUN_NAMES if run.get(k) not in (None, "", {}, [])]
    for k, _ in RUN_NAMES:
        v = run.get(k)
        if v in (None, "", {}, []):
            continue
        if k == "facts":
            _emit_facts(collector, str(v))
        elif k == "attempts":
            for unit, n in v.items():
                _emit(collector, "run", "attempt_unit", unit)
                _emit(collector, "run", "attempt_count", n)
        elif isinstance(v, Mapping):  # a cost kept by kind (`reported`): its numbers are the field's values
            for word, n in v.items():
                _emit(collector, "run", k, n)
                if k == "run_cost_usd":  # LRF-B15: the word of a figure is `reported` or `estimated`
                    _emit(collector, "run", "run_cost_word", str(word), allowed=frozenset({"reported", "estimated"}))
                elif collector is not None:
                    collector.scan("run", k, str(word))
        else:
            _emit(collector, "run", k, v, allowed=report_sets.closed(k) if k == "exit_reason" else None)
    if not rows:
        _emit(collector, "run", "no_run_record", NO_RUN_RECORD)
        return _killed_rows(ctx, collector) + _other_rows(others, collector)
    return rows + _rule_rows(ctx, collector) + _killed_rows(ctx, collector) + _other_rows(others, collector)


def _rule_rows(ctx: Mapping[str, Any], collector: Gate = None) -> list[str]:
    """LRR-B4: the facts the remedy rules read, each `not recorded` where the records hold none (LRF-B17)."""
    facts = ctx.get("rule_facts") or {}
    used, limit = facts.get("loop_budget_used"), facts.get("loop_budget_limit")
    if used is None or limit is None:
        rows = ["- Loop budget: not recorded"]
    else:
        _emit(collector, "run", "loop_budget_used", used)
        _emit(collector, "run", "loop_budget_limit", limit)
        rows = [f"- Loop budget: used `{used}` of `{limit}`"]
    if facts.get("no_failed_id"):  # LRF-B24
        return rows
    failed = list(dict.fromkeys(i for part in facts.get("check_failed") or [] for i in part))
    judged = facts.get("judge_blocked")
    blocked = list(dict.fromkeys(i for part in judged or [] for i in part))
    for i in failed:
        _emit(collector, "run", "check_failed_id", i)
    for i in blocked:
        _emit(collector, "run", "judge_blocked_id", i)
    rows.append("- Failed by a check: " + (", ".join(f"`{i}`" for i in failed) if failed else "not recorded"))
    rows.append("- Blocked by the judge: " + (", ".join(f"`{i}`" for i in blocked) if blocked else "not recorded"))
    if judged and judged[-1]:
        rows.append("- Blocked by the last judgement: " + ", ".join(f"`{i}`" for i in judged[-1]))
    return rows


def _steps(ds: Sequence[Decision], collector: Gate = None) -> list[str]:
    """ISS-B8: what a person runs, on the machine that made the run, to see and repeat it."""
    f = ds[0].candidate.finding
    from tempergraph.improve import issue_context

    names = _ds_names(ds)
    # LRF-B21: the thread by its id, which the finding holds from the engine; never a name a user gave it
    thread = _id(f.get("thread") or "", issue_context.finding_names(f))
    wf = _id(f.get("parent") or f.get("workflow") or "", names)
    unit = _id(f.get("unit") or "", names)
    _emit(collector, "steps", "thread", thread)
    _emit(collector, "steps", "workflow", wf)
    _emit(collector, "steps", "unit", unit)
    _emit(collector, "steps", "text", "On the machine that ran it, in the repository the run worked in: see the run.")
    rows = ["On the machine that ran it (machine id above), in the repository the run worked in:", "",
            f"1. `tempergraph status {thread} --detail" + (f" --unit {unit}`" if unit else "`") + ": the run and the unit.",
            f"2. `tempergraph logs {thread} --kind run`: the run log the excerpt below comes from; "
            "`--kind raw --session <session_key>` shows one session's own output.",
            f"3. `tempergraph rerun {wf} {thread} --from {unit or 'start'} --check`, then without `--check`: the same "
            "request again from this unit."]
    seen_fps: set[str] = set()
    for d in ds:  # LFR-B9: the command that prints the finding's local report, once for each finding listed
        g = d.candidate.finding
        fp = str(g.get("fingerprint") or "")
        if not fp or fp in seen_fps:
            continue
        seen_fps.add(fp)
        t = _id(g.get("thread") or "", issue_context.finding_names(g)) or thread
        _emit(collector, "steps", "fingerprint", fp)
        rows.append(f"{len(rows) - 1}. `tempergraph improve reports show {t} {fp}`: the facts and local text of this "
                    "finding, read-only.")
    rows += ["", "The request, outputs and session logs stay on that machine (under the run's folder in the "
             "repository's `.tempergraph` state root); this issue holds ids, enums, numbers and versions only."]
    return rows


def _log_rows(ctx: Mapping[str, Any], collector: Gate = None) -> list[str]:
    lines = list(ctx.get("log") or [])
    if not lines:
        _emit(collector, "run log", "text", "No run-log records of these units were found when the loop ran.")
        return ["No run-log records of these units were found when the loop ran."]
    if ctx.get("log_left_out"):
        _emit(collector, "run log", "left_out", ctx["log_left_out"])
    _emit(collector, "run log", "record_kind")
    if collector is not None:
        closed = ctx.get("closed") or {}
        for line in lines:  # each line is typed words and numbers; it is read for a credential shape
            collector.scan("run log", "record_kind", str(line))
            for token in str(line).split():  # a model name and a tool name of a line, against the lists of the run
                key, _, value = token.partition("=")
                if key == "model" and value:
                    _emit(collector, "run log", "model", value, allowed=closed.get("models", frozenset()))
                elif key == "unknown_tools" and value:
                    for tool in value.split(","):
                        _emit(collector, "run log", "tool", tool, allowed=closed.get("tools", frozenset()))
    head = [f"{ctx['log_left_out']} records left out, earliest first."] if ctx.get("log_left_out") else []
    return [*head, "```text", *lines, "```"]


QUESTIONS = (("what_happened", "What happened"), ("where", "Where"), ("requirement", "Against which requirement"),
              ("conditions", "Under which conditions"), ("cost", "What it cost"), ("answered", "What answered it"))


ANSWER_FIELDS = ("what_happened_label", "class", "verdict", "where_label", "item", "attempt", "visit",
                 "requirement_label", "criterion", "conditions_label", "engine_version", "workflow_version", "executor",
                 "executor_cli", "model", "cost_label", "run_cost_usd", "unit_cost_usd", "answered_label", "decision",
                 "operator_reason", "feedback_given", "not_recorded")  # the fields of the six lines (LRF-B1)


def _six_lines(ctx: Mapping[str, Any], collector: Gate = None, section: str = "summary") -> list[str]:
    """LRF-B10: the six questions, each on a line of its own in order, answered from the context's typed facts."""
    got = ctx.get("answers") or {}
    if collector is not None:
        labels = {f"{key}_label": label for key, label in QUESTIONS}
        for answer_field in ANSWER_FIELDS:  # the fields of the six lines, in the order the lines hold them
            _emit(collector, section, answer_field,
                  labels.get(answer_field, "") if answer_field.endswith("_label") else None)
        for key, _ in QUESTIONS:  # a line's typed parts are read for a credential shape
            collector.scan(section, f"{key}_label", str(got.get(key) or ""))
        for emitted, value, allowed in ctx.get("answer_emits") or ():  # LRRP-B1 to B5: a declared text, a place, a fixed word
            _emit(collector, section, emitted, value, allowed=allowed)
        for model in (ctx.get("environment") or {}).get("models") or []:  # LRF-B5: a model the run reported
            _emit(collector, section, "model", model, allowed=(ctx.get("closed") or {}).get("models", frozenset()))
        for pair in str((ctx.get("run") or {}).get("facts") or "").split():  # LRF-B4: a decision and its reason
            key, _, words = pair.partition("=")
            if key in ("decision", "operator_reason"):
                for w in (x.partition(":")[0] for x in words.split(",")):
                    if w in (report_sets.closed(key) or ()):  # `not_recorded` is the engine's own word, no value
                        _emit(collector, section, key, w, allowed=report_sets.closed(key))
    return [f"**{label}**: {got.get(key) or 'not recorded'}" for key, label in QUESTIONS]


def _follower_rows(followers: Sequence[Decision], section: str, collector: Gate = None) -> list[str]:
    """OEV-B8: one line for each finding that followed from the report's leading finding: its cause, unit and count, in
    ids, enums and numbers only."""
    rows = []
    for x in followers:
        f = x.candidate.finding
        names = _cand_names(x.candidate)
        shown = _cause_shown(f.get("cause"), names)
        unit = _unit(f, names)
        unit = "" if unit == "-" else unit
        count = int(f.get("count") or 0)
        _emit_cause(collector, section, shown)
        if unit:
            _emit(collector, section, "unit", unit)
        _emit(collector, section, "follower_count", count)
        if not _same_time(f):
            rows.append(f"Followed from this: `{shown}`" + (f" at unit `{unit}`" if unit else "") + f", count {count}.")
            continue
        ids = [t for _, t in _key_texts(f, names)]  # OEV-B18: a failure of its own, with the ids that name it
        for kind, text in _key_texts(f, names):
            _emit(collector, section, kind, text)
        rows.append(f"Failed at the same time: `{shown}`" + (f" with ids {', '.join(f'`{i}`' for i in ids)}" if ids else "")
                    + (f" at unit `{unit}`" if unit else "") + f", count {count}.")
    return rows


def _same_time(f: Mapping[str, Any]) -> bool:
    """OEV-B18: a finding of rank 1 or 2 is a failure of its own, not a consequence of the leading finding."""
    return events.rank(f.get("cause")) <= 2


def _key_texts(f: Mapping[str, Any], names: frozenset[str]) -> list[tuple[str, str]]:
    """The key ids of a finding as the `id` type admits them, else as `~` with 8 characters of a digest."""
    out = []
    for i in cause_ids.key_ids(f):
        got = _id(i, names)
        out.append(("key_id", got) if got else ("key_digest", hashlib.sha256(i.encode()).hexdigest()[:8]))
    return out


def _followed_labels(followers: Sequence[Decision], same_time: bool) -> list[str]:
    """The causes a running comment lists: those that followed, or those that failed at the same time, with ids."""
    out = []
    for x in followers:
        f = x.candidate.finding
        if _same_time(f) != same_time:
            continue
        names = _cand_names(x.candidate)
        ids = [t if k == "key_id" else "~" + t for k, t in _key_texts(f, names)]
        out.append(_cause_shown(f.get("cause"), names) + (f" ({', '.join(ids)})" if ids else ""))
    return out


def _summary(ds: Sequence[Decision], regression_of: int | None, ctx: Mapping[str, Any] | None = None,
             collector: Gate = None, followers: Sequence[Decision] = ()) -> list[str]:
    d = ds[0]
    f = d.candidate.finding
    names = _ds_names(ds)
    units = _units(ds, names)
    workflow = _id(f.get("workflow"), names)
    side = _kind(f.get("side"), "enum", "side")
    klass = _kind(f.get("class"), "enum", "class")
    lens = _kind(d.candidate.lens, "enum", "lens")
    shown = _cause_shown(f.get("cause"), names)
    _emit_cause(collector, "summary", shown)
    _emit(collector, "summary", "class", klass, allowed=report_sets.closed("class"))
    _emit(collector, "summary", "side", side, allowed=report_sets.closed("side"))
    _emit(collector, "summary", "lens", lens, allowed=report_sets.closed("lens"))
    if workflow:
        _emit(collector, "summary", "workflow", workflow)
    for u in units:
        _emit(collector, "summary", "unit", u)
    summary = [f"**Cause** `{shown}` ({klass}, side `{side}`), lens {lens}.",
               (f"**Workflow** `{workflow}`; " if workflow else "") + ("unit " if len(units) == 1 else "units ")
               + ", ".join(f"`{u}`" for u in units) + "."]
    for x in ds:
        category = str(x.candidate.finding.get("review") or "").removeprefix("review:")
        if category and category in x.candidate.review_categories and _unit(x.candidate.finding, names) \
                and _kind(category, "enum", "review_category"):  # SRV-B7: the category code only, never a note
            _emit(collector, "summary", "review_category", category, allowed=report_sets.closed("review_category"))
            summary.append(f"A session review kept `review:{category}` on unit "
                           f"`{_unit(x.candidate.finding, names)}` in this run.")
    if d.candidate.lens == "defect":  # PPD-B26: who wrote the record that led to the filing, as a closed word
        writers = sorted({w for x in ds if (w := _kind(x.candidate.finding.get("writer"), "enum", "writer"))})
        for w in writers:
            _emit(collector, "summary", "writer", w, allowed=report_sets.closed("writer"))
        if writers:
            summary.append("**Recorded by** " + ", ".join(f"`{w}`" for w in writers) + ".")
    child, parent = _id(f.get("child"), names), _id(f.get("parent"), names)
    if child and parent:  # SWF-B9
        _emit(collector, "summary", "parent", parent)
        _emit(collector, "summary", "child", child)
        summary.append(f"**Parent** `{parent}` ran this workflow as its sub-workflow unit `{child}`.")
    if regression_of is not None:
        _emit(collector, "summary", "regression_of", int(regression_of))
        summary.append(f"Possible regression of #{int(regression_of)}: that issue was closed as completed and this "
                       "cause came back. A person decides.")
    return [*summary, *_six_lines(ctx if ctx is not None else _context(ds), collector, "summary"),
            *_follower_rows(followers, "summary", collector)]


_FACT_LABEL = {"failed": "failed", "errors": "error classes", "sessions": "sessions"}
_FACT_TYPE = {"failed": "id", "errors": "enum"}  # the type of the values of each fact (LRF-B1)
_FIGURES = ("changed_read", "changed_total", "prior_overlap")


def _number(v: Any) -> bool:
    return report_fields.admit("number", v) is not None


def _ids(value: Any, names: frozenset[str], kind: str = "id", key: str | None = None) -> list[str]:
    """The values of a list that the type `kind` admits (an `id` only when the run declares or records it; an `enum`
    only when the closed list of `key` holds it)."""
    if not isinstance(value, list | tuple):
        return []
    allowed = report_sets.closed(key) if key else None
    return [str(v) for v in value if isinstance(v, str)
            and report_fields.admit(kind, v, names, allowed) is not None][:20]


def _session_entries(value: Any, names: frozenset[str], collector: Gate = None) -> list[str]:
    """LFF-B6: each session's key and the numbers of its entry; an entry whose key is no admitted id is left out."""
    out: list[str] = []
    for e in value if isinstance(value, list | tuple) else []:
        if not isinstance(e, Mapping):
            continue
        key = e.get("session")
        if not (isinstance(key, str) and key in names and report_fields.admit("id", key, names) is not None):
            continue  # LRF-B21: the session of a map unit is no name (its name holds the item)
        nums = [f"{k} {e[k]}" for k in _FIGURES if _number(e.get(k))]
        _emit(collector, SECTION_FIGURES, "session", key)
        for k in _FIGURES:
            if _number(e.get(k)):
                _emit(collector, SECTION_FIGURES, k, e[k])
        out.append(f"`{key}`" + (" " + ", ".join(nums) if nums else ""))
    return out[:20]


_FACT_FIELD = {"failed": "failed", "errors": "error_class", "sessions": "session"}


def _facts(f: Mapping[str, Any], names: frozenset[str], collector: Gate = None) -> str:
    """LFF-B4 to LFF-B7: the ids that failed, the error classes or the sessions a finding holds, `not recorded` when
    its cause gives that fact and the finding lacks it, and nothing for a cause that gives none."""
    fact = causes.CAUSE_FACTS.get(str(f.get("cause") or "").split(":", 1)[0])
    if fact is None:
        return ""
    if fact == "sessions":
        shown = _session_entries(f.get("sessions"), names, collector)
        if not shown:
            _emit(collector, SECTION_FIGURES, "session")
    else:
        got = _ids(f.get(fact), names, _FACT_TYPE[fact], "error_class" if fact == "errors" else None)
        shown = [f"`{v}`" for v in got]
        values: list[str | None] = [*got] if got else [None]
        for v in values:
            _emit(collector, SECTION_FIGURES, _FACT_FIELD[fact], v,
                  report_sets.closed("error_class") if fact == "errors" else None)
    return f"{_FACT_LABEL[fact]} " + (", ".join(shown) if shown else "not recorded")


def _repeat(f: Mapping[str, Any], collector: Gate = None) -> str:
    """LFF-B12: the repeat class and each signal word with its number; nothing when the finding holds no class."""
    cls = f.get("repeat_class")
    if not (isinstance(cls, str) and _kind(cls, "enum", "repeat_class")):
        return ""
    sig = f.get("signals")
    shown = [(k, n) for k, n in (sig.items() if isinstance(sig, Mapping) else [])
             if isinstance(k, str) and _kind(k, "enum", "signal") and _number(n)][:20]
    _emit(collector, SECTION_FIGURES, "repeat_class", cls, allowed=report_sets.closed("repeat_class"))
    for k, n in shown:
        _emit(collector, SECTION_FIGURES, "signal", k, allowed=report_sets.closed("signal"))
        _emit(collector, SECTION_FIGURES, "signal_count", n)
    words = [f"`{k}` {n}" for k, n in shown]
    return f"repeat class `{cls}`" + (", signals " + ", ".join(words) if words else "")


def _fixed(collector: Gate, field: str, word: str) -> str:
    """A fixed word of the closed list, handed to the gate with `_` and shown with a space (LRF-B17)."""
    _emit(collector, SECTION_FIGURES, field, word, allowed=report_sets.FIXED_WORDS)
    return word.replace("_", " ")


def _number_or_nr(collector: Gate, field: str, v: Any) -> str:
    _emit(collector, SECTION_FIGURES, field, v)
    return str(v) if v is not None else "not recorded"


def _pair_line(p: Mapping[str, Any], collector: Gate = None) -> str:
    """LFF-B14 to LFF-B21: one pair of consecutive judgements as ids, fixed words, statuses, digests and numbers;
    a part its records do not hold reads `not recorded`. No text of the run is in it."""
    section = SECTION_FIGURES
    _emit(collector, section, "unit", p.get("unit"))
    _emit(collector, section, "criterion", p.get("criterion"))
    head = (f"- judgement pair `{p.get('unit')}` attempt {_number_or_nr(collector, 'from_attempt', p.get('from_attempt'))} "
            f"visit {_number_or_nr(collector, 'from_visit', p.get('from_visit'))} to attempt "
            f"{_number_or_nr(collector, 'to_attempt', p.get('to_attempt'))} visit "
            f"{_number_or_nr(collector, 'to_visit', p.get('to_visit'))} on `{p.get('criterion')}`")
    found = p.get("finding")
    finding = f"finding {_fixed(collector, 'finding_comparison', found or 'not_recorded')}"
    if p.get("digest"):
        _emit(collector, section, "finding_digest", p["digest"])
        finding += f", finding digest `{p['digest']}`"
    else:
        finding += f", finding digest {_fixed(collector, 'digest_word', p.get('digest_word') or 'not_recorded')}"
    artifact = f"artifact {_fixed(collector, 'artifact_comparison', p.get('artifact') or 'not_recorded')}"
    changes = p.get("changes")
    if changes is None:
        changed = _fixed(collector, "changed_word", "not_recorded")
    elif not changes:
        changed = _fixed(collector, "changed_word", "none")
    else:
        parts = []
        for cid, a, b in changes:
            _emit(collector, section, "criterion", cid)
            _emit(collector, section, "status_from", a, allowed=report_sets.closed("status_from"))
            _emit(collector, section, "status_to", b, allowed=report_sets.closed("status_to"))
            parts.append(f"`{cid}` {a} to {b}")
        changed = ", ".join(parts)
    if p.get("files") is None:
        files = _fixed(collector, "files_word", "not_recorded")
    else:
        files = _number_or_nr(collector, "files", p["files"])
    marks = p.get("marks")
    if marks is None:
        shown = _fixed(collector, "marks_word", "not_recorded")
    elif not marks:
        shown = _fixed(collector, "marks_word", "none")
    else:
        words = []
        for m in marks:
            if m.startswith("defect_in:"):
                _emit(collector, section, "defect_in", m.partition(":")[2])
                words.append(f"defect_in `{m.partition(':')[2]}`")
            elif m == "defect_in":
                words.append(f"defect_in {_fixed(collector, 'marks_word', 'not_recorded')}")
            else:
                _emit(collector, section, "mark", m, allowed=report_sets.closed("mark"))
                words.append(m.replace("_", " "))
        shown = ", ".join(words)
    if p.get("confidence") is None:
        conf = _fixed(collector, "confidence_word", "not_recorded")
    else:
        conf = _number_or_nr(collector, "confidence", p["confidence"])
    return f"{head}: {finding}; {artifact}; statuses changed {changed}; files {files}; marks {shown}; confidence {conf}."


NR = "not recorded"  # LRC-B11: the words for a fact the records lack
RATE_ROWS = 20  # LRC-B8: the most rate rows one unit shows
COUNTED = frozenset({"runs", "judgements"})  # what a rate row's denominator counts (CRV-B8)


def _size_lines(label: str, got: Mapping[str, Any], collector: Gate) -> list[str]:
    """LRC-B6, LRC-B7, LRC-B11: the characters of each input of the unit's latest attempt, by session, and the values
    over their declared size; `not recorded` where the records hold no `input_chars`, `none` for an empty list."""
    section = SECTION_FIGURES
    inputs, over = got.get("inputs", NR), got.get("over", NR)
    if isinstance(inputs, str):
        shown = inputs
    else:
        parts = []
        for s in inputs:
            keys = s.get("keys")
            if keys is None:
                parts.append(f"{s['session']} {NR}")
            elif not keys:
                parts.append(f"{s['session']} none")
            else:
                for k, n in keys:
                    _emit(collector, section, "input_key", k)
                    _emit(collector, section, "input_chars", n)
                parts.append(f"{s['session']} " + ", ".join(f"`{k}` {n}" for k, n in keys))
        shown = "; ".join(parts)
    lines = [f"- {label}input characters: {shown}"]
    if isinstance(over, str):
        text = over
    else:
        parts = []
        for e in over:
            _emit(collector, section, "input_key", e["key"])
            for field_name, name in (("limit", "over_limit"), ("count", "over_count"), ("refused", "refused_count"),
                                     ("kept", "kept_whole_count")):
                _emit(collector, section, name, e.get(field_name))
            size = e["limit"] if e.get("limit") is not None else NR
            parts.append(f"`{e['key']}` size {size}, went over {e['count']}, refused {e['refused']}, "
                         f"kept whole {e['kept']}")
        text = ", ".join(parts)
    return [*lines, f"- {label}values over their size: {text}"]


def _rate_rows(c: Candidate, f: Mapping[str, Any], cache: dict[Any, Any]) -> list[dict[str, Any]] | None:
    """LRC-B8, LRC-B11: the rows `improve rates` gives for the cluster that holds the finding, read through the same
    functions (`rates.cluster_rows` over one `rates.scan` of the workflow's logs for the filing); None when the state
    root or the workflow is unknown, no cluster holds the finding, the cluster names no unit, the workflow has no
    current version or a log cannot be read."""
    from tempergraph.improve import proposals as prp
    from tempergraph.improve import rates

    wf = str(f.get("workflow") or "")
    if c.rates_root is None or not wf:
        return None
    try:
        if ("clusters", wf) not in cache:
            if "reads" not in cache:  # IMD-B36: the pass's holder rides in the cache
                from tempergraph.improve.loop_reads import Reads

                cache["reads"] = Reads(Path(c.rates_root))
            cache[("clusters", wf)] = prp.clusters(Path(c.rates_root), wf, reads=cache["reads"])
        fp = str(f.get("fingerprint") or "")
        cluster = next((x for x in cache[("clusters", wf)] if fp in x["findings"]), None)
        current = rates.current_version(c.rates_spec) if c.rates_spec is not None else c.rates_version
        if cluster is None or not cluster.get("unit") or current is None:
            return None
        if ("runs", wf) not in cache:
            cache[("runs", wf)] = rates.scan(Path(c.rates_root), wf)
        return rates.cluster_rows(cache[("runs", wf)], cluster, current)
    except Exception:  # noqa: BLE001 - a block that cannot be read holds no report back (LRC-B12)
        return None


def _rate_lines(label: str, rows: Sequence[Mapping[str, Any]] | None, collector: Gate) -> list[str]:
    """LRC-B8 to LRC-B10: one line for each of the last `RATE_ROWS` rows: the text of the verb's row (version, `n of d`
    and what is counted, the rate only for a version of enough runs), the engine versions, and the times, to the
    second, of the first and last run of the version, never a thread."""
    from tempergraph.improve import rates

    if not rows:
        return [f"- {label}rate: {NR}"]
    section = SECTION_FIGURES
    lines = []
    for row in list(rows)[-RATE_ROWS:]:
        version = _kind(row.get("version"), "version")
        _emit(collector, section, "rate_workflow_version", version or None)
        text = rates.row_text(row if version else {**row, "version": f"version {NR}"})
        for name, key in (("rate_occurrences", "occurrences"), ("rate_denominator", "denominator"), ("rate_runs", "runs")):
            _emit(collector, section, name, row.get(key))
        _emit(collector, section, "rate_counted", row.get("per"), allowed=COUNTED)
        engines = [e for e in (_kind(e, "version") for e in row.get("engine_versions") or ()) if e]
        for e in engines:
            _emit(collector, section, "rate_engine_version", e)
        tail = ""
        if engines:
            tail += "; engines " + ", ".join(f"`{e}`" for e in engines)
        elif row.get("runs"):
            tail += f"; engines {NR}"
        first, last = row.get("first_run"), row.get("last_run")
        if first and last:
            times = [_kind(str((r or {}).get("ended_at") or "")[:19], "time") for r in (first, last)]
            for name, t in zip(("rate_first", "rate_last"), times, strict=True):
                _emit(collector, section, name, t or None)
            tail += "; first " + (f"`{times[0]}`" if times[0] else NR) + ", last " + (f"`{times[1]}`" if times[1] else NR)
        lines.append(f"- {label}rate {text}{tail}")
    return lines


def _figures(ds: Sequence[Decision], collector: Gate = None, ctx: Mapping[str, Any] | None = None) -> list[str]:
    section = SECTION_FIGURES
    rows = []
    names = _ds_names(ds)
    cache: dict[Any, Any] = {}
    for x in ds:
        f = x.candidate.finding
        unit = _unit(f, names)
        _emit(collector, section, "unit", unit)
        count =f.get("count") if _number(f.get("count")) else "not recorded"
        _emit(collector, section, "count", f.get("count") if _number(f.get("count")) else None)
        fingerprint = _kind(f.get("fingerprint"), "digest")
        _emit(collector, section, "fingerprint", fingerprint)
        row = (f"- `{unit}`: " if unit else "- ") + \
            f"count {count}, fingerprint `{fingerprint or 'not recorded'}`"
        repeat = _repeat(f, collector)
        if repeat:
            row += "; " + repeat
        facts = _facts(f, names, collector)
        if facts:
            row += "; " + facts
        shown = {k: v for k, v in x.counts.items() if _kind(k, "enum", "pattern") and _number(v)}
        if shown:
            row += "; pattern " + ", ".join(f"{k} {v}" for k, v in sorted(shown.items()))
            for k, v in sorted(shown.items()):
                _emit(collector, section, "pattern", k, allowed=report_sets.closed("pattern"))
                _emit(collector, section, "pattern_count", v)
        row += _corroboration(f, names, collector)  # LCR-B5, SRV-B28, ALN-B34: ids, enums and numbers, through the gate
        rows.append(row + ".")
        if unit:  # LRC-B6 to LRC-B8: a unit the `id` type refuses is not shown; a finding with no unit has no label
            label = f"`{unit}` " if unit != "-" else ""
            rows += _size_lines(label, ((ctx or {}).get("sizes") or {}).get(unit) or {}, collector)
            rows += _rate_lines(label, _rate_rows(x.candidate, f, cache), collector)
    rows += [_pair_line(p, collector) for p in (ctx or {}).get("pairs") or ()]  # LFF-B14: the latest 20 pairs
    return rows


_FIGURE_BASES = report_sets.FIGURE_BASES


def _figure_pairs(v: Any, names: frozenset[str]) -> list[tuple[str, str, Any]]:
    """LCR-B5: the (name, arm, number) of each figure of a cost rule; a name is a word of the closed list, an arm an
    `id` the run declares or records; a figure whose name is not so admitted is left out."""
    if not isinstance(v, Mapping):
        return []
    out: list[tuple[str, str, Any]] = []
    for k, n in sorted(v.items(), key=lambda kv: str(kv[0])):
        base, _, arm = str(k).partition(".")
        if base in _FIGURE_BASES and _number(n) and (not arm or _id(arm, names)):
            out.append((base, arm, n))
    return out[:30]


def _corroboration(f: Mapping[str, Any], names: frozenset[str], collector: Gate = None) -> str:
    """The figures of a cost rule, the runs that kept a review category and what corroborated an artifact
    observation, each value through the type its field declares (LRF-B1, LRF-B3, LRF-B4)."""
    row = ""
    shown = _figure_pairs(f.get("figures"), names)
    for base, arm, n in shown:
        _emit(collector, SECTION_FIGURES, "figure", base, allowed=_FIGURE_BASES)
        if arm:
            _emit(collector, SECTION_FIGURES, "figure_arm", arm)
        _emit(collector, SECTION_FIGURES, "figure_value", n)
    if shown:
        row += "; figures " + ", ".join(f"`{b}{'.' + a if a else ''}` {n}" for b, a, n in shown)
    if not causes.CAUSE_FACTS.get(str(f.get("cause") or "").split(":", 1)[0]):
        for label, fname in (("runs", "run"), ("sessions", "session")):
            got = sorted(_ids(f.get(label), names))  # an id only when the run declares or records it (LRF-B3)
            for r in got:
                _emit(collector, SECTION_FIGURES, fname, r)
            if got:
                row += f"; {label} " + ", ".join(f"`{r}`" for r in got)
    by = f.get("corroborated_by")
    if isinstance(by, str) and _kind(by, "enum", "corroborated_by"):
        _emit(collector, SECTION_FIGURES, "corroborated_by", by, allowed=report_sets.closed("corroborated_by"))
        row += f"; corroborated by `{by}`"
    return row


def _counts(v: Any, kind: str, names: frozenset[str], key: str | None = None) -> str:
    """The keys of a map of counts through the type `kind` and the closed list of `key` (`not given` is the engine's
    own word), each with its number."""
    if not isinstance(v, Mapping):
        return ""
    allowed = report_sets.closed(key) if key else None
    return ", ".join(f"`{k}` {n}" for k, n in sorted(v.items(), key=lambda kv: str(kv[0]))
                     if (report_fields.admit(kind, str(k), names, allowed) is not None or k == "not given")
                     and _number(n))


def _answered(ds: Sequence[Decision], collector: Gate = None) -> list[str]:
    """ISS-B19: one line for each unit of what was answered: ids, enums and numbers only."""
    section = "what was answered"
    rows = []
    names = _ds_names(ds)
    for x in ds:
        f = x.candidate.finding
        unit = _unit(f, names)
        _emit(collector, section, "unit", unit)
        parts = []
        for label, key, kind, fname in (("decisions", "decisions", "enum", "decision"),
                                        ("reasons", "reasons", "enum", "reason"),
                                        ("criteria", "criteria", "id", "criterion")):
            text = _counts(f.get(key), kind, names, key if kind == "enum" else None)
            if text:
                parts.append(f"{label} {text}")
                for k, _n in (f.get(key) or {}).items():
                    if f"`{k}`" in text:
                        # `not given` is the engine's own word for no answer: written, with no run value to read
                        _emit(collector, section, fname, None if k == "not given" else str(k),
                              report_sets.closed(key) if kind == "enum" else None)
        for label, key in (("items", "items"), ("median wait (s)", "wait_s_median")):
            v = f.get(key)
            if _number(v):
                parts.append(f"{label} {v}")
                _emit(collector, section, key, v)
        from_unit = f.get("from_unit")
        if isinstance(from_unit, str) and _id(from_unit, names):
            _emit(collector, section, "from_unit", from_unit)
            parts.append(f"from unit `{from_unit}`")
        if x.counts:
            _emit(collector, section, "runs", x.counts.get("runs", 0))
            parts.append("runs " + str(x.counts.get("runs", 0)))
        rows.append((f"- `{unit}`: " if unit else "- ") + ("; ".join(parts) or "nothing recorded") + ".")
    return rows


CLOSING = "An issue is evidence, not an order: a person decides (SIL-B8)."


def body(d: Decision | Sequence[Decision], regression_of: int | None = None,
         related: Sequence[Mapping[str, Any]] = (), collector: Gate = None, *, others: Sequence[str] | None = None,
         followers: Sequence[Decision] = (), unread: Sequence[str] = (), related_max: int | None = None) -> str:
    """ISS-B2: the hidden lines, then Summary, Environment, Run, Steps to reproduce, Run log, Evidence, Fingerprint
    and Suggested remedy; ISS-B4: a closed issue the finding may be a regression of is named in the Summary; ISS-B7:
    one body for every unit of the cause in this filing. With a `collector` each field written is handed to the gate
    (LRG-B2)."""
    ds = [d] if isinstance(d, Decision) else list(d)
    f = ds[0].candidate.finding
    ctx = _context(ds)
    fps = list(dict.fromkeys(str(x.candidate.finding.get("fingerprint")) for x in ds))
    key = cause_key(f)
    _emit(collector, "summary", "first_line", first_line())
    for fp in fps:
        _emit(collector, "summary", "hidden_fingerprint", fp)
    _emit(collector, "summary", "hidden_cause_key", key)
    hidden = [_marker_line(fps[0]), _cause_line(key), *(_marker_line(fp) for fp in fps[1:])]
    summary = _summary(ds, regression_of, ctx, collector, followers)
    for r in (related if related_max is None else related[:related_max]):  # PBD-B7: a reference, a source kind and field names, no word of a source
        ref = str(r["ref"])
        if ref.startswith("#"):
            _emit(collector, "summary", "related_issue", int(ref[1:]))
        else:
            _emit(collector, "summary", "related_proposal", ref)
        _emit(collector, "summary", "related_source", str(r["source"]))
        for name in r["fields"]:
            _emit(collector, "summary", "related_field", str(name))
    for name in unread:  # PBD-B14
        _emit(collector, "summary", "related_unread", name)
    env = _env_rows(ctx, f, collector)
    run = _run_rows(ctx, collector, others)
    steps = _steps(ds, collector)
    log = _log_rows(ctx, collector)
    figures = _figures(ds, collector, ctx)
    answered = (["## What was answered", *_answered(ds, collector), ""]
                if str(f.get("cause") or "").split(":", 1)[0] in ANSWER_SECTION_CAUSES else [])
    for fp in fps:
        _emit(collector, "fingerprint", "fingerprint", fp)
    _emit(collector, "fingerprint", "cause_key", key)
    rule_facts = {**(ctx.get("rule_facts") or {}), "figures": f.get("figures")}  # LRR-B8: a cost rule reads the figures
    rule = remedy_rules.choose(f.get("cause"), rule_facts, (ctx.get("run") or {}).get("killed"))
    remedy = remedy_rules.line(rule)  # LRR-B1: a rule's line or the not-determined words, never the cause's sentence
    _emit(collector, "remedy", "remedy", rule.words if rule else remedy_rules.NOT_DETERMINED)
    if rule is not None:
        _emit(collector, "remedy", "rule_id", rule.id)
        for name in rule.fields:
            _emit(collector, "remedy", "rule_field", name)
    _emit(collector, "remedy", "closing", CLOSING)
    rows = [first_line(), *hidden, "", "## Summary", *summary, "",
            *([*lines, ""] if (lines := prebinding.related_lines(related, unread, related_max)) else []),  # PBD-B7, PBD-B14
            "## Environment", *env, "",
            "## Run", *(run or ["- " + NO_RUN_RECORD]), "",
            "## Steps to reproduce", *steps, "", "## Run log", *log, "", "## Evidence",
            *figures, "", *answered,
            "## Fingerprint", *(f"`{fp}`" for fp in fps), f"Cause key `{key}`.", "",
            "## Suggested remedy", remedy, "", CLOSING]
    return "\n".join(rows)


def unavailable(d: Decision) -> Decision:
    """HLF-B11: the decision of a finding the hold could not be applied to. A decision that does not file stays; so does
    an outcome-lens engine fault (HLF-B2); any other filing decision is recorded `hold_unavailable`, with no `runs`."""
    if d.action != "file":
        return d
    f = d.candidate.finding
    if d.candidate.lens == "outcome" and f.get("class") == "fault" and f.get("side") == "engine":
        return d
    return Decision(action="record", reason="hold_unavailable", candidate=d.candidate, repo=d.repo,
                    counts=d.counts, counted={k: v for k, v in d.counted.items() if k != "runs"})


def _recorded_comment(host: Any, repo: str, number: int, comment_id: int) -> tuple[dict[str, Any] | None, bool]:
    """SAC-B8: the comment of this id among the issue's comments, None when it is not there; the flag says they could
    not be read."""
    try:
        comments = host.issue_comments(repo, number)
    except CodeHostError:
        return None, True
    return next((c for c in comments if int(c.get("id") or 0) == comment_id), None), False


def _held_text(host: Any, sent: Mapping[str, Any]) -> str:
    """SAC-B12: the text of a comment as the host returned it for the create or the edit, else the text that was sent."""
    got = getattr(host, "returned_text", None)
    return got if isinstance(got, str) else str(sent.get("body") or "")


def _note_delivered(p: Mapping[str, Any], host: Any, url: str, outbox: Outbox, sent: Mapping[str, Any] | None = None) -> None:
    """SAC-B7: a delivered seen-again comment or edit of the loop's own is recorded; any other entry is recorded as
    nothing. A host that cannot say a created comment's id records nothing, so that comment is foreign."""
    s = p.get("seen_again")
    if p.get("op") not in ("comment", "edit_comment") or not isinstance(s, Mapping):
        return
    if p["op"] == "edit_comment":
        cid = int(p.get("comment_id") or 0)
    else:
        reader = getattr(host, "comment_id", None)
        try:
            cid = int(reader(url)) if callable(reader) else 0
        except (CodeHostError, ValueError, TypeError):
            cid = 0
    if cid:
        running_comment.write(outbox.path.parent, str(p["repo"]), int(p["number"]), cid, s,
                              _held_text(host, sent or p))  # SAC-B12: the digest of the text the host holds


def _sighting(ds: Sequence[Decision], collector: Gate = None, *, others: Sequence[str] | None = None,
              now: datetime | None = None, via: str | None = None, source: int | None = None,
              followers: Sequence[Decision] = ()) -> dict[str, Any]:
    """SIL-B2, ISS-B7, SAC-B1 to SAC-B3: one report as its running comment counts it: what was seen (cause, units,
    versions, time), which of a named duplicate (`via` `duplicate`) or a bind line (`bind`) sent it, and the context of
    this sighting (ISS-B8 to ISS-B10)."""
    f = ds[0].candidate.finding
    ctx = _context(ds)
    names = _ds_names(ds)
    unit_names = _units(ds, names)
    fps = list(dict.fromkeys(str(x.candidate.finding.get("fingerprint")) for x in ds))
    _emit(collector, "comment", "first_line", first_line())
    for fp in fps:
        _emit(collector, "comment", "marker", fp)
    shown = _cause_shown(f.get("cause"), names)
    _emit_cause(collector, "comment", shown)
    for u in unit_names:
        _emit(collector, "comment", "unit", u)
    six = _six_lines(ctx, collector, "comment")
    following = _follower_rows(followers, "comment", collector)
    rows = [*six, *following, "", "## Environment", *_env_rows(ctx, f, collector), "",
            "## Run", *(_run_rows(ctx, collector, others) or ["- " + NO_RUN_RECORD]), "",
            "## Steps to reproduce", *_steps(ds, collector), "", "## Run log", *_log_rows(ctx, collector), "",
            "## Evidence", *_figures(ds, collector, ctx)]
    seen = [_env_values(ctx, x.candidate.finding) for x in ds]
    return {"cause_key": cause_key(f), "cause": shown, "workflow": _id(f.get("workflow"), names), "units": unit_names,
            "engine_versions": [v for e in seen if (v := _kind(e.get("engine_version"), "version"))],
            "workflow_versions": [v for e in seen if (v := _kind(e.get("workflow_version"), "version"))],
            "at": now.astimezone(UTC).isoformat(timespec="seconds") if now else "", "markers": fps, "via": via,
            "source": source, "context": "\n".join(rows),
            "followed": _followed_labels(followers, False), "failed_with": _followed_labels(followers, True)}


def comment_body(ds: Sequence[Decision], collector: Gate = None, *, others: Sequence[str] | None = None) -> str:
    """The running comment of a first sighting (SAC-B1) with no time: what a create carries (ISS-B16)."""
    sighting = _sighting(ds, collector, others=others)
    return running_comment.render(running_comment.merge([], sighting), sighting)


def _names(value: Any) -> list[str] | None:
    """A declared label list, or none when it is not a non-empty list of names (ISS-B1)."""
    if isinstance(value, list | tuple) and value and all(isinstance(v, str) and v.strip() for v in value):
        kept = [v.strip() for v in value if report_fields.admit("package text", v.strip()) is not None]  # LRF-B7
        return kept or None
    return None


def _labels(f: Mapping[str, Any], declared: Any = None, collector: Gate = None) -> list[str]:
    """ISS-B1: the list of `issue_labels` (a workflow's declared labels are `package text`; the workflow's for its own
    workflow-side finding, the child's for a child's, else the default, which is the engine's own `engine text`),
    `tempergraph-loop` when it omits it, and the side label."""
    side = _kind(f.get("side"), "enum", "side")
    base: list[str] | None = None
    if side == "workflow":
        base = _names(f.get("issue_labels")) if f.get("child") else _names(declared)
    out: list[str] = []
    for name in [*(base or DEFAULT_LABELS), LOOP_LABEL, MACHINE_LABEL, side if side.startswith("executor:") else f"side:{side}"]:
        if name not in out:
            out.append(name)
    if collector is not None:
        for name in out:
            if base and name in base:
                continue
            if name != (side if side.startswith("executor:") else f"side:{side}"):
                _emit(collector, "labels", "engine_label", name)
        for name in base or []:
            _emit(collector, "labels", "declared_label", name)
        _emit(collector, "labels", "side", side, allowed=report_sets.closed("side"))
    return out


@dataclass(kw_only=True)
class Outbox:
    """Payloads a code host did not take, redelivered by the next filing (SIL-B19, SIL-B20)."""

    path: Path

    @classmethod
    def at(cls, root: Path) -> Outbox:
        return cls(path=root / "filing-outbox.jsonl")  # LOS-B7, LOS-B8, LOS-B9

    def add(self, payload: Mapping[str, Any]) -> None:
        """ISS-B18: the entry keeps the time it was first queued; an entry put back keeps the one it holds."""
        entry = dict(payload)
        if not entry.get("queued_at"):
            entry["queued_at"] = datetime.now(UTC).isoformat(timespec="seconds")
        self.path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        with open(self.path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry) + "\n")

    def take(self) -> list[dict[str, Any]]:
        try:
            lines = self.path.read_text(encoding="utf-8").splitlines()
        except OSError:
            return []
        self.path.unlink(missing_ok=True)
        return [json.loads(ln) for ln in lines if ln.strip()]

    def entries(self) -> list[dict[str, Any]]:
        """CLI-B21: the payloads in file order; none when the file is absent, an unreadable line is skipped, and
        nothing is written or removed."""
        try:
            lines = self.path.read_text(encoding="utf-8").splitlines()
        except OSError:
            return []
        out: list[dict[str, Any]] = []
        for ln in lines:
            try:
                got = json.loads(ln)
            except ValueError:
                continue
            if isinstance(got, dict):
                out.append(got)
        return out

    def remove(self, fingerprint: str | None = None) -> int:
        """CLI-B22: remove every entry (no fingerprint) or those of `fingerprint`; returns the number removed."""
        try:
            lines = [ln for ln in self.path.read_text(encoding="utf-8").splitlines() if ln.strip()]
        except OSError:
            return 0
        if fingerprint is None:
            self.path.unlink(missing_ok=True)
            return len(lines)
        keep: list[str] = []
        for ln in lines:
            try:
                got = json.loads(ln)
            except ValueError:
                got = None
            if isinstance(got, dict) and got.get("fingerprint") == fingerprint:
                continue
            keep.append(ln)
        if len(keep) != len(lines):
            self.path.write_text("".join(ln + "\n" for ln in keep), encoding="utf-8")
        return len(lines) - len(keep)


def _deliver(host: CodeHost, p: Mapping[str, Any]) -> str:
    if p["op"] == "comment":
        return host.comment(p["repo"], int(p["number"]), p["body"])
    if p["op"] == "edit_comment":  # SAC-B2: an edit, never turned into a comment (SAC-B5)
        host.edit_comment(p["repo"], int(p["number"]), int(p["comment_id"]), p["body"])
        return ""
    if p["op"] == "reopen":  # PRP-B29: a regression's reopen the host could not take
        host.reopen(p["repo"], int(p["number"]))
        return ""
    return host.create(p["repo"], p["title"], p["body"], list(p.get("labels") or []))


def _closed_at(issue: Mapping[str, Any]) -> datetime:
    try:
        at = datetime.fromisoformat(str(issue.get("closed_at") or "").replace("Z", "+00:00"))
    except ValueError:
        return datetime.min.replace(tzinfo=UTC)  # an unreadable time sorts oldest and never mutes
    return at if at.tzinfo else at.replace(tzinfo=UTC)


def _holds(issue: Mapping[str, Any], lines: Sequence[str]) -> bool:
    got = str(issue.get("body") or "").splitlines()
    return any(ln in got for ln in lines)


def _read(host: CodeHost, repo: str, state: str) -> tuple[list[dict[str, Any]] | None, bool]:
    """ISS-B9: the repository's loop issues in `state`, read with one retry; the flag says the read failed twice."""
    for attempt in (1, 2):
        try:
            return list(host.loop_issues(repo, state)), False
        except CodeHostError:
            if attempt == 2:
                return None, True
    return None, True


def _created_on(issue: Mapping[str, Any], day: Any) -> bool:
    try:
        at = datetime.fromisoformat(str(issue.get("created_at") or "").replace("Z", "+00:00"))
    except ValueError:
        return False  # no or an unreadable creation time never counts
    return (at if at.tzinfo else at.replace(tzinfo=UTC)).astimezone(UTC).date() == day


def _day_count(opened: Sequence[Mapping[str, Any]], closed: Sequence[Mapping[str, Any]], now: datetime) -> int:
    """ICAP-B4: the loop issues of both lists created on the UTC day of `now`."""
    day = now.astimezone(UTC).date()
    return sum(1 for i in [*opened, *closed] if _created_on(i, day))


Listed = dict[tuple[str, str], tuple[list[dict[str, Any]] | None, bool]]


def _count_today(host: CodeHost, repo: str, listed: Listed, now: datetime) -> int | None:
    """ICAP-B3, ICAP-B7: the repository's day count from the open and closed lists (read once each, cached in
    `listed`); None when either list failed twice. An open list that failed is not followed by a closed read."""
    if (repo, "open") not in listed:
        listed[(repo, "open")] = _read(host, repo, "open")
    opened, failed = listed[(repo, "open")]
    if failed:
        return None
    if (repo, "closed") not in listed:
        listed[(repo, "closed")] = _read(host, repo, "closed")
    closed, cfailed = listed[(repo, "closed")]
    if cfailed:
        return None
    return _day_count(opened or [], closed or [], now)


def _today(host: CodeHost, repo: str, listed: Listed, now: datetime, counts: dict[str, int]) -> int | None:
    """ICAP-B3: the repository's day count for this call. It is read once from the lists and kept in `counts`, raised
    by one for each create the call sends; a list read again later (after a reopen) already holds this call's creates,
    so the count is never taken from it a second time. None when the count cannot be read."""
    if repo not in counts:
        counted = _count_today(host, repo, listed, now)
        if counted is None:
            return None
        counts[repo] = counted
    return counts[repo]


def _keep_for_cap(p: Mapping[str, Any], outbox: Outbox, results: list[dict[str, Any]], issue_cap: int,
                  day_count: int | None, fingerprint: Any) -> None:
    """ICAP-B5, ICAP-B6: the create goes to the outbox with its first queue time and the mark; one `capped` result."""
    outbox.add({**_unmarked(p), "capped": True})
    results.append({"op": "capped", "repo": p.get("repo"), "fingerprint": fingerprint, "title": p.get("title"),
                    "issue_cap": issue_cap,
                    **({"day_count": day_count} if day_count is not None else {"note": "count_unreadable"})})


def _unread(listed: Listed, repo: str) -> str | None:
    """ICAP-B21: which of the repository's lists failed twice in this call, `open` or `closed`; None when neither."""
    for state in ("open", "closed"):
        if listed.get((repo, state), (None, False))[1]:
            return state
    return None


def _keep_unread(p: Mapping[str, Any], outbox: Outbox, results: list[dict[str, Any]], unread: str,
                 fingerprint: Any) -> None:
    """ICAP-B21, LFS-B18: with no cap, a create whose cause cannot be matched against the repository's issues (a
    list that failed twice) is not sent: it goes to the outbox with its first queue time and the mark
    `list_unreadable`, never `capped`, and leaves one `list_unreadable` result that names the list."""
    outbox.add({**_unmarked(p), "list_unreadable": True})
    results.append({"op": "list_unreadable", "repo": p.get("repo"), "fingerprint": fingerprint,
                    "title": p.get("title"), "list": unread})


_CATCH_ALL = causes.CATCH_ALL
_NAMED = {cause: base for base, cause in _CATCH_ALL.items()}


def _companions(f: Mapping[str, Any], issues: Sequence[Mapping[str, Any]] = ()) -> list[tuple[str, str, str]]:
    """JFF-B13: the (fingerprint line, cause key, key without ids) of the cause that shares this one's issue: of a
    named judge fault finding, the catch-all of its pause reason whose key id is the named criterion or that has none;
    of a catch-all that names one criterion, the named cause of it; of a catch-all with no key id, each named cause
    that one of `issues` shows beside its fingerprint line at this unit. Empty for any other finding."""
    cause_ = str(f.get("cause") or "")
    base, _, detail = cause_.partition(":")
    side, workflow, unit = f.get("side"), f.get("workflow"), f.get("unit")

    def companion(o: Mapping[str, Any]) -> tuple[str, str, str]:
        other = {"side": side, "workflow": workflow, **o}
        fp = hashlib.sha256(f"{side}|{workflow}|{o['cause']}|{unit}".encode()).hexdigest()[:16]
        return _marker_line(fp), cause_key(other), cause_ids.plain_key(other)

    if base in _CATCH_ALL and detail:
        return [companion({"cause": _CATCH_ALL[base], "named": [detail]})]
    if cause_ not in _NAMED:
        return []
    named = f.get("named") or ()
    if len(named) == 1:
        return [companion({"cause": f"{_NAMED[cause_]}:{cid}"}) for cid in named]
    if cause_ids.key_ids(f):
        return []
    shown = re.compile(rf"`({re.escape(_NAMED[cause_])}:[^`\s]+)`")
    out = []
    for issue in issues:
        for other_cause in dict.fromkeys(shown.findall(str(issue.get("body") or ""))):
            got = companion({"cause": other_cause})
            if _holds(issue, [got[0]]):
                out.append(got)
    return out


def _match_open(issues: Sequence[Mapping[str, Any]], fps: Sequence[str], key: str, plain: str,
                companions: Sequence[tuple[str, str, str]] = ()) -> Mapping[str, Any] | None:
    """SIL-B2, ISS-B7, CID-B3, JFF-B13: the oldest open issue of the first tier of `cause_ids.match`."""
    order = sorted(issues, key=lambda i: int(i.get("number") or 0))
    got = cause_ids.match(order, [_marker_line(fp) for fp in fps], key, plain, companions)
    return got[0] if got else None


def _entry_pair(p: Mapping[str, Any]) -> tuple[str, str]:
    """OVL-B1: the (repository, cause key) of a waiting create, read from its cause line."""
    line = next((ln for ln in str(p.get("body") or "").splitlines()
                 if ln.startswith("<!-- tempergraph:cause=") and ln.endswith(" -->")), "")
    return str(p.get("repo")), line[len("<!-- tempergraph:cause="):-len(" -->")]


def _expired(p: Mapping[str, Any], now: datetime) -> bool:
    """ISS-B18: first queued more than `outbox.max_age_days` before `now`; no or an unreadable time never expires."""
    try:
        at = datetime.fromisoformat(str(p.get("queued_at")).replace("Z", "+00:00"))
    except ValueError:
        return False
    at = at if at.tzinfo else at.replace(tzinfo=UTC)
    return now - at > timedelta(days=float(params.value("outbox.max_age_days")))


def _queue_order(p: Mapping[str, Any]) -> tuple[int, datetime]:
    """ICAP-B8: the order waiting entries are decided in: by first queue time, an entry with none or an unreadable
    time after every entry with one (a stable sort keeps file order among equals)."""
    try:
        at = datetime.fromisoformat(str(p.get("queued_at")).replace("Z", "+00:00"))
    except ValueError:
        return 1, datetime.min.replace(tzinfo=UTC)
    return 0, at if at.tzinfo else at.replace(tzinfo=UTC)


def _queued_sighting(p: Mapping[str, Any], queued_title: str) -> dict[str, Any]:
    """The sighting a waiting create holds. Workflow, cause and units come from its fields, else from its title (as
    queued) and `Seen again` line; every value of them passes the checks of LIT-B2 and LIT-B3."""
    comment = str(p.get("comment") or "")
    m = re.match(r"\[loop\] (.*?): (.*)$", queued_title)
    units = p.get("units")
    if not isinstance(units, list):
        seen = re.search(r"\*\*Seen again\*\*: .*? at (.*)\.$", comment, re.MULTILINE)
        units = re.findall(r"`([^`]+)`", seen.group(1)) if seen else []
    got = p.get("sighting")
    if not isinstance(got, Mapping):  # an entry queued before it held one
        hidden = [ln for ln in str(p.get("body") or "").splitlines() if ln.endswith(" -->")]
        got = {"cause_key": next((ln[len(cause_ids.LINE):-len(" -->")] for ln in hidden
                                  if ln.startswith(cause_ids.LINE)), ""),
               "markers": [ln[len("<!-- tempergraph:fp="):-len(" -->")] for ln in hidden
                           if ln.startswith("<!-- tempergraph:fp=")],
               "at": str(p.get("queued_at") or ""), "context": running_comment.context_of(comment)}
    return {**got, "workflow": _noat(p.get("workflow") or (m.group(1) if m else "")),
            "cause": _cause_shown(p.get("cause") or (m.group(2) if m else "")),
            "units": [u for u in (_noat(u) for u in units) if u]}


def _send_sighting(p: Mapping[str, Any], sighting: Mapping[str, Any], number: int, host: CodeHost, outbox: Outbox,
                   results: list[dict[str, Any]], confirmation: str | None,
                   pending: Sequence[Mapping[str, Any]]) -> None:
    """ISS-B16, BND-B11: a waiting create that meets an open issue is counted on its running comment (SAC-B1, SAC-B2);
    the entry goes back when the comment cannot be read or written."""
    repo = str(p.get("repo"))
    root = outbox.path.parent
    rec = running_comment.record(root, repo, number)
    carrying = None
    if rec is not None:
        carrying, unread = _recorded_comment(host, repo, number, rec["comment_id"])
        if unread:
            outbox.add(_unmarked(p))
            return
        if carrying is None:
            rec = None
        elif not running_comment.is_own(rec, carrying):
            carrying = None  # SAC-B12: a person's now; the count goes on in a new comment
    held = running_comment.waiting([*outbox.entries(), *pending], repo, number)
    state = running_comment.merge([*([rec] if rec else []), *held], sighting)
    c = {"op": "comment", "repo": repo, "number": number, "fingerprint": p.get("fingerprint"),
         "body": _with_line(running_comment.render(state, sighting), confirmation), "queued_at": p.get("queued_at"),
         "seen_again": {**state, "cause_key": sighting.get("cause_key")}}
    if carrying is not None:
        c.update(op="edit_comment", comment_id=int(carrying["id"]))
    try:
        url = _deliver(host, c)
    except CodeHostError:
        outbox.add(_unmarked(p))  # ICAP-B10: a refused send is not a cap keep
        return
    _note_delivered(c, host, url, outbox)
    results.append({"op": "comment_edited" if carrying is not None else "commented", "url": url,
                    "fingerprint": p.get("fingerprint"), "repo": repo, "number": number})


def _with_line(text: str, confirmation: str | None = None) -> str:
    """LIT-B1, LIT-B2: the text with no `@` and the visible line first (added when missing). With a confirmation a
    line already first is replaced by the confirmed one; with none it is kept as it is."""
    return place_line(text.replace("@", ""), confirmation)


def _old_title(title: str) -> str:
    """LIT-B2, LIT-B3: the title of an entry queued before the checks: its workflow left out when it holds `@` and its
    cause as a title shows it."""
    ids = ""
    if (k := re.search(r" \([A-Za-z0-9._~+, -]*\)$", title)) is not None:  # CID-B8: the key ids a title ends with
        title, ids = title[:k.start()], k.group(0)
    m = re.match(r"\[loop\] (.*?): (.*)$", title)
    cause = _cause_shown(m.group(2) if m else title[len("[loop] "):]) if title.startswith("[loop] ") else ""
    if not cause:  # no cause to show (or no loop title): the title as it is, without the character
        return (title + ids).replace("@", "")
    workflow = _noat(m.group(1)) if m else ""
    return (f"[loop] {workflow}: {cause}" if workflow else f"[loop] {cause}") + ids


def _current(p: dict[str, Any], confirmation: str | None = None) -> dict[str, Any]:
    """LIT-B1, LIT-B2, ISS-B1: a create queued before the line, the label and the check on `@` existed is brought to
    them when it is delivered; nothing else of the entry changes."""
    q = dict(p)
    q["title"] = _old_title(str(p.get("title") or ""))
    q["body"] = _with_line(str(p.get("body") or ""), confirmation)
    q["comment"] = _with_line(str(p.get("comment") or "\n".join(
        ln for ln in str(p.get("body") or "").splitlines()
        if ln.startswith(("<!-- tempergraph:fp=", "<!-- tempergraph:cause=")) and ln.endswith("-->")) + "\n\n**Seen again**"),
        confirmation)
    labels = [str(x) for x in p.get("labels") or []]
    q["labels"] = [*labels, *(x for x in (LOOP_LABEL, MACHINE_LABEL) if x not in labels)]  # ISS-B1: both on every issue
    return q


def _unmarked(p: Mapping[str, Any]) -> dict[str, Any]:
    """ICAP-B10, LFS-B18: the entry as it goes back when its latest attempt was neither kept for the cap nor kept
    for a list that could not be read."""
    return {k: v for k, v in p.items() if k not in ("capped", "list_unreadable")}


def _redeliver(p: dict[str, Any], host: CodeHost, outbox: Outbox, results: list[dict[str, Any]], now: datetime,
               listed: dict[tuple[str, str], tuple[list[dict[str, Any]] | None, bool]],
               issue_cap: int | None = None, counts: dict[str, int] | None = None, confirmation: str | None = None,
               pending: Sequence[Mapping[str, Any]] = ()) -> None:
    """ISS-B16 to ISS-B18: one waiting entry, checked before it is sent: dropped when expired; a create becomes a
    sighting on the running comment of the open issue holding its fingerprint or cause line, is dropped when its
    cause is muted, else is sent as queued while the day's count is under the cap (ICAP-B3) and kept otherwise. A
    refused entry goes back with its queue time. `pending` are the entries taken from the outbox and not yet decided
    (SAC-B11)."""
    counts = counts if counts is not None else {}
    repo = str(p.get("repo"))
    if _expired(p, now):
        who = {"fingerprint": p.get("fingerprint")} if p.get("op") == "create" else {"number": p.get("number")}
        results.append({"op": "outbox_dropped", "reason": "expired", "entry_kind": p.get("op"), "repo": repo, **who})
        return
    if p.get("op") == "create":
        queued_title = str(p.get("title") or "")
        p = _current(p)  # LIT-B1: a confirmation is put in only the text that is sent, never in an entry that stays
        lines = [ln for ln in str(p.get("body") or "").splitlines()
                 if ln.startswith(("<!-- tempergraph:fp=", "<!-- tempergraph:cause=")) and ln.endswith("-->")]
        if (repo, "open") not in listed:
            listed[(repo, "open")] = _read(host, repo, "open")
        opened, failed = listed[(repo, "open")]
        if failed and lines and issue_cap is None:  # ICAP-B21: no match and no mute can be decided, so no create
            _keep_unread(p, outbox, results, "open", p.get("fingerprint"))
            return
        key = next((ln[len(cause_ids.LINE):-len(" -->")] for ln in lines if ln.startswith(cause_ids.LINE)), "")
        plain = str(p.get("keyless_cause_key") or key)  # CID-B3: a keyed entry keeps its key without ids
        fp_lines = [ln for ln in lines if not ln.startswith(cause_ids.LINE)]
        if not failed and lines:
            order = sorted(opened or [], key=lambda i: int(i.get("number") or 0))
            match = next(iter(cause_ids.match(order, fp_lines, key, plain)), None) if key != plain \
                else next((i for i in order if _holds(i, lines)), None)
            if match is not None:
                _send_sighting(p, _queued_sighting(p, queued_title), int(match["number"]), host, outbox, results,
                               confirmation, pending)
                return
            if (repo, "closed") not in listed:
                listed[(repo, "closed")] = _read(host, repo, "closed")
            closed, cfailed = listed[(repo, "closed")]
            if cfailed and issue_cap is None:  # ICAP-B21: the mute cannot be decided, so no create
                _keep_unread(p, outbox, results, "closed", p.get("fingerprint"))
                return
            mine = cause_ids.match(closed or [], fp_lines, key, plain) if key != plain \
                else [i for i in closed or [] if _holds(i, lines)]
            last = max(mine, key=_closed_at) if mine and not cfailed else None
            if (last is not None and key
                    and isinstance(last.get("number"), int)):  # BND-B11: a bound cause's waiting create, any reason
                got = bindings.learn(host, repo, key, last, outbox.path.parent, now)
                if got.state == "unreadable":
                    outbox.add(_unmarked(p))  # back with its queue time; it expires by ISS-B18
                    return
                if got.state == "bound":
                    if got.learned:
                        results.append({"op": "bound", "cause_key": key, "repo": repo, "source": int(last["number"]),
                                        "target": int(got.number or 0)})
                    if str(got.issue.get("state") or "") == "open":
                        sighting = {**_queued_sighting(p, queued_title), "via": "duplicate",
                                    "source": int(last["number"])}
                        _send_sighting(p, sighting, int(got.number or 0), host, outbox, results, confirmation, pending)
                        return
                    last = got.issue  # BND-B5: the closed target decides as a closed loop issue does
            if (last is not None and str(last.get("state_reason") or "") in ("not_planned", "duplicate")
                    and now - _closed_at(last) < timedelta(days=float(params.value("mute.days")))):
                results.append({"op": "outbox_dropped", "reason": "muted", "fingerprint": p.get("fingerprint")})
                versions = (p.get("sighting") or {}).get("workflow_versions") or []
                mutes.keep(outbox.path.parent, [{
                    "cause_key": key, "repo": repo, "issue": last.get("number") if isinstance(last.get("number"), int)
                    else mutes.issue_number(last.get("url")), "url": str(last.get("url") or ""),
                    "closed_at": str(last.get("closed_at") or ""), "workflow": str(p.get("workflow") or ""),
                    "workflow_version": versions[0] if versions and isinstance(versions[0], str) else None,
                    "units": [str(u) for u in p.get("units") or () if isinstance(u, str)],
                    "at": now.isoformat(timespec="seconds")}])  # MUT-B1: a dropped create is a sighting held back
                return
        if issue_cap is not None:  # ICAP-B15: with no cap no count is read and every matched create is sent
            today = _today(host, repo, listed, now, counts)  # ICAP-B3, ICAP-B7: a create is sent only under the cap
            if today is None or today >= issue_cap:
                _keep_for_cap(p, outbox, results, issue_cap, today, p.get("fingerprint"))
                return
    queued = p.get("seen_again")
    if p.get("op") == "edit_comment" or (p.get("op") == "comment" and isinstance(queued, Mapping)):
        number = int(p["number"])
        rec = running_comment.record(outbox.path.parent, repo, number)
        if rec is not None or p.get("op") == "edit_comment":  # SAC-B11: the issue may have got its comment since
            own = int(p.get("comment_id") or 0)
            target = int(rec["comment_id"]) if rec else own
            shown, unread = _recorded_comment(host, repo, number, target)
            if shown is None and not unread and own not in (0, target):
                shown, unread = _recorded_comment(host, repo, number, own)
            if unread:
                outbox.add(_unmarked(p))  # back with its queue time
                return
            if shown is not None and not running_comment.is_own(rec, shown):
                shown = None  # SAC-B12: a person's now: the sighting is an added comment
            if shown is not None:
                m = re.search(r"^Sightings: (\d+)\s*$", str(shown.get("text") or ""), re.MULTILINE)
                if m and isinstance(queued, Mapping) and int(m.group(1)) > int(queued.get("count") or 0):
                    return  # SAC-B10: taken out, not put back, no result row
                p = {**p, "op": "edit_comment", "comment_id": int(shown["id"])}
            elif isinstance(queued, Mapping):  # the comment is gone: the sighting is an added comment
                p = {**{k: v for k, v in p.items() if k != "comment_id"}, "op": "comment"}
    sent = p
    if p.get("op") in ("create", "comment", "edit_comment"):  # LIT-B1, LIT-B2: a queued comment gets the line, no `@`,
        sent = {**p, "body": _with_line(str(p.get("body") or ""), confirmation)}  # and a write sent by hand says so
    try:
        url = _deliver(host, sent)
    except CodeHostError:
        outbox.add(_unmarked(p))  # the entry as it was: no confirmation in it
        return
    _note_delivered(p, host, url, outbox, sent)  # SAC-B7: a waiting seen-again entry is recorded when it is sent
    if p.get("op") == "create":
        counts[repo] = counts.get(repo, 0) + 1
    _refresh(listed, repo, sent, url)
    if p.get("op") == "comment" and p.get("analysis_id"):  # LAR-B3: a queued analysis comment is written once sent
        results.append({"op": "analysis_commented", "repo": repo, "number": p.get("number"),
                        "analysis_id": str(p["analysis_id"]), "url": url, "fingerprint": p.get("fingerprint")})
        return
    report = p.get("report")  # OEV-B10: the row of a report keeps its events, side, workflow, repository and cause key
    results.append({"op": "redelivered", "url": url, "fingerprint": p.get("fingerprint"),
                    **({k: v for k, v in report.items() if k != "followers"} if isinstance(report, Mapping) else {})})


def _refresh(listed: dict[tuple[str, str], tuple[list[dict[str, Any]] | None, bool]], repo: str, p: Mapping[str, Any],
             url: str) -> None:
    """ISS-B9, SIL-B2, ISS-B7: the lists read before a second send must hold what it changed, so a finding or a second
    waiting create of the same cause in the same call finds the issue it opened. A new issue joins the cached open
    list with its body; a reopen drops both lists, to be read again when needed."""
    if p.get("op") == "reopen":
        listed.pop((repo, "open"), None)
        listed.pop((repo, "closed"), None)
        return
    if p.get("op") != "create" or (repo, "open") not in listed:
        return
    opened, failed = listed[(repo, "open")]
    m = re.search(r"/issues/(\d+)/?$", str(url))
    if failed or opened is None or m is None:
        listed.pop((repo, "open"), None)  # read again by the grouping
        return
    listed[(repo, "open")] = ([*opened, {"number": int(m.group(1)), "url": url, "body": str(p.get("body") or ""),
                                         "state_reason": "", "fresh": True}], False)  # PBD-B11: no candidate of a later cause


class Drafts:
    """LFS-B12, LFS-B13: where a dry run keeps its drafts: `<run folder>/loop/drafts/<stem>-<k>.json`, `k` the first
    number from 1 whose file does not exist, so no exit replaces the draft of another."""

    def __init__(self, run_dir: Path, stem: str) -> None:
        self.run_dir = run_dir
        self.stem = stem

    def keep(self, draft: Mapping[str, Any]) -> str | None:
        """Writes the draft (mode 0600, in folders of mode 0700, each missing folder made) and returns its path
        relative to the run folder with `/`; None when it cannot be written (SIL-B1). The file is created
        exclusively: one that exists, made by another writer after any check, is never replaced (LFS-B13)."""
        folder = self.run_dir / "loop" / "drafts"
        try:
            missing: list[Path] = []
            probe = folder
            while not probe.is_dir():
                missing.append(probe)
                probe = probe.parent
            for made in reversed(missing):
                made.mkdir(mode=0o700, exist_ok=True)
                os.chmod(made, 0o700)
            k = 1
            while True:
                path = folder / f"{self.stem}-{k}.json"
                try:
                    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
                except FileExistsError:
                    k += 1
                    continue
                break
            try:
                with os.fdopen(fd, "w", encoding="utf-8") as fh:
                    json.dump(dict(draft), fh, indent=2, ensure_ascii=False)
                    fh.write("\n")
            except BaseException:
                path.unlink(missing_ok=True)
                raise
        except OSError:
            return None
        return f"loop/drafts/{self.stem}-{k}.json"


@dataclass
class _Verdict:
    """What a filing decides for one cause (SIL-B2, ISS-B3 to ISS-B7, BND-B1 to BND-B7, PBD-B4): `stop`, the records
    are written and nothing is sent; `muted`, the cause is muted (`url` is the close that mutes it); `send`, the
    payload `p` (a comment or an edit of one, or a create that the cap still decides), kept in the outbox unsent when
    `wait` is set."""

    kind: str
    p: dict[str, Any] = field(default_factory=dict)
    note: str | None = None
    related: list[dict[str, Any]] = field(default_factory=list)  # PBD-B7: reference, source kind and fields
    searched: list[str] = field(default_factory=list)  # PBD-B14: the sources of candidates that were read
    unread: list[str] = field(default_factory=list)  # PBD-B14: the sources that could not be read after two tries
    prebound: tuple[int, str] | None = None
    url: Any = None
    wait: bool = False
    closed_at: str = ""  # a `muted` verdict: when the issue at `url` was closed (MUT-B1)


def _sighting_row(ds: Sequence[Decision], repo: str, key: str, url: Any, closed_at: str, now: datetime,
                  number: Any = None) -> dict[str, Any]:
    """MUT-B1: what the machine keeps of a report a mute held back: the cause, the issue and its close time, the
    workflow version, the units and the time; no text of the run."""
    f = ds[0].candidate.finding
    version = f.get("workflow_version")
    return {"cause_key": key, "repo": repo, "issue": number if isinstance(number, int) else mutes.issue_number(url),
            "url": str(url or ""), "closed_at": closed_at, "workflow": str(f.get("workflow") or ""),
            "workflow_version": version if isinstance(version, str) and version else None,
            "units": sorted({str(x.candidate.finding.get("unit")) for x in ds if x.candidate.finding.get("unit")}),
            "at": now.isoformat(timespec="seconds")}


def _keep_muted(root: Path, plan: _Plan, now: datetime) -> None:
    """MUT-B1: one sighting for each report and muting cause of a filing, with every unit of the findings it holds."""
    groups: dict[tuple[str, str, str], list[Decision]] = {}
    for x, url in plan.muted:
        key = plan.muted_as.get(id(x)) or cause_key(x.candidate.finding)
        groups.setdefault((str(x.repo), str(url), key), []).append(x)
    mutes.keep(root, [_sighting_row(xs, repo, key, url, plan.closes.get(url, ""), now)
                      for (repo, url, key), xs in groups.items()])


def _learn(host: CodeHost, repo: str, key: str, source: Mapping[str, Any], root: Path, now: datetime,
           dry_run: bool) -> bindings.Binding:
    """BND-B1 to BND-B10: the binding of the cause. A dry run reads the host and the record as a filing does, and
    leaves nothing of it: what `learn` writes goes to a copy that is dropped."""
    if not dry_run:
        return bindings.learn(host, repo, key, source, root, now)
    with tempfile.TemporaryDirectory() as scratch:
        with contextlib.suppress(OSError):
            shutil.copyfile(root / bindings.FILE, Path(scratch) / bindings.FILE)
        return bindings.learn(host, repo, key, source, Path(scratch), now)


def _row_issue(row: Mapping[str, Any]) -> tuple[str, int]:
    """The repository and number of the issue a loop-log row of a report wrote to."""
    m = re.search(r"/issues/(\d+)", str(row.get("url") or ""))
    number = int(row["number"]) if isinstance(row.get("number"), int) else int(m.group(1)) if m else 0
    return str(row.get("repository") or row.get("repo") or ""), number


def _candidates(host: CodeHost, repo: str, ds: Sequence[Decision], listed: Listed,
                others: list[dict[str, Any]] | None, ofailed: bool, bound: set[int], root: Path,
                earlier: Sequence[Mapping[str, Any]], regression: int | None = None
                ) -> tuple[list[dict[str, Any]], list[str], list[str]]:
    """PBD-B11 to PBD-B16: what a new issue lists. The sources are the loop's open and closed issues, other open and
    closed issues, open pull requests and earlier proposals; a candidate shares a criterion, check id, standard, unit,
    event or recorded fix commit with the finding. Returns the candidates in order (reference, source kind and field
    names), the sources read and the sources that could not be read after two tries. An event is tied to a source by
    the loop's own records of the thread (`earlier`) and nothing in a source's text."""
    f = ds[0].candidate.finding
    thread = str(f.get("thread") or "")
    mine = sorted({e for d in ds for e in _events_of(d)})
    tied: dict[tuple[str, int], set[int]] = {}
    by_fp: dict[str, set[int]] = {}
    for row in earlier:
        if str(row.get("thread") or "") != thread or not row.get("events"):
            continue
        tied.setdefault(_row_issue(row), set()).update(int(e) for e in row["events"])
        by_fp.setdefault(str(row.get("fingerprint") or ""), set()).update(int(e) for e in row["events"])
    sources: list[prebinding.Source] = []
    searched: set[str] = set()
    unread: set[str] = set()

    def loop(state: str) -> None:
        if state == "closed" and (repo, "closed") not in listed and "open_loop_issue" in unread:
            unread.add("closed_loop_issue")  # ISS-B6: a failed open list is not followed by a closed read
            return
        if (repo, state) not in listed:
            listed[(repo, state)] = _read(host, repo, state)
        rows, failed = listed[(repo, state)]
        name = f"{state}_loop_issue"
        if failed:
            unread.add(name)
            return
        searched.add(name)
        for i in rows or []:
            if i.get("fresh"):  # opened by this call: a dry run has no such issue, and the draft must equal the send
                continue
            n = int(i.get("number") or 0)
            sources.append(prebinding.Source(f"#{n}", name, str(i.get("body") or ""),
                                             events=tuple(sorted(tied.get((repo, n), ()))), units=()))

    loop("open")
    loop("closed")
    if others is not None or ofailed:
        if ofailed:
            unread.add("open_issue")
        else:
            searched.add("open_issue")
            sources += [prebinding.Source(f"#{i['number']}", "open_issue", f"{i.get('title') or ''}\n{i.get('body') or ''}",
                                          bound=int(i["number"]) in bound) for i in others or []]
    for name, what, kind in (("closed_issues", "closed_issues", "closed_issue"), ("pulls", "open_pulls", "pull_request")):
        if (repo, name) not in listed:
            listed[(repo, name)] = prebinding.read_more(host, repo, what)
        rows, failed = listed[(repo, name)]
        if failed:
            unread.add(kind)
        elif rows is not None:
            searched.add(kind)
            sources += [prebinding.Source(f"#{i['number']}", kind, f"{i.get('title') or ''}\n{i.get('body') or ''}")
                        for i in rows]
    props, bad = prebinding.proposal_sources(root, str(f.get("workflow") or ""), by_fp)
    searched.add("proposal")
    if bad:
        unread.add("proposal")
    sources += props
    commits = prebinding.commits_for(root, {str(d.candidate.finding.get("fingerprint")) for d in ds})
    got = [r for r in prebinding.related(f, sources, commits, mine) if r["ref"] != f"#{regression}"]  # ISS-B4: linked already
    return got, [s for s in prebinding.SOURCES if s in searched], [s for s in prebinding.SOURCES if s in unread]


def _decide(host: CodeHost, repo: str, key: str, ds: Sequence[Decision], fps: Sequence[str], listed: Listed,
            outbox: Outbox, now: datetime, drafted: dict[tuple[str, int], dict[str, Any]],
            results: list[dict[str, Any]], dry_run: bool, *,
            other_causes: Sequence[str] | None = None, forced: Mapping[str, Any] | None = None,
            followers: Sequence[Decision] = (), held: bool = True, earlier: Sequence[Mapping[str, Any]] = (),
            related_max: int | None = None) -> _Verdict:
    """OVL-B1: with `held` False the cause could not be held: no list is read, no candidate is looked for, and the
    verdict is its create with the note `cause_held`, to wait.
    LFS-B9: the one decision of a filing and of a dry run for the findings of one cause: the same reads, the same
    mute, binding and pre-bind, and the same payload. The records of a decision that sends nothing (`bound` and
    `prebound` only in a filing) go to `results`. The cap and the delivery follow in the caller. `drafted` holds the
    figures a dry run has drafted for each issue, which a filing would by now have in its record."""
    note: str | None = None
    opened: list[dict[str, Any]] | None
    if not held:
        opened, failed = [], False
    else:
        if (repo, "open") not in listed:
            listed[(repo, "open")] = _read(host, repo, "open")
        opened, failed = listed[(repo, "open")]
    if failed:
        note = "search_failed"  # retried once; the create then waits (ICAP-B7 under a cap, ICAP-B21 under none)
    companions = _companions(ds[0].candidate.finding, opened or [])  # JFF-B13
    plain = cause_ids.plain_key(ds[0].candidate.finding)  # CID-B3
    match = dict(forced) if forced is not None and held else None if not held else _match_open(opened or [], fps, key, plain, companions)  # OEV-B5
    regression: int | None = None
    source: int | None = None  # the closed loop issue whose close as a duplicate sends the comment to `match`
    has_target = False  # BND-B1: a binding to a target wins over a pre-bind
    if match is None and not failed and held:  # an open issue always wins; only then do closed ones count
        if (repo, "closed") not in listed:
            listed[(repo, "closed")] = _read(host, repo, "closed")
        closed, cfailed = listed[(repo, "closed")]
        companions = _companions(ds[0].candidate.finding, closed or [])  # JFF-B13: a closed named issue too
        mine = cause_ids.match(closed or [], [_marker_line(fp) for fp in fps], key, plain, companions, pooled=True)
        last = max(mine, key=_closed_at) if mine else None
        if cfailed:
            note = "closed_search_failed"  # no link and no mute can be decided: the create waits (ISS-B6)
        elif last is not None:
            reason = str(last.get("state_reason") or "")
            days = float(params.value("mute.days"))
            if isinstance(last.get("number"), int):  # BND-B1 to BND-B7: a named duplicate binds on any close reason
                got = _learn(host, repo, key, last, outbox.path.parent, now, dry_run)
                if got.state == "unreadable":  # BND-B6: no issue, no comment
                    results.append({"op": "binding_unreadable", "cause_key": key, "repo": repo, "fingerprint": fps[0],
                                    **({"fingerprints": list(fps)} if len(fps) > 1 else {})})  # OEV-B17
                    return _Verdict("stop")
                if got.given_up:  # BND-B16: decided as if no target were named
                    note = f"{note} binding_given_up" if note else "binding_given_up"
                if got.state == "bound":
                    has_target = True
                    if got.learned and not dry_run:
                        results.append({"op": "bound", "cause_key": key, "repo": repo, "source": int(last["number"]),
                                        "target": int(got.number or 0)})
                    if str(got.issue.get("state") or "") == "open":
                        match, source = got.issue, int(last["number"])
                    else:  # BND-B5: the closed target decides as a closed loop issue does; no chain is followed
                        last, reason = got.issue, str(got.issue.get("state_reason") or "")
            if match is None:
                if reason in ("not_planned", "duplicate") and now - _closed_at(last) < timedelta(days=days):
                    return _Verdict("muted", note=note, url=last.get("url"),
                                    closed_at=str(last.get("closed_at") or ""))  # ISS-B3
                if reason == "completed" and last.get("number") is not None:
                    regression = int(last["number"])  # ISS-B4
    f = ds[0].candidate.finding
    prebound: tuple[int, str] | None = None
    related: list[dict[str, Any]] = []
    searched_srcs: list[str] = []
    unread_srcs: list[str] = []
    others: list[dict[str, Any]] | None = None
    ofailed = False
    bound_numbers: set[int] = set()
    if match is None and held:  # PBD-B4, PBD-B7, PBD-B8: look for a person's open issue
        if (repo, "others") not in listed:
            listed[(repo, "others")] = prebinding.read_open(host, repo)
        others, ofailed = listed[(repo, "others")]
        eligible = not failed and not has_target
        if ofailed:
            if eligible:
                note = f"{note} prebind_search_failed" if note else "prebind_search_failed"
        elif others and eligible:
            reader: Any = host

            def read_comments(n: int, r: str = repo, h: Any = reader) -> Any:
                return h.issue_comments(r, n)

            found = prebinding.candidates(others, f, read_comments)
            if found.failed:
                note = f"{note} prebind_search_failed" if note else "prebind_search_failed"
            elif len(found.issues) == 1 and found.rule == "line":  # PBD-B4: only a candidate by line is bound
                prebound = (int(found.issues[0]["number"]), found.rule)
                match = found.issues[0]
            elif found.rule == "line":  # PBD-B3: several by line share the bind line field
                bound_numbers = {int(i["number"]) for i in found.issues}
    if match is None and held:  # PBD-B11 to PBD-B16: the new issue lists what shares a field with its cause
        related, searched_srcs, unread_srcs = _candidates(host, repo, ds, listed, others, ofailed, bound_numbers,
                                                outbox.path.parent, earlier, regression)
    if prebound is not None and not dry_run:  # PBD-B5: one record, written also when the comment is queued
        results.append({"op": "prebound", "cause_key": key, "repo": repo, "number": prebound[0], "rule": prebound[1]})
    wait = False
    if match is not None:  # SAC-B1, SAC-B2: every sighting is counted on the loop's one comment on the issue
        number = int(match["number"])
        root = outbox.path.parent
        rec = running_comment.record(root, repo, number)  # SAC-B8: only the comment the loop recorded is its own
        carrying: dict[str, Any] | None = None
        unread = False
        if rec is not None:
            carrying, unread = _recorded_comment(host, repo, number, rec["comment_id"])
            if carrying is None and not unread:
                rec = None  # it is gone: the sighting starts a comment of its own
            elif carrying is not None and not running_comment.is_own(rec, carrying):
                carrying = None  # SAC-B12: a person's now; the count goes on in a new comment
        via = "duplicate" if source is not None else "bind" if prebound is not None else None
        gate = report_gate.Collector(names=_ds_names([*ds, *followers]), other_repository=_other_repository(ds))  # LRG-B2: the gate reads what the writers emit, before any payload
        sighting = _sighting(ds, gate, others=other_causes, now=now, via=via, source=source, followers=followers)
        states =[*([rec] if rec else []), *running_comment.waiting(outbox.entries(), repo, number),  # SAC-B11
                  *([drafted[(repo, number)]] if (repo, number) in drafted else [])]
        state = running_comment.merge(states, sighting)
        text = running_comment.render(state, sighting)
        problem = report_gate.check(gate, {"comment": text})
        if problem is not None:
            results.append({"op": problem[0], "field": problem[1], "section": problem[2], "fingerprint": fps[0],
                            **({"fingerprints": list(fps)} if len(fps) > 1 else {})})  # OEV-B17
            return _Verdict("stop")
        p = {"op": "comment", "repo": repo, "number": number, "fingerprint": fps[0], "body": text,
             "seen_again": {**state, "cause_key": key}}
        if rec is not None and (carrying is not None or unread):  # SAC-B2: edited in place; no comment is added
            p.update(op="edit_comment", comment_id=rec["comment_id"])
            wait = unread  # a comment that cannot be read: the sighting waits as an edit of it
        if dry_run:
            drafted[(repo, number)] = state
    else:
        names = _ds_names([*ds, *followers])
        gate = report_gate.Collector(names=names, other_repository=_other_repository(ds))  # the title, the labels and the body, then the comment the create carries
        issue_title = title(f, names, collector=gate)
        issue_labels = _labels(f, ds[0].candidate.issue_labels, collector=gate)
        issue_body = body(ds, regression, related, collector=gate, others=other_causes, followers=followers,
                          unread=unread_srcs, related_max=related_max)
        sighting = _sighting(ds, gate, others=other_causes, now=now, followers=followers)  # ISS-B16: the comment's fields are read too
        issue_comment = running_comment.render(running_comment.merge([], {**sighting, "at": ""}), sighting)
        problem = report_gate.check(gate, {"title": issue_title, "labels": " ".join(map(str, issue_labels)),
                                           "body": issue_body, "comment": issue_comment})
        if problem is not None:  # LRG-B2: no issue is built, queued or drafted
            results.append({"op": problem[0], "field": problem[1], "section": problem[2], "fingerprint": fps[0],
                            **({"fingerprints": list(fps)} if len(fps) > 1 else {})})  # OEV-B17
            return _Verdict("stop")
        p = {"op": "create", "repo": repo, "title": issue_title, "body": issue_body,
             "labels": issue_labels, "fingerprint": fps[0],
             "comment": issue_comment,  # ISS-B16: a later send as a comment carries the same context
             "workflow": _id(f.get("workflow"), names), "cause": _cause_shown(f.get("cause"), names),  # BND-B11
             "units": _units(ds, names),
             "sighting": {k: sighting[k] for k in ("cause_key", "engine_versions", "workflow_versions", "at",
                                                   "markers", "context")}}
        if plain != key:  # CID-B3: what a waiting create needs to meet an issue made without key ids
            p["keyless_cause_key"] = plain
        report = _stamp_fields([*ds, *followers])
        if report:  # OEV-B5, OEV-B10: a waiting create keeps what a later finding of its event needs
            p["report"] = {**report, "followers": [str(x.candidate.finding.get("fingerprint")) for x in followers]}
    return _Verdict("send", p=p, note=note if held else "cause_held", related=related, prebound=prebound, wait=wait,
                    searched=searched_srcs, unread=unread_srcs)


def _dry_records(v: _Verdict, host: CodeHost, repo: str, key: str, ds: Sequence[Decision], listed: Listed,
                 issue_cap: int | None, now: datetime, counts: dict[str, int],
                 drafts: Drafts | None) -> list[dict[str, Any]]:
    """PBD-B9, ICAP-B11, LFS-B8 to LFS-B10: the records of a dry run for a decision that is not a stop. A comment
    is a `would_comment` record for each finding, or one `would_bind` record for a pre-bind; a create is a
    `would_file` record for each finding, with `capped` `true` when the cap would keep it (and the note
    `count_unreadable` when the count cannot be read, ICAP-B19: with no cap each carries `issue_cap` `none`); a muted cause is a `would_file` with `muted` `true` and no draft. With `drafts`
    each write has a draft made from the payload a filing sends, and its records hold `draft`, the path, or
    `draft_failed` `true` when the draft could not be written."""
    def named(draft: dict[str, Any]) -> dict[str, Any]:
        if drafts is None:
            return {}
        path = drafts.keep(draft)
        return {"draft": path} if path else {"draft_failed": True}  # LFS-B10: a draft that is not kept is said

    def would_file(extra: dict[str, Any], note: str | None) -> list[dict[str, Any]]:
        return [{"op": "would_file", "repo": repo, "title": title(x.candidate.finding, _cand_names(x.candidate)),
                 "fingerprint": str(x.candidate.finding.get("fingerprint")), "reason": x.reason, **extra,
                 **({"note": note} if note else {})} for x in ds]

    if v.kind == "muted":
        return would_file({"muted": True}, v.note)  # LFS-B17: the reason is recorded, not read from a missing draft
    p = v.p
    if p["op"] in ("comment", "edit_comment"):  # a comment or an edit of one, not a create: the cap does not bound it
        where = named({"op": "comment", "repo": repo, "number": int(p["number"]), "body": p["body"]})
        if v.prebound is not None:
            return [{"op": "would_bind", "cause_key": key, "repo": repo, "number": v.prebound[0],
                     "rule": v.prebound[1], **where}]
        return [{"op": "would_comment", "repo": repo, "number": int(p["number"]),
                 "fingerprint": str(x.candidate.finding.get("fingerprint")), "reason": x.reason, **where} for x in ds]
    note = v.note
    capped = False  # ICAP-B15: with no cap nothing is capped and no count is read
    if issue_cap is None:
        extra_cap: dict[str, Any] = {"issue_cap": "none"}  # ICAP-B19: no cap is the word, never a number
        if _unread(listed, repo) is not None:  # LFS-B18: a filing would keep it, and the dry run says so
            note = f"{note} list_unreadable" if note else "list_unreadable"
    else:
        extra_cap = {}
        today = _today(host, repo, listed, now, counts)  # ICAP-B11: the group is one create, counted once
        capped = today is None or today >= issue_cap
        if today is None:
            note = f"{note} count_unreadable" if note else "count_unreadable"
        elif not capped:
            counts[repo] = today + 1
    where = named({"op": "create", "repo": repo, "title": p["title"], "labels": p["labels"], "body": p["body"]})
    return would_file({**({"capped": True} if capped else {}), **extra_cap, **where, "related": v.related,
                       "searched": v.searched, "unread": v.unread}, note)  # PBD-B14


def file(decisions: Sequence[Decision], host: CodeHost, outbox: Outbox, *, dry_run: bool = False,
         now: datetime | None = None, issue_cap: int | None = None, home: Path | None = None,
         drafts: Drafts | None = None,
         confirmation: str | None = None,
         analyses_written: Collection[tuple[str, int, str]] | None = None,
         earlier: Sequence[Mapping[str, Any]] = (), hold: bool = True,
         related_max: int | None = None) -> list[dict[str, Any]]:
    """PVW-B3: with `hold` False no cause hold or repository lock is taken (and no lock file is written), for the
    preview of stored findings, which sends nothing to a real code host; it is meant for no cap.
    OEV-B5: `earlier` are the rows of the thread's loop logs that hold the events of a report; a later finding of
    one of its events follows that report while its issue is open.

    ICAP-B12: under a cap a filing works under one lock for each repository it may create in, kept in the
    engine's home folder (`home`, default the engine's home) and taken in repository order before any read, so the
    count and the creates of a repository are one step and filings on other repositories do not wait. A lock not
    got within its wait leaves that repository's lists unread: its count cannot be read and each create is kept
    (ICAP-B7). ICAP-B15: with `issue_cap` None that lock is not taken and no count is read. ICAP-B17: with a cap
    and with none, one hold for each repository and cause key of the filing (in `CAUSE_HOLD_FOLDER`), taken in
    sorted order before any read, keeps two filings of one cause to one issue and one comment, also when only one
    of the two files under a cap; OVL-B1: a cause whose hold is not got sends nothing and waits with `cause_held`.
    A dry run takes no lock; with `drafts` it keeps a draft of each write (LFS-B9). See `_file`
    for the rest."""
    if dry_run:
        return _file(decisions, host, outbox, {}, dry_run=True, now=now, issue_cap=issue_cap, drafts=drafts,
                     analyses_written=analyses_written, earlier=earlier, related_max=related_max)
    if not hold:
        return _file(decisions, host, outbox, {}, dry_run=False, now=now, issue_cap=issue_cap,
                     confirmation=confirmation, analyses_written=analyses_written, earlier=earlier,
                     related_max=related_max)
    from tempergraph.durability import lock
    from tempergraph.store.layout import home_path

    def hold_causes(held: contextlib.ExitStack) -> frozenset[tuple[str, str]]:
        """ICAP-B17, OVL-B1: the cause holds, taken with a cap and with none, in the machine's folder, so that two
        filings of one cause share a hold whatever cap and home folder each has. They follow the repository locks and
        come before any read; the path with no cap takes no repository lock, so the two orders cannot wait on each
        other. The causes not held are returned: nothing is sent for them."""
        pairs = {(d.repo, cause_key(d.candidate.finding)) for d in decisions if d.action == "file" and d.repo}
        pairs |= {(d.repo, cause_ids.plain_key(d.candidate.finding)) for d in decisions if d.action == "file" and d.repo}
        for e in outbox.entries():
            if e.get("op") == "create" and e.get("repo"):
                for ln in str(e.get("body") or "").splitlines():
                    if ln.startswith("<!-- tempergraph:cause=") and ln.endswith(" -->"):
                        pairs.add((str(e["repo"]), ln[len("<!-- tempergraph:cause="):-len(" -->")]))
                if e.get("keyless_cause_key"):  # OVL-B3: a waiting keyed create is held as its cause without key ids too
                    pairs.add((str(e["repo"]), str(e["keyless_cause_key"])))
        waiting_repos = {str(e["repo"]) for e in outbox.entries()
                         if e.get("repo") and e.get("op") in ("create", "comment", "edit_comment")}
        cause_folder = CAUSE_HOLD_FOLDER
        with contextlib.suppress(OSError):
            cause_folder.mkdir(parents=True, exist_ok=True, mode=0o1777)
            if os.name != "nt":
                cause_folder.chmod(0o1777)
        unheld: set[tuple[str, str]] = set()
        for repo, key in sorted(pairs):
            name = re.sub(r"[^A-Za-z0-9._-]", "-", repo) + "-" + hashlib.sha256(key.encode()).hexdigest()[:16]
            try:
                held.enter_context(lock.exclusive(cause_folder / (name + ".lock")))
            except (lock.LockHeld, OSError):
                unheld.add((repo, key))  # OVL-B1: this cause waits
        for repo in sorted({r for r, _ in pairs} | waiting_repos):  # OVL-B3: then one hold for each repository's running comments
            name = re.sub(r"[^A-Za-z0-9._-]", "-", repo) + ".lock"
            with contextlib.suppress(lock.LockHeld, OSError):  # a hold not got within its wait is not waited for again
                held.enter_context(lock.exclusive(cause_folder / "running-comment" / name))
        return frozenset(unheld)

    if issue_cap is None:
        with contextlib.ExitStack() as held:
            unheld = hold_causes(held)
            return _file(decisions, host, outbox, {}, dry_run=False, now=now, issue_cap=None,
                         confirmation=confirmation, analyses_written=analyses_written, earlier=earlier,
                         unheld=unheld, related_max=related_max)

    folder = (home or home_path()) / "locks" / "loop-issue-cap"
    repos = sorted({d.repo for d in decisions if d.action == "file" and d.repo}
                   | {str(e.get("repo")) for e in outbox.entries() if e.get("op") == "create" and e.get("repo")})
    listed: Listed = {}
    with contextlib.ExitStack() as stack:
        for repo in repos:
            try:
                stack.enter_context(lock.exclusive(folder / (re.sub(r"[^A-Za-z0-9._-]", "-", repo) + ".lock")))
            except (lock.LockHeld, OSError):
                listed[(repo, "open")] = (None, True)  # the count cannot be read
        unheld = hold_causes(stack)
        return _file(decisions, host, outbox, listed, dry_run=False, now=now, issue_cap=issue_cap,
                     confirmation=confirmation, analyses_written=analyses_written, earlier=earlier, unheld=unheld,
                     related_max=related_max)


def _analysis_cluster(c: Candidate, f: Mapping[str, Any], reads: Any = None) -> str | None:
    """PRP-B12: the id of the cluster that holds the finding, none when it cannot be read."""
    from tempergraph.improve import proposals as prp

    wf = str(f.get("workflow") or "")
    if c.rates_root is None or not wf:
        return None
    try:
        fp = str(f.get("fingerprint") or "")
        return next((str(x["cluster_id"]) for x in prp.clusters(Path(c.rates_root), wf, reads=reads) if fp in x["findings"]),
                    None)
    except Exception:  # noqa: BLE001 - a cluster that cannot be read writes no analysis (SIL-B1)
        return None


def _write_analyses(opened: Sequence[tuple[str, int, Sequence[Decision]]], host: CodeHost, outbox: Outbox,
                    results: list[dict[str, Any]], written: set[tuple[str, int, str]], dry_run: bool,
                    drafts: Drafts | None) -> None:
    """LAR-B1 to LAR-B6: for each cause with an open loop issue, the newest `recorded` analysis of its cluster as one
    comment, once for each analysis and issue. It is no "seen again" comment and stands beside it. A
    refused delivery goes to the outbox; a dry run keeps a draft."""
    from tempergraph.improve.loop_reads import Reads

    holders: dict[str, Any] = {}  # IMD-B36: one holder for each state root of the pass
    for repo, number, ds in opened:
        f = ds[0].candidate.finding
        root = ds[0].candidate.rates_root
        held = holders.setdefault(str(root), Reads(Path(root))) if root is not None else None
        cid = _analysis_cluster(ds[0].candidate, f, held)
        if cid is None or root is None:
            continue
        rec = analysis_result.newest_recorded(Path(root), str(f.get("workflow") or ""), cid)
        if rec is None or (repo, number, str(rec["analysis_id"])) in written:
            continue
        names = _ds_names(ds)
        gate = report_gate.Collector(names=names, other_repository=_other_repository(ds))
        text = analysis_result.comment(rec, gate)
        if text is None:
            continue
        problem = report_gate.check(gate, {"comment": text})
        fp = str(f.get("fingerprint"))
        if problem is not None:
            results.append({"op": problem[0], "field": problem[1], "section": problem[2], "fingerprint": fp})
            continue
        aid = str(rec["analysis_id"])
        if dry_run:
            where: dict[str, Any] = {}
            if drafts is not None:
                path = drafts.keep({"op": "comment", "repo": repo, "number": number, "body": text})
                where = {"draft": path} if path else {"draft_failed": True}
            results.append({"op": "would_comment", "repo": repo, "number": number, "fingerprint": fp,
                            "analysis_id": aid, "reason": ds[0].reason, **where})
            written.add((repo, number, aid))
            continue
        p = {"op": "comment", "repo": repo, "number": number, "fingerprint": fp, "body": text, "analysis_id": aid}
        try:
            url = _deliver(host, p)
        except CodeHostError:
            outbox.add(p)  # LAR-B3: it carries its analysis id, so the outbox's send marks it and no second copy waits
            written.add((repo, number, aid))
            results.append({"op": "queued", "fingerprint": fp})
            continue
        written.add((repo, number, aid))
        results.append({"op": "analysis_commented", "repo": repo, "number": number, "analysis_id": aid, "url": url,
                        "fingerprint": fp})


def _other_causes(groups: Mapping[tuple[str, str], Sequence[Decision]], repo: str, key: str,
                  ds: Sequence[Decision]) -> list[str] | None:
    """LRC-B14: the cause keys of the other groups of this filing whose findings share a thread and segment with the
    findings of `key` (at most 20); None when that segment ended in an exit and not in a pause (3)."""
    mine = {(str(d.candidate.finding.get("thread")), str(d.candidate.finding.get("segment_started") or ""))
            for d in ds if d.candidate.finding.get("segment_exit") == 3}
    if not mine:
        return None
    found: list[str] = []
    for (r, k), others in groups.items():
        if (r, k) == (repo, key) or k in found:
            continue
        if any((str(d.candidate.finding.get("thread")), str(d.candidate.finding.get("segment_started") or "")) in mine
               for d in others):
            found.append(k)
    return found[:MAX_OTHER_CAUSES]


_ROW_OPS = frozenset({"filed", "commented", "comment_edited", "grouped", "queued", "muted", "redelivered"})


def _events_of(d: Decision) -> list[int]:
    """OEV-B2: the finding's events, rebuilt from the run log when it holds none; none when they cannot be read."""
    try:
        return events.of_finding(d.candidate.finding, d.candidate.records)
    except Exception:  # noqa: BLE001 - a finding whose events cannot be read stands alone
        return []


def _stamp_fields(ds: Sequence[Decision]) -> dict[str, Any]:
    """OEV-B10: what a report's row or waiting entry keeps for a later finding of its event: the events, side,
    workflow, repository, thread and cause key; nothing for a report of no event."""
    ev = sorted({e for x in ds for e in _events_of(x)})
    if not ev:
        return {}
    f = ds[0].candidate.finding
    return {"events": ev, "side": str(f.get("side") or ""), "workflow": str(f.get("workflow") or ""),
            "repository": str(ds[0].repo or ""), "thread": str(f.get("thread") or ""), "cause_key": cause_key(f)}


def _where(f: Mapping[str, Any], repo: Any) -> tuple[str, str, str, str]:
    return (str(f.get("thread") or ""), str(f.get("side") or ""), str(f.get("workflow") or ""), str(repo or ""))


@dataclass
class _Plan:
    """OEV-B4 to OEV-B15: what the grouping of one filing decided: the decisions routed on their own (a report's leading
    cause and every finding of no shared event), the findings that follow each, those recorded `muted`, the open
    issue an earlier report holds for a later finding, and the followers of a create that waits."""

    lead: list[Decision] = field(default_factory=list)
    follow: dict[tuple[str, str], list[Decision]] = field(default_factory=dict)
    muted: list[tuple[Decision, Any]] = field(default_factory=list)
    forced: dict[tuple[str, str], Mapping[str, Any]] = field(default_factory=dict)
    waiting: list[tuple[Decision, dict[str, Any]]] = field(default_factory=list)
    closes: dict[str, str] = field(default_factory=dict)  # the close time of each muting issue, by its URL (MUT-B1)
    muted_as: dict[int, str] = field(default_factory=dict)  # a muted follower's sighting goes under the leading cause


def _by_cause(ds: Sequence[Decision]) -> list[list[Decision]]:
    out: dict[tuple[str, str], list[Decision]] = {}
    for d in ds:
        out.setdefault((str(d.repo), cause_key(d.candidate.finding)), []).append(d)
    return list(out.values())


def _muted(host: CodeHost, repo: str, ds: Sequence[Decision], listed: Listed, outbox: Outbox,
           now: datetime, closes: dict[str, str] | None = None) -> tuple[bool, Any]:
    """OEV-B10, OEV-B12: whether a report of this cause alone would stop at the mute question of OEV-B15, and the close
    that mutes it."""
    fps = list(dict.fromkeys(str(x.candidate.finding.get("fingerprint")) for x in ds))
    try:
        v = _decide(host, repo, cause_key(ds[0].candidate.finding), ds, fps, listed, outbox, now, {}, [], True)
    except Exception:  # noqa: BLE001 - a cause that cannot be decided is not muted here; its own pass says why
        return False, None
    if closes is not None and v.kind == "muted" and v.url:
        closes[str(v.url)] = v.closed_at
    return v.kind == "muted", v.url


def _has_issue(host: CodeHost, repo: str, ds: Sequence[Decision], listed: Listed) -> bool:
    """OEV-B7: whether the cause has an open issue."""
    if (repo, "open") not in listed:
        listed[(repo, "open")] = _read(host, repo, "open")
    opened, _ = listed[(repo, "open")]
    f = ds[0].candidate.finding
    fps = list(dict.fromkeys(str(x.candidate.finding.get("fingerprint")) for x in ds))
    return _match_open(opened or [], fps, cause_key(f), cause_ids.plain_key(f), _companions(f, opened or [])) is not None


def _open_report(host: CodeHost, row: Mapping[str, Any], cache: dict[tuple[str, int], Mapping[str, Any] | None]) \
        -> Mapping[str, Any] | None:
    """OEV-B5: the open issue an earlier report of the loop log wrote to, read by its number; none when it is closed
    or cannot be read."""
    repo = str(row.get("repository") or row.get("repo") or "")
    m = re.search(r"/issues/(\d+)", str(row.get("url") or ""))
    number = int(row["number"]) if isinstance(row.get("number"), int) else int(m.group(1)) if m else 0
    if not repo or not number:
        return None
    if (repo, number) not in cache:
        reader = getattr(host, "issue", None)
        got: Mapping[str, Any] | None = None
        try:
            read = reader(repo, number) if callable(reader) else None
            got = read if isinstance(read, Mapping) and str(read.get("state")) == "open" else None
        except CodeHostError:
            got = None
        cache[(repo, number)] = got
    return cache[(repo, number)]


def _plan(filers: Sequence[Decision], host: CodeHost, queued: Sequence[dict[str, Any]], earlier: Sequence[Mapping[str, Any]],
          listed: Listed, outbox: Outbox, now: datetime) -> _Plan:
    """OEV-B4 to OEV-B15: the findings that would file, grouped by event."""
    plan = _Plan()
    seen: dict[int, list[int]] = {id(d): _events_of(d) for d in filers}
    open_cache: dict[tuple[str, int], Mapping[str, Any] | None] = {}
    rest: list[Decision] = []

    def follows(d: Decision) -> bool:  # OEV-B5: an earlier report of the finding's event, the earliest first
        f = d.candidate.finding
        mine, where = set(seen[id(d)]), _where(f, d.repo)
        if not mine:
            return False
        for e in queued:
            r = e.get("report")
            if e.get("op") == "create" and isinstance(r, Mapping) and mine & set(r.get("events") or ()) \
                    and (str(r.get("thread")), str(r.get("side")), str(r.get("workflow")), str(r.get("repository"))) == where:
                muted, url = _muted(host, str(d.repo), [d], listed, outbox, now, plan.closes)
                if muted:
                    plan.muted.append((d, url))
                else:
                    plan.waiting.append((d, e))
                return True
        for row in earlier:
            if not mine & set(row.get("events") or ()) or (str(row.get("thread")), str(row.get("side")),
                                                           str(row.get("workflow")), str(row.get("repository"))) != where:
                continue
            issue = _open_report(host, row, open_cache)
            if issue is None:
                continue
            muted, url = _muted(host, str(d.repo), [d], listed, outbox, now, plan.closes)
            if muted:
                plan.muted.append((d, url))
            else:
                plan.lead.append(d)
                plan.forced[(str(d.repo), cause_key(f))] = issue
            return True
        return False

    for d in filers:
        if not follows(d):
            rest.append(d)
    items = [({**d.candidate.finding, "events": seen[id(d)]}, str(d.repo)) for d in rest]
    for part in events.groups(items):
        members = [rest[i] for i in part]
        causes_ = _by_cause(members)
        if len(causes_) == 1:
            plan.lead.extend(members)
            continue
        repo = str(members[0].repo)
        fnds = [cg[0].candidate.finding for cg in causes_]
        tracked = [_has_issue(host, repo, cg, listed) for cg in causes_]
        order = events.lead_order(fnds, tracked)
        state: dict[int, tuple[bool, Any]] = {}

        def muted_at(i: int, causes_: list[list[Decision]] = causes_,
                     state: dict[int, tuple[bool, Any]] = state, repo: str = repo) -> tuple[bool, Any]:
            if i not in state:
                state[i] = _muted(host, repo, causes_[i], listed, outbox, now, plan.closes)
            return state[i]

        lead = order[0]
        if muted_at(lead)[0]:  # OEV-B12: a muted leader gives way to another failure that is not muted
            alt = next((i for i in order[1:] if events.rank(fnds[i].get("cause")) <= 2 and not muted_at(i)[0]), None)
            if alt is None:  # OEV-B13: a muted cause holds what followed it
                top = muted_at(lead)[1]
                for i, cg in enumerate(causes_):
                    own = muted_at(i)
                    plan.muted.extend((d, own[1] if own[0] else top) for d in cg)
                    if not own[0]:  # MUT-B1: what this cause held back is kept under the leading cause
                        plan.muted_as.update({id(d): cause_key(fnds[lead]) for d in cg})
                continue
            lead = alt
        plan.lead.extend(causes_[lead])
        followers: list[Decision] = []
        for i in order:
            if i == lead:
                continue
            own = muted_at(i)
            if own[0]:
                plan.muted.extend((d, own[1]) for d in causes_[i])
            else:
                followers.extend(causes_[i])
        if followers:
            plan.follow.setdefault((repo, cause_key(fnds[lead])), []).extend(followers)  # OEV-B17: two groups, one cause
    return plan


def _add_followers(e: dict[str, Any], fs: Sequence[Decision]) -> None:
    """OEV-B8: a create that waits names its later followers in its summary and its comment."""
    gate = report_gate.Collector(names=_ds_names(fs))
    body_rows = _follower_rows(fs, "summary", gate)
    comment_rows = _follower_rows(fs, "comment", gate)
    if report_gate.check(gate, {"body": "\n".join(body_rows), "comment": "\n".join(comment_rows)}) is not None:
        return

    def put(text: str, rows: Sequence[str]) -> str:
        """The rows end the summary: they go before the first heading that follows it (a body's `## Summary`, else
        the start of the text), whichever section comes next."""
        start = text.find("## Summary\n")
        at = text.find("\n\n## ", max(start, 0))
        if at < 0:
            return text
        return text[:at] + "\n" + "\n".join(rows) + text[at:]

    e["body"] = put(str(e.get("body") or ""), body_rows)
    e["comment"] = put(str(e.get("comment") or ""), comment_rows)
    sight = e.get("sighting")
    if isinstance(sight, dict):
        sight["context"] = put(str(sight.get("context") or ""), comment_rows)
        sight["followed"] = [*(sight.get("followed") or []), *_followed_labels(fs, False)]
        sight["failed_with"] = [*(sight.get("failed_with") or []), *_followed_labels(fs, True)]


def _file(decisions: Sequence[Decision], host: CodeHost, outbox: Outbox, listed: Listed, *, dry_run: bool = False,
          now: datetime | None = None, issue_cap: int | None = None, drafts: Drafts | None = None,
          confirmation: str | None = None,
          analyses_written: Collection[tuple[str, int, str]] | None = None,
          earlier: Sequence[Mapping[str, Any]] = (),
          unheld: Collection[tuple[str, str]] = (), related_max: int | None = None) -> list[dict[str, Any]]:
    """OVL-B1: `unheld` are the (repository, cause key) pairs whose hold the filing did not get.
    SIL-B2, ISS-B7: the findings of one cause key go to one issue: a sighting on the running comment of the open
    issue that holds one of their fingerprints or the cause key, else (ISS-B3 to ISS-B6: not planned or duplicate
    mutes, completed links a possible regression) one new issue for all of them; no count holds a sighting back.
    ISS-B9: issues are read from the label list, once per repository and state. A dry run
    decides each cause with `_decide`, as a filing does (the same reads, mute, binding and pre-bind),
    and writes to no code host and keeps no binding record (SIL-B6, PBD-B9, ICAP-B11): a comment is a
    `would_comment` record (or `would_bind`), a create a `would_file` record, and with `drafts` each write has a
    draft equal to the payload a filing sends (LFS-B8, LFS-B9). ICAP-B3 to ICAP-B7: a create is sent only while the repository's day count (the
    loop issues of the open and closed lists created on `now`'s UTC day, raised by this call's creates) is under
    `issue_cap`; otherwise, or when the count cannot be read, it goes to the outbox marked `capped` and leaves one
    `capped` result. ICAP-B15: with `issue_cap` None no count is read and every create, waiting ones included, is
    sent, with no `capped` result or mark. ICAP-B21: with `issue_cap` None a create whose repository's open list, or
    closed list, failed twice is not sent: it is kept in the outbox with one `list_unreadable` result."""
    results: list[dict[str, Any]] = []
    now = now or datetime.now(UTC)
    drafted: dict[tuple[str, int], dict[str, Any]] = {}  # a dry run's figures of each running comment it drafted
    counts: dict[str, int] = {}  # the day's count of each repository, read once and raised by each create sent
    queued: list[dict[str, Any]] = []
    if not dry_run:
        queued = sorted(outbox.take(), key=_queue_order)  # ICAP-B8: oldest queue time first, none last, before new creates
    plan = _plan([d for d in decisions if d.action == "file" and d.repo is not None], host, queued, earlier or (),
                 listed, outbox, now)
    joined: dict[int, list[Decision]] = {}
    for x, entry in plan.waiting:  # OEV-B5, OEV-B8: a create that waits is named once and keeps its events
        joined.setdefault(id(entry), []).append(x)
        results.append({"op": "grouped", "fingerprint": str(x.candidate.finding.get("fingerprint")),
                        "with": entry.get("fingerprint"), **_stamp_fields([x])})
    for entry in queued:
        got = joined.get(id(entry))
        if got:
            _add_followers(entry, got)
            report = entry["report"]
            report["events"] = sorted({*report.get("events", ()), *(e for x in got for e in _events_of(x))})
            report["followers"] = [*report.get("followers", ()), *(str(x.candidate.finding.get("fingerprint")) for x in got)]
    for x, url in plan.muted:  # OEV-B10, OEV-B13: recorded `muted`, each with the issue that mutes it
        results.append({"op": "muted", "url": url, "fingerprint": str(x.candidate.finding.get("fingerprint")),
                        **_stamp_fields([x])})
    if not dry_run:
        _keep_muted(outbox.path.parent, plan, now)  # MUT-B1
        for i, p in enumerate(queued):
            if unheld and p.get("op") == "create" and _entry_pair(p) in unheld:  # OVL-B1: nothing sent, kept waiting
                outbox.add(_unmarked(p))
                results.append({"op": "queued", "fingerprint": p.get("fingerprint"), "repo": p.get("repo"),
                                "note": "cause_held"})
                continue
            _redeliver(p, host, outbox, results, now, listed, issue_cap, counts, confirmation, pending=queued[i + 1:])
    groups: dict[tuple[str, str], list[Decision]] = {}
    keys_of: dict[str, set[str]] = {}
    for d in decisions:
        keys_of.setdefault(str(d.candidate.finding.get("fingerprint")), set()).add(cause_key(d.candidate.finding))

    def tag(rows: Sequence[dict[str, Any]], key: str) -> None:
        """CID-B2: a row of a fingerprint that holds two causes names which one it is of."""
        for r in rows:
            if len(keys_of.get(str(r.get("fingerprint")), ())) > 1:
                r["cause_key"] = key

    for d in decisions:
        f = d.candidate.finding
        fp = str(f.get("fingerprint"))
        if d.action != "file" or d.repo is None:
            results.append({"op": "recorded", "reason": d.reason, "fingerprint": fp})
            tag(results[-1:], cause_key(f))
            continue
    for d in plan.lead:  # OEV-B11: one report is routed under its leading cause
        groups.setdefault((str(d.repo), cause_key(d.candidate.finding)), []).append(d)
    opened: list[tuple[str, int, Sequence[Decision]]] = []  # LAR-B1: the causes with an open loop issue
    tagged: list[tuple[int, str]] = []  # where each cause's rows start
    spans: list[tuple[int, dict[str, Any]]] = []  # where the rows of each report start, and what they keep (OEV-B10)
    pending = list(groups.items())
    while pending:
        (repo, key), ds = pending.pop(0)
        tagged.append((len(results), key))
        fl = plan.follow.pop((repo, key), [])  # OEV-B17: a group's followers are taken once, whenever it runs
        spans.append((len(results), _stamp_fields([*ds, *fl])))
        fps = list(dict.fromkeys(str(x.candidate.finding.get("fingerprint")) for x in ds))

        def decide_with(followers: list[Decision], rows: list[dict[str, Any]], repo: str = repo, key: str = key,
                        ds: list[Decision] = ds, fps: list[str] = fps) -> _Verdict:
            return _decide(host, repo, key, ds, fps, listed, outbox, now, drafted, rows, dry_run,
                           other_causes=_other_causes(groups, repo, key, ds), forced=plan.forced.get((repo, key)),
                           followers=followers, held=(repo, key) not in unheld, earlier=earlier or (),
                           related_max=related_max)

        first: list[dict[str, Any]] = []
        v = decide_with(fl, first)
        if v.kind == "stop" and fl and decide_with([], []).kind != "stop":
            kept: list[Decision] = []  # OEV-B16: a value only a follower brings does not take the leader down
            for x in fl:
                probe: list[dict[str, Any]] = []
                if decide_with([x], probe).kind != "stop":
                    kept.append(x)
                else:
                    results.append({**(probe[-1] if probe else {"op": "refused_value"}),
                                    "fingerprint": str(x.candidate.finding.get("fingerprint"))})
            fl = kept
            first = []
            v = decide_with(fl, first)
        results += first

        def grouped(url: Any, fps: list[str] = fps, fl: list[Decision] = fl) -> list[dict[str, Any]]:
            """OEV-B10: a following finding is recorded `grouped` with the report's URL where it has one."""
            return [{"op": "grouped", **({"url": url} if url else {}),
                     "fingerprint": str(x.candidate.finding.get("fingerprint")), "with": fps[0]} for x in fl]

        if v.kind == "stop":
            if fl:  # OEV-B17: no finding ends without a record; the followers are a report of their own
                parts = _by_cause(fl)
                order = events.lead_order([c[0].candidate.finding for c in parts],
                                          [_has_issue(host, repo, c, listed) for c in parts])
                lead = parts[order[0]]
                lkey = cause_key(lead[0].candidate.finding)
                rest = [d for i in order[1:] for d in parts[i]]
                waiting = next((ds_ for k_, ds_ in pending if k_ == (repo, lkey)), None)
                if waiting is not None:  # OEV-B17: a cause that is to run is not run twice: its group takes these in
                    waiting.extend(d for d in lead if all(d is not e for e in waiting))
                    have = plan.follow.setdefault((repo, lkey), [])
                    have.extend(d for d in rest if all(d is not e for e in have))
                else:
                    plan.follow[(repo, lkey)] = rest
                    pending.append(((repo, lkey), lead))
            continue
        if v.note == "cause_held":  # OVL-B1: no read, no send; the create waits with the note
            outbox.add(v.p)
            results += [{"op": "queued", "fingerprint": fp, "repo": repo, "note": "cause_held"} for fp in fps]
            results += grouped(None)
            continue
        if dry_run:  # PBD-B9, PBD-B10, LFS-B9: what a filing decides, shown and drafted; no write
            rows = _dry_records(v, host, repo, key, ds, listed, issue_cap, now, counts, drafts)
            results += rows
            if v.kind == "muted":  # a muted cause's followers are copies of its record, as before
                results += [{**rows[0], "fingerprint": str(x.candidate.finding.get("fingerprint")), "reason": x.reason}
                            for x in fl if rows]
            else:
                results += grouped(None)  # OEV-B16: a follower is `grouped` in a dry run as in a filing, no draft
            if v.kind == "send" and v.p["op"] in ("comment", "edit_comment") and v.prebound is None:
                opened.append((repo, int(v.p["number"]), ds))
            continue
        if v.kind == "muted":
            mutes.keep(outbox.path.parent, [_sighting_row([*ds, *fl], repo, key, v.url, v.closed_at, now)])  # MUT-B1
            results += [{"op": "muted", "url": v.url, "fingerprint": fp, **({"note": v.note} if v.note else {})}
                        for fp in [*fps, *(str(x.candidate.finding.get("fingerprint")) for x in fl)]]  # ISS-B3, OEV-B13
            continue
        p, note, related = v.p, v.note, v.related
        if p["op"] == "create" and issue_cap is not None:  # ICAP-B3 to ICAP-B7: a create goes only while the day's count is under the cap
            today = _today(host, repo, listed, now, counts)
            if today is None or today >= issue_cap:
                _keep_for_cap(p, outbox, results, issue_cap, today, fps[0])
                results += [{"op": "grouped", "fingerprint": fp, "with": fps[0]} for fp in fps[1:]]  # OEV-B17
                results += grouped(None)
                continue
        if p["op"] == "create" and issue_cap is None and (unread := _unread(listed, repo)) is not None:
            _keep_unread(p, outbox, results, unread, fps[0])  # ICAP-B21: unmatched and unmuted, so not sent
            results += [{"op": "grouped", "fingerprint": fp, "with": fps[0]} for fp in fps[1:]]  # OEV-B17
            results += grouped(None)
            continue
        url = None
        if not v.wait:
            with contextlib.suppress(CodeHostError):
                url = _deliver(host, p)
        if url is None:  # refused, or its comment cannot be read: it waits
            outbox.add(p)
            results += [{"op": "queued", "fingerprint": fp} for fp in fps]
            results += grouped(None)
            continue
        _note_delivered(p, host, url, outbox)  # SAC-B7
        _refresh(listed, repo, p, url)  # ISS-B9, JFF-B11: the next cause of this call finds the issue this one opened
        op = {"comment": "commented", "edit_comment": "comment_edited"}.get(str(p["op"]), "filed")
        if op != "filed":
            if v.prebound is None:
                opened.append((repo, int(p["number"]), ds))
        else:
            counts[repo] = counts.get(repo, 0) + 1
            made = re.search(r"/issues/(\d+)/?$", str(url))
            if made is not None:
                opened.append((repo, int(made.group(1)), ds))
        where = {"repo": repo, **({"number": int(p["number"])} if op != "filed" else {})}  # FFD-B5
        results.append({"op": op, "url": url, "fingerprint": fps[0], **where,
                        **({"related": related, "searched": v.searched, "unread": v.unread} if op == "filed" else {}),
                        **({"note": note} if note else {})})
        results += [{"op": "grouped", "url": url, "fingerprint": fp, "with": fps[0]} for fp in fps[1:]]
        results += grouped(url)  # OEV-B10: the report's following findings, recorded with its URL
    for (start, key), end in zip(tagged, [*(s for s, _ in tagged[1:]), len(results)], strict=False):  # one end more than none
        tag(results[start:end], key)
    for (start, report), end in zip(spans, [*(s for s, _ in spans[1:]), len(results)], strict=False):
        for r in results[start:end]:  # OEV-B10: a report's rows keep its events, side, workflow, repository, cause key
            if report and r.get("op") in _ROW_OPS and "events" not in r:
                r.update(report)
    written = set(analyses_written or ())  # LAR-B3: the loop logs' marks, the outbox's sends of this call and its waiting copies
    written |= {(str(r.get("repo")), int(r.get("number") or 0), str(r.get("analysis_id")))
                for r in results if r.get("op") == "analysis_commented"}
    written |= {(str(e.get("repo")), int(e.get("number") or 0), str(e.get("analysis_id")))
                for e in outbox.entries() if e.get("op") == "comment" and e.get("analysis_id")}
    _write_analyses(opened, host, outbox, results, written, dry_run, drafts)  # LAR-B1
    return results
