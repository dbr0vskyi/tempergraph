"""A used answer is stored under the key of the tree it was tied to, not the tree the call began with (OCR-B12)."""

from __future__ import annotations

import pytest

from tempergraph.run import checks as checkmod
from tempergraph.run import outside_origin
from tempergraph.run.commands import ResolvedCommand

from . import test_outside_calls as shared
from .test_outside_calls import COMMAND, Repo

repo = shared.repo  # the fixture, shared by name


def test_ocr_ac8_an_answer_for_a_tree_that_changed_while_the_call_began_is_not_served_for_the_first_tree(
        repo: Repo, monkeypatch: pytest.MonkeyPatch) -> None:
    # OCR-AC8 (OCR-B12): the key is read at the start of the call; a concurrent writer removes its file before the
    # source is asked, so the answer is for the tree WITHOUT the file
    scratch = repo.root / "scratch.txt"
    scratch.write_text("x\n", encoding="utf-8")
    real = outside_origin.origin

    def cleaning(*a: object, **k: object) -> outside_origin.Origin:
        out = real(*a, **k)  # type: ignore[arg-type]
        scratch.unlink()
        return out

    monkeypatch.setattr(outside_origin, "origin", cleaning)
    first = repo.ctx().run(COMMAND, reuse=True)
    monkeypatch.setattr(outside_origin, "origin", real)
    assert first.outside_result == "answered" and repo.starts() == 1
    cmd = repo.ctx().resolve(COMMAND)
    assert isinstance(cmd, ResolvedCommand)
    assert [row["key"] for row in repo.rows()] == [checkmod.reuse_key(cmd, repo.root, [], [])]
    scratch.write_text("x\n", encoding="utf-8")  # the tree the call began with, back again
    again = repo.ctx().run(COMMAND, reuse=True)
    assert not again.reused  # the stored answer belongs to the tree without the file
    assert repo.starts() == 1 and repo.machine_runs() == 1
