"""The hand-off keeps the owner's answers, and the answers reach discovery as text (spec `owner-questions`, OWQ-B12
and OWQ-B13; spec `discovery`, ts-dis-answered). The fixtures under `evals/checks/discovery/answers/` hold the
records as a run writes them: the triage note, the hand-off, the spec it changed and the answers file of the pause,
which a run keeps under its state, outside the workspace."""

from __future__ import annotations

import importlib
import json
import shutil
from pathlib import Path
from typing import Any

import pytest
from tempergraph.contracts import SessionRequest, SessionResult
from tempergraph.package.loader import load_package
from tempergraph.run import asking
from tempergraph.run.checks import CheckContext, GitFacts, run_check
from tempergraph.store.layout import state_root_path

ROOT = Path(__file__).resolve().parents[1]
SPEC = load_package(ROOT).spec
CASES = ROOT / "evals" / "checks" / "discovery" / "answers"
CRIT = "ts-dis-answered"
pause = importlib.import_module("test_owner_pause")


def _check(fixture: Path, tmp: Path, *, answers: bool = True) -> Any:
    """The discovery gate's check on a copy of `fixture`, with the answers file outside the workspace, given by its
    absolute path as the ask unit's artifact."""
    work, state = tmp / "work", tmp / "state"
    shutil.copytree(fixture, work, ignore=shutil.ignore_patterns("answers.json"))
    state.mkdir(parents=True)
    held = state / "ask_owner.json"
    shutil.copy(fixture / "answers.json", held)
    arts: dict[str, dict[str, str]] = {"triage": {"triage_note": "triage_note.md"},
                                       "discovery": {"handoff": "handoff.md"}}
    if answers:
        arts["ask_owner"] = {"answers": str(held)}
    ctx = CheckContext(unit="discovery", workdir=work, request={"task_id": "T-7"}, git=GitFacts(),
                       artifacts=arts, allow=SPEC.allow_commands, out_dir=tmp / "out")
    res, _ = run_check(SPEC.units["discovery"].gate, ctx)
    return res


def _of(res: Any) -> list[Any]:
    return [f for f in res.findings if f.criterion == CRIT]


def test_the_fixture_answers_file_has_the_form_the_engine_writes(tmp_path: Path) -> None:  # OWQ-AC12
    for fixture in sorted(CASES.glob("must-*/*")):
        doc = json.loads((fixture / "answers.json").read_text(encoding="utf-8"))
        written = tmp_path / fixture.name / "answers.json"
        asking.store(written, "ask_owner", doc["answers"], done=True, defaulted=doc["defaulted"])
        assert json.loads(written.read_text(encoding="utf-8")) == doc, fixture.name
        assert asking.read_answers(written) == (doc["answers"], doc["defaulted"])


def test_owq_ac12_a_hand_off_on_the_answer_passes_and_a_defaulted_question_may_be_assumed(tmp_path: Path) -> None:
    # OWQ-AC12, ts-dis-answered: U2 and G1 took their default and U2 is recorded as assumed; U1 is closed on `b`
    res = _check(CASES / "must-pass" / "answer-kept", tmp_path)
    assert [f.status for f in _of(res)] == ["pass"]
    assert res.result == "PASS", [(f.criterion, f.place, f.message) for f in res.findings if f.status == "fail"]


@pytest.mark.parametrize(("case", "said"), [("assumed-for-an-answer", "Assumed:"),
                                            ("default-for-an-answer", "default taken"),
                                            ("other-option-for-an-answer", "option `a`")])
def test_owq_ac12_a_hand_off_off_the_answer_fails_and_names_the_question(case: str, said: str, tmp_path: Path) -> None:
    # OWQ-AC12, ts-dis-answered
    res = _check(CASES / "must-fail" / case, tmp_path)
    found = _of(res)
    assert res.result == "FAIL" and found and all(f.status == "fail" for f in found)
    assert {f.place for f in found} == {"U1"}
    assert all("U1" in f.message and "`b`" in f.message for f in found)
    assert any(said in f.message for f in found), [f.message for f in found]
    assert [f.criterion for f in res.findings if f.status == "fail"] == [CRIT] * len(found)


def test_owq_ac12_an_answered_question_left_open_fails(tmp_path: Path) -> None:  # OWQ-AC12, ts-dis-answered
    work = tmp_path / "case"
    shutil.copytree(CASES / "must-pass" / "answer-kept", work)
    hand = work / "handoff.md"
    hand.write_text(hand.read_text(encoding="utf-8").replace(
        "## Open questions\n\n- None", "## Open questions\n\n- U1: 3 or 5 attempts? Until answered: a"), encoding="utf-8")
    found = _of(_check(work, tmp_path / "run"))
    assert [(f.status, f.place) for f in found] == [("fail", "U1")] and "open" in found[0].message


def test_a_run_with_no_pause_has_no_answers_to_compare(tmp_path: Path) -> None:  # OWQ-AC12, ts-dis-answered
    res = _check(CASES / "must-fail" / "assumed-for-an-answer", tmp_path, answers=False)
    assert [f.status for f in _of(res)] == ["n_a"] and res.result == "PASS"


def test_a_question_every_value_took_by_default_may_be_assumed(tmp_path: Path) -> None:  # OWQ-AC12, ts-dis-answered
    work = tmp_path / "case"
    shutil.copytree(CASES / "must-fail" / "assumed-for-an-answer", work)
    doc = json.loads((work / "answers.json").read_text(encoding="utf-8"))
    doc["defaulted"] = ["u1", "u2", "g1"]
    doc["answers"]["u1"] = "a"
    (work / "answers.json").write_text(json.dumps(doc), encoding="utf-8")
    assert [f.status for f in _of(_check(work, tmp_path / "run"))] == ["pass"]


# -- OWQ-AC13: the briefs of discovery and its judge after an answered pause ------------------------------------------


class Briefs(pause.Stand):
    """The stand-in of the pause tests that also keeps the prompt of each discovery session and judge."""

    def __init__(self, note: str) -> None:
        super().__init__(note)
        self.prompts: dict[str, str] = {}

    def run_step(self, req: SessionRequest, sink: Any) -> SessionResult:
        if req.session_key.split(".")[0] == "discovery":
            self.prompts.setdefault("step", req.prompt)
        return super().run_step(req, sink)

    def run_judge(self, req: SessionRequest, views: Any, sink: Any) -> SessionResult:
        if req.session_key.split(".")[0] == "discovery":
            self.prompts.setdefault("judge", req.prompt)
        return super().run_judge(req, views, sink)


def test_owq_ac13_the_briefs_hold_the_answers_and_no_path_of_the_state(tmp_path: Path) -> None:
    # OWQ-AC13: G2 answered `b`; at the deadline G1 and G3 took their default
    repo = pause._repo(tmp_path / "repo")
    ex = Briefs(pause.THREE)
    assert pause._begin(repo, ex).exit_code == pause.ExitCode.PAUSED
    pause._again(repo, ex, answers={"g2": "b"})
    pause._expire(repo)
    pause._again(repo, ex, apply_deadline=True)
    assert set(ex.prompts) == {"step", "judge"}
    root = str(state_root_path(repo))
    for who, text in ex.prompts.items():
        assert "g2: b" in text, who
        assert "Names that took their default: g1, g3" in text, who
        assert [ln for ln in text.splitlines() if root in ln] == [], who
        assert "answers file" not in text.lower() and "ask_owner.json" not in text, who
    assert "There is no file of answers to open" in ex.prompts["step"]
    assert "They are not a file; open none for them" in ex.prompts["judge"]
