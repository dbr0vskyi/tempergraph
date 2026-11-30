"""The engine names no workflow setting (task AC 1, AC 2, AC 3; DUR-B11, DUR-B17, FIN-AC6, FIN-AC7).
The fixture's setting is a made-up one (`tier`); the removed word is built from two pieces so that this file never
holds it whole."""

from __future__ import annotations

import contextlib
import json
from pathlib import Path
from typing import Any

import pytest

from tempergraph.catalog import Catalog
from tempergraph.contracts import SettingDecl
from tempergraph.durability.status import status
from tempergraph.run.finalize import FinalizerResult
from tempergraph.store.layout import state_root_path

from .conftest import hash_tree
from .test_cli import cli
from .test_finalizer_outcomes import happy, skips, spec_with
from .test_run import go, records

WORD = "deliv" + "ery"
TIER = SettingDecl(kind="choice", default="a", choices=("a", "b"), meaning="A tier of the fixture")
SRC = Path(__file__).resolve().parents[1] / "src"


def reads_tier(ctx: Any) -> FinalizerResult:
    return FinalizerResult(outcome="opened", reason=f"tier={ctx.settings['tier']}", url="https://example.test/p/1")


def tier_spec(fn: Any) -> Any:
    return spec_with(fn, settings={"tier": TIER})


def test_ac1_help_omits_the_option_and_the_option_is_refused(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    from tempergraph.cli.main import main

    option = "--" + WORD
    for verb in ("run", "resume"):
        capsys.readouterr()
        with contextlib.suppress(SystemExit):
            main([verb, "--help"])
        assert option not in capsys.readouterr().out, verb
    catalog = Catalog(specs={"demo": tier_spec(skips)})
    before = hash_tree(repo)
    for argv in (("run", "demo", "notes", "--task-id", "X-1"), ("run", "demo", "notes", "--check"),
                 ("resume", "demo", "X-1", "--decision", "proceed")):
        code, _, _ = cli(repo, happy(), *argv, option, "a", catalog=catalog)
        assert code == 2, argv
    assert hash_tree(repo) == before


def test_ac1_no_python_file_under_src_holds_the_word() -> None:
    found = [str(p) for p in SRC.rglob("*.py") if WORD in p.read_text(encoding="utf-8", errors="ignore").lower()]
    assert found == []


def test_ac2_status_carries_no_row_for_the_setting_and_keeps_the_finalizer_result(repo: Path) -> None:
    spec = tier_spec(skips)
    out = go(repo, happy(), spec, task="S-1", flags={"settings.tier": "b"})
    assert out.exit_code == 0, out.message
    root = state_root_path(repo)
    before = hash_tree(root)
    rows = status(root, {"demo": spec})["threads"]
    assert hash_tree(root) == before
    row = next(r for r in rows if r["thread_id"] == "demo/S-1")
    for key in ("thread_id", "workflow", "state", "alive", "pending_gates", "log_path", "exit_code"):
        assert key in row, key
    assert row["finalizer"]["manual_steps"] == ["add a remote", "push the branch"]
    assert WORD not in row and WORD not in json.dumps(row)


def test_ac3_fin_ac6_fin_ac7_a_finalizer_reads_its_setting_from_the_context(repo: Path) -> None:
    spec = tier_spec(reads_tier)
    assert go(repo, happy(), spec, task="F-1", flags={"settings.tier": "b"}).exit_code == 0
    assert go(repo, happy(), spec, task="F-2").exit_code == 0
    reasons = {t: [r for r in records(repo, t) if r["kind"] == "finalize"][0]["reason"] for t in ("F-1", "F-2")}
    assert reasons == {"F-1": "tier=b", "F-2": "tier=a"}
