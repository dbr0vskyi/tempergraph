"""Bench suites: the suite file and its model-free check (EVS-B19, EVS-B20, EVS-AC8), on an engine fixture workflow."""

from __future__ import annotations

import dataclasses
import json
from pathlib import Path
from typing import Any

from tempergraph.catalog import Catalog
from tempergraph.executors.standins import standin
from tempergraph.improve import bench

from .test_cli import cli
from .test_eval_suites import CANARY, package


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
