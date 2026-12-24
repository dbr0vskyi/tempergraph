"""The record store of a defect found after a run passed (PPD-B1 to PPD-B9).

A record is one line of `improve/defects.jsonl` in the state root: ids, closed words, a commit, a writer and a time,
never a text. A withdrawal is a second line that names the record; nothing is edited. A free-text note is kept apart,
in `improve/defect-notes.jsonl`, owner-only, and read only by the listing of a thread's records. Writing starts no model
session.
"""

from __future__ import annotations

import json
import os
import uuid
from collections.abc import Mapping, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from tempergraph.contracts import RunOptions, WorkflowSpec
from tempergraph.executors.registry import Registry
from tempergraph.improve.fixes import _COMMIT
from tempergraph.improve.held import _lines, _when
from tempergraph.improve.report_sets import DEFECT_KINDS

STORE = "improve/defects.jsonl"
LOCK = "improve/defects.lock"
NOTES = "improve/defect-notes.jsonl"
KIND = "defect_recorded"
WITHDRAWN = "defect_withdrawn"
KINDS = DEFECT_KINDS
SEVERITIES = ("blocked_merge", "fixed_before_merge", "noted")
DECIDABLE = ("yes", "partly", "no")
MEMBERS = ("thread", "unit", "criterion", "kind", "severity", "decidable", "fix_commit", "note")
REQUIRED = ("thread", "unit", "criterion", "kind", "severity", "decidable")
NOTE_CAP = 2_000
MAX_LINES = 5_000
MAX_BYTES = 1 << 20
PAUSED = 3


class DefectRefused(ValueError):
    """A refusal that names an option or a line and never prints a value; the verb turns it into exit 2."""


def _finished(root: Path, workflow: str, task: str) -> tuple[dict[str, Any], dict[str, Any]] | None:
    """The last `run_started` and the closing `run_exit` of a finished thread of the state root: one whose last
    segment record is a `run_exit` that is not a pause. None for any other."""
    from tempergraph.run.events import records
    from tempergraph.store.layout import run_dir

    log = run_dir(root, workflow, task) / "run.jsonl"
    try:
        segments = [r for r in records(log) if r.get("kind") in ("run_started", "run_exit")]
    except OSError:
        return None
    if not segments or segments[-1]["kind"] != "run_exit" or segments[-1].get("exit_code") == PAUSED:
        return None
    started: Mapping[str, Any] = next((r for r in reversed(segments) if r["kind"] == "run_started"), {})
    return dict(started), dict(segments[-1])


class _Names:
    """What the workflow version of each thread declares, read once for a call."""

    def __init__(self) -> None:
        self._seen: dict[str, tuple[set[str], set[str], dict[str, str]]] = {}

    def of(self, root: Path, spec: WorkflowSpec, workflow: str, task: str
           ) -> tuple[set[str], set[str], dict[str, str]]:
        """The units and criterion ids of the version the thread ran on: the package content the thread holds (TPC-B1),
        its sub-workflows' too, else, for what it holds none of, the registered workflow. With them, the workflow each
        sub-workflow unit of the parent declares."""
        from tempergraph.improve import child
        from tempergraph.improve.record import unit_decls
        from tempergraph.model import subworkflow
        from tempergraph.package import held
        from tempergraph.store.layout import run_dir

        folder = run_dir(root, workflow, task)
        key = str(folder)
        if key not in self._seen:
            try:
                kept = held.load_held(folder, spec.name)
                parent = kept.spec if kept is not None else spec
                with subworkflow.holding({p.name: p for p in (folder / held.CONTENT).glob("[!.]*")}):
                    names = child.declared_names(parent)
                units, criteria = set(map(str, names["units"])), set(map(str, names["criteria"]))
                children: dict[str, str] = {}
                for unit in subworkflow.units_of(parent):  # a held child the registry no longer names is declared too
                    rec = parent.units[unit].subworkflow
                    if rec is not None:
                        children[unit] = rec.workflow
                    kid = held.load_held(folder, rec.workflow) if rec is not None else None
                    if kid is None:
                        continue
                    units |= {f"{unit}/{u}" for u in kid.spec.units}
                    criteria |= {str(c["id"]) for d in unit_decls(kid.spec).values() for c in d["criteria"]}
                    if kid.spec.outcome is not None:
                        criteria |= {str(c.id) for c in kid.spec.outcome.final}
            except Exception as exc:  # noqa: BLE001 - a version that cannot be read refuses, it never writes
                raise DefectRefused("--thread names a workflow version that cannot be read") from exc
            self._seen[key] = (units, criteria, children)
        return self._seen[key]


def validate(root: Path, specs: Mapping[str, WorkflowSpec], row: Mapping[str, Any], names: _Names | None = None
             ) -> dict[str, Any]:
    """PPD-B2, PPD-B3: the checks in order (words, thread, version, unit, criterion, commit); returns the fields of the
    record with the canonical thread, or raises a refusal that names the option and never the value."""
    from tempergraph.durability.status import Selector, select, split_thread

    names = names or _Names()
    for member, option, allowed in (("kind", "--kind", KINDS), ("severity", "--severity", SEVERITIES),
                                    ("decidable", "--decidable", DECIDABLE)):
        value = row.get(member)
        if value is None:
            raise DefectRefused(f"{option} is missing")
        if value not in allowed:
            raise DefectRefused(f"{option} is not one of {', '.join(allowed)}")
    for member, option in (("thread", "--thread"), ("unit", "--unit"), ("criterion", "--criterion")):
        if not isinstance(row.get(member), str) or not row.get(member):
            raise DefectRefused(f"{option} is missing")
    value = str(row["thread"])
    found = [] if value in specs else select(root, specs, Selector(value=value))  # a workflow name is no thread
    if len(found) != 1:
        raise DefectRefused("--thread is not a finished thread of the state root")
    spec, thread = found[0]
    workflow, task = split_thread(thread)
    segment = _finished(root, workflow, task)
    if segment is None:
        raise DefectRefused("--thread is not a finished thread of the state root")
    started, ended = segment
    units, criteria, children = names.of(root, spec, workflow, task)
    if row["unit"] not in units:
        raise DefectRefused("--unit is not a unit of the thread's workflow version")
    if row["criterion"] != "none" and row["criterion"] not in criteria:
        raise DefectRefused("--criterion is neither none nor a criterion of the thread's workflow version")
    commit = row.get("fix_commit")
    if commit is not None and (not isinstance(commit, str) or not _COMMIT.fullmatch(commit)):
        raise DefectRefused("--fix-commit is not a full commit id (40 or 64 lowercase hexadecimal digits)")
    note = row.get("note")
    if note is not None and not isinstance(note, str):
        raise DefectRefused("--note is not text")
    child: dict[str, Any] = {}
    path = str(row["unit"]).rpartition("/")[0]
    if path in children:  # `<child>/<unit>`: the child as the run started it, else as the parent declares it
        kid = (started.get("children") or {}).get(path) or {}
        child = {"child": path, "child_workflow": kid.get("workflow") or children[path],
                 "child_version": kid.get("workflow_version")}
    return {"thread": thread, "workflow": workflow, "unit": row["unit"], "criterion": row["criterion"],
            "defect_kind": row["kind"], "severity": row["severity"], "decidable": row["decidable"],
            "fix_commit": commit, "note": note, "run_ended_at": ended.get("ts"),
            "workflow_version": started.get("workflow_version"), **child}


def _stamp(now: datetime) -> str:
    return now.astimezone(UTC).isoformat(timespec="seconds")


def _append(path: Path, rows: Sequence[Mapping[str, Any]], mode: int | None = None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    torn = path.is_file() and path.stat().st_size > 0 and not path.read_bytes().endswith(b"\n")
    text = ("\n" if torn else "") + "".join(json.dumps(r) + "\n" for r in rows)
    if mode is None:
        with path.open("a", encoding="utf-8") as fh:  # a torn last line must not swallow this one
            fh.write(text)
        return
    fd = os.open(path, os.O_WRONLY | os.O_APPEND | os.O_CREAT, mode)
    with os.fdopen(fd, "a", encoding="utf-8") as fh:
        fh.write(text)


def _store(root: Path) -> list[dict[str, Any]]:
    return [r for r in _lines(root / STORE) if r.get("id") or r.get("record")]


def _make(fields: Mapping[str, Any], writer: str, now: datetime) -> tuple[dict[str, Any], str | None]:
    row = {"kind": KIND, "schema_version": 1, "id": uuid.uuid4().hex[:12],
           **{k: v for k, v in fields.items() if k != "note"}, "writer": writer, "recorded_at": _stamp(now)}
    return row, fields.get("note")


def _note_line(record_id: str, note: str, now: datetime) -> dict[str, Any]:
    from tempergraph.security.scrub import scrub

    return {"kind": "defect_note", "schema_version": 1, "id": record_id, "note": scrub(note)[:NOTE_CAP],
            "recorded_at": _stamp(now)}


def _task_of(thread: str) -> str:
    return thread.split("/", 1)[1] if "/" in thread else thread


def finding(rec: Mapping[str, Any], thread: str, workflow: str) -> dict[str, Any]:
    """PPD-B15 to PPD-B17, PPD-B23, PPD-B25: the one fault finding of a record. The fingerprint reads workflow, kind and
    criterion alone (the unit slot is fixed empty); the time is that of the recorded run, so a record written after a fix
    about an earlier run is no sighting since it. A record on a sub-workflow's unit is the child workflow's."""
    from tempergraph.improve import causes
    from tempergraph.improve.record import child_owner, fingerprint

    owner: dict[str, Any] = {}
    unit = rec.get("unit")
    path = rec.get("child")
    if path:
        kid = {"workflow": rec.get("child_workflow"), "workflow_version": rec.get("child_version")}
        owner = child_owner(workflow, path, {str(path): kid})
        unit = str(unit).removeprefix(f"{path}/")
    name = str(owner.get("workflow") or workflow)
    cause = f"defect:{rec.get('defect_kind')}:{rec.get('criterion') or 'none'}"
    c = causes.cause_of(cause)
    return {"kind": "finding", "thread": thread, "unit": unit, "cause": cause, "class": c.klass,
            "side": c.side, "count": 1, "remedy": c.remedy, "fingerprint": fingerprint("workflow", name, cause, ""),
            "at": rec.get("run_ended_at"), "lens": "defect", "writer": rec.get("writer"), "defect_id": rec.get("id"),
            "workflow": name, "workflow_version": rec.get("workflow_version"), **owner}


def _keep_findings(root: Path, rows: Sequence[Mapping[str, Any]]) -> None:
    from tempergraph.improve.record import append_findings

    for row in rows:
        thread = str(row["thread"])
        workflow = str(row.get("workflow") or thread.split("/", 1)[0])
        append_findings(root, workflow, _task_of(thread), thread, [finding(row, thread, workflow)])


def _drop_finding(root: Path, rec: Mapping[str, Any]) -> None:
    from tempergraph.improve.record import findings_lock, findings_path, read_findings, write_findings

    thread = str(rec["thread"])
    workflow = str(rec.get("workflow") or thread.split("/", 1)[0])
    task = _task_of(thread)
    if not findings_path(root, workflow, task).is_file():
        return
    with findings_lock(root):  # PPD-B27: read and write with no other writer of the document between
        held = read_findings(root, workflow, task)
        kept = [f for f in held if f.get("defect_id") != rec.get("id")]
        if len(kept) != len(held):
            write_findings(root, workflow, task, thread, kept)


def _repair(root: Path, threads: Sequence[str]) -> None:
    """PPD-B27: a record the store holds whose finding is missing (a write that stopped between the store and the
    findings, or a document another writer overwrote) gets it again; a withdrawn record gets none. Read once for the
    store, once for each thread's document."""
    from tempergraph.improve.record import findings_lock, findings_path, read_findings, write_findings

    rows = _store(root)
    gone = {r.get("record") for r in rows if r.get("kind") == WITHDRAWN}
    for thread in dict.fromkeys(threads):
        mine = [r for r in rows if r.get("kind") == KIND and r.get("thread") == thread and r.get("id") not in gone]
        if not mine:
            continue
        workflow = str(mine[0].get("workflow") or thread.split("/", 1)[0])
        task = _task_of(thread)
        with findings_lock(root):
            held = read_findings(root, workflow, task) if findings_path(root, workflow, task).is_file() else []
            have = {f.get("defect_id") for f in held}
            lost = [finding(r, thread, workflow) for r in mine if r.get("id") not in have]
            if lost:
                write_findings(root, workflow, task, thread, [*held, *lost])


def _write(root: Path, made: Sequence[tuple[dict[str, Any], str | None]], now: datetime) -> None:
    """The notes first (an orphan note names no record and is read by none), then the store, then the findings: a
    stop after the store leaves a record whose finding the next write or import of its thread repairs (PPD-B27)."""
    notes = [_note_line(row["id"], note, now) for row, note in made if note]
    if notes:
        _append(root / NOTES, notes, 0o600)
    _append(root / STORE, [row for row, _ in made])
    _keep_findings(root, [row for row, _ in made])


def record(root: Path, fields: Mapping[str, Any], writer: str, now: datetime) -> dict[str, Any]:
    """PPD-B1, PPD-B5, PPD-B7: appends one record (and its note, scrubbed and cut) under the store's lock."""
    from tempergraph.durability.lock import exclusive

    made = _make(fields, writer, now)
    with exclusive(root / LOCK):
        _repair(root, [str(fields["thread"])])
        _write(root, [made], now)
    return made[0]


def _key(r: Mapping[str, Any]) -> tuple[Any, ...]:
    return (r.get("thread"), r.get("unit"), r.get("criterion"), r.get("defect_kind"), r.get("severity"),
            r.get("decidable"), r.get("fix_commit"))


def import_lines(root: Path, specs: Mapping[str, WorkflowSpec], path: Path, writer: str, now: datetime
                 ) -> list[dict[str, Any]]:
    """PPD-B8, PPD-B9: every line is checked before any is written; a bad line refuses the whole file. Adds only the
    lines beyond the records of the store that match them (a withdrawn record counting); returns the records added."""
    from tempergraph.durability.lock import exclusive

    try:
        if path.stat().st_size > MAX_BYTES:
            raise DefectRefused("--file is larger than 1 MiB")
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise DefectRefused("--file cannot be read") from exc
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    if len(lines) > MAX_LINES:
        raise DefectRefused("--file has more than 5,000 lines")
    names = _Names()
    checked: list[dict[str, Any]] = []
    for number, ln in enumerate(lines, 1):
        try:
            obj = json.loads(ln) if ln.strip() else None
        except ValueError:
            obj = None
        if not isinstance(obj, dict):
            raise DefectRefused(f"line {number} is not a JSON object")
        if any(k not in MEMBERS for k in obj) or any(k not in obj for k in REQUIRED):
            raise DefectRefused(f"line {number} has a missing or unknown member")
        try:
            checked.append(validate(root, specs, obj, names))
        except DefectRefused as exc:
            raise DefectRefused(f"line {number}: {exc}") from exc
    with exclusive(root / LOCK):
        have: dict[tuple[Any, ...], int] = {}
        for r in _store(root):
            if r.get("kind") == KIND:
                have[_key(r)] = have.get(_key(r), 0) + 1
        seen: dict[tuple[Any, ...], int] = {}
        made = []
        for fields in checked:
            k = _key({**fields})
            seen[k] = seen.get(k, 0) + 1
            if seen[k] > have.get(k, 0):
                made.append(_make(fields, writer, now))
        _repair(root, [str(f["thread"]) for f in checked])  # also when nothing is added: a second import mends a first
        if made:
            _write(root, made, now)
    return [row for row, _ in made]


def withdraw(root: Path, record_id: str, now: datetime) -> dict[str, Any]:
    """PPD-B6: appends a withdrawal that names the record; an id no record holds, or a withdrawn record, is refused."""
    from tempergraph.durability.lock import exclusive

    with exclusive(root / LOCK):
        rows = _store(root)
        held = [r for r in rows if r.get("kind") == KIND and r.get("id") == record_id]
        if not held:
            raise DefectRefused("no record holds that id")
        if any(r.get("kind") == WITHDRAWN and r.get("record") == record_id for r in rows):
            raise DefectRefused("that record is already withdrawn")
        row = {"kind": WITHDRAWN, "schema_version": 1, "record": record_id, "recorded_at": _stamp(now)}
        _append(root / STORE, [row])
        _drop_finding(root, held[0])
    return row


def _options(root: Path, spec: WorkflowSpec, thread: str) -> RunOptions:
    """The settings snapshot of the thread's last checkpoint; empty for a thread that holds none."""
    from tempergraph.durability.status import _read

    snap, _ = _read(root, spec, thread)
    held = ((snap.values or {}).get("run") or {}).get("options") or {}
    return RunOptions(settings={k: dict(v) for k, v in (held.get("settings") or {}).items()},
                      profiles=tuple(held.get("profiles") or ()))


def hand_to_loop(root: Path, spec: WorkflowSpec, task_id: str, thread: str, fingerprints: Sequence[str],
                 registry: Registry | None = None, *, settle: bool = True) -> bool:
    """PPD-B20: a pass of the loop of its own for the findings a write made: a ticket with the lens `defect` and no
    session. The dry run, the hold and the issue cap are those a final exit of the thread takes. Nothing here stops a
    verb: a failed pass is swallowed and the record stays written. Returns whether a ticket was written; `settle` False
    leaves it waiting, for a caller that writes tickets for many threads and settles once (`settle_loop`)."""
    from tempergraph.improve import child

    if child.mode() == "off" or spec.builtin or not fingerprints:
        return False
    try:
        from tempergraph.run import runner

        filing = runner.loop_filing(root, spec, task_id, None, _options(root, spec, thread))
        ticket = child.hand_off(root, spec, task_id, thread, {"fingerprints": sorted(set(fingerprints))},
                                judge_executor=spec.default_executor, defect=True, **filing)
        if ticket is None:
            return False
        if settle:
            settle_loop(registry)
        return True
    except Exception:  # noqa: BLE001 - the loop never stops a verb
        return False


def settle_loop(registry: Registry | None = None) -> None:
    """PPD-B20: gives the waiting tickets to the loop once: drained here in the inline mode, one detached process for
    all of them otherwise (one drain claims every waiting ticket)."""
    from tempergraph.improve import child

    try:
        if child.mode() == "inline":
            child.drain(registry=registry, host=lambda: child.GhCodeHost())
        else:
            child.launch()
    except Exception:  # noqa: BLE001 - the loop never stops a verb
        return


def read(root: Path) -> list[dict[str, Any]]:
    """The records in file order, each marked `withdrawn` when a withdrawal names it; a torn line is skipped."""
    rows = _store(root)
    gone = {r["record"] for r in rows if r.get("kind") == WITHDRAWN}
    return [{**r, "withdrawn": r["id"] in gone} for r in rows
            if r.get("kind") == KIND and _when(r.get("recorded_at")) is not None]
