"""The loop's daily issue cap as a run setting `run.loop_issue_cap` (ICAP-B1, ICAP-B2, ICAP-AC1, ICAP-AC2)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from tempergraph.settings import CATALOG, SettingError

from .conftest import hash_tree
from .test_autonomy import paused_then_resumed, write_setting
from .test_cli import cli
from .test_loop_dry_run_setting import standin_paused

KEY = "run.loop_issue_cap"


def test_icap_ac1_the_key_is_in_the_catalog_with_its_range() -> None:  # ICAP-AC1
    entry = CATALOG["loop_issue_cap"]
    assert entry.scopes == frozenset({"run"}) and entry.default is None  # no cap by default (AC 1)
    check = entry.check
    assert [check(v) for v in (0, 3, 50, "7")] == [0, 3, 50, 7]
    for bad in (-1, 51, "x", True, 1.5):
        with pytest.raises(SettingError) as e:
            check(bad)
        assert e.value.code == "setting_value"


def test_icap_ac1_config_show_prints_the_value_and_its_layer(repo: Path) -> None:  # ICAP-AC1
    from tempergraph.settings import ConfigFiles, options_snapshot, resolve

    from .fixtures.workflows import two_step

    sp = two_step()
    opts, _ = options_snapshot(sp, {}, (), ConfigFiles())
    assert resolve(sp, opts).values[KEY] is None  # no file, no cap (AC 1); `config show` lists set keys only
    code, shown, _ = cli(repo, None, "config", "show", "demo")
    assert code == 0 and not any(r["key"] == KEY for r in shown["rows"])
    write_setting(repo, loop_issue_cap=0)
    code, shown, _ = cli(repo, None, "config", "show", "demo")
    row = next(r for r in shown["rows"] if r["key"] == KEY)
    assert code == 0 and row["value"] == 0 and row["layer"].endswith(":defaults")
    code, shown, _ = cli(repo, None, "config", "show", "demo", "--set", f"{KEY}=7")
    row = next(r for r in shown["rows"] if r["key"] == KEY)
    assert row["value"] == 7 and row["layer"] == "flag"


def test_icap_ac18_config_show_says_none_when_no_layer_sets_the_cap(repo: Path) -> None:  # ICAP-AC18, AC 3
    code, shown, _ = cli(repo, None, "config", "show", "demo")
    assert code == 0 and shown["loop_issue_cap"] == "none"  # the word, not a number and not a missing row
    assert not any(r["key"] == KEY for r in shown["rows"])  # the rows stay those of `settings_resolved` (RST-B9)
    code, shown, _ = cli(repo, None, "config", "show", "demo", "--key", KEY)
    assert shown["loop_issue_cap"] == "none" and shown["rows"] == []
    code, shown, _ = cli(repo, None, "config", "show", "demo", "--key", "run.attempt_cap")
    assert "loop_issue_cap" not in shown  # a filter that leaves the key out leaves the word out
    for argv in (("--set", f"{KEY}=7"), ("--set", f"{KEY}=0")):  # a set cap, 0 included, has its row and no word
        code, shown, _ = cli(repo, None, "config", "show", "demo", *argv)
        assert code == 0 and "loop_issue_cap" not in shown
        assert any(r["key"] == KEY for r in shown["rows"])
    write_setting(repo, loop_issue_cap=0)
    code, shown, _ = cli(repo, None, "config", "show", "demo")
    assert "loop_issue_cap" not in shown and next(r for r in shown["rows"] if r["key"] == KEY)["value"] == 0


def test_icap_ac1_a_bad_value_is_refused_in_the_same_words_before_any_file(repo: Path) -> None:  # ICAP-AC1
    code, _, _ = cli(repo, standin_paused(), "run", "demo", "notes", "--task-id", "C-1")
    assert code == 3
    before = hash_tree(repo)
    for argv in (("run", "demo", "notes", "--check"), ("run", "demo", "notes", "--task-id", "C-2"),
                 ("resume", "demo", "C-1", "--decision", "proceed")):
        code, doc, err = cli(repo, standin_paused(), *argv, "--set", f"{KEY}=51")
        text = err + json.dumps(doc)
        assert code == 2 and "setting_value" in text, argv
        assert "'51' is not a whole number from 0 to 50" in text or "51 is not a whole number from 0 to 50" in text, argv
    assert hash_tree(repo) == before
    code, _, err = cli(repo, standin_paused(), "run", "demo", "notes", "--check", "--set", f"{KEY}=50")
    assert code == 0, err


def test_icap_ac2_the_ticket_carries_the_cap_of_the_final_exit(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # ICAP-AC2: the file gains the key while the thread is paused
    t = paused_then_resumed(repo, monkeypatch, "C-3", lambda: write_setting(repo, loop_issue_cap=1))
    assert t["issue_cap"] == 1


def test_icap_ac2_a_removed_value_gives_no_cap(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # ICAP-AC2, AC 1
    from tempergraph.settings import config_paths
    from tempergraph.store.layout import home_path, state_root_path

    def remove() -> None:
        path = config_paths(state_root_path(repo), home_path())[0]
        assert path is not None
        path.unlink()

    write_setting(repo, loop_issue_cap=1)
    t = paused_then_resumed(repo, monkeypatch, "C-4", remove)
    assert t["issue_cap"] is None


def test_icap_ac2_an_unreadable_settings_file_gives_no_cap(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # ICAP-AC2, AC 1
    from tempergraph.settings import config_paths
    from tempergraph.store.layout import home_path, state_root_path

    def spoil() -> None:
        path = config_paths(state_root_path(repo), home_path())[0]
        assert path is not None
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("{not json")

    t: Any = paused_then_resumed(repo, monkeypatch, "C-5", spoil)
    assert t["issue_cap"] is None
