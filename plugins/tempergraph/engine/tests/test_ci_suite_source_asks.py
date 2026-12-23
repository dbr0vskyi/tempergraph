"""The CI source asks for a run when the CI holds none of the commit (spec `ci-suite-results`: CIS-B6, CIS-B12 to
CIS-B18).

The stand-in is `World` of `test_ci_suite_source_reads.py`: a scratch repository with a bare local remote and a fake
code-host tool on a `PATH` of the test's own folder. The comments name the spec criterion and the criterion of the task
(`AC <n>`) that each test proves.
"""

from __future__ import annotations

import re
import shutil
from pathlib import Path

import pytest

from tests.test_ci_suite_source_reads import (
    CI_TEXT,
    ENGINE,
    SITE,
    SUITE_JOBS,
    FakeClock,
    World,
    all_jobs,
    expect_exit,
    expect_word,
    world,  # noqa: F401  (the fixture)
)

REF = re.compile(r"refs/heads/tg-ask/([0-9a-f]{12})-([0-9a-f]{8})")
ALLOWED = {("run", "list"), ("run", "view"), ("workflow", "run")}
FAILING = {"conclusion": "failure", "jobs": all_jobs({SUITE_JOBS[0]: "failure"})}


def events(w: World) -> list[tuple[str, str, str]]:
    """The changes the remote saw: kind, ref and the new value of each."""
    return [(a, b, c) for a, b, c in (line.split() for line in w.ref_log())]


def assert_one_ref_made_and_removed(w: World) -> str:
    seen = events(w)
    assert [k for k, _, _ in seen] == ["created", "deleted"], seen
    assert seen[0][1] == seen[1][1]
    m = REF.fullmatch(seen[0][1])
    assert m is not None and w.sha.startswith(m.group(1))
    assert seen[0][2] == w.sha
    assert w.made_refs() == []
    return seen[0][1]


def assert_only_what_is_allowed(w: World) -> None:
    assert {tuple(c[:2]) for c in w.calls()} <= ALLOWED
    assert len([c for c in w.changes() if c.startswith("workflow run")]) <= 1
    assert all(c.startswith("workflow run") for c in w.changes())


# -- CIS-AC5: asking for a run ------------------------------------------------------------------------------------


@pytest.mark.parametrize("setup", ["no run", "pull request run", "run not ended"])
@pytest.mark.parametrize("verdict", ["pass", "fail"])
def test_a_commit_with_no_ended_run_is_pushed_under_one_ref_and_answered_from_the_run_asked_for(
        world: World, setup: str, verdict: str) -> None:  # noqa: F811
    # CIS-AC5, AC 2, AC 7
    if setup == "pull request run":
        world.add_run(event="pull_request")
    elif setup == "run not ended":
        world.add_run(status="in_progress", conclusion=None)
    world.set_ask({} if verdict == "pass" else FAILING)
    res = world.ask(ENGINE)
    expect_exit(res, world, ENGINE, 0 if verdict == "pass" else 1)
    ref = assert_one_ref_made_and_removed(world)
    assert world.changes() == ["workflow run " + ref.removeprefix("refs/heads/")]


def test_two_asks_of_one_commit_make_two_different_refs(world: World) -> None:  # noqa: F811
    # CIS-AC5, AC 2
    world.set_ask({})
    expect_exit(world.ask(ENGINE), world, ENGINE, 0)
    world.state = world.load()
    world.state["runs"] = []  # the CI holds no run of the commit again
    world.save()
    expect_exit(world.ask(SITE), world, SITE, 0)
    made =[ref for kind, ref, _ in events(world) if kind == "created"]
    assert len(made) == 2 and made[0] != made[1]


# -- CIS-AC10: the seconds ----------------------------------------------------------------------------------------


def test_a_run_that_never_ends_is_answered_job_still_running_inside_the_seconds(world: World) -> None:  # noqa: F811
    # CIS-AC10, AC 2, AC 3, AC 7
    world.set_ask({"status": "in_progress", "conclusion": None})
    clock = FakeClock()
    start = clock.t
    res = world.call_main(ENGINE, 20, clock)
    expect_word(res, world, ENGINE, "job still running")
    assert clock.t - start < 20
    assert_one_ref_made_and_removed(world)


def test_a_ci_that_starts_no_run_is_answered_no_answer_in_time_inside_the_seconds(world: World) -> None:  # noqa: F811
    # CIS-AC10, AC 2, AC 3, AC 7
    world.set_ask(None)
    clock = FakeClock()
    start = clock.t
    res = world.call_main(ENGINE, 20, clock)
    expect_word(res, world, ENGINE, "no answer in time")
    assert clock.t - start < 20
    assert_one_ref_made_and_removed(world)


@pytest.mark.parametrize("seconds", [0, 2])
def test_a_start_that_leaves_no_time_to_poll_pushes_nothing(world: World, seconds: int) -> None:  # noqa: F811
    # CIS-AC10, AC 2, AC 5
    world.set_ask({})
    res = world.call_main(ENGINE, seconds, FakeClock())
    expect_word(res, world, ENGINE, "no answer in time")
    assert world.ref_log() == [] and world.changes() == []


def test_a_run_that_ends_while_the_source_waits_is_answered_from_its_jobs(world: World) -> None:  # noqa: F811
    # CIS-AC10, AC 2
    world.set_ask({"in_progress_views": 2})
    clock = FakeClock()
    start = clock.t
    res = world.call_main(ENGINE, 100, clock, poll=5)
    expect_exit(res, world, ENGINE, 0)
    assert 10 <= clock.t - start < 85
    assert_one_ref_made_and_removed(world)


# -- CIS-AC11: the head of the run -------------------------------------------------------------------------------


def test_a_run_whose_head_is_another_commit_is_other_commit_also_when_it_was_cancelled(world: World) -> None:  # noqa: F811
    # CIS-AC11, CIS-AC16, AC 3, AC 7
    world.set_ask({"headSha": "1" * 40})
    expect_word(world.ask(ENGINE), world, ENGINE, "other commit")
    assert_one_ref_made_and_removed(world)
    other = World(world.root / "other")
    other.set_ask({"headSha": "1" * 40, "conclusion": "cancelled"})
    expect_word(other.ask(ENGINE), other, ENGINE, "other commit")


def test_a_run_whose_head_is_the_commit_is_read_from_its_jobs(world: World) -> None:  # noqa: F811
    # CIS-AC11, AC 2
    world.set_ask({"headSha": world.sha, **FAILING})
    expect_exit(world.ask(ENGINE), world, ENGINE, 1)


# -- the other words of an asked run ----------------------------------------------------------------------------


def test_an_asked_run_that_was_cancelled_or_lacks_a_job_is_a_word(world: World) -> None:  # noqa: F811
    # CIS-AC9, CIS-AC12, AC 3, AC 7
    world.set_ask({"conclusion": "cancelled"})
    expect_word(world.ask(ENGINE), world, ENGINE, "run cancelled")
    assert_one_ref_made_and_removed(world)
    other = World(world.root / "other")
    other.set_ask({"jobs": all_jobs(drop=("site",))})
    expect_word(other.ask(SITE), other, SITE, "job missing")
    assert_one_ref_made_and_removed(other)


# -- CIS-AC12: a host that cannot answer, a commit that cannot be pushed ------------------------------------------


def test_a_tool_that_refuses_the_request_after_the_push_is_host_unavailable_and_the_ref_is_gone(
        world: World) -> None:  # noqa: F811
    # CIS-AC12, CIS-AC13, AC 3, AC 5, AC 7
    world.refuse("workflow run")
    expect_word(world.ask(ENGINE), world, ENGINE, "host unavailable")
    assert_one_ref_made_and_removed(world)


def test_a_commit_with_no_remote_is_not_pushable(tmp_path: Path) -> None:
    # CIS-AC12, AC 3, AC 6
    w = World(tmp_path, remote=False)
    expect_word(w.ask(ENGINE), w, ENGINE, "not pushable")
    assert w.changes() == []


def test_a_remote_that_refuses_the_push_is_not_pushable(world: World) -> None:  # noqa: F811
    # CIS-AC12, AC 3, AC 6
    world.refuse_pushes()
    expect_word(world.ask(ENGINE), world, ENGINE, "not pushable")
    assert world.made_refs() == [] and world.changes() == []


def test_with_no_tool_and_no_remote_the_word_is_host_unavailable(tmp_path: Path) -> None:
    # CIS-AC12, AC 3, AC 6
    w = World(tmp_path, remote=False, gh=False)
    expect_word(w.ask(ENGINE), w, ENGINE, "host unavailable")


# -- CIS-AC13: what is left behind -------------------------------------------------------------------------------


def test_after_a_pass_a_fail_and_a_wait_that_ends_the_remote_holds_no_ref_the_source_made(
        world: World, tmp_path: Path) -> None:  # noqa: F811
    # CIS-AC13, AC 5, AC 7
    for n, (ask, want) in enumerate([({}, 0), (FAILING, 1)]):
        w = World(tmp_path / f"w{n}")
        w.set_ask(ask)
        expect_exit(w.ask(ENGINE), w, ENGINE, want)
        assert_one_ref_made_and_removed(w)
        assert_only_what_is_allowed(w)
    waiting = World(tmp_path / "wait")
    waiting.set_ask({"status": "in_progress", "conclusion": None})
    expect_word(waiting.call_main(ENGINE, 20, FakeClock()), waiting, ENGINE, "job still running")
    assert_one_ref_made_and_removed(waiting)
    assert_only_what_is_allowed(waiting)


def test_after_a_reply_that_cannot_be_read_the_ref_is_removed(world: World) -> None:  # noqa: F811
    # CIS-AC13, AC 5
    world.set_ask({})
    world.garble("run view")
    expect_word(world.ask(ENGINE), world, ENGINE, "host unavailable")
    assert_one_ref_made_and_removed(world)
    assert_only_what_is_allowed(world)


def test_after_an_error_nothing_foresaw_the_ref_is_removed_and_no_answer_is_given(world: World) -> None:  # noqa: F811
    # CIS-AC13, AC 5
    world.set_ask({"status": "in_progress", "conclusion": None})

    def explode(seconds: float) -> None:
        raise RuntimeError("unforeseen")

    res = world.call_main(ENGINE, 100, FakeClock(), sleep=explode)
    assert res.code == 2 and res.answer is None and res.out.strip() == ""
    assert_one_ref_made_and_removed(world)


def test_a_commit_with_an_ended_run_changes_nothing_on_the_code_host(world: World) -> None:  # noqa: F811
    # CIS-AC13, AC 5
    world.add_run()
    expect_exit(world.ask(ENGINE), world, ENGINE, 0)
    assert world.changes() == [] and world.ref_log() == []
    assert {tuple(c[:2]) for c in world.calls()} <= {("run", "list"), ("run", "view")}


def test_a_removal_that_fails_is_tried_a_second_time(world: World) -> None:  # noqa: F811
    # CIS-AC13, AC 5
    world.set_ask({})
    world.fail_first_delete()
    expect_exit(world.ask(ENGINE), world, ENGINE, 0)
    assert world.made_refs() == []


# -- where the program starts ------------------------------------------------------------------------------------


def test_a_program_started_in_a_kept_layout_with_no_git_folder_finds_the_repository_around_it(
        world: World) -> None:  # noqa: F811
    # CIS-AC5, CIS-AC13, AC 2, AC 5
    layout = world.repo / ".tempergraph" / "outside" / "w" / "t" / world.sha
    (layout / ".github" / "workflows").mkdir(parents=True)
    shutil.copy(world.repo / ".github" / "ci-suite-source.py", layout / ".github" / "ci-suite-source.py")
    (layout / ".github" / "workflows" / "ci.yml").write_text(CI_TEXT)
    assert not (layout / ".git").exists()
    world.set_ask({})
    expect_exit(world.ask(ENGINE, folder=layout), world, ENGINE, 0)
    assert_one_ref_made_and_removed(world)
