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


def test_the_check_worker_document_carries_the_adjustment() -> None:  # CTN-AC5, CHK-B10
    spec = reading_spec()
    gate = spec.units["draft"].gate
    for held in (ADJUSTMENT, None):
        ctx = CheckContext(unit="draft", workdir=Path("."), request={}, adjustment=held)
        doc = json.loads(json.dumps(context_doc(gate, ctx)))
        assert doc["context"]["adjustment"] == held
        assert _context_from(doc).adjustment == held
