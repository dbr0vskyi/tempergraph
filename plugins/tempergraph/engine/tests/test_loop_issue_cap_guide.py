"""The improving-workflows guide states the daily cap on new loop issues (AC 13)."""

from __future__ import annotations

from pathlib import Path

GUIDE = (
    Path(__file__).resolve().parents[2]
    / "docs"
    / "guides"
    / "improving-workflows.guide.md"
)


def _text() -> str:
    return GUIDE.read_text(encoding="utf-8")


def test_ac_13_guide_names_the_cap_setting_default_and_range() -> None:
    text = _text()
    assert "loop_issue_cap" in text
    assert "no cap" in text
    assert "0 to 50" in text


def test_ac_4_guide_says_how_to_set_a_cap_and_what_bounds_the_volume() -> None:
    text = _text()
    for needle in ("improvement.issue_cap", "--set run.loop_issue_cap", "settings file", "profile",
                   "ISS-B7", "ISS-B13", "ISS-B3", "SIL-B18"):
        assert needle in text, needle
    assert "default 3" not in text


def test_ac_4_temperspec_readme_no_longer_says_3_by_default() -> None:
    readme = Path(__file__).resolve().parents[3] / "temperspec-tgraph" / "README.md"
    assert "3 by default" not in readme.read_text(encoding="utf-8")


def test_ac_13_guide_names_the_utc_day_and_the_repository() -> None:
    text = _text()
    assert "UTC day" in text
    assert "per repository" in text


def test_ac_13_guide_names_the_outbox_verbs_and_the_capped_mark() -> None:
    text = _text()
    assert "improve outbox send" in text
    assert "improve outbox list" in text
    assert "capped" in text


def test_ac_13_guide_no_longer_says_the_old_dry_run_and_outbox_facts() -> None:
    text = _text()
    assert "reads the open issues and the comments of candidates;" not in text
    assert "A payload the code host refused waits" not in text
