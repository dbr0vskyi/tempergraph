"""The limits section of a step prompt (PRM-B16, PRM-AC12)."""

from __future__ import annotations

import contextlib
from pathlib import Path
from typing import Any

from tempergraph.api import Gate, Judge, Routing, Step, Workflow
from tempergraph.contracts import SessionOptions
from tempergraph.executors.capabilities import DECLARED
from tempergraph.render.prompt import AttemptContext, AttemptLimits, render_step
from tempergraph.run.runner import start

from .fixtures.workflows import crit, named, two_step
from .test_run import registry
from .test_self_check import NO_SLEEP, Previewing, plan_check, wf

DRAFT = two_step().units["draft"]


def render(limits: AttemptLimits | None, self_check: str = "") -> str:
    ctx = AttemptContext(template="Write {request}", fields={"request": "x"}, limits=limits, self_check=self_check)
    return render_step("draft", DRAFT, ctx, DECLARED["claude"]).text


def section(text: str) -> str:
    return text.split("## Limits of this attempt\n", 1)[1].split("\n\n", 1)[0]


def test_every_set_limit_is_one_line_with_its_unit() -> None:  # PRM-AC12, PRM-B16
    text = section(render(AttemptLimits(timeout_s=900, idle_s=120, turn_cap=40, cost_cap_usd=2.5,
                                        command_limit_s=30), self_check="tempergraph self-check t"))
    lines = [ln for ln in text.splitlines() if ln.startswith("- ")]
    assert len(lines) == 5
    for needle in ("900 seconds", "120 seconds", "40 turns", "2.5 USD", "30 seconds"):
        assert sum(needle in ln for ln in lines) == 1
    assert "backstops" in text and "nothing here lowers them" in text
    assert "left to the gate" in lines[-1] and "ended" in lines[-1]


def test_an_unset_limit_is_not_mentioned_and_nothing_set_gives_no_section() -> None:  # PRM-AC12, PRM-B16
    text = section(render(AttemptLimits(timeout_s=600)))
    assert "600 seconds" in text and "turns" not in text and "USD" not in text and "no output" not in text
    for empty in (None, AttemptLimits()):
        assert "Limits of this attempt" not in render(empty)
    # the command limit is stated only for a step that runs the check preview
    assert "gate gives" not in render(AttemptLimits(timeout_s=600, command_limit_s=30))


def test_the_section_is_the_same_on_every_executor_and_names_no_workflow() -> None:  # PRM-AC12, PRM-B14
    limits = AttemptLimits(timeout_s=600, turn_cap=5)
    ctx = AttemptContext(template="x", fields={}, limits=limits)
    seen = {render_step("draft", DRAFT, ctx, caps).text.split("## Limits of this attempt\n", 1)[1].split("\n\n", 1)[0]
            for caps in DECLARED.values()}
    assert len(seen) == 1 and "draft" not in seen.pop().lower()


def _gate_wf(check_timeout_s: int, **step: Any) -> Any:
    units = {"expand": Step(prompt="Expand the plan for {request}", tools=["read", "write"], self_check=True, **step,
                            gate=Gate(check=plan_check, check_timeout_s=check_timeout_s, judge=Judge(stance="V."),
                                      criteria=[crit("c1")]))}
    return named(Workflow(order=["expand"], units=units, issue_repository="acme/x",
                          routing=Routing(description="Expand a plan")))


def _prompt(repo: Path, spec: Any) -> str:
    ex = Previewing(repo, calls=0)
    (repo / ".gitignore").write_text("plan.md\n")
    with contextlib.suppress(ValueError):
        start(spec, "S-1", {"request": "x"}, repo, registry(ex), NO_SLEEP)
    assert ex.request is not None
    return ex.request.prompt


def test_a_run_with_a_two_second_command_limit_shows_it(repo: Path) -> None:  # PRM-AC12, PRM-B16, CLIM-B7
    prompt = _prompt(repo, _gate_wf(2, timeout_s=300, idle_s=45,
                                    session_options=SessionOptions(turn_cap=7, cost_cap_usd=1.5)))
    text = section(prompt)
    for needle in ("300 seconds", "45 seconds", "7 turns", "1.5 USD", "2 seconds in all"):
        assert needle in text
    assert prompt.index("## Tools for this step") < prompt.index("## Limits of this attempt")


def test_a_run_with_no_caps_and_no_preview_has_only_the_session_limit(repo: Path) -> None:  # PRM-AC12
    prompt = _prompt(repo, wf(self_check=False))
    text = section(prompt)
    assert "600 seconds" in text and "turns" not in text and "USD" not in text and "gate gives" not in text
