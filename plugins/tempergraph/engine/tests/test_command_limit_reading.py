"""The reading before a run (CLRD-B10; ADR `a-gate-limit-follows-the-recorded-durations-of-its-commands`): `config show`
and `run --check` print `command_limits` from the rows the seconds are read from, and change no exit code, create no
thread and write no file under the state root. Engine fixtures with limits of seconds only."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from tempergraph.api import CheckResult, callable_ref
from tempergraph.catalog import Catalog
from tempergraph.store.layout import state_root_path

from .conftest import hash_tree
from .test_cli import cli, happy
from .test_command_killed import gate_flow

ARGV = ["sleep", "0.1"]
_NO_UNIT = object()  # a row written before the `unit` field


def _pass_check(ctx: Any) -> CheckResult:
    return CheckResult(result="PASS", evidence="reading")


def _seed(runs_root: Path, thread: str, duration: float, *, unit: Any = "b") -> None:
    """One row of `<runs_root>/<thread>/command_runs.jsonl`, finished alone, as `checks._store` writes it with the
    gate's `unit`."""
    run: dict[str, Any] = {"argv": ARGV, "cwd": None, "finished": True, "outcome": "finished",
                           "duration_s": duration, "at_base": False}
    row: dict[str, Any] = {"key": "k", "at_base": False, "run": run}
    if unit is not _NO_UNIT:
        row["unit"] = unit
    folder = runs_root / thread
    folder.mkdir(parents=True, exist_ok=True)
    with open(folder / "command_runs.jsonl", "a", encoding="utf-8") as fh:
        fh.write(json.dumps(row) + "\n")


def _show(repo: Path, spec: Any) -> tuple[int, Any, str]:
    return cli(repo, None, "config", "show", "demo", catalog=Catalog(specs={"demo": spec}))


def test_clrd_ac9_config_show_prints_the_limit_the_longest_recorded_run_and_a_notice(repo: Path) -> None:  # CLRD-AC9 (CLRD-B10), AC 5
    spec = gate_flow(repo, check=callable_ref(_pass_check), check_timeout_s=100)
    runs_root = state_root_path(repo) / "runs" / "demo"
    _seed(runs_root, "T-old", 90)  # 0.9 of the gate's limit of 100 s: above the share of 0.8
    _seed(runs_root, "T-older", 40)
    _seed(runs_root, "T-script", 500, unit=None)  # a script's command has no gate
    _seed(runs_root, "T-before", 95, unit=_NO_UNIT)  # a row written before this change
    before = hash_tree(repo)
    code, doc, err = _show(repo, spec)
    assert code == 0, err
    (entry,) = doc["command_limits"]
    assert entry["unit"] == "b" and entry["limit_s"] == 100 and entry["longest_recorded_s"] == 90
    assert entry["notice"] and "b" in entry["notice"]
    assert hash_tree(repo) == before  # no thread folder and no new file under the state root


def test_clrd_ac9_run_check_prints_the_same_reading_and_keeps_its_exit_code(repo: Path) -> None:  # CLRD-AC9 (CLRD-B10)
    spec = gate_flow(repo, check=callable_ref(_pass_check), check_timeout_s=100)
    runs_root = state_root_path(repo) / "runs" / "demo"
    _seed(runs_root, "T-old", 90)
    before = hash_tree(repo)
    code, doc, err = cli(repo, happy(), "run", "demo", "notes", "--check", catalog=Catalog(specs={"demo": spec}))
    assert code == 0 and doc["status"] == "ok", (err, doc)
    (entry,) = doc["command_limits"]
    assert entry["unit"] == "b" and entry["limit_s"] == 100 and entry["longest_recorded_s"] == 90
    assert entry["notice"] and "b" in entry["notice"]
    assert not (state_root_path(repo) / "runs" / "demo" / "T-1").exists()  # no thread of the new run
    assert hash_tree(repo) == before


@pytest.mark.parametrize("recorded", [70, 80])  # 80 is exactly the share of the limit: not above it
def test_clrd_ac9_a_longest_recorded_run_at_or_under_the_share_has_no_notice(repo: Path, recorded: float) -> None:  # CLRD-AC9 (CLRD-B10)
    spec = gate_flow(repo, check=callable_ref(_pass_check), check_timeout_s=100)
    _seed(state_root_path(repo) / "runs" / "demo", "T-old", recorded)
    code, doc, err = _show(repo, spec)
    assert code == 0, err
    (entry,) = doc["command_limits"]
    assert entry["longest_recorded_s"] == recorded and entry["limit_s"] == 100
    assert entry["notice"] is None


def test_clrd_ac9_a_gate_whose_check_ran_no_recorded_command_has_no_entry(repo: Path) -> None:  # CLRD-AC9 (CLRD-B10)
    spec = gate_flow(repo, check=callable_ref(_pass_check), check_timeout_s=100)
    code, doc, err = _show(repo, spec)  # no thread at all
    assert code == 0 and doc["command_limits"] == [], err
    _seed(state_root_path(repo) / "runs" / "demo", "T-old", 95, unit=_NO_UNIT)  # written before this change: no unit
    code, doc, err = _show(repo, spec)
    assert code == 0 and doc["command_limits"] == [], err
