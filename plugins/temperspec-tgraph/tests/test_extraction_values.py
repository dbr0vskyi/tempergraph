"""How the extraction rule and the extract skill write a limit, default or threshold with its owner and leave out a
fixture value and an unnoticed tuning value (EXT-B1 to EXT-B5).
Each phrase is matched in lower case with spacing ignored, inside the section of the rule or the numbered step of the
skill that holds it."""

from __future__ import annotations

import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

RULE = "rules/extraction.rule.md"
SKILL = "skills/extract/SKILL.md"

# criterion -> (file, part, phrase): a part is a `## ` heading of the rule or a numbered step of the skill
SAYS: dict[str, tuple[tuple[str, str, str], ...]] = {
    "EXT-AC1": (
        (RULE, "Keep or drop", "write a limit, a default or a threshold that you read in code with its owner"),
        (RULE, "Keep or drop", "as the spec rule states for the value's kind"),
        (RULE, "Where the evidence goes",
         "the evidence names where the owner of each limit, default or threshold was read"),
    ),
    "EXT-AC2": (
        (RULE, "Keep or drop", "a value that only a test's fixture holds is never written as a rule"),
    ),
    "EXT-AC3": (
        (RULE, "Keep or drop",
         "write a tuning value only when someone outside the capability would notice a change to it"),
    ),
    "EXT-AC4": (
        (SKILL, "3", "show the owner you found for each limit, default or threshold"),
        (SKILL, "3", "say that no owner was found"),
        (SKILL, "5", "name the owner of each limit, default or threshold"),
    ),
    "EXT-AC5": (
        (SKILL, "3", "a value only a test fixture holds is never written as a rule"),
        (SKILL, "3", "a tuning value is written only when someone outside the capability would notice a change to it"),
    ),
}


def _norm(text: str) -> str:
    return " ".join(text.split()).lower()


def _part(root: Path, file: str, part: str) -> str | None:
    path = root / file
    if not path.is_file():
        return None
    lines = path.read_text(encoding="utf-8").splitlines()
    if part.isdigit():
        start = next((i for i, ln in enumerate(lines) if ln.startswith(f"{part}. ")), None)
        stop = re.compile(r"\d+\. ")
    else:
        start = next((i for i, ln in enumerate(lines) if ln.strip() == f"## {part}"), None)
        stop = re.compile(r"## ")
    if start is None:
        return None
    end = next((i for i in range(start + 1, len(lines)) if stop.match(lines[i])), len(lines))
    return _norm("\n".join(lines[start:end]))


def lacking(criterion: str, root: Path = ROOT) -> list[str]:
    missing = []
    for file, part, phrase in SAYS[criterion]:
        text = _part(root, file, part)
        if text is None or _norm(phrase) not in text:
            missing.append(phrase)
    return missing


def _copy_without(tmp_path: Path, file: str, phrase: str) -> Path:
    dest = tmp_path / "pkg"
    for folder in ("rules", "skills"):
        shutil.copytree(ROOT / folder, dest / folder)
    pattern = re.compile(r"\s+".join(re.escape(w) for w in phrase.split()), re.IGNORECASE)
    target = dest / file
    target.write_text(pattern.sub("", target.read_text(encoding="utf-8")), encoding="utf-8")
    return dest


def _prove(criterion: str, tmp_path: Path) -> None:
    assert lacking(criterion) == [], criterion
    for n, (file, _part_name, phrase) in enumerate(SAYS[criterion]):
        dest = _copy_without(tmp_path / f"without-{n}", file, phrase)
        assert lacking(criterion, dest) == [phrase], (criterion, phrase)
    empty = tmp_path / "empty"
    empty.mkdir()
    assert len(lacking(criterion, empty)) == len(SAYS[criterion])


def test_ext_ac1_the_rule_writes_a_limit_default_or_threshold_with_its_owner(tmp_path: Path) -> None:  # EXT-AC1, AC 6
    _prove("EXT-AC1", tmp_path)


def test_ext_ac2_the_rule_never_writes_a_fixture_value_as_a_rule(tmp_path: Path) -> None:  # EXT-AC2, AC 6
    _prove("EXT-AC2", tmp_path)


def test_ext_ac3_the_rule_writes_a_tuning_value_only_when_a_change_is_noticed(tmp_path: Path) -> None:  # EXT-AC3, AC 6
    _prove("EXT-AC3", tmp_path)


def test_ext_ac4_the_skill_shows_the_owner_of_each_limit_default_or_threshold(tmp_path: Path) -> None:  # EXT-AC4, AC 6
    _prove("EXT-AC4", tmp_path)


def test_ext_ac5_the_skill_leaves_out_a_fixture_value_and_an_unnoticed_tuning_value(tmp_path: Path) -> None:  # EXT-AC5, AC 6
    _prove("EXT-AC5", tmp_path)
