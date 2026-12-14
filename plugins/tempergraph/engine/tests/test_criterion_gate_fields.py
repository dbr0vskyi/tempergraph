"""The optional criterion fields `consumer`, `check_reads` and `about_package` (CON-B16, CON-AC9)."""

from __future__ import annotations

import dataclasses
from typing import Any

import pytest

from tempergraph.api import Criterion
from tempergraph.contracts import WorkflowSpec
from tempergraph.executors.capabilities import CLAUDE
from tempergraph.model.validate import errors, validate

from .fixtures.workflows import two_step

CLAUDE_ONLY = {"claude": CLAUDE}


def _with_criterion(c: Criterion) -> WorkflowSpec:
    spec = two_step()
    unit = spec.units["draft"]
    gate = dataclasses.replace(unit.gate, criteria=(c,))
    return dataclasses.replace(spec, units={**spec.units, "draft": dataclasses.replace(unit, gate=gate)})


def test_con_ac9_criterion_declares_the_three_fields() -> None:
    c = Criterion(id="x", text="Good", check_method="read", consumer="the next step", check_reads="field",
                  about_package=True)
    assert (c.consumer, c.check_reads, c.about_package) == ("the next step", "field", True)


def test_con_ac9_criterion_defaults_to_none() -> None:
    c = Criterion(id="x", text="Good")
    assert c.consumer is None and c.check_reads is None and c.about_package is False


def test_con_ac9_wrong_check_reads_is_criterion_invalid() -> None:
    bad: Any = "words"
    spec = _with_criterion(Criterion(id="x", text="Good", check_method="read", check_reads=bad))
    found = [f for f in errors(validate(spec, CLAUDE_ONLY)) if f.code == "criterion-invalid"]
    assert found and "words" in found[0].message


@pytest.mark.parametrize("value", ["field", "prose", None])
def test_con_ac9_field_and_prose_validate(value: Any) -> None:
    spec = _with_criterion(Criterion(id="x", text="Good", check_method="read", check_reads=value))
    assert "criterion-invalid" not in {f.code for f in errors(validate(spec, CLAUDE_ONLY))}
