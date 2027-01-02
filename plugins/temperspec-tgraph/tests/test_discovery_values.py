"""How the discovery prompt handles each value by its owner and kind and records it in the hand-off (DVH-B1 to DVH-B5).
Each phrase is matched in lower case with spacing ignored, inside the numbered step of the prompt that holds it."""

from __future__ import annotations

import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROMPTS = ROOT / "prompts"

# criterion -> (step of prompts/discovery.md that holds the phrases, the phrases)
SAYS: dict[str, tuple[int, tuple[str, ...]]] = {
    "DVH-AC1": (7, ("search the repository for the owner of each value",
                    "in code, configuration and specs, in any language",
                    "by the value in each unit it may be written in and by the name of the concept")),
    "DVH-AC2": (7, ("say what makes each value right",
                    "taking it from the task's intent and not from the number that the task or the code happens to give")),
    "DVH-AC3": (7, ("write each value by its kind",
                    "a setting by its name with its default",
                    "a value owned elsewhere by naming its owner and not restating it",
                    "an illustration only in a scenario",
                    "a list of tuning values as no rule")),
    "DVH-AC4": (7, ("a value with no owner that the task does not fix is written once, under a name",
                    "asked of the owner under the conversation setting")),
    "DVH-AC5": (10, ("record, for each such value, its kind and where its owner was found",
                     "in the `## values` section")),
}

PINNED = {
    "DIS-AC1": ("reread each behaviour you wrote or edited",
                "together with its scenarios, its acceptance criteria and the purpose of its spec",
                "as someone who has never seen the task"),
    "DIS-AC2": ("rewrite what only makes sense next to the task",
                "the old defect, a workflow, a test fixture or a reason"),
    "DIS-AC3": ("in a scenario or an acceptance criterion",
                "example value copied from the task's criteria or from the findings of the reading sessions",
                "with an invented value on the same side of the rule's boundary",
                "the gate's judge reads a copied value as the task's case and not as the capability's rule"),
    "DIS-AC4": ("keep, as the rule states it, each value the capability itself defines",
                "a limit, a default, a name or a fixed wording that is the rule and not an illustration of it",
                "only a value that illustrates a rule is replaced",
                "the limits and defaults that a spec states for a need",
                "even when the task gives the same value"),
}


def _norm(text: str) -> str:
    return " ".join(text.split()).lower()


def _step(number: int, prompts: Path = PROMPTS) -> str | None:
    path = prompts / "discovery.md"
    if not path.is_file():
        return None
    lines = path.read_text(encoding="utf-8").splitlines()
    start = next((i for i, ln in enumerate(lines) if ln.startswith(f"{number}. ")), None)
    if start is None:
        return None
    end = next((i for i in range(start + 1, len(lines)) if re.match(r"\d+\. ", lines[i])), len(lines))
    return _norm("\n".join(lines[start:end]))


def lacking(criterion: str, prompts: Path = PROMPTS) -> list[str]:
    number, phrases = SAYS[criterion]
    step = _step(number, prompts)
    if step is None:
        return [f"no step {number} in {prompts / 'discovery.md'}"]
    return [p for p in phrases if p not in step]


def _copy_without(tmp_path: Path, phrase: str) -> Path:
    dest = tmp_path / "prompts"
    shutil.copytree(PROMPTS, dest)
    pattern = re.compile(r"\s+".join(re.escape(w) for w in phrase.split()), re.IGNORECASE)
    file = dest / "discovery.md"
    file.write_text(pattern.sub("", file.read_text(encoding="utf-8")), encoding="utf-8")
    return dest


def _prove(criterion: str, tmp_path: Path) -> None:
    assert lacking(criterion) == [], criterion
    for n, phrase in enumerate(SAYS[criterion][1]):
        dest = _copy_without(tmp_path / f"without-{n}", phrase)
        assert lacking(criterion, dest) == [phrase], (criterion, phrase)
    empty = tmp_path / "empty"
    empty.mkdir()
    assert len(lacking(criterion, empty)) == 1


def test_dvh_ac1_the_prompt_looks_for_each_values_owner(tmp_path: Path) -> None:  # DVH-AC1, AC 4
    _prove("DVH-AC1", tmp_path)


def test_dvh_ac2_the_prompt_says_what_makes_each_value_right(tmp_path: Path) -> None:  # DVH-AC2, AC 4
    _prove("DVH-AC2", tmp_path)


def test_dvh_ac3_the_prompt_writes_each_value_by_its_kind(tmp_path: Path) -> None:  # DVH-AC3, AC 4
    _prove("DVH-AC3", tmp_path)


def test_dvh_ac4_the_prompt_writes_an_unowned_value_once_and_asks_it(tmp_path: Path) -> None:  # DVH-AC4, AC 4
    _prove("DVH-AC4", tmp_path)


def test_dvh_ac5_the_prompt_records_kind_and_owner_in_the_values_section(tmp_path: Path) -> None:  # DVH-AC5, AC 4
    _prove("DVH-AC5", tmp_path)


def _values_section_facts(rule_text: str) -> tuple[bool, bool]:
    """(the hand-off part describes Values by kind and owner place, the example hand-off holds such a line)."""
    hand_off = rule_text.split("## Hand-off", 1)[-1].split("## Code report", 1)[0]
    parts = hand_off.split("```")
    description = _norm(parts[2]) if len(parts) > 2 else ""
    described = all(p in description for p in ("**values**", "one line for each limit, default, name or fixed wording",
                                               "the value's kind", "where its owner was found"))
    example = parts[1] if len(parts) > 1 else ""
    section = example.split("## Values\n", 1)[1].split("\n## ", 1)[0] if "## Values\n" in example else ""
    shown = any(re.search(r"\b(defined|setting|owned elsewhere|tuning)\b", ln)
                and (re.search(r"`[^`]+` \(lines \d+-\d+\)", ln) or "none found" in ln)
                for ln in section.splitlines() if ln.startswith("- "))
    return described, shown


def test_rlf_ac10_the_hand_off_rule_describes_the_values_section_and_shows_a_line() -> None:  # RLF-AC10, AC 4
    text = (ROOT / "rules" / "task-notes.rule.md").read_text(encoding="utf-8")
    assert _values_section_facts(text) == (True, True)
    without_description = text.replace("one line for each limit, default, name or fixed wording", "")
    assert _values_section_facts(without_description) == (False, True)
    without_example = text.replace("## Values\n", "## Other\n")
    assert _values_section_facts(without_example) == (True, False)


def test_pinned_sentences_stay_and_no_sentence_repeats() -> None:  # AC 9
    sentences: list[str] = []
    for number in (5, 6, 7, 11):
        step = _step(number)
        assert step is not None, number
        sentences += re.split(r"(?<=\.)\s+", step)
    assert len(sentences) == len(set(sentences)), [s for s in sentences if sentences.count(s) > 1]
    step7 = _step(7) or ""
    for criterion, phrases in PINNED.items():
        for phrase in phrases:
            assert phrase in step7, (criterion, phrase)
