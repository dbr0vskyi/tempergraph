"""Assertions on what the step returned and on a path holding the task id (STC-B13, STC-B14, EVS-B39; AC 4, AC 8)."""

from __future__ import annotations

import dataclasses
import json
import re
from pathlib import Path
from typing import Any

import pytest

from tempergraph.api import CheckResult, Contest, Gate, Judge, Routing, Script, Slot, Step, Value, Workflow
from tempergraph.contracts import CheckFinding, SessionRequest, SessionResult
from tempergraph.executors.standins import answer, standin
from tempergraph.improve import suites

from .fixtures.workflows import crit, named
from .test_run import judge, registry


def outcome(ctx: Any) -> CheckResult:
    ok = not (ctx.workdir / "mode.txt").is_file()
    status = "pass" if ok else "fail"
    return CheckResult(result="PASS" if ok else "FAIL", evidence="read", findings=[
        CheckFinding(status=status, criterion="c-read", message="" if ok else "not so")])


def package(root: Path) -> Any:
    def step(**kw: Any) -> Any:
        return Step(prompt="Write docs/{task_id}.md for {request}", tools=["read", "write"],
                    produces={"verdict": Value(optional=True)},
                    gate=Gate(check=outcome, judge=Judge(stance="V."), criteria=[crit("c-read")], retry_budget=1), **kw)

    once = Script(run=["git", "rm", "-q", "--cached", "docs/notes.md"])  # fails the second time: no session starts
    units = {"v": step(), "s": step(before=[once]),
             "k": Contest(step=step(), slots=[Slot("first"), Slot("last")], concurrency=1)}
    spec = named(Workflow(order=list(units), units=units, issue_repository="acme/x", allow_commands=["git"],
                          routing=Routing(description="A step that answers")))
    return dataclasses.replace(spec, package_root=root)


def case(root: Path, unit: str, fail: bool = False, **doc: Any) -> None:
    folder = root / "evals" / "steps" / unit / "one"
    (folder / "workspace" / "docs").mkdir(parents=True)
    (folder / "workspace" / "docs" / "notes.md").write_text("notes")
    if fail:
        (folder / "workspace" / "mode.txt").write_text("fail")
    (folder / "case.json").write_text(json.dumps({"inputs": {"request": "x"}, "trials": 1, "covered": True, **doc}))


def says(text: str) -> SessionResult:
    return answer(text, session_id="s")


def writes(name: str | None = None) -> Any:
    """A step that writes the file its prompt names, or `name` instead."""
    def reply(req: SessionRequest) -> SessionResult:
        found = re.search(r"docs/([\w.-]+)\.md", req.prompt)
        assert found is not None
        (req.workdir / "docs" / f"{name or found.group(1)}.md").write_text("done")
        return says("Done.")
    return reply


def trial(root: Path, steps: list[Any], judges: int = 1) -> tuple[dict[str, Any], Any]:
    ex = standin("claude", steps=steps, judges=[judge()] * judges)
    got = suites.run(package(root), "step", root / "state", registry=registry(ex), executor=ex,
                     judge_state=lambda u: "accepted")
    assert got["invalid"] == []
    (row,) = got["results"]
    return row, ex


@pytest.mark.parametrize(("reply", "expect", "failures"), [
    ("ARTIFACT verdict: yes", [{"value": "verdict"}, {"value": "verdict", "pattern": "^yes$"},
                               {"value": "other", "absent": True}], []),
    ("ARTIFACT verdict: yes", [{"value": "other"}, {"value": "verdict", "absent": True},
                               {"value": "other", "pattern": "yes"}], ["0:value", "1:value", "2:value"]),
    ("ARTIFACT verdict: yesterday", [{"value": "verdict", "pattern": "^yes$"}], ["0:value"]),
])
def test_an_assertion_reads_a_value_the_step_returned(tmp_path: Path, reply: str, expect: list[Any],
                                                      failures: list[str]) -> None:  # STC-AC11, AC 4, AC 8
    case(tmp_path, "v", expect=expect)
    row, ex = trial(tmp_path, [says(reply)])
    assert (row["failures"], row["status"]) == (failures, "failed" if failures else "passed"), row
    assert [c.kind for c in ex.calls] == ["step", "judge"]  # read by code, with no further model call


@pytest.mark.parametrize(("name", "failures"), [(None, []), ("x", ["0:path"])])
def test_a_path_holds_the_task_id(tmp_path: Path, name: str | None, failures: list[str]) -> None:
    # STC-AC11, AC 4, AC 8
    case(tmp_path, "v", expect=[{"path": "docs/{task_id}.md"}])
    row, ex = trial(tmp_path, [writes(name)])
    assert row["failures"] == failures, row
    assert [c.kind for c in ex.calls] == ["step", "judge"]


def test_a_last_attempt_with_no_session_returns_nothing(tmp_path: Path) -> None:  # STC-AC11, AC 4
    case(tmp_path, "s", fail=True, expect_end="blocked",
         expect=[{"value": "verdict"}, {"value": "verdict", "absent": True}])
    row, ex = trial(tmp_path, [says("ARTIFACT verdict: yes")], judges=0)
    assert (row["status"], row["failures"]) == ("failed", ["0:value"]), row
    assert [c.kind for c in ex.calls] == ["step"]


def test_a_contest_is_read_on_what_the_picked_slot_returned(tmp_path: Path) -> None:  # STC-AC18, AC 4
    case(tmp_path, "k", expect=[{"value": "verdict", "pattern": "^yes$"}])
    # both slots pass and the earlier one is picked, though the later one is the last to run
    row, ex = trial(tmp_path, [says("ARTIFACT verdict: yes"), says("ARTIFACT verdict: no")], judges=2)
    assert (row["status"], row["failures"]) == ("passed", []), row
    assert [c.kind for c in ex.calls] == ["step", "step", "judge", "judge"]


def test_a_contest_with_no_slot_picked_returns_nothing(tmp_path: Path) -> None:  # STC-AC18, AC 4
    case(tmp_path, "k", fail=True, expect_end="blocked",
         expect=[{"value": "verdict"}, {"value": "verdict", "absent": True}])
    row, _ = trial(tmp_path, [says("ARTIFACT verdict: yes")] * 4, judges=0)
    assert (row["status"], row["failures"]) == ("failed", ["0:value"]), row


def test_an_assertion_that_cannot_be_checked_fails(tmp_path: Path) -> None:  # EVS-AC21 (guard)
    def reply(req: SessionRequest) -> SessionResult:
        (req.workdir.parent / "outside.md").write_text("there")
        return says("Done.")

    case(tmp_path, "v", expect=[{"path": "../outside.md"}, {"file": "docs/notes.md"}])
    row, _ = trial(tmp_path, [reply])
    assert row["status"] == "failed"
    assert [f.split(":")[0] for f in row["failures"]] == ["0", "1"]
