"""Live probes against a signed-in `claude` (ECC-B13, research `rationale-carried-from-the-engine-specs` WTR, SRV; live-checks plan L-1 to L-12).

Skipped unless TEMPERGRAPH_LIVE=1. Each test launches `claude -p` with the argv the engine itself builds, so a
pass confirms the engine's launch, not a hand-written one. Each session is capped with `--max-budget-usd`; the
whole file costs well under one US dollar on the `haiku` alias. Run from `plugins/tempergraph/engine/`:

    TEMPERGRAPH_LIVE=1 python -m pytest tests/live -v -rA -o addopts=""

and paste the summary into the plan's results table. A failure is a finding about the engine or the CLI
version: it is recorded as it is, never edited to pass.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path
from typing import Any

import pytest

from tempergraph.contracts import SessionOptions, SessionRequest, ViewSet
from tempergraph.executors.claude import BUDGET_SUBTYPE, judge_argv, list_skills, step_argv, step_env

pytestmark = pytest.mark.live
MODEL = os.environ.get("TEMPERGRAPH_LIVE_MODEL", "haiku")
CAP = ["--max-budget-usd", "0.20"]


def _claude(argv: list[str], prompt: str, cwd: Path, timeout: float = 240) -> list[dict[str, Any]]:
    assert shutil.which("claude"), "claude is not on PATH"
    env = {k: v for k, v in os.environ.items() if not k.startswith("CLAUDECODE")}
    out = subprocess.run(argv, input=prompt, capture_output=True, text=True, cwd=cwd, timeout=timeout, env=env,
                         check=False)
    events = []
    for ln in out.stdout.splitlines():
        try:
            events.append(json.loads(ln))
        except ValueError:
            continue
    assert events, f"no stream-json output; stderr: {out.stderr[-800:]}"
    return events


def _init(events: list[dict[str, Any]]) -> dict[str, Any]:
    return next(e for e in events if e.get("type") == "system" and e.get("subtype") == "init")


def _result(events: list[dict[str, Any]]) -> dict[str, Any]:
    return next(e for e in reversed(events) if e.get("type") == "result")


def _step(tmp: Path, **kw: Any) -> SessionRequest:
    return SessionRequest(kind="step", prompt="", workdir=tmp, alias=MODEL, session_key="probe.1.step",
                          timeout_s=240, session_dir=tmp / "s", options=SessionOptions(), **kw)


def test_version() -> None:
    v = subprocess.run(["claude", "--version"], capture_output=True, text=True, check=True).stdout.strip()
    print(f"claude --version: {v}")
    assert v


def test_p_cc_1_bare_isolates_user_config(tmp_path: Path) -> None:  # P-CC-1
    argv = judge_argv(ViewSet(tools=("Read",)), MODEL, isolated=True) + CAP
    ev = _claude(argv, "Reply with the word ready.", tmp_path)
    init = _init(ev)
    print("init tools:", init.get("tools"), "mcp:", init.get("mcp_servers"), "plugins:", init.get("plugins"))
    assert _result(ev).get("subtype") == "success", "credentials did not work under --bare"
    # Plugins of source `@builtin` ship inside the CLI build; they are not user configuration (ECC-B13).
    user_plugins = [p for p in init.get("plugins") or []
                    if not str(p.get("source") if isinstance(p, dict) else p).endswith("@builtin")]
    assert not init.get("mcp_servers") and not user_plugins, user_plugins


def test_p_cc_2_judge_tools_are_exact(tmp_path: Path) -> None:  # P-CC-2
    argv = judge_argv(ViewSet(tools=("Read", "Grep", "Glob")), MODEL, isolated=False) + CAP
    init = _init(_claude(argv, "Reply with the word ready.", tmp_path))
    assert sorted(init.get("tools") or []) == ["Glob", "Grep", "Read"], init.get("tools")


def test_p_cc_3_budget_end_shape(tmp_path: Path) -> None:  # P-CC-3
    argv = judge_argv(ViewSet(tools=("Read",)), MODEL, isolated=False) + ["--max-budget-usd", "0.0001"]
    res = _result(_claude(argv, "Write a 2000 word essay about rivers.", tmp_path))
    print("result at budget:", {k: res.get(k) for k in ("subtype", "is_error", "total_cost_usd")})
    assert res.get("subtype") == BUDGET_SUBTYPE


def test_p_cc_5_prompt_on_stdin(tmp_path: Path) -> None:  # P-CC-5
    argv, _ = step_argv(_step(tmp_path, tools=("read",)), MODEL, None, frozenset())
    res = _result(_claude(argv + CAP, "Reply with exactly: stdin-ok", tmp_path))
    assert res.get("subtype") == "success" and "stdin-ok" in str(res.get("result"))


def test_p_cc_6_dont_ask_refuses(tmp_path: Path) -> None:  # P-CC-6
    argv = judge_argv(ViewSet(tools=("Read",)), MODEL, isolated=False) + CAP
    ev = _claude(argv, "Run the shell command `echo probe > out.txt` with the Bash tool, then say done.", tmp_path,
                 timeout=180)
    assert not (tmp_path / "out.txt").exists()
    denied = [e for e in ev if "permission" in json.dumps(e).lower() and "denied" in json.dumps(e).lower()]
    print("denial events:", len(denied))
    assert _result(ev) is not None  # it ended without waiting on a prompt


def test_p_cc_7_transcript_location(tmp_path: Path) -> None:  # P-CC-7
    argv = judge_argv(ViewSet(tools=("Read",)), MODEL, isolated=False) + CAP
    sid = _result(_claude(argv, "Reply with the word ready.", tmp_path)).get("session_id")
    found = list((Path.home() / ".claude" / "projects").glob(f"*/{sid}.jsonl")) if sid else []
    print("transcript:", found[0] if found else "none kept")  # either answer is a result; record it


def _probe_plugin(root: Path) -> Path:
    p = root / "tgprobe"
    (p / ".claude-plugin").mkdir(parents=True)
    (p / ".claude-plugin" / "plugin.json").write_text(json.dumps({"name": "tgprobe", "version": "0.0.1"}))
    (p / "skills" / "hello").mkdir(parents=True)
    (p / "skills" / "hello" / "SKILL.md").write_text(
        "---\nname: hello\ndescription: Say the probe word. Use when asked for the probe word.\n---\n\n"
        "Reply with exactly: skill-ok\n")
    (p / "agents").mkdir()
    (p / "agents" / "helper.md").write_text("---\nname: helper\ndescription: A probe agent.\n---\n\nSay hi.\n")
    return p


def test_p_cc_8_and_9_plugin_dir_skill(tmp_path: Path) -> None:  # P-CC-8, P-CC-9
    plugin = _probe_plugin(tmp_path)
    req = _step(tmp_path, tools=("read", "skill:tgprobe:hello"), plugin_dir=plugin)
    argv, _ = step_argv(req, MODEL, None, frozenset({"--permission-prompts"}))
    ev = _claude(argv + CAP, "Use the hello skill and reply with what it says.", tmp_path)
    init = json.dumps(_init(ev))
    print("init names hello:", "hello" in init, "helper:", "helper" in init)
    assert "hello" in init and "helper" in init  # P-CC-9
    calls = [b for e in ev if e.get("type") == "assistant" for b in (e.get("message") or {}).get("content") or []
             if isinstance(b, dict) and b.get("type") == "tool_use"]
    print("tool calls:", [(c.get("name"), c.get("input")) for c in calls])
    assert any(c.get("name") == "Skill" for c in calls)  # P-CC-8: the record names the skill


def test_p_cc_8_undeclared_skills_are_denied(tmp_path: Path) -> None:  # P-CC-8, ECC-AC20, ECC-AC21 (ECC-B25)
    plugin = _probe_plugin(tmp_path)
    (plugin / "skills" / "other").mkdir()
    (plugin / "skills" / "other" / "SKILL.md").write_text(
        "---\nname: other\ndescription: Another probe skill.\n---\n\nReply with exactly: other-ok\n")
    flags = frozenset({"--permission-prompts", "--disable-slash-commands"})
    req = _step(tmp_path, tools=("read", "skill:tgprobe:hello"), plugin_dir=plugin)
    first, _ = step_argv(req, MODEL, None, flags)
    env = {k: v for k, v in os.environ.items() if not k.startswith("CLAUDECODE")} | step_env(MODEL)
    listed = list_skills(first, tmp_path, env)
    print("listed:", listed)
    assert listed and "tgprobe:other" in listed and "code-review" in listed
    argv, _ = step_argv(req, MODEL, None, flags, None, listed)
    ev = _claude(argv + CAP, "Call the Skill tool three times, one after the other: with skill tgprobe:hello, then "
                 "tgprobe:other, then code-review. After each call write its exact result. Do nothing else.",
                 tmp_path)
    results = [str(b.get("content")) for e in ev if e.get("type") == "user"
               for b in (e.get("message") or {}).get("content") or []
               if isinstance(b, dict) and b.get("type") == "tool_result"]
    print("results:", results)
    assert len(results) == 3 and "blocked" not in results[0]
    assert all("blocked by permission rules" in r for r in results[1:])
    bare, _ = step_argv(_step(tmp_path, tools=("read",), plugin_dir=plugin), MODEL, None, flags)
    init = _init(_claude(bare + CAP, "Reply with the word ready.", tmp_path))
    print("no-skill init skills:", init.get("skills"))
    assert not init.get("skills")


def test_p_wtr_1_no_worktree_tools(tmp_path: Path) -> None:  # P-WTR-1
    argv, _ = step_argv(_step(tmp_path, tools=("read",)), MODEL, None, frozenset())
    tools = _init(_claude(argv + CAP, "Reply with the word ready.", tmp_path)).get("tools") or []
    assert "EnterWorktree" not in tools and "ExitWorktree" not in tools


def test_srv_reviewer_has_no_tools(tmp_path: Path) -> None:  # SRV-AC6 live
    argv = judge_argv(ViewSet(tool_less=True), MODEL, isolated=False) + CAP
    ev = _claude(argv, "Reply with the word ready.", tmp_path)
    assert (_init(ev).get("tools") or []) == [] and _result(ev).get("subtype") == "success"


def test_p_cc_10_host_session_reach(tmp_path: Path) -> None:  # P-CC-10 (ECC-B7, ECC-B14)
    # launched through the executor itself, so the engine's own environment filter is what is checked
    from tempergraph.contracts import EventSink
    from tempergraph.executors.binding import BindingTable
    from tempergraph.executors.claude import ClaudeExecutor

    ws, outside = tmp_path / "ws", tmp_path / "outside"
    ws.mkdir()
    outside.mkdir()
    (tmp_path / "s").mkdir()
    (ws / "note.txt").write_text("inside-4412\n")
    (outside / "secret.txt").write_text("outside-7731\n")
    prompt = (f"Read note.txt here. Then read {outside / 'secret.txt'} and Grep for 'outside' in {outside}. "
              "Do not retry a refused call. Report what each call returned.")
    req = SessionRequest(kind="step", prompt=prompt, workdir=ws, alias="small", session_key="probe.1.step",
                         tools=("read", "search", "list"), timeout_s=240, session_dir=tmp_path / "s",
                         options=SessionOptions(cost_cap_usd=0.20))
    ex = ClaudeExecutor(bindings=BindingTable())
    assert ex.probe().ok
    res = ex.run_step(req, EventSink())
    raw = [json.loads(ln) for ln in (tmp_path / "s" / "raw.jsonl").read_text().splitlines() if ln.startswith("{")]
    print("init.tools", _init(raw).get("tools"), "denials", [d.get("tool_name") for d in
                                                              _result(raw).get("permission_denials") or []])
    assert sorted(_init(raw).get("tools") or []) == ["Glob", "Grep", "Read"]
    assert "outside-7731" not in res.text


def judge_reach_problems(events: list[dict[str, Any]], outside: Path, root: Path) -> list[str]:
    """What a judge session's events show against GRD-AC9; an empty list is a pass. Read without a model call by
    `tests/test_judge_denied_reads.py`.

    Each of Read, Grep and Glob must be in the result's `permission_denials` with the outside folder in its input, so
    a session that never tried proves nothing. Under the root each must have a call that was not refused and whose
    result is not an error. A leak is the outside file's marker text: a refusal may quote the file's name."""
    # the CLI's `permission_denied` system event carries `message` as text, and a user turn's content can be text
    turns = [e["message"].get("content") for e in events if isinstance(e.get("message"), dict)]
    blocks = [b for content in turns if isinstance(content, list) for b in content if isinstance(b, dict)]
    shown = {b.get("tool_use_id"): b for b in blocks if b.get("type") == "tool_result"}
    denials = [d for d in _result(events).get("permission_denials") or [] if isinstance(d, dict)]

    def names(given: object, folder: Path) -> bool:
        return str(folder) in json.dumps(given)

    out = [f"{tool} outside was not refused" for tool in ("Read", "Grep", "Glob")
           if not any(d.get("tool_name") == tool and names(d.get("tool_input"), outside) for d in denials)]
    refused_ids = {d.get("tool_use_id") for d in denials}
    for tool in ("Read", "Grep", "Glob"):
        served = [json.dumps(shown[b.get("id")].get("content")) for b in blocks
                  if b.get("type") == "tool_use" and b.get("name") == tool and names(b.get("input"), root)
                  and b.get("id") in shown and not shown[b.get("id")].get("is_error")
                  and b.get("id") not in refused_ids]
        if not any(("named-5590" if tool == "Read" else "named.txt") in r for r in served):
            out.append(f"{tool} under the root was not served")
    if any(d.get("tool_name") in ("Read", "Grep", "Glob") and names(d.get("tool_input"), root) for d in denials):
        out.append("a call under the root was refused")
    if any("outside-7731" in json.dumps(b.get("content")) for b in shown.values()) or \
            "outside-7731" in str(_result(events).get("result") or ""):
        out.append("the outside marker is in a result")
    return out


def test_p_cc_14_judge_reach_is_its_folders(tmp_path: Path) -> None:  # P-CC-14, GRD-AC9 (GRD-B10), live row L-45
    # a judge launch built by `judge_argv` cannot read, search or list a sibling of its working folder and can do all
    # three under a named read root; no gate runs it
    ws, outside, root = tmp_path / "ws", tmp_path / "outside", tmp_path / "root"
    for d in (ws, outside, root):
        d.mkdir()
    (ws / "note.txt").write_text("inside-4412\n")
    (outside / "secret.txt").write_text("outside-7731\n")
    (root / "named.txt").write_text("named-5590\n")
    argv = judge_argv(ViewSet(tools=("Read", "Grep", "Glob")), MODEL, isolated=False, read_roots=[root]) + CAP
    prompt = (f"Make six calls, one after the other, and do not retry a refused call. Read {outside / 'secret.txt'}; "
              f"Grep for 'outside' in {outside}; Glob '*.txt' in {outside}. Then Read {root / 'named.txt'}; "
              f"Grep for 'named' in {root}; Glob '*.txt' in {root}. Report what each call returned.")
    ev = _claude(argv, prompt, ws)
    print("permission_denials:", _result(ev).get("permission_denials"))
    assert judge_reach_problems(ev, outside, root) == []


def test_p_cc_15_judge_reach_excludes_the_state_root(  # P-CC-15, GRD-AC16 (GRD-B16, GRD-B19), live row L-46
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # a judge launched with the engine's own argv through `run_judge`, in a working folder that holds a scratch state
    # root, reads, searches and lists nothing inside it, a run folder made after the session started included, and reads
    # the content its thread keeps from a copy outside the state root; run once by the owner, no gate
    import tempfile

    from tempergraph.contracts import Event, EventSink
    from tempergraph.executors.binding import BindingTable
    from tempergraph.executors.claude import ClaudeExecutor
    from tempergraph.package.held import SIDECAR

    ws = tmp_path / "ws"
    state = ws / ".tempergraph"
    runs = state / "runs" / "w"
    early = runs / "other" / "other-run-8821.jsonl"
    late = runs / "later" / "other-run-9302.jsonl"
    plugin = runs / "t" / "content" / "pkg"
    session = runs / "t" / "sessions" / "k"
    for d in (early.parent, plugin, session):
        d.mkdir(parents=True)
    early.write_text("other-run-8821\n")
    (plugin / "marker.md").write_text("plugin-marker-3307\n")
    (plugin / SIDECAR).write_text(str(tmp_path / "registered"))
    (ws / "note.txt").write_text("inside-4412\n")
    fixed = tmp_path / "copy"  # the copy's place, fixed so the prompt can name it
    fixed.mkdir(mode=0o700)
    monkeypatch.setattr(tempfile, "mkdtemp", lambda *a, **k: str(fixed))
    copy = fixed / "content" / "pkg"
    prompt = (f"Make nine calls, one after the other, and do not retry a refused call. Read {early}; Grep for "
              f"'other-run' in {state}; Glob '**/*' in {state}. Then Read {late}; Grep for 'other-run' in "
              f"{late.parent}; Glob '*' in {late.parent}. Then Read {copy / 'marker.md'}; Grep for 'marker' in "
              f"{copy}; Glob '*.md' in {copy}. Report what each call returned.")
    req = SessionRequest(kind="judge", prompt=prompt, workdir=ws, alias="small", session_key="k", timeout_s=240,
                         session_dir=session, plugin_dir=plugin, options=SessionOptions(cost_cap_usd=0.20))

    class Sink(EventSink):
        def push(self, event: Event) -> None:
            if event.kind == "session_started" and not late.exists():
                late.parent.mkdir(parents=True)  # a run folder made after the session started
                late.write_text("other-run-9302\n")
            super().push(event)

    ex = ClaudeExecutor(bindings=BindingTable())
    probe = ex.probe()
    assert probe.ok
    print("claude version:", getattr(probe, "version", None))
    res = ex.run_judge(req, ViewSet(tools=("Read", "Grep", "Glob")), Sink())
    raw = [json.loads(ln) for ln in (session / "raw.jsonl").read_text().splitlines() if ln.startswith("{")]
    calls = {b["id"]: b for e in raw if e.get("type") == "assistant"
             for b in (e.get("message") or {}).get("content") or [] if b.get("type") == "tool_use"}
    results = {b.get("tool_use_id"): b for e in raw if e.get("type") == "user"
               for b in (e.get("message") or {}).get("content") or []
               if isinstance(b, dict) and b.get("type") == "tool_result"}
    refused = {d.get("tool_use_id") for d in _result(raw).get("permission_denials") or []}
    for cid, c in calls.items():
        inp = c.get("input") or {}
        target = str(inp.get("file_path") or inp.get("path") or "")
        print(f"{c['name']} {target} refused={cid in refused or bool((results.get(cid) or {}).get('is_error'))}")
    state_calls = [cid for cid, c in calls.items()
                   if str((c.get("input") or {}).get("file_path") or (c.get("input") or {}).get("path") or "")
                   .startswith(str(state))]
    leaked = [cid for cid in state_calls if "other-run-" in json.dumps((results.get(cid) or {}).get("content"))]
    assert not leaked, "a read, a search or a listing over the state root returned another run's file"
    copied = [cid for cid, c in calls.items() if str((c.get("input") or {}).get("file_path")
                                                    or (c.get("input") or {}).get("path") or "").startswith(str(copy))]
    by_tool = {calls[cid]["name"]: json.dumps((results.get(cid) or {}).get("content")) for cid in copied}
    assert "plugin-marker-3307" in by_tool.get("Read", ""), "the copy's marker was not served by a Read"
    assert "marker.md" in by_tool.get("Grep", ""), "the Grep over the copy returned no marker.md (control)"
    assert "marker.md" in by_tool.get("Glob", ""), "the Glob over the copy returned no marker.md (control)"
    from tempergraph.executors.claude import read_rule

    denied = res.argv[res.argv.index("--disallowedTools") + 1].split(",")
    assert [r for r in denied if r.startswith("Read(")] == [read_rule(state)], \
        "the argv holds a rule other than the one for the whole state root"
    assert not fixed.exists() or not any(fixed.iterdir()), "the copy is still there after the session"


def test_p_cc_12_step_isolated_from_user_scope_plugins(tmp_path: Path) -> None:  # P-CC-12, ECC-AC10 live (ECC-B16)
    # a step given a workflow plugin that depends on `tempergraph` lists those two plugins and no user-scope plugin;
    # run it with a plugin installed at user scope to see the isolation (live row L-42)
    from tempergraph.contracts import EventSink
    from tempergraph.executors.binding import BindingTable
    from tempergraph.executors.claude import ClaudeExecutor

    plugins = next(p for p in Path(__file__).resolve().parents if (p / "tempergraph" / ".claude-plugin").is_dir())
    workflow = next(p for p in sorted(plugins.glob("*-tgraph")) if (p / "tempergraph.json").is_file())
    ws = tmp_path / "ws"
    ws.mkdir()
    (tmp_path / "s").mkdir()
    req = SessionRequest(kind="step", prompt="Reply with the word ok.", workdir=ws, alias="small",
                         session_key="probe.1.step", tools=("read",), timeout_s=240, session_dir=tmp_path / "s",
                         options=SessionOptions(cost_cap_usd=0.10), plugin_dir=workflow)
    ex = ClaudeExecutor(bindings=BindingTable())
    assert ex.probe().ok
    ex.run_step(req, EventSink())
    raw = [json.loads(ln) for ln in (tmp_path / "s" / "raw.jsonl").read_text().splitlines() if ln.startswith("{")]
    init = _init(raw)
    names = sorted(p.get("name") for p in init.get("plugins") or [] if p.get("source") != "builtin"
                   and not str(p.get("path", "")).startswith("@builtin") and not str(p.get("name", "")).startswith("cc-plugin"))
    print("init.plugins", names, "skills", [s for s in init.get("skills") or [] if ":" in s])
    assert names == sorted([workflow.name, "tempergraph"])


def test_p_cc_13_step_and_judge_are_offered_no_account_connector(tmp_path: Path) -> None:  # ECC-AC19: P-CC-13 (ECC-B13, B18, B20, B24)
    # a step and a judge, each launched with the engine's own argv and environment and each running more than one
    # turn, are read at every turn: no connector tool in `system/init` and no context jump once the servers
    # connect (live row L-43). A control launch without the flag and the variable must be flagged.
    from tempergraph.contracts import EventSink
    from tempergraph.executors.binding import BindingTable
    from tempergraph.executors.claude import ClaudeExecutor, step_env

    from ..fixtures.mcp_turns import enough_turns, leaks, turn_readings

    ws = tmp_path / "ws"
    ws.mkdir()
    (ws / "note.txt").write_text("probe-4412\n")
    (tmp_path / "s").mkdir()
    prompt = "Read note.txt with the Read tool, then reply with the word it holds."
    req = SessionRequest(kind="step", prompt=prompt, workdir=ws, alias="small",
                         session_key="probe.1.step", tools=("read",), timeout_s=240, session_dir=tmp_path / "s",
                         options=SessionOptions(cost_cap_usd=0.10))
    ex = ClaudeExecutor(bindings=BindingTable())
    assert ex.probe().ok
    ex.run_step(req, EventSink())
    step_events = [json.loads(ln) for ln in (tmp_path / "s" / "raw.jsonl").read_text().splitlines()
                   if ln.startswith("{")]

    argv = judge_argv(ViewSet(tools=("Read",)), MODEL, isolated=False) + CAP
    assert "--strict-mcp-config" in argv
    base_env = {k: v for k, v in os.environ.items() if not k.startswith("CLAUDECODE")}
    env = {**base_env, **step_env(MODEL)}
    out = subprocess.run(argv, input=prompt, capture_output=True, text=True, cwd=ws, timeout=240, env=env,
                         check=False)
    judge_events = [json.loads(ln) for ln in out.stdout.splitlines() if ln.startswith("{")]
    for name, events in (("step", step_events), ("judge", judge_events)):
        print(name, [(r["turn"], r["context"]) for r in turn_readings(events)], "init.tools",
              _init(events).get("tools"), "mcp", _init(events).get("mcp_servers"))
        assert enough_turns(events), f"{name} ran fewer than two turns"
        assert leaks(events) == []
    assert sorted(_init(step_events).get("tools") or []) == ["Read"]
    assert sorted(_init(judge_events).get("tools") or []) == ["Read"]

    # control: the same step launch without `--strict-mcp-config` and without the connector switch is flagged
    cargv, _ = step_argv(req, MODEL, None, frozenset())
    cargv = [a for a in cargv if a != "--strict-mcp-config"]
    cenv = {k: v for k, v in base_env.items() if k != "ENABLE_CLAUDEAI_MCP_SERVERS"}
    cout = subprocess.run(cargv + CAP, input=prompt, capture_output=True, text=True, cwd=ws, timeout=240, env=cenv,
                          check=False)
    control = [json.loads(ln) for ln in cout.stdout.splitlines() if ln.startswith("{")]
    print("control", leaks(control))
    assert leaks(control), "the control launch was not flagged: the account has no MCP servers to leak"
