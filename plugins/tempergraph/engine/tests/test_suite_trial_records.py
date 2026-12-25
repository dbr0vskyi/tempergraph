"""A suite trial's exit is not final, a run's cost holds every session, and a waiting trial keeps its material
(EVS-B41, LVM-B14, LVM-B17 to LVM-B19). Stand-in executors only."""

from __future__ import annotations

import dataclasses
import json
import shutil
import subprocess
from pathlib import Path
from typing import Any

import pytest

from tempergraph.catalog import Catalog
from tempergraph.contracts import SessionRequest, SessionResult
from tempergraph.executors.standins import standin
from tempergraph.improve import bench, child, lost, suites
from tempergraph.run.runner import ledger_rows, resume, start
from tempergraph.store.layout import home_path, state_root_path

from .test_cli import cli
from .test_eval_bench import suite_file
from .test_eval_suites import (
    CANARY,
    MET,
    UNMET,
    bad_draft,
    drafts,
    lf_only,
    package,
    reg,
    reviews,
    state,
    step_case,
    workflow_cases,
)
from .test_run import NO_SLEEP, judge


class Killed(BaseException):
    """The suite process dies inside a session."""


def killed(req: SessionRequest) -> SessionResult:
    raise Killed


@pytest.fixture
def started(monkeypatch: pytest.MonkeyPatch) -> list[int]:
    """The loop switched on, its detached child only counted."""
    launched: list[int] = []
    monkeypatch.setenv("TEMPERGRAPH_LOOP", "detached")
    monkeypatch.setattr(child, "launch", lambda *a, **k: launched.append(1))
    return launched


def tickets() -> list[dict[str, Any]]:
    return [json.loads(p.read_text()) for p in sorted(child.tickets_dir(home_path()).glob("*.json"))]


def with_gate(spec: Any, **change: Any) -> Any:
    u = spec.units["draft"]
    unit = dataclasses.replace(u, gate=dataclasses.replace(u.gate, **change))
    return dataclasses.replace(spec, units={**spec.units, "draft": unit})


def segments(repo: Path, task: str) -> list[dict[str, Any]]:
    return [r for r in ledger_rows(state_root_path(repo))
            if r.get("kind") == "run_segment" and r.get("thread_id") == f"demo/{task}"]


def test_a_suite_trials_exit_is_not_final_and_a_proposals_is(tmp_path: Path, repo: Path, started: list[int]) -> None:
    # EVS-AC23 (EVS-B41), AC 4
    pkg = tmp_path / "pkg"
    step_case(pkg, "one", trials=1)
    workflow_cases(pkg, trials=1)
    suite_file(pkg, cases=["notes"], setups=[{"name": "base"}])
    spec = package(pkg)
    root = state_root_path(repo)

    stops = with_gate(package(pkg, check=lf_only), on_fail="stop")  # a failing check ends the step trial with exit 4
    r, ex = reg([bad_draft], [])
    suites.run(stops, "step", root, registry=r, executor=ex, judge_state=state("accepted"))
    r, ex = reg([drafts, reviews], [judge(MET), judge(MET)])
    (row,) = suites.run(spec, "workflow", root, registry=r, repo=repo, executor=ex,
                        judge_state=state("accepted"))["results"]
    assert row["exit_code"] == 0 and all(s["suite_trial"] for s in segments(repo, row["task"]))
    r, ex = reg([drafts, reviews], [judge(MET), judge(MET)])
    bench.run(spec, "compare", root, repo, r, judge_state=state("accepted"))
    assert tickets() == [] and started == []

    r, ex = reg([drafts], [judge(MET)])  # a proposal's trial runs the same step with no suite mark
    suites.run_step_trial(spec, suites.step_cases(spec)[0][0], r, 1, "proposal", judge_state=state("accepted"))
    assert len(tickets()) == 1 and len(started) == 1


@pytest.mark.parametrize("decision", ["proceed", "stop"])
def test_a_persons_answer_on_a_suite_trial_is_not_final(tmp_path: Path, repo: Path, started: list[int],
                                                        decision: str) -> None:  # EVS-AC23 (EVS-B41)
    pkg = tmp_path / "pkg"
    workflow_cases(pkg, trials=1)
    spec = with_gate(package(pkg), approval=True)
    r, ex = reg([drafts], [judge(MET)])
    (row,) = suites.run(spec, "workflow", state_root_path(repo), registry=r, repo=repo, executor=ex,
                        judge_state=state("accepted"))["results"]
    assert row["status"] == "paused"
    r, ex = reg([reviews], [judge(MET)])
    resume(spec, row["task"], repo, r, decision=decision, settings=NO_SLEEP)
    last = segments(repo, row["task"])[-1]
    assert last["exit_code"] in (0, 4) and last["suite_trial"]
    assert tickets() == [] and started == []


def test_a_lost_runner_of_a_suite_trial_is_not_final(tmp_path: Path, repo: Path, started: list[int]) -> None:
    # EVS-AC23 (EVS-B41): `handover` records the killed trial
    pkg = tmp_path / "pkg"
    workflow_cases(pkg, trials=1)
    spec = package(pkg)
    root = state_root_path(repo)
    r, ex = reg([killed], [])
    with pytest.raises(Killed):
        suites.run(spec, "workflow", root, registry=r, repo=repo, executor=ex, judge_state=state("accepted"))
    (got,) = lost.settle(root, {"demo": spec}, registry=r)
    assert got["result"] == "handed_over"
    assert segments(repo, got["thread_id"].split("/", 1)[1])[-1]["suite_trial"]
    assert tickets() == [] and started == []


def test_suite_trials_do_not_use_up_probation(tmp_path: Path, repo: Path, started: list[int]) -> None:
    # EVS-AC23 (EVS-B41): the first other run of a new stable version is its first final exit
    pkg = tmp_path / "pkg"
    workflow_cases(pkg, trials=5)
    spec = package(pkg, improvement_mode="stable")
    r, ex = reg([drafts, reviews] * 5, [judge(MET)] * 10)
    doc = suites.run(spec, "workflow", state_root_path(repo), registry=r, repo=repo, executor=ex,
                     judge_state=state("accepted"))
    assert [row["exit_code"] for row in doc["results"]] == [0] * 5
    r, ex = reg([drafts, reviews], [judge(MET), judge(MET)])
    assert start(spec, "T-9", {"request": "Release notes"}, repo, r, NO_SLEEP).exit_code == 0
    assert [t["review"] for t in tickets()] == ["full"]


def test_the_cost_of_a_stopped_run_holds_the_sessions_of_the_unfinished_trial(tmp_path: Path, repo: Path) -> None:
    # LVM-AC9 (LVM-B14), AC 4
    step_case(tmp_path, "one", trials=2, covered=True)
    spec = package(tmp_path)
    root = state_root_path(repo)
    r, ex = reg([drafts, killed], [judge(UNMET)])  # a step and its judge end, then the process dies in the retry
    with pytest.raises(Killed):
        suites.run(spec, "step", root, registry=r, executor=ex, judge_state=state("accepted"))
    (suite,) = suites.report(spec, root)["suites"]
    assert (suite["finished"], suite["planned"]) == (0, 2)
    assert suite["cost_usd"] == pytest.approx(0.02)


def test_a_waiting_trial_keeps_what_a_person_grades_it_by(tmp_path: Path, repo: Path) -> None:
    # LVM-AC11 (LVM-B17, LVM-B18, LVM-B19), EVS-B16, AC 4
    pkg = tmp_path / "pkg"
    step_case(pkg, "one", trials=2)
    workflow_cases(pkg, trials=1)
    suite_file(pkg, cases=["notes"], setups=[{"name": "base"}])
    spec = package(pkg)
    root = state_root_path(repo)
    cat = Catalog(specs={"demo": spec})
    r, ex = reg([drafts, drafts], [judge(MET), judge(MET)])
    suites.run(spec, "step", root, registry=r, executor=ex, judge_state=state("unscored"))
    r, ex = reg([drafts, reviews], [judge(MET), judge(MET)])
    bench.run(spec, "compare", root, repo, r, judge_state=state("unscored"))
    with suites.results_path(root).open("a") as fh:  # a row written with no material
        fh.write(json.dumps({"result_id": "0" * 12, "workflow": "demo", "kind": "step", "subject": "draft",
                             "case": "one", "role": "regression", "status": "needs_person", "run_id": "old"}) + "\n")

    idle = standin("claude")

    def report() -> list[dict[str, Any]]:
        code, doc, err = cli(repo, idle, "evals", "report", "demo", "--json", catalog=cat)
        assert code == 0, err
        return list(doc["needs_person"])

    waiting = report()
    old = next(w for w in waiting if w["result_id"] == "0" * 12)
    assert old["gone"] and "command" not in old and "material" not in old
    kept = [w for w in waiting if w is not old and w["result_id"] != "0" * 12]
    assert [w["kind"] for w in kept] == ["step", "step", "bench"]
    for w in kept:
        folder = Path(w["material"])
        said = (folder / "material.json").read_text()
        assert all(part in said for part in (CANARY, "Wrote notes.md", "Reviewed.", "notes.md")), w["kind"]
        assert CANARY in (folder / "files" / "notes.md").read_text()
        assert "evals grade" in w["command"]
    assert (Path(kept[0]["material"]) / "given" / "README.md").read_text() == "base\n"

    code, text, _ = cli(repo, idle, "evals", "report", "demo", catalog=cat)
    assert code == 0 and all(w["material"] in text for w in kept) and "gone" in text
    code, text, err = cli(repo, idle, "evals", "grade", kept[0]["result_id"], "--pass", "--reason", "Read.",
                          catalog=cat)
    assert code == 0 and kept[0]["material"] in text, err
    shutil.rmtree(kept[1]["material"])
    after = {w["result_id"]: w for w in report()}
    assert after[kept[1]["result_id"]]["gone"] and "command" not in after[kept[1]["result_id"]]
    for rid in (kept[1]["result_id"], "0" * 12):
        code, _, err = cli(repo, idle, "evals", "grade", rid, "--pass", "--reason", "x", catalog=cat)
        assert code == 2 and "gone" in err
    assert idle.calls == []


def committing(req: SessionRequest) -> SessionResult:
    """A draft whose work is committed, so that a run that ends under `worktree.cleanup: on_finish` removes it."""
    out = drafts(req)
    git = ["git", "-c", "user.email=a@example.invalid", "-c", "user.name=a"]
    subprocess.run([*git, "add", "-A"], cwd=req.workdir, check=True, capture_output=True)
    subprocess.run([*git, "commit", "-qm", "notes"], cwd=req.workdir, check=True, capture_output=True)
    return out


@pytest.mark.parametrize("cleanup", ["never", "on_finish"])
def test_a_workflow_trial_is_read_and_kept_whether_or_not_its_worktree_is_cleaned_up(
        tmp_path: Path, repo: Path, cleanup: str) -> None:
    # LVM-B17: the files a trial changed are read from its branch where the run removed its clean worktree
    pkg = tmp_path / "pkg"
    base = subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo, capture_output=True, text=True).stdout.strip()
    workflow_cases(pkg, base=base, end_state=[{"path": "notes.md", "heading": "Notes"},
                                              {"changed_within": ["notes.md"]}])
    spec = package(pkg)
    root = state_root_path(repo)

    def settings(rs: Any) -> Any:
        return dataclasses.replace(rs, flags={**rs.flags, "run.worktree.cleanup": cleanup})

    r, ex = reg([committing, reviews], [judge(MET), judge(MET)])
    (row,) = suites.run(spec, "workflow", root, registry=r, repo=repo, executor=ex, settings=settings,
                        judge_state=state("unscored"))["results"]
    assert (row["status"], row["failures"]) == ("needs_person", [])
    kept = state_root_path(repo) / "evals" / "kept" / "trials" / row["result_id"]
    assert CANARY in (kept / "files" / "notes.md").read_text()
    assert json.loads((kept / "material.json").read_text())["changed"] == ["notes.md"]
    code, listed, err = cli(repo, standin("claude"), "status", "--json")
    assert code == 0 and [t["thread_id"] for t in listed["threads"] if t.get("suite_trial")], err  # EVS-B41

    workflow_cases(pkg, base=base, end_state=[{"path": "notes.md", "heading": "No such heading"}])  # not met
    r, ex = reg([committing, reviews], [judge(MET), judge(MET)])
    (row,) = suites.run(spec, "workflow", root, registry=r, repo=repo, executor=ex, settings=settings,
                        judge_state=state("accepted"))["results"]
    assert (row["status"], row["failures"]) == ("failed", ["0:heading"])
