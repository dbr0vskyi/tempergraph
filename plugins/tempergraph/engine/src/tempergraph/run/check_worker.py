"""The check worker: a gate's check runs in a child engine process (CHK-B16, ADR `in-process-executors-run-in-a-worker-process`).

The engine sends the check context as one JSON document on standard input. The worker imports the check
by its reference, calls it, normalises the result and writes it as one JSON document on standard output;
anything the check prints goes to standard error. The child is started through the session launcher, so
the limit (`check_timeout_s` plus WORKER_GRACE_S) ends the worker and its whole process tree.
"""

from __future__ import annotations

import contextlib
import copy
import json
import secrets
import shutil
import sys
import tempfile
import time
from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING, Any

from tempergraph.contracts import CheckFinding, CheckResult, EventSink, GateSpec
from tempergraph.package import importer
from tempergraph.run import checks as checkmod
from tempergraph.run import command_turn

if TYPE_CHECKING:
    from tempergraph.executors.launcher import StopRequest

WORKER_GRACE_S = 30
_PRINT_LIMIT = 4_000


class WorkerStopped(Exception):
    """A `now` stop ended the check worker (RCT-B2); the caller ends the attempt with no check outcome."""


def context_doc(gate: GateSpec, ctx: checkmod.CheckContext) -> dict[str, Any]:
    assert gate.check is not None
    g = ctx.git
    return {
        "check": {"module": gate.check.module, "qualname": gate.check.qualname},
        "check_timeout_s": gate.check_timeout_s,
        "gate": {"judged": gate.judge is not None, "on_fail": gate.on_fail, "back_targets": list(gate.back_targets)},
        "sys_path": [p for p in sys.path if p],
        "packages": importer.mapping(),  # private package names (PKG-B15, PKG-B16, PKG-B17 step 3)
        "context": {
            "unit": ctx.unit, "workdir": str(ctx.workdir), "request": ctx.request, "item": ctx.item,
            "visit": ctx.visit, "attempt": ctx.attempt, "preview": ctx.preview,
            "main_checkout": str(ctx.main_checkout) if ctx.main_checkout else None,
            "artifacts": ctx.artifacts, "values": ctx.values, "facts": ctx.facts, "settings": ctx.settings,
            "criteria": list(ctx.criteria), "allow": list(ctx.allow),
            "adjustment": None if ctx.adjustment is None else copy.deepcopy(dict(ctx.adjustment)),  # CTN-B14
            "session": None if ctx.session is None else [dict(c) for c in ctx.session],  # CHK-B24, CHK-B25
            "visit_session": None if ctx.visit_session is None else [dict(c) for c in ctx.visit_session],  # VSR-B1
            "out_dir": str(ctx.out_dir) if ctx.out_dir else None,
            "reuse_store": str(ctx.reuse_store) if ctx.reuse_store else None,
            "defer_share": ctx.defer_share,
            "short_share": ctx.short_share,
            "short_files": ctx.short_files,
            "short_slots": ctx.short_slots,
            "outside_results": ctx.outside_results,  # OCR-B2
            "outside_program_folders": list(ctx.outside_program_folders),  # OSO-B7
            "ceiling": ctx.ceiling,  # CLRD-B3
            "runs_root": str(ctx.runs_root) if ctx.runs_root else None,  # CLRD-B2
            "turn_wait_s": ctx.turn_wait_s,  # TRN-B6: the wait's bound, and where the turn lives (TRN-B1)
            "turn_thread": ctx.turn_thread,
            "turn_lock": str(ctx.turn_lock) if ctx.turn_lock else None,
            "turn_home": str(ctx.turn_home) if ctx.turn_home else None,
            "turn_token": ctx.turn_token or secrets.token_hex(8),  # the worker's own; the engine frees this one (TRN-B3)
            "base_dir": str(ctx.base_dir) if ctx.base_dir else None,
            "outside_dir": str(ctx.outside_dir) if ctx.outside_dir else None,
            "no_reuse_exit_codes": {k: list(v) for k, v in ctx.no_reuse_exit_codes.items()},
            "summary_patterns": dict(ctx.summary_patterns),
            "changed_paths": list(ctx.changed_paths),
            "alone": [r.to_json() for r in ctx.alone],  # KIL-B10: the runs alone the check answers from
            "git": None if g is None else {
                "branch": g.branch, "base": g.base, "head": g.head, "base_head": g.base_head, "own_base": g.own_base,
                "clean": g.clean, "pushed": g.pushed, "changed_paths": list(g.changed_paths),
                "commits_since_base": list(g.commits_since_base)},
        },
    }


def _context_from(doc: dict[str, Any]) -> checkmod.CheckContext:
    c = doc["context"]
    g = c.get("git")
    held = c.get("session")
    visit = c.get("visit_session")
    return checkmod.CheckContext(
        visit_session=tuple(dict(x) for x in visit if isinstance(x, dict)) if isinstance(visit, list) else None,
        session=tuple(dict(x) for x in held if isinstance(x, dict)) if isinstance(held, list) else None,
        changed_paths=tuple(c.get("changed_paths") or ()),
        unit=c["unit"], workdir=Path(c["workdir"]), request=c.get("request") or {}, item=c.get("item"),
        visit=int(c.get("visit", 1)), attempt=int(c.get("attempt", 1)), preview=bool(c.get("preview")),
        main_checkout=Path(c["main_checkout"]) if c.get("main_checkout") else None,
        artifacts=c.get("artifacts") or {}, values=c.get("values") or {}, facts=c.get("facts") or {},
        adjustment=c["adjustment"] if isinstance(c.get("adjustment"), dict) else None,
        settings=c.get("settings") or {}, criteria=tuple(c.get("criteria") or ()), allow=tuple(c.get("allow") or ()),
        out_dir=Path(c["out_dir"]) if c.get("out_dir") else None,
        reuse_store=Path(c["reuse_store"]) if c.get("reuse_store") else None,
        defer_share=float(c.get("defer_share") or 0.8), short_share=float(c.get("short_share") or 0.25),
        short_files=int(c.get("short_files") or 40), short_slots=int(c.get("short_slots") or 2),
        ceiling=float(c.get("ceiling") or 2.0), outside_results=bool(c.get("outside_results")),
        outside_program_folders=tuple(str(p) for p in c.get("outside_program_folders") or ()),
        runs_root=Path(c["runs_root"]) if c.get("runs_root") else None,  # CLRD-B2
        turn_wait_s=float(c.get("turn_wait_s") or 3600.0), turn_thread=str(c.get("turn_thread") or ""),
        turn_lock=Path(c["turn_lock"]) if c.get("turn_lock") else None,
        turn_home=Path(c["turn_home"]) if c.get("turn_home") else None, turn_token=str(c.get("turn_token") or ""),
        base_dir=Path(c["base_dir"]) if c.get("base_dir") else None,
        outside_dir=Path(c["outside_dir"]) if c.get("outside_dir") else None,
        no_reuse_exit_codes={k: tuple(v) for k, v in (c.get("no_reuse_exit_codes") or {}).items()},
        summary_patterns={str(k): str(v) for k, v in (c.get("summary_patterns") or {}).items()},
        alone=[checkmod.command_run_from(r) for r in c.get("alone") or [] if isinstance(r, dict)],
        git=None if g is None else checkmod.GitFacts(
            branch=g.get("branch", ""), base=g.get("base", ""), head=g.get("head", ""),
            base_head=g.get("base_head", ""), own_base=g.get("own_base", ""), clean=bool(g.get("clean", True)), pushed=bool(g.get("pushed")),
            changed_paths=tuple(g.get("changed_paths") or ()),
            commits_since_base=tuple(g.get("commits_since_base") or ())))


def result_from(doc: dict[str, Any]) -> CheckResult:
    return CheckResult(
        result=doc.get("result", "FAIL"), evidence=str(doc.get("evidence") or ""),
        environmental=bool(doc.get("environmental")), untracked_only=bool(doc.get("untracked_only")),
        findings=[CheckFinding(status=f.get("status", "maybe"), criterion=f.get("criterion"),
                               place=f.get("place", ""), fix=f.get("fix", ""), message=f.get("message", ""),
                               kind=f.get("kind") if f.get("kind") in ("substance", "output_contract") else None)
                  for f in doc.get("findings") or []],
        facts=dict(doc.get("facts") or {}), runs=list(doc.get("runs") or []),
        reason=str(doc.get("reason") or ""), evidence_omitted=checkmod.stored_count(doc.get("evidence_omitted")),
        back_to=doc["back_to"] if isinstance(doc.get("back_to"), str) else None,
        cannot_be_met=doc.get("cannot_be_met", {}))  # checked by the engine


def main() -> int:
    """The worker's entry: one document in, one document out."""
    out = sys.stdout
    sys.stdout = sys.stderr  # a check's own prints never mix with the result
    try:
        doc = json.loads(sys.stdin.read())
        for p in reversed(doc.get("sys_path") or []):
            if p not in sys.path:
                sys.path.insert(0, p)
        importer.install(doc.get("packages"))
        from tempergraph.contracts import CallableRef, Criterion, JudgeSpec

        ref = CallableRef(module=doc["check"]["module"], qualname=doc["check"]["qualname"])
        held = doc.get("gate") or {}  # what the engine reads a result against (CNM-B11, CBT-B2)
        gate = GateSpec(
            criteria=tuple(Criterion(text="-", id=c.get("id")) for c in doc["context"].get("criteria") or ()),
            check=ref, check_timeout_s=int(doc["check_timeout_s"]),
            judge=JudgeSpec() if held.get("judged") else None, on_fail=held.get("on_fail") or "retry",
            back_targets=tuple(held.get("back_targets") or ()))
        ctx = _context_from(doc)

        def say(rec: dict[str, Any]) -> None:  # TRN-B15: one line of the wait, before the final document
            out.write(json.dumps({"turn_wait": rec}, default=str) + "\n")
            out.flush()

        ctx.turn_record = say

        def outside(rec: dict[str, Any]) -> None:  # ORD-B1, ORD-B2: one line for each record of an outside call
            out.write(json.dumps({"outside_wait": rec}, default=str) + "\n")
            out.flush()

        ctx.outside_record = outside

        def move(rec: dict[str, Any]) -> None:  # CLRD-B4: one line for each move of the check's limit
            out.write(json.dumps({"limit_move": rec}, default=str) + "\n")
            out.flush()

        ctx.limit_record = move
        res, notes = checkmod.run_check(gate, ctx)
        payload = {"result": checkmod.to_json(res), "notes": notes}
    except Exception as exc:  # noqa: BLE001 - the worker itself failed; the engine reads it as environmental
        payload = {"worker_error": type(exc).__name__}
    out.write(json.dumps(payload, default=str))
    out.flush()
    return 0


def run_in_worker(gate: GateSpec, ctx: checkmod.CheckContext, *, python: str | None = None,
                  on_turn: Callable[[dict[str, Any]], int] | None = None,
                  stop: StopRequest | None = None,
                  on_outside: Callable[[dict[str, Any]], int] | None = None) -> tuple[CheckResult, list[str]]:
    """Run the gate's check in a check worker; a worker past its limit is an environmental FAIL. `on_turn` gets each
    wait record of the worker as it comes (TRN-B15) and answers with the seq it was written under; `on_outside` does
    the same for each record of a call to an outside source (ORD-B1, ORD-B2). `stop` is the
    run's stop object: a `now` request ends the worker's process group (RCT-B2)."""
    if gate.check is None:
        return CheckResult(result="PASS", evidence=""), []
    extra: dict[str, Any] = {} if on_turn is None else {"on_turn": on_turn}
    if on_outside is not None:
        extra["on_outside"] = on_outside
    return run_doc(context_doc(gate, ctx), ctx.workdir, gate.check_timeout_s, f"check-{ctx.unit}-{ctx.attempt}",
                   python=python, stop=stop, **extra)


def run_doc(doc: dict[str, Any], workdir: Path, timeout_s: int, key: str, *, python: str | None = None,
            on_turn: Callable[[dict[str, Any]], int] | None = None,
            stop: StopRequest | None = None,
            on_outside: Callable[[dict[str, Any]], int] | None = None) -> tuple[CheckResult, list[str]]:
    """One worker run of a context document; the check preview sends a stored one (CHK-B17)."""
    base_dir = tempfile.mkdtemp(prefix="tempergraph-base-")  # CHK-B21: outside the workspace, removed below
    try:
        return _run_doc(doc, base_dir, workdir, timeout_s, key, python, on_turn, stop, on_outside)
    finally:
        shutil.rmtree(base_dir, ignore_errors=True)  # a worker ended at its limit leaves no checkout
        _release_turn(doc)  # TRN-B3: the turn is free when the worker returned or was ended


def _release_turn(doc: dict[str, Any]) -> None:
    """Give up the turn this worker may still hold, by the token the engine gave it; any other token, such as one
    another item of the same thread took, is left as it is."""
    c = doc.get("context") or {}
    if c.get("turn_home") and c.get("turn_token"):
        command_turn.release_ended(Path(c["turn_home"]), str(c["turn_token"]))  # TRH-B2: a live command keeps its hold
        command_turn.release_wait(Path(c["turn_home"]), str(c["turn_token"]))  # TRQ-B5: a worker ended leaves the queue


def _run_doc(doc: dict[str, Any], base_dir: str, workdir: Path, timeout_s: int, key: str, python: str | None,
             on_turn: Callable[[dict[str, Any]], int] | None = None,
             stop: StopRequest | None = None,
             on_outside: Callable[[dict[str, Any]], int] | None = None) -> tuple[CheckResult, list[str]]:
    from tempergraph.executors.launcher import LaunchSpec, launch

    doc = {**doc, "context": {**doc["context"], "base_dir": base_dir}}
    payload = json.dumps(doc, default=str).encode()
    spec = LaunchSpec(argv=[python or sys.executable, "-m", "tempergraph.run.check_worker"], stdin_payload=payload,
                      workdir=workdir, timeout_s=timeout_s + WORKER_GRACE_S,
                      session_key=key, prompt_window_s=float(timeout_s))
    got: list[bytes] = []
    waited = [0.0, 0.0]  # seconds of the waits that ended, and the instant the open wait began (0: none)
    seq = [0]  # the seq of the open wait's `waiting` record
    asked_seq = [0]  # the seq of the open outside call's `asked` record (ORD-B2)
    begun: list[dict[str, Any]] = []  # the open wait's `waiting` record
    moved = [0.0]  # CLRD-B4: the seconds the worker's check limit moved by, net of the moves taken back

    def keep(line: bytes) -> list[Any]:
        if line.startswith(b'{"limit_move"'):
            with contextlib.suppress(ValueError, KeyError, TypeError):
                moved[0] += float(dict(json.loads(line)["limit_move"])["extra_s"])
            return []
        if line.startswith(b'{"outside_wait"'):
            try:
                rec = dict(json.loads(line)["outside_wait"])
            except (ValueError, KeyError, TypeError):
                return []
            if rec.get("state") == "ended":
                rec["waiting_seq"] = asked_seq[0]
            if on_outside is not None:
                with contextlib.suppress(Exception):  # observability never changes the run (OVR-B4)
                    n = on_outside(rec)
                    if rec.get("state") == "asked":
                        asked_seq[0] = n
            return []
        if line.startswith(b'{"turn_wait"'):
            try:
                rec = dict(json.loads(line)["turn_wait"])
            except (ValueError, KeyError, TypeError):
                return []
            if rec.get("state") == "waiting":
                waited[1] = time.monotonic()
                begun.clear()
                begun.append(rec)
            elif rec.get("state") == "moved":  # TRQ-B4: a move names its wait and never ends it
                rec.pop("cut_short", None)
                rec["waiting_seq"] = seq[0]
            else:
                waited[0] += float(rec.get("waited_s") or 0.0)
                waited[1] = 0.0
                rec["waiting_seq"] = seq[0]
            if on_turn is not None:
                with contextlib.suppress(Exception):  # observability never changes the run (OVR-B4)
                    n = on_turn(rec)
                    if rec.get("state") == "waiting":
                        seq[0] = n
            return []
        got.append(line)
        return []

    def extra() -> float:  # TRN-B5: a wait is left out of the worker's wall-clock limit, the open one included;
        # CLRD-B4: so are the seconds the check's limit moved by, for every run of a worker
        return waited[0] + (time.monotonic() - waited[1] if waited[1] else 0.0) + moved[0]

    try:
        raw = launch(spec, keep, EventSink(), extra_s=extra, stop=stop)
    finally:
        if on_turn is not None and waited[1] and begun:  # TRN-B24, TRN-B15: a wait cut short by the worker's end is closed here
            with contextlib.suppress(Exception):  # observability never changes the run (OVR-B4)
                rec = {k: v for k, v in begun[0].items() if k not in ("place", "ahead", "holder", "holder_prefix")}
                on_turn({**rec, "state": "spent", "waited_s": time.monotonic() - waited[1],
                         "waiting_seq": seq[0], "cut_short": True})
    if raw.stop_reason is not None or raw.killed:  # CHK-B15, TRH-B2: the engine ended the worker, its commands go too
        c = doc.get("context") or {}
        if c.get("turn_home") and c.get("turn_token"):
            command_turn.end_commands(Path(c["turn_home"]), str(c["turn_token"]))
    if (raw.stop_reason is not None or raw.killed) and stop is not None and stop.is_set():
        raise WorkerStopped(key)  # RCT-B2, RCT-B12: a `now` stop ended the worker; the attempt has no check outcome
    if raw.stop_reason is not None or raw.killed:
        return CheckResult(result="FAIL", evidence=f"check worker ended at its limit of {timeout_s} s",
                           environmental=True), ["check_worker_limit"]
    text = b"".join(got).decode("utf-8", errors="replace").strip()
    try:
        out = json.loads(text) if text else {}
    except ValueError:
        out = {}
    if raw.spawn_error is not None or "result" not in out:
        why = out.get("worker_error") or (type(raw.spawn_error).__name__ if raw.spawn_error else "no result")
        return CheckResult(result="FAIL", evidence=f"check worker failed: {str(why)[:_PRINT_LIMIT]}",
                           environmental=True), [f"check_worker_failed: {why}"]
    return result_from(out["result"]), list(out.get("notes") or [])


if __name__ == "__main__":
    raise SystemExit(main())
