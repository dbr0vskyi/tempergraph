"""The notice a loop child writes when it sent to another repository (SIL-B57 to SIL-B59, SIL-AC67 to SIL-AC69)."""

from __future__ import annotations

import io
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

from tempergraph.executors.standins import standin
from tempergraph.improve import child, loop_summary, reports
from tempergraph.improve.codehost import MemoryCodeHost
from tempergraph.store.layout import run_dir

from .test_loop_child import outcome_ticket
from .test_loop_filing_state import exit_of
from .test_run import registry

SWITCHES = ("--dry-run", "loop_dry_run", "TEMPERGRAPH_AUTONOMY=record", "TEMPERGRAPH_LOOP=off", "improve reports")


def summary_of(root: Path, task: str) -> dict[str, Any]:
    path = run_dir(root, "demo", task) / "loop.jsonl"
    rows = [json.loads(ln) for ln in path.read_text().splitlines()]
    (s,) = [r for r in rows if r["kind"] == "loop_summary"]
    return s


def send_one(root: Path, host: MemoryCodeHost, **extra: Any) -> dict[str, Any]:
    """Two earlier runs of the outcome finding, then the third, which files; returns the third's ticket's result."""
    reg = registry(standin("claude"))
    child.process(outcome_ticket(root, 1, calibrated=True), reg, host)
    child.process(outcome_ticket(root, 2, calibrated=True), reg, host)
    return child.process({**outcome_ticket(root, 3, calibrated=True), **extra}, reg, host)


def test_sil_ac67_two_exits_that_each_send_to_another_repository_leave_the_notice_twice(tmp_path: Path) -> None:
    # SIL-AC67 (AC 1)
    notices = []
    for n in ("a", "b"):
        root = tmp_path / n / ".tempergraph"
        host = MemoryCodeHost()
        send_one(root, host, own_repository="acme/self")
        assert len(host.issues) == 1
        s = summary_of(root, "O-3")
        assert "team/notes" in s["notice"]
        for word in SWITCHES:
            assert word in s["notice"]
        notices.append(s["notice"])
    assert len(notices) == 2


def test_sil_ac67_an_exit_to_the_runs_own_repository_or_with_no_report_holds_no_notice(tmp_path: Path) -> None:
    # SIL-AC67
    root = tmp_path / "own" / ".tempergraph"
    send_one(root, MemoryCodeHost(), own_repository="team/notes")
    s = summary_of(root, "O-3")
    assert s["sent"] and "notice" not in s
    root = tmp_path / "none" / ".tempergraph"
    child.process(outcome_ticket(root, 1, calibrated=True), registry(standin("claude")), MemoryCodeHost())
    s = summary_of(root, "O-1")
    assert s["sent"] == [] and "notice" not in s


def test_sil_ac67_a_run_whose_repository_cannot_be_read_counts_as_another(tmp_path: Path) -> None:  # SIL-AC67
    root = tmp_path / ".tempergraph"
    send_one(root, MemoryCodeHost(), own_repository=None)
    assert "team/notes" in summary_of(root, "O-3")["notice"]


@pytest.mark.parametrize("kind", ["person", "agent", "pipeline", "unknown"])
def test_sil_ac69_the_notice_is_the_same_for_every_kind_of_caller(tmp_path: Path, kind: str) -> None:  # SIL-AC69
    root = tmp_path / kind / ".tempergraph"
    send_one(root, MemoryCodeHost(), own_repository="acme/self", caller={"kind": kind})
    got = summary_of(root, "O-3")["notice"]
    assert got == reports.notice(["team/notes"])
    assert "team/notes" in got and all(w in got for w in SWITCHES)


def test_sil_ac68_a_child_with_no_input_and_no_writable_log_or_ledger_still_sends(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # SIL-AC68 (AC 1)
    stdin = io.StringIO()
    stdin.close()
    monkeypatch.setattr(sys, "stdin", stdin)
    root = tmp_path / ".tempergraph"
    host = MemoryCodeHost()
    reg = registry(standin("claude"))
    child.process(outcome_ticket(root, 1, calibrated=True), reg, host)
    child.process(outcome_ticket(root, 2, calibrated=True), reg, host)
    (root / reports.FILE).mkdir(parents=True)  # the ledger cannot be written
    monkeypatch.setattr(loop_summary, "build", lambda *a, **k: (_ for _ in ()).throw(OSError("log")))
    out = child.process({**outcome_ticket(root, 3, calibrated=True), "own_repository": "acme/self"}, reg, host)
    assert [r["op"] for r in out["results"]] == ["filed"] and len(host.issues) == 1


def test_sil_ac67_the_runs_own_repository_is_read_from_the_state_roots_checkout_not_the_current_directory(
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # SIL-AC67 (AC 1)
    subprocess.run(["git", "remote", "add", "origin", "https://github.com/Acme/Self.git"], cwd=repo, check=True)
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    monkeypatch.chdir(elsewhere)  # the engine runs from a directory that is no checkout of the run's repository
    ticket = exit_of(repo, "N-1", monkeypatch, [], None)
    assert ticket["own_repository"] == "acme/self"


def test_sil_ac68_a_ledger_that_cannot_be_written_leaves_the_sent_report_and_the_notice_in_the_summary(
        tmp_path: Path) -> None:  # SIL-AC68, SIL-AC66 (AC 1)
    root = tmp_path / ".tempergraph"
    host = MemoryCodeHost()
    reg = registry(standin("claude"))
    child.process(outcome_ticket(root, 1, calibrated=True), reg, host)
    child.process(outcome_ticket(root, 2, calibrated=True), reg, host)
    (root / reports.FILE).mkdir(parents=True)  # the ledger cannot be written; the loop log can
    child.process({**outcome_ticket(root, 3, calibrated=True), "own_repository": "acme/self"}, reg, host)
    s = summary_of(root, "O-3")
    assert len(host.issues) == 1 and [x["repo"] for x in s["sent"]] == ["team/notes"]
    assert s["notice"] == reports.notice(["team/notes"])


def test_sil_ac67_a_ticket_written_before_the_member_reads_the_own_repository_from_the_state_roots_checkout(
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # SIL-AC67 (AC 1)
    subprocess.run(["git", "remote", "add", "origin", "git@github.com:Team/Notes.git"], cwd=repo, check=True)
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    monkeypatch.chdir(elsewhere)  # the child runs from another directory
    root = repo / ".tempergraph"
    assert "own_repository" not in outcome_ticket(root, 9, calibrated=True)  # the shape of an older ticket
    send_one(root, MemoryCodeHost())  # its report goes to `team/notes`, the checkout's own repository
    s = summary_of(root, "O-3")
    assert [x["repo"] for x in s["sent"]] == ["team/notes"] and "notice" not in s
    other = tmp_path / "other" / ".tempergraph"  # no checkout to read: the repository counts as another
    send_one(other, MemoryCodeHost())
    assert "team/notes" in summary_of(other, "O-3")["notice"]
