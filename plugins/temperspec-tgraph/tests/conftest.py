"""The package's tests run against the engine source of this repository when it sits next to the package, as the
engine's own suite does, and not against another copy of the engine installed in the environment (a checkout or a
worktree whose environment was installed from another one has an older engine).

The package's own pytest configuration also lives here (PTS-B1 to PTS-B4, PTS-B8): `python -m pytest` in the package's
folder spreads its tests over one worker per processor, at most four, with each file's tests on one worker. `-n 0`
runs one process; any other `-n`, `--dist`, `-d`, `--tx` or `--pdb` the caller gives is left alone. A start that
replaces the package's default options (`-o addopts=`, as the engine's cases of one package file do) starts no
worker. When `pytest-xdist` is missing (or switched off with `-p no:xdist`) the suite runs in one process and says
which package to install, so no option is ever unknown. A pytest child that a test starts is no worker: the worker
names are kept out of the test's environment."""

from __future__ import annotations

import os
import sys
from collections.abc import Iterator
from pathlib import Path

import pytest

MAX_WORKERS = 4

_ENGINE_SRC = Path(__file__).resolve().parents[2] / "tempergraph" / "engine" / "src"
if (_ENGINE_SRC / "tempergraph").is_dir() and sys.path[:1] != [str(_ENGINE_SRC)]:
    sys.path.insert(0, str(_ENGINE_SRC))
if (_ENGINE_SRC / "tempergraph").is_dir():
    # The engine starts a check as a worker process (`python -m tempergraph.run.check_worker`), which imports the
    # installed engine unless the same source comes first on its path: a run through `start` then asks the worker
    # for what the engine of this repository gives (the notes a command run leaves out, `leave_out`).
    _held = [p for p in os.environ.get("PYTHONPATH", "").split(os.pathsep) if p and p != str(_ENGINE_SRC)]
    os.environ["PYTHONPATH"] = os.pathsep.join([str(_ENGINE_SRC), *_held])


def default_workers() -> int:
    """One worker per processor the machine offers, at most four (the engine's suite counts the same way)."""
    return max(1, min(os.cpu_count() or 1, MAX_WORKERS))


def _xdist_loaded(config: pytest.Config) -> bool:
    return config.pluginmanager.hasplugin("xdist")


@pytest.hookimpl(tryfirst=True)
def pytest_cmdline_main(config: pytest.Config) -> None:
    """Choose the default worker count before the runner reads its options (a conftest is asked this hook only when
    it is an initial conftest: this one is, for a start with no argument and for one that names a file under `tests`)."""
    if os.environ.get("PYTEST_XDIST_WORKER") or not _xdist_loaded(config):
        return
    if not config.getini("addopts"):  # the package's default options were replaced by none (`-o addopts=`)
        return
    opt = config.option
    if getattr(opt, "numprocesses", None) is not None:  # `-n <k>` was given, `-n 0` included
        return
    if getattr(opt, "dist", "no") != "no" or getattr(opt, "distload", False):
        return
    if getattr(opt, "tx", None) or getattr(opt, "usepdb", False):
        return
    workers = default_workers()
    if workers > 1:
        opt.numprocesses = workers
        opt.dist = "loadfile"  # one file's tests stay on one worker (module-scoped scratch repositories)


def pytest_terminal_summary(terminalreporter: object, config: pytest.Config) -> None:
    """One line when the parallel runner is not in use because it is missing."""
    if not _xdist_loaded(config):
        terminalreporter.write_line(  # type: ignore[attr-defined]
            "pytest-xdist is not active: every test ran in one process. Install it with "
            "`python -m pip install pytest-xdist` to run on up to four workers."
        )


@pytest.fixture(autouse=True)
def _a_pytest_child_is_no_worker(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """A pytest child that a test starts inherits the test's environment: keep the names that a worker holds
    (`PYTEST_XDIST_WORKER`, `PYTEST_XDIST_WORKER_COUNT`, ...) out of it, so the child runs on the workers of its own start."""
    for name in [n for n in os.environ if n.startswith("PYTEST_XDIST")]:
        monkeypatch.delenv(name)
    yield
