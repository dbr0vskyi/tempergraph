"""The two tool-name sets of `agy`, their pairs and the tools never granted (AGT-AC1 to AGT-AC4, EAG-AC8).

The declaration lives beside the `ANTIGRAVITY` entry of the capability table; the spec
`executor-antigravity-tools.spec.md` is the list the declaration is pinned to.
"""

from __future__ import annotations

import json
import re
from collections.abc import Mapping, Sequence
from fnmatch import fnmatchcase
from pathlib import Path

from tempergraph.executors import antigravity
from tempergraph.executors.capabilities import (
    ANTIGRAVITY,
    ANTIGRAVITY_NEVER_GRANTED,
    ANTIGRAVITY_TOOL_PAIRS,
    ANTIGRAVITY_TOOL_SETS,
    tool_names,
)

ROOT = Path(__file__).resolve().parents[4]
OBSERVED = ROOT / "plugins" / "tempergraph" / "engine" / "tests" / "fixtures" / "agy" / "observed"
TOOLS_SPEC = ROOT / "plugins" / "tempergraph" / "docs" / "specs" / "executor-antigravity-tools.spec.md"

LIST_NAMES_OF_EAG_B9 = {
    "read": ("view_file",), "search": ("grep_search",), "list": ("list_dir", "find_by_name"),
    "edit": ("replace_file_content", "multi_replace_file_content"), "write": ("write_to_file",),
    "shell": ("run_command",), "web_fetch": ("read_url_content",), "web_search": ("search_web",),
}


def observed_lines(name: str) -> list[dict]:
    """The JSON lines of one observed fixture (its `EXIT=` and `STDERR` lines are not stream lines)."""
    lines = (OBSERVED / name).read_text(encoding="utf-8").splitlines()
    return [json.loads(ln) for ln in lines if ln.startswith("{")]


def seen_list_names() -> set[str]:
    """The tool names of the `init.tools` list of the observed streams (shortened: `<more>` stands for the rest)."""
    return {n for ln in observed_lines("s01-init-text.jsonl") if ln["event"] == "init" for n in ln["init"]["tools"]}


def seen_step_names(*files: str) -> set[str]:
    """The `tool_name` of the tool steps of the named observed streams."""
    return {ln["step_update"]["tool_name"] for f in files for ln in observed_lines(f)
            if ln.get("event") == "step_update" and ln["step_update"].get("step_type") == "tool"}


def mapped_two_ways(pairs: Sequence[tuple[str, str]], tool_map: Mapping[str, Sequence[str]]) -> list[str]:
    """Names paired with two names of the other set, or listed under two capabilities."""
    found: list[str] = []
    for index in (0, 1):
        partners: dict[str, set[str]] = {}
        for pair in pairs:
            partners.setdefault(pair[index], set()).add(pair[1 - index])
        found += [name for name, other in partners.items() if len(other) > 1]
    seen: dict[str, str] = {}
    for capability, names in tool_map.items():
        if capability == "mcp:*":
            continue
        for name in names:
            if name in seen and seen[name] != capability:
                found.append(name)
            seen[name] = capability
    return sorted(set(found))


def spec_never_granted() -> set[str]:
    """Every code span after the colon of the `SHALL include these` sentence of AGT-B5 to AGT-B9."""
    text = TOOLS_SPEC.read_text(encoding="utf-8")
    names: set[str] = set()
    sentences = [ln for ln in text.splitlines() if ln.startswith("WHEN the executor declares the tools it never grants")]
    for sentence in sentences:
        assert "SHALL include these" in sentence
        rest = sentence.partition("SHALL include these")[2]
        # the colon that ends the clause is the first one outside a code span (`mcp:` holds one inside)
        outside = re.sub(r"`[^`]*`", lambda span: "_" * len(span.group(0)), rest)
        after = rest[outside.index(":") + 1:]
        names |= set(re.findall(r"`([^`]+)`", after))
    return names


def test_agt_ac1_every_entry_but_mcp_uses_list_names_and_mcp_is_a_rule_spelling():
    # AGT-AC1
    tool_map = ANTIGRAVITY.tool_map
    expected = {**dict.fromkeys(LIST_NAMES_OF_EAG_B9, "list"), "mcp:*": "rule-spelling"}
    assert dict(ANTIGRAVITY_TOOL_SETS) == expected
    assert set(ANTIGRAVITY_TOOL_SETS) == set(tool_map)
    assert tool_map["read"] == ("view_file",)
    # the names the table calls list names are the ones the observed `init.tools` shows
    assert {"view_file", "write_to_file"} <= seen_list_names()
    assert {"view_file", "write_to_file"} <= {n for names in tool_map.values() for n in names}


def test_agt_ac2_the_pairs_are_the_three_seen_and_grep_search_has_none():
    # AGT-AC2
    assert set(ANTIGRAVITY_TOOL_PAIRS) == {
        ("view_file", "read_file"), ("write_to_file", "write_file"), ("run_command", "run_command")}
    assert len(ANTIGRAVITY_TOOL_PAIRS) == 3
    assert "grep_search" not in {pair[0] for pair in ANTIGRAVITY_TOOL_PAIRS}
    # a pair is two names the observed streams show: the list name in `init.tools`, the step name in a tool step
    steps = seen_step_names("s02-read-file.jsonl", "s03-write-file.jsonl", "s04-run-command.jsonl")
    assert {"read_file", "write_file", "run_command"} <= steps
    for listed, step in ANTIGRAVITY_TOOL_PAIRS:
        assert step in steps, step
        if (listed, step) == ("run_command", "run_command"):
            continue  # the one exception: spelled alike in the step and hook name, not seen in the tool list (A29)
        assert listed in seen_list_names(), listed
    assert antigravity.tool_name("read_file") == "view_file"
    assert antigravity.tool_name("grep_search") == "grep_search"


def test_agt_ac3_no_name_of_either_set_is_mapped_two_ways():
    # AGT-AC3; AC 2 of the task
    assert mapped_two_ways(ANTIGRAVITY_TOOL_PAIRS, ANTIGRAVITY.tool_map) == []
    pairs = list(ANTIGRAVITY_TOOL_PAIRS)
    tool_map = dict(ANTIGRAVITY.tool_map)
    # a list name with two step names
    assert mapped_two_ways(pairs + [("view_file", "open_file")], tool_map) == ["view_file"]
    # a step name with two list names
    assert mapped_two_ways(pairs + [("read_url_content", "read_file")], tool_map) == ["read_file"]
    # a name under two capabilities
    planted = dict(tool_map)
    planted["search"] = ("grep_search", "view_file")
    assert mapped_two_ways(pairs, planted) == ["view_file"]


def test_agt_ac4_the_never_granted_list_is_the_spec_list_with_a_reason_each():
    # AGT-AC4; AC 3 of the task
    from_spec = spec_never_granted()
    assert "run_workflow" in from_spec and "browser_*" in from_spec and len(from_spec) == 21
    assert {"invoke_subagent", "manage_inbox"} <= from_spec
    assert set(ANTIGRAVITY_NEVER_GRANTED) == from_spec
    assert tool_names(ANTIGRAVITY, "subagent") == ()
    for name, reason in ANTIGRAVITY_NEVER_GRANTED.items():
        assert reason.strip() and "\n" not in reason, name
    mapped = {n for names in ANTIGRAVITY.tool_map.values() for n in names}
    for name in ANTIGRAVITY_NEVER_GRANTED:
        assert not any(fnmatchcase(m, name) for m in mapped), name
    # a step that declares every capability is given no never-granted tool
    granted = {n for capability in ANTIGRAVITY.tool_map if capability != "mcp:*" for n in tool_names(ANTIGRAVITY, capability)}
    granted |= set(tool_names(ANTIGRAVITY, "mcp:srv/tool"))
    assert "invoke_subagent" not in granted
    for name in ANTIGRAVITY_NEVER_GRANTED:
        assert not any(fnmatchcase(g, name) for g in granted), name


def test_eag_ac8_the_tool_map_holds_exactly_the_list_names_of_eag_b9():
    # EAG-AC8
    assert {k: v for k, v in ANTIGRAVITY.tool_map.items() if k != "mcp:*"} == LIST_NAMES_OF_EAG_B9
    assert set(ANTIGRAVITY.tool_map) == {*LIST_NAMES_OF_EAG_B9, "mcp:*"}
