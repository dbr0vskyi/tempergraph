"""The executor's reading of the gatekeeper's decision log (EAG-B5, EAG-AC6; AC 4 of task ag7).

Stand-in log text only: no process, no `agy`, no file.
"""

from __future__ import annotations

import pytest

from tempergraph.executors import antigravity as agy


def _names(text: str) -> list[str]:
    events = agy.read_decision_log(text)
    assert all(e.kind == "denied" for e in events)
    return [str(e.data["name"]) for e in events]


def test_eag_ac6_a_deny_line_gives_one_denied_event_named_as_a_listed_tool() -> None:
    # AC 4: `write_file` is the step name; the event carries the list name, as EAG-B19 gives a tool name
    assert _names("write_file deny\nread_file allow\n") == ["write_to_file"]


@pytest.mark.parametrize("text", ["", "read_file allow\n", "read_file allow\nwrite_file allow\n"])
def test_eag_ac6_allow_lines_and_an_empty_text_give_no_event(text: str) -> None:
    assert agy.read_decision_log(text) == []


def test_eag_ac6_a_name_of_neither_spelling_is_kept_and_a_hyphen_is_a_name() -> None:
    assert _names("some_tool deny\n") == ["some_tool"]
    assert _names("- deny\n") == ["-"]


def test_eag_ac6_two_deny_lines_give_two_events_in_order() -> None:
    assert _names("run_command deny\nbrowser_open deny\n") == ["run_command", "browser_open"]


@pytest.mark.parametrize("text", ["\n\n", "single\n", "three words here\n", "write_file maybe\n", "write_file deny extra\n"])
def test_eag_ac6_a_line_of_another_form_gives_no_event_and_raises_nothing(text: str) -> None:
    assert agy.read_decision_log(text) == []
