"""Task i67: the outcome check's guard for a spec the base branch changed since the run started (`ts-spec-fresh`),
with the criteria file that states it (SBS-B1 to SBS-B3, OUT-B16)."""

from __future__ import annotations

import importlib
import json
import re
import subprocess
import time
from pathlib import Path
from typing import Any

import pytest
from tempergraph.package.loader import load_package
from tempergraph.run.checks import CheckContext, GitFacts, git_facts, run_check
from tempergraph.run.outcome import outcome_unit

ROOT = Path(__file__).resolve().parents[1]
SPEC = load_package(ROOT).spec
checks = importlib.import_module("tgwf_temperspec.checks")
A = "docs/specs/a.spec.md"
B = "docs/specs/b.spec.md"
FIX = "bring the head of the base branch into the run's branch, then answer retry"


def _git(cwd: Path, *args: str) -> str:
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args], cwd=cwd,
                          capture_output=True, text=True, check=True).stdout.strip()


def _write(repo: Path, path: str, text: str) -> None:
    (repo / path).parent.mkdir(parents=True, exist_ok=True)
    (repo / path).write_text(text, encoding="utf-8")


def _commit(repo: Path, message: str) -> str:
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", message)
    return _git(repo, "rev-parse", "HEAD")


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    """`main` holds two specs; the run's branch `run` starts at that commit."""
    root = tmp_path / "repo"
    root.mkdir()
    _git(root, "init", "-q", "-b", "main")
    _write(root, A, "# A\n\nversion 1\n")
    _write(root, B, "# B\n\nversion 1\n")
    _write(root, "README.md", "readme\n")
    _commit(root, "base")
    _git(root, "checkout", "-q", "-b", "run")
    return root


def _base(repo: Path) -> str:
    return _git(repo, "rev-parse", "run")  # the run's branch has no commit yet: its tip is the base commit


def _on_main(repo: Path, change: Any) -> str:
    """Make a commit on `main` and come back to the run's branch; returns main's head."""
    dirty = bool(_git(repo, "status", "--porcelain"))
    if dirty:
        _git(repo, "stash", "push", "-q", "-u", "-m", "run files")
    _git(repo, "checkout", "-q", "main")
    change(repo)
    head = _commit(repo, "main moves")
    _git(repo, "checkout", "-q", "run")
    if dirty:
        _git(repo, "stash", "pop", "-q")
    return head


def _context(repo: Path, base: str, base_head: str, edited: tuple[str, ...]) -> CheckContext:
    git = GitFacts(base=base, base_head=base_head, changed_paths=edited)
    ctx = CheckContext(unit="outcome", workdir=repo, request={}, artifacts={}, values={}, git=git,
                       allow=SPEC.allow_commands, out_dir=repo.parent / "out", deadline_at=time.monotonic() + 60)
    ctx.settings = {"deliverables": [], "outcome_check": SPEC.outcome.check.ref}  # type: ignore[union-attr]
    return ctx


def _fresh(ctx: CheckContext, specs: list[str]) -> list[Any]:
    return checks._fresh(ctx, specs)  # type: ignore[no-any-return]


def _fails(found: list[Any]) -> list[Any]:
    return [f for f in found if f.status == "fail"]


# -- a spec the base branch changed fails the guard (SBS-B1) ----------------------------------------------


def test_a_spec_the_base_branch_changed_fails_and_is_named(repo: Path) -> None:  # SBS-AC1, SBS-AC2, SBS-AC6, AC 4
    base = _base(repo)
    _write(repo, A, "# A\n\nversion 2 by the run\n")
    head = _on_main(repo, lambda r: _write(r, A, "# A\n\nversion 1 changed on main\n"))
    got = _fresh(_context(repo, base, head, (A,)), [A])
    (bad,) = _fails(got)
    assert bad.criterion == "ts-spec-fresh" and bad.place == A and FIX in bad.fix


def test_only_the_changed_one_of_two_edited_specs_is_named(repo: Path) -> None:  # SBS-AC1, SBS-AC2, AC 4
    base = _base(repo)
    _write(repo, A, "# A\n\nrun edit\n")
    _write(repo, B, "# B\n\nrun edit\n")
    head = _on_main(repo, lambda r: _write(r, B, "# B\n\nmain edit\n"))
    got = _fresh(_context(repo, base, head, (A, B)), [A, B])
    assert [f.place for f in _fails(got)] == [B]


def test_a_spec_the_run_created_where_main_added_one_is_named(repo: Path) -> None:  # SBS-AC1, SBS-AC2, AC 4
    base = _base(repo)
    new = "docs/specs/new.spec.md"
    _write(repo, new, "# New\n\nthe run's text\n")
    head = _on_main(repo, lambda r: _write(r, new, "# New\n\nmain's text\n"))
    got = _fresh(_context(repo, base, head, (new,)), [new])
    assert [f.place for f in _fails(got)] == [new]


def test_a_spec_main_deleted_is_named(repo: Path) -> None:  # SBS-AC1, SBS-AC2, AC 4
    base = _base(repo)
    _write(repo, A, "# A\n\nrun edit\n")
    head = _on_main(repo, lambda r: (r / A).unlink())
    got = _fresh(_context(repo, base, head, (A,)), [A])
    assert [f.place for f in _fails(got)] == [A]


def test_a_failed_guard_fails_the_outcome_check_with_a_final_criterion(repo: Path) -> None:  # SBS-AC1, SBS-AC2, AC 4
    base = _base(repo)
    _write(repo, A, "# A\n\nrun edit\n")
    head = _on_main(repo, lambda r: _write(r, A, "# A\n\nmain edit\n"))
    res, _ = run_check(outcome_unit(SPEC).gate, _context(repo, base, head, (A,)))  # type: ignore[union-attr]
    assert res.result == "FAIL"
    assert [f.place for f in res.findings if f.criterion == "ts-spec-fresh" and f.status == "fail"] == [A]
    final = {c.id for c in SPEC.outcome.final}  # type: ignore[union-attr]
    assert {f.criterion for f in res.findings} <= final


# -- what passes, and what does not apply (SBS-B2, SBS-B3) ------------------------------------------------


def test_the_guard_passes_when_main_has_not_moved(repo: Path) -> None:  # SBS-AC3, AC 5
    base = _base(repo)
    _write(repo, A, "# A\n\nrun edit\n")
    got = _fresh(_context(repo, base, base, (A,)), [A])
    assert not _fails(got) and [f.status for f in got] == ["pass"]


def test_the_guard_passes_when_main_changed_other_files_only(repo: Path) -> None:  # SBS-AC3, AC 5
    base = _base(repo)
    _write(repo, A, "# A\n\nrun edit\n")
    head = _on_main(repo, lambda r: _write(r, "README.md", "readme changed\n"))
    assert head != base
    got = _fresh(_context(repo, base, head, (A,)), [A])
    assert not _fails(got) and [f.status for f in got] == ["pass"]


def test_the_guard_passes_when_the_head_is_behind_the_base_commit(repo: Path) -> None:  # SBS-AC3, AC 5
    _git(repo, "checkout", "-q", "main")
    old = _git(repo, "rev-parse", "HEAD")
    _write(repo, A, "# A\n\nversion 1.5\n")
    _commit(repo, "main moves on")
    _git(repo, "checkout", "-q", "run")
    _git(repo, "reset", "-q", "--hard", "main")  # the run starts after that commit
    base = _base(repo)
    _write(repo, A, "# A\n\nrun edit\n")
    got = _fresh(_context(repo, base, old, (A,)), [A])  # main was set back to the older text
    assert not _fails(got) and [f.status for f in got] == ["pass"]


def test_the_guard_passes_when_main_changed_the_spec_and_restored_it(repo: Path) -> None:  # SBS-AC3, AC 5
    base = _base(repo)
    _write(repo, A, "# A\n\nrun edit\n")
    _on_main(repo, lambda r: _write(r, A, "# A\n\nmain edit\n"))
    head = _on_main(repo, lambda r: _write(r, A, "# A\n\nversion 1\n"))
    got = _fresh(_context(repo, base, head, (A,)), [A])
    assert not _fails(got) and [f.status for f in got] == ["pass"]


def test_the_guard_passes_when_the_run_merged_the_changed_head(repo: Path) -> None:  # SBS-AC5
    base = _base(repo)
    _write(repo, A, "# A\n\nrun edit\n")
    _commit(repo, "run edits A")
    head = _on_main(repo, lambda r: _write(r, A, "# A\n\nmain edit\n"))
    assert _fails(_fresh(_context(repo, base, head, (A,)), [A]))
    _git(repo, "merge", "-q", "-s", "ours", "-m", "merge main", "main")
    got = _fresh(_context(repo, base, head, (A,)), [A])
    assert not _fails(got) and [f.status for f in got] == ["pass"]
    later = _on_main(repo, lambda r: _write(r, "README.md", "readme changed\n"))
    assert not _fails(_fresh(_context(repo, base, later, (A,)), [A]))
    again = _on_main(repo, lambda r: _write(r, A, "# A\n\nmain edits again\n"))
    assert [f.place for f in _fails(_fresh(_context(repo, base, again, (A,)), [A]))] == [A]


def test_a_run_with_no_base_branch_is_not_applicable(repo: Path) -> None:  # SBS-AC4, AC 5
    base = _base(repo)
    _write(repo, A, "# A\n\nrun edit\n")
    got = _fresh(_context(repo, base, "", (A,)), [A])
    assert [f.status for f in got] == ["n_a"] and "no base branch" in got[0].message
    assert got[0].criterion == "ts-spec-fresh"


def test_a_run_that_edited_no_spec_is_not_applicable(repo: Path) -> None:  # SBS-AC4, AC 5
    base = _base(repo)
    head = _on_main(repo, lambda r: _write(r, A, "# A\n\nmain edit\n"))
    got = _fresh(_context(repo, base, head, ()), [])
    assert [f.status for f in got] == ["n_a"] and "edited no spec" in got[0].message


def test_a_not_applicable_guard_fails_nothing_in_the_outcome_check(repo: Path) -> None:  # SBS-AC4, AC 5
    base = _base(repo)
    res, _ = run_check(outcome_unit(SPEC).gate, _context(repo, base, "", ()))  # type: ignore[union-attr]
    fresh = [f for f in res.findings if f.criterion == "ts-spec-fresh"]
    assert fresh and all(f.status == "n_a" for f in fresh)


# -- the run's own base: rows, edited specs and collateral (SBS-B5; AC 7) ---------------------------------------


def _merged(repo: Path) -> tuple[str, GitFacts]:
    """The run edits A; the base branch edits B (and a code file); the run merges the base branch."""
    base = _base(repo)
    _write(repo, A, "# A\n\nrun prose edit\n")
    _commit(repo, "run edits A")
    _on_main(repo, lambda r: (_write(r, B, "# B\n\nmain prose edit\n"), _write(r, "src/m.py", "m = 1\n")))
    _git(repo, "merge", "-q", "--no-ff", "-m", "merge main", "main")
    facts = git_facts(repo, base, "main")
    assert facts is not None
    return base, facts


def _ctx_of(repo: Path, facts: GitFacts) -> CheckContext:
    ctx = CheckContext(unit="outcome", workdir=repo, request={}, artifacts={}, values={}, git=facts,
                       allow=SPEC.allow_commands, out_dir=repo.parent / "out", deadline_at=time.monotonic() + 60)
    ctx.settings = {"deliverables": [], "outcome_check": SPEC.outcome.check.ref}  # type: ignore[union-attr]
    return ctx


def test_sbs_ac9_a_spec_only_the_base_branch_edited_is_not_an_edited_spec(repo: Path) -> None:  # SBS-AC9, AC 7
    base, facts = _merged(repo)
    assert facts.own_base and facts.own_base != base
    have, _ = checks._edited_specs(_ctx_of(repo, facts))
    assert have == [A]


def test_sbs_ac10_no_spec_finding_names_a_spec_only_the_base_branch_edited(repo: Path) -> None:  # SBS-AC10, AC 7
    _, facts = _merged(repo)
    res, _ = run_check(outcome_unit(SPEC).gate, _ctx_of(repo, facts))  # type: ignore[union-attr]
    named = {f.place.split(":")[0] for f in res.findings
             if f.criterion in ("ts-spec-form", "ts-spec-cap", "ts-spec-links", "ts-collateral")}
    assert B not in named
    assert A in {f.place for f in res.findings if f.criterion == "ts-collateral"}  # the run's own edit still is


def test_sbs_ac10_collateral_reads_the_diff_from_the_own_base(repo: Path) -> None:  # SBS-AC10, AC 7
    base, facts = _merged(repo)
    ctx = _ctx_of(repo, facts)
    seen = []
    real = ctx.run
    ctx.run = lambda cmd, *a, **k: (seen.append(cmd), real(cmd, *a, **k))[1]  # type: ignore[method-assign]
    checks._collateral(ctx, [A])
    diffs = [c for c in seen if c.startswith("git diff --unified=0")]
    assert diffs and all(facts.own_base in c and base not in c for c in diffs)


def test_sbs_ac10_with_an_empty_own_base_the_checks_read_the_base(repo: Path) -> None:  # SBS-AC10, AC 7
    base = _base(repo)
    _write(repo, A, "# A\n\nrun prose edit\n")
    ctx = _ctx_of(repo, GitFacts(base=base, changed_paths=(A,)))
    assert [f.place for f in checks._collateral(ctx, [A])] == [A]
    ctx_none = _ctx_of(repo, GitFacts(base="", own_base="", changed_paths=(A,)))
    assert [f.status for f in checks._collateral(ctx_none, [A])] == ["n_a"]


DONE = ROOT / "evals" / "checks" / "code" / "must-pass" / "1-done"


def _code_ctx(tmp_path: Path, git: GitFacts) -> CheckContext:
    for f in sorted(p for p in DONE.rglob("*") if p.is_file()):
        _write(tmp_path, f.relative_to(DONE).as_posix(), f.read_text(encoding="utf-8"))
    artifacts = {"code": {"code_report": "code_report.md"}, "expand": {"phases": "phases.md"}}
    return CheckContext(unit="code", workdir=tmp_path, request={}, artifacts=artifacts, git=git,
                        values={"triage": {"route": "plan"}}, allow=SPEC.allow_commands,
                        out_dir=tmp_path.parent / f"{tmp_path.name}.out", deadline_at=time.monotonic() + 60)


def _code_changed(tmp_path: Path, git: GitFacts) -> list[Any]:
    res, _ = run_check(SPEC.units["code"].gate, _code_ctx(tmp_path, git))
    return [f for f in res.findings if f.criterion == "ts-code-changed"]


RUN_PATHS = ("tests/test_config.py", "src/tool/config.py", "README.md")


def test_sbs_ac8_kmk_ac15_a_row_whose_file_only_the_base_branch_changed_fails_ts_code_changed(tmp_path: Path) -> None:
    # SBS-AC8, KMK-AC15, AC 7: the paths of a merged run are the run's own; src/tool/config.py was changed by the base branch only
    own = GitFacts(base="abc123", own_base="def456", changed_paths=("tests/test_config.py", "README.md"))
    got = _code_changed(tmp_path, own)
    assert got and all(f.status == "fail" for f in got) and any("src/tool/config.py" in f.place for f in got)


def test_sbs_ac8_kmk_ac15_a_row_whose_file_the_run_changed_passes_ts_code_changed(tmp_path: Path) -> None:  # SBS-AC8, KMK-AC15, AC 7
    got = _code_changed(tmp_path, GitFacts(base="abc123", own_base="def456", changed_paths=RUN_PATHS))
    assert [f.status for f in got] == ["pass"]
    assert [f.status for f in _code_changed(tmp_path / "b", GitFacts(base="abc123", changed_paths=RUN_PATHS))] == ["pass"]


def test_sbs_ac8_ts_code_changed_with_no_base_and_no_own_base_is_not_applicable(tmp_path: Path) -> None:  # SBS-AC8, KMK-AC15, AC 7
    got = _code_changed(tmp_path, GitFacts(base="", own_base="", changed_paths=RUN_PATHS))
    assert [f.status for f in got] == ["n_a"]
    got = _code_changed(tmp_path / "c", GitFacts(base="", own_base="def456", changed_paths=RUN_PATHS))
    assert [f.status for f in got] == ["pass"]


PHASE_PLAN = ("---\ntask: T-1\ncomplexity: complex\nstatus: in-progress\nspecs: []\n---\n\n# Plan: a goal\n\n"
              "## 0. Hand-off\n\n- Triage note: `triage_note.md`\n\n## 1. Requirements\n\n"
              "| Req | Criteria | Statement | Spec ids |\n|---|---|---|---|\n| R1 | AC 1 | One | |\n\n## 2. Phases\n\n"
              "### Phase 1: Alpha\n\nGoal: alpha.\nWeight: light\n\n"
              "| Row | Kind | Req | File | Proves | Change | Completed |\n|---|---|---|---|---|---|---|\n"
              "| 1.1 | test | R1 | `tests/test_a.py` | AC 1 | A | ✓ 2026-11-24 |\n"
              "| 1.2 | code | R1 | `src/a.py` | | A | ✓ 2026-11-24 |\n\n"
              "## 3. Verification\n\n- `git --version`\n\n| Criterion | Test | Command |\n|---|---|---|\n"
              "| AC 1 | `tests/test_a.py` | `git --version` |\n\n## 4. Docs to update\n\n- None\n")


def _phase(tmp_path: Path, git: GitFacts) -> list[Any]:
    for name, body in (("plan.md", PHASE_PLAN), ("triage_note.md", "# Triage: T-1\n"),
                       ("tests/test_a.py", "# AC 1\ndef test_a(): ...\n"), ("src/a.py", "a = 1\n")):
        _write(tmp_path, name, body)
    ctx = CheckContext(unit="phase", item="p1", workdir=tmp_path, request={}, values={},
                       artifacts={"expand": {"phases": "plan.md"}, "triage": {"triage_note": "triage_note.md"}},
                       git=git, allow=SPEC.allow_commands, out_dir=tmp_path.parent / f"{tmp_path.name}.out",
                       deadline_at=time.monotonic() + 60)
    return [f for f in checks.phase_check(ctx).findings if f.criterion == "ts-phs-changed"]


def test_sbs_ac8_phc_ac6_a_row_whose_file_only_the_base_branch_changed_fails_ts_phs_changed(tmp_path: Path) -> None:
    # SBS-AC8, PHC-AC6, AC 7
    got = _phase(tmp_path, GitFacts(base="b" * 40, own_base="c" * 40, changed_paths=("tests/test_a.py",)))
    assert [f.status for f in got] == ["fail"] and got[0].place == "`src/a.py`".strip("`")


def test_sbs_ac8_phc_ac6_a_row_whose_file_the_run_changed_passes_ts_phs_changed(tmp_path: Path) -> None:
    # SBS-AC8, PHC-AC6, AC 7
    both = ("tests/test_a.py", "src/a.py")
    assert [f.status for f in _phase(tmp_path, GitFacts(base="b" * 40, own_base="c" * 40, changed_paths=both))] == ["pass"]
    assert [f.status for f in _phase(tmp_path / "e", GitFacts(base="b" * 40, changed_paths=both))] == ["pass"]
    assert [f.status for f in _phase(tmp_path / "n", GitFacts(base="", own_base="", changed_paths=both))] == ["n_a"]


# -- the criteria file (AC 4, AC 5, ts-spec-fresh) --------------------------------------------------------


def _rows() -> dict[str, str]:
    text = (ROOT / "docs" / "specs" / "overview.spec.md").read_text(encoding="utf-8")
    return {m.group(1): m.group(2) for line in text.splitlines()
            if (m := re.match(r"^- \[[ xX]\] (ts-\S+) (.+)$", line))}


def _outcome() -> dict[str, Any]:
    return json.loads((ROOT / "outcome.json").read_text(encoding="utf-8"))  # type: ignore[no-any-return]


def test_the_criteria_file_has_the_revision_entry_that_cites_the_issues() -> None:  # AC 4, AC 5, ts-spec-fresh
    o = _outcome()
    entry = next(r for r in o["revisions"] if "issues 61 and 67" in r.get("note", ""))
    assert entry["revision"] >= 12 and entry["origin"] == "authored"
    assert o["revision"] == o["revisions"][-1]["revision"] >= entry["revision"]


def test_ts_spec_fresh_is_a_blocker_checked_by_the_outcome_check() -> None:  # AC 4, AC 5, ts-spec-fresh
    row = next(c for c in _outcome()["final"] if c["id"] == "ts-spec-fresh")
    assert row["text"] == _rows()["ts-spec-fresh"]
    assert row["severity"] == "blocker" and row["verified_by"] == "check"
    assert row["verifier"]["check"] == "tgwf_temperspec.checks:outcome_check" and row["check_method"].strip()
    served = [c for io in _outcome()["intermediate"].values() for c in io["criteria"]
              if "ts-spec-fresh" in (c.get("serves") or [])]
    assert served == []  # OUT-B16: no unit criterion serves it


# -- `ts-traced` after a merge, and the existing gap (SBS-B6, SBS-B7; AC 6, AC 9) --------------------------------

SP = "docs/specs/sp.spec.md"


def _sp_spec(count: int = 4, words: dict[int, str] | None = None, extra: str = "",
             reword: tuple[int, ...] = ()) -> str:
    words = words or {}
    out = ["# SP", "", "## Purpose", "", "Holds a few rules.", "", "## Behaviours", ""]
    for n in range(1, count + 1):
        out += [f"### SP-B{n} Rule {n}", "", f"WHEN a {words.get(n, 'thing')} {n} happens THE tool SHALL react.", "",
                f"- GIVEN a {n} WHEN it happens THEN the tool reacts", ""]
    out += ["## Acceptance criteria", ""]
    out += [f"- SP-AC{n} (SP-B{n}): Rule {n} {'reworded ' if n in reword else ''}holds" for n in range(1, count + 1)]
    return "\n".join(out) + "\n" + extra


def _sp_repo(tmp_path: Path, spec: str, tests: dict[str, str]) -> tuple[Path, str]:
    root = tmp_path / "sp"
    root.mkdir()
    _git(root, "init", "-q", "-b", "main")
    _write(root, SP, spec)
    for path, text in tests.items():
        _write(root, path, text)
    _commit(root, "base")
    _git(root, "checkout", "-q", "-b", "run")
    return root, _git(root, "rev-parse", "HEAD")


def _traced(root: Path, base: str, merged: bool = False) -> tuple[Any, list[Any]]:
    facts = git_facts(root, base, "main")
    assert facts is not None
    if merged:
        assert facts.own_base and facts.own_base != base
    ctx = _ctx_of(root, facts)
    return ctx, checks._traced(ctx, [SP], checks._walk(ctx))  # type: ignore[no-any-return]


def test_sbs_ac11_criteria_only_the_base_branch_edited_are_named_by_no_finding(tmp_path: Path) -> None:  # SBS-AC11, AC 6
    root, base = _sp_repo(tmp_path, _sp_spec(), {"tests/test_t.py": "# SP-AC1\n# SP-AC4\n"})
    _write(root, SP, _sp_spec(extra="- SP-AC5 (SP-B1): The run added this\n"))
    _commit(root, "run adds a criterion")
    _git(root, "checkout", "-q", "main")
    _write(root, SP, _sp_spec(reword=(2, 3)))
    _commit(root, "main rewords two criteria")
    _git(root, "checkout", "-q", "run")
    _git(root, "merge", "-q", "--no-ff", "-m", "merge main", "main")
    _, got = _traced(root, base, merged=True)
    named = " ".join(f"{f.place} {f.message}" for f in got)
    assert "SP-AC2" not in named and "SP-AC3" not in named
    assert [f.message.split()[0] for f in got if f.status == "fail"] == ["SP-AC5"]
    assert not [f for f in got if f.status == "maybe"]


def _gap_repo(tmp_path: Path, count: int = 4) -> tuple[Path, str]:
    root, base = _sp_repo(tmp_path, _sp_spec(count), {"tests/test_a.py": "# SP-AC2\n# SP-AC4\n"})
    return root, base


def test_sbs_ac12_a_criterion_on_a_line_left_alone_that_no_test_names_is_an_existing_gap(tmp_path: Path) -> None:  # SBS-AC12, AC 9
    root, base = _gap_repo(tmp_path)
    _write(root, SP, _sp_spec(words={1: "new thing", 2: "new thing"}, extra="- SP-AC5 (SP-B3): Added\n"))
    _write(root, "tests/test_a.py", "# SP-AC4\n")  # the run took the naming of SP-AC2 out
    _commit(root, "run")
    _, got = _traced(root, base)
    gaps = [f for f in got if f.status == "maybe"]
    assert [(f.criterion, f.place) for f in gaps] == [("ts-traced", SP)]
    assert gaps[0].message.split()[0] == "SP-AC1" and "existing gap" in gaps[0].message
    fails = sorted(f.message.split()[0] for f in got if f.status == "fail")
    assert fails == ["SP-AC2", "SP-AC5"]  # one a test named at the own base, one the run added


def test_sbs_ac12_an_existing_gap_fails_nothing_sends_no_step_and_its_ids_are_facts(tmp_path: Path) -> None:  # SBS-AC12, AC 9
    root, base = _gap_repo(tmp_path)
    _write(root, SP, _sp_spec(words={1: "new thing"}))
    _commit(root, "run rewords behaviour 1")
    facts = git_facts(root, base, "main")
    res, _ = run_check(outcome_unit(SPEC).gate, _ctx_of(root, facts))  # type: ignore[arg-type,union-attr]
    traced = [f for f in res.findings if f.criterion == "ts-traced"]
    assert [f.status for f in traced] == ["maybe"] and not res.environmental
    assert "ts-traced" not in {f.criterion for f in res.findings if f.status == "fail"}
    assert res.facts["existing-gaps-1"] == "SP-AC1"


def test_sbs_ac12_the_facts_carry_every_id_whole_within_the_limit_and_the_findings_are_capped(tmp_path: Path) -> None:  # SBS-AC12, AC 9
    count = 30
    root, base = _sp_repo(tmp_path, _sp_spec(count), {"tests/test_a.py": "# nothing\n"})
    _write(root, SP, _sp_spec(count, words={n: "new thing" for n in range(1, count + 1)}))
    _commit(root, "run rewords every behaviour")
    facts = git_facts(root, base, "main")
    res, _ = run_check(outcome_unit(SPEC).gate, _ctx_of(root, facts))  # type: ignore[arg-type,union-attr]
    keys = sorted(k for k in res.facts if k.startswith("existing-gaps-"))
    assert len(keys) >= 2 and len(keys) <= 20
    assert all(len(res.facts[k]) <= 190 for k in keys)
    ids = [i for k in keys for i in res.facts[k].split()]
    assert sorted(ids) == sorted(f"SP-AC{n}" for n in range(1, count + 1))
    assert len([f for f in res.findings if f.criterion == "ts-traced"]) == 12
    # VCG-AC5: the starts and the seconds are facts beside every existing-gap id, whole and within 20 keys of 200 characters
    assert len(res.facts) <= 20 and all(len(str(v)) <= 200 for v in res.facts.values())
    assert "verification-starts" in res.facts and "verification-seconds" in res.facts
    assert list(res.facts)[:2] == ["verification-starts", "verification-seconds"]


def test_sbs_ac12_a_test_file_the_run_renamed_while_dropping_the_id_still_fails(tmp_path: Path) -> None:  # SBS-AC12, AC 9
    body = "".join(f"def test_{n}(): ...\n" for n in range(30))
    root, base = _sp_repo(tmp_path, _sp_spec(), {"tests/test_a.py": "# SP-AC2\n# SP-AC4\n" + body})
    _write(root, SP, _sp_spec(words={2: "new thing"}))
    _git(root, "mv", "tests/test_a.py", "tests/test_b.py")
    _write(root, "tests/test_b.py", "# SP-AC4\n" + body)  # the naming of SP-AC2 went with the old name
    _commit(root, "run")
    _, got = _traced(root, base)
    assert [f.message.split()[0] for f in got if f.status == "fail"] == ["SP-AC2"]
    assert not [f for f in got if f.status == "maybe"]
