"""A criterion's conditions: declared, read and validated (CON-B18 to CON-B21, CON-AC12, CON-AC13)."""

from __future__ import annotations

import copy
import dataclasses
from typing import Any

import pytest

from tempergraph.api import Condition, Criterion
from tempergraph.contracts import OutcomeSpec, WorkflowSpec
from tempergraph.executors.capabilities import CLAUDE
from tempergraph.model.validate import errors, validate
from tempergraph.run.outcome import check_against, gate_criteria, parse_outcome

from .fixtures.workflows import single_route, switched
from .test_outcome import MINIMAL

CLAUDE_ONLY = {"claude": CLAUDE}


def _with(spec: WorkflowSpec, unit: str, c: Criterion) -> WorkflowSpec:
    u = spec.units[unit]
    gate = dataclasses.replace(u.gate, criteria=(c,))
    return dataclasses.replace(spec, units={**spec.units, unit: dataclasses.replace(u, gate=gate)})


def _cond(*conds: Condition, **fields: Any) -> WorkflowSpec:
    c = Criterion(**{"id": "k", "text": "Good", "check_method": "read", "applies": tuple(conds), **fields})
    return _with(switched(), "deep", c)


def _invalid(spec: WorkflowSpec) -> list[str]:
    return [f.message for f in errors(validate(spec, CLAUDE_ONLY)) if f.code == "criterion-invalid"]


def test_con_ac12_criterion_declares_one_condition_of_each_source() -> None:  # CON-AC12; AC 1
    c = Criterion(id="x", text="Good", applies=(
        Condition(route="mode", in_=("full",)), Condition(value="mode", in_=("light",)),
        Condition(fact="triage.size", in_=("big", "huge"))))
    assert [(k.route, k.value, k.fact) for k in c.applies] == [("mode", None, None), (None, "mode", None),
                                                                 (None, None, "triage.size")]
    assert c.applies[2].in_ == ("big", "huge")


def test_con_ac12_criterion_with_none_holds_none() -> None:
    assert Criterion(id="x", text="Good").applies == ()


def test_con_ac13_good_conditions_are_accepted() -> None:  # CON-AC13; AC 1
    spec = _cond(Condition(route="mode", in_=("full",)), Condition(value="mode", in_=("full",)),
                 Condition(fact="triage.size", in_=("big",)))
    assert _invalid(spec) == []
    routed = _with(single_route(), "b", Criterion(id="k", text="Good", check_method="read",
                                                  applies=(Condition(route="r", in_=("b",)),)))
    assert _invalid(routed) == []


@pytest.mark.parametrize("cond", [
    Condition(route="mode", value="mode", in_=("full",)),  # two sources
    Condition(in_=("full",)),  # no source
    Condition(route="mode", in_=()),  # empty in
    Condition(route="triage", in_=("full",)),  # a unit with no route and no switch
    Condition(route="mode", in_=("nowhere",)),  # not an arm
    Condition(route="ghost", in_=("full",)),  # no such unit
    Condition(value="nokey", in_=("x",)),  # no unit produces it
    Condition(fact="ghost.size", in_=("x",)),  # unit the workflow lacks
])
def test_con_ac13_malformed_or_unknown_condition_is_refused(cond: Condition) -> None:  # CON-AC13; AC 1
    assert _invalid(_cond(cond))


def test_con_ac13_route_target_not_listed_is_refused() -> None:
    spec = _with(single_route(), "b", Criterion(id="k", text="Good", check_method="read",
                                                applies=(Condition(route="r", in_=("zzz",)),)))
    assert _invalid(spec)


def test_con_ac13_condition_on_a_criterion_no_judge_grades_is_refused() -> None:
    ok = Condition(route="mode", in_=("full",))
    assert _invalid(_cond(ok, id=None))
    assert _invalid(_cond(ok, mechanical=True))
    assert _invalid(_cond(ok)) == []


@pytest.mark.parametrize("by", ["person", "check", "none"])
def test_con_ac13_condition_on_a_criterion_verified_by_no_judge_is_refused(by: str) -> None:  # CON-AC13, CON-B21; AC 1
    ok = Condition(route="mode", in_=("full",))
    # declared through the builders (inline), not through outcome.json: the `verified_by` the author set decides it
    problems = _invalid(_cond(ok, verified_by=by))
    assert problems and all("not graded by a judge" in p for p in problems)


def test_con_ac13_condition_on_a_criterion_verified_by_judge_is_accepted() -> None:  # CON-AC13, CON-B21; AC 1
    ok = Condition(route="mode", in_=("full",))
    assert _invalid(_cond(ok, verified_by="judge")) == []


def test_con_ac13_a_criterion_merged_from_outcome_is_not_reported_by_validation_too() -> None:  # CON-AC13; AC 1
    # `outcome.json` criteria are merged into the gates before validation and reported once, as `outcome-criterion-invalid`
    data = copy.deepcopy(MINIMAL)
    data["intermediate"] = {"deep": {"statement": "d", "criteria": [
        {"id": "d1", "text": "D", "verified_by": "person", "applies": [{"route": "mode", "in": ["full"]}]}]}}
    out = parse_outcome(data)
    assert isinstance(out, OutcomeSpec)
    base = switched()
    merged = dataclasses.replace(base, outcome=out, units={**base.units, "deep": dataclasses.replace(
        base.units["deep"], gate=dataclasses.replace(base.units["deep"].gate, criteria=tuple(gate_criteria(out, "deep"))))})
    assert _invalid(merged) == []  # validation leaves it to the outcome check, which reports it once
    assert [f.unit for f in check_against(out, merged) if f.code == "outcome-criterion-invalid"] == ["deep"]


def test_con_ac13_an_applies_item_that_is_no_condition_is_refused() -> None:  # CON-AC13; AC 1
    assert _invalid(_cond("full"))  # type: ignore[arg-type]
