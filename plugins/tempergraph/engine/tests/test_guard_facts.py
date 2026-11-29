"""A pause on a judgement the guard discarded carries the guard's facts (HUM-AC18, EVT-AC13).

Fixtures are engine runs on a scratch repository: a stand-in judge that makes a scripted call outside its view set.
"""

from __future__ import annotations

import dataclasses
import json
from pathlib import Path
from typing import Any

from tempergraph.catalog import Catalog
from tempergraph.contracts import ToolCall
from tempergraph.executors.standins import ScriptedCall, answer, standin
from tempergraph.git import Fingerprint
from tempergraph.run.guard import guard, view_set
from tempergraph.store.layout import run_dir, state_root_path

from .test_cli import cli
from .test_judge_changed_paths import one_unit
from .test_run import MET

STEP = answer("Built.", session_id="s")


def fixture(repo: Path, task: str, calls: list[ToolCall], *, sid: str = "j", commands: tuple[str, ...] = (),
            allow: tuple[str, ...] = ()) -> tuple[dict[str, Any], dict[str, Any]]:
    """Run one step whose judge makes `calls`; returns the pause payload and the `pause` record."""
    spec = one_unit(commits=False)
    unit = spec.units["build"]
    step = dataclasses.replace(unit.step, commands=commands, tools=(*unit.step.tools, *(("shell",) if commands else ())))
    spec = dataclasses.replace(spec, units={"build": dataclasses.replace(unit, step=step)},
                               allow_commands=tuple(dict.fromkeys((*commands, *allow))))
    ex = standin("claude", steps=[STEP], judges=[answer(MET, calls=calls, session_id=sid)])
    code, doc, err = cli(repo, ex, "run", "demo", "notes", "--task-id", task, "--json",
                         catalog=Catalog(specs={"demo": spec}))
    assert code == 3, err
    log = run_dir(state_root_path(repo), "demo", task) / "run.jsonl"
    pauses = [r for r in (json.loads(x) for x in log.read_text().splitlines()) if r.get("kind") == "pause"]
    return doc["payload"], pauses[-1]


def call(name: str, capability: str, target: str | None = None, *, subagent: bool = False) -> ScriptedCall:
    return ScriptedCall(name=name, ok=True, call_id="g0", capability=capability, target=target, subagent=subagent)


def test_a_call_outside_the_view_set_names_the_tool(repo: Path) -> None:  # HUM-AC18
    payload, _ = fixture(repo, "G-1", [call("Write", "write", "notes.md")])
    assert payload["reason"] == "guard:outside_call:Write"
    assert payload["guard"] == {"reason": "outside_call", "tool": "Write", "subagent": False, "prefix": None}


def test_a_shell_call_holds_the_longest_declared_prefix_or_undeclared(repo: Path) -> None:  # HUM-AC18
    payload, rec = fixture(repo, "G-2", [call("Bash", "shell", "git status --short")], commands=("git",),
                           allow=("git status",))
    assert payload["guard"]["prefix"] == "git status"
    assert "--short" not in json.dumps(payload["guard"]) and "--short" not in json.dumps(rec["guard"])
    payload, _ = fixture(repo, "G-3", [call("Bash", "shell", "rm -rf build")], commands=("git",))
    assert payload["guard"]["prefix"] == "undeclared" and "rm" not in json.dumps(payload["guard"])


def test_a_subagent_call_holds_subagent_true(repo: Path) -> None:  # HUM-AC18
    payload, _ = fixture(repo, "G-4", [call("Read", "read", "notes.md", subagent=True)])
    assert payload["guard"]["reason"] == "outside_call" and payload["guard"]["subagent"] is True


def test_a_call_with_no_name_holds_tool_null(repo: Path) -> None:  # HUM-AC18
    payload, _ = fixture(repo, "G-5", [call("", "write")])
    assert payload["guard"]["reason"] == "outside_call" and payload["guard"]["tool"] is None


def test_the_same_session_holds_its_reason_alone(repo: Path) -> None:  # HUM-AC18
    payload, rec = fixture(repo, "G-6", [], sid="s")
    assert payload["reason"] == "guard:same_session"
    assert payload["guard"] == {"reason": "same_session"} and rec["guard"] == {"reason": "same_session"}


def test_a_changed_workspace_discard_holds_no_tool() -> None:  # HUM-AC18
    fp = Fingerprint(head="a", status="")
    views = view_set(one_unit(commits=False).units["build"].step, [], standin("claude").capabilities())
    got = guard(views, [], fp, dataclasses.replace(fp, status=" M x"), workspace_mode="worktree",
                step_session_id="s", judge_session_id="j")
    assert (got.status, got.reason, got.tool, got.subagent) == ("discarded", "workspace_changed", None, False)


def test_a_pause_of_another_reason_holds_no_guard(repo: Path) -> None:  # HUM-AC18
    from .test_refused_call_class import fixture as refused

    payload, rec = refused(repo, "G-7", [], ("Read",))
    assert not payload["reason"].startswith("guard:") and "guard" not in payload and "guard" not in rec


def test_the_pause_record_holds_the_guard_ids_and_no_tool_input(repo: Path) -> None:  # EVT-AC13
    payload, rec = fixture(repo, "G-8", [call("Bash", "shell", "curl http://example.invalid/secret")],
                           commands=("git",))
    assert rec["guard"] == payload["guard"] == {"reason": "outside_call", "tool": "Bash", "subagent": False,
                                                "prefix": "undeclared"}
    assert "curl" not in json.dumps(rec) and "secret" not in json.dumps(rec["guard"])
