"""A step case of a mapped step runs the step on the one item the case holds (EVS-B10, EVS-B33, STC-AC14, STC-AC16)."""

from __future__ import annotations

import dataclasses
import json
from pathlib import Path
from typing import Any

import pytest

from tempergraph.contracts import CheckFinding, CheckResult, MapItem, SessionRequest, SessionResult
from tempergraph.executors.registry import Registry
from tempergraph.executors.standins import answer, standin
from tempergraph.improve import suites

from .test_map import mapped
from .test_run import judge


def sees_item(ctx: Any) -> CheckResult:
    """Passes only when the check is handed the item the case's `want_item` input names."""
    ok = ctx.item == (ctx.request.get("inputs") or {}).get("want_item")
    return CheckResult(result="PASS" if ok else "FAIL", evidence="item", findings=[CheckFinding(
        status="pass" if ok else "fail", criterion="c-item", message="" if ok else f"handed {ctx.item!r}")])


def package(root: Path, **map_fields: Any) -> Any:
    spec = mapped(check=sees_item, **map_fields)
    if map_fields.get("mode") == "concurrent":  # a concurrent map runs in place only when its step writes nothing
        unit = spec.units["phase"]
        step = dataclasses.replace(unit.step, tools=("read",))
        spec = dataclasses.replace(spec, units={**spec.units, "phase": dataclasses.replace(unit, step=step)})
    return dataclasses.replace(spec, package_root=root)


def case(root: Path, unit: str = "phase", case_id: str = "one", workspace: bool = True, **doc: Any) -> Path:
    folder = root / "evals" / "steps" / unit / case_id
    folder.mkdir(parents=True)
    if workspace:
        (folder / "workspace").mkdir()
        (folder / "workspace" / "README.md").write_text("base\n")
        (folder / "workspace" / "phases.md").write_text("# Phases\n- p1 First phase\n- p2 Second phase\n")
    doc = {"inputs": {"request": "build it", "phases": "phases.md", "want_item": "p2"}, "trials": 1, **doc}
    (folder / "case.json").write_text(json.dumps(doc))
    return folder


def registry(ex: Any) -> Registry:
    r = Registry()
    r.register(ex)
    return r


def item_session(req: SessionRequest) -> SessionResult:
    return answer("Did it.\nARTIFACT note: done", session_id="item")


def run_one(spec: Any, listed: Any) -> tuple[dict[str, Any], Any]:
    ex = standin("claude", steps=[item_session], judges=[judge()])
    row = suites.run_step_trial(spec, listed, registry(ex), 1, "run1", judge_state=lambda u: "accepted")
    return row, ex


@pytest.mark.parametrize("fields", [{}, {"mode": "concurrent"}])
def test_a_mapped_steps_case_runs_its_step_once_on_its_item(tmp_path: Path, fields: dict[str, Any]) -> None:
    # EVS-B33, STC-AC16
    case(tmp_path, item={"id": "p2", "text": "Second phase"})
    spec = package(tmp_path, **fields)
    (listed,), bad = suites.step_cases(spec)
    assert bad == [] and listed.item == MapItem(id="p2", text="Second phase")
    row, ex = run_one(spec, listed)
    steps = [c for c in ex.calls if c.kind == "step"]
    assert len(steps) == 1 and len([c for c in ex.calls if c.kind == "judge"]) == 1, row
    assert "Do p2 (1/1): Second phase" in steps[0].request.prompt  # the item as a map renders one (MAP-B9)
    # the unit's own check passed on its first attempt, so it was handed the item (`want_item`)
    assert (row["status"], row["graded_by"], row["attempts"], row["first_attempt"]) == ("passed", "judge", 1, True)
    assert (row["kind"], row["subject"], row["case"], row["failures"]) == ("step", "phase", "one", [])


def test_a_mapped_steps_case_with_no_file_for_its_list_key_still_runs(tmp_path: Path) -> None:  # EVS-B33
    case(tmp_path, inputs={"request": "build it", "want_item": "p1"}, item="p1")
    spec = package(tmp_path)
    (listed,), bad = suites.step_cases(spec)
    assert bad == [] and listed.item == MapItem(id="p1", text="p1")
    row, ex = run_one(spec, listed)
    assert row["status"] == "passed"
    assert len([c for c in ex.calls if c.kind == "step"]) == 1


def test_the_one_item_trial_changes_no_file_of_the_case_workspace(tmp_path: Path) -> None:  # EVS-B33
    case(tmp_path, inputs={"request": "build it", "phases": "phases.md", "want_item": "p1"}, item="p1",
         expect=[{"changed_within": []}, {"path": "phases.md", "pattern": "p2 Second"}], covered=True)
    spec = package(tmp_path)
    (listed,), _ = suites.step_cases(spec)
    row, _ = run_one(spec, listed)
    assert row["failures"] == [] and (row["status"], row["graded_by"]) == ("passed", "code")


def test_a_plain_steps_case_is_run_as_before(tmp_path: Path) -> None:  # EVS-B33
    from .test_eval_suites import package as plain_package
    from .test_eval_suites import step_case

    step_case(tmp_path, "basic", trials=1)
    spec = plain_package(tmp_path)
    (listed,), bad = suites.step_cases(spec)
    assert bad == [] and listed.item is None
    sub = suites._step_spec(spec, listed)
    assert sub.order == ("draft",) and list(sub.units) == ["draft"]  # no seeded source unit, the unit as it was
    assert sub.units["draft"].map is None


@pytest.mark.parametrize(("doc", "reason"), [
    ({}, "a mapped step's case holds no item"),
    ({"item": 7}, "the item is neither a string nor an object with an id and a text"),
    ({"item": {"text": "no id"}}, "the item is neither a string nor an object with an id and a text"),
    ({"item": {"id": "p 1", "text": "x"}}, "the item's id is not a slug"),
    ({"item": "x" * 80}, "the item's id is not a slug"),
])
def test_a_mapped_case_with_no_item_or_a_wrong_one_is_listed_invalid(tmp_path: Path, doc: dict[str, Any],
                                                                      reason: str) -> None:  # EVS-B33
    case(tmp_path, **doc)
    cases, bad = suites.step_cases(package(tmp_path))
    assert cases == [] and bad == [{"unit": "phase", "case": "one", "reason": reason}]


def test_an_item_on_a_plain_steps_case_is_listed_invalid(tmp_path: Path) -> None:  # EVS-B33
    from .test_eval_suites import package as plain_package
    from .test_eval_suites import step_case

    step_case(tmp_path, "basic", item="p1")
    cases, bad = suites.step_cases(plain_package(tmp_path))
    assert cases == [] and bad == [{"unit": "draft", "case": "basic",
                                    "reason": "an item belongs to a mapped step's case"}]
