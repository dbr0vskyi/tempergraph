"""A call a source cannot answer runs on the machine (OCR-B6, OCR-B7, OCR-B10, OCR-B13, OCR-B16, OCR-B17)."""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any

import pytest

from tempergraph import git as gitmod
from tempergraph.durability.lock import RunLock
from tempergraph.run import checks as checkmod
from tempergraph.run import command_turn
from tempergraph.run.commands import ResolvedCommand

from . import test_outside_calls as shared
from .test_outside_calls import COMMAND, Repo

repo = shared.repo  # the fixture, shared by name

WORDS = {"answered", "no base commit", "source program changed", "no base layout", "not asked", "unavailable", "unreadable", "other command", "not finished", "commit unknown",
         "tree differs", "other commit", "changed while asked"}


def _machine_key(r: Repo, c: checkmod.CheckContext) -> str:
    return checkmod.reuse_key(ResolvedCommand(argv=("python3", "cmd.py"), prefix=COMMAND), r.root, [], [])


def _no_answer_stored(r: Repo) -> None:
    assert not [row for row in r.rows() if row["run"].get("outside_result") == "answered"]


def _check_machine(r: Repo, c: checkmod.CheckContext, run: Any, word: str, asked: bool) -> None:
    assert (run.exit_code, run.finished, run.reused) == (1, True, False)
    assert r.machine_runs() == 1
    assert run.source == "elsewhere" and run.outside_result == word
    _no_answer_stored(r)
    entry = checkmod.command_entries([run.to_json()])[0][0]
    assert entry["outside_result"] == word and entry["outside_result"] in WORDS and entry["source"] == "elsewhere"
    assert ("commit_asked" in entry) is asked
    assert [row["key"] for row in r.rows()][-1] == _machine_key(r, c)  # the key made after the source ended


@pytest.mark.parametrize("mode", [
    {"exit": 1}, {"raw": ""}, {"sleep": 30}, {"exit": 3, "raw": ""}, {"raw": "not json at all"},
], ids=["exits-1-after-passing-answer", "prints-nothing", "never-answers", "ends-at-once", "unreadable"])
def test_ocr_ac5_a_source_that_fails_leaves_the_machines_verdict(repo: Repo, mode: dict[str, Any]) -> None:
    # OCR-AC5 (OCR-B13), OCR-AC11
    repo.declare(bound_s=2)
    repo.mode(**mode, answer={"exit_code": 0})
    ctx = repo.ctx()
    run = ctx.run(COMMAND, reuse=True)
    assert repo.starts() == 1
    _check_machine(repo, ctx, run, "unreadable" if "raw" in mode and mode["raw"] else "unavailable", True)


def test_ocr_ac5_a_source_that_is_absent_gives_the_machines_run(repo: Repo) -> None:
    # OCR-AC5
    repo.declare(command="no-such-program-xyz")
    ctx = repo.ctx()
    _check_machine(repo, ctx, ctx.run(COMMAND, reuse=True), "unavailable", True)


def test_ocr_ac3_a_source_that_never_answers_stays_inside_the_checks_limit(repo: Repo) -> None:
    # OCR-AC3, OCR-AC5 (OCR-B7), AC 6
    repo.declare(bound_s=2)
    repo.mode(sleep=30)
    ctx = repo.ctx()
    ctx.deadline_at = time.monotonic() + 90
    run = ctx.run(COMMAND, reuse=True)
    assert run.finished and run.outside_result == "unavailable" and ctx.moved_s == 0
    assert run.limit_s is not None and run.limit_s < 89  # the source's seconds count against the limit


def _commit_with_other_tree(repo: Repo) -> str:
    first = gitmod.git(["rev-parse", "HEAD"], repo.root).strip()
    repo.commit({"a.txt": "other\n"}, "other")
    return first


@pytest.mark.parametrize("word", ["tree differs", "commit unknown", "other command", "not finished",
                                  "no exit code", "changed while asked"])
def test_ocr_ac6_an_answer_not_tied_to_the_tree_is_never_used(repo: Repo, word: str) -> None:
    # OCR-AC6 (OCR-B10), OCR-AC11, AC 4
    first = _commit_with_other_tree(repo)
    answer: dict[str, Any] = {"tree differs": {"commit": first}, "commit unknown": {"commit": "f" * 40},
                              "other command": {"command": "python3 other.py"}, "not finished": {"finished": False},
                              "no exit code": {"exit_code": None}, "changed while asked": {}}[word]
    repo.mode(answer=answer, **({"edit": str(repo.root / "a.txt")} if word == "changed while asked" else {}))
    ctx = repo.ctx()
    run = ctx.run(COMMAND, reuse=True)
    _check_machine(repo, ctx, run, "not finished" if word == "no exit code" else word, True)


def test_ocr_ac6_an_answer_for_another_commit_with_the_same_tree_is_not_used(repo: Repo) -> None:
    # OCR-AC6 (OCR-B10, OCR-B16), AC 5: the commit asked is the head; the same tree is not enough
    first = gitmod.git(["rev-parse", "HEAD"], repo.root).strip()
    repo.commit({}, "same tree, another commit")
    repo.mode(answer={"commit": first})
    ctx = repo.ctx()
    _check_machine(repo, ctx, ctx.run(COMMAND, reuse=True), "other commit", True)


def test_ocr_ac6_an_answer_for_a_commit_that_differs_only_in_a_left_out_path_is_other_commit(repo: Repo) -> None:
    # OCR-AC6 (OCR-B10, OCR-B16), AC 5
    first = gitmod.git(["rev-parse", "HEAD"], repo.root).strip()
    repo.commit({"notes.txt": "left out\n"}, "a left-out path")
    repo.mode(answer={"commit": first})
    ctx = repo.ctx()
    run = ctx.run(COMMAND, reuse=True, leave_out=["notes.txt"])
    assert (run.exit_code, run.reused, run.source, run.outside_result) == (1, False, "elsewhere", "other commit")
    assert repo.machine_runs() == 1 and run.commit_asked
    _no_answer_stored(repo)


def test_ocr_ac6_an_answer_naming_an_amended_head_is_used(repo: Repo) -> None:
    # OCR-AC6, OCR-AC7, AC 5: failing lines are read from `output_path`
    gitmod.git(["commit", "--quiet", "--amend", "-m", "another message"], repo.root)
    run = repo.ctx().run(COMMAND, reuse=True)
    assert run.reused and run.source == "elsewhere" and run.ran_and_failed and repo.machine_runs() == 0
    assert "FAILED tests/test_b.py::test_two" in Path(run.output_path).read_text(encoding="utf-8")


@pytest.mark.parametrize("later_setting", [False, True])
def test_ocr_ac13_a_machine_run_after_a_fallback_is_reused_as_the_machines(repo: Repo, later_setting: bool) -> None:
    # OCR-AC13 (OCR-B19), AC 1, AC 6
    repo.mode(exit=1, raw="")
    first = repo.ctx(unit="one").run(COMMAND, reuse=True)
    assert first.outside_result == "unavailable" and repo.machine_runs() == 1
    again = repo.ctx(unit="two", setting=later_setting).run(COMMAND, reuse=True)
    assert again.reused and again.source is None and repo.machine_runs() == 1
    assert repo.starts() == 1
    entry = checkmod.command_entries([again.to_json()])[0][0]
    assert "source" not in entry and "outside_result" not in entry


def test_ocr_ac3_a_call_the_source_is_not_asked_for_says_not_asked_with_no_commit(
        repo: Repo, monkeypatch: pytest.MonkeyPatch) -> None:
    # OCR-AC3, OCR-AC11 (OCR-B4, OCR-B16)
    (repo.root / "scratch.txt").write_text("dirty", encoding="utf-8")  # a workspace that is not clean
    ctx = repo.ctx()
    _check_machine(repo, ctx, ctx.run(COMMAND, reuse=True), "not asked", False)
    assert repo.starts() == 0


def test_ocr_ac3_no_seconds_above_the_need_is_not_asked(repo: Repo, monkeypatch: pytest.MonkeyPatch) -> None:
    # OCR-AC3 (OCR-B7), OSS-AC3 (OSS-B2)
    ctx = repo.ctx()
    monkeypatch.setattr(ctx, "recorded_s", lambda cmd: 100.0)  # needs 125 s of the 120 s left
    run = ctx.run(COMMAND, reuse=True)
    _check_machine(repo, ctx, run, "not asked", False)
    assert repo.starts() == 0
    assert run.outside_reason == "no room"
    assert [x["run"].get("outside_reason") for x in repo.rows()][-1] == "no room"
    entry = checkmod.command_entries([run.to_json()])[0][0]
    assert entry["outside_reason"] == "no room"


def test_ocr_ac3_no_git_and_no_commit_are_not_asked(repo: Repo, tmp_path: Path) -> None:
    # OCR-AC3 (OCR-B5), AC 6: a run with no base commit asks no source and says `no base commit`
    for name, init in (("nogit", False), ("nocommit", True)):
        root = tmp_path / name
        root.mkdir()
        if init:
            gitmod.git(["init", "--quiet"], root)
        for f in ("fake.py", "cmd.py", "tempergraph.commands.json"):
            (root / f).write_text((repo.root / f).read_text(encoding="utf-8"), encoding="utf-8")
        ctx = repo.ctx(git=None if not init else checkmod.GitFacts())
        ctx.workdir, ctx.reuse_store = root, tmp_path / f"{name}.jsonl"  # one store each: the files are the same
        run = ctx.run(COMMAND, reuse=True)
        assert run.outside_result == "no base commit" and run.exit_code == 1 and "commit_asked" not in run.to_json()
    assert repo.starts() == 0


def test_ocr_ac9_the_fall_to_the_machine_takes_the_turn_as_a_long_command_does(repo: Repo, tmp_path: Path) -> None:
    # OCR-AC9 (OCR-B13)
    repo.declare(bound_s=2, long=[COMMAND])
    repo.mode(exit=1, raw="")
    home = tmp_path / "home"
    lock = RunLock(tmp_path / "holder.lock").acquire()
    assert command_turn.try_acquire(home, "wf/holder", lock.path, COMMAND) is not None
    calls: list[dict[str, Any]] = []
    ctx = repo.ctx()
    ctx.turn_wait_s, ctx.turn_thread, ctx.turn_home = 1, "wf/me", home
    ctx.turn_lock, ctx.turn_record = tmp_path / "me.lock", calls.append
    run = ctx.run(COMMAND, reuse=True)
    lock.release()
    assert repo.starts() == 1 and any(c["state"] == "waiting" for c in calls)
    assert run.turn_spent and repo.machine_runs() == 0 and run.outside_result == "unavailable"
