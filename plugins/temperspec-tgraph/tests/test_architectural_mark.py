"""The mark of an architectural spec, the capability list that prints it and the two lists of the notes (AC 1).

Every spec and note here is a string of a made-up repository (prefix QOR)."""

from __future__ import annotations

import importlib
from pathlib import Path

from tempergraph.package.loader import load_package

load_package(Path(__file__).resolve().parents[1])
fmt =importlib.import_module("tgwf_temperspec.specfmt")

BODY = """
## Purpose

Orders a queue.

## Behaviours

### QOR-B1 Arrival order

WHEN items wait THE queue SHALL serve them in arrival order.

- GIVEN two items WHEN one is served THEN the older goes first

## Acceptance criteria

- QOR-AC1 (QOR-B1): The older of two items is served first
"""


def spec(*lines: str, title: str = "# Queue order") -> str:
    return "\n".join([title, *lines]) + "\n" + BODY


def test_the_exact_line_after_the_title_marks_a_spec() -> None:  # ABH-AC1 AC 1
    assert fmt.is_architectural(spec("Kind: architecture", ""))
    assert fmt.is_architectural(spec("", "", "Kind: architecture", ""))


def test_a_near_miss_or_a_misplaced_line_is_no_mark() -> None:  # ABH-AC1 AC 1
    assert not fmt.is_architectural(spec())
    assert not fmt.is_architectural(spec("Kind: Architecture"))
    assert not fmt.is_architectural(spec("Kind: architecture."))
    assert not fmt.is_architectural(spec("Some words", "Kind: architecture"))
    assert not fmt.is_architectural("Kind: architecture\n" + spec())
    assert not fmt.is_architectural(spec() + "\nKind: architecture\n")


def test_the_ids_of_marked_specs_map_to_their_spec() -> None:  # ABH-AC1 AC 1
    marked = spec("Kind: architecture").replace("QOR", "QOQ")
    got = fmt.architectural_ids([("a.spec.md", spec()), ("b.spec.md", marked)])
    assert got == {"QOQ-B1": "b.spec.md"}


def test_a_marked_spec_has_no_structure_problem() -> None:  # ABH-AC1 AC 1
    assert fmt.parse_spec(spec("Kind: architecture")).problems == []


def test_the_capability_list_prints_the_mark_for_a_marked_spec_only() -> None:  # CAPL-AC5 AC 1
    other = spec().replace("QOR", "QOP").replace("Queue order", "Other")
    out = fmt.inventory([("docs/specs/a.spec.md", spec("Kind: architecture")), ("docs/specs/b.spec.md", other)])
    lines = out.splitlines()
    head = next(i for i, ln in enumerate(lines) if ln.startswith("## `docs/specs/a.spec.md`"))
    assert lines[head + 1] == "Kind: architecture"
    assert out.count("Kind:") == 1


def test_a_list_with_no_marked_spec_holds_no_kind_line() -> None:  # CAPL-AC5 AC 1
    out = fmt.inventory([("docs/specs/a.spec.md", spec())])
    assert "Kind:" not in out
    assert "## `docs/specs/a.spec.md`: Queue order" in out
    assert "- QOR-B1 Arrival order" in out


NOTE = """# Triage: t1

## Acceptance criteria

1. One
2. Two
3. Three

## Existing documents

- none

## Architectural behaviours

- QOR-B1: meets. the order stays
- QOR-B2: conflicts criterion 2, 3. it would change the order

## Gaps

- G1 decision needed: QOR-B2 criterion 2. Owner decision
"""


def test_the_triage_note_lists_its_architectural_rows() -> None:  # ABH-AC1 AC 1
    note = fmt.parse_triage(NOTE)
    assert note.arch_section and not note.arch_none
    assert [(r.id, r.word, r.criteria) for r in note.arch_rows] == [("QOR-B1", "meets", []),
                                                                  ("QOR-B2", "conflicts", [2, 3])]
    assert "QOR-B2" in note.gap_text["G1"]


def test_a_note_with_no_section_or_with_none_says_so() -> None:  # ABH-AC1 AC 1
    bare = fmt.parse_triage("# Triage: t1\n\n## Gaps\n\nNone\n")
    assert not bare.arch_section and not bare.arch_none and bare.arch_rows == []
    none = fmt.parse_triage("# Triage: t1\n\n## Architectural behaviours\n\nNone\n")
    assert none.arch_section and none.arch_none and none.arch_rows == []


def test_the_handoff_lists_a_state_for_each_id() -> None:  # ABH-AC1 AC 1
    text = ("# Hand-off: t1\n\n## Decisions\n\n- x\n\n## Architectural behaviours\n\n"
            "- QOR-B1: met. as before\n- QOR-B2: kept. the decision kept it\n- QOR-B3: changed. rewritten\n")
    assert fmt.parse_architectural_handoff(text) == {"QOR-B1": "met", "QOR-B2": "kept", "QOR-B3": "changed"}
    assert fmt.parse_architectural_handoff("# Hand-off: t1\n\n## Decisions\n\n- x\n") == {}
