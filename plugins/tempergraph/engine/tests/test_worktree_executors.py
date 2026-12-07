"""The working directory a session is given in a run on a worktree is the run worktree, and a `claude` launch cannot
leave it (WTR-AC4, WTR-B25, WTR-B12, WTR-B24). Scripted sessions only: the executors with launch code are the stand-in
and `claude`; `agent-sdk`, `messages-api` and `antigravity` exist as names and capability rows and have no launch code
to record a working directory from."""

from __future__ import annotations

import dataclasses
import json
import re
import subprocess
from pathlib import Path
from typing import Any

import pytest

from tempergraph.api import Gate, Script, Workflow
from tempergraph.constants import ExitCode
from tempergraph.contracts import EventSink, SessionRequest, SessionResult, ViewSet, WorkflowSpec
from tempergraph.executors import launcher
from tempergraph.executors.binding import BindingTable
from tempergraph.executors.claude import ClaudeExecutor
from tempergraph.executors.standins import answer
from tempergraph.run import asking
from tempergraph.store.layout import run_dir, state_root_path

from .fixtures import streams as S
from .fixtures.workflows import named
from .test_ask_wait import BREAK, again, begin, break_the_file
from .test_run import MET
from .test_writer_branches import Writers, branch_step, go, thread_values, worktrees_root


def one_writer_step() -> WorkflowSpec:
    """One unit that declares `write`, so the workspace `auto` resolves to a run worktree."""
    from tempergraph.api import Routing

    return named(Workflow(order=["plan"], units={"plan": branch_step("plan", ("read", "write"))}, issue_repository="acme/x",
                          routing=Routing(description="Plan")))


def recorded_path(repo: Path, spec: WorkflowSpec, task: str) -> Path:
    record = thread_values(repo, spec, task)["workspace"]
    assert record["mode"] == "worktree", record
    return Path(record["path"])


def test_a_stand_in_session_is_given_the_run_worktree_as_its_working_directory(repo: Path) -> None:  # WTR-AC4 (WTR-B25)
    spec = one_writer_step()
    ex = Writers({"plan": {"notes.txt": "n\n"}})
    out = go(repo, spec, ex, "X-1")
    assert out.exit_code is ExitCode.FINISHED, out.message
    path = recorded_path(repo, spec, "X-1")
    assert path == worktrees_root(repo) / "demo--X-1"
    assert ex.workdirs[("step", "plan")] == path and ex.workdirs[("judge", "plan")] == path  # step and judge


class Recording(Writers):
    """`Writers` that also keeps each prompt and judge request, and writes the answer it was given into its file."""

    def __init__(self) -> None:
        super().__init__()
        self.prompts: dict[tuple[str, str], str] = {}
        self.roots: list[str] = []

    def run_step(self, req: SessionRequest, sink: EventSink) -> SessionResult:
        unit = req.session_key.split(".")[0]
        self.prompts[("step", unit)] = req.prompt
        found = re.search(r"env: (\S+)", req.prompt)
        self.writes = {unit: {"out.txt": f"env: {found.group(1) if found else ''}\n"}}
        return super().run_step(req, sink)

    def run_judge(self, req: SessionRequest, views: ViewSet, sink: EventSink) -> SessionResult:
        unit = req.session_key.split(".")[0]
        self.prompts[("judge", unit)] = req.prompt
        self.roots = [str(r) for r in req.read_roots]
        return super().run_judge(req, views, sink)


def ask_then_write(refs: list[str] | None = None) -> WorkflowSpec:
    from tempergraph.api import Ask, Gate, Judge, Question, Routing, Step

    from .fixtures.workflows import crit

    qs = [Question("env", "Which environment?", kind="choice", choices=["staging", "prod"], default="staging")]
    step = Step(prompt="Write {request} from {answers}", tools=["read", "write"],
                gate=Gate(judge=Judge(stance="V.", references=refs or []), criteria=[crit("c1")]))
    return named(Workflow(order=["details", "plan"], units={"details": Ask(questions=qs), "plan": step},
                          issue_repository="acme/x", routing=Routing(description="Ask, then write")))


def answered(repo: Path, spec: WorkflowSpec, ex: Any, task: str) -> Any:
    begin(repo, spec, ex, task=task)
    return again(repo, spec, ex, task=task, answers={"env": "prod"})


def answers_file_of(repo: Path, task: str) -> Path:
    return asking.answers_path(run_dir(state_root_path(repo), "demo", task), "details")


def test_answers_reach_a_worktree_step_and_judge_as_text(repo: Path) -> None:  # ASK-AC9 (ASK-B3, GRD-B13)
    spec = ask_then_write(["answers"])
    ex = Recording()
    out = answered(repo, spec, ex, "X-3")
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert recorded_path(repo, spec, "X-3").name == "demo--X-3"  # the run is in its own worktree
    path = str(answers_file_of(repo, "X-3"))
    for who in ("step", "judge"):
        prompt = ex.prompts[(who, "plan")]
        assert "env: prod" in prompt and path not in prompt, who
    state_root = str(state_root_path(repo))
    assert ex.roots == [], ex.roots  # the judge's request names no read root at all, so none of the state root or a run
    assert all(state_root not in r and "runs" not in Path(r).parts for r in ex.roots)


def test_the_recorded_case_replays_in_a_worktree(repo: Path) -> None:  # ASK-AC9, ASK-AC12
    spec = ask_then_write()
    ex = Recording()
    out = answered(repo, spec, ex, "X-4")
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert (recorded_path(repo, spec, "X-4") / "out.txt").read_text() == "env: prod\n"  # the given value, not the default
    for n, how in enumerate(("missing", "malformed"), start=5):
        task = f"X-{n}"
        broken = Recording()
        BREAK.update(how=how, path=str(answers_file_of(repo, task)))
        wf = ask_then_write()
        units = {"details": wf.units["details"], "breaker": Script(call=break_the_file, gate=Gate()),
                 "plan": wf.units["plan"]}
        wf = dataclasses.replace(wf, order=["details", "breaker", "plan"], units=units)
        out = answered(repo, wf, broken, task)
        assert out.exit_code is ExitCode.PAUSED and out.payload["reason"] == "answers_undelivered", out.message
        assert ("step", "plan") not in broken.calls
        wt = worktrees_root(repo) / f"demo--{task}"
        assert not (wt / "out.txt").exists() or "staging" not in (wt / "out.txt").read_text()


class ClaudeInAWorktree(ClaudeExecutor):
    """The real `claude` executor, its launch replaced by the fake binary on PATH, recording the working directory each
    step request carries; the judge is scripted so that one fake scenario serves the step alone."""

    def __init__(self) -> None:
        super().__init__(bindings=BindingTable())
        self.workdirs: list[Path] = []

    def run_step(self, req: SessionRequest, sink: EventSink) -> SessionResult:
        self.workdirs.append(Path(req.workdir))
        return super().run_step(req, sink)

    def run_judge(self, req: SessionRequest, views: ViewSet, sink: EventSink) -> SessionResult:
        return answer(MET, tools=("Read",), session_id="j-claude")


def test_a_claude_session_is_launched_in_the_run_worktree_without_worktree_tools(
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # WTR-AC4 (WTR-B25, WTR-B12, WTR-B24)
    rec = tmp_path / "rec.json"
    S.fake_claude(tmp_path, monkeypatch, {"record": str(rec), "lines": [S.init(), S.text("done"), S.result()]})
    launched: list[tuple[list[str], Any]] = []
    real = subprocess.Popen

    def watch(argv: Any, *args: Any, **kw: Any) -> Any:
        if Path(str(list(argv)[0])).name == "claude" and "-p" in list(argv)[:3]:  # the step launch, not a probe
            launched.append((list(argv), kw.get("cwd")))
        return real(argv, *args, **kw)

    monkeypatch.setattr(launcher.subprocess, "Popen", watch)
    spec = one_writer_step()
    ex = ClaudeInAWorktree()
    out = go(repo, spec, ex, "X-2")
    assert out.exit_code is ExitCode.FINISHED, out.message
    path = recorded_path(repo, spec, "X-2")
    assert ex.workdirs == [path]  # the step request carries the run worktree
    (argv, cwd), = launched
    assert Path(cwd) == path  # and the child process runs there
    assert argv[argv.index("--disallowedTools") + 1] == "EnterWorktree,ExitWorktree"
    assert "--worktree" not in argv and "-w" not in argv
    seen = json.loads(rec.read_text())["argv"]  # what the launched binary itself was given
    assert "--worktree" not in seen and "-w" not in seen
    assert seen[seen.index("--disallowedTools") + 1] == "EnterWorktree,ExitWorktree"
