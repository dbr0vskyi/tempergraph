"""What a workflow declares it aims for: `improvement.aims` (AIM-B1 to AIM-B9)."""

from __future__ import annotations

import dataclasses
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

from tempergraph.constants import ExitCode
from tempergraph.executors.standins import answer, standin
from tempergraph.improve import aims, artifact, lenses, review
from tempergraph.improve.record import unit_decls
from tempergraph.package.loader import load_package
from tempergraph.package.manifest import read_manifests
from tempergraph.store.layout import state_root_path

from .fixtures.packages import minimal_package, write
from .fixtures.workflows import two_step
from .test_run import DRAFT, REVIEW, go, judge, registry

BLOCK: dict[str, Any] = {
    "targets": {"cost_usd": 0.01, "wall_minutes": 0, "touches": 0, "met_share": 0.9},
    "units": {"draft": {"purpose": "Turn the request into release notes", "cost_share": 0.1}},
    "invariants": ["docs/adr/*.adr.md"],
}
NONE_FOUND = '```json\n{"observations": [], "conformance": [], "none_found": true}\n```'


def declared(folder: Path, block: dict[str, Any] | None) -> Path:
    """A package folder whose engine manifest declares `block` as `improvement.aims` (no block when None)."""
    doc: dict[str, Any] = {"schema_version": 1, "name": "demo", "entry": "demo:workflow", "workflow_api": 1}
    if block is not None:
        doc["improvement"] = {"aims": block}
    write(folder, "tempergraph.json", doc)
    return folder


def aimed(tmp_path: Path, block: dict[str, Any] | None = BLOCK) -> Any:
    """The engine's two-step fixture workflow read from a package folder that declares `block`."""
    return dataclasses.replace(two_step(), package_root=declared(tmp_path / "pkg", block))


def runs(repo: Path, spec: Any, n: int, prefix: str = "C") -> Path:
    """`n` finished runs of the workflow. The aims are the loop's, read from the manifest after the run, so the runs
    start from the workflow's declaration alone (the fixture package folder holds only its manifest)."""
    for i in range(n):
        ex = standin("claude", steps=[DRAFT, REVIEW], judges=[judge(), judge()], text_events=True)
        run_spec = dataclasses.replace(spec, package_root=None)
        assert go(repo, ex, run_spec, task=f"{prefix}-{i}").exit_code is ExitCode.FINISHED
    return state_root_path(repo)


# -- AIM-AC1: the block and the manifest check --------------------------------------------------------------


def test_aim_ac1_a_package_loads_with_its_aims(tmp_path: Path) -> None:  # AIM-AC1 (AIM-B1)
    root = minimal_package(tmp_path)
    doc = json.loads((root / "tempergraph.json").read_text())
    doc["improvement"] = {"aims": BLOCK}
    write(root, "tempergraph.json", doc)
    got = aims.of(load_package(root).spec)
    assert got is not None and got.targets == {"cost_usd": 0.01, "wall_minutes": 0.0, "touches": 0.0,
                                               "met_share": 0.9}
    assert aims.unit_share(got, "draft") == 0.1 and got.invariants == ("docs/adr/*.adr.md",)
    assert aims.target(got, "cost_usd") == 0.01 and aims.target(got, "nothing") is None
    bare = minimal_package(tmp_path / "bare")
    assert aims.of(load_package(bare).spec) is None


@pytest.mark.parametrize(("block", "path"), [
    ({"target": {}}, "improvement.aims.target"),
    ({"targets": {"cost": 1}}, "improvement.aims.targets.cost"),
    ({"units": {"a": {"purpose": "x", "share": 0.1}}}, "improvement.aims.units.a.share"),
    ({"units": {"a": {"cost_share": 1.5}}}, "improvement.aims.units.a.cost_share"),
    ({"targets": {"met_share": 2}}, "improvement.aims.targets.met_share"),
    ({"invariants": ["../docs/*.md"]}, "improvement.aims.invariants"),
])
def test_aim_ac1_a_field_the_block_does_not_know_is_refused_by_its_path(
        tmp_path: Path, block: dict[str, Any], path: str) -> None:  # AIM-AC1 (AIM-B2)
    root = minimal_package(tmp_path)
    doc = json.loads((root / "tempergraph.json").read_text())
    doc["improvement"] = {"aims": block}
    write(root, "tempergraph.json", doc)
    got = read_manifests(root)
    assert isinstance(got, list)
    (f,) = [f for f in got if f.code == "manifest-field-invalid"]
    assert f.severity == "error" and f"tempergraph.json {path}:" in f.message


# -- AIM-AC2: the cost lens ---------------------------------------------------------------------------------


def test_aim_ac2_declared_aims_give_the_cost_lens_findings(repo: Path, tmp_path: Path) -> None:
    # AIM-AC2 (AIM-B3, AIM-B4, AIM-B5)
    spec = aimed(tmp_path)
    root = runs(repo, spec, 5)
    got = lenses.cost_rules(spec, root, spec.version, now=datetime.now(UTC))
    by = {f["rule"]: f for f in got["findings"]}
    assert by["run_over_target"]["provenance"] == {"source": "declared", "field": "improvement.aims.targets.cost_usd",
                                                   "value": 0.01}
    assert by["run_over_target"]["monthly_saving_usd"] > 0 and by["run_over_target"]["unit"] is None
    assert by["wall_over_target"]["provenance"]["field"] == "improvement.aims.targets.wall_minutes"
    share = by["unit_over_share"]
    assert share["unit"] == "draft" and share["share"] > 0.1
    assert share["provenance"] == {"source": "declared", "field": "improvement.aims.units.draft.cost_share",
                                   "value": 0.1}
    assert all("provenance" in f for f in got["findings"])
    plain = lenses.cost_rules(two_step(), root, spec.version, now=datetime.now(UTC))
    assert not {"run_over_target", "wall_over_target", "unit_over_share"} & {f["rule"] for f in plain["findings"]}
    assert all(f["provenance"]["source"] == "default_no_data" for f in plain["findings"])
    loose = aimed(tmp_path / "loose", {"targets": {"cost_usd": 1000}, "units": {"draft": {"cost_share": 1}}})
    assert not {"run_over_target", "unit_over_share"} & {
        f["rule"] for f in lenses.cost_rules(loose, root, spec.version, now=datetime.now(UTC))["findings"]}


def test_aim_ac2_the_arithmetic_of_a_declared_target() -> None:  # AIM-AC2 (AIM-B3, AIM-B4)
    got = aims.cost_findings(aims.Aims(targets={"cost_usd": 1.0}, units={"a": {"cost_share": 0.3}}),
                             [1.5] * 5, [], {"a": 6.0, "b": 4.0}, 1.0)
    by = {f["rule"]: f for f in got}
    assert by["run_over_target"]["monthly_saving_usd"] == 2.5
    assert by["unit_over_share"]["monthly_saving_usd"] == 3.0 and by["unit_over_share"]["unit"] == "a"
    assert aims.cost_findings(None, [1.5] * 5, [], {"a": 6.0}, 1.0) == []


# -- AIM-AC3: the session reviewer --------------------------------------------------------------------------


def reviewer_prompts(root: Path, spec: Any, task: str) -> dict[str, str]:
    seen: dict[str, str] = {}

    def reply(req: Any) -> Any:
        seen[req.session_key.split(".", 1)[1].rsplit(".", 1)[0]] = req.prompt
        return answer(NONE_FOUND, session_id="rv")

    t = {"state_root": str(root), "workflow": "demo", "task_id": task, "review": "full", "mode": "dev",
         "executor": "claude", "units": unit_decls(spec)}
    review.run(t, registry(standin("claude", judges=[reply] * 8)))
    return seen


def test_aim_ac3_a_units_purpose_and_share_reach_the_reviewer(repo: Path, tmp_path: Path) -> None:  # AIM-AC3 (AIM-B6)
    spec = aimed(tmp_path)
    root = runs(repo, spec, 1, "P")
    prompt = reviewer_prompts(root, spec, "P-0")["draft.1.step"]
    token = prompt.split("## Unit outcome\n<<")[1].split(">>")[0]
    part = prompt.split("## Unit outcome\n")[1].split(f"<</{token}>>")[0].splitlines()[1:]
    assert part == ["^Purpose: Turn the request into release notes", "^Declared share of a run's cost: 0.1"]
    bare = aimed(tmp_path / "bare", None)
    root = runs(repo, bare, 1, "Q")
    assert all("## Unit outcome" not in p for p in reviewer_prompts(root, bare, "Q-0").values())


# -- AIM-AC4: the artifact reviewer -------------------------------------------------------------------------


def test_aim_ac4_the_invariant_patterns_reach_the_artifact_view(repo: Path, tmp_path: Path) -> None:
    # AIM-AC4 (AIM-B7)
    write(repo, "docs/adr/one.adr.md", "# One\n")
    write(repo, "docs/adr/two.adr.md", "# Two\n")
    spec = aimed(tmp_path)
    root = runs(repo, spec, 1, "A")
    t = {"package_root": str(spec.package_root)}
    part = artifact._boundaries(t, root.parent)
    view = artifact.build_view(root, "demo", "A-0", request="r", statement="s", standards={}, criteria=[], diff=[],
                               token="tok", boundaries=part)
    shown = view.text.split("## Declared boundaries\n")[1].split("<</tok>>")[0].splitlines()
    assert shown[0] == "<<tok>>" and all(ln.startswith("^") for ln in shown[1:])
    assert "^docs/adr/*.adr.md: docs/adr/one.adr.md, docs/adr/two.adr.md" in shown
    none = artifact._boundaries({"package_root": str(aimed(tmp_path / "bare", None).package_root)}, root.parent)
    assert none == "" and "## Declared boundaries" not in artifact.build_view(
        root, "demo", "A-0", request="r", statement="s", standards={}, criteria=[], diff=[], token="tok").text


# -- AIM-AC5: run --check -----------------------------------------------------------------------------------


def codes(doc: dict[str, Any]) -> list[tuple[str, str]]:
    return [(w["code"], w["message"]) for w in doc["warnings"] if w["code"].startswith("aims_")]


def test_aim_ac5_run_check_warns_of_unmatched_patterns_and_stale_targets(repo: Path, tmp_path: Path) -> None:
    # AIM-AC5 (AIM-B8, AIM-B9)
    from tempergraph.cli.main import Catalog

    from .test_cli import cli

    spec = aimed(tmp_path, {"targets": {"cost_usd": 0.001}, "invariants": ["docs/specs/*.spec.md"]})
    assert aims.check_warnings(spec, repo, state_root_path(repo)) == [
        {"code": "aims_invariant_unmatched", "unit": None,
         "message": "improvement.aims.invariants pattern 'docs/specs/*.spec.md' matches no file of this repository"}]
    root = runs(repo, spec, 2, "S")
    got = aims.check_warnings(spec, repo, root)
    assert [w["code"] for w in got] == ["aims_invariant_unmatched", "aims_target_stale"]
    assert "targets.cost_usd" in got[1]["message"]
    write(repo, "docs/specs/one.spec.md", "# One\n")
    fine = aimed(tmp_path / "fine", {"targets": {"cost_usd": 1000, "wall_minutes": 1000, "touches": 5},
                                     "invariants": ["docs/specs/*.spec.md"]})
    assert aims.check_warnings(fine, repo, root) == []
    assert aims.check_warnings(two_step(), repo, root) == []
    assert aims.check_warnings(spec, repo, root, now=datetime(2030, 1, 1, tzinfo=UTC))[1:] == []  # no recent run
    pkg = minimal_package(tmp_path / "rn")  # `run --check` of a loaded package names its unmatched pattern
    doc = json.loads((pkg / "tempergraph.json").read_text())
    doc["improvement"] = {"aims": {"invariants": ["docs/nowhere/*.md"]}}
    write(pkg, "tempergraph.json", doc)
    loaded = load_package(pkg).spec
    code, out, err = cli(repo, standin("claude"), "run", loaded.name, "--check", "--json", "v1.2",
                         catalog=Catalog(specs={loaded.name: loaded}))
    assert code == 0, (out, err)
    assert [c for c, _ in codes(out)] == ["aims_invariant_unmatched"]
