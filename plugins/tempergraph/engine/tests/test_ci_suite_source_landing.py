"""Cases the landing review added to the CI source's tests (spec `ci-suite-results`): what is taken as a commit, a job
with no conclusion in an ended run, the time one call may take, a ref left by a push that did not report back, a
source that is told to end, a hook of the repository, and the guide's words for a ref that is left.

The stand-in is `World` of `test_ci_suite_source_reads.py`.
"""

from __future__ import annotations

import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

import pytest

from tests.conftest import REPO_ROOT
from tests.test_ci_suite_source_asks import assert_one_ref_made_and_removed
from tests.test_ci_suite_source_reads import (
    ENGINE,
    SUITE_JOBS,
    FakeClock,
    World,
    all_jobs,
    expect_exit,
    expect_word,
    load_program,
    world,  # noqa: F401  (the fixture)
)


@pytest.mark.parametrize("given", ["HEAD", "main", "--output=x", "-p", ""])
def test_a_text_that_is_not_a_full_commit_id_is_pushed_nowhere_and_asks_nothing(
        world: World, given: str) -> None:  # noqa: F811
    # CIS-B6, CIS-B24 (what is asked is a commit: no name, no option)
    world.set_ask({})
    res = world.ask(ENGINE, commit=given or "x" * 3)
    assert res.answer is not None and res.answer["finished"] is False and res.answer["tail"] in (
        "other commit", "CI file differs"), res.out
    assert world.changes() == [] and world.ref_log() == [] and world.made_refs() == []
    assert not [c for c in world.calls() if c[:2] == ["run", "list"] and given and given in c]


def test_an_abbreviated_commit_id_is_pushed_nowhere(world: World) -> None:  # noqa: F811
    # CIS-B6
    world.set_ask({})
    res = world.ask(ENGINE, commit=world.sha[:12])
    assert res.answer is not None and res.answer["finished"] is False and res.answer["tail"] == "other commit"
    assert world.changes() == [] and world.ref_log() == []


def test_a_job_with_no_conclusion_in_an_ended_run_is_still_running_not_a_fail(world: World) -> None:  # noqa: F811
    # CIS-B24, AC 3
    world.add_run(jobs=all_jobs({SUITE_JOBS[1]: ""}))
    expect_word(world.ask(ENGINE), world, ENGINE, "job still running")


def test_one_call_of_the_host_leaves_the_reserve_of_the_wait() -> None:
    # CIS-B13, AC 3: a call that hangs ends, with the removal of the ref after it, inside the seconds
    program = load_program()
    clock = [1000.0]
    ctx = program.Context(commit="a" * 40, command=ENGINE, top=Path("."), env={}, now=lambda: clock[0],
                          sleep=lambda s: None, start=1000.0, seconds=60.0)
    assert ctx.call_limit() <= 60.0 - ctx.reserve
    clock[0] = 1000.0 + 44.5
    assert ctx.call_limit() <= 1.0 + 1e-9


def test_a_push_that_fails_after_the_ref_was_made_leaves_no_ref(world: World) -> None:  # noqa: F811
    # CIS-B17, AC 5: git reports a failure (a timeout, a lost connection) after the remote holds the ref
    real = shutil.which("git")
    assert real
    wrapper = world.bin / "git"
    wrapper.unlink()
    wrapper.write_text(f'#!/bin/sh\n{real} "$@"\ncode=$?\ncase " $* " in *" push "*--delete*) exit $code;; '
                       f'*" push "*) exit 1;; esac\nexit $code\n')
    wrapper.chmod(0o755)
    world.set_ask({})
    res = world.ask(ENGINE)
    assert res.answer is not None and res.answer["finished"] is False and res.answer["tail"] == "not pushable"
    assert world.made_refs() == []


def test_a_ref_that_already_exists_is_never_pushed_over_or_removed(world: World) -> None:  # noqa: F811
    # CIS-B6, CIS-B17, AC 5: the program removes only a ref it made
    program = load_program()
    world.git("push", "-q", "origin", f"{world.sha}:refs/heads/tg-ask/{world.sha[:12]}-00000000", cwd=world.repo)
    (world.root / "ref_log").unlink(missing_ok=True)
    original = program.secrets.token_hex
    program.secrets.token_hex = lambda n: "00000000"
    try:
        world.set_ask({})
        res = world.call_main(ENGINE, 100, FakeClock())
    finally:
        program.secrets.token_hex = original
    expect_word(res, world, ENGINE, "not pushable")
    assert world.made_refs() == [f"refs/heads/tg-ask/{world.sha[:12]}-00000000"]
    assert world.ref_log() == []


def test_a_source_that_is_told_to_end_removes_its_ref(world: World) -> None:  # noqa: F811
    # CIS-B17, AC 5: SIGTERM while it waits for the run it asked for
    world.set_ask({"status": "in_progress", "conclusion": None})
    where = world.repo
    proc = subprocess.Popen([sys.executable, str(where / ".github" / "ci-suite-source.py")], cwd=where,
                            env=world.env(ENGINE, 100, None), stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    deadline = time.monotonic() + 30
    while not world.made_refs() and time.monotonic() < deadline:
        time.sleep(0.1)
    assert world.made_refs(), "the program never pushed its ref"
    time.sleep(0.5)
    proc.send_signal(signal.SIGTERM)
    proc.communicate(timeout=30)
    assert world.made_refs() == []


def test_a_hook_of_the_repository_does_not_run_when_the_source_pushes(world: World) -> None:  # noqa: F811
    # CIS-B6, CIS-B17: what a step wrote into the repository's own configuration does not run in the source
    marker = world.root / "HOOK_RAN"
    hooks = world.root / "hooks"
    hooks.mkdir()
    hook = hooks / "pre-push"
    hook.write_text(f"#!/bin/sh\ntouch {marker}\n")
    hook.chmod(0o755)
    world.git("config", "core.hooksPath", str(hooks), cwd=world.repo)
    world.set_ask({})
    expect_exit(world.ask(ENGINE), world, ENGINE, 0)
    assert not marker.exists()
    assert_one_ref_made_and_removed(world)


def test_the_guide_says_how_a_ref_that_is_left_is_found_and_removed() -> None:
    # CIS-B17, AC 8
    text = (REPO_ROOT / "plugins" / "tempergraph" / "docs" / "guides" / "running-workflows.guide.md").read_text(
        encoding="utf-8")
    section = text.split("## Suite results from this repository's CI", 1)[1].split("\n## ", 1)[0]
    assert "git ls-remote origin 'refs/heads/tg-ask/*'" in section
    assert "git push origin --delete" in section
    assert "ended by force" in section or "killed" in section


def test_a_caller_that_runs_main_in_its_own_process_keeps_its_signal_handling(world: World) -> None:  # noqa: F811
    # CIS-B17: only the program run as a script sets, and later ignores, SIGTERM
    world.set_ask({})
    before = signal.getsignal(signal.SIGTERM)
    expect_exit(world.call_main(ENGINE, 100, FakeClock()), world, ENGINE, 0)
    assert signal.getsignal(signal.SIGTERM) is before
