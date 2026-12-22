"""The brief of a reading session states the rule of citations once, with a worked example of each form (GRB)."""

from __future__ import annotations

import re
from pathlib import Path

import test_gap_finding_check as gfc
import test_parallel_reading as pr
from tempergraph.executors.registry import Registry
from tempergraph.run.runner import RunSettings, start

OBEY = "Answered: `src/a.py:30-45` holds it."


def _first_prompt(tmp_path: Path, files: dict[str, str]) -> str:
    ex = gfc.Script({"G1": [OBEY]}, gaps=2)
    repo = pr._repo(tmp_path / "repo", files)
    reg = Registry()
    reg.register(ex)
    start(gfc._spec(), pr.TASK, {"request": "x"}, repo, reg,
          RunSettings(sleep=lambda s: None, flags={"code_mode.arm": "single"}))
    reads = [s for s in ex.sessions if (s["kind"], s["unit"], s["item"]) == ("step", "read_gap", "G1")]
    return str(reads[0]["prompt"])


def _section(prompt: str) -> str:
    """The section that states what the check refuses, how a citation is written and how places not read are listed."""
    for part in re.split(r"(?m)^## ", prompt):
        if part.lower().startswith("what a program checks"):
            return part
    raise AssertionError("no section states the rule of citations")


def _non_blank(text: str) -> int:
    return sum(1 for line in text.splitlines() if line.strip())


def test_grb_ac1_the_first_prompt_shows_each_way_to_write_a_place(tmp_path: Path) -> None:  # GRB-AC1, AC 4
    section = _section(_first_prompt(tmp_path, gfc.FILES))
    assert re.search(r"`[\w./-]+/[\w.-]+:\d+-\d+`", section)  # a path that ends one file, lines after a colon
    assert "(lines 3-9, GFC-B2)" in section  # lines inside their file, with an id
    assert re.search(r"Not read: `[^`]+`", section)  # a cited file beside a list of places not found
    plain = re.sub(r"`[^`]*`", "", section)
    assert "src/gone.py" in plain  # a place not found, written without a code span


def test_grb_ac2_the_rule_of_citations_takes_at_most_twenty_lines(tmp_path: Path) -> None:  # GRB-AC2, AC 4
    section = _section(_first_prompt(tmp_path, gfc.FILES))
    assert _non_blank(section) <= 20
    assert _non_blank("\n".join(f"line {n}" for n in range(21))) > 20  # a section of 21 fails the same count


def test_grb_ac3_the_first_prompt_is_the_same_in_every_workspace(tmp_path: Path) -> None:  # GRB-AC3, AC 4
    other = {"lib/other.py": "x = 1\n", "README.md": "# other\n"}
    one = _first_prompt(tmp_path / "one", gfc.FILES)
    two = _first_prompt(tmp_path / "two", {**gfc.FILES, **other})
    assert one == two
