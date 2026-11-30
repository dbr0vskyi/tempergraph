"""A refused name is classed from the session's call record, and its entry holds the class facts (HUM-AC19, RST-AC8, EVT-AC13).

Fixtures are engine runs on a scratch repository: a stand-in step session that is refused one tool and holds a
scripted failed call. Nothing here writes a journal by hand, except the one unreadable-journal case.
"""

from __future__ import annotations

import dataclasses
import json
from pathlib import Path
from typing import Any

from tempergraph.catalog import Catalog
from tempergraph.executors.standins import ScriptedCall, answer, standin
from tempergraph.store.layout import run_dir, state_root_path

from .test_cli import cli
from .test_judge_changed_paths import causes_of, one_unit

OUT = "<outside workspace>"
BLOCKED = "Could not do it\nBLOCKED: tool refused"


def call(name: str, capability: str, target: str | None, ok: bool = False, n: int = 0) -> ScriptedCall:
    return ScriptedCall(name=name, ok=ok, call_id=f"t{n}", capability=capability, target=target)


def fixture(repo: Path, task: str, calls: list[ScriptedCall], denied: tuple[str, ...], *, commands: tuple[str, ...] = (),
            allow: tuple[str, ...] = (), tools: tuple[str, ...] = ("read", "write", "shell", "list", "search")) -> tuple[dict[str, Any], dict[str, Any]]:
    """Run one step that is refused `denied`; returns the pause payload and the `pause` record."""
    spec = one_unit(commits=False)
    unit = spec.units["build"]
    step = dataclasses.replace(unit.step, tools=tuple(tools), commands=commands)
    spec = dataclasses.replace(spec, units={"build": dataclasses.replace(unit, step=step)}, allow_commands=tuple(dict.fromkeys((*commands, *allow))))
    ex = standin("claude", steps=[answer(BLOCKED, session_id="s", calls=calls, denied=denied)], judges=[])
    code, doc, err = cli(repo, ex, "run", "demo", "notes", "--task-id", task, "--json",
                         catalog=Catalog(specs={"demo": spec}))
    assert code == 3, err
    log = run_dir(state_root_path(repo), "demo", task) / "run.jsonl"
    pauses = [r for r in (json.loads(x) for x in log.read_text().splitlines()) if r.get("kind") == "pause"]
    return doc["payload"], pauses[-1]


def entry(payload: dict[str, Any], name: str) -> dict[str, Any]:
    return next(t for t in payload["tool_access"] if t["name"] == name)


def test_a_read_outside_the_workspace_is_classed_outside(repo: Path) -> None:  # HUM-AC19
    payload, _ = fixture(repo, "C-1", [call("Read", "read", OUT)], ("Read",))
    e = entry(payload, "Read")
    assert e["class"] == "outside_workspace" and e["path_class"] == "outside"


def test_a_read_inside_the_workspace_is_classed_inside(repo: Path) -> None:  # HUM-AC19
    payload, _ = fixture(repo, "C-2", [call("Read", "read", "notes.md")], ("Read",))
    e = entry(payload, "Read")
    assert e["class"] == "inside_workspace" and e["path_class"] == "inside"
    assert "notes.md" not in json.dumps(payload["tool_access"])


def test_a_shell_call_is_classed_command_with_the_longest_declared_prefix(repo: Path) -> None:  # HUM-AC19
    payload, rec = fixture(repo, "C-3", [call("Bash", "shell", "git status --short")], ("Bash",),
                           commands=("git",), allow=("git status",))
    e = entry(payload, "Bash")
    assert e["class"] == "command" and e["prefix"] == "git status"
    assert "--short" not in json.dumps(payload["tool_access"]) and "--short" not in json.dumps(rec["tool_access"])


def test_a_shell_call_with_no_declared_prefix_is_undeclared(repo: Path) -> None:  # HUM-AC19
    payload, _ = fixture(repo, "C-4", [call("Bash", "shell", "rm -rf build")], ("Bash",), commands=("git",))
    e = entry(payload, "Bash")
    assert e["class"] == "command" and e["prefix"] == "undeclared"
    assert "rm" not in json.dumps(payload["tool_access"])


def test_a_shell_call_with_no_recorded_command_line_is_undeclared(repo: Path) -> None:  # HUM-AC19
    payload, _ = fixture(repo, "C-5", [call("Bash", "shell", None)], ("Bash",), commands=("git",))
    e = entry(payload, "Bash")
    assert e["class"] == "command" and e["prefix"] == "undeclared"


def test_calls_with_no_path_or_command_are_unclassified(repo: Path) -> None:  # HUM-AC19
    for i, c in enumerate([call("Glob", "list", "src/**/*.py"), call("Grep", "search", "TODO"),
                           call("Read", "read", None)]):
        payload, _ = fixture(repo, f"C-6{i}", [c], (c.name,))
        assert entry(payload, c.name)["class"] == "unclassified", c.name


def test_a_declared_call_that_names_no_path_is_unclassified(repo: Path) -> None:  # HUM-AC19
    cases = [("WebFetch", "web_fetch", "web_fetch", "https://example.com/page"),
             ("WebSearch", "web_search", "web_search", "how to fix it"),
             ("Agent", "subagent", "subagent", "review the change"),
             ("mcp__srv__tool", "mcp", "mcp:srv/tool", "srv/tool")]
    for i, (name, capability, declared, target) in enumerate(cases):
        tools = ("read", "write", "shell", "list", "search", declared)
        payload, _ = fixture(repo, f"C-12{i}", [call(name, capability, target)], (name,), tools=tools)
        e = entry(payload, name)
        assert e["class"] == "unclassified" and "path_class" not in e, name


def test_a_name_with_no_failed_call_is_unclassified(repo: Path) -> None:  # HUM-AC19
    payload, _ = fixture(repo, "C-7", [call("Read", "read", OUT, ok=True)], ("Read",))
    assert entry(payload, "Read")["class"] == "unclassified"
    payload, _ = fixture(repo, "C-8", [call("Bash", "shell", "ls", n=0)], ("Read",))
    assert entry(payload, "Read")["class"] == "unclassified"


def test_the_first_failed_call_of_the_name_decides(repo: Path) -> None:  # HUM-AC19
    calls = [call("Read", "read", "a.md", ok=True, n=0), call("Read", "read", OUT, n=1), call("Read", "read", "b.md", n=2)]
    payload, _ = fixture(repo, "C-9", calls, ("Read",))
    assert entry(payload, "Read")["class"] == "outside_workspace"


def test_an_undeclared_tool_keeps_its_class(repo: Path) -> None:  # HUM-AC19
    payload, _ = fixture(repo, "C-10", [call("Read", "read", OUT)], ("Read",), tools=("write",))  # `read` not declared
    e = entry(payload, "Read")
    assert e["class"] == "undeclared_tool" and "path_class" not in e


def test_an_unreadable_journal_is_unclassified(repo: Path, monkeypatch: Any) -> None:  # HUM-AC19
    from tempergraph.run import nodes

    def boom(folder: Path) -> Any:
        raise OSError("unreadable")

    monkeypatch.setattr(nodes, "read_session", boom)
    payload, _ = fixture(repo, "C-11", [call("Read", "read", OUT)], ("Read",))
    assert entry(payload, "Read")["class"] == "unclassified"


def test_the_pause_offers_the_fix_of_the_class(repo: Path) -> None:  # RST-AC8
    outside, _ = fixture(repo, "D-1", [call("Read", "read", OUT)], ("Read",))
    fix = entry(outside, "Read")["fix"]
    assert "retry" in fix and "--grant" not in fix
    shell, _ = fixture(repo, "D-2", [call("Bash", "shell", "make all")], ("Bash",), commands=("git",))
    assert "--allow-command" in entry(shell, "Bash")["fix"]


def test_the_payload_and_the_pause_record_hold_the_class_facts_and_the_cause_follows(repo: Path) -> None:  # EVT-AC13
    payload, rec = fixture(repo, "E-1", [call("Read", "read", OUT)], ("Read",))
    for e in (entry(payload, "Read"), next(t for t in rec["tool_access"] if t["name"] == "Read")):
        assert e["capability"] == "read" and e["class"] == "outside_workspace" and e["path_class"] == "outside"
    assert OUT not in json.dumps(rec["tool_access"])
    assert ("build", "tool_access:outside_workspace") in causes_of(repo, "E-1")
    payload, rec = fixture(repo, "E-2", [call("Bash", "shell", "make all")], ("Bash",), commands=("git",))
    rec_e = next(t for t in rec["tool_access"] if t["name"] == "Bash")
    assert rec_e["prefix"] == "undeclared" and "make" not in json.dumps(rec["tool_access"])
