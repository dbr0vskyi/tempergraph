"""A gate's readers: the declaration, its validation and the list (RDR-B1 to RDR-B4)."""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from tempergraph.api import CheckResult, Gate, Judge, Readers, Routing, Step, Value, Workflow
from tempergraph.constants import ExitCode
from tempergraph.contracts import (
    CheckFinding,
    SessionOptions,
    SessionRequest,
    SessionResult,
    Usage,
    WorkflowSpec,
)
from tempergraph.executors.capabilities import DECLARED
from tempergraph.executors.standins import answer
from tempergraph.model.validate import errors, validate
from tempergraph.run.mapping import ITEM_TEXT, MapFault, read_list
from tempergraph.run.runner import start
from tempergraph.store.layout import run_dir, state_root_path

from .fixtures.workflows import crit, named
from .test_map import THREE, planner, run
from .test_run import NO_SLEEP, judge, registry, verdict_block
from .test_self_check import Previewing


def fixture(readers: Any = None, *, judge: bool = True, order: tuple[str, ...] = ("plan", "check"),
            key: str = "phases") -> WorkflowSpec:
    plan = Step(prompt="Plan {request}", tools=["read", "write"], produces={"phases": "file"},
                gate=Gate(judge=Judge(stance="V."), criteria=[crit("c-plan")]))
    gate = Gate(judge=Judge(stance="V.") if judge else None, criteria=[crit("c-check")] if judge else [],
                readers=readers)
    check = Step(prompt="Check", tools=["read"], produces={"note": Value()}, gate=gate)
    units = {"plan": plan, "check": check}
    return named(Workflow(order=list(order), units=units, issue_repository="acme/x",
                          routing=Routing(description="Plan, then check with readers")))


def codes(spec: WorkflowSpec) -> list[str]:
    return [f.code for f in errors(validate(spec, {"claude": DECLARED["claude"]}))]


def test_a_gate_declares_readers_with_defaults() -> None:  # RDR-AC1, AC 1
    spec = fixture(Readers(items_from=("plan", "phases"), instruction="Read the item."))
    r = spec.units["check"].gate.readers
    assert r is not None
    assert (r.items_from, r.instruction, r.max_items, r.timeout_s, r.session_options) == (
        ("plan", "phases"), "Read the item.", 20, 600, None)
    assert codes(spec) == []
    assert fixture().units["check"].gate.readers is None


def test_max_items_of_fifty_validates() -> None:  # RDR-AC1, AC 1
    spec = fixture(Readers(items_from=("plan", "phases"), instruction="Read.", max_items=50))
    assert codes(spec) == []


@pytest.mark.parametrize(("build", "code"), [
    (lambda: fixture(Readers(items_from=("plan", "phases"), instruction="Read."), judge=False), "readers-no-judge"),
    (lambda: fixture(Readers(items_from=("check", "note"), instruction="Read.")), "readers-items-unit"),
    (lambda: fixture(Readers(items_from=("plan", "nothing"), instruction="Read.")), "readers-items-key"),
    (lambda: fixture(Readers(items_from=("plan", "phases"), instruction="Read.", max_items=51)),
     "readers-max-items"),
    (lambda: fixture(Readers(items_from=("plan", "phases"), instruction="Read.", timeout_s=0)),
     "readers-timeout"),
    (lambda: fixture(Readers(items_from=("plan", "phases"), instruction="  ")), "readers-instruction"),
])
def test_each_bad_declaration_has_its_own_finding(build: Callable[[], WorkflowSpec], code: str) -> None:
    # RDR-AC1, AC 1
    found = codes(build())
    assert code in found, found
    assert not [c for c in found if c.startswith("readers-") and c != code], found


# -- the one function that reads a gate's list (RDR-B3, RDR-B4) --------------------------------------------------------

def state_with(workdir: Path, payload: Any | None, *, raw: str | None = None) -> dict[str, Any]:
    if payload is None and raw is None:
        return {"artifacts": {}}
    (workdir / "list.json").write_text(raw if raw is not None else json.dumps(payload))
    return {"artifacts": {"plan": {"phases": "list.json"}}}


def read(workdir: Path, state: dict[str, Any], max_items: int = 20) -> Any:
    return read_list(("plan", "phases"), None, max_items, state, workdir)


def test_a_list_that_cannot_be_used_raises(tmp_path: Path) -> None:  # RDR-AC2, AC 1
    cases: list[tuple[Any, str | None, str]] = [
        (None, None, "map_list_missing"),
        (None, "not json", "map_list_unreadable"),
        ([f"i{n}" for n in range(21)], None, "map_too_many"),
        ([{"id": "a"}, {"id": "a"}], None, "map_duplicate_id"),
        ([{"id": "bad id!"}], None, "map_item_id"),
    ]
    for n, (payload, raw, code) in enumerate(cases):
        workdir = tmp_path / str(n)
        workdir.mkdir()
        with pytest.raises(MapFault) as err:
            read(workdir, state_with(workdir, payload, raw=raw))
        assert err.value.code == code


def test_a_usable_list_is_returned_and_an_empty_one_has_no_item(tmp_path: Path) -> None:  # RDR-AC2, AC 1
    items = read(tmp_path, state_with(tmp_path, [{"id": "a", "text": "x" * 5000}, "b", {"id": "c", "text": "t"}]))
    assert [i.id for i in items] == ["a", "b", "c"]
    assert len(items[0].text) == ITEM_TEXT == 4000
    assert read(tmp_path, state_with(tmp_path, [])) == []


# -- the readers in a run (RDR-B5 to RDR-B9, RDR-B12, RDR-B13, RDR-B19) -----------------------------------------------

EVIDENCE = "EVIDENCE-MARKER"
ACCOUNT = "ACCOUNT-MARKER"
CRITERION = "CRITERION-MARKER"
INSTRUCTION = "INSTRUCTION-MARKER read the phase"
MET = verdict_block("MET")
CHECK_STEP = answer(f"Checked {ACCOUNT}\nARTIFACT note: ok", session_id="s-check")


def passing_check(ctx: Any) -> CheckResult:
    return CheckResult(result="PASS", evidence=EVIDENCE, findings=[CheckFinding(status="pass", criterion="c-check")])


def fails_once(ctx: Any) -> CheckResult:
    if ctx.attempt == 1:
        return CheckResult(result="FAIL", evidence=EVIDENCE, findings=[
            CheckFinding(status="fail", criterion="c-check", message="not there")])
    return passing_check(ctx)


def gated(*, check: Any = passing_check, readers: Any = "default", tools: tuple[str, ...] = ("read",),
          self_check: bool = False, back: bool = False, retry_budget: int = 1) -> WorkflowSpec:
    """A plan unit that publishes a list, then a gated unit whose gate declares readers on it."""
    if readers == "default":
        readers = Readers(items_from=("plan", "phases"), instruction=INSTRUCTION)
    plan = Step(prompt="Plan {request}", tools=["read", "write"], produces={"phases": "file"},
                gate=Gate(judge=Judge(stance="V."), criteria=[crit("c-plan")]))
    gate = Gate(check=check, judge=Judge(stance="V."), criteria=[crit("c-check", CRITERION)], readers=readers,
                retry_budget=retry_budget, back_targets=["plan"] if back else [])
    unit = Step(prompt="Check", tools=list(tools), produces={"note": Value()}, self_check=self_check, gate=gate)
    return named(Workflow(order=["plan", "check"], units={"plan": plan, "check": unit}, issue_repository="acme/x",
                          routing=Routing(description="Plan, then check with readers")))


def saw(n: int) -> SessionResult:
    return answer(f"RESULT-p{n}", tools=("Read",), session_id=f"r-{n}")


TIMED_OUT = SessionResult(ok=False, timed_out=True, usage=Usage())
FAILED = SessionResult(ok=False, usage=Usage())


def kinds(ex: Any) -> list[str]:
    return [c.request.kind for c in ex.calls if c.kind == "judge"]


def final_prompt(ex: Any) -> str:
    return str([c for c in ex.calls if c.request.kind == "judge"][-1].request.prompt)


def stopped(repo: Path, spec: WorkflowSpec, task: str = "T-1") -> dict[str, Any]:
    from tempergraph.durability.checkpoint import observer_graph, open_readonly, snapshot
    from tempergraph.run.outcome import with_outcome

    with open_readonly(state_root_path(repo) / "checkpoints" / f"{spec.name}.sqlite") as saver:
        assert saver is not None
        vals = dict(snapshot(observer_graph(with_outcome(spec), saver), f"{spec.name}/{task}").values)
    return dict((vals.get("run") or {}).get("stopped") or {})


def test_the_judge_starts_after_the_third_reader_and_a_failed_check_starts_none(repo: Path) -> None:
    # RDR-AC3, AC 4: a check that fails once retries the step with no reader; the passing attempt reads three items
    out, ex = run(repo, gated(check=fails_once), [planner(THREE), CHECK_STEP, CHECK_STEP],
                  [judge(), saw(1), saw(2), saw(3), judge(MET, sid="j-check")], task="T-1")
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert [c.request.kind for c in ex.calls if c.kind == "step"] == ["step", "step", "retry"]
    assert kinds(ex) == ["judge", "reader", "reader", "reader", "judge"]  # the gate's judge follows the last reader
    assert len([c for c in ex.calls if c.request.kind == "reader"]) == 3


def test_an_upstream_claim_starts_no_reader(repo: Path) -> None:  # RDR-AC3, AC 4
    claim = answer("The plan names no phase\nUPSTREAM plan: phases.json names no phase", session_id="s-claim")
    out, ex = run(repo, gated(back=True), [planner(THREE), claim],
                  [judge(), judge(verdict_block("UNVERIFIABLE"))], task="T-1")
    assert out.exit_code is ExitCode.PAUSED and out.payload["reason"] == "upstream", out.message
    assert "reader" not in kinds(ex)


class SelfChecking(Previewing):
    """A step session that previews its gate's check once, and a judge that answers readers and judges."""

    def __init__(self, repo: Path) -> None:
        super().__init__(repo, 1)
        self.kinds: list[str] = []
        self.readers_during_preview: tuple[int, int] | None = None

    def run_step(self, req: SessionRequest, sink: Any) -> SessionResult:
        if "tempergraph self-check" not in req.prompt:
            return planner(THREE)(req)  # type: ignore[no-any-return]
        before = self.kinds.count("reader")
        super().run_step(req, sink)
        self.readers_during_preview = (before, self.kinds.count("reader"))
        return CHECK_STEP

    def run_judge(self, req: SessionRequest, views: Any, sink: Any) -> SessionResult:
        self.kinds.append(req.kind)
        if req.kind == "reader":
            return answer("RESULT", tools=("Read",), session_id=req.session_key)
        return answer(MET, tools=("Read",), session_id=f"j{len(self.kinds)}")


def test_a_self_check_starts_no_reader(repo: Path) -> None:  # RDR-AC3, AC 4
    (repo / ".gitignore").write_text("plan.md\n")
    ex = SelfChecking(repo)
    out = start(gated(self_check=True), "T-1", {"request": "x"}, repo, registry(ex), NO_SLEEP)  # type: ignore[arg-type]
    assert out.exit_code is ExitCode.FINISHED, (out.message, out.payload)
    assert ex.seen and "PASS" in ex.seen[0][1]  # the preview ran the gate's check
    assert ex.readers_during_preview == (0, 0)
    assert ex.kinds.count("reader") == 3 and ex.kinds[-1] == "judge"  # the gate's own judgement still reads three


def test_a_reader_launches_as_the_judge_does_and_is_given_its_item_only(repo: Path) -> None:  # RDR-AC4, AC 2
    spec = gated(tools=("read", "edit"), readers=Readers(
        items_from=("plan", "phases"), instruction=INSTRUCTION, timeout_s=120,
        session_options=SessionOptions(cost_cap_usd=0.4)))
    out, ex = run(repo, spec, [planner(THREE), CHECK_STEP], [judge(), saw(1), saw(2), saw(3), judge(MET, sid="j-c")],
                  task="T-1")
    assert out.exit_code is ExitCode.FINISHED, out.message
    judge_call = [c for c in ex.calls if c.request.kind == "judge"][-1]
    assert judge_call.views is not None and "Edit" not in judge_call.views.tools
    readers = [c for c in ex.calls if c.request.kind == "reader"]
    assert len(readers) == 3
    for c, item in zip(readers, THREE, strict=True):
        assert c.views is not None and c.views.tools == judge_call.views.tools
        assert not {"Edit", "Write"} & set(c.views.tools)
        assert (c.request.timeout_s, c.request.options.cost_cap_usd) == (120, 0.4)
        assert c.request.alias == judge_call.request.alias
        for held in (INSTRUCTION, item["id"], item["text"]):
            assert held in c.request.prompt
        for kept_back in (ACCOUNT, EVIDENCE, CRITERION):
            assert kept_back not in c.request.prompt
    assert ACCOUNT in judge_call.request.prompt  # the judge still gets the account and the evidence


def test_a_reader_that_times_out_or_calls_outside_its_views_is_named_and_the_others_stand(repo: Path) -> None:
    # RDR-AC5, AC 2, AC 4
    outside = answer("LEAK-p2", tools=("Read", "Write"), session_id="r-2")
    for n, second in enumerate((TIMED_OUT, outside)):
        out, ex = run(repo, gated(), [planner(THREE), CHECK_STEP],
                      [judge(), saw(1), second, saw(3), judge(MET, sid="j-c")], task=f"T-{n}")
        assert out.exit_code is ExitCode.FINISHED, out.message  # no reader changes the verdict
        prompt = final_prompt(ex)
        assert "RESULT-p1" in prompt and "RESULT-p3" in prompt and "LEAK" not in prompt
        assert "### p2\nNot read: " + ("timed_out" if second is TIMED_OUT else "outside_call") in prompt
        assert "### p1\nNot read" not in prompt


def test_readers_that_all_fail_leave_the_verdict_to_the_judge(repo: Path) -> None:  # RDR-AC7, AC 2
    from .test_command_killed import counters_of

    spec = gated()
    out, ex = run(repo, spec, [planner(THREE), CHECK_STEP], [judge(), FAILED, FAILED, FAILED, judge(MET, sid="j-c")],
                  task="T-1")
    assert out.exit_code is ExitCode.FINISHED, out.message
    prompt = final_prompt(ex)
    assert all(f"### p{n}\nNot read: failed" in prompt for n in (1, 2, 3)) and "RESULT" not in prompt
    c = counters_of(repo, spec, "check")
    assert not c.get("retries") and not c.get("infra") and not c.get("loops")


def test_readers_that_all_fail_do_not_stop_a_retry_and_spend_only_the_retry(repo: Path) -> None:
    # RDR-AC7, AC 2: PARTIAL with evidence retries; the retry attempt reads every item again and then passes
    from .test_command_killed import counters_of

    spec = gated()
    partial = verdict_block("PARTIAL")
    out, ex = run(repo, spec, [planner(THREE), CHECK_STEP, CHECK_STEP],
                  [judge(), FAILED, FAILED, FAILED, judge(partial, sid="j-1"), FAILED, FAILED, FAILED,
                   judge(MET, sid="j-2")], task="T-1")
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert kinds(ex).count("reader") == 6
    c = counters_of(repo, spec, "check")
    assert c.get("retries") == 1 and not c.get("infra") and not c.get("loops")


@pytest.mark.parametrize(("items", "problem"), [
    (None, "missing"), ("not json", "unusable"), ([f"i{n}" for n in range(21)], "unusable")])
def test_a_list_that_cannot_be_used_stops_the_run_before_any_reader(repo: Path, items: Any, problem: str) -> None:
    # RDR-AC2, AC 1
    spec = gated()
    plan = answer("Planned with no file.", session_id="plan") if items is None else planner(items)
    out, ex = run(repo, spec, [plan, CHECK_STEP], [judge()], task="T-1")
    assert out.exit_code is ExitCode.STOPPED and out.reason == "readers", out.message
    assert kinds(ex) == ["judge"]  # the plan unit's judge only: no step of the gate, no reader, no gate judge
    stop = stopped(repo, spec)
    assert stop["reason"] == "readers" and stop["unit"] == "check"
    assert all(word in str(stop["detail"]) for word in ("plan", "phases", problem))


def test_a_gate_with_no_reader_to_run_holds_nothing_of_readers(repo: Path) -> None:  # RDR-AC11, AC 1
    for n, (spec, steps) in enumerate(((gated(readers=None), planner(THREE)), (gated(), planner([])))):
        out, ex = run(repo, spec, [steps, CHECK_STEP], [judge(), judge(MET, sid="j-c")], task=f"T-{n}")
        assert out.exit_code is ExitCode.FINISHED, out.message
        assert kinds(ex) == ["judge", "judge"] and "Reader results" not in final_prompt(ex)
        rows = (run_dir(state_root_path(repo), "demo", f"T-{n}") / "run.jsonl").read_text().splitlines()
        named_reader = [r for r in map(json.loads, rows) if any(
            "reader" in str(k) or (isinstance(v, str) and v.startswith("reader")) for k, v in r.items())]
        assert not named_reader
