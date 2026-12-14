"""A repeated block on one criterion pauses the run once instead of sending it back (RBP-B1 to RBP-B5; RBP-AC1 to RBP-AC5;
task h2e AC 1).

The fixture names no workflow package: `draft`, then `review` whose gate holds the criteria `c1` and `c2` and sends the
run back to `draft`; a scripted judge answers each visit. A second fixture holds a script unit under `on_fail: back`.
"""

from __future__ import annotations

import dataclasses
from pathlib import Path
from typing import Any

import pytest

from tempergraph.api import Condition, Gate, Judge, Routing, Script, Step, Value, Workflow
from tempergraph.constants import ExitCode
from tempergraph.contracts import WorkflowSpec
from tempergraph.executors.standins import answer, standin
from tempergraph.run.rerun import rerun
from tempergraph.run.runner import resume

from .fixtures.workflows import crit, named, two_step
from .test_gate_back import A_DONE, _state_file, fail, finding, plan, planned_check, script_call  # noqa: F401
from .test_run import DRAFT, NO_SLEEP, REVIEW, go, judge, records, registry, verdict_block

REVIEW_REDO = answer("Looks off\nARTIFACT verdict: redo", session_id="s-review")


def rv(*statuses: str) -> str:
    """A review judge's answer whose blockers name the output of `draft`, so a block goes back to it."""
    return verdict_block(*statuses, defect_in="notes")


MET2 = verdict_block("MET", "MET")


def review_spec(*criteria: Any, **gate: Any) -> WorkflowSpec:
    spec = two_step()
    units = dict(spec.units)
    g = dataclasses.replace(units["review"].gate, criteria=tuple(criteria or (crit("c1"), crit("c2"))),
                            **{"loop_budget": 3, **gate})
    units["review"] = dataclasses.replace(units["review"], gate=g)
    return dataclasses.replace(spec, units=units)


def drive(repo: Path, reviews: list[Any], spec: WorkflowSpec | None = None, *, steps: list[Any] | None = None,
          judges: list[Any] | None = None) -> tuple[Any, Any]:
    """`draft` then `review` once for each scripted review judge, with spare answers after them."""
    n = len(reviews)
    seq_steps = steps if steps is not None else [DRAFT, REVIEW] * n
    seq_judges = judges if judges is not None else [j for r in reviews for j in (judge(), r if not isinstance(r, str)
                                                                                 else judge(r))]
    ex = standin("claude", steps=seq_steps + [DRAFT, REVIEW] * 2, judges=seq_judges + [judge(), judge(MET2)] * 2)
    return go(repo, ex, spec or review_spec()), ex


def gates(repo: Path) -> list[dict[str, Any]]:
    return [r for r in records(repo) if r["kind"] == "gate" and r["unit"] == "review"]


def loops_of_draft(repo: Path) -> list[int]:
    return [r["used"] for r in records(repo) if r["kind"] == "budget" and r["counter"] == "loops:draft"]


def test_rbp_ac1_a_second_block_on_one_criterion_pauses_instead_of_going_back(repo: Path) -> None:
    # RBP-AC1 (RBP-B1)
    out, _ = drive(repo, [rv("UNMET", "MET"), rv("UNMET", "MET")])
    assert out.exit_code is ExitCode.PAUSED, out.message
    assert out.payload["kind"] == "escalation" and out.payload["reason"] == "block_repeat"
    assert [g["token"] for g in gates(repo)] == ["BACK", "ESCALATE"]
    assert loops_of_draft(repo) == [1]  # the pause charged no loop count


def test_rbp_ac1_a_repeat_exits_3_under_stop_not_5(repo: Path) -> None:
    # RBP-AC1 (RBP-B1)
    out, _ = drive(repo, [rv("UNMET", "MET"), rv("UNMET", "MET")], review_spec(on_budget_spent="stop"))
    assert out.exit_code is ExitCode.PAUSED and int(out.exit_code) == 3, out.message
    assert out.payload["reason"] == "block_repeat"


def test_rbp_ac1_a_second_visit_blocked_on_another_criterion_goes_back(repo: Path) -> None:
    # RBP-AC1 (RBP-B1)
    out, _ = drive(repo, [rv("UNMET", "MET"), rv("MET", "UNMET"), MET2])
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert [g["token"] for g in gates(repo)] == ["BACK", "BACK", "PROCEED"]
    assert loops_of_draft(repo) == [1, 2]


def test_rbp_ac2_a_first_visit_that_escalated_does_not_count(repo: Path) -> None:
    # RBP-AC2 (RBP-B2): the first visit ended in an escalation with `c1` listed, not in BACK
    first = verdict_block("UNVERIFIABLE", "MET")
    ex = standin("claude", steps=[DRAFT, REVIEW], judges=[judge(), judge(first)])
    out = go(repo, ex, review_spec())
    assert out.exit_code is ExitCode.PAUSED and out.payload["reason"] != "block_repeat", out.message
    assert [b["criterion"] for b in out.payload["blockers"]] == ["c1"]
    ex.steps, ex.judges = [DRAFT, REVIEW, DRAFT, REVIEW], [judge(), judge(rv("UNMET", "MET")), judge(), judge(MET2)]
    again = resume(review_spec(), "T-1", repo, registry(ex), decision="back:draft", settings=NO_SLEEP)
    assert again.exit_code is ExitCode.FINISHED, again.message
    assert "ESCALATE" not in [g["token"] for g in gates(repo)][1:]


def test_rbp_ac2_a_retry_within_the_retry_budget_retries_and_only_a_visit_ending_back_pauses(repo: Path) -> None:
    # RBP-AC2 (RBP-B2)
    retry_verdict = verdict_block("UNMET", "MET")  # no `defect_in`: the gate retries the step
    out, ex = drive(repo, [], steps=[DRAFT, REVIEW, DRAFT, REVIEW, REVIEW],
                    judges=[judge(), judge(rv("UNMET", "MET")), judge(), judge(retry_verdict), judge(rv("UNMET", "MET"))])
    assert "retry" in [c.request.kind for c in ex.calls]  # the step was retried within the visit
    assert out.exit_code is ExitCode.PAUSED and out.payload["reason"] == "block_repeat", out.message
    assert [g["token"] for g in gates(repo)] == ["BACK", "RETRY", "ESCALATE"]


def script_spec() -> WorkflowSpec:
    units = {
        "a": Step(prompt="Do {request}", tools=["read"], gate=Gate(judge=Judge(stance="V."), criteria=[crit("c-a")])),
        "s": Script(call=script_call, summary="A script unit", gate=Gate(
            check=planned_check, on_fail="back", back_targets=["a"], loop_budget=3,
            criteria=[dataclasses.replace(crit("c1"), mechanical=True)])),
    }
    return named(Workflow(order=["a", "s"], units=units, issue_repository="acme/x",
                          routing=Routing(description="A step and a script unit that goes back")))


def test_rbp_ac2_a_script_unit_under_on_fail_back_pauses_at_its_second_failed_visit(repo: Path) -> None:
    # RBP-AC2 (RBP-B2)
    plan(fail(finding("c1", "first")), fail(finding("c1", "second")))
    ex = standin("claude", steps=[A_DONE, A_DONE, A_DONE], judges=[judge(), judge(), judge()])
    out = go(repo, ex, script_spec())
    assert out.exit_code is ExitCode.PAUSED, out.message
    assert out.payload["kind"] == "escalation" and out.payload["reason"] == "block_repeat"
    assert [r["token"] for r in records(repo) if r["kind"] == "gate" and r["unit"] == "s"] == ["BACK", "ESCALATE"]


def test_rbp_ac3_a_criterion_graded_met_is_forgotten(repo: Path) -> None:
    # RBP-AC3 (RBP-B3)
    out, _ = drive(repo, [rv("UNMET", "MET"), rv("MET", "UNMET"), rv("UNMET", "MET"), MET2])
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert [g["token"] for g in gates(repo)] == ["BACK", "BACK", "BACK", "PROCEED"]


def test_rbp_ac3_a_criterion_not_graded_in_between_is_remembered(repo: Path) -> None:
    # RBP-AC3 (RBP-B3): `c1` applies only while the review's value `verdict` is `redo`
    spec = review_spec(dataclasses.replace(crit("c1"), applies=(Condition(value="verdict", in_=("redo",)),)), crit("c2"))
    ex = standin("claude", steps=[DRAFT, REVIEW_REDO, DRAFT, REVIEW, DRAFT, REVIEW_REDO],
                 judges=[judge(), judge(rv("UNMET", "MET")), judge(), judge(rv("UNMET")), judge(),
                         judge(rv("UNMET", "MET"))])
    out = go(repo, ex, spec)
    assert out.exit_code is ExitCode.PAUSED and out.payload["reason"] == "block_repeat", out.message
    assert [g["token"] for g in gates(repo)] == ["BACK", "BACK", "ESCALATE"]


def test_rbp_ac3_a_criterion_graded_na_is_remembered(repo: Path) -> None:
    # RBP-AC3 (RBP-B3)
    out, _ = drive(repo, [rv("UNMET", "MET"), rv("N/A", "UNMET"), rv("UNMET", "MET")])
    assert out.exit_code is ExitCode.PAUSED and out.payload["reason"] == "block_repeat", out.message
    assert [g["token"] for g in gates(repo)] == ["BACK", "BACK", "ESCALATE"]


def repeated(repo: Path) -> Any:
    out, ex = drive(repo, [rv("UNMET", "MET"), rv("UNMET", "MET")])
    assert out.exit_code is ExitCode.PAUSED and out.payload["reason"] == "block_repeat", out.message
    return ex


@pytest.mark.parametrize("decision, steps, judges", [
    ("back:draft", [DRAFT, REVIEW], [judge(), judge(rv("UNMET", "MET"))]),
    ("retry", [REVIEW], [judge(rv("UNMET", "MET"))]),
    ("rewind:draft", [DRAFT, REVIEW], [judge(), judge(rv("UNMET", "MET"))]),
])
def test_rbp_ac4_a_persons_answer_takes_no_block_away(repo: Path, decision: str, steps: list[Any],
                                                      judges: list[Any]) -> None:
    # RBP-AC4 (RBP-B4)
    ex = repeated(repo)
    ex.steps, ex.judges = list(steps), list(judges)
    out = resume(review_spec(), "T-1", repo, registry(ex), decision=decision, settings=NO_SLEEP)
    assert out.exit_code is ExitCode.PAUSED and out.payload["reason"] == "block_repeat", out.message


def test_rbp_ac4_proceed_takes_no_block_away_from_a_later_return_to_the_unit(repo: Path) -> None:
    # RBP-AC4 (RBP-B4): after `proceed`, a later gate sends the run back past `review`; its memory still holds `c1`
    spec = review_spec()
    units = dict(spec.units)
    units["ship"] = Step(prompt="Ship {notes}", tools=["read"], produces={"shipped": Value(choices=["ok", "redo"])},
                         gate=Gate(judge=Judge(stance="V."), criteria=[crit("c-ship")], back_targets=["draft"],
                                   loop_budget=3))
    spec = dataclasses.replace(spec, units=units, order=("draft", "review", "ship"))
    ship = answer("Shipped\nARTIFACT shipped: ok", session_id="s-ship")
    ex = repeated(repo)
    ex.steps = [ship, DRAFT, REVIEW]
    ex.judges = [judge(rv("UNMET")), judge(), judge(rv("UNMET", "MET"))]
    out = resume(spec, "T-1", repo, registry(ex), decision="proceed", settings=NO_SLEEP)
    assert out.exit_code is ExitCode.PAUSED and out.payload["reason"] == "block_repeat", out.message
    assert [g["token"] for g in records(repo) if g["kind"] == "gate" and g["unit"] == "ship"] == ["BACK"]
    assert [g["token"] for g in records(repo) if g["kind"] == "gate" and g["unit"] == "review"][-1] == "ESCALATE"


def test_rbp_ac4_a_fork_by_rerun_keeps_the_memory_of_its_checkpoint(repo: Path) -> None:
    # RBP-AC4 (RBP-B4)
    ex = repeated(repo)
    ex.steps, ex.judges = [REVIEW], [judge(rv("UNMET", "MET"))]
    out = rerun(review_spec(), "T-1", repo, registry(ex), start_at="review", task_id="T-2", settings=NO_SLEEP)
    assert out.exit_code is ExitCode.PAUSED and out.payload["reason"] == "block_repeat", out.message


def costed(text: str, cost: float | None, sid: str = "j") -> Any:
    if cost is None:
        return answer(text, tools=("Read",), session_id=sid, cost=None, tokens=(None, None))  # type: ignore[arg-type]
    return answer(text, tools=("Read",), session_id=sid, cost=cost)


def test_rbp_ac5_the_payload_gives_each_blocked_visit_with_its_cost_and_the_total(repo: Path) -> None:
    # RBP-AC5 (RBP-B5): visit 1 costs 0.30 + 0.90, visit 2 costs 0.30 + 0.50; the draft's sessions are another unit's
    step = lambda sid, cost: answer("Looks fine\nARTIFACT verdict: ok", session_id=sid, cost=cost)  # noqa: E731
    out, _ = drive(repo, [], steps=[DRAFT, step("r1", 0.3), DRAFT, step("r2", 0.3)],
                   judges=[judge(), costed(rv("UNMET", "MET"), 0.9), judge(), costed(rv("UNMET", "MET"), 0.5)])
    assert out.exit_code is ExitCode.PAUSED and out.payload["reason"] == "block_repeat", out.message
    (entry,) = out.payload["block_repeat"]
    assert entry["criterion"] == "c1"
    assert [v["visit"] for v in entry["visits"]] == [1, 2]
    assert [v["cost"] for v in entry["visits"]] == [pytest.approx(1.2), pytest.approx(0.8)]
    assert entry["cost"] == pytest.approx(2.0) and entry["completeness"] == "complete"


def test_rbp_ac5_only_the_repeating_criteria_are_named_while_blockers_lists_all(repo: Path) -> None:
    # RBP-AC5 (RBP-B5)
    out, _ = drive(repo, [rv("UNMET", "MET"), rv("UNMET", "UNMET")])
    assert out.exit_code is ExitCode.PAUSED and out.payload["reason"] == "block_repeat", out.message
    assert [e["criterion"] for e in out.payload["block_repeat"]] == ["c1"]
    assert [b["criterion"] for b in out.payload["blockers"]] == ["c1", "c2"]


def test_rbp_ac5_a_session_that_reported_no_cost_is_not_zero(repo: Path) -> None:
    # RBP-AC5 (RBP-B5)
    out, _ = drive(repo, [], steps=[DRAFT, REVIEW, DRAFT, REVIEW],
                   judges=[judge(), costed(rv("UNMET", "MET"), None), judge(), costed(rv("UNMET", "MET"), 0.5)])
    (entry,) = out.payload["block_repeat"]
    first, second = entry["visits"]
    assert first["completeness"] == "incomplete" and first["cost"] != 0
    assert second["completeness"] in ("complete", "estimated")
    assert entry["completeness"] == "incomplete"


def cli_doc(repo: Path, *args: str) -> Any:
    from tempergraph.catalog import Catalog

    from .test_cli import cli

    spec = review_spec()
    code, doc, err = cli(repo, None, *args, catalog=Catalog(specs={spec.name: spec}))
    assert code == 0, err
    return doc


def paused_repeat(repo: Path) -> str:
    step = lambda sid, cost: answer("Looks fine\nARTIFACT verdict: ok", session_id=sid, cost=cost)  # noqa: E731
    out, _ = drive(repo, [], steps=[DRAFT, step("r1", 0.3), DRAFT, step("r2", 0.3)],
                   judges=[judge(), costed(rv("UNMET", "MET"), 0.9), judge(), costed(rv("UNMET", "MET"), 0.5)])
    assert out.exit_code is ExitCode.PAUSED and out.payload["reason"] == "block_repeat", out.message
    return f"{review_spec().name}/T-1"


def test_rbp_ac6_why_gives_the_criterion_its_visits_and_their_cost(repo: Path) -> None:
    # RBP-AC6 (RBP-B6)
    tid = paused_repeat(repo)
    pause = cli_doc(repo, "why", tid, "--json")["pause"]
    (entry,) = pause["block_repeat"]
    assert entry["criterion"] == "c1" and entry["visits"] == [1, 2]
    assert entry["cost"] == pytest.approx(2.0)
    text = cli_doc(repo, "why", tid)
    (line,) = [ln for ln in text.splitlines() if "c1" in ln and "visits" in ln]
    assert "1, 2" in line and "2.0" in line


def test_rbp_ac6_a_canary_in_a_criterion_id_reaches_neither_document(repo: Path) -> None:
    # RBP-AC6 (RBP-B6, RBP-B7)
    canary = "sk-ant-CANARY0123456789abcdef"
    spec = review_spec(crit(f"c1-{canary}"), crit("c2"))
    out, _ = drive(repo, [rv("UNMET", "MET"), rv("UNMET", "MET")], spec)
    assert out.exit_code is ExitCode.PAUSED and out.payload["reason"] == "block_repeat", out.message
    from tempergraph.catalog import Catalog

    from .test_cli import cli

    shown: list[str] = []  # what the pause documents say of the repeat: the pause block and the repeat lines
    for args in (("why", f"{spec.name}/T-1"), ("why", f"{spec.name}/T-1", "--json"),
                 ("status", f"{spec.name}/T-1", "--detail", "--json")):
        code, doc, err = cli(repo, None, *args, catalog=Catalog(specs={spec.name: spec}))
        assert code == 0, err
        if isinstance(doc, str):
            shown += [ln for ln in doc.splitlines() if "block repeat" in ln]
        else:
            shown.append(str(doc["pause"]["block_repeat"]))
            shown += [ln for ln in doc["pause"].get("lines", []) if "block repeat" in ln]
    assert len(shown) >= 4 and not [s for s in shown if "CANARY" in s], shown


def test_rbp_ac6_the_detail_holds_the_cost_of_each_visit_and_a_line(repo: Path) -> None:
    # RBP-AC6 (RBP-B7)
    tid = paused_repeat(repo)
    pause = cli_doc(repo, "status", tid, "--detail", "--json")["pause"]
    (entry,) = pause["block_repeat"]
    assert entry["criterion"] == "c1" and [v["visit"] for v in entry["visits"]] == [1, 2]
    assert [v["cost"] for v in entry["visits"]] == [pytest.approx(1.2), pytest.approx(0.8)]
    assert entry["cost"] == pytest.approx(2.0)
    assert [ln for ln in pause["lines"] if ln.startswith("block repeat, c1: visits 1, 2 cost 2.0")]


def test_rbp_ac6_a_pause_of_another_reason_has_no_block_repeat_key(repo: Path) -> None:
    # RBP-AC6 (RBP-B6, RBP-B7)
    from tempergraph.observe import stop_document as std

    model = {"thread_id": "demo/T-1", "workflow": "demo", "state": "paused", "unit": "review",
             "pause": {"kind": "approval", "reason": "approval", "decisions": ["proceed", "stop"]}}
    assert "block_repeat" not in model["pause"] and "block repeat" not in std.to_text(model)
    from .test_detail_pause_block import block as pause_block
    from .test_detail_pause_block import interrupt, payload
    from .test_detail_pause_block import row as status_row

    got = pause_block(interrupt(payload(kind="approval", reason="approval")), status_row({"unit": "review"}))
    assert got is not None and "block_repeat" not in got


def test_rbp_ac6_more_entries_than_the_bound_are_counted() -> None:
    # RBP-AC6 (STD-B21)
    from tempergraph.observe import stop_document as std

    entries = [{"criterion": "c" * 150 + str(i), "visits": [1, 2], "cost": 1.0} for i in range(40)]
    model = {"thread_id": "demo/T-1", "workflow": "demo", "state": "paused", "unit": "draft",
             "pause": {"kind": "escalation", "reason": "block_repeat", "decisions": ["stop"], "block_repeat": entries}}
    fitted = std.fit(model)
    shown = len(fitted["pause"]["block_repeat"])
    assert 0 < shown < 40 and fitted["left_out"]["block_repeat"] == 40 - shown
    assert len(std.to_text(fitted)) <= std.BOUND


def test_rbp_ac5_a_visit_with_no_session_shows_no_figure(repo: Path) -> None:
    # RBP-AC5 (RBP-B5): the script unit ran no session in either visit
    plan(fail(finding("c1", "first")), fail(finding("c1", "second")))
    ex = standin("claude", steps=[A_DONE] * 3, judges=[judge()] * 3)
    out = go(repo, ex, script_spec())
    (entry,) = out.payload["block_repeat"]
    assert [v["visit"] for v in entry["visits"]] == [1, 2]
    for v in entry["visits"]:
        assert v["cost"] is None and v["completeness"] == "incomplete"
