"""The stop document in the output of `run`, `resume` and `rerun` (SDD-B1 to SDD-B3; SDD-AC1, SDD-AC2, SDD-AC3)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from tempergraph.constants import ExitCode
from tempergraph.contracts import InfraCause, SessionResult, Usage
from tempergraph.executors.standins import standin
from tempergraph.observe import stop_document

from .test_cli import cli, happy
from .test_run import DRAFT, REVIEW, judge, verdict_block


def paused(repo: Path, task: str) -> Any:
    ex = standin("claude", steps=[DRAFT], judges=[judge(verdict_block("UNVERIFIABLE"))])
    code, doc, err = cli(repo, ex, "run", "demo", "notes", "--task-id", task, "--json")
    assert code == ExitCode.PAUSED, err
    return ex, doc, err


def infra(repo: Path, task: str) -> tuple[Any, str]:
    broken = SessionResult(ok=False, infra_cause=InfraCause.BROKEN_PIPE, usage=Usage())
    code, doc, err = cli(repo, standin("claude", steps=[broken] * 3), "run", "demo", "notes", "--task-id", task,
                         "--json")
    assert code == ExitCode.BUDGET_OR_INFRA, err
    return doc, err


def why_text(repo: Path, tid: str) -> str:
    code, out, err = cli(repo, None, "why", tid)
    assert code == 0, err
    return str(out)


def why_json(repo: Path, tid: str) -> Any:
    code, doc, err = cli(repo, None, "why", tid, "--json")
    assert code == 0, err
    return doc


def test_exit_3_prints_the_stop_document_between_resume_and_next(repo: Path) -> None:
    # SDD-AC1 (SDD-B1): outcome line, resume command, stop document, then the `next` reads
    _, _, err = paused(repo, "P-1")
    text = why_text(repo, "demo/P-1").strip("\n")
    assert text and len(text) <= 4000
    assert text in err
    resume_at = err.index("tempergraph resume demo P-1")
    next_at = err.index("next: tempergraph status demo/P-1")
    assert err.index("demo/P-1:") < resume_at < err.index(text) < next_at
    assert err.index(text) >= resume_at + len("tempergraph resume demo P-1")
    assert err.rstrip().splitlines()[-1].strip() == "tempergraph attention"
    assert why_json(repo, "demo/P-1")["state"] != "running"  # the lock is free when the document is built


def test_exit_4_prints_the_stop_document_and_no_next(repo: Path) -> None:
    # SDD-AC1 (SDD-B1): a resume that stops prints the document and no `next` read
    ex, _, _ = paused(repo, "S-1")
    code, doc, err = cli(repo, ex, "resume", "demo", "S-1", "--decision", "stop", "--json")
    assert code == ExitCode.STOPPED, err
    text = why_text(repo, "demo/S-1").strip("\n")
    assert text in err and len(text) <= 4000
    assert "next:" not in err and doc["next"] == []
    assert err.index("demo/S-1:") < err.index(text)


def test_exit_5_prints_the_stop_document_before_the_next_reads(repo: Path) -> None:
    # SDD-AC1 (SDD-B1)
    doc, err = infra(repo, "B-1")
    text = why_text(repo, "demo/B-1").strip("\n")
    assert text in err and len(text) <= 4000
    assert err.index("demo/B-1:") < err.index(text) < err.index("next: tempergraph status demo/B-1 --detail")
    assert doc["next"][0] == "tempergraph status demo/B-1 --detail"


def test_a_rerun_that_stops_prints_the_stop_document_of_its_thread(repo: Path) -> None:
    # SDD-AC1 (SDD-B1): the thread is the one rerun printed
    code, _, err = cli(repo, happy(), "run", "demo", "notes", "--task-id", "R-1")
    assert code == 0, err
    ex = standin("claude", steps=[REVIEW], judges=[judge(verdict_block("UNVERIFIABLE"))])
    code, doc, err = cli(repo, ex, "rerun", "demo", "R-1", "--from", "review", "--json")
    assert code == ExitCode.PAUSED, err
    tid = doc["thread_id"]
    assert tid != "demo/R-1"
    text = why_text(repo, tid).strip("\n")
    assert text in err and err.index(tid) < err.index(text)
    assert doc["stop"] == why_json(repo, tid)


def test_json_outcomes_hold_stop_equal_to_why_json(repo: Path) -> None:
    # SDD-AC2 (SDD-B2): every earlier key is kept; a finished run has no `stop`
    ex, doc, _ = paused(repo, "J-1")
    assert doc["stop"] == why_json(repo, "demo/J-1")
    assert {"schema_version", "exit_code", "reason", "thread_id", "message", "payload", "refusals", "warnings",
            "next"} <= set(doc)
    code, doc, err = cli(repo, ex, "resume", "demo", "J-1", "--decision", "stop", "--json")
    assert code == ExitCode.STOPPED, err
    assert doc["stop"] == why_json(repo, "demo/J-1")
    doc, _ = infra(repo, "J-2")
    assert doc["stop"] == why_json(repo, "demo/J-2")
    code, doc, err = cli(repo, happy(), "run", "demo", "notes", "--task-id", "J-3", "--json")
    assert code == 0 and "stop" not in doc, err


@pytest.mark.parametrize("which", ["paused", "stopped", "infra"])
def test_a_stop_document_that_cannot_be_built_changes_nothing_else(
        repo: Path, monkeypatch: pytest.MonkeyPatch, which: str) -> None:
    # SDD-AC3 (SDD-B3)
    def boom(*a: Any, **k: Any) -> Any:
        raise RuntimeError("no document")

    if which == "paused":
        tid = "demo/F-1"
        monkeypatch.setattr(stop_document, "build", boom)
        ex = standin("claude", steps=[DRAFT], judges=[judge(verdict_block("UNVERIFIABLE"))])
        code, doc, err = cli(repo, ex, "run", "demo", "notes", "--task-id", "F-1", "--json")
        assert code == ExitCode.PAUSED, err
        assert doc["next"][-1] == "tempergraph attention" and "tempergraph resume demo F-1" in err
    elif which == "stopped":
        ex, _, _ = paused(repo, "F-2")
        tid = "demo/F-2"
        monkeypatch.setattr(stop_document, "build", boom)  # after the pause, so only the resume is without it
        code, doc, err = cli(repo, ex, "resume", "demo", "F-2", "--decision", "stop", "--json")
        assert code == ExitCode.STOPPED
        assert "stop" not in doc and doc["next"] == []
    else:
        tid = "demo/F-3"
        monkeypatch.setattr(stop_document, "build", boom)
        broken = SessionResult(ok=False, infra_cause=InfraCause.BROKEN_PIPE, usage=Usage())
        code, doc, err = cli(repo, standin("claude", steps=[broken] * 3), "run", "demo", "notes", "--task-id", "F-3",
                             "--json")
        assert code == ExitCode.BUDGET_OR_INFRA
        assert doc["next"] == [f"tempergraph status {tid} --detail", f"tempergraph logs {tid}"]
        assert f"next: tempergraph status {tid} --detail" in err
    assert "stop" not in doc and "Traceback" not in err and f"{tid}:" in err
