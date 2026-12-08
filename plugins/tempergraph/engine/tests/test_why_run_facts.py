"""The stop document's run facts, on state a real run wrote (x-o1b; STD-B7, STD-AC4)."""

from __future__ import annotations

import dataclasses
import json
from pathlib import Path
from typing import Any

from tempergraph.api import CheckResult, callable_ref
from tempergraph.catalog import Catalog
from tempergraph.constants import ExitCode
from tempergraph.contracts import WorkflowSpec
from tempergraph.executors.standins import standin
from tempergraph.observe import stop_document
from tempergraph.store.layout import run_dir, state_root_path

from . import test_run, test_subworkflow_run
from .fixtures.subworkflows import home_dir, register_workflow
from .test_cli import cli
from .test_parallel import FAIL, MET, ByUnit, go, wf
from .test_run import DRAFT, REVIEW, judge, verdict_block
from .test_subworkflow_run import WORK, parent


def runs_git_status(ctx: Any) -> CheckResult:
    """A check that runs one command, so its folder holds the command's output."""
    ctx.run("git status")
    return CheckResult(result="PASS", evidence="ok")


def test_std_ac4_a_stopped_thread_names_the_unit_the_stop_recorded_when_a_parallel_unit_wrote_later(
        repo: Path) -> None:
    # STD-AC4, AC 4: `security` stops at its first gate while `perf` retries, so `perf` writes records after the stop
    spec = wf(retry_budget=0, on_budget_spent="stop")
    out = go(repo, spec, ByUnit(judges={"security": [FAIL], "perf": [FAIL, MET]}))
    assert out.exit_code is ExitCode.BUDGET_OR_INFRA, out.message
    log = run_dir(state_root_path(repo), "demo", "P-1") / "run.jsonl"
    units = [r["unit"] for r in map(json.loads, log.read_text().splitlines()) if r.get("unit")]
    assert units[-1] == "perf", units  # the premise: a parallel unit's record is the newest of the log
    model = stop_document.fit(stop_document.build(state_root_path(repo), spec, "demo/P-1"))
    assert model["state"] == "stopped" and model["unit"] == "security"
    assert "stopped at: security" in stop_document.to_text(model)


def _printed(repo: Path, spec: WorkflowSpec, command: str) -> str:
    """Run a command the document gave, through the verb it names."""
    argv = command.split()
    assert argv[0] == "tempergraph"
    code, out, err = cli(repo, None, *argv[1:], catalog=Catalog(specs={spec.name: spec}))
    assert code == 0, err
    return out if isinstance(out, str) else json.dumps(out)


def _folder_text(folder: Path) -> str:
    return "".join(p.read_text(errors="replace") for p in sorted(folder.rglob("*")) if p.is_file())


def test_std_ac15_a_real_pause_at_a_gate_with_no_step_gives_the_command_that_prints_its_check_output(
        repo: Path) -> None:
    # STD-AC15, AC 3: the outcome gate has no step; its check ran `git status`, whose output is in its folder
    base = test_run.with_outcome_spec("person")
    assert base.outcome is not None
    spec = dataclasses.replace(base, outcome=dataclasses.replace(base.outcome, check=callable_ref(runs_git_status)))
    ex = standin("claude", steps=[DRAFT, REVIEW], judges=[judge(verdict_block("MET", "MET")), judge(test_run.MET)])
    assert test_run.go(repo, ex, spec, task="O-1").exit_code is ExitCode.PAUSED
    root = state_root_path(repo)
    doc = stop_document.fit(stop_document.build(root, spec, "demo/O-1"))
    assert doc["attempt"]["number"] is None and doc["attempt"]["check"]["result"] == "PASS"
    unit = doc["unit"]
    command = doc["attempt"]["check"]["output"]
    assert command == f"tempergraph logs demo/O-1 --kind check --session {unit}.1"
    folder = run_dir(root, "demo", "O-1") / "checks" / unit / "1"
    held = _folder_text(folder)
    assert held.strip()
    assert _printed(repo, spec, command).strip() == held.strip()
    assert f"output: {command}" in stop_document.to_text(doc)


CHILD_CHECK = '''

def run_git_status(ctx):
    ctx.run("git status")
    return CheckResult(result="PASS", evidence="ok")
'''


def _child_that_runs_a_command(tmp_path: Path) -> None:
    """The fixture child `child` whose `work` gate runs a command in its check and then asks a person."""
    root = register_workflow(home_dir(), tmp_path / "pkgs", "child", produces=["overview"], approval=True)
    init = root / "workflow" / "child" / "__init__.py"
    text = init.read_text()
    text = text.replace("from tempergraph.api import ", "from tempergraph.api import CheckResult, ", 1)
    text = text.replace("gate=Gate(approval=True, ", "gate=Gate(check=run_git_status, approval=True, ")
    text = text.replace("issue_repository=", "allow_commands=['git status'], issue_repository=")
    assert "check=run_git_status" in text
    init.write_text(text.replace("\n\ndef workflow():", CHILD_CHECK + "\n\ndef workflow():", 1))


def test_std_ac19_a_real_pause_inside_a_child_gives_the_command_that_prints_the_childs_check_output(
        tmp_path: Path, repo: Path) -> None:
    # STD-AC19, AC 3
    _child_that_runs_a_command(tmp_path)
    spec = parent()
    ex = standin("claude", steps=[DRAFT, WORK], judges=[judge(), judge()])
    out = test_subworkflow_run.go(repo, ex, spec)
    assert out.exit_code is ExitCode.PAUSED and out.payload["unit"] == "setup/work", (out.message, out.payload)
    root = state_root_path(repo)
    doc = stop_document.fit(stop_document.build(root, spec, "deliver/T-1"))
    command = doc["attempt"]["check"]["output"]
    assert command == "tempergraph logs deliver/T-1 --kind check --session work.1"
    held = _folder_text(run_dir(root, "deliver", "T-1") / "checks" / "work" / "1")
    assert held.strip() and _printed(repo, spec, command).strip() == held.strip()


def test_std_ac19_when_another_unit_of_the_same_name_shares_the_folder_no_output_is_named(
        tmp_path: Path, repo: Path) -> None:
    # STD-AC19, AC 3: the parent's own `work` unit checked into the same folder, so the output could be either's
    _child_that_runs_a_command(tmp_path)
    base = parent()
    units = {"draft": base.units["draft"], "work": base.units["draft"], **{k: v for k, v in base.units.items()
                                                                           if k != "draft"}}
    spec = dataclasses.replace(base, units=units, order=("draft", "work", "setup", "review"))
    ex = standin("claude", steps=[DRAFT, DRAFT, WORK], judges=[judge(), judge(), judge()])
    out = test_subworkflow_run.go(repo, ex, spec)
    assert out.exit_code is ExitCode.PAUSED and out.payload["unit"] == "setup/work", (out.message, out.payload)
    doc = stop_document.fit(stop_document.build(state_root_path(repo), spec, "deliver/T-1"))
    assert doc["unit"] == "setup/work" and doc["attempt"]["check"]["output"] is None
    text = stop_document.to_text(doc)
    assert "output: not recorded" in text and "--session work" not in text
