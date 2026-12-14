"""A judge re-checks its own latest earlier blockers (JEB-B1 to JEB-B3, JEB-AC1 to JEB-AC3, JDG-B12; task n1 AC 2, AC 3).

The fixtures name no workflow package: a single step `solo` whose gate holds a check, a judge and the criteria `c1`
and `c2`, a `two_step()` run whose second unit sends the run back, and the sequential map of `test_map.py`.
"""

from __future__ import annotations

import dataclasses
import json
import time
from pathlib import Path
from typing import Any

import pytest

from tempergraph.api import CheckResult, Gate, Judge, Routing, Step, Value, Workflow
from tempergraph.constants import ExitCode
from tempergraph.contracts import CheckFinding, SessionResult, Usage, WorkflowSpec
from tempergraph.executors.standins import answer, standin
from tempergraph.run.runner import resume

from .fixtures.workflows import crit, named, two_step
from .test_map import THREE, item_ok, mapped, planner
from .test_map import run as map_run
from .test_run import DRAFT, NO_SLEEP, REVIEW, go, judge, records, registry, verdict_block

HEADING = "Re-check these blockers first, then grade the full rubric"
OK_STEP = answer("Done\nARTIFACT verdict: ok", session_id="s-solo")
NO_VALUE = answer("Done", session_id="s-solo")
STEP_FAILED = SessionResult(ok=False, error_kind="model", usage=Usage())


def quiet_check(ctx: Any) -> CheckResult:
    return CheckResult(result="PASS", evidence="ok", findings=[CheckFinding(status="pass", criterion="chk")])


def attempt_check(ctx: Any) -> CheckResult:
    """The check fails at attempt 2 and passes at every other."""
    if ctx.attempt == 2:
        return CheckResult(result="FAIL", evidence="bad", findings=[
            CheckFinding(status="fail", criterion="chk", message="check-finding-xyz")])
    return CheckResult(result="PASS", evidence="ok", findings=[CheckFinding(status="pass", criterion="chk")])


def grade(*rows: tuple[str, str]) -> SessionResult:
    """A judge answer for the criteria `c1` and `c2`: (status, evidence) for each."""
    body = [{"n": i, "status": s, "evidence": e or "notes.md:1 shows it", "defect_in": None, "no_change": False}
            for i, (s, e) in enumerate(rows, 1)]
    return judge("Reviewed.\n```json\n" + json.dumps({"criteria": body, "gap": False, "confidence": 0.8}) + "\n```")


PASS_ALL = grade(("MET", ""), ("MET", ""))
BLOCK_A = grade(("UNMET", "alpha-flaw"), ("MET", ""))
BLOCK_B = grade(("MET", ""), ("UNMET", "beta-flaw"))


def solo(**gate: Any) -> WorkflowSpec:
    chk = dataclasses.replace(crit("chk"), mechanical=True)
    fields: dict[str, Any] = {"check": quiet_check, "judge": Judge(stance="V."),
                              "criteria": [chk, crit("c1"), crit("c2")], "retry_budget": 5, **gate}
    unit = Step(prompt="Do {request}", tools=["read"], produces={"verdict": Value(choices=["ok", "redo"])},
                gate=Gate(**fields))
    return named(Workflow(order=["solo"], units={"solo": unit}, issue_repository="acme/x",
                          routing=Routing(description="One judged step")))


def judge_prompts(ex: Any) -> list[str]:
    return [c.request.prompt for c in ex.calls if c.kind == "judge"]


def section(prompt: str) -> str | None:
    """The text of the section of blockers to re-check, or None when the prompt holds none."""
    if HEADING not in prompt:
        return None
    assert prompt.count(HEADING) == 1
    assert prompt.index(HEADING) < prompt.index("## Criteria")  # ahead of the criteria
    return prompt.split(HEADING, 1)[1].split("\n## ", 1)[0]


def gate_tokens(repo: Path, unit: str = "solo") -> list[str]:
    return [r["token"] for r in records(repo) if r["kind"] == "gate" and r["unit"] == unit]


@pytest.mark.parametrize("between", ["check", "step", "contract"])
def test_jeb_ac1_the_latest_judged_blockers_survive_what_ended_the_attempt_between(repo: Path, between: str) -> None:
    # JEB-AC1 (JEB-B1), JDG-B12, AC 2, AC 3: attempt 1 blocked on c1, attempt 2 ended before a judge, attempt 3
    # blocked on c2, attempt 4 passes
    if between == "check":
        steps = [OK_STEP] * 5
    else:
        steps = [OK_STEP, STEP_FAILED if between == "step" else NO_VALUE, OK_STEP, OK_STEP, OK_STEP]
    ex = standin("claude", steps=steps, judges=[BLOCK_A, BLOCK_B, PASS_ALL])
    out = go(repo, ex, solo(check=attempt_check if between == "check" else quiet_check))
    assert out.exit_code is ExitCode.FINISHED, out.message
    prompts = judge_prompts(ex)
    assert len(prompts) == 3
    assert section(prompts[0]) is None
    second = section(prompts[1])
    assert second is not None and "c1: UNMET: alpha-flaw" in second
    assert "chk" not in second and "check-finding-xyz" not in second and "c2" not in second
    third = section(prompts[2])
    assert third is not None and "c2: UNMET: beta-flaw" in third and "alpha-flaw" not in third and "c1" not in third
    assert "## Criteria" in prompts[1] and "c2" in prompts[1].split("## Criteria", 1)[1]  # the full rubric is graded
    # AC 3: the verdicts are the same whatever the section
    assert gate_tokens(repo) == ["RETRY", "RETRY", "RETRY", "PROCEED"]
    judgements = [r for r in records(repo) if r["kind"] == "judgement"]
    assert [r["blockers"] for r in judgements] == [["c1"], ["c2"], []]
    assert "alpha-flaw" not in json.dumps(judgements) and "beta-flaw" not in json.dumps(judgements)  # JDG-B25


def test_jeb_ac2_a_first_attempt_after_a_failed_step_has_no_section(repo: Path) -> None:
    # JEB-AC2 (JEB-B2), JDG-B12, AC 2, AC 3: no judge graded attempt 1, so none of its blockers exist
    ex = standin("claude", steps=[STEP_FAILED, OK_STEP], judges=[PASS_ALL])
    out = go(repo, ex, solo())
    assert out.exit_code is ExitCode.FINISHED, out.message
    prompts = judge_prompts(ex)
    assert len(prompts) == 1 and section(prompts[0]) is None
    assert gate_tokens(repo) == ["RETRY", "PROCEED"]


def test_jeb_ac2_the_first_attempt_of_a_new_visit_has_no_section(repo: Path) -> None:
    # JEB-AC2 (JEB-B2), JDG-B12, AC 2: `draft` was blocked in visit 1; `review` sends the run back to it
    back = verdict_block("UNMET", defect_in="notes")
    base = two_step()
    units = dict(base.units)
    units["draft"] = dataclasses.replace(units["draft"], gate=dataclasses.replace(units["draft"].gate, retry_budget=3))
    units["review"] = dataclasses.replace(units["review"], gate=dataclasses.replace(units["review"].gate, loop_budget=3))
    spec = dataclasses.replace(base, units=units)
    ex = standin("claude", steps=[DRAFT, DRAFT, REVIEW, DRAFT, REVIEW],
                 judges=[judge(verdict_block("UNMET")), judge(), judge(back), judge(), judge()])
    out = go(repo, ex, spec)
    assert out.exit_code is ExitCode.FINISHED, out.message
    prompts = judge_prompts(ex)
    assert len(prompts) == 5
    assert section(prompts[0]) is None
    retried = section(prompts[1])
    assert retried is not None and "c-file" in retried  # the retry of the same visit holds it
    assert section(prompts[3]) is None  # first attempt of the new visit of `draft`
    assert gate_tokens(repo, "review") == ["BACK", "PROCEED"]


def test_jeb_ac2_the_first_attempt_of_the_next_map_item_has_no_section(repo: Path) -> None:
    # JEB-AC2 (JEB-B2), JDG-B12, AC 2: item p1 is blocked, then passes; item p2 starts with none
    fail_once = verdict_block("UNMET")
    ex_out = map_run(repo, mapped(retry_budget=2), [planner(THREE), item_ok(), item_ok(), item_ok(), item_ok(), item_ok()],
                     [judge(), judge(fail_once), judge(), judge(), judge(), judge()])
    out, ex = ex_out
    assert out.exit_code is ExitCode.FINISHED, out.message
    prompts = judge_prompts(ex)
    assert len(prompts) == 6
    assert section(prompts[1]) is None  # p1 attempt 1
    assert section(prompts[2]) is not None and "c-item" in (section(prompts[2]) or "")  # p1 attempt 2
    assert section(prompts[3]) is None  # p2 attempt 1
    assert section(prompts[4]) is None  # p3 attempt 1


def test_jeb_ac3_the_blockers_survive_a_pause_and_resume_but_not_a_rewind(repo: Path) -> None:
    # JEB-AC3 (JEB-B3), JDG-B12, AC 2: the retry budget is spent on a block of c2, the person answers `retry`
    spec = solo(retry_budget=1)
    ex = standin("claude", steps=[OK_STEP, OK_STEP], judges=[BLOCK_A, BLOCK_B])
    out = go(repo, ex, spec)
    assert out.exit_code is ExitCode.PAUSED, out.message
    ex.steps, ex.judges = [OK_STEP], [PASS_ALL]
    back = resume(spec, "T-1", repo, registry(ex), decision="retry", settings=NO_SLEEP)
    assert back.exit_code is ExitCode.FINISHED, back.message
    held = section(judge_prompts(ex)[-1])
    assert held is not None and "c2: UNMET: beta-flaw" in held and "alpha-flaw" not in held
    # a second thread: the same pause answered with `rewind:` gives the first attempt of the new visit no section
    ex2 =standin("claude", steps=[OK_STEP, OK_STEP], judges=[BLOCK_A, BLOCK_B])
    assert go(repo, ex2, spec, task="T-2").exit_code is ExitCode.PAUSED
    ex2.steps, ex2.judges = [OK_STEP], [PASS_ALL]
    again = resume(spec, "T-2", repo, registry(ex2), decision="rewind:solo", settings=NO_SLEEP)
    assert again.exit_code is ExitCode.FINISHED, again.message
    assert section(judge_prompts(ex2)[-1]) is None


UNREAD = judge("Reviewed.\n```json\n" + json.dumps({
    "criteria": [{"n": 1, "status": "PARTIAL", "evidence": "not opened", "place": "notes.md",
                  "fix": "open notes.md", "unread": True},
                 {"n": 2, "status": "MET", "evidence": "notes.md:1 shows it", "place": "notes.md", "fix": "",
                  "unread": False}],
    "gap": False, "gap_unread": False, "confidence": 0.8, "summary": "open notes.md"}) + "\n```")


def test_jeb_ac1_the_reread_and_the_audit_judge_prompts_hold_the_section_once(repo: Path) -> None:
    # JEB-AC1 (JEB-B1), JDG-B12, AC 2, AC 3: attempt 1 blocks on c1; at attempt 2 the judge marks an unread place, so a
    # re-read follows, and the audit judge grades the same prompt
    # the queue: judge 1, its audit, judge 2, its re-read, its audit
    ex = standin("claude", steps=[OK_STEP, OK_STEP], judges=[BLOCK_A, BLOCK_A, UNREAD, PASS_ALL, PASS_ALL])
    out = go(repo, ex, solo(), flags={"run.audit_rate": 1.0})
    assert out.exit_code is ExitCode.FINISHED, out.message
    kinds = [c.request.kind for c in ex.calls]
    assert kinds.count("judge_reread") == 1
    judged = [c.request.prompt for c in ex.calls if c.request.kind in ("judge", "judge_reread")]
    assert len(judged) == 5  # judge 1, its audit, judge 2, its re-read, its audit
    assert [HEADING in p for p in judged] == [False, False, True, True, True]
    for p in judged[2:]:
        held = section(p)  # checks the heading once and ahead of the criteria
        assert held is not None and "c1: UNMET: alpha-flaw" in held


def test_jeb_ac3_a_block_that_repeats_across_visits_pauses_as_before_and_the_new_visit_has_no_section(repo: Path) -> None:
    # JEB-AC3 (JEB-B2), RBP-B1, JDG-B12, AC 3: `c1` blocks two visits of `review`; the second visit's first judge
    # holds no section (a new visit forgets), and the repeated block still pauses with the same tokens and blockers
    from .test_repeated_block_pause import drive, gates, review_spec, rv
    out, ex = drive(repo, [rv("UNMET", "MET"), rv("UNMET", "MET")], review_spec(retry_budget=2))
    assert out.exit_code is ExitCode.PAUSED and out.payload["reason"] == "block_repeat", out.message
    assert [g["token"] for g in gates(repo)] == ["BACK", "ESCALATE"]
    assert [b["criterion"] for b in out.payload["blockers"]] == ["c1"]
    prompts = judge_prompts(ex)
    assert len(prompts) == 4  # draft, review, draft, review
    assert all(section(p) is None for p in prompts)


def test_jeb_ac3_a_judge_the_usage_limit_ended_reruns_with_the_section(repo: Path) -> None:
    # JEB-AC3 (JEB-B3), JDG-B12, AC 2: attempt 1 blocked on c1; the judge session of attempt 2 is refused
    refused =SessionResult(ok=False, usage_limit=True, usage_limit_resets_at=time.time() + 3600, usage=Usage())
    ex = standin("claude", steps=[OK_STEP, OK_STEP], judges=[BLOCK_A, refused])
    out = go(repo, ex, solo())
    assert out.exit_code is ExitCode.PAUSED, out.message
    ex.judges = [PASS_ALL]
    done = resume(solo(), "T-1", repo, registry(ex), settings=NO_SLEEP)
    assert done.exit_code is ExitCode.FINISHED, done.message
    prompts = judge_prompts(ex)
    assert len(prompts) == 3
    rerun = section(prompts[-1])
    assert rerun is not None and "c1: UNMET: alpha-flaw" in rerun
