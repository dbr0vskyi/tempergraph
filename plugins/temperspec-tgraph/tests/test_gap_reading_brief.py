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


# -- a claim of absence follows a search the claim names (GRB-B4 to GRB-B7) ----------------------------------------

RETRY_HEADING = "## The previous attempt was not accepted"
PACKAGE = Path(__file__).resolve().parent.parent


def _attempts(tmp_path: Path) -> tuple[str, str]:
    """The brief of a first attempt and the brief of a retry (the part before the section the engine appends)."""
    ex = gfc.Script({"G1": [gfc.BAD_ID, gfc.GOOD]}, gaps=2)  # the first reply fails the check, the second passes
    out, _, _ = gfc._start(tmp_path, ex)
    assert out.exit_code.name == "FINISHED", getattr(out, "message", None)
    first, retry = [str(s["prompt"]) for s in ex.sessions if (s["kind"], s["unit"], s["item"]) == ("step", "read_gap", "G1")]
    assert RETRY_HEADING not in first and RETRY_HEADING in retry
    return first, retry.split(RETRY_HEADING)[0]


def _procedure(brief: str) -> str:
    for part in re.split(r"(?m)^## ", brief):
        if part.startswith("Procedure"):
            return part
    raise AssertionError("the brief has no procedure")


def _fold(text: str) -> str:
    return " ".join(text.split()).lower()


def _missing(text: str, phrases: list[str]) -> list[str]:
    folded = _fold(text)
    return [p for p in phrases if p not in folded]


def _without_step_8(procedure: str) -> str:
    return re.sub(r"(?ms)^8\. .*?(?=^## |\Z)", "", procedure)


def test_grb_ac4_the_brief_of_each_attempt_asks_for_a_search_before_a_claim_of_absence(tmp_path: Path) -> None:
    # GRB-AC4, AC 1, AC 2
    phrases = [
        "search the claim's own words and other names for the same thing across every kind of file the workspace holds",
        "read around each hit that bears on the claim",
        "carry such a claim over from an earlier attempt",
        "`not answered:` line is one",
        "a real one for the subject",
    ]
    first, retry = _attempts(tmp_path)
    for brief in (first, retry):
        procedure = _procedure(brief)
        assert _missing(procedure, phrases) == []
        assert _missing(_without_step_8(procedure), phrases) == phrases  # the same check fails when the rule is absent


def test_grb_ac5_a_claim_of_absence_names_its_search_and_goes_no_wider(tmp_path: Path) -> None:  # GRB-AC5, AC 1, AC 2
    phrases = [
        "the terms and folders you searched in one sentence",
        "no wider than that search",
        "write what the files you opened show instead of the claim",
    ]
    first, retry = _attempts(tmp_path)
    for brief in (first, retry):
        procedure = _procedure(brief)
        assert _missing(procedure, phrases) == []
        assert _missing(_without_step_8(procedure), phrases) == phrases


def test_grb_ac6_reading_stops_only_after_the_claims_of_absence_have_passed_the_rule(tmp_path: Path) -> None:
    # GRB-AC6, AC 1, AC 2
    phrases = ["stop only after", "claim of absence", "step 8"]
    first, retry = _attempts(tmp_path)
    for brief in (first, retry):
        item = re.search(r"(?ms)^2\. .*?(?=^3\. )", _procedure(brief))
        assert item is not None
        assert _missing(item.group(0), phrases) == []
    old = "Read narrowly: search for ids and names first, and stop once the row has its answer."
    assert _missing(old, phrases) == phrases


def _item(brief: str, n: int) -> str:
    """The numbered item `n` of the procedure: from its number to the next numbered item or the end."""
    match = re.search(rf"(?ms)^{n}\. .*?(?=^\d+\. |\Z)", _procedure(brief))
    assert match is not None, f"the procedure has no item {n}"
    return match.group(0)


def _retry_paragraph(brief: str) -> str:
    for part in re.split(r"(?m)^## ", brief):
        if part.startswith("When a previous attempt was not accepted"):
            return part
    raise AssertionError("the brief has no paragraph on a previous attempt")


def test_grb_ac7_a_citation_comes_from_a_place_the_session_opened(tmp_path: Path) -> None:
    # GRB-AC7, AC 1, AC 2
    step = [
        "open each file it cites in a code span outside `not read:` with the read tool at the lines it cites",
        "copy the lines and ids from what you opened",
        "never from a search hit or from an earlier attempt",
        "opens every place you cite and refuses a citation whose file, lines or id the place does not hold",
    ]
    search = ["a search finds a place and the read tool opens it"]
    clause = ["a file listed as not read that exists is opened with the read tool and cited"]
    old_step_2 = (
        "2. Read the code the row concerns. Read narrowly: search for ids and names first, read the line ranges "
        "you need instead of whole files, and stop only after the row has its answer and each claim of absence "
        "in it has passed step 8."
    )
    first, retry = _attempts(tmp_path)
    for brief in (first, retry):
        procedure = _procedure(brief)
        assert _missing(_item(brief, 9), step) == []
        assert _missing(re.sub(r"(?ms)^9\. .*?(?=^## |\Z)", "", procedure), step) == step  # item 9 cut
        assert _missing(_item(brief, 2), search) == []
        assert _missing(old_step_2, search) == search  # item 2 as it read before
        paragraph = _retry_paragraph(brief)
        assert _missing(paragraph, clause) == []
        stale = paragraph.replace(clause[0], "a file listed as not read that exists is read and cited")
        assert _missing(stale, clause) == clause  # the clause as it read before
        assert brief.index("\n9. ") < brief.index("## What a program checks")  # outside the counted section
    sentences = [s for s in (_fold(x) for x in re.split(r"\.\s", first)) if len(s.split()) >= 8]
    assert len(sentences) == len(set(sentences))  # no sentence of eight words or more stands twice
    text = (PACKAGE / "prompts" / "read_gap.md").read_text(encoding="utf-8")
    braces = set(re.findall(r"\{[^}]*\}", text))
    assert braces == {"{task_id}", "{triage_note}", "{item_id}", "{item}"}


def test_ac4_the_spec_of_the_brief_stays_within_its_budget_and_each_behaviour_has_a_criterion() -> None:  # AC 4
    path = PACKAGE / "docs" / "specs" / "gap-reading-brief.spec.md"
    text = path.read_text(encoding="utf-8")
    assert len(text.splitlines()) <= 400 and len(text.encode("utf-8")) <= 30720
    behaviours = re.findall(r"(?m)^### (GRB-B\d+) ", text)
    assert behaviours == [f"GRB-B{n}" for n in range(1, 9)]
    criteria = re.findall(r"(?m)^- (GRB-AC\d+) \(([^)]*)\):", text)
    assert [c[0] for c in criteria] == [f"GRB-AC{n}" for n in range(1, 8)]
    named = {b.strip() for _, ids in criteria for b in ids.split(",")}
    assert set(behaviours) <= named


def test_ac3_the_checked_section_the_size_of_the_finding_and_the_markers_stay(tmp_path: Path) -> None:  # AC 3
    first, retry = _attempts(tmp_path)
    for brief in (first, retry):
        assert _non_blank(_section(brief)) <= 20
    brief_file = (PACKAGE / "prompts" / "read_gap.md").read_text(encoding="utf-8")
    sizes = re.findall(r"at most ([\d,]+) characters", brief_file)
    assert sizes and sizes[0] == "2,400"
    for marker in ("Answered:", "Not answered:", "Reach:"):
        assert marker in brief_file
    step = brief_file.index("8. Before you write that nothing exists")
    assert step < brief_file.index("## What a program checks")  # the new step is outside the counted section
