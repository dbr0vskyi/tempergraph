"""A command at the base with named workspace files laid over the checkout (CRO-B1 to CRO-B5; CRO-AC1 to CRO-AC5)."""

from __future__ import annotations

import os
import shutil
import subprocess
import time
from pathlib import Path
from typing import Any

import pytest

from tempergraph.api import CheckResult, callable_ref
from tempergraph.contracts import Criterion, GateSpec
from tempergraph.run import check_worker
from tempergraph.run.check_worker import run_in_worker
from tempergraph.run.checks import CheckContext, GitFacts, command_entries, command_run_from, run_check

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


# --- the checkout with the files laid (phase 2) -------------------------------------------------------------------

LAID = ("cat", "cp", "stat", "pwd", "python -m m")


def laid_ctx(repo: Path, tmp_path: Path, base: str, *, base_dir: Path | None = None, workdir: Path | None = None,
             tag: str = "a") -> CheckContext:
    return CheckContext(unit="draft", workdir=workdir or repo, request={}, allow=LAID,
                        git=GitFacts(base=base, head=g(repo, "rev-parse", "HEAD").strip()),
                        out_dir=tmp_path / f"out-{tag}", base_dir=base_dir, deadline_at=time.monotonic() + 120)


def commit_all(repo: Path, message: str) -> str:
    g(repo, "add", "-A")
    g(repo, "commit", "-q", "-m", message)
    return g(repo, "rev-parse", "HEAD").strip()


def state(repo: Path) -> tuple[str, ...]:
    return (g(repo, "status", "--porcelain"), g(repo, "ls-files", "-s"), g(repo, "branch", "--list"),
            g(repo, "worktree", "list"), g(repo, "for-each-ref"))


def out(r: object) -> str:
    return Path(r.output_path).read_text()  # type: ignore[attr-defined]


def test_cro_ac1_the_command_sees_the_base_and_exactly_the_named_files(repo: Path, tmp_path: Path) -> None:
    # CRO-AC1, AC 1: a named file shows the workspace's bytes, any other file the base's
    (repo / "other.txt").write_text("other at base\n")
    (repo / "tool.sh").write_text("#!/bin/sh\n")
    base = commit_all(repo, "base")
    (repo / "README.md").write_text("changed in the workspace\n")
    (repo / "new.txt").write_text("added in the workspace\n")
    (repo / "other.txt").write_text("other changed, not named\n")
    (repo / "tool.sh").chmod(0o755)
    before = state(repo)
    ctx = laid_ctx(repo, tmp_path, base, base_dir=tmp_path / "bases")
    named = ["tool.sh", "new.txt", "README.md"]
    seen = ctx.run("cat README.md new.txt other.txt", at_base=True, overlay=named)
    assert seen.at_base and seen.finished and seen.exit_code == 0
    assert out(seen) == "changed in the workspace\nadded in the workspace\nother at base\n"
    mode = ctx.run("stat -c %A tool.sh", at_base=True, overlay=named)
    assert out(mode).startswith("-rwx")
    plain = ctx.run("cat README.md other.txt", at_base=True)  # the shared checkout never holds the files
    assert out(plain) == "scratch\nother at base\n"
    missing = ctx.run("cat new.txt", at_base=True)
    assert missing.exit_code != 0
    assert state(repo) == before and (repo / "README.md").read_text() == "changed in the workspace\n"


def test_cro_ac1_paths_are_relative_to_a_workspace_that_is_a_folder_of_a_repository(
        repo: Path, tmp_path: Path) -> None:
    # CRO-AC1, CRE-B7: paths relative to the workspace; a Python path is tested in the checkout with the files laid
    pkg = repo / "pkg"
    pkg.mkdir()
    (pkg / "f.txt").write_text("f at base\n")
    base = commit_all(repo, "base")
    (pkg / "f.txt").write_text("f in the workspace\n")
    (pkg / "lib").mkdir()
    (pkg / "lib" / "m.py").write_text("print('from lib')\n")
    ctx = laid_ctx(repo, tmp_path, base, workdir=pkg, base_dir=tmp_path / "bases")
    r = ctx.run("cat f.txt", at_base=True, overlay=["f.txt"])
    assert out(r) == "f in the workspace\n"
    py = ctx.run("python -m m", at_base=True, python_path=["lib"], overlay=["lib/m.py"])  # `lib` is not at the base
    assert py.finished and py.exit_code == 0 and out(py).strip() == "from lib"
    assert not ctx.run("python -m m", at_base=True, python_path=["lib"]).finished  # with no file laid it is not


def test_cro_ac4_the_workspace_and_its_git_state_are_as_before_and_the_checkout_is_gone(
        repo: Path, tmp_path: Path) -> None:
    # CRO-AC4, AC 2: a command that overwrites a named file, in a check that returns
    (repo / "a.txt").write_text("a at base\n")
    base = commit_all(repo, "base")
    (repo / "a.txt").write_text("a in the workspace\n")
    before = state(repo)
    bases = tmp_path / "bases"
    ctx = laid_ctx(repo, tmp_path, base, base_dir=bases)
    r = ctx.run("cp README.md a.txt", at_base=True, overlay=["a.txt"])
    assert r.finished and r.exit_code == 0
    assert (repo / "a.txt").read_text() == "a in the workspace\n" and state(repo) == before
    assert list(bases.iterdir())  # there while the check runs
    ctx.cleanup()
    assert not list(bases.iterdir())
    own = laid_ctx(repo, tmp_path, base, tag="own")  # no folder given: the context makes one and removes it
    own.run("cp README.md a.txt", at_base=True, overlay=["a.txt"])
    folder = own._own_dir
    assert folder is not None and folder.exists()
    own.cleanup()
    assert not folder.exists() and state(repo) == before


def overlay_then_raise(ctx: Any) -> CheckResult:
    ctx.run("cp README.md a.txt", at_base=True, overlay=["a.txt"])
    raise RuntimeError("after the overlaid run")


def overlay_then_hang(ctx: Any) -> CheckResult:
    ctx.run("cp README.md a.txt", at_base=True, overlay=["a.txt"])
    seen = ctx.base_dir
    Path(ctx.settings["seen"]).write_text(f"{seen} {len(list(seen.iterdir())) if seen else 0}")
    time.sleep(60)
    return CheckResult(result="PASS")


def gate_of(fn: Any, timeout: int = 60) -> GateSpec:
    return GateSpec(check=callable_ref(fn), check_timeout_s=timeout, criteria=(Criterion(text="x", id="c-file"),))


def test_cro_ac4_the_checkout_is_gone_after_a_check_raises_or_is_ended(
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # CRO-AC4, AC 2: a check that raises, and one ended at its limit
    (repo / "a.txt").write_text("a at base\n")
    base = commit_all(repo, "base")
    (repo / "a.txt").write_text("a in the workspace\n")
    before = state(repo)
    bases = tmp_path / "bases"
    res, notes = run_check(gate_of(overlay_then_raise), laid_ctx(repo, tmp_path, base, base_dir=bases))
    assert res.result == "FAIL" and notes == ["check_raised: RuntimeError"]
    assert not list(bases.iterdir())
    assert (repo / "a.txt").read_text() == "a in the workspace\n" and state(repo) == before
    monkeypatch.setattr(check_worker, "WORKER_GRACE_S", 1)
    seen = tmp_path / "seen.txt"
    ctx = laid_ctx(repo, tmp_path, base, base_dir=tmp_path / "bases2", tag="b")
    ctx.settings = {"seen": str(seen)}
    res, notes = run_in_worker(gate_of(overlay_then_hang, timeout=8), ctx)
    assert res.result == "FAIL" and notes == ["check_worker_limit"]
    assert seen.read_text().split()[1] == "1"  # the checkout was there while the worker ran
    assert not (tmp_path / "bases2").exists()  # the worker removes its folder with everything made under it
    assert (repo / "a.txt").read_text() == "a in the workspace\n" and state(repo) == before


def test_cro_ac4_a_link_of_the_base_is_replaced_never_written_through(repo: Path, tmp_path: Path) -> None:
    # CRO-AC4, AC 2: the base holds a symbolic link at the named path
    outside = tmp_path / "outside.txt"
    outside.write_text("outside\n")
    os.symlink(outside, repo / "lnk.txt")
    base = commit_all(repo, "base")
    (repo / "lnk.txt").unlink()
    (repo / "lnk.txt").write_text("regular file in the workspace\n")
    ctx = laid_ctx(repo, tmp_path, base, base_dir=tmp_path / "bases")
    r = ctx.run("cat lnk.txt", at_base=True, overlay=["lnk.txt"])
    assert out(r) == "regular file in the workspace\n"
    assert outside.read_text() == "outside\n"
    ctx.run("cp README.md lnk.txt", at_base=True, overlay=["lnk.txt"])
    assert outside.read_text() == "outside\n"


def test_cro_ac4_a_place_that_cannot_be_laid_does_not_start_and_leaves_nothing(repo: Path, tmp_path: Path) -> None:
    # CRO-AC4, CHK-B19: a folder at the place, a file or a link as parent, and a folder only the files would create
    (repo / "d").mkdir()
    (repo / "d" / "x.txt").write_text("x\n")
    (repo / "p").write_text("a file at the base\n")
    (repo / "real").mkdir()
    (repo / "real" / "k.txt").write_text("k\n")
    os.symlink(repo / "real", repo / "ld")
    base = commit_all(repo, "base")
    shutil.rmtree(repo / "d")
    (repo / "d").write_text("a file now\n")
    (repo / "p").unlink()
    (repo / "p").mkdir()
    (repo / "p" / "x.txt").write_text("under p\n")
    (repo / "ld").unlink()
    (repo / "ld").mkdir()
    (repo / "ld" / "x.txt").write_text("under ld\n")
    (repo / "newdir").mkdir()
    (repo / "newdir" / "f.txt").write_text("f\n")
    before = state(repo)
    bases = tmp_path / "bases"
    ctx = laid_ctx(repo, tmp_path, base, base_dir=bases)
    for named in (["d"], ["p/x.txt"], ["ld/x.txt"]):
        r = ctx.run("pwd", at_base=True, overlay=named)
        assert r.not_started and r.at_base and r.exit_code is None
        assert not list(bases.iterdir())
    folder = ctx.run("cd newdir && pwd", at_base=True, overlay=["newdir/f.txt"])
    assert folder.not_started and folder.at_base and folder.exit_code is None
    assert not list(bases.iterdir()) and (tmp_path / "out-a").exists() is False
    assert state(repo) == before
