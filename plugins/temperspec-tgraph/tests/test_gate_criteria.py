"""GCR-B1 to GCR-B3: a gate holds no package fact; each package fact is a row of section 7 of its step's spec, apart from
the acceptance criteria; and a test of the package carries each row's id. `AC <n>` are the task's."""

from __future__ import annotations

import ast
import importlib
import io
import json
import re
import time
import tokenize
from pathlib import Path
from typing import Any

import pytest
from tempergraph.contracts import CheckFinding
from tempergraph.package.loader import load_package
from tempergraph.run.checks import CheckContext, GitFacts, run_check

ROOT = Path(__file__).resolve().parents[1]
SPECS = ROOT / "docs" / "specs"
TESTS = Path(__file__).resolve().parent
SELF = Path(__file__).resolve().name

ROW = re.compile(r"^- \[[ x]\] (ts-[a-z0-9-]+)(?: |$)", re.MULTILINE)
AC_ROW = re.compile(r"^- (?:\[[ x]\] )?([A-Za-z0-9-]+?)(?: \(|\s|$)", re.MULTILINE)


def _section(text: str, heading: str) -> str:
    """The body of the `## ` section whose heading holds `heading`, or an empty string."""
    parts = re.split(r"^## ", text, flags=re.MULTILINE)
    for part in parts[1:]:
        if heading in part.splitlines()[0]:
            return "\n".join(part.splitlines()[1:])
    return ""


def package_fact_ids(text: str) -> list[str]:
    return ROW.findall(_section(text, "7. Package facts"))


def criterion_ids(text: str) -> list[str]:
    ids = ROW.findall(_section(text, "6. Acceptance criteria"))
    ids += re.findall(r"^- ([A-Z0-9]+-AC\d+)", _section(text, "Acceptance criteria"), flags=re.MULTILINE)
    return ids


def spec_texts(folder: Path = SPECS) -> dict[str, str]:
    return {p.name: p.read_text(encoding="utf-8") for p in sorted(folder.glob("*.spec.md"))}


def all_facts() -> dict[str, list[str]]:
    """Section 7 id -> the specs that hold it."""
    held: dict[str, list[str]] = {}
    for name, text in spec_texts().items():
        for cid in package_fact_ids(text):
            held.setdefault(cid, []).append(name)
    return held


def declared_ids(doc: dict[str, Any]) -> list[str]:
    """Every criterion id of an outcome document: the final gate and the gate of each step."""
    ids = [c["id"] for c in doc.get("final", [])]
    for unit in doc.get("intermediate", {}).values():
        ids += [c["id"] for c in unit.get("criteria", [])]
    return ids


def outcome() -> dict[str, Any]:
    return json.loads((ROOT / "outcome.json").read_text(encoding="utf-8"))  # type: ignore[no-any-return]


def facts_in_outcome(doc: dict[str, Any], facts: Any) -> list[str]:
    return sorted(set(declared_ids(doc)) & set(facts))


def facts_in_both_sections(text: str) -> list[str]:
    return sorted(set(package_fact_ids(text)) & set(criterion_ids(text)))


def carriers(folder: Path = TESTS) -> dict[str, set[str]]:
    """For each test file, the words of the comments and names of its tests that are not marked skip or xfail."""
    out: dict[str, set[str]] = {}
    for path in sorted(folder.glob("test_*.py")):
        if path.name == SELF:
            continue
        source = path.read_text(encoding="utf-8")
        lines = source.splitlines()
        comments: dict[int, str] = {}
        for tok in tokenize.generate_tokens(io.StringIO(source).readline):
            if tok.type == tokenize.COMMENT:
                comments[tok.start[0]] = tok.string
        words: set[str] = set()
        for node in ast.walk(ast.parse(source)):
            if not isinstance(node, ast.FunctionDef) or not node.name.startswith("test_"):
                continue
            decorators = " ".join(ast.get_source_segment(source, d) or "" for d in node.decorator_list)
            if re.search(r"\b(skip|skipif|xfail)\b", decorators):
                continue
            first = min([node.lineno] + [d.lineno for d in node.decorator_list])
            while first > 1 and lines[first - 2].lstrip().startswith("#"):
                first -= 1
            text = " ".join(c for n, c in comments.items() if first <= n <= (node.end_lineno or n))
            for named in re.findall(r"(?<![a-z0-9])ts(?:_[a-z0-9]+)+", node.name):
                words.add(named.replace("_", "-"))
            words.update(re.findall(r"(?<![a-z0-9-])ts-[a-z0-9]+(?:-[a-z0-9]+)*", text))
        out[path.name] = words
    return out


def uncarried(ids: Any, folder: Path = TESTS) -> list[str]:
    seen: set[str] = set().union(*carriers(folder).values()) if carriers(folder) else set()
    return sorted(i for i in ids if i not in seen)


def test_gcr_ac1_ac_1_no_gate_criterion_and_no_brief_holds_a_package_fact() -> None:  # GCR-AC1, AC 1, AC 3, AC 4
    held = all_facts()
    # 26 rows of a section 7 from the first change, 3 from the triage preview (ts-tri-preview, ts-tri-previewed,
    # ts-tri-example) and 4 from the base failure answered once (ts-code-empty, -signature, -answered, -eachgate) and 1 from the lean tests (ts-code-onetest); the 27th, `ts-rev-step`, is stated by IRV-B9, IRV-B10 and IRV-B27 of the review spec
    # and 1 from the reading step's limit (ts-tri-told): the count of package facts agrees with the specs (AC 7)
    # and 3 from a comparison that finds no time: ts-code-basetime, ts-code-notime and ts-code-late (AC 10)
    # and 1 for a gate run killed at its limit: ts-code-hang
    # and 1 for the criterion-id rule of the prompts: ts-code-carries
    # and 1 for the clause rule of the prompts: ts-code-clauses
    # and 1 for the task-criterion id rule of the prompts: ts-code-taskid
    # and 1 for the discovery prompt's rule on its few preview calls: ts-dis-calls
    # and 1 for the wait rule of the code prompt: ts-code-wait (AC 4)
    # and 3 for a repair visit: ts-code-repair, ts-code-previewnamed and ts-code-fixfiles
    assert len(held) == 47
    facts = {*held, "ts-rev-step"}
    assert facts_in_outcome(outcome(), facts) == []
    for brief in sorted((ROOT / "judges").glob("*.md")):
        text = brief.read_text(encoding="utf-8")
        assert [i for i in facts if i in text] == [], brief.name
    stance = outcome()["judge"]["stance"]
    assert [i for i in facts if i in stance] == []
    for cid, specs in held.items():
        assert len(specs) == 1, (cid, specs)
    # the same through the engine's own loader: the criteria and the stance that the gates are handed
    loaded = load_package(ROOT).spec.outcome
    assert loaded is not None
    gate_ids = [c.id for c in (*loaded.final, *(c for u in loaded.intermediate.values() for c in u.criteria))]
    assert len(gate_ids) > 100
    assert sorted(set(gate_ids) & facts) == []
    assert [i for i in facts if i in str((loaded.judge or {}).get("stance", ""))] == []


def test_gcr_ac1_a_synthetic_outcome_that_holds_a_package_fact_is_refused_naming_it() -> None:  # GCR-AC1
    doc = {"final": [{"id": "ts-committed"}],
           "intermediate": {"code": {"criteria": [{"id": "ts-code-verify"}, {"id": "ts-code-once"}]}}}
    assert facts_in_outcome(doc, all_facts()) == ["ts-code-once"]
    clean = {"final": [{"id": "ts-committed"}], "intermediate": {"code": {"criteria": [{"id": "ts-code-verify"}]}}}
    assert facts_in_outcome(clean, all_facts()) == []


def test_gcr_ac2_no_package_fact_is_also_an_acceptance_criterion_and_no_empty_section_7() -> None:  # GCR-AC2
    for name, text in spec_texts().items():
        assert facts_in_both_sections(text) == [], name
        if not package_fact_ids(text):
            assert "## 7. Package facts" not in text, name
    assert "## 7. Package facts" not in spec_texts()["independent-review.spec.md"]


def test_gcr_ac2_a_spec_that_holds_an_id_in_both_sections_is_refused() -> None:  # GCR-AC2
    text = ("# x\n\n## 6. Acceptance criteria\n\n- [ ] ts-x-one A thing\n\n"
            "## 7. Package facts\n\n- [ ] ts-x-one The same thing\n- [ ] ts-x-two Another\n")
    assert facts_in_both_sections(text) == ["ts-x-one"]
    ok = text.replace("- [ ] ts-x-one The same thing\n", "")
    assert facts_in_both_sections(ok) == []


def test_gcr_ac3_every_package_fact_is_carried_by_a_test_that_runs() -> None:  # GCR-AC3
    assert uncarried(all_facts()) == []


def test_gcr_ac3_a_scratch_folder_that_lacks_an_id_or_skips_it_is_refused_naming_it(tmp_path: Path) -> None:
    # GCR-AC3
    (tmp_path / "test_a.py").write_text(
        "def test_one() -> None:  # ts-a-one\n    pass\n\n\n"
        "import pytest\n\n\n@pytest.mark.skip\ndef test_two() -> None:  # ts-a-two\n    pass\n\n\n"
        "# ts-a-three\ndef test_three() -> None:\n    pass\n\n\n"
        "def test_ts_a_four() -> None:\n    pass\n", encoding="utf-8")
    ids = ["ts-a-one", "ts-a-two", "ts-a-three", "ts-a-four", "ts-a-five"]
    assert uncarried(ids, tmp_path) == ["ts-a-five", "ts-a-two"]


# -- phase 3: the audit, the kept criteria and the fixtures of the changed checks ------------------------------------

# Figures of `outcome.json` before the 27 left: the run's base commit declared 147 criteria, 111 of them blockers;
# trunk added `ts-dis-answered` (a blocker) since, and the merged pull requests added `ts-set-scope`, `ts-set-later`
# (blockers), `ts-set-fallback`, `ts-code-lean`, `ts-plan-pins`, `ts-plan-budget`, `ts-plan-arch`, `ts-exp-pins`
# (blockers), `ts-code-covered`, `ts-rdc-paths` and `ts-rdc-ruleread` (blockers), so the figures to take 27 from (8 of them
# blockers) are 159 and 120.
BASE_CRITERIA, BASE_BLOCKERS = 161, 122  # 159 and 120, and `ts-code-without` and `ts-rev-examined` (blockers) added since the base


def test_ac_1_ts_code_without_is_a_blocker_of_the_code_gate() -> None:  # AC 1
    held = {c.id: c.severity for c in loaded_criteria()}
    assert held.get("ts-code-without") == "blocker"
# The count of `oversized-step` findings of the package's audit (`Definition.c1`) that a change may not exceed.
# At the base commit `outcome.json` gave triage 10, discovery 20 and code 20 blockers (over the limit of 8) and every
# other unit 8 or fewer; templates and file artifacts are under their limits: three findings. The blockers that the
# first-run scope (`setup`), the verification list and architecture checks (`plan`, `expand`) added put those three
# steps over the limit too: six findings, to be brought down by the owner's choice of which blockers to demote.
OVERSIZED_CEILING = 6
REMOVED = (  # the 27 criteria about the package itself, in the base outcome document
    "ts-dsh-limit", "ts-dis-over", "ts-dis-adrpointer", "ts-dis-narrow", "ts-dis-preview", "ts-dis-previewed",
    "ts-dis-pending", "ts-dis-gate", "ts-dis-mended", "ts-plan-reading",
    "ts-code-once", "ts-code-reuse", "ts-code-base", "ts-code-touch", "ts-code-passes", "ts-code-nobase",
    "ts-code-mixed", "ts-code-evidence", "ts-code-spend", "ts-code-preview", "ts-code-previewed", "ts-code-session",
    "ts-code-rerun", "ts-code-ran", "ts-code-left", "ts-code-leftrun", "ts-rev-step")
REMOVED_BLOCKERS = ("ts-dis-over", "ts-dis-adrpointer", "ts-rev-step", "ts-code-base", "ts-code-touch",
                    "ts-code-passes", "ts-code-nobase", "ts-code-mixed")
KEPT_FORM_ONLY = {  # the ten criteria of the task's table, with the severity they have at the base commit
    "ts-dis-uncertain": "blocker", "ts-rev-form": "blocker", "ts-dis-form": "blocker", "ts-plan-form": "blocker",
    "ts-plan-size": "blocker", "ts-exp-opened": "blocker", "ts-code-ruleread": "blocker", "ts-phs-proof": "blocker",
    "ts-tri-form": "blocker", "ts-code-order": "blocker"}


def oversized_findings() -> list[Any]:
    from tempergraph.audit.definition import Definition
    from tempergraph.package.loader import load_package

    spec = load_package(ROOT).spec
    audit = Definition(spec, "tempergraph.json", {})
    audit.c1()
    return [f for f in audit.found if f.rule == "oversized-step"]


def test_ac_5_the_audit_reports_no_more_oversized_steps_than_at_the_base_commit() -> None:  # AC 5
    found = oversized_findings()
    assert len(found) <= OVERSIZED_CEILING, [f.unit for f in found]


def loaded_criteria() -> list[Any]:
    """Every criterion the engine's loader hands the gates: the final gate's and each step's."""
    loaded = load_package(ROOT).spec.outcome
    assert loaded is not None
    return [*loaded.final, *(c for u in loaded.intermediate.values() for c in u.criteria)]


def test_ac_3_the_ten_form_only_criteria_keep_their_severity_and_none_is_among_the_27() -> None:  # AC 3
    # What this slice keeps true of criterion 3 (plan R9); the tolerance, stated fixes and demotions are slice q5b.
    held = {c.id: c.severity for c in loaded_criteria()}
    assert not set(KEPT_FORM_ONLY) & set(REMOVED)
    for cid, severity in KEPT_FORM_ONLY.items():
        assert held.get(cid) == severity, cid


def test_ac_4_only_the_27_left_outcome_json_and_the_eight_blockers_among_them_are_the_ones_named() -> None:  # AC 4
    # What this slice keeps true of criterion 4 (plan R10); the change table is slice q5b.
    assert len(REMOVED) == 27 and len(set(REMOVED)) == 27 and set(REMOVED_BLOCKERS) <= set(REMOVED)
    criteria = loaded_criteria()
    ids = [c.id for c in criteria]
    assert len(ids) == len(set(ids))
    assert set(ids) & set(REMOVED) == set()
    assert len(ids) == BASE_CRITERIA - 27
    assert sum(c.severity == "blocker" for c in criteria) == BASE_BLOCKERS - len(REMOVED_BLOCKERS)


CONSUMER = "the maintainers of the package and the owner who reads a run's gates"
FACTS = "test_package_facts.py"
GUARDS = {  # id -> the test file of the package that proves its fact after the change
    "ts-dsh-limit": FACTS, "ts-dis-narrow": FACTS, "ts-dis-preview": FACTS, "ts-plan-reading": FACTS,
    "ts-code-once": FACTS, "ts-code-preview": FACTS, "ts-code-left": FACTS,
    "ts-dis-over": "test_spec_budget_and_moved_ids.py", "ts-dis-adrpointer": "test_decision_accepted.py",
    "ts-dis-previewed": "test_discovery_preview.py", "ts-dis-pending": "test_discovery_preview.py",
    "ts-dis-gate": "test_discovery_preview.py", "ts-dis-mended": "test_discovery_preview.py",
    "ts-code-reuse": "test_code_base.py", "ts-code-base": "test_code_base.py", "ts-code-touch": "test_code_base.py",
    "ts-code-passes": "test_code_base.py", "ts-code-nobase": "test_code_base.py", "ts-code-mixed": "test_code_base.py",
    "ts-code-evidence": "test_code_base.py", "ts-code-spend": "test_code_base.py",
    "ts-code-previewed": "test_temperspec.py", "ts-code-session": "test_temperspec.py",
    "ts-code-rerun": "test_temperspec.py", "ts-code-ran": "test_temperspec.py",
    "ts-code-leftrun": "test_temperspec.py", "ts-rev-step": "test_independent_review.py"}


def change_table() -> list[dict[str, str]]:
    """The table of the 27: each criterion with its severity at the base commit, consumer, fires and form-only fires
    (none: the task's `Measured` section says no run's artifact can meet or miss them), the escapes attributed to it
    (none: no file of the checkout attributes an escape to a criterion, hand-off U10) and the guard of its fact."""
    return [{"id": cid, "severity": "blocker" if cid in REMOVED_BLOCKERS else "warning", "consumer": CONSUMER,
             "fires": "none", "form_only_fires": "none", "escapes": "none attributed", "guard": GUARDS[cid]}
            for cid in REMOVED]


def unguarded(table: list[dict[str, str]], folder: Path = TESTS) -> list[str]:
    held = carriers(folder)
    return sorted(r["id"] for r in table if r["id"] not in held.get(r["guard"], set()))


def test_ac_4_the_table_of_the_27_names_a_running_guard_for_each_and_none_is_still_a_criterion() -> None:  # AC 4
    # The cells rest on the task's `Measured` section and on hand-off U10; the table proves nothing of criterion 3.
    table = change_table()
    assert [r["id"] for r in table] == list(REMOVED)
    assert {r["id"] for r in table if r["severity"] == "blocker"} == set(REMOVED_BLOCKERS)
    assert all(r["escapes"] == "none attributed" for r in table)
    assert not {r["id"] for r in table} & set(declared_ids(outcome()))
    assert unguarded(table) == []
    broken = [dict(r) for r in table]
    broken[0]["guard"] = "test_gate_criteria.py"
    assert unguarded(broken) == [broken[0]["id"]]


PACKAGE = load_package(ROOT).spec
CHECKS = importlib.import_module("tgwf_temperspec.checks")
EVALS = ROOT / "evals" / "checks"
OWNER = {key: unit for unit in PACKAGE.order for key in (PACKAGE.units[unit].step.produces if PACKAGE.units[unit].step
                                                         else {})}


def run_fixture(unit: str, fixture: Path, work: Path) -> Any:
    """The unit's gate check on a copy of an eval fixture folder; the artifacts are its files named like a key."""
    for f in sorted(p for p in fixture.rglob("*") if p.is_file()):
        target = work / f.relative_to(fixture)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(f.read_bytes())
    artifacts: dict[str, dict[str, str]] = {}
    for f in sorted(p for p in work.iterdir() if p.is_file() and p.stem in OWNER):
        artifacts.setdefault(OWNER[f.stem], {})[f.stem] = f.name
    ctx = CheckContext(unit=unit, workdir=work, request={}, artifacts=artifacts, values={}, git=GitFacts(),
                       allow=PACKAGE.allow_commands, out_dir=work.parent / f"{work.name}.out",
                       deadline_at=time.monotonic() + 60)
    ctx.settings = {"deliverables": [], "outcome_check": PACKAGE.outcome.check.ref}  # type: ignore[union-attr]
    return run_check(PACKAGE.units[unit].gate, ctx)[0]


def declared(unit: str) -> set[str]:
    return {c["id"] for c in outcome()["intermediate"][unit]["criteria"]}


CASES = [  # (unit, must-pass fixture, must-fail fixture)
    ("discovery", "discovery/must-pass/2-new-spec", "discovery/must-fail/missing-section"),
    ("discovery_short", "discovery_short/must-pass/1-settled", "discovery_short/must-fail/long-reading-list"),
    ("plan", "plan/must-pass/2-simple", "plan/must-fail/row-without-requirement"),
]


@pytest.mark.parametrize(("unit", "good", "bad"), CASES)
def test_ac_5_a_changed_check_passes_its_must_pass_and_fails_its_must_fail_under_a_declared_criterion(
        unit: str, good: str, bad: str, tmp_path: Path) -> None:  # AC 5
    ok = run_fixture(unit, EVALS / good, tmp_path / "good")
    assert ok.result == "PASS", ok.evidence
    assert [f.criterion for f in ok.findings if f.criterion in REMOVED] == []
    no = run_fixture(unit, EVALS / bad, tmp_path / "bad")
    assert no.result == "FAIL"
    named = {f.criterion for f in no.findings if f.status == "fail"}
    assert named and named <= declared(unit) and not named & set(REMOVED), named


def test_ac_5_the_code_check_passes_a_finished_plan_without_a_finding_of_a_removed_criterion(tmp_path: Path) -> None:
    # AC 5
    ok = run_fixture("code", EVALS / "code" / "must-pass" / "1-done", tmp_path)
    assert ok.result == "PASS", ok.evidence
    assert [f.criterion for f in ok.findings if f.criterion in REMOVED] == []


def test_ac_5_the_code_check_fails_an_unfinished_plan_under_a_declared_criterion(tmp_path: Path) -> None:  # AC 5
    no = run_fixture("code", EVALS / "code" / "must-fail" / "open-row", tmp_path)
    assert no.result == "FAIL"
    named = {f.criterion for f in no.findings if f.status == "fail"}
    assert "ts-code-rows" in named and named <= declared("code")
    assert [f.criterion for f in no.findings if f.criterion in REMOVED] == []


def _review(work: Path, doc: str, check: str = "review_check") -> Any:
    unit = "review_verdict" if check == "review_verdict_check" else "independent_review"
    (work / "src").mkdir(parents=True)
    (work / "src" / "a.py").write_text("".join(f"line {i}\n" for i in range(1, 51)))
    (work / "docs" / "tasks").mkdir(parents=True)
    (work / "docs" / "tasks" / "i1.review.md").write_text(doc)
    ctx = CheckContext(unit=unit, workdir=work, request={"task_id": "i1"}, values={},
                       artifacts={"independent_review": {"findings": "docs/tasks/i1.review.md"}}, git=GitFacts(),
                       allow=PACKAGE.allow_commands, out_dir=work.parent / f"{work.name}.out",
                       deadline_at=time.monotonic() + 60)
    return getattr(CHECKS, check)(ctx)


def test_ac_5_the_review_check_passes_a_findings_document_and_fails_a_malformed_one(tmp_path: Path) -> None:  # AC 5
    ok = _review(tmp_path / "a", "# Review: i1\n\n## Findings\n\n1. `src/a.py:3` blocking: criterion 2 is not met\n")
    assert [f.criterion for f in ok.findings if f.criterion in REMOVED] == []
    doc = "docs/tasks/i1.review.md"
    assert [f.status for f in ok.findings if f.criterion == "ts-rev-form" and f.place == doc] == ["pass"]
    bad = _review(tmp_path / "b", "# Review: i1\n\n## Findings\n\n1. `src/a.py:900` blocking: no such line\n")
    failed = {f.criterion for f in bad.findings if f.status == "fail"}
    form = [f for f in bad.findings if f.criterion == "ts-rev-form"]
    assert not [f for f in form if f.status == "pass"]  # the document's own pass is gone
    assert "ts-rev-form" in failed and failed <= declared("independent_review")
    assert [f.criterion for f in bad.findings if f.criterion in REMOVED] == []


def test_ac_5_the_verdict_check_reports_a_blocking_finding_under_its_own_declared_criterion(tmp_path: Path) -> None:
    # AC 8: the criterion of the verdict unit is the only one its check names
    ok = _review(tmp_path / "a", "# Review: i1\n\n## Findings\n\n1. `src/a.py:3` blocking: criterion 2 is not met\n",
                 "review_verdict_check")
    assert ok.evidence.startswith("Blocking findings, go back to the `")
    named = {f.criterion for f in ok.findings}
    assert named == {"ts-rev-blockers"} and named <= declared("review_verdict")
    assert "ts-rev-blockers" not in declared("independent_review")


def test_ac_5_the_specs_this_run_changed_are_within_the_budget() -> None:  # AC 5
    for name in ("gate-criteria", "judge-reading", "code", "discovery", "discovery-short", "plan",
                 "independent-review", "overview"):
        path = SPECS / f"{name}.spec.md"
        raw = path.read_bytes()
        assert len(raw.splitlines()) <= 400 and len(raw) <= 30_720, name


def test_ac_5_the_tests_folder_holds_no_scratch_file() -> None:  # AC 5
    scratch = [p.name for p in TESTS.iterdir()
               if p.is_file() and (p.name.startswith("_probe") or p.name.endswith("_tmp.py"))]
    assert scratch == []


def test_ac_5_every_calibration_fixture_finding_loads_as_a_check_finding() -> None:  # AC 5
    files = sorted((ROOT / "evals" / "calibration" / "independent_review").glob("*/fixture/check.json"))
    assert files
    for path in files:
        data = json.loads(path.read_text(encoding="utf-8"))
        findings = data["findings"] if isinstance(data, dict) else data
        for f in findings:
            CheckFinding(**f)
