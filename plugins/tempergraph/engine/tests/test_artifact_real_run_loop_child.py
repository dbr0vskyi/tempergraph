"""A real run's own hand-off ticket, handled by the loop child, reaches the artifact review at every delivery level
(ALN-B1, ALN-B30; ALN-AC1, ALN-AC20). Nothing here is written by hand: the engine runs the workflow, its finalizer
delivers, the run writes its ticket, and `child.process` handles that ticket with a stand-in reviewer."""

from __future__ import annotations

import dataclasses
import json
import subprocess
from pathlib import Path
from typing import Any

import pytest

from tempergraph.api import callable_ref
from tempergraph.constants import ExitCode
from tempergraph.executors.standins import answer, standin
from tempergraph.improve import artifact, child
from tempergraph.improve.codehost import MemoryCodeHost
from tempergraph.store.layout import home_path, state_root_path

from .test_artifact_branch_end import _out, pushes_nothing, pushes_the_branch
from .test_artifact_loop_child import reply
from .test_pr_later import opened_pr
from .test_pr_run_files import MET, MET2, go, judge, records, with_outcome_spec, writes_and_commits
from .test_run import registry

COSTLY = answer("Looks fine\nARTIFACT verdict: ok", session_id="s-review", cost=20.0)  # the review cap is a share


@pytest.fixture(autouse=True)
def _ticket_stays(monkeypatch: pytest.MonkeyPatch) -> None:
    """The run hands off as outside a test (the suite's default is `off`), and the detached child is not started: the
    test handles the ticket itself."""
    monkeypatch.setenv("TEMPERGRAPH_LOOP", "detached")
    monkeypatch.setattr(child, "launch", lambda *a, **k: None)


def ticket_of_a_real_run(repo: Path, tmp_path: Path, finalizer: Any, task: str, outcomes: tuple[str, ...],
                         step: Any = None) -> dict[str, Any]:
    bare = tmp_path / "remote.git"
    subprocess.run(["git", "init", "-q", "--bare", str(bare)], check=True, capture_output=True)
    _out(repo, "remote", "add", "origin", str(bare))
    spec = dataclasses.replace(with_outcome_spec(), finalizer=callable_ref(finalizer), finalizer_outcomes=outcomes,
                               session_review="full")
    ex = standin("claude", steps=[step or writes_and_commits(tool=True), COSTLY],
                 judges=[judge(MET2), judge(MET), judge(MET, sid="o")])
    out = go(repo, ex, spec=spec, task=task)
    assert out.exit_code is ExitCode.FINISHED, out.message
    (path,) = sorted((home_path() / "improve" / "tickets").glob("*.json"))  # the ticket the run itself wrote
    return json.loads(path.read_text())


def handled(ticket: dict[str, Any]) -> tuple[list[dict[str, Any]], Any, MemoryCodeHost]:
    ex = standin("claude", judges=[reply(none_found=True, cost=0.01) for _ in range(12)])
    host = MemoryCodeHost()
    child.process(ticket, registry(ex), host)
    log = child.loop_log(Path(ticket["state_root"]), ticket["workflow"], ticket["task_id"])
    recs = [json.loads(ln) for ln in log.read_text().splitlines()]
    return [r for r in recs if str(r.get("kind")).startswith("artifact_review_")], ex, host


@pytest.mark.parametrize(("finalizer", "outcomes", "recorded"), [
    (pushes_the_branch, ("opened", "skipped"), False),
    (pushes_nothing, ("opened", "skipped"), False),
    (opened_pr, ("opened",), True),
], ids=["push", "branch", "pull_request"])
def test_aln_ac20_the_loop_child_reviews_a_real_run_at_each_delivery_level(
        repo: Path, tmp_path: Path, finalizer: Any, outcomes: tuple[str, ...], recorded: bool) -> None:
    # ALN-AC1 (ALN-B1), ALN-AC20 (ALN-B30): the run's own ticket, its own ledger row and run log
    t = ticket_of_a_real_run(repo, tmp_path, finalizer, "R-1", outcomes)
    root = state_root_path(repo)
    (seg,) = [json.loads(ln) for ln in (root / "ledger.jsonl").read_text().splitlines()
              if '"run_segment"' in ln]
    assert ("pull_request" in seg) is recorded
    spaces = [r for r in records(repo, "R-1") if r["kind"] == "workspace"]
    base = next(r["base_commit"] for r in spaces if r.get("base_commit"))
    branch = next(r["branch"] for r in reversed(spaces) if r.get("branch"))
    (rec,), ex, host = handled(t)
    assert rec["kind"] == "artifact_review_done", (rec, t["artifact"]["setting"], t["review"], t["run_cost_usd"])
    doc = json.loads(artifact.review_file(root, "demo", "R-1").read_text())
    assert doc["base_commit"] == base and doc["end_commit"] == _out(repo, "rev-parse", f"refs/heads/{branch}")
    art = [c for c in ex.calls if c.request.session_key.startswith("review.artifact.")]
    assert len(art) == 1 and "notes.md" in art[0].request.prompt and "written by the step" in art[0].request.prompt
    assert art[0].views.tool_less  # ALN-B7
    assert not {"create", "comment", "reopen", "create_draft_pr"} & {c[0] if isinstance(c, tuple) else c
                                                                      for c in getattr(host, "calls", [])}


def test_aln_ac1_the_loop_child_skips_a_real_run_that_committed_nothing(repo: Path, tmp_path: Path) -> None:
    # ALN-AC1 (ALN-B2): no commit beyond the base is `no_change` and starts no artifact reviewer
    from .test_run import DRAFT

    t = ticket_of_a_real_run(repo, tmp_path, pushes_nothing, "R-2", ("opened", "skipped"), step=DRAFT)
    (rec,), ex, _ = handled(t)
    assert rec["kind"] == "artifact_review_skipped" and rec["reason"] == "no_change" and "unknown" not in rec
    assert not [c for c in ex.calls if c.request.session_key.startswith("review.artifact.")]
