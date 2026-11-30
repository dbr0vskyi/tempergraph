"""The code gate's measure of the quick lane: spec files, behaviour and criterion ids and spec lines counted from the
diff, declared bookkeeping files left out of the code-file count (ts-code-lane; task criteria AC 3, AC 4, AC 6,
AC 7; RGN-AC17, RGN-AC18)."""

from __future__ import annotations

import importlib
import json
import subprocess
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from tempergraph.package.loader import load_package
from tempergraph.run.checks import CheckContext, GitFacts, git_facts

ROOT = Path(__file__).resolve().parents[1]
SPEC = load_package(ROOT).spec
checks = importlib.import_module("tgwf_temperspec.checks")
fmt = importlib.import_module("tgwf_temperspec.specfmt")

SPEC_A = "docs/specs/config-file.spec.md"
SPEC_B = "docs/specs/exit-codes.spec.md"
SPEC_C = "docs/specs/messages.spec.md"
SPEC_OLD = "docs/specs/old.spec.md"
ADR = "docs/adr/x.adr.md"
CODE_A = "src/tool/config.py"
CODE_B = "src/tool/main.py"
CODE_C = "src/tool/extra.py"
BOOK = ["pkg/a.json", "pkg/b.json", "pkg/c.json", "pkg/d.json", "pkg/e.json"]

SPEC_TEXT = """# {name}

## Behaviours

### {p}-B1 First
WHEN a thing happens, THE tool SHALL answer

Scenario: one
- the tool answers

### {p}-B2 Second
WHEN another thing happens, THE tool SHALL answer again

## Acceptance criteria

- {p}-AC1 ({p}-B1): the tool answers
- {p}-AC2 ({p}-B2): the tool answers again
"""

OLD_TEXT = """# Old layout

## Criteria

- [ ] ts-old-one: the old thing holds
- [ ] ts-old-two: the other old thing holds
"""

NOTE = """# Triage: T-1

## Task

Summary.

## Acceptance criteria

1. One
2. Two

## Intent

- Goal: the tool reports a missing config file
- In scope: the criteria
- Out of scope: the rest
- Assumptions: None

## Existing documents

- `README.md`: says nothing

## Uncertainties

None

## Gaps

None

## Route

- Deliver: code
- Route: quick

## Change

{change}
"""


def _git(work: Path, *args: str) -> str:
    done = subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *args], cwd=work, check=True,
                          capture_output=True, text=True)
    return done.stdout.strip()


def _write(work: Path, path: str, text: str) -> None:
    (work / path).parent.mkdir(parents=True, exist_ok=True)
    (work / path).write_text(text, encoding="utf-8")


def _note(specs: tuple[str, ...], files: tuple[str, ...]) -> str:
    named = ", ".join(f"`{s}` (CFG-B1, CFG-AC1)" for s in specs) or "None"
    change = "\n".join([f"- Specs: {named}", "- Files: " + ", ".join(f"`{f}`" for f in files),
                        "- Tests: `tests/test_config.py`", "- Verify: `git --version`"])
    return NOTE.format(change=change)


def _repo(work: Path, *, specs: tuple[str, ...] = (SPEC_A,), files: tuple[str, ...] = (CODE_A, CODE_B),
          declaration: Any = None) -> str:
    """A repository with its base commit; returns the base."""
    _git(work, "init", "-q")
    for path, prefix in ((SPEC_A, "CFG"), (SPEC_B, "EXC"), (SPEC_C, "MSG")):
        _write(work, path, SPEC_TEXT.format(name=prefix, p=prefix))
    _write(work, SPEC_OLD, OLD_TEXT)
    _write(work, ADR, "# A decision\n")
    for path in (CODE_A, CODE_B, CODE_C, "tests/test_config.py", *BOOK, "pkg/f.json"):
        _write(work, path, "x = 1\n")
    _write(work, "triage_note.md", _note(specs, files))
    if declaration is not None:
        _write(work, "tempergraph.regenerations.json", json.dumps(declaration))
    _git(work, "add", "-A")
    _git(work, "commit", "-q", "-m", "base")
    return _git(work, "rev-parse", "HEAD")


def _ctx(work: Path, base: str | None, *, paths: tuple[str, ...] | None = None) -> CheckContext:
    if paths is None:
        paths = tuple(_git(work, "diff", "--name-only", "--no-renames", base).splitlines()) if base else ()
    return CheckContext(unit="code", workdir=work, request={}, artifacts={"triage": {"triage_note": "triage_note.md"}},
                        values={"triage": {"route": "quick", "gaps": "none"}}, git=GitFacts(base=base, changed_paths=paths),
                        allow=SPEC.allow_commands, out_dir=work.parent / f"{work.name}.out",
                        deadline_at=time.monotonic() + 60)


def _measure(work: Path, base: str, edit: Callable[[Path], None]) -> list[Any]:
    edit(work)
    _git(work, "add", "-A")
    _git(work, "commit", "-q", "-m", "change")
    return checks._lane(_ctx(work, base), "ts-code-lane")


def _failed(found: list[Any]) -> list[Any]:
    return [f for f in found if f.status == "fail"]


def _append(path: str, *lines: str) -> Callable[[Path], None]:
    def edit(work: Path) -> None:
        _write(work, path, (work / path).read_text(encoding="utf-8") + "\n".join(lines) + "\n")
    return edit


def _replace(path: str, old: str, new: str) -> Callable[[Path], None]:
    def edit(work: Path) -> None:
        _write(work, path, (work / path).read_text(encoding="utf-8").replace(old, new))
    return edit


def _all(*edits: Callable[[Path], None]) -> Callable[[Path], None]:
    def edit(work: Path) -> None:
        for e in edits:
            e(work)
    return edit


def _grow(path: str, n: int) -> Callable[[Path], None]:
    return _append(path, *[f"y{i} = {i}" for i in range(n)])


# -- AC 3: the spec measure ---------------------------------------------------------------------------------


def test_ac3_a_small_spec_edit_in_a_named_file_passes(tmp_path: Path) -> None:  # ts-code-lane
    base = _repo(tmp_path)
    found = _measure(tmp_path, base, _all(
        _append(SPEC_A, "", "### CFG-B3 Third", "WHEN x happens, THE tool SHALL y", "", "- CFG-AC3 (CFG-B3): y holds"),
        _grow(CODE_A, 3)))
    assert [f.status for f in found] == ["pass"], [f.message for f in found]


def test_ac3_two_named_spec_files_with_two_behaviours_and_three_criteria_pass(tmp_path: Path) -> None:
    base = _repo(tmp_path, specs=(SPEC_A, SPEC_B))
    found = _measure(tmp_path, base, _all(
        _append(SPEC_A, "### CFG-B3 Third", "- CFG-AC3 (CFG-B3): a", "- CFG-AC4 (CFG-B3): b"),
        _append(SPEC_B, "### EXC-B3 Third", "- EXC-AC3 (EXC-B3): c")))
    assert [f.status for f in found] == ["pass"], [f.message for f in found]


def _three_spec_files(work: Path) -> None:
    for path in (SPEC_A, SPEC_B, SPEC_C):
        _append(path, "A line of prose")(work)


def _third_behaviour(work: Path) -> None:
    _append(SPEC_A, "### CFG-B3 Third", "### CFG-B4 Fourth", "### CFG-B5 Fifth")(work)


def _fourth_criterion(work: Path) -> None:
    _append(SPEC_A, "- CFG-AC3 (CFG-B1): a", "- CFG-AC4 (CFG-B1): b", "- CFG-AC5 (CFG-B1): c", "- CFG-AC6 (CFG-B1): d")(work)


def _fourth_criterion_old_layout(work: Path) -> None:
    _append(SPEC_OLD, "- [ ] ts-old-three: a", "- [ ] ts-old-four: b", "- [ ] ts-old-five: c", "- [ ] ts-old-six: d")(work)


def _id_removed(work: Path) -> None:
    text = (work / SPEC_A).read_text(encoding="utf-8").replace("- CFG-AC2 (CFG-B2): the tool answers again\n", "")
    _write(work, SPEC_A, text)


def _thirty_one_lines(work: Path) -> None:
    _append(SPEC_A, *[f"prose {i}" for i in range(31)])(work)


def _spec_added(work: Path) -> None:
    _write(work, "docs/specs/new.spec.md", "# New\n")


def _spec_removed(work: Path) -> None:
    (work / SPEC_A).unlink()


@pytest.mark.parametrize("edit,limit_word,number", [
    (_three_spec_files, "spec files", "3"),
    (_third_behaviour, "behaviour ids", "3"),
    (_fourth_criterion, "criterion ids", "4"),
    (_id_removed, "CFG-AC2", ""),
    (_thirty_one_lines, "spec lines", "31"),
], ids=["third-spec-file", "third-behaviour", "fourth-criterion", "removed-id", "31-lines"])
def test_ac3_a_spec_edit_over_a_limit_is_sent_to_triage(tmp_path: Path, edit: Callable[[Path], None], limit_word: str,
                                                        number: str) -> None:
    base = _repo(tmp_path, specs=(SPEC_A, SPEC_B, SPEC_C))
    failed = _failed(_measure(tmp_path, base, edit))
    assert failed, "the measure passed"
    assert all("UPSTREAM triage" in f.fix for f in failed)
    text = " | ".join(f.message for f in failed)
    assert (limit_word in text) if not number else (f"{number} {limit_word}" in text and "over" in text), text


def test_ac3_the_messages_name_the_number_measured_and_the_limit(tmp_path: Path) -> None:
    (tmp_path / "a").mkdir()
    base = _repo(tmp_path / "a", specs=(SPEC_A, SPEC_B, SPEC_C))
    text = " | ".join(f.message for f in _failed(_measure(tmp_path / "a", base, _three_spec_files)))
    assert f"3 spec files changed, over {fmt.QUICK_MAX['spec_files']}" in text
    (tmp_path / "b").mkdir()
    base2 = _repo(tmp_path / "b", specs=(SPEC_A,))
    text = " | ".join(f.message for f in _failed(_measure(tmp_path / "b", base2, _thirty_one_lines)))
    assert f"31 spec lines changed, over {fmt.QUICK_MAX['spec_lines']}" in text


def test_ac3_an_earlier_layout_criterion_line_counts_as_a_criterion_id(tmp_path: Path) -> None:
    base = _repo(tmp_path, specs=(SPEC_OLD,))
    failed = _failed(_measure(tmp_path, base, _fourth_criterion_old_layout))
    assert "4 criterion ids" in " | ".join(f.message for f in failed)


def test_ac3_a_spec_file_added_or_removed_is_sent_to_triage(tmp_path: Path) -> None:
    (tmp_path / "a").mkdir()
    base = _repo(tmp_path / "a")
    added = _failed(_measure(tmp_path / "a", base, _spec_added))
    assert added and all("UPSTREAM triage" in f.fix for f in added)
    (tmp_path / "b").mkdir()
    base = _repo(tmp_path / "b")
    removed = _failed(_measure(tmp_path / "b", base, _spec_removed))
    assert removed and all("UPSTREAM triage" in f.fix for f in removed)


def test_ac3_an_edited_spec_the_note_does_not_name_is_sent_to_triage(tmp_path: Path) -> None:
    base = _repo(tmp_path, specs=(SPEC_A,))
    failed = _failed(_measure(tmp_path, base, _append(SPEC_B, "prose")))
    assert failed and SPEC_B in {f.place for f in failed} and "UPSTREAM triage" in failed[0].fix


def test_ac3_a_changed_decision_record_is_sent_to_triage(tmp_path: Path) -> None:
    base = _repo(tmp_path)
    failed = _failed(_measure(tmp_path, base, _append(ADR, "more")))
    assert failed and ADR in {f.place for f in failed} and "UPSTREAM triage" in failed[0].fix


def test_ac3_a_scenario_line_changed_under_an_unchanged_heading_counts_only_toward_the_lines(tmp_path: Path) -> None:
    base = _repo(tmp_path)
    found = _measure(tmp_path, base, _replace(SPEC_A, "- the tool answers\n", "- the tool answers twice\n"))
    assert [f.status for f in found] == ["pass"], [f.message for f in found]


# -- AC 4: today's limits stay ------------------------------------------------------------------------------


def test_ac4_a_code_file_the_note_does_not_name_still_fails(tmp_path: Path) -> None:
    base = _repo(tmp_path, files=(CODE_A,))
    failed = _failed(_measure(tmp_path, base, _all(_grow(CODE_A, 1), _grow(CODE_B, 1))))
    assert CODE_B in {f.place for f in failed} and "UPSTREAM triage" in failed[0].fix


def test_ac4_three_code_files_still_fail(tmp_path: Path) -> None:
    base = _repo(tmp_path, files=(CODE_A, CODE_B, CODE_C))
    failed = _failed(_measure(tmp_path, base, _all(_grow(CODE_A, 1), _grow(CODE_B, 1), _grow(CODE_C, 1))))
    assert f"3 code files changed, over {fmt.QUICK_MAX['code_files']}" in " | ".join(f.message for f in failed)


def test_ac4_over_two_hundred_changed_lines_still_fail(tmp_path: Path) -> None:
    base = _repo(tmp_path)
    failed = _failed(_measure(tmp_path, base, _grow(CODE_A, 201)))
    assert f"201 changed lines, over {fmt.QUICK_MAX['lines']}" in " | ".join(f.message for f in failed)


def test_ac4_spec_lines_are_not_counted_in_the_two_hundred(tmp_path: Path) -> None:
    base = _repo(tmp_path)
    found = _measure(tmp_path, base, _all(_grow(CODE_A, 190), _append(SPEC_A, *[f"prose {i}" for i in range(25)])))
    assert [f.status for f in found] == ["pass"], [f.message for f in found]


# -- AC 6, AC 7: bookkeeping files --------------------------------------------------------------------------

DECLARED = {"schema_version": 1, "regenerations": [], "bookkeeping": BOOK}


def _bump(*paths: str) -> Callable[[Path], None]:
    return _all(*[_replace(p, "x = 1", "x = 2") for p in paths])


def test_ac6_rgn_ac17_a_listed_file_is_neither_a_code_file_nor_one_the_note_does_not_name(tmp_path: Path) -> None:
    base = _repo(tmp_path, files=(CODE_A,), declaration=DECLARED)
    found = _measure(tmp_path, base, _all(_grow(CODE_A, 1), _bump(BOOK[0])))
    assert [f.status for f in found] == ["pass"], [f.message for f in found]


@pytest.mark.parametrize("declaration", [None, {"schema_version": 1, "regenerations": []},
                                         {"schema_version": 1, "regenerations": [], "bookkeeping": "pkg"}],
                         ids=["no-file", "no-list", "unusable-list"])
def test_ac6_rgn_ac17_with_no_usable_list_every_path_counts(tmp_path: Path, declaration: Any) -> None:
    base = _repo(tmp_path, files=(CODE_A,), declaration=declaration)
    failed = _failed(_measure(tmp_path, base, _all(_grow(CODE_A, 1), _bump(BOOK[0]))))
    assert BOOK[0] in {f.place for f in failed}


def test_ac6_a_listed_path_that_no_run_changed_changes_nothing(tmp_path: Path) -> None:
    declared = {**DECLARED, "bookkeeping": [*BOOK, "gone/never.json"]}
    base = _repo(tmp_path, files=(CODE_A,), declaration=declared)
    found = _measure(tmp_path, base, _grow(CODE_A, 1))
    assert [f.status for f in found] == ["pass"], [f.message for f in found]


def test_ac7_rgn_ac18_two_code_files_and_five_bookkeeping_files_pass(tmp_path: Path) -> None:
    base = _repo(tmp_path, declaration=DECLARED)
    found = _measure(tmp_path, base, _all(_grow(CODE_A, 1), _grow(CODE_B, 1), _bump(*BOOK)))
    assert [f.status for f in found] == ["pass"], [f.message for f in found]


def test_ac7_rgn_ac18_a_sixth_undeclared_file_fails(tmp_path: Path) -> None:
    base = _repo(tmp_path, declaration=DECLARED)
    failed = _failed(_measure(tmp_path, base, _all(_grow(CODE_A, 1), _grow(CODE_B, 1), _bump(*BOOK, "pkg/f.json"))))
    assert "pkg/f.json" in {f.place for f in failed} and "UPSTREAM triage" in failed[0].fix


def _merged_run(work: Path, run_edit: Callable[[Path], None]) -> tuple[str, Any]:
    """SBS-AC7 (AC 7): the base branch `main` changes a spec, a decision record and 3 code files (over 200 lines in all)
    that the run does not touch; the run makes its own edit and merges `main`. Returns the base and the git facts."""
    base = _repo(work)
    _git(work, "branch", "-M", "main")
    _git(work, "checkout", "-q", "-b", "run")
    _git(work, "checkout", "-q", "main")
    for new in ("src/tool/x1.py", "src/tool/x2.py"):
        _write(work, new, "x = 1\n")
    _all(_append(SPEC_A, "base branch prose"), _append(ADR, "base branch words"), _grow(CODE_C, 100),
         _grow("src/tool/x1.py", 100), _grow("src/tool/x2.py", 100))(work)
    _git(work, "add", "-A")
    _git(work, "commit", "-q", "-m", "main moves")
    _git(work, "checkout", "-q", "run")
    run_edit(work)
    _git(work, "add", "-A")
    _git(work, "commit", "-q", "-m", "run change")
    _git(work, "merge", "-q", "--no-ff", "-m", "merge main", "main")
    return base, git_facts(work, base, "main")


def _merged_ctx(work: Path, facts: Any) -> CheckContext:
    return CheckContext(unit="code", workdir=work, request={}, artifacts={"triage": {"triage_note": "triage_note.md"}},
                        values={"triage": {"route": "quick", "gaps": "none"}}, git=facts, allow=SPEC.allow_commands,
                        out_dir=work.parent / f"{work.name}.out", deadline_at=time.monotonic() + 60)


def test_sbs_ac7_the_lane_counts_nothing_that_only_the_base_branch_changed(tmp_path: Path) -> None:
    base, facts = _merged_run(tmp_path, _grow(CODE_A, 3))
    assert facts.own_base and facts.own_base != base
    assert set(facts.changed_paths) == {CODE_A}
    found = checks._lane(_merged_ctx(tmp_path, facts), "ts-code-lane")
    assert [f.status for f in found] == ["pass"], [(f.place, f.message) for f in found]


def test_sbs_ac7_the_lane_still_fails_a_run_over_its_limit_after_a_merge(tmp_path: Path) -> None:
    _, facts = _merged_run(tmp_path, _grow(CODE_A, 201))
    failed = _failed(checks._lane(_merged_ctx(tmp_path, facts), "ts-code-lane"))
    assert f"201 changed lines, over {fmt.QUICK_MAX['lines']}" in " | ".join(f.message for f in failed)


def test_ac7_rgn_ac18_bookkeeping_lines_still_count_toward_the_two_hundred(tmp_path: Path) -> None:
    base = _repo(tmp_path, declaration=DECLARED)
    failed = _failed(_measure(tmp_path, base, _all(_grow(CODE_A, 1), _grow(BOOK[0], 201))))
    assert f"over {fmt.QUICK_MAX['lines']}" in " | ".join(f.message for f in failed)
