"""The artifact review of a real run that delivered commits with no pull request: the end of its branch is read from
the repository (ALN-B30, ALN-AC20; task AC 1, AC 3). Every run here goes through `go`: its step commits a file and its
finalizer pushes the branch, or pushes nothing, and returns no url, so the ledger row holds no pull request and no
record of the run is written by hand."""

from __future__ import annotations

import dataclasses
import json
import subprocess
from pathlib import Path
from typing import Any

import pytest

from tempergraph.api import callable_ref
from tempergraph.constants import ExitCode
from tempergraph.executors.standins import standin
from tempergraph.improve import artifact, pr_later
from tempergraph.run.finalize import FinalizerResult
from tempergraph.store.layout import state_root_path

from .test_artifact_loop_child import reply
from .test_pr_run_files import MET, MET2, REVIEW, go, judge, records, with_outcome_spec, writes_and_commits
from .test_run import registry

TASK = "B-1"


def _out(cwd: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


def pushes_the_branch(ctx: Any) -> FinalizerResult:
    branch = _out(ctx.workdir, "rev-parse", "--abbrev-ref", "HEAD")
    _out(ctx.workdir, "push", "-q", "origin", f"HEAD:refs/heads/{branch}")
    return FinalizerResult(outcome="opened", reason="pushed")  # no url: no pull request is recorded


def pushes_nothing(ctx: Any) -> FinalizerResult:
    return FinalizerResult(outcome="skipped", reason="no remote")


def delivered(repo: Path, tmp_path: Path, finalizer: Any, task: str = TASK) -> dict[str, Any]:
    """A real run whose step commits `notes.md` and whose finalizer is `finalizer`; what the run left."""
    bare = tmp_path / "remote.git"
    subprocess.run(["git", "init", "-q", "--bare", str(bare)], check=True, capture_output=True)
    _out(repo, "remote", "add", "origin", str(bare))
    spec = dataclasses.replace(with_outcome_spec(), finalizer=callable_ref(finalizer),
                               finalizer_outcomes=("opened", "skipped"), session_review="off")
    ex = standin("claude", steps=[writes_and_commits(tool=True), REVIEW],
                 judges=[judge(MET2), judge(MET), judge(MET, sid="o")])
    out = go(repo, ex, spec=spec, task=task)
    assert out.exit_code is ExitCode.FINISHED, out.message
    root = state_root_path(repo)
    spaces = [r for r in records(repo, task) if r["kind"] == "workspace"]
    ws = {"base_commit": next((r["base_commit"] for r in spaces if r.get("base_commit")), ""),
          "branch": next((r["branch"] for r in reversed(spaces) if r.get("branch")), "")}
    ledger = [json.loads(ln) for ln in (root / "ledger.jsonl").read_text().splitlines() if ln.strip()]
    (seg,) = [r for r in ledger if r.get("kind") == "run_segment"]
    return {"root": root, "workspace": ws, "segment": seg, "bare": bare, "task": task}


def review(run: dict[str, Any], tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[dict[str, Any], Any]:
    """The artifact review of the run, over a ticket naming its state root, with a stand-in reviewer; the review
    opens no code host, so a read of a pull request fails the test."""
    def no_host(*a: Any, **k: Any) -> Any:
        raise AssertionError("the artifact review read a code host")

    monkeypatch.setattr(pr_later, "read", no_host)
    ticket = {"state_root": str(run["root"]), "workflow": "demo", "task_id": run["task"],
              "thread": f"demo/{run['task']}", "executor": "claude", "run_cost_usd": 100.0,
              "artifact": {"mode_ok": True, "setting": "full", "criteria": [], "statement": "good"}}
    ex = standin("claude", judges=[reply()])
    log = tmp_path / "loop.jsonl"
    out = artifact.run(ticket, registry(ex), room=None, log=log)
    assert out["record"] == "artifact_review_done"
    recs = [json.loads(ln) for ln in log.read_text().splitlines()]
    return {"records": recs, "evidence": artifact.review_file(run["root"], "demo", run["task"])}, ex


def test_aln_ac20_a_run_that_pushed_its_branch_with_no_pull_request_is_reviewed(
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # ALN-AC20 (ALN-B30), task AC 1, AC 3: a real run's records and repository, delivery by push
    run = delivered(repo, tmp_path, pushes_the_branch)
    branch = run["workspace"]["branch"]
    assert branch and "pull_request" not in run["segment"]
    pushed = _out(run["bare"], "rev-parse", f"refs/heads/{branch}")
    assert pr_later.end_commit(run["root"], "demo", f"demo/{TASK}") == pushed
    got, ex = review(run, tmp_path, monkeypatch)
    assert [r["kind"] for r in got["records"]] == ["artifact_review_done"] and len(ex.calls) == 1
    doc = json.loads(got["evidence"].read_text())
    assert doc["end_commit"] == pushed and doc["base_commit"] == run["workspace"]["base_commit"]
    assert not (run["root"] / "findings").exists() or not list((run["root"] / "findings").rglob("*"))


def test_aln_ac20_a_run_that_committed_on_its_branch_and_pushed_nothing_is_reviewed(
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # ALN-AC20 (ALN-B30), task AC 1: commits on the branch, no push, a finalizer that skipped
    run = delivered(repo, tmp_path, pushes_nothing, task="B-2")
    branch = run["workspace"]["branch"]
    assert branch and "pull_request" not in run["segment"]
    head = _out(repo, "rev-parse", f"refs/heads/{branch}")
    assert pr_later.end_commit(run["root"], "demo", "demo/B-2") == head
    got, ex = review(run, tmp_path, monkeypatch)
    assert [r["kind"] for r in got["records"]] == ["artifact_review_done"] and len(ex.calls) == 1
    assert json.loads(got["evidence"].read_text())["end_commit"] == head


def test_aln_ac20_the_read_of_later_reviews_still_needs_a_recorded_pull_request(
        repo: Path, tmp_path: Path) -> None:
    # ALN-AC20 (ALN-B30), task AC 3: SIL-B33 reads a pull request only when one is recorded
    run = delivered(repo, tmp_path, pushes_the_branch, task="B-3")
    assert pr_later.pending(run["root"], "demo") == []
