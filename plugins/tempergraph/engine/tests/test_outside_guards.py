"""A tracked file that left its place never lets an answer for the head commit stand, and a source's own file
write never raises the check (OCR-B6, OCR-B13)."""

from __future__ import annotations

from pathlib import Path

import pytest

from tempergraph import git as gitmod

from . import test_outside_calls as shared
from .test_outside_calls import COMMAND, Repo

repo = shared.repo  # the fixture, shared by name


def test_ocr_ac6_a_tracked_file_staged_into_the_state_root_is_not_a_clean_workspace(repo: Repo) -> None:
    # OCR-AC6 (OCR-B6)
    gitmod.git(["mv", "a.txt", ".tempergraph-x"], repo.root)
    assert not gitmod.workspace_clean(repo.root)
    run = repo.ctx().run(COMMAND, reuse=True)
    assert run.source is None or run.outside_result != "answered"
    assert repo.starts() == 0 and repo.machine_runs() == 1


def test_ocr_ac3_an_unwritable_answer_file_leaves_the_command_to_the_machine(
        repo: Repo, monkeypatch: pytest.MonkeyPatch) -> None:
    # OCR-AC3 (OCR-B13)
    real = Path.write_text

    def bad(self: Path, *a: object, **k: object) -> int:
        if self.name.endswith(".out") and "outside" not in self.name:
            raise OSError("disk full")
        return real(self, *a, **k)  # type: ignore[arg-type]

    monkeypatch.setattr(Path, "write_text", bad)
    run = repo.ctx().run(COMMAND, reuse=True)
    assert run.outside_result == "unavailable" and run.exit_code == 1


@pytest.mark.parametrize("flag", ["--assume-unchanged", "--skip-worktree"])
def test_ocr_ac6_a_tracked_edit_hidden_from_status_is_not_a_clean_workspace(repo: Repo, flag: str) -> None:
    # OCR-AC6 (OCR-B6): an edit that `git status` is told to ignore must not let an answer for the head commit stand
    gitmod.git(["update-index", flag, "a.txt"], repo.root)
    (repo.root / "a.txt").write_text("edited, never committed\n", encoding="utf-8")
    assert gitmod.git(["status", "--porcelain"], repo.root).strip() == ""
    assert not gitmod.workspace_clean(repo.root)
    run = repo.ctx().run(COMMAND, reuse=True)
    assert run.outside_result != "answered" and repo.starts() == 0 and repo.machine_runs() == 1
