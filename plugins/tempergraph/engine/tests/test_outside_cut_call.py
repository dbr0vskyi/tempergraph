"""A call that ends at its bound records the bound, the usual time and the seconds used, and writes its note line
(OSS-B3, OSS-B4; OSS-AC4). A stand-in source, no model."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from tempergraph.run import checks as checkmod

from . import test_outside_calls as shared
from .test_outside_calls import COMMAND, Repo

repo = shared.repo  # the fixture, shared by name

ARGV = ["python3", "cmd.py"]
THREE = {"bound_s", "usual_s", "used_s"}


def _answer_row(root: Path, reported: float) -> None:
    run: dict[str, Any] = {"argv": ARGV, "cwd": None, "finished": True, "outcome": "finished", "duration_s": reported,
                           "at_base": False, "source": "elsewhere", "outside_result": "answered",
                           "reported_s": reported}
    folder = root / "T-1"
    folder.mkdir(parents=True, exist_ok=True)
    with open(folder / "command_runs.jsonl", "a", encoding="utf-8") as fh:
        fh.write(json.dumps({"key": "k", "at_base": False, "run": run, "unit": "gate"}) + "\n")


def _notes(r: Repo) -> list[Path]:
    return sorted((r.tmp / "out").glob("*.outside.note"))


def _hold(r: Repo, run: Any) -> None:
    """The run, the stored row of the machine's run and the entry all hold the three numbers or none."""
    rows = r.rows()
    entry = checkmod.command_entries([run.to_json()])[0][0]
    assert run.to_json().keys() >= THREE and entry.keys() >= THREE
    assert rows[-1]["run"].keys() >= THREE


def test_oss_ac4_a_call_cut_at_its_bound_holds_three_numbers_and_writes_a_note_line(
        repo: Repo, tmp_path: Path) -> None:  # OSS-AC4 (OSS-B3, OSS-B4), AC 3
    repo.declare(bound_s=2)
    repo.mode(sleep=30)
    known = tmp_path / "runs" / "wf"
    _answer_row(known, 1.6)  # usual time 2 s
    ctx = repo.ctx(runs_root=known)
    run = ctx.run(COMMAND, reuse=True)
    assert run.outside_result == "unavailable" and run.finished
    assert run.bound_s == 2.0 and run.usual_s == 2.0 and run.used_s is not None and run.used_s >= 2.0
    _hold(repo, run)
    entry = checkmod.command_entries([run.to_json()])[0][0]
    assert (entry["bound_s"], entry["usual_s"]) == (2.0, 2.0) and entry["used_s"] >= 2.0
    assert [row["run"]["usual_s"] for row in repo.rows()][-1] == 2.0
    notes = _notes(repo)
    assert [p.name for p in notes] == ["1.outside.note"]
    line = notes[0].read_text(encoding="utf-8")
    assert len(line.strip().splitlines()) == 1
    assert "elsewhere" in line and "2" in line and f"{round(run.used_s)}" in line and "not known" not in line
    # no usual time known: null, and the note line says so
    repo.rows()
    repo.store.unlink()
    for p in notes:
        p.unlink()
    none = repo.ctx(runs_root=tmp_path / "empty" / "wf").run(COMMAND, reuse=True)
    assert none.bound_s == 2.0 and none.usual_s is None and none.used_s is not None
    assert none.to_json()["usual_s"] is None and [r["run"]["usual_s"] for r in repo.rows()][-1] is None
    assert checkmod.command_entries([none.to_json()])[0][0]["usual_s"] is None
    assert "not known" in _notes(repo)[0].read_text(encoding="utf-8")


def test_oss_ac4_a_call_that_exits_answers_or_is_not_asked_holds_none_and_writes_no_note(repo: Repo) -> None:
    # OSS-AC4 (OSS-B3, OSS-B4), AC 3
    repo.declare(bound_s=60)
    repo.mode(exit=3, raw="")  # exits at once
    fell = repo.ctx().run(COMMAND, reuse=True)
    assert fell.outside_result == "unavailable" and not THREE & fell.to_json().keys()
    repo.store.unlink(missing_ok=True)
    repo.mode()  # answers
    answered = repo.ctx().run(COMMAND, reuse=True)
    assert answered.outside_result == "answered" and not THREE & answered.to_json().keys()
    assert not THREE & repo.rows()[-1]["run"].keys()
    repo.store.unlink(missing_ok=True)
    (repo.root / "scratch.txt").write_text("dirty", encoding="utf-8")  # not asked
    skipped = repo.ctx().run(COMMAND, reuse=True)
    assert skipped.outside_result == "not asked" and not THREE & skipped.to_json().keys()
    entries = checkmod.command_entries([r.to_json() for r in (fell, answered, skipped)])[0]
    assert all(not THREE & e.keys() for e in entries)
    assert _notes(repo) == []
