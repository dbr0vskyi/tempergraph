"""`author verify` renews the diagram at rung 10 and only there (SCF-B16, SCF-B27; SCF-AC12, SCF-AC13)."""

from __future__ import annotations

import io
import json
from pathlib import Path
from typing import Any

import pytest

from tempergraph.author.scaffold import read_session, scaffold
from tempergraph.cli.main import main
from tempergraph.executors.registry import Registry
from tempergraph.executors.standins import standin
from tempergraph.model.diagram import diagram_model, to_mermaid
from tempergraph.package.loader import load_package

from .fixtures.packages import blueprint
from .test_scaffold import outcome, session

NAME = "tidy-ledger"
MODULE = "tidy_ledger"


def _two_units(o: dict[str, Any]) -> dict[str, Any]:
    bp = blueprint(name=NAME, outcome=o)
    bp["units"].append({"name": "polish", "kind": "script", "summary": "Polish the notes", "produces": [],
                        "reads": ["notes"], "gate": {"check": False, "judge": False, "signoff": False}})
    return bp


@pytest.fixture
def pkg(tmp_path: Path) -> Path:
    o = outcome()
    scaffold(read_session(session(tmp_path, o=o, bp=_two_units(o))), tmp_path / "out" / NAME)
    return tmp_path / "out" / NAME


def _verify(pkg: Path, tmp_path: Path) -> tuple[int, dict[str, Any]]:
    reg = Registry()
    reg.register(standin("claude"))
    out = io.StringIO()
    code = main(["author", "verify", str(pkg), "--json"], registry=reg, cwd=tmp_path, out=out, err=io.StringIO())
    return code, json.loads(out.getvalue())


def _states(doc: dict[str, Any]) -> dict[str, str]:
    return {r["name"]: r["state"] for r in doc["rungs"]}


def _change_shape(pkg: Path) -> None:
    """Swap the two units' order in the declaration and in the blueprint: the edges of the diagram change."""
    decl = pkg / "workflow" / MODULE / "__init__.py"
    text = decl.read_text()
    assert "order=['draft', 'polish']" in text
    decl.write_text(text.replace("order=['draft', 'polish']", "order=['polish', 'draft']"))
    bp = _json(pkg / "blueprint.json")
    bp["units"].reverse()
    (pkg / "blueprint.json").write_text(json.dumps(bp, indent=2))


def _held(pkg: Path) -> dict[str, bytes]:
    return {rel: (pkg / rel).read_bytes() for rel in ("stamp.json", "diagram/model.json", "diagram/workflow.md")}


def _json(p: Path) -> Any:
    return json.loads(p.read_text())


def test_a_shape_change_is_renewed_by_the_verification(pkg: Path, tmp_path: Path) -> None:
    """SCF-AC12: rung 10 renews the diagram, the stamp and the verify record after a shape change.
    AC 2 and AC 4 of task t1: stable on every shard, and no test deleted, retried or loosened."""
    code, doc = _verify(pkg, tmp_path)
    assert code == 0, json.dumps(doc["rungs"], indent=1)
    first_stamp = _json(pkg / "stamp.json")
    first_at = _json(pkg / "authoring.json")["verify"]["at"]
    _change_shape(pkg)
    code, doc = _verify(pkg, tmp_path)
    assert code == 0, json.dumps([r for r in doc["rungs"] if r["state"] != "passed"], indent=1)
    model = diagram_model(load_package(pkg).spec)
    assert _json(pkg / "diagram" / "model.json")["digest"] == model["digest"]
    stamp = _json(pkg / "stamp.json")
    assert stamp["shape_digest"] == model["digest"] != first_stamp["shape_digest"]
    assert to_mermaid(model) in (pkg / "diagram" / "workflow.md").read_text()
    assert stamp["stamped_at"] != first_stamp["stamped_at"]
    assert _json(pkg / "authoring.json")["verify"]["at"] == first_at  # its content (ok, rungs) did not change (AVR-B3)


def test_an_unchanged_shape_leaves_the_diagram_bytes(pkg: Path, tmp_path: Path) -> None:
    """SCF-AC12: a second passing verification on the same shape keeps both diagram files byte for byte. AC 4 of task t1."""
    assert _verify(pkg, tmp_path)[0] == 0
    before = _held(pkg)
    assert _verify(pkg, tmp_path)[0] == 0
    after = _held(pkg)
    for rel in ("diagram/model.json", "diagram/workflow.md"):
        assert after[rel] == before[rel], rel


def _break(pkg: Path, how: str) -> None:
    decl = pkg / "workflow" / MODULE / "__init__.py"
    text = decl.read_text()
    if how == "summary":
        assert "summary='Write the release notes'" in text
        decl.write_text(text.replace("summary='Write the release notes'", "summary=''"))
    elif how == "audit":
        assert "    return Workflow(\n" in text
        decl.write_text(text.replace("    return Workflow(\n", "    return Workflow(\n        allow_commands=['tg-no-such-program run'],\n", 1))
    else:
        assert "gate=Gate(check=draft_check," in text
        decl.write_text(text.replace("gate=Gate(check=draft_check,", "gate=Gate(check=draft_check, approval=True,", 1))


@pytest.mark.parametrize("how,rung", [("summary", "generated_tests"), ("audit", "audit"),
                                      ("blueprint", "compare")])
def test_another_wrong_package_still_fails_and_writes_nothing(pkg: Path, tmp_path: Path, how: str, rung: str) -> None:
    """SCF-AC13: a stale diagram plus another fault fails with that fault's finding; stamp and diagram stay. AC 4 of task t1."""
    assert _verify(pkg, tmp_path)[0] == 0
    _change_shape(pkg)
    _break(pkg, how)
    before = _held(pkg)
    code, doc = _verify(pkg, tmp_path)
    assert code == 2
    failed = [r for r in doc["rungs"] if r["state"] == "failed"]
    assert [r["name"] for r in failed] == [rung]
    codes = {f["code"] for f in failed[0]["findings"]}
    if how == "summary":
        assert "selftest-summaries" in codes
        assert "selftest-diagram_current" not in codes
    elif how == "blueprint":
        assert "blueprint-difference" in codes
    else:
        assert "check-program-missing" in codes
    assert _held(pkg) == before


def test_only_the_diagram_is_stale_and_rung_four_passes(pkg: Path, tmp_path: Path) -> None:
    """SCF-AC13: the generated_tests rung leaves the diagram's currency to rung 10.
    AC 2 and AC 4 of task t1: stable on every shard, and no test deleted, retried or loosened."""
    assert _verify(pkg, tmp_path)[0] == 0
    _change_shape(pkg)
    code, doc = _verify(pkg, tmp_path)
    assert _states(doc)["generated_tests"] == "passed", json.dumps([r for r in doc["rungs"] if r["state"] != "passed"], indent=1)
