"""A criterion's conditions: declared, read and validated (CON-B18 to CON-B21, CON-AC12, CON-AC13)."""

from __future__ import annotations

import dataclasses
from typing import Any

import pytest

from tempergraph.api import Condition, Criterion
from tempergraph.contracts import WorkflowSpec
from tempergraph.executors.capabilities import CLAUDE
from tempergraph.model.validate import errors, validate

from .fixtures.workflows import single_route, switched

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


def test_con_ac13_an_applies_item_that_is_no_condition_is_refused() -> None:  # CON-AC13; AC 1
    assert _invalid(_cond("full"))  # type: ignore[arg-type]
