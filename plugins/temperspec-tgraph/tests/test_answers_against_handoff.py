"""The discovery check compares the hand-off with the owner's answers (spec `discovery`, criterion ts-dis-uncertain;
spec `owner-questions`, OWQ-B9 and OWQ-B10), and the discovery briefs say the answers are given, not a file to open."""

from __future__ import annotations

import importlib
import json
import time
from pathlib import Path
from typing import Any

import pytest
from tempergraph.package.loader import load_package
from tempergraph.run import asking
from tempergraph.run.checks import CheckContext, GitFacts, run_check

ROOT = Path(__file__).resolve().parents[1]
SPEC = load_package(ROOT).spec
checks = importlib.import_module("tgwf_temperspec.checks")
# The engine's fixture runner names no ask unit's answers file as an artifact, so these fixtures live beside it.
DISCOVERY = ROOT / "evals" / "answers"
FAILING = {
    "assumes-an-answered-question": "U1",
    "default-for-an-answered-decision": "G1",
    "another-value-for-an-answered-question": "U1",
}


def _check(work: Path, answers: bool = True) -> list[Any]:
    arts = {"discovery": {"handoff": "handoff.md"}, "triage": {"triage_note": "triage_note.md"}}
    if answers:
        arts["ask_owner"] = {"answers": "answers.json"}
    ctx = CheckContext(unit="discovery", workdir=work, request={}, artifacts=arts, git=GitFacts(),
                       allow=SPEC.allow_commands, out_dir=work.parent / f"{work.name}.out",
                       deadline_at=time.monotonic() + 60)
    res = run_check(SPEC.units["discovery"].gate, ctx)[0]
    return [f for f in res.findings if f.criterion == "ts-dis-uncertain"]


def _copy(src: Path, dst: Path) -> Path:
    for f in sorted(p for p in src.rglob("*") if p.is_file()):
        (dst / f.relative_to(src)).parent.mkdir(parents=True, exist_ok=True)
        (dst / f.relative_to(src)).write_bytes(f.read_bytes())
    return dst


def test_a_hand_off_that_keeps_the_owners_answers_passes(tmp_path: Path) -> None:  # ts-dis-uncertain
    found = _check(_copy(DISCOVERY / "must-pass" / "5-answers-kept", tmp_path / "w"))
    assert found and all(f.status == "pass" for f in found), [f.message for f in found]


@pytest.mark.parametrize("name", sorted(FAILING))
def test_a_hand_off_against_an_answer_fails_and_names_the_question(name: str, tmp_path: Path) -> None:  # ts-dis-uncertain
    found = _check(_copy(DISCOVERY / "must-fail" / name, tmp_path / "w"))
    failed = [f for f in found if f.status == "fail"]
    assert [f.place for f in failed] == [FAILING[name]], [f.message for f in found]
    assert FAILING[name] in failed[0].message and "owner answered" in failed[0].message


def test_a_question_the_owner_did_not_answer_may_still_be_assumed(tmp_path: Path) -> None:  # ts-dis-uncertain
    work = _copy(DISCOVERY / "must-fail" / "assumes-an-answered-question", tmp_path / "w")
    doc = json.loads((work / "answers.json").read_text(encoding="utf-8"))
    doc["defaulted"] = ["u1"]
    (work / "answers.json").write_text(json.dumps(doc), encoding="utf-8")
    assert not [f for f in _check(work) if f.status == "fail"]


def test_a_run_with_no_pause_compares_nothing(tmp_path: Path) -> None:  # ts-dis-uncertain
    work = _copy(DISCOVERY / "must-fail" / "assumes-an-answered-question", tmp_path / "w")
    assert not [f for f in _check(work, answers=False) if f.status == "fail"]


def test_the_briefs_say_the_answers_are_given_and_name_no_file() -> None:  # ts-dis-uncertain
    prompt = " ".join((ROOT / "prompts" / "discovery.md").read_text(encoding="utf-8").split())
    judge = " ".join((ROOT / "judges" / "discovery.md").read_text(encoding="utf-8").split())
    assert "answers file" not in prompt and "answers file" not in judge
    assert "given in full" in prompt and "open no file for them" in prompt
    assert "given in full" in judge and "Assumed" in judge


def test_the_answers_a_session_is_given_hold_each_answer_and_no_path() -> None:  # ts-dis-uncertain
    text = asking.answers_text({"g1": "b", "u1": "78"}, ["g2"])
    assert "g1: b" in text and "u1: 78" in text and "Names that took their default: g2" in text
    assert "/" not in text and "answers.json" not in text
    assert "{answers}" in (ROOT / "prompts" / "discovery.md").read_text(encoding="utf-8")
