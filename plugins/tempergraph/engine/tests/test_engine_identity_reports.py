"""`engine` and `source` in the reports of `author verify` and `upgrade-check` (EID-B3; EID-AC3)."""

from __future__ import annotations

import io
import json
import shutil
import time
from pathlib import Path
from typing import Any

import pytest

import tempergraph
from tempergraph.cli.main import main
from tempergraph.constants import ENGINE_VERSION
from tempergraph.executors.registry import Registry
from tempergraph.executors.standins import standin
from tempergraph.run.checks import CheckContext

from .fixtures.packages import minimal_package
from .test_scaffold import pkg  # noqa: F401  (the scaffolded minimal workflow)

ENGINE_ROOT = Path(tempergraph.__file__).resolve().parents[2]


def _verify(pkg_dir: Path, cwd: Path) -> tuple[int, dict[str, Any]]:
    reg = Registry()
    reg.register(standin("claude"))
    out = io.StringIO()
    code = main(["author", "verify", str(pkg_dir), "--json"], registry=reg, cwd=cwd, out=out, err=io.StringIO())
    return code, json.loads(out.getvalue())


def _check(pkg_dir: Path, cwd: Path, *extra: str) -> tuple[int, dict[str, Any]]:
    out = io.StringIO()
    code = main(["upgrade-check", str(pkg_dir), *extra], cwd=cwd, out=out, err=io.StringIO())
    return code, json.loads(out.getvalue())


def _has_identity(doc: dict[str, Any]) -> bool:
    return isinstance(doc.get("engine"), str) and bool(doc["engine"]) and isinstance(doc.get("source"), str) \
        and bool(doc["source"])


def test_eid_ac3_author_verify_prints_both_for_a_pass_a_failure_and_a_refusal(pkg: Path, tmp_path: Path) -> None:  # noqa: F811
    # EID-AC3
    code, doc = _verify(pkg, tmp_path)
    assert code == 0 and _has_identity(doc)
    reg = Registry()
    reg.register(standin("claude"))
    out = io.StringIO()
    code = main(["author", "verify", str(pkg), "--json", "--trial"], registry=reg, cwd=tmp_path, out=out,
                err=io.StringIO())
    refused = json.loads(out.getvalue())
    assert code == 2 and refused["refused"] == "trial-needs-case" and _has_identity(refused)
    decl = pkg / "workflow/release_notes/__init__.py"
    decl.write_text(decl.read_text().replace("gate=Gate(check=draft_check,", "gate=Gate(check=draft_check, approval=True,", 1))
    code, doc = _verify(pkg, tmp_path)
    assert code == 2 and doc["rungs"][1]["state"] == "failed" and _has_identity(doc)


def test_eid_ac3_upgrade_check_prints_both_for_a_pass_a_failure_and_a_refusal(
        tmp_path: Path, repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # EID-AC3
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path / "claude"))
    good = minimal_package(tmp_path / "good")
    code, doc = _check(good, repo)
    assert code == 0 and _has_identity(doc)
    bad = minimal_package(tmp_path / "bad")
    (bad / "prompts" / "draft.md").unlink()
    code, doc = _check(bad, repo, "--stamp")
    assert code == 4 and _has_identity(doc)
    # the refusal `upgrade-check` has: an installed copy (a later-engine stamp gives no refusal in `check`)
    cached = minimal_package(tmp_path / "claude" / "plugins" / "cache" / "acme" / "release-notes")
    code, doc = _check(cached, repo, "--stamp")
    assert code == 2 and doc["refused"] and _has_identity(doc)


def test_eid_ac3_an_engine_fixture_reads_a_workspace_copy_back_from_source(pkg: Path, tmp_path: Path) -> None:  # noqa: F811
    # EID-AC3
    ws = tmp_path  # the package is `out/release-notes` of it, the engine copy `engcopy`
    copy = ws / "engcopy"
    copy.mkdir(parents=True)
    command = "python -m tempergraph author verify out/release-notes --json"
    shutil.copy(ENGINE_ROOT / "pyproject.toml", copy / "pyproject.toml")
    shutil.copytree(ENGINE_ROOT / "src", copy / "src",
                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "*.egg-info"))
    assert pkg == ws / "out" / "release-notes"
    ctx = CheckContext(unit="u", workdir=ws, request={}, out_dir=tmp_path / "runs", allow=(command,),
                       deadline_at=time.monotonic() + 300)
    r = ctx.run(command, python_path=["engcopy/src"])
    assert r.finished, r
    text = Path(r.output_path).read_text()
    doc = json.loads(text[text.index("{"):])
    assert doc["source"] == "engcopy/src"
    assert doc["engine"].startswith(ENGINE_VERSION)
