"""A step case of a unit with no judge is graded by code, and a judged case stays as it was (EVS-B32; AC 6 to AC 8)."""

from __future__ import annotations

import dataclasses
import json
from pathlib import Path
from typing import Any

from tempergraph.api import CheckResult, Gate, Judge, Map, Routing, Script, Step, Value, Workflow
from tempergraph.contracts import CheckFinding, SessionResult
from tempergraph.executors.standins import answer, standin
from tempergraph.improve import suites
from tempergraph.package.loader import load_package

from .fixtures.packages import OUTCOME
from .fixtures.workflows import crit, named
from .test_run import judge, registry

ITEM = {"id": "p1", "text": "First phase"}
RAN: list[str] = []


def outcome(ctx: Any) -> CheckResult:
    ok = not (ctx.workdir / "fail").is_file()
    status = "pass" if ok else "fail"
    return CheckResult(result="PASS" if ok else "FAIL", evidence="read", findings=[
        CheckFinding(status=status, criterion="c-read", message="" if ok else "not so")])


def answers(ctx: Any) -> dict[str, str]:
    """A script unit's callable: it records that it ran and returns one value."""
    RAN.append(ctx.unit)
    return {"verdict": "yes"}


def package(root: Path) -> Any:
    def script(**kw: Any) -> Any:
        return Script(call=answers, produces={"verdict": Value()}, summary="A script with no judge",
                      gate=Gate(check=outcome, criteria=[crit("c-read")]), **kw)

    units = {
        "a": Script(call=answers, produces={"phases": "file"}, summary="The list",
                    gate=Gate(check=outcome, criteria=[crit("c-read")])),
        "s": script(),
        "x": script(side_effects="external"),
        "j": Step(prompt="J {request}", tools=["read", "write"],
                  gate=Gate(check=outcome, judge=Judge(stance="V."), criteria=[crit("c-read")], back_targets=["a"])),
        "m": Map(items_from=("a", "phases"),
                 step=Step(prompt="Do {item}", tools=["read", "write"],
                           gate=Gate(check=outcome, judge=Judge(stance="V."), criteria=[crit("c-read")]))),
    }
    spec = named(Workflow(order=list(units), units=units, issue_repository="acme/x",
                          routing=Routing(description="Units with and without a judge")))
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


def script_run(root: Path, state: Any = never) -> tuple[dict[str, Any], Any]:
    ex = standin("claude", steps=[done], judges=[judge()])
    got = suites.run(package(root), "step", root / "state", registry=registry(ex), executor=ex, judge_state=state)
    return got, ex


def test_a_script_unit_with_no_judge_is_graded_by_code(tmp_path: Path) -> None:  # EVS-AC15, AC 6, AC 8
    case(tmp_path, "s", "good", expect=[{"path": "notes.md"}])
    case(tmp_path, "s", "never-passes", fail=True)
    got, ex = script_run(tmp_path)
    assert got["invalid"] == []
    assert [(r["case"], r["status"], r["graded_by"], r["attempts"], r["first_attempt"]) for r in got["results"]] == [
        ("good", "passed", "code", 1, True), ("never-passes", "failed", "code", 3, False)], got["results"]
    assert ex.calls == []
    shown = suites.report(package(tmp_path), tmp_path / "state")["suites"]
    assert [(s["subject"], s["status"]) for s in shown] == [("s", "failed")]  # its binding is read, and not stale
    assert all(r["binding"] for r in got["results"])


LOADABLE = """from tempergraph.api import CheckFinding, CheckResult, Gate, Routing, Script, Value, Workflow


def check(ctx):
    return CheckResult(result="PASS", evidence="read",
                       findings=[CheckFinding(status="pass", criterion="s-read", message="")])


def answers(ctx):
    return {"verdict": "yes"}


def workflow():
    unit = Script(call=answers, produces={"verdict": Value()}, summary="Answer", gate=Gate(check=check))
    return Workflow(order=["s"], units={"s": unit}, issue_repository="acme/x",
                    routing=Routing(description="One script"))
"""


def loadable(root: Path) -> Path:
    """A package that loads, so it has a version id with its content digest."""
    criterion = {"severity": "blocker", "verified_by": "check", "text": "The answer is read",
                 "verifier": {"check": "check"}}
    outcome_doc = {**OUTCOME, "deliverables": [], "final": [{**criterion, "id": "c-done"}],
                   "intermediate": {"s": {"statement": "An answer", "criteria": [
                       {**criterion, "id": "s-read", "serves": ["c-done"]}]}}}
    files = {
        "outcome.json": json.dumps(outcome_doc),
        ".claude-plugin/plugin.json": json.dumps({"name": "one-script-tgraph", "version": "0.1.0",
                                                  "description": "fixture", "dependencies": ["tempergraph"]}),
        "tempergraph.json": json.dumps({"schema_version": 1, "name": "one-script", "entry": "one_script:workflow",
                                        "workflow_api": 1}),
        "workflow/pyproject.toml": '[project]\nname = "tgwf-one-script"\nrequires-python = ">=3.11"\n'
                                   "dependencies = []\n",
        "workflow/one_script/__init__.py": LOADABLE,
    }
    for rel, text in files.items():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text(text, encoding="utf-8")
    return root


def test_a_script_units_result_goes_stale_with_its_code(tmp_path: Path) -> None:  # STC-AC17, AC 6
    root = loadable(tmp_path / "pkg")
    case(root, "s")
    state = tmp_path / "state"
    ex = standin("claude")
    got = suites.run(load_package(root).spec, "step", state, registry=registry(ex), executor=ex, judge_state=never)
    assert [r["status"] for r in got["results"]] == ["passed"], [r.get("reason") for r in got["results"]]

    def shown() -> str:
        (suite,) = suites.report(load_package(root).spec, state)["suites"]
        return str(suite["status"])

    (root / "evals" / "steps" / "s" / "one" / "workspace" / "notes.md").write_text("other notes")
    assert shown() == "passed"  # no part of the workflow's version id changed
    (root / "workflow" / "one_script" / "__init__.py").write_text(LOADABLE.replace('"yes"', '"no"'), encoding="utf-8")
    assert shown() == "stale"  # the version is not raised, the script's code is changed


def test_a_value_assertion_reads_what_a_script_returned(tmp_path: Path) -> None:  # STC-AC11, AC 6
    case(tmp_path, "s", "holds", expect=[{"value": "verdict", "pattern": "^yes$"}])
    case(tmp_path, "s", "differs", expect=[{"value": "verdict", "pattern": "^no$"}])
    got, _ = script_run(tmp_path)
    assert [(r["case"], r["status"], r["failures"]) for r in got["results"]] == [
        ("differs", "failed", ["0:value"]), ("holds", "passed", [])]


def test_a_script_that_acts_outside_gets_no_trial(tmp_path: Path) -> None:  # STC-AC13, AC 6
    case(tmp_path, "x")
    case(tmp_path, "s")
    RAN.clear()
    got, _ = script_run(tmp_path)
    assert [b["unit"] for b in got["invalid"]] == ["x"] and got["invalid"][0]["reason"]
    assert ([r["subject"] for r in got["results"]], RAN) == (["s"], ["s"])


def test_a_mapped_item_case_is_read_and_rendered(tmp_path: Path) -> None:  # EVS-AC15, AC 6
    case(tmp_path, "m", "item", item=ITEM)
    got, ex = script_run(tmp_path, state=lambda u: "accepted")
    assert got["invalid"] == []
    assert [(r["status"], r["graded_by"]) for r in got["results"]] == [("passed", "judge")], got["results"]
    assert "Do First phase" in ex.calls[0].request.prompt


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
    assert "UPSTREAM <unit>" not in ex.calls[0].request.prompt  # no back target: no upstream claim is offered
    assert ex.calls[0].kind == "step" and len(ex.calls) == 2


def test_an_unaccepted_judge_still_defers_to_a_person(tmp_path: Path) -> None:  # STC-AC12, AC 7
    case(tmp_path, "j")
    ex = standin("claude", steps=[done], judges=[judge()])
    got = suites.run(package(tmp_path), "step", tmp_path / "state", registry=registry(ex), executor=ex,
                     judge_state=lambda u: "provisional")
    assert [(r["status"], r["graded_by"], r["artifacts"]) for r in got["results"]] == [("needs_person", "person", [])]
