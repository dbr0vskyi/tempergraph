"""The filing rule on what a run of the engine records (FFD-B17 to FFD-B20): every finding here is made by a fixture
run of the stand-in executor, read by `causes.derive` at the segment's exit and written by the record path; the loop
child then decides the thread's findings file as it stands. No test writes a field onto a finding.

A canary sits in the message, the place and the fix of each failing check finding: only the criterion id may reach a
finding, a loop record, a draft or a body (ISS-B10, SEC-B9)."""

from __future__ import annotations

import dataclasses
import json
from pathlib import Path
from typing import Any

import pytest

from tempergraph.api import Gate, Judge, Routing, Step, Value, Workflow
from tempergraph.constants import ExitCode
from tempergraph.executors.standins import answer, standin
from tempergraph.improve import causes, child
from tempergraph.improve.codehost import MemoryCodeHost
from tempergraph.improve.record import findings_path, read_findings, write_findings
from tempergraph.run.runner import resume, start
from tempergraph.store.layout import run_dir, state_root_path

from .fixtures.workflows import crit, named
from .test_answered_records import pause_env
from .test_finalizer_outcomes import CANARY
from .test_friction_causes import BACK, BACK_A, BACK_B, chain
from .test_gate_back import A_DONE, PASS, _state_file, fail, finding, fixture, plan, planned_check  # noqa: F401
from .test_run import DRAFT, NO_SLEEP, REVIEW, judge, registry, verdict_block

UNMET = verdict_block("UNMET")


def checked_draft() -> Any:
    """draft, whose check is the planned one, then review."""
    units: dict[str, Any] = {
        "draft": Step(prompt="Write the notes for {request} into notes.md", tools=["read", "write", "shell"],
                      commands=["pytest"], produces={"notes": "file"},
                      gate=Gate(check=planned_check, judge=Judge(stance="Verify.", brief="Read notes.md"),
                                criteria=[crit("c-file")])),
        "review": Step(prompt="Review {notes} for {task_id}", tools=["read"],
                       produces={"verdict": Value(choices=["ok", "redo"])},
                       gate=Gate(judge=Judge(stance="Verify.", references=["notes"]), criteria=[crit("c-review")])),
    }
    return named(Workflow(order=["draft", "review"], units=units, issue_repository="acme/notes",
                          routing=Routing(description="Draft and review"), allow_commands=["pytest", "git status"]))


def run(repo: Path, spec: Any, ex: Any, task: str) -> Any:
    return start(spec, task, {"request": f"Notes of release {task}"}, repo, registry(ex), NO_SLEEP)


def answer_it(repo: Path, spec: Any, ex: Any, task: str, decision: str) -> Any:
    return resume(spec, task, repo, registry(ex), decision=decision, settings=dataclasses.replace(NO_SLEEP))


def attribute_all(req: Any) -> Any:
    asked = [ln.split("`")[1] for ln in req.prompt.splitlines() if ln.startswith("- `") and "cause" in ln]
    rows = [{"fingerprint": fp, "confidence": 0.9, "attributed": True} for fp in asked]
    return answer("```json\n" + json.dumps({"findings": rows}) + "\n```", session_id="loop")


def through_the_loop(repo: Path, task: str, dry_run: bool = False, spec: Any = None, second_run: bool = True) -> tuple[
        dict[str, dict[str, Any]], dict[str, dict[str, Any]], MemoryCodeHost]:
    """The loop child over the findings file of thread `demo/<task>` as the run left it. Returns the findings by
    cause, the child's results by cause and the host. With a `spec`, the ticket carries the names that workflow
    declares, as a ticket of a run does (LRF-B3). A finding files from a second run (HLF-B1), so with `second_run`
    another thread of the workflow records the same findings first."""
    root = state_root_path(repo)
    lines = read_findings(root, "demo", task)
    if second_run:
        write_findings(root, "demo", f"{task}-prior", f"demo/{task}-prior",
                       [{**x, "thread": f"demo/{task}-prior"} for x in lines])
    ticket = {"ticket_id": f"w-{task}", "thread": f"demo/{task}", "workflow": "demo", "task_id": task,
              "state_root": str(root), "issue_repository": "team/notes", "dry_run": dry_run, "executor": "claude",
              "fingerprints": sorted({x["fingerprint"] for x in lines}),
              "lenses": {"friction": True, "outcome": False}}
    if spec is not None:
        ticket["declared"] = child.declared_names(spec)
    host =MemoryCodeHost(down=True) if dry_run else MemoryCodeHost()
    out = child.process(ticket, registry(standin("claude", judges=[attribute_all])), host)
    by_fp = {r["fingerprint"]: r for r in out["results"] if "fingerprint" in r}
    lines = sorted(lines, key=lambda x: bool(x["unit"]))  # of two findings of a cause, the one at a unit is returned
    return {x["cause"]: x for x in lines}, {x["cause"]: by_fp[x["fingerprint"]] for x in lines}, host


def no_canary(repo: Path, task: str, host: MemoryCodeHost) -> None:
    root = state_root_path(repo)
    folder = run_dir(root, "demo", task)
    kept = [findings_path(root, "demo", task), child.loop_log(root, "demo", task), *sorted(folder.glob("loop/**/*.json"))]
    assert all(p.is_file() for p in kept[:2])
    for path in kept:
        assert CANARY not in path.read_text(encoding="utf-8"), path.name
    assert CANARY not in json.dumps([host.issues, host.comments])


def failing_check_run(repo: Path, task: str = "T-1") -> None:
    """The check of `draft` fails the criteria `c-x` and `c-y` once, then passes."""
    plan(fail(finding("c-x", CANARY, place=CANARY, fix=CANARY), finding("c-y", CANARY)), PASS)
    ex = standin("claude", steps=[DRAFT, DRAFT, REVIEW], judges=[judge(), judge()])
    assert run(repo, checked_draft(), ex, task).exit_code is ExitCode.FINISHED


@pytest.mark.parametrize("dry_run", [False, True])
def test_a_check_that_fails_named_criteria_leaves_their_ids_and_files(repo: Path, dry_run: bool) -> None:
    # FFD-AC21, FFD-AC17, AC 1, AC 3
    failing_check_run(repo)
    _, got, host = through_the_loop(repo, "T-1", dry_run)
    # CFF-B1: one finding for each id, one issue for their one cause key
    both = [x for x in read_findings(state_root_path(repo), "demo", "T-1") if x["cause"] == "check_fail:draft"]
    assert sorted(x["failed"] for x in both) == [["c-x"], ["c-y"]] and {x["class"] for x in both} == {"fault"}
    # the one issue holds both findings: the second is `grouped` with the first
    assert got["check_fail:draft"]["op"] in (("would_file", "grouped") if dry_run else ("filed", "grouped"))
    assert len(host.issues) == (0 if dry_run else 1)
    no_canary(repo, "T-1", host)


@pytest.mark.parametrize("dry_run", [False, True])
def test_a_failed_id_that_is_no_id_is_left_out_of_the_finding_and_the_report(repo: Path, dry_run: bool) -> None:
    # FFD-AC21, LFF-AC8, ISS-B10, #210: a value with a space or an `@` is never squeezed into a word
    plan(fail(finding(f"two words {CANARY}", CANARY), finding(f"me@{CANARY}", CANARY), finding("c-ok", CANARY)), PASS)
    ex = standin("claude", steps=[DRAFT, DRAFT, REVIEW], judges=[judge(), judge()])
    assert run(repo, checked_draft(), ex, "T-1").exit_code is ExitCode.FINISHED
    found, got, host = through_the_loop(repo, "T-1", dry_run)
    assert found["check_fail:draft"]["failed"] == ["c-ok"]
    assert got["check_fail:draft"]["op"] == ("would_file" if dry_run else "filed")
    no_canary(repo, "T-1", host)
    if not dry_run:
        # LRF-B3: this ticket declares no `c-ok`, so the report reads `not recorded`, not the id
        assert "failed `c-ok`." not in host.issues[0]["body"] and "@" not in host.issues[0]["body"]


def test_a_check_that_fails_only_values_that_are_no_ids_is_held_back(repo: Path) -> None:  # FFD-AC21, FFD-AC17, #210
    plan(fail(finding(f"two words {CANARY}", CANARY)), PASS)
    ex = standin("claude", steps=[DRAFT, DRAFT, REVIEW], judges=[judge(), judge()])
    assert run(repo, checked_draft(), ex, "T-1").exit_code is ExitCode.FINISHED
    found, got, host = through_the_loop(repo, "T-1")
    assert "failed" not in found["check_fail:draft"]
    assert (got["check_fail:draft"]["op"], got["check_fail:draft"]["reason"]) == ("recorded", "no_failing_thing")
    no_canary(repo, "T-1", host)


def test_a_check_that_fails_with_no_criterion_id_is_held_back(repo: Path) -> None:  # FFD-AC21, FFD-AC17, AC 1
    plan(fail(), PASS)
    ex = standin("claude", steps=[DRAFT, DRAFT, REVIEW], judges=[judge(), judge()])
    assert run(repo, checked_draft(), ex, "T-1").exit_code is ExitCode.FINISHED
    found, got, host = through_the_loop(repo, "T-1")
    assert "failed" not in found["check_fail:draft"]
    assert (got["check_fail:draft"]["op"], got["check_fail:draft"]["reason"]) == ("recorded", "no_failing_thing")
    assert not host.issues


@pytest.mark.parametrize("dry_run", [False, True])
def test_a_judge_block_repaired_by_its_retry_is_recorded_and_files_nothing(repo: Path, dry_run: bool) -> None:
    # FFD-AC17, FFD-AC11, FRC-AC19, AC 1, AC 3
    writes = {"n": 0}

    def drafting(req: Any) -> Any:  # a step that changes a file of the workspace each time it runs
        writes["n"] += 1
        (req.workdir / f"draft-{writes['n']}.md").write_text("draft\n", encoding="utf-8")  # a new path: git sees it
        return DRAFT

    plan(PASS)
    ex = standin("claude", steps=[drafting, drafting, REVIEW], judges=[judge(UNMET), judge(), judge()])
    assert run(repo, checked_draft(), ex, "T-1").exit_code is ExitCode.FINISHED
    found, got, host = through_the_loop(repo, "T-1", dry_run)
    blocked = found["judge_blocked:c-file"]
    assert (blocked["unit"], blocked["class"]) == ("draft", "fault")  # the gate retried the step: a fault
    # the retry changed a file and the block's mark was met: `repaired` (RPC-B6), recorded, never filed (FFD-AC11)
    assert blocked["repeat_class"] in ("polish", "undecided") and "repaired" in blocked["signals"], blocked["signals"]
    assert got["judge_blocked:c-file"]["op"] == "recorded"
    assert got["judge_blocked:c-file"]["reason"] == blocked["repeat_class"]
    assert not host.issues and not host.comments


@pytest.mark.parametrize("dry_run", [False, True])
def test_a_trip_back_and_the_block_that_began_it_are_avoidable_and_file(repo: Path, dry_run: bool) -> None:
    # FFD-AC18, FFD-AC11, FFD-AC17, FRC-AC19, OEV-AC2, OEV-AC11: one send-back is one event, so one report under the
    # block (rank 1) and the trip back (rank 3) follows it, the same in a dry run and in a filing
    ex = standin("claude", steps=[DRAFT, REVIEW, DRAFT, REVIEW], judges=[judge(), judge(BACK), judge(), judge()])
    assert run(repo, chain(), ex, "T-1").exit_code is ExitCode.FINISHED
    found, got, host = through_the_loop(repo, "T-1", dry_run)
    for cause in ("trip_back:draft", "judge_blocked:c-review"):
        assert found[cause]["class"] == "fault", cause
        assert found[cause]["repeat_class"] == "avoidable" and "defect_elsewhere" in found[cause]["signals"], cause
    assert got["judge_blocked:c-review"]["op"] == ("would_file" if dry_run else "filed")
    assert got["trip_back:draft"]["op"] == "grouped"
    assert len(host.issues) == (0 if dry_run else 1)


@pytest.mark.parametrize("dry_run", [False, True])
def test_a_spent_loop_budget_is_avoidable_with_the_block_it_cut_off(repo: Path, dry_run: bool) -> None:
    # FFD-AC18, FFD-AC11, FRC-AC19, FRC-AC20, OEV-AC2: the second block met the spent budget; its gate said BACK and paused
    ex = standin("claude", steps=[DRAFT, REVIEW, DRAFT, REVIEW],
                 judges=[judge(), judge(BACK_A), judge(), judge(BACK_B)])  # the second block is on the second criterion
    out = run(repo, chain(loop_budget=1, second=True), ex, "T-1")
    assert out.exit_code is ExitCode.PAUSED and out.payload["kind"] == "budget", out.message
    found, got, host = through_the_loop(repo, "T-1", dry_run)
    for cause in ("loop_budget_spent", "trip_back:draft", "judge_blocked:c-review"):
        assert found[cause]["class"] == "fault", cause
        assert found[cause]["repeat_class"] == "avoidable" and "defect_elsewhere" in found[cause]["signals"], cause
    # the first block and its trip back are one event; the block on `c-review-b` is the event of the spent budget
    assert got["judge_blocked:c-review"]["op"] == ("would_file" if dry_run else "filed")
    assert got["trip_back:draft"]["op"] == "grouped"
    # HLF-B5: a spent loop budget no rule of the remedy table holds for is never filed, however many runs saw it
    assert (got["loop_budget_spent"]["op"], got["loop_budget_spent"]["reason"]) == ("recorded", "never_filed")
    assert found["judge_blocked:c-review"]["count"] == 1  # the count follows the criteria blocked: `c-review` once
    assert len(host.issues) == (0 if dry_run else 2)  # the block on `c-review-b` is a cause of its own


def test_a_verdict_back_that_pauses_for_another_reason_leaves_the_block_a_fault() -> None:  # FRC-AC19, AC 2
    recs = [{"kind": "judgement", "unit": "review", "blockers": ["c-review"]},
            {"kind": "gate", "unit": "review", "verdict": "BACK", "token": "ESCALATE"},
            {"kind": "pause", "unit": "review", "pause_kind": "escalation", "reason": "back_target_not_allowed"}]
    (f,) = [x for x in causes.derive(recs) if x["cause"] == "judge_blocked:c-review"]
    assert f.get("class", "fault") == "fault"  # a judge block is a fault whatever its gate did
    (g,) = [x for x in causes.derive(recs[:2]) if x["cause"] == "judge_blocked:c-review"]
    assert g.get("class", "fault") == "fault"  # no pause record followed


def override_runs(repo: Path, environmental: bool, findings: tuple[dict[str, Any], ...]) -> None:
    """Three threads under three requests, each paused over a failing check of the script unit and answered
    `proceed`."""
    for n in (1, 2, 3):
        task = f"T-{n}"
        _state_file_reset(findings, environmental)
        ex = standin("claude", steps=[A_DONE, A_DONE], judges=[judge(), judge()])
        spec = fixture() if environmental else fixture(on_fail="retry", retry_budget=1)
        assert run(repo, spec, ex, task).exit_code is ExitCode.PAUSED
        assert answer_it(repo, spec, ex, task, "proceed").exit_code is ExitCode.FINISHED


def _state_file_reset(findings: tuple[dict[str, Any], ...], environmental: bool) -> None:
    from . import test_gate_back as gb

    gb._state().write_text(json.dumps({"plan": [], "ran": [], "checked": 0}))
    if environmental:
        pause_env(*findings)
    else:
        plan(fail(*findings), fail(*findings))


def test_an_answer_past_an_environmental_failure_is_recorded_local_in_three_runs(repo: Path) -> None:
    # FFD-AC18, FFD-AC5, ENC-AC2, FRC-AC14, AC 2
    override_runs(repo, True, (finding("c-a", CANARY),))
    found, got, host = through_the_loop(repo, "T-3")
    over = found["answer_overrode:environment"]
    assert over["class"] == "infra" and over["criteria"] == {"c-a": 1}
    assert (got["answer_overrode:environment"]["op"], got["answer_overrode:environment"]["reason"]) == (
        "recorded", "local")
    assert not host.issues and not host.comments
    no_canary(repo, "T-3", host)


def test_an_answer_past_a_failing_check_that_names_a_criterion_is_never_filed(repo: Path) -> None:
    # HLF-AC5, FFD-AC17, AC 2
    override_runs(repo, False, (finding("c-a", CANARY),))
    found, got, host = through_the_loop(repo, "T-3", spec=fixture())  # LRF-B3: `c-a` is a criterion the fixture declares
    assert found["answer_overrode:check"]["criteria"] == {"c-a": 1}
    assert (got["answer_overrode:check"]["op"], got["answer_overrode:check"]["reason"]) == ("recorded", "never_filed")
    assert not [i for i in host.issues if "answer_overrode:check" in i["body"]]
    no_canary(repo, "T-3", host)


def test_an_answer_past_a_failing_check_that_names_no_criterion_is_held_back(repo: Path) -> None:
    # FFD-AC17, AC 1
    override_runs(repo, False, ())
    found, got, host = through_the_loop(repo, "T-3")
    assert not found["answer_overrode:check"].get("criteria")
    assert (got["answer_overrode:check"]["op"], got["answer_overrode:check"]["reason"]) == (
        "recorded", "no_failing_thing")
    assert not [i for i in host.issues if "answer_overrode" in json.dumps(i)]


def test_a_retry_that_meets_the_same_blocker_names_it_and_files_by_the_count(repo: Path) -> None:
    # FFD-AC21, FFD-AC7, AC 1: the ids come from the answered facts of the decision and the last judgement
    plan(PASS)
    work = answer("Wrote notes.md\nARTIFACT notes: notes.md", tools=("Read",), session_id="s-draft")
    for n in (1, 2, 3):
        ex = standin("claude", steps=[work] * 3, judges=[judge(UNMET)] * 3)
        out = run(repo, checked_draft(), ex, f"T-{n}")
        assert out.exit_code is ExitCode.PAUSED and out.payload["kind"] == "budget", out.message
        ex.steps, ex.judges = [work] * 3, [judge(UNMET)] * 3
        assert answer_it(repo, checked_draft(), ex, f"T-{n}", "retry").exit_code is ExitCode.PAUSED
    found, got, host = through_the_loop(repo, "T-3")
    for cause in ("retry_same_failure", "retries_spent"):
        assert found[cause]["unit"] == "draft" and found[cause]["failed"] == ["c-file"], cause
        # HLF-B5: no rule of the remedy table holds for either, so neither is filed whatever the runs
        assert (got[cause]["op"], got[cause]["reason"]) == ("recorded", "never_filed"), cause
    (no_unit,) = [x for x in read_findings(state_root_path(repo), "demo", "T-3")
                  if x["cause"] == "retries_spent" and not x["unit"] and x["segment_exit"] == 3][-1:]
    rows = [json.loads(ln) for ln in child.loop_log(state_root_path(repo), "demo", "T-3").read_text().splitlines()]
    (held,) = [r for r in rows if r.get("kind") == "loop_result" and r.get("fingerprint") == no_unit["fingerprint"]]
    assert (held["op"], held["reason"]) == ("recorded", "no_failing_thing")  # FFD-AC17: a finding at no unit


def test_the_ids_of_an_answered_decision_reach_a_finding_as_ids_only() -> None:  # FFD-AC21, AC 1
    iv = {"kind": "intervention", "unit": "a", "decision": "retry", "item": "none",
          "answered": {"check": "FAIL", "environmental": False, "failed": ["c-x", "see /srv/notes.md line 3", " "]}}
    recs = [{"kind": "pause", "unit": "a", "pause_kind": "escalation", "reason": "check"}]
    (f,) = [x for x in causes.derive(recs, [iv]) if x["cause"] == "retry_same_failure"]
    assert f["failed"] == ["c-x"]  # a value that is no id is left out, never squeezed into a word (ISS-B10, #210)
