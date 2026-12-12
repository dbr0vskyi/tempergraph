"""What the loop child's ticket declares for the conditions of a report, and the lists that admit it (LRC-AC1, LRC-B1,
LRC-B3, LRC-B5, LRF-B22)."""

from __future__ import annotations

from tempergraph.api import Setting
from tempergraph.improve import child, issue_context, report_fields, report_sets

from .fixtures.workflows import two_step


def _declared() -> dict[str, object]:
    spec = two_step(settings={"tone": Setting(kind="choice", default="plain", choices=["plain", "terse"]),
                              "depth": Setting(kind="int", default=3), "title_text": Setting(kind="text", default="x")})
    return child.declared_names(spec)


def test_lrc_ac1_the_ticket_holds_the_setting_keys_defaults_and_choices() -> None:
    declared = _declared()
    keys = set(issue_context.declared_settings(declared)["keys"])
    assert {"tone", "depth", "title_text", "timeout_s", "worktree.root", "effort"} <= keys
    defaults = issue_context.declared_settings(declared)["defaults"]
    assert defaults["depth"] == 3 and defaults["tone"] == "plain" and defaults["timeout_s"] == 600
    assert defaults["worktree.read_worktreeinclude"] is True
    assert "title_text" not in defaults  # a text setting's value is never carried
    choices = issue_context.declared_settings(declared)["choices"]
    assert choices["tone"] == ["plain", "terse"]


def test_lrc_ac1_the_ticket_holds_the_command_prefixes_its_units_declare_and_no_id_is_one() -> None:
    declared = _declared()
    prefixes = issue_context.declared_prefixes(declared)
    assert {"pytest", "git status"} <= prefixes  # a unit's `commands` and the workflow's `allow_commands`
    assert not (prefixes - {"pytest"}) & issue_context.declared_set(declared)  # a prefix with a blank is never an id
    assert "git status" in issue_context.declared_tools(declared)  # LRF-B22: a declared prefix counts as granted


def test_lrc_ac1_a_setting_key_is_an_id_the_ticket_declares() -> None:
    declared = _declared()
    names = issue_context.declared_set(declared)
    assert report_fields.admit("id", "tone", names) == "tone"
    assert report_fields.admit("id", "worktree.root", names) == "worktree.root"
    assert report_fields.admit("id", "zq9canary", names) is None


def test_lrc_ac1_a_ticket_of_an_earlier_engine_declares_no_setting_and_no_prefix() -> None:
    old = {"workflow": "demo", "units": ["draft"], "criteria": [], "checks": [], "aliases": []}
    got = issue_context.declared_settings(old)
    assert got == {"keys": [], "defaults": {}, "choices": {}}
    assert issue_context.declared_prefixes(old) == frozenset()
    assert issue_context.declared_settings(None) == {"keys": [], "defaults": {}, "choices": {}}
    assert issue_context.declared_prefixes(None) == frozenset()


def test_lrc_ac1_the_mode_is_an_enum_of_the_two_modes_and_a_declared_choice_is_one_of_its_list() -> None:
    mode = report_sets.closed("workspace_mode")
    assert mode == {"in_place", "worktree"}
    assert report_fields.admit("enum", "worktree", allowed=mode) == "worktree"
    assert report_fields.admit("enum", "in_place", allowed=mode) == "in_place"
    assert report_fields.admit("enum", "auto", allowed=mode) is None
    assert report_fields.admit("enum", "zq9canary", allowed=mode) is None
    assert report_sets.WORKSPACES == {"changed", "unchanged"}  # the pause's list is left alone
    words = report_sets.closed("setting_word")
    assert words is not None and {"auto", "high", "on_finish", "sibling"} <= words
    assert report_fields.admit("enum", "terse", allowed=frozenset({"plain", "terse"})) == "terse"
    assert report_fields.admit("enum", "zq9canary", allowed=frozenset({"plain", "terse"})) is None
    assert report_fields.FIELDS[("environment", "workspace_mode")] == "enum"
    assert report_fields.FIELDS[("environment", "setting_key")] == "id"
    assert report_fields.FIELDS[("environment", "setting_word")] == "enum"
    assert report_fields.FIELDS[("environment", "command_prefix")] == "tool name"


def test_lrc_ac1_the_catalog_choice_lists_are_the_words_the_catalog_takes() -> None:
    from tempergraph import settings

    for key, words in report_sets.SETTING_CHOICES.items():
        for word in words:
            settings.CATALOG[key].check(word)  # raises when the catalog refuses a word the list holds
        if key not in ("worktree.root", "worktree.base"):  # these two check by `release1` and take `ref:` forms too
            try:
                settings.CATALOG[key].check("zq9canary")
            except settings.SettingError:
                continue
            raise AssertionError(key)


def test_lrc_ac1_a_declared_prefix_is_a_tool_name_of_words_joined_by_single_spaces() -> None:
    allowed = issue_context.declared_prefixes(_declared())
    assert report_fields.admit("tool name", "git status", allowed=allowed) == "git status"
    assert report_fields.admit("tool name", "pytest", allowed=allowed) == "pytest"
    assert report_fields.admit("tool name", "git  status", allowed=frozenset({"git  status"})) is None
    assert report_fields.admit("tool name", "git status ", allowed=frozenset({"git status "})) is None
    assert report_fields.admit("tool name", "rm -rf zq9canary", allowed=allowed) is None  # not declared
    assert report_fields.admit("tool name", "git;status", allowed=frozenset({"git;status"})) is None
