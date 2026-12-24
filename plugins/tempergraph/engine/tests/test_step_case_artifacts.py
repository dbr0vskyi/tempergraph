"""A step case gives the files earlier units wrote as their artifacts (STC-B1 to STC-B4; AC 1, AC 2, AC 8)."""

from __future__ import annotations

import dataclasses
import json
from pathlib import Path
from typing import Any

import pytest

from tempergraph.api import (
    Ask,
    CheckResult,
    Gate,
    Judge,
    Map,
    Question,
    Routing,
    Step,
    Subworkflow,
    Value,
    Workflow,
)
from tempergraph.contracts import CheckFinding, SessionRequest, SessionResult
from tempergraph.executors.standins import answer, standin
from tempergraph.improve import suites

from .fixtures.subworkflows import home_dir, register_workflow
from .fixtures.workflows import crit, named
from .test_run import judge, registry

TEXT = "NOTES-CANARY-7a1"
ITEM = {"id": "p1", "text": "First phase"}


def verdict(ok: bool) -> CheckResult:
    status = "pass" if ok else "fail"
    return CheckResult(result="PASS" if ok else "FAIL", evidence="read", findings=[
        CheckFinding(status=status, criterion="c-read", message="" if ok else "not readable")])


def holds(ctx: Any, unit: str, key: str, text: str) -> bool:
    path = (ctx.artifacts.get(unit) or {}).get(key)
    return bool(path) and (ctx.workdir / path).is_file() and text in (ctx.workdir / path).read_text()


def reads_notes(ctx: Any) -> CheckResult:
    return verdict(holds(ctx, "a", "notes", TEXT))


def reads_parts(ctx: Any) -> CheckResult:
    return verdict(holds(ctx, "b", "part[x]", "PART-X") and holds(ctx, "b", "part[y]", "PART-Y")
                   and holds(ctx, "b", "part", "PART-Y"))


def reads_report(ctx: Any) -> CheckResult:
    return verdict(holds(ctx, "s", "report", "REPORT"))


def passes(ctx: Any) -> CheckResult:
    return verdict(True)


def step(prompt: str, check: Any = passes, references: list[str] | None = None, **produces: Any) -> Any:
    return Step(prompt=prompt, tools=["read", "write"], produces=produces,
                gate=Gate(check=check, judge=Judge(stance="V.", references=references or []),
                          criteria=[crit("c-read")]))


def package(root: Path) -> Any:
    register_workflow(home_dir(), root / "kids", "kid", produces=("report",))
    units = {
        "a": step("A {request}", notes="file", phases="file", mode=Value()),
        "ask": Ask(questions=[Question("ticket", "Which ticket?")]),
        "s": Subworkflow(workflow="kid", inputs={"request": "request"}),
        "b": Map(items_from=("a", "phases"), step=step("Do {item}", part="file")),
        "c": step("Read {notes}", check=reads_notes, references=["notes"]),
        "q": step("Answers:\n{answers}"),
        "r": step("Report {report} and {s.report}", check=reads_report),
        "t": step("Parts:\n{part}\nEnd", check=reads_parts),
        "m": Map(items_from=("a", "phases"), step=step("Do {item} with {notes}", check=reads_notes)),
    }
    spec = named(Workflow(order=list(units), units=units, issue_repository="acme/x",
                          routing=Routing(description="Readers of earlier files")))
    return dataclasses.replace(spec, package_root=root)


FILES = {"docs/notes.md": TEXT, "answers.json": json.dumps(
    {"schema_version": 1, "unit": "ask", "complete": True, "answers": {"ticket": "T-42"}}),
    "r/x.md": "PART-X", "r/y.md": "PART-Y", "report.md": "REPORT", "phases.json": json.dumps([ITEM])}


def case(root: Path, unit: str, case_id: str = "one", workspace: bool = True, **doc: Any) -> None:
    folder = root / "evals" / "steps" / unit / case_id
    folder.mkdir(parents=True)
    if workspace:
        for name, text in FILES.items():
            (folder / "workspace" / name).parent.mkdir(parents=True, exist_ok=True)
            (folder / "workspace" / name).write_text(text)
    doc = {"inputs": {"request": "build it"}, "trials": 1, "covered": True, **doc}
    (folder / "case.json").write_text(json.dumps(doc))


def done(req: SessionRequest) -> SessionResult:
    return answer("Done.", session_id="s")


def trial(root: Path) -> tuple[dict[str, Any], Any]:
    ex = standin("claude", steps=[done] * 4, judges=[judge()] * 4)
    got = suites.run(package(root), "step", root / "state", registry=registry(ex), executor=ex,
                     judge_state=lambda u: "accepted")
    assert got["invalid"] == []
    (row,) = got["results"]
    return row, ex


def prompts(ex: Any, kind: str) -> str:
    return "\n".join(c.request.prompt for c in ex.calls if c.kind == kind)


def test_a_check_reads_an_earlier_units_file_given_as_its_artifact(tmp_path: Path) -> None:
    # STC-AC1, STC-AC2, AC 1, AC 2, AC 8: path rendered in the prompt and given to the judge's reference
    case(tmp_path, "c", artifacts={"a": {"notes": "docs/notes.md"}})
    row, ex = trial(tmp_path)
    assert (row["status"], row["graded_by"]) == ("passed", "code"), row
    assert row["artifacts"] == [{"unit": "a", "key": "notes"}]
    assert "docs/notes.md" not in json.dumps(row) and TEXT not in json.dumps(row)
    assert "Read docs/notes.md" in prompts(ex, "step")
    assert "docs/notes.md" in prompts(ex, "judge")


def test_the_same_path_in_inputs_is_only_a_value(tmp_path: Path) -> None:  # STC-AC1, AC 2
    case(tmp_path, "c", inputs={"request": "build it", "notes": "docs/notes.md"})
    row, _ = trial(tmp_path)
    assert (row["status"], row["graded_by"]) == ("failed", "code"), row
    assert row["artifacts"] == []


def test_the_answers_of_an_ask_unit_reach_the_step_as_text(tmp_path: Path) -> None:  # STC-AC2, AC 1
    case(tmp_path, "q", artifacts={"ask": {"answers": "answers.json"}})
    row, ex = trial(tmp_path)
    assert row["status"] == "passed", row
    assert "ticket: T-42" in prompts(ex, "step") and "answers.json" not in prompts(ex, "step")
    assert row["artifacts"] == [{"unit": "ask", "key": "answers"}]


def test_a_sub_workflows_key_is_read_plain_and_dotted(tmp_path: Path) -> None:  # STC-AC2, AC 1
    case(tmp_path, "r", artifacts={"s": {"report": "report.md"}})
    row, ex = trial(tmp_path)
    assert row["status"] == "passed", row
    assert "Report report.md and report.md" in prompts(ex, "step")


def test_a_mapped_steps_case_reads_an_artifact_beside_its_list(tmp_path: Path) -> None:  # STC-AC2, AC 1
    case(tmp_path, "m", item=ITEM, inputs={"request": "build it", "phases": "phases.json"},
         artifacts={"a": {"notes": "docs/notes.md"}})
    row, ex = trial(tmp_path)
    assert row["status"] == "passed", row
    assert "Do First phase with docs/notes.md" in prompts(ex, "step")
    assert row["artifacts"] == [{"unit": "a", "key": "notes"}]


def test_a_mapped_units_files_are_given_by_item(tmp_path: Path) -> None:  # STC-AC3, AC 1, AC 8
    case(tmp_path, "t", artifacts={"b": {"part": {"x": "r/x.md", "y": "r/y.md"}}})
    row, ex = trial(tmp_path)
    assert row["status"] == "passed", row
    assert "Parts:\nx: r/x.md\ny: r/y.md\nEnd" in prompts(ex, "step")
    assert row["artifacts"] == [{"unit": "b", "key": "part", "item": "x"}, {"unit": "b", "key": "part", "item": "y"}]


@pytest.mark.parametrize(("unit", "artifacts", "workspace"), [
    ("c", {"zz": {"notes": "docs/notes.md"}}, True),  # no such unit
    ("c", {"c": {"notes": "docs/notes.md"}}, True),  # the case's own unit
    ("c", {"q": {"notes": "docs/notes.md"}}, True),  # a later unit
    ("c", {"a": {"mode": "docs/notes.md"}}, True),  # a value key
    ("c", {"a": {"notes": "docs/none.md"}}, True),  # no such file
    ("c", {"a": {"notes": "../case.json"}}, True),  # outside the workspace
    ("c", {"a": {"notes": "docs/notes.md"}}, False),  # no workspace
    ("c", {"a": {"notes": {"x": "r/x.md"}}}, True),  # items for a unit that is not mapped
    ("t", {"b": {"part": "r/x.md"}}, True),  # one path for a mapped unit
    ("t", {"b": {"part": {"x 1": "r/x.md"}}}, True),  # an item id that is no slug
    ("c", ["notes"], True),
    ("c", {"a": "docs/notes.md"}, True),
])
def test_an_artifact_no_run_could_hold_lists_the_case_invalid(tmp_path: Path, unit: str, artifacts: Any,
                                                              workspace: bool) -> None:  # STC-AC4, AC 1, AC 8
    case(tmp_path, unit, "bad", workspace=workspace, artifacts=artifacts)
    case(tmp_path, "c", "good", artifacts={"a": {"notes": "docs/notes.md"}})
    spec = package(tmp_path)
    ex = standin("claude", steps=[done] * 4, judges=[judge()] * 4)
    got = suites.run(spec, "step", tmp_path / "state", registry=registry(ex), executor=ex,
                     judge_state=lambda u: "accepted")
    (bad,) = got["invalid"]
    assert (bad["unit"], bad["case"]) == (unit, "bad") and bad["reason"]
    assert TEXT not in bad["reason"] and "PART-X" not in bad["reason"]
    assert [(r["case"], r["status"]) for r in got["results"]] == [("good", "passed")]
    assert len([c for c in ex.calls if c.kind == "step"]) == 1
