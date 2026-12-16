"""Validation before spend (WFM-B8, WFM-B9, WFM-B10, WFM-B11, WFM-AC1, AC-5, AC-6; CON-AC5; WFM-B3)."""

from __future__ import annotations

import dataclasses
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from tempergraph import api
from tempergraph.api import Criterion, Gate, Judge, Script, SessionOptions, Step, Value
from tempergraph.constants import ExitCode
from tempergraph.contracts import FlowSpec, WorkflowSpec
from tempergraph.executors.capabilities import CLAUDE, DECLARED
from tempergraph.executors.standins import standin
from tempergraph.model.validate import errors, validate
from tempergraph.run.runner import RunSettings, resume

from .fixtures.workflows import crit, two_step

ALL = DECLARED
CLAUDE_ONLY = {"claude": CLAUDE}


def codes(spec: WorkflowSpec, executors: dict = CLAUDE_ONLY) -> set[str]:
    return {f.code for f in errors(validate(spec, executors))}


def test_valid_two_step() -> None:
    assert errors(validate(two_step(), CLAUDE_ONLY)) == []


def test_every_entry_point_calls_the_same_validate(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """WFM-AC2 (WFM-B2, WFM-B7): the catalog, start, resume, the pre-start check and the upgrade check all reach
    the one `validate`: the catalog and the upgrade check bind the very function, and start, resume and
    `run --check` go through the preflight, which is counted here."""
    from tempergraph.executors import preflight as pre
    from tempergraph.model import validate as validate_module
    from tempergraph.package import registry as catalog
    from tempergraph.package import upgrade

    from .test_cli import cli, happy
    from .test_run import DRAFT, REVIEW, go, judge, verdict_block
    from .test_run import registry as registry_of

    for module in (catalog, pre, upgrade):
        assert module.validate is validate_module.validate, module.__name__
    seen: list[str] = []

    def counted(spec: WorkflowSpec, executors: Any) -> Any:
        seen.append(spec.name)
        return validate_module.validate(spec, executors)

    monkeypatch.setattr(pre, "validate", counted)
    ex = standin("claude", steps=[DRAFT], judges=[judge(verdict_block("UNVERIFIABLE"))])
    assert go(repo, ex, task="V-1").exit_code is ExitCode.PAUSED  # start
    assert seen == ["demo"]
    ex.steps, ex.judges = [REVIEW], [judge()]
    assert resume(two_step(), "V-1", repo, registry_of(ex), decision="proceed",
                  settings=RunSettings(sleep=lambda s: None)).exit_code is ExitCode.FINISHED  # resume
    assert seen == ["demo", "demo"]
    code, doc, _ = cli(repo, happy(), "run", "demo", "Release notes", "--check")  # the pre-start check
    assert code == 0 and doc["status"] == "ok" and seen == ["demo", "demo", "demo"]


def _unit(spec: WorkflowSpec, name: str, **changes: Any) -> WorkflowSpec:
    units = dict(spec.units)
    units[name] = dataclasses.replace(units[name], **changes)
    return dataclasses.replace(spec, units=units)


def _step(spec: WorkflowSpec, name: str, **changes: Any) -> WorkflowSpec:
    u = spec.units[name]
    assert u.step is not None
    return _unit(spec, name, step=dataclasses.replace(u.step, **changes))


def _gate(spec: WorkflowSpec, name: str, **changes: Any) -> WorkflowSpec:
    return _unit(spec, name, gate=dataclasses.replace(spec.units[name].gate, **changes))


def not_module_level(ctx: Any) -> None:
    return None


BROKEN = api.callable_ref(not_module_level)
BROKEN = dataclasses.replace(BROKEN, qualname="does_not_exist", func=None)

# One fixture per row of WFM-B8, WFM-B9, WFM-B10, WFM-B11 built by release 1, with its own finding code (WFM-AC1).
CASES: list[tuple[str, Callable[[], WorkflowSpec]]] = [
    ("order-empty", lambda: dataclasses.replace(two_step(), order=())),
    ("order-unknown-unit", lambda: dataclasses.replace(two_step(), order=("draft", "nope"))),
    ("judge-missing", lambda: _gate(two_step(), "draft", judge=None)),
    ("criteria-missing", lambda: _gate(two_step(), "draft", criteria=())),
    ("reference-unknown", lambda: _gate(two_step(), "review", judge=Judge(stance="V.", references=["ghost"]))),
    ("target-unknown", lambda: _gate(two_step(), "review", back_targets=("ghost",))),
    ("back-target-not-earlier", lambda: _gate(two_step(), "draft", back_targets=("review",))),
    ("target-not-forward", lambda: dataclasses.replace(two_step(), flow={"review": FlowSpec(next="draft")})),
    ("unreachable", lambda: dataclasses.replace(two_step(), flow={"draft": FlowSpec(next="finalizer")})),
    ("executor-unknown", lambda: _step(two_step(), "draft", executor="antigravity")),
    ("alias-unbound", lambda: _step(two_step(), "draft", model="enormous")),
    ("tool-unmapped", lambda: _step(dataclasses.replace(two_step(), default_executor="messages-api"), "draft",
                                    tools=("read", "subagent", "shell"))),
    ("tool-unknown", lambda: _step(two_step(), "draft", tools=("read", "teleport", "shell"))),
    ("judge-tool-not-read-only", lambda: _gate(two_step(), "draft", judge=Judge(stance="V.", tools=["write"]))),
    ("judge-view-unavailable", lambda: _step(two_step(), "draft", produces={"page": "wiki_page"})),
    ("command-not-allowed", lambda: _step(two_step(), "draft", commands=("rm -r",))),
    ("command-metacharacter", lambda: _step(two_step(), "draft", commands=("pytest; rm",))),
    ("command-without-shell", lambda: _step(two_step(), "draft", tools=("read",))),
    ("template-invalid", lambda: _step(two_step(), "draft", prompt="Write {notes")),
    ("template-unknown-field", lambda: _step(two_step(), "draft", prompt="Write {ticket}")),
    ("template-unreadable", lambda: _step(two_step(), "draft", prompt=api.text("prompts/missing.md"))),
    ("timeout-invalid", lambda: _step(two_step(), "draft", timeout_s=0)),
    ("issue-repository-invalid", lambda: dataclasses.replace(two_step(), issue_repository="nope")),
    ("model-ladder-retired", lambda: _step(two_step(), "draft", model=("small", "medium"))),
    ("setting-default-invalid", lambda: dataclasses.replace(
        two_step(), settings={"depth": api.Setting(kind="int", default=99, max=5)})),
    ("profile-key-unknown", lambda: dataclasses.replace(two_step(), profiles={"fast": {"settings.nope": 1}})),
    ("routing-description-missing", lambda: dataclasses.replace(two_step(), routing=api.Routing(description=""))),
    ("reserved-unit-name", lambda: dataclasses.replace(
        two_step(), order=("draft", "outcome"), units={"draft": two_step().units["draft"],
                                                        "outcome": two_step().units["review"]})),
    ("reserved-key", lambda: _step(two_step(), "draft", produces={"task_id": "file"})),
    ("mechanical-without-check", lambda: _gate(two_step(), "review", criteria=(
        Criterion(id="m", text="t", check_method="m", mechanical=True),))),
    ("value-choices-and-pattern", lambda: _step(two_step(), "review", produces={"v": Value(choices=["a"], pattern="a")})),
    ("value-pattern-invalid", lambda: _step(two_step(), "review", produces={"v": Value(pattern="(")})),
    ("value-overflow-invalid",  # VAL-AC7
     lambda: _step(two_step(), "review", produces={"v": Value(overflow="clip")})),
    ("finalizer-outcomes-missing", lambda: dataclasses.replace(two_step(), finalizer=api.callable_ref(not_module_level))),
    ("callable-not-importable", lambda: _gate(two_step(), "draft", check=BROKEN)),
    ("skill-not-installed", lambda: _step(two_step(), "draft", tools=("read", "shell", "skill:demo:notes"))),
    ("option-unsupported", lambda: _step(dataclasses.replace(two_step(), default_executor="messages-api"), "draft",
                                         session_options=SessionOptions(fallback_alias="small"))),
    ("script-run-or-call", lambda: _step(two_step(), "draft", before=(Script(),))),
    ("script-before-external", lambda: _step(two_step(), "draft", before=(
        Script(run=["pytest"], side_effects="external"),))),
    ("self-check-without-check", lambda: _step(two_step(), "review", self_check=True)),
    # WFM-AC8 (WFM-B14): the three refusals of `judge_may_skip`
    ("judge-may-skip-absolute", lambda: _gate(two_step(), "draft", judge_may_skip=("/tmp/out/*",))),
    ("judge-may-skip-outside-repository", lambda: _gate(two_step(), "draft",
                                                         judge_may_skip=("../out/*", "docs/../../x"))),
    ("judge-may-skip-without-judge", lambda: _gate(two_step(), "draft", judge=None, judge_may_skip=("dist/**",))),
]


def test_judge_may_skip_with_a_judge_validates() -> None:  # WFM-AC8
    spec = _gate(two_step(), "draft", judge_may_skip=("dist/**", "docs/../out/*.log"))
    assert spec.units["draft"].gate.judge is not None
    assert errors(validate(spec, ALL)) == []
    assert Gate(judge_may_skip=["a/*"]).judge_may_skip == ("a/*",)


@pytest.mark.parametrize("code,build", CASES, ids=[c for c, _ in CASES])
def test_each_refusal_has_its_code(code: str, build: Callable[[], WorkflowSpec]) -> None:
    executors = CLAUDE_ONLY if code == "executor-unknown" else ALL
    if code == "judge-view-unavailable":  # ECC-AC9: `claude` declares `judge_mcp` now, so the finding needs an executor that does not
        executors = NO_JUDGE_MCP
    assert code in codes(build(), executors)


@pytest.mark.parametrize("word", ["keep", "fail"])
def test_val_ac7_the_overflow_words_keep_and_fail_are_accepted(word: str) -> None:
    spec = _step(two_step(), "review", produces={"v": Value(overflow=word)})
    assert "value-overflow-invalid" not in codes(spec, ALL)


NO_JUDGE_MCP = {"claude": dataclasses.replace(CLAUDE, judge_mcp=False)}


def test_ecc_ac9_a_wiki_page_artifact_is_readable_by_a_claude_judge() -> None:
    spec = _step(two_step(), "draft", produces={"page": "wiki_page"})
    assert "judge-view-unavailable" not in codes(spec, CLAUDE_ONLY)  # `claude` declares `judge_mcp`
    assert "judge-view-unavailable" not in codes(spec, ALL)
    assert "judge-view-unavailable" in codes(spec, NO_JUDGE_MCP)  # still a finding where `judge_mcp` is false


def test_codes_are_distinct_per_fixture() -> None:
    assert len({c for c, _ in CASES}) == len(CASES)


@pytest.mark.parametrize(("seconds", "refused"), [(0, True), (14_401, True), (1, False), (14_400, False)])
def test_clim_ac2_a_gate_check_timeout_is_a_whole_number_from_1_to_14400(seconds: int, refused: bool) -> None:  # CLIM-AC2
    found = [f for f in errors(validate(_gate(two_step(), "draft", check_timeout_s=seconds), CLAUDE_ONLY))
             if f.code == "timeout-invalid"]
    assert bool(found) is refused
    if refused:
        assert found[0].unit == "draft" and "14400" in found[0].message.replace(",", "").replace("_", "")


def _declared(**fields: Any) -> WorkflowSpec:
    spec = two_step()
    return api.Workflow(order=spec.order, units=spec.units, issue_repository="acme/x", **fields)


def test_kil_ac13_a_workflow_declares_the_summary_pattern_of_a_prefix() -> None:  # KIL-AC13, CHK-B12
    assert _declared(command_summary_patterns={"python": "FAILED"}).command_summary_patterns == {"python": "FAILED"}
    assert _declared().command_summary_patterns == {}


@pytest.mark.parametrize(("patterns", "word"), [({"python": "("}, "python"), ({"python": 3}, "python"),
                                                ({4: "FAILED"}, "4")], ids=["no-compile", "value", "key"])
def test_kil_ac13_a_summary_pattern_that_is_not_valid_is_refused_when_the_workflow_is_built(
        patterns: dict[Any, Any], word: str) -> None:  # KIL-AC13, CHK-B12
    with pytest.raises(ValueError, match=word):
        _declared(command_summary_patterns=patterns)


def test_a_well_formed_contest_is_not_refused_as_not_in_release() -> None:  # CTS-AC1 (CTS-B6)
    spec = two_step()
    step = Step(prompt="Alternative {request}", tools=["read"], produces={"alt": Value()},
                gate=Gate(judge=Judge(stance="V."), criteria=[crit("c-alt")]))
    units = {**spec.units, "later": api.Contest(step=step, slots=[api.Slot("a", model="small"),
                                                                  api.Slot("b", model="large")])}
    spec = dataclasses.replace(spec, units=units, order=(*spec.order, "later"))
    assert not [f for f in validate(spec, CLAUDE_ONLY) if f.code == "not_in_release"]
    assert codes(spec) == set()


def test_wfm_ac6_a_council_is_not_refused_not_in_release() -> None:  # WFM-AC6 (WFM-B10, WFM-B13)
    spec = two_step()
    judged = Gate(judge=Judge(stance="Verify.", references=["positions"]), criteria=[crit("c-dec")])
    unit = api.Council(question="Which design?", members=[api.Member(name="a", stance="x"), api.Member(name="b", stance="y")],
                       chair=api.Chair(), gate=judged)
    spec = dataclasses.replace(spec, units={**spec.units, "later": unit}, order=(*spec.order, "later"))
    assert "not_in_release" not in {f.code for f in validate(spec, CLAUDE_ONLY)}


def test_scr_ac1_script_cache_is_built_and_its_own_refusals_hold() -> None:  # SCR-AC1
    ok = Script(run=["pytest"], cache="thread", side_effects="none", inputs=["x"])
    assert codes(_step(two_step(), "draft", before=(ok,))) == set()  # no `not_in_release` for `cache: thread`
    assert codes(_step(two_step(), "draft", after=(ok,))) == set()
    effects = Script(run=["pytest"], cache="thread", side_effects="workspace", inputs=["x"])
    assert "script-cache-side-effects" in codes(_step(two_step(), "draft", before=(effects,)))  # SCR-B6
    no_inputs = Script(run=["pytest"], cache="thread", side_effects="none")
    assert "script-cache-side-effects" in codes(_step(two_step(), "draft", before=(no_inputs,)))
    assert "not_in_release" not in codes(_step(two_step(), "draft", before=(effects, no_inputs)))


def _back_unit(**gate: Any) -> WorkflowSpec:
    """`two_step` plus a script unit `regen` whose gate has no judge and `on_fail: back` (HUM-B15, HUM-B18)."""
    spec = two_step()
    fields: dict[str, Any] = {"check": not_module_level, "on_fail": "back", "back_targets": ["draft"]}
    fields.update(gate)
    units = dict(spec.units)
    units["regen"] = Script(call=not_module_level, summary="Regenerate", gate=Gate(**fields))
    return dataclasses.replace(spec, units=units, order=(*spec.order, "regen"))


def test_hum_ac13_on_fail_back_refusals_each_have_their_code() -> None:  # HUM-AC13 (HUM-B18)
    judged = _back_unit(judge=Judge(stance="V.", brief="Read it"), criteria=[crit("c-regen")])
    assert "back-with-judge" in codes(judged)
    item = Step(prompt="Do {item}", tools=["read"], produces={"note": Value()},
                gate=Gate(judge=Judge(stance="V."), criteria=[crit("c-item")], on_fail="back", back_targets=["draft"]))
    spec = two_step()
    units = {"draft": spec.units["draft"], "phase": api.Map(items_from=("draft", "notes"), step=item)}
    mapped = dataclasses.replace(spec, units=units, order=("draft", "phase"))
    assert "back-on-map" in codes(mapped)
    assert "back-target-missing" in codes(_back_unit(back_targets=[]))
    assert codes(_back_unit(back_targets=["draft", "review"])) == set()  # several targets validate on a gate with no judge
    assert codes(_back_unit()) == set()  # a judge-less gate with one earlier back target validates


def test_subworkflow_kind_is_not_refused_as_not_in_release() -> None:  # SWF-AC1
    spec = two_step()
    units = dict(spec.units)
    units["setup"] = api.Subworkflow(workflow="child")
    spec = dataclasses.replace(spec, units=units, order=(*spec.order, "setup"))
    assert "not_in_release" not in {f.code for f in validate(spec, CLAUDE_ONLY)}


def test_later_fields_not_in_release() -> None:
    spec = _step(two_step(), "draft")
    spec = _unit(spec, "draft", extra={"council_seats": 3})
    assert "not_in_release" in codes(spec)


def portable() -> WorkflowSpec:
    """Only tiers and the six portable capabilities (CON-AC5, WFM-AC5)."""
    return _step(two_step(), "draft", tools=("read", "search", "list", "edit", "write", "shell"), model="medium")


@pytest.mark.parametrize("executor", sorted(DECLARED))
def test_portable_workflow_valid_on_all_four(executor: str) -> None:
    spec = dataclasses.replace(portable(), default_executor=executor)
    assert errors(validate(spec, ALL)) == []


def test_wfm_b3_no_binding_refuses() -> None:
    no_medium = dataclasses.replace(DECLARED["antigravity"], binds_aliases=frozenset({"small", "large"}))
    spec = dataclasses.replace(portable(), default_executor="antigravity")
    assert "alias-unbound" in codes(spec, {**ALL, "antigravity": no_medium})


def test_effort_only_warns() -> None:
    spec = dataclasses.replace(_step(two_step(), "draft", session_options=SessionOptions(effort="high")),
                               default_executor="messages-api")
    spec = _step(spec, "draft", tools=("read", "write", "shell"))
    assert not any(f.code == "effort-unsupported" for f in validate(spec, ALL))  # messages-api applies it
    no_effort = dataclasses.replace(DECLARED["messages-api"], session_options=frozenset())
    found = validate(spec, {**ALL, "messages-api": no_effort})
    assert any(f.code == "effort-unsupported" and f.severity == "warning" for f in found)
    assert "effort-unsupported" not in {f.code for f in errors(found)}


def test_criterion_without_method_warns() -> None:
    spec = _gate(two_step(), "draft", criteria=(Criterion(id="x", text="Good"),))
    assert any(f.code == "criterion-no-check-method" for f in validate(spec, CLAUDE_ONLY))


def test_route_and_switch_fixtures_valid() -> None:
    from .fixtures.workflows import routed, single_route, switched

    for spec in (routed(), switched(), single_route()):
        assert errors(validate(spec, CLAUDE_ONLY)) == [], spec.order


def test_template_key_not_on_every_path_warns() -> None:
    from .fixtures.workflows import routed

    spec = routed()
    units = dict(spec.units)
    units["review"] = Step(prompt="Review {mode}", tools=["read"],
                           gate=Gate(judge=Judge(stance="V."), criteria=[crit("c2")]))
    spec = dataclasses.replace(spec, units=units)
    assert errors(validate(spec, CLAUDE_ONLY)) == []
