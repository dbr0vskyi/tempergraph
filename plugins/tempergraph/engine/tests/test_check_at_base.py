"""A command run at the run's base commit (CHK-B18 to CHK-B21; CHK-AC8 to CHK-AC11)."""

from __future__ import annotations

import dataclasses
import json
import os
import subprocess
import time
from pathlib import Path
from typing import Any

import pytest

from tempergraph.api import CheckResult, callable_ref
from tempergraph.constants import ExitCode
from tempergraph.contracts import Criterion, GateSpec
from tempergraph.executors.standins import standin
from tempergraph.run import check_worker
from tempergraph.run.check_worker import run_in_worker
from tempergraph.run.checks import CheckContext, GitFacts, run_check
from tempergraph.store.layout import run_dir, state_root_path

from .test_check_repeat import idle, spec_of, steps, writes
from .test_run import go, records

ALLOW = ("git show", "git status", "pwd", "python -m timeit")
ABSENT = "git show HEAD:absent.txt"  # exits 128 in a workspace and at the base alike


def g(repo: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True, text=True).stdout


def commit(repo: Path, name: str, text: str) -> str:
    path = repo / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    g(repo, "add", name)
    g(repo, "commit", "-q", "-m", f"add {name}")
    return g(repo, "rev-parse", "HEAD").strip()


def repo_state(repo: Path) -> tuple[str, str, str]:
    return g(repo, "worktree", "list"), g(repo, "branch", "--list"), g(repo, "status", "--porcelain")


def make(repo: Path, tmp_path: Path, base: str | None, *, store: Path | None = None, visit: int = 1, attempt: int = 1,
         base_dir: Path | None = None, tag: str = "a") -> CheckContext:
    return CheckContext(unit="draft", workdir=repo, request={}, visit=visit, attempt=attempt, allow=ALLOW,
                        git=GitFacts(base=base or "", head=g(repo, "rev-parse", "HEAD").strip()),
                        out_dir=tmp_path / f"out-{tag}", reuse_store=store, base_dir=base_dir,
                        deadline_at=time.monotonic() + 120)


@pytest.fixture
def base_repo(repo: Path) -> tuple[Path, str]:
    """A repository whose base commit holds README.md and where.txt, with a commit and an uncommitted edit after it."""
    base = commit(repo, "where.txt", str(repo))
    commit(repo, "sub/inner.txt", "inner at head\n")
    (repo / "README.md").write_text("committed later\n")
    g(repo, "commit", "-q", "-am", "edit README")
    (repo / "README.md").write_text("uncommitted edit\n")
    (repo / "extra.txt").write_text("untracked\n")
    return repo, base


def test_a_run_at_the_base_sees_the_base_commit(base_repo: tuple[Path, str], tmp_path: Path) -> None:
    # CHK-AC8, AC 1
    repo, base = base_repo
    before = repo_state(repo)
    ctx = make(repo, tmp_path, base, base_dir=tmp_path / "bases")
    here = ctx.run("git show HEAD:sub/inner.txt")
    there = ctx.run("git show HEAD:sub/inner.txt", at_base=True)
    assert here.exit_code == 0 and not here.at_base
    assert there.at_base and there.finished and there.exit_code != 0  # the base commit has no sub/inner.txt
    shown = ctx.run("git show HEAD:README.md", at_base=True)
    assert shown.at_base and shown.exit_code == 0
    assert Path(shown.output_path).read_text() == "scratch\n"  # the file as the base commit has it
    assert shown.to_json()["at_base"] is True and here.to_json()["at_base"] is False
    assert repo_state(repo) == before and (repo / "README.md").read_text() == "uncommitted edit\n"
    assert [r.at_base for r in ctx.runs] == [False, True, True]


def test_a_run_at_the_base_starts_in_the_same_folder(repo: Path, tmp_path: Path) -> None:
    # CHK-AC8: `cd sub && ...` starts in `sub` of the base checkout
    base = commit(repo, "sub/inside.txt", "x")
    commit(repo, "sub/later.txt", "y")
    ctx = make(repo, tmp_path, base, base_dir=tmp_path / "bases")
    got = ctx.run("cd sub && pwd", at_base=True)
    assert got.at_base and got.exit_code == 0 and got.tail == "<workdir>/sub"
    listed = ctx.run("cd sub && git status --short", at_base=True)
    assert listed.at_base and listed.exit_code == 0 and listed.tail == ""  # a clean checkout of the base commit


def test_a_run_at_the_base_that_cannot_start_starts_nothing(repo: Path, tmp_path: Path) -> None:
    # CHK-AC8: no base commit, a base commit that is not a full commit id, a folder the base commit lacks
    before = repo_state(repo)
    bases = tmp_path / "bases"
    head = g(repo, "rev-parse", "HEAD").strip()
    for base in ("", "main", head[:12], "--upload-pack=x"):
        ctx = make(repo, tmp_path, base, base_dir=bases)
        r = ctx.run("git show HEAD:README.md", at_base=True)
        assert r.not_started and r.at_base and r.exit_code is None, base
        assert ctx.runs == [r]
    ctx = make(repo, tmp_path, head, base_dir=bases)
    r = ctx.run("cd newpkg && git show HEAD:x", at_base=True)
    assert r.not_started and r.at_base
    assert not bases.exists() or not list(bases.iterdir())  # nothing was checked out
    assert repo_state(repo) == before


def test_a_run_at_the_base_shows_no_path_of_the_workspace(base_repo: tuple[Path, str], tmp_path: Path) -> None:
    # CHK-AC4: the tail and program path hold neither the workspace nor the checkout path
    repo, base = base_repo
    ctx = make(repo, tmp_path, base, base_dir=tmp_path / "bases")
    printed = ctx.run("git show HEAD:where.txt", at_base=True)  # a file of the base commit that names the workspace
    where = ctx.run("pwd", at_base=True)
    for r in (printed, where):
        assert r.at_base and r.exit_code == 0
        for text in (r.tail, r.program_path):
            assert str(repo) not in text and str(tmp_path / "bases") not in text
    assert printed.tail == "<workdir>" and where.tail == "<workdir>"


def test_a_run_at_the_base_is_reused_in_the_visit(base_repo: tuple[Path, str], tmp_path: Path) -> None:
    # CHK-AC9, AC 5: no process, no checkout, although the workspace changed
    repo, base = base_repo
    store = tmp_path / "runs.jsonl"
    first = make(repo, tmp_path, base, store=store, base_dir=tmp_path / "b1", tag="1")
    a = first.run("git show HEAD:README.md", reuse=True, at_base=True)
    assert a.at_base and not a.reused and a.exit_code == 0
    (repo / "extra.txt").write_text("changed between the attempts\n")
    second = make(repo, tmp_path, base, store=store, attempt=2, base_dir=tmp_path / "b2", tag="2")
    b = second.run("git show HEAD:README.md", reuse=True, at_base=True)
    assert b.reused and b.at_base and b.exit_code == 0
    assert not (tmp_path / "b2").exists() or not list((tmp_path / "b2").iterdir())  # no checkout for a hit
    assert second.base_checkout is None
    nxt = make(repo, tmp_path, base, store=store, visit=2, base_dir=tmp_path / "b3", tag="3")
    c = nxt.run("git show HEAD:README.md", reuse=True, at_base=True)
    assert c.reused and c.at_base and nxt.base_checkout is None  # CHK-AC9: the key holds no visit, so the next visit reuses it
    other = make(repo, tmp_path, base, store=store, base_dir=tmp_path / "b4", tag="4")
    assert not other.run("git show HEAD:README.md", reuse=False, at_base=True).reused  # reuse is asked for


def test_a_run_killed_at_the_limit_is_recorded_and_never_reused(base_repo: tuple[Path, str], tmp_path: Path) -> None:
    # CHK-AC9, KIL-AC3: starts again after a run killed at the limit, and each kill leaves its row
    repo, base = base_repo
    store = tmp_path / "runs.jsonl"
    cmd = "python -m timeit -n 1000000000 pass"
    for n in (1, 2):
        ctx = make(repo, tmp_path, base, store=store, base_dir=tmp_path / f"b{n}", tag=str(n))
        r = ctx.run(cmd, timeout_s=1, reuse=True, at_base=True)
        assert r.at_base and r.timed_out and not r.finished and not r.reused
    rows = [json.loads(ln) for ln in store.read_text().splitlines()]
    assert len(rows) == 2 and all(x["run"]["outcome"] == "killed" and x["at_base"] is True for x in rows)


def test_a_run_at_the_base_is_shared_by_the_units_of_a_thread(base_repo: tuple[Path, str], tmp_path: Path) -> None:
    # CHK-AC9, AC 3: the key holds argv, program, python path and base commit, and neither unit nor visit
    repo, base = base_repo
    store = tmp_path / "runs.jsonl"
    cmd = "git show HEAD:README.md"
    first = make(repo, tmp_path, base, store=store, base_dir=tmp_path / "b1", tag="1")
    a = first.run(cmd, reuse=True, at_base=True)
    assert a.at_base and not a.reused and a.exit_code == 0
    second = make(repo, tmp_path, base, store=store, base_dir=tmp_path / "b2", tag="2")
    second.unit = "review"
    b = second.run(cmd, reuse=True, at_base=True)
    assert b.reused and b.at_base and b.exit_code == 0
    assert second.base_checkout is None
    assert not (tmp_path / "b2").exists() or not list((tmp_path / "b2").iterdir())
    # each of these starts again
    later = commit(repo, "later.txt", "later\n")
    other_base = make(repo, tmp_path, later, store=store, base_dir=tmp_path / "b3", tag="3")
    other_base.unit = "review"
    assert not other_base.run(cmd, reuse=True, at_base=True).reused  # another base commit
    other_args = make(repo, tmp_path, base, store=store, base_dir=tmp_path / "b4", tag="4")
    other_args.unit = "review"
    assert not other_args.run("git show HEAD:where.txt", reuse=True, at_base=True).reused  # another argument list
    a_dir = repo / "a"
    a_dir.mkdir(exist_ok=True)
    (a_dir / "keep.txt").write_text("a\n")
    g(repo, "add", "a/keep.txt")
    g(repo, "commit", "-q", "-m", "add a")
    pbase = g(repo, "rev-parse", "HEAD").strip()
    s2 = tmp_path / "runs2.jsonl"
    p1 = make(repo, tmp_path, pbase, store=s2, base_dir=tmp_path / "b5", tag="5")
    assert not p1.run(cmd, reuse=True, at_base=True, python_path=["a"]).reused
    p2 = make(repo, tmp_path, pbase, store=s2, base_dir=tmp_path / "b6", tag="6")
    p2.unit = "review"
    assert not p2.run(cmd, reuse=True, at_base=True, python_path=[]).reused  # another python path
    foreign = make(repo, tmp_path, base, store=tmp_path / "other-thread.jsonl", base_dir=tmp_path / "b7", tag="7")
    foreign.unit = "review"
    assert not foreign.run(cmd, reuse=True, at_base=True).reused  # a store of another thread
    # a run killed at its limit is never returned
    kstore = tmp_path / "killed.jsonl"
    slow = "python -m timeit -n 1000000000 pass"
    for n, unit in enumerate(("draft", "review")):
        ctx = make(repo, tmp_path, base, store=kstore, base_dir=tmp_path / f"k{n}", tag=f"k{n}")
        ctx.unit = unit
        r = ctx.run(slow, timeout_s=1, reuse=True, at_base=True)
        assert r.timed_out and not r.reused
    rows = [json.loads(ln) for ln in kstore.read_text().splitlines()]
    assert len(rows) == 2 and all(x["run"]["outcome"] == "killed" for x in rows)


def test_a_base_result_reused_by_another_unit_takes_no_turn_and_no_seconds(base_repo: tuple[Path, str],
                                                                           tmp_path: Path) -> None:
    # CHK-AC9, AC 5 (R7): a hit leaves the limit and the machine's turn untouched
    repo, base = base_repo
    store = tmp_path / "runs.jsonl"
    cmd = "git show HEAD:README.md"
    assert not make(repo, tmp_path, base, store=store, base_dir=tmp_path / "b1", tag="1").run(
        cmd, reuse=True, at_base=True).reused
    ctx = make(repo, tmp_path, base, store=store, base_dir=tmp_path / "b2", tag="2")
    ctx.unit = "review"
    records_: list[dict[str, Any]] = []
    ctx.gate_limit_s = 60.0
    ctx.turn_home, ctx.turn_lock, ctx.turn_thread = tmp_path / "turn", tmp_path / "lock", "wf/me"
    ctx.turn_record = records_.append
    deadline, moved = ctx.deadline_at, ctx.moved_s
    got = ctx.run(cmd, reuse=True, at_base=True)
    assert got.reused and ctx.runs == [got]
    assert ctx.deadline_at == deadline and ctx.moved_s == moved
    assert records_ == []
    assert not (tmp_path / "turn").exists() or not any((tmp_path / "turn").iterdir())


def test_a_workspace_key_never_matches_a_base_key(base_repo: tuple[Path, str], tmp_path: Path) -> None:
    # CHK-AC1: the two kinds of run are stored apart
    repo, base = base_repo
    store = tmp_path / "runs.jsonl"
    cmd = "git show HEAD:README.md"
    ws = make(repo, tmp_path, base, store=store, base_dir=tmp_path / "b1", tag="1").run(cmd, reuse=True)
    assert not ws.reused and not ws.at_base
    at = make(repo, tmp_path, base, store=store, base_dir=tmp_path / "b2", tag="2").run(cmd, reuse=True, at_base=True)
    assert at.at_base and not at.reused  # the workspace run is not the base run
    again = make(repo, tmp_path, base, store=store, base_dir=tmp_path / "b3", tag="3").run(cmd, reuse=True)
    assert again.reused and not again.at_base  # and the base run is not the workspace run
    assert {json.loads(ln)["at_base"] for ln in store.read_text().splitlines()} == {False, True}


def test_a_run_at_the_base_holds_and_reuses_by_its_python_path(base_repo: tuple[Path, str], tmp_path: Path) -> None:
    # CRE-AC5: the base key holds the python path
    repo, base = base_repo
    store = tmp_path / "runs.jsonl"
    cmd = "git show HEAD:README.md"
    commit(repo, "a/keep.txt", "a\n")
    base = commit(repo, "b/keep.txt", "b\n")  # the folders of a run at the base are the base commit's (CRE-B7)
    first = make(repo, tmp_path, base, store=store, base_dir=tmp_path / "b1", tag="1")
    a = first.run(cmd, reuse=True, at_base=True, python_path=["a"])
    assert a.at_base and not a.reused and a.python_path == ["a"]
    same = make(repo, tmp_path, base, store=store, base_dir=tmp_path / "b2", tag="2")
    b = same.run(cmd, reuse=True, at_base=True, python_path=["a"])
    assert b.reused and b.python_path == ["a"]
    for other in ([], ["b"]):
        ctx = make(repo, tmp_path, base, store=store, base_dir=tmp_path / "b3", tag="3")
        assert not ctx.run(cmd, reuse=True, at_base=True, python_path=other).reused, other
    bad = make(repo, tmp_path, base, store=store, base_dir=tmp_path / "b4", tag="4")
    r = bad.run(cmd, reuse=True, at_base=True, python_path=["../x"])
    assert r.not_started and r.extra["refused"] == "python path outside the workspace"


def test_cre_ac6_a_run_at_the_base_imports_from_the_base_checkouts_own_folders(repo: Path, tmp_path: Path,
                                                                                monkeypatch: pytest.MonkeyPatch) -> None:
    # CRE-AC6 (CRE-B7)
    monkeypatch.delenv("PYTHONPATH", raising=False)
    commit(repo, "imp.py", "import marker_mod\nprint('VALUE=' + marker_mod.VALUE)\n")
    commit(repo, "gone/keep.txt", "only at the base\n")
    base = commit(repo, "lib/marker_mod.py", "VALUE = 'base'\n")
    commit(repo, "lib/marker_mod.py", "VALUE = 'head'\n")
    commit(repo, "new/keep.txt", "only at the head\n")
    g(repo, "rm", "-q", "-r", "gone")
    g(repo, "commit", "-q", "-m", "remove gone")
    ctx = make(repo, tmp_path, base, base_dir=tmp_path / "bases")
    ctx.allow = ("python imp.py",)
    here = ctx.run("python imp.py", python_path=["lib"])
    there = ctx.run("python imp.py", at_base=True, python_path=["lib"])
    assert "VALUE=head" in Path(here.output_path).read_text()
    assert there.at_base and there.exit_code == 0 and "VALUE=base" in Path(there.output_path).read_text()
    kept = ctx.run("python imp.py", at_base=True, python_path=["lib", "gone"])  # a folder only the base commit holds
    assert kept.exit_code == 0 and "VALUE=base" in Path(kept.output_path).read_text()
    before = len(ctx.runs)
    late = ctx.run("python imp.py", at_base=True, python_path=["new"])  # a folder only the head holds
    assert late.not_started and late.at_base and late.extra["refused"] == "python path outside the workspace"
    assert len(ctx.runs) == before + 1  # CRR-AC6: the refused run is a command of the check
    assert ctx.runs[-1] is late and ctx.runs[-1].not_started
    ctx.cleanup()


def test_cre_ac7_a_command_in_the_workspace_gets_the_same_environment_around_a_base_call(
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # CRE-AC7 (CRE-B8), AC 4: a call at the base does not change what an ordinary command receives
    outside = tmp_path / "outside"
    outside.mkdir()
    monkeypatch.setenv("PYTHONPATH", f"{repo}{os.pathsep}{outside}")
    commit(repo, "showenv.py", "import os\nfor k in sorted(os.environ):\n    print(k + '=' + os.environ[k])\n")
    base = g(repo, "rev-parse", "HEAD").strip()
    commit(repo, "later.txt", "later\n")

    def printed(ctx: CheckContext) -> str:
        r = ctx.run("python showenv.py")
        assert r.exit_code == 0 and not r.at_base
        return Path(r.output_path).read_text()

    plain = make(repo, tmp_path, base, base_dir=tmp_path / "b0", tag="0")
    plain.allow = ("python showenv.py",)
    expected = printed(plain)
    ctx = make(repo, tmp_path, base, base_dir=tmp_path / "bases", tag="1")
    ctx.allow = ("python showenv.py",)
    before = printed(ctx)
    there = ctx.run("python showenv.py", at_base=True)
    assert there.at_base and there.exit_code == 0 and not there.not_started
    after = printed(ctx)
    assert before == after == expected
    assert f"PYTHONPATH={repo}{os.pathsep}{outside}" in after.splitlines()
    ctx.cleanup()


# --- nothing is left behind ----------------------------------------------------------------------------------


def runs_at_base(ctx: Any) -> CheckResult:
    r = ctx.run("git show HEAD:README.md", at_base=True)
    return CheckResult(result="PASS", evidence=f"at base {r.exit_code}")


def raises_at_base(ctx: Any) -> CheckResult:
    ctx.run("git show HEAD:README.md", at_base=True)
    raise RuntimeError("after the base run")


def hangs_at_base(ctx: Any) -> CheckResult:
    r = ctx.run("git show HEAD:README.md", at_base=True)
    seen = ctx.base_checkout
    Path(ctx.settings["seen"]).write_text(f"{seen} {seen is not None and seen.is_dir()} {r.exit_code}")
    time.sleep(60)
    return CheckResult(result="PASS")


def gate(fn: Any, timeout: int = 60) -> GateSpec:
    return GateSpec(check=callable_ref(fn), check_timeout_s=timeout, criteria=(Criterion(text="x", id="c-file"),))


def test_the_base_checkout_is_gone_after_a_check_returns(base_repo: tuple[Path, str], tmp_path: Path) -> None:
    # CHK-AC10, CHK-AC2, AC 1
    repo, base = base_repo
    before = repo_state(repo)
    bases = tmp_path / "bases"
    res, _ = run_check(gate(runs_at_base), make(repo, tmp_path, base, base_dir=bases))
    assert res.result == "PASS" and res.runs[0]["at_base"] is True and res.runs[0]["exit_code"] == 0
    assert not list(bases.iterdir())
    assert repo_state(repo) == before
    alone = make(repo, tmp_path, base, tag="own")  # no folder given: the context makes one and removes it
    res, _ = run_check(gate(runs_at_base), alone)
    assert res.runs[0]["at_base"] is True and alone.base_checkout is None
    assert repo_state(repo) == before


def test_the_base_checkout_is_gone_after_a_check_raises(base_repo: tuple[Path, str], tmp_path: Path) -> None:
    # CHK-AC10, CHK-AC2, AC 1
    repo, base = base_repo
    before = repo_state(repo)
    bases = tmp_path / "bases"
    res, notes = run_check(gate(raises_at_base), make(repo, tmp_path, base, base_dir=bases))
    assert res.result == "FAIL" and notes == ["check_raised: RuntimeError"]
    assert not list(bases.iterdir())
    assert repo_state(repo) == before


def test_the_base_checkout_is_gone_after_a_worker_is_ended(base_repo: tuple[Path, str], tmp_path: Path,
                                                           monkeypatch: pytest.MonkeyPatch) -> None:
    # CHK-AC10, CHK-AC2, AC 1
    repo, base = base_repo
    before = repo_state(repo)
    monkeypatch.setattr(check_worker, "WORKER_GRACE_S", 1)
    seen = tmp_path / "seen.txt"
    ctx = make(repo, tmp_path, base, base_dir=tmp_path / "bases")
    ctx.settings = {"seen": str(seen)}
    # the worker imports the engine and makes the base checkout before it writes `seen`: under a loaded suite
    # that takes more than a second, so the limit leaves room for it and still ends the 60 s sleep
    res, notes = run_in_worker(gate(hangs_at_base, timeout=8), ctx)
    assert res.result == "FAIL" and res.environmental and notes == ["check_worker_limit"]
    folder, exists, code = seen.read_text().split()
    assert exists == "True" and code == "0" and folder != "None"  # the checkout was there while the worker ran
    assert not Path(folder).exists() and not Path(folder).parent.exists()
    assert repo_state(repo) == before


# --- an environmental result with both runs --------------------------------------------------------------------


def same_failure(ctx: Any) -> CheckResult:
    here = ctx.run(ABSENT)
    there = ctx.run(ABSENT, reuse=True, at_base=True)
    return CheckResult(result="FAIL", environmental=True, facts={f"k{i}": "v" for i in range(25)},
                       evidence=f"`{ABSENT}` exit {here.exit_code} at the gate and {there.exit_code} at the base")


def test_an_environmental_fail_keeps_its_evidence_and_both_runs(base_repo: tuple[Path, str], tmp_path: Path) -> None:
    # CHK-AC11, CHK-AC7, AC 4
    repo, base = base_repo
    res, _ = run_in_worker(gate(same_failure), make(repo, tmp_path, base, base_dir=tmp_path / "bases"))
    assert res.result == "FAIL" and res.environmental
    assert "exit 128 at the gate and 128 at the base" in res.evidence
    assert [(r["exit_code"], r["at_base"]) for r in res.runs] == [(128, False), (128, True)]
    assert len(res.facts) == 20  # CHK-AC7: facts of an environmental result are kept, at most 20


def test_an_environmental_fail_at_a_gate_escalates_with_no_judge_and_no_retry(repo: Path) -> None:
    # CHK-AC11, CHK-AC5, AC 1
    spec = dataclasses.replace(spec_of(same_failure), allow_commands=("pytest", "git show"))
    ex = standin("claude", steps=steps(writes("a1.txt"), idle))
    out = go(repo, ex, spec, task="E-1")
    assert out.exit_code is ExitCode.PAUSED and out.payload["kind"] == "escalation"
    assert out.payload["reason"] == "environmental" and out.payload["unit"] == "draft"
    assert [c.kind for c in ex.calls] == ["step"]  # no judge session, no second step
    checks = [r for r in records(repo, "E-1") if r["kind"] == "check"]
    assert len(checks) == 1 and checks[0]["environmental"] is True
    assert "exit 128 at the gate and 128 at the base" in checks[0]["evidence"]
    store = run_dir(state_root_path(repo), "demo", "E-1") / "command_runs.jsonl"  # the run at the base was recorded
    rows = [json.loads(ln) for ln in store.read_text().splitlines()]
    # KIL-B22: every finished command leaves a row, the run at the gate and the run at the base
    assert [(r["at_base"], r["run"]["exit_code"], r["run"]["at_base"]) for r in rows] == [(False, 128, False), (True, 128, True)]
