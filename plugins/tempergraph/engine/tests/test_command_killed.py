"""Killed commands (KIL-B1 to KIL-B17): the row a kill leaves, its fields, and that it is never reused."""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

import pytest

from tempergraph.api import CheckResult, callable_ref
from tempergraph.contracts import Criterion, GateSpec
from tempergraph.executors.standins import standin
from tempergraph.run import check_worker
from tempergraph.run.check_worker import run_in_worker
from tempergraph.run.checks import _store, reuse_key
from tempergraph.run.commands import CommandRun
from tempergraph.store.layout import run_dir, state_root_path

from .test_check_at_base import commit, make
from .test_script_cache import run_flow, script_only, seeded

SLOW = "python -m timeit -n 1000000000 pass"  # runs far past any limit of these tests


def rows_of(store: Path) -> list[dict[str, Any]]:
    if not store.exists():
        return []
    return [json.loads(ln) for ln in store.read_text().splitlines() if ln.strip()]


@pytest.fixture
def base_repo(repo: Path) -> tuple[Path, str]:
    base = commit(repo, "sub/inner.txt", "inner\n")
    commit(repo, "later.txt", "later\n")
    return repo, base


def gate(fn: Any, timeout: int = 60) -> GateSpec:
    return GateSpec(check=callable_ref(fn), check_timeout_s=timeout, criteria=(Criterion(text="x", id="c-file"),))


def kills_then_outlives(ctx: Any) -> CheckResult:
    ctx.run(SLOW, timeout_s=2, reuse=True)
    time.sleep(60)
    return CheckResult(result="PASS")


def killed_run(argv: tuple[str, ...] = ("x",)) -> CommandRun:
    return CommandRun(argv=argv, exit_code=-9, timed_out=True, outcome="killed", limit_s=2, duration_s=2.1)


def finished_run(argv: tuple[str, ...] = ("x",)) -> CommandRun:
    return CommandRun(argv=argv, exit_code=0, finished=True, outcome="finished", limit_s=100, duration_s=1.0)


def test_kil_ac1_a_killed_command_leaves_its_row_when_the_call_returns(base_repo: tuple[Path, str],
                                                                       tmp_path: Path) -> None:
    # KIL-AC1, KIL-B1: with reuse and without
    repo, base = base_repo
    for reuse in (True, False):
        store = tmp_path / f"runs-{reuse}.jsonl"
        ctx = make(repo, tmp_path, base, store=store, tag=str(reuse))
        r = ctx.run(SLOW, timeout_s=2, reuse=reuse)
        assert r.timed_out
        rows = rows_of(store)
        assert len(rows) == 1 and rows[0]["run"]["outcome"] == "killed" and rows[0]["at_base"] is False, reuse


def test_kil_ac1_a_command_killed_at_the_base_leaves_a_row_with_at_base(base_repo: tuple[Path, str],
                                                                        tmp_path: Path) -> None:
    # KIL-AC1, KIL-B1
    repo, base = base_repo
    store = tmp_path / "runs.jsonl"
    ctx = make(repo, tmp_path, base, store=store, base_dir=tmp_path / "bases")
    r = ctx.run(SLOW, timeout_s=2, reuse=False, at_base=True)
    ctx.cleanup()
    assert r.timed_out and r.at_base
    rows = rows_of(store)
    assert len(rows) == 1 and rows[0]["at_base"] is True and rows[0]["run"]["outcome"] == "killed"


def test_kil_ac1_the_row_is_there_after_a_worker_is_ended_at_its_limit(base_repo: tuple[Path, str], tmp_path: Path,
                                                                       monkeypatch: pytest.MonkeyPatch) -> None:
    # KIL-AC1, KIL-B1: the check kills a command, then outlives the worker's limit
    repo, base = base_repo
    monkeypatch.setattr(check_worker, "WORKER_GRACE_S", 1)
    store = tmp_path / "runs.jsonl"
    ctx = make(repo, tmp_path, base, store=store, base_dir=tmp_path / "bases")
    res, notes = run_in_worker(gate(kills_then_outlives, timeout=8), ctx)
    assert res.result == "FAIL" and res.environmental and notes == ["check_worker_limit"]
    rows = rows_of(store)
    assert len(rows) == 1 and rows[0]["run"]["outcome"] == "killed"


def test_kil_ac2_a_killed_row_holds_outcome_limit_duration_prefix_and_cwd(base_repo: tuple[Path, str],
                                                                          tmp_path: Path) -> None:
    # KIL-AC2, KIL-B2
    repo, base = base_repo
    store = tmp_path / "runs.jsonl"
    ctx = make(repo, tmp_path, base, store=store)
    ctx.allow = ("python -m timeit",)
    ctx.run("python -m timeit -n 1000000000 pass", timeout_s=2, reuse=True)
    run = rows_of(store)[0]["run"]
    assert run["outcome"] == "killed" and run["limit_s"] == 2 and run["duration_s"] >= 2
    assert run["prefix"] == "python -m timeit" and run["cwd"] is None


def test_kil_ac2_a_finished_row_holds_outcome_limit_prefix_and_cwd(base_repo: tuple[Path, str],
                                                                   tmp_path: Path) -> None:
    # KIL-AC2, KIL-B2: `cd sub && pwd` under the declared prefix `pwd`
    repo, base = base_repo
    store = tmp_path / "runs.jsonl"
    ctx = make(repo, tmp_path, base, store=store)
    r = ctx.run("cd sub && pwd", timeout_s=100, reuse=True)
    assert r.finished
    run = rows_of(store)[0]["run"]
    assert run["outcome"] == "finished" and run["limit_s"] == 100
    assert run["prefix"] == "pwd" and run["cwd"] == "sub"


def test_kil_ac3_a_killed_command_asked_for_again_starts_in_the_workspace(base_repo: tuple[Path, str],
                                                                          tmp_path: Path) -> None:
    # KIL-AC3, KIL-B3
    repo, base = base_repo
    store = tmp_path / "runs.jsonl"
    for n in (1, 2):
        ctx = make(repo, tmp_path, base, store=store, tag=str(n))
        r = ctx.run(SLOW, timeout_s=1, reuse=True)
        assert r.timed_out and not r.reused
    assert len(rows_of(store)) == 2


def test_kil_ac3_a_killed_command_asked_for_again_starts_at_the_base(base_repo: tuple[Path, str],
                                                                     tmp_path: Path) -> None:
    # KIL-AC3, KIL-B3
    repo, base = base_repo
    store = tmp_path / "runs.jsonl"
    for n in (1, 2):
        ctx = make(repo, tmp_path, base, store=store, base_dir=tmp_path / f"b{n}", tag=str(n))
        r = ctx.run(SLOW, timeout_s=1, reuse=True, at_base=True)
        ctx.cleanup()
        assert r.at_base and r.timed_out and not r.reused
    assert [x["at_base"] for x in rows_of(store)] == [True, True]


def test_kil_ac3_a_later_finished_row_of_the_key_is_reused(base_repo: tuple[Path, str], tmp_path: Path) -> None:
    # KIL-AC3, KIL-B3
    repo, base = base_repo
    store = tmp_path / "runs.jsonl"
    ctx = make(repo, tmp_path, base, store=store)
    cmd = ctx.resolve("pwd")
    key = reuse_key(cmd, repo, [])  # type: ignore[arg-type]
    _store(store, key, killed_run())
    first = ctx.run("pwd", reuse=True)
    assert first.finished and first.reused is False  # only a killed row is there: it starts
    again = make(repo, tmp_path, base, store=store, tag="again").run("pwd", reuse=True)
    assert again.reused  # the finished row the first call left


def test_kil_ac3_a_row_with_no_outcome_is_returned_as_reused(base_repo: tuple[Path, str], tmp_path: Path) -> None:
    # KIL-AC3, KIL-B3: a row written before `outcome` existed is a finished one
    repo, base = base_repo
    store = tmp_path / "runs.jsonl"
    ctx = make(repo, tmp_path, base, store=store)
    key = reuse_key(ctx.resolve("pwd"), repo, [])  # type: ignore[arg-type]
    old = {"argv": ["pwd"], "program_path": "", "exit_code": 0, "finished": True, "timed_out": False,
           "not_started": False, "reused": False, "at_base": False, "duration_s": 0.1, "output_path": "",
           "tail": "x", "python_path": []}
    store.write_text(json.dumps({"key": key, "at_base": False, "run": old}) + "\n")
    got = ctx.run("pwd", reuse=True)
    assert got.reused and got.exit_code == 0


def test_kil_ac1_a_script_command_killed_at_its_timeout_leaves_its_row(repo: Path) -> None:
    # KIL-AC1, KIL-B1: a script unit's command
    from .test_script_cache import checked_gate

    seeded(repo)
    spec = script_only(call=None, run=["sleep", "5"], produces={}, timeout_s=1, gate=checked_gate(retry_budget=1))
    run_flow(repo, spec, standin("claude"))
    store = run_dir(state_root_path(repo), "demo", "T-1") / "command_runs.jsonl"
    rows = rows_of(store)
    assert rows and all(r["run"]["outcome"] == "killed" and r["run"]["limit_s"] == 1 for r in rows)
    assert rows[0]["run"]["argv"] == ["sleep", "5"]

