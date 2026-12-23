"""A stand-in run of the regeneration unit on a shape change (g3: SCF-AC12, RGN-AC11, RGN-AC19, RGF-AC1).

The fixture repository holds a copy of the engine source, a package named `tidy-ledger` (a name no package of this
repository declares) whose stamp and diagram are current, and the declaration the documented way: `author verify` on the
package with the fixture's engine source on the command's path."""

from __future__ import annotations

import importlib
import io
import json
import os
import shutil
import subprocess
import sys
import types
from pathlib import Path
from typing import Any

import pytest
from tempergraph.constants import ExitCode

ROOT = Path(__file__).resolve().parents[1]
ENGINE = ROOT.parents[1] / "plugins" / "tempergraph" / "engine"
NAME = "tidy-ledger"
MODULE = "tidy_ledger"
PACKAGE = f"plugins/{NAME}-tgraph"
OUTPUTS = [f"{PACKAGE}/{rel}" for rel in ("stamp.json", "authoring.json", "diagram/model.json", "diagram/workflow.md")]


def _load(name: str) -> Any:
    here = str(ROOT / "tests")
    if here not in sys.path:
        sys.path.insert(0, here)
    return importlib.import_module(name)


def _engine_tests() -> types.ModuleType:
    """The engine's test helpers under a package name of their own, so that their relative imports resolve."""
    if "tg_engine_tests" not in sys.modules:
        pkg = types.ModuleType("tg_engine_tests")
        pkg.__path__ = [str(ENGINE / "tests")]
        sys.modules["tg_engine_tests"] = pkg
    return importlib.import_module("tg_engine_tests.test_verify_renews_diagram")


irv = _load("test_independent_review")
rr = _load("test_regeneration_run")

TASK = rr.TASK


def _git(repo: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True)


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """The scratch repository with the engine source, a verified package and the declaration, committed on main."""
    from tempergraph.author.scaffold import read_session, scaffold
    from tempergraph.cli.main import main
    from tempergraph.executors.registry import Registry
    from tempergraph.executors.standins import standin

    monkeypatch.setenv("TEMPERGRAPH_HOME", str(tmp_path / "home" / ".tempergraph"))
    monkeypatch.setenv("TEMPERGRAPH_LOOP", "off")
    # the command's `tempergraph` is the console script of the interpreter that runs the tests, not a launcher on PATH
    monkeypatch.setenv("PATH", f"{Path(sys.executable).parent}:{os.environ.get('PATH', '')}")
    helpers = _engine_tests()
    sc = importlib.import_module("tg_engine_tests.test_scaffold")
    root = tmp_path / "repo"
    root.mkdir()
    for args in (("init", "-q", "-b", "main"), ("config", "user.email", "t@example.invalid"),
                 ("config", "user.name", "Test")):
        _git(root, *args)
    (root / "README.md").write_text("scratch\n", encoding="utf-8")
    shutil.copytree(ENGINE / "src", root / "engine" / "src",
                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "*.egg-info"))
    folder = root / PACKAGE
    o = sc.outcome()
    scaffold(read_session(sc.session(tmp_path, o=o, bp=helpers._two_units(o))), folder)
    reg = Registry()
    reg.register(standin("claude"))
    out = io.StringIO()
    code = main(["author", "verify", str(folder), "--json"], registry=reg, cwd=tmp_path, out=out, err=io.StringIO())
    assert code == 0, out.getvalue()[:2000]
    for cache in folder.rglob("__pycache__"):
        shutil.rmtree(cache)
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "engine and package")
    rr._declare(root, {"name": "verify", "command": f"tempergraph author verify {PACKAGE} --json",
                       "inputs": [PACKAGE], "outputs": OUTPUTS, "python_path": ["engine/src"]})
    return root


class ShapeStand(irv.Stand):
    """The review's stand-in whose code step also swaps the order of the package's two units."""

    def run_step(self, req: Any, sink: Any) -> Any:
        out = super().run_step(req, sink)
        if req.session_key.split(".")[0] == "code":
            work = Path(req.workdir) / PACKAGE
            decl = work / "workflow" / MODULE / "__init__.py"
            text = decl.read_text(encoding="utf-8")
            if "order=['draft', 'polish']" in text:  # a second visit of the code step finds it swapped already
                decl.write_text(text.replace("order=['draft', 'polish']", "order=['polish', 'draft']"), encoding="utf-8")
                bp = json.loads((work / "blueprint.json").read_text(encoding="utf-8"))
                bp["units"].reverse()
                (work / "blueprint.json").write_text(json.dumps(bp, indent=2), encoding="utf-8")
        return out


def test_g3_the_fixture_declares_the_documented_command_on_a_package_no_repository_names(repo: Path) -> None:
    # RGN-AC19: the declaration the unit reads, and the package current before the run
    doc = json.loads((repo / "tempergraph.regenerations.json").read_text(encoding="utf-8"))
    (entry,) = doc["regenerations"]
    assert entry["command"] == f"tempergraph author verify {PACKAGE} --json" and entry["python_path"] == ["engine/src"]
    assert entry["outputs"] == OUTPUTS and all((repo / p).is_file() for p in OUTPUTS)
    assert NAME not in (ROOT.parents[1] / ".claude-plugin" / "marketplace.json").read_text(encoding="utf-8")


def test_g3_a_shape_change_passes_the_regeneration_unit_with_no_pause(repo: Path) -> None:
    # SCF-AC12, RGN-AC11, RGN-AC19, RGF-AC1
    before = json.loads((repo / PACKAGE / "diagram" / "model.json").read_text(encoding="utf-8"))["digest"]
    stand = ShapeStand()
    out = rr._go(repo, stand)
    assert out.exit_code is ExitCode.FINISHED, json.dumps(out.payload, default=str)[:1500]
    assert stand.units().count("code") == 1
    assert rr._gate_units(repo).count("regeneration") == 1
    assert not irv._records(repo, "pause")
    work = rr._work(repo)
    assert f"docs(temperspec): regeneration for {TASK}" in rr._subjects(work)
    sha = irv._git_out(work, "log", "--format=%H", f"--grep=regeneration for {TASK}", "-n", "1").strip()
    files = {f for f in irv._git_out(work, "show", "--name-only", "--format=", sha).split()
             if f.startswith(f"{PACKAGE}/") and "__pycache__" not in f}  # the package's files among the commit's
    # the verify record of `authoring.json` holds the ladder's result, which a shape change leaves as it was, so its file
    # keeps its bytes and is not in the commit (AVR-B3)
    assert files == set(OUTPUTS) - {f"{PACKAGE}/authoring.json"}
    after = json.loads((work / PACKAGE / "diagram" / "model.json").read_text(encoding="utf-8"))["digest"]
    assert after != before
