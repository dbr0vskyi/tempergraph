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
    # the concrete keys of the resolved rows: `run.<name>`, `<unit>.<name>`, `judge:<unit>.<name>`, `settings.<name>`
    assert {"settings.tone", "settings.depth", "settings.title_text", "draft.timeout_s", "run.worktree.root",
            "draft.effort", "judge:draft.timeout_s", "review.retry_budget"} <= keys
    assert not keys & {"tone", "depth", "timeout_s", "effort"}  # no bare name is a key of a row
    defaults = issue_context.declared_settings(declared)["defaults"]
    assert defaults["settings.depth"] == 3 and defaults["settings.tone"] == "plain" and defaults["draft.timeout_s"] == 600
    assert defaults["run.worktree.read_worktreeinclude"] is True
    assert defaults["run.workspace"] == "auto" and defaults["draft.retry_budget"] == 2
    assert "settings.title_text" not in defaults and "draft.model" not in defaults  # a text, a model: never carried
    choices = issue_context.declared_settings(declared)["choices"]
    assert choices["settings.tone"] == ["plain", "terse"]
    assert choices["draft.effort"] == ["low", "medium", "high", "xhigh", "max"] and "settings.depth" not in choices


def test_lrc_ac1_a_default_is_the_value_the_workflow_declares_else_the_catalogs() -> None:
    from tempergraph.api import Gate, Judge, Step, Workflow

    from .fixtures.workflows import crit, named

    unit = Step(prompt="Do {request}", tools=["read"], gate=Gate(judge=Judge(stance="Verify."), criteria=[crit("c1")],
                                                              retry_budget=4))
    spec = named(Workflow(order=["a"], units={"a": unit}, issue_repository="acme/x"))
    defaults = issue_context.declared_settings(child.declared_names(spec))["defaults"]
    assert defaults["a.retry_budget"] == 4  # the workflow's, not the catalog's 2
    assert defaults["a.loop_budget"] == 1  # the catalog's


def test_lrc_ac1_the_ticket_holds_the_command_prefixes_its_units_declare_and_no_id_is_one() -> None:
    declared = _declared()
    prefixes = issue_context.declared_prefixes(declared)
    assert {"pytest", "git status"} <= prefixes  # a unit's `commands` and the workflow's `allow_commands`
    assert not (prefixes - {"pytest"}) & issue_context.declared_set(declared)  # a prefix with a blank is never an id
    assert "git status" in issue_context.declared_tools(declared)  # LRF-B22: a declared prefix counts as granted


def test_lrc_ac1_a_setting_key_is_an_id_the_ticket_declares() -> None:
    declared = _declared()
    names = issue_context.declared_set(declared)
    for key in ("settings.tone", "run.worktree.root", "draft.retry_budget", "judge:draft.model", "review.timeout_s"):
        assert report_fields.admit("id", key, names) == key
    assert report_fields.admit("id", "tone", names) is None  # a bare name is no key of a row
    assert report_fields.admit("id", "zq9canary", names) is None


def test_lrc_ac1_a_ticket_of_an_earlier_engine_declares_no_setting_and_no_prefix() -> None:
    old = {"workflow": "demo", "units": ["draft"], "criteria": [], "checks": [], "aliases": []}
    got = issue_context.declared_settings(old)
    assert got == {"keys": [], "defaults": {}, "choices": {}, "digests": {}}
    assert issue_context.declared_prefixes(old) == frozenset()
    assert issue_context.declared_settings(None) == {"keys": [], "defaults": {}, "choices": {}, "digests": {}}
    assert issue_context.declared_prefixes(None) == frozenset()


def test_lrc_ac1_the_mode_is_an_enum_of_the_two_modes_and_a_declared_choice_is_one_of_its_list() -> None:
    mode = report_sets.closed("workspace_mode")
    assert mode == {"in_place", "worktree"}
    assert report_fields.admit("enum", "worktree", allowed=mode) == "worktree"
    assert report_fields.admit("enum", "in_place", allowed=mode) == "in_place"
    assert report_fields.admit("enum", "auto", allowed=mode) is None
    assert report_fields.admit("enum", "zq9canary", allowed=mode) is None
    assert {"changed", "unchanged"} == report_sets.WORKSPACES  # the pause's list is left alone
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
