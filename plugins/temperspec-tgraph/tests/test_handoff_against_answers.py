"""The hand-off against the owner's answers (spec `owner-questions`, OWQ-B12, OWQ-B13; issue 287): the discovery check
fails a line that assumes, defaults or changes a question the owner answered and passes an assumption for a question
nobody answered; and the discovery session and its judge are given the answers as text, with no path to open."""

from __future__ import annotations

import importlib
import json
import shutil
import time
from pathlib import Path
from typing import Any

import pytest
import test_owner_pause as pause
from tempergraph.contracts import SessionRequest, SessionResult
from tempergraph.run import asking
from tempergraph.run.checks import CheckContext, GitFacts
from tempergraph.store.layout import state_root_path

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests" / "answers_fixtures"
checks = importlib.import_module("tgwf_temperspec.checks")


def _context(work: Path, state: Path) -> CheckContext:
    """The discovery gate's context as a run gives it: the triage note and the hand-off in the workspace, and the
    answers file where the engine's ask leaves it, in the run's folder outside the workspace."""
    answers = asking.answers_path(state, "ask_owner")
    answers.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(FIXTURES / "answers.json", answers)
    return CheckContext(unit="discovery", workdir=work, request={}, git=GitFacts(),
                        artifacts={"triage": {"triage_note": "triage_note.md"},
                                   "discovery": {"handoff": "handoff.md"},
                                   "ask_owner": {"answers": str(answers)}},
                        values={}, out_dir=work.parent / f"{work.name}.out", deadline_at=time.monotonic() + 60)


def _uncertain(tmp_path: Path, which: str, case: str) -> list[Any]:
    work = tmp_path / "work"
    work.mkdir(parents=True)
    shutil.copy(FIXTURES / "triage_note.md", work / "triage_note.md")
    shutil.copy(FIXTURES / which / case / "handoff.md", work / "handoff.md")
    ctx = _context(work, tmp_path / "state" / "runs" / "t-1")
    text = (work / "handoff.md").read_text(encoding="utf-8")
    return [f for f in checks._uncertain(ctx, text, "handoff.md") if f.criterion == "ts-dis-uncertain"]


def test_the_fixture_answers_file_is_in_the_form_the_engine_writes() -> None:  # OWQ-AC12
    answers, defaulted = asking.read_answers(FIXTURES / "answers.json")
    assert answers == {"u3": "b", "g1": "b", "g2": "a"} and defaulted == ["g2"]


def test_owq_ac12_answers_kept_and_an_unanswered_question_assumed_pass(tmp_path: Path) -> None:  # OWQ-AC12
    found = _uncertain(tmp_path, "must-pass", "answered-and-assumed")
    assert [f.status for f in found] == ["pass"], [(f.place, f.message) for f in found]


@pytest.mark.parametrize(("case", "place", "said"), [
    ("assumed-for-an-answer", "U3", "an assumption"),
    ("default-for-an-answer", "G1", "a default taken"),
    ("other-option-for-an-answer", "U3", "option `a`"),
])
def test_owq_ac12_a_line_against_an_answer_fails_and_names_the_question(
        case: str, place: str, said: str, tmp_path: Path) -> None:  # OWQ-AC12
    found = _uncertain(tmp_path, "must-fail", case)
    failing = [f for f in found if f.status == "fail"]
    assert failing and failing[0].place == place, [(f.place, f.message) for f in found]
    assert f"`{place.lower()}`" in failing[0].message and said in failing[0].message
    assert "answered" in failing[0].message


def test_owq_ac12_another_option_in_words_under_decisions_fails(tmp_path: Path) -> None:  # OWQ-AC12
    found = _uncertain(tmp_path, "must-fail", "other-option-for-an-answer")
    assert {f.place for f in found if f.status == "fail"} == {"U3", "G1"}


def test_owq_ac12_a_question_taken_at_the_deadline_may_say_default_taken(tmp_path: Path) -> None:  # OWQ-AC12
    found = _uncertain(tmp_path, "must-pass", "answered-and-assumed")
    assert not [f for f in found if f.place == "G2" and f.status == "fail"]


def test_owq_ac12_with_no_pause_an_assumption_is_not_compared(tmp_path: Path) -> None:  # OWQ-AC12
    work = tmp_path / "work"
    work.mkdir()
    shutil.copy(FIXTURES / "triage_note.md", work / "triage_note.md")
    text = (FIXTURES / "must-fail" / "assumed-for-an-answer" / "handoff.md").read_text(encoding="utf-8")
    ctx = CheckContext(unit="discovery", workdir=work, request={}, git=GitFacts(),
                       artifacts={"triage": {"triage_note": "triage_note.md"}}, values={},
                       out_dir=tmp_path / "out", deadline_at=time.monotonic() + 60)
    assert [f.status for f in checks._uncertain(ctx, text, "handoff.md")] == ["pass"]


# -- OWQ-AC13: the briefs give the answers as text ------------------------------------------------------------------


class Seen(pause.Stand):
    """The stand-in of `test_owner_pause` that also keeps the prompt of each discovery session and judge."""

    def __init__(self, note: str) -> None:
        super().__init__(note)
        self.prompts: dict[str, list[str]] = {"step": [], "judge": []}

    def run_step(self, req: SessionRequest, sink: Any) -> SessionResult:
        if self._whose(req)[0] == "discovery":
            self.prompts["step"].append(req.prompt)
        return super().run_step(req, sink)

    def run_judge(self, req: SessionRequest, views: Any, sink: Any) -> SessionResult:
        if self._whose(req)[0] == "discovery":
            self.prompts["judge"].append(req.prompt)
        return super().run_judge(req, views, sink)


def _no_state_path(prompt: str, repo: Path) -> bool:
    root = state_root_path(repo)
    return str(root) not in prompt and str(root.resolve()) not in prompt and "answers/ask_owner.json" not in prompt


def test_owq_ac13_after_an_answered_pause_the_step_and_its_judge_hold_the_answers(tmp_path: Path) -> None:
    # OWQ-AC13
    repo, ex = pause._repo(tmp_path / "r"), Seen(pause.THREE)
    pause._begin(repo, ex)
    pause._again(repo, ex, answers={"g1": "b", "g2": "a", "g3": "b"})
    assert ex.prompts["step"] and ex.prompts["judge"], ex.sessions
    for prompt in (ex.prompts["step"][0], ex.prompts["judge"][0]):
        assert "g1: b" in prompt and "g2: a" in prompt and "g3: b" in prompt
        assert _no_state_path(prompt, repo)


def test_owq_ac13_the_names_a_deadline_answered_reach_the_step(tmp_path: Path) -> None:  # OWQ-AC13
    repo, ex = pause._repo(tmp_path / "r"), Seen(pause.THREE)
    pause._begin(repo, ex)
    pause._again(repo, ex, answers={"g2": "b"})
    pause._expire(repo)
    pause._again(repo, ex, apply_deadline=True)
    prompt = ex.prompts["step"][0]
    assert "g2: b" in prompt and "Names that took their default: g1, g3" in prompt and _no_state_path(prompt, repo)


@pytest.mark.parametrize("brief", ["prompts/discovery.md", "judges/discovery.md"])
def test_owq_ac13_neither_brief_calls_the_answers_a_file_to_open(brief: str) -> None:  # OWQ-AC13
    text = " ".join((ROOT / brief).read_text(encoding="utf-8").split())
    assert "an answers file with" not in text and "under `defaulted`" not in text
    assert "as text" in text and "no answers file" in text
    assert "`name: answer`" in text


def test_the_criterion_row_says_what_the_check_compares() -> None:  # OWQ-AC12
    rows = {c["id"]: c for c in json.loads((ROOT / "outcome.json").read_text(encoding="utf-8"))
            ["intermediate"]["discovery"]["criteria"]}
    assert "OWQ-B12" in rows["ts-dis-uncertain"]["text"] and "answers file" in rows["ts-dis-uncertain"]["check_method"]
