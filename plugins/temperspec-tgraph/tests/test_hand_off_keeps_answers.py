"""Task x-i287b: the discovery check compares the hand-off with the owner's answers (ts-dis-answered, OWQ-B12, OWQ-B13).

The answers file lies outside the workspace, as the engine writes it under the state root."""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

from tempergraph.package.loader import load_package
from tempergraph.run.checks import CheckContext, GitFacts, run_check

ROOT = Path(__file__).resolve().parents[1]
SPEC = load_package(ROOT).spec
BASE = ROOT / "evals" / "checks" / "discovery" / "must-pass" / "1-no-document"
CRIT = "ts-dis-answered"

TRIAGE = """# Triage: STANDIN-1

## Task

A task.

## Acceptance criteria

1. The message goes to standard error

## Intent

- Goal: a goal
- In scope: the message
- Out of scope: nothing else
- Assumptions:
  - None

## Existing documents

- `docs/specs/config-file.spec.md`: covers the file

## Uncertainties

- U1 limits: how many attempts? Shapes the retry. Route: owner

## Gaps

- G1 decision needed: the stream. Searched `docs/specs/`: nothing. Owner decision
- G2 decision needed: the code. Searched `docs/specs/`: nothing. Owner decision
- G3 decision needed: the wording. Searched `docs/specs/`: nothing. Owner decision
- G4 decision needed: the colour. Searched `docs/specs/`: nothing. Owner decision

## Owner decisions

- G1: Which stream?
  - Options: a) standard error; b) standard output
  - Default: a
  - If wrong: scripts break
- G2: Which exit code?
  - Options: a) 1; b) 2
  - Default: a
  - If wrong: scripts break
- G3: Which wording?
  - Options: a) short; b) long
  - Default: a
  - If wrong: users are confused
- G4: Which colour?
  - Options: a) none; b) red
  - Default: a
  - If wrong: output is plain
- U1: How many attempts?
  - Options: a) 3; b) 5
  - Default: a
  - If wrong: the limit is a constant

## Route

- Deliver: code
- Route: discovery
"""

HAND = """# Hand-off: STANDIN-1

## Problem

The tool crashes.

## Gaps closed

- G1: no document needed

## Uncertainties closed

{closed}

## Changed documents

- None

## Decisions

{decisions}

## Open questions

- None

## Reading list

- `docs/specs/config-file.spec.md` (CFG-B1, CFG-B2): the behaviours the plan checks
"""

# The owner answered g1 `b`, g2 `b`, g3 `a` and u1 in words; g4 took its default at the deadline; g5 was never asked.
def _file(answers: dict[str, Any], defaulted: list[str]) -> dict[str, Any]:
    """The answers file as the engine writes it (`asking.store`): schema version, unit, completeness, the answers and,
    after a deadline, the names that took their default."""
    return {"schema_version": 1, "unit": "discovery", "complete": True, "answers": answers, "defaulted": defaulted}


ANSWERS = _file({"g1": "b", "g2": "b", "g3": "a", "g4": "a", "u1": "three attempts"}, ["g4"])
CLOSED_OK = "- U1: Owner: three attempts"
DECISIONS_OK = ("- G1: answered b (standard output)\n- G2: answered b\n- G3: answered a\n"
                "- G4: default taken a")


def _work(tmp: Path, closed: str, decisions: str, answers: Any = ANSWERS, answers_file: bool = True,
          preview: bool = False) -> Any:
    work = tmp / "w"
    for f in sorted(p for p in BASE.rglob("*") if p.is_file()):
        target = work / f.relative_to(BASE)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(f.read_bytes())
    (work / "handoff.md").write_text(HAND.format(closed=closed, decisions=decisions), encoding="utf-8")
    (work / "triage.md").write_text(TRIAGE, encoding="utf-8")
    state = tmp / "state"
    state.mkdir(exist_ok=True)
    arts = {"handoff": "handoff.md", "triage_note": "triage.md"}
    if answers is not None:
        path = state / "answers.json"
        if answers_file:
            path.write_text(answers if isinstance(answers, str) else json.dumps(answers), encoding="utf-8")
        arts["answers"] = str(path)
    ctx = CheckContext(unit="discovery", workdir=work, request={"task_id": "STANDIN-1"},
                       artifacts={"discovery": arts}, git=GitFacts(), allow=SPEC.allow_commands,
                       out_dir=tmp / "out", deadline_at=time.monotonic() + 60, preview=preview)
    return run_check(SPEC.units["discovery"].gate, ctx)[0]


def _mine(res: Any) -> list[Any]:
    return [f for f in res.findings if f.criterion == CRIT]


def _failed(res: Any) -> list[str]:
    return sorted(f.place for f in _mine(res) if f.status == "fail")


def test_records_as_a_run_writes_them_pass(tmp_path: Path) -> None:  # AC 1, OWQ-AC12, OWQ-AC13
    for preview in (False, True):
        res = _work(tmp_path / str(preview), CLOSED_OK, DECISIONS_OK, preview=preview)
        assert [f.status for f in _mine(res)] == ["pass"], _mine(res)
        assert not [f for f in res.findings if f.criterion == "ts-dis-uncertain" and f.status == "fail"]


def test_a_line_with_the_owners_option_or_answered_with_a_colon_passes(tmp_path: Path) -> None:  # OWQ-AC12
    decisions = ("- G1: Answered: b, the stream the owner chose\n- G1 and G2: answered b\n"
                 "- g2: answered b\n- G3: answered a")
    res = _work(tmp_path, CLOSED_OK, decisions)
    assert _failed(res) == []


def test_an_assumed_line_for_an_answered_question_fails_and_names_it(tmp_path: Path) -> None:  # AC 1, OWQ-AC12
    for preview in (False, True):
        closed = "- U1: Assumed: three attempts. If wrong: the limit changes"
        res = _work(tmp_path / str(preview), closed, DECISIONS_OK, preview=preview)
        assert res.result == "FAIL"
        assert _failed(res) == ["U1"]
        assert "U1" in next(f.message for f in _mine(res) if f.status == "fail")


def test_a_default_taken_line_for_an_answered_question_fails_even_when_it_equals_the_default(
        tmp_path: Path) -> None:  # OWQ-AC12
    decisions = DECISIONS_OK.replace("- G3: answered a", "- G3: default taken a")
    res = _work(tmp_path, CLOSED_OK, decisions)
    assert _failed(res) == ["G3"]


def test_answered_with_another_option_fails_for_that_question_only(tmp_path: Path) -> None:  # OWQ-AC12
    decisions = DECISIONS_OK.replace("- G2: answered b", "- G2: answered a")
    res = _work(tmp_path, CLOSED_OK, decisions)
    assert _failed(res) == ["G2"]


def test_one_question_with_two_lines_gives_one_finding(tmp_path: Path) -> None:  # OWQ-AC12
    decisions = DECISIONS_OK + "\n- G1: default taken a\n- G1: Assumed: a"
    res = _work(tmp_path, CLOSED_OK, decisions)
    assert [f.place for f in _mine(res) if f.status == "fail"] == ["G1"]


def test_ids_are_matched_case_insensitively(tmp_path: Path) -> None:  # OWQ-AC12
    decisions = DECISIONS_OK.replace("- G2: answered b", "- g2: default taken a")
    res = _work(tmp_path, CLOSED_OK, decisions)
    assert [p.upper() for p in _failed(res)] == ["G2"]


def test_an_answer_in_words_is_held_to_assumed_and_default_taken_only(tmp_path: Path) -> None:  # OWQ-AC12
    ok = _work(tmp_path / "a", "- U1: answered b: five attempts", DECISIONS_OK)
    assert _failed(ok) == []
    bad = _work(tmp_path / "b", "- U1: default taken a", DECISIONS_OK)
    assert _failed(bad) == ["U1"]


def test_a_question_with_no_answer_may_be_assumed_or_default_taken(tmp_path: Path) -> None:  # AC 1, OWQ-AC13
    # g4 took its default at the deadline; U1 and G2 are not in the file (left out of a pause of 20 questions)
    answers = _file({"g1": "b", "g3": "a", "g4": "a"}, ["g4"])
    decisions = "- G1: answered b\n- G2: default taken a\n- G3: answered a\n- G4: default taken a"
    closed = "- U1: Assumed: three attempts. If wrong: the limit is one constant to change"
    res = _work(tmp_path, closed, decisions, answers=answers)
    assert _failed(res) == []


def test_a_line_for_an_unanswered_question_that_names_an_answered_one_passes(tmp_path: Path) -> None:
    # AC 1, OWQ-AC13: the line is about the question it leads with; G2 is answered but G3 is not
    answers = _file({"g1": "b", "g2": "b", "g4": "a", "u1": "three attempts"}, ["g4"])
    decisions = ("- G1: answered b\n- G2: answered b\n- G3: default taken a, as G2 settles\n"
                 "- G4: default taken a, same as G2")
    res = _work(tmp_path, CLOSED_OK, decisions, answers=answers)
    assert _failed(res) == []


def test_a_line_for_an_answered_question_that_names_another_fails_for_the_first_only(tmp_path: Path) -> None:
    # AC 1, OWQ-AC12: G3 is answered, so its line fails and names G3, not the G2 it mentions
    decisions = DECISIONS_OK.replace("- G3: answered a", "- G3: default taken a, as G2 settles")
    res = _work(tmp_path, CLOSED_OK, decisions)
    assert _failed(res) == ["G3"]


def test_prose_after_answered_is_not_read_as_an_option(tmp_path: Path) -> None:  # OWQ-AC12
    decisions = DECISIONS_OK.replace("- G3: answered a", "- G3: answered a follow-up question with the owner")
    decisions = decisions.replace("- G1: answered b (standard output)", "- G1: answered a follow-up question")
    res = _work(tmp_path, CLOSED_OK, decisions)
    assert _failed(res) == []


def test_a_run_with_no_pause_compares_nothing(tmp_path: Path) -> None:  # OWQ-AC13
    closed = "- U1: Assumed: three attempts. If wrong: the limit is one constant to change"
    decisions = "- G1: default taken a\n- G2: default taken a\n- G3: default taken a\n- G4: default taken a"
    res = _work(tmp_path, closed, decisions, answers=None)
    assert [f.status for f in _mine(res)] == ["n_a"]


def test_a_missing_or_malformed_answers_file_gives_n_a_with_its_path(tmp_path: Path) -> None:  # OWQ-AC13
    closed = "- U1: Assumed: three attempts. If wrong: the limit is one constant to change"
    for sub, kw in (("m", {"answers_file": False}), ("x", {"answers": "{not json"})):
        res = _work(tmp_path / sub, closed, "- G1: default taken a", **kw)
        found = _mine(res)
        assert [f.status for f in found] == ["n_a"]
        assert "answers.json" in found[0].message


def test_an_owner_line_with_another_option_fails_and_the_owners_option_passes(tmp_path: Path) -> None:
    # AC 1, OWQ-AC12: the `Owner:` form and `answered:` with a colon are held to the owner's option too
    by_label = _file({"g1": "b", "g2": "b", "g3": "a", "g4": "a", "u1": "b"}, ["g4"])
    bad = _work(tmp_path / "a", "- U1: Owner: a", DECISIONS_OK, answers=by_label)
    assert _failed(bad) == ["U1"]
    decisions = DECISIONS_OK.replace("- G2: answered b", "- G2: Answered: a")
    bad = _work(tmp_path / "b", CLOSED_OK, decisions)
    assert _failed(bad) == ["G2"]
    ok = _work(tmp_path / "c", "- U1: Owner: b", DECISIONS_OK.replace("- G2: answered b", "- G2: Answered: b"),
               answers=by_label)
    assert _failed(ok) == []
