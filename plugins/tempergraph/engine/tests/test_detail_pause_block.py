"""The `pause` block of the detail document: its facts (RDD-B22), that it is never null for a paused thread
(RDD-B23) and its `lines` (RDD-B24).

The two real threads of 2026-11-27 whose block was empty are not named in the task, so no real run record could be
read: each fixture below is built from the shape the code produces (the payload `pause_payload` writes, the `pause`
record `nodes.py` writes, the checkpoint's `pause` channel and the status row's pending gate), and the block is built
by `observe.detail._pause` from exactly those inputs. Fixture by source: the interrupt (gate escalation, approval,
input, one item of a map, a child run's pause), the checkpoint's pause entry (a map item's slot), the last `pause`
record (an operator's breakpoint) and the status row's pending gate (all three empty).
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from tempergraph.durability.checkpoint import Snapshot
from tempergraph.observe.detail import _pause, detail
from tempergraph.store.layout import state_root_path

from .fixtures.workflows import two_step
from .test_cli import cli
from .test_detail import fixture_run

NOW = datetime(2026, 11, 29, 12, 0, tzinfo=UTC)
RESUME = "tempergraph resume demo T-1 --decision <proceed|retry|stop> --reason <other>"
WORDS = ["proceed", "retry", "back:draft", "stop"]
REASON_KEYS = ("tool_access", "guard", "repeated", "escalation", "winner", "questions", "command_killed")


def payload(**kw: Any) -> dict[str, Any]:
    """What `pause_payload` writes for a gate escalation, with the keys of `kw` changed or added."""
    base: dict[str, Any] = {"kind": "escalation", "unit": "review", "item": None, "reason": "judge_unresolved",
                            "artifacts": [], "rubric": [], "blockers": [], "blockers_left_out": 0,
                            "decisions": WORDS, "workspace": None, "resume": RESUME}
    base.update(kw)
    return base


def row(*gates: dict[str, Any], state: str = "paused") -> dict[str, Any]:
    return {"state": state, "pending_gates": list(gates)}


def block(snap: Snapshot, status: dict[str, Any], rec: dict[str, Any] | None = None) -> dict[str, Any] | None:
    return _pause(two_step(), status, snap, rec, NOW)


def interrupt(p: dict[str, Any], unit: str = "review") -> Snapshot:
    return Snapshot(exists=True, interrupts=((f"{unit}.human", p),))


FINDINGS = [{"criterion": "c-file", "place": "a.py:3", "problem": "the file is missing", "fix": "write it"},
            {"criterion": "c-text", "problem": "the text is short"}]


def test_rdd_ac12_a_gate_escalation_holds_its_blockers_whole() -> None:  # RDD-AC12
    long = "x" * 600
    p = payload(reason="environmental", blockers=[{**FINDINGS[0], "problem": long}, FINDINGS[1]], blockers_left_out=3)
    got = block(interrupt(p), row({"unit": "review", "kind": "escalation", "resume": RESUME}))
    assert got is not None
    assert got["unit"] == "review" and got["kind"] == "escalation" and got["item"] is None
    assert got["reason"] == "environmental" and got["blockers_left_out"] == 3
    assert [b["criterion"] for b in got["blockers"]] == ["c-file", "c-text"]
    assert got["blockers"][0]["problem"] == long  # not clipped to 200
    assert got["blockers"][0]["fix"] == "write it"
    assert got["decisions"] == WORDS and got["resume"] == [RESUME]
    assert {"question", "artifacts", "waiting_since", "waiting_s"} <= set(got)  # what the block held before
    assert not set(REASON_KEYS) & set(got)  # a payload with none of the reason fields gives none of the keys


def test_rdd_ac12_each_reason_field_is_copied_when_the_payload_holds_it() -> None:  # RDD-AC12
    held = {
        "tool_access": [{"name": "Read", "capability": "read", "class": "outside_workspace", "path_class": "outside"}],
        "guard": {"reason": "outside_call", "tool": "Bash", "subagent": False, "prefix": "undeclared"},
        "repeated": [{"criterion": "c-file"}],
        "escalation": {"rung": 1},
        "winner": None,  # a null the payload holds is kept
        "questions": [{"name": "q", "answered": False}],
        "command_killed": [{"prefix": "make test", "cwd": None, "at_base": False, "limit_s": 5, "elapsed_s": 5.1,
                            "last_finished_s": None}],
    }
    for key, value in held.items():
        got = block(interrupt(payload(**{key: value})), row())
        assert got is not None and got[key] == value
        assert not (set(REASON_KEYS) - {key}) & set(got), key
    item = block(interrupt(payload(item="a", slot="review.a")), row())
    assert item is not None and item["item"] == "a"


def test_rdd_ac13_a_pause_from_each_source_is_never_null() -> None:  # RDD-AC13
    gate = {"unit": "review", "kind": "escalation", "resume": RESUME}
    cases: dict[str, tuple[Snapshot, dict[str, Any] | None, dict[str, Any]]] = {
        "escalation": (interrupt(payload()), None, gate),
        "approval": (interrupt(payload(kind="approval", reason="approval", decisions=["proceed", "retry", "stop"])),
                     None, {**gate, "kind": "approval"}),
        "input": (interrupt(payload(kind="input", reason="input", decisions=["proceed", "stop"],
                                    questions=[{"name": "n"}])), None, {**gate, "kind": "input"}),
        "map item": (interrupt(payload(item="a", slot="review.a"), "review.a"), None, gate),
        "child run": (interrupt(payload(unit="child/inner")), None, gate),
    }
    for name, (snap, rec, status) in cases.items():
        got = block(snap, row(status), rec)
        assert got is not None, name
        assert got["unit"] and got["kind"] and got["reason"] and got["decisions"], name
    child = block(cases["child run"][0], row(gate))
    assert child is not None and child["unit"] == "child/inner"


def test_rdd_ac13_the_checkpoint_pause_entry_serves_a_pause_with_no_interrupt() -> None:  # RDD-AC13
    entry = payload(item="a", slot="review.a", reason="judge_unresolved", blockers=[FINDINGS[0]])
    snap = Snapshot(exists=True, values={"pause": {"review": None, "review.a": entry}})
    rec = {"ts": "2026-11-29T11:00:00+00:00", "unit": "review", "item": "b", "pause_kind": "escalation",
           "decisions": ["stop"], "resume": "other", "reason": "other"}
    got = block(snap, row({"unit": "review.a", "item": "a", "kind": "escalation", "resume": RESUME}), rec)
    assert got is not None and got["item"] == "a" and got["reason"] == "judge_unresolved"
    assert got["decisions"] == WORDS and [b["criterion"] for b in got["blockers"]] == ["c-file"]  # whole, never merged
    assert got["resume"] == [RESUME]


def test_rdd_ac13_a_breakpoint_reads_the_last_pause_record() -> None:  # RDD-AC13
    rec = {"ts": "2026-11-29T11:00:00+00:00", "unit": "review", "item": None, "pause_kind": "breakpoint",
           "decisions": ["proceed", "stop"], "resume": "tempergraph resume demo T-1", "reason": "breakpoint"}
    got = block(Snapshot(exists=True), row({"unit": "review", "item": None, "kind": "breakpoint", "resume": "g"}), rec)
    assert got is not None
    assert got["unit"] == "review" and got["kind"] == "breakpoint" and got["reason"] == "breakpoint"
    assert got["decisions"] == ["proceed", "stop"]
    assert got["blockers"] == [] and got["blockers_left_out"] == 0 and got["question"] is None
    assert got["artifacts"] == [] and got["lines"] == []
    assert got["waiting_since"] == "2026-11-29T11:00:00+00:00" and got["waiting_s"] == 3600.0


def test_rdd_ac13_the_record_gives_its_reason_fields_and_with_no_source_the_gate_gives_the_rest() -> None:  # RDD-AC13
    guard = {"reason": "outside_call", "tool": "Bash", "subagent": True, "prefix": "undeclared"}
    access = [{"name": "Read", "capability": "read", "class": "outside_workspace", "path_class": "outside"}]
    rec = {"ts": "2026-11-29T11:00:00+00:00", "unit": "review", "pause_kind": "escalation", "decisions": WORDS,
           "resume": RESUME, "reason": "guard:outside_call:Bash", "guard": guard, "tool_access": access}
    got = block(Snapshot(exists=True), row({"unit": "review", "kind": "escalation", "resume": RESUME}), rec)
    assert got is not None and got["guard"] == guard and got["tool_access"] == access
    bare = block(Snapshot(exists=True), row({"unit": "review", "item": None, "kind": "approval", "resume": RESUME}))
    assert bare is not None
    assert (bare["unit"], bare["kind"], bare["resume"]) == ("review", "approval", [RESUME])
    assert bare["reason"] is None and bare["decisions"] == [] and bare["waiting_since"] is None
    assert block(Snapshot(exists=True), row()) is not None  # a paused thread with nothing at all still has a block


def test_rdd_ac13_a_thread_that_is_not_paused_keeps_a_null_pause() -> None:  # RDD-AC13
    assert block(interrupt(payload()), row(state="running")) is None
    assert block(Snapshot(exists=True), row(state="finished")) is None


def test_rdd_ac14_lines_one_for_each_blocker_guard_and_refusal() -> None:  # RDD-AC14
    access = [{"name": "Read", "capability": "read", "class": "outside_workspace", "path_class": "outside"},
              {"name": "Bash", "capability": "shell", "class": "command", "prefix": "undeclared"}]
    guard = {"reason": "outside_call", "tool": "Bash", "subagent": False, "prefix": None}
    got = block(interrupt(payload(blockers=FINDINGS, tool_access=access, guard=guard, blockers_left_out=4)), row())
    assert got is not None
    lines = got["lines"]
    assert lines[0].startswith("1. ") and "c-file" in lines[0] and "a.py:3" in lines[0]
    assert "the file is missing" in lines[0] and "write it" in lines[0]
    assert lines[1].startswith("2. ") and "c-text" in lines[1] and "the text is short" in lines[1]
    assert "fix" not in lines[1]
    assert len(lines) == 2 + 1 + 2
    assert "outside_call" in lines[2] and "Bash" in lines[2] and "subagent" in lines[2]
    assert "Read" in lines[3] and "outside_workspace" in lines[3] and "outside" in lines[3]
    assert "Bash" in lines[4] and "command" in lines[4] and "undeclared" in lines[4]
    assert not any("left" in ln and "4" in ln for ln in lines)  # no line for `blockers_left_out`


def test_rdd_ac14_a_blocker_of_several_lines_reads_as_one_line() -> None:  # RDD-AC14
    many = [{"criterion": "c-file", "problem": "missing", "fix": "run this:\n  make spec\nthen commit"}]
    got = block(interrupt(payload(blockers=many)), row())
    assert got is not None and got["lines"] == ["1. [c-file]: missing (fix: run this: make spec then commit)"]
    assert got["blockers"][0]["fix"] == many[0]["fix"]  # the block keeps the text as the pause holds it


def test_rdd_ac14_at_most_twenty_blocker_lines_and_none_for_an_approval() -> None:  # RDD-AC14
    many = [{"criterion": f"c{i}", "problem": "p"} for i in range(25)]
    got = block(interrupt(payload(blockers=many)), row())
    assert got is not None and len(got["lines"]) == 20 and got["lines"][19].startswith("20. ")
    assert len(got["blockers"]) == 25  # the block holds what the payload holds; the payload bounds it
    approval = block(interrupt(payload(kind="approval", reason="approval")), row())
    assert approval is not None and approval["lines"] == []


KILLED = [{"prefix": "make test", "cwd": "sub", "at_base": False, "limit_s": 600, "elapsed_s": 600.2,
           "last_finished_s": 412.5},
          {"prefix": "make lint", "cwd": None, "at_base": True, "limit_s": 600, "elapsed_s": 601.0,
           "last_finished_s": None}]


def test_kil_ac6_a_pause_for_killed_commands_holds_them_and_one_line_each() -> None:  # KIL-AC6, KIL-B8
    got = block(interrupt(payload(reason="command_killed", command_killed=KILLED)), row())
    assert got is not None and got["command_killed"] == KILLED
    assert len(got["lines"]) == 2
    first, second = got["lines"]
    assert "make test" in first and "sub" in first and "at base" not in first and "412.5" in first
    assert "make lint" in second and "at base" in second and "none recorded" in second
    assert "600" in first and "600.2" in first
    rec = {"ts": "2026-11-29T11:00:00+00:00", "unit": "review", "pause_kind": "escalation", "decisions": WORDS,
           "resume": RESUME, "reason": "command_killed", "command_killed": KILLED}
    from_record = block(Snapshot(exists=True), row({"unit": "review", "kind": "escalation", "resume": RESUME}), rec)
    assert from_record is not None and from_record["command_killed"] == KILLED and len(from_record["lines"]) == 2


def test_kil_ac6_a_pause_at_an_approval_has_no_command_killed_key() -> None:  # KIL-AC6, KIL-B8
    got = block(interrupt(payload(kind="approval", reason="approval")), row())
    assert got is not None and "command_killed" not in got


def test_rdd_ac12_a_real_paused_run_holds_the_new_keys_and_prints_lines_one_to_a_line(repo: Path) -> None:  # RDD-AC12, RDD-AC14
    fixture_run(repo)
    doc = detail(state_root_path(repo), two_step(), "demo/T-1")
    assert doc is not None and doc["pause"] is not None
    pause = doc["pause"]
    assert pause["kind"] == "escalation" and pause["unit"] == "review" and pause["item"] is None
    assert pause["reason"] and isinstance(pause["blockers"], list) and pause["blockers_left_out"] == 0
    assert isinstance(pause["lines"], list) and len(pause["lines"]) == len(pause["blockers"])
    code, one, err = cli(repo, None, "status", "demo/T-1", "--detail", "--json")
    assert code == 0, err
    assert one["pause"]["lines"] == pause["lines"]
    printed = json.dumps(one["pause"], indent=2).splitlines()  # the verb prints with indent 2: one element to a line
    for ln in pause["lines"]:
        assert any(p.strip().rstrip(",") == json.dumps(ln) for p in printed)
