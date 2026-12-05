"""The form of a criterion's test or reason in the code report (CRT-B1, CRT-B3, CRT-B4). The file builds its
own scratch workspaces from the recorded check cases, so it passes alone."""

from __future__ import annotations

import importlib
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


def _quick(work: Path, tests: str | None = None, report: str | None = None) -> Any:
    """The code gate's result on a copy of the quick-lane case, with a test file or a report of its own."""
    _copy(CASES / "3-quick", work)
    if tests is not None:
        (work / TEST).write_text(tests, encoding="utf-8")
    if report is not None:
        (work / "code_report.md").write_text(report, encoding="utf-8")
    ctx = _context("code", work, {"triage": {"triage_note": "triage_note.md"}, "code": {"code_report": "code_report.md"}},
                   {"triage": {"route": "quick", "gaps": "none"}}, CHANGED)
    return run_check(SPEC.units["code"].gate, ctx)[0]


def _planned(work: Path, report: str | None = None) -> Any:
    """The code gate's result on a copy of the plan built in phases."""
    _copy(CASES / "1-done", work)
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
    # CRT-AC1, AC 1: no test of the file carries AC 1
    res = _quick(tmp_path / "none", tests=GOOD.replace("# AC 1", "# one"), report=NAMED)
    proof = _by(res, "ts-code-proof")
    assert res.result == "FAIL" and proof and "AC 1" in proof[0].message
    # CRT-AC1, AC 1: the only carrier of AC 1 is skipped
    skipped = GOOD.replace("def test_prints", "@pytest.mark.skip\ndef test_prints").replace('"""Tests."""',
                                                                                          '"""Tests."""\nimport pytest')
    res = _quick(tmp_path / "skipped", tests=skipped, report=NAMED)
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
