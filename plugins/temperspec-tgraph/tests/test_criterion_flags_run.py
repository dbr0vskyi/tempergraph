"""Stand-in runs through the package's own code gate (spec `criterion-tests.spec.md`, CRT-B7 to CRT-B14): a flag on the only
proof of a criterion, and a criterion with no entry-point test and no reason, send the run back to the code step with a
finding that names the test, what it bypasses and the entry point; any other flag is listed and blocks nothing.

The session and the judge are the stand-ins of `test_phase_coding.py`; the code gate's check is the package's own."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import pytest
import test_phase_coding as pc
from tempergraph.constants import ExitCode
from tempergraph.executors.standins import answer

repo = pc.repo  # the scratch repository fixture of the phase-coding tests

TESTS_ONE = "# AC 1\ndef test_p1() -> None:\n    assert True\n"
TESTS_TWO = TESTS_ONE + "\n# AC 1\ndef test_p1_again() -> None:\n    assert True\n"
TESTS_FLAGGED_NONE = TESTS_ONE + "\ndef test_hand_built() -> None:\n    assert True\n"

# one verdict of the judge: criterion id -> (status, evidence, fix); each text is within the 200 characters a record keeps
FLAG = ("UNMET", "tests/test_p1.py::test_p1 writes a log row with a `severity` field no producer writes",
        "run `tool load` on a real input file so the writer writes the row")
NO_ENTRY = ("UNMET", "AC 1: tests/test_p1.py::test_p1 starts at `parse_row`, below the command `tool load`, and no reason is given",
            "name a test that runs the command `tool load` on an input file, or say why none exists")
NONE_FOUND = ("UNMET", "tests/test_p1.py::test_p1 builds the finding `{'kind': 'x'}` by hand, which no producer writes",
              "no public entry point reaching the same code was found")


class FlagStand(pc.Stand):
    """The phase-coding stand-in whose code session writes the test file and the Rows note it is given, and whose code
    judge answers `verdicts[n]` (criterion id -> (status, evidence, fix)) on its n-th session, and MET after the last."""

    def __init__(self, *, tests: str = TESTS_ONE, note: str = "`tests/test_p1.py::test_p1`",
                 verdicts: list[dict[str, tuple[str, str, str]]] | None = None) -> None:
        super().__init__(phases=1)
        self.tests, self.note, self.verdicts = tests, note, list(verdicts or [])
        self.judged: list[str] = []  # the prompt of each session of the code gate's judge

    def _code(self, work: Path) -> Any:
        res = super()._code(work)
        (work / "tests" / "test_p1.py").write_text(self.tests, encoding="utf-8")
        report = work / "report.md"
        report.write_text(report.read_text(encoding="utf-8").replace("`tests/test_p1.py::test_p1`", self.note),
                          encoding="utf-8")
        return res

    def run_judge(self, req: Any, views: Any, sink: Any) -> Any:
        if req.session_key.split(".")[0] != "code":
            return super().run_judge(req, views, sink)
        self.judged.append(req.prompt)
        self._enter("judge", req)
        # the criteria the prompt lists, as the engine numbers them: one the check decided is not listed (CSL-B5, CSL-B9)
        shown = re.findall(r"^(\d+)\. \[([^\]]*)\]", req.prompt.rpartition("## Criteria\n")[2], re.MULTILINE)
        said = self.verdicts[len(self.judged) - 1] if len(self.judged) <= len(self.verdicts) else {}
        rows = []
        for n, cid in shown:
            status, evidence, fix = said.get(cid, ("MET", "stand-in", ""))
            rows.append({"n": int(n), "id": cid, "status": status, "evidence": evidence, "place": "tests/test_p1.py",
                         "fix": fix, "defect_in": None, "no_change": False})
        block = {"criteria": rows, "gap": False, "confidence": 0.9}
        return answer("Reviewed.\n```json\n" + json.dumps(block) + "\n```", tools=("Read",),
                      session_id=f"j-code-{len(self.judged)}")


def _run(repo: Path, stand: FlagStand) -> Any:
    return pc._go(repo, stand, real=("phase", "code"))


def _code_gates(repo: Path) -> list[dict[str, Any]]:
    return [r for r in pc._records(repo, "gate") if r.get("unit") == "code"]


def test_a_flag_names_the_test_what_it_bypasses_and_the_entry_point_within_200_characters(repo: Path) -> None:
    # AC 4, CRT-AC10 (CRT-B10)
    for _status, evidence, fix in (FLAG, NONE_FOUND):
        assert len(evidence) <= 200 and len(fix) <= 200
    stand = FlagStand(verdicts=[{"ts-code-realpath": FLAG}, {"ts-code-realpath": NONE_FOUND}])
    out = _run(repo, stand)
    assert out.exit_code is ExitCode.FINISHED, out.message
    retry = stand.prompts("code")[1]
    # the finding carries the test, the field it bypasses and the entry point
    assert "tests/test_p1.py::test_p1" in retry and "`severity` field no producer writes" in retry
    assert "run `tool load` on a real input file" in retry
    # a flag with no reachable entry point says that none was found
    assert stand.count("step", "code") == 3
    last = stand.prompts("code")[2]
    assert "builds the finding" in last and "no public entry point reaching the same code was found" in last


def test_a_flag_on_the_only_proof_of_a_criterion_sends_the_run_back_to_the_code_step_with_the_flags_text(
        repo: Path) -> None:
    # AC 4, CRT-AC11 (CRT-B11)
    stand = FlagStand(verdicts=[{"ts-code-realpath": FLAG}])
    out = _run(repo, stand)
    assert out.exit_code is ExitCode.FINISHED, out.message
    # the evidence the judge read marks the test the only proof of its criterion
    assert "AC 1 -> tests/test_p1.py::test_p1 (only proof)" in stand.judged[0]
    gates = _code_gates(repo)
    assert gates[0]["verdict"] != "PROCEED" and gates[-1]["verdict"] == "PROCEED"
    assert stand.count("step", "code") == 2
    # the reason of the visit, read from the next code session's prompt, holds the flag's text
    assert FLAG[1] in stand.prompts("code")[1] and FLAG[2] in stand.prompts("code")[1]


@pytest.mark.parametrize("tests", [TESTS_TWO, TESTS_FLAGGED_NONE])
def test_a_flag_on_one_of_two_proofs_or_on_a_test_that_proves_nothing_is_listed_and_blocks_nothing(
        repo: Path, tests: str) -> None:
    # AC 4, CRT-AC12 (CRT-B12): the gate's result lists the flag as a `ts-code-flagged` finding, no visit back
    flag = ("UNMET", "tests/test_p1.py::test_p1_again replaces `parse_row`, the function AC 1 is about",
            "run `tool load` on a real input file; it reaches `parse_row`")
    stand = FlagStand(tests=tests, verdicts=[{"ts-code-flagged": flag}])
    out = _run(repo, stand)
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert stand.count("step", "code") == 1
    gates = _code_gates(repo)
    assert gates[-1]["verdict"] == "PROCEED"
    # the gate's result lists the warning as a `ts-code-flagged` finding that is unmet and blocks nothing
    judged = [r for r in pc._records(repo, "judgement") if r.get("unit") == "code"]
    assert {s["id"]: s["status"] for s in judged[-1]["statuses"]}["ts-code-flagged"] == "UNMET"
    assert not judged[-1].get("blockers")


def test_a_criterion_with_a_test_below_the_entry_point_and_no_reason_goes_back_naming_the_criterion_and_the_command(
        repo: Path) -> None:
    # AC 1, CRT-AC14 (CRT-B14)
    stand = FlagStand(verdicts=[{"ts-code-entry": NO_ENTRY}])
    out = _run(repo, stand)
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert stand.count("step", "code") == 2
    retry = stand.prompts("code")[1]
    assert "AC 1" in retry and "`tool load`" in retry and "starts at `parse_row`" in retry


def test_a_criterion_whose_reason_a_command_contradicts_goes_back_naming_the_criterion_and_the_command(
        repo: Path) -> None:
    # AC 1, CRT-AC14 (CRT-B14): the note gives a reason, the judge finds a command that reaches the code
    reason = "No command reaches it: the value is only read by a private helper."
    contradicted = ("UNMET", "AC 1: the reason is false; the command `tool load` reaches `parse_row`",
                    "name a test that runs the command `tool load` on an input file")
    stand = FlagStand(note=reason, verdicts=[{"ts-code-entry": contradicted}])
    out = _run(repo, stand)
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert stand.count("step", "code") == 2
    retry = stand.prompts("code")[1]
    assert "AC 1" in retry and "`tool load`" in retry and "the reason is false" in retry
    assert _code_gates(repo)[0]["verdict"] != "PROCEED"


@pytest.mark.parametrize("note", ["`tests/test_p1.py::test_p1`", "No command reaches it: the value is only read by a private helper."])
def test_a_criterion_whose_test_starts_at_a_command_or_whose_reason_stands_does_not_go_back(repo: Path, note: str) -> None:
    # AC 1, CRT-AC14 (CRT-B14): the judge finds the entry point met
    stand = FlagStand(note=note)
    out = _run(repo, stand)
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert stand.count("step", "code") == 1
    assert _code_gates(repo)[-1]["verdict"] == "PROCEED"
