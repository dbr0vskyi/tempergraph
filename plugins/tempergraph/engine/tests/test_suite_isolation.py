"""Each test keeps to its own folders, whichever worker runs it (TST-B5).

The nested runs carry the guard variable (`tests/conftest.py`); these tests return at once when it is set, so
they never nest again.
"""

from __future__ import annotations

import ast
import json
import os
import shutil
import subprocess
import sys
import tempfile
import tomllib
from collections.abc import Callable
from contextlib import nullcontext
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from tempergraph.durability.lock import RunLock
from tempergraph.store.layout import (
    ensure_home,
    ensure_state_root,
    lock_path,
    run_dir,
    state_root_path,
)

from . import conftest as guard
from .conftest import (
    DOCS,
    ENGINE_ROOT,
    NESTED_VAR,
    SAMPLE_TEST_FILES,
    compare_real_folders,
    hash_tree,
    is_nested,
    nested_env,
    nested_pytest,
    outcome_counts,
    real_folders_snapshot,
    workflow_names,
)

PAIR = '''\
import json
import os
import time
from pathlib import Path

from tempergraph.store.layout import state_root_path


def test_record(tmp_path):
    name = os.environ["PYTEST_XDIST_WORKER"]
    shared = Path(os.environ["TEMPERGRAPH_PAIR_DIR"])
    row = {"tmp": str(tmp_path), "home": os.environ["TEMPERGRAPH_HOME"], "state": str(state_root_path(tmp_path))}
    (shared / (name + ".json")).write_text(json.dumps(row))
    deadline = time.monotonic() + 30  # both runs are in flight together, or this one fails
    while time.monotonic() < deadline:
        if all((shared / (n + ".json")).exists() for n in ("gw0", "gw1")):
            return
        time.sleep(0.05)
    raise AssertionError("the other worker did not run the test at the same time")
'''


def test_two_concurrent_tests_get_their_own_folders(tmp_path: Path) -> None:  # TST-AC6, AC 1
    if is_nested():
        return
    shared = tmp_path / "shared"
    shared.mkdir()
    module = tmp_path / "test_pair.py"
    module.write_text(PAIR, encoding="utf-8")
    # `--dist each` runs the one test once on each of the two workers, at the same time
    run = nested_pytest("-n", "2", "--dist", "each", str(module), scratch=True,
                        env={"TEMPERGRAPH_PAIR_DIR": str(shared)})
    assert run.returncode == 0, run.stdout[-3000:] + run.stderr[-1000:]
    a, b = (json.loads((shared / f"{n}.json").read_text()) for n in ("gw0", "gw1"))
    for key in ("tmp", "home", "state"):
        assert a[key] != b[key], key


def test_a_run_on_workers_leaves_the_real_folders_as_they_were(tmp_path: Path) -> None:  # TST-AC7, AC 7
    if is_nested():
        return
    base = tmp_path / "nested-base"
    before = real_folders_snapshot(base=base)
    run = nested_pytest("--basetemp", str(base), *SAMPLE_TEST_FILES)
    assert run.returncode == 0, run.stdout[-3000:]
    # beside a live thread (the gate's own) its paths and the shared files are excused, and nothing else
    assert compare_real_folders(before, real_folders_snapshot(), base=base) == []


# --- the guard beside live threads (TST-B18 to TST-B20) ---------------------------------------------------------


@dataclass
class World:
    """A scratch repository, a created state root and home folder, and a base folder the test names."""

    repo: Path
    home: Path
    root: Path
    base: Path
    thread: Path  # the lock of the one thread whose lock the tests hold


def world(repo: Path, tmp_path: Path) -> World:
    home = ensure_home(tmp_path / "caller" / ".tempergraph")
    root = ensure_state_root(state_root_path(repo))
    (root / "ledger.jsonl").write_text('{"row": "seed"}\n', encoding="utf-8")
    (root / "checkpoints" / "wf.sqlite").write_bytes(b"SQLite\x00seed\n")
    (home / "stats").mkdir()
    (home / "stats" / "2026-01.jsonl").write_text('{"row_id": "r-seed"}\n', encoding="utf-8")
    (home / "index.json").write_text(json.dumps({"schema_version": 1, "roots": []}), encoding="utf-8")
    return World(repo, home, root, tmp_path / "suite-base", lock_path(root, "wf", "t"))


def take(w: World, base: Path | None = None) -> dict[str, Any]:
    return real_folders_snapshot(repo_root=w.repo, home=w.home, state_root=w.root, driven=False, base=base)


def compare(w: World, change: Callable[[], None], *, held: bool = True, base_known: bool = False) -> list[str]:
    """The failures of the comparison for a `change` made between two snapshots, the second taken while the
    thread's lock is held (or not held)."""
    before = take(w, w.base if base_known else None)
    with RunLock(w.thread) if held else nullcontext():
        change()
        after = take(w)
    return compare_real_folders(before, after, base=w.base)


def append(path: Path, text: str | bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("ab") as handle:
        handle.write(text if isinstance(text, bytes) else text.encode("utf-8"))


def add_index_row(w: World, folder: Path) -> None:
    doc = json.loads((w.home / "index.json").read_text(encoding="utf-8"))
    doc["roots"].append({"path": str(folder), "repository": "x"})
    (w.home / "index.json").write_text(json.dumps(doc), encoding="utf-8")


def stray_top_level_file(w: World) -> None:
    (w.root / "stray.txt").write_text("x", encoding="utf-8")


def file_of_an_unheld_thread(w: World) -> None:
    append(run_dir(w.root, "other", "u") / "run.jsonl", "{}\n")


def index_row_under_the_base(w: World) -> None:
    add_index_row(w, w.base / "popen-gw0" / "test_x0" / ".tempergraph")


def changed_repository_file(w: World) -> None:
    (w.repo / "README.md").write_text("changed\n", encoding="utf-8")


LEAKS = {
    "a file in the run folder of a thread with no held lock": (file_of_an_unheld_thread, "runs/other/u/run.jsonl"),
    "a new file at the top level of the state root": (stray_top_level_file, "stray.txt"),
    "a row of the machine index under the base": (index_row_under_the_base, "index.json"),
    "a changed file of the repository": (changed_repository_file, "README.md"),
}


def test_with_no_lock_held_every_changed_path_of_the_three_areas_fails(repo: Path, tmp_path: Path) -> None:
    # TST-AC7, AC 7
    w = world(repo, tmp_path)

    def change() -> None:
        append(w.root / "ledger.jsonl", '{"row": "new"}\n')
        add_index_row(w, tmp_path / "elsewhere" / ".tempergraph")
        append(run_dir(w.root, "wf", "t") / "run.jsonl", "{}\n")
        changed_repository_file(w)
        os.utime(w.root / "config", (1, 1))  # a folder whose time changed

    failures = compare(w, change, held=False)
    for expected in ("state_root:ledger.jsonl", "home:index.json", "state_root:runs/wf/t/run.jsonl", "repo:README.md",
                     "state_root:config/"):
        assert expected in failures, (expected, failures)


def test_with_a_lock_held_a_live_threads_paths_and_the_shared_files_are_excused(repo: Path, tmp_path: Path) -> None:
    # TST-AC29, AC 9
    w = world(repo, tmp_path)

    def change() -> None:
        append(w.root / "ledger.jsonl", '{"row": "another thread"}\n')
        add_index_row(w, tmp_path / "elsewhere" / ".tempergraph")  # other threads' rows name other folders
        append(w.home / "stats" / "2026-01.jsonl", '{"row_id": "r-2"}\n')
        append(run_dir(w.root, "wf", "t") / "run.jsonl", "{}\n")
        subprocess.run([sys.executable, "-c", "import sys, pathlib; pathlib.Path(sys.argv[1]).write_text('x')",
                        str(run_dir(w.root, "wf", "t") / "child.txt")], check=True)
        os.utime(w.root / "config", (1, 1))  # a folder present at both moments whose time changed alone

    assert compare(w, change) == []


@pytest.mark.parametrize("what", sorted(LEAKS))
def test_with_a_lock_held_what_the_guard_protects_still_fails(repo: Path, tmp_path: Path, what: str) -> None:
    # TST-AC28, TST-AC30, AC 9
    w = world(repo, tmp_path)
    leak, name = LEAKS[what]
    failures = compare(w, lambda: leak(w))
    assert any(f.endswith(name) or f"{name} " in f for f in failures), (name, failures)


class FakeWriter:
    def __init__(self) -> None:
        self.lines: list[str] = []

    def line(self, text: str = "", **_: object) -> None:
        self.lines.append(text)


def fake_session(base: Path) -> Any:
    config = SimpleNamespace(stash={}, option=SimpleNamespace(basetemp=str(base)), writer=FakeWriter())
    config.get_terminal_writer = lambda: config.writer
    return SimpleNamespace(config=config, exitstatus=0)


@pytest.mark.parametrize("what", sorted(LEAKS))
def test_the_session_fails_beside_a_live_thread_on_what_the_guard_protects(
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, what: str) -> None:
    # TST-AC28, TST-AC30, AC 9
    w = world(repo, tmp_path)
    monkeypatch.delenv("PYTEST_XDIST_WORKER", raising=False)
    monkeypatch.delenv(NESTED_VAR, raising=False)
    monkeypatch.setattr(guard, "REPO_ROOT", w.repo)
    monkeypatch.setattr(guard, "REAL_HOME", w.home.parent)
    monkeypatch.setattr(guard, "_DRIVEN_BY_ENGINE", False)
    leak, name = LEAKS[what]
    session = fake_session(w.base)
    guard.pytest_sessionstart(session)
    with RunLock(w.thread):
        leak(w)
        guard.pytest_sessionfinish(session, 0)
    assert session.exitstatus == pytest.ExitCode.TESTS_FAILED
    (message,) = session.config.writer.lines
    assert name in message


def test_the_session_passes_beside_a_live_thread_that_only_writes_what_it_owns(
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # TST-AC29, AC 9
    w = world(repo, tmp_path)
    monkeypatch.delenv("PYTEST_XDIST_WORKER", raising=False)
    monkeypatch.delenv(NESTED_VAR, raising=False)
    monkeypatch.setattr(guard, "REPO_ROOT", w.repo)
    monkeypatch.setattr(guard, "REAL_HOME", w.home.parent)
    monkeypatch.setattr(guard, "_DRIVEN_BY_ENGINE", False)
    session = fake_session(w.base)
    guard.pytest_sessionstart(session)
    with RunLock(w.thread):
        append(w.root / "ledger.jsonl", '{"row": "another thread"}\n')
        append(run_dir(w.root, "wf", "t") / "run.jsonl", "{}\n")
        guard.pytest_sessionfinish(session, 0)
    assert session.exitstatus == 0 and session.config.writer.lines == []


NAMING = {
    "the ledger": ("ledger.jsonl", "state_root"),
    "a stats file": ("stats/2026-01.jsonl", "home"),
    "a checkpoint file": ("checkpoints/wf.sqlite", "state_root"),
}


@pytest.mark.parametrize("what", sorted(NAMING))
def test_an_excused_file_is_still_read_for_the_base_folder(repo: Path, tmp_path: Path, what: str) -> None:
    # TST-AC30, AC 8
    w = world(repo, tmp_path)
    rel, area = NAMING[what]
    path = (w.root if area == "state_root" else w.home) / rel
    real = tmp_path / "real-place"
    real.mkdir()
    (tmp_path / "via-link").symlink_to(real)
    w.base = tmp_path / "via-link" / "base"  # as the suite names it; `resolve()` spells it under `real-place`
    assert w.base.resolve() != w.base
    for spelling in (w.base, w.base.resolve()):
        line = b"\x00\x01 " + str(spelling / "popen-gw0" / "test_x0").encode() + b" \x02\n"
        failures = compare(w, lambda line=line: append(path, line), base_known=True)
        assert f"{area}:{rel}" in " ".join(failures), (spelling, failures)
    outside = b"\x00 " + str(tmp_path / "elsewhere" / "test_x0").encode() + b"\n"
    assert compare(w, lambda: append(path, outside), base_known=True) == []
    # a neighbouring folder whose name only begins with the base's name is not under it
    sibling = b" " + str(w.base).encode() + b"-other/test_x0\n"
    assert compare(w, lambda: append(path, sibling), base_known=True) == []


def test_a_line_the_first_snapshot_held_is_not_new(repo: Path, tmp_path: Path) -> None:  # TST-AC30, AC 8
    w = world(repo, tmp_path)  # a reused base folder: an earlier run left its line in the ledger
    old = f'{{"row": "{w.base}/popen-gw0/test_old0"}}\n'
    append(w.root / "ledger.jsonl", old)
    assert compare(w, lambda: append(w.root / "ledger.jsonl", '{"row": "fresh"}\n'), base_known=True) == []
    failures = compare(w, lambda: append(w.root / "ledger.jsonl", f'{{"row": "{w.base}/popen-gw1/test_new0"}}\n'),
                       base_known=True)
    assert "state_root:ledger.jsonl" in " ".join(failures), failures


def test_an_excused_file_that_did_not_change_is_not_read(repo: Path, tmp_path: Path) -> None:  # TST-AC30, AC 8
    w = world(repo, tmp_path)
    ledger = w.root / "ledger.jsonl"
    append(ledger, f"{w.base}/popen-gw0/test_old0\n")  # before the first snapshot, never touched again
    assert compare(w, lambda: None) == []


def test_the_new_folders_of_a_live_thread_and_the_shared_folders_pass(repo: Path, tmp_path: Path) -> None:
    # TST-AC28, AC 7, AC 9
    w = world(repo, tmp_path)

    def change() -> None:
        append(run_dir(w.root, "wf", "t") / "run.jsonl", "{}\n")  # new `runs/wf` and `runs/wf/t`; `locks/wf` is new too
        (w.root / "tickets").mkdir()
        (w.home / "hooks" / "tickets").mkdir(parents=True)

    assert compare(w, change) == []


def test_the_repository_lock_a_worktree_thread_holds_and_its_holder_record_pass(repo: Path, tmp_path: Path) -> None:
    # TST-AC29, AC 9 (a worktree-mode thread holds `locks/repository.lock`; the run lock writes the holder record
    # `locks/repository.holder.json` beside it, and a hidden temporary file of that write)
    w = world(repo, tmp_path)
    repository_lock = w.root / "locks" / "repository.lock"
    before = take(w)
    with RunLock(w.thread), RunLock(repository_lock):
        append(w.root / "locks" / ".repository.holder.json.k3j2h1", "{}")  # the temporary file of a write in flight
        assert (w.root / "locks" / "repository.holder.json").is_file()
        after = take(w)
    assert compare_real_folders(before, after, base=w.base) == []


def test_a_new_empty_folder_at_the_top_level_of_the_state_root_fails(repo: Path, tmp_path: Path) -> None:
    # TST-AC28, AC 9
    w = world(repo, tmp_path)
    failures = compare(w, lambda: (w.root / "stray-folder").mkdir())
    assert "state_root:stray-folder/" in failures, failures


def test_the_repository_is_compared_in_full_with_or_without_a_lock(repo: Path, tmp_path: Path) -> None:
    # TST-AC28, TST-AC7, AC 7
    w = world(repo, tmp_path)
    for held in (True, False):
        assert "repo:README.md" in compare(w, lambda: changed_repository_file(w), held=held)
        (w.repo / "README.md").write_text("scratch\n", encoding="utf-8")


def test_a_suite_run_by_a_step_session_compares_the_repository_only(repo: Path, tmp_path: Path) -> None:
    # AC 10 (`TEMPERGRAPH_SESSION_KEY` set at import: the real home and state root belong to the driving engine too)
    w = world(repo, tmp_path)
    snap = real_folders_snapshot(repo_root=w.repo, home=w.home, state_root=w.root, driven=True)
    assert "repo" in snap and "home" not in snap and "state_root" not in snap
    before = real_folders_snapshot(repo_root=w.repo, home=w.home, state_root=w.root, driven=True)
    append(w.root / "stray.txt", "x")
    assert compare_real_folders(before, real_folders_snapshot(repo_root=w.repo, driven=True), base=None) == []
    # the flag is read once, when the module is imported
    for value, expected in (("a-step-key", "True"), (None, "False")):
        env = {k: v for k, v in os.environ.items() if k != "TEMPERGRAPH_SESSION_KEY"}
        env.update({"TEMPERGRAPH_SESSION_KEY": value} if value else {})
        out = subprocess.run([sys.executable, "-c", "from tests import conftest; print(conftest._DRIVEN_BY_ENGINE)"],
                             cwd=ENGINE_ROOT, env=env, capture_output=True, text=True, check=True)
        assert out.stdout.strip().splitlines()[-1] == expected


PROBE_WORKER = '''\
import json
import os
from pathlib import Path


def test_record(tmp_path):
    (Path(os.environ["TEMPERGRAPH_PAIR_DIR"]) / (os.environ["PYTEST_XDIST_WORKER"] + ".json")).write_text(
        json.dumps({"tmp": str(tmp_path)}))
'''


def test_the_temporary_folders_of_workers_lie_under_the_controllers_base(tmp_path: Path) -> None:
    # TST-AC30, AC 8 (the base the guard names is the controller's: it holds the workers' folders)
    if is_nested():
        return
    shared = tmp_path / "shared"
    shared.mkdir()
    module = tmp_path / "test_where.py"
    module.write_text(PROBE_WORKER, encoding="utf-8")
    base = tmp_path / "known-base"
    run = nested_pytest("-n", "2", "--dist", "each", "--basetemp", str(base), str(module), scratch=True,
                        env={"TEMPERGRAPH_PAIR_DIR": str(shared)})
    assert run.returncode == 0, run.stdout[-3000:] + run.stderr[-1000:]
    for name in ("gw0", "gw1"):
        seen = Path(json.loads((shared / f"{name}.json").read_text())["tmp"])
        assert seen.is_relative_to(base.resolve()), (seen, base)


# --- tests of any package: the engine's pytest plugin (TST-B7, TST-B8) -----------------------------------------

PLUGIN = "tempergraph.pytest_plugin"
"""The name the entry point is registered under: what `-p no:` takes (TST-B11)."""

PLUGIN_MODULE = "tempergraph_pytest_plugin"
"""The top-level module the entry point resolves to: it imports nothing of the engine package (TST-B12)."""

HOMES = '''\
import json
import os
from pathlib import Path

from tempergraph.store.layout import home_path


def _record(name):
    Path(os.environ["TG_RECORD_DIR"], name + ".json").write_text(json.dumps({"home": str(home_path())}))


def test_first():
    _record("first")


def test_second():
    _record("second")
'''

LOOP = '''\
import os

from tempergraph.improve import child


def test_loop_is_off():
    assert os.environ["TEMPERGRAPH_LOOP"] == "off"
    assert child.mode() == "off"


def test_a_test_sets_the_loop_itself(monkeypatch):
    monkeypatch.setenv("TEMPERGRAPH_LOOP", "inline")
    assert child.mode() == "inline"
'''

WRITES = '''\
from tempergraph.docs import append_jsonl
from tempergraph.observe import rows
from tempergraph.store.layout import ensure_home


def test_writes_the_machine_index_and_stats(tmp_path):
    assert rows.touch_index(tmp_path / "somerepo" / ".tempergraph")
    append_jsonl(rows.stats_path(ensure_home(), "2026-01"), {"row_id": "r-new", "kind": "run"})
'''


def seed_home(base: Path) -> Path:
    """A fake `HOME` with a machine index and a stats file in its `.tempergraph`; returns the `HOME`."""
    home = base / "fakehome"
    folder = home / ".tempergraph"
    (folder / "stats").mkdir(parents=True)
    (folder / "index.json").write_text(
        json.dumps({"schema_version": 1, "roots": [{"path": "/seeded/root/.tempergraph", "repository": "root"}]}),
        encoding="utf-8")
    (folder / "stats" / "2026-01.jsonl").write_text(
        json.dumps({"row_id": "r-seed", "kind": "run", "state_root": "/seeded/root/.tempergraph"}) + "\n",
        encoding="utf-8")
    return home


def install_stand_in(site_dir: Path) -> Path:
    """A stand-in for an installed engine: a folder holding only a `.dist-info` whose `entry_points.txt` is read
    from the engine's `pyproject.toml`. `importlib.metadata` finds it as it finds a pip-installed distribution, so
    the entry-point route itself is exercised with no network and no install. It does not cover the build of the
    wheel. Returns `site_dir`."""
    dist = site_dir / "tempergraph-0.0.0.dist-info"
    if dist.exists():
        return site_dir
    dist.mkdir(parents=True)
    (dist / "METADATA").write_text("Metadata-Version: 2.1\nName: tempergraph\nVersion: 0.0.0\n", encoding="utf-8")
    doc = tomllib.loads((ENGINE_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    pairs = doc["project"]["entry-points"]["pytest11"]
    (dist / "entry_points.txt").write_text(
        "[pytest11]\n" + "".join(f"{name} = {target}\n" for name, target in pairs.items()), encoding="utf-8")
    return site_dir


def package_command(cwd: Path, *args: str, fake_home: Path, record: Path | None = None,
                    block: bool = False) -> tuple[list[str], dict[str, str]]:
    """The command and environment of `python -m pytest` in `cwd` as a package's own run in an environment where
    the engine is installed: no home folder, loop variable or state root given, the engine's `src` and a stand-in
    install on `PYTHONPATH`, and `HOME` a seeded folder. The plugin is named nowhere: the entry point loads it;
    `block` names it with `no:`."""
    import site

    env = nested_env()
    for var in ("TEMPERGRAPH_HOME", "TEMPERGRAPH_LOOP", "TEMPERGRAPH_STATE_ROOT", "PYTEST_PLUGINS"):
        env.pop(var, None)
    env["HOME"] = str(fake_home)
    env["PYTHONUSERBASE"] = site.getuserbase()  # a changed HOME must not hide the user's installed packages
    stand_in = install_stand_in(fake_home.parent / "site")
    env["PYTHONPATH"] = os.pathsep.join([str(ENGINE_ROOT / "src"), str(stand_in)])
    if record is not None:
        env["TG_RECORD_DIR"] = str(record)
    plugin = ["-p", f"no:{PLUGIN}"] if block else []
    return [sys.executable, "-m", "pytest", "-p", "no:cacheprovider", *plugin, *args], env


def package_pytest(cwd: Path, *args: str, fake_home: Path, record: Path | None = None,
                   block: bool = False) -> subprocess.CompletedProcess[str]:
    """`python -m pytest` in `cwd` as a package's own run (`package_command`), run to its end."""
    cmd, env = package_command(cwd, *args, fake_home=fake_home, record=record, block=block)
    return subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True, stdin=subprocess.DEVNULL,
                          timeout=300, check=False)


def test_a_package_without_a_conftest_gets_a_home_folder_of_its_own(tmp_path: Path) -> None:  # TST-AC9, AC 1
    if is_nested():
        return
    package = tmp_path / "package"
    package.mkdir()
    (package / "test_homes.py").write_text(HOMES, encoding="utf-8")
    fake = seed_home(tmp_path)
    real = (fake / ".tempergraph").resolve()
    temp = Path(tempfile.gettempdir()).resolve()

    here = tmp_path / "records-here"
    here.mkdir()
    run = package_pytest(package, fake_home=fake, record=here)
    assert run.returncode == 0, run.stdout[-3000:] + run.stderr[-1000:]
    first, second = (Path(json.loads((here / f"{n}.json").read_text())["home"]) for n in ("first", "second"))
    assert first != second
    for home in (first, second):
        assert home.resolve() != real
        assert home.resolve().is_relative_to(temp) and not home.resolve().is_relative_to(fake.resolve())

    # started in another folder, naming the test's path
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    there = tmp_path / "records-there"
    there.mkdir()
    run = package_pytest(elsewhere, str(package / "test_homes.py"), fake_home=fake, record=there)
    assert run.returncode == 0, run.stdout[-3000:] + run.stderr[-1000:]
    home = Path(json.loads((there / "first.json").read_text())["home"]).resolve()
    assert home != real and home.is_relative_to(temp) and not home.is_relative_to(fake.resolve())


def test_a_package_without_a_conftest_runs_with_the_loop_off(tmp_path: Path) -> None:  # TST-AC10, AC 1
    if is_nested():
        return
    package = tmp_path / "package"
    package.mkdir()
    (package / "test_loop.py").write_text(LOOP, encoding="utf-8")
    run = package_pytest(package, fake_home=seed_home(tmp_path))
    assert run.returncode == 0, run.stdout[-3000:] + run.stderr[-1000:]
    assert "2 passed" in run.stdout, run.stdout[-1500:]  # the test that sets `inline` itself keeps its value


def test_a_package_run_leaves_the_real_home_folder_as_it_was(tmp_path: Path) -> None:  # TST-AC11, AC 2
    if is_nested():
        return
    package = tmp_path / "package"
    package.mkdir()
    (package / "test_writes.py").write_text(WRITES, encoding="utf-8")
    fake = seed_home(tmp_path)
    home = fake / ".tempergraph"

    before = hash_tree(home)
    run = package_pytest(package, fake_home=fake)
    assert run.returncode == 0, run.stdout[-3000:] + run.stderr[-1000:]
    assert hash_tree(home) == before

    # the control: with the plugin blocked the same tests write the real home folder, so the check can fail
    run = package_pytest(package, fake_home=fake, block=True)
    assert run.returncode == 0, run.stdout[-3000:] + run.stderr[-1000:]
    assert hash_tree(home) != before


ROUTE = '''\
import json
import os
from pathlib import Path

from tempergraph.store.layout import home_path


def test_record():
    row = {"home": str(home_path()), "loop": os.environ.get("TEMPERGRAPH_LOOP")}
    Path(os.environ["TG_RECORD_DIR"], "route.json").write_text(json.dumps(row))
'''


def _route(package: Path, fake: Path, record: Path, *, block: bool = False) -> dict[str, str | None]:
    run = package_pytest(package, fake_home=fake, record=record, block=block)
    assert run.returncode == 0, run.stdout[-3000:] + run.stderr[-1000:]
    return json.loads((record / "route.json").read_text())  # type: ignore[no-any-return]


def test_the_entry_point_route_loads_the_plugin_in_an_installed_environment(tmp_path: Path) -> None:
    # TST-AC15, AC 5, AC 2: no `-p` names the plugin; the entry point of the stand-in install loads it
    if is_nested():
        return
    package = tmp_path / "package"
    package.mkdir()
    (package / "test_route.py").write_text(ROUTE, encoding="utf-8")
    fake = seed_home(tmp_path)
    record = tmp_path / "records"
    record.mkdir()
    seen = _route(package, fake, record)
    home = Path(str(seen["home"])).resolve()
    assert home != (fake / ".tempergraph").resolve()
    assert home.is_relative_to(Path(tempfile.gettempdir()).resolve()) and not home.is_relative_to(fake.resolve())
    assert seen["loop"] == "off"


def test_blocking_the_plugin_switches_the_isolation_off(tmp_path: Path) -> None:  # TST-AC16, AC 5
    if is_nested():
        return
    package = tmp_path / "package"
    package.mkdir()
    (package / "test_route.py").write_text(ROUTE, encoding="utf-8")
    fake = seed_home(tmp_path)
    blocked = tmp_path / "records-blocked"
    blocked.mkdir()
    seen = _route(package, fake, blocked, block=True)
    assert Path(str(seen["home"])).resolve() == (fake / ".tempergraph").resolve()
    assert seen["loop"] is None
    again = tmp_path / "records-again"
    again.mkdir()
    seen = _route(package, fake, again)  # the same folder with no option is isolated again
    assert Path(str(seen["home"])).resolve() != (fake / ".tempergraph").resolve()
    assert seen["loop"] == "off"


SCOPES = '''\
import json
import os
from pathlib import Path

import pytest

from tempergraph.store.layout import home_path


def _record(name):
    row = {"home": str(home_path()), "loop": os.environ.get("TEMPERGRAPH_LOOP")}
    Path(os.environ["TG_RECORD_DIR"], name + ".json").write_text(json.dumps(row))


_record("import")


@pytest.fixture(scope="session", autouse=True)
def _session_scope():
    _record("session")


@pytest.fixture(scope="module", autouse=True)
def _module_scope():
    _record("module")


class TestScopes:
    @pytest.fixture(scope="class", autouse=True)
    def _class_scope(self):
        _record("class")

    def test_reads_its_own_home(self):
        _record("test")
'''


def test_code_outside_the_tests_gets_a_session_home_and_the_loop_off(tmp_path: Path) -> None:
    # TST-AC12, TST-AC14, AC 2
    if is_nested():
        return
    package = tmp_path / "package"
    package.mkdir()
    (package / "test_scopes.py").write_text(SCOPES, encoding="utf-8")
    fake = seed_home(tmp_path)
    record = tmp_path / "records"
    record.mkdir()
    run = package_pytest(package, fake_home=fake, record=record)
    assert run.returncode == 0, run.stdout[-3000:] + run.stderr[-1000:]
    seen = {n: json.loads((record / f"{n}.json").read_text()) for n in ("import", "session", "module", "class", "test")}
    real = (fake / ".tempergraph").resolve()
    temp = Path(tempfile.gettempdir()).resolve()
    for name, row in seen.items():
        home = Path(row["home"]).resolve()
        assert home != real and home.is_relative_to(temp) and not home.is_relative_to(fake.resolve()), name
        assert row["loop"] == "off", name
    for name in ("import", "session", "module", "class"):
        assert seen["test"]["home"] != seen[name]["home"], name


def test_two_runs_started_together_read_two_import_time_homes(tmp_path: Path) -> None:  # TST-AC13, AC 2
    if is_nested():
        return
    package = tmp_path / "package"
    package.mkdir()
    (package / "test_scopes.py").write_text(SCOPES, encoding="utf-8")
    fake = seed_home(tmp_path)
    records = []
    procs = []
    for n in range(2):  # both start before either is waited for
        record = tmp_path / f"records-{n}"
        record.mkdir()
        records.append(record)
        cmd, env = package_command(package, fake_home=fake, record=record)
        procs.append(subprocess.Popen(cmd, cwd=package, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                      text=True, stdin=subprocess.DEVNULL))
    outputs = [p.communicate(timeout=300)[0] for p in procs]
    for p, out in zip(procs, outputs):
        assert p.returncode == 0, out[-3000:]
    first, second = (json.loads((r / "import.json").read_text())["home"] for r in records)
    assert first != second


def other_copy(base: Path) -> Path:
    """A folder standing for another installed copy of the engine: a `tempergraph` package that is not the
    checkout's, its own copy of the plugin module, and the stand-in install that registers the entry point."""
    folder = base / "other-copy"
    (folder / "tempergraph").mkdir(parents=True)
    (folder / "tempergraph" / "__init__.py").write_text("OTHER_COPY = True\n", encoding="utf-8")
    shutil.copy(ENGINE_ROOT / "src" / f"{PLUGIN_MODULE}.py", folder / f"{PLUGIN_MODULE}.py")
    return install_stand_in(folder)


PROBE = "tests/test_suite_isolation.py::test_the_engine_comes_from_this_checkout"


def test_the_engine_comes_from_this_checkout() -> None:  # TST-AC17, TST-AC18, AC 1 (the probe of the nested runs)
    if not is_nested():
        return
    import tempergraph

    assert Path(tempergraph.__file__).resolve().is_relative_to((ENGINE_ROOT / "src").resolve()), tempergraph.__file__
    assert not hasattr(tempergraph, "OTHER_COPY")


def test_a_run_in_one_process_tests_the_checkout_beside_another_installed_copy(tmp_path: Path) -> None:
    # TST-AC17, AC 1
    if is_nested():
        return
    copy = other_copy(tmp_path)
    run = nested_pytest("-n", "0", "--trace-config", PROBE, env={"PYTHONPATH": str(copy)})
    assert run.returncode == 0, run.stdout[-3000:] + run.stderr[-1000:]
    assert outcome_counts(run.stdout) == {"passed": 1}, run.stdout[-1500:]
    registered = [ln for ln in run.stdout.splitlines() if PLUGIN_MODULE in ln and "registered" in ln]
    assert any(copy.name in ln for ln in registered), run.stdout[-3000:]  # the entry point was registered


def test_a_run_on_workers_tests_the_checkout_beside_another_installed_copy(tmp_path: Path) -> None:
    # TST-AC18, AC 1
    if is_nested():
        return
    copy = other_copy(tmp_path)
    run = nested_pytest("-n", "2", "--dist", "each", PROBE, env={"PYTHONPATH": str(copy)})
    assert run.returncode == 0, run.stdout[-3000:] + run.stderr[-1000:]
    assert outcome_counts(run.stdout) == {"passed": 2}, run.stdout[-1500:]


SIGN_IN_PROBE = '''\
import os
from pathlib import Path

from tempergraph.schedule import credentials

from tests.conftest import CALLER_ENGINE_VARS, REAL_HOME, SIGN_IN_FOLDER_VAR

EXECUTORS = sorted(credentials.LOGIN_FILES)


def test_the_callers_sign_in_is_out_of_sight():
    assert all((REAL_HOME / rel).is_file() for ex in EXECUTORS for rel in credentials.LOGIN_FILES[ex])  # the caller has one
    assert Path.home() != REAL_HOME and not any(Path.home().glob(".*/*"))
    assert not [n for n in (*credentials.CREDENTIAL_NAMES, SIGN_IN_FOLDER_VAR, *CALLER_ENGINE_VARS) if n in os.environ]
    held = credentials.held_kinds(EXECUTORS, dict(os.environ), credentials.read_profile())
    assert held == {ex: frozenset() for ex in EXECUTORS}


def test_a_test_that_needs_a_sign_in_creates_it():
    for ex in EXECUTORS:
        path = Path.home() / credentials.LOGIN_FILES[ex][0]
        path.parent.mkdir(parents=True)
        path.write_text("{}", encoding="utf-8")
        assert credentials.login_cached(ex)
'''


def test_no_test_sees_the_callers_sign_in(tmp_path: Path) -> None:  # TST-AC19 (issue 185)
    """A nested run whose caller is signed in every way the credential check knows: sign-in files in its home
    folder, a config folder with one more, and every credential variable set; it also exports the engine variables
    that change what a run does (`TEMPERGRAPH_AUTONOMY=record` and the rest of `CALLER_ENGINE_VARS`)."""
    from tempergraph.schedule import credentials

    from .conftest import CALLER_ENGINE_VARS, HOME_VARS, REAL_HOME, SIGN_IN_FOLDER_VAR

    # this test's own process first: the home is not the caller's and holds no sign-in, no credential name is set
    assert Path.home() != REAL_HOME and tmp_path.parent.parent in Path.home().parents
    assert not [n for n in (*credentials.CREDENTIAL_NAMES, SIGN_IN_FOLDER_VAR, *CALLER_ENGINE_VARS) if n in os.environ]
    assert not any(credentials.login_cached(ex) for ex in credentials.LOGIN_FILES)
    if is_nested():
        return
    caller, folder = tmp_path / "caller", tmp_path / "claude-config"
    for path in (*(caller / rel for rels in credentials.LOGIN_FILES.values() for rel in rels),
                 folder / ".credentials.json"):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("{}", encoding="utf-8")
    module = tmp_path / "test_sign_in_probe.py"
    module.write_text(SIGN_IN_PROBE, encoding="utf-8")
    env = {**dict.fromkeys(HOME_VARS, str(caller)), **dict.fromkeys(sorted(credentials.CREDENTIAL_NAMES), "caller-secret"),
           SIGN_IN_FOLDER_VAR: str(folder), "TEMPERGRAPH_AUTONOMY": "record", "TEMPERGRAPH_FLUSHER": "off",
           "TEMPERGRAPH_SCHEDULE_TOKEN": "caller-token"}
    assert set(env) - set(HOME_VARS) - credentials.CREDENTIAL_NAMES - {SIGN_IN_FOLDER_VAR} <= set(CALLER_ENGINE_VARS)
    run = nested_pytest("-n", "0", str(module), scratch=True, env=env)
    assert outcome_counts(run.stdout) == {"passed": 2}, run.stdout[-3000:] + run.stderr[-1000:]


def test_git_in_a_test_reads_the_suites_own_global_configuration(repo: Path) -> None:  # TST-AC20
    """The temporary home hides the caller's global git configuration, so the suite gives its own: an identity,
    and no background maintenance, which holds `objects/maintenance.lock` for a moment after a commit."""
    def value(key: str) -> str:
        return subprocess.run(["git", "config", "--global", "--get", key], cwd=repo, capture_output=True, text=True,
                              check=False).stdout.strip()

    assert (value("maintenance.auto"), value("gc.auto"), value("commit.gpgsign")) == ("false", "0", "false")
    assert value("user.name") and value("user.email") and value("init.defaultBranch") == "main"
    origin = subprocess.run(["git", "config", "--global", "--show-origin", "--get", "gc.auto"], cwd=repo,
                            capture_output=True, text=True, check=False).stdout
    assert str(Path.home() / ".gitconfig") in origin


def test_the_install_declares_the_plugin_under_the_pytest_entry_point() -> None:  # TST-AC15, AC 5
    doc = tomllib.loads((ENGINE_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert doc["project"]["entry-points"]["pytest11"] == {PLUGIN: PLUGIN_MODULE}
    src = ENGINE_ROOT / "src"
    module = src / f"{PLUGIN_MODULE}.py"
    assert module.is_file()
    assert not (src / "tempergraph" / "pytest_plugin.py").exists()
    for node in ast.walk(ast.parse(module.read_text(encoding="utf-8"))):  # loading it imports no engine code (TST-B12)
        names = [a.name for a in node.names] if isinstance(node, ast.Import) else (
            [node.module or ""] if isinstance(node, ast.ImportFrom) else [])
        for name in names:
            assert not name.startswith("tempergraph"), name


def test_the_specs_state_the_isolation_and_the_verb_without_naming_a_workflow() -> None:  # AC 4
    specs = DOCS / "specs"
    suite = (specs / "test-suite.spec.md").read_text(encoding="utf-8")
    stats = (specs / "central-run-stats.spec.md").read_text(encoding="utf-8")
    cli = (specs / "engine-cli.spec.md").read_text(encoding="utf-8")
    for n in range(7, 13):
        assert f"### TST-B{n} " in suite
    for n in range(14, 21):  # AC 11: the one-file-per-case rule and the rules of the live-thread guard
        assert f"### TST-B{n} " in suite
    for n in range(21, 33):  # TST-AC31 and TST-AC32: the sub-folders that pytest skips
        assert f"TST-AC{n} " in suite
    assert len(suite.splitlines()) <= 400 and len(suite.encode("utf-8")) <= 30_720
    for n in range(17, 25):
        assert f"### CST-B{n} " in stats
    assert "`-p no:tempergraph.pytest_plugin`" in suite
    assert "where the engine is installed" in suite
    assert "the entry stays until `stats forget` removes it (CST-B17)" in stats
    assert "`stats flush`, `stats sync` and `stats forget`" in cli
    names = workflow_names()
    assert names
    for name in names:
        for text in (suite, stats):
            assert name not in text, name
