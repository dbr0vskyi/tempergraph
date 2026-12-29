"""Declared capability sets of the four designed executors (EXI-B16 to EXI-B24, ECC-B6, EAS, EMA, EAG-B8).

Release 1 registers `claude` only (ADR `first-release-ships-the-claude-executor-only`); the other three sets are declarations used by the scripted
stand-ins and the conformance suite, so CON-AC5 and WFM-AC5 hold against all four before their
adapters ship. A capability resting on an unrun probe is declared false (ADR `judge-isolation-per-executor`).
`denies_judge_paths` is true for `claude`, whose launch carries the deny rules of the whole state root (ECC-B10,
GRD-B16; the probe of 2.1.358 is recorded under `judge_reach_recorded` in the version table, which decides only the
warning of GRD-B18), and false for the other three, which have no adapter (EXI-B25).
"""

from __future__ import annotations

from tempergraph.contracts import Capabilities

TIERS = frozenset({"small", "medium", "large", "inherit"})

_CLAUDE_TOOLS: dict[str, tuple[str, ...]] = {
    "read": ("Read",), "search": ("Grep",), "list": ("Glob",), "edit": ("Edit",), "write": ("Write",),
    "shell": ("Bash",), "web_fetch": ("WebFetch",), "web_search": ("WebSearch",), "subagent": ("Agent", "Task"),
    "mcp:*": ("mcp__{server}__{tool}",), "skill:*": ("Skill",),
}

CLAUDE = Capabilities(
    name="claude",
    binds_aliases=TIERS,
    families={"small": "anthropic", "medium": "anthropic", "large": "anthropic", "inherit": "anthropic"},
    prompt_off_argv=True, streams_events=True, reports_actions=True, reports_tokens=True, reports_cost=True,
    enforces_step_tools=True, step_allow_rules=True, fresh_session=True,
    restricts_judge_tools=True,
    denies_judge_paths=True,  # the launch sends the deny rules (ECC-B10, GRD-B16); the probe of 2.1.358 is recorded, L-46 confirms it
    judge_mcp=True,  # the engine's filtering MCP proxy fronts a local server (ECC-B3); ADR a-judge-reaches-an-mcp-server-only-through-the-engines-filtering-proxy
    isolates_user_config=False,  # true once P-CC-1 is confirmed (ECC-B6)
    hosts_authoring_surface=True,
    efforts_uncertain=frozenset({"xhigh", "max"}),  # until live probe P-LAD-1 (LAD-B14)
    session_options=frozenset({"effort", "cost_cap_usd", "fallback_alias", "turn_cap"}),
    tool_map=_CLAUDE_TOOLS,
    unattended_credentials=frozenset({"api_key", "cloud", "oauth_token", "interactive_login"}),  # TCK-B19
)

AGENT_SDK = Capabilities(
    name="agent-sdk",
    binds_aliases=TIERS,
    families={"small": "anthropic", "medium": "anthropic", "large": "anthropic", "inherit": "anthropic"},
    prompt_off_argv=True, streams_events=True, reports_actions=True, reports_tokens=True, reports_cost=True,
    fresh_session=True, enforces_step_tools=True, step_allow_rules=True, judge_mcp=True,
    restricts_judge_tools=True, isolates_user_config=False, hosts_authoring_surface=True,
    efforts_uncertain=frozenset({"xhigh", "max"}),  # until live probe P-LAD-1 (LAD-B14)
    session_options=frozenset({"effort", "cost_cap_usd", "fallback_alias", "turn_cap"}),
    tool_map=dict(_CLAUDE_TOOLS),
    unattended_credentials=frozenset({"api_key", "cloud"}),  # TCK-B19
)

MESSAGES_API = Capabilities(
    name="messages-api",
    binds_aliases=TIERS,
    families={"small": "anthropic", "medium": "anthropic", "large": "anthropic", "inherit": "anthropic"},
    prompt_off_argv=True, streams_events=True, reports_actions=True, reports_tokens=True, reports_cost=False,
    fresh_session=True, enforces_step_tools=True, restricts_judge_tools=True, isolates_user_config=True,
    step_allow_rules=True, judge_mcp=True, hosts_authoring_surface=False,
    session_options=frozenset({"effort", "cost_cap_usd", "turn_cap"}),
    tool_map={
        "read": ("read_file",), "search": ("search_files",), "list": ("list_files",), "edit": ("edit_file",),
        "write": ("write_file",), "shell": ("run_command",), "web_fetch": ("web_fetch",),
        "web_search": ("web_search",), "mcp:*": ("mcp__{server}__{tool}",),
    },
    unattended_credentials=frozenset({"api_key", "cloud"}),  # TCK-B19
)

ANTIGRAVITY = Capabilities(
    name="antigravity",
    binds_aliases=TIERS,
    families={"small": "google", "medium": "google", "large": "google", "inherit": "google"},
    prompt_off_argv=True, streams_events=True, reports_actions=True, reports_tokens=True, reports_cost=False,
    fresh_session=True, isolates_user_config=False, enforces_step_tools=False, judge_mcp=False,
    restricts_judge_tools=False,
    step_allow_rules=False,  # allow rules were observed not to work under the strict setting; the engine emits none
    hosts_authoring_surface=True,
    efforts=frozenset({"low", "medium", "high"}),
    session_options=frozenset({"effort"}),
    tool_map={
        "read": ("view_file",), "search": ("grep_search",), "list": ("list_dir", "find_by_name"),
        "edit": ("replace_file_content", "multi_replace_file_content"), "write": ("write_to_file",),
        "shell": ("run_command",), "web_fetch": ("read_url_content",), "web_search": ("search_web",),
        "mcp:*": ("mcp({server}/{tool})",),
    },
    unattended_credentials=frozenset({"api_key"}),  # `interactive_login` is refused until P-SCH-3 confirms it (TCK-B19)
)

# The two sets of tool names of `agy` and what the table says of them (AGT-B1 to AGT-B9, EAG-B9). Every entry of the
# `antigravity` tool map but the MCP one gives list names, the names of the tool list of `init`; the MCP entry is the
# spelling of a permission rule and is of neither set. They are constants and not fields of `Capabilities`, so the
# `executors` verb prints what it printed.
ANTIGRAVITY_TOOL_SETS: dict[str, str] = {
    **dict.fromkeys((k for k in ANTIGRAVITY.tool_map if k != "mcp:*"), "list"),
    "mcp:*": "rule-spelling",
}

# the pairs `(list name, step name)` of a tool seen under both names (AGT-B2); a name in no pair was seen under one name
ANTIGRAVITY_TOOL_PAIRS: tuple[tuple[str, str], ...] = (
    ("view_file", "read_file"),
    ("write_to_file", "write_file"),
    ("run_command", "run_command"),
)

# the tools never granted to a session whatever its capabilities, each with its reason (AGT-B4 to AGT-B9)
ANTIGRAVITY_NEVER_GRANTED: dict[str, str] = {
    "run_workflow": "runs arbitrary Python",
    "notebook_execution": "runs notebook cells",
    "execute_browser_javascript": "runs script in a browser",
    "send_command_input": "sends input to a command already running",
    "sed_file": "edits files by script outside the edit and write capabilities",
    "notebook_edit": "edits notebooks outside the edit and write capabilities",
    "generate_image": "creates or edits image files",
    "browser_*": "every tool that drives a browser reaches the network",
    "call_mcp_tool": "calls an MCP tool by name outside the declared mcp capabilities",
    "list_resources": "reads from an MCP server outside the declared mcp capabilities",
    "read_resource": "reads from an MCP server outside the declared mcp capabilities",
    "invoke_subagent": "starts an agent whose own tools the engine does not see",
    "define_subagent": "creates an agent with tools the engine did not grant",
    "manage_subagents": "lists or ends agents outside the step",
    "send_message": "sends a message to other agents",
    "schedule": "sets timers and cron jobs that outlive the session",
    "manage_task": "acts on background tasks that outlive the step",
    "manage_inbox": "acts on an inbox that no capability names",
    "ask_question": "asks a person, and nobody answers during a run",
    "ask_permission": "asks a person, and nobody answers during a run",
    "ask_custom_permission": "asks a person, and nobody answers during a run",
}

DECLARED: dict[str, Capabilities] = {c.name: c for c in (CLAUDE, AGENT_SDK, MESSAGES_API, ANTIGRAVITY)}


def tool_names(caps: Capabilities, capability: str) -> tuple[str, ...]:
    """The executor's tool names for one capability, with MCP names filled in."""
    if capability in caps.tool_map:
        return caps.tool_map[capability]
    if capability.startswith("mcp:") and "mcp:*" in caps.tool_map:
        server, tool = capability[4:].split("/", 1)
        return tuple(t.format(server=server, tool=tool) for t in caps.tool_map["mcp:*"])
    if capability.startswith("skill:") and "skill:*" in caps.tool_map:
        return caps.tool_map["skill:*"]
    return ()
