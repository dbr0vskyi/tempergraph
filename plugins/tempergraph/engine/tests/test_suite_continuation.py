"""A live suite run records as it goes, reads as unfinished when it stopped, and is continued (LVM-B1, LVM-B5 to
LVM-B13, EVS-B8). Stand-in executors only; a killed process is a `BaseException` out of a scripted session."""

from __future__ import annotations

import dataclasses
import os
import shutil
from pathlib import Path
from typing import Any

import pytest

from tempergraph.api import Chair, Contest, Council, Gate, Judge, Map, Member, Slot, Step, Subworkflow, Switch
from tempergraph.catalog import Catalog
from tempergraph.contracts import OutcomeSpec, SessionRequest, SessionResult
from tempergraph.executors.standins import answer, standin
from tempergraph.improve import suites
from tempergraph.model import subworkflow
from tempergraph.store.layout import state_root_path

from .fixtures.packages import write
from .fixtures.subworkflows import home_dir, register_workflow
from .fixtures.workflows import crit, two_step
from .test_cli import cli
from .test_eval_suites import drafts, lf_only, package, reg, reviews, state, step_case, workflow_cases
from .test_run import judge, verdict_block

MET = verdict_block("MET")
BOTH = verdict_block("MET", "MET")


class Killed(BaseException):
    """The suite process dies inside a session."""


def killed(req: SessionRequest) -> SessionResult:
    raise Killed


def run(spec: Any, repo: Path, steps: list[Any], *, judges: list[Any] | None = None, die: bool = False,
        kind: str = "step", **kw: Any) -> Any:
    registry, ex = reg(steps, [judge(BOTH)] * len(steps) if judges is None else judges)
    args = dict(registry=registry, executor=ex, repo=repo, judge_state=state("accepted"), **kw)
    if die:
        with pytest.raises(Killed):
            suites.run(spec, kind, state_root_path(repo), **args)
        return ex
    return suites.run(spec, kind, state_root_path(repo), **args)


def only_suite(spec: Any, repo: Path) -> dict[str, Any]:
    (suite,) = suites.report(spec, state_root_path(repo))["suites"]
    return suite


def demo(spec: Any) -> Catalog:
    return Catalog(specs={"demo": spec})


def resumed(repo: Path, spec: Any, run_id: str, *more: str, steps: list[Any] | None = None,
            judges: list[Any] | None = None) -> tuple[int, Any, str, Any]:
    ex = standin("claude", steps=list(steps or []),
                 judges=[judge(BOTH)] * len(steps or []) if judges is None else judges)
    code, doc, err = cli(repo, ex, "evals", "run", "demo", "--continue", run_id, *more, "--json", catalog=demo(spec))
    return code, doc, err, ex


def killed_step_run(spec: Any, repo: Path, done: int = 2) -> str:
    run(spec, repo, [drafts] * done + [killed], die=True)
    return str(only_suite(spec, repo)["run_id"])


def test_a_killed_step_suite_keeps_its_trials_and_reads_interrupted(tmp_path: Path, repo: Path) -> None:
    # LVM-AC1 (LVM-B1, LVM-B5, LVM-B6), AC 1, AC 8
    step_case(tmp_path, "one", trials=3, covered=True)
    spec = package(tmp_path)
    run(spec, repo, [drafts, drafts, killed], die=True)
    rows = suites.read_results(state_root_path(repo))
    assert [(r["trial"], r["cost_usd"], r["partial"]) for r in rows] == [(1, 0.02, False), (2, 0.02, False)]
    suite = only_suite(spec, repo)
    assert (suite["status"], suite["finished"], suite["planned"], suite["partial"]) == ("interrupted", 2, 3, True)
    assert suite["cost_usd"] == pytest.approx(0.04) and suite["run_id"] == rows[0]["run_id"]
    code, text, err = cli(repo, None, "evals", "report", "demo", catalog=demo(spec))
    assert code == 0, err
    assert "interrupted" in text and "2 of 3" in text and "$0.04" in text and "partial pass@1" in text
    assert "passed" not in text and "failed" not in text
    run(spec, repo, [killed], die=True)  # the latest run, killed in its first trial
    suite = only_suite(spec, repo)
    assert (suite["status"], suite["finished"], suite["planned"]) == ("interrupted", 0, 3)


def test_a_continued_run_runs_the_rest_under_one_cap_and_id(tmp_path: Path, repo: Path) -> None:
    # LVM-AC2 (LVM-B9, LVM-B10), AC 2, AC 8
    step_case(tmp_path, "one", trials=3, covered=True)
    spec = package(tmp_path)
    doc = run(spec, repo, [drafts] * 3, cap_usd=0.04)
    rid = doc["run_id"]
    assert doc["partial"] and len(doc["results"]) == 2 and all(r["partial"] for r in doc["results"])
    assert [r["partial"] for r in suites.read_results(state_root_path(repo))] == [False, True]
    assert only_suite(spec, repo)["status"] == "interrupted"
    step_case(tmp_path, "zz-added", trials=1, covered=True)
    code, doc, err, ex = resumed(repo, spec, rid)  # the run's own cap is spent
    assert code == 0 and doc["partial"] and ex.calls == [], err
    for flag in (("--kind", "step"), ("--role", "regression"), ("--unit", "draft"), ("--trials", "1"),
                 ("--executor", "claude")):
        code, _, _, ex = resumed(repo, spec, rid, *flag, "--cap", "1", steps=[drafts])
        assert code == 2 and ex.calls == [], flag
    code, doc, err, ex = resumed(repo, spec, rid, "--cap", "1", steps=[drafts])
    assert code == 0, err
    assert doc["run_id"] == rid and not doc["partial"] and doc["cost_usd"] == pytest.approx(0.06)
    assert [(r["case"], r["trial"], r["run_id"]) for r in doc["results"]] == [("one", t, rid) for t in (1, 2, 3)]
    assert only_suite(spec, repo)["status"] == "passed"
    for unknown in (rid, "0" * 12, "../x"):  # nothing left to run, and no such run
        code, _, _, ex = resumed(repo, spec, unknown, steps=[drafts])
        assert code == 2 and ex.calls == [], unknown
    assert cli(repo, None, "evals", "run", "demo", catalog=demo(spec))[0] == 2  # no --kind and no --continue


def edited(spec: Any, unit: str, *, step: dict[str, Any] | None = None,
           judged: dict[str, Any] | None = None) -> Any:
    u = spec.units[unit]
    if step:
        u = dataclasses.replace(u, step=dataclasses.replace(u.step, **step))
    if judged:
        u = dataclasses.replace(u, gate=dataclasses.replace(u.gate, judge=dataclasses.replace(u.gate.judge, **judged)))
    return dataclasses.replace(spec, units={**spec.units, unit: u})


def refused(repo: Path, spec: Any, run_id: str, *named: str) -> None:
    code, _, err, ex = resumed(repo, spec, run_id, steps=[drafts])
    assert code == 2 and ex.calls == [], err
    for word in named:
        assert word in err


def test_a_changed_subject_is_not_continued_and_a_changed_check_is(tmp_path: Path, repo: Path) -> None:
    # LVM-AC3 (LVM-B11), AC 2, AC 8
    step_case(tmp_path, "one", trials=2, covered=True)
    spec = package(tmp_path)
    rid = killed_step_run(spec, repo, done=1)
    refused(repo, edited(spec, "draft", step={"prompt": "Write other notes for {request}"}), rid, "prompt", "draft")
    refused(repo, edited(spec, "draft", step={"model": "large"}), rid, "model", "draft")
    refused(repo, edited(spec, "draft", judged={"brief": "Read it twice"}), rid, "judge", "draft")
    note = tmp_path / "evals" / "steps" / "draft" / "one" / "workspace" / "README.md"
    note.write_text("changed\n")
    refused(repo, spec, rid, "case", "one")
    note.write_text("base\n")
    code, doc, err, _ = resumed(repo, package(tmp_path, check=lf_only), rid, steps=[drafts])
    assert code == 0 and len(doc["results"]) == 2, err


def test_a_workflow_run_is_refused_after_its_outcome_judge_changed(tmp_path: Path, repo: Path) -> None:
    # LVM-AC3 (LVM-B11, LVM-B9), AC 2
    pkg = tmp_path / "pkg"
    workflow_cases(pkg, trials=1)

    def with_criterion(text: str) -> Any:
        outcome = OutcomeSpec(schema_version=1, revision=1, statement="Notes", deliverables=(),
                              final=(dataclasses.replace(crit("c-out", text), verified_by="judge"),), intermediate={})
        return package(pkg, outcome=outcome)

    spec = with_criterion("The notes are good")
    run(spec, repo, [killed], die=True, kind="workflow")
    rid = str(only_suite(spec, repo)["run_id"])
    refused(repo, with_criterion("The notes are complete"), rid, "judge", "outcome")
    code, doc, err, ex = resumed(repo, spec, rid, steps=[drafts, reviews],
                                 judges=[judge(BOTH), judge(MET), judge(MET)])
    assert code in (0, 1), err
    (row,) = doc["results"]  # under a task id of its own: the killed thread is not met
    assert row["status"] != "invalid" and row["run_id"] == rid and len([c for c in ex.calls if c.kind != "judge"]) == 2


def smallest(item: Any, values: Any) -> str:
    return "small"


def first_arm(ctx: Any) -> str:
    return "x"


def test_a_changed_model_or_prompt_in_any_unit_of_a_workflow_run_is_refused(
        tmp_path: Path, repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # LVM-AC3 (LVM-B11), AC 2: the units of a sub-workflow's child, a council and a contest are units of the run
    register_workflow(home_dir(), tmp_path / "pkgs", "child")
    child = subworkflow.read_child("child")
    assert isinstance(child, subworkflow.Child)
    pkg = tmp_path / "pkg"
    workflow_cases(pkg, trials=1)
    base = package(pkg)
    decide = Council(question="Which way for {request}?", members=[Member(name="a"), Member(name="b")],
                     chair=Chair(), gate=Gate(criteria=[crit("c-decide")],
                                              judge=Judge(stance="Verify.", references=["positions"])))
    pick = Contest(step=Step(prompt="Pick {request}", tools=["read"], produces={},
                             gate=Gate(criteria=[crit("c-pick")], judge=Judge(stance="Verify."))),
                   slots=[Slot("s1"), Slot("s2")])
    each = Map(items_from=("draft", "notes"), models=["small", "large"], item_model=smallest,
               step=Step(prompt="Do {item}", tools=["read"], produces={}, gate=Gate(criteria=[crit("c-each")],
                                                                                    judge=Judge(stance="Verify."))))
    route = Switch(predicate=first_arm, arms={"x": "tail", "y": "setup"}, default="x",
                   arm_overrides={"x": {"tail": {"model": "large"}}})
    tail = Step(prompt="Close {request}", tools=["read"], produces={},
                gate=Gate(criteria=[crit("c-tail")], judge=Judge(stance="Verify.")))
    spec = dataclasses.replace(base, units={**base.units, "decide": decide, "pick": pick, "each": each,
                                            "route": route, "tail": tail,
                                            "setup": Subworkflow(workflow="child", inputs={"request": "request"})},
                               order=(*base.order, "decide", "pick", "each", "route", "tail", "setup"))
    run(spec, repo, [killed], die=True, kind="workflow")
    rid = str(only_suite(spec, repo)["run_id"])

    def council(**change: Any) -> Any:
        unit = dataclasses.replace(decide, council=dataclasses.replace(decide.council, **change))
        return dataclasses.replace(spec, units={**spec.units, "decide": unit})

    first, second = decide.council.members
    refused(repo, council(question="Which road for {request}?"), rid, "prompt of decide")
    refused(repo, council(members=(dataclasses.replace(first, stance="Doubt it"), second)), rid, "prompt of decide")
    refused(repo, council(members=(dataclasses.replace(first, model="large"), second)), rid, "model of decide")
    refused(repo, council(chair=Chair(prompt="Be brief")), rid, "prompt of decide")
    slots = dataclasses.replace(pick.contest, slots=(Slot("s1", model="large"), Slot("s2")))
    refused(repo, dataclasses.replace(spec, units={**spec.units, "pick": dataclasses.replace(pick, contest=slots)}),
            rid, "model of pick")
    items = dataclasses.replace(each, map=dataclasses.replace(each.map, models=("small",)))
    refused(repo, dataclasses.replace(spec, units={**spec.units, "each": items}), rid, "model of each")
    arms = dataclasses.replace(route, switch=dataclasses.replace(
        route.switch, arm_overrides={"x": {"tail": {"model": "small"}}}))
    refused(repo, dataclasses.replace(spec, units={**spec.units, "route": arms}), rid, "model of route")
    for change, named in (({"step": {"prompt": "Work differently"}}, "prompt of setup/work"),
                          ({"step": {"model": "large"}}, "model of setup/work"),
                          ({"judged": {"brief": "Read it twice"}}, "judge of setup/work")):
        other = dataclasses.replace(child, spec=edited(child.spec, "work", **change))
        with monkeypatch.context() as m:
            m.setattr(subworkflow, "read_child", lambda name, home=None, other=other: other)
            refused(repo, spec, rid, named)


def test_a_running_run_reads_running_and_is_not_continued(tmp_path: Path, repo: Path) -> None:
    # LVM-AC4 (LVM-B7, LVM-B12), AC 1, AC 2
    step_case(tmp_path, "one", trials=3, covered=True)
    spec = package(tmp_path)
    seen: dict[str, Any] = {}

    def look(req: SessionRequest) -> SessionResult:
        seen["suite"] = only_suite(spec, repo)
        code, _, _, ex = resumed(repo, spec, str(seen["suite"]["run_id"]), steps=[drafts])
        seen["continued"] = (code, len(ex.calls))
        return drafts(req)

    run(spec, repo, [drafts, look, drafts])
    suite = seen["suite"]
    assert (suite["status"], suite["finished"], suite["planned"]) == ("running", 1, 3)
    assert suite["cost_usd"] == pytest.approx(0.02) and seen["continued"] == (2, 0)
    assert only_suite(spec, repo)["status"] == "passed"


def gold(root: Path, gate: str, criterion: str) -> None:
    folder = root / "evals" / "calibration" / gate / "c1"
    write(folder, "fixture/workspace/notes.md", "# Notes\n")
    write(folder, "case.json", {"schema_version": 1, "case_id": "c1", "gate": gate, "state": "reviewed",
                                "split": "holdout", "labels": [{"criterion_id": criterion, "expected": "MET",
                                                                "reason": "r", "reviewer": "owner",
                                                                "by_person": True}]})


def test_a_killed_judge_suite_is_continued_without_repeating_a_session(tmp_path: Path, repo: Path) -> None:
    # LVM-AC5 (LVM-B8, LVM-B9), LVM-AC3 (LVM-B11), AC 1, AC 2
    pkg = tmp_path / "pkg"
    gold(pkg, "draft", "c-file")
    gold(pkg, "review", "c-review")
    spec = dataclasses.replace(two_step(), package_root=pkg)
    ex = run(spec, repo, [], judges=[judge(MET)] * 6 + [killed], die=True, kind="judge")
    assert len(ex.calls) == 7
    got = {s["subject"]: s for s in suites.report(spec, state_root_path(repo))["suites"]}
    assert "finished" not in got["draft"] and got["draft"]["figures"]["trials"] == 1
    cut = got["review"]
    assert (cut["status"], cut["finished"], cut["planned"], cut["partial"]) == ("interrupted", 2, 4, True)
    assert cut["cost_usd"] == pytest.approx(0.06)
    rid = str(cut["run_id"])
    refused(repo, edited(spec, "review", judged={"brief": "Read it twice"}), rid, "judge", "review")
    account = pkg / "evals" / "calibration" / "review" / "c1" / "fixture" / "account.md"
    account.write_text("changed\n")
    refused(repo, spec, rid, "case", "c1")
    account.unlink()
    shutil.rmtree(state_root_path(repo) / "evals" / "kept")  # a continuation needs no kept reason record
    changed = edited(spec, "draft", step={"prompt": "Write other notes for {request}"})
    code, doc, err, ex = resumed(repo, changed, rid, judges=[judge(MET)] * 2)
    assert code in (0, 1) and len(ex.calls) == 2, err
    assert [(r["subject"], r["cost_usd"]) for r in doc["results"]] == [("draft", 0.04), ("review", 0.04)]
    assert not doc["partial"] and doc["cost_usd"] == pytest.approx(0.08)
    got = {s["subject"]: s for s in suites.report(spec, state_root_path(repo))["suites"]}
    assert "finished" not in got["review"] and got["review"]["figures"]["trials"] == 1


def test_a_rebound_alias_on_the_executor_a_judge_run_was_given_is_refused(tmp_path: Path, repo: Path) -> None:
    # LVM-AC3 (LVM-B11), AC 2: the sessions run on `--executor`, not on the executor the gate's judge names
    pkg = tmp_path / "pkg"
    gold(pkg, "draft", "c-file")
    spec = edited(dataclasses.replace(two_step(), package_root=pkg), "draft",
                  judged={"executor": "agent-sdk", "model": "small"})
    with pytest.raises(Killed):
        cli(repo, standin("claude", judges=[judge(MET), killed]), "evals", "run", "demo", "--kind", "judge",
            "--executor", "claude", catalog=demo(spec))
    rid = str(only_suite(spec, repo)["run_id"])
    home = Path(os.environ["TEMPERGRAPH_HOME"])
    write(home, "config/bindings.json", {"schema_version": 1, "bindings": [
        {"executor": "claude", "tiers": {"small": "claude-haiku-x"}}]})
    refused(repo, spec, rid, "judge", "draft")


def test_each_finished_trial_and_session_writes_a_progress_line_in_the_text_form(tmp_path: Path, repo: Path) -> None:
    # LVM-AC8 (LVM-B13), AC 3
    step_case(tmp_path, "one", trials=3, covered=True)
    gold(tmp_path, "draft", "c-file")
    spec = package(tmp_path)
    spec = dataclasses.replace(spec, units={**spec.units, "draft": dataclasses.replace(
        spec.units["draft"], gate=dataclasses.replace(spec.units["draft"].gate, criteria=(crit("c-file"),)))})

    def lines(*argv: str, judges: int, steps: int = 0, text: str = MET) -> list[str]:
        ex = standin("claude", steps=[drafts] * steps, judges=[judge(text)] * judges)
        code, doc, err = cli(repo, ex, "evals", *argv, catalog=demo(spec))
        assert code == 0, err
        if "--json" in argv:
            assert " of 3" not in str(doc)
        return [ln for ln in err.splitlines() if " of 3" in ln]

    step = lines("run", "demo", "--kind", "step", judges=3, steps=3)
    assert len(step) == 3
    assert all(part in step[1] for part in ("one", "2 of 3", "passed", "$0.04"))
    score = ("score", "demo", "draft", "--repeat", "3", "--variants", "none")
    scored = lines(*score, judges=3)
    assert len(scored) == 3
    assert all(part in scored[1] for part in ("c1", "2 of 3", "c-file MET", "$0.02"))
    assert lines("run", "demo", "--kind", "step", "--json", judges=3, steps=3) == []
    assert lines(*score, "--json", judges=3) == []


def test_graduation_reads_an_unfinished_run_case_by_case(tmp_path: Path, repo: Path) -> None:
    # EVS-AC7 (EVS-B8), AC 1
    good = [{"path": "notes.md", "pattern": "^- good"}]
    step_case(tmp_path, "c0-never", trials=1, role="capability", expect=[{"path": "missing.md"}])
    for name in ("c1", "c2", "c3"):
        step_case(tmp_path, name, trials=2, role="capability", expect=good)
    spec = package(tmp_path)

    def writes(line: str) -> Any:
        def step(req: SessionRequest) -> SessionResult:
            (req.workdir / "notes.md").write_text(f"# Notes\n- {line}\n")
            return answer("Wrote notes.md\nARTIFACT notes: notes.md", session_id="s")
        return step

    ok, bad = writes("good"), writes("bad")
    run(spec, repo, [ok, bad, bad, ok, ok, ok, ok])  # c1 fails in the first run
    for _ in range(2):
        run(spec, repo, [ok] * 7)
    run(spec, repo, [ok, ok, ok, bad, killed], die=True)  # c1 complete; c2 failed once, its second trial missing
    run(spec, repo, [ok, ok, ok, ok, ok, ok, killed], die=True)  # c3 has one pass, its second trial missing
    rep = suites.report(spec, state_root_path(repo))
    assert [g["case"] for g in rep["graduation"]] == ["c1", "c3"]
    assert [(n["case"], n["trials"]) for n in rep["never_passed"]] == [("c0-never", 5)]
