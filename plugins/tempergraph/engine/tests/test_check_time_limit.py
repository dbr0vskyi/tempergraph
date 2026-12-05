"""The time limit of a gate's check is a run setting, of every gate and of the outcome gate (CLIM-B1 to CLIM-B4)."""

from __future__ import annotations

import dataclasses
import json
from pathlib import Path
from typing import Any

import pytest

from tempergraph.contracts import OutcomeSpec, WorkflowSpec
from tempergraph.run.outcome import outcome_unit, parse_outcome, with_outcome
from tempergraph.settings import (
    ConfigFiles,
    config_paths,
    effective_spec,
    options_snapshot,
    resolve,
    rows_json,
)
from tempergraph.store.layout import home_path, state_root_path

from .conftest import hash_tree
from .fixtures.workflows import two_step
from .test_cli import cli
from .test_loop_dry_run_setting import standin_paused

KEY = "draft.check_timeout_s"
OUT_KEY = "outcome.check_timeout_s"


def _go(sp: WorkflowSpec, flags: dict[str, Any] | None = None, profiles: tuple[str, ...] = (),
        files: ConfigFiles | None = None) -> tuple[Any, list[Any]]:
    opts, findings = options_snapshot(sp, flags or {}, profiles, files or ConfigFiles())
    return resolve(sp, opts), findings


def _row(res: Any, key: str) -> dict[str, Any]:
    return next(r for r in rows_json(res) if r["key"] == key)


def _write_files(repo: Path, **doc: Any) -> None:
    path = config_paths(state_root_path(repo), home_path())[0]
    assert path is not None
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"schema_version": 1, **doc}))


def _outcome_doc(**extra: Any) -> dict[str, Any]:
    return {"schema_version": 1, "revision": 1, "statement": "s", "deliverables": [],
            "final": [{"id": "f1", "text": "It is good", "verified_by": "check"}], "intermediate": {}, **extra}


def _with_outcome_file(**extra: Any) -> WorkflowSpec:
    o = parse_outcome(_outcome_doc(**extra))
    assert isinstance(o, OutcomeSpec), o
    return dataclasses.replace(two_step(), outcome=o)


def _declared(seconds: int) -> WorkflowSpec:
    sp = two_step()
    units = dict(sp.units)
    units["draft"] = dataclasses.replace(units["draft"], gate=dataclasses.replace(units["draft"].gate,
                                                                                  check_timeout_s=seconds))
    return dataclasses.replace(sp, units=units)


def test_clim_ac1_the_key_shows_value_layer_and_ref_and_the_flag_wins() -> None:  # CLIM-AC1
    files = ConfigFiles(user={"schema_version": 1, "overrides": [{"workflow": "demo", "set": {KEY: 900}}],
                              "profiles": {"long": {KEY: 3600}}}, user_path=Path("/u/settings.json"))
    res, findings = _go(two_step(), files=files)
    assert not findings and res.values[KEY] == 900
    assert _row(res, KEY)["layer"] == "user:overrides"
    res, _ = _go(two_step(), profiles=("long",), files=files)
    row = _row(res, KEY)
    assert res.values[KEY] == 3600 and row["layer"] == "profile"
    assert row["shadowed"] and "ref" in row
    res, _ = _go(two_step(), {KEY: 7200}, profiles=("long",), files=files)
    row = _row(res, KEY)
    assert res.values[KEY] == 7200 and row["layer"] == "flag" and len(row["shadowed"]) == 2


def test_clim_ac1_1800_holds_when_no_layer_sets_it_and_the_gate_gets_the_value() -> None:  # CLIM-AC1
    res, _ = _go(two_step())
    assert res.values[KEY] == 1800
    res, _ = _go(two_step(), {KEY: 120})
    assert effective_spec(two_step(), res).units["draft"].gate.check_timeout_s == 120


def test_clim_ac1_a_unit_without_a_check_refuses_the_key() -> None:  # CLIM-AC1
    _, findings = _go(two_step(), {"review.check_timeout_s": 60})
    assert [f.code for f in findings] == ["setting_not_for_kind"]


def test_clim_ac1_config_show_and_run_check_print_the_same_row_and_digest(repo: Path) -> None:  # CLIM-AC1
    argv = ["--set", f"{KEY}=3600"]
    code, shown, _ = cli(repo, None, "config", "show", "demo", *argv)
    row = next(r for r in shown["rows"] if r["key"] == KEY)
    assert code == 0 and row["value"] == 3600 and row["layer"] == "flag"
    code, doc, err = cli(repo, standin_paused(), "run", "demo", "notes", "--check", *argv)
    assert code == 0, err
    assert doc["settings_digest"] == shown["settings_digest"]
    code, shown, _ = cli(repo, None, "config", "show", "demo", "--key", KEY)
    assert shown["rows"] == []  # no layer sets it: no row, and 1800 holds (the value test above)
    _write_files(repo, overrides=[{"workflow": "demo", "set": {KEY: 900}}])
    code, shown, _ = cli(repo, None, "config", "show", "demo", "--key", KEY)
    assert shown["rows"][0]["value"] == 900


def test_clim_ac1_a_bad_value_is_refused_before_any_file_and_a_good_one_accepted(repo: Path) -> None:  # CLIM-AC1
    code, _, _ = cli(repo, standin_paused(), "run", "demo", "notes", "--task-id", "C-1")
    assert code == 3
    before = hash_tree(repo)
    for bad in ("0", "1.5", "14401"):
        for argv in (("run", "demo", "notes", "--check"), ("run", "demo", "notes", "--task-id", "C-2"),
                     ("resume", "demo", "C-1", "--decision", "proceed")):
            code, doc, err = cli(repo, standin_paused(), *argv, "--set", f"{KEY}={bad}")
            assert code == 2 and "setting_value" in err + json.dumps(doc), (bad, argv)
    assert hash_tree(repo) == before
    for good in ("1", "14400"):
        code, _, err = cli(repo, standin_paused(), "run", "demo", "notes", "--check", "--set", f"{KEY}={good}")
        assert code == 0, err


def test_clim_ac2_a_declared_limit_is_the_workflow_unit_layer_and_loses_to_every_person_layer() -> None:  # CLIM-AC2
    res, _ = _go(_declared(3600))
    row = _row(res, KEY)
    assert res.values[KEY] == 3600 and row["layer"] == "workflow:unit"
    assert row["ref"] == "units.draft.gate.check_timeout_s"
    files = ConfigFiles(user={"schema_version": 1, "overrides": [{"workflow": "demo", "set": {KEY: 100}}],
                              "profiles": {"p": {KEY: 200}}})
    assert _go(_declared(3600), files=files)[0].values[KEY] == 100
    assert _go(_declared(3600), profiles=("p",), files=files)[0].values[KEY] == 200
    assert _go(_declared(3600), {KEY: 300}, profiles=("p",), files=files)[0].values[KEY] == 300


@pytest.mark.parametrize("seconds", [0, 14_401, True, 1.5])
def test_clim_ac2_an_outcome_file_with_a_limit_out_of_range_is_refused(seconds: Any) -> None:  # CLIM-AC2
    got = parse_outcome(_outcome_doc(check_timeout_s=seconds))
    assert isinstance(got, list) and got[0].code == "timeout-invalid" and got[0].unit == "outcome"


@pytest.mark.parametrize("seconds", [1, 14_400])
def test_clim_ac2_an_outcome_file_with_a_limit_in_range_reads(seconds: int) -> None:  # CLIM-AC2
    got = parse_outcome(_outcome_doc(check_timeout_s=seconds))
    assert isinstance(got, OutcomeSpec) and got.check_timeout_s == seconds


def test_clim_ac3_the_outcome_row_comes_from_the_file_and_the_flag_wins() -> None:  # CLIM-AC3
    sp = _with_outcome_file(check_timeout_s=3600)
    res, _ = _go(sp)
    row = _row(res, OUT_KEY)
    assert res.values[OUT_KEY] == 3600 and row["layer"] == "workflow:unit" and row["ref"] == "outcome.json"
    res, findings = _go(sp, {OUT_KEY: 7200})
    assert not findings and res.values[OUT_KEY] == 7200 and _row(res, OUT_KEY)["layer"] == "flag"
    files = ConfigFiles(user={"schema_version": 1, "overrides": [{"workflow": "demo", "set": {OUT_KEY: 500}}],
                              "profiles": {"p": {OUT_KEY: 600}}})
    assert _go(sp, files=files)[0].values[OUT_KEY] == 500
    assert _go(sp, profiles=("p",), files=files)[0].values[OUT_KEY] == 600


def test_clim_ac3_with_no_limit_in_the_file_1800_holds_and_the_compiled_gate_carries_the_value() -> None:  # CLIM-AC3
    sp = _with_outcome_file()
    res, _ = _go(sp)
    assert res.values[OUT_KEY] == 1800
    unit = outcome_unit(sp)
    assert unit is not None and unit.gate.check_timeout_s == 1800
    res, _ = _go(sp, {OUT_KEY: 4})
    eff = effective_spec(sp, res)
    assert eff.outcome is not None and eff.outcome.check_timeout_s == 4
    assert with_outcome(eff).units["outcome"].gate.check_timeout_s == 4


def test_clim_ac3_other_keys_of_the_outcome_unit_stay_refused() -> None:  # CLIM-AC3
    sp = _with_outcome_file()
    _, findings = _go(sp, {"outcome.retry_budget": 1})
    assert findings and findings[0].code in ("unknown_setting", "setting_not_for_kind")
