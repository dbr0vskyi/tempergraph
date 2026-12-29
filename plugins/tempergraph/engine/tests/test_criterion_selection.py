"""A judge is shown only the criteria that apply, chosen before it starts (CSL-B1 to CSL-B10; CSL-AC1 to CSL-AC6).

The fixture names no workflow package: a step `triage` that produces `mode`, a switch `mode` and a step `deep` whose
gate holds the criteria under test, a scripted check and a scripted judge.
"""

from __future__ import annotations

import dataclasses
from pathlib import Path
from typing import Any

from tempergraph.api import (
    CheckResult,
    Condition,
    Criterion,
    Gate,
    Judge,
    Routing,
    Step,
    Switch,
    Value,
    Workflow,
)
from tempergraph.constants import ExitCode
from tempergraph.contracts import CheckFinding, WorkflowSpec
from tempergraph.executors.standins import standin
from tempergraph.run.judging import Judgement, derive, parse_judgement, reask_prompt, reread_prompt
from tempergraph.run.runner import start
from tempergraph.run.selection import select

from .fixtures.workflows import crit, named, pick_arm
from .test_routing import NO_SLEEP, PLAIN, mode, recs
from .test_run import judge, registry, verdict_block


def on_arm(cid: str, *arms: str) -> Criterion:
    return dataclasses.replace(crit(cid), applies=(Condition(route="mode", in_=tuple(arms)),))


def deep_check(ctx: Any) -> CheckResult:
    return CheckResult(result="PASS", evidence="ok", findings=[
        CheckFinding(status="pass", criterion="c-m"), CheckFinding(status="n_a", criterion="c-na", message="none here")])


def mech(cid: str) -> Criterion:
    return dataclasses.replace(crit(cid), mechanical=True)


def fixture(*criteria: Criterion, check: Any = deep_check) -> WorkflowSpec:
    units = {
        "triage": Step(prompt="Triage {request}", tools=["read"], produces={"mode": Value(choices=["full", "light"])},
                       gate=Gate(judge=Judge(stance="Verify."), criteria=[crit("c0")])),
        "mode": Switch(predicate=pick_arm, arms={"full": "deep", "light": "deep"}, default="full"),
        "deep": Step(prompt="Deep work", tools=["read"],
                     gate=Gate(check=check, judge=Judge(stance="Verify."), criteria=list(criteria))),
    }
    return named(Workflow(order=["triage", "mode", "deep"], units=units, issue_repository="acme/x",
                          routing=Routing(description="Criteria that apply on one arm")))


def run(repo: Path, spec: WorkflowSpec, arm: str, deep_judges: list[Any], task: str = "S-1") -> tuple[Any, Any]:
    ex = standin("claude", steps=[mode(arm), PLAIN], judges=[judge(), *deep_judges])
    out = start(spec, task, {"request": "x"}, repo, registry(ex), NO_SLEEP)
    return out, ex


def deep_prompts(ex: Any) -> list[str]:
    return [c.request.prompt for c in ex.calls if c.kind.startswith("judge")][1:]


def record(repo: Path, task: str = "S-1") -> dict[str, Any]:
    return [r for r in recs(repo, "judgement", task) if r["unit"] == "deep"][-1]


def listed(prompt: str, cid: str) -> bool:
    return f"[{cid}]" in prompt.split("## Criteria", 1)[1]


STATE = {"route": {"a": {"pick": {"arm": " X "}}}, "values": {"s": {"k": "Docs "}}, "facts": {"u": {"kind": "docs"}}}


def gate_of(*criteria: Criterion) -> Any:
    return Gate(judge=Judge(stance="V."), criteria=list(criteria))


def cond(**kw: Any) -> Condition:
    return Condition(**kw)


def test_csl_ac1_a_condition_reads_the_recorded_text_trimmed_and_lower_cased() -> None:  # CSL-AC1 (CSL-B1, CSL-B2)
    def selected(*conds: Condition, check: CheckResult | None = None, state: Any = STATE) -> bool:
        c = dataclasses.replace(crit("k"), applies=tuple(conds))
        return bool(select(gate_of(c), state, "u", check).selected)

    assert selected(cond(route="a", in_=("x",)))
    assert selected(cond(value="k", in_=("DOCS", "other")))
    assert selected(cond(fact="u.kind", in_=(" Docs",)))
    assert not selected(cond(route="a", in_=("y",)))
    assert not selected(cond(value="k", in_=("code",)))
    assert not selected(cond(fact="u.kind", in_=("code",)))
    assert selected(cond(fact="u.kind", in_=("code",)), check=CheckResult(result="PASS", facts={"kind": "code"}))


def test_csl_ac1_every_condition_must_hold_and_none_always_applies() -> None:  # CSL-AC1 (CSL-B3)
    both = (cond(route="a", in_=("x",)), cond(value="k", in_=("docs",)))
    one = (cond(route="a", in_=("x",)), cond(value="k", in_=("code",)))
    plain = crit("p")
    got = select(gate_of(dataclasses.replace(crit("both"), applies=both), dataclasses.replace(crit("one"), applies=one),
                         plain), STATE, "u")
    assert [c.id for c in got.selected] == ["both", "p"]
    assert got.not_selected == {"one": {"value": "k", "in": ["code"]}}


def test_csl_ac2_each_arm_shows_its_judge_its_own_criteria(repo: Path) -> None:  # CSL-AC2 (CSL-B4); AC 2
    spec = fixture(on_arm("c-full", "full"), on_arm("c-light", "light"), crit("c-any"), mech("c-m"))
    out, ex = run(repo, spec, "full", [judge(verdict_block("MET", "MET"))], "S-full")
    assert out.exit_code is ExitCode.FINISHED, out.message
    (prompt,) = deep_prompts(ex)
    assert listed(prompt, "c-full") and listed(prompt, "c-any")
    assert not listed(prompt, "c-light") and not listed(prompt, "c-m")
    out, ex = run(repo, spec, "light", [judge(verdict_block("MET", "MET"))], "S-light")
    assert out.exit_code is ExitCode.FINISHED, out.message
    (prompt,) = deep_prompts(ex)
    assert listed(prompt, "c-light") and listed(prompt, "c-any")
    assert not listed(prompt, "c-full") and not listed(prompt, "c-m")


def test_csl_ac3_a_decided_criterion_keeps_its_status_with_no_number(repo: Path) -> None:  # CSL-AC3 (CSL-B5)
    spec = fixture(mech("c-m"), mech("c-na"), crit("c-j"))
    out, ex = run(repo, spec, "full", [judge(verdict_block("MET"))])
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert record(repo)["statuses"] == [{"id": "c-m", "status": "MET"}, {"id": "c-na", "status": "N/A"},
                                        {"n": 1, "id": "c-j", "status": "MET"}]
    (prompt,) = deep_prompts(ex)
    assert listed(prompt, "c-j") and not listed(prompt, "c-m") and not listed(prompt, "c-na")


def test_csl_ac4_a_criterion_left_out_is_neither_passed_nor_failed(repo: Path) -> None:  # CSL-AC4 (CSL-B6); AC 3
    spec = fixture(on_arm("c-full", "full"), crit("c-any"))
    out, ex = run(repo, spec, "light", [judge(verdict_block("MET"))])
    assert out.exit_code is ExitCode.FINISHED, out.message
    rec = record(repo)
    assert rec["blockers"] == [] and [s["id"] for s in rec["statuses"]] == ["c-any"]
    assert "c-full" not in str(rec["statuses"])


def test_csl_ac4_an_unmet_shown_blocker_alone_gives_retry() -> None:  # CSL-AC4 (CSL-B6); AC 3
    g = dataclasses.replace(gate_of(), criteria=(crit("c-any"),))  # `c-full` was left out by the selection
    got = parse_judgement(verdict_block("UNMET"), g)
    res = derive(got, g, None)
    assert str(res.verdict) == "RETRY" and [b["criterion"] for b in res.blockers] == ["c-any"]
    warn = dataclasses.replace(g, criteria=(crit("c-any"), crit("c-w", severity="warning")))
    res = derive(parse_judgement(verdict_block("MET", "UNMET"), warn), warn, None)
    assert [n for n in res.notes if "c-w" in n]  # a shown warning is a note; one left out has none


def test_csl_ac5_the_record_lists_what_was_left_out_and_what_could_not_be_evaluated(repo: Path) -> None:  # CSL-AC5; AC 4
    never = dataclasses.replace(crit("c-open"), applies=(Condition(fact="triage.size", in_=("x",)),
                                                           Condition(route="mode", in_=("full",))))
    spec = fixture(on_arm("c-full", "full"), never, crit("c-any"))
    out, ex = run(repo, spec, "light", [judge(verdict_block("MET", "MET"))])  # `never` is selected, shown
    assert out.exit_code is ExitCode.FINISHED, out.message
    rec = record(repo)
    assert rec["not_selected"] == {"c-full": {"route": "mode", "in": ["full"]}}
    assert rec["unevaluated"] == {"c-open": {"fact": "triage.size", "in": ["x"]}}
    out, ex = run(repo, fixture(crit("c-any")), "full", [judge(verdict_block("MET"))], "S-all")
    rec = record(repo, "S-all")
    assert "not_selected" not in rec and "unevaluated" not in rec


def test_csl_ac5_a_recorded_empty_fact_is_evaluated_and_an_item_keyed_fact_is_missing() -> None:  # CSL-AC5 (CSL-B8)
    empty = {"facts": {"u": {"kind": ""}}}
    c = dataclasses.replace(crit("k"), applies=(Condition(fact="u.kind", in_=("docs",)),))
    got = select(gate_of(c), empty, "u")
    assert not got.selected and got.not_selected and not got.unevaluated
    mapped = {"facts": {"u": {"kind[i1]": "docs"}}}
    got = select(gate_of(c), mapped, "u")
    assert [x.id for x in got.selected] == ["k"] and got.unevaluated == {"k": {"fact": "u.kind", "in": ["docs"]}}
    c2 = dataclasses.replace(crit("k2"), applies=(Condition(route="a", in_=("y",)), Condition(value="v", in_=("z",))))
    got = select(gate_of(c2), STATE, "u")  # one condition fails, the other has no value: selected, unevaluated
    assert [x.id for x in got.selected] == ["k2"] and list(got.unevaluated) == ["k2"] and not got.not_selected


def test_csl_ac6_one_set_serves_the_prompt_the_reask_and_the_answer(repo: Path) -> None:  # CSL-AC6 (CSL-B9); AC 4
    spec = fixture(on_arm("c-full", "full"), crit("c-any"))
    out, ex = run(repo, spec, "light", [judge("no block here"), judge(verdict_block("MET"))])
    assert out.exit_code is ExitCode.FINISHED, out.message
    first, again = deep_prompts(ex)
    assert "1. [c-any]" in first and "1. [c-any]" in again and "c-full" not in again
    assert record(repo)["statuses"] == [{"n": 1, "id": "c-any", "status": "MET"}]


def maybe_check(ctx: Any) -> CheckResult:
    return CheckResult(result="MAYBE", evidence="e", findings=[
        CheckFinding(status="maybe", criterion="c-full", message="log unreadable", place="a.log")])


def maybe_env_check(ctx: Any) -> CheckResult:
    return CheckResult(result="MAYBE", evidence="e", environmental=True, findings=[
        CheckFinding(status="maybe", criterion="c-full", message="log unreadable", place="a.log")])


def maybe_fixture(check: Any) -> WorkflowSpec:
    return fixture(on_arm("c-full", "full"), crit("c-any"), check=check)


def test_csl_ac8_a_maybe_finding_on_a_criterion_not_selected_goes_to_a_person(repo: Path) -> None:  # CSL-AC8 (CSL-B11); AC 2
    out, ex = run(repo, maybe_fixture(maybe_check), "light", [judge(verdict_block("MET"))])
    assert out.exit_code is ExitCode.PAUSED, out.message
    assert out.payload["kind"] == "escalation" and out.payload["reason"] == "not_decided"
    (b,) = out.payload["blockers"]
    assert b["criterion"] == "c-full" and b["place"] == "a.log"
    assert b["problem"].startswith("log unreadable") and "not selected" in b["problem"]
    assert deep_prompts(ex) == []  # no judge session on the deep unit


def test_csl_ac8_a_maybe_finding_on_a_selected_criterion_reaches_the_judge(repo: Path) -> None:  # CSL-AC8 (CSL-B11)
    out, ex = run(repo, maybe_fixture(maybe_check), "full", [judge(verdict_block("MET", "MET"))], "S-sel")
    assert out.exit_code is ExitCode.FINISHED, out.message
    (prompt,) = deep_prompts(ex)
    assert "log unreadable" in prompt


def test_csl_ac8_an_environmental_result_still_pauses_environmental(repo: Path) -> None:  # CSL-AC8 (NDC-B2)
    out, ex = run(repo, maybe_fixture(maybe_env_check), "light", [judge(verdict_block("MET"))], "S-env")
    assert out.exit_code is ExitCode.PAUSED, out.message
    assert out.payload["reason"] == "environmental" and deep_prompts(ex) == []


def pass_and_maybe_check(ctx: Any) -> CheckResult:
    return CheckResult(result="PASS", evidence="ok", findings=[
        CheckFinding(status="pass", criterion="c-m"), CheckFinding(status="maybe", criterion="c-m", message="unsure")])


def test_csl_ac2_a_mechanical_criterion_with_a_maybe_finding_is_still_graded(repo: Path) -> None:  # CSL-AC2 (CHK-B2); AC 2
    spec = fixture(mech("c-m"), crit("c-any"), check=pass_and_maybe_check)
    out, ex = run(repo, spec, "full", [judge(verdict_block("MET", "MET"))], "S-pm")
    assert out.exit_code is ExitCode.FINISHED, out.message
    (prompt,) = deep_prompts(ex)
    assert listed(prompt, "c-m") and listed(prompt, "c-any")
    assert {"id": "c-m", "status": "MET"} not in record(repo, "S-pm")["statuses"]
    got = select(gate_of(mech("c-m")), {}, "deep", CheckResult(result="PASS", findings=[
        CheckFinding(status="maybe", criterion="c-m"), CheckFinding(status="pass", criterion="c-m")]))
    assert got.decided == () and [c.id for c in got.selected] == ["c-m"]


def on_executor(name: str, *criteria: Criterion) -> WorkflowSpec:
    units = {
        "triage": Step(prompt="Triage {request}", tools=["read"], executor=name,
                       produces={"mode": Value(choices=["full", "light"])},
                       gate=Gate(judge=Judge(stance="Verify.", executor=name), criteria=[crit("c0")])),
        "mode": Switch(predicate=pick_arm, arms={"full": "deep", "light": "deep"}, default="full"),
        "deep": Step(prompt="Deep work", tools=["read"], executor=name,
                     gate=Gate(check=deep_check, judge=Judge(stance="Verify.", executor=name),
                               criteria=list(criteria))),
    }
    return named(Workflow(order=["triage", "mode", "deep"], units=units, issue_repository="acme/x",
                          routing=Routing(description="Criteria that apply on one arm")))


def listed_ids(prompt: str) -> list[str]:
    import re

    return re.findall(r"^\d+\. \[([^\]]+)\]", prompt.split("## Criteria", 1)[1], flags=re.M)


def test_csl_ac7_the_same_criteria_on_two_executors_and_after_a_usage_limit_resume(repo: Path) -> None:  # CSL-AC7; AC 4
    from tempergraph.contracts import SessionResult, Usage
    from tempergraph.run.runner import resume

    shown: dict[str, list[str]] = {}
    for name in ("claude", "agent-sdk"):
        # a worktree run: the judge's working folder holds no state root, so an executor that cannot deny is accepted
        spec = dataclasses.replace(
            on_executor(name, on_arm("c-full", "full"), on_arm("c-light", "light"), crit("c-any"), mech("c-m")),
            workspace="worktree")
        ex = standin(name, steps=[mode("light"), PLAIN], judges=[judge(), judge(verdict_block("MET", "MET"))])
        out = start(spec, f"S-{name}", {"request": "x"}, repo, registry(ex), NO_SLEEP)
        assert out.exit_code is ExitCode.FINISHED, out.message
        shown[name] = listed_ids(deep_prompts(ex)[0])
    assert shown["claude"] == ["c-light", "c-any"] == shown["agent-sdk"]

    import time

    spec = fixture(on_arm("c-full", "full"), on_arm("c-light", "light"), crit("c-any"))
    refused = SessionResult(ok=False, usage_limit=True, usage_limit_resets_at=time.time() + 3600, usage=Usage())
    ex = standin("claude", steps=[mode("light"), PLAIN], judges=[judge(), refused, judge(verdict_block("MET", "MET"))])
    out = start(spec, "S-limit", {"request": "x"}, repo, registry(ex), NO_SLEEP)
    assert out.exit_code is ExitCode.PAUSED, out.message
    out = resume(spec, "S-limit", repo, registry(ex), settings=NO_SLEEP)
    assert out.exit_code is ExitCode.FINISHED, out.message
    first, second = deep_prompts(ex)
    assert listed_ids(first) == listed_ids(second) == ["c-light", "c-any"]


def by_judge(cid: str, *arms: str) -> Criterion:
    return dataclasses.replace(on_arm(cid, *arms), verified_by="judge")  # the shape an `outcome.json` criterion has


def signed(cid: str) -> Criterion:
    return Criterion(id=cid, text="A person signs this", check_method="Ask", verified_by="person")


def unverified(cid: str) -> Criterion:
    return Criterion(id=cid, text="Nobody verifies this", verified_by="none", verifier={"reason": "no way to tell"})


def test_csl_ac2_criteria_that_declare_verified_by_are_selected_like_the_rest(repo: Path) -> None:  # CSL-AC2, CSL-AC5 (CSL-B4, CSL-B7); AC 2
    spec = fixture(by_judge("c-full", "full"), by_judge("c-light", "light"), signed("c-p"), unverified("c-n"),
                   crit("c-any"))
    out, ex = run(repo, spec, "light", [judge(verdict_block("MET", "MET"))], "S-vb")
    assert out.exit_code is ExitCode.FINISHED, out.message
    (prompt,) = deep_prompts(ex)
    assert listed_ids(prompt) == ["c-light", "c-any"]  # a criterion a person signs or nobody verifies is never shown
    rec = record(repo, "S-vb")
    assert rec["not_selected"] == {"c-full": {"route": "mode", "in": ["full"]}}  # nor listed as left out
    assert "unevaluated" not in rec
    assert [s["id"] for s in rec["statuses"]] == ["c-light", "c-any"]


def person_maybe_check(ctx: Any) -> CheckResult:
    return CheckResult(result="MAYBE", evidence="e", findings=[
        CheckFinding(status="maybe", criterion="c-p", message="cannot tell", place="a.log")])


def test_csl_ac8_a_judge_criterion_that_declares_verified_by_and_was_not_selected_goes_to_a_person(repo: Path) -> None:  # CSL-AC8 (CSL-B11); AC 2
    spec = fixture(by_judge("c-full", "full"), crit("c-any"), check=maybe_check)
    out, ex = run(repo, spec, "light", [judge(verdict_block("MET"))], "S-vj")
    assert out.exit_code is ExitCode.PAUSED, out.message
    assert out.payload["reason"] == "not_decided" and deep_prompts(ex) == []
    (b,) = out.payload["blockers"]
    assert b["criterion"] == "c-full" and "not selected" in b["problem"]


def test_csl_ac8_a_maybe_finding_on_a_criterion_a_person_signs_is_not_called_not_selected(repo: Path) -> None:  # CSL-AC8 (NDC-B5); AC 2
    spec = fixture(by_judge("c-full", "full"), signed("c-p"), crit("c-any"), check=person_maybe_check)
    out, ex = run(repo, spec, "light", [judge(verdict_block("MET"))], "S-pp")
    assert out.exit_code is ExitCode.PAUSED, out.message
    assert out.payload["reason"] == "not_decided" and deep_prompts(ex) == []  # a person decides it, as before
    (b,) = out.payload["blockers"]
    assert b["criterion"] == "c-p" and b["problem"] == "cannot tell"  # it was never one the judge could select


def test_csl_ac6_the_answer_and_the_reread_use_the_numbers_the_judge_saw() -> None:  # CSL-AC6 (CSL-B9)
    g = dataclasses.replace(gate_of(), criteria=(crit("c-any"), crit("c-two")))  # the first declared one was left out
    got = parse_judgement(verdict_block("UNMET", "MET"), g)
    assert derive(got, g, None).blockers[0]["criterion"] == "c-any"
    assert "1. [c-any]" in reask_prompt("x", g) and "2. [c-two]" in reask_prompt("x", g)
    assert isinstance(got, Judgement)
    text = reread_prompt("first", got, [1], g)
    assert "- 1. [c-any]" in text


def _judge_block(doc: dict[str, Any], unit: str) -> dict[str, Any]:
    (u,) = [x for x in doc["units"] if x["name"] == unit]
    return [a for v in u["visits"] for a in v["attempts"]][-1]["judge"]


def test_rdd_ac22_a_gate_whose_every_criterion_was_left_out_says_so_in_the_detail(repo: Path) -> None:  # RDD-AC22 (RDD-B31); AC 3
    from tempergraph.observe.detail import detail
    from tempergraph.store.layout import state_root_path

    spec = fixture(on_arm("c-full", "full"))  # the only criterion: on the other arm the judge is shown none
    out, ex = run(repo, spec, "light", [judge(verdict_block())], "S-none")
    assert out.exit_code is ExitCode.FINISHED, out.message  # a criterion left out neither passes nor blocks (CSL-B6)
    rec = record(repo, "S-none")
    assert rec["statuses"] == [] and rec["not_selected"] == {"c-full": {"route": "mode", "in": ["full"]}}
    doc = detail(state_root_path(repo), spec, "demo/S-none")
    assert doc is not None
    block = _judge_block(doc, "deep")
    assert block["total"] == 0 and block["not_selected"] == {"c-full": {"route": "mode", "in": ["full"]}}
    run(repo, fixture(crit("c-any")), "full", [judge(verdict_block("MET"))], "S-all")
    whole = detail(state_root_path(repo), fixture(crit("c-any")), "demo/S-all")
    assert whole is not None and "not_selected" not in _judge_block(whole, "deep")
