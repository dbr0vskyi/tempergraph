"""A `BLOCKED:` line whose only text is `none` is no blocker (PRM-B16, PRM-AC12)."""

from __future__ import annotations

import json

import pytest

from tempergraph.render.output import parse_output

NONE_LINES = ["BLOCKED: none", "BLOCKED: None", "BLOCKED: NONE.", "`BLOCKED: none`", "BLOCKED: `none`"]


@pytest.mark.parametrize("line", NONE_LINES)
def test_a_none_line_is_no_blocker_and_the_other_lines_are_read(line: str) -> None:
    """PRM-AC12"""
    below = parse_output(f"Done.\nARTIFACT a: one.md\n{line}", {"a": "file"})
    assert below.blocked is None
    assert below.artifacts == {"a": "one.md"}
    above = parse_output(f"Done.\n{line}\nARTIFACT a: two.md", {"a": "file"})
    assert above.blocked is None
    assert above.artifacts == {"a": "two.md"}
    assert below.blocked_dropped == 1 and above.blocked_dropped == 1


def test_a_none_line_after_a_text_line_ends_the_tail_as_before() -> None:
    """PRM-AC12"""
    out = parse_output("ARTIFACT a: early.md\nBLOCKED: none\nmore text", {"a": "file"})
    assert out.artifacts == {} and out.blocked is None and out.blocked_dropped == 0


@pytest.mark.parametrize("line,text", [
    ("BLOCKED: none needed", "none needed"),
    ("BLOCKED: n/a", "n/a"),
    ("BLOCKED:", "blocked"),
])
def test_any_other_text_stays_a_blocker(line: str, text: str) -> None:
    """PRM-AC12"""
    out = parse_output(f"x\n{line}", {})
    assert out.blocked == text and out.blocked_dropped == 0


@pytest.mark.parametrize("order", ["real_first", "none_first"])
def test_a_none_line_beside_a_real_blocker_changes_nothing(order: str) -> None:
    """PRM-AC12"""
    lines = ["BLOCKED: need the key", "BLOCKED: none"]
    if order == "none_first":
        lines.reverse()
    out = parse_output("x\n" + "\n".join(lines), {})
    assert out.blocked == "need the key"


def test_a_none_line_beside_an_upstream_claim() -> None:
    """PRM-AC12"""
    ok = parse_output("x\nUPSTREAM draft: wrong file\nBLOCKED: none", {}, upstream_allowed=("draft",))
    assert ok.upstream == ("draft", "wrong file") and ok.blocked is None
    ok2 = parse_output("x\nBLOCKED: none\nUPSTREAM draft: wrong file", {}, upstream_allowed=("draft",))
    assert ok2.upstream == ("draft", "wrong file") and ok2.blocked is None
    bad = parse_output("x\nBLOCKED: none\nUPSTREAM plan: wrong", {}, upstream_allowed=("draft",))
    assert bad.upstream is None and bad.blocked == "upstream claim on plan: wrong"


# --- stand-in runs (PRM-B17, PRM-AC13) -----------------------------------------------------------------------------

import dataclasses  # noqa: E402
from pathlib import Path  # noqa: E402
from typing import Any  # noqa: E402

from tempergraph.api import Gate, Judge, Routing, Step, Workflow  # noqa: E402
from tempergraph.constants import ExitCode  # noqa: E402
from tempergraph.executors.standins import answer, standin  # noqa: E402

from .fixtures.workflows import crit, named  # noqa: E402
from .test_cli import cli  # noqa: E402
from .test_run import MET, go, judge, records  # noqa: E402


def _wf() -> Any:
    unit = Step(prompt="Write the note for {request}", tools=["read"], produces={"note": "file"},
                gate=Gate(judge=Judge(stance="Verify.", references=["note"]), criteria=[crit("c1")]))
    return named(Workflow(order=["w"], units={"w": unit}, issue_repository="acme/notes",
                          routing=Routing(description="One step")))


def _say(tail: str) -> Any:
    return answer("Done.\nARTIFACT note: n.md\n" + tail, session_id="s")


def _dropped(repo: Path, task: str) -> list[dict[str, Any]]:
    return [r for r in records(repo, task) if r["kind"] == "blocked_line_dropped"]


@pytest.mark.parametrize("tail", ["BLOCKED: none", "BLOCKED: none\nBLOCKED: None."])
def test_prm_ac13_a_dropped_line_gives_one_record_and_no_pause(repo: Path, tail: str) -> None:
    """PRM-AC13"""
    ex = standin("claude", steps=[_say(tail)], judges=[judge(MET)])
    out = go(repo, ex, _wf(), task="B-1")
    assert out.exit_code is ExitCode.FINISHED, out.message
    (rec,) = _dropped(repo, "B-1")
    assert rec["unit"] == "w" and "attempt" in rec
    assert "n.md" not in str(rec) and "BLOCKED" not in str(rec)
    assert not [r for r in records(repo, "B-1") if r["kind"] == "pause"]


def test_prm_ac13_a_real_blocker_has_no_record_and_pauses(repo: Path) -> None:
    """PRM-AC13"""
    ex = standin("claude", steps=[_say("BLOCKED: need the key")], judges=[judge(MET)])
    out = go(repo, ex, _wf(), task="B-2")
    assert out.exit_code is ExitCode.PAUSED, out.message
    assert _dropped(repo, "B-2") == []


def test_prm_ac13_a_session_that_did_not_end_ok_still_gives_the_record(repo: Path) -> None:
    """PRM-AC13"""
    bad = dataclasses.replace(_say("BLOCKED: none"), ok=False, timed_out=True)
    ex = standin("claude", steps=[bad, _say("")], judges=[judge(MET)])
    go(repo, ex, _wf(), task="B-3")
    assert len(_dropped(repo, "B-3")) == 1


@pytest.mark.parametrize("tail", ["BLOCKED: none", "`BLOCKED: none`", "BLOCKED: NONE."])
def test_ac3_prm_ac12_a_run_whose_step_ends_with_a_none_line_is_not_paused(repo: Path, tail: str) -> None:
    """AC 3, PRM-AC12: the run is not paused for the line and the step's other lines are still read."""
    ex = standin("claude", steps=[_say(tail)], judges=[judge(MET)])
    out = go(repo, ex, _wf(), task="B-5")
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert not [r for r in records(repo, "B-5") if r["kind"] == "pause"]


def test_ac4_prm_ac12_prm_ac13_only_a_none_line_is_dropped_and_the_events_verb_shows_it(repo: Path) -> None:
    """AC 4, PRM-AC12, PRM-AC13: other text and an empty line stay blockers; a none line is recorded and listed."""
    for task, tail in (("B-6", "BLOCKED: none needed"), ("B-7", "BLOCKED:")):
        ex = standin("claude", steps=[_say(tail)], judges=[judge(MET)])
        assert go(repo, ex, _wf(), task=task).exit_code is ExitCode.PAUSED
        assert _dropped(repo, task) == []
    ex = standin("claude", steps=[_say("BLOCKED: none")], judges=[judge(MET)])
    assert go(repo, ex, _wf(), task="B-8").exit_code is ExitCode.FINISHED
    code, out, err = cli(repo, None, "events", "demo/B-8", "--json")
    assert code == 0, err
    lines = [json.loads(ln) for ln in out.splitlines()] if isinstance(out, str) else [out]
    assert [r["kind"] for r in lines].count("blocked_line_dropped") == 1


def test_prm_ac13_the_events_verb_lists_the_record(repo: Path) -> None:
    """PRM-AC13"""
    ex = standin("claude", steps=[_say("BLOCKED: none")], judges=[judge(MET)])
    assert go(repo, ex, _wf(), task="B-4").exit_code is ExitCode.FINISHED
    code, out, err = cli(repo, None, "events", "demo/B-4", "--json")
    assert code == 0, err
    lines = [json.loads(ln) for ln in out.splitlines()] if isinstance(out, str) else [out]
    assert [r["kind"] for r in lines].count("blocked_line_dropped") == 1
