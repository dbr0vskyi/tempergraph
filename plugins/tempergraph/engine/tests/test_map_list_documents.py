"""The stop of a map names the unit, the value and the problem (MAP-AC17, STD-AC20, STD-AC12, RDD-AC15)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from tempergraph.api import Gate, Judge, Map, Routing, Step, Value, Workflow
from tempergraph.constants import ExitCode
from tempergraph.contracts import WorkflowSpec
from tempergraph.observe import stop_document
from tempergraph.observe.detail import detail
from tempergraph.observe.stop_document import assemble, build
from tempergraph.store.layout import state_root_path

from .fixtures.workflows import crit, named
from .test_map import mapped, planner, recs, run
from .test_run import judge
from .test_stop_document import NOW, exited, rec, started, status_row, stopped_snap

BOUND = 4000
NOT_RECORDED = "not recorded"


def _missing(repo: Path, task: str) -> WorkflowSpec:
    """A list unit that publishes no value: the step ends with no `ARTIFACT phases` line."""
    from tempergraph.executors.standins import answer

    spec = mapped()
    ex_steps = [lambda req: answer("Planned with no file.", session_id="plan")]
    out, _ = run(repo, spec, ex_steps, [judge()], task=task)
    assert out.exit_code is ExitCode.STOPPED and out.reason == "map", out.message
    return spec


def _unusable(repo: Path, task: str) -> WorkflowSpec:
    spec = mapped()
    out, _ = run(repo, spec, [planner("not json")], [judge()], task=task)
    assert out.exit_code is ExitCode.STOPPED and out.reason == "map", out.message
    return spec


def _doc(repo: Path, spec: WorkflowSpec, task: str) -> dict[str, Any]:
    return build(state_root_path(repo), spec, f"demo/{task}", now=NOW)


def _detail(repo: Path, spec: WorkflowSpec, task: str) -> dict[str, Any]:
    doc = detail(state_root_path(repo), spec, f"demo/{task}")
    assert doc is not None
    return doc


EXPECTED = {"M-missing": "missing", "M-unusable": "unusable"}


def _threads(repo: Path) -> dict[str, WorkflowSpec]:
    return {"M-missing": _missing(repo, "M-missing"), "M-unusable": _unusable(repo, "M-unusable")}


def test_a_map_stop_keeps_its_error_word_and_names_the_list_ac17(repo: Path) -> None:  # MAP-AC17
    threads = _threads(repo)
    assert [r["error"] for r in recs(repo, "map_items", "M-missing")] == ["map_list_missing"]
    assert [r["error"] for r in recs(repo, "map_items", "M-unusable")] == ["map_list_unreadable"]
    for task, spec in threads.items():
        want = f"plan phases {EXPECTED[task]}"
        shown = stop_document.to_text(_doc(repo, spec, task))
        assert "map list: plan, phases, " + EXPECTED[task] in shown, (want, shown)
        found = _detail(repo, spec, task)["run"]["map_list"]
        assert found == {"publisher": "plan", "value": "phases", "problem": EXPECTED[task]}


def test_the_stop_document_holds_map_list_in_both_forms_std_ac20(repo: Path) -> None:  # STD-AC20
    for task, spec in _threads(repo).items():
        doc = _doc(repo, spec, task)
        assert doc["exit_reason"] == "map"
        assert doc["map_list"] == {"publisher": "plan", "value": "phases", "problem": EXPECTED[task]}
        assert json.loads(stop_document.to_json(doc))["map_list"]["problem"] == EXPECTED[task]
        assert f"map list: plan, phases, {EXPECTED[task]}" in stop_document.to_text(doc)


def test_a_stop_that_is_not_a_map_stop_has_no_map_list_std_ac20(repo: Path) -> None:  # STD-AC20, RDD-AC15
    spec = mapped()
    doc = assemble(state_root_path(repo), spec, "demo/T-1", status_row(state="stopped"), stopped_snap("plan"),
                   [started(), exited(5, "retry_budget")], NOW)
    assert doc["exit_reason"] == "retry_budget" and "map_list" not in doc
    assert "map list" not in stop_document.to_text(doc)


def test_a_log_with_no_map_items_record_gives_the_problem_as_not_recorded_std_ac20() -> None:  # STD-AC20
    spec = mapped()
    doc = assemble(Path("/nonexistent-state-root"), spec, "demo/T-1", status_row(state="stopped"),
                   stopped_snap("phase"), [started(), exited(4, "map")], NOW)
    assert doc["map_list"] == {"publisher": "plan", "value": "phases", "problem": None}
    assert f"map list: plan, phases, {NOT_RECORDED}" in stop_document.to_text(doc)


def test_the_worst_case_of_a_map_stop_fits_4000_characters_std_ac12() -> None:  # STD-AC12
    long_unit, long_value = "u" * 60, "v" * 60
    item = Step(prompt="Do {item}", tools=["read"], produces={"note": Value()},
                gate=Gate(judge=Judge(stance="V."), criteria=[crit("c-item")]))
    units = {
        long_unit: Step(prompt="Plan {request}", tools=["read", "write"], produces={long_value: "file"},
                        gate=Gate(judge=Judge(stance="V."), criteria=[crit("c-plan")])),
        "m" * 60: Map(items_from=(long_unit, long_value), step=item),
    }
    spec = named(Workflow(order=list(units), units=units, issue_repository="acme/x",
                          routing=Routing(description="Plan, then one session per item")))
    records = [started(), rec("map_items", 10, unit="m" * 60, error="map_list_missing", count=0, ids=[]),
               *[rec("pause", 200 + i, unit="m" * 60, pause_kind="budget", resume="r" * 300) for i in range(6)],
               exited(4, "map")]
    model = assemble(Path("/nonexistent-state-root"), spec, "demo/T-1", status_row(state="stopped", cost={}),
                     stopped_snap("m" * 60), records, NOW)
    assert model["map_list"] == {"publisher": long_unit, "value": long_value, "problem": "missing"}
    text = stop_document.to_text(stop_document.fit(model))
    assert len(text) <= BOUND and "map list:" in text


def test_the_detail_holds_run_map_list_only_for_a_map_stop_rdd_ac15(repo: Path) -> None:  # RDD-AC15
    for task, spec in _threads(repo).items():
        found = _detail(repo, spec, task)["run"]["map_list"]
        assert found == {"publisher": "plan", "value": "phases", "problem": EXPECTED[task]}
    from tempergraph.executors.standins import answer

    from .test_map import THREE, item_ok

    spec = mapped()
    out, _ = run(repo, spec, [planner(THREE[:1]), item_ok(), answer("Joined.")], [judge()] * 3, task="M-done")
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert "map_list" not in _detail(repo, spec, "M-done")["run"]
