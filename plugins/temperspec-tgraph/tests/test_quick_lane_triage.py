"""The triage check and the note's quick lane: gap rows of a small spec edit, the `Specs:` line, the limits held in
`QUICK_MAX` and the declared bookkeeping files left out of the file count (ts-tri-route; task criteria AC 1, AC 2,
AC 4, AC 5, AC 6)."""

from __future__ import annotations

import importlib
import json
import time
from pathlib import Path
from typing import Any

import pytest

from tempergraph.package.loader import load_package
from tempergraph.run.checks import CheckContext, GitFacts, run_check

ROOT = Path(__file__).resolve().parents[1]
SPEC = load_package(ROOT).spec
fmt = importlib.import_module("tgwf_temperspec.specfmt")

SPEC_A = "docs/specs/config-file.spec.md"
SPEC_B = "docs/specs/exit-codes.spec.md"
SPEC_C = "docs/specs/messages.spec.md"

HEAD = """# Triage: T-1

## Task

Summary.

## Acceptance criteria

{criteria}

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

{gaps}

## Route

- Deliver: code
- Route: quick

## Change

{change}
"""


def _change(specs: str | None = f"`{SPEC_A}` (CFG-B1, CFG-AC1)", files: str = "`src/a.py`") -> str:
    lines = [] if specs is None else [f"- Specs: {specs}"]
    return "\n".join(lines + [f"- Files: {files}", "- Tests: `tests/test_a.py`", "- Verify: `git --version`"])


def _note(gaps: str = f"- G1 spec update: wording. `{SPEC_A}` states it. Findable", change: str | None = None,
          criteria: str = "1. One\n2. Two") -> str:
    return HEAD.format(criteria=criteria, gaps=gaps, change=change if change is not None else _change())


def _run(tmp_path: Path, text: str, *, specs: tuple[str, ...] = (SPEC_A,), visit: int = 1,
         declaration: dict[str, Any] | None = None, gaps_value: str = "some") -> Any:
    (tmp_path / "triage_note.md").write_text(text, encoding="utf-8")
    for spec in specs:
        (tmp_path / spec).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / spec).write_text("# S\n", encoding="utf-8")
    if declaration is not None:
        (tmp_path / "tempergraph.regenerations.json").write_text(json.dumps(declaration), encoding="utf-8")
    ctx = CheckContext(unit="triage", workdir=tmp_path, request={}, artifacts={"triage": {"triage_note": "triage_note.md"}},
                       values={"triage": {"route": "quick", "gaps": gaps_value}}, git=GitFacts(),
                       allow=SPEC.allow_commands, out_dir=tmp_path.parent / f"{tmp_path.name}.out",
                       deadline_at=time.monotonic() + 60)
    ctx.visit = visit
    res, _ = run_check(SPEC.units["triage"].gate, ctx)
    return res


def _route(res: Any) -> list[Any]:
    return [f for f in res.findings if f.criterion == "ts-tri-route"]


def _fails(res: Any) -> str:
    return " | ".join(f.message for f in _route(res) if f.status == "fail")


def _passes(res: Any) -> bool:
    return bool(_route(res)) and all(f.status == "pass" for f in _route(res))


# -- AC 1 ----------------------------------------------------------------------------------------------


def test_ac_1_a_quick_note_with_findable_spec_gaps_passes_and_stays_quick(tmp_path: Path) -> None:
    gaps = (f"- G1 spec update: wording. `{SPEC_A}` states it. Findable\n"
            f"- G2 existing behaviour: exit code. `{SPEC_A}` holds it in the code. Findable")
    res = _run(tmp_path, _note(gaps=gaps, change=_change(f"`{SPEC_A}` (CFG-B1, CFG-AC1)")))
    assert _passes(res), _fails(res)
    assert fmt.parse_triage(_note(gaps=gaps)).route == "quick"


@pytest.mark.parametrize("kind", ["spec gap", "decision needed", "research needed"])
def test_ac_1_a_gap_row_of_another_kind_fails(kind: str, tmp_path: Path) -> None:
    res = _run(tmp_path, _note(gaps=f"- G1 {kind}: wording. `{SPEC_A}` states it. Findable"))
    assert "G1" in _fails(res) and kind in _fails(res)


def test_ac_1_a_row_sorted_owner_decision_fails(tmp_path: Path) -> None:
    gaps = f"- G1 spec update: wording. `{SPEC_A}` states it. Owner decision"
    assert "G1" in _fails(_run(tmp_path, _note(gaps=gaps))) and "Owner decision" in _fails(_run(tmp_path, _note(gaps=gaps)))


def test_ac_1_a_gap_whose_owner_spec_is_not_a_file_fails(tmp_path: Path) -> None:
    res = _run(tmp_path, _note(), specs=())
    assert SPEC_A in _fails(res)


# -- AC 2 ----------------------------------------------------------------------------------------------


@pytest.mark.parametrize("specs", ["None", f"`{SPEC_A}` (CFG-B1, CFG-AC1)",
                                   f"`{SPEC_A}` (CFG-B1, CFG-AC1), `{SPEC_B}` (EXC-B1, EXC-AC1, EXC-AC2)"])
def test_ac_2_a_specs_line_inside_the_limits_passes(specs: str, tmp_path: Path) -> None:
    gaps = (f"- G1 spec update: wording. `{SPEC_A}` states it. Findable" if specs != "None" else "None")
    res = _run(tmp_path, _note(gaps=gaps, change=_change(specs)), specs=(SPEC_A, SPEC_B),
               gaps_value="some" if specs != "None" else "none")
    assert _passes(res), _fails(res)


def test_ac_2_three_spec_files_fail_and_the_message_names_the_limit(tmp_path: Path) -> None:
    specs = f"`{SPEC_A}` (CFG-B1), `{SPEC_B}` (EXC-B1), `{SPEC_C}` (MSG-B1)"
    msg = _fails(_run(tmp_path, _note(change=_change(specs)), specs=(SPEC_A, SPEC_B, SPEC_C)))
    assert f"3 spec files, over {fmt.QUICK_MAX['spec_files']}" in msg


def test_ac_2_three_behaviour_ids_fail(tmp_path: Path) -> None:
    specs = f"`{SPEC_A}` (CFG-B1, CFG-B2, CFG-B3)"
    msg = _fails(_run(tmp_path, _note(change=_change(specs))))
    assert f"3 behaviour ids, over {fmt.QUICK_MAX['behaviours']}" in msg


def test_ac_2_four_criterion_ids_fail(tmp_path: Path) -> None:
    specs = f"`{SPEC_A}` (CFG-B1, CFG-AC1, CFG-AC2, CFG-AC3, CFG-AC4)"
    msg = _fails(_run(tmp_path, _note(change=_change(specs))))
    assert f"4 criterion ids, over {fmt.QUICK_MAX['criterion_ids']}" in msg


def test_ac_2_an_id_to_remove_fails(tmp_path: Path) -> None:
    specs = f"`{SPEC_A}` (CFG-B1, `remove CFG-B2`)"
    assert "remove" in _fails(_run(tmp_path, _note(change=_change(specs))))


def test_ac_2_a_specs_line_that_leaves_out_the_owner_spec_fails(tmp_path: Path) -> None:
    gaps = f"- G1 spec update: wording. `{SPEC_B}` states it. Findable"
    res = _run(tmp_path, _note(gaps=gaps), specs=(SPEC_A, SPEC_B))
    assert SPEC_B in _fails(res)


def test_ac_2_specs_none_beside_a_gap_row_fails(tmp_path: Path) -> None:
    assert "None" in _fails(_run(tmp_path, _note(change=_change("None"))))


def test_ac_2_a_note_with_no_specs_line_reads_as_none() -> None:
    note = fmt.parse_triage(_note(gaps="None", change=_change(None)))
    assert note.change_specs == [] and note.change_specs_none
    assert fmt.quick_problems(note) == []


# -- AC 4 ----------------------------------------------------------------------------------------------


def test_ac_4_a_quick_note_on_a_second_visit_still_fails(tmp_path: Path) -> None:
    assert "never `quick` again" in _fails(_run(tmp_path, _note(), visit=2))


def test_ac_4_three_code_files_still_fail(tmp_path: Path) -> None:
    msg = _fails(_run(tmp_path, _note(change=_change(files="`src/a.py`, `src/b.py`, `src/c.py`"))))
    assert f"3 code files, over {fmt.QUICK_MAX['code_files']}" in msg


def test_ac_4_four_numbered_criteria_still_fail(tmp_path: Path) -> None:
    msg = _fails(_run(tmp_path, _note(criteria="1. a\n2. b\n3. c\n4. d")))
    assert f"4 acceptance criteria, over {fmt.QUICK_MAX['criteria']}" in msg


# -- AC 5 ----------------------------------------------------------------------------------------------


def test_ac_5_every_limit_is_a_key_of_quick_max_and_the_messages_follow_it(monkeypatch: pytest.MonkeyPatch,
                                                                        tmp_path: Path) -> None:
    assert {"criteria", "code_files", "lines", "spec_files", "behaviours", "criterion_ids", "spec_lines"} <= set(
        fmt.QUICK_MAX)
    assert [fmt.QUICK_MAX[k] for k in ("spec_files", "behaviours", "criterion_ids", "spec_lines")] == [2, 2, 3, 30]
    monkeypatch.setitem(fmt.QUICK_MAX, "spec_files", 1)
    specs = f"`{SPEC_A}` (CFG-B1), `{SPEC_B}` (EXC-B1)"
    msg = _fails(_run(tmp_path, _note(change=_change(specs)), specs=(SPEC_A, SPEC_B)))
    assert "2 spec files, over 1" in msg


# -- AC 6 ----------------------------------------------------------------------------------------------

BOOK = ["VERSION", "pkg/plugin.json", "pkg/CHANGELOG.md", "marketplace/", "docs/stamp.txt"]


def _files(*names: str) -> str:
    return ", ".join(f"`{n}`" for n in names)


def test_ac_6_declared_bookkeeping_paths_are_not_counted_under_files(tmp_path: Path) -> None:
    files = _files("src/a.py", "src/b.py", "VERSION", "pkg/plugin.json", "pkg/CHANGELOG.md", "marketplace/m.json",
                   "docs/stamp.txt")
    decl = {"schema_version": 1, "regenerations": [], "bookkeeping": BOOK}
    assert _passes(_run(tmp_path, _note(change=_change(files=files)), declaration=decl))


def test_ac_6_a_sixth_undeclared_path_fails(tmp_path: Path) -> None:
    files = _files("src/a.py", "src/b.py", "VERSION", "pkg/plugin.json", "pkg/CHANGELOG.md", "marketplace/m.json",
                   "docs/stamp.txt", "src/c.py")
    decl = {"schema_version": 1, "regenerations": [], "bookkeeping": BOOK}
    assert "3 code files, over" in _fails(_run(tmp_path, _note(change=_change(files=files)), declaration=decl))


def test_ac_6_with_no_list_every_path_counts(tmp_path: Path) -> None:
    files = _files("src/a.py", "src/b.py", "VERSION")
    assert "3 code files, over" in _fails(_run(tmp_path, _note(change=_change(files=files))))


def test_ac_6_an_unusable_list_is_read_as_no_list(tmp_path: Path) -> None:
    files = _files("src/a.py", "src/b.py", "VERSION")
    decl = {"schema_version": 1, "regenerations": [], "bookkeeping": "VERSION"}
    assert "3 code files, over" in _fails(_run(tmp_path, _note(change=_change(files=files)), declaration=decl))
