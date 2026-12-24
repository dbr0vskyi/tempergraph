"""`improve defect` and `improve defect-withdraw <id>` (PPD-B1 to PPD-B9): record a defect found after a run passed.

Neither verb calls a model or a code host. The writer comes from the caller's provenance, never from an option. Exit 0,
or 2 for a refusal that names an option and never prints its value.
"""

from __future__ import annotations

import argparse
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


def add_defect_parsers(isub: Any) -> None:
    from tempergraph.cli.main import _caller_options
    from tempergraph.improve import defects

    df = isub.add_parser("defect", help="record a defect found after a run passed, against a finished thread, or "
                                        "import many from a file of JSON lines; no model is called")
    df.add_argument("thread", nargs="?", default=None, help="the finished thread the defect was found in")
    df.add_argument("--thread", dest="thread_opt", default=None, help="the same as the thread argument")
    df.add_argument("--unit", default=None, help="the unit the defect belongs to")
    df.add_argument("--criterion", default=None, help="the criterion id that should have caught it, or none")
    df.add_argument("--kind", default=None, help=f"one of {', '.join(defects.KINDS)}")
    df.add_argument("--severity", default=None, help=f"one of {', '.join(defects.SEVERITIES)}")
    df.add_argument("--decidable", default=None, help="could a program have decided it: yes, partly or no")
    df.add_argument("--fix-commit", default=None, help="the full commit id that fixed it")
    df.add_argument("--note", default=None, help="a free-text note; kept on this machine only")
    df.add_argument("--file", default=None, help="import many records from a file of JSON lines, all checked first")
    df.add_argument("--json", action="store_true", help="print the records as JSON")
    _caller_options(df)
    dw = isub.add_parser("defect-withdraw", help="withdraw a defect record by its id; the record stays, marked "
                                                 "withdrawn; no model is called")
    dw.add_argument("id", help="the id of the record")
    dw.add_argument("--json", action="store_true", help="print the withdrawal as JSON")
    _caller_options(dw)
    ds = isub.add_parser("defects", help="read the defect records of a thread, or the table of criteria of a "
                                         "workflow with --workflow; read-only, no model or code host")
    ds.add_argument("thread", nargs="?", default=None, help="the thread whose records are listed")
    ds.add_argument("--workflow", default=None, help="the workflow whose criteria are tabled")
    ds.add_argument("--json", action="store_true", help="print the reading as JSON")


def cmd_defects(env: Any, a: argparse.Namespace) -> int:
    """PPD-B10, PPD-B11, PPD-B13: reads the state root only."""
    from tempergraph.cli.main import UsageError, _emit, _one, _root
    from tempergraph.improve import defect_figures as fig

    if (a.thread is None) == (a.workflow is None):
        raise UsageError("give a thread, or --workflow, and not both")
    root = _root(env)
    if a.workflow is not None:
        doc = fig.table(root, str(a.workflow))
        text = fig.table_text(doc)
    else:
        from tempergraph.durability.status import split_thread
        from tempergraph.improve import defects
        from tempergraph.store.layout import run_dir

        thread = str(a.thread)
        held = any(r.get("thread") == thread for r in defects.read(root))  # a thread whose folder is gone still lists
        try:
            _spec, thread = _one(env, thread)
            if not (run_dir(root, *split_thread(thread)) / "run.jsonl").is_file() and not held:
                raise UsageError(f"{thread!r} is not a thread of the state root")
        except UsageError:
            if not held:
                raise
        doc = fig.listing(root, thread)
        text = fig.listing_text(doc)
    if a.json:
        _emit(env, doc)
    else:
        env.out.write(text)
    return 0


def cmd_defect(env: Any, a: argparse.Namespace) -> int:
    from tempergraph.cli.main import UsageError, _emit, _root
    from tempergraph.improve import defects

    caller = env.caller(a)  # PPD-B4: read once, before any write
    writer = "person" if caller.get("kind") == "person" else "agent"
    root, now = _root(env), datetime.now(UTC)
    try:
        if a.file is not None:
            if any(v is not None for v in (a.thread, a.thread_opt, a.unit, a.criterion, a.kind, a.severity,
                                           a.decidable, a.fix_commit, a.note)):
                raise defects.DefectRefused("--file cannot be combined with the options of one record")
            rows = defects.import_lines(root, env.catalog.specs, Path(a.file), writer, now)
        else:
            if a.thread is not None and a.thread_opt is not None and a.thread != a.thread_opt:
                raise defects.DefectRefused("the thread argument and --thread name different threads")
            fields = defects.validate(root, env.catalog.specs, {
                "thread": a.thread_opt if a.thread_opt is not None else a.thread, "unit": a.unit,
                "criterion": a.criterion, "kind": a.kind, "severity": a.severity, "decidable": a.decidable,
                "fix_commit": a.fix_commit, "note": a.note})
            rows = [defects.record(root, fields, writer, now)]
    except defects.DefectRefused as exc:
        raise UsageError(str(exc)) from exc
    _hand_over(env, root, rows)  # PPD-B20: the loop's pass; the exit code and the output do not depend on it
    if a.json:
        _emit(env, {"schema_version": 1, "added": len(rows), "records": rows, "caller": caller})
    else:
        for r in rows:
            env.out.write(f"recorded {r['id']} {r['thread']} {r['unit']} {r['criterion']} {r['defect_kind']} "
                          f"{r['severity']} {r['decidable']} by {r['writer']}\n")
        if not rows:
            env.out.write("nothing added\n")
    return 0


def _hand_over(env: Any, root: Path, rows: list[dict[str, Any]]) -> None:
    """One pass of the loop for each thread the written records belong to, never after a withdrawal."""
    from tempergraph.improve import defects

    by_thread: dict[str, list[str]] = {}
    for r in rows:
        try:
            by_thread.setdefault(str(r["thread"]), []).append(
                str(defects.finding(r, str(r["thread"]), str(r["workflow"]))["fingerprint"]))
        except Exception:  # noqa: BLE001 - the loop never stops a verb
            continue
    written = False
    for thread, fingerprints in by_thread.items():
        spec = env.catalog.specs.get(thread.split("/", 1)[0])
        if spec is not None:  # a ticket for each thread, the loop given them once
            written |= defects.hand_to_loop(root, spec, thread.split("/", 1)[1], thread, fingerprints, env.registry,
                                            settle=False)
    if written:
        defects.settle_loop(env.registry)


def cmd_defect_withdraw(env: Any, a: argparse.Namespace) -> int:
    from tempergraph.cli.main import UsageError, _emit, _root
    from tempergraph.improve import defects

    caller = env.caller(a)
    try:
        row = defects.withdraw(_root(env), str(a.id), datetime.now(UTC))
    except defects.DefectRefused as exc:
        raise UsageError(str(exc)) from exc
    if a.json:
        _emit(env, {"schema_version": 1, "withdrawn": row, "caller": caller})
    else:
        env.out.write(f"withdrew {row['record']} at {row['recorded_at']}\n")
    return 0
