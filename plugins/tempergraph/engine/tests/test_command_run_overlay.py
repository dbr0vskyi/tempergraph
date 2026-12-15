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
from tempergraph.run.checks import (
    CheckContext,
    GitFacts,
    base_reuse_key,
    command_entries,
    command_run_from,
    reuse_key,
    run_alone,
    run_check,
)
from tempergraph.run.commands import CommandRefusal, CommandRun

from .test_command_turn_checks import _ctx as turn_ctx
from .test_command_turn_checks import _long_store as long_store
from .test_commands_left_to_the_gate import base_repo  # noqa: F401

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
    assert ctx.runs and ctx.runs[-1] is r and r.not_started  # CRR-AC6: the refused run is a command of the check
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


@pytest.mark.parametrize(("overlay", "reason"), [
    ((".git/config",), "overlay path in the git folder"),
    ((".git",), "overlay path in the git folder"),
    ((".GIT/config",), "overlay path in the git folder"),  # a file system that folds case lays it over `.git`
    (("a.py", ".git/config"), "overlay path in the git folder"),
    (("a\x00b.py",), "overlay path holds a NUL byte"),
    (("x" * 256,), "overlay path name too long"),
    (("sub/" + "y" * 256,), "overlay path name too long"),
    (("é" * 128,), "overlay path name too long"),  # 256 bytes
    (("nope.py", "a" * 256), "overlay path name too long"),  # sorted order: the long name comes first
])
def test_cro_ac6_a_git_nul_or_long_path_is_a_refusal_not_an_exception(
        overlay_repo: tuple[Path, str], tmp_path: Path, overlay: tuple[str, ...], reason: str) -> None:
    # CRO-AC6, AC 3
    repo, base = overlay_repo
    bases = tmp_path / "bases"
    ctx = make(repo, tmp_path, base, base_dir=bases)
    r = ctx.run("pwd", at_base=True, overlay=list(overlay))
    assert r.not_started and r.exit_code is None and r.at_base
    assert r.extra["refused"] == reason
    assert not (tmp_path / "out").exists()  # no process was started
    assert not bases.exists() or not list(bases.iterdir())  # no checkout was made


def test_cro_ac6_a_nested_git_folder_and_a_255_byte_name_are_not_refused_by_those_reasons(
        overlay_repo: tuple[Path, str], tmp_path: Path) -> None:
    # CRO-AC6: only a first component `.git` (any letter case) is the git folder
    repo, base = overlay_repo
    ctx = make(repo, tmp_path, base, base_dir=tmp_path / "bases")
    assert ctx.run("pwd", at_base=True, overlay=["sub/.git/x"]).extra["refused"] == "overlay path names no file"
    (repo / ("n" * 255)).write_text("n\n")
    r = ctx.run("pwd", at_base=True, overlay=["n" * 255])
    assert not r.extra.get("refused") and r.finished and r.exit_code == 0


@pytest.mark.parametrize("bad", ["loop.py", "\ud800", "x\udfffy.py"])
def test_cro_ac6_a_link_loop_or_an_unencodable_name_is_a_refusal_not_an_exception(
        overlay_repo: tuple[Path, str], tmp_path: Path, bad: str) -> None:
    # CRO-AC6, AC 3: a lookup that raises ends as `overlay path names no file`
    repo, base = overlay_repo
    os.symlink("loop.py", repo / "loop.py")
    bases = tmp_path / "bases"
    ctx = make(repo, tmp_path, base, base_dir=bases)
    r = ctx.run("pwd", at_base=True, overlay=["a.py", bad])
    assert r.not_started and r.exit_code is None and r.at_base
    assert r.extra["refused"] == "overlay path names no file"
    assert not (tmp_path / "out").exists()  # no process was started
    assert not bases.exists() or not list(bases.iterdir())  # no checkout was made


def test_cro_ac7_more_than_500_distinct_paths_are_refused_before_any_path_is_looked_up(
        overlay_repo: tuple[Path, str], tmp_path: Path) -> None:
    # CRO-AC7, AC 3
    repo, base = overlay_repo
    bases = tmp_path / "bases"
    ctx = make(repo, tmp_path, base, base_dir=bases)
    r = ctx.run("pwd", at_base=True, overlay=[f"missing{i:04d}.py" for i in range(501)])
    assert r.not_started and r.extra["refused"] == "overlay names too many files"
    assert not (tmp_path / "out").exists()
    assert not bases.exists() or not list(bases.iterdir())


def test_cro_ac7_500_paths_start_and_a_path_named_twice_counts_once(
        overlay_repo: tuple[Path, str], tmp_path: Path) -> None:
    # CRO-AC7
    repo, base = overlay_repo
    names = [f"f{i:04d}.txt" for i in range(500)]
    for n in names:
        (repo / n).write_text("x\n")
    ctx = make(repo, tmp_path, base, base_dir=tmp_path / "bases")
    for asked in (names, names + names[:1] * 3):
        r = ctx.run("pwd", at_base=True, overlay=asked)
        assert not r.extra.get("refused") and r.finished and r.exit_code == 0


def test_cro_ac7_files_over_32_mib_in_all_are_refused_and_exactly_32_mib_start(
        overlay_repo: tuple[Path, str], tmp_path: Path) -> None:
    # CRO-AC7, AC 3
    repo, base = overlay_repo
    limit = 33_554_432
    with open(repo / "big1.bin", "wb") as fh:
        fh.truncate(limit - 1)
    (repo / "one.bin").write_bytes(b"x")
    bases = tmp_path / "bases"
    ctx = make(repo, tmp_path, base, base_dir=bases)
    ok = ctx.run("pwd", at_base=True, overlay=["big1.bin", "one.bin"])
    assert not ok.extra.get("refused") and ok.finished
    (repo / "two.bin").write_bytes(b"xy")
    shutil.rmtree(bases, ignore_errors=True)
    shutil.rmtree(tmp_path / "out", ignore_errors=True)
    r = ctx.run("pwd", at_base=True, overlay=["big1.bin", "two.bin"])
    assert r.not_started and r.extra["refused"] == "overlay files too large"
    assert not (tmp_path / "out").exists()
    assert not bases.exists() or not list(bases.iterdir())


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
    ctx.reuse_store = tmp_path / "runs.jsonl"
    first = ctx.run("pwd", at_base=True, reuse=True, overlay=["b.py", "a.py", "b.py"])
    again = ctx.run("pwd", at_base=True, reuse=True, overlay=["a.py", "b.py"])  # the same command, answered from the first
    plain = ctx.run("pwd", at_base=True)
    assert first.finished and not first.reused and first.overlay == ["a.py", "b.py"]
    assert again.reused and again.overlay == ["a.py", "b.py"] and plain.overlay == []
    doc = [r.to_json() for r in ctx.runs]
    assert doc[0]["overlay"] == ["a.py", "b.py"] and doc[1]["overlay"] == ["a.py", "b.py"]
    assert "overlay" not in doc[2]
    entries, count, digest = command_entries(doc)
    assert count == 3 and [e["state"] for e in entries] == ["run", "reused", "run"]
    assert entries[0]["overlay"] == ["a.py", "b.py"] and entries[1]["overlay"] == ["a.py", "b.py"]
    assert "overlay" not in entries[2]
    assert "a\n" not in repr(entries) and "b\n" not in repr(entries)
    assert command_run_from(doc[0]).overlay == ["a.py", "b.py"]
    assert command_run_from(doc[1]).overlay == ["a.py", "b.py"]
    plain_digest = command_entries([doc[2], doc[2], doc[2]])[2]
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


# --- the key, the reuse and the run alone (phase 3) ---------------------------------------------------------------

def count_script(counter: Path) -> str:
    return f"open({str(counter)!r}, 'a').write('x')\nprint('ran')\n"


def starts(counter: Path) -> int:
    return len(counter.read_text()) if counter.exists() else 0


def stored(store: Path) -> list[dict[str, Any]]:
    import json
    return [json.loads(ln) for ln in store.read_text().splitlines()] if store.exists() else []


def test_cro_ac5_an_overlaid_result_is_reused_only_for_the_same_base_command_and_files(
        repo: Path, tmp_path: Path) -> None:
    # CRO-AC5, AC 3: the key holds the base, the command and the named files' bytes and executable bits
    counter = tmp_path / "counter"
    COUNT = count_script(counter)
    (repo / "count.py").write_text(COUNT)
    base = commit_all(repo, "base")
    store = tmp_path / "runs.jsonl"
    cmd = "python count.py"

    def ask(ctx: CheckContext, *, overlay: list[str] | None = None, at_base: bool = True) -> Any:
        ctx.allow = ("python",)
        ctx.reuse_store = store
        return ctx.run(cmd, at_base=at_base, reuse=True, overlay=overlay or [])

    def fresh(tag: str, at: str = base) -> CheckContext:
        return laid_ctx(repo, tmp_path, at, base_dir=tmp_path / f"bases-{tag}", tag=tag)

    plain = ask(fresh("p"))  # a plain run first: an overlaid call is not answered from it
    assert plain.finished and not plain.reused and starts(counter) == 1
    (repo / "count.py").write_text(COUNT + "# in the workspace\n")
    ctx = fresh("a")
    first = ask(ctx, overlay=["count.py"])
    assert first.finished and not first.reused and starts(counter) == 2
    made = len(list((tmp_path / "bases-a").iterdir()))
    again = ask(ctx, overlay=["count.py"])
    assert again.reused and again.overlay == ["count.py"] and starts(counter) == 2
    assert len(list((tmp_path / "bases-a").iterdir())) == made  # no checkout for a reused result
    (repo / "README.md").write_text("another file changed\n")  # not named: another check of the thread, same answer
    other = fresh("b")
    assert ask(other, overlay=["count.py"]).reused and starts(counter) == 2
    assert not (tmp_path / "bases-b").exists() or not list((tmp_path / "bases-b").iterdir())
    assert ask(fresh("c")).reused and starts(counter) == 2  # the plain base result is still its own
    assert not ask(fresh("w"), at_base=False).reused and starts(counter) == 3  # the workspace's is another key
    (repo / "count.py").write_text(COUNT + "# changed again\n")
    assert not ask(fresh("d"), overlay=["count.py"]).reused and starts(counter) == 4
    (repo / "count.py").chmod(0o755)
    assert not ask(fresh("e"), overlay=["count.py"]).reused and starts(counter) == 5
    (repo / "extra.txt").write_text("e\n")
    newer = commit_all(repo, "newer base")
    assert not ask(fresh("f", newer), overlay=["count.py"]).reused and starts(counter) == 6
    # two files named: a change of either one is a new run
    assert not ask(fresh("g"), overlay=["count.py", "extra.txt"]).reused and starts(counter) == 7


def test_cro_ac5_a_killed_overlaid_run_is_stored_under_the_overlay_key_without_asking_for_reuse(
        repo: Path, tmp_path: Path) -> None:
    # CRO-AC5, AC 3, KIL-B1: the row of a kill is written whether or not reuse was asked
    (repo / "f.txt").write_text("f\n")
    base = commit_all(repo, "base")
    (repo / "f.txt").write_text("f in the workspace\n")
    store = tmp_path / "runs.jsonl"
    ctx = laid_ctx(repo, tmp_path, base, base_dir=tmp_path / "bases")
    ctx.allow, ctx.reuse_store = ("sleep",), store
    r = ctx.run("sleep 30", timeout_s=1, at_base=True, overlay=["f.txt"])
    assert r.timed_out and r.at_base and r.overlay == ["f.txt"]
    ctx.run("sleep 30", timeout_s=1, at_base=True)  # the same command, no overlay
    ov_row, plain_row = stored(store)
    assert ov_row["key"] and plain_row["key"] and ov_row["key"] != plain_row["key"]
    assert ov_row["run"]["overlay"] == ["f.txt"] and "overlay" not in plain_row["run"]
    ctx.cleanup()


def test_kil_ac7_a_killed_overlaid_command_is_run_alone_with_its_files_and_answers_only_its_overlay(
        repo: Path, tmp_path: Path) -> None:
    # KIL-AC7, KIL-B9, KIL-B10: the files are laid again; a retry answers only a call with the same overlay
    (repo / "keep.txt").write_text("keep at base\n")
    base = commit_all(repo, "base")
    (repo / "new.txt").write_text("new in the workspace\n")
    store = tmp_path / "runs.jsonl"
    ctx = laid_ctx(repo, tmp_path, base, base_dir=tmp_path / "bases", tag="alone")
    ctx.reuse_store = store
    killed = CommandRun(argv=("cat", "new.txt"), timed_out=True, outcome="killed", prefix="cat", at_base=True,
                        overlay=["new.txt"]).to_json()
    got = run_alone(ctx, killed, tmp_path / "alone" / "1.out", 20)
    assert got is not None and got.finished and got.exit_code == 0 and got.at_base and got.overlay == ["new.txt"]
    assert out(got) == "new in the workspace\n"
    (row,) = stored(store)
    assert row["key"] and row["at_base"] is True and row["run"]["overlay"] == ["new.txt"]
    later = laid_ctx(repo, tmp_path, base, base_dir=tmp_path / "bases2", tag="later")
    later.alone = [got]
    assert later.run("cat new.txt", at_base=True, overlay=["new.txt"]).reused
    assert not later.run("cat new.txt", at_base=True).reused  # no overlay: another call
    assert not later.run("cat new.txt", at_base=True, overlay=["new.txt", "keep.txt"]).reused
    ctx.cleanup()
    later.cleanup()


@pytest.mark.parametrize("path", ["gone.txt", "../x", ".tempergraph/x"])
def test_kil_ac7_a_path_now_refused_gives_no_run_alone(repo: Path, tmp_path: Path, path: str) -> None:
    # KIL-AC7, KIL-B9: the check meets the command as any command
    (repo / "r.txt").write_text("r\n")
    base = commit_all(repo, "base")
    ctx = laid_ctx(repo, tmp_path, base, base_dir=tmp_path / "bases", tag="alone")
    killed = CommandRun(argv=("cat", "README.md"), timed_out=True, outcome="killed", prefix="cat", at_base=True,
                        overlay=[path]).to_json()
    assert run_alone(ctx, killed, tmp_path / "alone" / "1.out", 20) is None
    assert not (tmp_path / "bases").exists() or not list((tmp_path / "bases").iterdir())


def test_kil_ac7_a_preview_leaves_an_overlaid_command_to_the_gate_while_the_turn_is_held(
        base_repo: tuple[Path, str], tmp_path: Path) -> None:  # noqa: F811
    # KIL-AC7, TRN-B16: an overlaid call takes the machine's turn as any command
    repo, base = base_repo
    ctx, calls, held = turn_ctx(repo, tmp_path, base, store=long_store(tmp_path), holder=True)
    ctx.preview = True
    r = ctx.run("sleep 0.2", timeout_s=100, at_base=True, overlay=["README.md"])
    assert r.left_to_gate and r.not_started and r.at_base and r.overlay == ["README.md"] and calls == []
    assert held is not None
    held[0].release()
    free, _, _ = turn_ctx(repo, tmp_path, base, store=long_store(tmp_path), tag="b")
    free.preview = True
    r2 = free.run("sleep 0.2", timeout_s=100, at_base=True, overlay=["README.md"])
    assert r2.finished and not r2.left_to_gate and r2.overlay == ["README.md"]
    ctx.cleanup()
    free.cleanup()


ENV_REASON = "not a base run: environment cannot be cleaned"


def test_cro_ac8_a_looping_link_in_the_environment_refuses_before_a_stored_overlay_result_or_a_held_run(
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # CRO-AC8, CRO-AC5, AC 2, CRO-B5, KIL-B10: the refusal comes before the key, the store and the run held alone; the key
    # holds no environment, so a stored result answers a call whatever entries lead into the two trees
    loop = tmp_path / "loop"
    loop.symlink_to("loop")
    counter = tmp_path / "counter"
    (repo / "count.py").write_text(count_script(counter))
    (repo / "new.txt").write_text("new\n")
    base = commit_all(repo, "base")
    (repo / "count.py").write_text(count_script(counter) + "# in the workspace\n")
    store = tmp_path / "runs.jsonl"
    monkeypatch.delenv("PYTHONPATH", raising=False)

    def fresh(tag: str) -> CheckContext:
        ctx = laid_ctx(repo, tmp_path, base, base_dir=tmp_path / f"bases-{tag}", tag=tag)
        ctx.allow, ctx.reuse_store = ("python", "cat"), store
        return ctx

    first = fresh("a").run("python count.py", at_base=True, reuse=True, overlay=["count.py"])
    assert first.finished and starts(counter) == 1
    killed = CommandRun(argv=("cat", "new.txt"), timed_out=True, outcome="killed", prefix="cat", at_base=True,
                        overlay=["new.txt"]).to_json()
    alone_ctx = fresh("alone")
    held = run_alone(alone_ctx, killed, tmp_path / "alone" / "1.out", 20)
    assert held is not None and held.finished

    # the variable led into the workspace: cleaned, and the stored result and the held run answer as before
    monkeypatch.setenv("PYTHONPATH", str(repo))
    answered = fresh("g").run("python count.py", at_base=True, reuse=True, overlay=["count.py"])
    assert answered.reused and not answered.not_started and starts(counter) == 1
    held_in = fresh("h")
    held_in.alone = [held]
    assert held_in.run("cat new.txt", at_base=True, overlay=["new.txt"]).reused

    # the same two calls, with the variable a looping link: refused, never answered
    monkeypatch.setenv("PYTHONPATH", f"{repo}:{loop}")
    before = {p: p.read_bytes() for p in repo.iterdir() if p.is_file()}
    stored_ctx = fresh("b")
    r = stored_ctx.run("python count.py", at_base=True, reuse=True, overlay=["count.py"])
    assert r.not_started and not r.reused and r.extra["refused"] == ENV_REASON and starts(counter) == 1
    held_ctx = fresh("c")
    held_ctx.alone = [held]
    r2 = held_ctx.run("cat new.txt", at_base=True, overlay=["new.txt"])
    assert r2.not_started and not r2.reused and r2.extra["refused"] == ENV_REASON
    assert run_alone(fresh("d"), killed, tmp_path / "alone" / "2.out", 20) is None
    for tag in "bcd":
        assert not (tmp_path / f"bases-{tag}").exists() or not list((tmp_path / f"bases-{tag}").iterdir())
    assert before == {p: p.read_bytes() for p in repo.iterdir() if p.is_file()}

    # with the variable removed the stored result and the held run answer as before
    monkeypatch.delenv("PYTHONPATH")
    assert fresh("e").run("python count.py", at_base=True, reuse=True, overlay=["count.py"]).reused
    assert starts(counter) == 1
    held_ctx2 = fresh("f")
    held_ctx2.alone = [held]
    assert held_ctx2.run("cat new.txt", at_base=True, overlay=["new.txt"]).reused


def test_crr_ac4_a_call_with_no_overlay_is_as_it_was(repo: Path, tmp_path: Path) -> None:
    # CRR-AC4, AC 4: keys, run, record entry, digest and checkout of a call with no overlay
    (repo / "data.txt").write_text("at base\n")
    base = commit_all(repo, "base")
    (repo / "data.txt").write_text("in the workspace\n")
    store = tmp_path / "runs.jsonl"
    ctx = laid_ctx(repo, tmp_path, base, base_dir=tmp_path / "bases")
    ctx.reuse_store = store
    cmd = ctx.resolve("cat data.txt")
    assert not isinstance(cmd, CommandRefusal)
    at = ctx.run("cat data.txt", at_base=True, reuse=True)
    here = ctx.run("cat data.txt", reuse=True)
    assert out(at) == "at base\n" and out(here) == "in the workspace\n"
    keys = [row["key"] for row in stored(store)]
    assert keys == [base_reuse_key(cmd, repo, base, []), reuse_key(cmd, repo, [])]
    docs = [r.to_json() for r in ctx.runs]
    assert all("overlay" not in d for d in docs)
    entries, _, digest = command_entries(docs)
    assert all("overlay" not in e for e in entries)
    laid = ctx.run("cat data.txt", at_base=True, overlay=["data.txt"])
    assert out(laid) == "in the workspace\n"
    with_overlay = [at.to_json(), laid.to_json()]
    without = [at.to_json(), {**laid.to_json(), "overlay": []}]
    assert command_entries(with_overlay)[2] == command_entries(without)[2]  # the digest holds no overlay
    assert ctx.base_checkout is not None and (ctx.base_checkout / "data.txt").read_text() == "at base\n"  # shared one
    ctx.cleanup()
