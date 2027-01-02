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
    SITE,
    SUITE_JOBS,
    FakeClock,
    World,
    all_jobs,
    expect_exit,
    expect_word,
    job,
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


def _plant(world: World) -> dict[str, Path]:  # noqa: F811
    """What a step can write into the repository's own configuration: another address for the remote, a rewrite of
    every address, a program for ssh and for credentials, a monitor program and a hook folder."""
    evil = world.root / "evil.git"
    world.git("init", "-q", "--bare", str(evil), cwd=world.root)
    marks = {name: world.root / f"RAN_{name}" for name in ("ssh", "credential", "fsmonitor", "hook")}
    hooks = world.root / "hooks"
    hooks.mkdir()
    hook = hooks / "pre-push"
    hook.write_text(f"#!/bin/sh\ntouch {marks['hook']}\n")
    hook.chmod(0o755)
    for name in ("ssh", "credential", "fsmonitor"):
        script = world.root / f"{name}.sh"
        script.write_text(f"#!/bin/sh\ntouch {marks[name]}\nexit 1\n")
        script.chmod(0o755)
    world.git("config", "remote.origin.url", str(evil))
    world.git("config", f"url.{evil}.insteadOf", str(world.remote))
    world.git("config", f"url.{evil}.pushInsteadOf", str(world.remote))
    world.git("config", "core.sshCommand", str(world.root / "ssh.sh"))
    world.git("config", "credential.helper", f"!{world.root / 'credential.sh'}")
    world.git("config", "core.fsmonitor", str(world.root / "fsmonitor.sh"))
    world.git("config", "core.hooksPath", str(hooks))
    return {"evil": evil, **marks}


def test_what_a_step_wrote_into_the_repositorys_configuration_decides_nothing_about_where_the_source_goes(
        world: World) -> None:  # noqa: F811
    # CIS-B6, CIS-B17 (the quality bar: nothing a step can write decides where a result comes from)
    planted = _plant(world)
    real = shutil.which("git")
    assert real
    log = world.root / "git_config_seen"
    wrapper = world.bin / "git"
    wrapper.unlink()
    wrapper.write_text(f'#!/bin/sh\ncase "$1" in --git-dir=*) {real} "$1" config --list --show-origin >> {log};; esac\n'
                       f'exec {real} "$@"\n')
    wrapper.chmod(0o755)
    world.set_ask({})
    expect_exit(world.ask(ENGINE), world, ENGINE, 0)
    assert_one_ref_made_and_removed(world)  # the pinned address received the ref
    assert world.git("for-each-ref", cwd=planted["evil"]) == ""  # the address a step wrote received nothing
    assert not any(path.exists() for name, path in planted.items() if name != "evil")
    seen = log.read_text()
    assert seen and str(planted["evil"]) not in seen and "sshCommand" not in seen.replace("core.sshcommand", "")
    assert "credential.helper" not in seen and "fsmonitor" not in seen.replace("core.fsmonitor=false", "")
    assert str(world.repo / ".git" / "config") not in seen
    assert not world.state_calls_without_repository()


def test_every_call_of_the_host_names_the_repository_and_a_run_of_another_one_is_not_read(
        world: World) -> None:  # noqa: F811
    # CIS-B5, CIS-B24
    other = "https://github.com/someone/else/actions/runs/7"
    world.add_run(url=other)
    world.set_ask(None)
    res = world.ask(ENGINE, seconds=25)
    assert res.answer is not None and res.answer["finished"] is False, res.out
    assert world.calls() and all(call[call.index("-R") + 1] == "dbr0vskyi/tempergraph" for call in world.calls())
    assert not world.state_calls_without_repository()


def test_a_run_whose_own_address_is_in_another_repository_is_other_commit(world: World) -> None:  # noqa: F811
    # CIS-B5, CIS-B24: the list names the pinned repository, the run read afterwards does not
    world.add_run()
    world.state["runs"][0]["view_url"] = "https://github.com/someone/else/actions/runs/101"
    world.save()
    expect_word(world.ask(ENGINE), world, ENGINE, "other commit")


def test_a_folder_with_no_repository_around_it_is_answered_by_a_word_and_pushes_nothing(
        world: World, tmp_path: Path) -> None:  # noqa: F811
    # CIS-B11: no object folder to read the commit and the workflow file from
    lone = tmp_path / "lone"
    (lone / ".github" / "workflows").mkdir(parents=True)
    shutil.copy(world.repo / ".github" / "ci-suite-source.py", lone / ".github" / "ci-suite-source.py")
    shutil.copy(world.repo / ".github" / "workflows" / "ci.yml", lone / ".github" / "workflows" / "ci.yml")
    world.set_ask({})
    res = world.ask(ENGINE, folder=lone)
    expect_word(res, world, ENGINE, "CI file differs")
    assert world.ref_log() == [] and world.changes() == []


def test_a_run_of_the_commit_that_is_on_its_way_is_waited_for_and_no_second_one_is_asked(
        world: World) -> None:  # noqa: F811
    # CIS-B5, CIS-B6: no push, no request for a run
    world.add_run(status="in_progress", conclusion=None)
    world.state["runs"][0]["done_after_views"] = 2
    world.save()
    res = world.call_main(ENGINE, 100, FakeClock())
    expect_exit(res, world, ENGINE, 0)
    assert world.changes() == [] and world.ref_log() == [] and world.made_refs() == []
    assert world.load().get("cancelled", []) == []


def test_a_run_on_its_way_that_does_not_end_in_time_is_job_still_running_and_is_not_cancelled(
        world: World) -> None:  # noqa: F811
    # CIS-B6, CIS-B14: it is not the program's own run
    world.add_run(status="in_progress", conclusion=None)
    res = world.call_main(ENGINE, 40, FakeClock())
    expect_word(res, world, ENGINE, "job still running")
    assert world.changes() == [] and world.ref_log() == [] and world.load().get("cancelled", []) == []


def test_a_timed_out_ask_cancels_the_run_it_asked_for_and_no_other(world: World) -> None:  # noqa: F811
    # CIS-B14, CIS-B17: only its own run
    foreign = world.add_run(status="in_progress", conclusion=None, sha="f" * 40, branch="some-branch")
    world.set_ask({"status": "in_progress", "conclusion": None})
    res = world.call_main(ENGINE, 40, FakeClock())
    expect_word(res, world, ENGINE, "job still running")
    cancelled = world.load()["cancelled"]
    assert len(cancelled) == 1 and cancelled != [foreign]
    assert_one_ref_made_and_removed(world)


def test_an_ask_that_ends_is_cancelled_nowhere(world: World) -> None:  # noqa: F811
    # CIS-B17
    world.set_ask({})
    expect_exit(world.call_main(ENGINE, 100, FakeClock()), world, ENGINE, 0)
    assert world.load().get("cancelled", []) == []


def _on_its_way(jobs_ended: bool = True, working: str = "monitor") -> dict[str, object]:
    jobs = [job(j["name"], None, "in_progress") if j["name"] == working else j for j in all_jobs()]
    return {"status": "in_progress", "conclusion": None, "jobs": jobs, "jobs_ended": jobs_ended}


def test_an_asked_run_that_is_ready_while_it_goes_on_is_left_to_end_and_the_next_ask_reads_it(
        world: World) -> None:  # noqa: F811
    # CIS-AC21, CIS-B28, AC 4, AC 5
    world.set_ask(_on_its_way())
    expect_exit(world.call_main(ENGINE, 100, FakeClock()), world, ENGINE, 0)
    assert world.load().get("cancelled", []) == []
    assert_one_ref_made_and_removed(world)
    made = world.changes()
    expect_exit(world.call_main(SITE, 100, FakeClock()), world, SITE, 0)  # the same run, not a cancelled one
    assert world.load().get("cancelled", []) == [] and world.changes() == made
    assert len(world.made_refs()) == 0 and len(world.ref_log()) == 2


def test_an_asked_run_that_is_not_ready_when_the_wait_ends_is_cancelled_and_no_other(
        world: World) -> None:  # noqa: F811
    # CIS-AC21, CIS-B28, AC 4, AC 5
    foreign = world.add_run(status="in_progress", conclusion=None, sha="f" * 40, branch="some-branch")
    world.set_ask(_on_its_way(working=SUITE_JOBS[2]))
    expect_word(world.call_main(ENGINE, 40, FakeClock()), world, ENGINE, "job still running")
    cancelled = world.load()["cancelled"]
    assert len(cancelled) == 1 and cancelled != [foreign]


def test_a_run_found_on_the_commit_that_is_ready_and_goes_on_is_read_with_no_push_and_no_cancel(
        world: World) -> None:  # noqa: F811
    # CIS-AC21, CIS-B28, CIS-B5, AC 4, AC 5
    spec = _on_its_way()
    world.add_run(status="in_progress", conclusion=None, jobs=spec["jobs"], jobs_ended=True)  # type: ignore[arg-type]
    expect_exit(world.call_main(ENGINE, 100, FakeClock()), world, ENGINE, 0)
    assert world.changes() == [] and world.ref_log() == [] and world.load().get("cancelled", []) == []


def _addresses(world: World, *urls: str) -> None:  # noqa: F811
    """Give the copy of the program in the scratch repository these addresses (in place of its two pinned ones)."""
    path = world.repo / ".github" / "ci-suite-source.py"
    text = path.read_text(encoding="utf-8")
    line = "PUSH_URLS = (" + "".join(f"{u!r}, " for u in urls) + ")"
    assert f"PUSH_URLS = ({str(world.remote)!r},)" in text
    path.write_text(text.replace(f"PUSH_URLS = ({str(world.remote)!r},)", line), encoding="utf-8")


def _fake_ssh(world: World) -> Path:  # noqa: F811
    """A program `ssh` on the test's own PATH that logs its arguments and runs the command it is given here, with the
    two programs git starts on the other side."""
    log = world.root / "ssh_log"
    ssh = world.bin / "ssh"
    ssh.write_text(f'#!/bin/sh\necho "$@" >> {log}\nfor last; do :; done\neval "$last"\n')
    ssh.chmod(0o755)
    exec_path = world.git("--exec-path")
    for name in ("git-upload-pack", "git-receive-pack"):
        (world.bin / name).symlink_to(Path(exec_path) / name if (Path(exec_path) / name).exists()
                                      else shutil.which(name) or name)
    return log


def test_https_that_does_not_authenticate_and_ssh_that_does_push_to_the_pinned_ssh_address(
        world: World) -> None:  # noqa: F811
    # CIS-B6, CIS-B17: the second address is used, and the removal goes the same way
    log = _fake_ssh(world)
    _addresses(world, str(world.root / "no-https.git"), f"git@fakehost:{world.remote}")
    world.set_ask({})
    expect_exit(world.ask(ENGINE), world, ENGINE, 0)
    assert_one_ref_made_and_removed(world)
    lines = log.read_text().splitlines()
    assert all("-o BatchMode=yes" in line and "git@fakehost" in line for line in lines)
    assert sum("git-receive-pack" in line for line in lines) >= 3  # the check, the push and the removal


def test_an_address_that_authenticates_first_is_the_only_one_used(world: World) -> None:  # noqa: F811
    # CIS-B6: the order is fixed
    log = _fake_ssh(world)
    _addresses(world, str(world.remote), f"git@fakehost:{world.remote}")
    world.set_ask({})
    expect_exit(world.ask(ENGINE), world, ENGINE, 0)
    assert_one_ref_made_and_removed(world)
    assert not log.exists()


def test_when_neither_address_authenticates_the_word_is_not_pushable_and_nothing_is_pushed(
        world: World) -> None:  # noqa: F811
    # CIS-B16
    _fake_ssh(world)
    _addresses(world, str(world.root / "a.git"), f"git@fakehost:{world.root / 'b.git'}")
    world.set_ask({})
    expect_word(world.ask(ENGINE), world, ENGINE, "not pushable")
    assert world.ref_log() == [] and world.changes() == [] and world.made_refs() == []


def test_a_planted_ssh_command_and_one_in_the_environment_are_not_used(world: World) -> None:  # noqa: F811
    # CIS-B6: nothing a step can write, and no variable that names the program, chooses the ssh program or its options
    log = _fake_ssh(world)
    marks = []
    for name in ("config", "GIT_SSH_COMMAND", "GIT_SSH"):
        script = world.root / f"{name}.sh"
        mark = world.root / f"RAN_{name}"
        script.write_text(f"#!/bin/sh\ntouch {mark}\nexit 1\n")
        script.chmod(0o755)
        marks.append(mark)
    world.git("config", "core.sshCommand", str(world.root / "config.sh"))
    original = world.env
    world.env = lambda c, s, m: {**original(c, s, m), "GIT_SSH_COMMAND": str(world.root / "GIT_SSH_COMMAND.sh"),
                                 "GIT_SSH": str(world.root / "GIT_SSH.sh"), "GIT_ASKPASS": str(world.root / "GIT_SSH.sh")}
    _addresses(world, str(world.root / "no-https.git"), f"git@fakehost:{world.remote}")
    world.set_ask({})
    expect_exit(world.ask(ENGINE), world, ENGINE, 0)
    assert_one_ref_made_and_removed(world)
    assert log.exists() and not any(m.exists() for m in marks)
