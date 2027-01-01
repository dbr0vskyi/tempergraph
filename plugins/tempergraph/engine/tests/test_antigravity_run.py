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
from tempergraph.observe.rows import run_row
from tempergraph.run.runner import RunSettings, resume, start
from tempergraph.store.layout import run_dir, state_root_path

from .fixtures.workflows import crit, named
from .test_run import DRAFT, judge, records

FIXTURES = Path(__file__).parent / "fixtures" / "agy"
STANDIN = FIXTURES / "standin_agy.py"
LISTING = FIXTURES / "listing" / "models.txt"
OBSERVED = FIXTURES / "observed"
RESULTS = FIXTURES / "assumed" / "results.jsonl"
CLEAN_STREAM = OBSERVED / "s01-init-text.jsonl"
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

    def quota_stream(self) -> None:
        """Replay the observed quota session (both error lines); its exit code was not recorded, so the test picks 3."""
        self.stream(OBSERVED / "s15-quota-at-once.jsonl")
        self.mp.setenv("STANDIN_AGY_EXIT", "3")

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


def test_with_no_setting_a_run_starts_no_process_of_agy_EXI_AC19(rig: Rig, repo: Path) -> None:
    # EXI-AC19: with no operator setting the unit runs on `claude` and `agy` is neither started nor probed
    reg = Registry()
    reg.register(standin("claude", steps=[DRAFT], judges=[judge(MET)]))
    out = start(spec_of(), "T-1", {"request": "a.txt"}, repo, reg, RunSettings(sleep=lambda s: None))
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert rig.calls() == []
    assert all(r["executor"] != "antigravity" for r in agent_runs(repo, "T-1"))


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


@pytest.mark.parametrize("which,reason,cause", [("auth", "auth", "auth"), ("quota", "usage_limit", "usage_limit")])
def test_an_expired_sign_in_and_a_spent_allowance_pause_the_run_with_no_retry_AGO_AC14_BUD_AC15(
        rig: Rig, repo: Path, which: str, reason: str, cause: str) -> None:
    # AGO-AC14, BUD-AC15, AGU-AC5; AC 3 of the task: the pause is at once, one session only, and the cause is the host's
    if which == "auth":
        rig.result_stream(6)
    else:
        rig.quota_stream()
    out = start(spec_of(), "T-1", {"request": "a.txt"}, repo, claude(), settings())
    assert out.exit_code is ExitCode.PAUSED, out.message
    assert out.payload["kind"] == "escalation" and out.payload["reason"] == reason
    assert rig.sessions() == 1  # no retry spent
    assert causes.cause_of(cause).side == "host"
    if which == "quota":
        assert out.payload["usage_limit_resets_at"] is not None  # the reset of the tool's error line
        assert "--decision" not in out.payload["resume"]


def test_a_changed_file_fails_the_session_and_the_retry_budget_reruns_it(rig: Rig, repo: Path) -> None:
    # AC 7, AC 4, EAD-AC10: the stand-in appends to a file in the workspace; every attempt changes it again, so every
    # attempt is a `workspace_changed` failure (an unknown error of the executor) and none is accepted
    rig.mp.setenv("STANDIN_AGY_APPEND", "new.txt")
    out = start(spec_of(), "T-1", {"request": "a.txt"}, repo, claude(), settings())
    assert out.exit_code is not ExitCode.FINISHED, out.message
    assert rig.sessions() >= 2  # the retry budget reran the session
    on_agy = [r for r in agent_runs(repo, "T-1") if r["executor"] == "antigravity"]
    assert len(on_agy) >= 2
    assert all((r["ok"], r["error_kind"]) == (False, "unknown") for r in on_agy)
    finding = [r for r in records(repo, "T-1") if r["kind"] == "finding_recorded"]
    assert finding and "executor_error:unknown" in finding[0]["causes"]


def test_a_session_that_ends_in_a_model_error_is_retried_on_agy_BUD_AC17(rig: Rig, repo: Path) -> None:
    # BUD-AC17: the first session ends not ok with `error_kind` model; every later session of the unit runs on the
    # executor the settings chose, and no setting names another executor to fall back to
    rig.stream(OBSERVED / "s08-error-empty-conversation.jsonl")
    out = start(spec_of(), "T-1", {"request": "a.txt"}, repo, claude(), settings())
    assert out.exit_code is ExitCode.PAUSED, out.message
    first = [r for r in agent_runs(repo, "T-1") if r["executor"] == "antigravity"][0]
    assert (first["ok"], first["error_kind"]) == (False, "model")
    rig.stream(CLEAN_STREAM)
    done = resume(spec_of(), "T-1", repo, claude(), decision="retry", settings=settings())
    assert done.exit_code is ExitCode.FINISHED, done.message
    on_agy = [r for r in agent_runs(repo, "T-1") if r["executor"] == "antigravity"]
    assert len(on_agy) >= 2 and on_agy[-1]["ok"] is True  # the next session ran on `agy` and was accepted
    assert rig.sessions() == len(on_agy)  # every session of the unit was a process of the stand-in `agy`


def test_a_spent_allowance_is_resumed_on_agy_and_the_threads_total_is_that_of_its_sessions_BUD_AC17_EAD_AC9(
        rig: Rig, repo: Path) -> None:
    # BUD-AC17: a session that ends with `usage_limit` true pauses; the resumed session runs on `agy` again.
    # EAD-AC9: the thread's own row (the one the ledger and `report` read) totals the tokens of its sessions, and its
    # cost line says it is incomplete, because the tool reports no cost
    rig.quota_stream()
    out = start(spec_of(), "T-1", {"request": "a.txt"}, repo, claude(), settings())
    assert out.exit_code is ExitCode.PAUSED and out.payload["reason"] == "usage_limit", out.message
    rig.mp.delenv("STANDIN_AGY_EXIT")  # the clean session exits 0
    rig.stream(CLEAN_STREAM)
    done = resume(spec_of(), "T-1", repo, claude(), settings=settings())  # a resume with no decision (BUD-B17)
    assert done.exit_code is ExitCode.FINISHED, done.message
    on_agy = [r for r in agent_runs(repo, "T-1") if r["executor"] == "antigravity"]
    assert len(on_agy) == 2 and [r["ok"] for r in on_agy] == [False, True]  # the resume ran on `agy`
    assert rig.sessions() == 2
    log = run_dir(state_root_path(repo), "demo", "T-1") / "run.jsonl"
    only_agy = [r for r in records(repo, "T-1") if r["kind"] != "agent_run" or r["executor"] == "antigravity"]
    row = run_row(log, only_agy)
    assert row is not None
    assert row["sessions"] == 2 and row["unmeasured_sessions"] == 2 and row["completeness"] == "incomplete"
    assert row["tokens"]["input_tokens"] == on_agy[1]["usage"]["input_tokens"] == 10670  # the recorded stream's figure
    assert row["reported_cost_usd"] is None and row["estimated_cost_usd"] is None


def cost_figures(doc: Any, path: str = "") -> list[tuple[str, Any]]:
    """Every number a record shows under a key about cost, with the key's path."""
    found: list[tuple[str, Any]] = []
    if isinstance(doc, dict):
        for key, value in doc.items():
            where = f"{path}.{key}"
            if "cost" in key and isinstance(value, int | float) and not isinstance(value, bool):
                found.append((where, value))
            found += cost_figures(value, where)
    elif isinstance(doc, list):
        for i, value in enumerate(doc):
            found += cost_figures(value, f"{path}[{i}]")
    return found


def test_no_record_shows_a_cost_of_zero_for_an_agy_session_and_an_unpriced_slug_leaves_the_line_incomplete_EAG_AC4(
        rig: Rig, repo: Path) -> None:
    # EAG-AC4 (EAG-B2): the tool reports no cost and the engine holds no price for a Gemini slug, so the session's cost
    # is null in its record, no figure of cost in a record of the run is 0, and the run's usage line is incomplete
    out = start(spec_of(), "T-1", {"request": "a.txt"}, repo, claude(), settings())
    assert out.exit_code is ExitCode.FINISHED, out.message
    on_agy = [r for r in agent_runs(repo, "T-1") if r["executor"] == "antigravity"]
    assert len(on_agy) == 1
    usage = on_agy[0]["usage"]
    assert usage["input_tokens"] == 10670  # the session reported tokens, so a missing cost is a missing price, not a free session
    assert usage["reported_cost_usd"] is None and usage["estimated_cost_usd"] is None
    mine = [r for r in records(repo, "T-1") if r["kind"] != "agent_run" or r["executor"] == "antigravity"]
    log = run_dir(state_root_path(repo), "demo", "T-1") / "run.jsonl"
    row = run_row(log, mine)
    assert row is not None
    assert row["completeness"] == "incomplete" and row["unmeasured_sessions"] == row["sessions"] == 1
    assert row["reported_cost_usd"] is None and row["estimated_cost_usd"] is None
    shown = [(r["kind"], where, v) for r in mine for where, v in cost_figures(r)]
    shown += [("run_row", where, v) for where, v in cost_figures(row)]
    assert not [s for s in shown if s[2] == 0], shown  # null is not a number: no figure of cost is shown at all


def test_a_session_and_its_retry_add_up_in_the_threads_row_EAD_AC9(rig: Rig, repo: Path) -> None:
    # EAD-AC9: the retry after a failed verdict is a second session on `agy`; the thread's row totals both
    unmet = judge("Reviewed.\n```json\n" + json.dumps({"criteria": [{"n": 1, "status": "UNMET", "evidence": "a.txt:1",
                                                                 "defect_in": "step", "no_change": False}],
                                                      "gap": False, "confidence": 0.8}) + "\n```")
    out = start(spec_of(), "T-1", {"request": "a.txt"}, repo, claude(unmet, judge(MET)), settings())
    assert out.exit_code is ExitCode.FINISHED, out.message
    log = run_dir(state_root_path(repo), "demo", "T-1") / "run.jsonl"
    only_agy = [r for r in records(repo, "T-1") if r["kind"] != "agent_run" or r["executor"] == "antigravity"]
    row = run_row(log, only_agy)
    assert row is not None and row["sessions"] == 2 == rig.sessions()
    assert row["tokens"]["input_tokens"] == 2 * 10670 and row["tokens"]["output_tokens"] == 2 * 10  # the stream's figures
    assert row["completeness"] == "incomplete"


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
