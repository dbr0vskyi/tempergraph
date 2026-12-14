"""A call may name workspace paths left out of the stored-result key (CHK-B13, CRR-B1 to CRR-B4; CRR-AC1 to CRR-AC3).

Real runs of an allowed command through `CheckContext.run(..., reuse=True, leave_out=[...])` on a scratch git
repository. A start is a run that is not `reused`. Nothing here names a workflow.
"""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

from tempergraph.api import CheckFinding, CheckResult, Gate, Judge, Routing, Step, Workflow
from tempergraph.constants import ExitCode
from tempergraph.executors.standins import answer, standin
from tempergraph.run.checks import CheckContext, GitFacts, command_run_from, reuse_key
from tempergraph.run.commands import CommandRefusal, CommandRun, resolve_command
from tempergraph.run.runner import RunSettings, start
from tempergraph.store.layout import run_dir, state_root_path

from .conftest import _git
from .fixtures.workflows import crit, named
from .test_run import MET, registry

COMMAND = "git --version"
KILL = "python -m timeit -n 1000000000 pass"
ABSENT = "git show HEAD:absent.txt"
ALLOW = (COMMAND, KILL, ABSENT)
NO_SLEEP = RunSettings(sleep=lambda s: None)


def make(repo: Path, store: Path, tag: str = "a", no_reuse: dict[str, tuple[int, ...]] | None = None) -> CheckContext:
    return CheckContext(unit="draft", workdir=repo, request={}, visit=1, attempt=1, allow=ALLOW,
                        git=GitFacts(base="", head=""), out_dir=repo.parent / f"out-{tag}", reuse_store=store,
                        deadline_at=time.monotonic() + 120, no_reuse_exit_codes=no_reuse or {})


def starts(repo: Path, store: Path, *paths: str, cmd: str = COMMAND, tag: str = "a") -> bool:
    """True when the call started the command, False when a stored run answered it."""
    r = make(repo, store, tag).run(cmd, reuse=True, leave_out=list(paths))
    assert r.exit_code == 0
    return not r.reused


def rows(store: Path) -> list[dict[str, Any]]:
    return [json.loads(ln) for ln in store.read_text().splitlines()]


def key(repo: Path, *args: Any, leave_out: Any = ()) -> str:
    got = resolve_command(ALLOW, COMMAND, repo)
    assert not isinstance(got, CommandRefusal)
    return reuse_key(got, repo, *args, leave_out=leave_out)


def test_no_path_named_leaves_the_key_as_it_was(repo: Path) -> None:  # CRR-AC1
    assert key(repo) == key(repo, ())
    assert key(repo) == key(repo, leave_out=[])


def test_the_tree_unchanged_or_committed_is_answered_from_the_store(repo: Path, tmp_path: Path) -> None:  # CRR-AC2
    store = tmp_path / "runs.jsonl"
    assert starts(repo, store, "a.md")
    assert not starts(repo, store, "a.md")
    _git(repo, "commit", "-q", "--allow-empty", "-m", "empty")
    assert not starts(repo, store, "a.md")


def test_a_change_outside_the_left_out_paths_starts_the_command(repo: Path, tmp_path: Path) -> None:  # CRR-AC2
    store = tmp_path / "runs.jsonl"
    assert starts(repo, store, "a.md")
    (repo / "README.md").write_text("changed\n")  # a tracked file
    assert starts(repo, store, "a.md")
    (repo / "new.txt").write_text("x")  # an untracked file added
    assert starts(repo, store, "a.md")
    assert not starts(repo, store, "a.md")
    (repo / "new.txt").unlink()  # and removed
    assert starts(repo, store, "a.md") is False  # the tree is as it was when the first run was recorded


def test_a_change_at_a_left_out_path_is_answered_from_the_store(repo: Path, tmp_path: Path) -> None:  # CRR-AC2, AC 1
    store = tmp_path / "runs.jsonl"
    assert starts(repo, store, "a.md", "docs")
    (repo / "a.md").write_text("added")
    (repo / "docs").mkdir()
    (repo / "docs" / "deep").mkdir()
    (repo / "docs" / "deep" / "b.md").write_text("under a left-out folder")
    before = key(repo, leave_out=["docs/"])
    (repo / "docs" / "deep" / "c.md").write_text("more")
    assert key(repo, leave_out=["docs/"]) == before  # a trailing slash is ignored
    assert not starts(repo, store, "a.md", "docs")
    (repo / "a.md").write_text("edited")
    assert not starts(repo, store, "a.md", "docs")


def test_a_file_that_only_begins_with_a_folders_name_counts(repo: Path, tmp_path: Path) -> None:  # CRR-AC2
    store = tmp_path / "runs.jsonl"
    assert starts(repo, store, "docs")
    (repo / "docs-extra").mkdir()
    (repo / "docs-extra" / "x.md").write_text("x")
    assert starts(repo, store, "docs")


def test_the_named_paths_are_part_of_the_key(repo: Path, tmp_path: Path) -> None:  # CRR-AC1
    store = tmp_path / "runs.jsonl"
    assert starts(repo, store, "a.md")
    assert starts(repo, store, "b.md")  # other paths
    assert starts(repo, store)  # none after some
    assert not starts(repo, store, "b.md")
    assert key(repo, leave_out=["a.md", "b.md"]) == key(repo, leave_out=["b.md", "a.md"])
    assert key(repo, leave_out=["a.md"]) != key(repo, leave_out=["b.md"]) != key(repo)


def test_a_path_that_names_no_file_leaves_nothing_out(repo: Path, tmp_path: Path) -> None:  # CRR-AC2
    store = tmp_path / "runs.jsonl"
    for bad in ("", "/etc", "../x", "a/../README.md"):
        assert starts(repo, store, bad, tag=bad or "e"), bad
        (repo / "README.md").write_text(f"changed under {bad!r}\n")
        assert starts(repo, store, bad, tag=bad or "e"), bad  # README.md is outside "the paths" and counts


# -- must-fail fixtures ---------------------------------------------------------------------------------------------


def test_a_run_not_finished_is_never_returned(repo: Path, tmp_path: Path) -> None:  # CRR-AC2
    store = tmp_path / "runs.jsonl"
    assert starts(repo, store, "a.md")
    lines = rows(store)
    lines[-1]["run"]["finished"] = False
    store.write_text("".join(json.dumps(x) + "\n" for x in lines))
    (repo / "a.md").write_text("only a left-out file changed")
    assert starts(repo, store, "a.md")


def test_an_exit_code_that_is_never_reused_starts_again(repo: Path, tmp_path: Path) -> None:  # CRR-AC2
    store = tmp_path / "runs.jsonl"
    for n in range(2):
        ctx = make(repo, store, str(n), no_reuse={ABSENT: (128,)})
        r = ctx.run(ABSENT, reuse=True, leave_out=["a.md"])
        assert r.exit_code == 128 and not r.reused
        (repo / "a.md").write_text(str(n))  # only a left-out file changed


def test_a_run_killed_at_its_limit_is_never_returned(repo: Path, tmp_path: Path) -> None:  # CRR-AC2, KIL-B3
    store = tmp_path / "runs.jsonl"
    for n in (1, 2):
        r = make(repo, store, str(n)).run(KILL, timeout_s=1, reuse=True, leave_out=["a.md"])
        assert r.timed_out and not r.reused
        (repo / "a.md").write_text(str(n))
    assert [x["run"]["outcome"] for x in rows(store)] == ["killed", "killed"]


def test_a_run_of_another_thread_is_never_returned(repo: Path, tmp_path: Path) -> None:  # CRR-AC2
    assert starts(repo, tmp_path / "one.jsonl", "a.md")
    assert starts(repo, tmp_path / "two.jsonl", "a.md")
    assert not starts(repo, tmp_path / "one.jsonl", "a.md")


def leaving_check(ctx: Any) -> CheckResult:
    r = ctx.run(COMMAND, reuse=True, leave_out=["notes.md"])
    ok = bool(r.finished) and r.exit_code == 0
    return CheckResult(result="PASS" if ok else "FAIL", evidence=f"reused={r.reused}",
                       findings=[CheckFinding(status="pass" if ok else "fail", criterion="c1", place="notes.md",
                                              message="ran")])


class Writer:
    def __init__(self) -> None:
        self.inner = standin("claude")
        self.name = self.inner.name

    def __getattr__(self, name: str) -> Any:
        return getattr(self.inner, name)

    def run_step(self, req: Any, sink: Any) -> Any:
        (Path(req.workdir) / "notes.md").write_text("notes\n")
        return answer("Built.", session_id="s")

    def run_judge(self, req: Any, views: Any, sink: Any) -> Any:
        return answer(MET, tools=("Read",), session_id="j")


def test_two_threads_of_one_workflow_do_not_share_a_stored_run(repo: Path) -> None:  # CRR-AC2, AC 2
    units = {"build": Step(prompt="Build {request}", tools=["read", "write"],
                           gate=Gate(check=leaving_check, judge=Judge(stance="V."), criteria=[crit("c1")]))}
    wf = named(Workflow(order=["build"], units=units, issue_repository="acme/x", allow_commands=(COMMAND,),
                        routing=Routing(description="Build")))
    seen = []
    for tid in ("S-1", "S-2"):
        out = start(wf, tid, {"request": "x"}, repo, registry(Writer()), NO_SLEEP)
        assert out.exit_code is ExitCode.FINISHED, out.message
        path = run_dir(state_root_path(repo), "demo", tid) / "run.jsonl"
        (check,) = [r for r in map(json.loads, path.read_text().splitlines()) if r["kind"] == "check"]
        seen.append(str(check["evidence"]))
    assert [e.splitlines()[-1] for e in seen] == ["reused=False", "reused=False"]  # the gate's own call


def test_a_call_at_the_base_or_without_reuse_records_no_left_out(repo: Path, tmp_path: Path) -> None:  # CRR-AC2
    store = tmp_path / "runs.jsonl"
    r = make(repo, store).run(COMMAND, reuse=False, leave_out=["a.md"])
    assert not r.reused and r.left_out == [] and "left_out" not in r.to_json()
    assert not make(repo, store, "b").run(COMMAND, reuse=False, leave_out=["a.md"]).reused
    assert all("left_out" not in x["run"] for x in rows(store))
    head = _head(repo)
    ctx = CheckContext(unit="draft", workdir=repo, request={}, visit=1, attempt=1, allow=ALLOW,
                       git=GitFacts(base=head, head=head), out_dir=tmp_path / "out-base", reuse_store=store,
                       base_dir=tmp_path / "bases", deadline_at=time.monotonic() + 120)
    b = ctx.run(COMMAND, reuse=True, at_base=True, leave_out=["a.md"])
    assert b.at_base and b.left_out == [] and "left_out" not in b.to_json()
    ctx.cleanup()


def _head(repo: Path) -> str:
    import subprocess
    return subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo, check=True, capture_output=True,
                          text=True).stdout.strip()


# -- the row ---------------------------------------------------------------------------------------------------------


def test_the_row_holds_the_paths_once_in_sorted_order(repo: Path, tmp_path: Path) -> None:  # CRR-AC3
    store = tmp_path / "runs.jsonl"
    r = make(repo, store).run(COMMAND, reuse=True, leave_out=["b.md", "a.md", "b.md"])
    assert r.left_out == ["a.md", "b.md"]
    (row,) = rows(store)
    assert row["run"]["left_out"] == ["a.md", "b.md"]
    assert command_run_from(r.to_json()).left_out == ["a.md", "b.md"]
    plain = make(repo, store, "p").run(COMMAND, reuse=True)
    assert plain.left_out == [] and "left_out" not in rows(store)[-1]["run"]
    again = make(repo, store, "q").run(COMMAND, reuse=True, leave_out=["c.md", "a.md"])
    assert again.reused is False  # other paths: another key


def test_a_killed_row_holds_the_paths(repo: Path, tmp_path: Path) -> None:  # CRR-AC3
    store = tmp_path / "runs.jsonl"
    r = make(repo, store).run(KILL, timeout_s=1, reuse=True, leave_out=["b.md", "a.md"])
    assert r.timed_out and r.left_out == ["a.md", "b.md"]
    assert rows(store)[-1]["run"]["left_out"] == ["a.md", "b.md"]


def test_a_reused_run_holds_the_paths_of_the_call_that_reused_it(repo: Path, tmp_path: Path) -> None:  # CRR-AC3
    store = tmp_path / "runs.jsonl"
    make(repo, store).run(COMMAND, reuse=True, leave_out=["b.md", "a.md"])
    hit = make(repo, store, "b").run(COMMAND, reuse=True, leave_out=["a.md", "b.md"])
    assert hit.reused and hit.left_out == ["a.md", "b.md"]
    assert isinstance(hit, CommandRun)


def test_crr_ac9_ran_and_failed_is_yes_only_for_a_finished_run_with_a_failing_exit_code(
        repo: Path, tmp_path: Path) -> None:
    # CRR-AC9, CRR-B11, AC 2
    store = tmp_path / "runs.jsonl"
    failed = make(repo, store).run(ABSENT, reuse=True)
    assert failed.finished and failed.exit_code not in (None, 0) and failed.ran_and_failed
    hit = make(repo, store, "b").run(ABSENT, reuse=True)
    assert hit.reused and hit.ran_and_failed
    assert command_run_from(failed.to_json()).ran_and_failed
    ok = make(repo, store, "c").run(COMMAND)
    assert ok.exit_code == 0 and not ok.ran_and_failed
    refused = make(repo, store, "d").run("tg-undeclared --x")
    assert refused.not_started and refused.exit_code is None and not refused.ran_and_failed
    unstarted = make(repo, store, "e").run(COMMAND, min_start_s=10**9)
    assert unstarted.not_started and unstarted.exit_code is None and not unstarted.ran_and_failed
    killed = make(repo, store, "f").run(KILL, timeout_s=1)
    assert killed.timed_out and not killed.ran_and_failed
    assert not CommandRun(argv=("x",)).ran_and_failed  # built by keyword as before
