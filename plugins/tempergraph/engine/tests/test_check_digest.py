"""The detail document gives each attempt its check seconds and its preview calls (RDD-AC15, RDD-AC19), read through
`status <thread> --detail --json` from state a real run of a fixture workflow wrote."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from tempergraph.api import Gate, Judge, Routing, Step, Workflow
from tempergraph.catalog import Catalog
from tempergraph.constants import ExitCode
from tempergraph.run.runner import start
from tempergraph.store.layout import run_dir, state_root_path

from .fixtures.workflows import crit, named
from .test_cli import cli
from .test_record_facts import preview_check
from .test_run import NO_SLEEP, registry
from .test_self_check import Previewing


def _run(repo: Path, calls: int) -> Any:
    units = {"expand": Step(prompt="Expand {request}", tools=["read", "write"], self_check=True,
                            gate=Gate(check=preview_check, judge=Judge(stance="V."), criteria=[crit("c1")]))}
    spec = named(Workflow(order=["expand"], units=units, issue_repository="acme/x",
                          routing=Routing(description="Expand a plan")))
    (repo / ".gitignore").write_text("plan.md\n")
    out = start(spec, "T-1", {"request": "x"}, repo, registry(Previewing(repo, calls)), NO_SLEEP)
    # with no preview call the check fails and the run pauses: its attempts are read the same
    assert out.exit_code is (ExitCode.FINISHED if calls else ExitCode.PAUSED), out.message
    return spec


def _detail(repo: Path, spec: Any, *extra: str) -> dict[str, Any]:
    code, doc, err = cli(repo, None, "status", "demo/T-1", "--detail", "--json", *extra,
                         catalog=Catalog(specs={"demo": spec}))
    assert code == 0, err
    assert isinstance(doc, dict)
    return doc


def _log(repo: Path) -> list[dict[str, Any]]:
    p = run_dir(state_root_path(repo), "demo", "T-1") / "run.jsonl"
    return [json.loads(x) for x in p.read_text().splitlines()]


def _attempts(doc: dict[str, Any]) -> list[dict[str, Any]]:
    (unit,) = [u for u in doc["units"] if u["name"] == "expand"]
    return [a for v in unit["visits"] for a in v["attempts"]]


def test_rdd_ac15_each_attempt_gives_the_seconds_its_check_record_holds(repo: Path) -> None:  # RDD-AC15, AC 3
    spec = _run(repo, 1)
    recorded = [r["duration_s"] for r in _log(repo) if r["kind"] == "check"]
    assert recorded and all(isinstance(x, (int, float)) for x in recorded)
    for extra in ((), ("--unit", "expand")):
        got = [a["check"]["duration_s"] for a in _attempts(_detail(repo, spec, *extra)) if a["check"]]
        assert got == recorded


def test_rdd_ac15_a_check_record_without_seconds_gives_null(repo: Path) -> None:  # RDD-AC15, AC 3
    spec = _run(repo, 0)
    path = run_dir(state_root_path(repo), "demo", "T-1") / "run.jsonl"
    rows = [json.loads(x) for x in path.read_text().splitlines()]
    for r in rows:
        if r["kind"] == "check":
            r.pop("duration_s", None)
    path.write_text("".join(json.dumps(r) + "\n" for r in rows))
    checks = [a["check"] for a in _attempts(_detail(repo, spec)) if a["check"]]
    assert checks and all(c["duration_s"] is None for c in checks)


def test_rdd_ac19_each_attempt_gives_its_preview_calls_in_the_order_called(repo: Path) -> None:  # RDD-AC19, AC 3
    spec = _run(repo, 2)
    recorded = [r for r in _log(repo) if r["kind"] == "self_check"]
    assert [r["failed"] for r in recorded] == [["b", "a"], ["c"]]
    for extra in ((), ("--unit", "expand")):
        calls = [c for a in _attempts(_detail(repo, spec, *extra)) for c in a["self_checks"]]
        assert [c["failed"] for c in calls] == [["b", "a"], ["c"]]
        assert [c["result"] for c in calls] == [r.get("result") for r in recorded]
        assert all({"result", "failed", "findings", "duration_s"} <= set(c) for c in calls)
        assert [c["duration_s"] for c in calls] == [r.get("duration_s") for r in recorded]


def test_rdd_ac19_an_attempt_with_no_call_gives_an_empty_list(repo: Path) -> None:  # RDD-AC19, AC 3
    spec = _run(repo, 0)
    attempts = _attempts(_detail(repo, spec))
    assert attempts and all(a["self_checks"] == [] for a in attempts)


def test_rdd_ac19_a_record_without_failed_gives_null_failed(repo: Path) -> None:  # RDD-AC19, AC 3
    spec = _run(repo, 1)
    path = run_dir(state_root_path(repo), "demo", "T-1") / "run.jsonl"
    rows = [json.loads(x) for x in path.read_text().splitlines()]
    for r in rows:
        if r["kind"] == "self_check":
            r.pop("failed", None)
    path.write_text("".join(json.dumps(r) + "\n" for r in rows))
    calls = [c for a in _attempts(_detail(repo, spec)) for c in a["self_checks"]]
    assert calls and all(c["failed"] is None for c in calls)
