"""The artifact review at a final exit (ALN): phase 1, the diff of the files a run wrote."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

from tempergraph import git as gitmod
from tempergraph.improve import pr_later
from tempergraph.store.layout import run_dir, state_root_path


def _g(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-c", "user.email=t@t.invalid", "-c", "user.name=t", "-c", "commit.gpgsign=false", *args],
        cwd=repo, capture_output=True, text=True, check=True,
    ).stdout.strip()


def _repo(tmp_path: Path) -> Path:
    repo = tmp_path / "repo"
    repo.mkdir()
    _g(repo, "init", "-q")
    return repo


def _commit(repo: Path, msg: str = "c") -> str:
    _g(repo, "add", "-A")
    _g(repo, "commit", "-q", "-m", msg)
    return _g(repo, "rev-parse", "HEAD")


def _by_path(diffs: list[gitmod.FileDiff] | None) -> dict[str, gitmod.FileDiff]:
    assert diffs is not None
    return {d.path: d for d in diffs}


# ALN-AC2: the diff of the files a run wrote, with new line numbers.
def test_aln_ac2_diff_added_gives_added_lines_with_new_numbers(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    (repo / "a.txt").write_text("one\ntwo\nthree\n")
    base = _commit(repo)
    (repo / "a.txt").write_text("one\nTWO\nthree\nfour\n")
    end = _commit(repo)
    d = _by_path(gitmod.diff_added(repo, base, end))
    assert d["a.txt"].status == "modified"
    assert d["a.txt"].added == ((2, "TWO"), (4, "four"))


def test_aln_ac2_a_new_file_is_added_with_every_line(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    (repo / "a.txt").write_text("x\n")
    base = _commit(repo)
    (repo / "b.txt").write_text("p\nq\n")
    end = _commit(repo)
    d = _by_path(gitmod.diff_added(repo, base, end))
    assert d["b.txt"].status == "added"
    assert d["b.txt"].added == ((1, "p"), (2, "q"))


def test_aln_ac2_a_rename_is_a_deleted_file_and_an_added_one(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    (repo / "old.txt").write_text("alpha\nbeta\n")
    base = _commit(repo)
    _g(repo, "mv", "old.txt", "new.txt")
    end = _commit(repo)
    d = _by_path(gitmod.diff_added(repo, base, end))
    assert d["old.txt"].status == "deleted" and d["old.txt"].added == ()
    assert d["new.txt"].status == "added" and d["new.txt"].added == ((1, "alpha"), (2, "beta"))


def test_aln_ac2_a_deleted_file_is_listed_by_name_with_no_line(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    (repo / "gone.txt").write_text("bye\n")
    (repo / "keep.txt").write_text("k\n")
    base = _commit(repo)
    (repo / "gone.txt").unlink()
    end = _commit(repo)
    d = _by_path(gitmod.diff_added(repo, base, end))
    assert d["gone.txt"].status == "deleted" and d["gone.txt"].added == ()


def test_aln_ac2_a_binary_file_is_listed_as_binary_with_no_line(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    (repo / "k.txt").write_text("k\n")
    base = _commit(repo)
    (repo / "blob.bin").write_bytes(b"\x00\x01\x02\x03binary\x00")
    end = _commit(repo)
    d = _by_path(gitmod.diff_added(repo, base, end))
    assert d["blob.bin"].status == "binary" and d["blob.bin"].added == ()


def test_aln_ac2_a_path_under_the_state_root_is_dropped(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    (repo / "k.txt").write_text("k\n")
    base = _commit(repo)
    (repo / ".tempergraph").mkdir()
    (repo / ".tempergraph" / "x.json").write_text("{}\n")
    (repo / "k.txt").write_text("k\nm\n")
    end = _commit(repo)
    assert list(_by_path(gitmod.diff_added(repo, base, end))) == ["k.txt"]


def test_aln_ac2_at_most_the_limit_of_files_in_path_order(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    (repo / "k.txt").write_text("k\n")
    base = _commit(repo)
    for i in range(503):
        (repo / f"f{i:04d}.txt").write_text("x\n")
    end = _commit(repo)
    diffs = gitmod.diff_added(repo, base, end)
    assert diffs is not None and len(diffs) == 500
    assert [d.path for d in diffs] == sorted(d.path for d in diffs)
    short = gitmod.diff_added(repo, base, end, limit=3)
    assert short is not None and len(short) == 3


def test_aln_ac2_a_bad_id_or_a_failed_call_is_none_and_equal_commits_are_empty(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    (repo / "k.txt").write_text("k\n")
    base = _commit(repo)
    assert gitmod.diff_added(repo, "HEAD", base) is None
    assert gitmod.diff_added(repo, base, "--output=x") is None
    assert gitmod.diff_added(repo, base, "0" * 40) is None  # a full id git does not know: the call fails
    assert gitmod.diff_added(tmp_path / "missing", base, base) is None
    assert gitmod.diff_added(repo, base, base) == []


# ALN-AC1: the start and end commits of a run.
def _ledger(root: Path, rows: list[dict[str, object]]) -> None:
    root.mkdir(parents=True, exist_ok=True)
    (root / "ledger.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")


def _runlog(root: Path, wf: str, task: str, records: list[dict[str, object]]) -> None:
    d = run_dir(root, wf, task)
    d.mkdir(parents=True, exist_ok=True)
    (d / "run.jsonl").write_text("".join(json.dumps(r) + "\n" for r in records), encoding="utf-8")


def test_aln_ac1_start_commit_is_the_first_workspace_base_commit(tmp_path: Path) -> None:
    root = tmp_path / ".tempergraph"
    assert pr_later.start_commit(root, "wf", "t1") == ""  # no log
    _runlog(root, "wf", "t1", [{"kind": "step"}, {"kind": "workspace"}])
    assert pr_later.start_commit(root, "wf", "t1") == ""  # none recorded
    _runlog(root, "wf", "t1", [
        {"kind": "workspace"},
        {"kind": "workspace", "base_commit": "a" * 40},
        {"kind": "workspace", "base_commit": "b" * 40},
    ])
    assert pr_later.start_commit(root, "wf", "t1") == "a" * 40


def test_aln_ac1_end_commit_is_the_latest_run_segment_pull_request_commit(tmp_path: Path) -> None:
    root = tmp_path / ".tempergraph"
    assert pr_later.end_commit(root, "wf", "wf/t1") == ""  # no ledger
    pr = {"repo": "o/r", "number": 1}
    _ledger(root, [
        {"kind": "run_segment", "workflow": "wf", "thread_id": "wf/t1", "pull_request": {**pr, "commit": "1" * 40}},
        {"kind": "run_segment", "workflow": "wf", "thread_id": "wf/t2", "pull_request": {**pr, "commit": "3" * 40}},
        {"kind": "run_segment", "workflow": "wf", "thread_id": "wf/t1", "pull_request": {**pr, "commit": "2" * 40}},
    ])
    assert pr_later.end_commit(root, "wf", "wf/t1") == "2" * 40
    assert pr_later.end_commit(root, "wf", "wf/t9") == ""
    _ledger(root, [{"kind": "run_segment", "workflow": "wf", "thread_id": "wf/t1"}])
    assert pr_later.end_commit(root, "wf", "wf/t1") == ""  # no recorded pull request: the no_commit inputs


def test_aln_ac1_read_still_counts_the_files_of_a_run_over_the_pr_run_files_fixtures(repo: Path) -> None:
    from .test_outcome_escape_finding import process
    from .test_pr_later import REPO, commit, pr_host, rows
    from .test_pr_run_files import FILE, run_that_commits

    run_that_commits(repo, "W-9", tool=True)
    root = state_root_path(repo)
    (seg,) = rows(root, "run_segment")
    end = seg["pull_request"]["commit"]
    assert pr_later.start_commit(root, "demo", "W-9")
    assert pr_later.end_commit(root, "demo", "demo/W-9") == end
    host = pr_host()
    host.pulls.append({"repo": REPO, "number": 7, "state": "open", "draft": True})
    host.commits[(REPO, 7)] = [commit(end, []), commit("bbbbbbb2", [FILE])]
    process(root, host)
    (later,) = rows(root)
    assert later["entry"]["files"] == 1 and later["entry"]["commits"] == 1


def test_aln_ac1_wrote_still_reads_the_files_a_run_wrote(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    (repo / "k.txt").write_text("k\n")
    base = _commit(repo)
    (repo / "k.txt").write_text("k\nm\n")
    (repo / "n.txt").write_text("n\n")
    end = _commit(repo)
    root = repo / ".tempergraph"
    _runlog(root, "wf", "t1", [{"kind": "workspace", "base_commit": base}])
    assert pr_later._wrote(root, "wf", "t1", end) == {"k.txt", "n.txt"}
    assert pr_later._wrote(root, "wf", "t1", "") == set()
    assert pr_later._wrote(root, "wf", "t2", end) == set()
