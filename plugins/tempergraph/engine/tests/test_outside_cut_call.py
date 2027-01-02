"""A call ended at its bound leaves its row on every path, and no reader answers from it (OSS-B5)."""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

import pytest

from tempergraph.run import checks as checkmod
from tempergraph.run import recorded
from tempergraph.run.commands import CommandRun

from . import test_outside_calls as shared
from .test_outside_calls import COMMAND, Repo

repo = shared.repo  # the fixture, shared by name


def _cut_rows(r: Repo) -> list[dict[str, Any]]:
    return [x["run"] for x in r.rows() if x["run"].get("outside_result") == "unavailable"]


def _assert_cut_row(rows: list[dict[str, Any]], *, reason: str | None = None) -> dict[str, Any]:
    assert len(rows) == 1, rows
    row = rows[0]
    assert row["bound_s"] == 2 and row["usual_s"] is None and row["used_s"] is not None
    assert row["source"] == "elsewhere"
    if reason is not None:
        assert row["finished"] is False and row["reason"] == reason
    return row


def test_oss_ac7_a_call_cut_at_its_bound_leaves_its_row_on_every_path(repo: Repo, tmp_path: Path,
                                                                      monkeypatch: pytest.MonkeyPatch) -> None:
    # OSS-AC7 (OSS-B5, TRM-B7), AC 1, AC 4: the turn wait spent, no time left, a command that does not start, and a
    # command that finishes on the machine
    repo.mode(sleep=30)  # the source never answers: the call is cut at its bound
    repo.declare(bound_s=2, long=[COMMAND])

    spent = repo.ctx(turn_off=True, turn_home=tmp_path / "home", turn_lock=tmp_path / "lock")
    run = spent.run(COMMAND, reuse=True)
    assert run.turn_spent and repo.machine_runs() == 0 and repo.starts() == 1
    _assert_cut_row(_cut_rows(repo))

    repo.store.unlink()
    repo.declare(bound_s=2)
    late = repo.ctx()
    late.outside_record = lambda rec: (setattr(late, "deadline_at", time.monotonic() + 0.3)
                                       if rec.get("state") == "ended" else None)
    run = late.run(COMMAND, reuse=True, min_start_s=1)
    assert run.not_started and run.reason == "no time left" and repo.machine_runs() == 0
    _assert_cut_row(_cut_rows(repo), reason="no time left")

    repo.store.unlink()
    with monkeypatch.context() as patch:
        patch.setattr(checkmod, "run_command", lambda cmd, *a, **k: CommandRun(argv=cmd.argv, not_started=True))
        run = repo.ctx().run(COMMAND, reuse=True)
    assert run.not_started and repo.machine_runs() == 0
    assert _assert_cut_row(_cut_rows(repo))["finished"] is False

    repo.store.unlink()
    run = repo.ctx().run(COMMAND, reuse=True)
    assert run.finished and repo.machine_runs() == 1
    _assert_cut_row([x["run"] for x in repo.rows() if x["run"].get("finished")])


def test_oss_ac7_the_row_of_a_cut_call_that_did_not_start_answers_no_later_call(repo: Repo, tmp_path: Path) -> None:
    # OSS-AC7 (OSS-B5), AC 1, AC 4: no reuse answer, no duration, no latest record; its bound counts in the usual time
    repo.mode(sleep=30)
    repo.declare(bound_s=2, long=[COMMAND])
    repo.ctx(turn_off=True, turn_home=tmp_path / "home", turn_lock=tmp_path / "lock").run(COMMAND, reuse=True)
    assert repo.starts() == 1 and len(_cut_rows(repo)) == 1
    rows = repo.rows()
    root = tmp_path / "runs" / "wf"
    (root / "T-1").mkdir(parents=True)
    (root / "T-1" / "command_runs.jsonl").write_text("".join(json.dumps(x) + "\n" for x in rows), encoding="utf-8")
    argv = ["python3", "cmd.py"]
    assert recorded.recorded_duration(root, argv, None) is None
    assert recorded.recorded_by_unit(root) == {}
    assert checkmod.latest_record(rows, argv, None) is None
    assert checkmod.is_short(rows, argv, None, 100.0, 0.5) is False
    assert recorded.usual_time(root, "elsewhere", argv, None) == 2.5

    repo.mode(exit=1, raw="")  # the source now fails at once; the next call is not answered from the stored row
    again = repo.ctx(unit="two", turn_home=tmp_path / "home", turn_lock=tmp_path / "lock")
    run = again.run(COMMAND, reuse=True)
    assert repo.starts() == 2 and repo.machine_runs() == 1 and not run.reused
