"""How the plan prompt sizes the plan before it reads code, reads by search and range, and starts a trip back from the
reason of the visit (PLN-B1 to PLN-B11).
Each phrase is matched in lower case with spacing and backticks ignored, inside the numbered step of the prompt's
procedure that holds it. No step number is typed here: a step is found by the first words of its text."""

from __future__ import annotations

import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROMPTS = ROOT / "prompts"
SPECS = ROOT / "docs" / "specs"

# the first words of each step this file reads
START = "on a trip back to an existing plan"
CALLS = "spend a call only where it adds a fact"
TRIAGE = "read the triage note"
COMPLEXITY = "state the complexity from the signs"
CODE = "read the code the change touches"
ROWS = "if the plan is"
WRITE = "write the plan to"


def _norm(text: str) -> str:
    return " ".join(text.replace("`", "").split()).lower()


def _steps(prompts: Path = PROMPTS) -> dict[int, str] | None:
    """The numbered steps of the prompt's procedure (normalised, number removed), or None when the prompt is absent."""
    path = prompts / "plan.md"
    if not path.is_file():
        return None
    text = path.read_text(encoding="utf-8")
    body = text.split("## Procedure", 1)[1].split("\n## ", 1)[0] if "## Procedure" in text else ""
    found: dict[int, list[str]] = {}
    current = 0
    for line in body.splitlines():
        match = re.match(r"(\d+)\. (.*)", line)
        if match:
            current = int(match.group(1))
            found.setdefault(current, []).append(match.group(2))
        elif current:
            found[current].append(line)
    return {number: _norm("\n".join(parts)) for number, parts in found.items()}


def _number(first_words: str) -> int:
    """The number the real prompt gives the step whose text starts with `first_words`."""
    steps = _steps()
    assert steps is not None
    numbers = [n for n, text in steps.items() if text.startswith(first_words)]
    assert len(numbers) == 1, (first_words, numbers)
    return numbers[0]


# criterion -> (first words of the step, phrase that step holds)
SAYS: dict[str, tuple[tuple[str, str], ...]] = {
    "PLN-AC1": tuple((COMPLEXITY, p) for p in (
        "state the complexity from the signs you already have",
        "before you read code beyond what a phase's goal and weight and the documents to update need",
        "the phases, a heavy phase, the verification commands and the size of the specs",
        "measured against the limits in the plan rule",
        "state simple when none of the four signs is over its limit, a sign at its limit not being over")),
    "PLN-AC3": ((CODE, "a complex plan leaves the searches for tests that pin a type or a signature, the sizes of the "
                       "files the rows name and the counts of the rows to the expand step"),),
    "PLN-AC4": ((CODE, "the expand step reads the code for its rows itself"),),
    "PLN-AC5": ((CODE, "a simple plan reads the code each task row changes, by path, before it writes the row"),
                (ROWS, "before a row that changes a type or a signature, search the tests for code that pins it")),
    "PLN-AC6": tuple((CALLS, p) for p in (
        "spend a call only where it adds a fact",
        "read by the one range or search that finds what you need, never a file in adjacent slices and never a "
        "file twice",
        "repeat no search whose answer you hold",
        "write the marks or the table of one phase in one edit")),
    "PLN-AC7": ((CALLS, "every call replays the whole context, so a call that adds no fact costs as much as one "
                        "that does"),),
    "PLN-AC9": ((START, "on a trip back to an existing plan, when this prompt carries the reason of the visit"),
                (START, "start from that reason and the plan you have"),
                (START, "a visit with no plan yet, or with no reason of the visit, starts from the hand-off's "
                        "reading list")),
    "PLN-AC10": ((START, "open the triage note, the hand-off, a spec or code only for what the reason names or a "
                         "changed row needs, and only by the ranges needed"),),
    "PLN-AC11": ((START, "open each rule file you must follow, as on any visit"),),
    "PLN-AC12": ((START, "a trip back whose reason concerns only completed marks may skip reading the triage note, "
                         "the hand-off, the specs and the code"),),
    "PLN-AC13": ((ROWS, "on a trip back, a complex plan that already has its rows keeps them and their marks: edit "
                        "it in place"),
                 (ROWS, "the expand step writes the rows")),
}


def lacking(criterion: str, prompts: Path = PROMPTS) -> list[str]:
    """The phrases of the criterion that the prompts folder lacks in the step that must hold them."""
    steps = _steps(prompts)
    if steps is None:
        return [f"no plan prompt in {prompts}"]
    return [phrase for first_words, phrase in SAYS[criterion] if phrase not in steps.get(_number(first_words), "")]


def _copy_without(tmp_path: Path, phrase: str) -> Path:
    dest = tmp_path / "prompts"
    shutil.copytree(PROMPTS, dest)
    pattern = re.compile(r"\s+".join("`?" + re.escape(w) + "`?" for w in phrase.split()), re.IGNORECASE)
    file = dest / "plan.md"
    file.write_text(pattern.sub("", file.read_text(encoding="utf-8")), encoding="utf-8")
    return dest


def _prove(criterion: str, tmp_path: Path) -> None:
    assert lacking(criterion) == [], criterion
    for n, (_, phrase) in enumerate(SAYS[criterion]):
        dest = _copy_without(tmp_path / f"without-{n}", phrase)
        assert lacking(criterion, dest) == [phrase], (criterion, phrase)
    empty = tmp_path / "empty"
    empty.mkdir()
    assert len(lacking(criterion, empty)) == 1


def _sentences(prompts: Path = PROMPTS) -> list[str]:
    text = _norm((prompts / "plan.md").read_text(encoding="utf-8"))
    return [s for s in re.split(r"(?<=\.)\s+", text) if s]


def _repeated(prompts: Path = PROMPTS) -> list[str]:
    sentences = _sentences(prompts)
    return sorted({s for s in sentences if sentences.count(s) > 1})


# (a fragment of the sentence that names a step, the first words of the step it must name)
REFERENCES: tuple[tuple[str, str], ...] = (
    ("starts from the hand-off's reading list (step", TRIAGE),
    ("its code in step", CODE),
    ("is read in step", CODE),
    ("by the call rule of step", CALLS),
)


def _reference_problems(prompts: Path = PROMPTS) -> list[str]:
    """What is wrong with the step numbers of the prompt: a number out of order or used twice, a reference that names
    another step than the sentence means, a mention that no reference of the table covers."""
    steps = _steps(prompts)
    if steps is None:
        return [f"no plan prompt in {prompts}"]
    text = _norm((prompts / "plan.md").read_text(encoding="utf-8"))
    problems: list[str] = []
    raw = (prompts / "plan.md").read_text(encoding="utf-8").split("## Procedure", 1)[1].split("\n## ", 1)[0]
    listed = [int(m) for m in re.findall(r"^(\d+)\. ", raw, re.MULTILINE)]
    if listed != list(range(1, len(listed) + 1)):
        problems.append(f"steps are numbered {listed}")
    mentioned = sorted(int(m) for m in re.findall(r"\bstep (\d+)", text))
    expected: list[int] = []
    for fragment, first_words in REFERENCES:
        match = re.search(re.escape(fragment) + r"\s*(\d+)", text)
        if match is None:
            problems.append(f"no sentence says {fragment!r}")
            continue
        expected.append(_number(first_words))
        if int(match.group(1)) != _number(first_words):
            problems.append(f"{fragment!r} names step {match.group(1)}, the step is {_number(first_words)}")
    if mentioned != sorted(expected):
        problems.append(f"steps named {mentioned}, steps the table expects {sorted(expected)}")
    return problems


def test_pln_ac1_the_complexity_is_stated_from_the_signs_before_code_is_read(tmp_path: Path) -> None:  # PLN-AC1, AC 1, AC 5
    _prove("PLN-AC1", tmp_path)


def test_pln_ac2_the_complexity_step_comes_before_the_code_step() -> None:  # PLN-AC2, AC 1, AC 5
    assert _number(COMPLEXITY) < _number(CODE)
    assert _number(TRIAGE) < _number(COMPLEXITY)


def test_pln_ac3_a_complex_plan_leaves_the_row_level_searches_to_the_expand_step(tmp_path: Path) -> None:  # PLN-AC3, AC 1, AC 5
    _prove("PLN-AC3", tmp_path)


def test_pln_ac4_the_prompt_says_the_expand_step_reads_the_code_itself(tmp_path: Path) -> None:  # PLN-AC4, AC 1, AC 5
    _prove("PLN-AC4", tmp_path)


def test_pln_ac5_a_simple_plan_reads_the_code_of_its_rows_and_searches_the_pinning_tests(tmp_path: Path) -> None:  # PLN-AC5, AC 1, AC 5
    _prove("PLN-AC5", tmp_path)


def test_pln_ac6_the_prompt_spends_a_call_only_where_it_adds_a_fact(tmp_path: Path) -> None:  # PLN-AC6, AC 2, AC 5
    _prove("PLN-AC6", tmp_path)


def test_pln_ac7_the_prompt_gives_the_reason_every_call_replays_the_context(tmp_path: Path) -> None:  # PLN-AC7, AC 2, AC 5
    _prove("PLN-AC7", tmp_path)


def test_pln_ac8_no_sentence_of_the_prompt_appears_twice(tmp_path: Path) -> None:  # PLN-AC8, AC 2, AC 4
    assert _repeated() == []
    sentences = _sentences()
    dest = tmp_path / "prompts"
    shutil.copytree(PROMPTS, dest)
    file = dest / "plan.md"
    file.write_text(file.read_text(encoding="utf-8") + "\n" + sentences[len(sentences) // 2] + "\n", encoding="utf-8")
    assert _repeated(dest) == [sentences[len(sentences) // 2]]


def test_pln_ac9_a_trip_back_starts_from_the_reason_and_the_plan(tmp_path: Path) -> None:  # PLN-AC9, AC 3, AC 5
    _prove("PLN-AC9", tmp_path)


def test_pln_ac10_a_trip_back_opens_a_document_or_code_only_for_the_reason_or_a_changed_row(tmp_path: Path) -> None:  # PLN-AC10, AC 3, AC 5
    _prove("PLN-AC10", tmp_path)


def test_pln_ac11_a_trip_back_opens_the_rule_files_as_any_visit_does(tmp_path: Path) -> None:  # PLN-AC11, AC 3, AC 5
    _prove("PLN-AC11", tmp_path)
    steps = _steps()
    assert steps is not None
    skip = [s for s in re.split(r"(?<=\.)\s+", steps[_number(START)]) if "may skip" in s]
    assert len(skip) == 1 and "rule" not in skip[0], skip


def test_pln_ac12_a_marks_only_trip_back_may_skip_the_named_reads_and_no_rule_file(tmp_path: Path) -> None:  # PLN-AC12, AC 3, AC 5
    _prove("PLN-AC12", tmp_path)
    steps = _steps()
    assert steps is not None
    skip = [s for s in re.split(r"(?<=\.)\s+", steps[_number(START)]) if "concerns only completed marks" in s]
    assert len(skip) == 1 and "rule" not in skip[0], skip


def test_pln_ac13_a_trip_back_keeps_the_rows_of_a_complex_plan(tmp_path: Path) -> None:  # PLN-AC13, AC 3, AC 5
    _prove("PLN-AC13", tmp_path)


def test_pln_ac14_each_step_number_the_prompt_names_is_the_number_of_the_step_it_means(tmp_path: Path) -> None:  # PLN-AC14, AC 1, AC 5
    assert _reference_problems() == []
    dest = tmp_path / "prompts"
    shutil.copytree(PROMPTS, dest)
    file = dest / "plan.md"
    text = file.read_text(encoding="utf-8")
    steps = _steps()
    assert steps is not None
    wrong = _number(TRIAGE) + 1
    file.write_text(re.sub(r"(reading list \(step )\d+", rf"\g<1>{wrong}", text), encoding="utf-8")
    assert len(_reference_problems(dest)) >= 1
    file.write_text(text.replace("\n2. ", "\n3. ", 1), encoding="utf-8")
    assert len(_reference_problems(dest)) >= 1
    empty = tmp_path / "empty"
    empty.mkdir()
    assert len(_reference_problems(empty)) == 1


def test_the_rules_that_stand_are_in_the_prompt_once_each() -> None:  # AC 4
    text = _norm((PROMPTS / "plan.md").read_text(encoding="utf-8"))
    for phrase in ("start from the hand-off's reading list",
                   "open another file only for what the list does not answer",
                   "saying in section 0 of the plan which extra file you opened and why",
                   "say that the discovery output is at fault",
                   "every numbered acceptance criterion of the triage note is named by at least one requirement",
                   "tempergraph.commands.json",
                   "a list item that begins with none"):
        assert text.count(phrase) == 1, phrase


def test_pln_ids_are_each_defined_once_in_a_spec_within_its_limits() -> None:  # AC 7
    texts = {f: f.read_text(encoding="utf-8") for f in sorted(SPECS.glob("*.spec.md"))}
    spec = SPECS / "plan.spec.md"
    for n in range(1, 12):
        headings = [f.name for f, t in texts.items() if re.search(rf"^### PLN-B{n} ", t, re.MULTILINE)]
        assert headings == ["plan.spec.md"], (n, headings)
        assert len(re.findall(rf"^### PLN-B{n} ", texts[spec], re.MULTILINE)) == 1
    for n in range(1, 15):
        defined = [f.name for f, t in texts.items() if re.search(rf"^- PLN-AC{n} \(PLN-B\d+\):", t, re.MULTILINE)]
        assert defined == ["plan.spec.md"], (n, defined)
        assert len(re.findall(rf"^- PLN-AC{n} ", texts[spec], re.MULTILINE)) == 1
    text = texts[spec]
    assert len(text.splitlines()) <= 400
    assert len(text.encode("utf-8")) <= 30_720
    positions = [text.index(h) for h in ("## 1. Overview", "## 6. Acceptance criteria", "## 7. Package facts")]
    assert positions == sorted(positions)
    depends = text.split("## Depends on", 1)[1].split("\n## ", 1)[0]
    assert "prompt-rendering.spec.md" in depends
