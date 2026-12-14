"""A map's fault belongs to one visit (MAP-B18, MAP-AC16); the other map behaviours stay as they were (AC 4)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from tempergraph.constants import ExitCode
from tempergraph.executors.standins import answer, standin
from tempergraph.run.runner import resume

from .test_map import NO_SLEEP, THREE, by_item, item_ok, keys, mapped, no_phases, planner, recs, run
from .test_run import judge, registry, verdict_block


def _stopped(repo: Path, spec: Any, task: str) -> None:
    """A first visit whose list unit published a file that holds no list: the run stops with reason `map`."""
    out, _ = run(repo, spec, [planner("not json")], [judge()], task=task)
    assert out.exit_code is ExitCode.STOPPED and out.reason == "map", out.message


@pytest.mark.parametrize("decision", ["back:plan", "rewind:plan"])
def test_a_sequential_map_runs_its_items_after_an_unusable_list(repo: Path, decision: str) -> None:  # AC 1, MAP-AC16
    spec = mapped(item_gate={"back_targets": ["plan"]})
    _stopped(repo, spec, "M-1")
    ex = standin("claude", steps=[planner(THREE[:1]), item_ok(), answer("Joined.")],
                 judges=[judge(), judge(), judge()])
    done = resume(spec, "M-1", repo, registry(ex), decision=decision, settings=NO_SLEEP)
    assert done.exit_code is ExitCode.FINISHED, (done.message, keys(ex), recs(repo, "map_items"),
                                                 [(g["unit"], g.get("item"), g["token"]) for g in recs(repo, "gate")])
    assert "phase.p1.1.step" in keys(ex) or "phase.p1.2.step" in keys(ex)
    assert [c["item"] for c in recs(repo, "check") if c["unit"] == "phase"] or [
        g for g in recs(repo, "gate") if g["unit"] == "phase" and g.get("item") == "p1"]
    assert [g["token"] for g in recs(repo, "gate") if g["unit"] == "phase" and g.get("item") == "p1"][-1] != "STOP"


def test_a_sequential_map_that_again_reads_no_list_stops_naming_the_map(repo: Path) -> None:  # MAP-AC16
    spec = mapped(item_gate={"back_targets": ["plan"]})
    _stopped(repo, spec, "M-1")
    ex = standin("claude", steps=[planner("not json")], judges=[judge()])
    out = resume(spec, "M-1", repo, registry(ex), decision="back:plan", settings=NO_SLEEP)
    assert out.exit_code is ExitCode.STOPPED and out.reason == "map", out.message
    assert "phase" in out.message
    assert [r["error"] for r in recs(repo, "map_items")] == ["map_list_unreadable", "map_list_unreadable"]


def test_a_concurrent_map_runs_its_items_after_an_unusable_list(repo: Path) -> None:  # MAP-AC16
    spec = mapped(mode="concurrent", concurrency=2)
    _stopped(repo, spec, "M-1")
    ex = standin("claude", steps=[planner(THREE[:1]), item_ok(), answer("Joined.")],
                 judges=[judge(), judge(), judge()])
    done = resume(spec, "M-1", repo, registry(ex), decision="rewind:plan", settings=NO_SLEEP)  # a concurrent map takes no back target
    assert done.exit_code is ExitCode.FINISHED, done.message
    assert [k for k in keys(ex) if k.startswith("phase.p1.")]
    assert [g for g in recs(repo, "gate") if g["unit"] == "phase" and g.get("item") == "p1"]


def test_an_item_that_ends_early_on_a_later_visit_keeps_no_fault_of_the_stopped_one(repo: Path) -> None:  # MAP-AC16
    # the first item of the new visit fails before launch (its model is not declared): the record that says so
    # must not carry the unreadable-list fault of the stopped visit, so the run asks about the item, not the map
    spec = mapped(item_model=by_item, models=["small", "medium"], item_gate={"back_targets": ["plan"]})
    _stopped(repo, spec, "M-1")
    ex = standin("claude", steps=[planner([THREE[2]])], judges=[judge()])
    out = resume(spec, "M-1", repo, registry(ex), decision="back:plan", settings=NO_SLEEP)
    assert out.exit_code is ExitCode.PAUSED, (out.exit_code, out.reason, out.message)
    assert out.payload["reason"] == "workflow_fault" and out.payload["item"] == "p3", out.payload


def test_every_other_map_behaviour_is_as_before_ac4(repo: Path) -> None:  # AC 4
    # a readable list on a first visit
    out, ex = run(repo, mapped(), [planner(THREE[:2]), item_ok(), item_ok(), answer("Joined.")],
                  [judge()] * 4, task="A-1")
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert [g["token"] for g in recs(repo, "gate", "A-1") if g["unit"] == "phase"] == ["NEXT", "PROCEED"]
    # a list with no item under `on_empty: one_item`
    out, ex = run(repo, mapped(extract=no_phases, on_empty="one_item"),
                  [planner("# Plan"), item_ok(), answer("Joined.")], [judge()] * 3, task="A-2")
    assert out.exit_code is ExitCode.FINISHED and keys(ex) == ["plan.1.step", "phase.all.1.step", "join.1.step"]
    # a list that is too long
    out, ex = run(repo, mapped(max_items=20), [planner([f"i{n}" for n in range(25)])], [judge()], task="A-3")
    assert out.exit_code is ExitCode.STOPPED and out.reason == "map"
    (items,) = recs(repo, "map_items", "A-3")
    assert (items["count"], items["error"]) == (25, "map_too_many")
    # an empty list that skips
    out, ex = run(repo, mapped(extract=no_phases, on_empty="skip"), [planner("x"), answer("Joined.")],
                  [judge(), judge()], task="A-4")
    assert out.exit_code is ExitCode.FINISHED and keys(ex) == ["plan.1.step", "join.1.step"]
    # a map entered a second time after its items passed: the attempt counters go on, no retry is spent
    steps = [planner(THREE[:2]), item_ok(), item_ok(), answer("Joined."),
             planner([THREE[0], THREE[2]]), item_ok(), item_ok(), answer("Joined.")]
    judges = [judge(), judge(), judge(), judge(verdict_block("UNMET", defect_in="phases")),
              judge(), judge(), judge(), judge()]
    out, ex = run(repo, mapped(), steps, judges, task="A-5")
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert keys(ex) == ["plan.1.step", "phase.p1.1.step", "phase.p2.1.step", "join.1.step",
                        "plan.2.step", "phase.p1.2.step", "phase.p3.1.step", "join.2.step"]
    assert not [k for k in keys(ex) if k.endswith(".retry")]
    assert [r["ids"] for r in recs(repo, "map_items", "A-5")] == [["p1", "p2"], ["p1", "p3"]]
    assert all(r.get("error") is None for r in recs(repo, "map_items", "A-5"))
    assert [g["token"] for g in recs(repo, "gate", "A-5") if g["unit"] == "phase"] == ["NEXT", "PROCEED"] * 2
