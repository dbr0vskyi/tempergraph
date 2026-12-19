"""Fixture runs of the code gate visited twice on one store of command runs: a base run of a proving test file is
reused while its command, base commit, Python path and test-side files hold, and each start is counted (PTB-B10,
PTB-B11, VCG-B5). The file builds its own repository, so it passes alone."""

from __future__ import annotations

import importlib
import json
import re
import sys
from pathlib import Path
from typing import Any

HERE = str(Path(__file__).resolve().parent)
if HERE not in sys.path:
    sys.path.insert(0, HERE)
base_files = importlib.import_module("test_proving_base_files")
build, gate, commit, write, scripted = (base_files.build, base_files.gate, base_files.commit, base_files.write,
                                        base_files.scripted)
F ="tests/test_a.py"
TEXT = "def test_a():  # AC 1\n    assert True\n"


def _repo(tmp_path: Path) -> tuple[Path, str, Path]:
    root, base = build(tmp_path, base={"src/util.py": "VALUE = 1\n"}, head={F: TEXT, "src/other.py": "X = 1\n"},
                       rows=[("1.1", "test", F, "AC 1", ""), ("1.2", "code", "src/other.py", "", "")],
                       proof=[("AC 1", F, f"pytest {F}")], declared={"python_path": ["src"]})
    return root, base, tmp_path / "store" / "command_runs.jsonl"


def _line(res: Any) -> str:
    return next(ln for ln in res.evidence.splitlines() if F in ln and "at the base" in ln)


def _start(res: Any) -> str:
    """The start of the file's line (`run`, `reused` or `not run`): the line now holds more than its start."""
    m = re.search(r"at the base: (not run|reused|run)\b", _line(res))
    assert m is not None, res.evidence
    return m.group(1)


def _base_starts(root: Path) -> int:
    rows = json.loads((root / ".tempergraph" / "verification" / "tally.json").read_text())["rows"]
    return sum(1 for r in rows if r["at_base"])


def test_ptb_ac8_a_second_visit_reuses_the_base_run_and_only_a_changed_test_side_file_starts_one(tmp_path: Path) -> None:
    # PTB-AC8, AC 4
    root, base, store = _repo(tmp_path)
    first, _ = gate(root, base, store=store)
    assert _start(first) == "run" and _base_starts(root) == 1, first.evidence
    second, _ = gate(root, base, store=store)
    assert _start(second) == "reused" and _base_starts(root) == 1, second.evidence  # no process, no start
    write(root, "src/util.py", "VALUE = 2\n")  # a source file changed: nothing the base run depends on
    commit(root, "a source change")
    third, _ = gate(root, base, store=store)
    assert _start(third) == "reused" and _base_starts(root) == 1, third.evidence
    write(root, F, TEXT + "# changed\n")  # a test-side file changed
    commit(root, "a test change")
    fourth, _ = gate(root, base, store=store)
    assert _start(fourth) == "run" and _base_starts(root) == 2, fourth.evidence


def test_ptb_ac8_a_refused_base_run_is_named_not_run_and_counts_no_start(tmp_path: Path) -> None:
    # PTB-AC8, AC 4
    root, base, store = _repo(tmp_path)
    refused = scripted(None, not_started=True, extra={"refused": "overlay path names no file"})
    res, _ = gate(root, base, store=store, script={f"pytest {F}": refused})
    assert _start(res) == "not run" and _base_starts(root) == 0
