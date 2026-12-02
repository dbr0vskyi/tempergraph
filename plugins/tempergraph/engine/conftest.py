"""The project's own pytest configuration: how many worker processes the suite runs on (TST-B1 to TST-B3).

`python -m pytest` in this folder spreads its tests over one worker per processor, at most four (an earlier
engine ran its suite on four workers, never `auto`). `-n 0` runs one process; any other `-n`, `--dist` or `--tx` the
caller gives is left alone. When `pytest-xdist` is missing (or switched off with `-p no:xdist`) the suite runs in
one process and says which package to install, so no option is ever unknown. `--shard K/N` runs the K-th of N
shares of the tests, so that N machines run the suite side by side (TST-B21).
"""

from __future__ import annotations

import os

import pytest

MAX_WORKERS = 4


def default_workers() -> int:
    return max(1, min(os.cpu_count() or 1, MAX_WORKERS))


def _xdist_loaded(config: pytest.Config) -> bool:
    return config.pluginmanager.hasplugin("xdist")


@pytest.hookimpl(tryfirst=True)
def pytest_cmdline_main(config: pytest.Config) -> None:
    """Choose the default worker count before the runner reads its options (a conftest is asked this hook only
    when it is an initial conftest, which this one is: it sits in the rootdir)."""
    if os.environ.get("PYTEST_XDIST_WORKER") or not _xdist_loaded(config):
        return
    opt = config.option
    if getattr(opt, "numprocesses", None) is not None:  # `-n <k>` was given, `-n 0` included
        return
    if getattr(opt, "distload", False) or getattr(opt, "tx", None) or getattr(opt, "usepdb", False):
        return
    workers = default_workers()
    if workers > 1:
        opt.numprocesses = workers


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption(
        "--shard", metavar="K/N", default=None,
        help="run only the K-th of N shares of the collected tests (1 <= K <= N); the N shares together run every "
             "test once (TST-B21)",
    )


def parse_shard(value: str) -> tuple[int, int]:
    """`K/N` as the 0-based index of the share and the number of shares; anything else is a usage error."""
    k, sep, n = value.partition("/")
    if not (sep and k.isdigit() and n.isdigit() and 1 <= int(k) <= int(n)):
        raise pytest.UsageError(f"--shard takes K/N with 1 <= K <= N, not {value!r}")
    return int(k) - 1, int(n)


@pytest.hookimpl(trylast=True)
def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    """Keep one share of the tests: every N-th test in the order of their ids, starting at the K-th. Long tests of one
    file sit next to each other in that order, so they fall into different shares (TST-B21)."""
    value = config.getoption("shard", None)
    if not value:
        return
    index, count = parse_shard(value)
    ranked = sorted(range(len(items)), key=lambda i: items[i].nodeid)
    keep = {i for rank, i in enumerate(ranked) if rank % count == index}
    deselected = [item for i, item in enumerate(items) if i not in keep]
    items[:] = [item for i, item in enumerate(items) if i in keep]
    if deselected:
        config.hook.pytest_deselected(items=deselected)


def pytest_terminal_summary(terminalreporter: object, config: pytest.Config) -> None:
    """One line when the parallel runner is not in use because it is missing (the header is hidden by `-q`)."""
    if not _xdist_loaded(config):
        terminalreporter.write_line(  # type: ignore[attr-defined]
            "pytest-xdist is not active: every test ran in one process. Install it with the `dev` extra "
            "(python -m pip install -e '.[dev]') to run on up to four workers."
        )
