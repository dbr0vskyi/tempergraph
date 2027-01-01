"""How the task skill asks the kind of each number and the groom skill finds and fixes the value defects, owner first
(TSK-B1, TSK-B2, GRM-B1 to GRM-B7).
Each phrase is matched in lower case with spacing ignored, inside the numbered step of the skill that holds it."""

from __future__ import annotations

import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

TASK = "skills/task/SKILL.md"
GROOM = "skills/groom/SKILL.md"

# criterion -> (file, step, phrase)
SAYS: dict[str, tuple[tuple[str, int, str], ...]] = {
    "TSK-AC1": (
        (TASK, 2, "ask, for each number in a criterion, whether it is a rule the person decided, a value someone may "
                  "change, a value another part owns or an example"),
        (TASK, 2, "ask for the setting's name when someone may change it"),
        (TASK, 2, "ask for the owner's name when another part owns it"),
    ),
    "TSK-AC2": (
        (TASK, 2, "write an example as the property first and the example after it"),
    ),
    "GRM-AC1": (
        (GROOM, 2, "a value stated in more than one spec"),
        (GROOM, 2, "a value stated in a behaviour and again in its criteria"),
        (GROOM, 2, "a value restated from another owner"),
    ),
    "GRM-AC2": (
        (GROOM, 2, "a criterion that copies one of its behaviour's scenarios"),
    ),
    "GRM-AC3": (
        (GROOM, 2, "a value stated as the rule that only illustrates it"),
    ),
    "GRM-AC4": (
        (GROOM, 2, "a measuring tolerance or a list of an algorithm's tuning values in a behaviour sentence"),
    ),
    "GRM-AC5": (
        (GROOM, 2, "find the owner of each value before you propose an edit for it"),
    ),
    "GRM-AC6": (
        (GROOM, 1, "propose the spec that owns a value before the specs that state it"),
    ),
    "GRM-AC7": (
        (GROOM, 4, "ask which values are a rule and which are tuning"),
        (GROOM, 4, "before you take the first pass as agreed"),
    ),
}


def _norm(text: str) -> str:
    return " ".join(text.split()).lower()


def _step(root: Path, file: str, number: int) -> str | None:
    path = root / file
    if not path.is_file():
        return None
    lines = path.read_text(encoding="utf-8").splitlines()
    start = next((i for i, ln in enumerate(lines) if ln.startswith(f"{number}. ")), None)
    if start is None:
        return None
    end = next((i for i in range(start + 1, len(lines)) if re.match(r"\d+\. |## ", lines[i])), len(lines))
    return _norm("\n".join(lines[start:end]))


def lacking(criterion: str, root: Path = ROOT) -> list[str]:
    missing = []
    for file, number, phrase in SAYS[criterion]:
        text = _step(root, file, number)
        if text is None or _norm(phrase) not in text:
            missing.append(phrase)
    return missing


def _copy_without(tmp_path: Path, file: str, phrase: str) -> Path:
    dest = tmp_path / "pkg"
    shutil.copytree(ROOT / "skills", dest / "skills")
    pattern = re.compile(r"\s+".join(re.escape(w) for w in phrase.split()), re.IGNORECASE)
    target = dest / file
    target.write_text(pattern.sub("", target.read_text(encoding="utf-8")), encoding="utf-8")
    return dest


def _prove(criterion: str, tmp_path: Path) -> None:
    assert lacking(criterion) == [], criterion
    for n, (file, _number, phrase) in enumerate(SAYS[criterion]):
        dest = _copy_without(tmp_path / f"without-{n}", file, phrase)
        assert lacking(criterion, dest) == [phrase], (criterion, phrase)
    empty = tmp_path / "empty"
    empty.mkdir()
    assert len(lacking(criterion, empty)) == len(SAYS[criterion])


def test_tsk_ac1_the_task_skill_asks_the_kind_of_each_number(tmp_path: Path) -> None:  # TSK-AC1, AC 7
    _prove("TSK-AC1", tmp_path)


def test_tsk_ac2_the_task_skill_shows_the_property_first_then_the_example(tmp_path: Path) -> None:  # TSK-AC2, AC 7
    _prove("TSK-AC2", tmp_path)


def test_grm_ac1_the_groom_skill_finds_a_value_outside_its_owners_place(tmp_path: Path) -> None:  # GRM-AC1, AC 8
    _prove("GRM-AC1", tmp_path)


def test_grm_ac2_the_groom_skill_finds_a_criterion_that_copies_a_scenario(tmp_path: Path) -> None:  # GRM-AC2, AC 8
    _prove("GRM-AC2", tmp_path)


def test_grm_ac3_the_groom_skill_finds_a_sample_stated_as_the_rule(tmp_path: Path) -> None:  # GRM-AC3, AC 8
    _prove("GRM-AC3", tmp_path)


def test_grm_ac4_the_groom_skill_finds_a_tolerance_or_tuning_list(tmp_path: Path) -> None:  # GRM-AC4, AC 8
    _prove("GRM-AC4", tmp_path)


def test_grm_ac5_the_groom_skill_finds_the_owner_before_proposing_an_edit(tmp_path: Path) -> None:  # GRM-AC5, AC 8
    _prove("GRM-AC5", tmp_path)


def test_grm_ac6_the_groom_skill_grooms_the_owners_spec_first(tmp_path: Path) -> None:  # GRM-AC6, AC 8
    _prove("GRM-AC6", tmp_path)


def test_grm_ac7_the_groom_skill_asks_which_values_are_a_rule_and_which_tuning(tmp_path: Path) -> None:  # GRM-AC7, AC 8
    _prove("GRM-AC7", tmp_path)
