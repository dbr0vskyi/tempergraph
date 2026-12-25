"""A read of every thread grows with what is live, not with the history (LOS-B24 to LOS-B26, LOS-AC10).

`attention` is the verb that reads every thread today; `status --short` joins it when the line form exists. Files are
counted, never seconds: the run logs and checkpoints of finished threads must stay closed.
"""

from __future__ import annotations

import builtins
import dataclasses
import io
import json
import os
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

import pytest

from tempergraph.catalog import Catalog
from tempergraph.cli.main import main
from tempergraph.constants import ExitCode
from tempergraph.executors.registry import Registry
from tempergraph.executors.standins import standin

from .conftest import hash_tree
from .fixtures.workflows import two_step
from .test_cli import happy, settings
from .test_run import DRAFT, judge, verdict_block

FINISHED = 30


def catalog() -> Catalog:
    return Catalog(specs={"demo": two_step(), "other": dataclasses.replace(two_step(), name="other")})


def run(repo: Path, ex: Any, *argv: str) -> tuple[int, str]:
    reg = Registry()
    if ex is not None:
        reg.register(ex)
    out, err = io.StringIO(), io.StringIO()
    code = main(list(argv), catalog=catalog(), registry=reg, cwd=repo, out=out, err=err, run_settings=settings,
                signals=({}, True))
    return code, out.getvalue() if ex is None else err.getvalue()


@pytest.fixture
def store(repo: Path) -> Path:
    """30 finished threads of `demo` and one thread of `other` paused at a gate."""
    for n in range(FINISHED):
        code, text = run(repo, happy(), "run", "demo", "notes", "--task-id", f"F-{n:02d}")
        assert code == 0, text
    paused = standin("claude", steps=[DRAFT], judges=[judge(verdict_block("UNVERIFIABLE"))])
    code, text = run(repo, paused, "run", "other", "notes", "--task-id", "P-1")
    assert code == ExitCode.PAUSED, text
    return repo


def folder(repo: Path, task: str) -> Path:
    return repo / ".tempergraph" / "runs" / "demo" / task


@contextmanager
def counted(repo: Path) -> Iterator[dict[str, list[str]]]:
    """Name every file opened and every database connected under the state root."""
    root = str(repo / ".tempergraph")
    seen: dict[str, list[str]] = {"open": [], "connect": []}
    real_open, real_connect = builtins.open, sqlite3.connect

    def watching_open(file: Any, *a: Any, **k: Any) -> Any:
        if isinstance(file, str | os.PathLike) and str(file).startswith(root):
            seen["open"].append(str(file))
        return real_open(file, *a, **k)

    def watching_connect(database: Any, *a: Any, **k: Any) -> Any:
        seen["connect"].append(str(database))
        return real_connect(database, *a, **k)

    builtins.open = watching_open  # type: ignore[assignment]
    import io as io_module

    real_io_open, io_module.open = io_module.open, watching_open  # type: ignore[assignment]
    sqlite3.connect = watching_connect  # type: ignore[assignment]
    try:
        yield seen
    finally:
        builtins.open, io_module.open, sqlite3.connect = real_open, real_io_open, real_connect


def attention(repo: Path) -> tuple[dict[str, Any], dict[str, list[str]]]:
    with counted(repo) as seen:
        code, text = run(repo, None, "attention", "--json")
    assert code == 0, text
    return json.loads(text), seen


def logs_of(seen: dict[str, list[str]], workflow: str) -> list[str]:
    return [p for p in seen["open"] if f"/runs/{workflow}/" in p and p.endswith("run.jsonl")]


def test_attention_leaves_finished_threads_closed(store: Path) -> None:  # LOS-AC10 (LOS-B24, LOS-B26), AC 2
    doc, seen = attention(store)
    assert [i["thread_id"] for i in doc["items"]] == ["other/P-1"]  # the paused thread is listed, read in full
    assert logs_of(seen, "other"), "the paused thread's run log is read"
    assert logs_of(seen, "demo") == []  # no run log of a finished thread
    # the one database of `demo` is listed (one connection); a checkpoint read of 30 threads would open far more
    assert len([c for c in seen["connect"] if "demo.sqlite" in c]) <= 1
    assert [c for c in seen["connect"] if "other.sqlite" in c]  # the paused thread's checkpoint is read


def damage_cases(repo: Path) -> dict[str, Any]:
    def missing() -> None:
        (folder(repo, "F-01") / "short-record.json").unlink()

    def unreadable() -> None:
        (folder(repo, "F-02") / "short-record.json").write_text("{not json", encoding="utf-8")

    def later_schema() -> None:
        path = folder(repo, "F-03") / "short-record.json"
        path.write_text(json.dumps({**json.loads(path.read_text()), "schema_version": 99}), encoding="utf-8")

    def older_than_log() -> None:
        log = folder(repo, "F-04") / "run.jsonl"
        stamp = (folder(repo, "F-04") / "short-record.json").stat().st_mtime_ns + 5_000_000_000
        os.utime(log, ns=(stamp, stamp))

    return {"F-01": missing, "F-02": unreadable, "F-03": later_schema, "F-04": older_than_log}


def test_a_thread_without_a_current_record_is_read_in_full(store: Path) -> None:  # LOS-AC10 (LOS-B25)
    cases = damage_cases(store)
    for damage in cases.values():
        damage()
    before = hash_tree(store / ".tempergraph")
    doc, seen = attention(store)
    assert hash_tree(store / ".tempergraph") == before  # a read writes nothing
    opened = {Path(p).parent.name for p in logs_of(seen, "demo")}
    assert opened <= set(cases)  # only the threads that need it open their log
    # each of the four is read from its checkpoint, one connection each besides the listing
    assert len([c for c in seen["connect"] if "demo.sqlite" in c]) >= len(cases)
    assert {i["thread_id"] for i in doc["items"]} == {"other/P-1"}


def short(repo: Path, *argv: str) -> tuple[str, dict[str, list[str]]]:
    with counted(repo) as seen:
        code, text = run(repo, None, "status", *argv)
    assert code == 0, text
    return text, seen


def test_status_short_leaves_finished_threads_closed(store: Path) -> None:  # LOS-AC10 (LOS-B24, LOS-B26), AC 2
    text, seen = short(store, "--short")
    lines = text.splitlines()
    assert [ln.split()[0] for ln in lines[:1]] == ["other/P-1"] and "30 finished threads left out" in lines[1]
    assert logs_of(seen, "demo") == []
    assert len([c for c in seen["connect"] if "demo.sqlite" in c]) <= 1
    assert logs_of(seen, "other")  # the paused thread is read in full


def test_status_full_opens_no_run_log_of_a_finished_thread(store: Path) -> None:  # LOS-AC10 (LOS-B24), AC 2
    _, seen = short(store, "--full")
    assert logs_of(seen, "demo") == []


def test_status_short_reads_a_thread_without_a_current_record_in_full(store: Path) -> None:  # LOS-AC10 (LOS-B25), AC 2
    cases = damage_cases(store)
    for damage in cases.values():
        damage()
    before = hash_tree(store / ".tempergraph")
    text, seen = short(store, "--short")
    assert hash_tree(store / ".tempergraph") == before
    assert {Path(p).parent.name for p in logs_of(seen, "demo")} <= set(cases)
    assert len([c for c in seen["connect"] if "demo.sqlite" in c]) >= len(cases)
    assert "30 finished threads left out" in text  # the four read in full are finished too


def test_a_record_equal_in_time_to_the_log_is_current(store: Path) -> None:  # LOS-AC10 (LOS-B24)
    log, record = folder(store, "F-05") / "run.jsonl", folder(store, "F-05") / "short-record.json"
    stamp = log.stat().st_mtime_ns
    os.utime(record, ns=(stamp, stamp))
    _, seen = attention(store)
    assert logs_of(seen, "demo") == []
