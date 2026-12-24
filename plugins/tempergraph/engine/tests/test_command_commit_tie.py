"""A stored command run is tied to the commits its command reads (CRR-B12 to CRR-B17, CRR-AC10 to CRR-AC18)."""

from __future__ import annotations

import json
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest

from tempergraph import git as gitmod
from tempergraph.run.checks import CheckContext, GitFacts, reuse_key, run_alone
from tempergraph.run.commands import CommandRun, ResolvedCommand

from .test_outside_calls import COMMAND, FAKE
from .test_outside_calls import Repo as SourceRepo
from .test_outside_calls import repo as source_repo  # noqa: F401

PREFIX = "python3 count.py"
DECLARATION = "tempergraph.commands.json"


def g(root: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=root, check=True, capture_output=True, text=True).stdout.strip()


@dataclass
class Scratch:
    root: Path
    tmp: Path
    counter: Path
    store: Path

    def starts(self) -> int:
        return len(self.counter.read_text().splitlines()) if self.counter.exists() else 0

    def commit(self, message: str = "c") -> str:
        g(self.root, "add", "-A")
        g(self.root, "commit", "--allow-empty", "-q", "-m", message)
        return g(self.root, "rev-parse", "HEAD")

    def other_commit(self) -> str:
        """A new commit of `HEAD`'s tree that moves no ref."""
        return g(self.root, "commit-tree", "HEAD^{tree}", "-p", "HEAD", "-m", f"o{time.monotonic_ns()}")

    def move(self, ref: str) -> None:
        if ref == "HEAD":
            self.commit()
        else:
            g(self.root, "update-ref", ref, self.other_commit())

    def declare(self, doc: Any) -> None:
        (self.root / DECLARATION).write_text(doc if isinstance(doc, str) else json.dumps(doc))

    def ctx(self, base: str = "", **kw: Any) -> CheckContext:
        return CheckContext(unit="u", workdir=self.root, request={}, out_dir=self.tmp / "out", allow=(PREFIX,),
                            git=GitFacts(base=base), reuse_store=self.store, base_dir=self.tmp / "bases",
                            deadline_at=time.monotonic() + 120, **kw)

    def run(self, *words: str, base: str = "", cwd: str | None = None, **kw: Any) -> CommandRun:
        ctx = self.ctx(base)
        got = ctx.run(cmd(*words, cwd=cwd), reuse=True, **kw)
        ctx.cleanup()
        return got


def cmd(*words: str, cwd: str | None = None) -> ResolvedCommand:
    return ResolvedCommand(argv=("python3", "count.py", *words), prefix=PREFIX, cwd=cwd)


@pytest.fixture
def scratch(repo: Path, tmp_path: Path) -> Scratch:
    counter = tmp_path / "counter"
    body = f"with open({str(counter)!r}, 'a') as fh:\n    fh.write('x\\n')\n"
    (repo / "docs").mkdir()
    (repo / "docs" / "a.txt").write_text("a\n")
    (repo / "sub").mkdir()
    (repo / "sub" / "count.py").write_text(body)
    (repo / "count.py").write_text(body)
    s = Scratch(repo, tmp_path, counter, tmp_path / "runs.jsonl")
    s.commit("base")
    g(repo, "branch", "feat")
    g(repo, "branch", "other")
    g(repo, "tag", "v1")
    g(repo, "update-ref", "refs/remotes/origin/feat", "HEAD")
    return s


def assert_starts_again(s: Scratch, ref: str, *words: str, **kw: Any) -> None:
    before = s.starts()
    s.run(*words, **kw)
    assert s.run(*words, **kw).reused and s.starts() == before + 1
    s.move(ref)
    got = s.run(*words, **kw)
    assert not got.reused and s.starts() == before + 2


@pytest.mark.parametrize(("word", "ref"), [
    ("HEAD", "HEAD"), ("@", "HEAD"), ("feat", "refs/heads/feat"), ("v1", "refs/tags/v1"),
    ("origin/feat", "refs/remotes/origin/feat"), ("HEAD:docs/a.txt", "HEAD"), ("^feat", "refs/heads/feat"),
    ("--base=feat", "refs/heads/feat"), ("feat^!", "refs/heads/feat"), ("feat^@", "refs/heads/feat"),
    ("feat^-", "refs/heads/feat"), ("feat^{commit}", "refs/heads/feat"), ("feat^{tree}", "refs/heads/feat"),
])
def test_crr_ac10_a_word_that_names_a_commit_starts_the_command_again_when_it_moves(
        scratch: Scratch, word: str, ref: str) -> None:
    # CRR-AC10, AC 1, AC 7
    assert_starts_again(scratch, ref, word)


def test_crr_ac10_a_word_that_is_also_a_branch_name_is_tied_to_that_branch_only(scratch: Scratch) -> None:
    # CRR-AC10, AC 1: a branch named like the folder `docs` ties the command to it, and no other commit
    g(scratch.root, "branch", "docs")
    scratch.run("docs")
    scratch.commit()
    assert scratch.run("docs").reused and scratch.starts() == 1
    scratch.move("refs/heads/docs")
    assert not scratch.run("docs").reused and scratch.starts() == 2


@pytest.mark.parametrize("words", [("docs/a.txt",), ("docs",), ("TREE",), ("COMMIT",), ("./...",), ("nothing",)])
def test_crr_ac10_a_word_that_names_no_moving_commit_stays_reused_across_a_commit(
        scratch: Scratch, words: tuple[str, ...]) -> None:
    # CRR-AC10, CRR-AC11, AC 1
    ids = {"TREE": g(scratch.root, "rev-parse", "HEAD^{tree}"), "COMMIT": g(scratch.root, "rev-parse", "HEAD")}
    words = tuple(ids.get(w, w) for w in words)
    (scratch.root / "docs" / "new.txt").write_text("new\n")
    scratch.run(*words)
    scratch.commit()
    assert scratch.run(*words).reused and scratch.starts() == 1


@pytest.mark.parametrize(("word", "ref"), [
    ("feat..other", "refs/heads/feat"), ("feat..other", "refs/heads/other"), ("feat...other", "refs/heads/feat"),
    ("feat...other", "refs/heads/other"), ("feat..", "HEAD"), ("..other", "HEAD"),
])
def test_crr_ac11_a_range_starts_the_command_again_when_an_end_moves(
        scratch: Scratch, word: str, ref: str) -> None:
    # CRR-AC11, AC 1, AC 7
    assert_starts_again(scratch, ref, word)


def test_crr_ac12_a_declared_prefix_is_tied_to_head_also_after_a_cd(scratch: Scratch) -> None:
    # CRR-AC12, AC 2, AC 7
    scratch.declare({"schema_version": 1, "history_commands": [PREFIX]})
    scratch.commit()
    assert_starts_again(scratch, "HEAD")
    assert_starts_again(scratch, "HEAD", cwd="sub")


def test_crr_ac12_a_prefix_the_base_commit_alone_lists_is_tied(scratch: Scratch) -> None:
    # CRR-AC12, AC 2
    scratch.declare({"schema_version": 1, "history_commands": [PREFIX]})
    base = scratch.commit()
    scratch.declare({"schema_version": 1})
    scratch.commit()
    assert_starts_again(scratch, "HEAD", base=base)


def test_crr_ac15_a_base_copy_git_cannot_read_answers_no_call(scratch: Scratch) -> None:
    # CRR-AC15, AC 1: the base commit's copy of the declaration is over the size the engine reads
    scratch.declare({"schema_version": 1, "history_commands": [PREFIX], "pad": "x" * 1_100_000})
    base = scratch.commit()
    scratch.declare({"schema_version": 1})
    scratch.commit()
    scratch.run("docs/a.txt", base=base)
    assert not scratch.run("docs/a.txt", base=base).reused and scratch.starts() == 2


def test_crr_ac12_the_base_copy_is_read_once_for_all_calls_of_a_context(
        scratch: Scratch, monkeypatch: pytest.MonkeyPatch) -> None:
    # CRR-AC12, AC 2: a check with many commands asks git for the base commit's copy once
    base = scratch.commit()
    reads: list[str] = []
    real = gitmod.file_at_commit
    monkeypatch.setattr(gitmod, "file_at_commit", lambda *a, **k: reads.append(a[2]) or real(*a, **k))
    ctx = scratch.ctx(base)
    for word in ("a", "b", "c"):
        ctx.run(cmd(word), reuse=True)
    ctx.cleanup()
    assert reads == [DECLARATION]


@pytest.mark.parametrize("doc", [
    "not json", {"schema_version": 2, "history_commands": [PREFIX]},
    {"schema_version": 1, "history_commands": [f"{PREFIX} /x"]},
])
def test_crr_ac12_a_declaration_the_engine_cannot_use_ties_nothing(scratch: Scratch, doc: Any) -> None:
    # CRR-AC12, AC 2
    scratch.declare(doc)
    scratch.commit()
    scratch.run("/x")
    scratch.commit()
    assert scratch.run("/x").reused and scratch.starts() == 1
    scratch.declare({"schema_version": 1, "history_commands": [PREFIX]})
    scratch.commit()
    assert_starts_again(scratch, "HEAD", "/x")


@pytest.mark.parametrize("words", [("--oneline",), ("-rHEAD",), ("--refs=HEAD,feat",), ("--baseHEAD",), ("$REF",)])
def test_crr_ac13_history_that_nothing_names_stays_out_of_the_key(
        scratch: Scratch, words: tuple[str, ...]) -> None:
    # CRR-AC13, AC 2
    (scratch.root / "docs" / "new.txt").write_text("new\n")
    scratch.run(*words)
    scratch.commit()
    assert scratch.run(*words).reused and scratch.starts() == 1


def test_crr_ac13_a_declared_command_is_reused_after_a_ref_it_does_not_name_moves(scratch: Scratch) -> None:
    # CRR-AC13, AC 2
    scratch.declare({"schema_version": 1, "history_commands": [PREFIX]})
    scratch.commit()
    scratch.run()
    scratch.move("refs/heads/other")
    assert scratch.run().reused and scratch.starts() == 1


@pytest.mark.parametrize("declared", [False, True])
def test_crr_ac18_a_row_whose_key_holds_no_commit_is_not_returned_for_a_tied_command(
        scratch: Scratch, declared: bool) -> None:
    # CRR-AC18, AC 5, AC 7
    words = () if declared else ("HEAD",)
    if declared:
        scratch.declare({"schema_version": 1, "history_commands": [PREFIX]})
    old = CommandRun(argv=cmd(*words).argv, exit_code=0, finished=True, outcome="finished", prefix=PREFIX)
    row = {"key": reuse_key(cmd(*words), scratch.root), "at_base": False, "run": old.to_json(), "unit": "u"}
    scratch.store.write_text(json.dumps(row) + "\n")
    assert not scratch.run(*words).reused and scratch.starts() == 1


def test_crr_ac1_a_file_reading_command_is_reused_beside_a_head_command_that_starts_again(
        scratch: Scratch) -> None:
    # CRR-AC1, AC 4, AC 7, AC 8
    (scratch.root / "docs" / "new.txt").write_text("new\n")
    scratch.run("docs/a.txt")
    scratch.run("HEAD")
    scratch.commit()
    assert scratch.run("docs/a.txt").reused
    assert not scratch.run("HEAD").reused and scratch.starts() == 3


@pytest.mark.parametrize("overlay", [(), ("docs/a.txt",)])
def test_crr_ac14_cro_ac5_a_run_at_the_base_is_tied_to_what_the_base_checkout_reads(
        scratch: Scratch, overlay: tuple[str, ...]) -> None:
    # CRR-AC14, CRO-AC5, AC 1
    base = g(scratch.root, "rev-parse", "HEAD")

    def at_base(word: str) -> CommandRun:
        ctx = scratch.ctx(base)
        got = ctx.run(cmd(word), reuse=True, at_base=True, overlay=list(overlay))
        if got.reused:  # a lookup leaves no checkout behind
            assert not (scratch.tmp / "bases").exists() or not list((scratch.tmp / "bases").iterdir())
        ctx.cleanup()
        return got

    assert at_base("HEAD").finished
    scratch.commit()
    assert at_base("HEAD").reused and scratch.starts() == 1
    assert at_base("origin/feat").finished
    assert at_base("origin/feat").reused and scratch.starts() == 2
    scratch.move("refs/heads/feat")
    assert not at_base("origin/feat").reused and scratch.starts() == 3


def test_crr_ac14_a_branch_moved_between_two_runs_at_the_base_of_one_check_is_read_by_the_second(
        scratch: Scratch) -> None:
    # CRR-AC14, AC 1
    (scratch.root / "count.py").write_text(
        "import subprocess, sys\nsubprocess.run(['git', 'rev-parse', sys.argv[1]])\n")
    base = scratch.commit()
    ctx = scratch.ctx(base)
    first = ctx.run(cmd("origin/feat"), reuse=True, at_base=True)
    scratch.move("refs/heads/feat")
    second = ctx.run(cmd("origin/feat"), reuse=True, at_base=True)
    ctx.cleanup()
    moved = g(scratch.root, "rev-parse", "feat")
    assert not second.reused and moved in second.tail and moved not in first.tail
    later = scratch.run("origin/feat", base=base, at_base=True)
    assert later.reused and moved in later.tail


def break_git(monkeypatch: pytest.MonkeyPatch) -> None:
    real = gitmod.git

    def failing(args: list[str], cwd: Path, **kw: Any) -> str:
        if args[0] == "cat-file":
            raise gitmod.GitError("git cat-file: broken")
        return real(args, cwd, **kw)

    monkeypatch.setattr(gitmod, "git", failing)


@pytest.mark.parametrize("word", ["HEAD", "docs/a.txt"])  # the second: its stored run holds no commit
def test_crr_ac15_nothing_stored_or_run_alone_answers_while_git_cannot_say(
        scratch: Scratch, monkeypatch: pytest.MonkeyPatch, word: str) -> None:
    # CRR-AC15, AC 1
    held = scratch.run(word)
    with monkeypatch.context() as broken:
        break_git(broken)
        ctx = scratch.ctx(alone=[held])
        got = ctx.run(cmd(word), reuse=True)
        assert not got.reused and scratch.starts() == 2


@pytest.mark.parametrize("word", ["HEAD", "docs/a.txt"])
def test_crr_ac15_the_run_of_a_call_git_could_not_answer_is_not_returned_later(
        scratch: Scratch, monkeypatch: pytest.MonkeyPatch, word: str) -> None:
    # CRR-AC15, AC 1
    with monkeypatch.context() as broken:
        break_git(broken)
        assert scratch.run(word).finished
    assert not scratch.run(word).reused and scratch.starts() == 2


def test_crr_ac15_outside_git_a_head_command_is_reused(tmp_path: Path) -> None:
    # CRR-AC15, AC 1
    root = tmp_path / "plain"
    root.mkdir()
    counter = tmp_path / "counter"
    (root / "count.py").write_text(f"open({str(counter)!r}, 'a').write('x\\n')\n")
    s = Scratch(root, tmp_path, counter, tmp_path / "runs.jsonl")
    s.run("HEAD")
    assert s.run("HEAD").reused and s.starts() == 1


def test_kil_ac7_a_run_alone_of_a_head_command_answers_only_while_head_stands(
        scratch: Scratch, tmp_path: Path) -> None:
    # KIL-AC7, AC 1
    killed = CommandRun(argv=cmd("HEAD").argv, timed_out=True, outcome="killed", prefix=PREFIX).to_json()
    got = run_alone(scratch.ctx(), killed, tmp_path / "alone" / "1.out", 20)
    assert got is not None and got.finished and scratch.starts() == 1
    assert scratch.ctx(alone=[got]).run(cmd("HEAD")).reused and scratch.starts() == 1
    scratch.commit()
    assert not scratch.ctx(alone=[got]).run(cmd("HEAD")).reused and scratch.starts() == 2


def test_kil_ac7_a_run_alone_at_the_base_on_refs_that_have_since_moved_answers_no_call(
        scratch: Scratch, tmp_path: Path) -> None:
    # KIL-AC7, AC 1: the context's checkout is older than the branch's move
    base = g(scratch.root, "rev-parse", "HEAD")
    ctx = scratch.ctx(base)
    ctx.run(cmd("docs/a.txt"), at_base=True)
    scratch.move("refs/heads/feat")
    killed = CommandRun(argv=cmd("origin/feat").argv, timed_out=True, outcome="killed", prefix=PREFIX,
                        at_base=True).to_json()
    got = run_alone(ctx, killed, tmp_path / "alone" / "1.out", 20)
    ctx.cleanup()
    assert got is not None and got.finished
    later = scratch.ctx(base, alone=[got])
    assert not later.run(cmd("origin/feat"), at_base=True).reused and scratch.starts() == 3
    later.cleanup()


MOVING_FAKE = FAKE.replace('if mode.get("sleep"):', '''if mode.get("move"):
    import subprocess
    subprocess.run(["git", "-C", mode["move"][0], "update-ref", "refs/heads/feat", mode["move"][1]], check=True)
if mode.get("sleep"):''')
NAMED = f"{COMMAND} feat"


def branch_source(r: SourceRepo) -> str:
    """The fake source, able to move the branch `feat`; returns another commit for it to move to."""
    r.commit({"fake.py": MOVING_FAKE}, "a source that moves")
    g(r.root, "branch", "feat")
    return g(r.root, "commit-tree", "HEAD^{tree}", "-p", "HEAD", "-m", "elsewhere")


def test_ocr_ac14_a_branch_that_moves_while_the_source_works_is_not_answered(
        source_repo: SourceRepo) -> None:  # noqa: F811
    # OCR-AC14, AC 6
    other = branch_source(source_repo)
    source_repo.mode(move=[str(source_repo.root), other])
    run = source_repo.ctx().run(NAMED, reuse=True)
    assert run.outside_result == "changed while asked" and source_repo.machine_runs() == 1


def test_ocr_ac14_a_stored_answer_is_not_returned_after_the_branch_moved(
        source_repo: SourceRepo) -> None:  # noqa: F811
    # OCR-AC14, OCR-AC8, AC 6
    other = branch_source(source_repo)
    source_repo.ctx(unit="one").run(NAMED, reuse=True)
    again = source_repo.ctx(unit="two").run(NAMED, reuse=True)
    assert again.reused and again.source == "elsewhere" and source_repo.starts() == 1
    g(source_repo.root, "update-ref", "refs/heads/feat", other)
    source_repo.ctx(unit="three").run(NAMED, reuse=True)
    assert source_repo.starts() == 2 and source_repo.machine_runs() == 0


def test_ocr_ac8_a_tied_answer_with_a_listed_exit_code_is_not_stored(source_repo: SourceRepo) -> None:  # noqa: F811
    # OCR-AC8, AC 6
    branch_source(source_repo)
    codes = {COMMAND: (1,)}
    first = source_repo.ctx(unit="one", no_reuse_exit_codes=codes).run(NAMED, reuse=True)
    second = source_repo.ctx(unit="two", no_reuse_exit_codes=codes).run(NAMED, reuse=True)
    assert first.outside_result == second.outside_result == "answered" and first.exit_code == 1
    assert source_repo.starts() == 2 and source_repo.machine_runs() == 0
