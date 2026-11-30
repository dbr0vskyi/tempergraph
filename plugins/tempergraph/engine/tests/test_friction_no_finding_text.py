"""No text of a finding, a command line or a path reaches the loop beyond the `check` record's evidence (FRC-AC18, AC 10).

Fixtures are engine runs on a scratch repository: an environmental check FAIL, a refused call and a discarded
judgement, each with a canary word in the text the new pause facts could carry.
"""

from __future__ import annotations

import json
from pathlib import Path

from tempergraph.constants import ExitCode
from tempergraph.executors.standins import standin
from tempergraph.improve import child
from tempergraph.improve.record import read_findings
from tempergraph.store.layout import state_root_path

from .test_gate_back import A_DONE, _state_file, fail, finding, fixture, plan
from .test_guard_facts import call as guard_call
from .test_guard_facts import fixture as guard_fixture
from .test_judge_changed_paths import causes_of
from .test_refused_call_class import OUT
from .test_refused_call_class import call as refused_call
from .test_refused_call_class import fixture as refused_fixture
from .test_run import go, judge

CANARY = "zqxcanaryword"
_FIXTURES = (_state_file,)  # the gate-back state fixture, used by name from its own module


def loop_text(repo: Path, task: str) -> str:
    """Everything the loop keeps of the run: its findings and its log when one exists."""
    root = state_root_path(repo)
    text = json.dumps(read_findings(root, "demo", task))
    log = child.loop_log(root, "demo", task)
    return text + (log.read_text() if log.exists() else "")


def test_an_environmental_fail_leaves_no_finding_text_in_the_loop(repo: Path) -> None:  # FRC-AC18, AC 10
    plan(fail(finding("c-a", f"{CANARY} message", f"{CANARY}.md", f"fix {CANARY}"), environmental=True))
    out = go(repo, standin("claude", steps=[A_DONE], judges=[judge()]), fixture(), task="N-1")
    assert out.exit_code is ExitCode.PAUSED and out.payload["reason"] == "environmental"
    assert CANARY in json.dumps(out.payload["blockers"])  # the facts reach the person
    assert ("s", "environmental") in causes_of(repo, "N-1")
    assert CANARY not in loop_text(repo, "N-1")


def test_a_refused_call_leaves_no_path_or_command_in_the_loop(repo: Path) -> None:  # FRC-AC18, AC 10
    refused_fixture(repo, "N-2", [refused_call("Read", "read", OUT)], ("Read",))
    assert ("build", "tool_access:outside_workspace") in causes_of(repo, "N-2")
    assert CANARY not in loop_text(repo, "N-2")
    refused_fixture(repo, "N-3", [refused_call("Bash", "shell", f"{CANARY} --flag")], ("Bash",), commands=("git",))
    assert ("build", "tool_access:command") in causes_of(repo, "N-3")
    assert CANARY not in loop_text(repo, "N-3")
    refused_fixture(repo, "N-4", [refused_call("Read", "read", f"{CANARY}.md")], ("Read",))
    assert ("build", "tool_access:inside_workspace") in causes_of(repo, "N-4")
    assert CANARY not in loop_text(repo, "N-4")


def test_a_discarded_judgement_leaves_no_tool_input_in_the_loop(repo: Path) -> None:  # FRC-AC18, AC 10
    guard_fixture(repo, "N-5", [guard_call("Bash", "shell", f"{CANARY} --flag")], commands=("git",))
    assert ("build", "guard:outside_call:Bash") in causes_of(repo, "N-5")
    assert CANARY not in loop_text(repo, "N-5")
