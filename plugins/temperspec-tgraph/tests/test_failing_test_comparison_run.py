"""Issue 591, in stand-in runs of the loaded package: where the repository declares how failing test names are read, a
failing verification command is environmental at the code gate only when every test failing at the gate also fails at
the base; where nothing is declared, the exit-code rule stands (FTC-B1 to FTC-B5, ts-code-base).

Each test drives a real run through `start` with the sessions of `test_outcome_pause_run.py` and a stand-in runner
(`runner.py` of the scratch repository) that prints the failing names the repository holds in `failing.txt` and exits
with the code in `code.txt`. Each test fails at the base commit of this change: the comparison there reads no name, so
it decides by exit codes alone. The check is wrapped to keep every result the code gate gave, whole (the run log keeps
200 characters of evidence)."""

from __future__ import annotations

import dataclasses
import json
import os
import sys
from pathlib import Path
from typing import Any

import pytest
import test_base_failures_run as bfr
import test_outcome_pause_run as opr
from tempergraph.api import CheckResult
from tempergraph.contracts import CallableRef, SessionRequest, SessionResult
from tempergraph.run.runner import start

repo = opr.repo  # the scratch repository fixture of the outcome pause runs
COMMAND = "python runner.py"
SECOND = "python runner2.py"
RUNNER = ("import pathlib\nimport sys\n\nhere = pathlib.Path(__file__).parent\n"
          "print((here / 'FILE').read_text(), end='')\nsys.exit(int((here / 'CODE').read_text()))\n")
NAMES = {"names": r"(?m)^FAIL (\S+)"}
EXEC_RECORD = "TG_FTC_RECORD"


def compares(ctx: Any) -> CheckResult:
    """The code gate's comparison (the harness of `test_base_failures_run.py`), the whole result kept in a file."""
    res = bfr.compares(ctx)
    row = {"environmental": bool(res.environmental), "result": res.result, "evidence": res.evidence,
           "facts": dict(res.facts or {}), "messages": [str(f.message) for f in res.findings if f.status == "fail"]}
    with Path(os.environ[EXEC_RECORD]).open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(row) + "\n")
    return res


@pytest.fixture(autouse=True)
def _env(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("PATH", f"{Path(sys.executable).parent}{os.pathsep}{os.environ.get('PATH', '')}")
    monkeypatch.setenv("PYTHONPATH", os.pathsep.join(p for p in sys.path if p))
    monkeypatch.setenv(EXEC_RECORD, str(tmp_path / "gate-results.jsonl"))


def _spec() -> Any:
    spec = opr._spec()
    code = spec.units["code"]
    gate = dataclasses.replace(code.gate, check=CallableRef(module=__name__, qualname="compares", func=compares))
    return dataclasses.replace(spec, units={**spec.units, "code": dataclasses.replace(code, gate=gate)})


def lines(names: list[str], *extra: str) -> str:
    return "".join(f"FAIL {n}\n" for n in names) + "".join(f"{e}\n" for e in extra)


class Stand(opr.Stand):
    """The code session writes the gate's files (`files`); the review session, when `later` is given, writes those."""

    def __init__(self, main: Path, command: str, files: dict[str, str], later: dict[str, str] | None = None) -> None:
        super().__init__(main, command, moved=False)
        self.files, self.later = files, later or {}

    def run_step(self, req: SessionRequest, sink: Any) -> SessionResult:
        out = super().run_step(req, sink)
        unit = req.session_key.split(".")[0]
        for name, text in (self.files if unit == "code" else self.later if unit == "independent_review" else {}).items():
            (Path(req.workdir) / name).write_text(text, encoding="utf-8")
        return out


def base_commit(root: Path, files: dict[str, str], declared: dict[str, Any] | None, *, second: bool = False) -> None:
    (root / "runner.py").write_text(RUNNER.replace("FILE", "failing.txt").replace("CODE", "code.txt"), encoding="utf-8")
    (root / "runner2.py").write_text(RUNNER.replace("FILE", "failing2.txt").replace("CODE", "code2.txt"),
                                     encoding="utf-8")
    for name, text in files.items():
        (root / name).write_text(text, encoding="utf-8")
    doc: dict[str, Any] = {"schema_version": 1, "commands": ["python"]}
    if declared is not None:
        keys = [COMMAND, SECOND] if second else [COMMAND]
        doc.update(test_file_commands=keys, test_file_failures={k: declared for k in keys})
    (root / "tempergraph.commands.json").write_text(json.dumps(doc), encoding="utf-8")
    opr._git(root, "add", "-A")
    opr._git(root, "commit", "-q", "-m", "a failing runner")


def gate_results(root: Path, tmp_path: Path, base: dict[str, str], gate: dict[str, str], *, declared: bool = True,
                 command: str = COMMAND, second: bool = False) -> list[dict[str, Any]]:
    """Run to the first pause or the end and return every result the code gate gave, first attempt first."""
    base_commit(root, base, NAMES if declared else None, second=second)
    stand = Stand(root, command, gate)
    start(_spec(), opr.TASK, {"request": "x"}, root, opr._registry(stand), opr._settings())
    path = tmp_path / "gate-results.jsonl"
    return [json.loads(ln) for ln in path.read_text(encoding="utf-8").splitlines()]


def files(names: list[str], code: int, *extra: str) -> dict[str, str]:
    return {"failing.txt": lines(names, *extra), "code.txt": str(code)}


@pytest.mark.parametrize("base, gate, base_code, gate_code", [
    (["a", "b"], ["a", "b"], 1, 1),  # the same set, equal exit codes
    (["a", "b"], ["a"], 1, 1),  # a subset: a base test that passes at the gate changes nothing
    (["a", "b"], ["b", "a"], 1, 3),  # the same set, other exit codes
    (["a", "b"], ["a"], 2, 1),  # a subset, other exit codes
])
def test_ftc_ac1_ts_code_base_failing_names_inside_the_base_set_are_environmental(
        repo: Path, tmp_path: Path, base: list[str], gate: list[str], base_code: int, gate_code: int) -> None:
    # FTC-AC1, ts-code-base
    got = gate_results(repo, tmp_path, files(base, base_code), files(gate, gate_code))
    assert got[0]["environmental"] is True, got[0]["evidence"]
    assert len(got) == 1  # the run paused for a person at once: no retry of the code step


def test_ftc_ac1_a_name_new_at_the_gate_is_not_environmental(repo: Path, tmp_path: Path) -> None:
    # FTC-AC1, FTC-AC2: more failing tests than at the base, equal exit codes
    got = gate_results(repo, tmp_path, files(["a"], 1), files(["a", "fresh_test"], 1))
    assert got[0]["environmental"] is False and got[0]["result"] == "FAIL"
    assert "fresh_test" in got[0]["evidence"], got[0]["evidence"]
    assert len(got) > 1  # the code step retried: the gate ran again


def test_ftc_ac2_a_base_run_that_names_no_failing_test_fails_the_check(repo: Path, tmp_path: Path) -> None:
    # FTC-AC2: the base exits with another non-zero code and prints no failing name
    got = gate_results(repo, tmp_path, {"failing.txt": "boom\n", "code.txt": "3"}, files(["a"], 1))
    assert got[0]["environmental"] is False and got[0]["result"] == "FAIL"
    assert "no failing test was read" in got[0]["evidence"], got[0]["evidence"]


def test_ftc_ac3_the_evidence_names_at_most_five_new_tests_then_a_count_and_no_output_text(
        repo: Path, tmp_path: Path) -> None:
    # FTC-AC3, AC 1: `old` fails at the base too, so it is counted and not named
    secret = "AssertionError: SECRETTEXT 1 != 2"
    five = [f"t{i}" for i in range(5)]
    got = gate_results(repo, tmp_path, files(["old"], 1), files(["old", *five], 1, secret))
    evidence = got[0]["evidence"]
    assert all(n in evidence for n in five) and "and 1 others" in evidence, evidence
    assert "SECRETTEXT" not in evidence and all(len(m) <= 200 for m in got[0]["messages"])


def test_ftc_ac3_seven_new_tests_name_five_and_count_two(repo: Path, tmp_path: Path) -> None:
    # FTC-AC3: names are clipped to 120 characters, at most 5 are named, the rest are counted
    long = "L" * 150
    seven = [long, "t1", "t2", "t3", "t4", "t5", "t6"]
    got = gate_results(repo, tmp_path, files(["old"], 1), files(["old", *seven], 1))
    evidence = got[0]["evidence"]
    assert "L" * 120 in evidence and "L" * 121 not in evidence, evidence
    assert "t4" in evidence and "t5" not in evidence and "t6" not in evidence
    assert "and 3 others" in evidence, evidence


@pytest.mark.parametrize("base, base_code, named", [
    ([], 0, ["zq0", "zq1", "zq2", "zq3", "zq4"]),  # the base exits 0: nothing is read there
    (["zq0", "zq1"], 1, ["zq2", "zq3", "zq4", "zq5", "zq6"]),  # 2 of the 7 fail at the base too
])
def test_ftc_ac3_seven_failures_name_five_whatever_the_base_did(
        repo: Path, tmp_path: Path, base: list[str], base_code: int, named: list[str]) -> None:
    # FTC-AC3, AC 1: 5 names, the count of the others and no other line of the output
    seven = [f"zq{i}" for i in range(7)]
    got = gate_results(repo, tmp_path, files(base, base_code), files(seven, 1, "AssertionError: SECRETTEXT"))
    evidence = got[0]["evidence"]
    assert [n for n in seven if n in evidence] == named and "and 2 others" in evidence, evidence
    assert "SECRETTEXT" not in evidence, evidence


def test_ftc_ac4_a_declared_reading_that_names_no_failing_test_at_the_gate_is_a_retry(
        repo: Path, tmp_path: Path) -> None:
    # FTC-AC4, AC 2 of the task: the command failed at the gate and its output holds no failing name
    got = gate_results(repo, tmp_path, files(["a"], 1), {"failing.txt": "boom\n", "code.txt": "1"})
    assert got[0]["environmental"] is False and got[0]["result"] == "FAIL"
    assert "no failing test was read" in got[0]["evidence"], got[0]["evidence"]
    assert len(got) > 1


def test_ftc_ac4_ts_code_empty_a_run_that_ran_no_test_is_verified_nothing(repo: Path, tmp_path: Path) -> None:
    # FTC-AC4, ts-code-empty: a collection error with the exit code of the base
    both = {"failing.txt": "ERROR: collected 0 items\n", "code.txt": "2"}
    got = gate_results(repo, tmp_path, both, both)
    assert got[0]["environmental"] is False
    assert "verified nothing" in got[0]["evidence"], got[0]["evidence"]


def test_ftc_ac4_ts_code_base_nothing_declared_the_exit_code_rule_stands_and_says_so(
        repo: Path, tmp_path: Path) -> None:
    # FTC-AC4: the fixture of the first test of AC1 that is not environmental, with no declaration
    got = gate_results(repo, tmp_path, files(["a"], 1), files(["a", "fresh_test"], 1), declared=False)
    assert got[0]["environmental"] is True, got[0]["evidence"]
    assert "exit 1 at the gate, 1 at the base: environmental" in got[0]["evidence"]
    assert "only exit codes were compared" in got[0]["evidence"], got[0]["evidence"]


def test_ftc_ac5_the_pause_shows_the_counts_and_names_no_base_only_test(repo: Path, tmp_path: Path) -> None:
    # FTC-AC5: one failing test at the gate, three at the base
    got = gate_results(repo, tmp_path, files(["a", "gone1", "gone2"], 1), files(["a"], 1))
    assert got[0]["environmental"] is True
    evidence = got[0]["evidence"]
    assert "1 failing at the gate, 3 at the base" in evidence, evidence
    assert "every one at the gate also fails at the base" in evidence, evidence
    assert "2 fail at the base only" in evidence and "gone1" not in evidence and "gone2" not in evidence
    assert all(len(m) <= 200 for m in got[0]["messages"]), got[0]["messages"]


def test_ftc_ac5_two_commands_give_two_count_lines(repo: Path, tmp_path: Path) -> None:
    # FTC-AC5: each command's line names its own stay-failing tests and none of the base-only ones
    base = {**files(["alpha", "bravo"], 1), "failing2.txt": lines(["xray", "yankee", "zulu"]), "code2.txt": "1"}
    gate = {**files(["alpha"], 1), "failing2.txt": lines(["xray", "yankee"]), "code2.txt": "1"}
    got = gate_results(repo, tmp_path, base, gate, command=f"{COMMAND}` and `{SECOND}", second=True)
    counts = [ln for ln in got[0]["evidence"].splitlines() if "failing at the gate" in ln]
    assert got[0]["environmental"] is True and len(counts) == 2, got[0]["evidence"]
    assert "alpha" in counts[0] and "bravo" not in counts[0], counts
    assert "xray" in counts[1] and "yankee" in counts[1] and "zulu" not in counts[1], counts
    assert all("fails at the base" in ln or "fails at the base commit" in ln or "fail at the base" in ln
               for ln in counts), counts


def test_ftc_ac4_no_name_at_the_gate_is_said_also_when_the_base_exits_0(repo: Path, tmp_path: Path) -> None:
    # FTC-AC4, AC 1
    got = gate_results(repo, tmp_path, files([], 0), {"failing.txt": "boom\n", "code.txt": "1"})
    assert got[0]["result"] == "FAIL" and "no failing test was read" in got[0]["evidence"], got[0]["evidence"]
