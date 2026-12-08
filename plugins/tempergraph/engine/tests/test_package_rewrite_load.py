"""A package load reads the source as it is (PKG-B16, PKG-AC11; task t1 AC 1 and AC 4)."""

from __future__ import annotations

import importlib.util
import os
import py_compile
from pathlib import Path

from tempergraph.package.loader import load_package
from tempergraph.run import checks as checkmod
from tempergraph.run.check_worker import run_in_worker

from .fixtures.packages import minimal_package

NAME = "ledger-notes"
MODULE = "ledger_notes"


def _snapshot(root: Path) -> dict[str, bytes]:
    return {str(p.relative_to(root)): p.read_bytes() for p in sorted(root.rglob("*")) if p.is_file()}


def test_pkg_ac11_a_same_size_same_second_rewrite_builds_the_rewritten_declaration(tmp_path: Path, repo: Path) -> None:
    """PKG-AC11 (AC 1, AC 4): a compiled copy of the first declaration, whose recorded modification time and size
    equal the rewritten source's, is not read: the second load builds the rewritten workflow and writes nothing."""
    root = minimal_package(tmp_path, NAME)
    decl = root / "workflow" / MODULE / "__init__.py"
    first = load_package(root)
    assert first.spec.issue_repository == "acme/release-notes"
    gate = first.spec.units["draft"].gate
    assert gate.check is not None
    # the gate's check runs in a child process that imports the package by reference, as a verification does
    result, _ = run_in_worker(gate, checkmod.CheckContext(unit="draft", workdir=repo, request={}))
    assert result.result == "PASS"

    # a compiled copy of the first text sits beside the declaration, whether or not the worker wrote one
    py_compile.compile(str(decl), doraise=True)
    assert Path(importlib.util.cache_from_source(str(decl))).is_file()

    # a rewrite of the same number of bytes, with the declaration's exact modification time put back
    stat = decl.stat()
    old = decl.read_text(encoding="utf-8")
    new = old.replace('issue_repository="acme/release-notes"', 'issue_repository="acme/release-notez"')
    assert new != old and len(new.encode()) == len(old.encode())
    decl.write_text(new, encoding="utf-8")
    os.utime(decl, ns=(stat.st_atime_ns, stat.st_mtime_ns))
    assert (decl.stat().st_mtime_ns, decl.stat().st_size) == (stat.st_mtime_ns, stat.st_size)

    before = _snapshot(root)
    second = load_package(root)
    assert second.spec.issue_repository == "acme/release-notez"
    assert _snapshot(root) == before  # the load adds, removes and changes no file of the package
