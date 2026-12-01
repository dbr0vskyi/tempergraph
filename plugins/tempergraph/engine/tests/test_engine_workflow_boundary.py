"""The engine runs workflows it has never seen (EWB-B1, EWB-B6, EWB-B7; EWB-AC1, EWB-AC7, EWB-AC8; task AC 3, AC 8).
Every name below is made up, and no engine file holds one: the engine learns each from what a fixture declares. The
tests run offline on stand-in executors, as the engine's suite does (AC 8)."""

from __future__ import annotations

import dataclasses
import inspect
import json
from pathlib import Path
from typing import Any

from tempergraph.api import CheckFinding, CheckResult, Setting, callable_ref
from tempergraph.catalog import Catalog, load_package
from tempergraph.constants import ExitCode
from tempergraph.durability.status import status
from tempergraph.run.finalize import FinalizerResult
from tempergraph.store.layout import state_root_path

from .conftest import SRC
from .fixtures.packages import minimal_package
from .test_cli import cli
from .test_finalizer_outcomes import happy as finalizer_happy
from .test_finalizer_outcomes import spec_with
from .test_run import go, records

PACKAGE = "orbit-flow"
MADE_UP = ("orbit-flow", "orbit_flow", "cadence", "sketch", "plan-file", "orbited")

FINALIZER = '''

def finish(ctx):
    return FinalizerResult(outcome="orbited", reason="cadence=" + str(ctx.settings["cadence"]))
'''


def made_up_package(parent: Path) -> Path:
    """The minimal package with every name replaced by a made-up one: the workflow, its setting, its unit, its
    artifact and its finalizer outcome word."""
    from tempergraph.author.blueprint import outcome_digest

    root = minimal_package(parent, PACKAGE)
    default = str(inspect.signature(minimal_package).parameters["name"].default)  # the fixture's own name, read from it
    renames = {"draft": "sketch", "notes.md": "plan-file.md", '"notes"': '"plan-file"', default: PACKAGE}
    for path in sorted(root.rglob("*"), key=lambda p: -len(p.parts)):
        if path.is_file():
            text = path.read_text(encoding="utf-8")
            for old, new in renames.items():
                text = text.replace(old, new)
            path.write_text(text, encoding="utf-8")
        new_name = path.name.replace("draft", "sketch")
        if new_name != path.name:
            path.rename(path.with_name(new_name))
    init = root / "workflow" / PACKAGE.replace("-", "_") / "__init__.py"
    text = init.read_text(encoding="utf-8")
    text = text.replace("from tempergraph.api import Gate,", "from tempergraph.api import FinalizerResult, Gate, Setting,")
    text = text.replace("        order=", '        settings={"cadence": Setting(kind="choice", default="a", choices=["a", "b"], meaning="made up")},\n'
                        '        finalizer=finish, finalizer_outcomes=("orbited",),\n        order=', 1)
    init.write_text(text + FINALIZER, encoding="utf-8")
    outcome = json.loads((root / "outcome.json").read_text(encoding="utf-8"))
    blueprint = json.loads((root / "blueprint.json").read_text(encoding="utf-8"))
    blueprint["outcome_ref"]["digest"] = outcome_digest(outcome)
    (root / "blueprint.json").write_text(json.dumps(blueprint, indent=2), encoding="utf-8")
    return root


def engine_text() -> str:
    return "\n".join(p.read_text(encoding="utf-8", errors="ignore").lower() for p in SRC.rglob("*") if p.is_file()
                     and "__pycache__" not in p.parts)


def test_ewb_ac1_a_package_no_engine_file_names_is_listed_validated_and_started_from_its_declarations(
        repo: Path, tmp_path: Path) -> None:
    # EWB-AC1; AC 8: offline on stand-ins
    held = engine_text()
    assert [name for name in MADE_UP if name in held] == []  # no engine file holds a name of the fixture
    spec = load_package(made_up_package(tmp_path))
    catalog = Catalog(specs={spec.name: spec})
    assert spec.name == PACKAGE and list(spec.settings) == ["cadence"] and list(spec.order) == ["sketch"]
    assert tuple(spec.finalizer_outcomes) == ("orbited",)
    code, listed, err = cli(repo, None, "list", catalog=catalog)
    assert code == 0, err
    assert [(row["name"], row["units"]) for row in listed["workflows"]] == [(PACKAGE, ["sketch"])]
    code, checked, err = cli(repo, happy_one_unit(), "validate", PACKAGE, catalog=catalog)
    assert checked["workflow"] == PACKAGE and checked["schema_version"] == 1, (err, checked)
    assert [f for f in checked["findings"] if f["severity"] == "error" and f["unit"] not in (None, "sketch")] == []
    assert code == 0, [f["code"] + ": " + f["message"] for f in checked["findings"]]
    code, started, err = cli(repo, happy_one_unit(), "run", PACKAGE, "notes", "--task-id", "O-1", "--json",
                             "--set", "settings.cadence=b", catalog=catalog)
    assert code == 0 and started["thread_id"] == f"{PACKAGE}/O-1", err
    final = [r for r in records_of(repo, PACKAGE, "O-1") if r["kind"] == "finalize"]
    assert [(r["outcome"], r["reason"]) for r in final] == [("orbited", "cadence=b")]


def happy_one_unit() -> Any:
    from tempergraph.executors.standins import answer, standin

    from .test_run import judge, verdict_block

    def writes(req: Any) -> Any:
        body = "# Added\n# Changed\n# Fixed\n# Removed\n"
        (req.workdir / "plan-file.md").write_text(body)
        (req.workdir / "notes.md").write_text(body)  # the file that the scripted verdict cites as evidence
        return answer("Wrote plan-file.md\nARTIFACT plan-file: plan-file.md", session_id="s-1")

    return standin("claude", steps=[writes] * 3,
                   judges=[judge(verdict_block("MET", "MET")), judge(verdict_block("MET", "MET", "MET")),
                           judge(verdict_block("MET", "MET", "MET"))])


def records_of(repo: Path, workflow: str, task: str) -> list[dict[str, Any]]:
    from tempergraph.store.layout import run_dir

    path = run_dir(state_root_path(repo), workflow, task) / "run.jsonl"
    return [json.loads(line) for line in path.read_text().splitlines()]


def reads_cadence(ctx: Any) -> FinalizerResult:
    return FinalizerResult(outcome="opened", reason=f"cadence={ctx.settings['cadence']}")


def reads_horizon(ctx: Any) -> FinalizerResult:
    return FinalizerResult(outcome="opened", reason=f"horizon={ctx.settings['horizon']}")


def made_up_setting(default: str) -> Any:
    return Setting(kind="choice", default=default, choices=["a", "b", "c"], meaning="made up")


def test_ewb_ac7_two_workflows_set_a_setting_under_their_own_names_with_set_and_read_it_in_their_finalizers(
        repo: Path) -> None:
    # EWB-AC7; AC 8
    first = spec_with(reads_cadence, settings={"cadence": made_up_setting("a")})
    second = dataclasses.replace(spec_with(reads_horizon, settings={"horizon": made_up_setting("a")}), name="second")
    assert go(repo, finalizer_happy(), first, task="A-1", flags={"settings.cadence": "b"}).exit_code == ExitCode.FINISHED
    assert go(repo, finalizer_happy(), second, task="B-1", flags={"settings.horizon": "c"}).exit_code == ExitCode.FINISHED
    mine = [r for r in records(repo, "A-1") if r["kind"] == "finalize"]
    assert [r["reason"] for r in mine] == ["cadence=b"]
    theirs = [r for r in records_of(repo, "second", "B-1") if r["kind"] == "finalize"]
    assert [r["reason"] for r in theirs] == ["horizon=c"]
    root = state_root_path(repo)
    rows = status(root, {"demo": first, "second": second})["threads"]
    assert rows and not [k for k in field_names(rows) if k in ("cadence", "horizon")]  # no field named for a setting
    from tempergraph.cli.main import _parser

    options = [o for a in _parser()._actions for o in a.option_strings]
    assert not [o for o in options if "cadence" in o or "horizon" in o]


def field_names(doc: Any) -> list[str]:
    if isinstance(doc, dict):
        return [str(k) for k in doc] + [n for v in doc.values() for n in field_names(v)]
    if isinstance(doc, list):
        return [n for v in doc for n in field_names(v)]
    return []


def rule_check(ctx: Any) -> CheckResult:
    return CheckResult(result="FAIL", evidence="the rule of this workflow is not met",
                       findings=[CheckFinding(status="fail", criterion="c-file", message="the rule is not met")])


def test_ewb_ac8_two_workflows_decide_their_gates_by_their_own_checks_on_one_engine(repo: Path) -> None:
    # EWB-AC8; AC 8: the workflow with a check of its own is held by it, the one with none is not
    from tempergraph.executors.standins import standin

    from .fixtures.workflows import two_step
    from .test_run import DRAFT, REVIEW, judge

    plain = two_step()
    unit = plain.units["draft"]
    with_rule = dataclasses.replace(
        plain, name="ruled", units={**plain.units, "draft": dataclasses.replace(
            unit, gate=dataclasses.replace(unit.gate, check=callable_ref(rule_check)))})
    ok = go(repo, standin("claude", steps=[DRAFT, REVIEW], judges=[judge(), judge()]), plain, task="P-1")
    assert ok.exit_code == ExitCode.FINISHED, ok.message
    from tempergraph.executors.registry import Registry
    from tempergraph.run.runner import RunSettings, start

    registry = Registry()
    registry.register(standin("claude", steps=[DRAFT, DRAFT, DRAFT, DRAFT, REVIEW], judges=[judge()] * 6))
    held = start(with_rule, "R-1", {"request": "x"}, repo, registry, RunSettings(sleep=lambda s: None))
    assert held.exit_code != ExitCode.FINISHED, held.message
    kinds = [r["kind"] for r in records_of(repo, "ruled", "R-1")]
    assert "run_exit" in kinds
