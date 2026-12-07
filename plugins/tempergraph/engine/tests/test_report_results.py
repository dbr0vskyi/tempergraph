"""A trial's result comment is a report like the others: a ledger row, a `sent` member of the exit's summary, the
notice when it goes to another repository, and a kind in the listing while it waits (LFS-B16, SIL-B55, SIL-B57)."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

import pytest

from tempergraph.executors.standins import standin
from tempergraph.improve import child, filing, reports
from tempergraph.improve import trials as trl
from tempergraph.improve.codehost import CodeHostError, MemoryCodeHost
from tempergraph.improve.filing import Outbox
from tempergraph.store.layout import run_dir

from .test_autonomy import ISSUES, _fake, stable_ticket
from .test_cli import cli
from .test_filing import NOW
from .test_loop_child import judge_says, tickets
from .test_loop_issues import MINE, OTHER, pkg, trialled  # noqa: F401 - `pkg` is a fixture
from .test_run import registry


class RefusingComments(MemoryCodeHost):
    def comment(self, repo: str, number: int, body: str) -> str:
        raise CodeHostError("refused")


def test_lfs_ac16_a_trial_result_comment_leaves_a_sent_row_for_each_issue(repo: Path, pkg: Path) -> None:  # noqa: F811
    # LFS-AC16 (AC 1, AC 2)
    root, _spec, out = trialled(repo, pkg, [MINE, OTHER])
    host = MemoryCodeHost()
    made: list[dict[str, Any]] = []
    trl.comment_result(root, out, host, autonomy="trial", thread="demo/T-1", rows=made)
    rows = reports.ledger_rows(root)
    assert rows == made and [(r["state"], r["kind"], r["repo"], r["number"]) for r in rows] == [
        ("sent", "result comment", "acme/release-notes", 7), ("sent", "result comment", "dbr0vskyi/tempergraph", 3)]
    assert all(r["cause"] == "trial_result" and r["thread"] == "demo/T-1" and r["url"] for r in rows)
    assert reports.other_repositories(rows, "acme/release-notes") == ["dbr0vskyi/tempergraph"]


def test_lfs_ac16_a_refused_result_comment_waits_with_its_kind_and_is_one_row_once_sent(
        repo: Path, pkg: Path) -> None:  # noqa: F811 - LFS-AC16, SIL-AC70 (AC 2)
    root, _spec, out = trialled(repo, pkg, [MINE])
    trl.comment_result(root, out, RefusingComments(), autonomy="trial", thread="demo/T-1")
    code, doc, err = cli(repo, None, "improve", "reports", "--json")
    assert code == 0, err
    (row,) = doc["reports"]
    assert (row["state"], row["kind"], row["repo"], row["number"], row["cause"]) == (
        "waiting", "result comment", "acme/release-notes", 7, "trial_result")
    assert len(reports.waiting_reports(root)) == 1
    box = Outbox.at(root)
    before = box.entries()
    host = MemoryCodeHost()
    host.issues.append({"repo": "acme/release-notes", "number": 7, "title": "t", "body": "b", "labels": [],
                        "state": "open", "url": MINE})
    results = filing.file([], host, box, now=NOW, home=repo / "home")
    assert [r["op"] for r in results] == ["redelivered"] and len(host.comments) == 1
    reports.record_filing(root, [], results, before, NOW)
    (row,) = cli(repo, None, "improve", "reports", "--json")[1]["reports"]
    assert (row["state"], row["kind"], row["number"]) == ("sent", "result comment", 7) and row["url"]


def test_sil_ac67_the_exit_of_a_loop_that_trialled_names_its_result_comments_and_gives_the_notice(
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # SIL-AC66, SIL-AC67 (AC 1)
    subprocess.run(["git", "remote", "add", "origin", "https://github.com/acme/notes.git"], cwd=repo, check=True)
    stable_ticket(repo, "A-r", monkeypatch, autonomy="trial", package_root=str(repo), own_repository="acme/notes")
    t = json.loads(tickets()[0].read_text())
    _fake(monkeypatch, "not_shown", ISSUES)
    host = MemoryCodeHost()
    child.process(t, registry(standin("claude", judges=[judge_says(0.9)])), host)
    assert [(c["repo"], c["number"]) for c in host.comments if "kind=result" in c["body"]] == [
        ("acme/notes", 7), ("other/repo", 2)]
    rows = [json.loads(x) for x in (run_dir(repo / ".tempergraph", "demo", "A-r") / "loop.jsonl").read_text().splitlines()]
    (s,) = [r for r in rows if r["kind"] == "loop_summary"]
    mine = [x for x in s["sent"] if x["kind"] == "result comment"]
    assert [(x["repo"], x["number"]) for x in mine] == [("acme/notes", 7), ("other/repo", 2)]
    assert "other/repo" in s["notice"]  # the comment on another repository's issue is given the notice
    assert "acme/notes" not in s["notice"]  # and the one on the run's own repository is not
