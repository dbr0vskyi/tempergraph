"""The `judgement` record names the commit the judge graded and whether the tree was dirty (EVT-B30, EVT-AC15; AC 1)."""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Any

from tempergraph.constants import ExitCode
from tempergraph.contracts import SessionRequest, SessionResult
from tempergraph.executors.standins import standin
from tempergraph.run.runner import RunSettings, start

from .fixtures.workflows import two_step
from .test_run import DRAFT, MET, REVIEW, judge, records, registry, verdict_block

NO_SLEEP = RunSettings(sleep=lambda s: None, workspace="in_place")  # the judge works in the repository itself


def head(repo: Path) -> str:
    return subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo, capture_output=True, text=True, check=True).stdout.strip()


def judgements(repo: Path) -> list[dict[str, Any]]:
    return [r for r in records(repo) if r["kind"] == "judgement"]


def test_a_clean_workspace_is_recorded_with_its_head_and_dirty_false(repo: Path) -> None:  # EVT-AC15
    ex = standin("claude", steps=[DRAFT, REVIEW], judges=[judge(), judge()])
    out = start(two_step(), "T-1", {"request": "x"}, repo, registry(ex), NO_SLEEP)
    assert out.exit_code is ExitCode.FINISHED, out.message
    found = judgements(repo)
    assert found and all(r["head_commit"] == head(repo) and r["dirty"] is False for r in found)


def test_an_uncommitted_file_at_the_judge_start_is_recorded_as_dirty(repo: Path) -> None:  # EVT-AC15
    (repo / "scratch.txt").write_text("not committed\n")
    ex = standin("claude", steps=[DRAFT, REVIEW], judges=[judge(), judge()])
    out = start(two_step(), "T-1", {"request": "x"}, repo, registry(ex), NO_SLEEP)
    assert out.exit_code is ExitCode.FINISHED, out.message
    found = judgements(repo)
    assert found and all(r["head_commit"] == head(repo) and r["dirty"] is True for r in found)


class Committing:
    """A stand-in whose steps commit a file once the first judge session has run."""

    def __init__(self, repo: Path) -> None:
        self.inner = standin("claude", steps=[DRAFT, DRAFT, REVIEW, REVIEW],
                             judges=[judge(verdict_block("UNMET")), judge(MET), judge(MET)])
        self.name, self.repo, self.judged = self.inner.name, repo, 0

    def __getattr__(self, name: str) -> Any:
        return getattr(self.inner, name)

    def run_judge(self, req: SessionRequest, views: Any, sink: Any) -> SessionResult:
        self.judged += 1
        return self.inner.run_judge(req, views, sink)

    def run_step(self, req: SessionRequest, sink: Any) -> SessionResult:
        if self.judged == 1:
            (self.repo / "later.txt").write_text("second visit\n")
            for args in (["add", "later.txt"], ["commit", "-q", "-m", "later"]):
                subprocess.run(["git", "-c", "user.email=t@example.invalid", "-c", "user.name=t", *args],
                               cwd=self.repo, check=True)
        return self.inner.run_step(req, sink)


def test_a_retry_records_the_head_of_its_own_judge_session(repo: Path) -> None:  # EVT-AC15
    first = head(repo)
    start(two_step(), "T-1", {"request": "x"}, repo, registry(Committing(repo)), NO_SLEEP)
    found = judgements(repo)
    assert len(found) >= 2 and found[0]["head_commit"] == first
    assert found[1]["head_commit"] == head(repo) != first
