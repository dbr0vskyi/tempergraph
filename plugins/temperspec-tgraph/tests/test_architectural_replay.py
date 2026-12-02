"""A made-up request whose criterion 2 would break an architectural behaviour ends at a pause that names the
criterion and the behaviour's id (spec `architectural-behaviours`, ABH-AC4; task i307a, AC 11).

The live replay on a real request is the operator's at merge; this is the offline proof of the pause's wording.
Every spec and note is a string of a made-up repository (prefix QOR)."""

from __future__ import annotations

import importlib
import json
import time
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from tempergraph.package.loader import load_package
from tempergraph.run.checks import CheckContext, GitFacts, run_check

ROOT = Path(__file__).resolve().parents[1]
SPEC = load_package(ROOT).spec
FIXTURE = ROOT / "evals" / "checks" / "discovery" / "must-pass" / "1-no-document"
routing = importlib.import_module("tgwf_temperspec.routing")

QUEUE_SPEC = """# Queue order
Kind: architecture

## Purpose

Orders a queue.

## Behaviours

### QOR-B1 Arrival order

WHEN items wait THE queue SHALL serve them in the order of arrival.

- GIVEN two items WHEN one is served THEN the older goes first

## Acceptance criteria

- QOR-AC1 (QOR-B1): The older of two items is served first
"""

REQUEST = ("Add a priority lane to the queue.\n\nAcceptance criteria:\n1. An item can carry a priority flag\n"
           "2. A flagged item is served before every older item\n3. The flag is shown in the listing\n")

NOTE = """# Triage: T

## Task

Add a priority lane to the queue.

## Acceptance criteria

1. An item can carry a priority flag
2. A flagged item is served before every older item
3. The flag is shown in the listing

## Intent

- Goal: g
- In scope: i
- Out of scope: o
- Assumptions: None

## Existing documents

- `docs/specs/queue-order.spec.md`: orders the queue

## Architectural behaviours

- QOR-B1: conflicts criterion 2. a flagged item jumps the order of arrival

## Uncertainties

None

## Gaps

- G1 decision needed: QOR-B1 conflicts with criterion 2. Owner decision

## Owner decisions

- G1: Criterion 2 would make QOR-B1 false; follow the criterion or keep the behaviour?
  - Options: a) keep the behaviour and stop for a changed request; b) follow criterion 2 and change the behaviour in this run
  - Default: a
  - If wrong: a run stops that could have gone on

## Route

- Deliver: code
- Route: discovery
"""

HANDOFF_STATE = "## Architectural behaviours\n\n- QOR-B1: kept. the default of the decision keeps the order of arrival"


def _workspace(work: Path) -> Path:
    for f in sorted(p for p in FIXTURE.rglob("*") if p.is_file()):
        target = work / f.relative_to(FIXTURE)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(f.read_bytes())
    (work / "docs" / "specs" / "queue-order.spec.md").write_text(QUEUE_SPEC, encoding="utf-8")
    (work / "request.md").write_text(REQUEST, encoding="utf-8")
    (work / "triage_note.md").write_text(NOTE, encoding="utf-8")
    hand = (FIXTURE / "handoff.md").read_text(encoding="utf-8")
    (work / "handoff.md").write_text(hand.replace("## Open questions", HANDOFF_STATE + "\n\n## Open questions"),
                                     encoding="utf-8")
    return work


def _gate(work: Path, unit: str, criteria: set[str], conversation: str = "blocking") -> dict[str, set[str]]:
    names = {"triage": {"triage_note": "triage_note.md"},
             "discovery": {"handoff": "handoff.md", "triage_note": "triage_note.md"}}[unit]
    ctx = CheckContext(unit=unit, workdir=work, request={}, artifacts={unit: names}, values={unit: {}},
                       git=GitFacts(), allow=SPEC.allow_commands, out_dir=work.parent / f"{work.name}.out",
                       deadline_at=time.monotonic() + 60)
    ctx.settings = {"conversation": conversation}
    res = run_check(SPEC.units[unit].gate, ctx)[0]
    out: dict[str, set[str]] = {c: set() for c in criteria}
    for f in res.findings:
        if f.criterion in criteria:
            out[f.criterion].add(f.status)
    return out


def _questions(work: Path, conversation: str) -> tuple[dict[str, str], list[dict[str, Any]]]:
    ctx = SimpleNamespace(unit="owner_questions", workdir=work, request={}, values={},
                          artifacts={"triage": {"triage_note": "triage_note.md"}},
                          settings={"conversation": conversation})
    got = routing.owner_questions(ctx)
    listed = [] if "empty" in got else json.loads((work / got["question_list"]).read_text(encoding="utf-8"))
    return got, listed


def test_the_note_for_the_conflicting_request_passes_the_triage_gate(tmp_path: Path) -> None:  # ABH-AC4 AC 11
    found = _gate(_workspace(tmp_path), "triage", {"ts-tri-architectural", "ts-tri-conflict", "ts-tri-owner"})
    assert found == {"ts-tri-architectural": {"pass"}, "ts-tri-conflict": {"pass"}, "ts-tri-owner": {"pass"}}


@pytest.mark.parametrize("conversation", ["blocking", "always"])
def test_the_pause_asks_one_question_naming_criterion_2_and_the_id(tmp_path: Path, conversation: str) -> None:  # ABH-AC4 AC 11
    work = _workspace(tmp_path)
    got, listed = _questions(work, conversation)
    assert "empty" not in got
    question = next(q for q in listed if q["name"] == "g1")
    assert question["kind"] == "choice"
    assert "criterion 2" in question["text"].lower() and "QOR-B1" in question["text"]
    assert question["choices"] == ["a", "b"] and question["default"] == "a"
    text = " ".join(question["text"].lower().split())
    assert "a) keep the behaviour and stop" in text and "b) follow criterion 2 and change the behaviour" in text


def test_under_never_the_same_note_gives_no_question(tmp_path: Path) -> None:  # ABH-AC4 AC 11
    got, listed = _questions(_workspace(tmp_path), "never")
    assert got.get("empty") == "yes" and listed == []


def test_the_hand_off_of_the_run_that_took_the_default_lists_the_id_as_kept(tmp_path: Path) -> None:  # ABH-AC4 AC 11
    found = _gate(_workspace(tmp_path), "discovery", {"ts-dis-architectural", "ts-dis-conflict"})
    assert found == {"ts-dis-architectural": {"pass"}, "ts-dis-conflict": {"pass"}}
