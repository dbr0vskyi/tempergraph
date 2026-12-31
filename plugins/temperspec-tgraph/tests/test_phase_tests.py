"""The phase step checks its ids and its order as the phase check reads them (spec `phase-tests.spec.md`, PHT-B1 to
PHT-B6): the brief of the phase session (phase 1)."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import pytest
from test_phase_coding import TODAY, _context, _fails, _plan, _prompt, _said, _work, checks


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
    for phrase in ("where the collection can be read, the phase check counts an id in the name of a collected test of the row's file that is not skipped",
                   "a comment or docstring inside it",
                   "a comment directly above its definition",
                   "counts none in a file header, a helper or another file",
                   "put the id in the test that proves it, never in a helper"):
        assert phrase in step, phrase


def test_the_phase_prompt_tells_the_session_to_write_the_proving_test_or_leave_the_row_unmarked_for_a_missing_id() -> None:
    # PHT-AC3 (PHT-B3), PHC-B22, AC 1
    step = _step(_brief(), 8)
    for phrase in ("for an id that no test of the row's file carries",
                   "write the test that proves it",
                   "leave the row unmarked",
                   "by the rule of step 3",
                   "name the id and the row in your note as a deviation"):
        assert phrase in step, phrase


def test_the_phase_prompt_states_the_order_rule_in_step_3_as_the_phase_check_reads_it_with_its_reason() -> None:
    # PHT-AC4 (PHT-B4), SRC-B6, AC 2
    step = _step(_brief(), 3)
    for phrase in ("when your phase has a test row, edit or write no file of a code row whose file no earlier phase names, "
                   "not even by one line, before your first edit or write of a "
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


# -- the finding and the evidence of the phase check (phase 2) --------------------------------------------------------

IDS = "ABC-AC1, ABC-AC2, ABC-AC3"
LACKING = {"tests/test_a.py": "def test_a():  # ABC-AC1\n    ...\n"}


def _rows(*tests: tuple[str, str]) -> str:
    """A one-phase plan: each test row (file, proves) is marked, and one code row follows."""
    rows = [(f"1.{n}", "test", f, p, TODAY) for n, (f, p) in enumerate(tests, 1)]
    rows.append((f"1.{len(tests) + 1}", "code", "src/a.py", "", TODAY))
    return _plan([("Phase 1: Alpha", rows)], status="in-progress")


def _run(tmp_path: Path, plan: str, files: dict[str, str], monkeypatch: pytest.MonkeyPatch,
         collected: list[tuple[str, str]] | None = None) -> Any:
    if collected is not None:
        trace = checks.traceability
        monkeypatch.setattr(trace, "read_collection", lambda ctx, quick=False: trace.Collection(
            tests=[trace.Collected(f, n) for f, n in collected]))
    work = _work(tmp_path, plan, {"src/a.py": "a = 1\n", **files})
    return checks.phase_check(_context(work, "p1", (*files, "src/a.py")))


@pytest.mark.parametrize("collected", [None, [("tests/test_a.py", "test_a")]], ids=["file-reading", "collected"])
def test_the_missing_id_finding_names_the_rows_file_and_the_evidence_lists_every_id_it_lacks(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, collected: list[tuple[str, str]] | None) -> None:
    # PHT-AC5 (PHT-B5), PHT-AC6 (PHT-B6), AC 3, AC 5: both paths of the proof check
    res = _run(tmp_path, _rows(("tests/test_a.py", IDS)), LACKING, monkeypatch, collected)
    proof = _fails(res, "ts-phs-proof")
    assert [f.message.rsplit(" ", 1)[-1] for f in proof] == ["ABC-AC2", "ABC-AC3"]
    for f in proof:
        assert "tests/test_a.py" in f.fix and "leave the row unmarked" in f.fix and "write the test" in f.fix
        assert "never" in f.fix and "comment" in f.fix
    lines = [ln for ln in res.evidence.splitlines() if ln.startswith("row ")]
    assert lines == ["row 1.1 (tests/test_a.py) lacks: ABC-AC2, ABC-AC3"]


def test_the_evidence_has_a_line_per_row_with_a_lacking_id_and_none_for_the_other_rows_and_is_not_cut(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # PHT-AC6 (PHT-B6), AC 3: a carried row, a missing file and fourteen lacking rows
    many = [(f"tests/test_m{n}.py", "ABC-AC1") for n in range(14)]
    plan = _rows(("tests/test_ok.py", "ABC-AC1"), ("tests/test_gone.py", "ABC-AC1"), *many)
    files = {"tests/test_ok.py": "def test_ok():  # ABC-AC1\n    ...\n", **{f: "def test_x(): ...\n" for f, _ in many}}
    res = _run(tmp_path, plan, files, monkeypatch)
    lines = [ln for ln in res.evidence.splitlines() if ln.startswith("row ")]
    assert len(lines) == 14 and all(ln.endswith("lacks: ABC-AC1") for ln in lines)
    assert not any("test_ok" in ln or "test_gone" in ln for ln in lines)
    proof = _fails(res, "ts-phs-proof")
    assert len(proof) == 12


def test_no_case_passes_or_fails_differently_and_a_carried_row_gets_no_line(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # PHT-AC6 (PHT-B6), AC 3, AC 5: a skipped test fails and its id is named by the line, a carried row gets none,
    # and when one id runs and one is only skipped the line names the skipped id alone
    skipped = {"tests/test_a.py": "import pytest\n\n@pytest.mark.skip\ndef test_a():  # ABC-AC1\n    ...\n"}
    res = _run(tmp_path, _rows(("tests/test_a.py", "ABC-AC1")), skipped, monkeypatch)
    assert "skipped" in " ".join(f.message for f in _fails(res, "ts-phs-proof"))
    assert [ln for ln in res.evidence.splitlines() if ln.startswith("row ")] == [
        "row 1.1 (tests/test_a.py) lacks: ABC-AC1"]
    (tmp_path / "two").mkdir()
    res2 = _run(tmp_path / "two", _rows(("tests/test_a.py", "ABC-AC1")), LACKING, monkeypatch)
    assert _fails(res2, "ts-phs-proof") == [] and "row 1.1" not in res2.evidence
    (tmp_path / "three").mkdir()
    mixed = {"tests/test_a.py": "import pytest\n\ndef test_run():  # ABC-AC1\n    ...\n\n"
                                "@pytest.mark.skip\ndef test_off():  # ABC-AC2\n    ...\n"}
    res3 = _run(tmp_path / "three", _rows(("tests/test_a.py", "ABC-AC1, ABC-AC2")), mixed, monkeypatch)
    assert len(_fails(res3, "ts-phs-proof")) == 1 and "ABC-AC2" in _fails(res3, "ts-phs-proof")[0].message
    assert [ln for ln in res3.evidence.splitlines() if ln.startswith("row ")] == [
        "row 1.1 (tests/test_a.py) lacks: ABC-AC2"]
