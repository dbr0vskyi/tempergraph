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
def test_an_operator_layer_registers_the_executor_and_probes_it_once_EXI_AC19(rig: Rig, repo: Path,
                                                                            layer: str) -> None:
    # AC 1: the operator's layer registers the executor for the run and the check probes it once
    words = layer_files(repo, layer)
    code, doc, err = cli(repo, spec_of(), "run", "demo", "a.txt", "--check", *words)
    assert code == 0, (doc, err)
    assert rig.probes() == 1
    assert set(rig.calls()) <= {"--version", "models"}  # a check starts no session


def test_workflow_data_cannot_choose_the_executor_EXI_AC20(rig: Rig, repo: Path) -> None:
    for spec, words in ((spec_of("antigravity"), []),  # the step's own declaration
                        (spec_of("claude", profiles={"wf": CHOSEN}), ["--profile", "wf"])):  # a workflow profile
        code, doc, _ = cli(repo, spec, "run", "demo", "a.txt", "--check", *words)
        assert code == int(ExitCode.USAGE) and doc["refusals"], words
        assert "antigravity" in json.dumps(doc["refusals"])
        out = start(spec, "T-9", {"request": "a.txt"}, repo, claude(),
                    RunSettings(sleep=lambda s: None, profiles=("wf",) if words else None))
        assert out.exit_code is ExitCode.USAGE
    assert rig.calls() == []


def test_with_no_setting_nothing_starts_or_probes_agy_EXI_AC19(rig: Rig, repo: Path,
                                                               capsys: pytest.CaptureFixture[str]) -> None:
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


def test_a_resume_a_retry_and_a_rerun_keep_the_executor_and_the_marks_carry_EXI_AC21_BUD_AC17(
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


# -- the change note, the guide and the criteria of the change (EAD-AC1, AC 8, AC 9) ----------------------------------

ENGINE = Path(__file__).resolve().parents[1]
REPO = ENGINE.parents[2]
NOTES = ENGINE / "src" / "tempergraph" / "data" / "changelog" / "0.14.0.json"
GUIDE = REPO / "plugins" / "tempergraph" / "docs" / "guides" / "running-workflows.guide.md"
PLAN = REPO / "docs" / "plans" / "ag4.plan.md"


def test_the_change_note_and_the_guide_section_say_how_to_choose_antigravity_EAD_AC1_AC_8() -> None:
    entries = json.loads(NOTES.read_text(encoding="utf-8"))["entries"]
    mine = [e for e in entries if {"EXI-AC19", "EAD-AC1", "EAD-AC10", "EAM-AC1"} <= set(e["proof"])]
    assert len(mine) == 1
    (entry,) = mine
    assert entry["kind"] == "behaviour" and entry["audience"] == "operator"
    assert entry["migrate"]["action"] and entry["migrate"]["reason"]
    assert 0 < len(entry["line"].split()) <= 25
    guide = GUIDE.read_text(encoding="utf-8")
    assert "## Run one reading unit on `antigravity`" in guide
    assert "workspace_changed" in guide and "1.6.0" in guide


def test_every_criterion_the_plan_lists_is_carried_by_a_test_AC_9() -> None:
    import re
    text = PLAN.read_text(encoding="utf-8")
    rows = [ln for ln in text.split("## 2. Phases")[0].splitlines() if ln.startswith("| R")]
    wanted = {m for ln in rows for m in re.findall(r"\b[A-Z]{3}-AC\d+\b", ln)}
    assert wanted
    suite = "\n".join(p.read_text(encoding="utf-8", errors="ignore") for p in (ENGINE / "tests").rglob("*.py"))
    missing = sorted(i for i in wanted if i not in suite and i.replace("-", "_") not in suite)
    assert not missing, missing
