"""A package whose template holds the line shapes measured in a real proposal (PLC-AC11): a numbered step of more
than 700 characters with two possessive apostrophes, a line with a number of three digits, and a line with a section
name of seven words in double quotation marks."""

from __future__ import annotations

from pathlib import Path

from .packages import minimal_package

LONG_STEP = ("3. " + " ".join(["Read the owner's change list and note what each entry changes for a reader of the "
                               "notes, then write the entry from the change itself and check the runs' logs for "
                               "anything the entry must not repeat"] * 4) + ".")
assert len(LONG_STEP) > 700
NUMBER_LINE = "Keep the count at 250 entries or fewer."
SECTION_LINE = 'Name the section "the plan before the first work" in each draft.'

LINES = ["Write release notes for {request} into notes.md.", LONG_STEP, NUMBER_LINE, SECTION_LINE]
SHAPE_LINES = {"long_step": 2, "number": 3, "section": 4}  # line numbers, from 1, of the three shapes
CLEAN = " Say why when you cut one."


def template_text(lines: list[str] | None = None) -> str:
    return "\n".join(lines or LINES) + "\n"


def literal_package(parent: Path) -> Path:
    """`minimal_package` with the measured template."""
    root = minimal_package(parent)
    (root / "prompts" / "draft.md").write_text(template_text())
    return root
