"""A gate's normalising step: the declaration (NRM-B15, NRM-AC12, CON-B17, CON-AC11)."""

from __future__ import annotations

import json
from typing import Any

import pytest

from tempergraph.api import Gate, Judge, Normalise, Routing, Script, Step, Workflow
from tempergraph.contracts import GateSpec, NormaliseKind, WorkflowSpec
from tempergraph.executors.capabilities import CLAUDE
from tempergraph.model.validate import errors, validate
from tempergraph.package.inventory import canonical

from .fixtures.workflows import crit, draft_check, named

CAPS = {"claude": CLAUDE}


def tidy(text: str) -> str:
    return text.rstrip() + "\n"


def read_json(text: str) -> Any:
    return json.loads(text)


def _workflow(gate: GateSpec, produces: dict[str, Any] | None = None, after: list[Any] | None = None) -> WorkflowSpec:
    step = Step(prompt="Draft {request}", tools=["read", "write"], gate=gate,
                produces={"doc": "file"} if produces is None else produces, after=after or [])
    return named(Workflow(order=["draft"], units={"draft": step}, issue_repository="acme/x",
                          routing=Routing(description="Draft a doc")))


def _codes(spec: WorkflowSpec) -> set[str]:
    return {f.code for f in errors(validate(spec, CAPS)) if f.code.startswith("normalise-")}


def _kind(name: str = "trim", artifact: str = "doc", **over: Any) -> Any:
    fields: dict[str, Any] = {"name": name, "artifact": artifact, "repair": tidy, "extract": read_json}
    fields.update(over)
    return Normalise(**fields)


def test_nrm_ac12_a_gate_declares_kinds_through_the_builders() -> None:
    g = Gate(check=draft_check, normalise=[_kind("a"), _kind("b")])
    assert [k.name for k in g.normalise] == ["a", "b"]
    assert isinstance(g.normalise[0], NormaliseKind)
    assert g.normalise[0].repair is not None and g.normalise[0].repair.ref.endswith(":tidy")
    assert g.normalise[0].extract is not None and g.normalise[0].extract.ref.endswith(":read_json")
    assert Gate(check=draft_check).normalise == ()


def test_nrm_ac12_a_valid_declaration_validates_and_the_digest_computes() -> None:
    spec = _workflow(Gate(check=draft_check, judge=Judge(stance="V."), criteria=[crit("c-file")],
                          normalise=[_kind("a"), _kind("b-2")]))
    assert _codes(spec) == set()
    assert errors(validate(spec, CAPS)) == []
    doc = canonical(spec)
    assert doc["units"]["draft"]["gate"]["normalise"][0]["name"] == "a"
    json.dumps(doc)


def test_nrm_ac12_an_artifact_an_after_script_produces_validates() -> None:
    after = [Script(run=["true"], produces={"extra": "file"})]
    spec = _workflow(Gate(check=draft_check, normalise=[_kind(artifact="extra")]), after=after)
    assert _codes(spec) == set()


def test_nrm_ac12_normalise_without_a_check_is_refused() -> None:
    assert "normalise-without-check" in _codes(_workflow(Gate(normalise=[_kind()])))


@pytest.mark.parametrize("bad", ["Trim", "has space", "", "-x"])
def test_nrm_ac12_a_name_that_is_no_slug_is_refused(bad: str) -> None:
    assert "normalise-name-invalid" in _codes(_workflow(Gate(check=draft_check, normalise=[_kind(bad)])))


def test_nrm_ac12_a_repeated_name_is_refused() -> None:
    codes = _codes(_workflow(Gate(check=draft_check, normalise=[_kind("a"), _kind("a")])))
    assert "normalise-name-repeated" in codes


def test_nrm_ac12_a_kind_with_no_repair_or_no_extract_is_refused() -> None:
    no_repair = NormaliseKind(name="a", artifact="doc", repair=None, extract=Normalise(
        name="x", artifact="doc", repair=tidy, extract=read_json).extract)
    no_extract = NormaliseKind(name="b", artifact="doc", repair=no_repair.extract, extract=None)
    assert "normalise-repair-missing" in _codes(_workflow(Gate(check=draft_check, normalise=(no_repair,))))
    assert "normalise-extract-missing" in _codes(_workflow(Gate(check=draft_check, normalise=(no_extract,))))


def test_nrm_ac12_an_artifact_that_is_not_a_produced_file_is_refused() -> None:
    value = _workflow(Gate(check=draft_check, normalise=[_kind(artifact="note")]), produces={"note": "value"})
    assert "normalise-artifact-not-file" in _codes(value)
    unknown = _workflow(Gate(check=draft_check, normalise=[_kind(artifact="nothing")]))
    assert "normalise-artifact-not-file" in _codes(unknown)
