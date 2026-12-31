"""The status side of the model mark of a session on `antigravity` (EAM-AC5, EAM-B7; AC 10).

The run log is written by hand over a real thread, as `test_detail.py` does for a contest; the detail is what
`status --detail --unit` reads.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from tempergraph.constants import ExitCode
from tempergraph.executors import antigravity_models as models
from tempergraph.executors.standins import standin
from tempergraph.observe.detail import detail
from tempergraph.run.log import RunLog
from tempergraph.store.layout import run_dir, state_root_path

from .fixtures.workflows import two_step
from .test_run import DRAFT, REVIEW, go, judge


def draft_sessions(repo: Path, marks: dict[str, Any], executor: str, task: str = "T-1") -> list[dict[str, Any]]:
    ex = standin("claude", steps=[DRAFT, REVIEW], judges=[judge(), judge()])
    assert go(repo, ex, task=task).exit_code is ExitCode.FINISHED
    root = state_root_path(repo)
    path = run_dir(root, "demo", task) / "run.jsonl"
    path.unlink()
    log = RunLog(path)
    log.write("unit_entered", unit="draft", visit=1, entered_from="start")
    log.write("attempt_start", session_key="draft.1.step", kind="step", executor=executor, alias="small",
              timeout_s=600)
    log.write("agent_run", session_key="draft.1.step", kind="step", executor=executor, alias="small",
              usage={"reported_cost_usd": None}, ok=True, tools=["Read"], **marks)
    doc = detail(root, two_step(), f"demo/{task}")
    assert doc is not None
    (unit,) = [u for u in doc["units"] if u["name"] == "draft"]
    return [s for v in unit["visits"] for a in v["attempts"] for s in a["step"]["sessions"]]


def test_a_differing_family_is_in_the_session_entry_of_the_status_EAM_AC5(repo: Path) -> None:
    # EAM-AC5
    record = models.model_record("gemini-helium-low", "claude-sonnet-x")
    (entry,) = draft_sessions(repo, record, "antigravity")
    assert entry["family_mismatch"] == {"asked": "gemini", "ran": "claude"}
    assert entry["ran_model"] == "claude-sonnet-x"
    assert entry["outcome"]["ok"] is True  # the session's outcome is unchanged


def test_a_matching_family_and_a_session_on_claude_have_no_mark_EAM_AC5(repo: Path) -> None:
    same = models.model_record("gemini-helium-low", "gemini-helium-low")
    (entry,) = draft_sessions(repo, same, "antigravity")
    assert "family_mismatch" not in entry
    (plain,) = draft_sessions(repo, {}, "claude", "T-2")
    assert not {"family_mismatch", "ran_model", "weaker", "not_shipped"} & set(plain)
