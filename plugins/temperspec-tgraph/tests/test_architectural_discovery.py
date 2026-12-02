"""The discovery hand-off carries the architectural list and closes each conflict (spec `architectural-behaviours`,
ABH-AC6 and ABH-AC7; task i307a, `AC <n>` are the task's). Every spec and note is a string of a made-up repository
(prefix QOR)."""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any

from tempergraph.package.loader import load_package
from tempergraph.run.checks import CheckContext, GitFacts, run_check

ROOT = Path(__file__).resolve().parents[1]
SPEC = load_package(ROOT).spec
FIXTURE = ROOT / "evals" / "checks" / "discovery" / "must-pass" / "1-no-document"

MARKED = """# Queue order
Kind: architecture

## Purpose

Orders a queue.

## Behaviours

### QOR-B1 Arrival order

WHEN items wait THE queue SHALL serve them in arrival order.

- GIVEN two items WHEN one is served THEN the older goes first

### QOR-B2 Fairness

WHEN two clients wait THE queue SHALL alternate between them.

- GIVEN two clients WHEN one is served THEN the other is next

## Acceptance criteria

- QOR-AC1 (QOR-B1): The older of two items is served first
- QOR-AC2 (QOR-B2): Two clients are served in turn
"""

NOTE_HEAD = ("# Triage: T\n\n## Task\n\nx\n\n## Acceptance criteria\n\n1. One\n2. Two\n3. Three\n\n"
             "## Intent\n\n- Goal: g\n- In scope: i\n- Out of scope: o\n- Assumptions: None\n\n"
             "## Existing documents\n\n- None\n\n")
NOTE_TAIL = ("## Uncertainties\n\nNone\n\n## Gaps\n\n- G1 spec gap: a. Searched `docs/specs/`: nothing. Findable\n\n"
             "## Owner decisions\n\nNone\n\n## Route\n\n- Deliver: code\n- Route: discovery\n")


def _note(arch: str | None) -> str:
    section = "" if arch is None else f"## Architectural behaviours\n\n{arch}\n\n"
    return NOTE_HEAD + section + NOTE_TAIL


def _handoff(arch: str | None, changed: str = "- None") -> str:
    text = (FIXTURE / "handoff.md").read_text(encoding="utf-8")
    text = text.replace("## Changed documents\n\n- None\n", f"## Changed documents\n\n{changed}\n")
    if arch is not None:
        text = text.replace("## Open questions", f"## Architectural behaviours\n\n{arch}\n\n## Open questions")
    return text


def _workspace(work: Path, note: str, handoff: str) -> Path:
    for f in sorted(p for p in FIXTURE.rglob("*") if p.is_file()):
        target = work / f.relative_to(FIXTURE)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(f.read_bytes())
    (work / "docs" / "specs" / "queue-order.spec.md").write_text(MARKED, encoding="utf-8")
    (work / "triage_note.md").write_text(note, encoding="utf-8")
    (work / "handoff.md").write_text(handoff, encoding="utf-8")
    return work


def _run(work: Path, note: str, handoff: str, criterion: str, unit: str = "discovery") -> list[Any]:
    _workspace(work, note, handoff)
    ctx = CheckContext(unit=unit, workdir=work, request={},
                       artifacts={unit: {"handoff": "handoff.md", "triage_note": "triage_note.md"}},
                       git=GitFacts(), allow=SPEC.allow_commands, out_dir=work.parent / f"{work.name}.out",
                       deadline_at=time.monotonic() + 60)
    res = run_check(SPEC.units[unit].gate, ctx)[0]
    return [f for f in res.findings if f.criterion == criterion]


def _fails(found: list[Any]) -> str:
    return " | ".join(f"{f.place}: {f.message}" for f in found if f.status == "fail")


def _status(found: list[Any]) -> set[str]:
    return {f.status for f in found}


TWO = "- QOR-B1: meets. untouched\n- QOR-B2: meets. untouched"
LISTED = "ts-dis-architectural"


# -- ABH-AC7: a line for each listed id ---------------------------------------------------------------------


def test_a_hand_off_with_a_line_for_one_of_two_ids_fails_and_names_the_other(tmp_path: Path) -> None:  # ABH-AC7 AC 6
    found = _run(tmp_path, _note(TWO), _handoff("- QOR-B1: met. as the base holds it"), LISTED)
    assert "QOR-B2" in _fails(found) and "QOR-B1" not in _fails(found)


def test_a_hand_off_with_no_section_fails_and_names_the_id(tmp_path: Path) -> None:  # ABH-AC7 AC 6
    found = _run(tmp_path, _note("- QOR-B1: meets. untouched"), _handoff(None), LISTED)
    assert "QOR-B1" in _fails(found)


def test_a_line_for_each_listed_id_with_a_known_state_passes(tmp_path: Path) -> None:  # ABH-AC7 AC 6
    hand = _handoff("- QOR-B1: met. untouched\n- QOR-B2: changed. reworded")
    assert _status(_run(tmp_path, _note(TWO), hand, LISTED)) == {"pass"}


def test_a_line_with_another_state_fails(tmp_path: Path) -> None:  # ABH-AC7 AC 6
    hand = _handoff("- QOR-B1: fine. untouched\n- QOR-B2: met. untouched")
    assert "QOR-B1" in _fails(_run(tmp_path, _note(TWO), hand, LISTED))


def test_a_note_with_none_or_no_section_needs_no_section(tmp_path: Path) -> None:  # ABH-AC7 AC 6
    for i, arch in enumerate(("None", None)):
        for criterion in (LISTED, "ts-dis-conflict"):
            found = _run(tmp_path / f"{i}{criterion}", _note(arch), _handoff(None), criterion)
            assert _status(found) == {"n_a"}


def test_the_short_visit_check_gives_no_architectural_finding_for_meets_rows(tmp_path: Path) -> None:  # ABH-AC7 AC 6
    for criterion in (LISTED, "ts-dis-conflict"):
        found = _run(tmp_path / criterion, _note(TWO), _handoff(None), criterion, unit="discovery_short")
        assert found == []


# -- ABH-AC6: a conflict is closed ----------------------------------------------------------------------------

CONFLICT_NOTE = _note("- QOR-B1: conflicts criterion 2. it would break the order")
CONFLICT = "ts-dis-conflict"


def test_a_conflict_row_whose_line_says_met_fails_and_names_the_id(tmp_path: Path) -> None:  # ABH-AC6 AC 6
    found = _run(tmp_path, CONFLICT_NOTE, _handoff("- QOR-B1: met. nothing changed"), CONFLICT)
    assert "QOR-B1" in _fails(found)


def test_a_kept_row_with_a_changed_spec_fails_and_names_the_file(tmp_path: Path) -> None:  # ABH-AC6 AC 6
    hand = _handoff("- QOR-B1: kept. the owner kept it", "- `docs/specs/config-file.spec.md`: edited")
    assert "docs/specs/config-file.spec.md" in _fails(_run(tmp_path, CONFLICT_NOTE, hand, CONFLICT))


def test_a_kept_row_with_a_changed_record_or_note_fails(tmp_path: Path) -> None:  # ABH-AC6 AC 6
    for i, path in enumerate(("docs/adr/x.adr.md", "docs/research/y.rsrch.md")):
        hand = _handoff("- QOR-B1: kept. the default kept it", f"- `{path}`: new")
        assert path in _fails(_run(tmp_path / str(i), CONFLICT_NOTE, hand, CONFLICT))


def test_a_kept_row_with_no_changed_document_passes(tmp_path: Path) -> None:  # ABH-AC6 AC 6
    hand = _handoff("- QOR-B1: kept. the default kept it")
    assert _status(_run(tmp_path, CONFLICT_NOTE, hand, CONFLICT)) == {"pass"}


def test_a_changed_row_with_a_changed_document_passes(tmp_path: Path) -> None:  # ABH-AC6 AC 6
    hand = _handoff("- QOR-B1: changed. followed criterion 2", "- `docs/specs/queue-order.spec.md`: edited")
    assert _status(_run(tmp_path, CONFLICT_NOTE, hand, CONFLICT)) == {"pass"}


def _said(text: str, *phrases: str) -> None:
    flat = " ".join(text.lower().split())
    for phrase in phrases:
        assert " ".join(phrase.lower().split()) in flat, phrase


def test_the_discovery_prompt_closes_a_conflict_on_its_answer_or_default() -> None:  # ABH-AC6 AC 6
    prompt = (ROOT / "prompts" / "discovery.md").read_text(encoding="utf-8")
    _said(prompt, "closes on the answer or the default", "change the behaviour in its architectural spec",
          "replaces the accepted one", "only a pointer line", "write the hand-off first with the state `kept`",
          "write no spec, record or research note", "end with a `BLOCKED:` line", "criterion's number",
          "the record's file", "also under `never`", "## Architectural behaviours", "met|changed|kept",
          "under every conversation value", "answered <option>", "default taken <option>")
    _said(prompt, "Never end blocked on an owner decision", "A task with no acceptance criterion still ends blocked")
    _said(prompt, "end blocked on a question only a person can answer that blocks planning")


def test_the_task_notes_rule_gives_the_hand_off_section() -> None:  # ABH-AC6 AC 6
    rule = (ROOT / "rules" / "task-notes.rule.md").read_text(encoding="utf-8")
    _said(rule, "`Architectural behaviours` sits after `Decisions`", "`- <id>: met|changed|kept. <why>`",
          "the discovery check fails a hand-off with no line for a listed id", "writes its hand-off first and ends blocked")
