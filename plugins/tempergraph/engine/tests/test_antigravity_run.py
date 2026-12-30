"""Whole runs of a unit on `antigravity` through `run`, against the stand-in `agy` (EAG-AC10, AC 5, AC 6, AC 7).

The operator's flag chooses the executor for the unit; its judge runs on a scripted `claude`. No test starts the real
tool.
"""

from __future__ import annotations

import dataclasses
import json
import os
import sys
from pathlib import Path
from typing import Any

import pytest

from tempergraph.api import Gate, Judge, Step, Workflow
from tempergraph.api import Routing as _Routing
from tempergraph.constants import ExitCode
from tempergraph.executors.registry import Registry
from tempergraph.executors.standins import standin
from tempergraph.improve import causes
from tempergraph.run.runner import RunSettings, start
from tempergraph.store.layout import state_root_path

from .fixtures.workflows import crit, named
from .test_run import DRAFT, judge, records

FIXTURES = Path(__file__).parent / "fixtures" / "agy"
STANDIN = FIXTURES / "standin_agy.py"
LISTING = FIXTURES / "listing" / "models.txt"
OBSERVED = FIXTURES / "observed"
RESULTS = FIXTURES / "assumed" / "results.jsonl"
CHOSEN = {"look.executor": "antigravity"}
MET = (
    "Reviewed.\n```json\n"
    + json.dumps({"criteria": [{"n": 1, "status": "MET", "evidence": "a.txt:1 shows it", "defect_in": None,
                                "no_change": False}], "gap": False, "confidence": 0.8})
    + "\n```"
)


class Rig:
    """A stand-in `agy` first on `PATH` that logs each call; `stream` picks the recorded stream it replays."""

    def __init__(self, tmp_path: Path, mp: pytest.MonkeyPatch) -> None:
        self.tmp, self.mp = tmp_path, mp
        self.bin = tmp_path / "bin"
        self.bin.mkdir()
        self.log = tmp_path / "calls.log"
        binary = self.bin / "agy"
        binary.write_text(
            f"#!{sys.executable}\nimport runpy, sys\n"
            f"open({str(self.log)!r}, 'a').write(' '.join(sys.argv[1:]) + '\\n')\n"
            f"sys.argv[0] = {str(STANDIN)!r}\nrunpy.run_path({str(STANDIN)!r}, run_name='__main__')\n",
            encoding="utf-8")
        binary.chmod(0o755)
        mp.setenv("PATH", str(self.bin) + os.pathsep + os.environ.get("PATH", ""))
        mp.setenv("STANDIN_AGY_MODELS", str(LISTING))
        self.stream(OBSERVED / "s01-init-text.jsonl")

    def stream(self, path: Path) -> None:
        self.mp.setenv("STANDIN_AGY_STREAM", str(path))

    def result_stream(self, n: int) -> None:
        """Replay line `n` of the recorded result lines as a session that exits 1."""
        line = RESULTS.read_text(encoding="utf-8").splitlines()[n - 1]
        path = self.tmp / f"result{n}.jsonl"
        path.write_text(line + "\nEXIT=1\n", encoding="utf-8")
        self.stream(path)

    def sessions(self) -> int:
        return len([c for c in self.log.read_text(encoding="utf-8").splitlines() if c not in ("--version", "models")]) \
            if self.log.exists() else 0

    def calls(self) -> list[str]:
        return self.log.read_text(encoding="utf-8").splitlines() if self.log.exists() else []


@pytest.fixture
def rig(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Rig:
    return Rig(tmp_path, monkeypatch)


def spec_of(executor: str | None = "claude", **step_more: Any) -> Any:
    step = Step(prompt="Look at {request}", tools=["read"], executor=executor, model="small", **step_more,
                gate=Gate(judge=Judge(stance="Verify.", executor="claude"), criteria=[crit("c1")]))
    return dataclasses.replace(
        named(Workflow(order=["look"], units={"look": step}, issue_repository="acme/notes",
                       routing=_Routing(description="Look at a file"))))


def claude(*judges: Any) -> Registry:
    reg = Registry()
    reg.register(standin("claude", steps=[], judges=list(judges) or [judge(MET)]))
    return reg


def settings(**more: Any) -> RunSettings:
    return RunSettings(sleep=lambda s: None, flags=CHOSEN, **more)


def agent_runs(repo: Path, task: str) -> list[dict[str, Any]]:
    return [r for r in records(repo, task) if r["kind"] == "agent_run"]


def test_a_unit_on_agy_with_its_judge_on_claude_runs_to_the_end_EAG_AC10(rig: Rig, repo: Path) -> None:
    # EAG-AC10, AC 5, AC 7: the clean step
    out = start(spec_of(), "T-1", {"request": "a.txt"}, repo, claude(), settings())
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert rig.sessions() == 1  # the unit's own session ran on `agy`; the judge ran on the scripted `claude`
    runs = agent_runs(repo, "T-1")
    on_agy = [r for r in runs if r["executor"] == "antigravity"]
    assert len(on_agy) == 1 and on_agy[0]["not_shipped"] is True
    assert all("not_shipped" not in r for r in runs if r["executor"] == "claude")


def test_a_soft_denial_and_an_error_result_and_a_broken_stream_each_end_the_run_in_a_known_way(
        rig: Rig, repo: Path) -> None:
    # AC 7: a soft denial and an error result and a stream that breaks off are not accepted as a clean step
    expected = {"s05-soft-denial.jsonl": (ExitCode.PAUSED, "escalation", "denied", None),
                "s08-error-empty-conversation.jsonl": (ExitCode.PAUSED, "budget", "model", None),
                "s11-no-result.jsonl": (ExitCode.BUDGET_OR_INFRA, "infra", None, "no_result")}
    for task, name in (("T-1", "s05-soft-denial.jsonl"), ("T-2", "s08-error-empty-conversation.jsonl"),
                       ("T-3", "s11-no-result.jsonl")):
        rig.stream(OBSERVED / name)
        out = start(spec_of(), task, {"request": "a.txt"}, repo, claude(), settings())
        first = [r for r in agent_runs(repo, task) if r["executor"] == "antigravity"][0]
        assert first["ok"] is False, name
        assert (out.exit_code, out.reason, first["error_kind"], first["infra_cause"]) == expected[name], name


def test_a_session_past_the_engine_time_limit_is_stopped_and_not_accepted(
        rig: Rig, repo: Path) -> None:
    # AC 7: the engine's time-out
    rig.mp.setenv("STANDIN_AGY_HANG", "30")
    out = start(spec_of(timeout_s=1), "T-1", {"request": "a.txt"}, repo, claude(), settings())
    first = [r for r in agent_runs(repo, "T-1") if r["executor"] == "antigravity"][0]
    assert (out.exit_code, out.reason) == (ExitCode.PAUSED, "budget"), out.message
    assert first["ok"] is False and first["timed_out"] is True


@pytest.mark.parametrize("n,reason,cause", [(6, "auth", "auth"), (7, "usage_limit", "usage_limit")])
def test_an_expired_sign_in_and_a_spent_allowance_pause_the_run_with_no_retry_AGO_AC14_BUD_AC15(
        rig: Rig, repo: Path, n: int, reason: str, cause: str) -> None:
    # AGO-AC14, BUD-AC15: the pause is at once, one session only, and the cause is the host's
    rig.result_stream(n)
    out = start(spec_of(), "T-1", {"request": "a.txt"}, repo, claude(), settings())
    assert out.exit_code is ExitCode.PAUSED, out.message
    assert out.payload["kind"] == "escalation" and out.payload["reason"] == reason
    assert rig.sessions() == 1  # no retry spent
    assert causes.cause_of(cause).side == "host"


def test_a_changed_file_fails_the_session_and_the_retry_budget_reruns_it(rig: Rig, repo: Path) -> None:
    # AC 7, EAD-AC10: the stand-in writes a file in the workspace; every attempt is a `workspace_changed` failure
    rig.mp.setenv("STANDIN_AGY_TOUCH", "new.txt")
    out = start(spec_of(), "T-1", {"request": "a.txt"}, repo, claude(), settings())
    # the first session leaves a new file, which fails it as a changed workspace (recorded as an unknown error of the
    # executor); the retry finds the file as it is, so its workspace is unchanged and it is accepted
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert rig.sessions() == 2
    on_agy = [r for r in agent_runs(repo, "T-1") if r["executor"] == "antigravity"]
    assert [(r["ok"], r["error_kind"]) for r in on_agy] == [(False, "unknown"), (True, None)]
    finding = [r for r in records(repo, "T-1") if r["kind"] == "finding_recorded"]
    assert finding and "executor_error:unknown" in finding[0]["causes"]


def test_with_no_setting_no_agy_process_starts_EXI_AC19(rig: Rig, repo: Path) -> None:
    # EXI-AC19
    reg = Registry()
    reg.register(standin("claude", steps=[DRAFT], judges=[judge(MET)]))
    out = start(spec_of(), "T-1", {"request": "a.txt"}, repo, reg, RunSettings(sleep=lambda s: None))
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert rig.calls() == []


def test_the_launch_adds_no_credential_and_the_records_hold_scrubbed_text_EAG_AC14_EAG_AC23_AGO_AC7(
        rig: Rig, repo: Path, tmp_path: Path) -> None:
    # EAG-AC14, EAG-AC23, AGO-AC7: a planted sign-in and a secret-shaped text in the stream reach no record
    home = tmp_path / "home"
    home.mkdir()
    canary = "canary-" + "7f3a9c"
    (home / "signin.json").write_text(canary, encoding="utf-8")
    rig.mp.setenv("HOME", str(home))
    secret = "sk-" + "a1b2c3d4e5f6a7b8c9d0e1f2"
    stream = tmp_path / "secret.jsonl"
    stream.write_text(
        (OBSERVED / "s01-init-text.jsonl").read_text(encoding="utf-8").replace("<text>", f"token {secret}"),
        encoding="utf-8")
    rig.stream(stream)
    log = tmp_path / "launch.json"
    rig.mp.setenv("STANDIN_AGY_LOG", str(log))
    out = start(spec_of(), "T-1", {"request": "a.txt"}, repo, claude(), settings())
    assert out.exit_code is ExitCode.FINISHED, out.message
    seen = json.loads(log.read_text(encoding="utf-8"))
    assert set(seen["env"]) <= set(os.environ) | {"TEMPERGRAPH_SESSION_KEY"}  # no credential variable is added
    assert [p.name for p in home.iterdir()] == ["signin.json"]  # the planted sign-in is neither copied nor changed
    run_dir = state_root_path(repo)
    for p in run_dir.rglob("*"):
        # the raw stream record stays verbatim by design (plan, settled decisions); everything else is scrubbed
        if p.is_file() and p.suffix in {".jsonl", ".json", ".log", ".txt"} and p.name != "raw.jsonl":
            text = p.read_text(encoding="utf-8", errors="replace")
            assert canary not in text and secret not in text, p
