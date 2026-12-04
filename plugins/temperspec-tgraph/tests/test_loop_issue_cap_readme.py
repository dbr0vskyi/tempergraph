"""This package's README states the loop's daily issue cap as the engine now has it (AC 4 of the loop issue cap task)."""

from __future__ import annotations

from pathlib import Path

README = Path(__file__).resolve().parents[1] / "README.md"


def test_ac_4_readme_no_longer_says_3_by_default() -> None:
    assert "3 by default" not in README.read_text(encoding="utf-8")


def test_ac_4_readme_says_how_a_cap_is_set() -> None:
    text = README.read_text(encoding="utf-8")
    assert "loop_issue_cap" in text
    assert "improvement.issue_cap" in text
