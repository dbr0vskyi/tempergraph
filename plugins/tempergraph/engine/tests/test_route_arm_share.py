"""Route decisions with their alternatives, arm share per version and the loop's rare-arm rule (OBS-B8, RAS-B1 to
RAS-B5)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from tempergraph.constants import ExitCode
from tempergraph.executors.standins import standin
from tempergraph.improve import child, lenses, params
from tempergraph.improve.codehost import MemoryCodeHost
from tempergraph.improve.record import read_findings
from tempergraph.observe import report as rep
from tempergraph.observe import route_share
from tempergraph.store.layout import state_root_path

from .fixtures.workflows import routed, switched
from .test_routing import PLAIN, go, mode, recs
from .test_run import judge, records, registry


def run_set(repo: Path, light: int, full: int) -> list[str]:
    """Runs of the fixture with a two-arm route: `light` take the arm to the finalizer, `full` the arm to `review`."""
    tasks = []
    for i in range(light + full):
        task = f"A-{i}"
        if i < full:
            out = go(repo, routed(), [mode("full"), PLAIN], [judge(), judge()], task=task)
        else:
            out = go(repo, routed(), [mode("light")], [judge()], task=task)
        assert out.exit_code is ExitCode.FINISHED, out.message
        tasks.append(task)
    return tasks


def test_obs_ac4_a_route_record_names_its_alternatives_and_the_values_it_read(repo: Path) -> None:
    # OBS-AC4 (OBS-B8)
    go(repo, routed(), [mode("light")], [judge()])
    (r,) = recs(repo, "route")
    assert r["arm"] == "finalizer" and r["alternatives"] == ["review"] and r["values_read"] == ["mode"]
    assert "light" not in json.dumps({k: r[k] for k in ("alternatives", "values_read")})  # names, never values
    go(repo, switched(), [mode("light")], [judge()], task="S-1")
    (s,) = recs(repo, "route", "S-1")
    assert s["unit"] == "mode" and s["arm"] == "light" and s["alternatives"] == ["full"]


def test_ras_ac2_the_report_gives_each_arms_share_per_version(repo: Path) -> None:  # RAS-AC2 (RAS-B1)
    run_set(repo, light=2, full=18)
    doc = rep.report(state_root_path(repo))
    (row,) = doc["route_share"]
    assert (row["workflow"], row["version"], row["unit"], row["runs"], row["arms_known"]) == (
        "demo", "0.1.0", "draft", 20, True)
    arms = {a["arm"]: a for a in row["arms"]}
    assert arms["finalizer"]["runs"] == 2 and arms["finalizer"]["share"] == 0.1
    assert arms["review"]["runs"] == 18 and arms["review"]["share"] == 0.9
    assert arms["finalizer"]["cost_per_run_usd"] == 0.02 and arms["review"]["cost_per_run_usd"] == 0.04
    from tempergraph.cli.observe_cli import report_text

    assert "route demo@0.1.0 draft: finalizer 2/20 (10%, $0.02/run), review 18/20 (90%, $0.04/run)" in report_text(doc)


def test_ras_ac2_an_arm_no_run_took_is_listed_with_no_runs(repo: Path) -> None:  # RAS-AC2 (RAS-B1)
    run_set(repo, light=0, full=3)
    (row,) = rep.report(state_root_path(repo))["route_share"]
    assert {a["arm"]: a["runs"] for a in row["arms"]} == {"finalizer": 0, "review": 3}
    assert next(a for a in row["arms"] if a["arm"] == "finalizer")["cost_per_run_usd"] is None


def test_ras_ac3_a_run_recorded_before_alternatives_leaves_the_arms_unknown() -> None:  # RAS-AC3 (RAS-B2)
    older = {"kind": "route", "unit": "a", "arm": "b", "target": "b", "chosen_by": "predicate"}  # no alternatives
    newer = {**older, "alternatives": ["c"], "values_read": []}
    rows = route_share.shares([route_share.RunRoutes(workflow="w", version="1", cost=1.0, routes=[older]),
                               route_share.RunRoutes(workflow="w", version="1", cost=None, routes=[newer])])
    (row,) = rows
    assert row["arms_known"] is False and row["runs"] == 2
    assert {a["arm"]: a["runs"] for a in row["arms"]} == {"b": 2, "c": 0}
    assert route_share.text(rows)[0].endswith("; other arms unknown")


def test_ras_ac1_a_run_that_picks_twice_counts_once_for_its_first_arm(repo: Path) -> None:  # RAS-AC1 (RAS-B3)
    from .test_run import verdict_block

    back = judge(verdict_block("UNMET", defect_in="mode"))
    out = go(repo, routed(), [mode("full"), PLAIN, mode("light", sid="s-3")], [judge(), back, judge()])
    assert out.exit_code is ExitCode.FINISHED, out.message
    assert [r["arm"] for r in recs(repo, "route")] == ["review", "finalizer"]  # two picks in one run
    (row,) = rep.report(state_root_path(repo))["route_share"]
    assert row["runs"] == 1 and {a["arm"]: a["runs"] for a in row["arms"]} == {"finalizer": 0, "review": 1}


def summary_of(repo: Path, task: str) -> dict[str, Any]:
    return next(r for r in reversed(records(repo, task)) if r["kind"] == "finding_recorded")


def test_ras_ac4_a_rare_arm_of_twenty_runs_is_a_finding_that_files(repo: Path, tmp_path: Path) -> None:
    # RAS-AC4 (RAS-B4, RAS-B5)
    tasks = run_set(repo, light=1, full=19)
    root = state_root_path(repo)
    assert summary_of(repo, tasks[-1])["lenses"]["cost"] is True  # the twentieth exit is the cost lens's turn
    path = child.hand_off(root, routed(), tasks[-1], f"demo/{tasks[-1]}", summary_of(repo, tasks[-1]),
                          dry_run=False, judge_executor="claude", home=tmp_path / "home", operator_review="off")
    assert path is not None
    host = MemoryCodeHost()
    child.process(json.loads(path.read_text()), registry(standin("claude")), host)
    (f,) = [x for x in read_findings(root, "demo", tasks[-1]) if x["cause"].startswith("route_rare_arm")]
    assert f["cause"] == "route_rare_arm:finalizer" and f["unit"] == "draft" and f["files"] is True
    assert f["figures"]["share.finalizer"] == 0.05 and f["figures"]["share.review"] == 0.95
    assert f["figures"]["cost_per_run_usd.finalizer"] == 0.02 and f["figures"]["cost_per_run_usd.review"] == 0.04
    (issue,) = [i for i in host.issues if "route_rare_arm" in i["title"]]
    assert "`share.finalizer` 0.05" in issue["body"]
    assert "The share may be right" in f["remedy"] and "do not remove the arm" in f["remedy"]  # the finding's own record
    # LRR-B1, LRR-B8: the rare-arm rule names the remedy with its figures, and the finding's own words are not shown
    assert "`route_rare_arm_share`" in issue["body"] and "do not remove the arm" not in issue["body"]
    assert "(reads `share`, `runs`, `arm_runs`)" in issue["body"]


def test_ras_ac4_nineteen_runs_or_an_arm_at_the_share_make_no_finding(repo: Path) -> None:  # RAS-AC4 (RAS-B4)
    run_set(repo, light=1, full=18)
    got = lenses.cost_findings(state_root_path(repo), "demo", "0.1.0")
    assert not [f for f in got["findings"] if f["rule"] == "rare_arm"]  # nineteen runs: under the minimum
    go(repo, routed(), [mode("light")], [judge()], task="A-19")
    got = lenses.cost_findings(state_root_path(repo), "demo", "0.1.0")
    assert not [f for f in got["findings"] if f["rule"] == "rare_arm"]  # two in twenty is a share of 0.1, not under


def test_ras_ac5_the_rule_has_parameters_with_no_data_yet() -> None:  # RAS-AC5 (RAS-B4), IMD-AC3
    for name, want in (("route.min_runs", 20), ("route.rare_share", 0.1), ("route.recent_runs", 50)):
        p = params.PARAMS[name]
        assert p.value == want and p.provenance == "default_no_data" and "RAS-B4" in p.source
