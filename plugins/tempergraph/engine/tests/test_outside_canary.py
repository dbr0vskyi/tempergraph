"""A string shaped like a key in a source's answer reaches no place the run keeps or publishes (OCR-B18, OCR-AC12)."""

from __future__ import annotations

import dataclasses
import json
from pathlib import Path
from typing import Any

from tempergraph.api import Gate, Judge, Routing, Step, Workflow, callable_ref
from tempergraph.catalog import Catalog
from tempergraph.constants import ExitCode
from tempergraph.contracts import CheckResult
from tempergraph.executors.standins import standin
from tempergraph.run.runner import start
from tempergraph.store.layout import run_dir, state_root_path

from . import test_outside_calls as shared
from .fixtures.workflows import crit, named
from .test_cli import cli
from .test_gate_back import A_DONE
from .test_outside_calls import COMMAND, Repo
from .test_run import NO_SLEEP, judge, records, registry

repo = shared.repo  # the fixture, shared by name

CANARY = "sk-" + "a1B2c3D4" * 4


def calling_check(ctx: Any) -> CheckResult:
    """A check that runs the command with reuse, the call a source answers."""
    run = ctx.run(COMMAND, reuse=True)
    return CheckResult(result="PASS", evidence=f"source={run.source}")


def _flow() -> Any:
    units = {"a": Step(prompt="Do {request}", tools=["read"], gate=Gate(judge=Judge(stance="V."), criteria=[crit("c-a")])),
             "b": Step(prompt="Then {request}", tools=["read"],
                       gate=Gate(check=callable_ref(calling_check), judge=Judge(stance="V."), criteria=[crit("c-b")],
                                 check_timeout_s=120))}  # OSS-B2: room for the fixture source's 60 s bound
    return named(Workflow(order=["a", "b"], units=units, issue_repository="acme/x",
                          allow_commands=[COMMAND, "python3 fake.py"],
                          routing=Routing(description="A step whose check calls a command")))


def _files(folder: Path) -> list[Path]:
    return [p for p in sorted(folder.rglob("*")) if p.is_file()]


def test_ocr_ac12_a_key_in_an_answer_reaches_no_kept_or_published_place(repo: Repo) -> None:
    # OCR-AC12, AC 8
    repo.mode(answer={"tail": f"FAILED x {CANARY}", "output": f"line one\nFAILED y {CANARY}"})
    ex = standin("claude", steps=[A_DONE] * 4, judges=[judge()] * 4)
    out = start(_flow(), "T-1", {"request": "r"}, repo.root, registry(ex),
                dataclasses.replace(NO_SLEEP, flags={"run.outside_results": True, "run.workspace": "worktree"}))
    assert out.exit_code is ExitCode.FINISHED, out.message
    # the fixture now commits the declaration at the base: the run's worktree is made at the fixture's HEAD
    workspaces = [r for r in records(repo.root) if r["kind"] == "workspace"]
    assert workspaces and Path(workspaces[0]["path"]).resolve() != repo.root.resolve()
    folder = run_dir(state_root_path(repo.root), "demo", "T-1")
    rows = [json.loads(ln) for ln in (folder / "command_runs.jsonl").read_text(encoding="utf-8").splitlines() if ln]
    answered = [r for r in rows if r["run"].get("outside_result") == "answered"]
    assert repo.starts() == 1 and repo.machine_runs() == 0 and len(answered) == 1  # the source answered the call
    checks = [r for r in records(repo.root) if r["kind"] == "check" and r["unit"] == "b"]
    assert checks and all("source=elsewhere" in str(r.get("evidence")) for r in checks)
    for path in _files(folder):  # the run log, the stored rows and every output file of the run
        assert CANARY not in path.read_text(encoding="utf-8", errors="replace"), path
    for r in rows:
        assert CANARY not in json.dumps(r)
    assert all(CANARY not in json.dumps(c) for c in checks)
    catalog = Catalog(specs={"demo": _flow()})
    for argv in (("logs", "demo/T-1", "--kind", "check"), ("status", "demo/T-1", "--detail"), ("report",)):
        _, doc, err = cli(repo.root, None, *argv, catalog=catalog)
        assert CANARY not in json.dumps(doc) + err, argv
