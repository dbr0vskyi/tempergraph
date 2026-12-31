"""Task i134: a preview of the discovery gate's check (the session's own call, before it ends) gives the findings the
gate's check gives on the same files, and none for what only the end of the session settles (ts-dis-previewed,
ts-dis-pending). `AC <n>` are the task's."""

from __future__ import annotations

import json
import shutil
import subprocess
import time
from pathlib import Path
from typing import Any

import pytest
from tempergraph.package.loader import load_package
from tempergraph.run.checks import CheckContext, GitFacts, run_check

ROOT = Path(__file__).resolve().parents[1]
SPEC = load_package(ROOT).spec
EVALS = ROOT / "evals" / "checks" / "discovery"
PASSING = EVALS / "must-pass" / "2-new-spec"
HAND = "docs/tasks/i1.handoff.md"
NOTE = "docs/tasks/i1.triage.md"
TRIAGE = ("# Triage: i1\n\n## Task\n\nx\n\n## Acceptance criteria\n\n1. One\n\n## Intent\n\n- Goal: g\n- In scope: i\n"
          "- Out of scope: o\n- Assumptions: None\n\n## Existing documents\n\n- None\n\n## Uncertainties\n\n"
          "- U1 existing behaviour: does it? Shapes the spec. Route: code\n\n## Gaps\n\n"
          "- G1 spec gap: a. Searched `docs/specs/`: nothing. Findable\n\n## Owner decisions\n\nNone\n\n"
          "## Route\n\n- Deliver: code\n- Route: discovery\n")


def _copy(src: Path, work: Path) -> None:
    for f in sorted(p for p in src.rglob("*") if p.is_file()):
        target = work / f.relative_to(src)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(f.read_bytes())
    hand = work / "handoff.md"
    if hand.exists():
        (work / HAND).parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(hand), work / HAND)


def _ctx(work: Path, *, preview: bool, hand: bool = True, note: bool = False, git: GitFacts | None = None,
         state_hand: str | None = None, task: str = "i1") -> CheckContext:
    arts: dict[str, str] = {}
    if hand and preview is False:
        arts["handoff"] = HAND
    if state_hand:
        arts["handoff"] = state_hand
    if note:
        arts["triage_note"] = NOTE
    return CheckContext(unit="discovery", workdir=work, request={"task_id": task}, artifacts={"discovery": arts},
                        git=git or GitFacts(changed_paths=(HAND,)), allow=SPEC.allow_commands,
                        out_dir=work.parent / f"{work.name}.out", deadline_at=time.monotonic() + 60, preview=preview)


def _run(ctx: CheckContext) -> list[Any]:
    return list(run_check(SPEC.units["discovery"].gate, ctx)[0].findings)


def _fails(found: list[Any]) -> set[tuple[str, str, str]]:
    return {(f.criterion, f.place, f.fix) for f in found if f.status == "fail"}


def _defect(kind: str, work: Path) -> bool:
    """Build a workspace with one defect; True when it carries a triage note."""
    if kind == "form":
        _copy(PASSING, work)
        p = work / HAND
        p.write_text(p.read_text().replace("## Problem", "## Trouble"), encoding="utf-8")
    elif kind == "links":
        _copy(EVALS / "must-fail" / "dangling-link", work)
    elif kind == "reading":
        _copy(EVALS / "must-fail" / "no-reading-list", work)
    else:
        _copy(PASSING, work)
        (work / NOTE).write_text(TRIAGE, encoding="utf-8")
        return True
    return False


@pytest.mark.parametrize("criterion,kind", [("ts-dis-form", "form"), ("ts-dis-links", "links"),
                                            ("ts-dis-reading", "reading"), ("ts-dis-uncertain", "uncertain")])
def test_a_preview_gives_the_criterion_place_and_fix_of_the_gate(criterion: str, kind: str, tmp_path: Path) -> None:
    # AC 1, ts-dis-previewed
    note = _defect(kind, tmp_path)
    gate = _fails(_run(_ctx(tmp_path, preview=False, note=note)))
    preview = _fails(_run(_ctx(tmp_path, preview=True, note=note)))
    assert any(c == criterion for c, _, _ in gate)
    assert preview == {x for x in gate if x[0] != "ts-dis-commit"}
    assert any(c == criterion for c, _, _ in preview)


def test_a_preview_with_no_hand_off_names_its_place_beside_the_triage_note(tmp_path: Path) -> None:
    # AC 1, ts-dis-previewed
    _copy(PASSING, tmp_path)
    (tmp_path / HAND).unlink()
    (tmp_path / NOTE).write_text(TRIAGE, encoding="utf-8")
    found = _run(_ctx(tmp_path, preview=True, note=True))
    assert [(f.criterion, f.status) for f in found if f.status == "fail"] == [("ts-dis-form", "fail")]
    assert "docs/tasks/i1.handoff.md" in next(f.place for f in found if f.status == "fail")


def test_a_preview_with_no_triage_note_looks_in_docs_tasks(tmp_path: Path) -> None:
    # AC 1, ts-dis-previewed
    _copy(PASSING, tmp_path)
    (tmp_path / HAND).unlink()
    found = _run(_ctx(tmp_path, preview=True))
    assert any(f.criterion == "ts-dis-form" and f.status == "fail" and "docs/tasks/i1.handoff.md" in f.place
               for f in found)


def test_a_preview_reads_first_the_path_the_state_holds(tmp_path: Path) -> None:
    # AC 1, ts-dis-previewed
    _copy(PASSING, tmp_path)
    (tmp_path / HAND).rename(tmp_path / "elsewhere.md")
    found = _run(_ctx(tmp_path, preview=True, state_hand="elsewhere.md"))
    assert not _fails(found)


# -- a spec the session created and git does not track (R2) ---------------------------------------------------------


def _git(work: Path, *args: str) -> str:
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *args], cwd=work, check=True,
                          capture_output=True, text=True).stdout.strip()


def _repo(work: Path, fixture: str, extra: str = "") -> tuple[str, tuple[str, ...]]:
    work.mkdir(parents=True, exist_ok=True)
    _git(work, "init", "-q")
    (work / "README.md").write_text("base\n", encoding="utf-8")
    _git(work, "add", "-A")
    _git(work, "commit", "-q", "-m", "base")
    base = _git(work, "rev-parse", "HEAD")
    _copy(EVALS / fixture, work)
    specs = sorted(p.relative_to(work).as_posix() for p in (work / "docs" / "specs").glob("*.spec.md"))
    if extra:
        with (work / specs[0]).open("a", encoding="utf-8") as fh:
            fh.write(extra)
    return base, (HAND, *specs)


UNTRACKED = ["ts-dis-named", "ts-dis-literal", "ts-dis-wording", "ts-dis-specname"]


@pytest.mark.parametrize("fixture,extra", [
    ("must-fail/names-a-workflow", ""),
    ("must-fail/spec-named-for-the-task", ""),
    ("must-pass/2-new-spec", "\nSee issue #134 for why. The tool is robust.\n"),
])
def test_an_untracked_spec_is_read_with_every_line_added(fixture: str, extra: str, tmp_path: Path) -> None:
    # AC 1, ts-dis-previewed
    base, changed = _repo(tmp_path, fixture, extra)
    preview = [f for f in _run(_ctx(tmp_path, preview=True, git=GitFacts(base=base, changed_paths=changed)))
               if f.criterion in UNTRACKED]
    _git(tmp_path, "add", "-A")
    _git(tmp_path, "commit", "-q", "-m", "session")
    gate = [f for f in _run(_ctx(tmp_path, preview=False, git=GitFacts(base=base, changed_paths=changed)))
            if f.criterion in UNTRACKED]
    key = lambda f: (f.status, f.criterion, f.place, f.message)  # noqa: E731
    assert sorted(map(key, preview)) == sorted(map(key, gate))
    assert any(f.status != "pass" and f.status != "n_a" for f in preview)


@pytest.mark.parametrize("tracked", [False, True], ids=["untracked", "tracked"])
def test_a_preview_lists_the_passing_size_line_of_the_gate(tracked: bool, tmp_path: Path) -> None:
    # DIS-AC5, AC 1: a preview shows every size the gate holds the session to
    base, changed = _repo(tmp_path, "must-pass/2-new-spec")
    if tracked:
        _git(tmp_path, "add", "-A")
        _git(tmp_path, "commit", "-q", "-m", "session")
    preview = [f for f in _run(_ctx(tmp_path, preview=True, git=GitFacts(base=base, changed_paths=changed)))
               if f.criterion == "ts-dis-budget"]
    if not tracked:
        _git(tmp_path, "add", "-A")
        _git(tmp_path, "commit", "-q", "-m", "session")
    gate = [f for f in _run(_ctx(tmp_path, preview=False, git=GitFacts(base=base, changed_paths=changed)))
            if f.criterion == "ts-dis-budget"]
    key = lambda f: (f.status, f.place, f.message)  # noqa: E731
    assert [f.status for f in preview] == ["pass"] and "lines within 400" in preview[0].message
    assert "bytes within 30,720" in preview[0].message
    assert sorted(map(key, preview)) == sorted(map(key, gate))


def test_an_untracked_spec_whose_path_holds_a_space_is_read_like_any_other(tmp_path: Path) -> None:
    # ts-dis-previewed
    base, changed = _repo(tmp_path, "must-fail/names-a-workflow")
    old = changed[1]
    new = old.replace(Path(old).name, "two words " + Path(old).name)
    (tmp_path / old).rename(tmp_path / new)
    hand = tmp_path / HAND
    hand.write_text(hand.read_text(encoding="utf-8").replace(old, new), encoding="utf-8")
    changed = (HAND, new)
    preview = [f for f in _run(_ctx(tmp_path, preview=True, git=GitFacts(base=base, changed_paths=changed)))
               if f.criterion == "ts-dis-named"]
    _git(tmp_path, "add", "-A")
    _git(tmp_path, "commit", "-q", "-m", "session")
    gate = [f for f in _run(_ctx(tmp_path, preview=False, git=GitFacts(base=base, changed_paths=changed)))
            if f.criterion == "ts-dis-named"]
    key = lambda f: (f.status, f.criterion, f.place, f.message)  # noqa: E731
    assert sorted(map(key, preview)) == sorted(map(key, gate))
    assert [f.place for f in preview if f.status == "fail"] and all(f.place.startswith(new + ":") for f in preview)
    # a line the base already held is not an added line: the diff of a tracked path with a space is read too
    with (tmp_path / new).open("a", encoding="utf-8") as fh:
        fh.write("\nA later line.\n")
    later = _git(tmp_path, "rev-parse", "HEAD")
    again = [f for f in _run(_ctx(tmp_path, preview=True, git=GitFacts(base=later, changed_paths=changed)))
             if f.criterion == "ts-dis-named"]
    assert [f.status for f in again] == ["pass"], again


def test_a_preview_asks_git_once_which_files_are_untracked(tmp_path: Path) -> None:
    # ts-dis-previewed
    base, changed = _repo(tmp_path, "must-pass/2-new-spec")
    spec = tmp_path / changed[1]
    more = tuple(f"docs/specs/more-{n}.spec.md" for n in range(3))
    for n, path in enumerate(more):
        (tmp_path / path).write_text(spec.read_text(encoding="utf-8").replace("CFG-", f"MR{n}-"), encoding="utf-8")
    ctx = _ctx(tmp_path, preview=True, git=GitFacts(base=base, changed_paths=(*changed, *more)))
    _run(ctx)
    out = tmp_path.parent / f"{tmp_path.name}.out"
    asked = [p for p in out.rglob("*") if p.is_file() and "?? docs/specs/more-0.spec.md" in p.read_text(errors="replace")]
    assert len(asked) == 1, asked


# -- what a preview leaves out (R3) --------------------------------------------------------------------------------


def test_a_preview_of_a_workspace_the_gate_would_pass_lists_no_failure(tmp_path: Path) -> None:
    # AC 2, ts-dis-pending
    _copy(PASSING, tmp_path)
    dirty = GitFacts(changed_paths=(HAND,), clean=False)
    found = _run(_ctx(tmp_path, preview=True, git=dirty))
    assert not [f for f in found if f.status == "fail"]
    assert "ts-dis-commit" not in {f.criterion for f in found}


def test_the_gate_still_fails_an_uncommitted_tree(tmp_path: Path) -> None:
    # AC 2, ts-dis-pending
    _copy(PASSING, tmp_path)
    found = _run(_ctx(tmp_path, preview=False, git=GitFacts(changed_paths=(HAND,), clean=False)))
    assert "ts-dis-commit" in {f.criterion for f in found if f.status == "fail"}


def test_a_preview_with_no_session_record_marks_the_rule_read_not_applicable(tmp_path: Path) -> None:
    # AC 2, ts-dis-pending
    _copy(PASSING, tmp_path)
    found = _run(_ctx(tmp_path, preview=True))
    assert all(f.status != "fail" for f in found if f.criterion == "ts-dis-ruleread")


FOUR = ("ts-dis-previewed", "ts-dis-pending", "ts-dis-gate", "ts-dis-mended")


def test_a_preview_and_the_gate_emit_no_finding_under_the_criteria_only_a_package_test_proves(tmp_path: Path) -> None:
    # AC 2, GCR-AC1, ts-dis-pending, ts-dis-previewed, ts-dis-gate, ts-dis-mended
    _copy(PASSING, tmp_path)
    for preview in (True, False):
        found = _run(_ctx(tmp_path, preview=preview))
        for crit in FOUR:
            assert [f.status for f in found if f.criterion == crit] == []
    outcome = json.loads((ROOT / "outcome.json").read_text(encoding="utf-8"))
    assert not set(FOUR) & {c["id"] for c in _criteria(outcome)}
    section = (ROOT / "docs" / "specs" / "discovery.spec.md").read_text(encoding="utf-8").split("## 7. Package facts")[1]
    for crit in FOUR:
        assert f"- [ ] {crit} " in section


def _criteria(node: Any) -> list[dict[str, Any]]:
    if isinstance(node, dict):
        own = [node] if "check_method" in node and "id" in node else []
        return own + [c for v in node.values() for c in _criteria(v)]
    return [c for v in node for c in _criteria(v)] if isinstance(node, list) else []


def test_a_maybe_lead_never_fails_the_preview(tmp_path: Path) -> None:
    # AC 2, ts-dis-pending
    _copy(PASSING, tmp_path)
    spec = tmp_path / "docs" / "specs" / "config-file.spec.md"
    spec.write_text(spec.read_text(encoding="utf-8") + "\nThe tool is robust. See #134.\n", encoding="utf-8")
    found = _run(_ctx(tmp_path, preview=True))
    assert not [f for f in found if f.status == "fail"]
