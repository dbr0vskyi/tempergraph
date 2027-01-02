"""What the rule files say about where a value stands and what a criterion states (RLF-B1 to RLF-B10).
Each phrase is matched in lower case with spacing ignored, inside the section of the rule file that holds it."""

from __future__ import annotations

import importlib
import re
import shutil
from pathlib import Path

from tempergraph.package.loader import load_package

ROOT = Path(__file__).resolve().parents[1]
load_package(ROOT)  # puts the package's own modules on the import path
fmt = importlib.import_module("tgwf_temperspec.specfmt")
RULES = ROOT / "rules"
SPEC_SECTIONS = ("Behaviours", "General rules, not cases", "Acceptance criteria")

# criterion -> the phrases that the spec rule holds
SAYS: dict[str, tuple[str, ...]] = {
    "RLF-AC1": ("a value the capability itself defines stands once, in the behaviour that owns it",
                "every other line names that behaviour or the value's name"),
    "RLF-AC2": ("a value a person can change is named as the setting, with its default",),
    "RLF-AC3": ("a value another spec, a rule file or an outside party owns is named by that owner and is not restated",),
    "RLF-AC4": ("a value that only illustrates a rule stands only in a scenario",),
    "RLF-AC5": ("a list of an algorithm's tuning values is not an observable rule",
                "the behaviour states what the algorithm guarantees"),
    "RLF-AC6": ("a criterion states the property a test decides, in the terms of its behaviour",
                "is not a copy of one of the behaviour's scenarios"),
    "RLF-AC7": ("the test holds the numbers it uses and takes the rule's value from the value's owner",),
    "RLF-AC8": ("a measuring tolerance belongs in the criterion that a test decides with and not in the behaviour sentence",),
}
AC_OF_TASK = {"RLF-AC1": 1, "RLF-AC2": 1, "RLF-AC3": 1, "RLF-AC4": 1, "RLF-AC5": 1,
              "RLF-AC6": 2, "RLF-AC7": 2, "RLF-AC8": 2}

VALUES_SAYS = ("one line for each limit, default, name or fixed wording",
               "the value's kind",
               "where its owner was found",
               "none found")


def _norm(text: str) -> str:
    return " ".join(text.split()).lower()


def _sections(text: str, names: tuple[str, ...]) -> str:
    parts = re.split(r"^## ", text, flags=re.MULTILINE)
    return "\n".join(p for p in parts if p.split("\n", 1)[0].strip() in names)


def _spec_text(rules: Path) -> str | None:
    path = rules / "spec.rule.md"
    if not path.is_file():
        return None
    return _norm(_sections(path.read_text(encoding="utf-8"), SPEC_SECTIONS))


def lacking(criterion: str, rules: Path = RULES) -> list[str]:
    text = _spec_text(rules)
    if text is None:
        return ["no spec.rule.md"]
    return [p for p in SAYS[criterion] if p not in text]


def _copy_without(tmp_path: Path, phrase: str) -> Path:
    dest = tmp_path / "rules"
    shutil.copytree(RULES, dest)
    pattern = re.compile(r"\s+".join(re.escape(w) for w in phrase.split()), re.IGNORECASE)
    file = dest / "spec.rule.md"
    file.write_text(pattern.sub("", file.read_text(encoding="utf-8")), encoding="utf-8")
    return dest


def _prove(criterion: str, tmp_path: Path) -> None:
    assert lacking(criterion) == [], criterion
    for n, phrase in enumerate(SAYS[criterion]):
        dest = _copy_without(tmp_path / f"without-{n}", phrase)
        assert lacking(criterion, dest) == [phrase], (criterion, phrase)
    empty = tmp_path / "empty"
    empty.mkdir()
    assert len(lacking(criterion, empty)) == 1


def _blocks(name: str) -> list[str]:
    text = (RULES / name).read_text(encoding="utf-8")
    return re.findall(r"```markdown\n(.*?)```", text, flags=re.DOTALL)


def _block_starting(name: str, first_line: str) -> str:
    found = [b for b in _blocks(name) if b.lstrip().startswith(first_line)]
    assert len(found) == 1, (name, first_line)
    return found[0]


def test_rlf_ac1_the_spec_rule_says_a_defined_value_stands_once(tmp_path: Path) -> None:  # RLF-AC1, AC 1
    _prove("RLF-AC1", tmp_path)


def test_rlf_ac2_the_spec_rule_says_a_setting_is_named_with_its_default(tmp_path: Path) -> None:  # RLF-AC2, AC 1
    _prove("RLF-AC2", tmp_path)


def test_rlf_ac3_the_spec_rule_says_an_owned_value_is_named_by_its_owner(tmp_path: Path) -> None:  # RLF-AC3, AC 1
    _prove("RLF-AC3", tmp_path)


def test_rlf_ac4_the_spec_rule_says_an_illustration_stands_only_in_a_scenario(tmp_path: Path) -> None:  # RLF-AC4, AC 1
    _prove("RLF-AC4", tmp_path)


def test_rlf_ac5_the_spec_rule_says_a_tuning_list_is_no_rule(tmp_path: Path) -> None:  # RLF-AC5, AC 1
    _prove("RLF-AC5", tmp_path)


def test_rlf_ac6_the_spec_rule_says_a_criterion_states_the_property(tmp_path: Path) -> None:  # RLF-AC6, AC 2
    _prove("RLF-AC6", tmp_path)


def test_rlf_ac7_the_spec_rule_says_the_test_holds_the_numbers(tmp_path: Path) -> None:  # RLF-AC7, AC 2
    _prove("RLF-AC7", tmp_path)


def test_rlf_ac8_the_spec_rule_says_a_tolerance_belongs_in_the_criterion(tmp_path: Path) -> None:  # RLF-AC8, AC 2
    _prove("RLF-AC8", tmp_path)


def _templates() -> dict[str, str]:
    out: dict[str, str] = {}
    for rule in sorted(RULES.glob("*.rule.md")):
        out.update(fmt.rule_templates(rule.name.split(".")[0], rule.read_text(encoding="utf-8")))
    return out


def test_rlf_ac9_the_examples_state_each_limit_once_in_its_owner(tmp_path: Path) -> None:  # RLF-AC9, AC 3
    # the checks run twice: on the examples inside the rule files, then on the templates generated from them
    templates = _templates()
    spec_template = templates["spec.template.md"]
    assert spec_template.startswith("# <Capability name>")
    for label, spec, plan, triage, decisions in (
        ("rule files", _block_starting("spec.rule.md", "# <Capability name>"),
         _block_starting("plan.rule.md", "---\ntask: TASK-12"),
         _block_starting("task-notes.rule.md", "# Triage: TASK-12"),
         _block_starting("task-notes.rule.md", "## Gaps")),
        ("templates", spec_template, templates["plan.template.md"], templates["triage.template.md"], None),
    ):
        _examples_state_each_limit_once(label, spec, plan, triage, decisions)
    # a generated template that drifted from its example (a second number of the limit) is reported
    drifted = spec_template.replace("idle limit", "idle limit of 45 minutes", 1)
    assert re.findall(r"\b\d+\b", drifted) != ["30"]


def _examples_state_each_limit_once(label: str, spec: str, plan: str, triage: str, decisions: str | None) -> None:
    # the example spec: the idle limit's number stands once, in the behaviour sentence, as a setting with its default
    numbers = re.findall(r"\b\d+\b", spec)
    assert numbers == ["30"], numbers
    (sentence,) = [ln for ln in spec.splitlines() if "30" in ln]
    assert sentence.startswith("WHEN ") and "SHALL" in sentence and "default" in sentence
    scenarios = [ln for ln in spec.splitlines() if ln.startswith("- GIVEN")]
    criteria = [ln for ln in spec.splitlines() if re.match(r"- SES-AC\d+ ", ln)]
    assert scenarios and criteria
    assert all(not re.search(r"\d", re.sub(r"\bSES-[A-Z]+\d+\b", "", ln)) for ln in scenarios + criteria)
    assert all("idle limit" in ln for ln in scenarios + criteria)
    # the criterion is no copy of a scenario
    assert all(c.split(": ", 1)[1] not in " ".join(scenarios) for c in criteria)
    # the plan example names the limit and holds no number of it
    assert not re.search(r"\b(30|31|29)\b", plan), label
    rows = [ln for ln in plan.splitlines() if re.match(r"\| (R1|1\.1|1\.2) ", ln)]
    assert len(rows) == 3 and all("idle limit" in ln for ln in rows), label
    # the triage example: the criterion holds no number of the limit; the options of the owner decision hold it once
    criterion = next(ln for ln in triage.splitlines() if ln.startswith("1. "))
    assert "idle limit" in criterion and not re.search(r"\d", criterion.split(". ", 1)[1]), label
    assert not re.search(r"\b30\b", triage), label
    if decisions is not None:  # the owner-decision example is a fragment, so no template holds it
        with_number = [ln for ln in decisions.splitlines() if re.search(r"\b30\b", ln)]
        assert len(with_number) == 1 and "Options:" in with_number[0], with_number


def test_rlf_ac10_the_hand_off_rule_describes_the_values_section() -> None:  # RLF-AC10, AC 4
    text = (RULES / "task-notes.rule.md").read_text(encoding="utf-8")
    hand_off = text.split("## Hand-off", 1)[1].split("## Code report", 1)[0]
    description = _norm(hand_off.split("```", 2)[2])
    for phrase in VALUES_SAYS:
        assert phrase in description, phrase
    example = _block_starting("task-notes.rule.md", "# Hand-off: TASK-12")
    headings = re.findall(r"^## (.+)$", example, flags=re.MULTILINE)
    assert "Values" in headings
    assert headings.index("Inferred behaviours") < headings.index("Values") < headings.index("Open questions")
    section = example.split("## Values\n", 1)[1].split("\n## ", 1)[0]
    lines = [ln for ln in section.splitlines() if ln.startswith("- ")]
    assert lines
    assert any(re.search(r"\b(defined|setting|owned elsewhere|tuning)\b", ln)
               and (re.search(r"`[^`]+` \(lines \d+-\d+\)", ln) or "none found" in ln) for ln in lines)
    # the limits category asks which kind each number is
    assert re.search(r"`limits`[^\n]*which kind", text)
    # removal: the words are absent from a text without the section
    assert "## values" not in _norm(text.replace("## Values", ""))
