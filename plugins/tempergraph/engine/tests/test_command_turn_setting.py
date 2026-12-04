"""The run setting `run.command_turn_wait_s` (TRN-B6)."""

from __future__ import annotations

import pytest

from tempergraph.settings import ConfigFiles
from tests.test_settings import go, row, spec


def test_trn_ac4_default_is_3600() -> None:  # TRN-AC4
    res, findings = go(spec())
    assert findings == [] and res.values["run.command_turn_wait_s"] == 3600


@pytest.mark.parametrize("value", [0, 86_401])
def test_trn_ac4_out_of_range_is_refused(value: int) -> None:  # TRN-AC4
    _, findings = go(spec(), {"run.command_turn_wait_s": value})
    assert [f.code for f in findings] == ["setting_value"], findings


@pytest.mark.parametrize("value", [1, 86_400])
def test_trn_ac4_bounds_are_accepted(value: int) -> None:  # TRN-AC4
    res, findings = go(spec(), {"run.command_turn_wait_s": value})
    assert findings == [] and res.values["run.command_turn_wait_s"] == value
    assert row(res, "run.command_turn_wait_s")["layer"] == "flag"


def test_trn_ac4_a_settings_file_layer_shows_in_the_row() -> None:  # TRN-AC4
    files = ConfigFiles(user={"schema_version": 1, "defaults": {"run.command_turn_wait_s": 900}})
    res, findings = go(spec(), files=files)
    assert findings == [] and res.values["run.command_turn_wait_s"] == 900
    assert row(res, "run.command_turn_wait_s")["layer"] == "user:defaults"
