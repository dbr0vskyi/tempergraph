"""A finalizer receives the workflow's resolved settings (FIN-AC6, FIN-B12; task AC 3) and a finished run holds the
finalizer's outcome as its exit reason (FIN-AC7, FIN-B13)."""

from __future__ import annotations

import dataclasses
import json
from pathlib import Path
from typing import Any

from tempergraph.api import callable_ref
from tempergraph.constants import ExitCode
from tempergraph.contracts import SettingDecl
from tempergraph.executors.standins import standin
from tempergraph.run.finalize import FinalizerResult
from tempergraph.run.runner import resume
from tempergraph.store.layout import state_root_path

from .fixtures.workflows import two_step
from .test_finalizer_outcomes import happy, ledger
from .test_run import DRAFT, NO_SLEEP, REVIEW, go, judge, records, registry, verdict_block

LEVELS = SettingDecl(kind="choice", default="alpha", choices=("alpha", "beta"), meaning="A level of the fixture")
UNVERIFIABLE = verdict_block("UNVERIFIABLE")


def reads_level(ctx: Any) -> FinalizerResult:
    return FinalizerResult(outcome="opened", reason=f"level={dict(ctx.settings).get('level')}")


def reads_map(ctx: Any) -> FinalizerResult:
    return FinalizerResult(outcome="opened", reason=f"map={dict(ctx.settings)}")


def opens(ctx: Any) -> FinalizerResult:
    return FinalizerResult(outcome="opened", reason="the outcome is the reason")


def skips(ctx: Any) -> FinalizerResult:
    return FinalizerResult(outcome="skipped", reason="nothing to do")


def spec_of(fn: Any, *, settings: bool = True) -> Any:
    extra: dict[str, Any] = {"settings": {"level": LEVELS}} if settings else {}
    return dataclasses.replace(two_step(allow_commands=["pytest", "git status"], **extra),
                               finalizer=callable_ref(fn), finalizer_outcomes=("opened", "skipped"))


def finalize_reason(repo: Path, task: str = "T-1") -> str:
    got = [r for r in records(repo, task) if r["kind"] == "finalize"]
    assert len(got) == 1
    return str(got[0]["reason"])


def test_fin_ac6_a_finalizer_reads_the_default_the_run_started_with(repo: Path) -> None:  # FIN-AC6, AC 3
    out = go(repo, happy(), spec_of(reads_level))
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert finalize_reason(repo) == "level=alpha"


def test_fin_ac6_a_finalizer_reads_the_value_the_run_started_with(repo: Path) -> None:  # FIN-AC6, AC 3
    out = go(repo, happy(), spec_of(reads_level), flags={"settings.level": "beta"})
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert finalize_reason(repo) == "level=beta"


def test_fin_ac6_a_finalizer_reads_the_value_a_resume_set(repo: Path) -> None:  # FIN-AC6, AC 3
    spec = spec_of(reads_level)
    ex = standin("claude", steps=[DRAFT, REVIEW, DRAFT, REVIEW],
                 judges=[judge(), judge(UNVERIFIABLE), judge(), judge()])
    paused = go(repo, ex, spec)
    assert paused.exit_code is ExitCode.PAUSED, paused.message
    done = resume(spec, "T-1", repo, registry(ex), decision="proceed",
                  settings=dataclasses.replace(NO_SLEEP, flags={"settings.level": "beta"}))
    assert done.exit_code is ExitCode.FINISHED, done.message
    assert finalize_reason(repo) == "level=beta"


def test_fin_ac6_a_workflow_with_no_setting_gives_the_finalizer_an_empty_map(repo: Path) -> None:  # FIN-AC6, AC 3
    out = go(repo, happy(), spec_of(reads_map, settings=False))
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert finalize_reason(repo) == "map={}"


def exit_reason(repo: Path) -> str:
    folder = state_root_path(repo) / "runs" / "demo" / "T-1"
    return str(json.loads((folder / "exit.json").read_text())["reason"])


def test_fin_ac7_a_finished_run_holds_opened_as_its_exit_reason(repo: Path) -> None:  # FIN-AC7, FIN-B13, AC 3
    out = go(repo, happy(), spec_of(opens))
    assert out.exit_code is ExitCode.FINISHED and out.reason == "opened", out.message
    assert exit_reason(repo) == "opened"
    assert [r for r in records(repo) if r["kind"] == "finalize"][0]["outcome"] == "opened"
    assert [r["reason"] for r in records(repo) if r["kind"] == "run_exit"] == ["opened"]
    assert ledger(repo)[0]["reason"] == "opened"


def test_fin_ac7_a_finished_run_holds_skipped_as_its_exit_reason(repo: Path) -> None:  # FIN-AC7, FIN-B13, AC 3
    out = go(repo, happy(), spec_of(skips))
    assert out.exit_code is ExitCode.FINISHED and out.reason == "skipped", out.message
    assert exit_reason(repo) == "skipped"
    assert [r["reason"] for r in records(repo) if r["kind"] == "run_exit"] == ["skipped"]
    assert ledger(repo)[0]["reason"] == "skipped"
