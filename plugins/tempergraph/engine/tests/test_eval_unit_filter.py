"""`evals run --kind step --unit` runs one unit's step cases and says so (EVS-B34 to EVS-B38; AC 5, AC 8, AC 9)."""

from __future__ import annotations

import dataclasses
import json
from pathlib import Path
from typing import Any

from tempergraph.api import CheckResult, Gate, Judge, Routing, Step, Workflow
from tempergraph.catalog import Catalog
from tempergraph.contracts import CheckFinding, SessionResult
from tempergraph.executors.standins import ScriptedExecutor, answer, standin
from tempergraph.improve import suites
from tempergraph.store.layout import state_root_path

from .fixtures.workflows import crit, named
from .test_cli import cli
from .test_run import judge

CHECKED: list[str] = []


def outcome(ctx: Any) -> CheckResult:
    CHECKED.append(ctx.unit)
    ok = not (ctx.workdir / "fail").is_file()
    status = "pass" if ok else "fail"
    return CheckResult(result="PASS" if ok else "FAIL", evidence="read", findings=[
        CheckFinding(status=status, criterion="c-read", message="" if ok else "not so")])


def package(root: Path) -> Any:
    units = {name: Step(prompt=f"Do {name} {{request}}", tools=["read", "write"],
                        gate=Gate(check=outcome, judge=Judge(stance="V."), criteria=[crit("c-read")]))
             for name in ("alpha", "beta", "gamma", "delta")}
    spec = named(Workflow(order=list(units), units=units, issue_repository="acme/x",
                          routing=Routing(description="Several units")))
    return dataclasses.replace(spec, package_root=root)


def case(root: Path, unit: str, case_id: str, fail: bool = False, **doc: Any) -> None:
    folder = root / "evals" / "steps" / unit / case_id
    (folder / "workspace").mkdir(parents=True)
    (folder / "workspace" / "notes.md").write_text("notes")
    if fail:
        (folder / "workspace" / "fail").write_text("")
    (folder / "case.json").write_text(json.dumps({"inputs": {"request": "x"}, "trials": 1, **doc}))


def done(*_: Any) -> SessionResult:
    return answer("Done.", session_id="s")


def stops(*_: Any) -> SessionResult:
    return answer("BLOCKED: a person must say", session_id="s")


def executor(step: Any = done) -> ScriptedExecutor:
    return standin("claude", steps=[step] * 30, judges=[judge()] * 30)


def evals(repo: Path, root: Path, ex: ScriptedExecutor, *argv: str) -> tuple[int, Any, str]:
    return cli(repo, ex, "evals", "run", "demo", *argv, "--json", catalog=Catalog(specs={"demo": package(root)}))


def recorded(repo: Path) -> list[dict[str, Any]]:
    return suites.read_results(state_root_path(repo))


def cases_of_two_units(root: Path) -> None:
    case(root, "alpha", "keeps")
    case(root, "alpha", "tries", role="capability")
    case(root, "beta", "other", role="capability")
    case(root, "beta", "broken", role="nonsense")


def test_one_units_cases_run_alone_and_the_record_says_so(tmp_path: Path, repo: Path) -> None:
    # EVS-AC18, AC 5, AC 8, AC 9
    pkg = tmp_path / "pkg"
    cases_of_two_units(pkg)
    code, doc, err = evals(repo, pkg, executor(), "--kind", "step", "--unit", "alpha")
    assert code == 0, err
    assert [(r["subject"], r["case"]) for r in doc["results"]] == [("alpha", "keeps"), ("alpha", "tries")]
    assert doc["invalid"] == []  # another unit's invalid case is not listed
    assert doc["selected_unit"] == "alpha" and {r["selected_unit"] for r in doc["results"]} == {"alpha"}
    assert recorded(repo) == doc["results"]

    _, doc, _ = evals(repo, pkg, executor(), "--kind", "step", "--unit", "alpha", "--role", "capability",
                      "--trials", "2")
    assert [(r["case"], r["trial"], r["selected_unit"]) for r in doc["results"]] == [
        ("tries", 1, "alpha"), ("tries", 2, "alpha")]

    _, doc, _ = evals(repo, pkg, executor(), "--kind", "step")
    assert {r["subject"] for r in doc["results"]} == {"alpha", "beta"}
    assert [b["case"] for b in doc["invalid"]] == ["broken"]
    assert not any("selected_unit" in d for d in (doc, *doc["results"]))


def test_a_unit_with_no_step_case_and_another_kind_are_refused(tmp_path: Path, repo: Path) -> None:
    # EVS-AC19, AC 5, AC 8
    pkg = tmp_path / "pkg"
    case(pkg, "alpha", "keeps")
    case(pkg, "delta", "broken", role="nonsense")  # an invalid case is a case
    case(pkg, "stray", "lost")  # no unit of the workflow has this name
    ex = executor()
    CHECKED.clear()
    for unit in ("beta", "stray"):
        code, _, err = evals(repo, pkg, ex, "--kind", "step", "--unit", unit)
        assert code == 2 and "alpha" in err and "delta" in err and "gamma" not in err, err
    code, _, err = evals(repo, pkg, ex, "--kind", "check", "--unit", "alpha")
    assert code == 2, err
    assert (ex.calls, CHECKED, recorded(repo)) == ([], [], [])

    code, doc, err = evals(repo, pkg, ex, "--kind", "step", "--unit", "delta")
    assert code == 0, err
    assert (doc["results"], [(b["unit"], b["case"]) for b in doc["invalid"]]) == ([], [("delta", "broken")])


def test_only_a_failed_or_invalid_regression_row_fails_the_command(tmp_path: Path, repo: Path) -> None:
    # EVS-AC20: the exit code is kept behaviour
    def run(name: str, ex: ScriptedExecutor, kind: str = "step") -> tuple[int, set[str]]:
        code, doc, _ = evals(repo, tmp_path / name, ex, "--kind", kind)
        return code, {r["status"] for r in doc["results"]}

    case(tmp_path / "passed", "alpha", "one", covered=True)
    case(tmp_path / "passed", "beta", "broken", role="nonsense")
    case(tmp_path / "waits", "alpha", "one")
    case(tmp_path / "failed", "alpha", "one", fail=True)
    case(tmp_path / "tried", "alpha", "one", fail=True, role="capability")
    assert run("passed", executor()) == (0, {"passed"})
    assert run("waits", executor()) == (0, {"needs_person"})
    assert run("waits", executor(stops)) == (0, {"paused"})
    assert run("tried", executor()) == (0, {"failed"})
    assert run("failed", executor()) == (1, {"failed"})
    assert run("passed", executor(), kind="check") == (1, {"invalid"})  # a check with no fixture
