"""The owner's answers reach discovery as text and bind its hand-off (spec `owner-questions`, OWQ-B12, OWQ-B13;
issue #287, package part). A stand-in run pauses on the fixture's triage note, is answered and takes one default at
the deadline; the rendered prompts of the discovery session and its judge are read, and each fixture hand-off is
checked against the answers record that run wrote."""

from __future__ import annotations

import importlib
import shutil
import time
from pathlib import Path
from typing import Any

import pytest
from tempergraph.constants import ExitCode
from tempergraph.contracts import SessionRequest, SessionResult
from tempergraph.run import asking
from tempergraph.run.checks import CheckContext, GitFacts, run_check
from tempergraph.store.layout import run_dir, state_root_path

pause = importlib.import_module("test_owner_pause")
checks = importlib.import_module("tgwf_temperspec.checks")

ROOT = pause.ROOT
SPEC = pause.SPEC
FIXTURES = ROOT / "evals" / "checks" / "discovery" / "owner-answers"
NOTE = (FIXTURES / "triage_note.md").read_text(encoding="utf-8")
CRIT = "ts-dis-answered"


class Recording(pause.Stand):
    """The stand-in of `test_owner_pause`, keeping the prompt of each discovery session and of its judge."""

    def __init__(self, note: str) -> None:
        super().__init__(note)
        self.prompts: dict[str, str] = {}

    def run_step(self, req: SessionRequest, sink: Any) -> SessionResult:
        if self._whose(req)[0] == "discovery":
            self.prompts["step"] = req.prompt
        return super().run_step(req, sink)

    def run_judge(self, req: SessionRequest, views: Any, sink: Any) -> SessionResult:
        if self._whose(req)[0] == "discovery":
            self.prompts["judge"] = req.prompt
        return super().run_judge(req, views, sink)


@pytest.fixture(scope="module")
def answered(tmp_path_factory: pytest.TempPathFactory) -> tuple[Path, Recording]:
    """A run paused on the fixture's note, answered `g2=b` and `u1=b`, whose deadline then took `g1` at its default."""
    repo = pause._repo(tmp_path_factory.mktemp("run") / "r")
    ex = Recording(NOTE)
    first = pause._begin(repo, ex)
    assert first is not None and first.exit_code is ExitCode.PAUSED, first
    assert pause._names(first) == ["g1", "g2", "u1"]
    pause._again(repo, ex, answers={"g2": "b", "u1": "b"})
    pause._expire(repo)
    pause._again(repo, ex, apply_deadline=True)
    assert ex.count("discovery") == 1 and ex.count("discovery", "judge") == 1, ex.sessions
    return repo, ex


def _answers_path(repo: Path) -> Path:
    return asking.answers_path(run_dir(state_root_path(repo), pause.NAME, pause.TASK), "ask_owner")


# -- OWQ-AC13: what the session and its judge are given -------------------------------------------------------------


def test_owq_ac13_the_discovery_prompt_and_its_judge_hold_the_answers_and_no_state_path(answered: Any) -> None:
    repo, ex = answered
    record = pause._answers_file(repo)
    assert record["answers"] == {"g1": "a", "g2": "b", "u1": "b"} and record["defaulted"] == ["g1"]
    state = str(state_root_path(repo))
    for who in ("step", "judge"):
        prompt = ex.prompts[who]
        assert "g2: b" in prompt and "u1: b" in prompt, who
        assert "Names that took their default: g1" in prompt, who
        assert state not in prompt and str(_answers_path(repo)) not in prompt, who
        assert "answers/ask_owner.json" not in prompt, who


@pytest.mark.parametrize("name", ["prompts/discovery.md", "judges/discovery.md"])
def test_owq_ac13_neither_brief_sends_the_session_to_a_file_for_the_answers(name: str) -> None:
    text = " ".join((ROOT / name).read_text(encoding="utf-8").split())
    assert "answers file" not in text and "`defaulted`" not in text
    assert "There is no file to open for them" in text
    assert "`<name>: <answer>`" in text and "took their default" in text


def test_owq_ac13_the_brief_keeps_assumptions_for_questions_the_owner_did_not_answer() -> None:
    text = " ".join((ROOT / "prompts" / "discovery.md").read_text(encoding="utf-8").split())
    assert "never for a question the owner answered above" in text
    assert "the second only for a question the owner did not answer" in text


# -- OWQ-AC12: the hand-off read against the answers ------------------------------------------------------------------


def _checked(repo: Path, fixture: Path, work: Path) -> Any:
    """The discovery gate's check on the fixture's hand-off, with the triage note and the answers record of the run."""
    work.mkdir(parents=True)
    shutil.copyfile(fixture / "handoff.md", work / "handoff.md")
    shutil.copyfile(FIXTURES / "triage_note.md", work / "triage_note.md")
    ctx = CheckContext(unit="discovery", workdir=work, request={"task_id": pause.TASK},
                       artifacts={"triage": {"triage_note": "triage_note.md"},
                                  "ask_owner": {"answers": str(_answers_path(repo))},
                                  "discovery": {"handoff": "handoff.md"}},
                       values={"triage": {}}, git=GitFacts(), allow=SPEC.allow_commands,
                       out_dir=work.parent / f"{work.name}.out", deadline_at=time.monotonic() + 60)
    return run_check(SPEC.units["discovery"].gate, ctx)[0]


def _of(res: Any) -> list[Any]:
    return [f for f in res.findings if f.criterion == CRIT]


def test_owq_ac12_a_hand_off_on_the_answers_and_an_assumed_default_passes(answered: Any, tmp_path: Path) -> None:
    repo, _ = answered
    res = _checked(repo, FIXTURES / "must-pass" / "answered-and-defaulted", tmp_path / "w")
    assert [f.status for f in _of(res)] == ["pass"], res.evidence
    assert [f.status for f in res.findings if f.criterion == "ts-dis-uncertain"] == ["pass"], res.evidence


@pytest.mark.parametrize(("fixture", "question", "said"), [
    ("assumed-for-an-answer", "u1", "states an assumption"),
    ("default-for-an-answer", "g2", "took its default"),
    ("another-option", "g2", "names option `a`"),
])
def test_owq_ac12_a_hand_off_that_leaves_an_answer_fails_naming_the_question(
        answered: Any, tmp_path: Path, fixture: str, question: str, said: str) -> None:
    repo, _ = answered
    res = _checked(repo, FIXTURES / "must-fail" / fixture, tmp_path / "w")
    (found,) = _of(res)
    assert res.result == "FAIL" and found.status == "fail", res.evidence
    assert found.place == question.upper() and f"`{question}`" in found.message and said in found.message
    assert "`b`" in found.message and found.fix


def test_owq_ac12_with_no_pause_an_assumption_is_not_graded(tmp_path: Path) -> None:
    work = tmp_path / "w"
    work.mkdir()
    shutil.copyfile(FIXTURES / "must-fail" / "assumed-for-an-answer" / "handoff.md", work / "handoff.md")
    shutil.copyfile(FIXTURES / "triage_note.md", work / "triage_note.md")
    ctx = CheckContext(unit="discovery", workdir=work, request={}, artifacts={"triage": {"triage_note": "triage_note.md"},
                       "discovery": {"handoff": "handoff.md"}}, values={}, git=GitFacts(), allow=SPEC.allow_commands,
                       out_dir=tmp_path / "out", deadline_at=time.monotonic() + 60)
    assert [f.status for f in _of(run_check(SPEC.units["discovery"].gate, ctx)[0])] == ["n_a"]


def test_owq_ac12_the_criterion_is_a_blocker_of_the_discovery_gate_verified_by_its_check() -> None:
    crit = next(c for c in SPEC.units["discovery"].gate.criteria if c.id == CRIT)
    assert (crit.severity, crit.verified_by) == ("blocker", "check")
    spec = (ROOT / "docs" / "specs" / "discovery.spec.md").read_text(encoding="utf-8")
    assert f"- [ ] {CRIT} {crit.text}" in spec
