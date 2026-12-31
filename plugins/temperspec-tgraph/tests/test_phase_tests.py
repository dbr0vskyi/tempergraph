"""The phase step checks its ids and its order as the phase check reads them (spec `phase-tests.spec.md`, PHT-B1 to
PHT-B6): the brief of the phase session (phase 1)."""

from __future__ import annotations

import re

from test_phase_coding import _prompt, _said


def _brief() -> str:
    """The brief as a phase session gets it: the prompt with its keys filled."""
    return _prompt().format(task_id="T-1", triage_note="docs/tasks/T-1.triage.md", plan="docs/plans/T-1.plan.md",
                            item_id="p1", item="### Phase 1: Alpha\n\nGoal: g.\nWeight: light")


def _step(brief: str, number: int) -> str:
    match = re.search(rf"^{number}\. (.*)$", brief, re.MULTILINE)
    assert match, number
    return _said(match.group(1))


def test_the_phase_prompt_has_the_session_check_each_proves_id_against_the_rows_file_before_the_marks() -> None:
    # PHT-AC1 (PHT-B1), AC 1
    step = _step(_brief(), 8)
    for phrase in ("each id of the row's proves cell",
                   "against the row's own file",
                   "spelled as the plan writes it"):
        assert phrase in step, phrase
    assert step.index("proves cell") < step.index("the completed marks of the rows you built"), "before the marks"


def test_the_phase_prompt_says_where_the_phase_check_counts_an_id_and_where_it_counts_none() -> None:
    # PHT-AC2 (PHT-B2), CRT-B19, CRT-AC20, AC 1
    step = _step(_brief(), 8)
    for phrase in ("the name of a collected test of the row's file that is not skipped",
                   "a comment or docstring inside it",
                   "a comment directly above its definition",
                   "counts none in a file header, a helper, another file",
                   "a test that would pass if the criterion's result were absent",
                   "put the id in the test that proves it, never in a helper"):
        assert phrase in step, phrase


def test_the_phase_prompt_tells_the_session_to_write_the_proving_test_or_leave_the_row_unmarked_for_a_missing_id() -> None:
    # PHT-AC3 (PHT-B3), PHC-B22, AC 1
    step = _step(_brief(), 8)
    for phrase in ("for an id that no test of the row's file carries",
                   "write the test that proves it",
                   "leave the row unmarked",
                   "the line for the expand step",
                   "never add the id to a test that does not prove it"):
        assert phrase in step, phrase


def test_the_phase_prompt_states_the_order_rule_in_step_3_as_the_phase_check_reads_it_with_its_reason() -> None:
    # PHT-AC4 (PHT-B4), SRC-B6, AC 2
    step = _step(_brief(), 3)
    for phrase in ("edit or write no file of a code row, not even by one line, before your first edit or write of a "
                   "test file of the phase",
                   "reads and searches may come first",
                   "the phase check reads the order of your calls",
                   "a change undone later still counts"):
        assert phrase in step, phrase


def test_the_rules_of_step_3_stay_no_sentence_is_said_twice_and_the_other_steps_keep_their_text() -> None:
    # AC 4 (PHT-B1, PHT-B4)
    brief = _brief()
    step3 = _step(brief, 3)
    for phrase in ("one test for each behaviour and each class of input",
                   "carries a criterion's id only if it fails when any result, case or clause of that criterion is absent",
                   "carries, in its name or in a comment on it, the id its row names under proves",
                   "a test that carries a criterion is never skipped",
                   "start the test that carries a criterion's id at the public entry point"):
        assert phrase in step3, phrase
    sentences = [s.strip() for s in re.split(r"(?<=[.;:])\s+", _said(brief)) if len(s.strip()) > 50]
    assert len(sentences) == len(set(sentences)), "a sentence is said twice"
    step8 = _step(brief, 8)
    for phrase in ("the line of the row's file that holds each clause of the row's change cell",
                   "write the completed marks of the rows you built in one phase in one edit of the plan"):
        assert phrase in step8, phrase
    assert "run only the test files its rows name" in _step(brief, 6)
    assert "build only the rows of the phase whose completed cell is empty" in _step(brief, 2)
