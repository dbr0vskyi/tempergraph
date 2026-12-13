"""A thread continues an earlier thread from an adjusted request (CTN-B1 to CTN-B6, CTN-AC1, CTN-AC2)."""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Any

import pytest

from tempergraph.executors.standins import standin

from .conftest import hash_tree
from .test_cli import cli, happy
from .test_feedback import Seen, paused, records
from .test_run import DRAFT, REVIEW, judge, verdict_block

AGENT = ["--as-agent"]


def finished(repo: Path, task: str) -> None:
    code, _, err = cli(repo, happy(), "run", "demo", "notes", "--task-id", task)
    assert code == 0, err


def git(cwd: Path, *args: str) -> str:
    return subprocess.run(["git", "-c", "user.email=t@example.test", "-c", "user.name=t", *args], cwd=cwd,
                          check=True, capture_output=True, text=True).stdout.strip()


def commit_on_branch(repo: Path, task: str, name: str) -> str:
    """Add a commit to the thread's branch through its worktree; returns the branch tip."""
    ws = records(repo, task, "workspace")[0]
    work = Path(ws["path"])
    (work / name).write_text(name)
    git(work, "add", name)
    git(work, "commit", "-q", "-m", f"add {name}")
    return git(repo, "rev-parse", f"refs/heads/{ws['branch']}")


def start(repo: Path, task: str, *extra: str, check: bool = False) -> tuple[int, Any, str]:
    argv = ["run", "demo", "notes again", "--task-id", task, *extra]
    if check:
        argv.append("--check")
    return cli(repo, happy(), *argv)


@pytest.mark.parametrize("who", [[], [*AGENT, "--reason", "plan"]])
def test_a_start_continues_a_finished_a_stopped_and_a_paused_thread(repo: Path, who: list[str]) -> None:  # AC 1, CTN-AC1
    tag = "a" if who else "p"
    finished(repo, f"F-{tag}")
    seen = Seen()
    paused(repo, f"P-{tag}", seen)
    paused(repo, f"S-{tag}", seen)
    code, _, err = cli(repo, happy(), "resume", "demo", f"S-{tag}", "--decision", "stop", "--reason", "request",
                       *AGENT)
    assert code != 2, err
    for source in ("F", "P", "S"):
        code, _, err = start(repo, f"N-{source}-{tag}", "--continues", f"demo/{source}-{tag}",
                             "--left-out", "docs=later", "--changed", "scope=smaller", *who)
        assert code in (0, 3), err


REFUSALS: list[tuple[str, list[str], str]] = [
    ("no_thread", ["--continues", "demo/NOPE", "--left-out", "a=b"], "continues_none"),
    ("no_entry", ["--continues", "demo/BASE"], "no_entry"),
    ("no_reason", ["--continues", "demo/BASE", "--left-out", "a="], "entry_invalid"),
    ("no_equals", ["--continues", "demo/BASE", "--changed", "a"], "entry_invalid"),
    ("bad_label", ["--continues", "demo/BASE", "--changed", "a b=why"], "entry_invalid"),
    ("long_label", ["--continues", "demo/BASE", "--changed", "x" * 41 + "=why"], "entry_invalid"),
    ("long_reason", ["--continues", "demo/BASE", "--changed", "a=" + "y" * 201], "entry_invalid"),
    ("repeated", ["--continues", "demo/BASE", "--changed", "a=1", "--left-out", "a=2"], "label_repeated"),
    ("twenty_one", ["--continues", "demo/BASE", *[f"--left-out=l{i}=why" for i in range(21)]], "too_many_entries"),
    ("own", ["--continues", "demo/OWN", "--left-out", "a=b"], "continues_self"),
    ("worktree_base", ["--continues", "demo/BASE", "--left-out", "a=b", "--worktree-base", "head"],
     "worktree_base_given"),
    ("entry_alone", ["--left-out", "a=b"], "continues_missing"),
]


@pytest.mark.parametrize(("name", "argv", "cause"), REFUSALS, ids=[r[0] for r in REFUSALS])
def test_a_start_that_cannot_continue_is_refused_and_writes_nothing(repo: Path, name: str, argv: list[str],
                                                                     cause: str) -> None:  # AC 1, CTN-AC1
    finished(repo, "BASE")
    root = repo / ".tempergraph"
    before = hash_tree(root)
    task = "OWN" if name == "own" else "NEW"
    code, doc, _ = start(repo, task, *argv, check=True)
    assert code == 2 and doc["status"] == "error" and cause in str(doc["refusals"]), doc
    code, _, err = start(repo, task, *argv)
    assert code == 2 and cause in err, err
    assert hash_tree(root) == before and not (root / "runs" / "demo" / task).exists()


def test_a_running_thread_cannot_be_continued(repo: Path) -> None:  # AC 1, CTN-AC1
    from tempergraph.durability.lock import RunLock
    from tempergraph.store.layout import lock_path

    finished(repo, "BASE")
    root = repo / ".tempergraph"
    before = hash_tree(root)
    lock = RunLock(lock_path(root, "demo", "BASE"))
    lock.acquire()
    try:
        argv = ["--continues", "demo/BASE", "--left-out", "a=b"]
        code, doc, _ = start(repo, "NEW", *argv, check=True)
        assert code == 2 and "continues_running" in str(doc["refusals"])
        code, _, err = start(repo, "NEW", *argv)
        assert code == 2 and "continues_running" in err
    finally:
        lock.release()
    assert hash_tree(root) == before


def test_an_agent_gives_its_reason(repo: Path) -> None:  # AC 1, CTN-AC1
    finished(repo, "BASE")
    root = repo / ".tempergraph"
    before = hash_tree(root)
    argv = ["--continues", "demo/BASE", "--left-out", "a=b", *AGENT]
    code, doc, _ = start(repo, "NEW", *argv, check=True)
    assert code == 2 and doc["status"] == "error"
    code, _, err = start(repo, "NEW", *argv)
    assert code == 2 and "--reason" in err
    assert all(w in err for w in ("engine_defect", "judge_error", "environment", "plan", "request", "other"))
    assert hash_tree(root) == before
    code, doc, err = start(repo, "NEW", *argv, "--reason", "plan", check=True)
    assert code == 0 and doc["continues"]["thread"] == "demo/BASE", err
    assert hash_tree(root) == before


def test_a_person_needs_no_reason_and_check_names_the_branch(repo: Path) -> None:  # CTN-AC1, CTN-AC2
    finished(repo, "BASE")
    tip = commit_on_branch(repo, "BASE", "extra.txt")
    code, doc, err = start(repo, "NEW", "--continues", "demo/BASE", "--changed", "a=b", check=True)
    assert code == 0, err
    assert doc["continues"]["branch"] == "tg/demo/BASE" and doc["continues"]["base_commit"] == tip


def test_the_worktree_starts_at_the_branch_tip_with_that_branch_as_base(repo: Path) -> None:  # CTN-AC2
    finished(repo, "BASE")
    commit_on_branch(repo, "BASE", "one.txt")
    tip = commit_on_branch(repo, "BASE", "two.txt")  # two commits, the second after the thread ended
    code, _, err = start(repo, "NEW", "--continues", "demo/BASE", "--left-out", "docs=later")
    assert code == 0, err
    ws = records(repo, "NEW", "workspace")[0]
    assert ws["base_commit"] == tip and ws["branch"] == "tg/demo/NEW"
    from tempergraph.durability import engine_file
    from tempergraph.durability.checkpoint import thread_values
    from tempergraph.run.outcome import with_outcome

    from .fixtures.workflows import two_step

    held = thread_values(engine_file.checkpoint_of(repo / ".tempergraph", "demo", "NEW"), with_outcome(two_step()),
                         "demo/NEW")["workspace"]  # the pull request base is the continued branch
    assert held["base_ref"] == "ref:tg/demo/BASE" and held["base_branch"] == "tg/demo/BASE"
    assert (Path(ws["path"]) / "two.txt").exists() and (Path(ws["path"]) / "one.txt").exists()


def test_a_thread_with_no_usable_branch_is_refused(repo: Path) -> None:  # CTN-AC2
    finished(repo, "BASE")
    finished(repo, "GONE")
    git(repo, "worktree", "remove", "--force", records(repo, "GONE", "workspace")[0]["path"])
    git(repo, "branch", "-D", "tg/demo/GONE")
    root = repo / ".tempergraph"
    before = hash_tree(root)
    code, doc, _ = start(repo, "NEW", "--continues", "demo/GONE", "--left-out", "a=b", check=True)
    assert code == 2 and "tg/demo/GONE" in str(doc["refusals"])
    code, _, err = start(repo, "NEW", "--continues", "demo/GONE", "--left-out", "a=b")
    assert code == 2 and "tg/demo/GONE" in err
    assert hash_tree(root) == before


def test_a_thread_that_ran_in_place_or_recorded_no_branch_is_refused(repo: Path) -> None:  # CTN-AC2
    code, _, err = cli(repo, happy(), "run", "demo", "notes", "--task-id", "INP", "--in-place")
    assert code == 0, err
    root = repo / ".tempergraph"
    before = hash_tree(root)
    code, doc, _ = start(repo, "NEW", "--continues", "demo/INP", "--left-out", "a=b", check=True)
    assert code == 2 and doc["status"] == "error"
    code, _, err = start(repo, "NEW", "--continues", "demo/INP", "--left-out", "a=b")
    assert code == 2 and err
    assert hash_tree(root) == before
    # the new thread itself would run in place
    finished(repo, "BASE")
    before = hash_tree(root)
    code, _, err = start(repo, "NEW", "--continues", "demo/BASE", "--left-out", "a=b", "--in-place")
    assert code == 2 and err
    assert hash_tree(root) == before


def test_a_continuation_with_a_scripted_judge_runs_to_the_end(repo: Path) -> None:  # CTN-AC1
    finished(repo, "BASE")
    ex = standin("claude", steps=[DRAFT, REVIEW], judges=[judge(), judge()])
    code, _, err = cli(repo, ex, "run", "demo", "notes again", "--task-id", "NEW", "--continues", "demo/BASE",
                       "--left-out", "docs=later")
    assert code == 0, err


# --- the continuation in the records (CTN-B7 to CTN-B10, CTN-B12, CTN-AC3) -------------------------------------


def run_tree(repo: Path, task: str) -> dict[str, str]:
    return hash_tree(repo / ".tempergraph" / "runs" / "demo" / task)


def _continue_paused(repo: Path, who: list[str], task: str = "N") -> None:
    ex = standin("claude", steps=[DRAFT], judges=[judge(verdict_block("UNVERIFIABLE"))])
    code, _, err = cli(repo, ex, "run", "demo", "notes again", "--task-id", task, "--continues", "demo/BASE",
                       "--left-out", "docs=later", "--changed", "scope=smaller", *who)
    assert code == 3, err
    ex.steps, ex.judges = [REVIEW], [judge()]
    code, _, err = cli(repo, ex, "resume", "demo", task, "--decision", "proceed", *who)
    assert code == 0, err


@pytest.mark.parametrize("who", [[], [*AGENT, "--reason", "plan"]])
def test_every_record_of_a_continuation_holds_the_same_adjustment(repo: Path, who: list[str]) -> None:  # AC 1, CTN-AC3
    finished(repo, "BASE")
    before_base = run_tree(repo, "BASE")
    _continue_paused(repo, who)
    started = records(repo, "N", "run_started")
    assert len(started) == 2
    held = started[0]["continues"]
    assert held["thread"] == "demo/BASE"
    assert held["changed"] == [{"label": "scope", "reason": "smaller"}]
    assert held["left_out"] == [{"label": "docs", "reason": "later"}]
    assert held.get("operator_reason") == ("plan" if who else None)
    assert started[1]["continues"] == held
    assert started[0]["caller"]["kind"] == started[1]["caller"]["kind"] == ("agent" if who else "person")
    code, st, _ = cli(repo, None, "status", "demo/N")
    assert code == 0 and st["threads"][0]["continues"] == held
    code, detail, err = cli(repo, None, "status", "demo/N", "--detail", "--json")
    assert code == 0, err
    assert detail["run"]["continues"] == held
    assert run_tree(repo, "BASE") == before_base  # the continued thread is untouched by the whole continuation
    code, base_st, _ = cli(repo, None, "status", "demo/BASE")
    assert "continues" not in base_st["threads"][0]


def test_a_paused_thread_stays_answerable_and_can_be_continued_twice(repo: Path) -> None:  # CTN-AC3
    seen = Seen()
    paused(repo, "P", seen)
    before = run_tree(repo, "P")
    for task in ("N1", "N2"):
        code, _, err = start(repo, task, "--continues", "demo/P", "--left-out", "docs=later")
        assert code in (0, 3), err
    assert run_tree(repo, "P") == before
    ex = standin("claude", steps=[REVIEW], judges=[judge()])
    code, _, err = cli(repo, ex, "resume", "demo", "P", "--decision", "proceed")
    assert code == 0, err


def test_a_rerun_of_a_continuation_keeps_it_and_a_plain_thread_has_none(repo: Path) -> None:  # CTN-AC3
    finished(repo, "BASE")
    code, _, err = start(repo, "N", "--continues", "demo/BASE", "--left-out", "docs=later")
    assert code == 0, err
    held = records(repo, "N", "run_started")[0]["continues"]
    code, _, err = cli(repo, happy(), "rerun", "demo", "N", "--from", "start")
    assert code == 0, err
    assert records(repo, "N~r1", "run_started")[0]["continues"] == held
    code, st, _ = cli(repo, None, "status", "demo/N~r1")
    assert st["threads"][0]["continues"] == held
    assert "continues" not in records(repo, "BASE", "run_started")[0]
    code, detail, _ = cli(repo, None, "status", "demo/BASE", "--detail", "--json")
    assert "continues" not in detail["run"]


def test_a_file_request_records_its_digest_and_a_text_request_none(repo: Path) -> None:  # CTN-B12
    import dataclasses
    import hashlib

    from tempergraph.catalog import Catalog
    from tempergraph.contracts import InputDeclaration

    from .fixtures.workflows import two_step

    task = repo / "task.md"
    task.write_text("do the thing\n")
    cat = Catalog(specs={"demo": dataclasses.replace(two_step(), input=InputDeclaration(kind="file"))})
    code, _, err = cli(repo, happy(), "run", "demo", str(task), "--task-id", "FILE", catalog=cat)
    assert code == 0, err
    assert records(repo, "FILE", "run_started")[0]["request_file_digest"] == hashlib.sha256(task.read_bytes()).hexdigest()
    finished(repo, "TEXT")
    assert "request_file_digest" not in records(repo, "TEXT", "run_started")[0]
