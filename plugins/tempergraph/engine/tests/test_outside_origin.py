"""The origin of an outside source is the base commit (OSO-B1 to OSO-B6): the reader of a file at a commit and the module
that decides a call's origin, on a fixture git repository."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

import pytest

from tempergraph import git as gitmod
from tempergraph.run import outside
from tempergraph.run.commands import CommandRefusal, ResolvedCommand, outside_source_from_text
from tempergraph.run.outside_origin import origin

ARGV = ("make", "test")


def _git(root: Path, *args: str) -> str:
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *args], cwd=root, check=True,
                          capture_output=True, text=True).stdout.strip()


def _entry(**kw: Any) -> dict[str, Any]:
    return {"prefix": "make test", "command": "python3 fake.py", "name": "elsewhere", "bound_s": 600, **kw}


def _declare(root: Path, entries: list[dict[str, Any]]) -> None:
    (root / "tempergraph.commands.json").write_text(
        json.dumps({"schema_version": 1, "outside_sources": entries}), encoding="utf-8")


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    root.mkdir()
    _git(root, "init", "-q")
    _declare(root, [_entry()])
    (root / "fake.py").write_text("print(1)\n", encoding="utf-8")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "base")
    return root


def _head(root: Path) -> str:
    return _git(root, "rev-parse", "HEAD")


def _commit(root: Path, message: str = "later") -> None:
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", message)


def test_file_at_commit_reads_bytes_nothing_for_absent_and_raises_otherwise(repo: Path) -> None:
    base = _head(repo)
    assert gitmod.file_at_commit(repo, base, "fake.py") == b"print(1)\n"
    assert gitmod.file_at_commit(repo, base, "missing.py") is None
    assert gitmod.file_at_commit(repo, base, "tempergraph.commands.json") is not None
    with pytest.raises(gitmod.GitError):
        gitmod.file_at_commit(repo, "0" * 40, "fake.py")
    with pytest.raises(gitmod.GitError):
        gitmod.file_at_commit(repo, "--output=x", "fake.py")
    with pytest.raises(gitmod.GitError):
        gitmod.file_at_commit(repo, base, "fake.py", limit=3)


def test_file_at_commit_gives_none_for_a_link_and_a_folder(repo: Path) -> None:
    (repo / "sub").mkdir()
    (repo / "sub" / "a.txt").write_text("a", encoding="utf-8")
    (repo / "link.py").symlink_to("fake.py")
    _commit(repo)
    head = _head(repo)
    assert gitmod.file_at_commit(repo, head, "link.py") is None
    assert gitmod.file_at_commit(repo, head, "sub") is None
    assert gitmod.file_at_commit(repo, head, "sub/a.txt") == b"a"


def test_the_text_parser_picks_the_longest_prefix() -> None:
    text = json.dumps({"schema_version": 1, "outside_sources": [_entry(), _entry(prefix="make test unit", name="n")]})
    got = outside_source_from_text(text, ("make", "test", "unit"))
    assert got is not None and got.name == "n"
    assert outside_source_from_text("nope", ARGV) is None
    assert outside_source_from_text(text.replace('"schema_version": 1', '"schema_version": 2'), ARGV) is None


def test_oso_b1_the_base_entry_is_taken_not_the_workspace(repo: Path) -> None:  # OSO-B1
    base = _head(repo)
    _declare(repo, [_entry(bound_s=5, name="other")])
    _commit(repo)
    got = origin(repo, base, ARGV, (), None)
    assert got.source is not None and got.source.name == "elsewhere" and got.source.bound_s == 600
    assert got.word == "" and got.declaration_differs is True


def test_oso_b1_no_declaration_at_the_base_is_no_source(repo: Path) -> None:  # OSO-B1
    (repo / "tempergraph.commands.json").unlink()
    _commit(repo)
    base = _head(repo)
    _declare(repo, [_entry()])
    _commit(repo)
    got = origin(repo, base, ARGV, (), None)
    assert got.source is None and got.word == "" and got.declaration_differs is True


def test_oso_ac3_equal_entries_and_another_prefix_carry_no_mark(repo: Path) -> None:  # OSO-AC3 (OSO-B3)
    base = _head(repo)
    assert origin(repo, base, ARGV, (), None).declaration_differs is False
    _declare(repo, [_entry(), _entry(prefix="make lint", name="lint")])
    got = origin(repo, base, ARGV, (), None)
    assert got.declaration_differs is False and got.source is not None


@pytest.mark.parametrize("base", ["", "0" * 40, "not-a-commit"])
def test_oso_b2_no_base_commit_when_the_workspace_declares(repo: Path, base: str) -> None:  # OSO-B2
    got = origin(repo, base, ARGV, (), None)
    assert got.source is None and got.word == "no base commit"
    assert got.declared is not None and got.declared.name == "elsewhere"
    quiet = origin(repo, base, ("make", "other"), (), None)
    assert quiet.word == "" and quiet.declared is None and quiet.source is None


def test_oso_ac4_a_program_starts_only_unchanged(repo: Path) -> None:  # OSO-AC4 (OSO-B4)
    base = _head(repo)
    assert origin(repo, base, ARGV, (), None).word == ""
    (repo / "fake.py").write_text("print(2)\n", encoding="utf-8")  # changed, not committed
    got = origin(repo, base, ARGV, (), None)
    assert got.word == "source program changed" and got.source is None
    _commit(repo)  # changed and committed
    assert origin(repo, base, ARGV, (), None).word == "source program changed"
    (repo / "fake.py").unlink()  # deleted
    assert origin(repo, base, ARGV, (), None).word == "source program changed"


def test_oso_ac4_a_program_that_is_a_link_in_the_workspace_reads_as_changed(repo: Path, tmp_path: Path) -> None:
    base = _head(repo)
    (repo / "fake.py").unlink()
    (repo / "fake.py").symlink_to(tmp_path / "elsewhere.py")
    (tmp_path / "elsewhere.py").write_text("print(1)\n", encoding="utf-8")
    assert origin(repo, base, ARGV, (), None).word == "source program changed"


def test_oso_ac5_an_absolute_program_under_a_named_folder_is_admitted(repo: Path, tmp_path: Path) -> None:  # OSO-AC5
    outside_dir = tmp_path / "opt"
    outside_dir.mkdir()
    prog = outside_dir / "ask-source"
    prog.write_text("#!/bin/sh\n", encoding="utf-8")
    _declare(repo, [_entry(command=str(prog))])
    _commit(repo)
    base = _head(repo)

    def resolved(folders: tuple[str, ...], main: Path | None = None) -> Any:
        got = origin(repo, base, ARGV, folders, main)
        assert got.source is not None and got.word == ""
        return got.resolve(got.source.command)

    ok = resolved((str(outside_dir),))
    assert isinstance(ok, ResolvedCommand) and ok.argv == (str(prog),)
    assert isinstance(resolved(()), CommandRefusal)
    assert isinstance(resolved((str(tmp_path / "other"),)), CommandRefusal)
    assert isinstance(resolved((str(outside_dir),), outside_dir), CommandRefusal)  # inside the main checkout


def test_oso_ac5_links_into_the_workspace_are_refused(repo: Path, tmp_path: Path) -> None:  # OSO-AC5
    folder = tmp_path / "opt"
    folder.mkdir()
    (folder / "ask").symlink_to(repo / "fake.py")
    _declare(repo, [_entry(command=str(folder / "ask"))])
    _commit(repo)
    got = origin(repo, _head(repo), ARGV, (str(folder),), None)
    assert got.source is not None
    assert isinstance(got.resolve(got.source.command), CommandRefusal)


def test_oso_ac5_a_command_naming_no_file_of_the_base_is_unavailable(repo: Path, tmp_path: Path) -> None:  # OSO-AC5
    _declare(repo, [_entry(command="make outside")])
    _commit(repo)
    got = origin(repo, _head(repo), ARGV, (str(tmp_path),), None)
    assert got.source is not None and got.word == ""
    assert isinstance(got.resolve(got.source.command), CommandRefusal)


def test_oso_b6_the_resolver_reads_no_allow_list(repo: Path) -> None:  # OSO-B6
    got = origin(repo, _head(repo), ARGV, (), None)
    assert got.source is not None
    ok = got.resolve(got.source.command)
    assert isinstance(ok, ResolvedCommand) and ok.argv == ("python3", "fake.py")
    assert ok.resolver != "allow_list"


def test_the_words_of_the_closed_list_hold_the_two_new_ones() -> None:
    assert outside.WORDS[-3:] == ("answered", "no base commit", "source program changed")


@pytest.mark.parametrize("command", ["python3 later.py fake.py", "python3 fake.py later.py", "python3 later.py"])
def test_oso_ac4_a_word_naming_a_path_the_base_lacks_and_a_step_made_is_not_started(repo: Path, command: str) -> None:
    # OSO-AC4 (OSO-B4): the base declares a script that it does not hold and a later commit creates it
    _declare(repo, [_entry(command=command)])
    _commit(repo, "declare")
    base = _head(repo)
    assert origin(repo, base, ARGV, (), None).word == ""  # nothing of the workspace holds `later.py` yet
    (repo / "later.py").write_text("print(3)\n", encoding="utf-8")
    got = origin(repo, base, ARGV, (), None)
    assert got.word == "source program changed" and got.source is None
    _commit(repo, "the step's script")
    assert origin(repo, base, ARGV, (), None).word == "source program changed"
