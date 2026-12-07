"""`GitFacts.own_base`: the commit a run's own change is measured from after its base branch was merged
(WSP-B23, WSP-B24, WSP-AC30 to WSP-AC34)."""

from __future__ import annotations

import io
import json
import subprocess
from pathlib import Path

import pytest

from tempergraph import git as gitmod
from tempergraph.contracts import CallableRef, CheckFinding, CheckResult, Criterion, GateSpec
from tempergraph.run import selfcheck
from tempergraph.run.check_worker import _context_from, context_doc
from tempergraph.run.checks import CheckContext, GitFacts, git_facts


def _git(cwd: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


def _commit(cwd: Path, name: str, text: str | None = None) -> str:
    (cwd / name).write_text(text if text is not None else name + "\n")
    _git(cwd, "add", name)
    _git(cwd, "commit", "-q", "-m", name)
    return _git(cwd, "rev-parse", "HEAD")


def _run_branch(repo: Path, tmp_path: Path) -> tuple[Path, str]:
    base = _git(repo, "rev-parse", "HEAD")
    work = tmp_path / "work"
    _git(repo, "worktree", "add", "-q", "-b", "tg/run", str(work), base)
    return work, base


def _merge(work: Path) -> None:
    _git(work, "merge", "-q", "--no-ff", "-m", "merge main", "main")


def _merged(repo: Path, tmp_path: Path) -> tuple[Path, str, str]:
    """A run that committed 2 files, a base branch that committed 3 others, merged; returns work, start, base head."""
    work, base = _run_branch(repo, tmp_path)
    _commit(work, "r1.txt")
    _commit(work, "r2.txt")
    for n in ("b1.txt", "b2.txt", "b3.txt"):
        moved = _commit(repo, n)
    _merge(work)
    return work, base, moved


def own_base_check(ctx: CheckContext) -> CheckResult:
    """A check that reports the own base and the changed paths it was given."""
    g = ctx.git
    text = "none" if g is None else f"own_base={g.own_base};paths={','.join(sorted(g.changed_paths))}"
    return CheckResult(result="PASS", evidence=text,
                       findings=[CheckFinding(status="pass", criterion="c1", place="-", message=text)])


def test_wsp_ac30_ac31_ac33_a_merged_run_is_measured_from_the_merged_commit(repo: Path, tmp_path: Path) -> None:
    # WSP-AC30, WSP-AC31, WSP-AC33, AC 1
    work, base, moved = _merged(repo, tmp_path)
    facts = git_facts(work, base, "main")
    assert facts is not None
    assert facts.own_base == moved != base
    assert sorted(facts.changed_paths) == ["r1.txt", "r2.txt"]
    assert gitmod.own_base(work, base, "main") == moved


def test_aln_ac17_own_base_takes_the_end_commit_as_head(repo: Path, tmp_path: Path) -> None:
    # ALN-AC17: the repository's own HEAD need not be the run's branch
    work, base, moved = _merged(repo, tmp_path)
    end = _git(work, "rev-parse", "HEAD")
    assert _git(repo, "rev-parse", "HEAD") != end
    assert gitmod.own_base(repo, base, "main", head=end) == moved
    assert gitmod.own_base(repo, base, "main") == base  # HEAD is not the run's branch, the start commit stays


def test_wsp_ac32_the_start_commit_is_the_own_base_when_nothing_was_merged(repo: Path, tmp_path: Path) -> None:
    # WSP-AC32, AC 2
    work, base = _run_branch(repo, tmp_path)
    _commit(work, "r1.txt")
    _commit(repo, "b1.txt")  # the base branch moved, nothing merged
    plain = git_facts(work, base, "main")
    assert plain is not None and plain.own_base == base
    assert list(plain.changed_paths) == gitmod.changed_paths(work, base) == ["r1.txt"]


def test_wsp_ac32_the_start_commit_is_the_own_base_with_no_usable_base_branch(repo: Path, tmp_path: Path) -> None:
    # WSP-AC32, AC 2
    work, base, _ = _merged(repo, tmp_path)
    expected = gitmod.changed_paths(work, base)
    for name in ("", "no-such-branch", "--output=x"):
        facts = git_facts(work, base, name)
        assert facts is not None and facts.own_base == base, name
        assert list(facts.changed_paths) == expected, name
    unset = git_facts(work, base)
    assert unset is not None and unset.own_base == base
    nobase = git_facts(work, "", "main")
    assert nobase is not None and nobase.own_base == ""


def test_wsp_ac32_a_start_commit_that_is_not_an_ancestor_of_the_merge_base(repo: Path, tmp_path: Path) -> None:
    # WSP-AC32, AC 2
    work, _base, _moved = _merged(repo, tmp_path)
    tip = _commit(work, "late.txt")  # after the merge: on the run's branch only
    facts = git_facts(work, tip, "main")
    assert facts is not None and facts.own_base == tip
    assert list(facts.changed_paths) == gitmod.changed_paths(work, tip)


def test_wsp_ac35_a_base_branch_that_holds_the_runs_work_is_not_the_own_base(repo: Path, tmp_path: Path) -> None:
    # WSP-AC35: the measure never leaves out a commit of the run
    work, base = _run_branch(repo, tmp_path)
    _commit(work, "r1.txt")
    _git(repo, "merge", "-q", "--no-ff", "-m", "merge the run", "tg/run")  # the base branch takes the run's work
    held = git_facts(work, base, "main")
    assert held is not None and held.own_base == base and "r1.txt" in held.changed_paths
    _commit(repo, "b1.txt")
    _commit(work, "r2.txt")
    _merge(work)  # the merge base is now a commit that holds r1.txt
    facts = git_facts(work, base, "main")
    assert facts is not None and facts.own_base == base
    assert {"r1.txt", "r2.txt"} <= set(facts.changed_paths)


def test_wsp_ac35_a_base_branch_moved_to_the_runs_head_is_not_the_own_base(repo: Path, tmp_path: Path) -> None:
    # WSP-AC35
    work, base = _run_branch(repo, tmp_path)
    _commit(work, "r1.txt")
    _git(repo, "checkout", "-q", "--detach")
    _git(repo, "branch", "-f", "main", "tg/run")
    facts = git_facts(work, base, "main")
    assert facts is not None and facts.own_base == base and "r1.txt" in facts.changed_paths


def test_wsp_ac35_a_rebased_run_is_measured_from_its_start_commit(repo: Path, tmp_path: Path) -> None:
    # WSP-AC35: after a rebase the run's line passes through the base branch's commits
    work, base = _run_branch(repo, tmp_path)
    _commit(work, "r1.txt")
    _commit(repo, "b1.txt")
    _git(work, "rebase", "-q", "main")
    facts = git_facts(work, base, "main")
    assert facts is not None and facts.own_base == base and "r1.txt" in facts.changed_paths


def test_wsp_ac35_a_second_merge_moves_the_own_base_to_the_head_merged_last(repo: Path, tmp_path: Path) -> None:
    # WSP-AC35
    work, base, _first = _merged(repo, tmp_path)
    second = _commit(repo, "b4.txt")
    _commit(work, "r3.txt")
    _merge(work)
    facts = git_facts(work, base, "main")
    assert facts is not None and facts.own_base == second
    assert sorted(facts.changed_paths) == ["r1.txt", "r2.txt", "r3.txt"]


def test_wsp_ac32_a_merge_base_git_cannot_compute_gives_the_start_commit(
        repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # WSP-AC32, AC 2
    work, base, _ = _merged(repo, tmp_path)
    real = gitmod.git

    def failing(args: list[str], cwd: Path, **kw: object) -> str:
        if args and args[0] == "merge-base":
            raise gitmod.GitError("git merge-base exited 128")
        return real(args, cwd, **kw)  # type: ignore[arg-type]

    monkeypatch.setattr(gitmod, "git", failing)
    assert gitmod.own_base(work, base, "main") == base
    facts = git_facts(work, base, "main")
    assert facts is not None and facts.own_base == base


def test_wsp_ac32_outside_git_a_check_has_no_git_facts(tmp_path: Path) -> None:
    # WSP-AC32, WSP-B17, AC 2
    plain = tmp_path / "plain"
    plain.mkdir()
    assert git_facts(plain, "abc", "main") is None


def test_wsp_ac34_a_file_both_changed_counts_only_when_it_differs_from_the_own_base(
        repo: Path, tmp_path: Path) -> None:
    # WSP-AC34, AC 3
    body = "".join(f"line {i}\n" for i in range(1, 11))
    _commit(repo, "same.txt", body)
    _commit(repo, "both.txt", body)
    work, base = _run_branch(repo, tmp_path)
    _commit(work, "same.txt", body.replace("line 1\n", "run\n"))
    _commit(work, "both.txt", body.replace("line 1\n", "run\n"))
    _commit(repo, "other.txt")  # so the base's commit of the same edit is not the run's commit under another name
    _commit(repo, "same.txt", body.replace("line 1\n", "run\n"))  # the base made the same edit
    _commit(repo, "both.txt", body.replace("line 10\n", "base\n"))  # a different hunk
    _merge(work)
    (work / "dirty.txt").write_text("uncommitted\n")
    (work / "r-untracked.txt").write_text("new\n")
    _git(work, "add", "dirty.txt")
    facts = git_facts(work, base, "main")
    assert facts is not None
    paths = set(facts.changed_paths)
    assert "same.txt" not in paths  # equals the own base
    assert "both.txt" in paths  # differs from it
    assert {"dirty.txt", "r-untracked.txt"} <= paths
    assert facts.base == base and facts.base_head == _git(repo, "rev-parse", "main")
    assert facts.commits_since_base == ()


def test_wsp_ac34_base_base_head_and_commits_keep_their_values_with_no_merge(repo: Path, tmp_path: Path) -> None:
    # WSP-AC34, AC 3
    work, base = _run_branch(repo, tmp_path)
    moved = _commit(repo, "b1.txt")
    facts = git_facts(work, base, "main")
    assert facts is not None
    assert (facts.base, facts.base_head, facts.commits_since_base) == (base, moved, ())


def test_ac5_the_check_worker_document_carries_own_base_and_changed_paths(repo: Path, tmp_path: Path) -> None:
    # AC 5, WSP-AC30, WSP-AC33
    work, base, moved = _merged(repo, tmp_path)
    facts = git_facts(work, base, "main")
    assert facts is not None
    gate = GateSpec(criteria=(Criterion(text="-"),), check=CallableRef(module=__name__, qualname="own_base_check"))
    ctx = CheckContext(unit="u", workdir=work, request={}, git=facts)
    doc = context_doc(gate, ctx)
    assert doc["context"]["git"]["own_base"] == moved
    back = _context_from(json.loads(json.dumps(doc)))
    assert back.git is not None
    assert back.git.own_base == moved and back.git.changed_paths == facts.changed_paths
    old = json.loads(json.dumps(doc))
    del old["context"]["git"]["own_base"]
    assert _context_from(old).git.own_base == ""  # type: ignore[union-attr]


def test_ac5_the_preview_reads_the_same_own_base_and_changed_paths(repo: Path, tmp_path: Path) -> None:
    # AC 5, WSP-AC30, WSP-AC33
    work, base, moved = _merged(repo, tmp_path)
    gate = GateSpec(criteria=(Criterion(text="-"),), check=CallableRef(module=__name__, qualname="own_base_check"))
    state_root = tmp_path / "state"
    ctx = CheckContext(unit="u", workdir=work, request={}, git=GitFacts(base=base))
    ticket = selfcheck.issue(state_root, gate, ctx, thread="t", limit=3, base_branch="main")
    out = io.StringIO()
    assert selfcheck.run(state_root, ticket, out) == 0
    held = git_facts(work, base, "main")
    assert held is not None
    assert f"own_base={moved};paths={','.join(sorted(held.changed_paths))}" in out.getvalue()
    assert "paths=r1.txt,r2.txt" in out.getvalue()
