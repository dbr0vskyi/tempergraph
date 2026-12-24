"""The run setting `run.outside_program_folders` (OSO-B7)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from tempergraph.contracts import CallableRef, Criterion, GateSpec
from tempergraph.run import check_worker
from tempergraph.run import checks as checkmod
from tempergraph.settings import CATALOG, ConfigFiles
from tests.test_settings import go, row, spec


def test_oso_ac7_the_catalog_holds_the_setting_with_an_empty_default() -> None:  # OSO-AC7
    entry = CATALOG["outside_program_folders"]
    assert "run" in entry.scopes and list(entry.default) == []
    res, findings = go(spec())
    assert findings == [] and list(res.values["run.outside_program_folders"]) == []


@pytest.mark.parametrize("value", [["/opt/outside"], ["/opt/a", "/srv/b"], []])
def test_oso_ac7_a_list_of_absolute_folders_is_accepted(value: list[str]) -> None:  # OSO-AC7
    res, findings = go(spec(), {"run.outside_program_folders": value})
    assert findings == [] and list(res.values["run.outside_program_folders"]) == value
    assert row(res, "run.outside_program_folders")["layer"] == "flag"


def test_oso_ac7_a_settings_file_layer_is_accepted() -> None:  # OSO-AC7
    files = ConfigFiles(user={"schema_version": 1, "defaults": {"run.outside_program_folders": ["/opt/outside"]}})
    res, findings = go(spec(), files=files)
    assert findings == [] and list(res.values["run.outside_program_folders"]) == ["/opt/outside"]


@pytest.mark.parametrize("value", [["tools/bin"], ["/opt/../etc"], ["/opt/ok", "rel"], 7, "/opt/outside", [3], None])
def test_oso_ac7_anything_else_is_refused(value: Any) -> None:  # OSO-AC7
    _, findings = go(spec(), {"run.outside_program_folders": value})
    assert [f.code for f in findings] == ["setting_value"], findings


def test_oso_ac7_the_folders_cross_the_check_worker_document() -> None:  # OSO-AC7
    gate = GateSpec(criteria=(Criterion(text="-"),), check=CallableRef(module="fixture", qualname="check"),
                    check_timeout_s=60)
    ctx = checkmod.CheckContext(unit="gate", workdir=Path("/tmp"), request={},
                                outside_program_folders=("/opt/a", "/srv/b"))
    doc = json.loads(json.dumps(check_worker.context_doc(gate, ctx)))
    assert doc["context"]["outside_program_folders"] == ["/opt/a", "/srv/b"]
    assert check_worker._context_from(doc).outside_program_folders == ("/opt/a", "/srv/b")
    assert checkmod.CheckContext(unit="gate", workdir=Path("/tmp"), request={}).outside_program_folders == ()
