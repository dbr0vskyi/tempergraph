"""Task q6b, TRM-B6 to TRM-B13: the code, phase and outcome checks count a criterion as proved only by a collected
test that is not skipped, where the repository's collection can be read, and read the test files by id as before
where it cannot or on the quick lane. Every test builds its own scratch workspace, so the file passes alone."""

from __future__ import annotations

import dataclasses
import importlib
import json
import subprocess
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

from tempergraph.package.loader import load_package
from tempergraph.run.checks import CheckContext, GitFacts

ROOT = Path(__file__).resolve().parents[1]
SPEC = load_package(ROOT).spec
checks = importlib.import_module("tgwf_temperspec.checks")
CASES = ROOT / "evals" / "checks" / "code" / "must-pass"
OWNER = {key: unit for unit in SPEC.order for key in (SPEC.units[unit].step.produces if SPEC.units[unit].step else {})}
BASE = "b" * 40
TODAY = "✓ 2026-11-24"
TEST_B = "tests/test_b.py"
LISTER = "python3 list_tests.py"


def _put(work: Path, path: str, text: str = "") -> None:
    (work / path).parent.mkdir(parents=True, exist_ok=True)
    (work / path).write_text(text, encoding="utf-8")


def _declare(work: Path, collect: list[str] | None, lines: list[str] | None = None, code: int = 0) -> None:
    doc: dict[str, object] = {"schema_version": 1, "commands": ["git --version", LISTER]}
    if collect is not None:
        doc["collect_commands"] = collect
    _put(work, "tempergraph.commands.json", json.dumps(doc))
    body = "import sys\nopen('ran', 'w').write('ran')\n" + "".join(f"print({x!r})\n" for x in lines or [])
    _put(work, "list_tests.py", body + f"sys.exit({code})\n")


def _copy(src: Path, dst: Path) -> None:
    for f in sorted(p for p in src.rglob("*") if p.is_file()):
        _put(dst, str(f.relative_to(src)), f.read_text(encoding="utf-8"))


def _ctx(unit: str, work: Path, artifacts: dict[str, dict[str, str]], values: dict[str, Any] | None = None,
         changed: tuple[str, ...] = (), base: str = "", item: str | None = None) -> CheckContext:
    return CheckContext(unit=unit, item=item, workdir=work, request={}, artifacts=artifacts, values=values or {},
                        git=GitFacts(base=base, changed_paths=changed, clean=True), allow=SPEC.allow_commands,
                        out_dir=work.parent / f"{work.name}.out", deadline_at=time.monotonic() + 60)


def _fails(res: Any, criterion: str) -> list[Any]:
    return [f for f in res.findings if f.status == "fail" and f.criterion == criterion]


def _statuses(found: list[Any]) -> list[tuple[str, str]]:
    return [(f.status, f.message) for f in found]


DOCUMENT = (".tempergraph/traceability/code.md", ".tempergraph/traceability/time.json")


def _names_the_document(finding: Any) -> bool:
    return any(".tempergraph" in str(part) or "traceability" in str(part)
               for part in (finding.place, finding.message, finding.fix))


# -- ts-traced (the outcome check) -----------------------------------------------------------------------------------

SPEC_TEXT = """# Config

## Acceptance criteria

- CFG-AC1 (CFG-B1): Started with no `tool.toml`, the tool prints one line that names it
- CFG-AC2 (CFG-B2): Started with no `tool.toml`, the tool exits with code 2
"""
CARRIED = "def test_one():  # CFG-AC1\n    pass\n\n\ndef test_two():  # CFG-AC2\n    pass\n"


def _traced_work(tmp_path: Path, name: str, collect: list[str] | None, lines: list[str] | None = None,
                 code: int = 0, tests: str = CARRIED) -> Path:
    work = tmp_path / name
    work.mkdir()
    _put(work, "s.spec.md", SPEC_TEXT)
    _put(work, "tests/test_cfg.py", tests)
    _put(work, "tests/test_notes.py", "# CFG-AC1 CFG-AC2\n")  # ids in a file the collection does not list
    _declare(work, collect, lines, code)
    return work


def _traced(work: Path) -> tuple[list[Any], list[str]]:
    lines: list[str] = []
    ctx = _ctx("outcome", work, {})
    return checks._traced(ctx, ["s.spec.md"], checks._walk(ctx), lines=lines), lines


BOTH = ["tests/test_cfg.py::test_one", "tests/test_cfg.py::test_two"]


def test_trm_ac6_an_id_in_a_file_the_collection_does_not_list_fails_ts_traced(tmp_path: Path) -> None:
    """TRM-AC6: must-fail (an id typed in a file that is no collected test) and must-pass (a collected test)."""
    work = _traced_work(tmp_path, "fail", [LISTER], ["tests/test_cfg.py::test_one"])
    got, lines = _traced(work)
    assert [f.message.split()[0] for f in got if f.status == "fail"] == ["CFG-AC2"], _statuses(got)
    assert any(x.startswith("matrix built: .tempergraph/traceability/outcome.md") for x in lines)
    work = _traced_work(tmp_path, "pass", [LISTER], BOTH)
    got, _ = _traced(work)
    assert [f.status for f in got] == ["pass"], _statuses(got)


def test_trm_ac6_a_skipped_row_proves_nothing(tmp_path: Path) -> None:
    """TRM-AC6: a criterion named only by a skipped collected test is a finding that names it."""
    skipped = "import pytest\n\n\n@pytest.mark.skip\ndef test_one():  # CFG-AC1\n    pass\n\n\ndef test_two():  # CFG-AC2\n    pass\n"
    work = _traced_work(tmp_path, "skip", [LISTER], BOTH, tests=skipped)
    got, _ = _traced(work)
    bad = [f for f in got if f.status == "fail"]
    assert [f.message.split()[0] for f in bad] == ["CFG-AC1"] and "skipped" in bad[0].message, _statuses(got)


def test_trm_ac7_a_collection_that_cannot_be_read_leaves_ts_traced_as_it_is_today(tmp_path: Path) -> None:
    """TRM-AC7, TRM-AC9: no declared command, an exit code 2 or no `path::name` line gives the findings of a
    repository that declares none, and no `maybe` rises."""
    base, _ = _traced(_traced_work(tmp_path, "none", None))
    assert [f.status for f in base] == ["pass"]  # the id in a comment of any test file still passes
    for name, collect, lines, code in (("two", [LISTER], BOTH, 2), ("empty", [LISTER], ["2 tests collected"], 0)):
        got, evidence = _traced(_traced_work(tmp_path, name, collect, lines, code))
        assert _statuses(got) == _statuses(base)
        assert any(x.startswith("matrix not built: ") for x in evidence), evidence
    got, evidence = _traced(_traced_work(tmp_path, "two2", [LISTER], BOTH, 2))
    assert any("exited with code 2" in x for x in evidence), evidence
    got, evidence = _traced(_traced_work(tmp_path, "undeclared", None))
    assert any("no collection command is declared" in x for x in evidence), evidence


def test_trm_ac12_a_document_a_step_wrote_stands_for_no_collected_test(tmp_path: Path) -> None:
    """TRM-AC12: the document is rewritten by the check and never read."""
    work = _traced_work(tmp_path, "doc", [LISTER], ["tests/test_cfg.py::test_one"])
    _put(work, ".tempergraph/traceability/outcome.md",
         "| Criterion | Behaviours | Test | Entry |\n|---|---|---|---|\n| CFG-AC2 | CFG-B2 | tests/test_cfg.py::test_two | no lead found |\n")
    got, _ = _traced(work)
    assert [f.message.split()[0] for f in got if f.status == "fail"] == ["CFG-AC2"]
    assert "test_two" not in (work / ".tempergraph/traceability/outcome.md").read_text(encoding="utf-8")


# -- ts-phs-proof (the phase check) ----------------------------------------------------------------------------------


def _plan() -> str:
    head = "| Row | Kind | Req | File | Proves | Change | Completed |\n|---|---|---|---|---|---|---|"
    return "\n".join([
        "---\ntask: T-1\ncomplexity: complex\nstatus: in-progress\nspecs: []\n---\n", "# Plan: a goal\n",
        "## 0. Hand-off\n\n- Triage note: `triage_note.md`\n- Why this design: one place.\n",
        "## 1. Requirements\n\n| Req | Criteria | Statement | Spec ids |\n|---|---|---|---|\n| R1 | AC 1 | One | |\n",
        "## 2. Phases\n",
        "### Phase 1: Alpha\n\nGoal: alpha is reached.\nWeight: light\n", head,
        f"| 1.1 | test | R1 | `{TEST_B}` | AC 1 | A change | {TODAY} |",
        f"| 1.2 | code | R1 | `src/b.py` | | A change | {TODAY} |\n",
        "### Phase 2: Beta\n\nGoal: beta is reached.\nWeight: light\n", head,
        f"| 2.1 | code | R1 | `src/c.py` | | A change | {TODAY} |\n",
        "## 3. Verification\n\n- `git --version`\n\n| Criterion | Test | Command |\n|---|---|---|\n"
        f"| AC 1 | `{TEST_B}` | `git --version` |\n", "## 4. Docs to update\n\n- None\n"])


def _phase_work(tmp_path: Path, name: str, collect: list[str] | None, lines: list[str] | None = None, code: int = 0,
                tests: str = "# AC 1\ndef test_b(): ...\n") -> Path:
    work = tmp_path / name
    work.mkdir()
    _put(work, "plan.md", _plan())
    _put(work, "triage_note.md", "# Triage: T-1\n")
    _put(work, TEST_B, tests)
    _put(work, "src/b.py", "b = 1\n")
    _put(work, "src/c.py", "c = 1\n")
    _put(work, "notes.py", "# AC 1\n")  # an id in a comment of a file that is no test
    _declare(work, collect, lines, code)
    return work


def _phase(work: Path, item: str = "p1", changed: tuple[str, ...] = (TEST_B, "src/b.py", "src/c.py")) -> Any:
    return checks.phase_check(_ctx("phase", work, {"expand": {"phases": "plan.md"}, "triage": {
        "triage_note": "triage_note.md"}}, changed=changed, base=BASE, item=item))


def test_trm_ac6_the_phase_check_reads_the_collection(tmp_path: Path) -> None:
    """TRM-AC6: must-fail (the test that carries AC 1 is not collected) and must-pass (it is)."""
    work = _phase_work(tmp_path, "fail", [LISTER], ["tests/test_other.py::test_x"])
    _put(work, "tests/test_other.py", "def test_x(): ...\n")
    res = _phase(work)
    assert _fails(res, "ts-phs-proof") and "AC 1" in _fails(res, "ts-phs-proof")[0].message
    work = _phase_work(tmp_path, "pass", [LISTER], [f"{TEST_B}::test_b"])
    res = _phase(work)
    assert not _fails(res, "ts-phs-proof"), res.evidence
    assert "matrix built: .tempergraph/traceability/phase.md" in str(res.evidence)
    assert f"{TEST_B}::test_b" in (work / ".tempergraph/traceability/phase.md").read_text(encoding="utf-8")


def test_trm_ac6_a_skipped_phase_test_proves_nothing(tmp_path: Path) -> None:
    """TRM-AC6: a collected test with a skip mark leaves the criterion a finding."""
    tests = "import pytest\n\n# AC 1\n@pytest.mark.skip\ndef test_b(): ...\n"
    res = _phase(_phase_work(tmp_path, "skip", [LISTER], [f"{TEST_B}::test_b"], tests=tests))
    assert _fails(res, "ts-phs-proof") and "AC 1" in _fails(res, "ts-phs-proof")[0].message


def test_trm_ac7_the_phase_check_reads_as_today_where_the_collection_cannot_be_read(tmp_path: Path) -> None:
    """TRM-AC7, TRM-AC9: no declared command, an exit code 2 and no `path::name` line give no matrix and the
    findings of today, and the evidence says why."""
    for name, collect, lines, code, why in (("none", None, None, 0, "no collection command is declared"),
                                            ("two", [LISTER], [f"{TEST_B}::test_b"], 2, "exited with code 2"),
                                            ("empty", [LISTER], ["nothing"], 0, "printed no line")):
        res = _phase(_phase_work(tmp_path, name, collect, lines, code))
        assert not _fails(res, "ts-phs-proof"), res.evidence  # the id in the test file still proves it
        assert "matrix not built: " in str(res.evidence) and why in str(res.evidence), res.evidence


def test_trm_ac9_a_phase_that_asks_no_test_builds_no_matrix(tmp_path: Path) -> None:
    """TRM-AC9: no criterion asks a test, so no collection runs and the evidence says so."""
    work = _phase_work(tmp_path, "notest", [LISTER], [f"{TEST_B}::test_b"])
    res = _phase(work, item="p2")
    assert not (work / "ran").exists()
    assert "matrix not built: no criterion asks a test" in str(res.evidence)


def test_trm_ac11_the_evidence_names_no_path_of_the_document(tmp_path: Path) -> None:
    """TRM-AC11: the changed paths and the commit findings leave `.tempergraph/` out."""
    work = _phase_work(tmp_path, "paths", [LISTER], [f"{TEST_B}::test_b"])
    res = _phase(work, changed=(TEST_B, "src/b.py", "src/c.py", ".tempergraph/traceability/phase.md"))
    changed = [x for x in str(res.evidence).splitlines() if x.startswith("Changed")]
    assert changed and all(".tempergraph" not in x for x in changed), changed
    committed = [f for f in res.findings if f.criterion == "ts-phs-commit"]
    assert committed and all(".tempergraph" not in f"{f.place} {f.message}" for f in committed)


def test_trm_ac13_the_seconds_of_a_build_and_of_a_failed_collection_are_recorded(tmp_path: Path) -> None:
    """TRM-AC13: one entry per check and phase item, with a total, a failed collection included."""
    work = _phase_work(tmp_path, "time", [LISTER], [f"{TEST_B}::test_b"])
    _phase(work)
    record = json.loads((work / ".tempergraph/traceability/time.json").read_text(encoding="utf-8"))
    assert "phase:p1" in record["entries"] and record["total_s"] >= 0
    work = _phase_work(tmp_path, "timefail", [LISTER], [], 2)
    _phase(work)
    record = json.loads((work / ".tempergraph/traceability/time.json").read_text(encoding="utf-8"))
    assert "phase:p1" in record["entries"]


# -- ts-code-proof (the code check) ----------------------------------------------------------------------------------

FIRST = "tests/test_config.py::test_missing_config_prints_one_line_naming_the_file"
SECOND = "tests/test_config.py::test_missing_config_exits_with_code_2"
CHANGED = ("src/tool/config.py", "tests/test_config.py", "README.md")


def _code(tmp_path: Path, name: str, collect: list[str] | None, lines: list[str] | None = None, code: int = 0, *,
          setup: Callable[[Path], None] | None = None, changed: tuple[str, ...] = CHANGED,
          clean: bool = True, base: Callable[[Path], str] | None = None) -> tuple[Path, Any]:
    """`base` commits the workspace as it stands, may change files after that, and returns the base commit."""
    work = tmp_path / name
    _copy(CASES / "1-done", work)
    _declare(work, collect, lines, code)
    if setup is not None:
        setup(work)
    sha = base(work) if base is not None else ""
    artifacts = {OWNER[p.stem]: {p.stem: p.name} for p in work.glob("*.md") if p.stem in OWNER}
    ctx = _ctx("code", work, artifacts, {"triage": {"route": "plan"}}, changed, sha)
    if not clean:
        ctx.git = dataclasses.replace(ctx.git, clean=False)
    return work, checks.code_check(ctx)


def test_trm_ac6_the_code_check_reads_the_collection(tmp_path: Path) -> None:
    """TRM-AC6, AC 3: must-fail (the test that carries AC 2 is not collected) and must-pass (both are)."""
    _, res = _code(tmp_path, "fail", [LISTER], [FIRST])
    bad = _fails(res, "ts-code-proof")
    assert bad and "AC 2" in bad[0].message and all("AC 1" not in f.message for f in bad)
    work, res = _code(tmp_path, "pass", [LISTER], [FIRST, SECOND])
    assert not _fails(res, "ts-code-proof"), res.evidence
    assert "matrix built: .tempergraph/traceability/code.md" in str(res.evidence)
    assert "AC 2" in (work / ".tempergraph/traceability/code.md").read_text(encoding="utf-8")


def test_trm_ac7_the_code_check_reads_as_today_where_the_collection_cannot_be_read(tmp_path: Path) -> None:
    """TRM-AC7, TRM-AC9, AC 4: no matrix, the findings of a repository declaring none, and the reason in the evidence."""
    _, base = _code(tmp_path, "none", None)
    for name, lines, code in (("two", [FIRST], 2), ("empty", ["nothing"], 0)):
        _, res = _code(tmp_path, name, [LISTER], lines, code)
        assert _statuses([f for f in res.findings if f.criterion == "ts-code-proof"]) == _statuses(
            [f for f in base.findings if f.criterion == "ts-code-proof"])
        assert "matrix not built: " in str(res.evidence)
    assert "no collection command is declared" in str(base.evidence)


def test_trm_ac8_a_quick_lane_run_runs_no_collection(tmp_path: Path) -> None:
    """TRM-AC8: no collection command runs, the note's test files are read by id, and the evidence says so."""
    work = tmp_path / "quick"
    _copy(CASES / "3-quick", work)
    _declare(work, [LISTER], [FIRST])
    ctx = _ctx("code", work, {"triage": {"triage_note": "triage_note.md"}, "code": {"code_report": "code_report.md"}},
               {"triage": {"route": "quick", "gaps": "none"}}, ("src/tool/config.py", "tests/test_config.py"))
    res = checks.code_check(ctx)
    assert not (work / "ran").exists()
    assert "quick lane" in str(res.evidence) and "matrix not built" in str(res.evidence)


def test_trm_ac8_a_quick_lane_run_runs_no_collection_for_the_outcome_check(tmp_path: Path) -> None:
    """TRM-AC8: the outcome check runs no collection command and builds no matrix on the quick lane, `ts-traced`
    reads the test files of the workspace by id (the declared collection lists only one of the two tests), and
    the evidence says the run is on the quick lane."""
    work = _traced_work(tmp_path, "quick-outcome", [LISTER], ["tests/test_cfg.py::test_one"])
    _put(work, "triage_note.md", (CASES / "3-quick" / "triage_note.md").read_text(encoding="utf-8"))
    ctx = _ctx("outcome", work, {"triage": {"triage_note": "triage_note.md"}}, {"triage": {"route": "quick"}},
               changed=("s.spec.md", "tests/test_cfg.py"))
    res = checks.outcome_check(ctx)
    traced = [f for f in res.findings if f.criterion == "ts-traced"]
    assert [f.status for f in traced] == ["pass"], _statuses(traced)
    assert not (work / "ran").exists()
    assert not (work / ".tempergraph" / "traceability").exists()
    assert "matrix not built: the run is on the quick lane" in str(res.evidence)


# -- the matrix is a document the code check writes (AC 1, AC 5) ------------------------------------------------------

TWICE = '''

# AC 1
def test_missing_config_names_the_file_a_second_time():
    assert True


# AC 1
def test_missing_config_the_collection_does_not_list():
    assert True
'''


def _document_rows(work: Path, check: str = "code") -> list[tuple[str, str, str]]:
    """(criterion, test, entry) of each row of the matrix document of a check, read as a person reads it."""
    lines = (work / f".tempergraph/traceability/{check}.md").read_text(encoding="utf-8").splitlines()
    cells = [[c.strip() for c in line.split("|")[1:-1]] for line in lines if line.startswith("| ") and "---" not in line]
    return [(row[0], row[2], row[3]) for row in cells[1:]]  # the first row holds the column names


def test_trm_ac1_the_code_check_writes_a_row_for_each_collected_test_that_carries_a_criterion(tmp_path: Path) -> None:
    """TRM-AC1, AC 1: two collected tests carry `AC 1`; a third function that carries it and the collection does not
    list has no row. Each row holds the criterion, the test with its file and how the test enters the code."""
    second = "tests/test_config.py::test_missing_config_names_the_file_a_second_time"

    def add(work: Path) -> None:
        tests = work / "tests/test_config.py"
        tests.write_text(tests.read_text(encoding="utf-8") + TWICE, encoding="utf-8")

    work, res = _code(tmp_path, "rows", [LISTER], [FIRST, SECOND, second], setup=add)
    assert "matrix built: .tempergraph/traceability/code.md" in str(res.evidence)
    rows = _document_rows(work)
    assert sorted(t for c, t, _ in rows if c == "AC 1") == sorted([FIRST, second]), rows
    assert not any("collection_does_not_list" in t for _, t, _ in rows), rows
    assert [c for c, t, _ in rows if t == SECOND] == ["AC 2"], rows
    assert all(entry in ("no lead found", "around the entry") or entry.startswith("around the entry (") for _, _, entry in rows)
    header = (work / ".tempergraph/traceability/code.md").read_text(encoding="utf-8")
    assert "| Criterion | Behaviours | Test | Entry |" in header


def test_trm_ac10_the_code_check_writes_the_document_and_a_step_cannot(tmp_path: Path) -> None:
    """TRM-AC10, TRM-AC12, TRM-AC13, AC 5: a file a step left at the place of the document is rewritten by the
    check and read by none, and the seconds of the check are recorded for the run."""
    def step_wrote(work: Path) -> None:
        _put(work, ".tempergraph/traceability/code.md", "written by a step: AC 1 is proved by tests/test_config.py::test_ghost\n")

    work, res = _code(tmp_path, "step-wrote", [LISTER], [FIRST], setup=step_wrote)
    text = (work / ".tempergraph/traceability/code.md").read_text(encoding="utf-8")
    assert "written by a step" not in text and "test_ghost" not in text, text
    assert _document_rows(work) == [("AC 1", FIRST, "no lead found")]
    bad = _fails(res, "ts-code-proof")
    assert bad and "AC 2" in bad[0].message and all("AC 1" not in f.message for f in bad)  # the check read the collection
    record = json.loads((work / ".tempergraph/traceability/time.json").read_text(encoding="utf-8"))
    assert "code" in record["entries"] and record["total_s"] >= 0, record


# -- the lead of a test reaches the entry column (TRM-AC4, TRM-AC5) ----------------------------------------------------

LEAD_TESTS = '''

# AC 1
def test_missing_config_with_a_stand_in():
    with patch("tool.config.parse_config"):
        assert True


# AC 2
def test_missing_config_with_a_clock():
    with patch("time.monotonic"):
        assert True
'''


def _with_lead_tests(work: Path) -> None:
    """A source file of the change that defines `parse_config`, and two tests the change adds: one patches it, one
    patches only the clock, which no source file of the change defines."""
    source = work / "src/tool/config.py"
    source.write_text(source.read_text(encoding="utf-8") + "\n\ndef parse_config(text):\n    return text\n", encoding="utf-8")
    tests = work / "tests/test_config.py"
    tests.write_text(tests.read_text(encoding="utf-8") + LEAD_TESTS, encoding="utf-8")


def test_trm_ac4_a_lead_found_by_the_code_check_enters_around_the_entry(tmp_path: Path) -> None:
    """TRM-AC4, TRM-AC5: the check reads the lead in the test files itself; the matrix document it writes says
    `around the entry` and names the replaced function for the test that patches it, `no lead found` for the one
    that patches only the clock, and no entry says that a test starts at a public entry point."""
    stand_in, clock = "test_missing_config_with_a_stand_in", "test_missing_config_with_a_clock"
    listed = [FIRST, SECOND, f"tests/test_config.py::{stand_in}", f"tests/test_config.py::{clock}"]
    work, res = _code(tmp_path, "leads", [LISTER], listed, setup=_with_lead_tests)
    assert "matrix built: .tempergraph/traceability/code.md" in str(res.evidence)
    rows = {line.split("|")[3].strip().split("::")[1]: line.split("|")[4].strip()
            for line in (work / ".tempergraph/traceability/code.md").read_text(encoding="utf-8").splitlines()
            if line.startswith("| AC ")}
    assert rows[stand_in] == "around the entry (replaces `parse_config`)", rows
    assert rows[clock] == "no lead found", rows
    assert rows["test_missing_config_prints_one_line_naming_the_file"] == "no lead found", rows
    assert not any("public entry point" in entry for entry in rows.values()), rows
    assert any(f.criterion == "ts-code-leads" and f.status == "maybe" and stand_in in f.place
               for f in res.findings), _statuses(res.findings)


def test_trm_ac4_the_code_check_evidence_lists_each_lead_as_around_the_entry(tmp_path: Path) -> None:
    """TRM-AC4, CRT-AC17, AC 2: the evidence the code judge reads lists the test that patches a function of the change
    as `around the entry`, naming the test and the replaced function, and lists no test that has no lead."""
    stand_in, clock = "test_missing_config_with_a_stand_in", "test_missing_config_with_a_clock"
    listed = [FIRST, SECOND, f"tests/test_config.py::{stand_in}", f"tests/test_config.py::{clock}"]
    _, res = _code(tmp_path, "evidence-leads", [LISTER], listed, setup=_with_lead_tests)
    lines = str(res.evidence).splitlines()
    around = [x for x in lines if x.startswith("around the entry:")]
    assert len(around) == 1 and stand_in in around[0] and "parse_config" in around[0], around
    assert not any(clock in x for x in around), around
    assert not any("no lead found" in x for x in lines), lines


STORE = ('def append(path, entry):\n    with open(path / "log.jsonl", "a") as fh:\n        fh.write(entry)\n')
BY_HAND = '''

# AC 1
def test_missing_config_with_a_log_written_by_hand(tmp_path):
    (tmp_path / "log.jsonl").write_text("1\\n")
    assert True
'''


def test_trm_ac4_a_file_lead_found_by_the_code_check_names_the_file(tmp_path: Path) -> None:
    """TRM-AC4, TRM-AC5: a test that writes by hand a file a source file of the change writes enters `around the
    entry` naming the file, in the document the code check writes, and the evidence leads name it."""
    by_hand = "test_missing_config_with_a_log_written_by_hand"

    def add(work: Path) -> None:
        _put(work, "src/tool/store.py", STORE)
        tests = work / "tests/test_config.py"
        tests.write_text(tests.read_text(encoding="utf-8") + BY_HAND, encoding="utf-8")

    listed = [FIRST, SECOND, f"tests/test_config.py::{by_hand}"]
    work, res = _code(tmp_path, "file-lead", [LISTER], listed, setup=add, changed=(*CHANGED, "src/tool/store.py"))
    entries = {t.split("::")[1]: e for _, t, e in _document_rows(work)}
    assert entries[by_hand] == "around the entry (writes `log.jsonl` by hand)", entries
    assert entries["test_missing_config_prints_one_line_naming_the_file"] == "no lead found", entries
    assert not any("public entry point" in entry for entry in entries.values()), entries
    assert any(f.criterion == "ts-code-leads" and f.status == "maybe" and by_hand in f.place and "log.jsonl" in f.message
               for f in res.findings), _statuses(res.findings)


def test_trm_ac5_a_collected_test_the_change_did_not_edit_has_no_lead_found(tmp_path: Path) -> None:
    """TRM-AC5: with a base commit, a collected test that patches a function of the change but is not among the
    lines the run added or edited is `no lead found`; the one the run edited is a lead."""
    old, new = "test_missing_config_an_old_stand_in", "test_missing_config_a_new_stand_in"
    both = ('\n\n# AC 1\ndef test_missing_config_an_old_stand_in():\n    with patch("tool.config.parse_config"):\n'
            '        assert True\n\n\n# AC 2\ndef test_missing_config_a_new_stand_in():\n'
            '    with patch("tool.config.parse_config"):\n        assert True\n')

    def add(work: Path) -> None:
        source = work / "src/tool/config.py"
        source.write_text(source.read_text(encoding="utf-8") + "\n\ndef parse_config(text):\n    return text\n", encoding="utf-8")
        tests = work / "tests/test_config.py"
        tests.write_text(tests.read_text(encoding="utf-8") + both, encoding="utf-8")

    def commit_then_edit(work: Path) -> str:
        git = ("git", "-c", "user.name=t", "-c", "user.email=t@example.com")
        for argv in (("init", "-q"), ("add", "-A"), ("commit", "-q", "-m", "base")):
            subprocess.run([*git, *argv], cwd=work, check=True, capture_output=True)
        sha = subprocess.run(["git", "rev-parse", "HEAD"], cwd=work, check=True, capture_output=True, text=True).stdout.strip()
        tests = work / "tests/test_config.py"  # the run edits the second stand-in only
        tests.write_text(tests.read_text(encoding="utf-8").replace(
            f"def {new}():\n    with patch(\"tool.config.parse_config\"):\n        assert True",
            f"def {new}():\n    with patch(\"tool.config.parse_config\"):\n        assert 1 == 1"), encoding="utf-8")
        return sha

    listed = [FIRST, SECOND, f"tests/test_config.py::{old}", f"tests/test_config.py::{new}"]
    work, res = _code(tmp_path, "unedited", [LISTER], listed, setup=add, base=commit_then_edit)
    entries = {t.split("::")[1]: e for _, t, e in _document_rows(work)}
    assert entries[old] == "no lead found", entries
    assert entries[new] == "around the entry (replaces `parse_config`)", entries
    assert [f.place.split("::")[1] for f in res.findings if f.criterion == "ts-code-leads" and f.status == "maybe"] == [new]


# -- the matrix document is no change of the run (TRM-AC11) -----------------------------------------------------------

def test_trm_ac11_the_code_check_names_no_path_of_the_matrix_document(tmp_path: Path) -> None:
    """TRM-AC11, VCG-AC13: the code check wrote the document; `ts-code-commit` (passing here) and every other finding
    name no path of it, and the changed paths of the evidence do not list it. With an unclean workspace the check
    decides `ts-code-commit` first, starts no command and builds no document."""
    work, res = _code(tmp_path, "document", [LISTER], [FIRST, SECOND], changed=(*CHANGED, *DOCUMENT))
    assert (work / ".tempergraph/traceability/code.md").is_file()
    commit = [f for f in res.findings if f.criterion == "ts-code-commit"]
    assert [f.status for f in commit] == ["pass"], _statuses(commit)
    assert not [f for f in res.findings if _names_the_document(f)]
    changed = [x for x in str(res.evidence).splitlines() if x.startswith("Changed")]
    assert any(x.startswith("Changed paths since the run's base") for x in changed), changed
    assert all(".tempergraph" not in x for x in changed), changed
    work, res = _code(tmp_path, "unclean", [LISTER], [FIRST, SECOND], changed=(*CHANGED, *DOCUMENT), clean=False)
    assert not (work / ".tempergraph/traceability/code.md").exists()
    assert [f.status for f in res.findings if f.criterion == "ts-code-commit"] == ["fail"]
    assert "matrix built" not in str(res.evidence) and not [f for f in res.findings if _names_the_document(f)]


def test_trm_ac11_the_outcome_check_names_no_path_of_the_matrix_document(tmp_path: Path) -> None:
    """TRM-AC11: the outcome check wrote its document; `ts-committed` (failing here) and every other finding name
    no path of it, and the changed paths of the evidence do not list it."""
    work = _traced_work(tmp_path, "outcome-document", [LISTER], BOTH)
    _put(work, "plan.md", "---\ntask: t\nstatus: completed\n---\n\n# Plan: x\n\n## 3. Verification\n\n"
                          "- `git --version`\n- `pytest tests/test_cfg.py`\n")
    ctx = _ctx("outcome", work, {OWNER["plan"]: {"plan": "plan.md"}}, {"triage": {"route": "plan"}},
               changed=("s.spec.md", "tests/test_cfg.py", ".tempergraph/traceability/outcome.md"))
    ctx.git = dataclasses.replace(ctx.git, clean=False)
    res = checks.outcome_check(ctx)
    assert (work / ".tempergraph/traceability/outcome.md").is_file()
    committed = [f for f in res.findings if f.criterion == "ts-committed"]
    assert [f.status for f in committed] == ["fail"], _statuses(committed)
    assert not [f for f in res.findings if _names_the_document(f)]
    # VCG-AC9: the failing ts-committed keeps every command from starting, and each is named `not run`
    assert "`git --version`: not run" in res.evidence and "`pytest tests/test_cfg.py`: not run" in res.evidence
    changed = [x for x in str(res.evidence).splitlines() if x.startswith("Changed")]
    assert any(x.startswith("Changed paths since the run's base") for x in changed), changed
    assert all(".tempergraph" not in x for x in changed), changed
    # VCG-AC9: the failing `ts-committed` keeps every command from starting; each is named `not run`
    assert "`git --version`: not run" in str(res.evidence) and "`pytest tests/test_cfg.py`: not run" in str(res.evidence)
    assert [f.status for f in res.findings if f.criterion == "ts-verify"] == ["maybe"]
    assert not [f for f in res.findings if _names_the_document(f)]
