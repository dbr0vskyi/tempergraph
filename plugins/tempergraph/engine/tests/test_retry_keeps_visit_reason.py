"""Every attempt of a visit gives the step the reason of the visit and the unit that sent it (PRM-B6, PRM-AC1; task n1 AC 1).

The fixture names no workflow package: `draft`, then `review`, which sends the run back to `draft` with a reason; a
scripted judge fails the first attempts of `draft`'s second visit.
"""

from __future__ import annotations

import dataclasses
from pathlib import Path
from typing import Any

from tempergraph.constants import ExitCode
from tempergraph.contracts import WorkflowSpec
from tempergraph.executors.standins import standin

from .fixtures.workflows import two_step
from tempergraph.run.runner import resume

from .test_run import DRAFT, NO_SLEEP, REVIEW, go, judge, registry, verdict_block

HEADING = "Why this unit runs again"
MET = verdict_block("MET")
DRAFT_BLOCK = verdict_block("UNMET")  # no `defect_in`: the gate retries the step
REVIEW_BACK = verdict_block("UNMET", defect_in="notes")  # the block names the output of `draft`: back to it


def spec() -> WorkflowSpec:
    base = two_step()
    units = dict(base.units)
    units["review"] = dataclasses.replace(
        units["review"], gate=dataclasses.replace(units["review"].gate, loop_budget=3))
    units["draft"] = dataclasses.replace(
        units["draft"], gate=dataclasses.replace(units["draft"].gate, retry_budget=3))
    return dataclasses.replace(base, units=units)


def step_prompts(ex: Any) -> list[str]:
    return [c.request.prompt for c in ex.calls if c.kind == "step"]


def test_prm_ac1_attempts_two_and_three_of_a_revisit_keep_the_reason_and_the_sender(repo: Path) -> None:
    # PRM-B6, PRM-AC1, AC 1: the first attempt of the new visit fails twice, its judge blocks
    ex = standin("claude", steps=[DRAFT, REVIEW, DRAFT, DRAFT, DRAFT, REVIEW],
                 judges=[judge(), judge(REVIEW_BACK), judge(DRAFT_BLOCK), judge(DRAFT_BLOCK), judge(MET), judge(MET)])
    out = go(repo, ex, spec())
    assert out.exit_code is ExitCode.FINISHED, out.message
    prompts = step_prompts(ex)
    assert len(prompts) == 6
    assert HEADING not in prompts[0]  # a first visit holds no section
    for attempt in prompts[2:5]:  # attempts 1, 2 and 3 of the second visit of `draft`
        assert HEADING in attempt and "sent back by `review`" in attempt
    assert HEADING not in prompts[1]  # a unit nothing sent back
    assert prompts[3].count(HEADING) == 1 and prompts[4].count(HEADING) == 1


def test_prm_ac1_an_attempt_after_a_pause_and_resume_keeps_the_reason(repo: Path) -> None:
    # PRM-B6, PRM-AC1, AC 1: the second visit of `draft` spends its retries and pauses; `resume` runs another attempt
    base = spec()
    units = dict(base.units)
    units["draft"] = dataclasses.replace(
        units["draft"], gate=dataclasses.replace(units["draft"].gate, retry_budget=1))
    tight = dataclasses.replace(base, units=units)
    ex = standin("claude", steps=[DRAFT, REVIEW, DRAFT, DRAFT],
                 judges=[judge(), judge(REVIEW_BACK), judge(DRAFT_BLOCK), judge(DRAFT_BLOCK)])
    out = go(repo, ex, tight)
    assert out.exit_code is ExitCode.PAUSED, out.message
    before = len(step_prompts(ex))
    ex.steps, ex.judges = [DRAFT, REVIEW], [judge(MET), judge(MET)]
    back = resume(tight, "T-1", repo, registry(ex), decision="retry", settings=NO_SLEEP)
    assert back.exit_code is ExitCode.FINISHED, back.message
    resumed = step_prompts(ex)[before]
    assert HEADING in resumed and "sent back by `review`" in resumed
