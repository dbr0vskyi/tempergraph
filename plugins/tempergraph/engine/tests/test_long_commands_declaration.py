"""A repository declares the commands that are long under `long_commands` in `tempergraph.commands.json` (TRN-B27)."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from tempergraph.run.commands import (
    REPO_COMMANDS_MAX,
    REPO_FILE,
    declared_long,
    long_commands,
    repository_commands,
    resolve_command,
)

ROOT = Path(__file__).resolve().parents[4]


def _write(tmp_path: Path, doc: Any) -> Path:
    (tmp_path / REPO_FILE).write_text(doc if isinstance(doc, str) else json.dumps(doc), encoding="utf-8")
    return tmp_path


def test_trn_ac14_the_reader_gives_the_listed_prefixes_as_plain_words(tmp_path: Path) -> None:  # TRN-AC14, AC 1
    _write(tmp_path, {"schema_version": 1, "long_commands": ["pytest", "python   -m pytest", "pytest", "make test"]})
    assert long_commands(tmp_path) == ["pytest", "python -m pytest", "make test"]


def test_trn_ac14_the_reader_gives_at_most_the_cap(tmp_path: Path) -> None:  # TRN-AC14, AC 1
    _write(tmp_path, {"schema_version": 1, "long_commands": [f"tool{i}" for i in range(REPO_COMMANDS_MAX + 9)]})
    assert len(long_commands(tmp_path)) == REPO_COMMANDS_MAX


def test_trn_ac14_the_reader_gives_nothing_for_a_file_it_cannot_use(tmp_path: Path) -> None:  # TRN-AC14, AC 1
    assert long_commands(tmp_path) == []  # missing
    _write(tmp_path, "not json {")
    assert long_commands(tmp_path) == []
    _write(tmp_path, {"schema_version": 2, "long_commands": ["pytest"]})
    assert long_commands(tmp_path) == []
    _write(tmp_path, {"schema_version": 1, "long_commands": {"a": "pytest"}})
    assert long_commands(tmp_path) == []
    _write(tmp_path, {"schema_version": 1, "long_commands": "pytest"})
    assert long_commands(tmp_path) == []


def test_trn_ac14_an_entry_that_is_not_plain_words_is_dropped(tmp_path: Path) -> None:  # TRN-AC14, AC 1
    _write(tmp_path, {"schema_version": 1,
                      "long_commands": ["pytest; rm x", "/usr/bin/pytest", "pytest ../x", 3, "", "make test"]})
    assert long_commands(tmp_path) == ["make test"]


def test_trn_ac14_the_declaration_adds_nothing_to_the_allow_list(tmp_path: Path) -> None:  # TRN-AC14, AC 1
    _write(tmp_path, {"schema_version": 1, "commands": ["ruff check"], "long_commands": ["pytest"]})
    assert repository_commands(tmp_path) == ["ruff check"]
    assert not hasattr(resolve_command(["@repository"], "pytest", tmp_path), "argv")


def test_trn_ac14_a_prefix_matches_whole_words_at_the_start_of_the_command(tmp_path: Path) -> None:  # TRN-AC14, AC 1
    prefixes = ["pytest", "python -m pytest"]
    assert declared_long(prefixes, ("python", "-m", "pytest", "tests"))
    assert declared_long(prefixes, ("pytest",))
    assert not declared_long(prefixes, ("pytester",))
    assert not declared_long(prefixes, ("python", "-m", "pytester"))
    assert not declared_long(prefixes, ("echo", "pytest"))
    assert not declared_long([], ("pytest",))
    _write(tmp_path, {"schema_version": 1, "long_commands": ["pytest"]})
    sub = tmp_path / "sub"
    sub.mkdir()
    cmd = resolve_command(["pytest"], "cd sub && pytest -q", tmp_path)
    assert hasattr(cmd, "argv") and declared_long(long_commands(tmp_path), cmd.argv)  # type: ignore[union-attr]


def test_trn_ac14_the_repositorys_own_file_marks_its_test_suites() -> None:  # TRN-AC14, AC 1
    doc = json.loads((ROOT / REPO_FILE).read_text(encoding="utf-8"))
    assert doc["schema_version"] == 1
    assert doc["long_commands"] == ["pytest", "python -m pytest", "python3 -m pytest"]
    assert long_commands(ROOT) == ["pytest", "python -m pytest", "python3 -m pytest"]
