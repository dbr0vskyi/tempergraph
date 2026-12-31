"""The operator chooses `antigravity` for a unit; nothing else registers or starts it (EXI-AC19 to EXI-AC21, BUD-AC17;
AC 1).

Every test puts a stand-in `agy` on `PATH` that records each call it gets, and the registries hold no `antigravity`
beforehand: only the opt-in can add it. No test starts the real tool.
"""

from __future__ import annotations

import dataclasses
import io
import json
import os
import sys
from pathlib import Path
from typing import Any

import pytest

from tempergraph.api import Gate, Judge, Step, Workflow
from tempergraph.api import Routing as _Routing
from tempergraph.catalog import Catalog
from tempergraph.cli.main import main
from tempergraph.constants import ExitCode
from tempergraph.executors.registry import Registry, default_registry
from tempergraph.executors.standins import standin
from tempergraph.install import selfcheck
from tempergraph.observe.detail import detail
from tempergraph.run.rerun import rerun
from tempergraph.run.runner import RunSettings, resume, start
from tempergraph.store.layout import home_path, state_root_path

from .fixtures.workflows import crit, named
from .test_run import DRAFT, MET, NO_SLEEP, judge, records, verdict_block

FIXTURES = Path(__file__).parent / "fixtures" / "agy"
STANDIN = FIXTURES / "standin_agy.py"
LISTING = FIXTURES / "listing" / "models.txt"
CLEAN = FIXTURES / "observed" / "s01-init-text.jsonl"


class Rig:
    """A stand-in `agy` first on `PATH`; `calls()` is every argument list it was started with."""

    def __init__(self, tmp_path: Path, mp: pytest.MonkeyPatch) -> None:
        self.bin = tmp_path / "bin"
        self.bin.mkdir()
        self.log = tmp_path / "calls.log"
        binary = self.bin / "agy"
        binary.write_text(
            f"#!{sys.executable}\nimport runpy, sys\n"
            f"open({str(self.log)!r}, 'a').write(' '.join(sys.argv[1:]) + '\\n')\n"
            f"sys.argv[0] = {str(STANDIN)!r}\nrunpy.run_path({str(STANDIN)!r}, run_name='__main__')\n",
            encoding="utf-8")
        binary.chmod(0o755)
        mp.setenv("PATH", str(self.bin) + os.pathsep + os.environ.get("PATH", ""))
        mp.setenv("STANDIN_AGY_MODELS", str(LISTING))
        mp.setenv("STANDIN_AGY_STREAM", str(CLEAN))

    def calls(self) -> list[str]:
        return self.log.read_text(encoding="utf-8").splitlines() if self.log.exists() else []

    def probes(self) -> int:
        return len([c for c in self.calls() if c == "--version"])


@pytest.fixture
def rig(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Rig:
    return Rig(tmp_path, monkeypatch)


def spec_of(executor: str | None = None, **more: Any) -> Any:
    step = Step(prompt="Look at {request}", tools=["read"], executor=executor, model="small",
                gate=Gate(judge=Judge(stance="Verify.", executor="claude"), criteria=[crit("c1")]))
    return dataclasses.replace(
        named(Workflow(order=["look"], units={"look": step}, issue_repository="acme/notes",
                       routing=_Routing(description="Look at a file"))), **more)


def claude(*judges: Any, steps: list[Any] | None = None) -> Registry:
    reg = Registry()
    reg.register(standin("claude", steps=steps or [], judges=list(judges) or [judge(MET)]))
    return reg


def cli(repo: Path, spec: Any, *argv: str) -> tuple[int, Any, str]:
    out, err = io.StringIO(), io.StringIO()
    code = main(list(argv), catalog=Catalog(specs={"demo": spec}), registry=claude(), cwd=repo, out=out, err=err,
                run_settings=lambda **fields: RunSettings(sleep=lambda s: None, **fields))
    text = out.getvalue()
    return code, json.loads(text) if text.strip() else None, err.getvalue()


def write_settings(path: Path, doc: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"schema_version": 1, **doc}), encoding="utf-8")


CHOSEN = {"look.executor": "antigravity"}


def layer_files(repo: Path, layer: str) -> list[str]:
    """Set up the one operator layer that chooses the executor; the extra CLI words that name it."""
    project, user = state_root_path(repo) / "config" / "settings.json", home_path() / "config" / "settings.json"
    if layer == "flag":
        return ["--set", "look.executor=antigravity"]
    if layer == "profile":
        write_settings(project, {"profiles": {"agy": CHOSEN}})
        return ["--profile", "agy"]
    if layer == "project:overrides":
        write_settings(project, {"overrides": [{"workflow": "demo", "set": CHOSEN}]})
    elif layer == "user:overrides":
        write_settings(user, {"overrides": [{"workflow": "demo", "set": CHOSEN}]})
    elif layer == "project:defaults":
        write_settings(project, {"defaults": {"steps.executor": "antigravity"}})
    else:
        write_settings(user, {"defaults": {"steps.executor": "antigravity"}})
    return []


LAYERS = ["flag", "profile", "project:overrides", "user:overrides", "project:defaults", "user:defaults"]


@pytest.mark.parametrize("layer", LAYERS)
def test_an_operator_layer_registers_the_executor_and_probes_it_once_EXI_AC20(rig: Rig, repo: Path,
                                                                            layer: str) -> None:
    # EXI-AC19, EXI-AC20: a value set on each operator layer gets the unit's sessions run on `agy` with one probe
    # AC 1: the operator's layer registers the executor for the run and the check probes it once
    words = layer_files(repo, layer)
    code, doc, err = cli(repo, spec_of(), "run", "demo", "a.txt", "--check", *words)
    assert code == 0, (doc, err)
    assert rig.probes() == 1
    assert set(rig.calls()) <= {"--version", "models"}  # a check starts no session
    settings = {"flag": RunSettings(sleep=lambda s: None, flags=CHOSEN),
                "profile": RunSettings(sleep=lambda s: None, profiles=("agy",))}.get(layer, NO_SLEEP)
    out = start(spec_of(), "T-1", {"request": "a.txt"}, repo, claude(), settings)
    assert out.exit_code is ExitCode.FINISHED, out.message
    on_agy = [r for r in agent_runs(repo, "T-1") if r.get("not_shipped")]
    assert len(on_agy) == 1 and on_agy[0]["session_key"].endswith(".step")  # the unit's session ran on `agy`
    assert len(rig.calls()) > 2  # a session beside the probe and the listing of the check


def test_workflow_data_cannot_choose_the_executor_EXI_AC20(rig: Rig, repo: Path) -> None:
    # EXI-AC20: workflow data (a unit's field, the default executor, a manifest) is refused as an unknown executor.
    for spec, words in ((spec_of("antigravity"), []),  # the step's own declaration
                        (spec_of(None, default_executor="antigravity"), []),  # the workflow's default executor
                        (spec_of("claude", profiles={"wf": CHOSEN}), ["--profile", "wf"])):  # a workflow profile
        code, doc, _ = cli(repo, spec, "run", "demo", "a.txt", "--check", *words)
        assert code == int(ExitCode.USAGE) and doc["refusals"], words
        assert "antigravity" in json.dumps(doc["refusals"])
        out = start(spec, "T-9", {"request": "a.txt"}, repo, claude(),
                    RunSettings(sleep=lambda s: None, profiles=("wf",) if words else None))
        assert out.exit_code is ExitCode.USAGE
    assert rig.calls() == []


def two_units(other_executor: str | None, **more: Any) -> Any:
    """`look` declares no executor (the operator may choose one for it); `other` is a second unit of the workflow."""
    base = spec_of(None)
    return dataclasses.replace(base, order=["look", "other"],
                               units={**base.units, "other": spec_of(other_executor).units["look"]}, **more)


@pytest.mark.parametrize("workflow_data", ["the unit's own field", "the default executor"])
def test_the_choice_for_one_unit_does_not_open_the_executor_to_workflow_data_EXI_AC20(
        rig: Rig, repo: Path, workflow_data: str) -> None:
    # EXI-AC20 (EXI-B34): an operator's setting picks the executor for the units it names; a unit whose executor comes
    # from workflow data stays an unknown executor even when the operator chose it for another unit
    spec = (two_units("antigravity") if workflow_data.startswith("the unit")
            else two_units(None, default_executor="antigravity"))
    code, doc, _ = cli(repo, spec, "run", "demo", "a.txt", "--check", "--set", "look.executor=antigravity")
    assert code == int(ExitCode.USAGE), doc
    assert {(r["code"], r["unit"]) for r in doc["refusals"]} == {("executor-unknown", "other")}
    assert "unknown executor 'antigravity'" in doc["refusals"][0]["message"]
    out = start(spec, "T-9", {"request": "a.txt"}, repo, claude(), RunSettings(sleep=lambda s: None, flags=CHOSEN))
    assert out.exit_code is ExitCode.USAGE and "unknown executor" in out.message
    # the unit the operator named alone is admitted
    alone = cli(repo, two_units("claude"), "run", "demo", "a.txt", "--check", "--set", "look.executor=antigravity")
    assert alone[0] == 0, alone
    assert set(rig.calls()) <= {"--version", "models"}  # the checks start no session


def test_the_choice_belongs_to_one_run_alone_EXI_AC20(rig: Rig, repo: Path) -> None:
    # EXI-AC20: a registry that served a run with the operator's choice offers the executor to no later run without one
    reg = claude()
    first = start(spec_of(), "T-1", {"request": "a.txt"}, repo, reg, RunSettings(sleep=lambda s: None, flags=CHOSEN))
    assert first.exit_code is ExitCode.FINISHED, first.message
    later = start(spec_of("antigravity"), "T-2", {"request": "a.txt"}, repo, reg, NO_SLEEP)
    assert later.exit_code is ExitCode.USAGE and "unknown executor" in later.message
    assert reg.available() == ["claude"]


def test_a_model_alias_naming_the_executor_is_refused_EXI_AC20(rig: Rig, repo: Path) -> None:
    # EXI-AC20: an alias in workflow data that names `antigravity` is refused as unknown, and nothing is started
    spec = spec_of("claude", model_profile={"look": "antigravity"})
    code, doc, _ = cli(repo, dataclasses.replace(spec, units={"look": dataclasses.replace(
        spec.units["look"], step=dataclasses.replace(spec.units["look"].step, model=None))}),
        "run", "demo", "a.txt", "--check")
    assert code == int(ExitCode.USAGE) and doc["refusals"]
    assert "antigravity" in json.dumps(doc["refusals"])
    assert rig.calls() == []


def test_a_package_manifests_executor_is_refused_EXI_AC20(rig: Rig, repo: Path, tmp_path: Path) -> None:
    # EXI-AC20: a package that declares `antigravity` as its executor is workflow data too
    from tempergraph.package.loader import load_package

    from .fixtures.packages import DECLARATION, minimal_package

    root = minimal_package(tmp_path / "pk", declaration=DECLARATION.replace(
        "issue_repository=", 'default_executor="antigravity",\n        issue_repository='))
    spec = load_package(root).spec
    assert spec.default_executor == "antigravity"
    code, doc, _ = cli(repo, spec, "run", "demo", "a.txt", "--check")
    assert code == int(ExitCode.USAGE) and doc["refusals"]
    assert "antigravity" in json.dumps(doc["refusals"])
    assert rig.calls() == []


def test_with_no_setting_nothing_starts_or_probes_agy_EXI_AC19(rig: Rig, repo: Path,
                                                               capsys: pytest.CaptureFixture[str]) -> None:
    # EXI-AC19: with no operator setting nothing starts or probes `agy`
    spec = spec_of("claude")
    assert cli(repo, spec, "run", "demo", "a.txt", "--check")[0] == 0
    assert cli(repo, spec, "executors", "--probe")[0] == 0
    out = start(spec, "T-1", {"request": "a.txt"}, repo, claude(steps=[DRAFT]), NO_SLEEP)
    assert out.exit_code is ExitCode.FINISHED, out.message
    selfcheck.main()
    capsys.readouterr()
    assert default_registry().available() == ["claude"]
    assert rig.calls() == []


def agent_runs(repo: Path, task: str) -> list[dict[str, Any]]:
    return [r for r in records(repo, task) if r["kind"] == "agent_run"]


def test_a_resume_a_retry_and_a_rerun_keep_the_executor_and_the_marks_carry_EXI_AC21(
        rig: Rig, repo: Path) -> None:
    spec = spec_of("claude")
    flags = RunSettings(sleep=lambda s: None, flags=CHOSEN)
    unmet = verdict_block("UNMET")

    # a retry stays on the executor: the first verdict fails, the second attempt runs on `agy` again
    out = start(spec, "T-1", {"request": "a.txt"}, repo, claude(judge(unmet), judge(MET)), flags)
    assert out.exit_code is ExitCode.FINISHED, out.message
    on_agy = [r for r in agent_runs(repo, "T-1") if r.get("not_shipped")]
    assert len(on_agy) == 2 and all(r["not_shipped"] is True for r in on_agy)  # EXI-AC21: the record
    assert {r["session_key"].rsplit(".", 1)[-1] for r in on_agy} == {"step", "retry"}
    doc = detail(state_root_path(repo), spec, "demo/T-1")
    assert doc is not None  # EXI-AC21: the status entry
    (unit,) = [u for u in doc["units"] if u["name"] == "look"]
    sessions = [s for v in unit["visits"] for a in v["attempts"] for s in a["step"]["sessions"]]
    assert sessions and all(s["not_shipped"] is True for s in sessions)

    # a resume resolves the executor again from the thread's own snapshot of the operator layers
    paused = start(spec, "T-2", {"request": "a.txt"}, repo, claude(judge(verdict_block("UNVERIFIABLE"))), flags)
    assert paused.exit_code is ExitCode.PAUSED, paused.message
    done = resume(spec, "T-2", repo, claude(), decision="proceed", settings=NO_SLEEP)
    assert done.exit_code is ExitCode.FINISHED, done.message

    # a rerun does too; with no fallback executor offered, the step runs on `agy` again
    before = len(rig.calls())
    again = rerun(spec, "T-1", repo, claude(), start_at="look", settings=NO_SLEEP, task_id="T-3")
    assert getattr(again, "exit_code", None) is ExitCode.FINISHED, getattr(again, "message", again)
    assert len([r for r in agent_runs(repo, "T-3") if r.get("not_shipped")]) >= 1
    assert len(rig.calls()) > before


# -- a schedule's own check (EXI-AC19, EXI-B33) ------------------------------------------------------------------------

def sched_add(repo: Path, spec: Any, *words: str) -> tuple[int, Any, str]:
    from .test_cli import PERSON

    out, err = io.StringIO(), io.StringIO()
    code = main(["schedule", "add", "demo", "look at a.txt", "--rrule", "FREQ=DAILY;BYHOUR=9;BYMINUTE=0", "--tz",
                 "Europe/Warsaw", "--run-cost-cap", "3", "--yes", "--json", *words],
                catalog=Catalog(specs={"demo": spec}), registry=claude(), cwd=repo, out=out, err=err,
                run_settings=lambda **fields: RunSettings(sleep=lambda s: None, **fields), signals=PERSON)
    text = out.getvalue()
    return code, json.loads(text) if text.strip() else None, err.getvalue()


def test_a_schedule_check_registers_the_executor_the_operator_chose_EXI_AC20(rig: Rig, repo: Path) -> None:
    # EXI-B33: `schedule add --set <unit>.executor=antigravity` settles and preflights as `run --check` does
    code, doc, err = sched_add(repo, spec_of(), "--set", "look.executor=antigravity")
    assert code == 0 and doc["status"] == "saved", (doc, err)
    assert rig.probes() == 1
    from tempergraph.schedule import store

    assert "antigravity" in {c["executor"] for c in store.read_entry(doc["schedule_id"])["executors_checked"]}
    # the workflow's own declaration is still an unknown executor, and nothing was started
    before = len(rig.calls())
    code, doc, _ = sched_add(repo, spec_of("antigravity"))
    assert code == int(ExitCode.USAGE) and "antigravity" in json.dumps(doc["refusals"])
    assert len(rig.calls()) == before


# -- a repository with `extensions.worktreeConfig` (WTR-B25) ------------------------------------------------------------


def set_worktree_config(repo: Path) -> None:
    import subprocess

    subprocess.run(["git", "config", "extensions.worktreeConfig", "true"], cwd=repo, check=True)


def worktree_warnings(doc: Any) -> list[dict[str, Any]]:
    return [w for w in doc["warnings"] if w["code"] == "executor-worktree-config"]


def test_a_repository_with_worktree_config_gets_a_warning_for_a_unit_on_antigravity_WTR_B25(
        rig: Rig, repo: Path) -> None:
    code, doc, err = cli(repo, spec_of(), "run", "demo", "a.txt", "--check", "--set", "look.executor=antigravity")
    assert code == 0 and worktree_warnings(doc) == [], (doc, err)  # the setting is not there
    set_worktree_config(repo)
    code, doc, err = cli(repo, spec_of(), "run", "demo", "a.txt", "--check", "--set", "look.executor=antigravity")
    assert code == 0, (doc, err)  # a warning, never a refusal
    (found,) = worktree_warnings(doc)
    assert found["unit"] == "look" and "P-WTR-4" in found["message"]


def test_a_unit_on_claude_gets_no_worktree_config_warning_WTR_B25(rig: Rig, repo: Path) -> None:
    set_worktree_config(repo)
    code, doc, err = cli(repo, spec_of("claude"), "run", "demo", "a.txt", "--check")
    assert code == 0 and worktree_warnings(doc) == [], (doc, err)


def weaker_warnings(doc: Any) -> list[dict[str, Any]]:
    return [w for w in doc["warnings"] if w["code"] == "executor-weaker"]


def test_the_check_output_holds_the_weaker_line_for_a_unit_on_antigravity_and_none_for_one_on_claude_EAD_AC4(
        rig: Rig, repo: Path) -> None:
    # EAD-AC4: `run --check` prints the line that names the executor and every `unenforced` entry, for that unit only
    from tempergraph.executors.antigravity_command import CommandRefusal, antigravity_command

    spec = spec_of()
    spec = dataclasses.replace(spec, order=["look", "also"],
                               units={**spec.units, "also": spec_of("claude").units["look"]})
    code, doc, err = cli(repo, spec, "run", "demo", "a.txt", "--check", "--set", "look.executor=antigravity")
    assert code == 0, (doc, err)
    built = antigravity_command(capabilities=("read",), shell_prefixes=(), in_worktree=False, read_only=True,
                                requires_confinement=False, workspace=".", model=None, effort=None, print_timeout=1)
    assert not isinstance(built, CommandRefusal) and built.unenforced
    (weak,) = weaker_warnings(doc)  # one line, and none for the unit on claude
    assert weak["unit"] == "look" and "antigravity" in weak["message"]
    assert all(entry in weak["message"] for entry in built.unenforced)
    # a check of the same workflow with no setting names no weaker line at all
    code, doc, err = cli(repo, spec, "run", "demo", "a.txt", "--check")
    assert code == 0 and weaker_warnings(doc) == [], (doc, err)


# -- the change note (EAD-AC1, AC 8) ----------------------------------------------------------------------------------


def test_the_engines_own_change_notes_carry_one_valid_entry_for_antigravity_EAD_AC1_AC_8_AC_9() -> None:
    # AC 8: the operator-facing note an entry gives.  AC 9: each changed behaviour names the criterion ids a test decides.
    from tempergraph.package.changelog import entries_between, entry_problems

    mine = [e for e in entries_between(None) if {"EXI-AC19", "EAD-AC1", "EAD-AC10", "EAM-AC1"} <= set(e.get("proof") or [])]
    assert len(mine) == 1
    (entry,) = mine
    assert entry_problems(entry) == []
    assert (entry["kind"], entry["audience"]) == ("behaviour", "operator")
    assert 0 < len(entry["line"].split()) <= 25
    assert entry["migrate"]["action"] in {"transform", "assisted", "owner", "none"}  # the entry states its action
    assert all(isinstance(c, str) and "-AC" in c for c in entry["proof"])  # AC 9: criterion ids in the proof list
