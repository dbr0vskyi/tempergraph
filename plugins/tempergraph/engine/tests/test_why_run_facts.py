"""The stop document's run facts, on state a real run wrote (x-o1b; STD-B7, STD-AC4)."""

from __future__ import annotations

import json
from pathlib import Path

from tempergraph.constants import ExitCode
from tempergraph.observe import stop_document
from tempergraph.store.layout import run_dir, state_root_path

from .test_parallel import FAIL, MET, ByUnit, go, wf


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
