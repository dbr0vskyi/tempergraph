"""Whole runs of a unit on `antigravity` through a stand-in `agy` (EAG-AC10, AGO-AC14, BUD-AC15, BUD-AC17, EAG-AC14,
EAG-AC23, AGO-AC7, EXI-AC19; AC 5, AC 7).

The operator chooses the executor with a flag; the stand-in `tests/fixtures/agy/standin_agy.py` replays a recorded
stream and sits first on `PATH`; the judge runs on a scripted `claude`. No test starts the real tool.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any

import pytest

from tempergraph.constants import ExitCode
from tempergraph.improve import causes
from tempergraph.run.runner import RunSettings, resume, start
from tempergraph.store.layout import run_dir, state_root_path

from .test_antigravity_classify import results_line
from .test_antigravity_optin import CHOSEN, LISTING, STANDIN, claude, spec_of
from .test_run import DRAFT, MET, judge, records

CLEAN = STANDIN.parent / "observed" / "s01-init-text.jsonl"
FLAGS = RunSettings(sleep=lambda s: None, flags=CHOSEN)


class Rig:
    def __init__(self, tmp_path: Path, mp: pytest.MonkeyPatch) -> None:
        self.tmp = tmp_path
        self.mp = mp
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
        mp.setenv("STANDIN_AGY_STREAM", str(CLEAN))

    def stream(self, lines: list[bytes] | None = None, text: str | None = None, exit_code: int = 0) -> None:
        """Replay these lines (or the clean stream with `text` as its answer)."""
        if text is not None:
            body = CLEAN.read_text(encoding="utf-8").replace("<text>", text)
        else:
            body = b"\n".join(lines or []).decode("utf-8") + f"\nEXIT={exit_code}\n"
        path = self.tmp / "stream.jsonl"
        path.write_text(body, encoding="utf-8")
        self.mp.setenv("STANDIN_AGY_STREAM", str(path))

    def sessions(self) -> int:
        calls = self.log.read_text(encoding="utf-8").splitlines() if self.log.exists() else []
        return len([c for c in calls if c not in ("--version",) and not c.startswith("models")])


@pytest.fixture
def rig(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Rig:
    return Rig(tmp_path, monkeypatch)


def agent_runs(repo: Path, task: str) -> list[dict[str, Any]]:
    return [r for r in records(repo, task) if r["kind"] == "agent_run"]


def test_a_unit_on_agy_with_its_judge_on_claude_runs_to_the_end_EAG_AC10(rig: Rig, repo: Path) -> None:
    out = start(spec_of(), "T-1", {"request": "a.txt"}, repo, claude(judge(MET)), FLAGS)
    assert out.exit_code is ExitCode.FINISHED, out.message
    runs = agent_runs(repo, "T-1")
    assert [r["executor"] for r in runs if r["session_kind"] in ("step", "retry")] == ["antigravity"]
    judged = [r for r in runs if r["session_kind"] == "judge"]
    assert judged and all(r["executor"] == "claude" for r in judged)
    assert rig.sessions() == 1


@pytest.mark.parametrize("n,reason,cause", [(6, "auth", "auth"), (7, "usage_limit", "usage_limit")])
def test_a_spent_allowance_and_an_expired_sign_in_pause_with_no_retry_AGO_AC14_BUD_AC15(
        rig: Rig, repo: Path, n: int, reason: str, cause: str) -> None:
    rig.stream([results_line(n)], exit_code=1)
    out = start(spec_of(), "T-1", {"request": "a.txt"}, repo, claude(), FLAGS)
    assert out.exit_code is ExitCode.PAUSED, out.message
    assert out.payload["kind"] == "escalation" and out.payload["reason"] == reason
    assert rig.sessions() == 1  # no retry spent
    assert not [r for r in records(repo, "T-1") if r.get("session_kind") == "retry"]
    assert agent_runs(repo, "T-1")[0]["executor"] == "antigravity"
    found = {f["cause"] for f in causes.derive(records(repo, "T-1"))}
    assert cause in found
    assert causes.cause_of(cause).side == "host" and causes.cause_of(cause).klass == "infra"


def test_a_session_that_ends_in_a_model_error_is_retried_on_agy_BUD_AC17(rig: Rig, repo: Path) -> None:
    # BUD-B19: the first session ends not ok with `error_kind` model; no setting names another executor to fall back to
    rig.mp.setenv("STANDIN_AGY_STREAM", str(STANDIN.parent / "observed" / "s08-error-empty-conversation.jsonl"))
    start(spec_of(), "T-1", {"request": "a.txt"}, repo, claude(), FLAGS)
    runs = [r for r in agent_runs(repo, "T-1") if r["session_kind"] in ("step", "retry")]
    assert (runs[0]["session_kind"], runs[0]["ok"], runs[0]["error_kind"]) == ("step", False, "model")
    assert "retry" in [r["session_kind"] for r in runs], [r["session_kind"] for r in runs]
    assert {r["executor"] for r in runs} == {"antigravity"}
    assert rig.sessions() == len(runs)  # every session of the unit was a process of `agy`


def test_a_session_that_ends_with_a_spent_allowance_is_resumed_on_agy_BUD_AC17(rig: Rig, repo: Path) -> None:
    rig.stream([results_line(7)], exit_code=1)
    paused = start(spec_of(), "T-1", {"request": "a.txt"}, repo, claude(), FLAGS)
    assert paused.exit_code is ExitCode.PAUSED, paused.message
    assert paused.payload["reason"] == "usage_limit" and rig.sessions() == 1
    rig.stream(text="all fine")  # the allowance is fresh again
    done = resume(spec_of(), "T-1", repo, claude(judge(MET)), settings=RunSettings(sleep=lambda s: None))
    assert done.exit_code is ExitCode.FINISHED, done.message
    runs = [r for r in agent_runs(repo, "T-1") if r["session_kind"] not in ("judge",)]
    assert len(runs) == 2 and rig.sessions() == 2  # the resumed session started a second process of `agy`
    assert [r["executor"] for r in runs] == ["antigravity", "antigravity"]
    assert runs[0]["ok"] is False and runs[1]["ok"] is True


def test_a_changed_file_fails_the_session_and_the_retry_budget_reruns_it_EAG_AC10(rig: Rig, repo: Path) -> None:
    from tempergraph.executors.antigravity_executor import AntigravityExecutor

    words: list[str] = []
    real = AntigravityExecutor._launch

    def watching(self: Any, *args: Any, **kwargs: Any) -> Any:
        res = real(self, *args, **kwargs)
        words.append(self.last_outcome.class_word)
        return res

    rig.mp.setattr(AntigravityExecutor, "_launch", watching)
    rig.mp.setenv("STANDIN_AGY_APPEND", "README.md")
    start(spec_of(), "T-1", {"request": "a.txt"}, repo, claude(), FLAGS)
    assert words and words[0] == "workspace_changed", words
    runs = [r for r in agent_runs(repo, "T-1") if r["session_kind"] in ("step", "retry")]
    first = runs[0]
    assert (first["session_kind"], first["ok"], first["error_kind"]) == ("step", False, "unknown")
    # the file stays changed after the first session, so the retry sees no further change: the budget reran it
    assert [r["session_kind"] for r in runs][1:2] == ["retry"], [r["session_kind"] for r in runs]


def test_recorded_lines_and_texts_hold_scrubbed_text_and_no_credential_is_added_EAG_AC14_EAG_AC23_AGO_AC7(
        rig: Rig, repo: Path, tmp_path: Path) -> None:
    secret = "ghp_" + "A1b2C3d4E5f6G7h8I9j0K1l2"
    rig.stream(text=f"the token is {secret}")
    log = tmp_path / "standin.log.json"
    rig.mp.setenv("STANDIN_AGY_LOG", str(log))
    out = start(spec_of(), "T-1", {"request": "a.txt"}, repo, claude(judge(MET)), FLAGS)
    assert out.exit_code is ExitCode.FINISHED, out.message
    seen = json.loads(log.read_text(encoding="utf-8"))
    assert set(seen["env"]) <= set(os.environ) | {"TEMPERGRAPH_SESSION_KEY"}  # no variable the launch added
    home = os.environ.get("HOME")
    assert home is None or Path(home).exists()
    root = run_dir(state_root_path(repo), "demo", "T-1")
    for p in root.rglob("*"):
        if p.is_file() and p.name != "raw.jsonl":  # the raw record stays verbatim (the plan's default)
            assert secret not in p.read_text(encoding="utf-8", errors="replace"), p
    assert secret not in json.dumps(out.payload or {}) + out.message


def test_with_no_setting_no_process_of_agy_starts_EXI_AC19(rig: Rig, repo: Path) -> None:
    out = start(spec_of("claude"), "T-1", {"request": "a.txt"}, repo, claude(judge(MET), steps=[DRAFT]),
                RunSettings(sleep=lambda s: None))
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert not rig.log.exists()
