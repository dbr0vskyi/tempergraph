"""The open question of task i171 on the friction floor stays in its spec (AC 8); the one on review repeats is answered
and closed (AC 9)."""

from __future__ import annotations

from pathlib import Path

SPECS = Path(__file__).resolve().parents[2] / "docs" / "specs"


def open_questions(name: str) -> str:
    text = (SPECS / name).read_text(encoding="utf-8")
    assert "\n## Open questions\n" in text, name
    return text.split("\n## Open questions\n", 1)[1]


def test_ac8_the_friction_floor_question_carries_the_measured_distribution() -> None:  # AC 8
    section = open_questions("self-improvement.spec.md")
    (item,) = [ln for ln in section.splitlines() if "0.75" in ln and ln.startswith("- ")]
    for part in ("friction.file_confidence", "2026-11-25", "64", "0.70", "0.50", "16", "attributed: false"):
        assert part in item, part


def test_ac9_the_review_repeat_question_is_closed_with_the_owners_answer() -> None:  # AC 9, SRV-AC11
    text = (SPECS / "review-repeats.spec.md").read_text(encoding="utf-8")
    assert "\n## Open questions\n" not in text  # answered by the owner: file them (SRV-B28)
    assert "### SRV-B28 A review repeat is the proposer's input and an issue" in text
