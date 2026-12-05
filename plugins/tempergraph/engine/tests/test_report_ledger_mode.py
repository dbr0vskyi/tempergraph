"""The ledger of reports is created owner-only, as every file of the state root (LOS-B7, LOS-AC1)."""

from __future__ import annotations

import os
import stat
from pathlib import Path

import pytest

from tempergraph.improve import filing, reports
from tempergraph.store.layout import ensure_state_root

from .test_filing import NOW, friction


@pytest.mark.skipif(os.name != "posix", reason="the owner-only rule of LOS-B7 is a POSIX mode")
def test_the_ledger_is_created_0600_whatever_the_umask(tmp_path: Path) -> None:  # LOS-AC1
    root = ensure_state_root(tmp_path / "state")
    old = os.umask(0o022)
    try:
        d = filing.decide(friction(), [], "team/notes")
        reports.record_filing(root, [d], [], [], NOW, held=True, dry_run=False)
        ledger = root / reports.FILE
        assert stat.S_IMODE(ledger.stat().st_mode) == 0o600
        d2 = filing.decide(friction(cause="other_cause", fingerprint="1111222233334444"), [], "team/notes")
        reports.record_filing(root, [d2], [], [], NOW, held=True, dry_run=False)
        assert stat.S_IMODE(ledger.stat().st_mode) == 0o600
        assert len(reports.ledger_rows(root)) == 2
        assert stat.S_IMODE(root.stat().st_mode) == 0o700
    finally:
        os.umask(old)
