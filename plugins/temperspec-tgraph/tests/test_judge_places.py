"""The places the code judge grades from: the files of rows, the tests and the related specs that name touched code, each
with a name, a path and lines, the budget of each kind, who reads each place and the document with the full list
(judge-places JPL-B1, JPL-B2, JPL-B3). The file runs the package's code check on scratch workspaces built from the
recorded `1-done` case and reads the evidence the judge is given."""

from __future__ import annotations

import re
import shutil
import subprocess
import time
from pathlib import Path
from typing import Any

from tempergraph.package.loader import load_package
from tempergraph.run.checks import CheckContext, GitFacts, run_check

ROOT = Path(__file__).resolve().parents[1]
SPEC = load_package(ROOT).spec
CODE_CASE = ROOT / "evals" / "checks" / "code" / "must-pass" / "1-done"
QUICK_CASE = ROOT / "evals" / "checks" / "code" / "must-pass" / "3-quick"
OWNER = {key: unit for unit in SPEC.order for key in (SPEC.units[unit].step.produces if SPEC.units[unit].step else {})}
MAIN = "docs/specs/main.spec.md"
DOCUMENT = ".tempergraph/places/code.md"
READERS = 20
PLACE = re.compile(r"^- (\S+): (\S+) lines? ([\d, -]+); for (the judge|a reader|nobody)(.*)$")
HEADER = re.compile(r"^Places, (related specs|files of rows|tests)")


def _spec(prefix: str, body: str = "It does a thing.", extra: str = "") -> str:
    return (f"# Thing {prefix}\n\n## Purpose\n\nWhat it is for.\n\n## Behaviours\n\n### {prefix}-B1 First\n\n"
            f"WHEN a call arrives THE service SHALL answer. {body}\n\n- GIVEN a call WHEN it arrives THEN it is answered\n\n"
            f"{extra}## Acceptance criteria\n\n- {prefix}-AC1 ({prefix}-B1): A call is answered\n")


def _more(prefix: str, count: int, path: str) -> str:
    return "".join(f"### {prefix}-B{n} Part {n}\n\nWHEN call {n} arrives THE service SHALL read `{path}`.\n\n"
                   f"- GIVEN a call WHEN it arrives THEN it is answered\n\n" for n in range(2, count + 2))


def _write(root: Path, files: dict[str, str]) -> None:
    for rel, text in files.items():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text(text, encoding="utf-8")


def _test_file(label: str, ids: str) -> str:
    return f'"""{label}"""\n\n\ndef test_case_{label}():  # {ids}\n    assert True\n'


def _plan_text(rows: list[tuple[str, str, str]]) -> str:
    """A completed plan with one phase; `rows` are (kind, file, proves)."""
    body = "\n".join(f"| 1.{i} | {kind} | R1 | `{file}` | {proves} | The change | ✓ 2026-11-21 |"
                     for i, (kind, file, proves) in enumerate(rows, 1))
    return ("---\ntask: STANDIN-1\ncomplexity: complex\nstatus: completed\nspecs: []\n---\n\n# Plan: places\n\n"
            "## 0. Hand-off\n\n- Triage note: `triage_note.md`\n\n## 1. Requirements\n\n"
            "| Req | Criteria | Statement | Spec ids |\n|---|---|---|---|\n| R1 | AC 1 | One line | |\n\n"
            "## 2. Phases\n\n### Phase 1: All\n\nGoal: all is in place.\nWeight: light\n\n"
            "| Row | Kind | Req | File | Proves | Change | Completed |\n|---|---|---|---|---|---|---|\n"
            f"{body}\n\n## 3. Verification\n\n- `git --version`\n\n| Criterion | Test | Command |\n|---|---|---|\n"
            "| AC 1 | `tests/test_config.py` | `git --version` |\n\n## 4. Docs to update\n\n- None\n")


def _context(work: Path, out: Path, paths: tuple[str, ...], git: GitFacts | None = None,
             values: dict[str, Any] | None = None, artifacts: dict[str, Any] | None = None) -> CheckContext:
    arts = artifacts if artifacts is not None else {
        OWNER[p.stem]: {p.stem: p.name} for p in work.glob("*.md") if p.stem in OWNER}
    return CheckContext(unit="code", workdir=work, request={}, artifacts=arts,
                        values=values or {"triage": {"route": "plan"}}, git=git or GitFacts(changed_paths=paths),
                        allow=SPEC.allow_commands, out_dir=out, deadline_at=time.monotonic() + 120)


def _check(tmp: Path, rows: list[tuple[str, str, str]], files: dict[str, str], paths: tuple[str, ...]) -> Any:
    work = tmp / "w"
    shutil.copytree(CODE_CASE, work)
    _write(work, files)
    (work / "phases.md").write_text(_plan_text(rows), encoding="utf-8")
    return run_check(SPEC.units["code"].gate, _context(work, tmp / "out", paths))[0]


def _places(evidence: str) -> dict[str, dict[str, str]]:
    """Place name -> its kind, path, lines, mark and the rest of its line; the order of the dict is the evidence's."""
    out: dict[str, dict[str, str]] = {}
    kind = ""
    for line in evidence.splitlines():
        head = HEADER.match(line)
        if head:
            kind = head.group(1)
        m = PLACE.match(line)
        if m and kind:
            out[m.group(1)] = {"kind": kind, "path": m.group(2), "lines": m.group(3), "mark": m.group(4),
                               "rest": m.group(5)}
    return out


def _of(places: dict[str, dict[str, str]], kind: str) -> list[str]:
    return [n for n, p in places.items() if p["kind"] == kind]


def test_jpl_ac1_a_place_of_each_kind_with_name_path_and_lines_in_the_stated_order(tmp_path: Path) -> None:
    # JPL-AC1, AC 3: 14 rows (a removal, two rows naming one file), 9 criterion tests (one test with two criteria) and
    # 12 related specs of which 6 name a changed file
    rows = [("test", f"tests/test_t0{i}.py", f"AC {1 if i < 2 else i}") for i in range(8)]
    rows += [("test", "tests/test_t08.py", "AC 8"), ("test", "tests/test_t08.py", "AC 9"),
             ("code", "src/tool/a.py", ""), ("code", "src/tool/a.py", ""), ("code", "src/tool/b.py", ""),
             ("remove", "src/tool/gone.py", "")]
    assert len(rows) == 14
    files = {f"tests/test_t0{i}.py": _test_file(f"0{i}", f"AC {1 if i < 2 else i}") for i in range(8)}
    files["tests/test_t08.py"] = _test_file("08", "AC 8 AC 9")
    files["src/tool/a.py"] = "def a_one():\n    return 1\n\n\ndef a_two():\n    return 2\n"
    files["src/tool/b.py"] = "def b_one():\n    return 1\n"
    naming = {0: 1, 1: 3, 2: 2, 3: 1, 4: 1, 5: 1}
    for i in range(12):
        body = "It reads `src/tool/a.py`." if i in naming else "It does a thing."
        files[f"docs/specs/rel{i:02d}.spec.md"] = _spec(f"P{i:02d}", body, _more(f"P{i:02d}", naming.get(i, 1) - 1,
                                                                                 "src/tool/a.py") if i in naming else "")
    files[MAIN] = _spec("MAIN", "It rests on " + " ".join(f"(P{i:02d}-B1)" for i in range(12)) + ".")
    paths = ("src/tool/a.py", "src/tool/b.py", "src/tool/gone.py", *(f"tests/test_t0{i}.py" for i in range(9)), MAIN)
    res = _check(tmp_path, rows, files, paths)
    got = _places(res.evidence)
    specs, rows_, tests = _of(got, "related specs"), _of(got, "files of rows"), _of(got, "tests")
    assert len(specs) == 6 and rows_ == ["file-a-py", "file-b-py"] and len(tests) == 9, res.evidence
    # the kinds stand in the order related specs, files of rows, tests
    assert list(got) == specs + rows_ + tests
    # related specs: the spec with the most behaviours that name a touched file first
    assert specs[:2] == ["spec-rel01", "spec-rel02"]
    assert {got[n]["path"] for n in specs} == {f"docs/specs/rel{i:02d}.spec.md" for i in naming}
    assert all(re.match(r"\d+(-\d+)?(, \d+(-\d+)?)*$", got[n]["lines"]) for n in specs)
    assert not any(f"rel{i:02d}" in p["path"] for i in range(6, 12) for p in got.values())
    # a file of a row: its path and the lines the change touched; the removal row is no place, one place for a file
    assert got["file-a-py"]["path"] == "src/tool/a.py" and got["file-a-py"]["lines"] == "1-6"
    assert not any("gone" in p["path"] for p in got.values())
    # tests: the only proof of a criterion first, then the rest in the order of the `Criterion tests` line
    assert tests == [f"test-case-0{i}" for i in (2, 3, 4, 5, 6, 7, 8, 0, 1)]
    assert got["test-case-08"]["path"] == "tests/test_t08.py" and got["test-case-08"]["lines"] == "4-5"
    assert got["test-case-02"]["lines"] == "4-5"
    # every name is unique and at most 40 characters
    assert all(len(n) <= 40 for n in got)
    # the last line of the evidence is still the `Criterion tests:` line
    assert res.evidence.splitlines()[-1].startswith("Criterion tests: ")


def test_jpl_ac1_the_quick_lanes_places_come_from_the_notes_files_line(tmp_path: Path) -> None:
    # JPL-AC1
    work = tmp_path / "w"
    shutil.copytree(QUICK_CASE, work)
    note = (work / "triage_note.md").read_text(encoding="utf-8")
    (work / "triage_note.md").write_text(note.replace("- Files: `src/tool/config.py`",
                                                      "- Files: `src/tool/config.py`, `src/tool/extra.py`"),
                                         encoding="utf-8")
    _write(work, {"src/tool/config.py": "def load():\n    return 1\n", "src/tool/extra.py": "X = 1\n"})
    ctx = _context(work, tmp_path / "out", ("src/tool/config.py", "src/tool/extra.py", "tests/test_config.py"),
                   values={"triage": {"route": "quick", "gaps": "none"}},
                   artifacts={"triage": {"triage_note": "triage_note.md"}, "code": {"code_report": "code_report.md"}})
    got = _places(run_check(SPEC.units["code"].gate, ctx)[0].evidence)
    assert _of(got, "files of rows") == ["file-config-py", "file-extra-py"], got


def test_jpl_ac1_a_change_with_no_place_says_so(tmp_path: Path) -> None:
    # JPL-AC1: no file a row names, no test under `Criterion tests`, no related spec that names touched code
    res = _check(tmp_path, [("remove", "src/tool/gone.py", "")], {}, ("src/tool/gone.py",))
    assert "Places: none, the change has no place" in res.evidence, res.evidence
    assert not _places(res.evidence)
    assert DOCUMENT not in res.evidence
    assert not (tmp_path / "w" / DOCUMENT).exists()


def test_jpl_ac10_the_places_document_keeps_the_whole_statement_the_evidence_cuts(tmp_path: Path) -> None:
    # JPL-AC10, AC 4: P00 has 151 behaviours that name `src/tool/a.py`, so its statement is over 4,000 characters and the
    # evidence gives a count of names; the document keeps the names and the statement line of each related spec
    files = {"src/tool/a.py": "def a_one():\n    return 1\n",
             "docs/specs/rel00.spec.md": _spec("P00", "It reads `src/tool/a.py`.", _more("P00", 150, "src/tool/a.py")),
             "docs/specs/rel01.spec.md": _spec("P01", "It reads `src/tool/a.py`."),
             "docs/specs/rel02.spec.md": _spec("P02"),
             MAIN: _spec("MAIN", "It rests on (P00-B1) (P01-B1) (P02-B1).")}
    res = _check(tmp_path, [("code", "src/tool/a.py", "")], files, ("src/tool/a.py", MAIN))
    statements = {m.group(1): m.group(2) for m in re.finditer(r"^Statement of (\S+): (.*)$", res.evidence, re.M)}
    assert sorted(statements) == [f"docs/specs/rel0{i}.spec.md" for i in range(3)], res.evidence
    cut = statements["docs/specs/rel00.spec.md"]
    ids = [f"P00-B{n}" for n in range(1, 152)]
    assert all(bid in cut for bid in ids) and re.search(r"\d+ names", cut) and "src/tool/a.py" not in cut, cut[-200:]
    text = (tmp_path / "w" / DOCUMENT).read_text(encoding="utf-8")
    compare = next(ln for ln in text.splitlines() if ln.startswith("  - compare: P00-B1 "))
    assert all(bid in compare for bid in ids) and compare.count("src/tool/a.py") == 151, compare[-200:]
    section = text.split("## Statements of the related specs", 1)[1]
    for path in statements:
        assert f"- Statement of {path}: " in section, section[:400]
    assert "names none" in section
    # a change with no place writes no places document
    bare = _check(tmp_path / "bare", [("remove", "src/tool/gone.py", "")], {}, ("src/tool/gone.py",))
    assert "Places: none, the change has no place" in bare.evidence, bare.evidence
    assert not (tmp_path / "bare" / "w" / DOCUMENT).exists()


def _repo_check(tmp: Path, total: int | None, files: dict[str, str] | None = None,
                more_paths: tuple[str, ...] = ()) -> tuple[Any, Path]:
    """The check on a git repository whose change adds `total` changed source lines (2 of them in `config.py`, the
    rest in a new `big.py`); `None` gives a workspace with no base commit. `files` are written before the base commit
    and `more_paths` join the changed paths."""
    work = tmp / "w"
    shutil.copytree(CODE_CASE, work)
    _write(work, files or {})
    rows = [("code", "src/tool/config.py", ""), ("code", "src/tool/big.py", "")]
    (work / "phases.md").write_text(_plan_text(rows), encoding="utf-8")
    config = work / "src/tool/config.py"
    paths = ("src/tool/config.py", "src/tool/big.py", "tests/test_config.py", *more_paths)
    git: GitFacts | None = None
    if total is not None:
        run = {"cwd": work, "check": True, "capture_output": True}
        subprocess.run(["git", "init", "-q", "-b", "main"], **run)  # type: ignore[call-overload]
        subprocess.run(["git", "add", "-A"], **run)  # type: ignore[call-overload]
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-q", "-m", "b"],
                       **run)  # type: ignore[call-overload]
        base = subprocess.run(["git", "rev-parse", "HEAD"], text=True, **run).stdout.strip()  # type: ignore[call-overload]
        config.write_text(config.read_text(encoding="utf-8") + "# one\n# two\n", encoding="utf-8")
        (work / "src/tool/big.py").write_text("".join(f"V{n} = {n}\n" for n in range(total - 2)), encoding="utf-8")
        subprocess.run(["git", "add", "-A"], **run)  # type: ignore[call-overload]
        git = GitFacts(base=base, own_base=base, changed_paths=paths)
    else:
        (work / "src/tool/big.py").write_text("V = 1\n", encoding="utf-8")
    arts = {OWNER[p.stem]: {p.stem: p.name} for p in work.glob("*.md") if p.stem in OWNER}
    return run_check(SPEC.units["code"].gate, _context(work, tmp / "out", paths, git, artifacts=arts))[0], work


def _budget(evidence: str) -> tuple[int, str]:
    m = re.search(r"^Places budget: (\d+) places of each kind \((.*)\)$", evidence, re.M)
    assert m, evidence
    return int(m.group(1)), m.group(2)


def test_jpl_ac2_the_budget_is_one_place_per_100_changed_source_lines_within_a_floor_and_a_ceiling(
        tmp_path: Path) -> None:
    # JPL-AC2: 620 lines give 7, raised to the floor 8; 2,100 give 21; 5,000 give 50, cut to the ceiling 30
    for total, budget, give in ((620, 8, "give 7"), (2100, 21, "give 21"), (5000, 30, "give 50")):
        res, work = _repo_check(tmp_path / str(total), total)
        number, why = _budget(res.evidence)
        assert number == budget, res.evidence
        assert f"{total} changed source lines {give}" in why and "floor 8" in why and "ceiling 30" in why, why
        assert DOCUMENT in res.evidence and (work / DOCUMENT).is_file()
        got = _places(res.evidence)
        # the file with the most changed lines comes first
        assert _of(got, "files of rows") == ["file-big-py", "file-config-py"], res.evidence
    assert "raised to the floor 8" in _budget(_repo_check(tmp_path / "again", 620)[0].evidence)[1]


def test_jpl_ac2_with_no_base_commit_the_evidence_says_why_and_states_the_floor(tmp_path: Path) -> None:
    # JPL-AC2
    res, work = _repo_check(tmp_path, None)
    number, why = _budget(res.evidence)
    assert number == 8 and "not counted" in why and "floor" in why, why
    text = (work / DOCUMENT).read_text(encoding="utf-8")
    assert "file-big-py" in text and "src/tool/big.py" in text
    assert (work / ".tempergraph/places/.gitignore").is_file()


def test_jpl_ac3_the_first_20_places_over_the_budget_get_a_reader_the_others_nobody(tmp_path: Path) -> None:
    # JPL-AC3: 10 related specs that name touched code, 14 files of rows and 16 tests, a budget of 8 for each kind
    rows = [("code", f"src/tool/m{i:02d}.py", "") for i in range(14)]
    rows += [("test", f"tests/test_t{i:02d}.py", f"AC {i + 1}") for i in range(16)]
    files = {f"src/tool/m{i:02d}.py": f"def f{i:02d}():\n    return {i}\n" for i in range(14)}
    files.update({f"tests/test_t{i:02d}.py": _test_file(f"{i:02d}", f"AC {i + 1}") for i in range(16)})
    for i in range(10):
        files[f"docs/specs/rel{i:02d}.spec.md"] = _spec(f"P{i:02d}", "It reads `src/tool/m00.py`.")
    for i in range(10, 12):
        files[f"docs/specs/rel{i:02d}.spec.md"] = _spec(f"P{i:02d}")
    files[MAIN] = _spec("MAIN", "It rests on " + " ".join(f"(P{i:02d}-B1)" for i in range(12)) + ".")
    paths = (*(f"src/tool/m{i:02d}.py" for i in range(14)), *(f"tests/test_t{i:02d}.py" for i in range(16)), MAIN)
    res = _check(tmp_path, rows, files, paths)
    got = _places(res.evidence)
    specs, rows_, tests = _of(got, "related specs"), _of(got, "files of rows"), _of(got, "tests")
    assert (len(specs), len(rows_), len(tests)) == (10, 14, 16), res.evidence
    marks = {n: p["mark"] for n, p in got.items()}
    assert [marks[n] for n in specs] == ["a reader"] * 10
    assert [marks[n] for n in rows_] == ["the judge"] * 8 + ["a reader"] * 6
    assert [marks[n] for n in tests] == ["the judge"] * 8 + ["a reader"] * 4 + ["nobody"] * 4
    assert sum(1 for m in marks.values() if m == "a reader") == READERS
    for n in tests[12:]:
        assert "beyond the budget" in got[n]["rest"] and str(READERS) in got[n]["rest"], got[n]
    # a place for nobody has its reason in the judge's input; a place within the budget has none
    assert not got[tests[0]]["rest"].strip()


def test_jpl_ac3_a_related_spec_within_the_budget_that_finds_no_free_reader_is_marked_for_the_judge(
        tmp_path: Path) -> None:
    # JPL-AC3 (JPL-B3): 2,100 changed source lines give a budget of 21, 22 related specs name touched code and the readers
    # take 20: the 21st is within the budget, so it goes to the judge ("every other place"), the 22nd lies beyond it
    files = {f"docs/specs/rel{i:02d}.spec.md": _spec(f"P{i:02d}", "It reads `src/tool/big.py`.") for i in range(22)}
    files[MAIN] = _spec("MAIN", "It rests on " + " ".join(f"(P{i:02d}-B1)" for i in range(22)) + ".")
    res, _ = _repo_check(tmp_path, 2100, files, (MAIN,))
    assert _budget(res.evidence)[0] == 21, res.evidence
    got = _places(res.evidence)
    specs = _of(got, "related specs")
    assert len(specs) == 22, res.evidence
    marks = [got[n]["mark"] for n in specs]
    assert marks == ["a reader"] * 20 + ["the judge", "nobody"], marks
    assert not got[specs[20]]["rest"].strip(), got[specs[20]]
    assert "beyond the budget" in got[specs[21]]["rest"], got[specs[21]]
