"""The detached run's process replays its ticket and keeps what it writes in `process.log` (DTR-AC5, DTR-AC6)."""

from __future__ import annotations

import io
import json
from pathlib import Path
from typing import Any

import pytest

from tempergraph.catalog import Catalog
from tempergraph.cli import detached, detached_ticket
from tempergraph.executors.registry import Registry
from tempergraph.executors.standins import ScriptedExecutor
from tempergraph.store.layout import run_dir, state_root_path

from .fixtures.workflows import two_step
from .test_cli import PERSON, cli, happy, settings
from .test_run import records
from .test_wait_runner_frees_lock import failing, pausing

CALLER = {"kind": "agent", "confidence": "attested", "call_id": "call-77", "decided_by": "agent", "relay": True}
KEY = "sk-ant-CANARY0123456789abcdef"


def process(repo: Path, ex: ScriptedExecutor | None, verb: str, words: list[str], *, caller: dict[str, Any] | None = None,
            monkeypatch: pytest.MonkeyPatch) -> tuple[int, str]:
    """One ticket, one process entry in this interpreter; returns its exit code and the ticket id."""
    monkeypatch.chdir(repo)
    root = state_root_path(repo)
    tid = detached_ticket.write(root, {"verb": verb, "words": words, "caller": caller or CALLER, "cwd": str(repo), "files": {}})
    reg = Registry()
    if ex is not None:
        reg.register(ex)
    code = detached.main([tid], catalog=Catalog(specs={"demo": two_step()}), registry=reg, run_settings=settings,
                         signals=PERSON)
    return code, tid


def log_of(repo: Path, task: str = "T-1") -> str:
    path = run_dir(state_root_path(repo), "demo", task) / "process.log"
    return path.read_text() if path.exists() else ""


def run_words(task: str = "T-1", *extra: str) -> list[str]:
    return ["demo", "Release", "1.2", "notes", "--task-id", task, *extra]


def test_finished_run_is_kept_and_readable_DTR_AC6(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # DTR-AC6, LOS-AC7
    code, _ = process(repo, happy(), "run", run_words(), monkeypatch=monkeypatch)
    assert code == 0
    text = log_of(repo)
    assert "demo/T-1" in text and "finished" in text
    code, out, _ = cli(repo, None, "logs", "demo/T-1", "--kind", "process")
    assert code == 0 and "demo/T-1" in str(out)


def test_paused_run_keeps_the_resume_command_DTR_AC6(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # DTR-AC6
    code, _ = process(repo, pausing(), "run", run_words(), monkeypatch=monkeypatch)
    assert code == 3
    assert "tempergraph resume" in log_of(repo)
    assert "tempergraph resume" in str(cli(repo, None, "logs", "demo/T-1", "--kind", "process")[1])


def test_failed_run_is_kept_DTR_AC6(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # DTR-AC6
    code, _ = process(repo, failing(), "run", run_words(), monkeypatch=monkeypatch)
    assert code != 0 and "demo/T-1" in log_of(repo)
    assert cli(repo, None, "logs", "demo/T-1", "--kind", "process")[0] == 0


def test_a_second_process_adds_after_the_first_and_a_stop_is_kept_DTR_AC6(  # DTR-AC6
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    code, _ = process(repo, pausing(), "run", run_words(), monkeypatch=monkeypatch)
    assert code == 3
    first = log_of(repo)
    code, _ = process(repo, pausing(), "resume", ["demo", "T-1", "--decision", "stop", "--reason", "request"],
                      monkeypatch=monkeypatch)
    assert code == 4, log_of(repo)
    both = log_of(repo)
    assert both.startswith(first) and len(both) > len(first)
    assert "demo/T-1" in both[len(first):]


def test_what_the_process_writes_is_scrubbed_DTR_AC6(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # DTR-AC6, SEC-B8
    process(repo, happy(), "run", run_words(), monkeypatch=monkeypatch)
    folder = run_dir(state_root_path(repo), "demo", "T-1")
    writer = detached.Writer(lambda: folder / "process.log")
    writer.write(f"leak {KEY}\n")
    text = (folder / "process.log").read_text()
    assert KEY not in text and "leak" in text


def test_refused_start_writes_nothing_to_a_run_folder_DTR_AC6(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # DTR-AC6, DTR-AC4
    code, tid = process(repo, happy(), "run", run_words("T-5", "--pause-before", "nope"), monkeypatch=monkeypatch)
    assert code == 2
    assert not run_dir(state_root_path(repo), "demo", "T-5").exists()
    result = json.loads(detached_ticket.result_path(state_root_path(repo), tid).read_text())
    assert result["exit_code"] == 2 and "nope" in result["text"]


def test_run_started_holds_the_tickets_caller_DTR_AC5(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # DTR-AC5, DTR-B8
    code, _ = process(repo, pausing(), "run", run_words(), monkeypatch=monkeypatch)
    assert code == 3
    started = [r for r in records(repo) if r["kind"] == "run_started"]
    assert started and started[0]["caller"] == CALLER
    assert started[0]["caller"]["decided_by"] == "agent" and started[0]["caller"]["relay"] is True


def test_a_missing_ticket_exits_2_DTR_AC5(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # DTR-AC5
    monkeypatch.chdir(repo)
    err = io.StringIO()
    assert detached.main(["no-such-ticket"], err=err) == 2
    assert "ticket" in err.getvalue()
