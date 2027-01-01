"""The form of a criterion's test or reason in the code report (CRT-B1, CRT-B3, CRT-B4). The file builds its
own scratch workspaces from the recorded check cases, so it passes alone."""

from __future__ import annotations

import importlib
import subprocess
import time
from pathlib import Path
from typing import Any

from tempergraph.package.loader import load_package
from tempergraph.run.checks import CheckContext, GitFacts, run_check

ROOT = Path(__file__).resolve().parents[1]
SPEC = load_package(ROOT).spec
checks = importlib.import_module("tgwf_temperspec.checks")
fmt = importlib.import_module("tgwf_temperspec.specfmt")
CASES = ROOT / "evals" / "checks" / "code" / "must-pass"
OWNER = {key: unit for unit in SPEC.order for key in (SPEC.units[unit].step.produces if SPEC.units[unit].step else {})}
CHANGED = ("src/tool/config.py", "tests/test_config.py", "docs/tasks/T.triage.md", "CLAUDE.md")
TEST = "tests/test_config.py"


def _copy(src: Path, dst: Path) -> None:
    for f in sorted(p for p in src.rglob("*") if p.is_file()):
        target = dst / f.relative_to(src)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(f.read_bytes())


def _context(unit: str, work: Path, artifacts: dict[str, dict[str, str]], values: dict[str, Any],
             changed: tuple[str, ...]) -> CheckContext:
    return CheckContext(unit=unit, workdir=work, request={}, artifacts=artifacts, values=values,
                        git=GitFacts(changed_paths=changed), allow=SPEC.allow_commands,
                        out_dir=work.parent / f"{work.name}.out", deadline_at=time.monotonic() + 60)


def _report(rows: list[tuple[str, str, str]]) -> str:
    table = "\n".join(f"| {row} | {status} | {note} |" for row, status, note in rows)
    return ("# Code report: STANDIN-1\n\n## Rows\n\n| Row | Status | Note |\n|---|---|---|\n" + table +
            "\n\n## Verification\n\n- `git --version`: exited 0\n\n## Deviations\n\n- None\n")


def _quick(work: Path, tests: str | None = None, report: str | None = None, source: str | None = None) -> Any:
    """The code gate's result on a copy of the quick-lane case, with a test file or a report of its own."""
    _copy(CASES / "3-quick", work)
    if tests is not None:
        (work / TEST).write_text(tests, encoding="utf-8")
    if source is not None:
        (work / "src/tool").mkdir(parents=True, exist_ok=True)
        (work / "src/tool/config.py").write_text(source, encoding="utf-8")
    if report is not None:
        (work / "code_report.md").write_text(report, encoding="utf-8")
    ctx = _context("code", work, {"triage": {"triage_note": "triage_note.md"}, "code": {"code_report": "code_report.md"}},
                   {"triage": {"route": "quick", "gaps": "none"}}, CHANGED)
    return run_check(SPEC.units["code"].gate, ctx)[0]


def _planned(work: Path, report: str | None = None, third: bool = False) -> Any:
    """The code gate's result on a copy of the plan built in phases; `third` adds `AC 3` to its proof table."""
    _copy(CASES / "1-done", work)
    if third:
        plan = work / "phases.md"
        row = "| AC 2 | `tests/test_config.py` | `git --version` |\n"
        plan.write_text(plan.read_text(encoding="utf-8").replace(
            row, row + "| AC 3 | `tests/test_config.py` | `git --version` |\n"), encoding="utf-8")
    if report is not None:
        (work / "code_report.md").write_text(report, encoding="utf-8")
    artifacts = {OWNER[p.stem]: {p.stem: p.name} for p in work.glob("*.md") if p.stem in OWNER}
    ctx = _context("code", work, artifacts, {"triage": {"route": "plan"}}, ("src/tool/config.py", TEST, "README.md"))
    return run_check(SPEC.units["code"].gate, ctx)[0]


def _by(res: Any, criterion: str, status: str = "fail") -> list[Any]:
    return [f for f in res.findings if f.criterion == criterion and f.status == status]


GOOD = ('"""Tests."""\n\n\ndef test_prints_one_line():  # AC 1\n    assert True\n\n\n'
        'def test_exits_with_two():  # AC 2\n    assert True\n')
NAMED = _report([("AC 1", "done", f"`{TEST}::test_prints_one_line`"), ("AC 2", "done", f"`{TEST}::test_exits_with_two`")])


def test_crt_ac1_a_criterion_is_proved_by_a_test_that_runs(tmp_path: Path) -> None:  # CRT-AC1, AC 1
    # a Note that gives a reason passes ts-code-named, so the proof is read on the test file alone
    reasons = _report([("AC 1", "done", "No test starts at the command because the loop child has no verb of its own."),
                       ("AC 2", "done", f"`{TEST}::test_exits_with_two`")])
    # VCG-AC11: with ts-code-named failing, no command starts and the proof is not decided on that attempt
    res = _quick(tmp_path / "unnamed", tests=GOOD.replace("# AC 1", "# one"), report=NAMED)
    assert _by(res, "ts-code-named") and not _by(res, "ts-code-proof")
    assert [f.status for f in res.findings if f.criterion == "ts-code-proof"] == ["n_a"]
    # CRT-AC1, AC 1: no test of the file carries AC 1
    res = _quick(tmp_path / "none", tests=GOOD.replace("# AC 1", "# one"), report=reasons)
    proof = _by(res, "ts-code-proof")
    assert res.result == "FAIL" and proof and "AC 1" in proof[0].message
    # CRT-AC1, AC 1: the only carrier of AC 1 is skipped
    skipped = GOOD.replace("def test_prints", "@pytest.mark.skip\ndef test_prints").replace('"""Tests."""',
                                                                                          '"""Tests."""\nimport pytest')
    res = _quick(tmp_path / "skipped", tests=skipped, report=reasons)
    proof = _by(res, "ts-code-proof")
    assert res.result == "FAIL" and proof and "AC 1" in proof[0].message
    # CRT-AC1, AC 1: a carrier that runs gives no failing finding
    res = _quick(tmp_path / "live", tests=GOOD, report=NAMED)
    assert not _by(res, "ts-code-proof") and res.result == "PASS", res.evidence


def test_crt_ac3_a_row_names_a_test_or_gives_a_reason(tmp_path: Path) -> None:  # CRT-AC3, AC 1
    # quick lane: no code span and no reason
    res = _quick(tmp_path / "q1", tests=GOOD, report=_report([
        ("AC 1", "done", ""), ("AC 2", "done", f"`{TEST}::test_exits_with_two`")]))
    named = _by(res, "ts-code-named")
    assert res.result == "FAIL" and len(named) == 1 and "AC 1" in named[0].message
    # a named test and one sentence of reason give no failing finding
    res = _quick(tmp_path / "q2", tests=GOOD, report=_report([
        ("AC 1", "done", f"`{TEST}::test_prints_one_line`"),
        ("AC 2", "done", "No test starts at the command because the loop child has no verb of its own.")]))
    assert not _by(res, "ts-code-named") and res.result == "PASS", res.evidence
    # a plan built in phases reads the same rows
    res = _planned(tmp_path / "p1", report=_report([
        ("AC 1", "done", ""), ("AC 2", "done", f"`{TEST}::test_missing_config_exits_with_code_2`")]))
    named = _by(res, "ts-code-named")
    assert len(named) == 1 and "AC 1" in named[0].message
    res = _planned(tmp_path / "p2", report=_report([
        ("AC 1", "done", f"`{TEST}::test_missing_config_prints_one_line_naming_the_file`"),
        ("AC 2", "done", "The exit code is set by the operating system, so no test of ours reaches it.")]))
    assert not _by(res, "ts-code-named"), [f.message for f in res.findings if f.status == "fail"]
    # no Rows section fails in the planned lane too
    res = _planned(tmp_path / "p3", report="# Code report: X\n\n## Verification\n\n- `git --version`: ok\n\n"
                                           "## Deviations\n\n- None\n")
    rows = _by(res, "ts-code-rows")
    assert rows and any("Rows" in f.message for f in rows)


def test_crt_ac4_a_named_test_counts_only_when_a_test_file_bears_it_out(tmp_path: Path) -> None:  # CRT-AC4, AC 1, AC 3
    tests = ('import pytest\n\n\ndef test_one():  # AC 1\n    assert True\n\n\ndef test_other():  # AC 3\n    assert True\n\n\n'
             '@pytest.mark.skip\ndef test_off():  # AC 2\n    assert True\n\n\ndef test_two():  # AC 2\n    assert True\n')
    bad = {"a name no file holds": f"`{TEST}::test_nowhere`",
           "a name that carries another criterion": f"`{TEST}::test_other`",
           "a skipped test": f"`{TEST}::test_off`",
           "a file that is not there": "`tests/test_gone.py::test_two`"}
    for label, note in bad.items():
        res = _quick(tmp_path / label.split()[1], tests=tests, report=_report([
            ("AC 1", "done", f"`{TEST}::test_one`"), ("AC 2", "done", note)]))
        named = _by(res, "ts-code-named")
        assert len(named) == 1 and "AC 2" in named[0].message, (label, [f.message for f in res.findings])
        # the same Note with a reason that stands is no failure
        res = _quick(tmp_path / (label.split()[1] + "-reason"), tests=tests, report=_report([
            ("AC 1", "done", f"`{TEST}::test_one`"), ("AC 2", "done", f"{note} No test can enter here because it is hardware.")]))
        assert not _by(res, "ts-code-named"), label
    res = _quick(tmp_path / "good", tests=tests, report=_report([
        ("AC 1", "done", f"`{TEST}::test_one`"), ("AC 2", "done", f"`{TEST}::test_two`")]))
    assert not _by(res, "ts-code-named")
    # PHC-B7: the phase gate reads no report and gives the same proof findings whatever the report says
    work = tmp_path / "phase"
    _copy(CASES / "1-done", work)
    ctx = _context("phase", work, {"expand": {"phases": "phases.md"}}, {}, ("src/tool/config.py", TEST))
    res = checks.phase_check(ctx)
    assert not [f for f in res.findings if f.criterion == "ts-code-named"]
    assert {f.status for f in res.findings if f.criterion == "ts-phs-proof"} == {"pass"}


def test_crt_ac21_the_naming_finding_says_which_condition_failed(tmp_path: Path) -> None:  # CRT-AC21, AC 4
    tests = ('import pytest\n\n\ndef test_one():  # AC 1\n    assert True\n\n\ndef test_other():  # AC 3\n    assert True\n\n\n'
             '@pytest.mark.skip\ndef test_off():  # AC 2\n    assert True\n')
    words = {"no row": "no row", "no span": "code span", "not found": "not found", "no id": "literal",
             "skipped": "skipped"}
    # a task with criteria 1 to 3 and a report whose rows are AC 1 and AC 2: the finding for AC 3 says no row
    res = _planned(tmp_path / "no-row", third=True, report=_report([
        ("AC 1", "done", "No test can enter here because it is hardware."),
        ("AC 2", "done", "The exit code is set by the operating system, so no test of ours reaches it.")]))
    named = _by(res, "ts-code-named")
    assert len(named) == 1 and "AC 3" in named[0].message, [f.message for f in res.findings]
    text = named[0].message.lower()
    assert words["no row"] in text and not [w for k, w in words.items() if k != "no row" and w in text], text
    # a row that exists with an empty Note, or a Note with no code span, says so and never says "no row"
    cases = {"no span": "Written.",
             "empty note": "",
             "not found": f"`{TEST}::test_nowhere`",
             "no id": f"`{TEST}::test_other`",
             "skipped": f"`{TEST}::test_off`"}
    for label, note in cases.items():
        res = _quick(tmp_path / label.replace(" ", "-"), tests=tests, report=_report([
            ("AC 1", "done", f"`{TEST}::test_one`"), ("AC 2", "done", note)]))
        named = _by(res, "ts-code-named")
        assert len(named) == 1 and "AC 2" in named[0].message, (label, [f.message for f in res.findings])
        text = named[0].message.lower()
        key = "no span" if label == "empty note" else label
        assert words[key] in text, (label, text)
        assert not [w for k, w in words.items() if k != key and w in text], (label, text)
    # a file that is not there is also "not found"
    res = _quick(tmp_path / "nofile", tests=tests, report=_report([
        ("AC 1", "done", f"`{TEST}::test_one`"), ("AC 2", "done", "`tests/test_gone.py::test_two`")]))
    assert "not found" in _by(res, "ts-code-named")[0].message.lower()
    # a reason of three words or more gives no finding
    res = _quick(tmp_path / "reason", tests=tests, report=_report([
        ("AC 1", "done", f"`{TEST}::test_one`"), ("AC 2", "done", "No test can enter here because it is hardware.")]))
    assert not _by(res, "ts-code-named")


def _preview_named(work: Path, report: str | None, folder: str = "docs/tasks", in_state: bool = True) -> Any:
    """The code gate's preview on the quick-lane case: the triage note sits in `folder` (named by the state when
    `in_state`) and the state holds no code report path; the report, when given, is the file `T.report.md` that the
    note's folder holds."""
    _copy(CASES / "3-quick", work)
    (work / folder).mkdir(parents=True, exist_ok=True)
    (work / folder / "T.triage.md").write_text((work / "triage_note.md").read_text(encoding="utf-8"), encoding="utf-8")
    (work / "code_report.md").unlink()
    (work / "triage_note.md").unlink()
    (work / TEST).write_text(GOOD, encoding="utf-8")
    if report is not None:
        (work / folder / "T.report.md").write_text(report, encoding="utf-8")
    state = {"triage": {"triage_note": f"{folder}/T.triage.md"}} if in_state else {}
    ctx = CheckContext(unit="code", workdir=work, request={"task_id": "T"},
                       artifacts=state,
                       values={"triage": {"route": "quick", "gaps": "none"}}, git=GitFacts(changed_paths=CHANGED),
                       allow=SPEC.allow_commands, out_dir=work.parent / f"{work.name}.out",
                       deadline_at=time.monotonic() + 60, preview=True)
    return run_check(SPEC.units["code"].gate, ctx)[0]


def test_ts_code_previewnamed_the_preview_reads_the_report_found_by_task_id(tmp_path: Path) -> None:
    # ts-code-previewnamed, AC 3: no report path in the state, the report is the file the note's folder holds
    miss = _report([("AC 1", "done", ""), ("AC 2", "done", f"`{TEST}::test_exits_with_two`")])
    res = _preview_named(tmp_path / "miss", miss)
    named = _by(res, "ts-code-named")
    assert len(named) == 1 and "AC 1" in named[0].message
    res = _preview_named(tmp_path / "hit", NAMED)
    assert not _by(res, "ts-code-named") and [f.status for f in res.findings if f.criterion == "ts-code-named"] == ["pass"]
    # with no report in the folder: no failure for the criterion and none for the report's absence
    res = _preview_named(tmp_path / "none", None)
    assert not _by(res, "ts-code-named") and not _by(res, "ts-code-rows"), [f.message for f in res.findings]
    # a nested `docs/tasks/` folder (the package's own) serves, with the note named by the state ...
    res = _preview_named(tmp_path / "nested-state", miss, folder="pkg/docs/tasks")
    named = _by(res, "ts-code-named")
    assert len(named) == 1 and "AC 1" in named[0].message, [f.message for f in res.findings]
    res = _preview_named(tmp_path / "nested-state-hit", NAMED, folder="pkg/docs/tasks")
    assert [f.status for f in res.findings if f.criterion == "ts-code-named"] == ["pass"]
    # ... or, when the state names no triage note, found by task id the way the preview finds the note
    for label, report, failing in (("nested-found", miss, True), ("nested-found-hit", NAMED, False)):
        res = _preview_planned(tmp_path / label, report)
        named = _by(res, "ts-code-named")
        assert bool(named) is failing and (not failing or "AC 1" in named[0].message), (label, res.findings)
    res = _preview_planned(tmp_path / "nested-found-none", None)
    assert not _by(res, "ts-code-named") and not _by(res, "ts-code-rows"), [f.message for f in res.findings]


def _preview_planned(work: Path, report: str | None) -> Any:
    """The code gate's preview on the plan built in phases: the state holds the plan and no triage note and no code
    report path; the note and the report sit in a nested `pkg/docs/tasks/` folder."""
    _copy(CASES / "1-done", work)
    folder = work / "pkg/docs/tasks"
    folder.mkdir(parents=True)
    (folder / "T.triage.md").write_text((CASES / "3-quick" / "triage_note.md").read_text(encoding="utf-8"), encoding="utf-8")
    (work / "code_report.md").unlink()
    (work / TEST).parent.mkdir(parents=True, exist_ok=True)
    (work / TEST).write_text(GOOD, encoding="utf-8")
    if report is not None:
        (folder / "T.report.md").write_text(report, encoding="utf-8")
    ctx = CheckContext(unit="code", workdir=work, request={"task_id": "T"},
                       artifacts={"expand": {"phases": "phases.md"}}, values={"triage": {"route": "plan"}},
                       git=GitFacts(changed_paths=("src/tool/config.py", TEST, "README.md")), allow=SPEC.allow_commands,
                       out_dir=work.parent / f"{work.name}.out", deadline_at=time.monotonic() + 60, preview=True)
    return run_check(SPEC.units["code"].gate, ctx)[0]


def test_crt_ac18_a_test_counts_for_a_task_criterion_only_by_its_own_id(tmp_path: Path) -> None:  # CRT-AC18, AC 2
    def tests_with(name: str, comment: str) -> str:
        gap = "  " if comment else ""
        return (f'"""Tests."""\n\n\ndef {name}():{gap}{comment}\n    assert True\n\n\n'
                'def test_exits_with_two():  # AC 2\n    assert True\n')

    def named(work: str, name: str, comment: str) -> list[Any]:
        res = _quick(tmp_path / work, tests=tests_with(name, comment),
                     report=_report([("AC 1", "done", f"`{TEST}::{name}`"),
                                     ("AC 2", "done", f"`{TEST}::test_exits_with_two`")]))
        return _by(res, "ts-code-named")

    # case 1: the id of a spec criterion alone does not carry AC 1
    spec_only = tests_with("test_prints_one_line", "# CRT-AC1")
    found = named("spec-only", "test_prints_one_line", "# CRT-AC1")
    assert len(found) == 1 and "AC 1" in found[0].message
    # case 2: `ac_1` in the name, or `AC 1` in a comment, carries it
    assert not named("by-name", "test_ac_1_prints_one_line", "")
    assert not named("by-comment", "test_prints_one_line", "# AC 1")
    # case 3: `AC 12` does not carry AC 1, in the name or in a comment
    for label, name, comment in (("name-12", "test_ac_12_prints_one_line", ""),
                                 ("comment-12", "test_prints_one_line", "# AC 12")):
        found = named(label, name, comment)
        assert len(found) == 1 and "AC 1" in found[0].message, label
    # a spec id spelled with an underscore in a name holds `ac1`, which the check counts for AC 1
    assert not named("underscore", "test_crt_ac1_prints_one_line", "")
    # case 4: a test that holds both ids counts for each
    both = tests_with("test_prints_one_line", "# CRT-AC1, AC 1")
    assert not named("both", "test_prints_one_line", "# CRT-AC1, AC 1")
    assert fmt.carried(both, "CRT-AC1")[0] and fmt.carried(both, "AC 1")[0]
    assert fmt.carried(spec_only, "CRT-AC1")[0] and not fmt.carried(spec_only, "AC 1")[0]


def test_crt_ac3_the_prompt_the_rule_and_the_example_ask_for_a_test_or_a_reason() -> None:  # CRT-AC3, AC 1
    prompt = (ROOT / "prompts" / "code.md").read_text(encoding="utf-8")
    rule = (ROOT / "rules" / "task-notes.rule.md").read_text(encoding="utf-8")
    example = rule.split("```markdown\n# Code report:", 1)[1].split("\n```", 1)[0]
    for label, text in (("prompt", prompt), ("rule", rule), ("example", example)):
        low = " ".join(text.lower().split())
        assert "public entry point" in low or label == "example", label
        assert ("rows table" if label == "prompt" else "## rows") in low, label
    for label, text in (("prompt", prompt), ("rule", rule)):
        low = " ".join(text.lower().split())
        assert "one sentence" in low and "every lane" in low, label
    assert "only in the quick lane" not in rule
    assert "| Row | Status | Note |" in example and "`tests/" in example


# -- leads and the evidence of proofs (phase 2) ---------------------------------------------------------

SRC_PARSE = "def parse(text):\n    return text.split()\n\n\ndef load(path):\n    return parse(path.read_text())\n"
SRC_LOG = ('def append(path, entry):\n    with open(path / "log.jsonl", "a") as fh:\n        fh.write(entry)\n\n\n'
           'def total(path):\n    return len((path / "log.jsonl").read_text().splitlines())\n')


def _two(first: str, second: str = "    assert True\n", head: str = "") -> str:
    return (f'"""Tests."""\n{head}\n\ndef test_prints_one_line():  # AC 1\n{first}\n\n'
            f"def test_exits_with_two():  # AC 2\n{second}")


def _leads(res: Any) -> list[Any]:
    return [f for f in res.findings if f.criterion == "ts-code-leads"]


def test_crt_ac5_a_replaced_function_of_the_change_is_a_lead(tmp_path: Path) -> None:  # CRT-AC5, AC 2
    patched = _two('    with patch("tool.config.parse") as p:\n        p.return_value = []\n        assert True\n',
                   head="from unittest.mock import patch\n")
    res = _quick(tmp_path / "a", tests=patched, report=NAMED, source=SRC_PARSE)
    leads = _leads(res)
    assert res.result != "FAIL" and not _by(res, "ts-code-leads"), res.evidence
    assert [f.status for f in leads] == ["maybe"] and "parse" in leads[0].message
    assert "test_prints_one_line" in leads[0].message and len(leads[0].message) <= 200 and len(leads[0].fix) <= 200
    # a clock no changed source file defines is no lead
    clock = _two('    with patch("time.monotonic") as p:\n        p.return_value = 1\n        assert True\n',
                 head="from unittest.mock import patch\n")
    res = _quick(tmp_path / "b", tests=clock, report=NAMED, source=SRC_PARSE)
    assert [f.status for f in _leads(res)] == ["pass"] and res.result == "PASS"
    # a test the change did not edit (a base and a diff that leave it out) is no lead
    work = tmp_path / "c"
    _copy(CASES / "3-quick", work)
    old = patched.replace("test_prints_one_line", "test_old_one") + "\n\ndef test_new():  # AC 3\n    assert True\n"
    (work / "src/tool").mkdir(parents=True, exist_ok=True)
    (work / "src/tool/config.py").write_text(SRC_PARSE, encoding="utf-8")
    (work / TEST).write_text(old, encoding="utf-8")
    git = ("git", "-c", "user.name=t", "-c", "user.email=t@example.com")
    for argv in (("init", "-q"), ("add", "-A"), ("commit", "-q", "-m", "base")):
        subprocess.run([*git, *argv], cwd=work, check=True, capture_output=True)
    base = subprocess.run(["git", "rev-parse", "HEAD"], cwd=work, check=True, capture_output=True, text=True).stdout.strip()
    (work / TEST).write_text(old.replace("def test_new():  # AC 3\n    assert True",
                                         "def test_new():  # AC 3\n    assert 1 == 1"), encoding="utf-8")
    both = _context("code", work, {}, {}, CHANGED)
    both.git = GitFacts(base=base, changed_paths=CHANGED)
    assert [lead.test for lead in checks._leads(both)] == []
    nobase = _context("code", work, {}, {}, CHANGED)  # no base: every test of a touched test file
    assert [lead.test for lead in checks._leads(nobase)] == ["test_old_one"]
    assert checks._leads(nobase)[0].what == "parse"


def test_crt_ac6_a_file_a_test_writes_by_hand_and_a_source_writes_is_a_lead(tmp_path: Path) -> None:  # CRT-AC6, AC 2
    by_hand = _two('    (tmp_path / "log.jsonl").write_text("1\\n2\\n")\n    assert total(tmp_path) == 2\n',
                   head="from tool.config import total\n").replace("def test_prints_one_line()",
                                                                  "def test_prints_one_line(tmp_path)")
    res = _quick(tmp_path / "a", tests=by_hand, report=NAMED, source=SRC_LOG)
    leads = _leads(res)
    assert res.result != "FAIL" and not _by(res, "ts-code-leads"), res.evidence
    assert [f.status for f in leads] == ["maybe"] and "log.jsonl" in leads[0].message
    # the same test calling the function that writes the file
    through = by_hand.replace("    assert total(tmp_path) == 2", "    append(tmp_path, 'x')\n    assert total(tmp_path) == 3"
                              ).replace("import total", "import append, total")
    res = _quick(tmp_path / "b", tests=through, report=NAMED, source=SRC_LOG)
    assert [f.status for f in _leads(res)] == ["pass"]
    # a file no source file writes
    other = by_hand.replace("log.jsonl", "notes.txt")
    res = _quick(tmp_path / "c", tests=other, report=NAMED, source=SRC_LOG)
    assert [f.status for f in _leads(res)] == ["pass"] and res.result == "PASS"


def test_crt_ac6_a_source_file_the_change_leaves_alone_still_makes_a_lead(tmp_path: Path) -> None:  # CRT-AC6, AC 2
    by_hand = _two('    (tmp_path / "log.jsonl").write_text("1\\n2\\n")\n    assert total(tmp_path) == 2\n',
                   head="from tool.config import total\n").replace("def test_prints_one_line()",
                                                                  "def test_prints_one_line(tmp_path)")
    work = tmp_path / "w"
    _copy(CASES / "3-quick", work)
    (work / "src/tool").mkdir(parents=True, exist_ok=True)
    (work / "src/tool/config.py").write_text(SRC_LOG, encoding="utf-8")
    (work / TEST).write_text(by_hand, encoding="utf-8")
    only_test = (TEST, "docs/tasks/T.triage.md")  # the writing source file is not among the changed paths
    leads = checks._leads(_context("code", work, {}, {}, only_test))
    assert [(lead.test, lead.kind, lead.what) for lead in leads] == [("test_prints_one_line", "file", "log.jsonl")]
    # the same test calling the function that writes the file, and a file no source file writes, give none
    (work / TEST).write_text(by_hand.replace("    assert total(tmp_path) == 2", "    append(tmp_path, 'x')\n    assert True"
                                             ).replace("import total", "import append, total"), encoding="utf-8")
    assert checks._leads(_context("code", work, {}, {}, only_test)) == []
    (work / TEST).write_text(by_hand.replace("log.jsonl", "notes.txt"), encoding="utf-8")
    assert checks._leads(_context("code", work, {}, {}, only_test)) == []
    # a replaced function is a lead only when a source file of the change defines it (CRT-B5)
    (work / TEST).write_text(_two('    with patch("tool.config.total"):\n        assert True\n',
                                  head="from unittest.mock import patch\n"), encoding="utf-8")
    assert checks._leads(_context("code", work, {}, {}, only_test)) == []


def test_crt_ac9_leads_do_not_read_the_report_and_are_bounded(tmp_path: Path) -> None:  # CRT-AC9, AC 3
    patched = _two('    with patch("tool.config.parse"):\n        assert True\n', head="from unittest.mock import patch\n")
    chatty = _report([("AC 1", "done", f"`{TEST}::test_prints_one_line` enters through the command `tool run`"),
                      ("AC 2", "done", f"`{TEST}::test_exits_with_two`")])
    one = _leads(_quick(tmp_path / "a", tests=patched, report=NAMED, source=SRC_PARSE))
    two = _leads(_quick(tmp_path / "b", tests=patched, report=chatty, source=SRC_PARSE))
    assert one and [(f.status, f.place, f.message, f.fix) for f in one] == [(f.status, f.place, f.message, f.fix)
                                                                          for f in two]
    work = tmp_path / "w"
    _copy(CASES / "3-quick", work)
    (work / "src/tool").mkdir(parents=True, exist_ok=True)
    (work / "src/tool/config.py").write_text(SRC_PARSE, encoding="utf-8")
    (work / TEST).write_text(patched, encoding="utf-8")
    # a failing git (a base no repository holds): every test of the touched test file
    failing = _context("code", work, {}, {}, CHANGED)
    failing.git = GitFacts(base="a" * 40, changed_paths=CHANGED)
    assert [lead.test for lead in checks._leads(failing)] == ["test_prints_one_line"]
    # a test file over 1,000,000 bytes gives no lead and no failure
    (work / TEST).write_text(patched + "# " + "x" * 1_000_001 + "\n", encoding="utf-8")
    assert checks._leads(_context("code", work, {}, {}, CHANGED)) == []
    # a change of over 500 paths gives no lead
    (work / TEST).write_text(patched, encoding="utf-8")
    many = (*CHANGED, *(f"src/gen/f{i}.py" for i in range(501)))
    assert checks._leads(_context("code", work, {}, {}, many)) == []
    assert [lead.test for lead in checks._leads(_context("code", work, {}, {}, CHANGED))] == ["test_prints_one_line"]


def test_crt_ac7_the_evidence_lists_each_test_that_proves_a_criterion(tmp_path: Path) -> None:  # CRT-AC7, AC 4
    tests = ('from unittest.mock import patch\n\n\ndef test_a():  # AC 1\n    with patch("tool.config.parse"):\n'
             '        assert True\n\n\ndef test_b():  # AC 1\n    assert True\n\n\ndef test_two():  # AC 2\n    assert True\n')
    rep = _report([("AC 1", "done", f"`{TEST}::test_a`"), ("AC 2", "done", f"`{TEST}::test_two`")])
    res = _quick(tmp_path / "a", tests=tests, report=rep, source=SRC_PARSE)
    tail = res.evidence.split("Criterion tests:")[1]
    assert res.evidence.rstrip().endswith(tail.rstrip()) and "\n" not in tail.strip()
    assert f"AC 1 -> {TEST}::test_a (lead: parse)" in tail and f"AC 1 -> {TEST}::test_b" in tail
    assert f"AC 2 -> {TEST}::test_two (only proof)" in tail
    assert tail.count("only proof") == 1


# -- the judge's brief -----------------------------------------------------------------------------------------


def _brief() -> str:
    return " ".join((ROOT / "judges" / "code.md").read_text(encoding="utf-8").split())


def test_crt_ac2_the_brief_reads_each_carrying_test_against_its_criterion() -> None:  # CRT-AC2, AC 1
    brief = _brief()
    assert "for each test that carries an acceptance criterion id, read the criterion in its spec" in brief
    for defect in ("would pass if the criterion's result were absent", "asserts nothing about the criterion", "skipped"):
        assert defect in brief


def test_crt_ac8_the_brief_reads_each_lead_and_flags_what_no_code_writes() -> None:  # CRT-AC8, AC 2, AC 3
    brief = _brief()
    assert "open, for each lead and each named test, the code that writes what the test reads and the code of a function the test replaces" in brief
    assert "flag a test the change adds or edits" in brief
    assert "record, state, finding or input" in brief and "a field or a form that no code writes" in brief
    assert "replaces the function its criterion is about" in brief
    assert "a stand-in for something outside the system" in brief and "a model call, a clock, a network host" in brief
    assert "a record whose every field and form some code writes" in brief and "are no flag" in brief
    assert "names the test and what it bypasses" in brief and "the entry point" in brief
    assert "none was found" in brief and "200 characters" in brief


def test_crt_ac13_the_brief_reads_each_named_test_to_the_call_it_starts_at() -> None:  # CRT-AC13, AC 1, AC 3
    brief = _brief()
    assert "read each named test, with the code it calls, down to the call it starts at" in brief
    assert "a command, a request, a start or resume of a run or an exported function of an interface is through a public entry point" in brief
    assert "hands a function an input the system derives itself is not" in brief
    assert "ts-code-entry" in brief and "naming the criterion and an entry point" in brief


def test_crt_ac9_the_brief_treats_the_report_as_a_claim_and_grades_a_flag_by_the_evidence() -> None:  # CRT-AC9, AC 3
    brief = _brief()
    assert "what the code report says of its tests is a claim to check against the test files and the code they call, and decides no flag" in brief
    assert "`ts-code-realpath` when the evidence marks its test the only proof" in brief
    assert "`ts-code-flagged` otherwise" in brief
