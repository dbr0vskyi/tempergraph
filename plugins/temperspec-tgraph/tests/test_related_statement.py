"""The code check's statement of each related spec and its count of specs left out (file-spec-index FSI-B11, FSI-B12,
FSI-B9). The file runs the package's code check on scratch workspaces built from the recorded `1-done` case and reads
the evidence the judge is given."""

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
OWNER = {key: unit for unit in SPEC.order for key in (SPEC.units[unit].step.produces if SPEC.units[unit].step else {})}
MAIN = "docs/specs/main.spec.md"
CHANGED = ("src/tool/config.py", "tests/test_config.py", "README.md")
CAP = 60


def _spec(prefix: str, body: str = "It does a thing.", extra: str = "") -> str:
    return (f"# Thing {prefix}\n\n## Purpose\n\nWhat it is for.\n\n## Behaviours\n\n### {prefix}-B1 First\n\n"
            f"WHEN a call arrives THE service SHALL answer. {body}\n\n- GIVEN a call WHEN it arrives THEN it is answered\n\n"
            f"{extra}## Acceptance criteria\n\n- {prefix}-AC1 ({prefix}-B1): A call is answered\n")


def _write(root: Path, files: dict[str, str]) -> None:
    for rel, text in files.items():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text(text, encoding="utf-8")


def _related_files(count: int, naming: dict[int, str] | None = None) -> dict[str, str]:
    """`count` related specs P00..; the main spec names an id of each. `naming` maps an index to the body text of
    that spec's behaviour."""
    files = {f"docs/specs/rel{i:02d}.spec.md": _spec(f"P{i:02d}", (naming or {}).get(i, "It does a thing."))
             for i in range(count)}
    links = " ".join(f"(P{i:02d}-B1)" for i in range(count))
    files[MAIN] = _spec("MAIN", f"It rests on {links}.")
    return files


def _check(work: Path, files: dict[str, str], *, edited: bool = True, plan_specs: str = "",
           git: GitFacts | None = None) -> Any:
    shutil.copytree(CODE_CASE, work)
    _write(work, files)
    if plan_specs:
        phases = (work / "phases.md").read_text(encoding="utf-8").replace("specs: []", f"specs: [{plan_specs}]")
        (work / "phases.md").write_text(phases, encoding="utf-8")
    artifacts = {OWNER[p.stem]: {p.stem: p.name} for p in work.glob("*.md") if p.stem in OWNER}
    paths = (*CHANGED, MAIN) if edited else CHANGED
    ctx = CheckContext(unit="code", workdir=work, request={}, artifacts=artifacts, values={"triage": {"route": "plan"}},
                       git=git or GitFacts(changed_paths=paths), allow=SPEC.allow_commands,
                       out_dir=work.parent / f"{work.name}.out", deadline_at=time.monotonic() + 120)
    return run_check(SPEC.units["code"].gate, ctx)[0]


def _statements(evidence: str) -> dict[str, str]:
    """Spec path -> its statement line."""
    out = {}
    for line in evidence.splitlines():
        m = re.match(r"^Statement of (\S+): (.*)$", line)
        if m:
            out[m.group(1)] = m.group(2)
    return out


def _left_out(evidence: str) -> int | None:
    m = re.search(r"^Related specs left out: (\d+)", evidence, re.M)
    return int(m.group(1)) if m else None


def _related_line(evidence: str) -> list[str]:
    line = next(ln for ln in evidence.splitlines() if ln.startswith("Related specs:"))
    return [p for p in line.removeprefix("Related specs:").replace(",", " ").split() if p.endswith(".spec.md")]


def test_fsi_ac11_each_related_spec_has_a_statement_of_what_it_names(tmp_path: Path) -> None:
    # FSI-AC11, AC 1: 12 related specs, 2 of which name a changed file or an identifier a changed file defines
    naming = {3: "It reads `src/tool/config.py` on each call.", 7: "It calls the function `load` of the tool."}
    res = _check(tmp_path / "w", _related_files(12, naming))
    got = _statements(res.evidence)
    related = [f"docs/specs/rel{i:02d}.spec.md" for i in range(12)]
    assert sorted(got) == sorted(related), res.evidence
    for i in (3, 7):
        line = got[f"docs/specs/rel{i:02d}.spec.md"]
        assert f"P{i:02d}-B1" in line and "line" in line and "names none" not in line, line
    assert re.search(r"P03-B1 \(line \d+", got["docs/specs/rel03.spec.md"])
    for i in set(range(12)) - {3, 7}:
        line = got[f"docs/specs/rel{i:02d}.spec.md"]
        assert "names none" in line and "P" + f"{i:02d}-B1" not in line, line
        assert re.search(r"searched 2 files, \d+ modules, \d+ identifiers; 1 behaviours", line), line


def test_fsi_ac11_a_spec_in_the_earlier_layout_names_none_with_no_behaviour_searched(tmp_path: Path) -> None:
    # FSI-AC11
    old = ("# Old\n\n## 1. Overview\n\nOld text names `src/tool/config.py`.\n\n## 2. Contract\n\n- OLD-B1: it\n")
    files = _related_files(0)
    files[MAIN] = _spec("MAIN", "It rests on (OLD-B1).")
    files["docs/specs/old.spec.md"] = old
    res = _check(tmp_path / "w", files)
    line = _statements(res.evidence)["docs/specs/old.spec.md"]
    assert "names none" in line and "0 behaviours" in line, line


def test_fsi_ac11_a_removed_files_definitions_at_the_base_are_read(tmp_path: Path) -> None:
    # FSI-AC11: the removed file's functions count as touched, each line of the file as removed
    files = _related_files(2, {1: "It stops calling `gone_function`."})
    work = tmp_path / "w"
    shutil.copytree(CODE_CASE, work)
    subprocess.run(["git", "init", "-q", "-b", "main"], cwd=work, check=True, capture_output=True)
    _write(work, {"src/tool/old.py": "def gone_function():\n    return 1\n"})
    subprocess.run(["git", "add", "-A"], cwd=work, check=True, capture_output=True)
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-q", "-m", "base"],
                   cwd=work, check=True, capture_output=True)
    base = subprocess.run(["git", "rev-parse", "HEAD"], cwd=work, capture_output=True, text=True,
                          check=True).stdout.strip()
    (work / "src/tool/old.py").unlink()
    _write(work, files)
    artifacts = {OWNER[p.stem]: {p.stem: p.name} for p in work.glob("*.md") if p.stem in OWNER}
    ctx = CheckContext(unit="code", workdir=work, request={}, artifacts=artifacts, values={"triage": {"route": "plan"}},
                       git=GitFacts(base=base, own_base=base, changed_paths=(*CHANGED, MAIN, "src/tool/old.py")),
                       allow=SPEC.allow_commands, out_dir=tmp_path / "out", deadline_at=time.monotonic() + 120)
    res = run_check(SPEC.units["code"].gate, ctx)[0]
    got = _statements(res.evidence)
    assert "P01-B1" in got["docs/specs/rel01.spec.md"] and "names none" not in got["docs/specs/rel01.spec.md"], \
        res.evidence
    assert "names none" in got["docs/specs/rel00.spec.md"]


def test_fsi_ac11_a_statement_over_4000_characters_keeps_the_ids_the_lines_and_the_count_of_names(
        tmp_path: Path) -> None:
    # FSI-AC11, FSI-AC13, AC 5
    many = "".join(f"### P00-B{n} Part {n}\n\nWHEN call {n} arrives THE service SHALL answer. It reads "
                    f"`src/tool/config.py` and calls `load`.\n\n- GIVEN a call WHEN it arrives THEN it is answered\n\n"
                    for n in range(2, 152))
    files = _related_files(2)
    files["docs/specs/rel00.spec.md"] = _spec("P00", extra=many)
    res = _check(tmp_path / "w", files)
    line = _statements(res.evidence)["docs/specs/rel00.spec.md"]
    assert len(line) <= 4000 + 200, len(line)
    assert all(f"P00-B{n} " in line + " " or f"P00-B{n}(" in line for n in range(2, 152)), line[:300]
    assert re.search(r"\(line \d+\)", line) and "src/tool/config.py" not in line.replace("2 names", "")
    assert "2 names" in line, line[-200:]


def test_fsi_ac13_a_statement_within_4000_characters_gives_the_names_not_a_count(tmp_path: Path) -> None:
    # FSI-AC13, AC 5: three behaviours that name a changed file give each id, its line and the path
    extra = "".join(f"### P00-B{n} Part {n}\n\nWHEN call {n} arrives THE service SHALL answer. It reads "
                    f"`src/tool/config.py`.\n\n- GIVEN a call WHEN it arrives THEN it is answered\n\n"
                    for n in (2, 3))
    files = _related_files(2)
    files["docs/specs/rel00.spec.md"] = _spec("P00", "It reads `src/tool/config.py`.", extra=extra)
    res = _check(tmp_path / "w", files)
    line = _statements(res.evidence)["docs/specs/rel00.spec.md"]
    assert len(line) <= 4000, len(line)
    for bid in ("P00-B1", "P00-B2", "P00-B3"):
        assert re.search(rf"{bid} \(lines? \d+", line), line
    assert "src/tool/config.py" in line and not re.search(r"\d+ names", line), line


def test_fsi_ac12_a_cut_list_says_how_many_specs_were_left_out(tmp_path: Path) -> None:
    # FSI-AC12: 45 related specs are all listed; 65 give 5 left out beyond the cap; the specs found, listed whole,
    # leave no word of specs left out
    res = _check(tmp_path / "a", _related_files(45))
    assert len(_related_line(res.evidence)) == 45 and _left_out(res.evidence) is None, res.evidence
    assert len(_statements(res.evidence)) == 45
    res = _check(tmp_path / "b", _related_files(65))
    assert len(_related_line(res.evidence)) == CAP and _left_out(res.evidence) == 5, res.evidence
    res = _check(tmp_path / "c", _related_files(CAP))
    assert len(_related_line(res.evidence)) == CAP and _left_out(res.evidence) is None


def test_fsi_ac12_the_plans_specs_take_the_same_cap_and_words_when_no_spec_was_edited(tmp_path: Path) -> None:
    # FSI-AC12
    files = _related_files(65)
    del files[MAIN]
    listed = ", ".join(f"docs/specs/rel{i:02d}.spec.md" for i in range(65))
    res = _check(tmp_path / "w", files, edited=False, plan_specs=listed)
    assert len(_related_line(res.evidence)) == CAP and _left_out(res.evidence) == 5, res.evidence
    res = _check(tmp_path / "x", {k: v for k, v in files.items() if k != MAIN}, edited=False,
                 plan_specs=", ".join(f"docs/specs/rel{i:02d}.spec.md" for i in range(3)))
    assert _left_out(res.evidence) is None and len(_related_line(res.evidence)) == 3


def test_fsi_ac9_ten_changed_files_read_by_tests_of_untouched_specs_give_at_most_8_leads_in_order(
        tmp_path: Path) -> None:
    # FSI-AC9: ten changed files, each read by a test that carries the ids of two untouched specs
    files = {"docs/specs/a.spec.md": _spec("AAA"), "docs/specs/b.spec.md": _spec("BBB")}
    paths = []
    for i in range(10):
        files[f"src/tool/m{i:02d}.py"] = f"def func_{i:02d}():\n    return {i}\n"
        files[f"tests/test_m{i:02d}.py"] = (f"from tool.m{i:02d} import func_{i:02d}\n\n\n"
                                            f"def test_{i:02d}():  # AAA-AC1 BBB-AC1\n    assert func_{i:02d}()\n")
        paths.append(f"src/tool/m{i:02d}.py")
    git = GitFacts(changed_paths=(*CHANGED, *paths))
    res = _check(tmp_path / "w", files, edited=False, git=git)
    leads = [f for f in res.findings if f.criterion == "ts-code-covered" and f.status == "maybe"]
    assert len(leads) == 8, [(f.status, f.place) for f in leads]
    assert [f.place for f in leads] == [p for p in paths[:4] for _ in range(2)]
    assert [("a.spec.md" in f.message, "b.spec.md" in f.message) for f in leads[:2]] == [(True, False), (False, True)]
    assert not [f for f in res.findings if f.criterion == "ts-code-covered" and f.status == "fail"]
