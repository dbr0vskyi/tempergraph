"""`improve filed [--json]` and `improve fix <fingerprint> [--commit] [--version] [--json]` (FFR-B1 to FFR-B14).

`filed` lists every fingerprint the loop filed an issue for, read-only, from the state root alone. `fix` is the only
one of the two that writes: one fix record under `improve/`. Neither builds a code host, starts a session or prints a
text of a run. Exit 0, or 2 for a refusal.
"""

from __future__ import annotations

import argparse
from datetime import UTC, datetime
from typing import Any


def add_filed_parsers(isub: Any) -> None:
    fl = isub.add_parser("filed", help="the fingerprints the loop filed an issue for, count first, with their fix "
                                       "and recurrence state; read-only, asks no code host")
    fl.add_argument("--json", action="store_true", help="print the filed findings as JSON")
    fx = isub.add_parser("fix", help="record a fix for a fingerprint (a commit, a workflow version or both); the "
                                     "only one of `improve filed` and `improve fix` that writes")
    fx.add_argument("fingerprint", help="the fingerprint of a finding, as `improve filed` lists it")
    fx.add_argument("--commit", default=None, help="the full commit id of the fix")
    fx.add_argument("--version", default=None, help="the workflow version that holds the fix")
    fx.add_argument("--json", action="store_true", help="print the fix record as JSON")
    from tempergraph.cli.main import _caller_options

    _caller_options(fx)


def cmd_filed(env: Any, a: argparse.Namespace) -> int:
    from tempergraph.cli.main import _emit, _root
    from tempergraph.improve import fixes

    rows = fixes.filed(_root(env))
    if a.json:
        _emit(env, fixes.document(rows))
    else:
        env.out.write(fixes.text(rows))
    return 0


def cmd_fix(env: Any, a: argparse.Namespace) -> int:
    from tempergraph.cli.main import UsageError, _emit, _root
    from tempergraph.improve import fixes

    caller = env.caller(a)  # PRV-B13: read once, before anything is written
    root = _root(env)
    try:
        fixes.validate(a.commit, a.version)
        if fixes.workflow_of(root, str(a.fingerprint)) is None:
            raise fixes.FixRefused("no finding of the state root holds that fingerprint")
        row, added = fixes.record(root, str(a.fingerprint), a.commit, a.version, datetime.now(UTC))
    except fixes.FixRefused as exc:
        raise UsageError(str(exc)) from exc
    if a.json:
        _emit(env, {"schema_version": 1, "added": added, "fix": row, "caller": caller})
    else:
        env.out.write(f"{'recorded' if added else 'already recorded'} fix of {row['workflow']} {row['fingerprint']} "
                      f"commit {row['commit'] or '-'} version {row['version'] or '-'} at {row['recorded_at']}\n")
    return 0
