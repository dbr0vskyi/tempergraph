"""Which gates of the built workflow declare `stop`, and that none of them lists a back target (AC 3 of task h2p1)."""

from __future__ import annotations

from pathlib import Path

from tempergraph.package.loader import load_package

ROOT = Path(__file__).resolve().parents[1]
SPEC = load_package(ROOT).spec

STOP_UNITS = {"read_component", "setup", "triage", "discovery_short", "discovery"}


def _gates() -> dict[str, object]:
    return {name: unit.gate for name, unit in SPEC.units.items() if getattr(unit, "gate", None) is not None}


# AC 3: the engine reads the back target before the repeat check (RBP-B1), so a BACK at a gate that lists no back
# target pauses as `back_target_not_allowed` and a declared `stop` there cannot meet a repeat. A gate that lists a back
# target therefore declares `ask`: a future `stop` on one fails here until its unit spec and a fixture are written.
def test_ac3_no_gate_that_declares_stop_lists_a_back_target_and_each_gate_with_one_declares_ask() -> None:
    gates = _gates()
    stop = {name for name, gate in gates.items() if gate.on_budget_spent == "stop"}  # type: ignore[attr-defined]
    assert stop == STOP_UNITS, stop
    for name in stop:
        assert not gates[name].back_targets, name  # type: ignore[attr-defined]
    listing = {name for name, gate in gates.items() if gate.back_targets}  # type: ignore[attr-defined]
    assert {"review_verdict", "regeneration"} <= listing and "independent_review" not in listing, listing
    for name in listing:
        assert gates[name].on_budget_spent == "ask", name  # type: ignore[attr-defined]


# GFC-B13: a reading of a gap whose retries are spent asks a person and does not end the run
def test_gfc_b13_the_gate_of_a_gaps_reading_asks_when_its_budget_is_spent() -> None:
    gate = _gates()["read_gap"]
    assert gate.on_budget_spent == "ask" and not gate.back_targets  # type: ignore[attr-defined]
