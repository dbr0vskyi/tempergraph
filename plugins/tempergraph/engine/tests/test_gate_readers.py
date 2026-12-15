"""A gate's readers: the declaration, its validation and the list (RDR-B1 to RDR-B4)."""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from tempergraph.api import Gate, Judge, Readers, Routing, Step, Value, Workflow
from tempergraph.contracts import WorkflowSpec
from tempergraph.executors.capabilities import DECLARED
from tempergraph.model.validate import errors, validate
from tempergraph.run.mapping import ITEM_TEXT, MapFault, read_list

from .fixtures.workflows import crit, named


def fixture(readers: Any = None, *, judge: bool = True, order: tuple[str, ...] = ("plan", "check"),
            key: str = "phases") -> WorkflowSpec:
    plan = Step(prompt="Plan {request}", tools=["read", "write"], produces={"phases": "file"},
                gate=Gate(judge=Judge(stance="V."), criteria=[crit("c-plan")]))
    gate = Gate(judge=Judge(stance="V.") if judge else None, criteria=[crit("c-check")] if judge else [],
                readers=readers)
    check = Step(prompt="Check", tools=["read"], produces={"note": Value()}, gate=gate)
    units = {"plan": plan, "check": check}
    return named(Workflow(order=list(order), units=units, issue_repository="acme/x",
                          routing=Routing(description="Plan, then check with readers")))


def codes(spec: WorkflowSpec) -> list[str]:
    return [f.code for f in errors(validate(spec, {"claude": DECLARED["claude"]}))]


def test_a_gate_declares_readers_with_defaults() -> None:  # RDR-AC1, AC 1
    spec = fixture(Readers(items_from=("plan", "phases"), instruction="Read the item."))
    r = spec.units["check"].gate.readers
    assert r is not None
    assert (r.items_from, r.instruction, r.max_items, r.timeout_s, r.session_options) == (
        ("plan", "phases"), "Read the item.", 20, 600, None)
    assert codes(spec) == []
    assert fixture().units["check"].gate.readers is None


def test_max_items_of_fifty_validates() -> None:  # RDR-AC1, AC 1
    spec = fixture(Readers(items_from=("plan", "phases"), instruction="Read.", max_items=50))
    assert codes(spec) == []


@pytest.mark.parametrize(("build", "code"), [
    (lambda: fixture(Readers(items_from=("plan", "phases"), instruction="Read."), judge=False), "readers-no-judge"),
    (lambda: fixture(Readers(items_from=("check", "note"), instruction="Read.")), "readers-items-unit"),
    (lambda: fixture(Readers(items_from=("plan", "nothing"), instruction="Read.")), "readers-items-key"),
    (lambda: fixture(Readers(items_from=("plan", "phases"), instruction="Read.", max_items=51)),
     "readers-max-items"),
    (lambda: fixture(Readers(items_from=("plan", "phases"), instruction="Read.", timeout_s=0)),
     "readers-timeout"),
    (lambda: fixture(Readers(items_from=("plan", "phases"), instruction="  ")), "readers-instruction"),
])
def test_each_bad_declaration_has_its_own_finding(build: Callable[[], WorkflowSpec], code: str) -> None:
    # RDR-AC1, AC 1
    found = codes(build())
    assert code in found, found
    assert not [c for c in found if c.startswith("readers-") and c != code], found


# -- the one function that reads a gate's list (RDR-B3, RDR-B4) --------------------------------------------------------

def state_with(workdir: Path, payload: Any | None, *, raw: str | None = None) -> dict[str, Any]:
    if payload is None and raw is None:
        return {"artifacts": {}}
    (workdir / "list.json").write_text(raw if raw is not None else json.dumps(payload))
    return {"artifacts": {"plan": {"phases": "list.json"}}}


def read(workdir: Path, state: dict[str, Any], max_items: int = 20) -> Any:
    return read_list(("plan", "phases"), None, max_items, state, workdir)


def test_a_list_that_cannot_be_used_raises(tmp_path: Path) -> None:  # RDR-AC2, AC 1
    cases: list[tuple[Any, str | None, str]] = [
        (None, None, "map_list_missing"),
        (None, "not json", "map_list_unreadable"),
        ([f"i{n}" for n in range(21)], None, "map_too_many"),
        ([{"id": "a"}, {"id": "a"}], None, "map_duplicate_id"),
        ([{"id": "bad id!"}], None, "map_item_id"),
    ]
    for n, (payload, raw, code) in enumerate(cases):
        workdir = tmp_path / str(n)
        workdir.mkdir()
        with pytest.raises(MapFault) as err:
            read(workdir, state_with(workdir, payload, raw=raw))
        assert err.value.code == code


def test_a_usable_list_is_returned_and_an_empty_one_has_no_item(tmp_path: Path) -> None:  # RDR-AC2, AC 1
    items = read(tmp_path, state_with(tmp_path, [{"id": "a", "text": "x" * 5000}, "b", {"id": "c", "text": "t"}]))
    assert [i.id for i in items] == ["a", "b", "c"]
    assert len(items[0].text) == ITEM_TEXT == 4000
    assert read(tmp_path, state_with(tmp_path, [])) == []
