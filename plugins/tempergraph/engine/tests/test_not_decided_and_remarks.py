"""A check that does not decide, a judge's remarks, and a block's place and owner (HUM-B27, JDG-B29, JDG-B30, HUM-B27).

Every test drives an engine fixture workflow through `start` and `resume` with a scripted check and judge.
"""

from __future__ import annotations

import dataclasses
import json
from pathlib import Path
from typing import Any

from tempergraph.api import Gate, Script, callable_ref
from tempergraph.constants import ExitCode
from tempergraph.contracts import CheckFinding, CheckResult
from tempergraph.executors.standins import standin
from tempergraph.run.runner import resume

from .fixtures.workflows import two_step
from .test_run import DRAFT, NO_SLEEP, REVIEW, go, judge, records, registry

REASON = "the command ended before it ran anything"


def undecided(ctx: Any) -> CheckResult:
    return CheckResult(result="MAYBE", evidence="e", findings=[CheckFinding(status="maybe", criterion="c-file",
                                                                         message=REASON)])


def passing(ctx: Any) -> CheckResult:
    return CheckResult(result="PASS", evidence="ok")


def never_ran(ctx: Any) -> CheckResult:
    res = undecided(ctx)
    res.environmental = True
    return res


def passing_judge(extra: dict[str, Any] | None = None, status: str = "MET", **row: Any) -> str:
    body = {"criteria": [{"n": 1, "status": status, "evidence": "notes.md:1", **row}], "confidence": 0.9,
            "summary": "s", **(extra or {})}
    return "ok\n```json\n" + json.dumps(body) + "\n```"


def test_chk_b27_a_not_decided_check_with_a_judge_goes_to_the_judge_with_its_reason(repo: Path) -> None:
    spec = _spec_with(undecided, judged=True)
    ex = standin("claude", steps=[DRAFT, REVIEW], judges=[judge(passing_judge()), judge()])
    out = go(repo, ex, spec)
    assert out.exit_code is ExitCode.FINISHED
    judge_call = next(c for c in ex.calls if c.request.kind == "judge")
    assert "did not decide" in judge_call.request.prompt and REASON in judge_call.request.prompt
    check = next(r for r in records(repo) if r["kind"] == "check")
    assert check["not_decided"] == REASON
    j = next(r for r in records(repo) if r["kind"] == "judgement")
    assert j["statuses"][0]["status"] == "MET"


def _spec_with(check: Any, judged: bool) -> Any:
    spec = two_step()
    units = dict(spec.units)
    gate = units["draft"].gate
    units["draft"] = dataclasses.replace(units["draft"], gate=dataclasses.replace(
        gate, check=callable_ref(check), **({} if judged else {"judge": None})))
    return dataclasses.replace(spec, units=units)


def write_notes(ctx: Any) -> dict[str, str]:
    (ctx.workdir / "notes.md").write_text("notes\n")
    return {"notes": "notes.md"}


def test_chk_b27_hum_b27_a_not_decided_check_with_no_judge_asks_a_person_and_spends_no_retry(repo: Path) -> None:
    base = two_step()
    units = {"draft": Script(call=write_notes, produces={"notes": "file"}, gate=Gate(check=undecided)),
             "review": base.units["review"]}
    spec = dataclasses.replace(base, order=["draft", "review"], units=units)
    ex = standin("claude", steps=[], judges=[])
    out = go(repo, ex, spec)
    assert out.exit_code is ExitCode.PAUSED
    assert out.payload["reason"] == "not_decided"
    assert next(r for r in records(repo) if r["kind"] == "check")["not_decided"] == REASON
    ex.steps, ex.judges = [REVIEW], [judge()]
    assert resume(spec, "T-1", repo, registry(ex), decision="proceed", settings=NO_SLEEP).exit_code \
        is ExitCode.FINISHED


def test_chk_b27_a_not_decided_check_whose_command_never_finished_takes_the_environmental_route(repo: Path) -> None:
    ex = standin("claude", steps=[DRAFT], judges=[])
    out = go(repo, ex, _spec_with(never_ran, judged=True))
    assert out.exit_code is ExitCode.PAUSED and out.payload["reason"] == "environmental"
    assert [c.request.kind for c in ex.calls] == ["step"]


def test_jdg_b29_a_remark_never_blocks_and_reaches_the_next_unit_as_a_note(repo: Path) -> None:
    ex = standin("claude", steps=[DRAFT, REVIEW],
                 judges=[judge(passing_judge({"remarks": ["Optionally shorten the intro"]})), judge()])
    out = go(repo, ex, _spec_with(passing, judged=True))
    assert out.exit_code is ExitCode.FINISHED
    assert "Optionally shorten the intro" in [c for c in ex.calls if c.request.kind == "step"][1].request.prompt


def test_jdg_b30_a_block_with_an_unknown_owner_does_not_retry_the_step(repo: Path) -> None:
    text = passing_judge(status="PARTIAL", place="", owner="unknown", fix="open notes.md")
    ex = standin("claude", steps=[DRAFT], judges=[judge(text)] * 3)
    out = go(repo, ex, _spec_with(passing, judged=True))
    assert out.exit_code is ExitCode.PAUSED
    assert "retry" not in [c.request.kind for c in ex.calls]
    assert next(r for r in records(repo) if r["kind"] == "pause")


def test_jdg_b30_a_block_owned_by_the_criterion_asks_a_person(repo: Path) -> None:
    text = passing_judge(status="UNMET", place="notes.md", owner="criterion", fix="change the criterion")
    ex = standin("claude", steps=[DRAFT], judges=[judge(text)])
    out = go(repo, ex, _spec_with(passing, judged=True))
    assert out.exit_code is ExitCode.PAUSED and out.payload["reason"] == "criterion_defect"
    assert [c.request.kind for c in ex.calls] == ["step", "judge"]
