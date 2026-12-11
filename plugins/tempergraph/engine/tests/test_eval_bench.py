"""Bench suites: the suite file and its model-free check (EVS-B19, EVS-B20, EVS-AC8), on an engine fixture workflow."""

from __future__ import annotations

import dataclasses
import json
from pathlib import Path
from typing import Any

import pytest

from tempergraph.catalog import Catalog
from tempergraph.contracts import InfraCause, SessionRequest, SessionResult, Usage
from tempergraph.executors.registry import Registry
from tempergraph.executors.standins import answer, standin
from tempergraph.improve import bench, suites
from tempergraph.store.layout import state_root_path

from .test_cli import cli
from .test_eval_suites import CANARY, MET, judge, package, reviews


def cases_file(pkg: Path, *ids: str, base: str = "HEAD", **more: Any) -> None:
    (pkg / "evals").mkdir(parents=True, exist_ok=True)
    (pkg / "evals" / "cases.json").write_text(json.dumps({"cases": [
        {"case_id": c, "base": base, "request": f"Notes for {c} {CANARY}", **more} for c in ids]}))


def suite_file(pkg: Path, name: str = "compare", **doc: Any) -> None:
    (pkg / "evals" / "suites").mkdir(parents=True, exist_ok=True)
    (pkg / "evals" / "suites" / f"{name}.json").write_text(json.dumps(doc))


def demo(pkg: Path) -> Any:
    spec = package(pkg)
    return dataclasses.replace(spec, profiles={"thorough": {"steps.effort": "high"}})


def check(repo: Path, pkg: Path, *more: str) -> tuple[int, Any, str]:
    idle = standin("claude")  # no scripted reply: a model call would fail the test
    got = cli(repo, idle, "evals", "suite", "check", "demo", "compare", *more,
              catalog=Catalog(specs={"demo": demo(pkg)}))
    assert idle.calls == []
    return got


def test_a_suite_of_one_setup_is_a_valid_baseline(tmp_path: Path, repo: Path) -> None:  # EVS-AC8, EVS-B19
    pkg = tmp_path / "pkg"
    cases_file(pkg, "one", "two")
    suite_file(pkg, cases=["one", "two"], setups=[{"name": "base"}], k=2)
    code, doc, _ = check(repo, pkg, "--json")
    assert code == 0 and doc["valid"] and doc["problems"] == []
    assert [(c["case"], c["repetition"], c["setup"]) for c in doc["cells"]] == [
        ("one", 1, "base"), ("one", 2, "base"), ("two", 1, "base"), ("two", 2, "base")]
    code, text, _ = check(repo, pkg)
    assert code == 0 and "2 cases under 1 setups (base), k 2: 4 cells" in text


def test_two_setups_cross_every_case(tmp_path: Path, repo: Path) -> None:  # EVS-B19
    pkg = tmp_path / "pkg"
    cases_file(pkg, "one", "two")
    suite_file(pkg, cases=["one", "two"], k=2, setups=[
        {"name": "small", "model": "small", "effort": "low"},
        {"name": "deep", "profile": "thorough", "settings": {"run.run_cost_cap_usd": 5}}])
    code, doc, _ = check(repo, pkg, "--json")
    assert code == 0 and len(doc["cells"]) == 8 and doc["setups"] == ["small", "deep"]
    suite, _ = bench.read_suite(demo(pkg), "compare")
    assert suite is not None and dict(suite.setups[0].flags) == {"steps.model": "small", "steps.effort": "low"}


def test_every_fault_is_named_with_exit_2(tmp_path: Path, repo: Path) -> None:  # EVS-AC8, EVS-B20
    pkg = tmp_path / "pkg"
    cases_file(pkg, "one")
    (pkg / "evals" / "cases.json").write_text(json.dumps({"cases": [
        {"case_id": "one", "base": "HEAD", "request": "x"},
        {"case_id": "gone", "base": "0000000000000000000000000000000000000001", "request": "x"}]}))
    suite_file(pkg, cases=["one", "nope", "gone"], setups=[
        {"name": "a", "profile": "lavish"},
        {"name": "a", "model": "small"},
        {"name": "b", "settings": {"steps.colour": "red"}},
        {"name": "c", "settings": {"run.workspace": "in_place"}},
        {"name": "d", "executor": "codex"},
        {"name": "e", "effort": "enormous"}])
    code, doc, _ = check(repo, pkg, "--json")
    assert code == 2 and not doc["valid"]
    got = {(p["code"], p["where"]) for p in doc["problems"]}
    assert {("unknown_case", "case nope"), ("base_missing", "case gone"), ("unknown_profile", "setup a"),
            ("repeated_setup", "setup a"), ("unknown_setting", "setup b"), ("fixed_by_bench", "setup c"),
            ("unknown_executor", "setup d"), ("setting_value", "setup e")} <= got
    assert any("steps.colour" in p["message"] for p in doc["problems"] if p["where"] == "setup b")
    code, text, _ = check(repo, pkg)
    assert code == 2 and "case nope: no reviewed workflow case 'nope'" in text and "setup a:" in text


def test_a_suite_with_no_case_is_refused(tmp_path: Path, repo: Path) -> None:  # EVS-AC8, EVS-B20
    pkg = tmp_path / "pkg"
    cases_file(pkg, "one")
    suite_file(pkg, cases=[], setups=[{"name": "base"}])
    code, doc, _ = check(repo, pkg, "--json")
    assert code == 2 and [p["code"] for p in doc["problems"]] == ["no_case"]
    suite_file(pkg, name="other", cases=["one"], setups=[{"name": "base"}])
    code, doc, _ = check(repo, pkg, "--json")  # `compare` still names no case
    assert code == 2
    code, _, err = cli(repo, None, "evals", "suite", "check", "demo", "missing", catalog=Catalog(specs={"demo": demo(pkg)}))
    assert code == 2
    code, _, err = cli(repo, None, "evals", "suite", "check", "demo", "../x", catalog=Catalog(specs={"demo": demo(pkg)}))
    assert code == 2 and "not a suite name" in err


# -- running (EVS-B21 to EVS-B26) ----------------------------------------------------------------------------

def writes_notes(req: SessionRequest) -> SessionResult:
    (req.workdir / "notes.md").write_text(f"# Notes\n- {req.alias}\n")
    return answer("Wrote notes.md\nARTIFACT notes: notes.md", session_id="s")


def cell() -> tuple[list[Any], list[Any]]:
    return [writes_notes, reviews], [judge(MET), judge(MET)]


def scripted(n: int, *more_steps: Any) -> Any:
    steps, judges = [], []
    for _ in range(n):
        s, j = cell()
        steps += s
        judges += j
    return standin("claude", steps=[*steps, *more_steps], judges=judges)


def bench_cli(repo: Path, ex: Any, spec: Any, *argv: str) -> tuple[int, Any, str]:
    return cli(repo, ex, "evals", "bench", "run", "demo", "compare", *argv, catalog=Catalog(specs={"demo": spec}))


def thread_records(repo: Path, spec: Any, row: dict[str, Any]) -> list[dict[str, Any]]:
    from tempergraph.improve.trials import _records

    return _records(state_root_path(repo), spec.name, row["task"])


def test_every_cell_runs_in_its_own_worktree_under_its_setup(tmp_path: Path, repo: Path) -> None:  # EVS-AC9, EVS-B21, EVS-B23
    pkg = tmp_path / "pkg"
    (pkg / "evals").mkdir(parents=True)
    (pkg / "evals" / "cases.json").write_text(json.dumps({"cases": [
        {"case_id": c, "base": "HEAD", "request": f"Notes {CANARY}", "covered": True,
         "end_state": [{"path": "notes.md", "heading": "Notes"}]} for c in ("one", "two")]
        + [{"case_id": "gone", "base": "0000000000000000000000000000000000000001", "request": "x"}]}))
    suite_file(pkg, cases=["one", "two", "gone"], setups=[
        {"name": "small", "model": "small"}, {"name": "deep", "profile": "thorough"}])
    spec = demo(pkg)
    code, doc, _ = bench_cli(repo, standin("claude"), spec, "--check", "--json")
    assert code == 0 and doc["estimate"] == {"per_cell": None, "cells": 4, "from_runs": 0, "total": None}
    assert [(c["case"], c["setup"], c["state"]) for c in doc["cells"]] == [
        ("one", "small", "to_run"), ("one", "deep", "to_run"), ("two", "small", "to_run"), ("two", "deep", "to_run"),
        ("gone", "small", "invalid"), ("gone", "deep", "invalid")]
    assert not (state_root_path(repo) / "runs").exists()  # --check starts no thread
    ex = scripted(4)
    code, doc, err = bench_cli(repo, ex, spec, "--cap", "5", "--json")
    assert code == 0, err
    rows = doc["results"]
    assert [(r["case"], r["setup"], r["status"]) for r in rows] == [
        ("one", "small", "passed"), ("one", "deep", "passed"), ("two", "small", "passed"), ("two", "deep", "passed"),
        ("gone", "small", "invalid"), ("gone", "deep", "invalid")]
    ran = rows[:4]
    assert all(r["kind"] == "bench" and r["suite"] == "compare" and r["cap_usd"] == 5.0 and r["setup_digest"]
               and r["binding"] and r["thread"].startswith("demo/") and r["exit_code"] == 0 and r["wall_s"] >= 0
               and r["cost_usd"] > 0 for r in ran)
    assert len({r["thread"] for r in ran}) == 4
    steps = [c.request for c in ex.calls if c.kind == "step"]
    assert [s.alias for s in steps[0:2]] == ["small", "small"] and steps[2].alias != "small"
    assert steps[2].options.effort == "high" and steps[0].options.effort != "high"
    head = subprocess_out(repo, "rev-parse", "HEAD")
    spaces = []
    for r in ran:
        ws = next(x for x in thread_records(repo, spec, r) if x.get("kind") == "workspace")
        assert ws["mode"] == "worktree" and ws["base_commit"] == head
        spaces.append(ws["path"])
    assert len(set(spaces)) == 4 and str(repo) not in spaces
    code, doc, _ = bench_cli(repo, standin("claude"), spec, "--check", "--json")
    assert code == 0 and doc["estimate"]["cells"] == 0 and doc["estimate"]["from_runs"] == 4
    assert doc["estimate"]["per_cell"] == pytest.approx(ran[0]["cost_usd"])
    assert [c["state"] for c in doc["cells"]][:4] == ["has_row"] * 4
    code, text, _ = bench_cli(repo, standin("claude"), spec, "--check")
    assert code == 0 and "0 cells would run; estimate $0.00" in text


def subprocess_out(repo: Path, *args: str) -> str:
    import subprocess

    return subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True, check=True).stdout.strip()


def three_cases(pkg: Path) -> Any:
    (pkg / "evals").mkdir(parents=True, exist_ok=True)
    (pkg / "evals" / "cases.json").write_text(json.dumps({"cases": [
        {"case_id": c, "base": "HEAD", "request": f"Notes {CANARY}", "covered": True} for c in ("a", "b", "c")]}))
    suite_file(pkg, cases=["a", "b", "c"], setups=[{"name": "base"}])
    return demo(pkg)


def test_the_cap_stops_before_a_cell_and_a_rerun_runs_the_rest(tmp_path: Path, repo: Path) -> None:  # EVS-AC10, EVS-B24, EVS-B25
    spec = three_cases(tmp_path / "pkg")
    code, doc, _ = bench_cli(repo, scripted(2), spec, "--cap", "0.10", "--json")
    assert code == 5 and doc["partial"]
    assert [(r["case"], r["status"]) for r in doc["results"]] == [("a", "passed"), ("b", "passed"), ("c", "not_run")]
    assert doc["results"][2]["reason"] == "cap" and doc["results"][2]["cap_usd"] == 0.1
    code, doc, _ = bench_cli(repo, scripted(1), spec, "--cap", "1", "--json")
    assert code == 0 and [(r["case"], r["status"]) for r in doc["results"]] == [("c", "passed")]
    code, doc, _ = bench_cli(repo, scripted(3), spec, "--cap", "1", "--again", "--json")
    assert code == 0 and [r["case"] for r in doc["results"]] == ["a", "b", "c"]
    suite_file(tmp_path / "pkg", cases=["a", "b", "c"], setups=[{"name": "base", "effort": "low"}])
    code, doc, _ = bench_cli(repo, standin("claude"), spec, "--check", "--json")  # a changed setup is a new cell
    assert [c["state"] for c in doc["cells"]] == ["to_run"] * 3


def test_a_paused_or_broken_cell_is_no_loss(tmp_path: Path, repo: Path) -> None:  # EVS-AC11, EVS-B26
    pkg = tmp_path / "pkg"
    spec = three_cases(pkg)
    suite_file(pkg, cases=["a"], setups=[{"name": "flaky", "settings": {"run.infra_tries": 1}}])
    broken = SessionResult(ok=False, infra_cause=InfraCause.BROKEN_PIPE, usage=Usage())
    code, doc, _ = bench_cli(repo, standin("claude", steps=[broken]), spec, "--json")
    assert code == 0 and [r["status"] for r in doc["results"]] == ["infra_failed"]
    assert doc["results"][0]["exit_code"] == 5
    u = spec.units["draft"]
    held = dataclasses.replace(spec, units={**spec.units, "draft": dataclasses.replace(
        u, gate=dataclasses.replace(u.gate, approval=True))})
    suite_file(pkg, cases=["b"], setups=[{"name": "base"}])
    s, j = cell()
    code, doc, _ = bench_cli(repo, standin("claude", steps=s[:1], judges=j[:1]), held, "--json")
    assert code == 0 and [r["status"] for r in doc["results"]] == ["paused"]


def test_bench_rows_hold_no_request_text(tmp_path: Path, repo: Path) -> None:  # EVS-AC12, EVS-B22, EVS-B18
    spec = three_cases(tmp_path / "pkg")
    code, _, _ = bench_cli(repo, scripted(3), spec, "--json")
    assert code == 0
    text = suites.results_path(state_root_path(repo)).read_text()
    assert CANARY not in text and text.count('"kind": "bench"') == 3
    assert suites.report(spec, state_root_path(repo))["suites"] == []


def test_a_live_bench_cannot_start_under_the_test_marker(tmp_path: Path, repo: Path) -> None:  # EVS-B13
    spec = three_cases(tmp_path / "pkg")
    r = Registry()
    r.register(LiveClaude())
    with pytest.raises(suites.SuiteRefused, match="live"):
        bench.run(spec, "compare", state_root_path(repo), repo, r)


class LiveClaude:
    name = "claude"
