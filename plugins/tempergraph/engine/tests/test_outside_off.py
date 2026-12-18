"""A call no source touches reads and writes what it did before the capability (OCR-B1 to OCR-B4)."""

from __future__ import annotations

from collections.abc import Callable

import pytest

from tempergraph import git as gitmod
from tempergraph.run import checks as checkmod
from tempergraph.run.commands import CommandRun

from . import test_outside_calls as shared
from .test_outside_calls import COMMAND, Repo

repo = shared.repo  # the fixture, shared by name

FIELDS = {"source", "outside_result", "commit_asked", "reported_s"}


def _expect_untouched(r: Repo, run: CommandRun, ctx: checkmod.CheckContext) -> None:
    assert r.starts() == 0
    assert not FIELDS & run.to_json().keys()
    assert not any(FIELDS & row["run"].keys() for row in r.rows())
    assert not FIELDS & checkmod.command_entries([x.to_json() for x in ctx.runs])[0][0].keys()
    assert not list((r.tmp / "out").glob("*.outside.out"))


def _plain(r: Repo, ctx: checkmod.CheckContext) -> CommandRun:
    return ctx.run(COMMAND, reuse=True)


def _no_declaration(r: Repo) -> None:
    (r.root / "tempergraph.commands.json").unlink()
    gitmod.git(["add", "-A"], r.root)
    gitmod.git(["commit", "--quiet", "-m", "no declaration"], r.root)


def _other_prefix(r: Repo) -> None:
    r.declare(prefix="make test")


def _unreadable(r: Repo) -> None:
    (r.root / "tempergraph.commands.json").write_text("{not json", encoding="utf-8")
    gitmod.git(["add", "-A"], r.root)
    gitmod.git(["commit", "--quiet", "-m", "unreadable"], r.root)


@pytest.mark.parametrize("prepare", [_no_declaration, _other_prefix, _unreadable],
                         ids=["no-declaration", "other-prefix", "unreadable-declaration"])
def test_ocr_ac2_no_source_for_the_command_asks_none(repo: Repo, prepare: Callable[[Repo], None]) -> None:
    # OCR-AC2 (OCR-B1), AC 1
    prepare(repo)
    ctx = repo.ctx()
    run = _plain(repo, ctx)
    assert run.exit_code == 1 and repo.machine_runs() == 1
    _expect_untouched(repo, run, ctx)


def test_ocr_ac2_the_setting_off_asks_none_and_returns_no_stored_answer(repo: Repo) -> None:
    # OCR-AC2 (OCR-B2, OCR-B3)
    first = repo.ctx().run(COMMAND, reuse=True)  # setting on: a source answers and the answer is stored
    assert first.source == "elsewhere" and repo.starts() == 1
    ctx = repo.ctx(unit="two", setting=False)
    run = _plain(repo, ctx)
    assert run.exit_code == 1 and not run.reused and repo.machine_runs() == 1 and repo.starts() == 1
    assert run.source is None and FIELDS.isdisjoint(run.to_json().keys())


def test_ocr_ac3_a_preview_asks_none_and_stores_nothing_from_a_source(repo: Repo) -> None:
    # OCR-AC3 (OCR-B4), AC 7
    ctx = repo.ctx()
    ctx.preview = True
    run = _plain(repo, ctx)
    assert run.source is None
    _expect_untouched(repo, run, ctx)


@pytest.mark.parametrize("overlay", [(), ("a.txt",)], ids=["base", "base-with-overlay"])
def test_ocr_ac3_a_call_at_the_base_asks_none(repo: Repo, overlay: tuple[str, ...]) -> None:
    # OCR-AC3 (OCR-B4)
    base = gitmod.git(["rev-parse", "HEAD"], repo.root).strip()
    ctx = repo.ctx()
    ctx.git = checkmod.GitFacts(base=base)
    run = ctx.run(COMMAND, reuse=True, at_base=True, overlay=overlay)
    assert run.at_base and run.exit_code == 1
    _expect_untouched(repo, run, ctx)


def test_ocr_ac3_a_call_with_no_reuse_asks_none(repo: Repo) -> None:
    # OCR-AC3 (OCR-B4)
    ctx = repo.ctx()
    run = ctx.run(COMMAND)
    assert run.exit_code == 1 and repo.machine_runs() == 1
    _expect_untouched(repo, run, ctx)


def test_ocr_ac3_a_call_a_stored_run_answers_asks_none(repo: Repo) -> None:
    # OCR-AC3 (OCR-B4)
    repo.ctx(setting=False).run(COMMAND, reuse=True)  # the machine's own run is stored
    ctx = repo.ctx(unit="two")
    run = _plain(repo, ctx)
    assert run.reused and repo.machine_runs() == 1
    assert run.source is None and repo.starts() == 0 and not FIELDS & run.to_json().keys()


def test_ocr_ac3_a_call_a_run_alone_answers_asks_none(repo: Repo) -> None:
    # OCR-AC3 (OCR-B4)
    ctx = repo.ctx()
    ctx.alone.append(CommandRun(argv=("python3", "cmd.py"), exit_code=1, finished=True, prefix=COMMAND))
    run = _plain(repo, ctx)
    assert run.reused and repo.machine_runs() == 0
    assert repo.starts() == 0 and not FIELDS & run.to_json().keys()
