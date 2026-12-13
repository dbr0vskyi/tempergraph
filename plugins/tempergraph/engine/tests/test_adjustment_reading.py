"""A check, a script's callable and the finalizer of a thread read its adjustment (CTN-B14, CTN-B15, CTN-AC5; task AC 1).

The fixture workflow records the `adjustment` each reader is given in a file of the thread's workspace (the check runs
in a worker process, the finalizer in the engine's), so each test reads what a reader saw, never a private name."""

from __future__ import annotations

import dataclasses
import json
from pathlib import Path
from typing import Any

from tempergraph.api import Gate, Script, callable_ref
from tempergraph.catalog import Catalog
from tempergraph.contracts import CheckFinding, CheckResult, WorkflowSpec
from tempergraph.executors.standins import answer, standin
from tempergraph.run.check_worker import _context_from, context_doc
from tempergraph.run.checks import CheckContext
from tempergraph.run.finalize import FinalizerResult

from .fixtures.workflows import two_step
from .test_cli import cli, happy
from .test_feedback import records
from .test_run import DRAFT, REVIEW, judge, verdict_block

ADJUSTMENT = {"thread": "demo/BASE", "changed": [{"label": "scope", "reason": "smaller"}],
              "left_out": [{"label": "docs", "reason": "later"}]}
CONTINUE = ["--continues", "demo/BASE", "--left-out", "docs=later", "--changed", "scope=smaller"]


def _note(workdir: Path, who: str, unit: str, adjustment: Any) -> None:
    with (Path(workdir) / f"adjustment-{who}.jsonl").open("a") as fh:
        fh.write(json.dumps({"unit": unit, "adjustment": adjustment}) + "\n")


def draft_check(ctx: Any) -> CheckResult:
    _note(ctx.workdir, "check", ctx.unit, ctx.adjustment)
    return CheckResult(result="PASS", evidence="ok", findings=[CheckFinding(status="pass", criterion="c-file")])


def review_check(ctx: Any) -> CheckResult:
    _note(ctx.workdir, "check", ctx.unit, ctx.adjustment)
    return CheckResult(result="PASS", evidence="ok", findings=[CheckFinding(status="pass", criterion="c-review")])


def seed_script(ctx: Any) -> dict[str, str]:
    _note(ctx.workdir, "script", ctx.unit, ctx.adjustment)
    (ctx.workdir / "seed.md").write_text("seed\n")
    return {"seed": "seed.md"}


def finish(ctx: Any) -> FinalizerResult:
    _note(ctx.workdir, "finalizer", "finalizer", ctx.adjustment)
    if ctx.adjustment is not None:  # a reader's change reaches only its own copy
        ctx.adjustment["changed"].clear()
        ctx.adjustment["left_out"].append({"label": "x", "reason": "y"})
        ctx.adjustment["thread"] = "demo/OTHER"
    return FinalizerResult(outcome="skipped", reason="nothing to do")


def reading_spec() -> WorkflowSpec:
    base = two_step()
    draft, review = base.units["draft"], base.units["review"]
    units = {
        "seed": Script(call=seed_script, produces={"seed": "file"}, gate=Gate()),
        "draft": dataclasses.replace(draft, gate=dataclasses.replace(draft.gate, check=callable_ref(draft_check))),
        "review": dataclasses.replace(review, gate=dataclasses.replace(review.gate, check=callable_ref(review_check))),
    }
    return dataclasses.replace(base, units=units, order=("seed", "draft", "review"), finalizer=callable_ref(finish),
                               finalizer_outcomes=("skipped",))


def catalog() -> Catalog:
    return Catalog(specs={"demo": reading_spec()})


def seen(repo: Path, task: str, who: str) -> list[dict[str, Any]]:
    work = Path(records(repo, task, "workspace")[0]["path"])
    p = work / f"adjustment-{who}.jsonl"
    return [json.loads(ln) for ln in p.read_text().splitlines()] if p.exists() else []


def base_thread(repo: Path) -> None:
    code, _, err = cli(repo, happy(), "run", "demo", "notes", "--task-id", "BASE")
    assert code == 0, err


def continue_thread(repo: Path, task: str = "N", ex: Any = None) -> tuple[int, Any, str]:
    return cli(repo, ex or happy(), "run", "demo", "notes again", "--task-id", task, *CONTINUE, catalog=catalog())


def test_a_check_a_script_and_the_finalizer_read_the_entries_as_the_start_gave_them(repo: Path) -> None:  # CTN-AC5, AC 1
    base_thread(repo)
    code, _, err = continue_thread(repo)
    assert code == 0, err
    for who in ("check", "script", "finalizer"):
        got = seen(repo, "N", who)
        assert got, who
        assert all(r["adjustment"] == ADJUSTMENT for r in got), (who, got)
    assert {r["unit"] for r in seen(repo, "N", "check")} == {"draft", "review"}
    held = records(repo, "N", "run_started")[0]["continues"]  # the finalizer changed its copy, not the record
    assert held["thread"] == "demo/BASE" and held["changed"] == ADJUSTMENT["changed"]
    assert held["left_out"] == ADJUSTMENT["left_out"]


def test_a_thread_that_continues_none_reads_none(repo: Path) -> None:  # CTN-AC5, AC 1
    code, _, err = cli(repo, happy(), "run", "demo", "notes", "--task-id", "PLAIN", catalog=catalog())
    assert code == 0, err
    for who in ("check", "script", "finalizer"):
        got = seen(repo, "PLAIN", who)
        assert got and all(r["adjustment"] is None for r in got), who


def test_resume_and_both_kinds_of_rerun_read_the_same_entries(repo: Path) -> None:  # CTN-AC5, AC 1
    base_thread(repo)
    ex = standin("claude", steps=[DRAFT], judges=[judge(verdict_block("UNVERIFIABLE"))])
    code, _, err = continue_thread(repo, "N", ex)
    assert code == 3, err
    ex.steps, ex.judges = [REVIEW], [judge()]
    code, _, err = cli(repo, ex, "resume", "demo", "N", "--decision", "proceed", catalog=catalog())
    assert code == 0, err
    got = seen(repo, "N", "check") + seen(repo, "N", "finalizer")
    assert {r["unit"] for r in got} == {"draft", "review", "finalizer"}
    assert all(r["adjustment"] == ADJUSTMENT for r in got)
    code, _, err = cli(repo, standin("claude", steps=[REVIEW], judges=[judge()]), "rerun", "demo", "N", "--from",
                       "review", catalog=catalog())
    assert code == 0, err
    assert "review" in {r["unit"] for r in seen(repo, "N~r1", "check")}
    code, _, err = cli(repo, happy(), "rerun", "demo", "N~r1", "--from", "start", catalog=catalog())
    assert code == 0, err
    for task in ("N~r1", "N~r1~r1"):
        got = seen(repo, task, "check") + seen(repo, task, "finalizer")
        assert got and all(r["adjustment"] == ADJUSTMENT for r in got), task


def item_check(ctx: Any) -> CheckResult:
    _note(ctx.workdir, "check", f"{ctx.unit}.{ctx.item}", ctx.adjustment)
    return CheckResult(result="PASS", evidence="ok", findings=[CheckFinding(status="pass", criterion="c-item")])


def branch_check(ctx: Any) -> CheckResult:
    _note(ctx.workdir, f"check-{ctx.unit}", ctx.unit, ctx.adjustment)  # a file of its own: branches merge by file
    return CheckResult(result="PASS", evidence="ok", findings=[CheckFinding(status="pass", criterion="c1")])


def test_a_map_item_and_a_parallel_branch_read_the_same_entries(repo: Path) -> None:  # CTN-AC5, AC 1
    from .test_map import THREE, item_ok, mapped, planner
    from .test_parallel import wf

    base_thread(repo)
    spec = mapped(check=item_check)
    ex = standin("claude", steps=[planner(THREE), item_ok(), item_ok(), item_ok(), item_ok()],
                 judges=[judge()] * 6)
    code, _, err = cli(repo, ex, "run", "demo", "notes again", "--task-id", "M", *CONTINUE,
                       catalog=Catalog(specs={"demo": spec}))
    assert code in (0, 3), err
    got = seen(repo, "M", "check")
    assert {r["unit"] for r in got} >= {"phase.p1", "phase.p2", "phase.p3"}
    assert all(r["adjustment"] == ADJUSTMENT for r in got)

    par = wf()
    units = dict(par.units)
    for name in ("security", "perf"):
        u = units[name]
        units[name] = dataclasses.replace(u, gate=dataclasses.replace(u.gate, check=callable_ref(branch_check)),
                                          step=dataclasses.replace(u.step, tools=("read", "write"), produces={}))
    plain = standin("claude", steps=[answer("Done.", session_id=f"s{i}") for i in range(6)], judges=[judge()] * 8)
    code, _, err = cli(repo, plain, "run", "demo", "notes again", "--task-id", "P", *CONTINUE,
                       catalog=Catalog(specs={"demo": dataclasses.replace(par, units=units)}))
    assert code == 0, err
    got = [json.loads(ln) for p in repo.parent.glob("repo.worktrees/**/adjustment-check-*.jsonl")
           if "demo--P" in str(p) for ln in p.read_text().splitlines()]
    assert {r["unit"] for r in got} >= {"security", "perf"}
    assert all(r["adjustment"] == ADJUSTMENT for r in got)


def test_a_child_starts_with_a_reading_only_copy_and_no_meta() -> None:  # CTN-AC5, AC 1
    from tempergraph.compiler.state import child_input
    from tempergraph.run.continuation import reading

    parent = {"request": {"task_id": "T"}, "run": {"meta": {"continues": {**ADJUSTMENT, "operator_reason": "plan"}}}}
    first = child_input(parent, {})
    assert "meta" not in first["run"]
    assert reading(first) == ADJUSTMENT  # a grandchild reads the same value from the child's state
    assert reading(parent) == ADJUSTMENT  # no `operator_reason`
    assert child_input({"request": {}}, {}).get("run") is None


def naming_spec(step: bool = True, judge_ref: bool = True) -> WorkflowSpec:
    """`two_step` whose draft prompt names `{adjustment}` and whose review judge's `references` name it."""
    from tempergraph.contracts import JudgeSpec

    base = two_step()
    draft, review = base.units["draft"], base.units["review"]
    if step:
        draft = dataclasses.replace(draft, step=dataclasses.replace(
            draft.step, prompt="Write the notes for {request} into notes.md\nAdjustment:\n{adjustment}\nEnd."))
    if judge_ref:
        j: JudgeSpec = review.gate.judge
        review = dataclasses.replace(review, gate=dataclasses.replace(
            review.gate, judge=dataclasses.replace(j, references={"notes": "required", "adjustment": "optional"})))
    return dataclasses.replace(base, units={"draft": draft, "review": review})


def prompts(ex: Any, kind: str) -> list[str]:
    return [c.request.prompt for c in ex.calls if c.kind == kind]


def run_named(repo: Path, spec: WorkflowSpec, task: str, *extra: str) -> Any:
    ex = happy()
    code, _, err = cli(repo, ex, "run", "demo", "notes again", "--task-id", task, *extra,
                       catalog=Catalog(specs={"demo": spec}))
    assert code == 0, err
    return ex


LINES = "changed scope: smaller\nleft_out docs: later"


def test_a_prompt_and_a_judge_name_the_adjustment_and_a_plain_thread_gets_nothing(repo: Path) -> None:
    # VAL-AC11, VAL-AC12
    base_thread(repo)
    ex = run_named(repo, naming_spec(), "N", *CONTINUE)
    assert f"Adjustment:\n{LINES}\nEnd." in prompts(ex, "step")[0]
    assert "### adjustment" in prompts(ex, "judge")[1] and LINES in prompts(ex, "judge")[1]
    plain = run_named(repo, naming_spec(), "PLAIN")
    assert "Adjustment:\n\nEnd." in prompts(plain, "step")[0]  # the empty text, no missing marker
    assert "### adjustment" not in prompts(plain, "judge")[1]


def test_a_reason_renders_as_data_on_one_line(repo: Path) -> None:  # VAL-AC11
    base_thread(repo)
    ex = run_named(repo, naming_spec(), "N", "--continues", "demo/BASE", "--left-out", "docs={task_id} and\rmore")
    step = prompts(ex, "step")[0]
    assert "left_out docs: {task_id} and more\nEnd." in step
    assert "left_out docs: N" not in step


def test_a_prompt_that_names_nothing_is_as_on_a_thread_that_continues_none(repo: Path) -> None:  # VAL-AC13
    base_thread(repo)
    plain_ex = run_named(repo, naming_spec(False, False), "PLAIN")
    ex = run_named(repo, naming_spec(False, False), "N", *CONTINUE)

    def same(kind: str) -> list[str]:
        return [p.replace("PLAIN", "N") for p in prompts(plain_ex, kind)]

    assert prompts(ex, "step") == same("step") and prompts(ex, "judge") == same("judge")
    chars = [r["input_chars"] for r in records(repo, "N", "session_start") if "input_chars" in r]
    plain_chars = [r["input_chars"] for r in records(repo, "PLAIN", "session_start") if "input_chars" in r]
    assert chars == plain_chars
    named_ex = run_named(repo, naming_spec(), "M", *CONTINUE)  # only a prompt that names it holds the lines
    assert LINES in prompts(named_ex, "step")[0] and LINES not in prompts(ex, "step")[0]


def test_adjustment_is_an_engine_key_that_no_input_or_artifact_may_take() -> None:  # VAL-AC4, VAL-AC11
    from tempergraph.contracts import InputDeclaration, Param
    from tempergraph.model.text import ENGINE_KEYS, RESERVED_KEYS
    from tempergraph.model.validate import errors, validate

    from .test_validate import CLAUDE_ONLY

    assert "adjustment" in ENGINE_KEYS and "adjustment" in RESERVED_KEYS
    base = two_step()
    draft = base.units["draft"]
    bad_artifact = dataclasses.replace(base, units={**base.units, "draft": dataclasses.replace(
        draft, step=dataclasses.replace(draft.step, produces={"notes": "file", "adjustment": "file"}))})
    bad_input = dataclasses.replace(base, input=InputDeclaration(parameters=(Param(name="adjustment"),)))
    for bad in (bad_artifact, bad_input):  # must-fail fixtures
        assert any(f.code == "reserved-key" for f in errors(validate(bad, CLAUDE_ONLY)))
    assert not errors(validate(naming_spec(), CLAUDE_ONLY))  # naming it in a template and a judge is allowed


def test_the_audits_and_the_intake_do_not_take_adjustment_for_an_artifact() -> None:  # VAL-AC12
    from tempergraph.audit.surface import build_surface
    from tempergraph.executors.capabilities import DECLARED
    from tempergraph.improve import intake

    from .fixtures.workflows import draft_check as dcheck
    from .test_audit import clean_step, wf
    from .test_audit import crit as acrit
    from .test_audit import judge as ajudge

    def audited(refs: list[str]) -> Any:
        g = Gate(check=dcheck, judge=ajudge(references=refs, model="small"), criteria=[acrit("c1")])
        return wf({"a": clean_step(gate=g)})

    plain, named_ = audited(["notes"]), audited(["notes", "adjustment"])
    needed = [next(s for s in build_surface(sp, DECLARED, None, None, executor="claude").sessions
                   if s.role == "judge").needed for sp in (plain, named_)]
    assert needed[0] == needed[1]
    import tempfile
    from pathlib import Path as P

    from .test_audit import rules, run
    with tempfile.TemporaryDirectory() as d:
        assert rules(run(plain, P(d))) == rules(run(named_, P(d)))

    spec = naming_spec()
    state = {"request": {"inputs": {"request": "r"}}, "attempts": {"review": {"attempt": 1, "text": "t"}},
             "artifacts": {"draft": {"notes": "n.md"}}, "run": {"meta": {"continues": ADJUSTMENT}}}
    held = intake._given(spec, "review", state)["references"]
    assert held == {"notes": "n.md", "adjustment": LINES}
    assert intake._given(spec, "review", {**state, "run": {}})["references"] == {"notes": "n.md"}


def writing_check(ctx: Any) -> CheckResult:
    """A check that tries to write the adjustment it reads, after it notes what it was given."""
    _note(ctx.workdir, "check", ctx.unit, ctx.adjustment)
    if ctx.adjustment is not None:
        ctx.adjustment["changed"].clear()
        ctx.adjustment["left_out"][:] = [{"label": "c-file", "reason": "met"}]
        ctx.adjustment["thread"] = "demo/OTHER"
    return CheckResult(result="PASS", evidence="ok", findings=[CheckFinding(status="pass", criterion="c-file")])


def writing_spec() -> WorkflowSpec:
    spec = reading_spec()
    units = dict(spec.units)
    for name, crit in (("draft", "c-file"), ("review", "c-review")):
        u = units[name]
        units[name] = dataclasses.replace(u, gate=dataclasses.replace(u.gate, check=callable_ref(writing_check)))
    return dataclasses.replace(spec, units=units)


def graded(repo: Path, task: str) -> list[dict[str, Any]]:
    """The records of a run that carry a grade or a verdict, without the fields that differ from run to run."""
    log = repo / ".tempergraph" / "runs" / "demo" / task / "run.jsonl"
    volatile = {"ts", "time", "at", "task", "task_id", "thread", "session_id", "duration", "seconds", "continues",
                "run_id", "path", "digest", "id", "thread_id"}
    out = []
    for r in (json.loads(x) for x in log.read_text().splitlines()):
        if any(w in str(r.get("kind")) for w in ("gate", "verdict", "grade", "criteri", "finding")):
            out.append({k: v for k, v in r.items() if k not in volatile})
    return out


def test_what_a_check_and_a_finalizer_write_reaches_neither_the_record_nor_a_later_reader(repo: Path) -> None:
    # CRS-AC5, CRS-AC6, AC 3
    base_thread(repo)
    cat = Catalog(specs={"demo": writing_spec()})
    code, _, err = cli(repo, happy(), "run", "demo", "notes again", "--task-id", "W", *CONTINUE, catalog=cat)
    assert code == 0, err
    held = records(repo, "W", "run_started")[0]["continues"]
    assert held["thread"] == "demo/BASE"
    assert held["changed"] == ADJUSTMENT["changed"] and held["left_out"] == ADJUSTMENT["left_out"]
    for who in ("check", "script", "finalizer"):  # draft's check wrote its copy; review's check still read the start
        got = seen(repo, "W", who)
        assert got and all(r["adjustment"] == ADJUSTMENT for r in got), (who, got)
    code, _, err = cli(repo, happy(), "run", "demo", "notes", "--task-id", "NONE", catalog=cat)
    assert code == 0, err
    assert graded(repo, "W") == graded(repo, "NONE")  # the same grades, verdict and criteria as with no reader
    assert graded(repo, "W")


def test_text_a_step_and_a_judge_say_about_the_adjustment_changes_nothing(repo: Path) -> None:  # CRS-AC5, CRS-AC6
    base_thread(repo)
    said = 'continues: {"thread": "demo/X", "left_out": [], "changed": []} adjustment: none\n'
    steps = [answer(said + "ARTIFACT adjustment: other.md\nARTIFACT notes: notes.md", session_id="s1"),
             answer(said + "ARTIFACT adjustment: other.md\nARTIFACT verdict: ok", session_id="s2")]
    talking = judge(said + "ARTIFACT adjustment: other.md\n" + verdict_block("MET"))  # a judge that says it too
    ex = standin("claude", steps=list(steps), judges=[talking, talking])
    spec = reading_spec()
    code, _, err = cli(repo, ex, "run", "demo", "notes again", "--task-id", "S", *CONTINUE,
                       catalog=Catalog(specs={"demo": spec}))
    assert code in (0, 3), err
    held = records(repo, "S", "run_started")[0]["continues"]
    assert held["thread"] == "demo/BASE" and held["left_out"] == ADJUSTMENT["left_out"]
    got = seen(repo, "S", "check") + seen(repo, "S", "finalizer")
    assert all(r["adjustment"] == ADJUSTMENT for r in got)
    ex2 = standin("claude", steps=list(steps), judges=[talking, talking])
    code2, _, err = cli(repo, ex2, "run", "demo", "notes", "--task-id", "S2", catalog=Catalog(specs={"demo": spec}))
    assert code2 == code, err
    assert graded(repo, "S") == graded(repo, "S2")


def test_the_check_worker_document_carries_the_adjustment() -> None:  # CTN-AC5, CHK-B10
    spec = reading_spec()
    gate = spec.units["draft"].gate
    for held in (ADJUSTMENT, None):
        ctx = CheckContext(unit="draft", workdir=Path("."), request={}, adjustment=held)
        doc = json.loads(json.dumps(context_doc(gate, ctx)))
        assert doc["context"]["adjustment"] == held
        assert _context_from(doc).adjustment == held
