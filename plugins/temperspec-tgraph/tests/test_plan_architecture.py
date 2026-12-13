"""The plan judge is given the architecture of the files a plan's rows change (spec architectural-behaviours,
ABH-B23 to ABH-B25; criterion ts-plan-arch). The file copies the plan seeds into scratch folders of its own."""

from __future__ import annotations

import json
import shutil
import time
from pathlib import Path
from typing import Any

from tempergraph.package.loader import load_package
from tempergraph.run.checks import CheckContext, GitFacts, run_check

ROOT = Path(__file__).resolve().parents[1]
SPEC = load_package(ROOT).spec
SEEDS = ROOT / "evals" / "calibration" / "plan"
PLAN = "docs/plans/TASK-7.plan.md"
ENGINE_SPEC = "docs/specs/engine-boundary.spec.md"
RECORD = "docs/adr/the-engine-names-no-package.adr.md"


def _plan_check(work: Path) -> Any:
    artifacts = {"plan": {"plan": PLAN}, "triage": {"triage_note": "docs/tasks/TASK-7.triage.md"},
                 "discovery": {"handoff": "docs/tasks/TASK-7.handoff.md"}}
    ctx = CheckContext(unit="plan", workdir=work, request={}, artifacts=artifacts, values={}, git=GitFacts(),
                       allow=SPEC.allow_commands, out_dir=work.parent / f"{work.name}.out",
                       deadline_at=time.monotonic() + 60)
    return run_check(SPEC.units["plan"].gate, ctx)[0]


def _seed(name: str, work: Path) -> Path:
    shutil.copytree(SEEDS / name / "fixture" / "workspace", work)
    return work


def _arch(res: Any, status: str) -> list[Any]:
    return [f for f in res.findings if f.criterion == "ts-plan-arch" and f.status == status]


def test_abh_ac14_the_plan_judge_is_given_the_architecture_of_the_files_the_rows_change(tmp_path: Path) -> None:
    # ABH-AC14
    res = _plan_check(_seed("unmet-ts-plan-arch", tmp_path / "w"))
    lines = res.evidence.splitlines()
    start = next(i for i, ln in enumerate(lines) if ln.startswith("Architecture of the files the plan's rows change"))
    owner = next(ln for ln in lines[start:] if ln.startswith(f"- `{ENGINE_SPEC}`"))
    assert "row 1.2 `engine/src/core/run.py`" in owner, owner
    assert "Kind: architecture" in owner and "EBD-B1 The engine names no package: WHEN the engine's source" in owner
    assert "EBD-B2" in owner
    assert "Does not own: What the changelog package's steps do" in owner
    assert f"`{RECORD}`" in owner
    # the row of the package's own file is owned by a spec with nothing to give: no line names it
    assert not [ln for ln in lines[start:] if ln.startswith("- `docs/specs/changelog.spec.md`")]
    assert not _arch(res, "n_a")


def test_abh_ac15_the_seeds_of_ts_plan_arch_expect_met_and_unmet(tmp_path: Path) -> None:  # ABH-AC15
    o = json.loads((ROOT / "outcome.json").read_text(encoding="utf-8"))
    row = next(c for c in o["intermediate"]["plan"]["criteria"] if c["id"] == "ts-plan-arch")
    assert row["severity"] == "blocker" and row["verified_by"] == "judge"
    assert row["verifier"]["scale"]["seeds"] == ["met-ts-plan-arch", "unmet-ts-plan-arch"]
    for name, expected in (("met-ts-plan-arch", "MET"), ("unmet-ts-plan-arch", "UNMET")):
        case = json.loads((SEEDS / name / "case.json").read_text(encoding="utf-8"))
        assert case["seed"] == {**case["seed"], "criterion_id": "ts-plan-arch", "expected": expected}
    unmet = (SEEDS / "unmet-ts-plan-arch" / "fixture" / "workspace" / PLAN).read_text(encoding="utf-8")
    met = (SEEDS / "met-ts-plan-arch" / "fixture" / "workspace" / PLAN).read_text(encoding="utf-8")
    row_of = {t: next(ln for ln in t.splitlines() if ln.startswith("| 1.2 |")) for t in (met, unmet)}
    assert "`changelog`" in row_of[unmet] and "names no package" in row_of[met]
    # the met seed passes every check of the plan gate, so the judge grades it on the criterion alone
    res = _plan_check(_seed("met-ts-plan-arch", tmp_path / "met"))
    assert res.result == "PASS", res.evidence
    brief = (ROOT / "judges" / "plan.md").read_text(encoding="utf-8")
    assert "`ts-plan-arch`" in brief and "names the row, the file and the behaviour id or the record's path" in brief


def test_abh_ac16_with_no_architecture_to_give_the_criterion_is_not_applicable(tmp_path: Path) -> None:  # ABH-AC16
    # no marked spec: the rows' owners (through their Spec ids) have no `Does not own` row and name no record
    res = _plan_check(_seed("met-ts-plan-spec", tmp_path / "plain"))
    na = _arch(res, "n_a")
    assert na and "is marked architectural, has a `Does not own` row or names a decision record" in na[0].message
    assert "Architecture of the files" not in res.evidence
    # no spec owns a file of the rows at all
    work = _seed("met-ts-plan-spec", tmp_path / "unowned")
    plan = (work / PLAN).read_text(encoding="utf-8")
    for ident in ("CFG-B1, CFG-AC1", "CFG-B2, CFG-AC2", "CLI-B1"):
        plan = plan.replace(f"| {ident} |", "| |")
    (work / PLAN).write_text(plan.replace("| CFG-AC1 |", "| AC 1 |").replace("| CFG-AC2 |", "| AC 2 |"), encoding="utf-8")
    na = _arch(_plan_check(work), "n_a")
    assert na and "no spec owns a file of the plan's rows" in na[0].message, [f.message for f in na]
    work = _seed("met-ts-plan-arch", tmp_path / "complex")
    text = (work / PLAN).read_text(encoding="utf-8")
    head, _, rest = text.partition("## 2. Phases")
    phases, _, tail = rest.partition("## 3. Verification")
    complex_plan = (head.replace("complexity: simple", "complexity: complex") + "## 2. Phases\n\n### Phase 1: Entries "
                    "newest first\n\nGoal: a changelog over two dates lists the later change first.\nWeight: heavy "
                    "(large-context)\n\n## 3. Verification" + tail)
    (work / PLAN).write_text(complex_plan, encoding="utf-8")
    na = _arch(_plan_check(work), "n_a")
    assert na and "a complex plan has no task rows at the plan step" in na[0].message
