"""Every parameter of the loop says its kind and why (LLIM-B5, LLIM-B8, LLIM-B9; task nl1 AC 3)."""

from __future__ import annotations

import dataclasses
import json
from pathlib import Path

import pytest

from tempergraph.improve import params
from tempergraph.settings import config_paths
from tempergraph.store.layout import home_path, state_root_path

from .test_loop_report_reads import _thread, run


def test_llim_ac9_the_suite_names_a_parameter_with_no_kind_no_why_or_a_cap_with_a_value() -> None:  # AC 3; LLIM-AC9
    ok = params.PARAMS["mute.days"]
    assert params.problems(params.PARAMS) == []
    no_why = dataclasses.replace(ok, name="x.no_why", why="")
    cap_value = dataclasses.replace(ok, name="x.cap_value", kind="cap", value=5)
    table = {p.name: p for p in (ok, no_why, cap_value)}
    found = " ".join(params.problems(table))
    assert "x.no_why" in found and "x.cap_value" in found
    assert "mute.days" not in found


def test_llim_ac9_a_parameter_written_without_its_kind_cannot_be_built() -> None:  # AC 3; LLIM-AC9
    with pytest.raises(TypeError):
        params.Param(name="x.no_kind", value=1, why="a reason")  # type: ignore[call-arg]


def _params_of(repo: Path, *argv: str) -> tuple[int, str, str]:
    root = state_root_path(repo)
    _thread(root, "demo", 0)
    path = config_paths(root, home_path())[0]
    assert path is not None
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"schema_version": 1, "defaults": {"run.trial_cap_usd": 50}}), encoding="utf-8")
    return run(repo, "report", "--loop", "all", *argv)


def test_llim_ac5_ac8_a_cap_prints_no_value_and_every_parameter_its_kind(repo: Path) -> None:  # AC 3; LLIM-AC5; LLIM-AC8
    code, out, err = _params_of(repo, "--json")
    assert code == 0, err
    entries = json.loads(out)["params"]
    kinds = {e["name"]: e["kind"] for e in entries}
    assert set(kinds.values()) == {"cap", "threshold"} and kinds["trial_cap_usd"] == "cap"
    for e in entries:
        assert e["why"] and e["source"]
        if e["kind"] == "cap":
            assert "value" not in e and "provenance" not in e, e
        else:
            assert "value" in e and e["provenance"], e


def test_llim_ac5_the_text_names_the_kind_and_prints_no_number_for_a_cap(repo: Path) -> None:  # AC 3; LLIM-AC5
    code, out, err = _params_of(repo)
    assert code == 0, err
    lines = [ln for ln in out.splitlines() if ln.startswith("  param ")]
    assert lines and all("(cap," in ln or "(threshold," in ln for ln in lines)
    caps = [ln for ln in lines if "(cap," in ln]
    assert caps and all(" = " not in ln for ln in caps)
