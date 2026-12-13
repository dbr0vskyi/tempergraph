"""A command at the base with named workspace files laid over the checkout (CRO-B1 to CRO-B5; CRO-AC1 to CRO-AC5)."""

from __future__ import annotations

import os
import subprocess
import time
from pathlib import Path

import pytest

from tempergraph.run.checks import CheckContext, GitFacts, command_entries, command_run_from

ALLOW = ("git show", "git status", "pwd")


def g(repo: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True, text=True).stdout


def make(repo: Path, tmp_path: Path, base: str | None, *, base_dir: Path | None = None) -> CheckContext:
    return CheckContext(unit="draft", workdir=repo, request={}, allow=ALLOW,
                        git=GitFacts(base=base or "", head=g(repo, "rev-parse", "HEAD").strip()),
                        out_dir=tmp_path / "out", base_dir=base_dir, deadline_at=time.monotonic() + 120)


@pytest.fixture
def overlay_repo(repo: Path) -> tuple[Path, str]:
    """A repository with a base commit, and after it a changed file, an added file and a folder."""
    base = g(repo, "rev-parse", "HEAD").strip()
    (repo / "a.py").write_text("a\n")
    (repo / "b.py").write_text("b\n")
    (repo / "sub").mkdir()
    (repo / "sub" / "c.py").write_text("c\n")
    (repo / ".tempergraph").mkdir()
    (repo / ".tempergraph" / "x").write_text("state\n")
    (repo / ".tempergraph-check").mkdir()
    (repo / ".tempergraph-check" / "y").write_text("out\n")
    outside = repo.parent / f"{repo.name}-outside.txt"
    outside.write_text("outside\n")
    os.symlink(outside, repo / "link.py")
    return repo, base


def _refused(ctx: CheckContext, tmp_path: Path, bases: Path, *overlay: str, at_base: bool = True) -> str:
    r = ctx.run("pwd", at_base=at_base, overlay=list(overlay))
    assert r.not_started and r.exit_code is None
    assert r.at_base is at_base
    assert ctx.runs == []  # CRE-B4: the refused run is returned, not added
    assert not (tmp_path / "out").exists()  # no process was started
    assert not bases.exists() or not list(bases.iterdir())  # no checkout was made
    return str(r.extra["refused"])


@pytest.mark.parametrize(("overlay", "reason"), [
    (("nope.py",), "overlay path names no file"),
    (("sub",), "overlay path names no file"),
    (("a.py", "nope.py"), "overlay path names no file"),
    (("../x",), "overlay path outside the workspace"),
    (("/etc/passwd",), "overlay path outside the workspace"),
    (("link.py",), "overlay path outside the workspace"),
    ((".tempergraph/x",), "overlay path in the state root"),
    (("a.py", ".tempergraph/x"), "overlay path in the state root"),
    (("b.py", "../x", "nope.py"), "overlay path outside the workspace"),
])
def test_cro_ac2_a_path_that_cannot_be_laid_refuses_the_run(
        overlay_repo: tuple[Path, str], tmp_path: Path, overlay: tuple[str, ...], reason: str) -> None:
    # CRO-AC2, AC 2
    repo, base = overlay_repo
    bases = tmp_path / "bases"
    ctx = make(repo, tmp_path, base, base_dir=bases)
    assert _refused(ctx, tmp_path, bases, *overlay) == reason


def test_cro_ac2_the_default_output_folder_is_not_the_state_root(
        overlay_repo: tuple[Path, str], tmp_path: Path) -> None:
    # CRO-AC2: `.tempergraph-check` is an ordinary folder name
    repo, base = overlay_repo
    ctx = make(repo, tmp_path, base, base_dir=tmp_path / "bases")
    r = ctx.run("pwd", at_base=True, overlay=[".tempergraph-check/y"])
    assert r.extra.get("refused") != "overlay path in the state root"


def test_cro_ac3_an_overlay_needs_a_run_at_the_base(overlay_repo: tuple[Path, str], tmp_path: Path) -> None:
    # CRO-AC3, AC 2
    repo, base = overlay_repo
    bases = tmp_path / "bases"
    ctx = make(repo, tmp_path, base, base_dir=bases)
    assert _refused(ctx, tmp_path, bases, "a.py", at_base=False) == "overlay needs at_base"
    assert _refused(ctx, tmp_path, bases, "nope.py", at_base=False) == "overlay needs at_base"  # before any path
    plain = ctx.run("pwd", overlay=[])
    assert plain.finished and not plain.at_base and plain.exit_code == 0


def test_cro_ac3_no_base_commit_stays_not_started_at_the_base(overlay_repo: tuple[Path, str], tmp_path: Path) -> None:
    # CRO-AC3, AC 2
    repo, _ = overlay_repo
    bases = tmp_path / "bases"
    ctx = make(repo, tmp_path, "", base_dir=bases)
    r = ctx.run("pwd", at_base=True, overlay=["a.py"])
    assert r.not_started and r.at_base and r.exit_code is None
    assert not bases.exists() or not list(bases.iterdir())
    assert ctx.runs == [r]


def test_crr_ac5_the_paths_are_on_the_run_and_the_record_entry(
        overlay_repo: tuple[Path, str], tmp_path: Path) -> None:
    # CRR-AC5, AC 3: the paths sorted, once, never content; a run with none holds no `overlay`
    repo, base = overlay_repo
    ctx = make(repo, tmp_path, base, base_dir=tmp_path / "bases")
    first = ctx.run("pwd", at_base=True, overlay=["b.py", "a.py", "b.py"])
    plain = ctx.run("pwd", at_base=True)
    assert first.overlay == ["a.py", "b.py"] and plain.overlay == []
    doc = [r.to_json() for r in ctx.runs]
    assert doc[0]["overlay"] == ["a.py", "b.py"] and "overlay" not in doc[1]
    entries, count, digest = command_entries(doc)
    assert count == 2 and entries[0]["overlay"] == ["a.py", "b.py"] and "overlay" not in entries[1]
    assert "a\n" not in repr(entries) and "b\n" not in repr(entries)
    assert command_run_from(doc[0]).overlay == ["a.py", "b.py"]
    plain_digest = command_entries([doc[1], doc[1]])[2]
    assert digest == plain_digest  # the digest holds no overlay
