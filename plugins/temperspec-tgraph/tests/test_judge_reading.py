"""What the judges of the workflow are told to read and to quote (spec judge-reading, JRD-*): the evidence the code
gate hands its judge (changed source files, reading budget), the code brief's reading rules, and the quoted line
behind every MET in the seven briefs and the outcome judge's stance."""

from __future__ import annotations

import importlib
import json
import re
import subprocess
import time
from pathlib import Path

import pytest
from tempergraph.api import checks as api_checks
from tempergraph.improve import calibration as cal
from tempergraph.package.loader import load_package
from tempergraph.run.checks import CheckContext, GitFacts, git_facts
from tempergraph.run.judging import JudgeInputs, render_judge

ROOT = Path(__file__).resolve().parents[1]
SPEC = load_package(ROOT).spec
checks = importlib.import_module("tgwf_temperspec.checks")

SOURCE_LINE = "Changed source files"  # the evidence line that lists the changed source files
# AC 3, JRD-AC6, JRD-AC7: the judges of the two reading units join the seven step judges
UNITS = ("setup", "triage", "discovery_short", "read_gap", "read_component", "discovery", "plan", "expand", "code")


def _git(cwd: Path, *args: str) -> str:
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args], cwd=cwd,
                          capture_output=True, text=True, check=True).stdout


def _scratch(root: Path, files: dict[str, int]) -> tuple[Path, str]:
    """A repository with a base commit, then one commit that adds each file with that many lines.
    Returns (repository, base commit)."""
    _git(root, "init", "-q", "-b", "main")
    (root / "README.txt").write_text("start\n")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "start")
    base = _git(root, "rev-parse", "HEAD").strip()
    for name, count in files.items():
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text("".join(f"line {i}\n" for i in range(count)))
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "the change")
    return root, base


def _ctx(work: Path, git: GitFacts) -> CheckContext:
    return CheckContext(unit="code", workdir=work, request={}, artifacts={}, values={}, git=git,
                        allow=SPEC.allow_commands, out_dir=work.parent / f"{work.name}.out",
                        deadline_at=time.monotonic() + 60)


def _evidence(work: Path, git: GitFacts) -> str:
    ctx = _ctx(work, git)
    return str(checks._result(ctx, [], None, None, reading=checks._reading_lines(ctx)).evidence)


def _line(evidence: str, prefix: str) -> str:
    found = [ln for ln in evidence.splitlines() if ln.startswith(prefix)]
    assert len(found) == 1, evidence
    return found[0]


def _said(text: str) -> str:
    return " ".join(text.split()).lower()


def test_the_evidence_lists_the_source_files_most_changed_lines_first(tmp_path: Path) -> None:  # JRD-AC1, AC 2
    repo, base = _scratch(tmp_path, {"src/small.py": 30, "src/big.py": 120, "src/mid.py": 80, "docs/note.md": 40})
    evidence = _evidence(repo, git_facts(repo, base))
    listed = _line(evidence, SOURCE_LINE)
    assert listed.endswith("src/big.py 120; src/mid.py 80; src/small.py 30"), listed
    assert "note.md" not in listed
    assert listed.count(";") == 2  # exactly the three source files


def test_a_declared_output_only_the_regeneration_changed_is_not_a_source_file(tmp_path: Path) -> None:  # JRD-AC1
    _git(tmp_path, "init", "-q", "-b", "main")  # the declaration is in the history before the run's base
    (tmp_path / "tempergraph.regenerations.json").write_text(json.dumps({"schema_version": 1, "regenerations": [
        {"name": "s", "command": "make s", "inputs": ["src"], "outputs": ["stamp.json"]}]}))
    repo, base = _scratch(tmp_path, {"src/small.py": 30, "src/big.py": 120, "src/mid.py": 80})
    (repo / "stamp.json").write_text("".join(f"line {i}\n" for i in range(500)))
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "docs(temperspec): regeneration for T")
    evidence = _evidence(repo, git_facts(repo, base))
    listed = _line(evidence, SOURCE_LINE)
    assert "stamp.json" not in listed, listed
    assert "Changed source lines: 230." in evidence, evidence


def test_a_change_of_markdown_documents_alone_has_no_source_file(tmp_path: Path) -> None:  # JRD-AC1, AC 2
    repo, base = _scratch(tmp_path, {"docs/note.md": 40, "docs/more.md": 10})
    evidence = _evidence(repo, git_facts(repo, base))
    assert "no source file" in _line(evidence, SOURCE_LINE)
    assert "Changed source lines: 0" in evidence and "Reading budget: 10 files" in evidence


@pytest.mark.parametrize(("lines", "budget"), [(120, 10), (2100, 42), (2101, 43), (5000, 50)])
def test_the_reading_budget_is_one_file_per_50_changed_source_lines(
        tmp_path: Path, lines: int, budget: int) -> None:  # JRD-AC3, AC 1
    repo, base = _scratch(tmp_path, {"src/one.py": lines, "docs/note.md": 500})  # Markdown lines are not counted
    evidence = _evidence(repo, git_facts(repo, base))
    assert f"Changed source lines: {lines}." in evidence, evidence
    assert f"Reading budget: {budget} files" in evidence, evidence


def test_with_no_base_the_evidence_says_why_it_counts_nothing_and_states_the_floor(
        tmp_path: Path) -> None:  # JRD-AC3, AC 1
    git = GitFacts(changed_paths=("src/a.py", "docs/note.md", "src/b.py"))
    evidence = _evidence(tmp_path, git)
    assert "not counted" in _line(evidence, "Changed source lines") and "no base commit" in evidence
    assert "Reading budget: 10 files" in evidence
    assert _line(evidence, SOURCE_LINE).endswith("src/a.py; src/b.py")  # no counts, no Markdown document


def test_the_prompt_names_all_40_changed_source_files(tmp_path: Path) -> None:  # JRD-AC2, AC 2
    names = {f"src/package/subpackage/module_{i:02d}.py": 100 + i for i in range(40)}
    assert {len(n) for n in names} == {35}
    repo, base = _scratch(tmp_path, names)
    evidence = _evidence(repo, git_facts(repo, base))
    brief = (ROOT / "judges" / "code.md").read_text(encoding="utf-8").split("# Brief", 1)[1]
    result = api_checks.result([], evidence=evidence)
    prompt = render_judge(JudgeInputs(gate=SPEC.units["code"].gate, stance="", brief=brief, request="the task",
                                      check=result))
    assert _line(evidence, SOURCE_LINE) in prompt
    assert all(name in prompt for name in names)


# -- the code brief ----------------------------------------------------------------------------------------


def _code_brief() -> str:
    return _said((ROOT / "judges" / "code.md").read_text(encoding="utf-8").split("# Brief", 1)[1])


def test_the_code_brief_has_the_judge_read_each_listed_file_up_to_the_budget() -> None:  # JRD-AC4, AC 2
    brief = _code_brief()
    for phrase in ("read each source file the evidence lists", "in the listed order", "up to the reading budget",
                   "before you grade `ts-code-aligned` or `ts-code-related`", "the file itself",
                   "not only the lines a search prints"):
        assert phrase in brief, phrase


def test_the_code_brief_grades_unverifiable_what_rests_on_a_file_beyond_the_budget() -> None:  # JRD-AC5
    brief = _code_brief()
    for phrase in ("rests on a listed source file beyond the reading budget", "is unverifiable",
                   "name the files you did not read", "rests only on files you read is not limited by"):
        assert phrase in brief, phrase


COUNT_BEFORE_ANSWERING = (
    "before you end your answer, count how many of the edited specs and of the listed source files within the "
    "reading budget you have read",
    "counting a reader's result you hold for a listed source file as reading that file",
    "read each one you have not read",
    "a partial for a file you did not read sends the code step back, or the run into a pause, with nothing for the "
    "step to repair",
)


def test_the_code_brief_has_the_judge_count_what_it_has_read_before_it_answers() -> None:  # JRD-AC26, AC 1, AC 2
    brief = _code_brief()
    for phrase in COUNT_BEFORE_ANSWERING:
        assert phrase in brief, phrase


def test_the_budget_rule_and_the_other_rules_of_the_code_brief_stay_and_no_sentence_is_repeated() -> None:
    # JRD-AC4, JRD-AC5, AC 1
    raw = (ROOT / "judges" / "code.md").read_text(encoding="utf-8").split("# Brief", 1)[1]
    brief = _said(raw)
    assert "when the list is longer than the budget, read the first files of the list up to the budget" in brief
    assert "a criterion that rests on a listed source file beyond the reading budget is unverifiable" in brief
    assert "name the files you did not read" in brief
    sentences = [_said(s) for part in raw.splitlines() for s in re.split(r"(?<=[.!?])\s+", part)]
    sentences = [s for s in sentences if len(s.split()) >= 6]
    repeated = sorted({s for s in sentences if sentences.count(s) > 1})
    assert not repeated, repeated


CODE_GATE_CRITERIA = ["ts-code-rows", "ts-code-changed", "ts-code-verify", "ts-code-proof", "ts-code-without",
                      "ts-code-lane", "ts-code-ruleread", "ts-code-order", "ts-code-commit", "ts-code-aligned",
                      "ts-code-related", "ts-code-change", "ts-code-tests", "ts-code-scope", "ts-code-named",
                      "ts-code-leads", "ts-code-realpath", "ts-code-flagged", "ts-code-entry", "ts-code-covered",
                      "ts-code-lean"]
CODE_JUDGE_SEVERITIES = {"ts-code-aligned": "blocker", "ts-code-related": "blocker", "ts-code-change": "blocker",
                         "ts-code-tests": "blocker", "ts-code-scope": "warning", "ts-code-realpath": "blocker",
                         "ts-code-flagged": "warning", "ts-code-entry": "blocker", "ts-code-lean": "warning"}
OUTCOME_FINAL_CRITERIA = ["ts-committed", "ts-spec-form", "ts-spec-cap", "ts-spec-links", "ts-spec-moved",
                          "ts-spec-parent", "ts-spec-fresh", "ts-traced", "ts-verify", "ts-collateral",
                          "ts-spec-sync", "ts-accepted"]


def test_the_criteria_of_the_code_gate_and_of_the_outcome_record_are_as_they_were() -> None:  # AC 3
    criteria = SPEC.units["code"].gate.criteria
    assert sorted(c.id for c in criteria) == sorted(CODE_GATE_CRITERIA)
    judged = {c.id: c.severity for c in criteria if c.verified_by == "judge"}
    assert judged == CODE_JUDGE_SEVERITIES
    outcome = json.loads((ROOT / "outcome.json").read_text())
    assert [c["id"] for c in outcome["final"]] == OUTCOME_FINAL_CRITERIA
    assert sorted(c["id"] for c in outcome["intermediate"]["code"]["criteria"]) == sorted(CODE_GATE_CRITERIA)


def test_the_spec_defines_the_counting_rule_next_to_the_reading_rules_within_its_budget() -> None:
    # JRD-AC26, AC 4
    path = ROOT / "docs" / "specs" / "judge-reading.spec.md"
    text = path.read_text(encoding="utf-8")
    assert text.index("### JRD-B23 ") < text.index("### JRD-B24 ")
    criterion = next(ln for ln in text.splitlines() if ln.startswith("- JRD-AC26 "))
    assert "(JRD-B24)" in criterion
    assert text.index("- JRD-AC25 ") < text.index("- JRD-AC26 ")
    assert len(text.splitlines()) <= 400 and len(text.encode("utf-8")) <= 30_720
    depends = text.split("## Depends on", 1)[1].split("\n## ", 1)[0]
    assert "`judge-places.spec.md`" in depends and "judge-and-verdict.spec.md" in depends


def test_only_the_code_judge_has_a_time_limit_of_its_own() -> None:  # AC 2 (JDG-B4: a judge timeout escalates)
    limits = {u: SPEC.units[u].gate.judge.timeout_s for u in UNITS}  # type: ignore[union-attr]
    assert limits.pop("code") == 1800
    assert set(limits.values()) == {None}


# -- the quoted line and the search-line rule in every judge text ---------------------------------------------


def _judge_files() -> list[str]:
    """The brief file stems of every unit whose gate judge has one, from the loaded workflow."""
    stems = []
    for unit in SPEC.units.values():
        judge = getattr(getattr(unit, "gate", None), "judge", None)
        if judge is not None and judge.file:
            stems.append(Path(judge.file).stem)
    return sorted(set(stems))


JUDGES = _judge_files()
OPEN = "open with the read tool the file a row or a criterion names before you grade it"
NOT_READING = "lines a search printed are not a reading of that file"
MARK = "set unread true and give the path and lines to open as its fix"


def test_the_gap_brief_says_what_the_check_settled_and_what_the_judge_decides() -> None:  # JRD-AC25, AC 3
    brief = _said((ROOT / "judges" / "read_gap.md").read_text(encoding="utf-8").split("# Brief", 1)[1])
    for phrase in ("the check has already settled", "each cited file exists", "each range lies inside its file",
                   "each id occurs there", "no place that could be opened is listed as not read",
                   "whether the lines the finding cites say what it claims", "whether it answers the gap", MARK):
        assert phrase in brief, phrase


def test_the_judge_list_of_the_workflow_is_the_briefs_of_the_judges_folder() -> None:  # JRD-AC9, AC 7
    assert sorted(p.stem for p in (ROOT / "judges").glob("*.md")) == JUDGES
    assert {"phase", *UNITS} <= set(JUDGES)
    assert "independent_review" in JUDGES and (ROOT / "judges" / "independent_review.md").is_file()
    assert "review_verdict" not in JUDGES  # the verdict unit's gate holds no judge (RBV-B6)


def _review_brief() -> str:
    return _said((ROOT / "judges" / "independent_review.md").read_text(encoding="utf-8").split("# Brief", 1)[1])


def test_the_review_brief_grades_what_the_reader_examined_against_the_numbered_criteria() -> None:
    # JRD-AC22, JRD-AC23, AC 6
    brief = _review_brief()
    assert "ts-rev-examined" in brief and "examined" in brief
    for phrase in ("each acceptance criterion", "file and a line", "met", "partial", "unmet"):
        assert phrase in brief, phrase
    assert "open the file each item names before you count that item" in brief


def test_the_review_brief_is_asked_nothing_about_blocking_findings_or_a_step() -> None:
    # JRD-AC24, AC 6: the verdict unit's check decides them
    brief = _review_brief()
    for held in ("ts-rev-blockers", "blocking findings", "defect_in", "base proof", "go back to"):
        assert held not in brief, held


def _texts() -> dict[str, str]:
    out = {u: (ROOT / "judges" / f"{u}.md").read_text(encoding="utf-8").split("# Brief", 1)[1] for u in JUDGES}
    out["outcome stance"] = json.loads((ROOT / "outcome.json").read_text())["judge"]["stance"]
    return {k: _said(v) for k, v in out.items()}


@pytest.mark.parametrize("name", [*JUDGES, "outcome stance"])
def test_every_judge_text_opens_the_named_file_and_marks_a_grade_that_lacks_a_reading(name: str) -> None:
    # JRD-AC9, JRD-AC10, AC 7
    text = _texts()[name]
    assert OPEN in text
    assert NOT_READING in text
    assert MARK in text


def test_the_code_brief_never_marks_a_file_beyond_the_budget_unread() -> None:  # JRD-AC10, AC 7
    brief = _code_brief()
    assert "beyond the reading budget" in brief and "is unverifiable" in brief
    assert "is never marked unread" in brief


UNMET_ONLY_WITH_A_PLACE = ("grade a criterion unmet only when its finding's place names where in the work under review "
                           "the defect is, as a path with its lines or as a part of a document")
PARTIAL_WHEN_UNOPENED = ("grade a criterion partial or unverifiable, and never unmet, when it is not met only because "
                         "you did not open a place you could open or could not tell what a place holds")
MARK_EACH_OF_MANY = ("when one place you did not open decides the grades of two or more criteria, set unread true on "
                     "each of those grades and give that place's path and lines as its fix")


@pytest.mark.parametrize("name", [*JUDGES, "outcome stance"])
def test_every_judge_text_grades_unmet_only_with_a_place(name: str) -> None:  # JRD-AC11, AC 2
    assert UNMET_ONLY_WITH_A_PLACE in _texts()[name]


@pytest.mark.parametrize("name", [*JUDGES, "outcome stance"])
def test_every_judge_text_grades_what_it_did_not_open_partial_never_unmet(name: str) -> None:  # JRD-AC12, AC 2
    assert PARTIAL_WHEN_UNOPENED in _texts()[name]


@pytest.mark.parametrize("name", [*JUDGES, "outcome stance"])
def test_every_judge_text_marks_each_grade_resting_on_one_unopened_place(name: str) -> None:  # JRD-AC13, AC 2
    assert MARK_EACH_OF_MANY in _texts()[name]


def test_the_outcome_record_takes_revision_30_for_issue_204() -> None:  # AC 9
    outcome = json.loads((ROOT / "outcome.json").read_text())
    entry = next(e for e in outcome["revisions"] if e["revision"] == 30)
    assert "204" in entry["note"]
    assert outcome["revision"] == outcome["revisions"][-1]["revision"] >= 30


@pytest.mark.parametrize("name", [*JUDGES, "outcome stance"])
def test_every_judge_text_asks_for_the_quoted_line_behind_a_met(name: str) -> None:  # JRD-AC6, AC 3
    text = _texts()[name]
    assert "behind every met, quote the line you relied on, with its path and line number" in text


@pytest.mark.parametrize("name", [*JUDGES, "outcome stance"])
def test_every_judge_text_grades_search_lines_alone_partial(name: str) -> None:  # JRD-AC7, AC 4
    text = _texts()[name]
    assert "grade a criterion partial, not met, when its only evidence is lines a search printed" in text
    assert "when you searched and then read the file around the line, quote the line from the file you read" in text


# -- the follow-through of the change ----------------------------------------------------------------------


CANNOT_BE_MET = ("state `cannot_be_met`, with the fact, only when a fact no output of any step can change keeps a "
                 "criterion from being met as written, never for a defect a step could fix or for a place you did not open")
STATEMENT_CHANGES_NO_GRADE = ("a statement changes no grade: a defect you found stays unmet with its place, "
                              "whether or not you state `cannot_be_met`")
THREE_TEXTS = ["code", "independent_review", "outcome stance"]


@pytest.mark.parametrize("name", THREE_TEXTS)
def test_the_code_and_outcome_texts_tell_when_a_criterion_cannot_be_met(name: str) -> None:  # JRD-AC15, AC 8
    assert CANNOT_BE_MET in _texts()[name]


@pytest.mark.parametrize("name", THREE_TEXTS)
def test_the_code_and_outcome_texts_keep_a_defect_unmet_beside_a_statement(name: str) -> None:
    # JRD-AC16, AC 8
    assert STATEMENT_CHANGES_NO_GRADE in _texts()[name]


@pytest.mark.parametrize("name", ["code"])
def test_the_code_brief_says_what_a_base_proof_line_states(name: str) -> None:  # JRD-AC19, AC 2
    text = _texts()[name]
    assert "`base proof:` line" in text and "a fact of the check and not a `maybe` finding" in text
    assert "counts `not verified` has no base run showing that it fails without the change" in text
    assert "a pass of `ts-code-without` does not show it" in text
    # the statement names no spec id, record or folder of a repository
    start = text.index("`base proof:` line")
    bullet = text[start : text.index("does not show it", start)]
    assert not re.search(r"\b[a-z]{2,4}-(?:b|ac)\d+\b|\.spec\.md|\.adr\.md|docs/|\bspec\b|\brecord\b", bullet)


def test_the_code_seeds_carry_the_new_evidence_and_the_outcome_record_says_so() -> None:  # AC 5
    seeds = sorted((ROOT / "evals" / "calibration" / "code").glob("*-ts-code-*"))
    # the engine's loader reads every case folder that matches, and there are at least as many cases as the bar asks
    # of a gate's known-bad and known-good cases together (the cases added later from real failures and as contrasts
    # raise the number; no count of the earlier ones is pinned)
    loaded = [c.folder.name for c in cal.cases(ROOT, "code") if "-ts-code-" in c.folder.name]
    assert loaded == [s.name for s in seeds]
    assert len(loaded) >= cal.BAR["known_bad_cases"] + cal.BAR["known_good_cases"]
    for seed in seeds:
        evidence = json.loads((seed / "fixture" / "check.json").read_text())["evidence"]
        for prefix in ("Changed source lines:", "Reading budget:", SOURCE_LINE):
            assert prefix in evidence, (seed.name, prefix)
    outcome = json.loads((ROOT / "outcome.json").read_text())
    entry = next(r for r in outcome["revisions"] if "issues 55 and 56" in r.get("note", ""))
    assert entry["revision"] >= 8 and outcome["revision"] == outcome["revisions"][-1]["revision"] >= entry["revision"]
    assert any("one file per 50" in a and "first values" in a for a in outcome["assumptions"])


@pytest.mark.parametrize("name", [*JUDGES, "outcome stance"])
def test_every_judge_text_grades_a_check_verified_criterion_from_its_finding(name: str) -> None:  # JRD-AC8
    text = _texts()[name]
    assert "a criterion the gate's check verified is graded from the check's finding" in text
    assert "never grade it unverifiable because you cannot run the check yourself" in text
