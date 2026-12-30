"""How the discovery prompt tells the session to reread what it wrote and to keep no copied example value (DIS-B1 to DIS-B4).
Each phrase is matched in lower case with spacing ignored, inside the numbered step of the prompt that holds it."""

from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROMPTS = ROOT / "prompts"
SPECS = ROOT / "docs" / "specs"
STEP = 7

# criterion -> the phrases that step 7 of prompts/discovery.md holds
SAYS: dict[str, tuple[str, ...]] = {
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
    """Step `number` of the discovery prompt with its indented sub-items, or None when the prompt or the step is absent."""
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
    """The phrases of the criterion that the prompts folder lacks in step 7."""
    step = _step(STEP, prompts)
    if step is None:
        return [f"no step {STEP} in {prompts / 'discovery.md'}"]
    return [p for p in SAYS[criterion] if p not in step]


def _copy_without(tmp_path: Path, phrase: str) -> Path:
    dest = tmp_path / "prompts"
    shutil.copytree(PROMPTS, dest)
    pattern = re.compile(r"\s+".join(re.escape(w) for w in phrase.split()), re.IGNORECASE)
    file = dest / "discovery.md"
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


CALL_STEP = 6

# criterion -> the phrases that step 6 of prompts/discovery.md holds
SAYS_CALLS: dict[str, tuple[str, ...]] = {
    "DIS-AC8": ("spend a call only where it adds a fact",
                "read a file by the one range it needs and not in adjacent slices",
                "make the changes you know for a file in one edit and not in a run of one-line edits",
                "leave measuring a limit to the check, which reports every size"),
    "DIS-AC9": ("every call replays the whole context, so a call that adds no fact costs as much as one that does",),
}


def _lacking_in_step6(criterion: str, prompts: Path = PROMPTS) -> list[str]:
    step = _step(CALL_STEP, prompts)
    if step is None:
        return [f"no step {CALL_STEP} in {prompts / 'discovery.md'}"]
    return [p for p in SAYS_CALLS[criterion] if p not in step]


def _prove_step6(criterion: str, tmp_path: Path) -> None:
    assert _lacking_in_step6(criterion) == [], criterion
    for n, phrase in enumerate(SAYS_CALLS[criterion]):
        dest = _copy_without(tmp_path / f"without-{n}", phrase)
        assert _lacking_in_step6(criterion, dest) == [phrase], (criterion, phrase)
    empty = tmp_path / "empty"
    empty.mkdir()
    assert len(_lacking_in_step6(criterion, empty)) == 1


def _sentences(*numbers: int) -> list[str]:
    found: list[str] = []
    for number in numbers:
        step = _step(number)
        assert step is not None, number
        found += re.split(r"(?<=\.)\s+", step)
    return found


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


def test_dis_ac1_the_prompt_rereads_each_behaviour_with_its_scenarios_criteria_and_purpose(tmp_path: Path) -> None:  # DIS-AC1, AC 1, AC 3
    _prove("DIS-AC1", tmp_path)


def test_dis_ac2_the_prompt_rewrites_what_only_makes_sense_next_to_the_task(tmp_path: Path) -> None:  # DIS-AC2, AC 1, AC 3
    _prove("DIS-AC2", tmp_path)


def test_dis_ac3_the_prompt_replaces_a_copied_example_value(tmp_path: Path) -> None:  # DIS-AC3, AC 1, AC 3
    _prove("DIS-AC3", tmp_path)


def test_dis_ac4_the_prompt_keeps_a_value_the_capability_defines(tmp_path: Path) -> None:  # DIS-AC4, AC 2, AC 3
    _prove("DIS-AC4", tmp_path)


def test_dis_ac8_the_prompt_spends_a_call_only_where_it_adds_a_fact(tmp_path: Path) -> None:  # DIS-AC8, AC 2, AC 4
    _prove_step6("DIS-AC8", tmp_path)


def test_dis_ac9_the_prompt_gives_the_reason_every_call_replays_the_context(tmp_path: Path) -> None:  # DIS-AC9, AC 2, AC 4
    _prove_step6("DIS-AC9", tmp_path)


def test_steps_5_6_7_and_11_keep_their_rules_and_repeat_no_sentence() -> None:  # AC 3, DIS-AC4
    sentences = _sentences(5, 6, 7, 11)
    assert len(sentences) == len(set(sentences)), [s for s in sentences if sentences.count(s) > 1]
    step6, step7, step11 = _step(6) or "", _step(7) or "", _step(11) or ""
    for phrase in ("the engine allows only a few calls in an attempt",
                   "after the last document and the hand-off are written, make the first call",
                   "mend every failing finding of a call before you call the preview again",
                   "after it mend only a finding that call listed"):
        assert phrase in step11, phrase
        assert phrase not in step6, phrase
    assert "spend each call only when there is something to check" in step11
    for criterion in ("DIS-AC1", "DIS-AC2", "DIS-AC3", "DIS-AC4"):
        assert lacking(criterion) == [], criterion
    assert "make the first call" not in step7


def test_the_other_steps_keep_their_rules_and_no_sentence_is_repeated() -> None:  # AC 4
    sentences = _sentences(5, 6, 7, 11)
    assert len(sentences) == len(set(sentences)), [s for s in sentences if sentences.count(s) > 1]
    step5, step6, step11 = _step(5) or "", _step(6) or "", _step(11) or ""
    assert "leave the task's own wording, its example values, its history" in step5
    for phrase in ("one `when … shall` sentence of at most 500 characters",
                   "as the spec rule's `general rules, not cases` says"):
        assert phrase in step6, phrase
    for phrase in ("the engine allows only a few calls in an attempt",
                   "after the last document and the hand-off are written, make the first call",
                   "mend every failing finding of a call before you call the preview again"):
        assert phrase in step11, phrase


def test_the_sentence_about_the_judge_is_borne_out_by_its_criterion_and_brief() -> None:
    outcome = _norm((ROOT / "outcome.json").read_text(encoding="utf-8"))
    assert ("a scenario carries a value copied from the task or a fixture that could be replaced "
            "by an illustrative one without loss") in outcome
    brief = _norm((ROOT / "judges" / "discovery.md").read_text(encoding="utf-8"))
    assert "copies a test fixture into a scenario" in brief


def test_each_behaviour_is_defined_once_with_its_criterion_in_a_spec_within_its_limits() -> None:  # AC 6
    texts = {f: f.read_text(encoding="utf-8") for f in sorted(SPECS.glob("*.spec.md"))}
    spec = SPECS / "discovery.spec.md"
    for n in range(1, 5):
        headings = [f.name for f, t in texts.items() if re.search(rf"^### DIS-B{n} ", t, re.MULTILINE)]
        assert headings == ["discovery.spec.md"], (n, headings)
        defined = [f.name for f, t in texts.items()
                   if re.search(rf"^- DIS-AC{n} \(DIS-B{n}\):", t, re.MULTILINE)]
        assert defined == ["discovery.spec.md"], (n, defined)
        assert len(re.findall(rf"^- DIS-AC{n} ", texts[spec], re.MULTILINE)) == 1
        assert len(re.findall(rf"^### DIS-B{n} ", texts[spec], re.MULTILINE)) == 1
    text = texts[spec]
    assert len(text.splitlines()) <= 400
    assert len(text.encode("utf-8")) <= 30_720
    positions = [text.index(h) for h in ("## 1. Overview", "## 6. Acceptance criteria", "## 7. Package facts")]
    assert positions == sorted(positions)
    depends = text.split("## Depends on", 1)[1].split("\n## ", 1)[0]
    assert "`triage.spec.md`" in depends


def test_dis_b5_and_dis_b6_are_each_defined_once_with_their_criteria() -> None:  # AC 6, DIS-AC5, DIS-AC8
    texts = {f: f.read_text(encoding="utf-8") for f in sorted(SPECS.glob("*.spec.md"))}
    spec = SPECS / "discovery.spec.md"
    for behaviour, criteria in ((5, (5, 6, 7)), (6, (8, 9))):
        headings = [f.name for f, t in texts.items() if re.search(rf"^### DIS-B{behaviour} ", t, re.MULTILINE)]
        assert headings == ["discovery.spec.md"], (behaviour, headings)
        assert len(re.findall(rf"^### DIS-B{behaviour} ", texts[spec], re.MULTILINE)) == 1
        for n in criteria:
            defined = [f.name for f, t in texts.items() if re.search(rf"^- DIS-AC{n} ", t, re.MULTILINE)]
            assert defined == ["discovery.spec.md"], (n, defined)
            assert len(re.findall(rf"^- DIS-AC{n} ", texts[spec], re.MULTILINE)) == 1
            assert re.search(rf"^- DIS-AC{n} \(DIS-B{behaviour}\):", texts[spec], re.MULTILINE), n
    assert len(texts[spec].splitlines()) <= 400
    assert len(texts[spec].encode("utf-8")) <= 30_720


def test_the_size_criteria_and_the_judge_brief_stay_as_they_are() -> None:  # AC 5
    outcome = json.loads((ROOT / "outcome.json").read_text(encoding="utf-8"))
    brief = (ROOT / "judges" / "discovery.md").read_text(encoding="utf-8")
    expected = {
        "ts-dis-budget": ("blocker",
                          "Every spec the discovery step wrote is within the repository's spec budget: "
                          "at most 400 lines and at most 30 KB (30,720 bytes)"),
        "ts-dis-wording": ("warning",
                           "A behaviour sentence over 500 characters, a word two readers could measure differently "
                           "or a placeholder that discovery put into a spec reaches the judge as a lead"),
        "ts-dis-adrlead": ("warning",
                           "A decision record the discovery step created, or changed when the base branch does not "
                           "hold it as accepted (ABH-B9), that is over about 10 KB, or whose `Revisit when` names "
                           "nothing observable, reaches the judge as a lead"),
    }
    for cid, (severity, text) in expected.items():
        found = _find(outcome, "id", cid)
        assert len(found) == 1, cid
        assert found[0]["severity"] == severity and found[0]["verified_by"] == "check", cid
        assert found[0]["text"] == text, cid
        assert found[0]["verifier"] == {"check": "tgwf_temperspec.checks:discovery_check"}, cid
    for cid in ("ts-dis-size", "ts-dis-sizes", "ts-dis-report", "ts-dis-calls-size"):
        assert _find(outcome, "id", cid) == [], cid
    assert "`ts-dis-adrlead` points at lines to read" in brief
    assert "Check findings under `ts-dis-literal`, `ts-dis-wording` and `ts-dis-depends` point at lines to read" in brief


def test_the_generality_criterion_its_scale_and_the_judge_brief_stay_as_they_are() -> None:  # AC 5
    outcome = json.loads((ROOT / "outcome.json").read_text(encoding="utf-8"))
    general = _find(outcome, "id", "ts-dis-general")
    assert len(general) == 1
    criterion = general[0]
    assert criterion["severity"] == "blocker" and criterion["verified_by"] == "judge"
    assert criterion["check_method"] == (
        "Read each new or changed behaviour and its scenarios against the spec rule's `General rules, not cases` "
        "and its wording rules, and against the triage note to see what of the task's own case was copied in")
    assert criterion["verifier"]["scale"]["partial"] == (
        "each behaviour states a rule, but a scenario carries a value copied from the task or a fixture "
        "that could be replaced by an illustrative one without loss")
    literal = _find(outcome, "id", "ts-dis-literal")
    assert len(literal) == 1
    assert literal[0]["severity"] == "warning" and literal[0]["verified_by"] == "check"
    brief = (ROOT / "judges" / "discovery.md").read_text(encoding="utf-8")
    for line in ("For each new or changed behaviour: it must read as a general rule of its capability",
                 "copies a test fixture into a scenario"):
        assert line in brief, line
