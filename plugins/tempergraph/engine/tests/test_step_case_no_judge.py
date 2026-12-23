"""A step case of a unit with no judge is graded by code, and a judged case stays as it was (EVS-B32; AC 6 to AC 8)."""

from __future__ import annotations

import dataclasses
import json
from pathlib import Path
from typing import Any

from tempergraph.api import CheckResult, Gate, Judge, Map, Routing, Step, Workflow
from tempergraph.contracts import CheckFinding, SessionResult
from tempergraph.executors.standins import answer, standin
from tempergraph.improve import suites

from .fixtures.workflows import crit, named
from .test_run import judge, registry

ITEM = {"id": "p1", "text": "First phase"}


def outcome(ctx: Any) -> CheckResult:
    ok = not (ctx.workdir / "fail").is_file()
    status = "pass" if ok else "fail"
    return CheckResult(result="PASS" if ok else "FAIL", evidence="read", findings=[
        CheckFinding(status=status, criterion="c-read", message="" if ok else "not so")])


def package(root: Path) -> Any:
    units = {
        "a": Step(prompt="A {request}", tools=["read", "write"], produces={"phases": "file"},
                  gate=Gate(check=outcome)),
        "j": Step(prompt="J {request}", tools=["read", "write"],
                  gate=Gate(check=outcome, judge=Judge(stance="V."), criteria=[crit("c-read")], back_targets=["a"])),
        "m": Map(items_from=("a", "phases"),
                 step=Step(prompt="Do {item}", tools=["read", "write"], gate=Gate(check=outcome))),
    }
    spec = named(Workflow(order=list(units), units=units, issue_repository="acme/x",
                          routing=Routing(description="Steps with and without a judge")))
    return dataclasses.replace(spec, package_root=root)


def case(root: Path, unit: str, case_id: str = "one", fail: bool = False, **doc: Any) -> None:
    folder = root / "evals" / "steps" / unit / case_id
    (folder / "workspace").mkdir(parents=True)
    (folder / "workspace" / "notes.md").write_text("notes")
    if fail:
        (folder / "workspace" / "fail").write_text("")
    (folder / "case.json").write_text(json.dumps({"inputs": {"request": "x"}, "trials": 1, **doc}))


def done(*_: Any) -> SessionResult:
    return answer("Done.", session_id="s")


def never(unit: str) -> str:
    raise AssertionError("a unit with no judge has no judge state to read")


def test_a_unit_with_no_judge_is_read_and_graded_by_code(tmp_path: Path) -> None:  # EVS-AC15, AC 6, AC 8
    case(tmp_path, "a", "good", expect=[{"path": "notes.md"}])
    case(tmp_path, "a", "bad", fail=True)
    case(tmp_path, "m", "item", item=ITEM)
    spec = package(tmp_path)
    ex = standin("claude", steps=[done] * 6)
    got = suites.run(spec, "step", tmp_path / "state", registry=registry(ex), executor=ex, judge_state=never)
    assert got["invalid"] == []
    assert [(r["subject"], r["case"], r["status"], r["graded_by"]) for r in got["results"]] == [
        ("a", "bad", "failed", "code"), ("a", "good", "passed", "code"), ("m", "item", "passed", "code")], \
        [r.get("reason") for r in got["results"]]
    assert [c.kind for c in ex.calls] == ["step"] * len(ex.calls)  # no judge session
    assert any("Do First phase" in c.request.prompt for c in ex.calls)
    assert all(r["binding"] == suites.step_binding(spec, r["subject"]) for r in got["results"])
    shown = suites.report(spec, tmp_path / "state")["suites"]
    assert {s["subject"]: s["status"] for s in shown} == {"a": "failed", "m": "passed"}  # read, and not stale


def test_a_judged_case_with_no_new_field_keeps_its_row(tmp_path: Path) -> None:  # STC-AC12, AC 7, AC 8
    case(tmp_path, "j", expect=[{"path": "notes.md"}])
    spec = package(tmp_path)
    ex = standin("claude", steps=[done], judges=[judge()])
    got = suites.run(spec, "step", tmp_path / "state", registry=registry(ex), executor=ex,
                     judge_state=lambda u: "accepted")
    (row,) = got["results"]
    for moving in ("result_id", "at"):
        assert row.pop(moving)
    assert row == {
        "schema_version": 1, "run_id": got["run_id"], "kind": "step", "subject": "j", "case": "one",
        "role": "regression", "trial": 1, "status": "passed", "graded_by": "judge", "attempts": 1,
        "first_attempt": True, "cost_usd": 0.02, "failures": [], "binding": suites.step_binding(spec, "j"),
        "artifacts": [], "partial": False, "workflow": spec.name}
    assert "UPSTREAM a" not in ex.calls[0].request.prompt  # the one step alone, with no way back
    assert ex.calls[0].kind == "step" and len(ex.calls) == 2


def test_an_unaccepted_judge_still_defers_to_a_person(tmp_path: Path) -> None:  # STC-AC12, AC 7
    case(tmp_path, "j")
    ex = standin("claude", steps=[done], judges=[judge()])
    got = suites.run(package(tmp_path), "step", tmp_path / "state", registry=registry(ex), executor=ex,
                     judge_state=lambda u: "provisional")
    assert [(r["status"], r["graded_by"], r["artifacts"]) for r in got["results"]] == [("needs_person", "person", [])]
