"""The stop of a map names the unit, the value and the problem (MAP-AC17, STD-AC20, STD-AC12, RDD-AC15)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from tempergraph.api import Gate, Judge, Map, Routing, Step, Value, Workflow
from tempergraph.constants import ExitCode
from tempergraph.contracts import WorkflowSpec
from tempergraph.executors.standins import standin
from tempergraph.observe import stop_document
from tempergraph.observe.detail import detail
from tempergraph.observe.stop_document import assemble, build
from tempergraph.run.runner import resume
from tempergraph.store.layout import state_root_path

from .fixtures.workflows import crit, named
from .test_map import NO_SLEEP, THREE, mapped, planner, recs, run
from .test_run import judge, registry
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


def test_a_map_stop_keeps_its_error_word_and_names_the_list_ac17(repo: Path) -> None:  # AC 2, MAP-AC17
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


def _two_maps(budget: int) -> WorkflowSpec:
    """`pre` (read by no map), `plan` (read by `phase` through `phases` and by `other` through `notes`)."""
    def item(name: str) -> Step:
        return Step(prompt="Do {item}", tools=["read", "write"], produces={name: Value()},
                    gate=Gate(judge=Judge(stance="V."), criteria=[crit("c-item")]))

    def one(c: str) -> Gate:
        return Gate(judge=Judge(stance="V."), criteria=[crit(c)], retry_budget=budget)

    units = {
        "pre": Step(prompt="Pre", tools=["read"], gate=one("c-pre")),
        "plan": Step(prompt="Plan {request}", tools=["read", "write"], produces={"phases": "file", "notes": "file"},
                     gate=one("c-plan")),
        "phase": Map(items_from=("plan", "phases"), step=item("note")),
        "other": Map(items_from=("plan", "notes"), step=item("memo")),
    }
    return named(Workflow(order=list(units), units=units, issue_repository="acme/x",
                          routing=Routing(description="Plan, then one session per phase")))


def _offered(repo: Path, spec: WorkflowSpec, task: str, payload: dict[str, Any]) -> list[list[str]]:
    """The decisions in the payload, the stop document's pause and the detail's pause."""
    doc = _doc(repo, spec, task)
    shown = _detail(repo, spec, task)
    assert "proceed" not in payload["resume"] or "proceed" in payload["decisions"]
    return [payload["decisions"], doc["pause"]["decisions"], shown["pause"]["decisions"]]


def test_a_pause_at_an_unpublished_list_unit_leaves_out_proceed_hum_ac20(repo: Path) -> None:  # AC 3, HUM-AC20
    from tempergraph.executors.standins import answer

    spec = _two_maps(0)
    # `pre` passes; `plan` ends with no file and an unmet judgement: budget 0 pauses with nothing published
    steps = [answer("Pre."), answer("Planned with no file.", session_id="plan")]
    out, _ = run(repo, spec, steps, [judge(), judge(_unmet())], task="H-1")
    assert out.exit_code is ExitCode.PAUSED and out.payload is not None, (out.exit_code, out.message)
    p = out.payload
    assert p["unit"] == "plan" and p["kind"] == "budget"
    assert "proceed" not in p["decisions"] and "proceed" not in p["resume"]
    assert {"retry", "stop"} <= set(p["decisions"])
    for words in _offered(repo, spec, "H-1", p):
        assert "proceed" not in words and "retry" in words
    # a resume that names `proceed` is still accepted and reaches the missing-list stop
    ex = standin("claude", steps=[], judges=[])
    done = resume(spec, "H-1", repo, registry(ex), decision="proceed", settings=NO_SLEEP)
    assert done.exit_code is ExitCode.STOPPED and done.reason == "map", (done.exit_code, done.message)


def test_a_pause_leaves_out_proceed_while_one_read_value_is_unpublished_hum_ac20(repo: Path) -> None:  # HUM-AC20
    from tempergraph.executors.standins import answer

    spec = _two_maps(0)
    out, _ = run(repo, spec, [answer("Pre."), planner(THREE[:1])], [judge(), judge(_unmet())], task="H-2")
    assert out.exit_code is ExitCode.PAUSED and out.payload is not None, (out.exit_code, out.message)
    p = out.payload
    assert p["unit"] == "plan"
    # `phases` is published, `notes` is not: the map `other` still has no list, so `proceed` goes
    assert "proceed" not in p["decisions"]


def test_a_pause_keeps_proceed_where_every_read_value_is_published_hum_ac20(repo: Path) -> None:  # HUM-AC20
    from tempergraph.executors.standins import answer

    def both(req: Any) -> Any:
        (req.workdir / "phases.json").write_text(json.dumps(THREE[:1]))
        (req.workdir / "notes.json").write_text(json.dumps(THREE[:1]))
        return answer("Planned.\nARTIFACT phases: phases.json\nARTIFACT notes: notes.json", session_id="plan")

    spec = _two_maps(0)
    out, _ = run(repo, spec, [answer("Pre."), both], [judge(), judge(_unmet())], task="H-3")
    assert out.exit_code is ExitCode.PAUSED and out.payload is not None, (out.exit_code, out.message)
    p = out.payload
    assert p["unit"] == "plan" and "proceed" in p["decisions"] and "proceed" in p["resume"]
    for words in _offered(repo, spec, "H-3", p):
        assert "proceed" in words


def test_a_pause_at_a_unit_no_map_names_keeps_proceed_hum_ac20(repo: Path) -> None:  # HUM-AC20
    from tempergraph.executors.standins import answer

    spec = _two_maps(0)
    out, _ = run(repo, spec, [answer("Pre.")], [judge(_unmet())], task="H-4")
    assert out.exit_code is ExitCode.PAUSED and out.payload is not None, (out.exit_code, out.message)
    assert out.payload["unit"] == "pre" and "proceed" in out.payload["decisions"]


def test_escalation_and_approval_pauses_follow_the_same_rule_hum_ac20() -> None:  # HUM-AC20, KIL-B16, TRN-B13
    from tempergraph.run.gate import pause_payload

    spec = _two_maps(1)
    bare: dict[str, Any] = {"artifacts": {}}
    held = {"artifacts": {"plan": {"phases": "phases.json", "notes": "notes.json"}}}
    for kind, reason in (("escalation", "command_killed"), ("escalation", "machine_busy"), ("approval", "approval")):
        left_out = pause_payload(spec, "plan", kind, reason, bare, "T-1")
        assert "proceed" not in left_out["decisions"] and "proceed" not in left_out["resume"], (kind, reason)
        kept = pause_payload(spec, "plan", kind, reason, held, "T-1")
        assert "proceed" in kept["decisions"] and "proceed" in kept["resume"], (kind, reason)
        assert "proceed" in pause_payload(spec, "pre", kind, reason, bare, "T-1")["decisions"]


def _unmet() -> Any:
    from .test_run import verdict_block

    return verdict_block("UNMET")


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
