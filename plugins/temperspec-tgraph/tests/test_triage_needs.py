"""How the triage prompt tells the session to find gaps: from what each acceptance criterion needs (TRI-B1 to TRI-B5).
Each phrase is matched in lower case with spacing ignored, inside the numbered step of the prompt that holds it."""

from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROMPTS = ROOT / "prompts"
SPECS = ROOT / "docs" / "specs"

# criterion -> (step of prompts/triage.md that holds the phrases, the phrases)
SAYS: dict[str, tuple[int, tuple[str, ...]]] = {
    "TRI-AC1": (4, ("take the acceptance criteria one at a time",
                    "name what each needs of the system",
                    "a rule, a limit, a default, a name or a case",
                    "that it states or implies")),
    "TRI-AC2": (4, ("search the capability list",
                    "decision record, research and plan folders for each need",
                    "and not only for the words of the task")),
    "TRI-AC3": (4, ("open with the read tool each document you list under existing documents",
                    "a line a search printed shows a heading and not what the document states")),
    "TRI-AC4": (6, ("decide whether a spec you opened covers it",
                    "with the limits, defaults and cases of the criterion the need comes from",
                    "a need is covered only when a behaviour and an acceptance criterion",
                    "a limit or default a spec names by its setting or its owner counts as stated")),
    "TRI-AC5": (6, ("a gap row names only a search you ran",)),
    "TRI-AC6": (5, ("in the `limits` category",
                    "ask, for each number a criterion states, which kind of value it is")),
}


def _norm(text: str) -> str:
    return " ".join(text.split()).lower()


def _step(number: int, prompts: Path = PROMPTS) -> str | None:
    """Step `number` of the triage prompt with its indented sub-items, or None when the prompt or the step is absent."""
    path = prompts / "triage.md"
    if not path.is_file():
        return None
    lines = path.read_text(encoding="utf-8").splitlines()
    start = next((i for i, ln in enumerate(lines) if ln.startswith(f"{number}. ")), None)
    if start is None:
        return None
    end = next((i for i in range(start + 1, len(lines)) if re.match(r"\d+\. ", lines[i])), len(lines))
    return _norm("\n".join(lines[start:end]))


def lacking(criterion: str, prompts: Path = PROMPTS) -> list[str]:
    """The phrases of the criterion that the prompts folder lacks in the step that holds them."""
    number, phrases = SAYS[criterion]
    step = _step(number, prompts)
    if step is None:
        return [f"no step {number} in {prompts / 'triage.md'}"]
    return [p for p in phrases if p not in step]


def _copy_without(tmp_path: Path, phrase: str) -> Path:
    dest = tmp_path / "prompts"
    shutil.copytree(PROMPTS, dest)
    pattern = re.compile(r"\s+".join(re.escape(w) for w in phrase.split()), re.IGNORECASE)
    file = dest / "triage.md"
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


def _sentences(*numbers: int) -> list[str]:
    found: list[str] = []
    for number in numbers:
        step = _step(number)
        assert step is not None, number
        found += re.split(r"(?<=\.)\s+", step)
    return found


def test_tri_ac1_the_prompt_names_what_each_criterion_needs(tmp_path: Path) -> None:  # TRI-AC1, AC 1, AC 3
    _prove("TRI-AC1", tmp_path)


def test_tri_ac2_the_prompt_searches_for_each_need(tmp_path: Path) -> None:  # TRI-AC2, AC 1, AC 3
    _prove("TRI-AC2", tmp_path)


def test_tri_ac3_the_prompt_opens_each_listed_document(tmp_path: Path) -> None:  # TRI-AC3, AC 1, AC 3
    _prove("TRI-AC3", tmp_path)


def test_tri_ac4_the_prompt_decides_coverage_from_the_specs_opened(tmp_path: Path) -> None:  # TRI-AC4, AC 1, AC 3, AC 5, AC 9
    _prove("TRI-AC4", tmp_path)


def test_tri_ac6_the_prompt_asks_the_kind_of_each_number_and_still_copies_criteria(tmp_path: Path) -> None:  # TRI-AC6, AC 5, AC 9
    _prove("TRI-AC6", tmp_path)
    step2 = _step(2) or ""
    assert "copy every acceptance criterion the task states into the note" in step2
    assert "do not add one, drop one or reword one so that its meaning shifts" in step2


def test_tri_ac5_a_gap_row_names_only_a_search_that_ran(tmp_path: Path) -> None:  # TRI-AC5, AC 3
    _prove("TRI-AC5", tmp_path)


def test_the_sub_items_of_steps_4_and_6_stay_and_no_sentence_is_repeated() -> None:  # AC 1
    sentences = _sentences(4, 6)
    assert len(sentences) == len(set(sentences)), [s for s in sentences if sentences.count(s) > 1]
    step4, step6 = _step(4) or "", _step(6) or ""
    for phrase in ("kind: architecture", "word for word", "decision needed", "owner decision",
                   "pointer line in each", "no record there replaces", "another branch"):
        assert phrase in step4, phrase
    for phrase in ("`existing behaviour`", "owns the mechanism", "covered by <behaviour id> and <criterion id>",
                   "never mark a gap covered that a spec states only in part", "in doubt, list the gap",
                   "merge rows that one reading of the same place answers into one row with one number",
                   "never drop an open question"):
        assert phrase in step6, phrase
    prompt = _norm((PROMPTS / "triage.md").read_text(encoding="utf-8"))
    assert len([s for s in re.split(r"(?<=\.)\s+", prompt) if "rows to read" in s]) == 1


def test_the_one_sentence_about_the_gate_is_borne_out_by_the_judge_brief() -> None:  # AC 2
    sentence = "the gate's judge searches the spec folders itself for each concept the task needs and opens what it finds"
    steps = " ".join(_sentences(4, 6))
    assert steps.count(sentence) == 1
    brief = _norm((ROOT / "judges" / "triage.md").read_text(encoding="utf-8"))
    assert "search the repository's spec folders for it yourself, and open what you find" in brief
    for one in _sentences(4, 6):
        if "gate" in one or "judge" in one:
            assert not any(w in one for w in ("repeat", "each criterion", "checks that you opened")), one


def _find(node: object, key: str, value: str) -> list[dict]:
    found: list[dict] = []
    if isinstance(node, dict):
        if node.get(key) == value:
            found.append(node)
        for child in node.values():
            found += _find(child, key, value)
    elif isinstance(node, list):
        for child in node:
            found += _find(child, key, value)
    return found


def test_the_gaps_criterion_and_the_judge_lines_stay_as_they_are() -> None:  # AC 4
    outcome = json.loads((ROOT / "outcome.json").read_text(encoding="utf-8"))
    found = _find(outcome, "id", "ts-tri-gaps")
    assert len(found) == 1
    criterion = found[0]
    assert criterion["text"] == "Every concept the task needs that no ready spec covers is listed as a gap"
    assert criterion["check_method"] == ("Search the spec folders for each concept the task names; "
                                         "compare with the gap list")
    scale = criterion["verifier"]["scale"]
    assert scale["met"] == "each concept without a ready spec is a gap row, each gap row names the search that found nothing"
    assert scale["partial"] == "no partial: any gap is UNMET"
    assert scale["unmet"] == "a concept has no ready spec yet no gap row lists it"
    assert scale["evidence"] == "per concept: the spec path that covers it, or the search that found none"
    brief = (ROOT / "judges" / "triage.md").read_text(encoding="utf-8")
    for line in ("A concept is covered only when a behaviour and an acceptance criterion of a spec state it.",
                 "Do not trust the note's \"Existing documents\" list or the searches it reports; repeat them.",
                 "Grade a criterion PARTIAL, not MET, when its only evidence is lines a search printed.",
                 "Lines a search printed are not a reading of that file."):
        assert line in brief, line


def test_the_rule_is_five_behaviours_with_a_criterion_each_in_a_spec_within_its_limits() -> None:  # AC 5
    texts = {f: f.read_text(encoding="utf-8") for f in sorted(SPECS.glob("*.spec.md"))}
    spec = SPECS / "triage.spec.md"
    for n in range(1, 6):
        headings = [f.name for f, t in texts.items() if re.search(rf"^### TRI-B{n} ", t, re.MULTILINE)]
        assert headings == ["triage.spec.md"], (n, headings)
        defined = [f.name for f, t in texts.items()
                   if re.search(rf"^- TRI-AC{n} \(TRI-B{n}\):", t, re.MULTILINE)]
        assert defined == ["triage.spec.md"], (n, defined)
        assert len(re.findall(rf"^- TRI-AC{n} ", texts[spec], re.MULTILINE)) == 1
        assert len(re.findall(rf"^### TRI-B{n} ", texts[spec], re.MULTILINE)) == 1
    assert len(texts[spec].splitlines()) <= 400
    assert len(texts[spec].encode("utf-8")) <= 30_720
