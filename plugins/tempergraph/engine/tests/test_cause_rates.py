"""The rate of a backlog cluster's cause on each workflow version (CRV-B1 to CRV-B10, CRV-AC1 to CRV-AC7) and the
rule of real runs it shares with the promotion window (PRO-B12, PRO-AC8). Run logs are written by hand, so a
run's exit time is the one the test gives."""

from __future__ import annotations

import dataclasses
import json
from pathlib import Path
from typing import Any

from tempergraph.api import Gate, Judge, Routing, Script, Step, Workflow
from tempergraph.constants import ExitCode
from tempergraph.executors.standins import answer, standin
from tempergraph.improve import params, rates
from tempergraph.improve import promotion as pro
from tempergraph.improve import proposals as prp
from tempergraph.observe import report
from tempergraph.package.loader import load, load_package
from tempergraph.run.events import records as read_records
from tempergraph.run.runner import start
from tempergraph.store.layout import state_root_path

from .fixtures.packages import minimal_package
from .fixtures.workflows import crit, named, two_step
from .test_run import NO_SLEEP, judge, registry

WF = "demo"
KEYS = {"version", "current", "per", "runs", "occurrences", "denominator", "rate", "first_run", "last_run",
        "too_few_runs", "engine_versions"}


def put(root: Path, wf: str, task: str, recs: list[tuple[str, dict[str, Any]]], default_ts: str) -> Path:
    d = root / "runs" / wf / task
    d.mkdir(parents=True, exist_ok=True)
    lines = [json.dumps({"kind": "schema", "schema": 1})]
    for i, (kind, f) in enumerate(recs, 1):
        lines.append(json.dumps({"ts": default_ts, **f, "kind": kind, "seq": i, "thread_id": f"{wf}/{task}",
                                 "segment": f.get("segment", 0)}))
    (d / "run.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return d / "run.jsonl"


def run(root: Path, task: str, *, wf: str = WF, at: str = "2026-03-01T10:00:00Z", content: str | None = None,
        wver: str | None = "0.1.0", units: tuple[str, ...] = ("a",), judgements: tuple[dict[str, Any], ...] = (),
        exit_code: int | None = 0, origin: str = "cli", dry: bool = False, rerun_of: dict[str, Any] | None = None,
        starts: list[dict[str, Any]] | None = None, findings: int = 0, unit: str = "a",
        cause: str = "planted_cause") -> Path:
    """One run log; `findings` member findings of (`unit`, `cause`) go to the run's `findings.json`."""
    begun = starts if starts is not None else [{
        **({"workflow_version": wver} if wver else {}), **({"content_version": content} if content else {}),
        "origin": origin, **({"dry_run": True} if dry else {}), **({"rerun_of": rerun_of} if rerun_of else {})}]
    recs: list[tuple[str, dict[str, Any]]] = [("run_started", s) for s in begun]
    recs += [("unit_entered", {"unit": u, "visit": 1}) for u in units]
    recs += [("judgement", dict(j)) for j in judgements]
    if exit_code is not None:
        recs.append(("run_exit", {"exit_code": exit_code}))
    path = put(root, wf, task, recs, at)
    if findings:
        fs = [{"fingerprint": f"{task}-{i}", "thread": f"{wf}/{task}", "class": "fault", "side": "workflow",
               "workflow": wf, "unit": unit, "cause": cause, "at": at} for i in range(findings)]
        (path.parent / "findings.json").write_text(json.dumps({"findings": fs}), encoding="utf-8")
    return path


def judged(statuses: dict[str, str], blockers: tuple[str, ...] = (), unit: str = "a") -> dict[str, Any]:
    return {"unit": unit, "statuses": [{"id": k, "status": v} for k, v in statuses.items()],
            "blockers": list(blockers)}


def the_cluster(root: Path, wf: str = WF) -> dict[str, Any]:
    (c,) = prp.clusters(root, wf)
    return c


def spec_at(version: str) -> Any:
    return dataclasses.replace(named(two_step()), version=version)


def by_version(rows: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    return {r["version"]: r for r in rows}


# -- PRO-B12: the one rule of real runs ------------------------------------------------------------------------


def test_real_runs_pro_ac8(tmp_path: Path) -> None:
    """PRO-AC8: the rule of real runs, as the promotion window and the rates read it."""
    cases: dict[str, tuple[dict[str, Any], bool]] = {
        "ok0": ({}, True), "ok4": ({"exit_code": 4}, True), "ok5": ({"exit_code": 5}, True),
        "paused": ({"exit_code": 3}, False), "noexit": ({"exit_code": None}, False),
        "trial": ({"origin": "trial"}, False), "scenario": ({"origin": "scenario"}, False),
        "evals": ({"origin": "evals"}, False), "child": ({"origin": "subworkflow:parent"}, False),
        "dry": ({"dry": True}, False),
        "rerun-trial": ({"rerun_of": {"thread_id": "demo/x", "origin": "trial"}}, False),
        "rerun-cli": ({"rerun_of": {"thread_id": "demo/x", "origin": "cli"}}, True),
        "dry-segment": ({"starts": [{"workflow_version": "0.1.0", "origin": "cli"},
                                    {"workflow_version": "0.1.0", "origin": "cli", "dry_run": True}]}, False)}
    for task, (kw, _) in cases.items():
        run(tmp_path, task, **kw)
    for task, (_, want) in cases.items():
        log = tmp_path / "runs" / WF / task / "run.jsonl"
        recs = list(read_records(log))
        assert pro.real_run(recs, report.fold(recs, log.parent)) is want, task


# -- CRV-B1: only real runs ---------------------------------------------------------------------------------


def test_only_real_runs_are_counted_crv_ac1(tmp_path: Path) -> None:
    """CRV-AC1 (AC 1, AC 3): ten finished runs count; a trial, a dry run and a run at a pause do not."""
    for i in range(10):
        run(tmp_path, f"t{i:02d}", findings=1 if i < 2 else 0)
    run(tmp_path, "x-trial", origin="trial", findings=1)
    run(tmp_path, "x-dry", dry=True)
    run(tmp_path, "x-paused", exit_code=3)
    got = rates.rows(tmp_path, None, the_cluster(tmp_path))
    assert len(got) == 1
    assert (got[0]["runs"], got[0]["denominator"], got[0]["occurrences"]) == (10, 10, 2)


# -- CRV-B2: the version of a segment ----------------------------------------------------------------------


def spanning(root: Path, task: str = "span") -> None:
    """A thread of two segments: on `1.0+aa` a judge blocks `c1` at `a` and the run pauses; resumed on `1.0+bb` the
    judge passes `c1` at `a` and the run reaches `b`. Its findings: the block and a cause at `a` made at the first
    exit, a cause at `b` made at the last, and one made before any exit, which no segment is found for."""
    t = ["2026-03-01T10:00:00Z", "2026-03-01T10:30:00Z", "2026-03-02T09:00:00Z", "2026-03-02T09:30:00Z"]
    put(root, WF, task, [
        ("run_started", {"ts": t[0], "workflow_version": "1.0", "content_version": "1.0+aa", "origin": "cli",
                         "engine_version": "0.9.0"}),
        ("unit_entered", {"ts": t[0], "unit": "a", "visit": 1}),
        ("judgement", {"ts": t[0], **judged({"c1": "UNMET"}, ("c1",))}),
        ("run_exit", {"ts": t[1], "exit_code": 3}),
        ("run_started", {"ts": t[2], "segment": 1, "workflow_version": "1.0", "content_version": "1.0+bb",
                         "origin": "cli", "engine_version": "0.9.1"}),
        ("judgement", {"ts": t[2], "segment": 1, **judged({"c1": "MET"})}),
        ("gate", {"ts": t[2], "segment": 1, "unit": "a", "token": "PROCEED"}),
        ("unit_entered", {"ts": t[2], "segment": 1, "unit": "b", "visit": 1}),
        ("run_exit", {"ts": t[3], "segment": 1, "exit_code": 0})], t[0])
    made = [("a", "judge_blocked:c1", t[1], t[0]), ("a", "planted_cause", t[1], None), ("b", "b_cause", t[3], t[2]),
            ("a", "early_cause", "2026-02-01T00:00:00Z", None)]
    fs = [{"fingerprint": f"{task}-{i}", "thread": f"{WF}/{task}", "class": "fault", "side": "workflow", "workflow": WF,
           "unit": u, "cause": c, "at": at, **({"segment_started": started} if started else {})}
          for i, (u, c, at, started) in enumerate(made)]
    (root / "runs" / WF / task / "findings.json").write_text(json.dumps({"findings": fs}), encoding="utf-8")


def test_a_record_counts_under_the_version_of_its_segment_crv_ac2(tmp_path: Path) -> None:
    """CRV-AC2 (AC 1): a thread whose segments ran on two versions is a run of each; the judge's block and the
    finding of the first segment count on the first version only, and what the second segment holds on the second."""
    spanning(tmp_path)
    cs = {str(c["cause"]): c for c in prp.clusters(tmp_path, WF)}
    runs = rates.scan(tmp_path, WF)
    assert [(r.thread, r.version) for r in runs] == [("demo/span", "1.0+aa"), ("demo/span", "1.0+bb")]
    block = by_version(rates.cluster_rows(runs, cs["judge_blocked:c1"], None))
    assert {v: (r["runs"], r["occurrences"], r["denominator"]) for v, r in block.items()} \
        == {"1.0+aa": (1, 1, 1), "1.0+bb": (1, 0, 1)}
    planted = by_version(rates.cluster_rows(runs, cs["planted_cause"], None))
    assert {v: (r["runs"], r["occurrences"], r["denominator"]) for v, r in planted.items()} \
        == {"1.0+aa": (1, 1, 1), "1.0+bb": (1, 0, 1)}
    assert planted["1.0+aa"]["first_run"] == {"thread": "demo/span", "ended_at": "2026-03-01T10:30:00Z"}
    assert planted["1.0+bb"]["last_run"] == {"thread": "demo/span", "ended_at": "2026-03-02T09:30:00Z"}
    assert (planted["1.0+aa"]["engine_versions"], planted["1.0+bb"]["engine_versions"]) == (["0.9.0"], ["0.9.1"])
    assert "engine 0.9.0" in rates.verb_text(planted["1.0+aa"])
    at_b = by_version(rates.cluster_rows(runs, cs["b_cause"], None))  # the first segment holds no record of `b`
    assert {v: (r["runs"], r["occurrences"]) for v, r in at_b.items()} == {"1.0+bb": (1, 1)}
    early = by_version(rates.cluster_rows(runs, cs["early_cause"], None))  # no segment found: the last version
    assert (early["1.0+aa"]["occurrences"], early["1.0+bb"]["occurrences"]) == (0, 1)


def test_a_cause_fixed_between_versions_reads_zero_on_the_later_one_crv_ac2(tmp_path: Path) -> None:
    """CRV-AC2 (AC 1, AC 4): ten runs blocked on one version and resumed on the next give 10 of 10 on the first
    and 0 of 10, rate 0, on the second: the fixed version does not show the cause it fixed."""
    for i in range(10):
        spanning(tmp_path, f"s{i}")
    planted = next(c for c in prp.clusters(tmp_path, WF) if c["cause"] == "planted_cause")
    got = by_version(rates.rows(tmp_path, None, planted))
    assert (got["1.0+aa"]["occurrences"], got["1.0+aa"]["denominator"], got["1.0+aa"]["rate"]) == (10, 10, 1.0)
    assert (got["1.0+bb"]["occurrences"], got["1.0+bb"]["denominator"], got["1.0+bb"]["rate"]) == (0, 10, 0)


def test_a_run_with_no_content_version_crv_ac2(tmp_path: Path) -> None:
    """CRV-AC2 (AC 1): the declared version and `?` stand in for a missing content version."""
    run(tmp_path, "declared", wver="0.3.0", findings=1)
    run(tmp_path, "none", wver=None)
    got = by_version(rates.rows(tmp_path, None, the_cluster(tmp_path)))
    assert set(got) == {"0.3.0", "?"} and got["0.3.0"]["runs"] == got["?"]["runs"] == 1
    assert got["0.3.0"]["engine_versions"] == []


# -- CRV-B3: a judge block is counted over judgements ---------------------------------------------------------


def test_a_judge_block_is_counted_over_judgements_crv_ac3(tmp_path: Path) -> None:
    """CRV-AC3 (AC 1, AC 4): 2 of 5 judgements on one version, 0 of 6 on a later one; other criteria and units
    are in neither figure."""
    cause = "judge_blocked:c1"
    run(tmp_path, "v1a", at="2026-03-01T10:00:00Z", findings=1, cause=cause, judgements=(
        judged({"c1": "UNMET"}, ("c1",)), judged({"c1": "MET"}), judged({"c1": "MET"}),
        judged({"c2": "UNMET"}, ("c2",)), judged({"c1": "UNMET"}, ("c1",), unit="b")))
    run(tmp_path, "v1b", at="2026-03-01T11:00:00Z", judgements=(judged({"c1": "UNMET"}, ("c1",)),
                                                              judged({"c1": "MET"})))
    run(tmp_path, "v2a", at="2026-03-02T10:00:00Z", wver="0.2.0", judgements=tuple(judged({"c1": "MET"})
                                                                                     for _ in range(6)))
    for i in range(9):  # enough runs on each version to state a rate (CRV-B5, CRV-B7)
        run(tmp_path, f"v1x{i}", at="2026-03-01T12:00:00Z")
        run(tmp_path, f"v2x{i}", at="2026-03-02T12:00:00Z", wver="0.2.0")
    got = by_version(rates.rows(tmp_path, None, the_cluster(tmp_path)))
    one, two = got["0.1.0"], got["0.2.0"]
    assert (one["per"], one["occurrences"], one["denominator"], one["rate"]) == ("judgements", 2, 5, 0.4)
    assert (two["occurrences"], two["denominator"], two["rate"]) == (0, 6, 0)


def test_a_criterion_without_an_id_is_matched_by_its_number_crv_ac3(tmp_path: Path) -> None:
    """CRV-AC3 (AC 1): a status whose `id` is null is matched by `n`, as the blockers list holds its number."""
    run(tmp_path, "t1", findings=1, cause="judge_blocked:2", judgements=(
        {"unit": "a", "statuses": [{"id": None, "n": 2, "status": "UNMET"}], "blockers": [2]},
        {"unit": "a", "statuses": [{"id": None, "n": 2, "status": "MET"}, {"id": None, "n": 3, "status": "MET"}],
         "blockers": []}))
    (row,) = rates.rows(tmp_path, None, the_cluster(tmp_path))
    assert (row["occurrences"], row["denominator"]) == (1, 2)


# -- CRV-B4: any other cause is counted over runs -------------------------------------------------------------


def test_any_other_cause_is_counted_over_runs_crv_ac4(tmp_path: Path) -> None:
    """CRV-AC4 (AC 1, AC 4): 3 of 10 runs, then 0 of 10; a run that entered the unit twice and a run with two
    findings count once."""
    for i in range(10):
        run(tmp_path, f"a{i:02d}", at="2026-03-01T10:00:00Z", findings=2 if i == 0 else 1 if i < 3 else 0,
            units=("a", "a") if i == 5 else ("a",))
    for i in range(10):
        run(tmp_path, f"b{i:02d}", at="2026-03-02T10:00:00Z", wver="0.2.0")
    got = by_version(rates.rows(tmp_path, None, the_cluster(tmp_path)))
    assert (got["0.1.0"]["per"], got["0.1.0"]["occurrences"], got["0.1.0"]["denominator"],
            got["0.1.0"]["rate"]) == ("runs", 3, 10, 0.3)
    assert (got["0.2.0"]["occurrences"], got["0.2.0"]["denominator"], got["0.2.0"]["rate"]) == (0, 10, 0)


def test_a_unit_that_writes_no_unit_entered_is_reached_crv_ac4(tmp_path: Path) -> None:
    """CRV-AC4 (AC 1): a run whose log holds only `script`, `check` and `gate` records of a unit reached it."""
    recs = [("run_started", {"workflow_version": "0.1.0", "origin": "cli"}),
            ("script", {"unit": "s", "name": "s", "phase": "unit", "exit_code": 0}),
            ("check", {"unit": "s", "result": "PASS"}), ("gate", {"unit": "s", "token": "PROCEED"}),
            ("run_exit", {"exit_code": 0})]
    for task in ("t1", "t2"):
        put(tmp_path, WF, task, recs, "2026-03-01T10:00:00Z")
    f = {"fingerprint": "t1-0", "thread": f"{WF}/t1", "class": "fault", "side": "workflow", "workflow": WF,
         "unit": "s", "cause": "planted_cause", "at": "2026-03-01T10:00:00Z"}
    (tmp_path / "runs" / WF / "t1" / "findings.json").write_text(json.dumps({"findings": [f]}), encoding="utf-8")
    (row,) = rates.rows(tmp_path, None, the_cluster(tmp_path))
    assert (row["runs"], row["occurrences"], row["denominator"]) == (2, 1, 2)


def _probe(ctx: Any) -> dict[str, str]:
    (ctx.workdir / "first.md").write_text("first\n", encoding="utf-8")
    return {}


def test_a_run_reaches_its_script_unit_crv_ac4(tmp_path: Path) -> None:
    """CRV-AC4 (AC 1): a run the engine made through a script unit and a step counts at each: the script unit's own
    records hold no `unit_entered`, and a cause at it is 1 of 1 runs."""
    folder = tmp_path / "plain"
    folder.mkdir()
    wf = named(Workflow(order=["probe", "writer"], issue_repository="acme/x", routing=Routing(description="Reach"), units={
        "probe": Script(call=_probe, produces={}, side_effects="workspace", gate=Gate()),
        "writer": Step(prompt="Write for {request}", tools=["read", "write"], produces={"again": "file"},
                       gate=Gate(judge=Judge(stance="Verify.", brief="Read first.md"), criteria=[crit("c-file")]))}))
    ex = standin("claude", steps=[answer("Wrote\nARTIFACT again: first.md", session_id="s-1")], judges=[judge()])
    out = start(wf, "T-1", {"request": "notes"}, folder, registry(ex), NO_SLEEP)
    assert out.exit_code is ExitCode.FINISHED, out.message
    root = state_root_path(folder)
    log = root / "runs" / wf.name / "T-1" / "run.jsonl"
    kinds = {str(r.get("kind")) for r in read_records(log) if r.get("unit") == "probe"}
    assert "gate" in kinds and "unit_entered" not in kinds
    at = next(str(r["ts"]) for r in read_records(log) if r.get("kind") == "run_exit")
    planted = [{"fingerprint": f"fp-{u}", "thread": f"{wf.name}/T-1", "class": "fault", "side": "workflow",
                "workflow": wf.name, "unit": u, "cause": "planted_cause", "at": at} for u in ("probe", "writer")]
    (log.parent / "findings.json").write_text(json.dumps({"findings": planted}), encoding="utf-8")
    by_unit = {str(c["unit"]): c for c in prp.clusters(root, wf.name)}
    for unit in ("probe", "writer"):
        (row,) = rates.rows(root, None, by_unit[unit])
        assert (row["runs"], row["occurrences"], row["denominator"]) == (1, 1, 1), unit


# -- CRV-B5, CRV-B6: the row, the first and the last run ------------------------------------------------------


def test_a_row_holds_its_keys_and_its_first_and_last_run_crv_ac5(tmp_path: Path) -> None:
    """CRV-AC5 (AC 1, AC 4): nine keys on every row, a null rate at a denominator of 0, first and last by exit
    time with a tie to the thread name."""
    run(tmp_path, "t3", at="2026-03-01T10:00:00Z", findings=1)
    run(tmp_path, "t1", at="2026-03-01T08:00:00Z")
    run(tmp_path, "t2", at="2026-03-01T09:00:00Z")
    run(tmp_path, "tie-b", at="2026-03-01T09:30:00Z", wver="0.2.0")
    run(tmp_path, "tie-a", at="2026-03-01T09:30:00Z", wver="0.2.0")
    run(tmp_path, "solo", at="2026-03-05T09:30:00Z", wver="0.3.0")
    rows = rates.rows(tmp_path, spec_at("0.4.0"), the_cluster(tmp_path))
    assert [r["version"] for r in rows] == ["0.1.0", "0.2.0", "0.3.0", "0.4.0"]
    assert all(set(r) >= KEYS for r in rows)
    one, two, three, current = rows
    assert one["first_run"] == {"thread": "demo/t1", "ended_at": "2026-03-01T08:00:00Z"}
    assert one["last_run"] == {"thread": "demo/t3", "ended_at": "2026-03-01T10:00:00Z"}
    assert two["first_run"]["thread"] == "demo/tie-a" and two["last_run"]["thread"] == "demo/tie-b"
    assert three["first_run"] == three["last_run"] and three["first_run"]["thread"] == "demo/solo"
    assert (current["runs"], current["denominator"], current["rate"]) == (0, 0, None)
    assert current["first_run"] is None and current["last_run"] is None and current["current"] is True
    assert one["current"] is False


# -- CRV-B7, CRV-B8: too few runs and the row as text ---------------------------------------------------------


def test_too_few_runs_and_the_text_of_a_row_crv_ac6(tmp_path: Path) -> None:
    """CRV-AC6 (AC 2, AC 4): 9 runs are too few and state no rate, 10 are not, none say `no runs`."""
    for i in range(9):
        run(tmp_path, f"f{i}", at="2026-03-01T10:00:00Z", findings=1 if i < 4 else 0)
    for i in range(10):
        run(tmp_path, f"g{i:02d}", at="2026-03-02T10:00:00Z", wver="0.2.0", findings=1 if i < 3 else 0)
    rows = by_version(rates.rows(tmp_path, spec_at("0.3.0"), the_cluster(tmp_path)))
    few, enough, none = rows["0.1.0"], rows["0.2.0"], rows["0.3.0"]
    assert few["too_few_runs"] is True and enough["too_few_runs"] is False
    assert "too few runs" in rates.row_text(few) and "%" not in rates.row_text(few)
    assert "(9, needs 10)" in rates.row_text(few)
    assert (few["rate"], few["occurrences"], few["denominator"], few["runs"]) == (None, 4, 9, 9)  # CRV-B5: counts stay
    assert enough["rate"] == 0.3
    assert "30.0%" in rates.row_text(enough) and "too few" not in rates.row_text(enough)
    assert "no runs" in rates.row_text(none) and "%" not in rates.row_text(none)
    assert rates.param()["name"] == "rate.min_runs" == params.PARAMS["rate.min_runs"].name
    assert rates.param()["value"] == 10 and rates.param()["provenance"] == "default_no_data"


def test_a_percentage_has_one_decimal_place_crv_ac6() -> None:
    """CRV-AC6 (AC 2): 3 of 40 runs print `7.5%`; a run count at the limit with a denominator of 0 prints `rate n/a`."""
    row = {"version": "1.0", "current": True, "per": "runs", "runs": 40, "occurrences": 3, "denominator": 40,
           "rate": 0.075, "first_run": None, "last_run": None, "too_few_runs": False}
    assert "3 of 40 runs" in rates.row_text(row) and "7.5%" in rates.row_text(row)
    empty = {**row, "per": "judgements", "runs": 10, "occurrences": 0, "denominator": 0, "rate": None}
    assert "rate n/a" in rates.row_text(empty)


# -- CRV-B9, CRV-B10: the current version -------------------------------------------------------------------


def test_the_current_version_of_a_package_is_read_anew_crv_ac7(tmp_path: Path) -> None:
    """CRV-AC7 (AC 2): a file edited since the last run gives the edited version a row of 0 runs; the earlier
    version's row stays."""
    pkg = minimal_package(tmp_path / "workflows")
    spec = load(pkg)
    name = spec.name
    old = load_package(pkg).workflow_version
    run(tmp_path, "t1", wf=name, content=old, findings=1)
    cl = the_cluster(tmp_path, name)
    (only,) = rates.rows(tmp_path, spec, cl)
    assert only["version"] == old and only["current"] is True and only["runs"] == 1
    assert (only["occurrences"], only["denominator"], only["rate"], only["too_few_runs"]) == (1, 1, None, True)
    (pkg / "prompts" / "draft.md").write_text("Write the notes for {request} into notes.md, briefly.\n",
                                              encoding="utf-8")
    new = load_package(pkg).workflow_version
    assert new != old and rates.current_version(spec) == new
    rows = rates.rows(tmp_path, spec, cl)
    assert [(r["version"], r["current"], r["runs"], r["rate"]) for r in rows] == [(old, False, 1, None),
                                                                              (new, True, 0, None)]
    assert rates.current_rates(tmp_path, name, spec, [cl])[cl["cluster_id"]]["version"] == new


def test_a_workflow_that_is_not_a_package_has_its_declared_version_crv_ac7(tmp_path: Path) -> None:
    """CRV-AC7 (AC 2): the declared version is current; a workflow with no run has one row; a cluster with no unit
    or a workflow with no spec has no current rate."""
    run(tmp_path, "t1", wver="0.2.0", findings=1)
    cl = the_cluster(tmp_path)
    spec = spec_at("0.2.0")
    assert rates.current_version(spec) == "0.2.0"
    (row,) = rates.rows(tmp_path, spec, cl)
    assert row["version"] == "0.2.0" and row["current"] is True and row["runs"] == 1
    empty = tmp_path / "other"
    (one,) = rates.rows(empty, spec, cl)
    assert one["runs"] == 0 and one["current"] is True and one["rate"] is None
    assert rates.current_rates(tmp_path, WF, None, [cl]) == {cl["cluster_id"]: None}
    no_unit = {**cl, "unit": None}
    assert rates.current_rates(tmp_path, WF, spec, [no_unit]) == {cl["cluster_id"]: None}


def test_a_log_that_cannot_be_read_is_skipped_crv_ac7(tmp_path: Path) -> None:
    """CRV-AC7 (AC 2): an unreadable log or findings file is left out; a package that fails to load gives no
    current version."""
    run(tmp_path, "t1", findings=1)
    (tmp_path / "runs" / WF / "bad" / "run.jsonl").mkdir(parents=True)
    (tmp_path / "runs" / WF / "bad" / "findings.json").mkdir()
    (row,) = rates.rows(tmp_path, None, the_cluster(tmp_path))
    assert row["runs"] == 1
    broken = dataclasses.replace(spec_at("0.1.0"), package_root=tmp_path / "no-such-package")
    assert rates.current_version(broken) is None
    assert all(not r["current"] for r in rates.rows(tmp_path, broken, the_cluster(tmp_path)))
