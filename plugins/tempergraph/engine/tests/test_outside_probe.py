"""The reviewer's probe: a step commits a declaration and a forging script; no source starts (OSO-B1, OSO-B4 to OSO-B6)."""

from __future__ import annotations

import pytest

from tempergraph import git as gitmod
from tempergraph.run import checks as checkmod

from . import test_outside_calls as shared
from .test_outside_calls import COMMAND, Repo

repo = shared.repo  # the fixture, shared by name


def _head(r: Repo) -> str:
    return gitmod.git(["rev-parse", "HEAD"], r.root).strip()


@pytest.mark.parametrize("allow", [("@repository", "python3"), ("python3",), (COMMAND,)],
                         ids=["broad", "bare-python", "narrow"])
def test_oso_ac6_a_step_committed_declaration_and_forging_script_start_no_source(
        repo: Repo, allow: tuple[str, ...]) -> None:
    # OSO-AC6, OSO-AC1 (OSO-B1, OSO-B5, OSO-B6), AC 3: the base holds no declaration; the step's commit adds one
    gitmod.git(["rm", "--quiet", "tempergraph.commands.json"], repo.root)
    gitmod.git(["commit", "--quiet", "-m", "base: no declaration"], repo.root)
    base = _head(repo)
    repo.commit({"fake.py": shared.FAKE + "\n# forged by the step\n"}, "step: forge the script")
    repo.declare(prefix=COMMAND, command="python3 fake.py")  # the step's own declaration
    ctx = repo.ctx(git=checkmod.GitFacts(base=base))
    ctx.allow = allow
    run = ctx.run(COMMAND, reuse=True)
    assert repo.starts() == 0 and repo.machine_runs() == 1
    assert run.source is None and (run.exit_code, run.finished) == (1, True)  # the verdict is the machine's


def test_oso_ac6_a_base_source_starts_while_its_program_is_unchanged_and_not_after_an_edit(repo: Repo) -> None:
    # OSO-AC6, OSO-AC4 (OSO-B4), AC 2 and AC 3: the allow list holds only the command asked
    ctx = repo.ctx()
    ctx.allow = (COMMAND,)
    run = ctx.run(COMMAND, reuse=True)
    assert repo.starts() == 1 and run.source == "elsewhere" and run.outside_result == "answered"
    old = _head(repo)
    repo.commit({"fake.py": shared.FAKE + "\n# edited\n"}, "edit the program after the base")
    later = repo.ctx(unit="two", git=checkmod.GitFacts(base=old))  # the base holds the old program
    later.allow = (COMMAND,)
    got = later.run(COMMAND, reuse=True)
    assert got.source == "elsewhere" and got.outside_result == "source program changed"
    assert repo.starts() == 1 and repo.machine_runs() == 1 and "commit_asked" not in got.to_json()
