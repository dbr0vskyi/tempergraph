"""`--delivery` on run and resume as the spelling of `settings.delivery` (ROP-AC14 to ROP-AC17, ROP-B16 to ROP-B19;
task AC 1, AC 2, AC 12). The fixture's own level names show that the engine holds none."""

from __future__ import annotations

import contextlib
import json
from pathlib import Path
from typing import Any

import pytest

from tempergraph.catalog import Catalog
from tempergraph.contracts import SettingDecl

from .conftest import hash_tree
from .fixtures.workflows import two_step
from .test_cli import cli, happy
from .test_loop_dry_run_setting import standin_paused
from .test_run import REVIEW, judge

LEVELS = SettingDecl(kind="choice", default="alpha", choices=("alpha", "beta"), meaning="A level of the fixture")
KEY = "settings.delivery"


def with_setting() -> Catalog:
    return Catalog(specs={"demo": two_step(settings={"delivery": LEVELS})})


def without_setting() -> Catalog:
    return Catalog(specs={"demo": two_step()})


def resolved_records(repo: Path, task: str) -> list[dict[str, Any]]:
    log = repo / ".tempergraph" / "runs" / "demo" / task / "run.jsonl"
    return [r for r in (json.loads(x) for x in log.read_text().splitlines()) if r.get("kind") == "settings_resolved"]


def row_of(rec: dict[str, Any]) -> dict[str, Any] | None:
    return next((r for r in rec["rows"] if r["key"] == KEY), None)


def pause(repo: Path, task: str, *argv: str) -> None:
    code, _, err = cli(repo, standin_paused(), "run", "demo", "notes", "--task-id", task, *argv,
                       catalog=with_setting())
    assert code == 3, err


def test_rop_ac14_delivery_and_set_record_the_same_value_from_the_flag_layer(repo: Path) -> None:  # ROP-AC14, AC 1
    for task, argv in (("D-1", ("--delivery", "beta")), ("D-2", ("--set", f"{KEY}=beta"))):
        code, _, err = cli(repo, happy(), "run", "demo", "notes", "--task-id", task, *argv, catalog=with_setting())
        assert code == 0, err
    one, two = (row_of(resolved_records(repo, t)[-1]) for t in ("D-1", "D-2"))
    assert one and two and one == two
    assert one["value"] == "beta" and one["layer"] == "flag"


def test_rop_ac14_a_value_outside_the_choices_is_refused_before_any_file(repo: Path) -> None:  # ROP-AC14, AC 1
    before = hash_tree(repo)
    for argv in (("run", "demo", "notes", "--task-id", "D-3"), ("run", "demo", "notes", "--check")):
        code, doc, err = cli(repo, happy(), *argv, "--delivery", "publish", catalog=with_setting())
        text = err + json.dumps(doc)
        assert code == 2 and "alpha" in text and "beta" in text, argv
    assert hash_tree(repo) == before


def test_rop_ac14_help_lists_the_option_on_run_and_resume(capsys: pytest.CaptureFixture[str]) -> None:  # ROP-AC14
    from tempergraph.cli.main import main

    for verb in ("run", "resume"):
        capsys.readouterr()
        with contextlib.suppress(SystemExit):
            main([verb, "--help"])
        assert "--delivery" in capsys.readouterr().out, verb


def test_rop_ac15_a_workflow_without_the_setting_refuses_before_spend(repo: Path) -> None:  # ROP-AC15, AC 2
    code, _, err = cli(repo, standin_paused(), "run", "demo", "notes", "--task-id", "N-1", catalog=without_setting())
    assert code == 3, err
    before = hash_tree(repo)
    for argv in (("run", "demo", "notes", "--task-id", "N-2"), ("run", "demo", "notes", "--check"),
                 ("resume", "demo", "N-1", "--decision", "proceed")):
        code, doc, err = cli(repo, standin_paused(), *argv, "--delivery", "x", catalog=without_setting())
        assert code == 2 and "demo" in err + json.dumps(doc), argv
    assert hash_tree(repo) == before


def test_rop_ac16_a_different_value_beside_set_or_settings_is_a_usage_error(repo: Path) -> None:  # ROP-AC16, AC 2
    (repo / "s.json").write_text(json.dumps({KEY: "beta"}))
    before = hash_tree(repo)
    for other in (("--set", f"{KEY}=beta"), ("--settings", "s.json")):
        code, _, err = cli(repo, happy(), "run", "demo", "notes", "--task-id", "C-1", "--delivery", "alpha", *other,
                           catalog=with_setting())
        assert code == 2 and "--delivery" in err, other
    assert hash_tree(repo) == before


def test_rop_ac16_the_same_value_twice_is_accepted(repo: Path) -> None:  # ROP-AC16, AC 2
    code, _, err = cli(repo, happy(), "run", "demo", "notes", "--task-id", "C-2", "--delivery", "beta",
                       "--set", f"{KEY}=beta", catalog=with_setting())
    assert code == 0, err


def test_rop_ac17_a_level_on_resume_replaces_the_earlier_one(repo: Path) -> None:  # ROP-AC17, AC 12
    pause(repo, "R-1", "--delivery", "alpha")
    ex = standin_paused()
    ex.steps, ex.judges = [REVIEW], [judge()]
    code, _, err = cli(repo, ex, "resume", "demo", "R-1", "--decision", "proceed", "--delivery", "beta",
                       catalog=with_setting())
    assert code == 0, err
    recs = resolved_records(repo, "R-1")
    assert [(row_of(r) or {}).get("value") for r in recs] == ["alpha", "beta"]
    assert all((row_of(r) or {}).get("layer") == "flag" for r in recs)


def test_rop_ac17_a_resume_naming_none_keeps_the_earlier_level(repo: Path) -> None:  # ROP-AC17, AC 12
    pause(repo, "R-2", "--delivery", "beta")
    ex = standin_paused()
    ex.steps, ex.judges = [REVIEW], [judge()]
    code, _, err = cli(repo, ex, "resume", "demo", "R-2", "--decision", "proceed", catalog=with_setting())
    assert code == 0, err
    recs = resolved_records(repo, "R-2")
    assert [(row_of(r) or {}).get("value") for r in recs] == ["beta", "beta"]
