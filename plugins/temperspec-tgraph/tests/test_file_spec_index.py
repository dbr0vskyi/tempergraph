"""The file-to-spec index and what the plan, expand, code and outcome checks read from it (specs file-spec-index,
FSI-B1 to FSI-B10, and verification-list, VFL-B1 to VFL-B7). The file builds its own scratch repositories."""

from __future__ import annotations

import hashlib
import importlib
import shutil
import subprocess
import time
from pathlib import Path
from typing import Any

from tempergraph.package.loader import load_package
from tempergraph.run.checks import CheckContext, GitFacts, git_facts, run_check
from tempergraph.run.outcome import outcome_unit

ROOT = Path(__file__).resolve().parents[1]
SPEC = load_package(ROOT).spec
fmt = importlib.import_module("tgwf_temperspec.specfmt")
fileindex = importlib.import_module("tgwf_temperspec.fileindex")
PLAN = "docs/plans/t.plan.md"
TRIAGE = "docs/tasks/t.triage.md"
HANDOFF = "docs/tasks/t.handoff.md"
A, B, OTHER = "docs/specs/session.spec.md", "docs/specs/sessions-ui.spec.md", "docs/specs/other.spec.md"


def _spec(title: str, prefix: str, depends: str = "", extra: str = "") -> str:
    dep = f"## Depends on\n\n- `{depends}`: what it uses ({'SES-B1'})\n\n" if depends else ""
    link = " (SES-B1)" if depends else ""
    return (f"# {title}\n\n## Purpose\n\nWhat {title.lower()} does.\n\n{dep}## Behaviours\n\n"
            f"### {prefix}-B1 Idle sessions end\n\nWHEN a session has been idle for 30 minutes THE service SHALL end "
            f"the session{link}.\n\n- GIVEN a session idle for 31 minutes WHEN a request arrives THEN it is refused\n\n"
            f"{extra}## Acceptance criteria\n\n- {prefix}-AC1 ({prefix}-B1): A request on a session idle for 31 minutes "
            "is refused\n")


BASE_FILES = {
    "tempergraph.commands.json": '{"schema_version": 1, "commands": ["pytest", "ruff check"]}\n',
    A: _spec("Session", "SES"),
    B: _spec("Sessions UI", "SUI", depends="session.spec.md"),
    OTHER: _spec("Other", "OTH"),
    "src/tool/__init__.py": "",
    "src/tool/config.py": "VALUE = 1\n",
    "src/tool/other.py": "OTHER = 1\n",
    "src/tool/plain.py": "PLAIN = 1\n",
    "config/defaults.toml": "a = 1\n",
    "tests/test_session.py": '"""SES-AC1."""\nfrom tool.config import VALUE\n\n\ndef test_idle():  # SES-AC1\n'
                             "    assert VALUE\n",
    "tests/test_other.py": '"""OTH-AC1."""\nfrom tool import other\n\n\ndef test_other():  # OTH-AC1\n'
                           "    assert other.OTHER\n",
    "tests/test_spec_form.py": 'from pathlib import Path\n\n\ndef test_form():\n'
                               '    assert list(Path("docs/specs").glob("*.spec.md"))\n',
    "tests/test_defaults.py": 'def test_defaults():\n    assert open("config/defaults.toml").read()\n',
    TRIAGE: "# Triage: t\n\n## Acceptance criteria\n\n1. A request on an idle session is refused\n",
}

# (id, kind, file, proves, req)
Row = tuple[str, str, str, str, str]
TEST_ROW: Row = ("1.1", "test", "tests/test_session.py", "AC 1", "R1")


def _plan(rows: list[Row], commands: list[str], *, spec_ids: str = "", specs: str = "", complexity: str = "simple",
          handoff: str = "") -> str:
    out = [f"---\ntask: t\ncomplexity: {complexity}\nstatus: planned\nspecs: [{specs}]\n---\n", "# Plan: t\n",
           f"## 0. Hand-off\n\n- Triage note: `{TRIAGE}`\n{handoff}",
           "## 1. Requirements\n\n| Req | Criteria | Statement | Spec ids |\n|---|---|---|---|\n"
           f"| R1 | AC 1 | x | {spec_ids} |\n| R2 | AC 1 | y | |\n",
           "## 2. Phases\n", "### Phase 1: part\n\nGoal: part is in place.\nWeight: light\n"]
    if complexity == "simple":
        out.append("| Row | Kind | Req | File | Proves | Change | Completed |\n|---|---|---|---|---|---|---|")
        out += [f"| {i} | {k} | {r} | `{f}` | {p} | Change it | |" for i, k, f, p, r in rows]
    out.append("\n## 3. Verification\n\n" + "".join(f"- `{c}`\n" for c in commands)
               + "\n| Criterion | Test | Command |\n|---|---|---|\n"
               + (f"| AC 1 | `tests/test_session.py` | `{commands[0]}` |\n" if commands else "")
               + "\n## 4. Docs to update\n\n- None\n")
    return "\n".join(out)


def _git(cwd: Path, *args: str) -> str:
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args], cwd=cwd,
                          capture_output=True, text=True, check=True).stdout


def _write(root: Path, files: dict[str, str]) -> None:
    for rel, text in files.items():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text(text, encoding="utf-8")


def _repo(root: Path, plan: str, *, changed: dict[str, str] | None = None, extra: dict[str, str] | None = None) -> str:
    """A base commit with the fixture files (and `extra`), then a run commit with `changed` and the plan."""
    root.mkdir(parents=True)
    _git(root, "init", "-q", "-b", "main")
    _write(root, {**BASE_FILES, **(extra or {})})
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "base")
    base = _git(root, "rev-parse", "HEAD").strip()
    _write(root, {**(changed or {}), PLAN: plan})
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "docs(temperspec): plan for t")
    return base


def _check(root: Path, unit: str, base: str) -> Any:
    key = {"plan": {"plan": PLAN}, "expand": {"phases": PLAN}}[unit]
    ctx = CheckContext(unit=unit, workdir=root, request={}, artifacts={unit: key, "triage": {"triage_note": TRIAGE}},
                       values={}, git=git_facts(root, base), allow=SPEC.allow_commands,
                       out_dir=root.parent / f"{root.name}.out", deadline_at=time.monotonic() + 60)
    return run_check(SPEC.units[unit].gate, ctx)[0]


def _by(res: Any, criterion: str, status: str = "fail") -> list[Any]:
    return [f for f in res.findings if f.criterion == criterion and f.status == status]


def _index(root: Path, files: list[str], plan: str | None = None) -> dict[str, Any]:
    every = [p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file() and ".git" not in p.parts]
    tests = [p for p in every if "/tests/" in f"/{p}"]
    return fileindex.file_index(lambda p: (root / p).read_text(encoding="utf-8") if (root / p).is_file() else None,
                                [p for p in every if p.endswith(".spec.md")], tests, files,
                                fmt.parse_plan(plan) if plan else None)


def _digest(root: Path) -> str:
    h = hashlib.sha256()
    for p in sorted(q for q in root.rglob("*") if q.is_file() and ".git" not in q.parts):
        h.update(p.relative_to(root).as_posix().encode() + p.read_bytes())
    return h.hexdigest()


# -- FSI-B1 to FSI-B8: the index -------------------------------------------------------------------------------


def test_fsi_ac1_the_index_writes_nothing_and_reads_the_specs_as_they_are_at_the_check(tmp_path: Path) -> None:
    # FSI-AC1
    root = tmp_path / "r"
    plan = _plan([TEST_ROW, ("1.2", "code", "src/tool/config.py", "", "R1")], ["pytest tests"], spec_ids="SES-B1")
    base = _repo(root, plan)
    before = _digest(root)
    res = _check(root, "plan", base)
    assert _digest(root) == before, "the plan check wrote a file"
    assert "File-to-spec index" in res.evidence and "`docs/specs/session.spec.md`" in res.evidence
    # a test that carries OTH-AC2, which no spec defines yet, reads `src/tool/plain.py`: no owner
    (root / "tests/test_plain.py").write_text("from tool.plain import PLAIN  # OTH-AC2\n", encoding="utf-8")
    (root / PLAN).write_text(_plan([TEST_ROW, ("1.2", "code", "src/tool/plain.py", "", "R2")], ["pytest tests"]),
                             encoding="utf-8")
    assert "`src/tool/plain.py`: owners `" not in _check(root, "plan", base).evidence
    # the spec is edited to define OTH-AC2: the next check reads it as edited
    (root / OTHER).write_text(_spec("Other", "OTH") + "- OTH-AC2 (OTH-B1): A second criterion\n", encoding="utf-8")
    res = _check(root, "plan", base)
    assert f"`src/tool/plain.py`: owners `{OTHER}` (tests/test_plain.py)" in res.evidence, res.evidence


def test_fsi_ac2_a_plan_row_makes_the_specs_of_its_ids_owners_of_its_file(tmp_path: Path) -> None:  # FSI-AC2
    root = tmp_path / "r"
    plan = _plan([TEST_ROW, ("1.2", "code", "src/tool/config.py", "", "R1"),
                  ("1.3", "code", "src/tool/plain.py", "", "R2"), ("1.4", "code", "config/defaults.toml", "OTH-AC1", "R2")],
                 ["pytest tests"], spec_ids="SES-B1")
    _repo(root, plan)
    index = _index(root, ["src/tool/config.py", "src/tool/plain.py", "config/defaults.toml"], plan)
    assert "row 1.2" in index["src/tool/config.py"].owners[A]
    assert index["src/tool/plain.py"].owners == {}
    assert index["config/defaults.toml"].owners == {OTHER: ["row 1.4"]}


def test_fsi_ac3_a_test_that_names_a_file_or_its_module_reads_it(tmp_path: Path) -> None:  # FSI-AC3
    root = tmp_path / "r"
    _repo(root, _plan([TEST_ROW], ["pytest tests"]),
          extra={"pkg/outcome.json": "{}\n", "pkg/tests/test_pkg.py": 'ROOT = "x"\nOUT = "outcome.json"\n'})
    index = _index(root, ["src/tool/config.py", "src/tool/other.py", "pkg/outcome.json", "src/tool/plain.py",
                          "config/defaults.toml"])
    assert index["src/tool/config.py"].readers == ["tests/test_session.py"]  # `from tool.config import`
    assert index["src/tool/other.py"].readers == ["tests/test_other.py"]  # `from tool import other`
    assert index["pkg/outcome.json"].readers == ["pkg/tests/test_pkg.py"]  # the path from the test's project folder
    assert index["pkg/outcome.json"].by_path == ["pkg/tests/test_pkg.py"]
    assert index["config/defaults.toml"].by_path == ["tests/test_defaults.py"]
    assert index["src/tool/config.py"].by_path == []
    assert index["src/tool/plain.py"].readers == []


def test_fsi_ac4_the_specs_whose_ids_a_reader_carries_own_the_file(tmp_path: Path) -> None:  # FSI-AC4
    root = tmp_path / "r"
    _repo(root, _plan([TEST_ROW], ["pytest tests"]), extra={
        "pkg/docs/specs/p.spec.md": _spec("P", "PPP"),
        "pkg2/tests/test_x.py": "from tool.plain import PLAIN  # PPP-AC1\n"})
    index = _index(root, ["src/tool/config.py", "config/defaults.toml", "tests/test_other.py", "src/tool/plain.py"])
    assert index["src/tool/config.py"].owners == {A: ["tests/test_session.py"]}
    # a reader in another component carries only an id of a spec whose `docs` folder is in `pkg/`
    assert index["src/tool/plain.py"].readers == ["pkg2/tests/test_x.py"] and index["src/tool/plain.py"].owners == {}
    assert index["config/defaults.toml"].readers == ["tests/test_defaults.py"]
    assert index["config/defaults.toml"].owners == {}  # its reader carries no id
    assert index["tests/test_other.py"].owners == {OTHER: ["tests/test_other.py"]}  # a test owns itself


def test_fsi_ac5_a_test_over_the_spec_files_tests_the_form_of_the_specs_below_its_project(tmp_path: Path) -> None:
    # FSI-AC5
    root = tmp_path / "r"
    _repo(root, _plan([TEST_ROW], ["pytest tests"]), extra={
        "pkg/docs/specs/p.spec.md": _spec("P", "PPP"), "other/docs/specs/c.spec.md": _spec("C", "CCC"),
        "pkg/tests/test_budget.py": 'import glob\n\n\ndef test_budget():\n    glob.glob("docs/specs/*.spec.md")\n'})
    index = _index(root, ["pkg/docs/specs/p.spec.md", "other/docs/specs/c.spec.md", A])
    assert index["pkg/docs/specs/p.spec.md"].form_tests == ["pkg/tests/test_budget.py"]
    assert index["other/docs/specs/c.spec.md"].form_tests == []
    assert set(index[A].form_tests) == {"tests/test_spec_form.py", "pkg/tests/test_budget.py"}  # the root holds both
    assert index[A].carriers == ["tests/test_session.py"]


def test_fsi_ac6_a_spec_that_depends_on_an_owner_is_read_only_context(tmp_path: Path) -> None:  # FSI-AC6
    root = tmp_path / "r"
    plan = _plan([TEST_ROW, ("1.2", "code", "src/tool/config.py", "", "R1")], ["pytest tests"], spec_ids="SES-B1")
    base = _repo(root, plan)
    index = _index(root, ["src/tool/config.py", "src/tool/other.py"], plan)
    assert index["src/tool/config.py"].dependents == [B]
    assert index["src/tool/other.py"].dependents == []
    res = _check(root, "plan", base)
    assert f"dependent specs, read only: `{B}`" in res.evidence, res.evidence
    assert not [f for f in res.findings if B in f.place or B in f.message]  # no finding asks to edit it


def test_fsi_ac7_the_related_specs_include_a_spec_that_depends_on_an_edited_spec(tmp_path: Path) -> None:
    # FSI-AC7
    root = tmp_path / "r"
    plan = _plan([TEST_ROW, ("1.2", "code", "src/tool/config.py", "", "R1")], ["pytest tests"], spec_ids="SES-B1")
    base = _repo(root, plan, changed={A: _spec("Session", "SES").replace("is refused\n", "is refused with 401\n")})
    res = _check(root, "plan", base)
    related = next(ln for ln in res.evidence.splitlines() if ln.startswith("Related specs:"))
    assert B in related and OTHER not in related, related


def test_fsi_ac8_the_plan_check_hands_on_only_the_entries_of_the_files_the_rows_name(tmp_path: Path) -> None:
    # FSI-AC8
    root = tmp_path / "r"
    plan = _plan([TEST_ROW, ("1.2", "code", "src/tool/config.py", "", "R1")], ["pytest tests"], spec_ids="SES-B1")
    base = _repo(root, plan)
    res = _check(root, "plan", base)
    assert "`src/tool/config.py`: owners" in res.evidence
    assert "`src/tool/other.py`" not in res.evidence  # owned by another spec, named by no row


# -- FSI-B9: the code check's lead -----------------------------------------------------------------------------


CODE_CASE = ROOT / "evals" / "checks" / "code" / "must-pass" / "1-done"
OWNER = {key: unit for unit in SPEC.order for key in (SPEC.units[unit].step.produces if SPEC.units[unit].step else {})}


def _code(work: Path, plan_specs: str = "") -> Any:
    shutil.copytree(CODE_CASE, work)
    _write(work, {OTHER: _spec("Other", "OTH"),
                  "tests/test_other.py": '"""OTH-AC1."""\nfrom tool.config import load  # OTH-AC1\n'})
    if plan_specs:
        phases = (work / "phases.md").read_text(encoding="utf-8").replace("specs: []", f"specs: [{plan_specs}]")
        (work / "phases.md").write_text(phases, encoding="utf-8")
    artifacts = {OWNER[p.stem]: {p.stem: p.name} for p in work.glob("*.md") if p.stem in OWNER}
    ctx = CheckContext(unit="code", workdir=work, request={}, artifacts=artifacts, values={"triage": {"route": "plan"}},
                       git=GitFacts(changed_paths=("src/tool/config.py", "tests/test_config.py", "README.md")),
                       allow=SPEC.allow_commands, out_dir=work.parent / f"{work.name}.out",
                       deadline_at=time.monotonic() + 60)
    return run_check(SPEC.units["code"].gate, ctx)[0]


def test_fsi_ac9_a_changed_file_an_untouched_specs_test_reads_is_a_lead(tmp_path: Path) -> None:  # FSI-AC9
    res = _code(tmp_path / "lead")
    leads = _by(res, "ts-code-covered", "maybe")
    assert len(leads) == 1, [(f.status, f.message) for f in res.findings if f.criterion == "ts-code-covered"]
    assert all(s in leads[0].message for s in (OTHER, "src/tool/config.py", "tests/test_other.py"))
    assert res.result != "FAIL" and not _by(res, "ts-code-covered"), res.evidence  # the lead fails nothing
    named = _code(tmp_path / "named", plan_specs=OTHER)
    assert not _by(named, "ts-code-covered", "maybe") and _by(named, "ts-code-covered", "pass")
    # a changed file no test reads: the case as recorded has no test of another spec
    plain = tmp_path / "plain"
    shutil.copytree(CODE_CASE, plain)
    artifacts = {OWNER[p.stem]: {p.stem: p.name} for p in plain.glob("*.md") if p.stem in OWNER}
    ctx = CheckContext(unit="code", workdir=plain, request={}, artifacts=artifacts,
                       values={"triage": {"route": "plan"}}, git=GitFacts(changed_paths=("src/tool/config.py",)),
                       allow=SPEC.allow_commands, out_dir=tmp_path / "plain.out", deadline_at=time.monotonic() + 60)
    res = run_check(SPEC.units["code"].gate, ctx)[0]
    assert not _by(res, "ts-code-covered", "maybe")


# -- FSI-B10: the count of collateral edits --------------------------------------------------------------------


def _outcome(root: Path, base: str) -> Any:
    ctx = CheckContext(unit="outcome", workdir=root, request={}, artifacts={}, values={},
                       git=git_facts(root, base, "main"), allow=SPEC.allow_commands, out_dir=root.parent / "out",
                       deadline_at=time.monotonic() + 60)
    ctx.settings = {"deliverables": [], "outcome_check": SPEC.outcome.check.ref}  # type: ignore[union-attr]
    return run_check(outcome_unit(SPEC).gate, ctx)[0]  # type: ignore[union-attr]


def test_fsi_ac10_the_outcome_check_counts_the_collateral_spec_edits(tmp_path: Path) -> None:  # FSI-AC10
    root = tmp_path / "r"
    edited = {A: _spec("Session", "SES").replace("is refused\n", "is refused with 401\n"),
              OTHER: _spec("Other", "OTH").replace("What other does.", "What the other capability does.")}
    base = _repo(root, _plan([TEST_ROW], ["pytest tests"]), changed=edited)
    res = _outcome(root, base)
    assert res.facts["collateral-edits"] == "1", res.facts
    clean = tmp_path / "clean"
    base = _repo(clean, _plan([TEST_ROW], ["pytest tests"]))
    assert _outcome(clean, base).facts["collateral-edits"] == "0"


# -- VFL-B1 to VFL-B7: the verification list -------------------------------------------------------------------


EDIT_A = {A: _spec("Session", "SES").replace("is refused\n", "is refused with 401\n")}


def test_vfl_ac1_a_test_that_carries_an_edited_specs_id_is_in_the_list(tmp_path: Path) -> None:  # VFL-AC1
    rows: list[Row] = [("1.1", "test", "tests/test_new.py", "AC 1", "R1"), ("1.2", "code", "src/tool/plain.py", "", "R1")]
    root = tmp_path / "miss"
    base = _repo(root, _plan(rows, ["pytest tests/test_new.py tests/test_spec_form.py"]), changed=EDIT_A)
    pins = _by(_check(root, "plan", base), "ts-plan-pins")
    assert any(f.place == A and "`tests/test_session.py`" in f.message for f in pins), [f.message for f in pins]
    root = tmp_path / "folder"
    base = _repo(root, _plan(rows, ["pytest tests"]), changed=EDIT_A)
    res = _check(root, "plan", base)
    assert not _by(res, "ts-plan-pins") and _by(res, "ts-plan-pins", "pass"), res.evidence


def test_vfl_ac2_a_test_of_an_edited_specs_form_is_in_the_list(tmp_path: Path) -> None:  # VFL-AC2
    rows: list[Row] = [TEST_ROW, ("1.2", "code", "src/tool/plain.py", "", "R1")]
    root = tmp_path / "miss"
    base = _repo(root, _plan(rows, ["pytest tests/test_session.py"]), changed=EDIT_A)
    pins = _by(_check(root, "plan", base), "ts-plan-pins")
    assert [f for f in pins if "`tests/test_spec_form.py`" in f.message], [f.message for f in pins]
    root = tmp_path / "nospec"
    base = _repo(root, _plan(rows, ["pytest tests/test_session.py"]))
    pins = _by(_check(root, "plan", base), "ts-plan-pins")
    assert not [f for f in pins if "test_spec_form" in f.message], [f.message for f in pins]


def test_vfl_ac3_a_test_that_names_an_edited_file_is_run_or_named(tmp_path: Path) -> None:  # VFL-AC3
    rows: list[Row] = [TEST_ROW, ("1.2", "code", "config/defaults.toml", "", "R1"),
                       ("1.3", "code", "src/tool/other.py", "", "R1")]
    root = tmp_path / "miss"
    base = _repo(root, _plan(rows, ["pytest tests/test_session.py"]))
    pins = _by(_check(root, "plan", base), "ts-plan-pins")
    assert [f for f in pins if "`tests/test_defaults.py`" in f.message and "config/defaults.toml" in f.message], \
        [f.message for f in pins]
    assert not [f for f in pins if "test_other.py" in f.message]  # it only imports the module of a row's file
    root = tmp_path / "named"
    why = "- `tests/test_defaults.py` is not run: it reads the file's first line only, which the change keeps\n"
    base = _repo(root, _plan(rows, ["pytest tests/test_session.py"], handoff=why))
    res = _check(root, "plan", base)
    assert not _by(res, "ts-plan-pins"), [f.message for f in _by(res, "ts-plan-pins")]


def test_vfl_ac4_the_evidence_lists_the_tests_that_pin_each_edited_spec(tmp_path: Path) -> None:  # VFL-AC4
    root = tmp_path / "r"
    base = _repo(root, _plan([TEST_ROW], ["pytest tests"]), changed=EDIT_A)
    res = _check(root, "plan", base)
    line = next(ln for ln in res.evidence.splitlines() if ln.startswith(f"Tests that pin `{A}`"))
    assert "tests/test_session.py" in line and "tests/test_spec_form.py" in line, line


def test_vfl_ac5_a_spec_the_plan_edits_over_the_budget_fails_the_plan(tmp_path: Path) -> None:  # VFL-AC5
    padding = "- GIVEN a long scenario WHEN it is read THEN it is long\n" * 600
    big = _spec("Session", "SES").replace("is refused\n\n## Acceptance", "is refused\n" + padding + "\n## Acceptance")
    root = tmp_path / "over"
    base = _repo(root, _plan([TEST_ROW], ["pytest tests"]), changed={A: big})
    budget = _by(_check(root, "plan", base), "ts-plan-budget")
    size = (root / A).stat().st_size
    assert size > 30_720 and budget and budget[0].place == A and f"{size:,} bytes" in budget[0].message
    root = tmp_path / "within"
    base = _repo(root, _plan([TEST_ROW], ["pytest tests"]), changed=EDIT_A)
    assert _by(_check(root, "plan", base), "ts-plan-budget", "pass")


def test_vfl_ac6_the_expand_check_asks_the_same_of_an_expanded_plan(tmp_path: Path) -> None:  # VFL-AC6
    rows: list[Row] = [TEST_ROW, ("1.2", "code", "src/tool/plain.py", "", "R1")]
    root = tmp_path / "miss"
    base = _repo(root, _plan(rows, ["pytest tests/test_other.py"]), changed=EDIT_A)
    pins = _by(_check(root, "expand", base), "ts-exp-pins")
    assert [f for f in pins if "`tests/test_session.py`" in f.message], [f.message for f in pins]
    root = tmp_path / "runs"
    base = _repo(root, _plan(rows, ["pytest tests"]), changed=EDIT_A)
    assert _by(_check(root, "expand", base), "ts-exp-pins", "pass")


def test_vfl_ac7_a_complex_plans_list_is_not_graded_at_the_plan(tmp_path: Path) -> None:  # VFL-AC7
    root = tmp_path / "r"
    base = _repo(root, _plan([], [], complexity="complex"), changed=EDIT_A)
    res = _check(root, "plan", base)
    assert _by(res, "ts-plan-pins", "n_a") and not _by(res, "ts-plan-pins")


def test_the_criteria_have_the_text_of_their_spec_rows() -> None:  # VFL-AC1, FSI-AC9, ABH-AC15
    import json
    o = json.loads((ROOT / "outcome.json").read_text(encoding="utf-8"))
    rows = {c["id"]: (unit, c) for unit, io in o["intermediate"].items() for c in io["criteria"]}
    for cid, unit, spec in (("ts-plan-pins", "plan", "plan"), ("ts-plan-budget", "plan", "plan"),
                            ("ts-plan-arch", "plan", "plan"), ("ts-exp-pins", "expand", "expand"),
                            ("ts-code-covered", "code", "code")):
        where, row = rows[cid]
        lines = (ROOT / "docs" / "specs" / f"{spec}.spec.md").read_text(encoding="utf-8").splitlines()
        assert where == unit and f"- [ ] {cid} {row['text']}" in lines, cid
    assert rows["ts-code-covered"][1]["severity"] == "warning"
    assert rows["ts-plan-arch"][1]["verified_by"] == "judge"
    assert rows["ts-plan-arch"][1]["verifier"]["scale"]["seeds"] == ["met-ts-plan-arch", "unmet-ts-plan-arch"]
