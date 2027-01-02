"""The guide and the contributing notes say how to switch on the repository's CI source and what it publishes and
costs (task criterion 8). The statements are held to plain-word phrases that both documents carry, so that a later edit
that drops one fails."""

from __future__ import annotations

from pathlib import Path

from tests.conftest import REPO_ROOT

GUIDE = REPO_ROOT / "plugins" / "tempergraph" / "docs" / "guides" / "running-workflows.guide.md"
HEADING = "## suite results from this repository's ci"
BOTH = ("--set run.outside_results=true", "off by default", "worktree", "readable by anyone who can read the repository",
        "before any review", "ci minutes")


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8").lower()


def guide_section() -> str:
    text = read(GUIDE)
    start = text.index(HEADING)
    end = text.find("\n## ", start + 1)
    return text[start:end if end != -1 else len(text)]


def test_the_guide_has_a_section_that_says_how_to_switch_the_source_on_and_what_it_publishes_and_costs() -> None:
    # AC 8
    section = guide_section()
    for phrase in BOTH:
        assert phrase in section, phrase
    for phrase in ("same operating-system user", "source's environment is the operator's",
                   ".github/ci-suite-source.py", "not a suite command"):
        assert phrase in section, phrase
    assert "`outside_sources`" not in section


def test_the_guide_and_the_contributing_notes_say_which_suites_the_ci_answers() -> None:
    # AC 7
    section = guide_section()
    for text in (section, read(REPO_ROOT / "CONTRIBUTING.md")):
        assert "answers the whole-suite commands of the engine, the site and each workflow package" in text
        assert "the machine runs every other command" in text
    assert "only the engine's and the site's suites are read" not in section


def test_the_guide_and_the_contributing_notes_say_what_a_fail_names_the_early_answer_and_the_run_left_to_end() -> None:
    # AC 4, CIS-B28
    section = guide_section()
    for phrase in ("names its failing tests", "once its own jobs have ended", "left to end",
                   "is not answered run cancelled"):
        assert phrase in section, phrase
    for text in (section, read(REPO_ROOT / "CONTRIBUTING.md")):
        assert "costs no new run" in text


def test_the_contributing_notes_say_the_same_in_one_item_that_points_to_the_guide() -> None:
    # AC 8
    text = read(REPO_ROOT / "CONTRIBUTING.md")
    for phrase in BOTH:
        assert phrase in text, phrase
    assert "running-workflows.guide.md" in text
    assert ".github/ci-suite-source.py" in text
