"""Which identifiers the run touched, and when the check cannot decide (file-spec-index FSI-B11): a function, method or
class is touched when any line the run added or removed lies inside its range, and a spec is never stated to name
none while a changed file is undecided. Cases run the package's code check on scratch repositories with a base commit."""

from __future__ import annotations

import difflib
import importlib
import shutil
import subprocess
import time
from pathlib import Path

from tempergraph.run.checks import CheckContext, GitFacts, run_check

rs = importlib.import_module("test_related_statement")
CHANGED, CODE_CASE, MAIN, OWNER, SPEC = rs.CHANGED, rs.CODE_CASE, rs.MAIN, rs.OWNER, rs.SPEC
_related_files, _statements, _write = rs._related_files, rs._statements, rs._write
places = importlib.import_module("tgwf_temperspec.places")  # loaded by the neighbouring file's load_package

LIB = ("class Box:\n    def put(self, x):\n        self.x = x\n        return self.x\n\n\n"
       "def compute(a):\n    b = a + 1\n    return b\n\n\ndef other():\n    return 0\n")


def _git(work: Path, *args: str) -> str:
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args], cwd=work,
                          check=True, capture_output=True, text=True).stdout.strip()


def _run(tmp: Path, before: dict[str, str], after: dict[str, str], naming: dict[int, str]) -> tuple[str, dict[str, str]]:
    """Commit `before` as the base, write `after` over it and run the code check with 4 related specs."""
    work = tmp / "w"
    shutil.copytree(CODE_CASE, work)
    _git(work, "init", "-q", "-b", "main")
    _write(work, before)
    _git(work, "add", "-A")
    _git(work, "commit", "-q", "-m", "base")
    base = _git(work, "rev-parse", "HEAD")
    for rel in before:
        if rel not in after:
            (work / rel).unlink()
    _write(work, _related_files(4, naming))
    _write(work, after)
    artifacts = {OWNER[p.stem]: {p.stem: p.name} for p in work.glob("*.md") if p.stem in OWNER}
    paths = (*CHANGED, MAIN, *sorted(set(before) | set(after)))
    ctx = CheckContext(unit="code", workdir=work, request={}, artifacts=artifacts, values={"triage": {"route": "plan"}},
                       git=GitFacts(base=base, own_base=base, changed_paths=paths), allow=SPEC.allow_commands,
                       out_dir=tmp / "out", deadline_at=time.monotonic() + 120)
    res = run_check(SPEC.units["code"].gate, ctx)[0]
    return res.evidence, _statements(res.evidence)


def _named(line: str, spec_id: str) -> bool:
    return f"{spec_id}-B1" in line and "names none" not in line and "could not decide" not in line.split(spec_id)[0]


def test_a_body_only_edit_of_a_function_touches_it(tmp_path: Path) -> None:
    # FSI-B11: the definition line is unchanged, a line of the body is
    after = LIB.replace("b = a + 1", "b = a + 2")
    _, got = _run(tmp_path, {"src/tool/lib.py": LIB}, {"src/tool/lib.py": after},
                  {1: "It calls `compute` of the tool.", 2: "It calls `other` of the tool."})
    assert "P01-B1" in got["docs/specs/rel01.spec.md"] and "names none" not in got["docs/specs/rel01.spec.md"], got
    assert "names none" in got["docs/specs/rel02.spec.md"], got


def test_an_edit_inside_a_method_touches_the_method_and_its_class(tmp_path: Path) -> None:
    # FSI-B11
    after = LIB.replace("self.x = x", "self.x = x * 2")
    _, got = _run(tmp_path, {"src/tool/lib.py": LIB}, {"src/tool/lib.py": after},
                  {0: "It calls the method `put`.", 1: "It builds a `Box`.", 2: "It calls `compute`."})
    assert "P00-B1" in got["docs/specs/rel00.spec.md"], got
    assert "P01-B1" in got["docs/specs/rel01.spec.md"], got
    assert "names none" in got["docs/specs/rel02.spec.md"], got


def test_a_removed_body_line_touches_the_function(tmp_path: Path) -> None:
    # FSI-B11: the line is only in the old text
    after = LIB.replace("    b = a + 1\n    return b\n", "    return a\n")
    _, got = _run(tmp_path, {"src/tool/lib.py": LIB}, {"src/tool/lib.py": after}, {1: "It calls `compute` of the tool."})
    assert "P01-B1" in got["docs/specs/rel01.spec.md"], got


def test_a_pure_addition_of_a_function_touches_it(tmp_path: Path) -> None:
    # FSI-B11
    after = LIB + "\n\ndef fresh():\n    return 3\n"
    _, got = _run(tmp_path, {"src/tool/lib.py": LIB}, {"src/tool/lib.py": after},
                  {1: "It calls `fresh` of the tool.", 2: "It calls `other`."})
    assert "P01-B1" in got["docs/specs/rel01.spec.md"], got
    assert "names none" in got["docs/specs/rel02.spec.md"], got


def test_a_changed_file_in_a_language_not_parsed_leaves_a_spec_undecided_and_a_place(tmp_path: Path) -> None:
    # FSI-B11, JPL-B1: never "names none" for a spec while a changed source file is not decided
    evidence, got = _run(tmp_path, {"src/tool/run.go": "package tool\n\nfunc Run() int {\n\treturn 1\n}\n"},
                         {"src/tool/run.go": "package tool\n\nfunc Run() int {\n\treturn 2\n}\n"},
                         {1: "It calls `Run` of the tool."})
    for spec in ("docs/specs/rel01.spec.md", "docs/specs/rel02.spec.md"):
        assert "could not decide" in got[spec] and "names none" not in got[spec] and "src/tool/run.go" in got[spec], got
    assert "- spec-rel02: docs/specs/rel02.spec.md" in evidence and "for a reader" in evidence, evidence


def test_a_python_file_with_a_syntax_error_leaves_a_spec_undecided_and_a_place(tmp_path: Path) -> None:
    # FSI-B11, JPL-B1
    evidence, got = _run(tmp_path, {"src/tool/lib.py": LIB}, {"src/tool/lib.py": LIB.replace("return b", "return (b")},
                         {1: "It calls `compute` of the tool."})
    assert "could not decide" in got["docs/specs/rel02.spec.md"] and "names none" not in got["docs/specs/rel02.spec.md"]
    assert "src/tool/lib.py" in got["docs/specs/rel02.spec.md"], got
    assert "- spec-rel02: docs/specs/rel02.spec.md" in evidence, evidence


def _ti(now: str | None, base: str | None) -> list[str] | None:
    """touched_identifiers with the changed lines of a small pair of texts, as the check reads them from git."""
    added: set[int] = set()
    removed: set[int] = set()
    if now is not None and base is not None:
        for tag, a1, a2, b1, b2 in difflib.SequenceMatcher(None, base.splitlines(), now.splitlines()).get_opcodes():
            if tag != "equal":
                removed.update(range(a1 + 1, a2 + 1))
                added.update(range(b1 + 1, b2 + 1))
    return places.touched_identifiers(now, base, added, removed)


def test_the_function_decides_each_case_without_a_repository() -> None:
    # FSI-B11: the same cases without a repository, and the cases of a text that does not parse
    base = LIB
    assert _ti(base.replace("b = a + 1", "b = a + 2"), base) == ["compute"]
    assert _ti(base.replace("self.x = x", "self.x = x * 2"), base) == ["Box", "put"]
    assert _ti(base.replace("    b = a + 1\n    return b\n", "    return a\n"), base) == ["compute"]
    assert _ti(base + "\n\ndef fresh():\n    return 3\n", base) == ["fresh"]
    assert _ti(base + "\n# note\n", base) == []
    assert _ti(None, base) == ["Box", "compute", "other", "put"]
    assert _ti(base, None) == ["Box", "compute", "other", "put"]
    assert _ti("def f(:\n", base) is None
    assert _ti(base, "def f(:\n") is None
