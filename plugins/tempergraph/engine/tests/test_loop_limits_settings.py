"""The loop's nine caps as run settings with no value (LLIM-B1, LLIM-B2, LLIM-B3, LLIM-B6)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from tempergraph import detach
from tempergraph.executors.standins import standin
from tempergraph.package.manifest import read_manifests
from tempergraph.run import runner
from tempergraph.settings import CATALOG, ConfigFiles, SettingError, options_snapshot

from .conftest import hash_tree
from .test_autonomy import write_setting
from .test_cli import cli
from .test_loop_child import tickets
from .test_loop_dry_run_setting import standin_paused
from .test_loop_issue_cap_package import cap_of, declared
from .test_run import registry

KEYS = ("daily_cap_usd", "loop_min_room_usd", "analysis_cap_usd", "trial_cap_usd", "monthly_trial_cap_usd",
        "review_run_cap_usd", "review_run_share", "review_max_sessions", "loop_related_max")
PACKAGE_KEYS = KEYS[1:]  # `daily_cap_usd` stays a workflow field


def test_llim_ac1_each_key_is_in_the_catalog_with_no_default_and_its_range() -> None:  # LLIM-AC1
    for key in KEYS:
        entry = CATALOG[key]
        assert entry.scopes == frozenset({"run"}) and entry.default is None, key
    assert CATALOG["review_run_share"].check("0.5") == 0.5
    assert CATALOG["review_max_sessions"].check("3") == 3
    assert CATALOG["loop_related_max"].check(0) == 0
    for key in KEYS:  # a given 0 is kept as given, whatever the key
        assert CATALOG[key].check(0) == 0, key
    for key, bad in (("review_run_share", 1.5), ("review_max_sessions", -1), ("loop_related_max", 1.5),
                     ("trial_cap_usd", "x"), ("analysis_cap_usd", -1), ("monthly_trial_cap_usd", True)):
        with pytest.raises(SettingError) as e:
            CATALOG[key].check(bad)
        assert e.value.code == "setting_value", key


def test_llim_ac1_a_value_out_of_range_is_refused_before_any_file(repo: Path) -> None:  # LLIM-AC1
    code, _, _ = cli(repo, standin_paused(), "run", "demo", "notes", "--task-id", "L-1")
    assert code == 3
    before = hash_tree(repo)
    code, doc, err = cli(repo, standin_paused(), "run", "demo", "notes", "--task-id", "L-2",
                         "--set", "run.review_run_share=1.5")
    assert code == 2 and "setting_value" in err + json.dumps(doc)
    assert hash_tree(repo) == before


def test_llim_ac2_config_show_holds_the_layer_or_the_word_none(repo: Path) -> None:  # LLIM-AC2
    code, shown, _ = cli(repo, None, "config", "show", "demo")
    assert code == 0
    for key in KEYS:
        assert shown[key] == "none", key
        assert not any(r["key"] == f"run.{key}" for r in shown["rows"]), key
    code, shown, _ = cli(repo, None, "config", "show", "demo", "--set", "run.trial_cap_usd=7")
    row = next(r for r in shown["rows"] if r["key"] == "run.trial_cap_usd")
    assert row["value"] == 7 and row["layer"] == "flag" and "trial_cap_usd" not in shown
    assert shown["loop_related_max"] == "none"
    code, shown, _ = cli(repo, None, "config", "show", "demo", "--key", "run.loop_related_max")
    assert shown["loop_related_max"] == "none" and "trial_cap_usd" not in shown and shown["rows"] == []
    code, shown, _ = cli(repo, None, "config", "show", "demo", "--key", "run.attempt_cap")
    assert not any(k in shown for k in KEYS)
    write_setting(repo, daily_cap_usd=50, review_max_sessions=0)  # an old default in a file is a given value
    code, shown, _ = cli(repo, None, "config", "show", "demo")
    rows = {r["key"]: r for r in shown["rows"]}
    assert rows["run.daily_cap_usd"]["value"] == 50 and rows["run.daily_cap_usd"]["layer"].endswith(":defaults")
    assert rows["run.review_max_sessions"]["value"] == 0
    assert "daily_cap_usd" not in shown and "review_max_sessions" not in shown and shown["trial_cap_usd"] == "none"


def test_llim_ac3_a_package_declares_eight_keys_under_improvement(tmp_path: Path) -> None:  # LLIM-AC3
    doc = {"loop_min_room_usd": 2, "analysis_cap_usd": 3.5, "trial_cap_usd": 4, "monthly_trial_cap_usd": 40,
           "review_run_cap_usd": 5, "review_run_share": 0.5, "review_max_sessions": 0, "loop_related_max": 9}
    res = cap_of(declared(tmp_path, {"improvement": doc}))
    from tempergraph.settings import rows_json

    rows = {r["key"]: r for r in rows_json(res)}
    for key, value in doc.items():
        row = rows[f"run.{key}"]
        assert (row["value"], row["layer"], row["ref"]) == (value, "package", f"improvement.{key}"), key
    assert "run.daily_cap_usd" not in rows  # a workflow field, never an `improvement` key
    spec = declared(tmp_path, {"improvement": {"trial_cap_usd": 4}})
    shadow = cap_of(spec, flags={"run.trial_cap_usd": 9})
    row = next(r for r in rows_json(shadow) if r["key"] == "run.trial_cap_usd")
    assert row["value"] == 9 and {"layer": "package", "ref": "improvement.trial_cap_usd"} in row["shadowed"]
    bad = cap_of(declared(tmp_path, {"improvement": {"review_run_share": 1.5, "loop_related_max": -1}}))
    assert bad.values["run.review_run_share"] is None and bad.values["run.loop_related_max"] is None
    text = cap_of(declared(tmp_path, {"improvement": {"review_max_sessions": "2", "trial_cap_usd": "5"}}))
    assert text.values["run.review_max_sessions"] is None and text.values["run.trial_cap_usd"] is None  # text is no cap
    assert cap_of(declared(tmp_path, {"improvement": {"daily_cap_usd": 5}})).values["run.daily_cap_usd"] is None


def test_llim_ac6_a_declaration_out_of_range_is_a_warning_and_no_cap(tmp_path: Path) -> None:  # LLIM-AC6
    (tmp_path / ".claude-plugin").mkdir()
    (tmp_path / ".claude-plugin" / "plugin.json").write_text(json.dumps({"name": "demo-tgraph", "version": "1"}))
    base = {"schema_version": 1, "name": "demo", "entry": "m:f", "workflow_api": 0}

    def found(improvement: dict[str, Any]) -> list[Any]:
        (tmp_path / "tempergraph.json").write_text(json.dumps({**base, "improvement": improvement}))
        got = read_manifests(tmp_path)
        assert isinstance(got, list)
        return [f for f in got if f.code == "manifest-field-invalid"]

    for key, ok in (("review_max_sessions", 0), ("review_run_share", 1), ("trial_cap_usd", 0), ("loop_related_max", 7)):
        assert found({key: ok}) == [], key
    for key, bad in (("review_run_share", 1.5), ("review_max_sessions", -1), ("trial_cap_usd", "x"),
                     ("loop_related_max", True), ("analysis_cap_usd", None), ("loop_min_room_usd", -2),
                     ("review_max_sessions", "2"), ("trial_cap_usd", "5"), ("review_run_share", "0.5")):
        (f,) = found({key: bad})
        assert f.severity == "warning" and f"improvement.{key}" in f.message and "no cap" in f.message, key
    # an invalid `issue_cap` does not hide the warning of another invalid key of the same package (LLIM-B3)
    both = found({"issue_cap": 100, "review_run_share": 1.5, "trial_cap_usd": "5"})
    assert len(both) == 3 and all(f.severity == "warning" and "no cap" in f.message for f in both)
    for key in ("issue_cap", "review_run_share", "trial_cap_usd"):
        assert any(f"improvement.{key} " in f.message for f in both), key


def ticket_limits(repo: Path, monkeypatch: pytest.MonkeyPatch, task: str, flags: dict[str, Any]) -> Any:
    monkeypatch.setenv("TEMPERGRAPH_LOOP", "detached")
    monkeypatch.setattr(detach, "start", lambda *a, **k: True)
    from .fixtures.workflows import two_step

    for old in tickets():
        old.unlink()
    spec = two_step()
    opts, _ = options_snapshot(spec, flags, (), ConfigFiles())
    summary = {"lenses": {"friction": True}, "fault_fingerprints": ["abc"], "outcome_fingerprints": [],
               "fingerprints": ["abc"]}
    runner.hand_to_loop(repo / ".tempergraph", spec, task, f"demo/{task}", summary, None, registry(standin("claude")),
                        {}, options=opts)
    (t,) = tickets()
    return json.loads(t.read_text())


def test_llim_ac2_the_ticket_carries_a_given_value_under_limits(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # LLIM-AC2, AC 1: a given value reaches the loop child; none given leaves no key
    t = ticket_limits(repo, monkeypatch, "Q-1", {"run.trial_cap_usd": 7})
    assert t["limits"] == {"trial_cap_usd": 7}
    t = ticket_limits(repo, monkeypatch, "Q-2", {})
    assert t["limits"] == {}
