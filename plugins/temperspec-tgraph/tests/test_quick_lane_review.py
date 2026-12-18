"""Task i83: the review of a quick run (IRV-B1, IRV-B2, IRV-B4, IRV-B24 to IRV-B27).

Each test carries the spec criterion it proves and the task's AC 8 (the route), AC 9 (`scope.md`), AC 10 (the
reader's brief) or AC 11 (every blocking finding goes back to the code step)."""

from __future__ import annotations

import importlib
import time
from pathlib import Path
from types import SimpleNamespace
from typing import Any

from tempergraph.package.loader import load_package
from tempergraph.run.checks import CheckContext, GitFacts

ROOT = Path(__file__).resolve().parents[1]
SPEC = load_package(ROOT).spec
review = importlib.import_module("tgwf_temperspec.review")
checks = importlib.import_module("tgwf_temperspec.checks")
routing = importlib.import_module("tgwf_temperspec.routing")

SCOPE = ".tempergraph/review/scope.md"
TRIAGE = "docs/tasks/i1.triage.md"
NOTE = """# Triage: i1

## Task

SECRET-TASK-TEXT

## Acceptance criteria

1. A thing is done
2. Another thing is done

## Intent

- Goal: INTENT-SENTINEL

## Gaps

- G1 spec update: GAP-SENTINEL. Findable

## Uncertainties

UNCERTAIN-SENTINEL

## Route

- Deliver: code
- Route: quick

## Change

- Files: `src/app.py`
- Tests: `tests/test_app.py`
- Verify: `git --version`
- Specs: `docs/specs/a.spec.md` (A-B1, A-AC1)
"""


def _work(tmp_path: Path, note: str = NOTE) -> Path:
    (tmp_path / "docs" / "tasks").mkdir(parents=True, exist_ok=True)
    (tmp_path / TRIAGE).write_text(note, encoding="utf-8")
    (tmp_path / "src").mkdir(exist_ok=True)
    (tmp_path / "src" / "a.py").write_text("".join(f"line {i}\n" for i in range(1, 51)), encoding="utf-8")
    return tmp_path


def _before_ctx(work: Path, route: str) -> Any:
    return SimpleNamespace(workdir=work, request={"task_id": "i1"}, artifacts={"triage": {"triage_note": TRIAGE}},
                           git=GitFacts(), values={"triage": {"route": route}})


def _check_ctx(work: Path, route: str, findings: str) -> CheckContext:
    (work / "docs" / "tasks" / "i1.review.md").write_text(f"# Review: i1\n\n## Findings\n\n{findings}\n", encoding="utf-8")
    return CheckContext(unit="independent_review", workdir=work, request={"task_id": "i1"},
                        values={"triage": {"route": route}},
                        artifacts={"independent_review": {"findings": "docs/tasks/i1.review.md"}}, git=GitFacts(),
                        allow=SPEC.allow_commands, out_dir=work.parent / f"{work.name}.out",
                        deadline_at=time.monotonic() + 60, session=None, visit_session=None)


def _found(ctx: CheckContext, criterion: str) -> list[Any]:
    return [f for f in checks.review_check(ctx).findings if f.criterion == criterion]


# IRV-AC1 (IRV-B1), AC 8
def test_irv_ac1_ac8_the_join_sends_every_route_to_the_review() -> None:
    for route in ("quick", "plan", "discovery"):
        view = SimpleNamespace(values={"route": route})
        assert routing.route_code_join(view) == "independent_review", route


# IRV-AC2 (IRV-B2), AC 9
def test_irv_ac2_ac9_a_quick_run_gets_scope_with_the_change_section_and_nothing_else_of_the_note(tmp_path: Path) -> None:
    work = _work(tmp_path)
    assert routing.review_before(_before_ctx(work, "quick")) == {}
    text = (work / SCOPE).read_text(encoding="utf-8")
    for held in ("Files: `src/app.py`", "Tests: `tests/test_app.py`", "Verify: `git --version`", "Specs: `docs/specs/a.spec.md`"):
        assert held in text, held
    for left_out in ("SECRET-TASK-TEXT", "INTENT-SENTINEL", "GAP-SENTINEL", "UNCERTAIN-SENTINEL", "A thing is done"):
        assert left_out not in text, left_out


def test_irv_ac2_ac9_another_route_gets_no_scope_and_an_old_scope_is_cleared(tmp_path: Path) -> None:
    work = _work(tmp_path)
    routing.review_before(_before_ctx(work, "quick"))
    assert (work / SCOPE).is_file()
    routing.review_before(_before_ctx(work, "plan"))
    assert not (work / SCOPE).exists()
    routing.review_before(_before_ctx(work, "plan"))
    assert not (work / SCOPE).exists()


def test_irv_ac2_ac9_a_stale_scope_is_replaced(tmp_path: Path) -> None:
    work = _work(tmp_path)
    (work / SCOPE).parent.mkdir(parents=True, exist_ok=True)
    (work / SCOPE).write_text("STALE-SCOPE\n", encoding="utf-8")
    routing.review_before(_before_ctx(work, "quick"))
    assert "STALE-SCOPE" not in (work / SCOPE).read_text(encoding="utf-8")


# IRV-AC4 (IRV-B4), AC 9
def test_irv_ac4_ac9_the_criteria_input_still_holds_only_the_numbered_criteria(tmp_path: Path) -> None:
    work = _work(tmp_path)
    routing.review_before(_before_ctx(work, "quick"))
    criteria = (work / ".tempergraph/review/criteria.md").read_text(encoding="utf-8")
    assert "A thing is done" in criteria and "Another thing is done" in criteria
    assert "Files:" not in criteria and "INTENT-SENTINEL" not in criteria and "GAP-SENTINEL" not in criteria


# IRV-AC10, IRV-AC24 to IRV-AC26 (IRV-B26, IRV-B24, IRV-B25), AC 10
def test_irv_ac24_ac25_ac26_ac10_the_brief_states_what_the_reader_states_and_reads() -> None:
    text = " ".join((ROOT / "prompts" / "independent_review.md").read_text(encoding="utf-8").lower().split())
    assert ".tempergraph/review/scope.md" in text
    assert "whether it is met" in text and "name the test" in text  # IRV-AC24
    assert "each spec line" in text and "whether the code agrees" in text  # IRV-AC25
    assert "no further than the files of the change, their tests and those specs" in text  # IRV-AC26
    assert "criterion that is not met" in text and "code that disagrees with a spec line" in text and "blocking" in text


# IRV-AC27 (IRV-B27), AC 11
def test_irv_ac27_ac11_every_blocking_finding_of_a_quick_run_goes_to_the_code_step() -> None:
    touched = review.Finding(1, "src/a.py", 3, "blocking", "criterion 2 is not met")
    untouched = review.Finding(2, "README.md", 1, "blocking", "the readme is wrong")
    quiet = review.Finding(3, "src/a.py", 4, "not blocking", "a name")
    changed = ["src/a.py"]
    assert review.choose_step([touched], changed, quick=True) == "code"
    assert review.choose_step([untouched], changed, quick=True) == "code"
    assert review.choose_step([touched, untouched], changed, quick=True) == "code"
    assert review.choose_step([quiet], changed, quick=True) == ""
    assert review.choose_step([untouched], changed) == "plan"  # outside the quick lane, as before
    assert review.choose_step([untouched], changed, quick=False) == "plan"


def test_irv_ac27_ac11_the_review_check_of_a_quick_run_names_the_code_step_in_its_evidence(tmp_path: Path) -> None:
    work = _work(tmp_path)
    blocking = "1. `src/a.py:3` blocking: criterion 2 is not met"
    # a file the change did not touch: a planned run goes to `plan`, a quick run to `code`
    plain = checks.review_verdict_check(_check_ctx(work, "plan", blocking))
    assert plain.evidence.splitlines()[0] == "Blocking findings, go back to the `plan` step:"
    quick = checks.review_verdict_check(_check_ctx(work, "quick", blocking))
    assert quick.evidence.splitlines()[0] == "Blocking findings, go back to the `code` step:"
    assert not [f for f in plain.findings + quick.findings if f.criterion == "ts-rev-step"]  # ts-rev-step


def test_irv_ac27_ac11_a_quick_review_without_scope_fails_ts_rev_form(tmp_path: Path) -> None:
    work = _work(tmp_path)
    ctx = _check_ctx(work, "quick", "None")
    failing = [f for f in _found(ctx, "ts-rev-form") if f.status == "fail" and "scope.md" in (f.place + f.message)]
    assert failing
    routing.review_before(_before_ctx(work, "quick"))
    failing = [f for f in _found(ctx, "ts-rev-form") if f.status == "fail" and "scope.md" in (f.place + f.message)]
    assert not failing
    other = _check_ctx(_work(tmp_path / "other"), "plan", "None")
    assert not [f for f in _found(other, "ts-rev-form") if "scope.md" in (f.place + f.message)]
