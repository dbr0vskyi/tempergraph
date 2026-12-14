"""Fixture runs of the code gate with scripted base runs: the one `Base proof:` line counts the verdicts of the
proving test files (PTB-B21). The file builds its own repository, so it passes alone."""

from __future__ import annotations

import dataclasses
import importlib
import sys
from pathlib import Path
from typing import Any

HERE = str(Path(__file__).resolve().parent)
if HERE not in sys.path:
    sys.path.insert(0, HERE)
base_files = importlib.import_module("test_proving_base_files")
build, gate, scripted = base_files.build, base_files.gate, base_files.scripted
PASSING = "def test_it():  # AC 1\n    assert True\n"
FILES = {n: f"tests/test_{n}.py" for n in "abcdg"}


def _repo(tmp_path: Path) -> tuple[Path, str]:
    rows = [("1.1", "test", FILES["a"], "AC 1", ""), ("1.2", "test", FILES["b"], "AC 1", ""),
            ("1.3", "test", FILES["c"], "AC 1", ""), ("1.4", "test", FILES["d"], "AC 1", ""),
            ("1.5", "test", FILES["g"], "AC 1", "guards the old behaviour"), ("1.6", "code", "src/util.py", "", "")]
    proof = [("AC 1", FILES[n], f"pytest {FILES[n]}") for n in "abcg"] + [("AC 1", FILES["d"], "pytest")]
    return build(tmp_path, base={"src/util.py": "U = 0\n"}, head={**{f: PASSING for f in FILES.values()},
                                                                  "src/util.py": "U = 1\n"},
                 rows=rows, proof=proof, declared={"python_path": ["src"]})


def _script(reuse: bool = False) -> dict[str, Any]:
    runs = {FILES["a"]: scripted(1, tail="1 failed, 2 passed"), FILES["b"]: scripted(0, tail="3 passed"),
            FILES["c"]: scripted(5, tail="no tests ran"), FILES["g"]: scripted(0, tail="1 passed")}
    return {f"pytest {f}": (dataclasses.replace(r, reused=True) if reuse else r) for f, r in runs.items()}


def _count(res: Any) -> list[str]:
    return [ln for ln in res.evidence.splitlines() if ln.startswith("Base proof:")]


def test_ptb_ac14_one_line_counts_the_verdicts_and_names_each_file_not_verified(tmp_path: Path) -> None:
    # PTB-AC14, AC 2
    root, base = _repo(tmp_path)
    res, _ = gate(root, base, script=_script())
    lines = _count(res)
    assert len(lines) == 1, res.evidence
    head, _, rest = lines[0].partition(": `")
    assert head == "Base proof: 1 fail without the change, 1 pass, 2 not verified", lines[0]
    named = [part for part in ("`" + rest).split("; ")]
    assert len(named) == 2 and FILES["c"] in named[0] and "ran no test" in named[0], lines[0]
    assert FILES["d"] in named[1] and "no command" in named[1], lines[0]
    assert FILES["g"] not in lines[0]
    assert any(f"Exemption (guard): `{FILES['g']}`" in ln for ln in res.evidence.splitlines())


def test_ptb_ac14_a_visit_that_reuses_every_base_run_holds_the_same_counts(tmp_path: Path) -> None:
    # PTB-AC14, AC 2
    root, base = _repo(tmp_path)
    first, _ = gate(root, base, script=_script())
    second, _ = gate(root, base, script=_script(reuse=True))
    assert "reused" in second.evidence and _count(second) == _count(first) != []
