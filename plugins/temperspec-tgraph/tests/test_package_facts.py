"""The package facts that state what a step's prompt tells its session (GCR-B3). Each phrase is matched in lower
case with spacing ignored. A fact is no criterion of a gate: this file is what proves it."""

from __future__ import annotations

import ast
import importlib
import json
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROMPTS = ROOT / "prompts"

# id -> (file pattern under prompts/, phrases every matching file holds)
SAYS: dict[str, tuple[str, tuple[str, ...]]] = {
    "ts-dis-narrow": ("discovery*.md", ("search for ids and names", "line ranges you need instead of whole files",
                                        "stop reading once each gap has its answer")),
    "ts-dis-calls": ("discovery.md", ("allows only a few calls in an attempt",
                                      "a call made before the hand-off exists lists only the missing hand-off and is "
                                      "spent all the same",
                                      "mend every failing finding of a call before you call the preview again",
                                      "no call checks an edit made after your last call",
                                      "after it mend only a finding that call listed and edit nothing else",
                                     "a mend includes what it makes stale")),
    "ts-tri-preview": ("triage.md", ("after the note is written", "no failing finding",
                                     "its limit for the attempt", "changes nothing: the gate still grades the note")),
    "ts-dis-preview": ("discovery.md", ("after the last document and the hand-off are written",
                                        "no failing finding",
                                        "its limit for the attempt",
                                        "a `maybe` line is a lead and no failure")),
    "ts-code-onetest": ("code.md,phase.md", ("one test for each behaviour and each class of input",
                                             "never a private name, a call count or the wording of a prompt or document",
                                             "write no test that only searches a document's text",
                                             "extend that test's case and add the criterion's id to it instead of "
                                             "writing its twin")),
    "ts-code-carries": ("code.md,phase.md", ("carries a criterion's id only if it fails when any result, case or "
                                             "clause of that criterion is absent",
                                             "open the criterion's own text (the spec's line for the id, or the "
                                             "task's criterion in the triage note)",
                                             "when you add an id to a test you already wrote")),
    "ts-code-taskid": ("code.md,phase.md", ("carries, in its name or in a comment on it, the id its row names under "
                                            "proves and the literal `ac <n>` of each task criterion it proves",
                                            "even when its row names only a spec id",
                                            "because the code check counts a test the code report names only when "
                                            "the test carries that `ac <n>`")),
    "ts-code-taskid-report": ("code.md", ("the test that a row of the rows table names carries that row's "
                                          "`ac <n>`",)),
    "ts-code-clauses": ("code.md,phase.md", ("a row is built when every clause of its change cell has its line in the "
                                             "named file, not when its tests pass",
                                             "make the change its change cell states in the named file, every clause "
                                             "of it and nothing beyond it",
                                             "a clause that no test reaches is part of the row",
                                             "before you write the completed marks, find, for each row you built, "
                                             "the line of the row's file that holds each clause of the row's change "
                                             "cell (each case of a test row being a clause), and build any clause "
                                             "that has none",
                                             "the gate quotes that line for every row")),
    "ts-plan-reading": ("plan.md", ("start from the hand-off's reading list",
                                    "open another file only for what the list does not answer")),
    "ts-code-once": ("code.md", ("after each phase, run only the test files that the phase's rows name",
                                 "never the whole suite",
                                 "run each verification command of the plan once, after the last phase, with the "
                                 "plan marked completed and the code report written",
                                 "change no file after that run",
                                 "in the quick lane, run the note's `verify` commands once, after the last criterion "
                                 "and the report")),
    "ts-code-preview": ("code.md", ("make that one run through the preview command that the engine names under "
                                    "\"check your work before you end\"",
                                    "call it once, when nothing is left to change",
                                    "the phases' own test runs stay plain commands")),
    "ts-code-left": ("code.md", ("is run by the gate after the session",
                                 "do not wait for it and do not call the preview again for it",
                                 "its failure comes back as the gate's finding",
                                 "`yes` when every verification command the preview ran exited 0",
                                 "`no` when one of them failed")),
    "ts-code-wait": ("code.md", ("make each call to the preview with the longest timeout the shell tool allows",
                                 "while that call runs, make no other call and write no `artifact` line",
                                 "a poll shows nothing until the check ends",
                                 "a repeated call starts the check over",
                                 "a line written before the check ends claims a result you do not have",
                                 "a call that ended with no result is left to the gate, and you do not repeat it",
                                 "that the tool moved to the background")),
    "ts-code-repair": ("code.md", ("take every finding in turn",
                                   "run alone, as plain commands, the test files that its fix lists and then call "
                                   "the preview once more",
                                   "a lint or type command of the plan only through the preview",
                                   "change the test file of a phase before its source files, because the order "
                                   "check reads only the calls of the session it checks",
                                   "repair a naming finding in both the note of the criterion's row and the "
                                   "literal `ac <n>` that the named test carries")),
    "ts-dsh-limit": ("discovery_short.md", ("read at most 10 files",)),
}


def lacking(criterion: str, prompts: Path = PROMPTS) -> list[str]:
    """The phrases (or a missing file) that the prompts of `prompts` lack for the criterion."""
    pattern, phrases = SAYS[criterion]
    files = sorted({f for one in pattern.split(",") for f in prompts.glob(one)})
    if not files:
        return [f"no prompt file matches {pattern}"]
    missing: list[str] = []
    for f in files:
        text = " ".join(f.read_text(encoding="utf-8").split()).lower()
        missing += [f"{f.name}: {p}" for p in phrases if p not in text]
    return missing


def _copy_without(tmp_path: Path, pattern: str, phrase: str) -> Path:
    dest = tmp_path / "prompts"
    shutil.copytree(PROMPTS, dest)
    for f in sorted({f for one in pattern.split(",") for f in dest.glob(one)}):
        text = " ".join(f.read_text(encoding="utf-8").split())
        f.write_text(text.lower().replace(phrase, ""), encoding="utf-8")
    return dest


def _prove(criterion: str, tmp_path: Path) -> None:
    assert lacking(criterion) == [], criterion
    pattern, phrases = SAYS[criterion]
    for phrase in phrases:
        dest = _copy_without(tmp_path / phrase[:20].replace(" ", "_").replace("/", "_"), pattern, phrase)
        assert lacking(criterion, dest), (criterion, phrase)
    empty = tmp_path / "empty"
    empty.mkdir()
    assert lacking(criterion, empty)


def test_ts_dis_narrow_every_discovery_prompt_says_to_read_narrowly(tmp_path: Path) -> None:  # GCR-AC3, ts-dis-narrow
    _prove("ts-dis-narrow", tmp_path)


def test_ts_dis_preview_the_discovery_prompt_says_when_to_ask_the_preview(tmp_path: Path) -> None:  # ts-dis-preview
    _prove("ts-dis-preview", tmp_path)


def test_ts_dis_calls_the_discovery_prompt_says_how_to_spend_the_few_calls(tmp_path: Path) -> None:
    # ts-dis-calls, AC 1, AC 2
    _prove("ts-dis-calls", tmp_path)
    step = _step("discovery.md", 11)
    for phrase in (*SAYS["ts-dis-calls"][1], "after the last document and the hand-off are written"):
        assert step.count(phrase) == 1, phrase
    sentences = re.split(r"(?<=\.)\s+", step)
    assert len(sentences) == len(set(sentences))
    assert "mend each failing finding" not in step


def test_ts_dis_calls_is_a_row_of_the_discovery_spec_and_the_spec_is_within_its_budget() -> None:
    # ts-dis-calls, AC 4
    spec = ROOT / "docs" / "specs" / "discovery.spec.md"
    text = spec.read_text(encoding="utf-8")
    section6, _, section7 = text.partition("## 7. Package facts")
    assert section7, "the spec has no section 7"
    assert "- [ ] ts-dis-calls " in section7
    assert "ts-dis-calls" not in section6
    depends = text.partition("## Depends on")[2].partition("## ")[0]
    assert "check-contract-and-command-runs.spec.md" in depends
    assert len(text.splitlines()) <= 400
    assert len(text.encode("utf-8")) <= 30_720


def test_ts_tri_preview_the_triage_prompt_says_when_to_ask_the_preview(tmp_path: Path) -> None:  # ts-tri-preview
    _prove("ts-tri-preview", tmp_path)


def test_ts_plan_reading_the_plan_prompt_starts_from_the_reading_list(tmp_path: Path) -> None:  # ts-plan-reading
    _prove("ts-plan-reading", tmp_path)


def test_ts_code_once_the_code_prompt_runs_each_command_once(tmp_path: Path) -> None:  # ts-code-once
    _prove("ts-code-once", tmp_path)


def test_ts_code_onetest_both_prompts_that_write_tests_carry_the_rule(tmp_path: Path) -> None:  # ts-code-onetest
    _prove("ts-code-onetest", tmp_path)


def test_ts_code_carries_both_prompts_that_write_tests_tag_only_a_test_that_fails_on_any_absent_result(
    tmp_path: Path,
) -> None:  # ts-code-carries, AC 1, AC 2
    _prove("ts-code-carries", tmp_path)
    pattern, phrases = SAYS["ts-code-carries"]
    for name in pattern.split(","):
        text = " ".join((PROMPTS / name).read_text(encoding="utf-8").split()).lower()
        for phrase in phrases:
            assert text.count(phrase) == 1, (name, phrase)


def test_ts_code_carries_is_a_row_of_the_code_spec_and_the_spec_is_within_its_budget() -> None:
    # ts-code-carries, AC 4
    spec = ROOT / "docs" / "specs" / "code.spec.md"
    text = spec.read_text(encoding="utf-8")
    section6, _, section7 = text.partition("## 7. Package facts")
    assert section7, "the spec has no section 7"
    assert "- [ ] ts-code-carries " in section7
    assert "ts-code-carries" not in section6
    assert len(text.splitlines()) <= 400
    assert len(text.encode("utf-8")) <= 30_720


def _step(name: str, number: int) -> str:
    """The paragraph of a numbered step of a prompt, in lower case with spacing ignored."""
    lines = (PROMPTS / name).read_text(encoding="utf-8").splitlines()
    found = [ln for ln in lines if ln.startswith(f"{number}. ")]
    assert len(found) == 1, (name, number)
    return " ".join(found[0].split()).lower()


def test_ts_code_taskid_both_prompts_say_a_test_carries_the_literal_ac_id_of_each_task_criterion(
    tmp_path: Path,
) -> None:  # ts-code-taskid, AC 1, AC 3
    for fact, folder in (("ts-code-taskid", "rule"), ("ts-code-taskid-report", "report")):
        (tmp_path / folder).mkdir()
        _prove(fact, tmp_path / folder)
    for fact in ("ts-code-taskid", "ts-code-taskid-report"):
        pattern, phrases = SAYS[fact]
        for name in pattern.split(","):
            text = " ".join((PROMPTS / name).read_text(encoding="utf-8").split()).lower()
            for phrase in phrases:
                assert text.count(phrase) == 1, (name, phrase)
    # step 3 holds the new rule with the rules of #432 and says no sentence twice
    first = SAYS["ts-code-taskid"][1][0]
    kept = SAYS["ts-code-carries"][1] + SAYS["ts-code-onetest"][1]
    for name in ("code.md", "phase.md"):
        step3 = _step(name, 3)
        assert first in step3, name
        for phrase in kept:
            assert phrase in step3, (name, phrase)
        sentences = re.split(r"(?<=\.)\s+", step3)
        assert len(sentences) == len(set(sentences)), name
    # the report step says that the test of a Rows row carries that row's `AC <n>`
    step8 = _step("code.md", 8)
    assert "rows table" in step8 and SAYS["ts-code-taskid-report"][1][0] in step8


def test_ts_code_taskid_is_a_row_of_the_code_spec_and_crt_b17_and_its_criterion_are_numbered_on() -> None:
    # ts-code-taskid, AC 5
    specs = ROOT / "docs" / "specs"
    code = (specs / "code.spec.md").read_text(encoding="utf-8")
    tests = (specs / "criterion-tests.spec.md").read_text(encoding="utf-8")
    section6, _, section7 = code.partition("## 7. Package facts")
    assert section7, "the spec has no section 7"
    assert "- [ ] ts-code-taskid " in section7
    assert "ts-code-taskid" not in section6
    lines = tests.splitlines()
    assert sum(1 for ln in lines if ln.startswith("### CRT-B17 ")) == 1
    assert sum(1 for ln in lines if ln.startswith("- CRT-AC18 (CRT-B17)")) == 1
    depends = code.partition("## Depends on")[2].partition("## ")[0]
    assert "`criterion-tests.spec.md`" in depends
    for text in (code, tests):
        assert len(text.splitlines()) <= 400
        assert len(text.encode("utf-8")) <= 30_720


def test_ts_code_clauses_both_prompts_that_build_rows_say_a_row_is_built_when_every_clause_has_its_line(
    tmp_path: Path,
) -> None:  # ts-code-clauses, AC 3
    _prove("ts-code-clauses", tmp_path)
    pattern, phrases = SAYS["ts-code-clauses"]
    for name in pattern.split(","):
        text = " ".join((PROMPTS / name).read_text(encoding="utf-8").split()).lower()
        for phrase in phrases:
            assert text.count(phrase) == 1, (name, phrase)


def test_ts_code_clauses_is_a_row_of_the_code_spec_and_kmk_b11_has_its_criteria_within_budget() -> None:
    # ts-code-clauses, AC 5
    specs = ROOT / "docs" / "specs"
    code = (specs / "code.spec.md").read_text(encoding="utf-8")
    marks = (specs / "kept-marks.spec.md").read_text(encoding="utf-8")
    section6, _, section7 = code.partition("## 7. Package facts")
    assert section7, "the spec has no section 7"
    assert "- [ ] ts-code-clauses " in section7
    assert "ts-code-clauses" not in section6
    lines = marks.splitlines()
    assert sum(1 for ln in lines if ln.startswith("### KMK-B11 ")) == 1
    for cid in ("KMK-AC19", "KMK-AC20", "KMK-AC21"):
        defined = [ln for ln in lines if ln.startswith(f"- {cid} (")]
        assert len(defined) == 1, cid
        assert "KMK-B11" in defined[0].split("):", 1)[0], cid
    assert not any(ln.startswith("- KMK-AC22") for ln in lines)
    for text in (code, marks):
        assert len(text.splitlines()) <= 400
        assert len(text.encode("utf-8")) <= 30_720


def test_ts_code_preview_the_code_prompt_runs_through_the_preview(tmp_path: Path) -> None:  # ts-code-preview
    _prove("ts-code-preview", tmp_path)


def test_ts_code_left_the_code_prompt_says_what_a_command_left_to_the_gate_means(tmp_path: Path) -> None:
    # ts-code-left
    _prove("ts-code-left", tmp_path)


def test_ts_code_wait_the_code_prompt_waits_for_its_one_preview_call(tmp_path: Path) -> None:
    # ts-code-wait, AC 1, AC 3
    _prove("ts-code-wait", tmp_path)
    step = _step("code.md", 9)
    whole = " ".join((PROMPTS / "code.md").read_text(encoding="utf-8").split()).lower()
    for phrase in SAYS["ts-code-wait"][1]:
        assert step.count(phrase) == 1, phrase
        assert whole.count(phrase) == 1, phrase
    # the prompt names no figure as the timeout of one shell tool
    assert re.search(r"\d\s*(?:s|sec|seconds|ms|milliseconds|min|minutes)\b", whole) is None


def test_ts_code_wait_leaves_every_other_rule_of_step_9_as_it_was() -> None:
    # AC 2, ts-code-once, ts-code-preview, ts-code-left
    step = _step("code.md", 9)
    whole = " ".join((PROMPTS / "code.md").read_text(encoding="utf-8").split()).lower()
    wait = SAYS["ts-code-wait"][1]
    kept = (
        "call it once, when nothing is left to change",
        "the phases' own test runs stay plain commands",
        "change no file after that run",
        "checking each fix with only the failing test files as plain commands, then call the preview once more",
        "reports as left to the gate, or as killed at its limit, is run by the gate after the session",
        "do not wait for it and do not call the preview again for it",
        "its failure comes back as the gate's finding",
    )
    # (a) each retained rule is said once in step 9 and once in the prompt
    for phrase in kept:
        assert step.count(phrase) == 1, phrase
        assert whole.count(phrase) == 1, phrase
    # (b) the rules stand in order, with the wait sentences between the first rules and "change no file"
    ordered = (
        kept[0],
        kept[1],
        wait[0],
        wait[5],
        kept[2],
        kept[3],
        kept[4],
        kept[5],
        kept[6],
    )
    positions = [step.find(phrase) for phrase in ordered]
    assert all(p >= 0 for p in positions), positions
    assert positions == sorted(set(positions)), positions
    # (c) the tests_passed hand-over is as it was, outside step 9
    for sentence in SAYS["ts-code-left"][1][3:]:
        assert whole.count(sentence) == 1, sentence
        assert sentence not in step, sentence
    # (d) the wait rule is in step 9 only: no other step is changed
    rest = whole.replace(step, "")
    assert rest != whole
    for phrase in wait:
        assert phrase not in rest, phrase


def test_ts_code_wait_is_a_row_of_the_code_spec_and_the_spec_is_within_its_budget() -> None:
    # ts-code-wait, AC 3, AC 5
    spec = ROOT / "docs" / "specs" / "code.spec.md"
    text = spec.read_text(encoding="utf-8")
    section6, _, section7 = text.partition("## 7. Package facts")
    assert section7, "the spec has no section 7"
    assert "- [ ] ts-code-wait " in section7
    assert "ts-code-wait" not in section6
    depends = text.partition("## Depends on")[2].partition("## ")[0]
    assert "check-contract-and-command-runs.spec.md" in depends
    assert "prompt-rendering.spec.md" in depends
    assert len(text.splitlines()) <= 400
    assert len(text.encode("utf-8")) <= 30_720
    positions = [text.find(h) for h in ("## 1. Overview", "## 6. Acceptance criteria", "## 7. Package facts")]
    assert all(p >= 0 for p in positions) and positions == sorted(positions)


def test_ts_code_repair_the_code_prompt_states_the_four_rules_of_a_repair_visit(tmp_path: Path) -> None:
    # ts-code-repair, AC 1, AC 2
    _prove("ts-code-repair", tmp_path)
    whole = " ".join((PROMPTS / "code.md").read_text(encoding="utf-8").split()).lower()
    for phrase in SAYS["ts-code-repair"][1]:
        assert whole.count(phrase) == 1, phrase


def _numbered(ids: dict[str, object], prefix: str) -> list[int]:
    return sorted(int(i.rsplit(prefix, 1)[1]) for i in ids)


# the test files this change edits, and the tests it adds to them (each one proves a criterion of the task)
CHANGE_TEST_FILES = ("test_package_facts.py", "test_session_record_checks.py", "test_criterion_tests.py",
                     "test_failing_test_no_time.py", "test_phase_coding.py")
CHANGE_TESTS = {
    "test_package_facts.py": (
        "test_ts_code_repair_the_code_prompt_states_the_four_rules_of_a_repair_visit",
        "test_ts_code_repair_every_changed_behaviour_is_a_numbered_spec_behaviour_within_budget"),
    "test_session_record_checks.py": ("test_a_retry_attempt_that_edits_the_test_before_the_source_passes",),
    "test_criterion_tests.py": ("test_crt_ac21_the_naming_finding_says_which_condition_failed",
                                "test_ts_code_previewnamed_the_preview_reads_the_report_found_by_task_id"),
    "test_failing_test_no_time.py": (
        "test_ts_code_fixfiles_the_fix_of_a_failing_command_lists_the_files_of_the_failing_tests",
        "test_ts_code_fixfiles_the_command_that_runs_the_file_alone_is_the_declared_test_file_command",
        "test_ts_code_fixfiles_a_name_with_no_path_lists_no_file_and_other_fixes_stay"),
}
# the calls that only read a file or look at text or build a plain value
READS_OF_TEXT = frozenset({
    "read_text", "read_bytes", "count", "find", "split", "splitlines", "join", "lower", "replace", "partition",
    "rsplit", "startswith", "endswith", "encode", "strip", "len", "all", "any", "sorted", "set", "list", "dict",
    "tuple", "str", "int", "bool", "range", "enumerate", "zip", "isinstance", "open", "exists", "index", "items",
    "keys", "values", "get", "append", "sum", "min", "max", "loads", "format", "Path"})


def _called(fn: ast.AST) -> set[str]:
    names = set()
    for node in ast.walk(fn):
        if isinstance(node, ast.Call):
            names.add(node.func.attr if isinstance(node.func, ast.Attribute)
                      else node.func.id if isinstance(node.func, ast.Name) else "")
    return names - {""}


def _no_test_calls_a_model_or_only_searches_text() -> None:
    # the clauses "no test depends on a model" and "no test only searches a document's text" of AC 6, decided on the
    # syntax tree of each test file the change edits
    client = re.compile(r"^(anthropic|openai|langchain\w*|claude_agent_sdk|claude_code_sdk)(\.|$)")
    for name in CHANGE_TEST_FILES:
        tree = ast.parse((ROOT / "tests" / name).read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                assert not [a.name for a in node.names if client.match(a.name)], (name, node.lineno)
            if isinstance(node, ast.ImportFrom):
                assert not client.match(node.module or ""), (name, node.lineno)
            # a test marked `live` needs a signed-in model; none of this change is
            assert not (isinstance(node, ast.Attribute) and node.attr == "live"), (name, node.lineno)
    for name, tests in CHANGE_TESTS.items():
        tree = ast.parse((ROOT / "tests" / name).read_text(encoding="utf-8"))
        defs = {n.name: n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)}
        for test in tests:
            assert test in defs, (name, test)
            assert not any(isinstance(d, ast.Attribute) and d.attr == "skip" for d in ast.walk(defs[test])), test
            # beyond reading a file and comparing text, the test calls the package's own code or a helper that does
            assert _called(defs[test]) - READS_OF_TEXT, (name, test)


def test_ts_code_repair_every_changed_behaviour_is_a_numbered_spec_behaviour_within_budget() -> None:
    # AC 6, ts-code-repair, CRT-AC21, SRC-AC21: read through the package's own spec and change readers
    _no_test_calls_a_model_or_only_searches_text()
    loader = importlib.import_module("tempergraph.package.loader")
    loader.load_package(ROOT)
    fmt = importlib.import_module("tgwf_temperspec.specfmt")
    specs = ROOT / "docs" / "specs"
    texts = {n: (specs / n).read_text(encoding="utf-8")
             for n in ("code.spec.md", "criterion-tests.spec.md", "session-record-checks.spec.md")}
    # each edited spec is well formed and stays within 400 lines and 30,720 bytes
    for name, text in texts.items():
        assert fmt.parse_spec(text).problems == [], name
        assert len(text.splitlines()) <= 400, name
        assert len(text.encode("utf-8")) <= 30_720, name
    # the new behaviour and criterion of each spec is numbered on with the spec's own prefix, and the criterion
    # names the behaviour it proves
    for name, behaviour, criterion, prefix in (
            ("criterion-tests.spec.md", "CRT-B20", "CRT-AC21", "CRT"),
            ("session-record-checks.spec.md", "SRC-B16", "SRC-AC21", "SRC")):
        spec = fmt.parse_spec(texts[name])
        assert behaviour in spec.behaviours and criterion in spec.criteria, name
        assert behaviour in spec.criteria[criterion].proves, name
        assert _numbered(spec.behaviours, f"{prefix}-B")[-1] == int(behaviour.rsplit("B", 1)[1]), name
        assert _numbered(spec.criteria, f"{prefix}-AC")[-1] == int(criterion.rsplit("AC", 1)[1]), name
    # the package facts of the code spec are rows of its section 7 and of no criterion of section 6
    sections = fmt.sections(texts["code.spec.md"])
    section6 = "\n".join(sections["6. Acceptance criteria"])
    section7 = sections["7. Package facts"]
    for fact in ("ts-code-repair", "ts-code-previewnamed", "ts-code-fixfiles"):
        assert [row for row in section7 if row.startswith(f"- [ ] {fact} ")], fact
        assert fact not in section6, fact
    # the changes file of the unreleased version holds one note of at most 25 words that names the proofs
    changes = json.loads((ROOT / "changes" / "0.11.0.json").read_text(encoding="utf-8"))
    notes = [e for e in changes["entries"] if "ts-code-repair" in e["proof"]]
    assert len(notes) == 1
    assert len(notes[0]["line"].split()) <= 25
    assert {"ts-code-repair", "CRT-AC21", "SRC-AC21"} <= set(notes[0]["proof"])


def test_ts_dsh_limit_the_short_visit_reads_at_most_ten_files(tmp_path: Path) -> None:  # ts-dsh-limit
    _prove("ts-dsh-limit", tmp_path)
