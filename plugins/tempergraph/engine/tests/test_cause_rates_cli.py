"""`improve rates`, the current version's rate in `improve backlog` and the clusters of `report --loop` (CRV-B11 to
CRV-B17, CRV-AC8 to CRV-AC11). Run logs are written by hand; no model is called."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from tempergraph.catalog import Catalog
from tempergraph.improve import proposals as prp
from tempergraph.package.loader import load, load_package
from tempergraph.store.layout import state_root_path

from .fixtures.packages import minimal_package
from .test_cause_analysis_cli import state_files
from .test_cause_rates import KEYS, run
from .test_cli import cli

WF = "release-notes"
OLD = "0.0.9+old"
PARAM = "param rate.min_runs = 10 (threshold, default_no_data, CRV-B7)"


@pytest.fixture
def world(repo: Path) -> tuple[Path, Catalog, dict[str, str], str]:
    """A package with runs of two versions: on the current one 40 runs reach `draft` and 4 reach `review`; a trial, a
    scenario, an evals run and a dry run of it record findings that no figure counts. Gives the repository, the
    catalog, the cluster id of each cause and the current version."""
    spec = load(minimal_package(repo / "workflows"))
    assert spec.package_root is not None
    cur = load_package(spec.package_root).workflow_version
    root = state_root_path(repo)
    for i in range(3):  # the old version: planted_cause in 2 of 3 runs
        run(root, f"o{i}", wf=WF, at="2026-02-01T10:00:00Z", content=OLD, unit="draft",
            findings=1 if i < 2 else 0, units=("draft",))
    for i in range(40):
        kw: dict[str, Any] = {}
        if i < 2:
            kw = {"findings": 1, "unit": "review", "cause": "review_cause"}
        elif 4 <= i < 7:
            kw = {"findings": 1, "unit": "draft", "cause": "planted_cause"}
        run(root, f"c{i:02d}", wf=WF, at="2026-03-01T10:00:00Z", content=cur,
            units=("draft", "review") if i < 4 else ("draft",), **kw)
    for name, extra in (("x-trial", {"origin": "trial"}), ("x-scn", {"origin": "scenario"}),
                        ("x-evals", {"origin": "evals"}), ("x-dry", {"dry": True})):
        run(root, name, wf=WF, at="2026-03-01T10:00:00Z", content=cur, units=("draft",), findings=1, unit="draft",
            cause="planted_cause", **extra)
    run(root, "n1", wf=WF, at="2026-03-01T10:00:00Z", content=cur, units=("other",), findings=1, unit="",
        cause="nounit_cause")
    ids = {str(c["cause"]): str(c["cluster_id"]) for c in prp.clusters(root, WF)}
    return repo, Catalog(specs={WF: spec}), ids, cur


def test_rates_prints_the_rows_of_a_cluster_crv_ac8(world: tuple[Path, Catalog, dict[str, str], str]) -> None:
    """CRV-AC8 (AC 1, AC 3): rows in order as text and as JSON with `params`; no file of the state root changes."""
    repo, catalog, ids, cur = world
    root = state_root_path(repo)
    before = state_files(root)
    code, text, err = cli(repo, None, "improve", "rates", WF, ids["planted_cause"], catalog=catalog)
    assert code == 0, err
    lines = text.strip().splitlines()
    assert lines[0].startswith(f"{OLD}: 2 of 3 runs, too few runs (3, needs 10)") and "%" not in lines[0]
    assert lines[1].startswith(f"{cur}: 3 of 40 runs") and "7.5%" in lines[1] and lines[-1] == PARAM
    assert f"first {WF}/o0 2026-02-01T10:00:00Z, last {WF}/o2 2026-02-01T10:00:00Z" in lines[0]  # AC 1, CRV-B11
    assert f"first {WF}/c00 2026-03-01T10:00:00Z, last {WF}/c39 2026-03-01T10:00:00Z" in lines[1]
    assert lines[1].endswith("(current)") and not lines[0].endswith("(current)")
    code, doc, err = cli(repo, None, "improve", "rates", WF, ids["planted_cause"], "--json", catalog=catalog)
    assert code == 0, err
    assert set(doc) == {"schema_version", "workflow", "cluster_id", "unit", "cause", "versions", "params"}
    assert (doc["schema_version"], doc["workflow"], doc["unit"], doc["cause"]) == (1, WF, "draft", "planted_cause")
    assert [v["version"] for v in doc["versions"]] == [OLD, cur] and all(set(v) >= KEYS for v in doc["versions"])
    old, now = doc["versions"]
    assert (old["occurrences"], old["denominator"], old["too_few_runs"], old["current"]) == (2, 3, True, False)
    assert old["rate"] is None and old["runs"] == 3 and old["first_run"]["thread"] == f"{WF}/o0"  # CRV-B5: no rate
    assert (now["occurrences"], now["denominator"], now["rate"], now["current"]) == (3, 40, 0.075, True)
    (p,) = [p for p in doc["params"] if p["name"] == "rate.min_runs"]
    assert p["value"] == 10 and p["provenance"] == "default_no_data"
    assert state_files(root) == before


def test_rates_names_no_first_or_last_run_of_a_version_with_no_run_crv_ac8(
        world: tuple[Path, Catalog, dict[str, str], str]) -> None:
    """CRV-AC8 (AC 1, AC 4): the text of a current version no run reached says `no runs` and names no run."""
    repo, catalog, ids, cur = world
    spec = catalog.specs[WF]
    assert spec.package_root is not None
    (spec.package_root / "prompts" / "draft.md").write_text("Write the notes for {request}, briefly.\n", encoding="utf-8")
    new = load_package(spec.package_root).workflow_version
    code, text, err = cli(repo, None, "improve", "rates", WF, ids["planted_cause"], catalog=catalog)
    assert code == 0, err
    lines = text.strip().splitlines()
    assert lines[2] == f"{new}: 0 of 0 runs, no runs  (current)" and new != cur
    assert f"last {WF}/c39" in lines[1] and "(current)" not in lines[1]


def test_rates_refuses_what_it_cannot_state_crv_ac9(world: tuple[Path, Catalog, dict[str, str], str]) -> None:
    """CRV-AC9 (AC 3): an unknown id, a cluster with no unit and an unknown workflow exit 2 and write nothing; a
    twin's id counts as listed; the backlog and the loop report give a no-unit cluster and an uncatalogued workflow
    a null `current_rate`."""
    repo, catalog, ids, _ = world
    root = state_root_path(repo)
    before = state_files(root)
    code, _, err = cli(repo, None, "improve", "rates", WF, "nope", catalog=catalog)
    assert code == 2 and "no cluster 'nope'" in err and "improve backlog" in err
    code, _, err = cli(repo, None, "improve", "rates", WF, ids["nounit_cause"], catalog=catalog)
    assert code == 2 and "names no unit" in err
    code, _, err = cli(repo, None, "improve", "rates", "nosuch", ids["planted_cause"], catalog=catalog)
    assert code == 2
    assert state_files(root) == before
    for name, side in (("tw1", "workflow"), ("tw2", "engine")):  # two clusters of one unit and cause fold as twins
        d = root / "runs" / WF / name
        d.mkdir(parents=True)
        f = {"fingerprint": f"{name}-fp", "thread": f"{WF}/{name}", "class": "fault", "side": side, "workflow": WF,
             "unit": "draft", "cause": "twin_cause", "at": f"2026-01-0{len(name) - 2}T00:00:00Z"}
        (d / "findings.json").write_text(json.dumps({"findings": [f]}), encoding="utf-8")
    (listed,) = [c for c in prp.clusters(root, WF) if c["cause"] == "twin_cause"]
    code, doc, err = cli(repo, None, "improve", "rates", WF, listed["twin_of"], "--json", catalog=catalog)
    assert code == 0 and doc["cluster_id"] == listed["twin_of"], err
    run(root, "g1", wf="ghost", findings=1)
    code, backlog, _ = cli(repo, None, "improve", "backlog", "--json", catalog=catalog)
    assert code == 0
    got = {c["cause"]: c["current_rate"] for c in backlog["clusters"]}
    assert got["nounit_cause"] is None and got["planted_cause"] is not None
    code, rep, _ = cli(repo, None, "report", "--loop", "all", "--json", catalog=catalog)
    assert code == 0
    ghost = next(w for w in rep["workflows"] if w["workflow"] == "ghost")
    assert [c["current_rate"] for c in ghost["clusters"]] == [None]
    mine = next(w for w in rep["workflows"] if w["workflow"] == WF)
    assert {c["cause"]: c["current_rate"] is None for c in mine["clusters"]}["nounit_cause"] is True


def test_backlog_shows_the_current_rate_crv_ac10(world: tuple[Path, Catalog, dict[str, str], str]) -> None:
    """CRV-AC10 (AC 2): each cluster carries the current version's row beside its all-time `runs`, in JSON and on
    its text line, a version of 4 runs says `too few runs`, and `rate.min_runs` is in `params`."""
    repo, catalog, ids, cur = world
    code, doc, err = cli(repo, None, "improve", "backlog", WF, "--json", catalog=catalog)
    assert code == 0, err
    by = {c["cause"]: c for c in doc["clusters"]}
    rate = by["planted_cause"]["current_rate"]
    assert (rate["version"], rate["occurrences"], rate["denominator"], rate["runs"], rate["too_few_runs"]) \
        == (cur, 3, 40, 40, False)
    few = by["review_cause"]["current_rate"]
    assert (few["runs"], few["occurrences"], few["too_few_runs"], few["rate"]) == (4, 2, True, None)
    assert rate["rate"] == 0.075
    assert doc["schema_version"] == 1
    assert any(p["name"] == "rate.min_runs" and p["value"] == 10 for p in doc["params"])
    code, text, err = cli(repo, None, "improve", "backlog", WF, catalog=catalog)
    assert code == 0, err
    lines = text.strip().splitlines()
    line = next(ln for ln in lines if ln.startswith(ids["planted_cause"]))
    assert f"{by['planted_cause']['runs']} runs" in line and "3 of 40 runs" in line
    assert "too few runs" in next(ln for ln in lines if ln.startswith(ids["review_cause"]))
    assert "no current rate" in next(ln for ln in lines if ln.startswith(ids["nounit_cause"]))
    assert lines[-1] == PARAM


def test_loop_report_lists_each_cluster_with_its_rate_crv_ac11(
        world: tuple[Path, Catalog, dict[str, str], str]) -> None:
    """CRV-AC11 (AC 2): under each workflow the clusters of its backlog with `current_rate`, in text and JSON,
    whatever the window, with `rate.min_runs` in `params`."""
    repo, catalog, ids, cur = world
    _, backlog, _ = cli(repo, None, "improve", "backlog", WF, "--json", catalog=catalog)
    order = [c["cluster_id"] for c in backlog["clusters"]]
    code, doc, err = cli(repo, None, "report", "--loop", "all", "--json", catalog=catalog)
    assert code == 0, err
    entry = next(w for w in doc["workflows"] if w["workflow"] == WF)
    assert [c["cluster_id"] for c in entry["clusters"]] == order
    first = entry["clusters"][0]
    assert set(first) >= {"cluster_id", "side", "unit", "cause", "runs", "current_rate"}
    planted = next(c for c in entry["clusters"] if c["cause"] == "planted_cause")
    assert (planted["current_rate"]["version"], planted["current_rate"]["occurrences"],
            planted["current_rate"]["denominator"]) == (cur, 3, 40)
    assert any(p["name"] == "rate.min_runs" and p["value"] == 10 for p in doc["params"])
    code, late, err = cli(repo, None, "report", "--loop", "1h", "--json", catalog=catalog)  # a window after every run
    assert code == 0, err
    late_entry = next(w for w in late["workflows"] if w["workflow"] == WF)
    assert late_entry["funnel"]["findings"] == 0
    assert [c["current_rate"] for c in late_entry["clusters"]] == [c["current_rate"] for c in entry["clusters"]]
    code, text, err = cli(repo, None, "report", "--loop", "1h", catalog=catalog)
    assert code == 0, err
    line = next(ln for ln in text.splitlines() if ids["planted_cause"] in ln)
    assert "3 of 40 runs" in line and "7.5%" in line
    assert sum(1 for ln in text.splitlines() if any(i in ln for i in order)) == len(order)
    assert PARAM in text
