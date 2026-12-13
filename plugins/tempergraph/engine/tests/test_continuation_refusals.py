"""A changed task is refused on a thread that exists (CTN-B11, CTN-B12, CTN-B13, CTN-AC4)."""

from __future__ import annotations

import dataclasses
from pathlib import Path

import pytest

from tempergraph.catalog import Catalog
from tempergraph.contracts import InputDeclaration
from tempergraph.executors.standins import standin

from .conftest import hash_tree
from .fixtures.workflows import two_step
from .test_cli import cli, happy
from .test_feedback import Seen, paused
from .test_run import DRAFT, judge, verdict_block


def caller(who: str, verb: str) -> list[str]:
    """A person's words, or an agent's (`rerun` has no `--reason`)."""
    if who == "person":
        return []
    return ["--as-agent"] if verb == "rerun" else ["--as-agent", "--reason", "plan"]

CHANGED_TASK = [
    ["a new request"],
    ["--input", "k=v"],
    ["--continues", "demo/OTHER"],
    ["--changed", "a=b"],
    ["--left-out", "a=b"],
]
VERBS = {
    "resume": ["resume", "demo", "T-1", "--decision", "retry"],
    "rewind": ["resume", "demo", "T-1", "--decision", "rewind:draft"],
    "rerun": ["rerun", "demo", "T-1", "--from", "start"],
}


def state(repo: Path) -> dict[str, str]:
    return hash_tree(repo / ".tempergraph")


@pytest.mark.parametrize("who", ["person", "agent"])
@pytest.mark.parametrize("verb", sorted(VERBS))
@pytest.mark.parametrize("extra", CHANGED_TASK, ids=["request", "input", "continues", "changed", "left_out"])
def test_a_changed_task_is_refused_by_resume_rewind_and_rerun(repo: Path, who: str, verb: str,
                                                              extra: list[str]) -> None:  # AC 3, CTN-AC4
    paused(repo, "T-1", Seen())
    before = state(repo)
    argv = VERBS[verb]
    # the request word follows the thread; options go last
    code, _, err = cli(repo, happy(), *argv, *extra, *caller(who, verb))
    assert code == 2, err
    assert "run --continues" in err
    assert state(repo) == before  # nothing written, and no thread made by `rerun`


def file_catalog() -> Catalog:
    return Catalog(specs={"demo": dataclasses.replace(two_step(), input=InputDeclaration(kind="file"))})


def paused_file(repo: Path, task_file: Path) -> None:
    ex = standin("claude", steps=[DRAFT], judges=[judge(verdict_block("UNVERIFIABLE"))])
    code, _, err = cli(repo, ex, "run", "demo", str(task_file), "--task-id", "T-1", catalog=file_catalog())
    assert code == 3, err


@pytest.mark.parametrize("who", ["person", "agent"])
@pytest.mark.parametrize("verb", sorted(VERBS))
def test_an_edited_request_file_is_refused_and_an_unchanged_or_gone_one_is_not(repo: Path, who: str,
                                                                              verb: str) -> None:  # AC 3, CTN-AC4
    task_file = repo / "task.md"
    task_file.write_text("do the thing\n")
    paused_file(repo, task_file)
    argv = [*VERBS[verb], *caller(who, verb)]

    task_file.write_text("do another thing\n")
    before = state(repo)
    code, _, err = cli(repo, happy(), *argv, catalog=file_catalog())
    assert code == 2, err
    assert "request file changed" in err and "run --continues" in err
    assert state(repo) == before

    task_file.write_text("do the thing\n")  # the recorded bytes again
    code, _, err = cli(repo, happy(), *argv, catalog=file_catalog())
    assert code != 2 or "request file changed" not in err, err


def test_a_deleted_request_file_and_a_thread_with_no_digest_resume(repo: Path) -> None:  # CTN-AC4
    task_file = repo / "task.md"
    task_file.write_text("do the thing\n")
    paused_file(repo, task_file)
    task_file.unlink()
    code, _, err = cli(repo, happy(), "resume", "demo", "T-1", "--decision", "retry", catalog=file_catalog())
    assert code != 2, err

    paused(repo, "T-2", Seen())  # a text request records no digest
    code, _, err = cli(repo, happy(), "resume", "demo", "T-2", "--decision", "retry")
    assert code != 2, err


def test_the_refusal_comes_before_a_pinned_engine_is_read(repo: Path) -> None:  # CTN-AC4
    paused(repo, "T-1", Seen())
    pin = repo / ".tempergraph" / "runs" / "demo" / "T-1" / "engine"
    before = state(repo)
    code, _, err = cli(repo, happy(), "resume", "demo", "T-1", "--decision", "retry", "--changed", "a=b",
                       "--unpin")
    assert code == 2 and "run --continues" in err
    assert not pin.exists() and state(repo) == before
