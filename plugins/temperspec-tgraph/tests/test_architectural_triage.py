"""The triage note lists architectural behaviours, pairs each conflict with an owner decision and asks it
(spec `architectural-behaviours`, ABH-AC2 to ABH-AC5; task i307a, `AC <n>` are the task's).

Every spec and note here is a string of a made-up repository (prefix QOR)."""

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
routing = importlib.import_module("tgwf_temperspec.routing")

BODY = """
## Purpose

Orders a queue.

## Behaviours

### {p}-B1 Arrival order

WHEN items wait THE queue SHALL serve them in arrival order.

- GIVEN two items WHEN one is served THEN the older goes first

## Acceptance criteria

- {p}-AC1 ({p}-B1): The older of two items is served first
"""


def _spec(prefix: str, *lines: str, title: str = "# Queue order") -> str:
    return "\n".join([title, *lines]) + "\n" + BODY.format(p=prefix)


HEAD = ("# Triage: T\n\n## Task\n\nx\n\n## Acceptance criteria\n\n1. One\n2. Two\n3. Three\n\n"
        "## Intent\n\n- Goal: g\n- In scope: i\n- Out of scope: o\n- Assumptions: None\n\n"
        "## Existing documents\n\n- None\n\n")
UNCERTAIN = "## Uncertainties\n\nNone\n\n## Gaps\n\n"
TAIL = "\n## Route\n\n- Deliver: code\n- Route: discovery\n"
FINDABLE = "- G1 spec gap: a. Searched `docs/specs/`: nothing. Findable\n"
DECISION_ROW = ("- G2 decision needed: QOR-B1 conflicts with criterion 2. Owner decision\n")
ENTRY = ("- G2: Criterion 2 would break QOR-B1, so which way?\n"
         "  - Options: a) keep QOR-B1 and stop for a changed request; "
         "b) follow criterion 2 and change QOR-B1 in this run\n"
         "  - Default: a\n  - If wrong: a run stops that could have gone on\n")


def _note(arch: str | None, gaps: str = FINDABLE, owner: str = "None\n") -> str:
    section = "" if arch is None else f"## Architectural behaviours\n\n{arch}\n\n"
    return HEAD + section + UNCERTAIN + gaps + f"\n## Owner decisions\n\n{owner}" + TAIL


def _workspace(work: Path, note: str, marked: bool = True) -> Path:
    specs = work / "docs" / "specs"
    specs.mkdir(parents=True, exist_ok=True)
    (specs / "queue-order.spec.md").write_text(_spec("QOR", *(["Kind: architecture"] if marked else [])),
                                               encoding="utf-8")
    (specs / "other.spec.md").write_text(_spec("QOP", title="# Other"), encoding="utf-8")
    (specs / "near.spec.md").write_text(_spec("QON", "Kind: Architecture", title="# Near"), encoding="utf-8")
    (work / "triage_note.md").write_text(note, encoding="utf-8")
    return work


def _context(work: Path, conversation: str) -> CheckContext:
    ctx = CheckContext(unit="triage", workdir=work, request={}, artifacts={"triage": {"triage_note": "triage_note.md"}},
                       values={"triage": {}}, git=GitFacts(), allow=SPEC.allow_commands,
                       out_dir=work.parent / f"{work.name}.out", deadline_at=time.monotonic() + 60)
    ctx.settings = {"conversation": conversation}
    return ctx


def _run(work: Path, note: str, criterion: str, marked: bool = True, conversation: str = "blocking") -> list[Any]:
    _workspace(work, note, marked)
    res = run_check(SPEC.units["triage"].gate, _context(work, conversation))[0]
    return [f for f in res.findings if f.criterion == criterion]


def _fails(found: list[Any]) -> str:
    return " | ".join(f"{f.place}: {f.message}" for f in found if f.status == "fail")


def _status(found: list[Any]) -> set[str]:
    return {f.status for f in found}


# -- ABH-AC2: the list, and the ids it may name -------------------------------------------------------------


def test_a_marked_repository_with_no_section_fails_and_names_the_section(tmp_path: Path) -> None:  # ABH-AC2 AC 2
    found = _run(tmp_path, _note(None), "ts-tri-architectural")
    assert "fail" in _status(found) and "Architectural behaviours" in _fails(found)


def test_a_section_holding_none_passes(tmp_path: Path) -> None:  # ABH-AC2 AC 2
    assert _status(_run(tmp_path, _note("None"), "ts-tri-architectural")) == {"pass"}


def test_a_row_naming_an_id_no_spec_defines_fails_and_names_it(tmp_path: Path) -> None:  # ABH-AC2 AC 2
    found = _run(tmp_path, _note("- QOR-B7: meets. nothing there"), "ts-tri-architectural")
    assert "QOR-B7" in _fails(found)


def test_a_row_naming_a_behaviour_of_an_unmarked_spec_fails_and_names_it(tmp_path: Path) -> None:  # ABH-AC2 AC 2
    found = _run(tmp_path, _note("- QOP-B1: meets. other spec"), "ts-tri-architectural")
    assert "QOP-B1" in _fails(found)


def test_a_near_miss_mark_fails_and_the_message_says_what_marks_a_spec(tmp_path: Path) -> None:  # ABH-AC2 AC 2
    found = _run(tmp_path, _note("- QON-B1: meets. near miss"), "ts-tri-architectural")
    message = _fails(found)
    assert "QON-B1" in message and "Kind: architecture" in message and "first non-blank line" in message


def test_a_row_naming_a_behaviour_of_the_marked_spec_passes(tmp_path: Path) -> None:  # ABH-AC2 AC 2
    assert _status(_run(tmp_path, _note("- QOR-B1: meets. the queue stays in order"), "ts-tri-architectural")) == {"pass"}


def test_with_no_marked_spec_and_no_section_the_criteria_are_not_applicable(tmp_path: Path) -> None:  # ABH-AC2 AC 2
    for criterion in ("ts-tri-architectural", "ts-tri-conflict"):
        found = _run(tmp_path / criterion, _note(None), criterion, marked=False)
        assert _status(found) == {"n_a"}


# -- ABH-AC3: the criterion is named by its number ----------------------------------------------------------

CONFLICT = "- QOR-B1: conflicts criterion 2. the criterion asks for last in, first out"


def test_a_conflict_naming_no_criterion_number_fails_and_names_the_id(tmp_path: Path) -> None:  # ABH-AC3 AC 3
    note = _note("- QOR-B1: conflicts. it would break the order", DECISION_ROW, ENTRY)
    assert "QOR-B1" in _fails(_run(tmp_path, note, "ts-tri-conflict"))


def test_a_conflict_naming_a_number_the_note_lacks_fails_and_names_the_id(tmp_path: Path) -> None:  # ABH-AC3 AC 3
    note = _note("- QOR-B1: conflicts criterion 9. it would break the order",
                 "- G2 decision needed: QOR-B1 conflicts with criterion 9. Owner decision\n", ENTRY)
    assert "QOR-B1" in _fails(_run(tmp_path, note, "ts-tri-conflict"))


# -- ABH-AC4: the conflict is an owner decision -------------------------------------------------------------


def test_a_conflict_with_no_owner_decision_row_fails_and_names_the_id(tmp_path: Path) -> None:  # ABH-AC4 AC 4
    note = _note(CONFLICT, FINDABLE)
    assert "QOR-B1" in _fails(_run(tmp_path, note, "ts-tri-conflict"))


def test_a_findable_row_that_cites_the_id_is_no_decision(tmp_path: Path) -> None:  # ABH-AC4 AC 4
    gaps = "- G2 spec gap: QOR-B1 conflicts with criterion 2. Searched `docs/`: nothing. Findable\n"
    assert "QOR-B1" in _fails(_run(tmp_path, _note(CONFLICT, gaps), "ts-tri-conflict"))


def test_a_conflict_with_its_decision_and_entry_passes(tmp_path: Path) -> None:  # ABH-AC4 AC 4
    note = _note(CONFLICT, DECISION_ROW, ENTRY)
    assert _status(_run(tmp_path, note, "ts-tri-conflict")) == {"pass"}
    assert _status(_run(tmp_path / "o", note, "ts-tri-owner")) == {"pass"}


def test_a_row_naming_two_criteria_needs_a_decision_naming_both(tmp_path: Path) -> None:  # ABH-AC4 AC 4
    row = "- QOR-B1: conflicts criteria 2, 3. both break the order"
    both = "- G2 decision needed: QOR-B1 conflicts with criteria 2 and 3. Owner decision\n"
    one = "- G2 decision needed: QOR-B1 conflicts with criterion 2. Owner decision\n"
    assert _status(_run(tmp_path / "a", _note(row, both, ENTRY), "ts-tri-conflict")) == {"pass"}
    assert "QOR-B1" in _fails(_run(tmp_path / "b", _note(row, one, ENTRY), "ts-tri-conflict"))


def test_two_decisions_that_each_cite_the_id_pass(tmp_path: Path) -> None:  # ABH-AC4 AC 4
    row = "- QOR-B1: conflicts criteria 2, 3. both break the order"
    gaps = ("- G2 decision needed: QOR-B1 conflicts with criterion 2. Owner decision\n"
            "- G3 decision needed: QOR-B1 conflicts with criterion 3. Owner decision\n")
    owner = ENTRY + ENTRY.replace("G2", "G3").replace("Criterion 2", "Criterion 3")
    assert _status(_run(tmp_path, _note(row, gaps, owner), "ts-tri-conflict")) == {"pass"}


def test_a_meets_row_needs_no_decision(tmp_path: Path) -> None:  # ABH-AC4 AC 4
    found = _run(tmp_path, _note("- QOR-B1: meets. untouched"), "ts-tri-conflict")
    assert _status(found) == {"n_a"}


def _decision(cited: str) -> str:
    return f"- G2 decision needed: {cited} conflicts with criterion 2. Owner decision\n"


def test_a_decision_citing_a_longer_id_does_not_pair_with_the_shorter_id(tmp_path: Path) -> None:  # ABH-AC4 AC 4
    found = _run(tmp_path, _note(CONFLICT, _decision("QOR-B10"), ENTRY), "ts-tri-conflict")
    assert "QOR-B1" in _fails(found)


@pytest.mark.parametrize("cited", ["QOR-B1", "`QOR-B1`", "QOR-B1."])
def test_a_decision_citing_the_id_as_a_whole_token_pairs(tmp_path: Path, cited: str) -> None:  # ABH-AC4 AC 4
    note = _note(CONFLICT, _decision(cited), ENTRY)
    assert _status(_run(tmp_path, note, "ts-tri-conflict")) == {"pass"}


# -- ABH-AC2: the row forms ---------------------------------------------------------------------------------

ROW_FORMS = ["- QOR-B1 conflicts criterion 2. why", "- QOR-B1: conflicts with criterion 2. why"]


@pytest.mark.parametrize("row", ROW_FORMS)
def test_a_conflict_row_form_is_read_as_a_row(tmp_path: Path, row: str) -> None:  # ABH-AC2 AC 2
    passed = _run(tmp_path / "a", _note(row, DECISION_ROW, ENTRY), "ts-tri-conflict")
    assert _status(passed) == {"pass"}
    failed = _run(tmp_path / "b", _note(row, FINDABLE), "ts-tri-conflict")
    assert "QOR-B1" in _fails(failed)


def test_a_list_item_that_is_not_in_the_row_form_fails_and_is_quoted(tmp_path: Path) -> None:  # ABH-AC2 (ABH-B16)
    found = _run(tmp_path, _note("- QOR-B1: touches the order. why"), "ts-tri-architectural")
    assert "Architectural behaviours" in _fails(found) and "touches the order" in _fails(found)


@pytest.mark.parametrize("row", ["- QOR-B1 \u2014 conflicts criterion 2. it jumps the order",
                                 "- **QOR-B1**: conflicts criterion 2. it jumps the order",
                                 "| QOR-B1 | conflicts | criterion 2 |",
                                 "1. QOR-B1 conflicts with criterion 2"])
def test_a_malformed_conflicts_row_fails_whatever_the_owner_decisions(tmp_path: Path, row: str) -> None:
    # ABH-AC2 (ABH-B16): a row the row form does not read leaves no owner decision, so it may not pass unseen
    for name, gaps, owner in (("with", DECISION_ROW, ENTRY), ("without", FINDABLE, "None\n")):
        found = _run(tmp_path / name, _note(row, gaps, owner), "ts-tri-architectural")
        assert "is not in the form" in _fails(found) and "QOR-B1" in _fails(found), name


def test_a_section_with_no_line_fails_and_names_the_section(tmp_path: Path) -> None:  # ABH-AC2 (ABH-B16)
    found = _run(tmp_path, _note(""), "ts-tri-architectural")
    assert "holds neither a row nor `None`" in _fails(found)


def test_a_good_row_beside_an_unread_one_still_fails(tmp_path: Path) -> None:  # ABH-AC2 (ABH-B16)
    found = _run(tmp_path, _note("- QOR-B1: meets. the order stays\n- QOR-B1 might conflict"), "ts-tri-architectural")
    assert "is not in the form" in _fails(found) and "might conflict" in _fails(found)


def test_a_conflicts_row_with_no_colon_and_no_criterion_is_read_and_fails(tmp_path: Path) -> None:  # ABH-AC4 (ABH-B4)
    found = _run(tmp_path, _note("- QOR-B1 conflicts maybe"), "ts-tri-conflict")
    assert "names no criterion" in _fails(found)


CONFLICT_NOTE = _note(CONFLICT, DECISION_ROW, ENTRY)


def _ask(work: Path, conversation: str) -> tuple[dict[str, str], list[dict[str, Any]]]:
    work.mkdir(parents=True, exist_ok=True)
    (work / "triage_note.md").write_text(CONFLICT_NOTE, encoding="utf-8")
    ctx = SimpleNamespace(unit="owner_questions", workdir=work, request={}, values={},
                          artifacts={"triage": {"triage_note": "triage_note.md"}},
                          settings={"conversation": conversation})
    got = routing.owner_questions(ctx)
    listed = [] if "empty" in got else json.loads((work / got["question_list"]).read_text(encoding="utf-8"))
    return got, listed


@pytest.mark.parametrize("conversation", ["blocking", "always"])
def test_a_conflict_decision_is_a_choice_question_naming_the_id_and_the_criterion(
        tmp_path: Path, conversation: str) -> None:  # ABH-AC4 AC 4
    got, listed = _ask(tmp_path, conversation)
    assert "empty" not in got
    question = next(q for q in listed if q["name"] == "g2")
    assert question["kind"] == "choice" and question["default"] == "a"
    assert "QOR-B1" in question["text"] and "2" in question["text"]


def test_under_never_the_conflict_decision_gives_no_question(tmp_path: Path) -> None:  # ABH-AC4 AC 4
    got, listed = _ask(tmp_path, "never")
    assert got.get("empty") == "yes" and listed == []


# -- ABH-AC5 and ABH-AC3: the prompt and the rules say how --------------------------------------------------


def _said(text: str, *phrases: str) -> None:
    flat = " ".join(text.lower().split())
    for phrase in phrases:
        assert " ".join(phrase.lower().split()) in flat, phrase


def _read(*parts: str) -> str:
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


def test_the_triage_prompt_says_how_a_conflict_is_written_and_asked() -> None:  # ABH-AC3 AC 3
    _said(_read("prompts", "triage.md"), "Architectural behaviours", "Kind: architecture", "word for word",
          "with no mark", "decision needed", "Owner decision", "follow the criterion", "keep the behaviour and stop",
          "the second is the default")


def test_the_triage_prompt_says_which_records_are_accepted() -> None:  # ABH-AC5 AC 5
    _said(_read("prompts", "triage.md"), "the base branch holds", "no record there replaces",
          "only the record named after `replaces` or `supersedes`", "pointer lines name each other",
          "both accepted", "replace the record", "keep it and stop", "the default keeps", "another branch",
          "gets no decision")


def test_the_decision_rule_says_what_makes_a_record_accepted() -> None:  # ABH-AC5 AC 5
    _said(_read("rules", "decision.rule.md"), "counts as accepted", "base branch holds it",
          "only the record named by a link or code span directly after `replaces` or `supersedes`",
          "pointer lines name each other", "are both accepted", "status text is not read", "no status",
          "another branch is not accepted")


TWO_RELATIONS = ("stands beside an accepted", "pointer line", "names the other by path", "replaces it whole",
                 "restate", "no third relation")


def test_the_rule_and_the_prompts_and_the_discovery_brief_state_the_two_relations() -> None:  # ABH-AC9 AC 1
    _said(_read("rules", "decision.rule.md"), *TWO_RELATIONS)
    _said(_read("prompts", "triage.md"), "beside an accepted", "pointer line in each", "replacing it whole",
          "no third")
    _said(_read("prompts", "discovery.md"), "beside an accepted", "names the other by path", "replacing it whole",
          "restated", "no third relation")
    _said(_read("judges", "discovery.md"), "beside an accepted", "pointer line in each", "replaces an accepted",
          "restates the parts")


def test_the_rule_example_names_the_two_relations_in_its_context_line() -> None:  # ABH-AC13 AC 1
    rule = _read("rules", "decision.rule.md")
    example = rule.split("```markdown", 1)[1].split("```", 1)[0]
    context = example.split("## Context", 1)[1].split("## Current state", 1)[0]
    _said(context, "stands beside", "pointer line", "replaces", "restates")
    # both relations, each of the two records with a pointer line that names the other, and no third relation
    _said(context, "two relations", "each of the two", "pointer line that names the other", "no third relation",
          "replaces it whole")
    _said(rule, "A spec states what is verified, a decision record gives the reason for it")


def test_the_task_notes_rule_gives_the_section_its_row_and_the_decision() -> None:  # ABH-AC3 AC 3
    rule = _read("rules", "task-notes.rule.md")
    _said(rule, "Architectural behaviours", "after `Existing documents`", "`- <id>: meets|conflicts",
          "marked spec", "decision needed", "Owner decision", "a conflict with an accepted record",
          "the record's file", "the criterion stays as the task states it", "a decision also comes from a conflict",
          "a default that stops")


def test_a_conflict_with_an_accepted_record_passes_the_owner_check(tmp_path: Path) -> None:  # ABH-AC5 AC 5
    gaps = ("- G1 decision needed: criterion 2 contradicts `docs/adr/queue-order.adr.md`, accepted on the base "
            "branch. Owner decision\n")
    entry = ("- G1: Criterion 2 contradicts `docs/adr/queue-order.adr.md`; which way?\n"
             "  - Options: a) keep the record and stop for a changed request; "
             "b) follow criterion 2 and replace the record in this run\n"
             "  - Default: a\n  - If wrong: a run stops that could have gone on\n")
    found = _run(tmp_path, _note("None", gaps, entry), "ts-tri-owner")
    assert _status(found) == {"pass"}
