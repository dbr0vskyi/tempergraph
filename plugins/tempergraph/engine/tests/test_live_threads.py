"""Which paths of the real folders belong to a thread that is running (TST-B18)."""

from __future__ import annotations

import dataclasses
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

from tempergraph.api import CheckResult, callable_ref
from tempergraph.durability.lock import RunLock
from tempergraph.executors.standins import standin
from tempergraph.store.layout import ensure_state_root, lock_path, run_dir, state_root_path

from .conftest import (
    compare_real_folders,
    held_thread_locks,
    live_thread_owns,
    real_folders_snapshot,
    reviewed_threads,
)
from .fixtures.workflows import two_step
from .test_run import DRAFT, REVIEW, go, judge


def held_pairs(root: Path) -> frozenset[tuple[str, str]]:
    return held_thread_locks(root)


def owned(path: Path, root: Path, *held_at: frozenset[tuple[str, str]]) -> bool:
    return live_thread_owns(path, root, frozenset().union(*held_at))


def test_a_lock_held_at_either_moment_makes_the_threads_paths_owned(tmp_path: Path) -> None:
    # TST-AC25, AC 5
    root = ensure_state_root(tmp_path / ".tempergraph")
    lock = lock_path(root, "wf", "task")
    run_file = run_dir(root, "wf", "task") / "run.jsonl"
    with RunLock(lock):
        at_start = held_pairs(root)
    at_end_free = held_pairs(root)
    assert at_start == {("wf", "task")} and at_end_free == frozenset()
    paths = (run_file, run_dir(root, "wf", "task") / "sessions" / "s" / "meta.json", lock,
             lock.with_suffix(".holder.json"))
    for path in paths:  # held at the start only, and held at the end only
        assert owned(path, root, at_start, at_end_free)
        assert owned(path, root, at_end_free, at_start)
    for path in paths:  # held at neither moment
        assert not owned(path, root, at_end_free, at_end_free)


def test_a_held_lock_with_a_dead_holder_record_is_still_a_live_thread(tmp_path: Path) -> None:
    # TST-AC26, AC 5
    root = ensure_state_root(tmp_path / ".tempergraph")
    lock = lock_path(root, "wf", "task")
    with RunLock(lock):
        lock.with_suffix(".holder.json").write_text(json.dumps({"pid": 2**22 + 12345}), encoding="utf-8")
        held = held_pairs(root)
        assert owned(run_dir(root, "wf", "task") / "x", root, held)
    # a record that names a live process (this one), beside a lock that is not held, is not a live thread
    lock.with_suffix(".holder.json").write_text(json.dumps({"pid": os.getpid()}), encoding="utf-8")
    free = held_pairs(root)
    assert free == frozenset() and not owned(run_dir(root, "wf", "task") / "x", root, free)


def test_the_paths_that_are_not_a_threads_lock_files(tmp_path: Path) -> None:  # TST-AC25, AC 5
    root = ensure_state_root(tmp_path / ".tempergraph")
    with RunLock(lock_path(root, "wf", "task")), RunLock(lock_path(root, "wf", "task.v2")):
        held = held_pairs(root)
        assert held == {("wf", "task"), ("wf", "task.v2")}
        assert owned(lock_path(root, "wf", "task.v2").with_suffix(".holder.json"), root, held)
        assert lock_path(root, "wf", "task.v2").with_suffix(".holder.json").name == "task.v2.holder.json"
        for other in (run_dir(root, "wf", "other") / "run.jsonl", root / "locks" / "repository.lock",
                      root / "locks" / "pull-request-read" / "wf.lock", root / "locks" / ".migrate",
                      lock_path(root, "wf", "other"), root / "ledger.jsonl", root / "stray.txt",
                      run_dir(root, "wf", "tas") / "x"):
            assert not owned(other, root, held), other


def test_the_lookup_counts_neither_a_shared_lock_nor_a_missing_folder(tmp_path: Path) -> None:
    # TST-AC25, AC 5 (a first use: no `locks` folder)
    empty = tmp_path / ".tempergraph"
    empty.mkdir()
    assert held_pairs(empty) == frozenset()
    assert sorted(p.name for p in empty.iterdir()) == []  # nothing created
    root = ensure_state_root(tmp_path / "root" / ".tempergraph")
    from tempergraph.durability.lock import exclusive

    with exclusive(root / "locks" / "pull-request-read" / "wf.lock"), exclusive(root / "locks" / "repository.lock"):
        assert held_pairs(root) == frozenset()


def test_a_write_by_another_process_into_a_held_threads_folder_is_owned(tmp_path: Path) -> None:
    # TST-AC25, AC 5 (the function reads no process)
    root = ensure_state_root(tmp_path / ".tempergraph")
    with RunLock(lock_path(root, "wf", "task")):
        folder = run_dir(root, "wf", "task")
        folder.mkdir(parents=True)
        subprocess.run([sys.executable, "-c", "import sys, pathlib; pathlib.Path(sys.argv[1]).write_text('x')",
                        str(folder / "child.txt")], check=True)
        assert owned(folder / "child.txt", root, held_pairs(root))


def probing_check(ctx: Any) -> Any:
    """A gate check that looks up the live threads from inside the run (the engine holds the lock then). The
    callable is imported again by the engine under its own module name, so it reports through a file."""
    root = state_root_path(Path(ctx.main_checkout or ctx.workdir))
    held = sorted(f"{w}/{t}" for w, t in held_thread_locks(root))
    Path(os.environ["TG_PROBE_OUT"]).write_text(json.dumps(held), encoding="utf-8")
    return CheckResult(result="PASS", evidence="probed", findings=[])


def test_the_thread_that_runs_a_check_is_a_live_thread(
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # TST-AC27, AC 5
    out_file = tmp_path / "probe.json"
    monkeypatch.setenv("TG_PROBE_OUT", str(out_file))
    spec = two_step()
    units = dict(spec.units)
    units["draft"] = dataclasses.replace(units["draft"], gate=dataclasses.replace(
        units["draft"].gate, check=callable_ref(probing_check)))
    ex = standin("claude", steps=[DRAFT, REVIEW], judges=[judge(), judge()])
    out = go(repo, ex, dataclasses.replace(spec, units=units))
    assert out.exit_code == 0, out.message
    root = state_root_path(repo)
    assert json.loads(out_file.read_text(encoding="utf-8")) == ["demo/T-1"]
    held = frozenset({("demo", "T-1")})
    assert live_thread_owns(run_dir(root, "demo", "T-1") / "run.jsonl", root, held)
    assert live_thread_owns(lock_path(root, "demo", "T-1"), root, held)
    assert held_thread_locks(root) == frozenset()  # the run has ended: its lock is free again


def test_a_thread_named_by_a_loop_ticket_is_a_running_thread(tmp_path: Path) -> None:
    # TST-B18: the improvement loop's child reviews a thread after its run ended, with the run lock free
    from tempergraph.improve.child import tickets_dir

    repo, home = tmp_path / "repo", tmp_path / "home"
    root = ensure_state_root(repo / ".tempergraph")
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    tickets = tickets_dir(home)
    tickets.mkdir(parents=True)
    ticket = {"workflow": "wf", "task_id": "done", "state_root": str(root)}
    (tickets / "a.claimed").write_text(json.dumps(ticket), encoding="utf-8")
    (tickets / "b.json").write_text(json.dumps({**ticket, "task_id": "other", "state_root": str(tmp_path / "x")}),
                                    encoding="utf-8")
    (tickets / "c.json").write_text("{", encoding="utf-8")
    assert reviewed_threads(home, root) == {("wf", "done")}
    assert reviewed_threads(tmp_path / "none", root) == frozenset()

    def snap() -> dict[str, Any]:
        return real_folders_snapshot(repo_root=repo, home=home, state_root=root, driven=False)

    before = snap()
    (tickets / "a.claimed").unlink()  # the child ends between the two moments
    for name in ("done", "idle"):
        log = run_dir(root, "wf", name) / "loop.jsonl"
        log.parent.mkdir(parents=True)
        log.write_text("{}\n", encoding="utf-8")
    failures = compare_real_folders(before, snap(), base=None)
    assert any("idle" in f for f in failures) and not any("done" in f for f in failures), failures
