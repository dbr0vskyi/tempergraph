"""Task i173: the independent review unit (IRV-B1 to IRV-B14), its findings document (RVF-B1 to RVF-B7) and the
description's list of findings that block nothing (PRD-B9).

Phase 1 holds the model-free parts: the findings document, the change and the criteria handed to the reader, the
choice of the step a blocking finding goes back to, and the checks of the session record."""

from __future__ import annotations

import dataclasses
import importlib
import json
import re
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

import pytest
from tempergraph.constants import ExitCode
from tempergraph.package.loader import load_package
from tempergraph.run.checks import CheckContext, GitFacts

ROOT = Path(__file__).resolve().parents[1]
SPEC = load_package(ROOT).spec
review = importlib.import_module("tgwf_temperspec.review")
checks = importlib.import_module("tgwf_temperspec.checks")

DRAFT = ".tempergraph/review/findings.md"


def _doc(*items: str, earlier: tuple[str, ...] = ()) -> str:
    body = "\n".join(items) if items else ""
    text = f"# Review: i1\n\n## Findings\n\n{body}\n"
    if earlier:
        text += "\n## Earlier review\n\n" + "\n".join(earlier) + "\n"
    return text


def _work(tmp_path: Path) -> Path:
    (tmp_path / "src").mkdir(parents=True, exist_ok=True)
    (tmp_path / "src" / "a.py").write_text("".join(f"line {i}\n" for i in range(1, 51)))
    (tmp_path / "docs").mkdir(exist_ok=True)
    (tmp_path / "docs" / "a.spec.md").write_text("one\ntwo\n")
    return tmp_path


def _problems(tmp_path: Path, text: str) -> list[tuple[str, str]]:
    return review.form_problems(text, _work(tmp_path))


def _places(problems: list[tuple[str, str]]) -> list[str]:
    return [place for place, _ in problems]


# -- the findings document (RVF-B2 to RVF-B5) ----------------------------------------------------------------------


def test_a_finding_is_written_as_one_numbered_item() -> None:
    # AC 3, RVF-AC2 (RVF-B2)
    blocking = review.Finding(1, "src/a.py", 42, "blocking", "the loop never ends when every source fails")
    assert review.format_finding(blocking) == "1. `src/a.py:42` blocking: the loop never ends when every source fails"
    quiet = review.Finding(2, "docs/a.spec.md", 7, "not blocking", "the sentence can be read two ways")
    assert review.format_finding(quiet) == "2. `docs/a.spec.md:7` not blocking: the sentence can be read two ways"
    doc = review.parse_document(_doc(review.format_finding(blocking), review.format_finding(quiet)))
    assert doc.findings == [blocking, quiet]


def test_the_check_names_the_number_of_each_refused_finding(tmp_path: Path) -> None:
    # AC 3, RVF-AC3 (RVF-B3)
    items = ["1. `src/a.py:3` blocking: complete",
             "2. `:5` blocking: no file",
             "3. `src/a.py` blocking: no line",
             "4. `src/missing.py:1` blocking: the file does not exist",
             "5. `src/a.py:51` blocking: the line is past the end",
             "6. `src/a.py:4` maybe: a mark that is neither",
             "7. `src/a.py:4`: no mark",
             "8. `src/a.py:50` not blocking: the last line"]
    problems = _problems(tmp_path, _doc(*items))
    assert _places(problems) == [f"finding {n}" for n in (2, 3, 4, 5, 6, 7)]
    assert all(message for _, message in problems)


def test_a_finding_marked_cannot_be_met_is_written_and_passes_the_form_check(tmp_path: Path) -> None:
    # RVF-AC2 (RVF-B2), AC 2
    line = "1. `src/a.py:3` cannot be met: criterion 2 names a file that no step can make exist"
    doc = review.parse_document(_doc(line))
    assert [(f.mark, f.text) for f in doc.findings] == [
        ("cannot be met", "criterion 2 names a file that no step can make exist")]
    assert review.format_finding(doc.findings[0]) == line
    assert not doc.findings[0].blocking
    assert _problems(tmp_path, _doc(line, "2. `src/a.py:4` blocking: wrong")) == []


def test_a_finding_marked_cannot_be_met_with_no_text_is_refused_by_number(tmp_path: Path) -> None:
    # RVF-AC3 (RVF-B3), AC 2
    problems = _problems(tmp_path, _doc("1. `src/a.py:3` blocking: fine", "2. `src/a.py:4` cannot be met:",
                                        "3. `src/a.py:5` cannot be met: a fact"))
    assert _places(problems) == ["finding 2"]
    assert "cannot be met" in problems[0][1] or "text" in problems[0][1]


def test_a_finding_with_another_mark_is_still_refused(tmp_path: Path) -> None:
    # RVF-AC3 (RVF-B3): the mark `maybe` is refused beside the three marks
    problems = _problems(tmp_path, _doc("1. `src/a.py:3` maybe: unsure"))
    assert _places(problems) == ["finding 1"] and "cannot be met" in problems[0][1]


def test_a_complete_finding_passes(tmp_path: Path) -> None:
    # AC 3, RVF-AC3 (RVF-B3)
    assert _problems(tmp_path, _doc("1. `src/a.py:3` blocking: x", "2. `docs/a.spec.md:2` not blocking: y")) == []


def test_the_check_names_the_section_or_the_number_of_a_document_of_the_wrong_form(tmp_path: Path) -> None:
    # AC 3, RVF-AC4 (RVF-B4)
    assert _places(_problems(tmp_path, "# Review: i1\n\nno sections\n")) == ["Findings"]
    assert _places(_problems(tmp_path, _doc())) == ["Findings"]
    out_of_order = _doc("1. `src/a.py:1` blocking: a", "2. `src/a.py:2` blocking: b", "4. `src/a.py:3` blocking: c")
    assert _places(_problems(tmp_path, out_of_order)) == ["finding 4"]


def test_a_section_that_holds_only_none_passes(tmp_path: Path) -> None:
    # AC 3, RVF-AC5 (RVF-B5)
    assert _problems(tmp_path, _doc("None")) == []


# -- the built document (RVF-B6, RVF-B7) ---------------------------------------------------------------------------

FIRST = _doc("1. `src/a.py:3` blocking: first", "2. `docs/a.spec.md:1` not blocking: second",
             "3. `src/a.py:9` blocking: third")
SECOND_DRAFT = "## Findings\n\n1. `src/a.py:5` blocking: still wrong\n"


def test_a_second_review_keeps_the_first_reviews_findings_as_given() -> None:
    # AC 3, AC 8, RVF-AC6 (RVF-B6)
    built = review.parse_document(review.build_document("i1", SECOND_DRAFT, FIRST, built=True))
    assert [f.text for f in built.findings] == ["still wrong"]
    assert [(f.number, f.file, f.line, f.mark, f.text) for f in built.earlier] == [
        (1, "src/a.py", 3, "blocking", "first"), (2, "docs/a.spec.md", 1, "not blocking", "second"),
        (3, "src/a.py", 9, "blocking", "third")]


def test_each_blocking_finding_of_the_first_review_ends_with_the_visits_result() -> None:
    # AC 8, RVF-AC7 (RVF-B7)
    for built, word in ((True, "built"), (False, "refused")):
        text = review.build_document("i1", SECOND_DRAFT, FIRST, built=built)
        earlier = text.split("## Earlier review", 1)[1].splitlines()
        items = [line for line in earlier if line[:1].isdigit()]
        assert [line.endswith(f"Visit: {word}") for line in items] == [True, False, True]
        assert "Visit:" not in text.split("## Earlier review", 1)[0]


def test_a_first_review_has_no_earlier_section() -> None:
    # AC 3, RVF-AC6 (RVF-B6)
    text = review.build_document("i1", SECOND_DRAFT, None, built=True)
    assert "Earlier review" not in text and "1. `src/a.py:5` blocking: still wrong" in text


# -- the change and the criteria handed to the reader (IRV-B3, IRV-B4) ---------------------------------------------


def _git(work: Path, *args: str) -> None:
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *args], cwd=work, check=True,
                   capture_output=True)


def _commit(work: Path, subject: str, files: dict[str, str | None]) -> None:
    for rel, text in files.items():
        path = work / rel
        if text is None:
            path.unlink()
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
    _git(work, "add", "-A")
    _git(work, "commit", "-q", "-m", subject)


TRIAGE = """# Triage: i1

## Task

Something.

## Acceptance criteria

1. A request is refused
2. A retry is served
3. The list is sorted

## Gaps

- G1 spec gap: secretgap. Searched: nothing. Owner decision

## Owner decisions

- G1: secretquestion?
  - Options: a) x; b) y
  - Default: a
  - If wrong: nothing

## Route

- Deliver: code
- Route: plan
"""


def _run(tmp_path: Path) -> Path:
    work = tmp_path / "repo"
    work.mkdir()
    _git(work, "init", "-q")
    _commit(work, "init", {"README.md": "r\n", "src/gone.py": "x\n", "docs/specs/a.spec.md": "one\n"})
    _commit(work, "docs(temperspec): prepare for i1", {"CLAUDE.md": "block\n", ".claude/rules/temperspec/x.rule.md": "r\n"})
    _commit(work, "docs(temperspec): triage for i1", {"docs/tasks/i1.triage.md": TRIAGE})
    _commit(work, "docs(temperspec): plan for i1", {"docs/plans/i1.plan.md": "plan\n", "docs/tasks/i1.handoff.md": "h\n"})
    _commit(work, "feat(temperspec): code for i1", {
        "src/new.py": "def f():\n    return 1\n", "tests/test_new.py": "def test_f():\n    pass\n",
        "docs/specs/a.spec.md": "one\ntwo\n", "src/gone.py": None, "docs/tasks/i1.report.md": "report\n",
        "CLAUDE.md": "block\nmore\n"})
    return work


def _rev(work: Path, ref: str) -> str:
    return subprocess.run(["git", "rev-parse", ref], cwd=work, check=True, capture_output=True, text=True).stdout.strip()


def _base(work: Path) -> str:
    """The run's base commit as the engine gives it: the commit before the prepare commit of the `_run` fixture."""
    return _rev(work, ":/init")


INPUTS = ".tempergraph/review"


def test_a_hand_made_commit_between_run_commits_leaves_the_files_of_every_run_commit(tmp_path: Path) -> None:
    # AC 2, IRV-AC3 (IRV-B3)
    work = _run(tmp_path)
    _commit(work, "fix typo by hand", {"src/hand.py": "h = 1\n"})
    _commit(work, "feat(temperspec): code for i1", {"src/after.py": "a = 1\n"})
    review.write_inputs(work, "i1", "docs/tasks/i1.triage.md", _base(work))
    diff = (work / INPUTS / "change.diff").read_text()
    for held in ("src/new.py", "src/hand.py", "src/after.py"):
        assert held in diff
    assert "CLAUDE.md" not in diff and "x.rule.md" not in diff


def _fake_git(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, body: str) -> None:
    import shutil
    real = shutil.which("git")
    folder = tmp_path / "fakebin"
    folder.mkdir()
    script = folder / "git"
    script.write_text(f'#!/bin/sh\nfor a in "$@"; do\n  if [ "$a" = diff ]; then\n    {body}\n  fi\ndone\nexec {real} "$@"\n')
    script.chmod(0o755)
    monkeypatch.setenv("PATH", f"{folder}:{__import__('os').environ['PATH']}")


def _stale(work: Path) -> None:
    folder = work / INPUTS
    folder.mkdir(parents=True, exist_ok=True)
    for name in ("change.diff", "files.txt", "base.txt"):
        (folder / name).write_text("earlier review\n")


def test_a_failing_git_leaves_no_change_and_names_the_command(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # AC 5, IRV-AC18, IRV-AC19 (IRV-B18, IRV-B19)
    work = _run(tmp_path)
    base = _base(work)
    _stale(work)
    _fake_git(tmp_path, monkeypatch, "echo broken >&2; exit 3")
    assert review.write_inputs(work, "i1", "docs/tasks/i1.triage.md", base) == []
    folder = work / INPUTS
    for gone in ("change.diff", "files.txt", "base.txt"):
        assert not (folder / gone).exists()
    failed = (folder / "failed.txt").read_text()
    assert "git" in failed and "diff" in failed


def test_a_git_that_does_not_finish_leaves_no_change_and_names_the_command(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # AC 5, IRV-AC18, IRV-AC19 (IRV-B18, IRV-B19)
    work = _run(tmp_path)
    base = _base(work)
    _stale(work)
    _fake_git(tmp_path, monkeypatch, "exec sleep 20")
    monkeypatch.setattr(review, "GIT_TIMEOUT", 0.5)
    assert review.write_inputs(work, "i1", "docs/tasks/i1.triage.md", base) == []
    folder = work / INPUTS
    for gone in ("change.diff", "files.txt", "base.txt"):
        assert not (folder / gone).exists()
    failed = (folder / "failed.txt").read_text()
    assert "diff" in failed and "timed out" in failed


def test_a_good_run_after_a_failure_removes_the_record_of_it(tmp_path: Path) -> None:
    # AC 5, IRV-AC19 (IRV-B19)
    work = _run(tmp_path)
    (work / INPUTS).mkdir(parents=True)
    (work / INPUTS / "failed.txt").write_text("git diff\n")
    review.write_inputs(work, "i1", "docs/tasks/i1.triage.md", _base(work))
    assert not (work / INPUTS / "failed.txt").exists()
    assert (work / INPUTS / "base.txt").read_text().strip() == _base(work)


def test_the_file_list_holds_one_row_for_each_file_of_the_change(tmp_path: Path) -> None:
    # AC 6, IRV-AC20 (IRV-B20)
    work = _run(tmp_path)
    (work / "blob.bin").write_bytes(b"\x00\x01\x02\x00")
    _commit(work, "feat(temperspec): code for i1", {"src/moved.py": "line\n"})
    review.write_inputs(work, "i1", "docs/tasks/i1.triage.md", _base(work))
    rows = (work / INPUTS / "files.txt").read_text().splitlines()
    assert "+2 -0 src/new.py" in rows
    assert "+1 -0 src/moved.py" in rows
    assert "+0 -1 src/gone.py" in rows
    assert not any("triage.md" in r or "CLAUDE.md" in r for r in rows)
    assert len(rows) == len(set(rows))


def test_a_binary_file_shows_no_counted_lines(tmp_path: Path) -> None:
    # AC 6, IRV-AC20 (IRV-B20)
    work = _run(tmp_path)
    _commit(work, "feat(temperspec): code for i1", {"blob.bin": "x"})
    (work / "blob.bin").write_bytes(b"\x00\x01\x02\x00")
    _git(work, "add", "-A")
    _git(work, "commit", "-q", "-m", "feat(temperspec): code for i1")
    review.write_inputs(work, "i1", "docs/tasks/i1.triage.md", _base(work))
    assert "+0 -0 blob.bin" in (work / INPUTS / "files.txt").read_text().splitlines()


def test_a_rename_is_a_deletion_and_an_addition(tmp_path: Path) -> None:
    # AC 6, IRV-AC20 (IRV-B20)
    work = _run(tmp_path)
    _git(work, "mv", "src/new.py", "src/renamed.py")
    _git(work, "commit", "-q", "-m", "feat(temperspec): code for i1")
    review.write_inputs(work, "i1", "docs/tasks/i1.triage.md", _base(work))
    rows = (work / INPUTS / "files.txt").read_text().splitlines()
    assert any(r.endswith(" src/renamed.py") for r in rows)
    assert not any(r.endswith(" src/new.py") for r in rows)


def test_generated_files_are_listed_last_and_marked(tmp_path: Path) -> None:
    # AC 6, IRV-AC21 (IRV-B21)
    work = _run(tmp_path)
    (work / "tempergraph.regenerations.json").write_text(json.dumps({"schema_version": 1, "regenerations": [
        {"name": "stamps", "command": "true", "inputs": ["src"], "outputs": ["docs/specs/a.spec.md", "gen"]}]}))
    _commit(work, "feat(temperspec): code for i1", {"gen/x.txt": "x\n", "gen/sub/y.txt": "y\n", "src/zz.py": "z\n"})
    review.write_inputs(work, "i1", "docs/tasks/i1.triage.md", _base(work))
    rows = (work / INPUTS / "files.txt").read_text().splitlines()
    marked = [r for r in rows if r.endswith(" [generated]")]
    assert {r.split()[2] for r in marked} == {"docs/specs/a.spec.md", "gen/x.txt", "gen/sub/y.txt"}
    assert rows[-len(marked):] == marked
    assert not any(r.endswith(" [generated]") for r in rows[:-len(marked)])


def test_a_repository_with_no_declaration_has_no_marked_row(tmp_path: Path) -> None:
    # AC 6, IRV-AC21 (IRV-B21)
    work = _run(tmp_path)
    review.write_inputs(work, "i1", "docs/tasks/i1.triage.md", _base(work))
    assert "[generated]" not in (work / INPUTS / "files.txt").read_text()


def test_no_base_writes_no_change(tmp_path: Path) -> None:
    # AC 2, IRV-AC3 (IRV-B3)
    work = _run(tmp_path)
    assert review.write_inputs(work, "i1", "docs/tasks/i1.triage.md", "") == []
    assert not (work / INPUTS / "change.diff").exists() and not (work / INPUTS / "base.txt").exists()


def test_the_change_holds_the_runs_files_and_no_hand_over_document(tmp_path: Path) -> None:
    # AC 2, IRV-AC3 (IRV-B3)
    work = _run(tmp_path)
    changed = review.write_inputs(work, "i1", "docs/tasks/i1.triage.md", _base(work))
    diff = (work / ".tempergraph" / "review" / "change.diff").read_text()
    for held in ("src/new.py", "tests/test_new.py", "docs/specs/a.spec.md", "src/gone.py"):
        assert held in diff and held in changed
    for refused in ("i1.triage.md", "i1.plan.md", "i1.handoff.md", "i1.report.md", "CLAUDE.md", "x.rule.md"):
        assert refused not in diff and not any(refused in p for p in changed)
    assert "deleted file" in diff
    assert (work / ".tempergraph" / "review" / ".gitignore").read_text().strip() == "*"


def test_a_review_after_a_trip_back_holds_the_commits_of_both_visits(tmp_path: Path) -> None:
    # AC 2, IRV-AC3 (IRV-B3)
    work = _run(tmp_path)
    _commit(work, "docs(temperspec): independent_review for i1", {"docs/tasks/i1.review.md": "# Review\n"})
    _commit(work, "feat(temperspec): code for i1", {"src/new.py": "def f():\n    return 2\n", "src/second.py": "y = 2\n"})
    review.write_inputs(work, "i1", "docs/tasks/i1.triage.md", _base(work))
    diff = (work / ".tempergraph" / "review" / "change.diff").read_text()
    assert "return 2" in diff and "src/second.py" in diff and "tests/test_new.py" in diff
    assert "i1.review.md" not in diff


def test_the_criteria_file_holds_the_numbered_criteria_and_nothing_else_of_the_note(tmp_path: Path) -> None:
    # AC 2, IRV-AC4 (IRV-B4)
    work = _run(tmp_path)
    review.write_inputs(work, "i1", "docs/tasks/i1.triage.md", _base(work))
    text = (work / ".tempergraph" / "review" / "criteria.md").read_text()
    for line in ("1. A request is refused", "2. A retry is served", "3. The list is sorted"):
        assert line in text
    for refused in ("secretgap", "secretquestion", "G1", "Owner", "Route"):
        assert refused not in text


# -- the step a blocking finding goes back to, and the reason (IRV-B9 to IRV-B11) ----------------------------------

MIXED = [review.Finding(1, "src/a.py", 3, "blocking", "first wrong"),
         review.Finding(2, "src/b.py", 4, "not blocking", "quiet one"),
         review.Finding(3, "docs/c.spec.md", 9, "blocking", "third wrong")]


def test_blocking_findings_on_changed_files_go_back_to_the_code_step() -> None:
    # AC 4, IRV-AC9 (IRV-B9)
    changed = ["src/a.py", "docs/c.spec.md", "tests/test_a.py"]  # a spec the change edited counts
    assert review.choose_step(MIXED, changed) == "code"
    assert review.choose_step([MIXED[1]], []) == ""  # nothing blocks, no step


def test_a_blocking_finding_on_an_untouched_file_goes_back_to_the_plan_step() -> None:
    # AC 4, IRV-AC10 (IRV-B10)
    assert review.choose_step(MIXED, ["src/a.py"]) == "plan"
    assert review.choose_step([MIXED[0]], ["src/other.py"]) == "plan"


def test_the_reason_holds_the_blocking_findings_in_order_and_no_other() -> None:
    # AC 2, AC 4, IRV-AC11 (IRV-B11)
    reason = review.reason_text(MIXED)
    assert reason.index("src/a.py:3") < reason.index("docs/c.spec.md:9")
    assert "1." in reason and "3." in reason and "first wrong" in reason and "third wrong" in reason
    assert "quiet one" not in reason and "src/b.py" not in reason


# -- the checks of the session record (IRV-B6, IRV-B7) ---------------------------------------------------------------


def _call(capability: str, target: str | None, ok: bool = True) -> dict[str, Any]:
    names = {"read": "Read", "search": "Grep", "edit": "Edit", "write": "Write"}
    return {"name": names[capability], "capability": capability, "target": target, "ok": ok}


def _ctx(tmp_path: Path, session: list[dict[str, Any]] | None, git: GitFacts | None = None) -> CheckContext:
    """A check context; with `git` it sits on `tmp_path` as it is (a `_run` repository), else on a plain work folder."""
    work = tmp_path if git is not None else _work(tmp_path)
    (work / "docs" / "tasks").mkdir(parents=True, exist_ok=True)
    (work / "docs" / "tasks" / "i1.review.md").write_text(_doc("None"))
    return CheckContext(unit="independent_review", workdir=work, request={"task_id": "i1"}, values={},
                        artifacts={"independent_review": {"findings": "docs/tasks/i1.review.md"}},
                        git=git or GitFacts(), allow=SPEC.allow_commands, out_dir=tmp_path.parent / f"{tmp_path.name}.out",
                        deadline_at=time.monotonic() + 60, session=None if session is None else tuple(session),
                        visit_session=None if session is None else tuple(session))


def _found(ctx: CheckContext, criterion: str) -> list[Any]:
    return [f for f in checks.review_check(ctx).findings if f.criterion == criterion]


def _inputs_ctx(work: Path, base: str, changed: tuple[str, ...]) -> CheckContext:
    """A check context on a `_run` repository, with the reader's inputs built by the unit's own function."""
    return _ctx(work, None, GitFacts(base=base, changed_paths=changed))


CHANGED = ("src/new.py", "tests/test_new.py", "docs/tasks/i1.triage.md", "CLAUDE.md")


def _form_failures(ctx: CheckContext) -> list[Any]:
    return [f for f in _found(ctx, "ts-rev-form") if f.status == "fail"]


def _only_the_document(monkeypatch: pytest.MonkeyPatch) -> None:
    """The reader's inputs, the session record and the commit state are fine: only the document is under test."""
    monkeypatch.setattr(checks, "_review_inputs", lambda ctx, changed: [])
    monkeypatch.setattr(checks, "_review_session", lambda ctx, criterion: [checks._ok(criterion)])
    monkeypatch.setattr(checks, "_committed", lambda ctx, criterion: checks._ok(criterion))


def test_irv_ac9_the_check_names_the_step_a_blocking_finding_goes_back_to_and_no_finding_names_ts_rev_step(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # IRV-AC9, IRV-B9, ts-rev-step
    _only_the_document(monkeypatch)
    ctx = _ctx(tmp_path / "a", None)
    (Path(ctx.workdir) / "docs" / "tasks" / "i1.review.md").write_text(
        _doc("1. `src/a.py:3` blocking: criterion 2 is not met"))
    res = checks.review_verdict_check(ctx)
    assert res.back_to in ("code", "plan")
    assert "criterion 2 is not met" in res.evidence
    assert not [f for f in res.findings if f.criterion == "ts-rev-step"]
    quiet = _ctx(tmp_path / "b", None)
    (Path(quiet.workdir) / "docs" / "tasks" / "i1.review.md").write_text(
        _doc("1. `src/a.py:3` not blocking: a name could be clearer"))
    calm = checks.review_verdict_check(quiet)
    assert calm.back_to is None and calm.result == "PASS"
    assert not [f for f in calm.findings if f.criterion == "ts-rev-step"]


def test_the_check_states_a_finding_marked_cannot_be_met_and_sends_the_run_to_no_step(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # IRV-AC29 (IRV-B28), RVF-AC2, AC 2
    _only_the_document(monkeypatch)
    ctx = _ctx(tmp_path / "a", None)
    review_doc = Path(ctx.workdir) / "docs" / "tasks" / "i1.review.md"
    review_doc.write_text(_doc("1. `src/a.py:3` cannot be met: criterion 2 names a file no step can make exist"))
    res = checks.review_verdict_check(ctx)
    assert not [f for f in res.findings if f.criterion == "ts-rev-form" and f.status == "fail"
                and f.place.startswith("finding")]
    assert "criterion 2 names a file no step can make exist" in res.cannot_be_met["ts-rev-blockers"]
    assert res.back_to is None
    review_doc.write_text(_doc("1. `src/a.py:3` cannot be met: a fact", "2. `src/a.py:4` blocking: a defect"))
    both = checks.review_verdict_check(ctx)
    assert "a fact" in both.cannot_be_met["ts-rev-blockers"] and "2. `src/a.py:4` a defect" in both.evidence
    assert both.back_to in ("code", "plan")  # the criterion fails and the step is named (RBV-B12)
    review_doc.write_text(_doc("1. `src/a.py:4` blocking: a defect"))
    assert checks.review_verdict_check(ctx).back_to in ("code", "plan")


def test_the_prompt_names_the_three_marks_and_when_a_finding_cannot_be_met() -> None:
    # IRV-AC8, IRV-AC24 (IRV-B8, IRV-B24), RVF-AC2, AC 2
    prompt = " ".join((ROOT / "prompts" / "independent_review.md").read_text(encoding="utf-8").lower().split())
    assert "`blocking`, `not blocking` or `cannot be met`" in prompt
    assert "only for a fact no step of the run can change" in prompt
    assert "criterion's number and the fact" in prompt
    assert "a defect a step could fix is never marked so" in prompt


def test_a_merged_base_branch_reaches_neither_the_inputs_nor_the_check(tmp_path: Path) -> None:
    # AC 8, IRV-AC28 (IRV-B28)
    work = _run(tmp_path)
    run_branch = subprocess.run(["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=work, check=True,
                                capture_output=True, text=True).stdout.strip()
    engine_base = _base(work)
    _git(work, "checkout", "-q", "-b", "basebr", engine_base)
    _commit(work, "feat: base branch work", {"src/only_base.py": "b = 1\n"})
    _git(work, "checkout", "-q", run_branch)
    _git(work, "merge", "-q", "--no-ff", "-m", "merge basebr", "basebr")
    own = _rev(work, "HEAD")
    _commit(work, "feat(temperspec): code for i1", {"src/after.py": "a = 1\n"})
    review.write_inputs(work, "i1", "docs/tasks/i1.triage.md", own)
    assert "src/after.py" in (work / INPUTS / "change.diff").read_text()
    for name in ("change.diff", "files.txt"):
        text = (work / INPUTS / name).read_text()
        assert "only_base.py" not in text and "src/new.py" not in text
    assert "src/after.py" in (work / INPUTS / "files.txt").read_text()
    assert (work / INPUTS / "base.txt").read_text().strip() == own
    git = GitFacts(base=engine_base, own_base=own, changed_paths=("src/after.py",))
    assert not [f for f in checks._change_inputs(_ctx(work, None, git), ["src/after.py"])
                if f.status == "fail" and f.place == review.BASE]
    assert not _form_failures(_ctx(work, None, git))


def test_a_base_the_inputs_were_not_built_from_fails_naming_both_commits(tmp_path: Path) -> None:
    # AC 3, IRV-AC15 (IRV-B15)
    work = _run(tmp_path)
    base = _base(work)
    review.write_inputs(work, "i1", "docs/tasks/i1.triage.md", base)
    other = _rev(work, "HEAD")
    failing = _form_failures(_inputs_ctx(work, other, CHANGED))
    assert len(failing) == 1 and base in failing[0].message and other in failing[0].message
    assert not _form_failures(_inputs_ctx(work, base, CHANGED))


def test_a_missing_record_of_the_base_fails_naming_the_checks_commit(tmp_path: Path) -> None:
    # AC 3, IRV-AC15 (IRV-B15)
    work = _run(tmp_path)
    base = _base(work)
    review.write_inputs(work, "i1", "docs/tasks/i1.triage.md", base)
    (work / INPUTS / "base.txt").unlink()
    failing = _form_failures(_inputs_ctx(work, base, CHANGED))
    assert len(failing) == 1 and base in failing[0].message and "none was recorded" in failing[0].message


def test_an_empty_change_over_a_changed_file_fails_saying_the_reader_was_given_no_change(tmp_path: Path) -> None:
    # AC 4, IRV-AC16 (IRV-B16)
    work = _run(tmp_path)
    base = _base(work)
    review.write_inputs(work, "i1", "docs/tasks/i1.triage.md", base)
    (work / INPUTS / "change.diff").write_text("")
    failing = _form_failures(_inputs_ctx(work, base, CHANGED))
    assert len(failing) == 1 and "no change" in failing[0].message
    # only hand-over documents and the prepare commit's files changed: an empty change is right
    assert not _form_failures(_inputs_ctx(work, base, ("docs/tasks/i1.triage.md", "CLAUDE.md")))
    # the change holds the file
    (work / INPUTS / "change.diff").write_text("diff --git a/src/new.py b/src/new.py\n")
    assert not _form_failures(_inputs_ctx(work, base, CHANGED))


def test_a_run_with_no_base_commit_fails_saying_so(tmp_path: Path) -> None:
    # AC 4, IRV-AC17 (IRV-B17)
    work = _run(tmp_path)
    review.write_inputs(work, "i1", "docs/tasks/i1.triage.md", "")
    failing = _form_failures(_inputs_ctx(work, "", CHANGED))
    assert len(failing) == 1 and "no base commit" in failing[0].message
    base = _base(work)
    review.write_inputs(work, "i1", "docs/tasks/i1.triage.md", base)
    assert not _form_failures(_inputs_ctx(work, base, CHANGED))


def test_a_recorded_git_failure_is_one_finding_naming_the_command(tmp_path: Path) -> None:
    # AC 5, IRV-AC18 (IRV-B18)
    work = _run(tmp_path)
    base = _base(work)
    review.write_inputs(work, "i1", "docs/tasks/i1.triage.md", base)
    for name in ("change.diff", "files.txt", "base.txt"):
        (work / INPUTS / name).unlink()
    (work / INPUTS / "failed.txt").write_text("git diff --name-only: exit status 3\n")
    failing = _form_failures(_inputs_ctx(work, base, CHANGED))
    assert len(failing) == 1 and "git diff --name-only" in failing[0].message
    assert "no change" not in failing[0].message and "base" not in failing[0].message.replace("git diff", "")


FIXTURES = ROOT / "evals" / "checks" / "independent_review"

# what each must-fail fixture is named for: the sentence of its `ts-rev-form` finding
FIXTURE_FINDING = {"base-differs": "built from",             # IRV-AC15
                   "empty-change": "no change",                    # IRV-AC16
                   "no-base": "no base commit"}                    # IRV-AC17


def _fixture_run(fixture: Path, work: Path, crlf: bool) -> Any:
    """The unit's gate check on one check fixture as the engine's fixture runner gives it: the files copied (with LF or
    CRLF), the git facts read from `git.json`, the findings document as the unit's artifact."""
    from tempergraph.run.checks import run_check

    for f in sorted(p for p in fixture.rglob("*") if p.is_file() and p != fixture / "git.json"):
        data = f.read_bytes()
        if crlf:
            data = data.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
        target = work / f.relative_to(fixture)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    git_file = fixture / "git.json"
    facts = json.loads(git_file.read_text()) if git_file.is_file() else {}
    git = GitFacts(**{k: tuple(v) if isinstance(v, list) else v for k, v in facts.items()})
    ctx = CheckContext(unit="independent_review", workdir=work, request={"task_id": "STANDIN-1"}, values={},
                       artifacts={"independent_review": {"findings": "findings.md"}}, git=git,
                       changed_paths=tuple(git.changed_paths), allow=SPEC.allow_commands, out_dir=work / ".out",
                       deadline_at=time.monotonic() + 60)
    res, _ = run_check(SPEC.units["independent_review"].gate, ctx)
    return res


@pytest.mark.parametrize("crlf", [False, True], ids=["lf", "crlf"])
@pytest.mark.parametrize("fixture", sorted(p for p in (FIXTURES / "must-pass").iterdir() if p.is_dir()), ids=lambda p: p.name)
def test_irv_ac15_ac16_ac17_a_must_pass_fixture_holds_a_base_and_the_change_it_names(
        fixture: Path, crlf: bool, tmp_path: Path) -> None:
    # IRV-AC15 (the recorded base is the check's), IRV-AC16 (a changed file has a change), IRV-AC17 (a base exists)
    res = _fixture_run(fixture, tmp_path, crlf)
    assert res.result == "PASS", res.evidence
    assert not [f for f in res.findings if f.criterion == "ts-rev-form" and f.status == "fail"]
    recorded = json.loads((fixture / "git.json").read_text())["base"]
    assert (fixture / INPUTS / "base.txt").read_text().strip() == recorded


@pytest.mark.parametrize("crlf", [False, True], ids=["lf", "crlf"])
@pytest.mark.parametrize("name", sorted(FIXTURE_FINDING))
def test_irv_ac15_ac16_ac17_a_must_fail_fixture_fails_on_the_finding_it_is_named_for(
        name: str, crlf: bool, tmp_path: Path) -> None:
    # IRV-AC15 (base-differs), IRV-AC16 (empty-change), IRV-AC17 (no-base)
    res = _fixture_run(FIXTURES / "must-fail" / name, tmp_path, crlf)
    assert res.result == "FAIL"
    failing = [f for f in res.findings if f.criterion == "ts-rev-form" and f.status == "fail"]
    named = [f for f in failing if FIXTURE_FINDING[name] in f.message]
    assert len(named) == 1, res.evidence
    if name == "base-differs":
        recorded = (FIXTURES / "must-fail" / name / INPUTS / "base.txt").read_text().strip()
        given = json.loads((FIXTURES / "must-fail" / name / "git.json").read_text())["base"]
        assert recorded in named[0].message and given in named[0].message and recorded != given


@pytest.mark.parametrize("crlf", [False, True], ids=["lf", "crlf"])
@pytest.mark.parametrize("name", ["no-line", "file-missing"])
def test_irv_ac15_ac16_ac17_the_older_must_fail_fixtures_fail_on_their_own_finding_only(
        name: str, crlf: bool, tmp_path: Path) -> None:
    # IRV-AC15 to IRV-AC17: a base and a change in order, so the form finding is the fixture's own
    res = _fixture_run(FIXTURES / "must-fail" / name, tmp_path, crlf)
    assert res.result == "FAIL"
    messages = [f.message for f in res.findings if f.criterion == "ts-rev-form" and f.status == "fail"]
    assert messages and not [m for m in messages if "base commit" in m or "no change" in m or "was built from" in m]


def test_a_session_that_opened_a_hand_over_document_fails_naming_it(tmp_path: Path) -> None:
    # AC 1, AC 2, IRV-AC6 (IRV-B6)
    opened = [_call("read", "docs/plans/i1.plan.md"), _call("search", "docs/tasks/i1.handoff.md")]
    found = _found(_ctx(tmp_path / "a", opened), "ts-rev-session")
    failing = [f for f in found if f.status == "fail"]
    assert len(failing) == 1 and "plan" in failing[0].message and "i1.plan.md" in failing[0].place
    searched = [_call("search", "docs/plans/i1.plan.md"), _call("read", "src/a.py"), _call("read", "docs/plans/i1.plan.md", ok=False)]
    assert not [f for f in _found(_ctx(tmp_path / "b", searched), "ts-rev-session") if f.status == "fail"]
    assert [f.status for f in _found(_ctx(tmp_path / "c", None), "ts-rev-session")] == ["n_a"]


def test_a_session_that_changed_a_file_other_than_the_draft_fails_naming_it(tmp_path: Path) -> None:
    # AC 1, IRV-AC7 (IRV-B7)
    wrote = [_call("write", DRAFT), _call("edit", "src/a.py")]
    failing = [f for f in _found(_ctx(tmp_path / "a", wrote), "ts-rev-session") if f.status == "fail"]
    assert len(failing) == 1 and "src/a.py" in failing[0].place
    only = [_call("write", DRAFT), _call("write", str(tmp_path / "b" / DRAFT))]
    assert not [f for f in _found(_ctx(tmp_path / "b", only), "ts-rev-session") if f.status == "fail"]


# -- fixture runs on the loaded workflow (IRV-B1, IRV-B2, IRV-B5, IRV-B8 to IRV-B14, RVF-B1) -------------------------------
#
# The routing is the engine's own, run on the loaded package; the sessions are stand-ins, every gate check but the
# review's own and the verdict unit's pass. The review gate keeps a judge that grades `ts-rev-examined` alone; the
# verdict unit's gate holds none, so a blocking finding sends the run back whatever any judge session grades (RBV-B6).

TASK = "I-1"
NOTE = ("# Triage: I-1\n\n## Task\n\nA task.\n\n## Acceptance criteria\n\n1. A thing\n\n## Existing documents\n\n- None\n\n"
        "## Gaps\n\n- G1 spec gap: idle expiry. Searched `docs/specs/` for \"idle\": nothing. Findable\n\n"
        "## Owner decisions\n\nNone\n\n## Route\n\n- Deliver: code\n- Route: {route}\n{change}")
QUICK_CHANGE = ("\n## Change\n\n- Files: `src/app.py`\n- Tests: `tests/test_app.py`\n- Verify: `git --version`\n"
                "- Specs: None\n")


def spec_path(i: int) -> str:
    return f"docs/specs/quick-{i}.spec.md"


def quick_change(spec_files: int = 0) -> str:
    """The Change section of a quick note: the files, the test, the command and the `Specs:` line naming each spec
    (with the ids its edit adds) or `None`."""
    if not spec_files:
        return QUICK_CHANGE
    named = ", ".join(f"`{spec_path(i)}` (QK{i}-B1, QK{i}-AC1)" for i in range(1, spec_files + 1))
    return QUICK_CHANGE.replace("- Specs: None", f"- Specs: {named}")
PLAN_TEXT = "PLAN-SENTINEL a plan the reader may never see"
HANDOFF_TEXT = "HANDOFF-SENTINEL a hand-off the reader may never see"
REPORT_TEXT = "REPORT-SENTINEL a code report the reader may never see"
ACCOUNT = "ACCOUNT-SENTINEL what the code session said of itself"
BLOCKS = "1. `src/app.py:2` blocking: the total is wrong when the list is empty"
QUIET = "2. `src/app.py:5` not blocking: a name could be clearer"
UNTOUCHED = "1. `README.md:1` blocking: the readme describes a flag that is gone"


def passes(ctx: Any) -> Any:
    from tempergraph.api import CheckResult

    return CheckResult(result="PASS", evidence="stand-in")


def ready(ctx: Any) -> dict[str, str]:
    return {"setup_ready": "yes"}


_ALL_MET = False


@pytest.fixture(params=[False, True], ids=["no-judge", "all-met-judge"])
def judge(request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch) -> bool:
    """The two variants of a run of the review: judges of the other gates as scripted, and every judge grading every
    criterion MET. The review unit's judge grades `ts-rev-examined` MET in both; the verdict unit starts none."""
    monkeypatch.setattr(sys.modules[__name__], "_ALL_MET", request.param)
    return bool(request.param)


class Stand:
    """A stand-in executor that answers by the unit of the session key. `reviews` holds the lines the reader writes
    under `Findings` in each of its sessions, in order; the last holds for every session after it."""

    def __init__(self, route: str = "plan", reviews: list[list[str]] | None = None, back_to_triage: bool = False,
                 quick_spec_files: int = 0, states: dict[str, tuple[str, str]] | None = None,
                 all_met: bool = False) -> None:
        from tempergraph.executors.standins import standin

        self.all_met = all_met or _ALL_MET  # every judge session grades every criterion MET

        self.inner = standin("claude")
        self.name = self.inner.name
        self.route = route
        self.reviews = reviews if reviews is not None else [["None"]]
        self.back_to_triage = back_to_triage
        self.quick_spec_files = quick_spec_files
        # `states` scripts the code and outcome judges: unit -> (grade of its first criterion, the fact it states as
        # `cannot_be_met`, or "" for no statement)
        self.states = states or {}
        self.sessions: list[dict[str, Any]] = []
        self.readers: list[dict[str, str]] = []

    def __getattr__(self, name: str) -> Any:
        return getattr(self.inner, name)

    def units(self, kind: str = "step") -> list[str]:
        return [str(s["unit"]) for s in self.sessions if s["kind"] == kind]

    def run_step(self, req: Any, sink: Any) -> Any:
        from tempergraph.executors.standins import answer

        unit = req.session_key.split(".")[0]
        self.sessions.append({"kind": "step", "unit": unit, "prompt": req.prompt})
        work, n = Path(req.workdir), len(self.units())

        def put(rel: str, text: str) -> None:
            (work / rel).parent.mkdir(parents=True, exist_ok=True)
            (work / rel).write_text(text, encoding="utf-8")

        if unit == "triage":
            route = "quick" if self.back_to_triage and self.units().count("triage") == 1 else self.route
            put(f"docs/tasks/{TASK}.triage.md",
                NOTE.replace("{route}", route).replace(
                    "{change}", quick_change(self.quick_spec_files) if route == "quick" else ""))
            return answer(f"Triaged.\nARTIFACT triage_note: docs/tasks/{TASK}.triage.md\n"
                          f"ARTIFACT gaps: {'none' if route == 'quick' else 'some'}\nARTIFACT route: {route}",
                          session_id=f"s-{n}")
        if unit == "discovery":
            put(f"docs/tasks/{TASK}.handoff.md", f"# Hand-off: {TASK}\n\n{HANDOFF_TEXT}\n")
            return answer(f"Closed.\nARTIFACT handoff: docs/tasks/{TASK}.handoff.md", session_id=f"s-{n}")
        if unit == "plan":
            put(f"docs/plans/{TASK}.plan.md", f"# Plan: a goal\n\n{PLAN_TEXT} {n}\n")
            return answer(f"Planned.\nARTIFACT plan: docs/plans/{TASK}.plan.md\nARTIFACT complexity: simple",
                          session_id=f"s-{n}")
        if unit == "code":
            if self.quick_spec_files > 2 and self.back_to_triage and self.units().count("triage") == 1 \
                    and self.units().count("code") >= 2:  # told by the gate that the quick lane is too small for it
                return answer("The task is larger than the quick lane.\n"
                              "UPSTREAM triage: the task is larger than the quick lane", session_id=f"s-{n}")
            put("src/app.py", "".join(f"value_{n} = {i}\n" for i in range(1, 9)))
            quick = self.route == "quick" or (self.back_to_triage and self.units().count("triage") == 1)
            if quick and self.quick_spec_files:  # the quick lane's small spec edit, and the test of the change
                put("tests/test_app.py", f"def test_app_{n}() -> None:\n    assert True\n")
                for i in range(1, self.quick_spec_files + 1):
                    old = (work / spec_path(i)).read_text(encoding="utf-8") if (work / spec_path(i)).is_file() else ""
                    put(spec_path(i), old + f"\n### QK{i}-B1 Added\nWHEN asked, THE app SHALL answer\n\n"
                        f"- QK{i}-AC1 (QK{i}-B1): the app answers\n")
            put(f"docs/tasks/{TASK}.report.md", f"# Code report\n\n{REPORT_TEXT}\n")
            return answer(f"Coded. {ACCOUNT}\nARTIFACT code_report: docs/tasks/{TASK}.report.md\n"
                          "ARTIFACT tests_passed: yes", session_id=f"s-{n}")
        if unit == "independent_review":
            folder = work / ".tempergraph" / "review"
            seen = {name: (folder / name).read_text(encoding="utf-8") if (folder / name).is_file() else ""
                    for name in ("change.diff", "criteria.md", "files.txt", "scope.md")}
            self.readers.append({"prompt": req.prompt, **seen})
            lines = self.reviews[min(len(self.readers), len(self.reviews)) - 1]
            put(".tempergraph/review/findings.md", "## Findings\n\n" + "\n".join(lines) + "\n")
            return answer("Read.", session_id=f"s-{n}")
        raise AssertionError(f"a session of {unit} that the stand-in does not answer")

    def run_judge(self, req: Any, views: Any, sink: Any) -> Any:
        from tempergraph.executors.standins import answer

        unit = req.session_key.split(".")[0]
        self.sessions.append({"kind": "judge", "unit": unit, "prompt": req.prompt})
        # the criteria the prompt lists, as the engine numbers them: one the check decided is not listed (CSL-B5, CSL-B9)
        shown = [(int(n), cid) for n, cid in
                 re.findall(r"^(\d+)\. \[([^\]]*)\]", req.prompt.rpartition("## Criteria\n")[2], re.MULTILINE)]
        count = len(re.findall(r"^\d+\. \[", req.prompt, re.MULTILINE)) if unit == "outcome" else max(len(shown), 1)
        rows = [{"n": i, "status": "MET", "evidence": "stand-in", "defect_in": None, "no_change": False}
                for i in range(1, count + 1)]
        failing: dict[str, Any] | None = None
        if self.all_met:  # a judge that grades every criterion MET, whatever it is shown
            pass
        elif unit in self.states:
            status, fact = self.states[unit]
            rows[0]["cannot_be_met"] = fact
            if status != "MET":
                rows[0].update({"status": status, "evidence": "scripted", "place": "docs/tasks",
                                "fix": "address the point", "defect_in": "code_report"})
        elif unit == "code" and self.back_to_triage and self.units("judge").count("code") == 1:
            failing = {"id": SPEC.units[unit].gate.criteria[0].id, "evidence": "the task is larger than the quick lane", "defect_in": "triage_note"}
        if failing is not None:
            at = next((i for i, (_, cid) in enumerate(shown) if cid == failing["id"]), 0)
            kept = {"cannot_be_met": rows[at]["cannot_be_met"]} if "cannot_be_met" in rows[at] else {}
            rows[at] = {"n": at + 1, "id": failing["id"], "status": "UNMET", "evidence": failing["evidence"],
                        "place": "docs/tasks", "fix": "address each point", "defect_in": failing["defect_in"],
                        "no_change": False, **kept}
        text = "Reviewed.\n```json\n" + json.dumps({"criteria": rows, "gap": False, "confidence": 0.9}) + "\n```"
        return answer(text, tools=("Read",), session_id=f"j-{unit}-{len(self.sessions)}")


def _spec() -> Any:
    """The package's spec with every gate check but the review's replaced by one that passes, `prepare` answered by a
    callable, the code step not asked for its own check run, no last stage and no check of the outcome."""
    from tempergraph.contracts import CallableRef

    units = {}
    for name, u in SPEC.units.items():
        gate = u.gate
        if gate.check is not None and name not in ("independent_review", "review_verdict"):
            gate = dataclasses.replace(gate, check=CallableRef(module=__name__, qualname="passes", func=passes))
        step = dataclasses.replace(u.step, self_check=False) if u.step is not None and name == "code" else u.step
        units[name] = dataclasses.replace(u, gate=gate, step=step)
    script = dataclasses.replace(SPEC.units["prepare"].script, run=None,
                                 call=CallableRef(module=__name__, qualname="ready", func=ready))
    units["prepare"] = dataclasses.replace(units["prepare"], script=script)
    assert SPEC.outcome is not None
    return dataclasses.replace(SPEC, units=units, outcome=dataclasses.replace(SPEC.outcome, check=None),
                               finalizer=None, finalizer_outcomes=())


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    root.mkdir()
    for args in (("init", "-q", "-b", "main"), ("config", "user.email", "t@example.invalid"),
                 ("config", "user.name", "Test")):
        subprocess.run(["git", *args], cwd=root, check=True, capture_output=True)
    (root / "README.md").write_text("scratch\n", encoding="utf-8")
    subprocess.run(["git", "add", "-A"], cwd=root, check=True, capture_output=True)
    subprocess.run(["git", "commit", "-q", "-m", "init"], cwd=root, check=True, capture_output=True)
    return root


def _go(repo: Path, stand: Stand) -> Any:
    from tempergraph.executors.registry import Registry
    from tempergraph.run.runner import RunSettings, start

    registry = Registry()
    registry.register(stand)
    out = start(_spec(), TASK, {"request": "x"}, repo, registry,
                RunSettings(sleep=lambda s: None, flags={"code_mode.arm": "single"}))
    # RBV-AC3: the verdict unit's gate holds no judge, so no judge session of its unit starts
    assert "review_verdict" not in stand.units("judge")
    return out


def _records(repo: Path, kind: str) -> list[dict[str, Any]]:
    from tempergraph.store.layout import run_dir, state_root_path

    path = run_dir(state_root_path(repo), SPEC.name, TASK) / "run.jsonl"
    return [r for r in map(json.loads, path.read_text(encoding="utf-8").splitlines()) if r["kind"] == kind]


def _git_out(repo: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True, text=True).stdout


def _after(stand: Stand, unit: str, n: int = 1) -> list[str]:
    """The step units started after the n-th session of `unit`."""
    steps = stand.units()
    at = [i for i, u in enumerate(steps) if u == unit][n - 1]
    return steps[at + 1:]


def _outcome_gates(repo: Path) -> list[dict[str, Any]]:
    return [r for r in _records(repo, "gate") if r.get("unit") == "outcome"]


def _load_code_mode_tests() -> Any:
    here = str(ROOT / "tests")
    if here not in sys.path:
        sys.path.insert(0, here)  # the engine imports the module's check functions by name
    return importlib.import_module("test_code_mode")


# IRV-AC1 (IRV-B1), AC 1, AC 7
def test_irv_ac1_a_run_that_passes_the_code_step_enters_the_review_on_both_arms(repo: Path) -> None:
    modes = _load_code_mode_tests()
    for steps, task in ((modes.SINGLE, "S-1"), (modes.PHASES, "P-1")):
        out = modes._run(repo, steps, task=task)
        assert out.exit_code is ExitCode.FINISHED, json.dumps(out.payload, default=str)[:1500]
        # RGN-AC1 (RGN-B1): the regeneration unit follows the code step and the join follows it
        assert modes._entered(repo, task)[-5:] == ["code", "regeneration", "code_join", "independent_review",
                                                   "review_verdict"], task


def test_irv_ac1_a_documents_only_run_enters_no_review(repo: Path) -> None:
    stand = Stand(route="discovery-only")
    out = _go(repo, stand)
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert "discovery" in stand.units() and "independent_review" not in stand.units() and "code" not in stand.units()


def test_irv_ac1_a_run_outside_the_quick_lane_enters_the_review_and_then_the_outcome_gate(repo: Path) -> None:
    stand = Stand()
    out = _go(repo, stand)
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert stand.units()[-2:] == ["code", "independent_review"] and _outcome_gates(repo)
    steps = [r["unit"] for r in _records(repo, "gate")]
    assert steps.index("independent_review") < steps.index("outcome")


# IRV-AC2 and IRV-AC1 (IRV-B2, IRV-B1), AC 8, AC 9
def test_irv_ac2_a_quick_lane_run_takes_the_review_with_a_scope_and_then_the_outcome_gate(repo: Path) -> None:
    """The review follows the regeneration unit (RGN-B1) and the outcome gate follows the review; the reader of a quick
    run sees `scope.md`, the reader of a planned run does not."""
    stand = Stand(route="quick")
    out = _go(repo, stand)
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert stand.units()[-2:] == ["code", "independent_review"]
    steps = [r["unit"] for r in _records(repo, "gate")]
    assert steps.index("code") < steps.index("regeneration") < steps.index("independent_review") < steps.index("outcome")
    assert "Files: `src/app.py`" in stand.readers[0]["scope.md"] and "A thing" not in stand.readers[0]["scope.md"]


def test_irv_ac2_a_planned_run_gives_its_reader_no_scope(repo: Path) -> None:
    # IRV-AC2 (IRV-B2), AC 9
    stand = Stand(route="plan")
    assert _go(repo, stand).exit_code is ExitCode.FINISHED
    assert stand.readers and all(r["scope.md"] == "" for r in stand.readers)


def test_irv_ac2_a_run_sent_back_to_triage_and_routed_to_the_plan_step_takes_the_review(repo: Path) -> None:
    stand = Stand(route="plan", back_to_triage=True)
    out = _go(repo, stand)
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert stand.units()[:3] == ["triage", "code", "triage"] and stand.units().count("triage") == 2
    assert "plan" in stand.units() and stand.units()[-1] == "independent_review"


# IRV-AC5 (IRV-B5), AC 2
def test_irv_ac5_the_readers_prompt_and_values_hold_nothing_of_the_runs_other_outputs(repo: Path) -> None:
    stand = Stand(reviews=[[BLOCKS], ["None"]])
    out = _go(repo, stand)
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert len(stand.readers) == 2, "a second review follows the trip back, with the first review's findings on the branch"
    forbidden = (PLAN_TEXT, HANDOFF_TEXT, REPORT_TEXT, ACCOUNT, "the total is wrong", "Visit:", "SENTINEL",
                 ".plan.md", ".handoff.md", ".report.md", ".triage.md", ".setup.md", ".review.md", "Earlier review")
    for held in stand.readers:
        for name in ("prompt", "change.diff", "criteria.md", "files.txt"):
            for text in forbidden:
                assert text not in held[name], (name, text)
        assert ".tempergraph/review/change.diff" in held["prompt"] and ".tempergraph/review/criteria.md" in held["prompt"]
        assert ".tempergraph/review/files.txt" in held["prompt"]
        assert "src/app.py" in held["files.txt"]
        assert ".tempergraph/review/findings.md" in held["prompt"]
    assert "value_" in stand.readers[0]["change.diff"] and "A thing" in stand.readers[0]["criteria.md"]


# IRV-AC8 (IRV-B8), AC 4
def test_irv_ac8_the_prompt_states_the_blocking_rule_and_the_unit_has_no_shell() -> None:
    prompt = " ".join((ROOT / "prompts" / "independent_review.md").read_text(encoding="utf-8").lower().split())
    for kind in ("wrong or missing result", "failure", "hang", "loss of data", "break of earlier behaviour"):
        assert kind in prompt, kind
    assert "every other finding" in prompt and "not blocking" in prompt and "name that could be clearer" in prompt
    step = SPEC.units["independent_review"].step
    assert step is not None and set(step.tools) == {"read", "search", "list", "write"}
    assert not step.commands and "shell" not in step.tools
    assert [s.call.qualname for s in step.before] == ["review_before"]


# IRV-AC22, IRV-AC23 (IRV-B22, IRV-B23), AC 7
def test_irv_ac22_ac23_the_brief_names_the_file_list_opens_it_first_and_reads_a_large_change_in_pages() -> None:
    prompt = " ".join((ROOT / "prompts" / "independent_review.md").read_text(encoding="utf-8").lower().split())
    assert ".tempergraph/review/files.txt" in prompt
    assert "open the file list first" in prompt and "before the change" in prompt
    assert "page by page" in prompt and "last line" in prompt
    assert "does not fit one read" in prompt


# IRV-B3, IRV-B15 to IRV-B23, IRV-AC3, IRV-AC15 to IRV-AC23 (AC 8)
def test_irv_ac3_ac15_to_ac23_the_spec_states_the_behaviours_and_the_record_holds_the_engine_need() -> None:
    behaviours, criteria = _ids("independent-review.spec.md", "IRV")
    assert {f"IRV-B{n}" for n in [3, *range(15, 24)]} <= behaviours
    assert {f"IRV-AC{n}" for n in [3, *range(15, 24)]} <= criteria
    record = (ROOT / "docs" / "adr" / "review-independence-is-held-by-inputs-and-the-session-record.adr.md").read_text()
    needs = record.split("The needs, each a general capability", 1)[1].split("###", 1)[0]
    assert "A script's context carries the run's base commit" in needs


# IRV-AC9 to IRV-AC11 (IRV-B9 to IRV-B11), AC 4, AC 9
def test_irv_ac9_a_planted_defect_in_a_changed_file_sends_the_run_back_to_the_code_step(repo: Path, judge: bool) -> None:
    stand = Stand(reviews=[[BLOCKS, QUIET], ["None"]])
    out = _go(repo, stand)
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert _after(stand, "independent_review")[:2] == ["code", "independent_review"]
    assert "plan" not in _after(stand, "independent_review")
    prompt = next(s["prompt"] for s in stand.sessions[::-1] if s["kind"] == "step" and s["unit"] == "code")
    # the engine lists the verdict check's failing findings: place, then `finding <number>: <text>` (U4)
    assert "src/app.py:2: finding 1: the total is wrong when the list is empty" in prompt
    assert "a name could be clearer" not in prompt  # IRV-AC11: no finding that is not blocking


@pytest.mark.parametrize("lines", [[UNTOUCHED], ["1. `src/app.py:2` blocking: wrong", "2. `README.md:1` blocking: stale"]])
def test_irv_ac10_a_blocking_finding_on_an_untouched_file_sends_the_run_back_to_the_plan_step(
        repo: Path, lines: list[str], judge: bool) -> None:
    stand = Stand(reviews=[lines, ["None"]])
    out = _go(repo, stand)
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert _after(stand, "independent_review")[0] == "plan", lines
    prompt = next(s["prompt"] for s in stand.sessions[::-1] if s["kind"] == "step" and s["unit"] == "plan")
    assert "README.md:1: finding" in prompt


@pytest.mark.parametrize("lines", [[UNTOUCHED], ["1. `src/app.py:2` blocking: wrong", "2. `README.md:1` blocking: stale"]])
def test_irv_ac27_a_blocking_finding_on_an_untouched_file_in_the_quick_lane_goes_back_to_the_code_step(
        repo: Path, lines: list[str], judge: bool) -> None:
    # IRV-AC27 (IRV-B27)
    stand = Stand(route="quick", reviews=[lines, ["None"]])
    out = _go(repo, stand)
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert _after(stand, "independent_review")[:2] == ["code", "independent_review"], lines
    assert "plan" not in stand.units()


def test_irv_ac11_the_reason_holds_the_blocking_findings_in_order_with_number_file_line_and_text(
        repo: Path, judge: bool) -> None:
    lines = ["1. `src/app.py:2` blocking: first wrong", "2. `src/app.py:5` not blocking: quiet", "3. `src/app.py:7` blocking: third wrong"]
    stand = Stand(reviews=[lines, ["None"]])
    assert _go(repo, stand).exit_code is ExitCode.FINISHED
    prompt = next(s["prompt"] for s in stand.sessions[::-1] if s["kind"] == "step" and s["unit"] == "code")
    first, third = prompt.index("src/app.py:2: finding 1: first wrong"), prompt.index("src/app.py:7: finding 3: third wrong")
    assert first < third and "quiet" not in prompt


# IRV-AC14 (IRV-B14), AC 9
@pytest.mark.parametrize("lines", [["None"], ["1. `src/app.py:3` not blocking: a name could be clearer"]])
def test_irv_ac14_a_clean_change_and_a_change_with_only_findings_that_block_nothing_pass_with_no_trip_and_no_pause(
        repo: Path, lines: list[str], judge: bool) -> None:
    stand = Stand(reviews=[lines])
    out = _go(repo, stand)
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert stand.units().count("independent_review") == 1 and stand.units().count("code") == 1
    assert not _records(repo, "pause")


# IRV-AC12, IRV-AC13 (IRV-B12, IRV-B13), AC 5
SECOND = ["1. `src/app.py:2` blocking: still wrong", "2. `README.md:1` blocking: also stale",
          "3. `src/app.py:6` not blocking: a name could be clearer"]


@pytest.mark.parametrize("first", [[BLOCKS], [UNTOUCHED]])
def test_irv_ac12_a_run_sent_back_once_is_sent_back_by_its_second_review_to_neither_step(
        repo: Path, first: list[str], judge: bool) -> None:
    stand = Stand(reviews=[first, SECOND])
    out = _go(repo, stand)
    assert out.exit_code is ExitCode.PAUSED, out.message
    assert len(stand.readers) == 2
    assert _after(stand, "independent_review", 2) == [], "no step starts after the second review"


def _repeat_shown(out: Any, stand: Stand) -> None:
    """A second blocking review is a repeated block: the findings left, the criterion and each visit's cost."""
    assert out.payload["kind"] == "escalation" and out.payload["reason"] == "block_repeat", out.payload
    shown = json.dumps(out.payload)
    # the pause lists the verdict check's failing findings, each with its place and its `finding <number>: <text>`
    assert "finding 1: still wrong" in shown and "finding 2: also stale" in shown
    assert shown.index("src/app.py:2") < shown.index("README.md:1")
    assert "a name could be clearer" not in shown
    (entry,) = out.payload["block_repeat"]
    assert entry["criterion"] == "ts-rev-blockers"
    assert [v["visit"] for v in entry["visits"]] == [1, 2]
    # the verdict unit runs no session: each visit is listed with the cost entry the engine gives a unit with none
    assert all("cost" in v for v in entry["visits"]), entry
    assert _after(stand, "independent_review", 2) == [], "no step starts after the second review"


def test_irv_ac13_a_second_blocking_review_pauses_and_shows_the_blocking_findings_left(repo: Path, judge: bool) -> None:
    # IRV-AC13 (IRV-B13), AC 3
    stand = Stand(reviews=[[BLOCKS], SECOND])
    out = _go(repo, stand)
    assert out.exit_code is ExitCode.PAUSED, out.message
    _repeat_shown(out, stand)


def test_irv_ac13_a_first_blocking_review_is_sent_back_to_the_code_step_and_the_second_pauses(
        repo: Path, judge: bool) -> None:
    # IRV-AC13 (IRV-B13), AC 3
    stand = Stand(reviews=[[BLOCKS], SECOND])
    out = _go(repo, stand)
    assert _after(stand, "independent_review", 1)[:2] == ["code", "independent_review"]
    assert out.exit_code is ExitCode.PAUSED and out.payload["reason"] == "block_repeat", out.message
    assert stand.units().count("independent_review") == 2 and "plan" not in _after(stand, "independent_review", 1)


def test_irv_ac13_the_review_under_stop_exits_3_at_a_second_blocking_review(repo: Path, judge: bool) -> None:
    # IRV-AC13 (IRV-B13), AC 3, RBV-AC5: the operator setting on the verdict unit's gate; no judge session for it
    from tempergraph.executors.registry import Registry
    from tempergraph.run.runner import RunSettings, start

    spec = _spec()
    units = dict(spec.units)
    verdict_unit = units["review_verdict"]
    units["review_verdict"] = dataclasses.replace(
        verdict_unit, gate=dataclasses.replace(verdict_unit.gate, on_budget_spent="stop"))
    spec = dataclasses.replace(spec, units=units)
    stand = Stand(reviews=[[BLOCKS], SECOND])
    registry = Registry()
    registry.register(stand)
    out = start(spec, TASK, {"request": "x"}, repo, registry,
                RunSettings(sleep=lambda s: None, flags={"code_mode.arm": "single"}))
    assert out.exit_code is ExitCode.PAUSED and int(out.exit_code) == 3, out.message
    assert "review_verdict" not in stand.units("judge")
    _repeat_shown(out, stand)


FACT = "the task asks for a flag the library does not offer"
STATED = f"2. `README.md:1` cannot be met: {FACT}"
ALONE = f"1. `README.md:1` cannot be met: {FACT}"


def _statement_pause(out: Any, stand: Stand, repo: Path) -> None:
    assert out.exit_code is ExitCode.PAUSED, out.message
    assert out.payload["reason"] == "cannot_be_met", json.dumps(out.payload, default=str)[:3000]
    shown = json.dumps(out.payload)
    assert FACT in shown and "ts-rev-blockers" in shown
    # the run goes to no step after the statement
    assert _after(stand, "independent_review", len(stand.readers)) == []


# IRV-AC29 (IRV-B28), AC 2
def test_irv_ac29_a_finding_marked_cannot_be_met_pauses_the_review_and_sends_the_run_to_no_step(
        repo: Path, judge: bool) -> None:
    # IRV-AC29 (IRV-B28), AC 2
    stand = Stand(reviews=[[ALONE]])
    out = _go(repo, stand)
    _statement_pause(out, stand, repo)
    assert len(stand.readers) == 1
    graded = [r for r in _records(repo, "gate") if r.get("unit") == "review_verdict"]
    assert graded, "the verdict unit's gate decision is recorded"


# IRV-AC29 (IRV-B28), AC 2: a blocking finding the reader marks beside the statement still counts
@pytest.mark.parametrize("kwargs, reviews", [
    ({}, [[BLOCKS, STATED]]),
    ({}, [[BLOCKS], [BLOCKS, STATED]]),
    ({"route": "quick"}, [[BLOCKS, STATED]]),
], ids=["first", "second", "quick"])
def test_irv_ac29_a_blocking_finding_beside_the_statement_is_listed_and_the_pause_is_the_statement(
        repo: Path, kwargs: dict[str, Any], reviews: list[list[str]], judge: bool) -> None:
    # IRV-AC29 (IRV-B28), AC 2
    stand = Stand(reviews=reviews, **kwargs)
    out = _go(repo, stand)
    _statement_pause(out, stand, repo)
    shown = json.dumps(out.payload)
    assert "src/app.py:2" in shown and "finding 1: the total is wrong when the list is empty" in shown
    assert len(stand.readers) == len(reviews)


# AC 1: a code judge and an outcome judge that state cannot_be_met pause the run
@pytest.mark.parametrize("unit", ["code", "outcome"])
def test_ac1_a_judge_that_states_cannot_be_met_ends_the_run_paused_with_no_step_after(repo: Path, unit: str) -> None:
    stand = Stand(states={unit: ("UNMET", FACT)})
    out = _go(repo, stand)
    assert out.exit_code is ExitCode.PAUSED, out.message
    assert out.payload["reason"] == "cannot_be_met", out.payload
    assert FACT in json.dumps(out.payload)
    # the criterion, the fact and the question are shown
    entries = out.payload["cannot_be_met"]
    assert entries and FACT in entries[0]["fact"] and entries[0]["criterion"]
    if unit == "code":
        assert entries[0]["criterion"] == SPEC.units["code"].gate.criteria[0].id
    assert str(out.payload["question"]).strip()
    # no step starts after the judge that stated it: its session is the last one of the run
    assert stand.sessions[-1]["kind"] == "judge" and stand.sessions[-1]["unit"] == unit, stand.sessions[-1]
    assert stand.units().count("code") == 1
    graded = [r for r in _records(repo, "judgement") if r.get("unit") == unit]
    assert graded and "UNMET" in json.dumps(graded[-1]), "the grade is recorded as the judge gave it"


# AC 1: a fixable defect graded UNMET with no statement goes back as on the base
@pytest.mark.parametrize("unit", ["independent_review", "code", "outcome"])
def test_ac1_a_fixable_defect_graded_unmet_with_no_statement_goes_back_as_on_the_base(repo: Path, unit: str) -> None:
    if unit == "independent_review":
        stand = Stand(reviews=[[BLOCKS], ["None"]])
    else:
        stand = Stand(states={unit: ("UNMET", "")})
    out = _go(repo, stand)
    assert (out.payload or {}).get("reason") != "cannot_be_met", out.payload
    if unit == "independent_review":
        assert stand.units().count("code") == 2
    else:
        assert stand.units().count("code") >= 2, stand.units()
        # the step after the judge's first grade: the code gate's own step; the outcome gate sends the run to the
        # earliest step that serves the failing criterion (OUT-B16), which for the first criterion is the triage step
        at = next(i for i, s in enumerate(stand.sessions) if s["kind"] == "judge" and s["unit"] == unit)
        after = next(s["unit"] for s in stand.sessions[at + 1:] if s["kind"] == "step")
        assert after == ("code" if unit == "code" else "triage"), after


# JRD-AC22, AC 6: a grade of `ts-rev-examined` below MET retries the reader, then the gate's budget decides
def test_jrd_ac22_a_judge_that_grades_examined_partial_retries_the_reader_and_the_run_does_not_finish(
        repo: Path) -> None:
    stand = Stand(states={"independent_review": ("PARTIAL", "")})
    out = _go(repo, stand)
    assert out.exit_code is not ExitCode.FINISHED, out.message
    assert len(stand.readers) > 1, "the reader is retried within its budget"
    assert (out.payload or {}).get("reason") != "cannot_be_met", out.payload
    assert "review_verdict" not in stand.units() and "outcome" not in stand.units("judge")
    assert not [r for r in _records(repo, "gate") if r.get("unit") == "review_verdict"]


# RVF-AC1 (RVF-B1), AC 3
def test_rvf_ac1_the_findings_document_is_committed_beside_the_triage_note(repo: Path) -> None:
    stand = Stand(reviews=[["1. `src/app.py:2` not blocking: a name could be clearer"]])
    assert _go(repo, stand).exit_code is ExitCode.FINISHED
    work = repo.parent / "repo.worktrees" / f"temperspec--{TASK}"  # the run's own worktree
    assert (work / "docs" / "tasks" / f"{TASK}.review.md").is_file()
    assert f"docs/tasks/{TASK}.review.md" in _git_out(work, "ls-tree", "-r", "--name-only", "HEAD")
    assert _git_out(work, "status", "--porcelain", "--untracked-files=all", "--", ".", ":(exclude).tempergraph") == ""


# -- the documents show the unit (AC 1, AC 10) ---------------------------------------------------------------------


def _ids(spec: str, prefix: str) -> tuple[set[str], set[str]]:
    text = (ROOT / "docs" / "specs" / spec).read_text()
    return (set(re.findall(rf"^### ({prefix}-B\d+) ", text, re.MULTILINE)), set(re.findall(rf"^- ({prefix}-AC\d+) ", text, re.MULTILINE)))


def test_rbv_ac6_the_review_gate_keeps_a_check_and_a_judge_and_lists_no_back_target() -> None:
    # RBV-AC6, RBV-AC10, JRD-AC22, AC 6: the judge grades what the reader examined; the check decides nothing about blockers
    gate = SPEC.units["independent_review"].gate
    assert gate.check is not None and gate.judge is not None
    assert not gate.back_targets
    outcome = json.loads((ROOT / "outcome.json").read_text())
    criteria = outcome["intermediate"]["independent_review"]["criteria"]
    assert {c["id"] for c in criteria} == {"ts-rev-form", "ts-rev-session", "ts-rev-commit", "ts-rev-examined"}
    assert {c["id"] for c in criteria if c["verified_by"] == "judge"} == {"ts-rev-examined"}
    assert (ROOT / "judges" / "independent_review.md").is_file()


def test_rbv_ac6_the_verdict_unit_follows_the_review_with_a_check_only_gate_and_both_back_targets() -> None:
    # RBV-AC6, AC 6
    order = list(SPEC.order)
    assert order.index("review_verdict") == order.index("independent_review") + 1
    unit = SPEC.units["review_verdict"]
    assert unit.script is not None and unit.step is None
    assert unit.gate.check is not None and unit.gate.judge is None
    assert set(unit.gate.back_targets) == {"plan", "code"}
    criteria = json.loads((ROOT / "outcome.json").read_text())["intermediate"]["review_verdict"]["criteria"]
    assert [(c["id"], c["verified_by"]) for c in criteria] == [("ts-rev-blockers", "check")]


def test_the_specs_define_each_behaviour_with_a_criterion_and_the_documents_show_the_unit() -> None:
    # IRV-AC1, RVF-AC1 (AC 1, AC 10), AC 4: the pin of the IRV behaviours is the one existing test row 5.1 changes
    for spec, prefix, count in (("independent-review.spec.md", "IRV", 28),("review-findings.spec.md", "RVF", 10),
                                ("pull-request-description.spec.md", "PRD", 13)):
        behaviours, criteria = _ids(spec, prefix)
        assert behaviours == {f"{prefix}-B{n}" for n in range(1, count + 1)}, spec
        text = (ROOT / "docs" / "specs" / spec).read_text()
        named = set(re.findall(rf"^- {prefix}-AC\d+ \(([^)]*)\)", text, re.MULTILINE))
        assert criteria and {b for group in named for b in re.findall(rf"{prefix}-B\d+", group)} >= behaviours, spec
    outcome = json.loads((ROOT / "outcome.json").read_text())
    assert outcome["revision"] > 23
    unit = outcome["intermediate"]["independent_review"]["criteria"]
    assert {c["id"] for c in unit} >= {"ts-rev-form", "ts-rev-session", "ts-rev-commit", "ts-rev-examined"}
    assert "ts-rev-blockers" not in {c["id"] for c in unit}
    assert "ts-rev-step" not in {c["id"] for c in unit}
    verdict = outcome["intermediate"]["review_verdict"]["criteria"]
    assert {c["id"] for c in verdict} == {"ts-rev-blockers"}
    for doc in ("docs/specs/overview.spec.md", "README.md", "diagram/workflow.md"):
        assert "independent_review" in (ROOT / doc).read_text(), doc
    blueprint = json.loads((ROOT / "blueprint.json").read_text())
    assert "independent_review" in json.dumps(blueprint)
