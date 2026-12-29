"""The `claude` executor (ECC-B1 to B5, ECC-AC1 to AC-4; SEC-B1)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from tempergraph.contracts import (
    EventSink,
    InfraCause,
    SessionOptions,
    SessionRequest,
    SessionResult,
    ViewSet,
)
from tempergraph.executors.binding import Binding, BindingError, BindingTable, load
from tempergraph.executors.claude import (
    ClaudeExecutor,
    classify,
    judge_argv,
    parse_line,
    step_argv,
    step_env,
)
from tempergraph.executors.launcher import RawOutcome
from tempergraph.executors.session import summarize

from .fixtures import streams as S

FLAGS = frozenset({"--permission-prompts"})


def req(tmp_path: Path, **kw: object) -> SessionRequest:
    fields: dict[str, object] = {"kind": "step", "prompt": "Write notes.", "workdir": tmp_path, "alias": "medium",
                                 "session_key": "draft.1.step"}
    fields.update(kw)
    return SessionRequest(**fields)  # type: ignore[arg-type]


def flag(argv: list[str], name: str) -> str | None:
    return argv[argv.index(name) + 1] if name in argv else None


# -- argv (ECC-B8, ECC-B9, ECC-B10) ----------------------------------------------------------------------


def test_declared_shell_in_engine_worktree(tmp_path: Path) -> None:
    r = req(tmp_path, tools=("read", "edit", "shell"), commands=("pytest", "git status"), in_engine_worktree=True)
    argv, _ = step_argv(r, "sonnet", None, FLAGS)
    assert flag(argv, "--permission-mode") == "acceptEdits"
    rules = flag(argv, "--allowedTools")
    assert rules == "Read(./**),Edit(./**),Bash(pytest *),Bash(git status *)"  # ECC-B1, ECC-B7
    assert "/" not in rules.replace("./**", "")
    assert flag(argv, "--disallowedTools") == "EnterWorktree,ExitWorktree"
    assert flag(argv, "--permission-prompts") == "none"
    assert argv[:5] == ["claude", "-p", "--output-format", "stream-json", "--verbose"]


def test_in_place_has_default_mode_and_no_write_rules(tmp_path: Path) -> None:
    argv, _ = step_argv(req(tmp_path, tools=("read", "write")), "sonnet", None, frozenset())
    assert flag(argv, "--permission-mode") == "default"
    assert flag(argv, "--allowedTools") == "Read(./**)"  # ECC-B7: the read rule stays inside the workspace
    assert "--permission-prompts" not in argv  # only when the probe saw the flag


def test_tool_names_and_rules_stay_apart(tmp_path: Path) -> None:
    r = req(tmp_path, tools=("read", "shell", "mcp:tracker/get_issue"), commands=("pytest",), enforce_tools=True)
    argv, _ = step_argv(r, "sonnet", None, FLAGS)
    assert flag(argv, "--tools") == "Read,Bash"  # names only (ECC-B2)
    assert "(" not in flag(argv, "--tools")
    assert flag(argv, "--allowedTools") == "Read(./**),Bash(pytest *),mcp__tracker__get_issue"


def test_options_and_inherit(tmp_path: Path) -> None:
    o = SessionOptions(effort="high", cost_cap_usd=2.5, fallback_alias="small", turn_cap=30)
    argv, applied = step_argv(req(tmp_path, alias="inherit", options=o), None, "haiku", FLAGS)
    assert "--model" not in argv
    assert (flag(argv, "--effort"), flag(argv, "--max-budget-usd"), flag(argv, "--fallback-model"),
            flag(argv, "--max-turns")) == ("high", "2.50", "haiku", "30")
    assert applied == ("effort", "cost_cap_usd", "fallback_alias", "turn_cap")


def test_judge_launch_is_read_only(tmp_path: Path) -> None:
    argv = judge_argv(ViewSet(tools=("Read", "Grep", "Glob")), "opus", isolated=False)
    assert flag(argv, "--tools") == "Read,Grep,Glob"
    assert flag(argv, "--permission-mode") == "dontAsk"
    assert flag(argv, "--disallowedTools") == "mcp__*"
    assert "--strict-mcp-config" in argv  # ECC-B18
    assert flag(argv, "--setting-sources") == ""
    for bad in ("Write", "Edit", "Bash", "--fallback-model", "--resume", "--continue", "acceptEdits"):
        assert all(bad not in a for a in argv)  # ECC-AC4
    assert "--bare" in judge_argv(ViewSet(), None, isolated=True)


def test_ecc_ac7_judge_launch_with_mcp_views_is_strict_and_private(tmp_path: Path) -> None:
    # ECC-AC7 (ECC-B3, ECC-B10): `--tools` holds the built-in views only; the MCP views come from a private strict config
    views = ViewSet(tools=("Read", "Grep", "Glob", "mcp__tracker__get_issue"))
    cfg = tmp_path / "mcp.json"
    argv = judge_argv(views, "opus", isolated=False, mcp_config=cfg)
    assert flag(argv, "--tools") == "Read,Grep,Glob"
    assert "--strict-mcp-config" in argv and flag(argv, "--mcp-config") == str(cfg)
    assert flag(argv, "--permission-mode") == "dontAsk"
    assert "--disallowedTools" not in argv and all("mcp__*" not in a for a in argv)
    assert flag(argv, "--allowedTools") == "Read(./**),mcp__tracker__get_issue"  # ECC-AC4: a path rule, the MCP names
    for bad in ("Write", "Edit", "Bash", "--fallback-model", "--resume", "--continue", "acceptEdits"):
        assert all(bad not in a for a in argv)  # ECC-AC4
    # no private config path (no proxiable server): the launch is the read-only one of today
    plain = judge_argv(views, "opus", isolated=False)
    assert flag(plain, "--tools") == "Read,Grep,Glob" and flag(plain, "--disallowedTools") == "mcp__*"
    assert "--mcp-config" not in plain and "--strict-mcp-config" in plain


def test_ecc_ac6_tools_sent_on_every_step_launch(tmp_path: Path) -> None:
    # ECC-AC6 (ECC-B8, ECC-B14): `--tools` follows the declared tools whether or not enforcement is set
    shell = req(tmp_path, tools=("read", "shell"), commands=("pytest",), enforce_tools=False)
    argv, _ = step_argv(shell, "sonnet", None, FLAGS)
    assert flag(argv, "--tools") == "Read,Bash"
    preview = req(tmp_path, tools=("read",), commands=("tempergraph self-check draft.1.step",), enforce_tools=False)
    argv, _ = step_argv(preview, "sonnet", None, FLAGS)
    assert flag(argv, "--tools") == "Read,Bash"
    assert flag(argv, "--allowedTools") == "Read(./**),Bash(tempergraph self-check draft.1.step)"  # the one Bash rule
    argv, _ = step_argv(req(tmp_path, tools=(), enforce_tools=False), "sonnet", None, FLAGS)
    assert "--tools" in argv and flag(argv, "--tools") == ""  # no tool: an empty value, not an absent flag
    mcp = req(tmp_path, tools=("read", "mcp:tracker/get_issue"), enforce_tools=True)
    argv, _ = step_argv(mcp, "sonnet", None, FLAGS, tmp_path / "mcp.json")
    assert flag(argv, "--tools") == "Read" and "--strict-mcp-config" in argv  # as before


def test_ecc_ac6_no_launch_sends_add_dir(tmp_path: Path) -> None:
    # ECC-AC6 (ECC-B14): no step and no judge argv holds `--add-dir`
    o = SessionOptions(effort="high", cost_cap_usd=2.5, fallback_alias="small", turn_cap=30)
    full = req(tmp_path, tools=("read", "edit", "shell", "mcp:tracker/get_issue"), commands=("pytest",),
               in_engine_worktree=True, enforce_tools=True, options=o, plugin_dir=tmp_path / "plugin")
    argv, _ = step_argv(full, "sonnet", "haiku", FLAGS | {"--tools"}, tmp_path / "mcp.json")
    assert "--add-dir" not in argv and all("add-dir" not in a for a in argv)
    for judge in (judge_argv(ViewSet(tools=("Read", "Grep", "Glob")), "opus", isolated=False),
                  judge_argv(ViewSet(tools=("Read",)), None, isolated=True),
                  judge_argv(ViewSet(tool_less=True), "opus", isolated=False)):
        assert all("add-dir" not in a for a in judge)


def test_step_env() -> None:
    # ECC-AC15 (ECC-B9, ECC-B20): the account-connector switch is always off, whatever the host holds
    off = {"ENABLE_CLAUDEAI_MCP_SERVERS": "false"}
    assert step_env("sonnet", host={}) == {"CLAUDE_BASH_MAINTAIN_PROJECT_WORKING_DIR": "1",
                                           "CLAUDE_CODE_SUBAGENT_MODEL": "sonnet", **off}
    assert step_env(None, host={"CLAUDE_BASH_MAINTAIN_PROJECT_WORKING_DIR": "0"}) == off
    assert step_env(None, host={"CLAUDE_BASH_MAINTAIN_PROJECT_WORKING_DIR": "0",
                                "ENABLE_CLAUDEAI_MCP_SERVERS": "true"}) == off


def test_ecc_ac12_a_step_and_a_retry_are_strict_and_name_a_config_only_with_an_mcp_tool(tmp_path: Path) -> None:
    # ECC-AC12 (ECC-B8, ECC-B18)
    cfg = tmp_path / "mcp.json"
    for enforce in (False, True):
        for tools, has_mcp in ((("read",), False), (("read", "mcp:tracker/get_issue"), True)):
            for kind in ("step", "retry"):  # the second build is the retry: a fresh request
                r = req(tmp_path, kind=kind, tools=tools, enforce_tools=enforce)
                argv, _ = step_argv(r, "sonnet", None, FLAGS, cfg)
                assert "--strict-mcp-config" in argv
                if has_mcp:
                    assert flag(argv, "--mcp-config") == str(cfg)
                else:
                    assert "--mcp-config" not in argv
    argv, _ = step_argv(req(tmp_path, tools=("read", "mcp:tracker/get_issue")), "sonnet", None, FLAGS)
    assert "--strict-mcp-config" in argv and "--mcp-config" not in argv  # no path given: strict, no config


def test_ecc_ac13_a_judge_with_no_mcp_view_is_strict_and_denies_mcp_tools(tmp_path: Path) -> None:
    # ECC-AC13 (ECC-B10, ECC-B18)
    for views in (ViewSet(tools=("Read", "Grep", "Glob")), ViewSet(tools=("Read", "mcp__tracker__get_issue"))):
        for isolated in (False, True):
            argv = judge_argv(views, "opus", isolated=isolated)
            assert "--strict-mcp-config" in argv
            assert flag(argv, "--disallowedTools") == "mcp__*"
            assert "--mcp-config" not in argv


def _rules(argv: list[str]) -> list[str]:
    held = flag(argv, "--allowedTools")
    return held.split(",") if held else []


def _read_rule(d: Path) -> str:
    return f"Read(/{d.resolve().as_posix()}/**)"


@pytest.mark.parametrize("tools", [("Read", "Grep", "Glob"), ("Read",), ("Grep",)])
def test_ecc_ac4_grd_ac12_judge_rules_hold_paths_and_never_a_bare_tool(tmp_path: Path, tools: tuple[str, ...]) -> None:
    # ECC-AC4, GRD-AC12 (ECC-B10, GRD-B10): `Read(./**)`, a rule for each folder in the step's form, then the MCP names
    plug, root = tmp_path / "plug", tmp_path / "root"
    views = ViewSet(tools=(*tools, "mcp__tracker__get_issue"))
    plain = ViewSet(tools=tools)
    for v, cfg in ((plain, None), (views, tmp_path / "mcp.json")):
        argv = judge_argv(v, "opus", isolated=False, mcp_config=cfg, plugins=[plug], read_roots=[root])
        names = ["mcp__tracker__get_issue"] if cfg else []
        assert _rules(argv) == ["Read(./**)", _read_rule(plug), _read_rule(root), *names]
        assert not {"Read", "Grep", "Glob"} & set(_rules(argv))
        assert flag(argv, "--tools") == ",".join(tools)
        assert flag(argv, "--permission-mode") == "dontAsk" and "--strict-mcp-config" in argv
        assert flag(argv, "--setting-sources") == ""
        assert ("--disallowedTools" in argv) is (cfg is None)
        assert "--plugin-dir" not in argv
    bare = judge_argv(plain, "opus", isolated=False)
    assert _rules(bare) == ["Read(./**)"]


def test_ecc_ac4_a_tool_less_judge_sends_no_rule_even_with_folders(tmp_path: Path) -> None:
    # ECC-AC4, GRD-AC13 (SRV-B18)
    argv = judge_argv(ViewSet(tool_less=True), "opus", isolated=False, plugins=[tmp_path], read_roots=[tmp_path])
    assert flag(argv, "--tools") == "" and "--allowedTools" not in argv


def _judge_record(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, **kw: object) -> list[str]:
    rec = tmp_path / "rec.json"
    S.fake_claude(tmp_path, monkeypatch, {"record": str(rec), "lines": [S.init(), S.text("ok"), S.result()]})
    ex = ClaudeExecutor(bindings=BindingTable())
    ex.run_judge(req(tmp_path / "ws", kind="judge", session_dir=tmp_path / "s", **kw),
                 ViewSet(tools=("Read", "Grep", "Glob")), EventSink())
    return _rules(json.loads(rec.read_text())["argv"])


def test_ecc_ac4_a_judge_given_web_views_may_call_them_and_no_read_tool_without_a_path(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # ECC-AC4 (ECC-B10, GRD-B10; RST-B28): a view a person granted beyond read, search and list is allowed by name, so
    # mode `dontAsk` does not refuse it; `Read`, `Grep` and `Glob` stay held to their paths
    from tempergraph.contracts import StepSpec
    from tempergraph.executors.capabilities import CLAUDE
    from tempergraph.run.guard import view_set

    views = view_set(StepSpec(), [], CLAUDE, granted=("web_fetch", "web_search"))
    assert views.tools == ("Read", "Grep", "Glob", "WebFetch", "WebSearch")
    rec = tmp_path / "rec.json"
    S.fake_claude(tmp_path, monkeypatch, {"record": str(rec), "lines": [S.init(), S.text("ok"), S.result()]})
    root = tmp_path / "root"
    (tmp_path / "ws").mkdir()
    ClaudeExecutor(bindings=BindingTable()).run_judge(
        req(tmp_path / "ws", kind="judge", session_dir=tmp_path / "s", read_roots=(root,)), views, EventSink())
    argv = json.loads(rec.read_text())["argv"]
    assert flag(argv, "--tools") == "Read,Grep,Glob,WebFetch,WebSearch"
    assert flag(argv, "--permission-mode") == "dontAsk"
    assert _rules(argv) == ["Read(./**)", _read_rule(root), "WebFetch", "WebSearch"]
    with_mcp = judge_argv(ViewSet(tools=(*views.tools, "mcp__tracker__get_issue")), "opus", isolated=False,
                          mcp_config=tmp_path / "mcp.json")
    assert _rules(with_mcp) == ["Read(./**)", "WebFetch", "WebSearch", "mcp__tracker__get_issue"]
    assert not {"Read", "Grep", "Glob"} & {*_rules(argv), *_rules(with_mcp)}


def _plugin(path: Path, name: str, deps: list[str] | None = None) -> Path:
    (path / ".claude-plugin").mkdir(parents=True)
    meta: dict[str, object] = {"name": name}
    if deps:
        meta["dependencies"] = deps
    (path / ".claude-plugin" / "plugin.json").write_text(json.dumps(meta))
    return path


def test_ecc_ac4_grd_ac12_run_judge_sends_rules_for_plugin_dependency_and_roots(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # ECC-AC4, GRD-AC12 (GRD-B11, GRD-B13)
    (tmp_path / "ws").mkdir()
    plug = _plugin(tmp_path / "market" / "main", "main", ["dep"])
    dep = _plugin(tmp_path / "market" / "dep", "dep")
    root = tmp_path / "root"
    rules = _judge_record(tmp_path, monkeypatch, plugin_dir=plug, read_roots=(root,))
    assert rules == ["Read(./**)", _read_rule(plug), _read_rule(dep), _read_rule(root)]


def test_grd_ac12_run_judge_leaves_out_a_folder_above_the_working_folder(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # GRD-AC12 (GRD-B13): the plugin folder and a read root above the working folder are not named
    plug = _plugin(tmp_path / "plug", "plug")
    ws = tmp_path / "plug" / "ws"
    ws.mkdir()
    rec = tmp_path / "rec.json"
    S.fake_claude(tmp_path, monkeypatch, {"record": str(rec), "lines": [S.init(), S.text("ok"), S.result()]})
    ex = ClaudeExecutor(bindings=BindingTable())
    ex.run_judge(req(ws, kind="judge", session_dir=tmp_path / "s", plugin_dir=plug, read_roots=(tmp_path,)),
                 ViewSet(tools=("Read",)), EventSink())
    assert _rules(json.loads(rec.read_text())["argv"]) == ["Read(./**)"]


# -- binding table (SEC-B1) ---------------------------------------------------------------------


def test_typed_alias_selects_an_entry() -> None:
    b = Binding(executor="claude", tiers={"large": "opus"}, aliases={"review": "claude-opus-4-8"})
    assert b.model("large") == "opus"
    assert b.model("claude:review") == "claude-opus-4-8"
    assert b.model("inherit") is None
    with pytest.raises(BindingError):
        b.model("--dangerously-skip-permissions")
    with pytest.raises(BindingError):
        Binding(executor="claude", tiers={"large": "opus; rm -rf"}).model("large")


def test_binding_file(tmp_path: Path) -> None:
    (tmp_path / "config").mkdir()
    (tmp_path / "config" / "bindings.json").write_text(json.dumps({"schema_version": 1, "bindings": [
        {"executor": "claude", "tiers": {"small": "claude-haiku-x"}, "aliases": {"deep": "opus"}, "x": 1}]}))
    t = load(tmp_path)
    c = t.for_executor("claude")
    assert c.model("small") == "claude-haiku-x" and c.model("medium") == "sonnet"
    assert c.qualified() == frozenset({"claude:deep"})
    assert BindingTable().for_executor("claude").model("large") == "opus"


# -- stream mapping (ECC-B11, ECC-AC2) --------------------------------------------------------


def events_of(*msgs: dict) -> list:
    out = []
    for line in S.lines(*msgs):
        out.extend(parse_line(line))
    return out


def test_stream_rows() -> None:
    evs = events_of(
        S.init(mcp_servers=[{"name": "t", "status": "failed"}], plugin_errors=["p"]),
        S.tool_use("Read", "t1", inp={"file_path": "a.md"}),
        S.tool_use("Grep", "t2", parent="t0"),
        S.tool_result("t1"), S.tool_result("t2", is_error=True),
        S.delta("hello"), S.text("thinking\nlast line here"), S.retry("rate_limit"), S.denied("Bash"),
        S.result(cost=1.73), {"type": "something_new"})
    kinds = [e.kind for e in evs]
    assert kinds == ["session_started", "tool_started", "tool_started", "tool_finished", "tool_finished",
                     "model_delta", "text", "retrying", "denied", "result"]
    started = evs[0].data
    assert started["mcp_server_errors"] == 1 and started["plugin_errors"] == 1
    assert started["cli_version"] == "2.1.329"
    assert evs[1].data["subagent"] is False and evs[2].data["subagent"] is True
    assert evs[4].data["ok"] is False
    assert evs[5].data == {"chars": 5}
    assert evs[6].data["last_line"] == "last line here"
    assert evs[7].data["category"] == "rate_limit"
    usage = evs[-1].data["usage"]
    assert usage.reported_cost_usd == 1.73  # ECC-B4
    assert usage.estimated_cost_usd is None
    assert usage.turns == 3 and usage.cache_read_tokens == 800
    assert usage.by_model["claude-sonnet"]["input_tokens"] == 1200


def test_unknown_cost_is_none_not_zero() -> None:
    evs = events_of(S.result(cost=None))
    assert evs[-1].data["usage"].reported_cost_usd is None


def test_result_permission_denials() -> None:
    evs = events_of(S.result(permission_denials=[{"tool_name": "Write"}]))
    assert [(e.kind, e.data.get("name")) for e in evs] == [("denied", "Write"), ("result", None)]


# -- failure classification (ECC-B12, ECC-AC3) ------------------------------------------------


def raw_of(*msgs: dict, **kw: object) -> tuple[RawOutcome, object]:
    evs = events_of(*msgs)
    raw = RawOutcome(lines=len(msgs), events=evs, prompt_delivered=True, exit_code=0, duration_s=1.0)
    for k, v in kw.items():
        setattr(raw, k, v)
    return raw, summarize(evs, 1.0)


@pytest.mark.parametrize(("msgs", "raw_fields", "expected"), [
    ((), {"spawn_error": OSError(11, "again")}, (InfraCause.SPAWN_FAILED, None)),
    ((), {"broken_pipe": True}, (InfraCause.BROKEN_PIPE, None)),
    ((), {"prompt_timeout": True, "stop_reason": "stop"}, (InfraCause.PROMPT_NOT_DELIVERED, None)),
    ((), {}, (InfraCause.NO_OUTPUT, None)),
    ((S.init(),), {}, (InfraCause.NO_RESULT, None)),
    ((S.init(), S.result("Request timed out", subtype="error_during_execution", is_error=True)), {},
     (InfraCause.REQUEST_TIMED_OUT, None)),
    ((S.init(), S.retry("overloaded")), {}, (InfraCause.THROTTLED, None)),
    ((S.init(), S.retry("connection_error")), {}, (InfraCause.CONNECTION, None)),
    ((S.init(),), {"exit_code": -9}, (InfraCause.OUT_OF_MEMORY, None)),
    ((S.init(), S.result("", subtype="error_max_turns", is_error=True)), {}, (None, "turn_cap")),
    ((S.init(), S.result("", subtype="error_max_budget_usd", is_error=True)), {}, (None, "cap_reached")),
    ((S.init(), S.retry("authentication_failed")), {}, (None, "auth")),
    ((S.init(), S.result("oops", is_error=True)), {}, (None, "model")),
    ((S.init(), S.result()), {}, (None, None)),
])
def test_classification(msgs: tuple, raw_fields: dict, expected: tuple) -> None:
    raw, s = raw_of(*msgs, **raw_fields)
    if not msgs:
        raw.lines = 0
    assert classify(raw, s) == expected  # type: ignore[arg-type]


@pytest.mark.parametrize(("text", "expected"), [
    ("Request timed out", (InfraCause.REQUEST_TIMED_OUT, None)),
    ("Request timed out.", (None, "model")),
    ("The request timed out", (None, "model")),
])
def test_exact_timeout_text(text: str, expected: tuple) -> None:
    raw, s = raw_of(S.init(), S.result(text, subtype="error_during_execution", is_error=True))
    assert classify(raw, s) == expected  # type: ignore[arg-type]  # ECC-B5


# -- probe and end-to-end through the launcher ---------------------------------------------------


def test_probe_missing(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PATH", str(tmp_path))
    p = ClaudeExecutor(bindings=BindingTable()).probe()
    assert not p.ok and p.reason == "missing"


def test_probe_signed_out(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    S.fake_claude(tmp_path, monkeypatch, {"logged_in": False})
    for v in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "CLAUDE_CODE_USE_BEDROCK", "CLAUDE_CODE_USE_VERTEX",
              "CLAUDE_CODE_USE_FOUNDRY"):
        monkeypatch.delenv(v, raising=False)
    p = ClaudeExecutor(bindings=BindingTable()).probe()
    assert not p.ok and p.reason == "signed_out" and p.version == "2.1.329"


def test_ecc_ac16_probe_fails_when_help_lists_no_strict_mcp_config(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # ECC-AC16 (ECC-B21)
    S.fake_claude(tmp_path, monkeypatch, {"help": "--permission-prompts --tools --bare"})
    p = ClaudeExecutor(bindings=BindingTable()).probe()
    assert not p.ok and p.reason == "probe_failed"
    assert p.version == "2.1.329" and p.path
    assert p.facts["missing_flags"] == ["--strict-mcp-config"]


def test_ecc_ac16_probe_passes_when_help_lists_strict_mcp_config(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # ECC-AC16
    S.fake_claude(tmp_path, monkeypatch, {"help": "--tools --strict-mcp-config"})
    for v in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN"):
        monkeypatch.delenv(v, raising=False)
    p = ClaudeExecutor(bindings=BindingTable()).probe()
    assert p.ok
    assert "--strict-mcp-config" in p.facts["flags"]


def _operator_home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, content: str | None) -> None:
    home = tmp_path / "opshome"
    home.mkdir()
    if content is not None:
        (home / ".claude.json").write_text(content)
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.delenv("CLAUDE_CONFIG_DIR", raising=False)


_DECLARED = ("read", "mcp:tracker/get_issue", "mcp:wiki/get_page", "mcp:tracker/list")


def test_ecc_ac17_undefined_mcp_servers_names_each_declared_server_the_operator_does_not_define(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # ECC-AC17 (ECC-B22)
    ex = ClaudeExecutor(bindings=BindingTable())
    _operator_home(tmp_path, monkeypatch, json.dumps({"mcpServers": {"tracker": {"command": "t"}}}))
    assert ex.undefined_mcp_servers(_DECLARED) == ["wiki"]
    assert ex.undefined_mcp_servers(("read", "bash")) == []


def test_ecc_ac17_undefined_mcp_servers_is_empty_when_all_are_defined(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # ECC-AC17
    _operator_home(tmp_path, monkeypatch, json.dumps({"mcpServers": {"tracker": {"command": "t"}, "wiki": {"command": "w"}}}))
    assert ClaudeExecutor(bindings=BindingTable()).undefined_mcp_servers(_DECLARED) == []


@pytest.mark.parametrize("content", [None, "not json"])
def test_ecc_ac17_an_unreadable_configuration_leaves_every_declared_server_undefined(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, content: str | None) -> None:  # ECC-AC17
    _operator_home(tmp_path, monkeypatch, content)
    assert ClaudeExecutor(bindings=BindingTable()).undefined_mcp_servers(_DECLARED) == ["tracker", "wiki"]


def test_run_step_end_to_end(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    rec = tmp_path / "rec.json"
    S.fake_claude(tmp_path, monkeypatch, {"record": str(rec), "lines": [
        S.init(), S.tool_use("Read", "t1"), S.tool_result("t1"), S.text("done"), S.result()]})
    ex = ClaudeExecutor(bindings=BindingTable())
    assert ex.probe().ok and "--permission-prompts" in ex.probe().facts["flags"]
    sink = EventSink()
    res = ex.run_step(req(tmp_path, tools=("read",), session_dir=tmp_path / "s"), sink)
    assert res.ok and res.text.endswith("ARTIFACT notes: notes.md")
    assert res.session_id == "s-1" and res.cli_version == "2.1.329"
    assert [c.name for c in res.tool_calls] == ["Read"] and res.tool_calls[0].ok
    assert res.usage.reported_cost_usd == 0.12
    seen = json.loads(rec.read_text())
    assert seen["prompt"] == "Write notes."
    assert seen["argv"] == list(res.argv[1:])
    assert seen["env"]["CLAUDE_CODE_SUBAGENT_MODEL"] == "sonnet"
    assert (tmp_path / "s" / "raw.jsonl").exists()


def _usage_limit_run(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, *msgs: dict) -> SessionResult:
    tmp_path.mkdir(parents=True, exist_ok=True)
    S.fake_claude(tmp_path, monkeypatch, {"lines": [S.init(), *msgs]})
    ex = ClaudeExecutor(bindings=BindingTable())
    return ex.run_step(req(tmp_path, tools=("read",), session_dir=tmp_path / "s"), EventSink())


def _failed() -> dict:
    return S.result("429 usage_limit_reached", subtype="error_during_execution", is_error=True)


def test_ecc_ac11_ssn_ac8_a_rejected_report_is_a_spent_allowance(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # ECC-AC11, SSN-AC8 (ECC-B17, SSN-B11)
    base = _usage_limit_run(tmp_path / "a", monkeypatch, _failed())
    res = _usage_limit_run(tmp_path / "b", monkeypatch, S.rate_limit_event("rejected", 1795317000), _failed())
    assert not res.ok and res.usage_limit is True and res.usage_limit_resets_at == 1795317000.0
    assert isinstance(res.usage_limit_resets_at, float)
    assert (res.infra_cause, res.error_kind) == (base.infra_cause, base.error_kind) == (None, "model")
    assert base.usage_limit is False and base.usage_limit_resets_at is None


def test_ecc_ac11_a_rejection_with_no_instant_or_credits_required_has_no_reset(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # ECC-AC11 (ECC-B17)
    none = _usage_limit_run(tmp_path / "a", monkeypatch, S.rate_limit_event("rejected"), _failed())
    credits = _usage_limit_run(tmp_path / "b", monkeypatch,
                               S.rate_limit_event("rejected", 1795317000, "credits_required"), _failed())
    for res in (none, credits):
        assert not res.ok and res.usage_limit is True and res.usage_limit_resets_at is None
        assert res.error_kind == "model"


def test_ecc_ac11_allowed_ok_or_no_event_is_no_spent_allowance(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # ECC-AC11 (ECC-B17)
    later_allowed = _usage_limit_run(tmp_path / "a", monkeypatch, S.rate_limit_event("rejected", 1795317000),
                                     S.rate_limit_event("allowed", 1795317000), _failed())
    warning = _usage_limit_run(tmp_path / "b", monkeypatch, S.rate_limit_event("allowed_warning", 1795317000),
                               _failed())
    ok_after = _usage_limit_run(tmp_path / "c", monkeypatch, S.rate_limit_event("rejected", 1795317000), S.result())
    none = _usage_limit_run(tmp_path / "d", monkeypatch, _failed())
    assert ok_after.ok
    for res in (later_allowed, warning, ok_after, none):
        assert res.usage_limit is False and res.usage_limit_resets_at is None


def test_ssn_ac8_a_session_result_defaults_to_no_spent_allowance() -> None:  # SSN-AC8 (SSN-B11)
    res = SessionResult(ok=False)
    assert res.usage_limit is False and res.usage_limit_resets_at is None


def test_run_judge_end_to_end(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    rec = tmp_path / "rec.json"
    S.fake_claude(tmp_path, monkeypatch, {"record": str(rec), "lines": [S.init(session_id="j-1"),
                                                                        S.result("```json\n{}\n```", session_id="j-1")]})
    home = tmp_path / "home"
    (home / "config" / "credentials").mkdir(parents=True)
    (home / "config" / "credentials" / "judge").write_text("JUDGE_ONLY_TOKEN=abc\n# note\n")
    ex = ClaudeExecutor(bindings=BindingTable(), home=home)
    res = ex.run_judge(req(tmp_path, kind="judge", alias="large", credentials_profile="judge"),
                       ViewSet(tools=("Read", "Grep", "Glob")), EventSink())
    seen = json.loads(rec.read_text())
    assert res.ok and res.session_id == "j-1"
    assert seen["env"]["JUDGE_ONLY_TOKEN"] == "abc"
    assert "dontAsk" in seen["argv"] and "opus" in seen["argv"]


def test_ecc_ac7_run_judge_with_mcp_views_through_the_stand_in(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    home = tmp_path / "userhome"
    home.mkdir()
    (home / ".claude.json").write_text(json.dumps({"mcpServers": {"tracker": {"command": "tracker-mcp"}}}))
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.delenv("CLAUDE_CONFIG_DIR", raising=False)
    rec = tmp_path / "rec.json"
    S.fake_claude(tmp_path, monkeypatch, {"record": str(rec), "lines": [S.init(session_id="j-1"),
                                                                        S.result("{}", session_id="j-1")]})
    state = tmp_path / "state"
    (state / "scratch").mkdir(parents=True)
    ex = ClaudeExecutor(bindings=BindingTable())
    (tmp_path / "ws").mkdir()  # a working folder that does not hold the state root: no deny rule (GRD-B16)
    res = ex.run_judge(req(tmp_path / "ws", kind="judge", alias="large",
                           session_dir=state / "runs" / "w" / "t" / "sessions" / "k"),
                       ViewSet(tools=("Read", "Grep", "Glob", "mcp__tracker__get_issue")), EventSink())
    argv = json.loads(rec.read_text())["argv"]
    assert res.ok
    assert flag(argv, "--tools") == "Read,Grep,Glob" and "--strict-mcp-config" in argv
    assert flag(argv, "--permission-mode") == "dontAsk" and "--mcp-config" in argv
    assert "--disallowedTools" not in argv


def _step_with_operator(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, servers: dict[str, object], *,
                        tools: tuple[str, ...], with_session_dir: bool = True, exit_code: int = 0,
                        times: int = 2) -> tuple[list[SessionResult], list[dict[str, object]], list[object], Path]:
    from tempergraph.executors import mcpconfig

    home = tmp_path / "userhome"
    home.mkdir()
    (home / ".claude.json").write_text(json.dumps({"mcpServers": servers}))
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.delenv("CLAUDE_CONFIG_DIR", raising=False)
    state = tmp_path / "state"
    scratch = state / "scratch"
    scratch.mkdir(parents=True)
    seen_cfg: list[object] = []
    original = mcpconfig.private_config

    import contextlib

    @contextlib.contextmanager
    def watching(*a: object, **k: object):  # type: ignore[no-untyped-def]
        with original(*a, **k) as path:  # type: ignore[arg-type]
            seen_cfg.append((path, json.loads(path.read_text())))
            yield path

    monkeypatch.setattr(mcpconfig, "private_config", watching)
    path = S.fake_claude(tmp_path, monkeypatch, {"lines": [S.init(), S.result()], "exit": exit_code})
    ex = ClaudeExecutor(bindings=BindingTable())
    results: list[SessionResult] = []
    recs: list[dict[str, object]] = []
    sdir = state / "runs" / "w" / "t" / "sessions" / "k" if with_session_dir else None
    for i in range(times):
        rec = tmp_path / f"rec{i}.json"
        S.set_scenario(path, {"lines": [S.init(), S.result()], "exit": exit_code, "record": str(rec)})
        kind = "step" if i == 0 else "retry"
        results.append(ex.run_step(req(tmp_path, kind=kind, tools=tools, session_dir=sdir), EventSink()))
        recs.append(json.loads(rec.read_text()) if rec.exists() else {})  # a refused launch starts no session
    return results, recs, seen_cfg, scratch


def test_ecc_ac14_a_step_and_a_retry_get_a_private_config_of_the_declared_servers(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # ECC-AC14 (with ECC-AC12 through run_step)
    tracker = {"command": "tracker-mcp", "args": ["-q"], "env": {"K": "v"}}
    wiki = {"command": "wiki-mcp"}
    servers = {"tracker": tracker, "wiki": wiki, "mailer": {"command": "mail-mcp"}}
    results, recs, seen_cfg, scratch = _step_with_operator(
        tmp_path, monkeypatch, servers, tools=("read", "mcp:tracker/get_issue", "mcp:wiki/get_page"))
    assert len(seen_cfg) == 2
    for res, rec, (path, content) in zip(results, recs, seen_cfg, strict=True):  # type: ignore[misc]
        argv = rec["argv"]
        assert "--strict-mcp-config" in argv and "--mcp-config" in argv  # type: ignore[operator]
        assert content == {"mcpServers": {"tracker": tracker, "wiki": wiki}}  # every declared server; not mailer
        assert not Path(str(path)).exists() and not Path(str(path)).parent.exists()
        assert flag(list(res.argv), "--mcp-config") == "<private>"
        assert str(path) not in json.dumps(list(res.argv)) and Path(str(path)).parent.name not in json.dumps(list(res.argv))
    assert list(scratch.iterdir()) == []


def test_ecc_ac14_a_step_without_an_mcp_tool_gets_no_config(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # ECC-AC14
    results, recs, seen_cfg, scratch = _step_with_operator(
        tmp_path, monkeypatch, {"tracker": {"command": "t"}}, tools=("read",))
    for rec in recs:
        assert "--strict-mcp-config" in rec["argv"] and "--mcp-config" not in rec["argv"]  # type: ignore[operator]
    assert seen_cfg == [] and list(scratch.iterdir()) == []
    assert all("--mcp-config" not in r.argv for r in results)


def test_ecc_ac18_no_scratch_folder_refuses_the_launch_and_starts_no_session(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # ECC-AC18 (ECC-B23)
    results, recs, seen_cfg, _ = _step_with_operator(
        tmp_path, monkeypatch, {"tracker": {"command": "t"}}, tools=("mcp:tracker/get_issue",),
        with_session_dir=False, times=1)
    assert not results[0].ok and results[0].error_kind == "refused" and "tracker" in results[0].text
    assert recs == [{}] and seen_cfg == []
    assert not results[0].argv


def test_ecc_ac18_an_undefined_server_refuses_a_step_and_a_retry_naming_each_server(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # ECC-AC18 (ECC-B23)
    results, recs, seen_cfg, _ = _step_with_operator(
        tmp_path, monkeypatch, {"other": {"command": "t"}}, tools=("mcp:tracker/get_issue",), times=2)
    for res in results:
        assert not res.ok and res.error_kind == "refused" and "tracker" in res.text and "other" not in res.text
    assert recs == [{}, {}] and seen_cfg == []
    (tmp_path / "two").mkdir()
    results, recs, seen_cfg, _ = _step_with_operator(
        tmp_path / "two", monkeypatch, {"other": {"command": "t"}},
        tools=("mcp:tracker/get_issue", "mcp:wiki/get_page"), times=1)
    assert "tracker" in results[0].text and "wiki" in results[0].text and recs == [{}]


def test_ecc_ac18_a_defined_server_with_a_scratch_folder_starts_one_session(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # ECC-AC18 (ECC-B23)
    results, recs, seen_cfg, _ = _step_with_operator(
        tmp_path, monkeypatch, {"tracker": {"command": "t"}}, tools=("mcp:tracker/get_issue",), times=1)
    assert results[0].ok and recs[0]["argv"] and len(seen_cfg) == 1


def test_ecc_ac14_a_failed_step_launch_leaves_no_config(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    results, recs, seen_cfg, scratch = _step_with_operator(
        tmp_path, monkeypatch, {"tracker": {"command": "t"}}, tools=("mcp:tracker/get_issue",), exit_code=1, times=1)
    assert len(seen_cfg) == 1 and not Path(str(seen_cfg[0][0])).exists()  # type: ignore[index]
    assert list(scratch.iterdir()) == []
    assert flag(list(results[0].argv), "--mcp-config") == "<private>"


HOST_SESSION = {
    "CLAUDECODE": "1", "CLAUDE_CODE_ENTRYPOINT": "cli", "CLAUDE_CODE_SESSION_ID": "host-session",
    "CLAUDE_CODE_CHILD_SESSION": "1", "CLAUDE_CODE_SUBAGENT_MODEL": "haiku", "CLAUDE_UNKNOWN_HOST_NAME": "x",
    "ANTHROPIC_API_KEY": "key", "CLAUDE_CODE_USE_BEDROCK": "1", "HTTPS_PROXY": "http://proxy.test:3128",
    "SSL_CERT_FILE": "/etc/ca.pem", "CLAUDE_CODE_OAUTH_TOKEN": "pipeline-token", "CLAUDE_CONFIG_DIR": "/srv/claude",
}
HOST_ONLY_NAMES = ("CLAUDECODE", "CLAUDE_CODE_ENTRYPOINT", "CLAUDE_CODE_SESSION_ID", "CLAUDE_CODE_CHILD_SESSION",
                   "CLAUDE_UNKNOWN_HOST_NAME")
REACHING_NAMES = ("ANTHROPIC_API_KEY", "CLAUDE_CODE_USE_BEDROCK", "HTTPS_PROXY", "SSL_CERT_FILE",
                  "CLAUDE_CODE_OAUTH_TOKEN", "CLAUDE_CONFIG_DIR")  # the last two: a pipeline's own sign-in


def _launch_three(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, host_extra: dict[str, str] | None = None
                  ) -> list[dict[str, object]]:
    """Run a step, a retry (a second run of the same request) and a judge through the stand-in; return what each saw."""
    for name, value in {**HOST_SESSION, **(host_extra or {})}.items():
        monkeypatch.setenv(name, value)
    scenario = {"lines": [S.init(), S.result()]}
    path = S.fake_claude(tmp_path, monkeypatch, scenario)
    home = tmp_path / "home"
    (home / "config" / "credentials").mkdir(parents=True)
    (home / "config" / "credentials" / "judge").write_text(
        "CLAUDE_CODE_OAUTH_TOKEN=judge-token\nENABLE_CLAUDEAI_MCP_SERVERS=true\n")
    ex = ClaudeExecutor(bindings=BindingTable(), home=home)
    assert ex.probe().ok
    seen: list[dict[str, object]] = []
    for i in range(3):
        rec = tmp_path / f"rec{i}.json"
        S.set_scenario(path, {**scenario, "record": str(rec)})
        if i < 2:  # a step, then a retry: a retry is a fresh launch of the same request (ECC-B9)
            ex.run_step(req(tmp_path, tools=("read",)), EventSink())
        else:
            ex.run_judge(req(tmp_path, kind="judge", alias="large", credentials_profile="judge"),
                         ViewSet(tools=("Read", "Grep", "Glob")), EventSink())
        seen.append(json.loads(rec.read_text()))
    return seen


def test_ecc_ac6_step_retry_and_judge_reach_only_what_they_declare(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # ECC-AC6: argv and environment scans of a step, a retry and a judge launch from a planted host environment
    step, retry, judge = _launch_three(tmp_path, monkeypatch)
    for one in (step, retry, judge):
        env = one["env"]
        assert isinstance(env, dict) and isinstance(one["argv"], list)
        for name in HOST_ONLY_NAMES:
            assert name not in env
        for name in REACHING_NAMES:
            if one is judge and name == "CLAUDE_CODE_OAUTH_TOKEN":
                continue  # the judge's credentials profile lays its own token over the host's (ECC-B10)
            assert env[name] == HOST_SESSION[name]
        assert "--add-dir" not in one["argv"]
    for one in (step, retry):
        assert one["env"]["CLAUDE_CODE_SUBAGENT_MODEL"] == "sonnet"  # the engine's value, never the host's
        assert one["env"]["CLAUDE_BASH_MAINTAIN_PROJECT_WORKING_DIR"] == "1"
        assert flag(one["argv"], "--tools") == "Read"
        assert flag(one["argv"], "--allowedTools") == "Read(./**)"  # ECC-B7: no rule admits a path outside
    assert judge["env"]["CLAUDE_CODE_OAUTH_TOKEN"] == "judge-token"  # the credentials profile arrives
    assert "CLAUDE_CODE_SUBAGENT_MODEL" not in judge["env"]


def test_ecc_ac15_every_session_environment_switches_the_account_servers_off(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # ECC-AC15 (ECC-B20): a host value and a judge profile value are both overridden
    step, retry, judge = _launch_three(tmp_path, monkeypatch, {"ENABLE_CLAUDEAI_MCP_SERVERS": "true"})
    for one in (step, retry, judge):
        assert one["env"]["ENABLE_CLAUDEAI_MCP_SERVERS"] == "false"  # type: ignore[index]


def test_ecc_ac6_read_search_list_rules_stay_in_the_workspace(tmp_path: Path) -> None:
    # ECC-AC6 (ECC-B7, ECC-B14): read gets the workspace-scoped rule, search and list get none (P-CC-10)
    argv, _ = step_argv(req(tmp_path, tools=("read", "search", "list")), "sonnet", None, FLAGS)
    assert flag(argv, "--tools") == "Read,Grep,Glob"
    assert flag(argv, "--allowedTools") == "Read(./**)"
    for bare in ("Read", "Grep", "Glob"):
        assert bare not in (flag(argv, "--allowedTools") or "").split(",")


def test_ecc_ac6_plugin_files_stay_readable(tmp_path: Path) -> None:
    # ECC-AC6 (ECC-B7): a step given a workflow plugin may read that plugin's files and nothing else outside
    plugin = tmp_path / "plug"
    argv, _ = step_argv(req(tmp_path, tools=("read",), plugin_dir=plugin), "sonnet", None, FLAGS)
    assert flag(argv, "--allowedTools") == f"Read(./**),Read(/{plugin.resolve().as_posix()}/**)"
    argv, _ = step_argv(req(tmp_path, tools=("edit",), plugin_dir=plugin), "sonnet", None, FLAGS)
    assert "Read(" not in (flag(argv, "--allowedTools") or "")


def test_can_ac10_read_roots_add_one_read_rule_each(tmp_path: Path) -> None:
    # CAN-AC10 (CAN-B20, ECC-B7): a request's read roots add one read rule each after the workspace rule, no --add-dir
    root = tmp_path / "engine-src"
    argv, _ = step_argv(req(tmp_path, tools=("read", "search", "list"), read_roots=(root,)), "sonnet", None, FLAGS)
    assert flag(argv, "--allowedTools") == f"Read(./**),Read(/{root.resolve().as_posix()}/**)"
    assert "--add-dir" not in argv
    argv, _ = step_argv(req(tmp_path, tools=("read",)), "sonnet", None, FLAGS)
    assert flag(argv, "--allowedTools") == "Read(./**)"
    argv, _ = step_argv(req(tmp_path, tools=("search",), read_roots=(root,)), "sonnet", None, FLAGS)
    assert "Read(" not in (flag(argv, "--allowedTools") or "")


def test_ecc_ac6_host_working_dir_setting_is_kept(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # ECC-AC6 (ECC-B9): a host that sets CLAUDE_BASH_MAINTAIN_PROJECT_WORKING_DIR=0 keeps its value for a step
    step, retry, _ = _launch_three(tmp_path, monkeypatch, {"CLAUDE_BASH_MAINTAIN_PROJECT_WORKING_DIR": "0"})
    assert step["env"]["CLAUDE_BASH_MAINTAIN_PROJECT_WORKING_DIR"] == "0"
    assert retry["env"]["CLAUDE_BASH_MAINTAIN_PROJECT_WORKING_DIR"] == "0"


def test_task_ac5_live_probes_p_cc_10_and_p_cc_11_are_listed_not_run() -> None:
    # AC 5 of the task (ECC-B14, CLI-B3): the executors listing carries P-CC-10 and P-CC-11 as not run
    facts = ClaudeExecutor.live_facts  # type: ignore[attr-defined]
    assert facts["P-CC-10"] == "not run" and facts["P-CC-11"] == "not run" and facts["P-CC-12"] == "not run"
    assert facts["P-CC-13"] == "confirmed"  # AC 6 of task i21
    assert all(v == "not run" for k, v in facts.items() if k != "P-CC-13")


def test_unbound_alias_returns_a_result(tmp_path: Path) -> None:
    res = ClaudeExecutor(bindings=BindingTable()).run_step(req(tmp_path, alias="claude:none"), EventSink())
    assert not res.ok and res.error_kind == "unknown"


def _plugin(folder: Path, name: str, deps: list[object] | None = None) -> Path:
    (folder / ".claude-plugin").mkdir(parents=True)
    body: dict[str, object] = {"name": name, "version": "0.1.0"}
    if deps is not None:
        body["dependencies"] = deps
    (folder / ".claude-plugin" / "plugin.json").write_text(json.dumps(body))
    return folder


def plugin_flags(argv: list[str]) -> list[str]:
    return [argv[i + 1] for i, a in enumerate(argv) if a == "--plugin-dir"]


def test_ecc_ac10_a_step_and_a_retry_load_only_project_settings(tmp_path: Path) -> None:  # ECC-AC10 (ECC-B16)
    for kind, key in (("step", "draft.1.step"), ("retry", "draft.2.retry")):
        argv, _ = step_argv(req(tmp_path, kind=kind, session_key=key), "sonnet", None, FLAGS)
        assert flag(argv, "--setting-sources") == "project" and argv.count("--setting-sources") == 1
        assert plugin_flags(argv) == []


def test_ecc_ac10_the_workflow_plugin_brings_its_dependency_found_beside_it(tmp_path: Path) -> None:  # ECC-AC10 (ECC-B16)
    plugins = tmp_path / "plugins"
    wf = _plugin(plugins / "notes-tgraph", "notes-tgraph", ["engine-plug"])
    dep = _plugin(plugins / "engine-plug", "engine-plug")
    argv, _ = step_argv(req(tmp_path, tools=("read",), plugin_dir=wf), "sonnet", None, FLAGS)
    assert plugin_flags(argv) == [str(wf), str(dep)]
    rules = (flag(argv, "--allowedTools") or "").split(",")
    assert f"Read(/{dep.resolve().as_posix()}/**)" in rules  # its skills may read their own files too (ECC-B7)


def test_ecc_ac10_a_dependency_in_the_plugin_cache_is_its_newest_version(tmp_path: Path) -> None:  # ECC-AC10 (ECC-B16)
    import os

    cache = tmp_path / "cache" / "market"
    wf = _plugin(cache / "notes-tgraph" / "0.1.0", "notes-tgraph", [{"name": "engine-plug@market"}])
    old = _plugin(cache / "engine-plug" / "0.1.0", "engine-plug")
    new = _plugin(cache / "engine-plug" / "0.2.0", "engine-plug")
    os.utime(old, (1, 1))
    argv, _ = step_argv(req(tmp_path, plugin_dir=wf), "sonnet", None, FLAGS)
    assert plugin_flags(argv) == [str(wf), str(new)]


def test_ecc_ac10_a_dependency_found_nowhere_is_left_out(tmp_path: Path) -> None:  # ECC-AC10 (ECC-B16)
    wf = _plugin(tmp_path / "plugins" / "notes-tgraph", "notes-tgraph", ["missing", "../escape", 7])
    argv, _ = step_argv(req(tmp_path, plugin_dir=wf), "sonnet", None, FLAGS)
    assert plugin_flags(argv) == [str(wf)] and flag(argv, "--setting-sources") == "project"
    bare = tmp_path / "bare"  # no manifest at all: the plugin alone
    argv, _ = step_argv(req(tmp_path, plugin_dir=bare), "sonnet", None, FLAGS)
    assert plugin_flags(argv) == [str(bare)]


def test_ecc_ac4_judge_argv_sends_deny_rules_in_the_one_disallowed_value(tmp_path: Path) -> None:
    # ECC-AC4 (ECC-B10, GRD-B16), task AC 3: the deny rules follow `mcp__*` in `--disallowedTools`, alone when an MCP config is
    # sent, never in `--allowedTools`; none given leaves the value as it was; a tool-less judge sends none
    deny = [_read_rule(tmp_path / "state" / "runs"), _read_rule(tmp_path / "state" / "config")]
    plain = ViewSet(tools=("Read", "Grep", "Glob"))
    argv = judge_argv(plain, "opus", isolated=False, deny=deny)
    assert flag(argv, "--disallowedTools") == ",".join(["mcp__*", *deny])
    assert not set(deny) & set(_rules(argv))
    assert flag(judge_argv(plain, "opus", isolated=False), "--disallowedTools") == "mcp__*"
    with_mcp = ViewSet(tools=("Read", "mcp__tracker__get_issue"))
    argv = judge_argv(with_mcp, "opus", isolated=False, mcp_config=tmp_path / "mcp.json", deny=deny)
    assert flag(argv, "--disallowedTools") == ",".join(deny)
    assert not set(deny) & set(_rules(argv))
    assert "--disallowedTools" not in judge_argv(with_mcp, "opus", isolated=False, mcp_config=tmp_path / "mcp.json")
    argv = judge_argv(ViewSet(tool_less=True), "opus", isolated=False, deny=deny)
    assert flag(argv, "--disallowedTools") == "mcp__*" and not [a for a in argv if "runs" in a]


def _step_launch(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, work: Path, state: Path, items: list[object],
                 tools: tuple[str, ...] = ("read", "shell"), plugin: Path | None = None
                 ) -> tuple[list[str], SessionResult]:
    tmp_path.mkdir(parents=True, exist_ok=True)
    rec = tmp_path / "rec.json"
    S.fake_claude(tmp_path, monkeypatch, {"record": str(rec), "lines": [S.init(), *items, S.text("ok"), S.result()]})
    work.mkdir(parents=True, exist_ok=True)
    res = ClaudeExecutor(bindings=BindingTable()).run_step(
        req(work, tools=tools, commands=("git status",) if "shell" in tools else (), plugin_dir=plugin,
            session_dir=state / "runs" / "w" / "t" / "sessions" / "k"), EventSink())
    return list(json.loads(rec.read_text())["argv"]), res


def _call(tool: str, path: str, n: int, save: Path | None = None) -> dict[str, object]:
    return {"call": {"tool": tool, "path": path, "id": f"c-{n}", **({"save": str(save)} if save else {})}}


def test_wsp_ac36_a_step_in_place_that_reads_is_denied_the_state_root_and_reads_its_plugin_from_a_copy(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # WSP-AC36 (WSP-B25, GRD-B16, GRD-B19), task AC 6: a step in place that declares `read` gets one deny rule for the whole
    # state root (none on the shell tool), its plugin folder as a copy outside the state root, and no read, search or
    # listing of the state root, a run folder made after the launch included; the shell is outside the rule
    import tempfile

    repo = tmp_path / "repo"
    state = repo / ".tempergraph"
    held = state / "runs" / "w" / "t" / "content" / "pkg"
    (held / ".claude-plugin").mkdir(parents=True)
    (held / ".claude-plugin" / "plugin.json").write_text('{"name": "pkg"}')
    (held / "marker.md").write_text("what the thread keeps")
    (held / ".registered-from").write_text(str(tmp_path / "registered" / "pkg"))
    (state / "runs" / "w" / "other").mkdir(parents=True)
    (state / "runs" / "w" / "other" / "events.jsonl").write_text("secret")
    place = tmp_path / "copyplace"

    def fixed_place(prefix: str = "") -> str:
        place.mkdir(mode=0o700)
        return str(place)

    monkeypatch.setattr(tempfile, "mkdtemp", fixed_place)
    got, listed = tmp_path / "got.txt", tmp_path / "listed.json"
    late = state / "runs" / "w" / "late" / "events.jsonl"
    items: list[object] = [
        _call("Read", ".tempergraph/runs/w/other/events.jsonl", 1),
        _call("Read", ".tempergraph/runs/w/t/content/pkg/marker.md", 2),
        {"make": {"path": str(late), "text": "secret"}},
        _call("Read", ".tempergraph/runs/w/late/events.jsonl", 3),
        _call("Grep", ".", 4, listed), _call("Glob", ".", 5, listed),
        _call("Read", str(place / "content" / "pkg" / "marker.md"), 6, got)]
    argv, res = _step_launch(tmp_path / "in", monkeypatch, repo, state, items, plugin=held)
    deny = flag(argv, "--disallowedTools") or ""
    assert deny == f"EnterWorktree,ExitWorktree,{_read_rule(state)}" and "Bash" not in deny
    assert str(held) not in " ".join(argv) and str(place / "content" / "pkg") in argv
    assert _read_rule(place / "content" / "pkg") in (flag(argv, "--allowedTools") or "").split(",")
    assert [c.ok for c in res.tool_calls] == [False, False, False, True, True, True]
    assert got.read_text() == "what the thread keeps"
    assert not [f for f in json.loads(listed.read_text()) if state.resolve() in Path(f).parents]
    assert not place.exists()  # the copy is gone after the session
    # a step that declares no `read` gets no rule and no copy
    argv, _ = _step_launch(tmp_path / "noread", monkeypatch, repo, state, [], tools=("shell",), plugin=held)
    assert flag(argv, "--disallowedTools") == "EnterWorktree,ExitWorktree" and str(held) in argv
    # a step that declares `search` or `list` without `read` is denied the state root as well (WSP-B25 names Grep and Glob)
    for n, tools in enumerate((("search",), ("list",), ("search", "list", "shell"))):
        argv, _ = _step_launch(tmp_path / f"find{n}", monkeypatch, repo, state, [], tools=tools, plugin=held)
        assert flag(argv, "--disallowedTools") == f"EnterWorktree,ExitWorktree,{_read_rule(state)}", tools
        assert str(held) not in " ".join(argv) and not place.exists()
    # a step in a worktree is held to its workspace and gets no rule or copy
    (tmp_path / "outside.txt").write_text("x")
    argv, wt = _step_launch(tmp_path / "wt-rec", monkeypatch, tmp_path / "wt", state,
                            [_call("Read", "../outside.txt", 1)])
    assert flag(argv, "--allowedTools") == "Read(./**),Bash(git status *)"
    assert flag(argv, "--disallowedTools") == "EnterWorktree,ExitWorktree"
    assert [c.ok for c in wt.tool_calls] == [False]


def test_grd_ac15_a_judge_with_a_command_tool_gets_only_read_deny_rules(tmp_path: Path) -> None:  # GRD-AC15 (GRD-B16)
    # the deny rule governs the file tools: none names the command tool, which is offered as the views gave it
    deny = [_read_rule(tmp_path / "state")]
    argv = judge_argv(ViewSet(tools=("Read", "Grep", "Glob", "Bash")), "opus", isolated=False, deny=deny)
    blocked = flag(argv, "--disallowedTools").split(",")
    assert blocked == ["mcp__*", *deny] and not [r for r in blocked if r.startswith("Bash")]
