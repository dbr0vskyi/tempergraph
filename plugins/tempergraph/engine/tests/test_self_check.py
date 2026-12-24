"""The check preview a step runs from inside its attempt (CHK-B17, CHK-B7, CHK-AC6)."""

from __future__ import annotations

import contextlib
import io
import json
import re
import threading
from pathlib import Path
from typing import Any

import pytest
from langgraph.checkpoint.sqlite import SqliteSaver

from tempergraph.api import CheckFinding, CheckResult, Gate, Judge, Routing, Step, Workflow
from tempergraph.constants import ExitCode
from tempergraph.contracts import SessionRequest, SessionResult
from tempergraph.executors.claude import allow_rules
from tempergraph.executors.standins import answer, standin
from tempergraph.model.validate import errors, validate
from tempergraph.run import selfcheck
from tempergraph.run.runner import RunSettings, start
from tempergraph.store.layout import run_dir, state_root_path

from .conftest import hash_state
from .fixtures.workflows import crit, named
from .test_run import MET, registry

NO_SLEEP = RunSettings(sleep=lambda s: None)
CAPS = {"claude": standin("claude").capabilities()}


def plan_check(ctx: Any) -> CheckResult:
    """Passes once plan.md says `done`; says whether it ran as a preview."""
    text = (ctx.workdir / "plan.md").read_text() if (ctx.workdir / "plan.md").exists() else ""
    ok = "done" in text
    return CheckResult(result="PASS" if ok else "FAIL", evidence=f"preview={ctx.preview}",
                       findings=[CheckFinding(status="pass" if ok else "fail", criterion="c1", place="plan.md",
                                              message="the plan is complete" if ok else "the plan is not done",
                                              fix="" if ok else "finish the plan")])


def wf(self_check: bool = True, check: Any = plan_check) -> Any:
    units = {"expand": Step(prompt="Expand the plan for {request}", tools=["read", "write"], self_check=self_check,
                            gate=Gate(check=check, judge=Judge(stance="V."), criteria=[crit("c1")]))}
    return named(Workflow(order=["expand"], units=units, issue_repository="acme/x",
                          routing=Routing(description="Expand a plan")))


class Previewing:
    """A stand-in step session that calls the preview the way a model would run the granted command."""

    def __init__(self, repo: Path, calls: int, foreign: str | None = None,
                 saves: threading.RLock | None = None) -> None:
        self.inner = standin("claude")
        self.name = self.inner.name
        self.repo, self.calls, self.foreign = repo, calls, foreign
        self.saves = saves or threading.RLock()  # held between the two hashes, so no save of the run lands there
        self.compared: set[str] = set()
        self.seen: list[tuple[int, str]] = []
        self.request: SessionRequest | None = None
        self.state_during: dict[str, str] = {}

    def __getattr__(self, name: str) -> Any:
        return getattr(self.inner, name)

    def run_step(self, req: SessionRequest, sink: Any) -> SessionResult:
        self.request = req
        (ticket,) = set(re.findall(r"tempergraph self-check ([0-9a-f]{32})", req.prompt))
        root = state_root_path(self.repo)
        with self.saves:
            before = {k: v for k, v in hash_state(root).items() if "tickets/" not in k and "checks/" not in k
                      and "command_runs" not in k}
            for i in range(self.calls):
                out = io.StringIO()
                code = selfcheck.run(root, self.foreign or ticket, out)
                self.seen.append((code, out.getvalue()))
                if i == 0:
                    (Path(req.workdir) / "plan.md").write_text("done\n")
            after = {k: v for k, v in hash_state(root).items() if "tickets/" not in k and "checks/" not in k
                     and "command_runs" not in k}
        self.compared = set(before)
        changed = sorted(k for k in set(before) | set(after) if before.get(k) != after.get(k))
        self.state_during = {"same": str(before == after), "changed": ", ".join(changed)}
        return answer("Expanded.", session_id="s")

    def run_judge(self, req: SessionRequest, views: Any, sink: Any) -> SessionResult:
        return answer(MET, tools=("Read",), session_id="j")


def recs(repo: Path, kind: str) -> list[dict[str, Any]]:
    p = run_dir(state_root_path(repo), "demo", "S-1") / "run.jsonl"
    return [r for r in map(json.loads, p.read_text().splitlines()) if r["kind"] == kind]


def go(repo: Path, ex: Any, spec: Any = None) -> Any:
    (repo / ".gitignore").write_text("plan.md\n")
    return start(spec or wf(), "S-1", {"request": "x"}, repo, registry(ex), NO_SLEEP)


def test_two_previews_then_the_gates_own_check(repo: Path) -> None:  # CHK-B7
    ex = Previewing(repo, calls=2)
    out = go(repo, ex)
    assert out.exit_code is ExitCode.FINISHED, out.message
    (first, second) = ex.seen
    assert first[0] == 0 and "self-check 1 of 3: FAIL" in first[1] and "finish the plan" in first[1]
    assert "preview=True" in first[1] and second[0] == 0 and "self-check 2 of 3: PASS" in second[1]
    previews = recs(repo, "self_check")
    assert [(p["unit"], p["attempt"], p["result"]) for p in previews] == [("expand", 1, "FAIL"), ("expand", 1, "PASS")]
    assert previews[0]["findings"] == {"pass": 0, "fail": 1, "maybe": 0}
    for p in previews:  # LTG-AC7 (LTG-B7): a call that asks for no command counts none
        assert p["commands"] == {"run": 0, "reused": 0, "killed": 0, "left_to_gate": 0}
        assert isinstance(p["duration_s"], float)
    (check,) = recs(repo, "check")  # the gate's check ran after the session, as itself
    assert check["result"] == "PASS" and "preview=False" in check["evidence"]


def test_a_preview_writes_no_state_and_spends_no_budget(  # CHK-AC6, AC 1, AC 2, AC 3
        repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    saves = threading.RLock()

    def held(save: Any) -> Any:
        def locked(*args: Any, **kwargs: Any) -> Any:
            with saves:  # a write by the preview still shows: this thread may re-enter, its check worker is a process
                return save(*args, **kwargs)
        return locked

    for name in ("put", "put_writes"):
        monkeypatch.setattr(SqliteSaver, name, held(getattr(SqliteSaver, name)))
    ex = Previewing(repo, calls=2, saves=saves)
    go(repo, ex)
    assert ex.state_during == {"same": "True", "changed": ""}  # a failure names the state files that changed
    assert str(Path("checkpoints/demo.sqlite")) in ex.compared
    assert recs(repo, "budget") == [] and len(recs(repo, "gate")) == 1
    assert not list((state_root_path(repo) / "tickets").glob("*.json"))  # the ticket ended with the attempt


def test_the_limit_and_a_foreign_ticket_are_refused(repo: Path) -> None:
    ex = Previewing(repo, calls=4)
    go(repo, ex)
    assert [c for c, _ in ex.seen] == [0, 0, 0, 2] and "limit of 3" in ex.seen[3][1]
    assert len(recs(repo, "self_check")) == 3
    out = io.StringIO()
    assert selfcheck.run(state_root_path(repo), "0" * 32, out) == 2 and "unknown or expired" in out.getvalue()
    assert selfcheck.run(state_root_path(repo), "../../etc/passwd", io.StringIO()) == 2


def test_the_prompt_and_the_grant(repo: Path) -> None:
    ex = Previewing(repo, calls=0)
    go(repo, ex)
    req = ex.request
    assert req is not None and "## Check your work before you end" in req.prompt
    (cmd,) = [c for c in req.commands if c.startswith("tempergraph self-check ")]
    assert f"- `{cmd}`" in req.prompt
    assert f"Bash({cmd})" in allow_rules(("read",), req.commands, False)  # granted with no `shell` declared
    # live check L-29: "There is no shell in this step." alone made a real session skip the preview
    assert "no shell in this step except for the check preview" in req.prompt
    plain = Previewing(repo, calls=0)
    with contextlib.suppress(ValueError):  # the stand-in looks for a ticket this prompt does not hold
        start(wf(self_check=False), "S-2", {"request": "x"}, repo, registry(plain), NO_SLEEP)
    assert plain.request is not None and "self-check" not in plain.request.prompt
    assert "There is no shell in this step." in plain.request.prompt


def test_the_section_says_what_left_to_the_gate_means(repo: Path) -> None:  # PRM-AC11, AC 5
    ex = Previewing(repo, calls=0)
    go(repo, ex)
    assert ex.request is not None
    prompt = ex.request.prompt
    section = prompt.split("## Check your work before you end", 1)[1].split("\n## ", 1)[0].lower()
    for phrase in ("left to the gate", "run by the gate after the session", "do not wait for it",
                   "do not call the preview again", "comes back after the session as the gate's finding"):
        assert phrase in section
    assert "expand" not in section and "plan.md" not in section and "/" not in section
    plain = Previewing(repo, calls=0)
    with contextlib.suppress(ValueError):
        start(wf(self_check=False), "S-2", {"request": "x"}, repo, registry(plain), NO_SLEEP)
    assert plain.request is not None and "left to the gate" not in plain.request.prompt


def test_self_check_needs_a_gate_check() -> None:  # CHK-B15, CHK-B14, CHK-B10, CHK-B17
    assert not errors(validate(wf(), CAPS))
    assert "self-check-without-check" in {f.code for f in errors(validate(wf(check=None), CAPS))}
