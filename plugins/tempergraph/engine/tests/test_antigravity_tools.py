"""The two tool-name sets of `agy`, their pairs and the tools never granted (AGT-AC1 to AGT-AC4, EAG-AC8).

The declaration lives beside the `ANTIGRAVITY` entry of the capability table; the spec
`executor-antigravity-tools.spec.md` is the list the declaration is pinned to.
"""

from __future__ import annotations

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
TOOLS_SPEC = ROOT / "plugins" / "tempergraph" / "docs" / "specs" / "executor-antigravity-tools.spec.md"

LIST_NAMES_OF_EAG_B9 = {
    "read": ("view_file",), "search": ("grep_search",), "list": ("list_dir", "find_by_name"),
    "edit": ("replace_file_content", "multi_replace_file_content"), "write": ("write_to_file",),
    "shell": ("run_command",), "web_fetch": ("read_url_content",), "web_search": ("search_web",),
    "subagent": ("invoke_subagent",),
}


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
    assert set(ANTIGRAVITY_TOOL_SETS) == set(tool_map)
    assert {k: v for k, v in ANTIGRAVITY_TOOL_SETS.items() if k != "mcp:*"} == dict.fromkeys(
        (k for k in tool_map if k != "mcp:*"), "list")
    assert ANTIGRAVITY_TOOL_SETS["mcp:*"] == "rule-spelling"
    assert tool_map["read"] == ("view_file",)


def test_agt_ac2_the_pairs_are_the_three_seen_and_grep_search_has_none():
    # AGT-AC2
    assert set(ANTIGRAVITY_TOOL_PAIRS) == {
        ("view_file", "read_file"), ("write_to_file", "write_file"), ("run_command", "run_command")}
    assert len(ANTIGRAVITY_TOOL_PAIRS) == 3
    assert "grep_search" not in {pair[0] for pair in ANTIGRAVITY_TOOL_PAIRS}
    assert {step: listed for listed, step in ANTIGRAVITY_TOOL_PAIRS} == antigravity.TOOL_NAMES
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
    assert "run_workflow" in from_spec and "browser_*" in from_spec and len(from_spec) == 19
    assert set(ANTIGRAVITY_NEVER_GRANTED) == from_spec
    for name, reason in ANTIGRAVITY_NEVER_GRANTED.items():
        assert reason.strip() and "\n" not in reason, name
    mapped = {n for names in ANTIGRAVITY.tool_map.values() for n in names}
    for name in ANTIGRAVITY_NEVER_GRANTED:
        assert not any(fnmatchcase(m, name) for m in mapped), name
    # a planted list with a name added, and one with a name taken out, differ from the spec's
    added = {**ANTIGRAVITY_NEVER_GRANTED, "extra_tool": "x"}
    assert set(added) != from_spec
    removed = {k: v for k, v in ANTIGRAVITY_NEVER_GRANTED.items() if k != "schedule"}
    assert set(removed) != from_spec
    # a step that declares every capability is given no never-granted tool
    granted = {n for capability in ANTIGRAVITY.tool_map if capability != "mcp:*" for n in tool_names(ANTIGRAVITY, capability)}
    granted |= set(tool_names(ANTIGRAVITY, "mcp:srv/tool"))
    assert "invoke_subagent" in granted
    for name in ANTIGRAVITY_NEVER_GRANTED:
        assert not any(fnmatchcase(g, name) for g in granted), name


def test_eag_ac8_the_tool_map_holds_exactly_the_list_names_of_eag_b9():
    # EAG-AC8
    assert {k: v for k, v in ANTIGRAVITY.tool_map.items() if k != "mcp:*"} == LIST_NAMES_OF_EAG_B9
    assert set(ANTIGRAVITY.tool_map) == {*LIST_NAMES_OF_EAG_B9, "mcp:*"}
