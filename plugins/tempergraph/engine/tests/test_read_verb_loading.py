"""Read verbs load what their answer needs: packages (RVL-B1, RVL-B2) and the graph library (RVL-B3)."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest

import tempergraph
from tempergraph import catalog as catalog_module
from tempergraph.catalog import from_registry
from tempergraph.executors.standins import standin
from tempergraph.store.layout import home_path

from .test_cli import cli, package
from .test_run import DRAFT, judge, verdict_block

NAMES = ("alpha", "bravo", "charlie", "delta")
THREAD = "alpha/N-1"
GRAPH_LIBRARY = ("langgraph", "tempergraph.compiler.graph", "tempergraph.durability.checkpoint")


@pytest.fixture
def world(repo: Path, tmp_path: Path) -> dict[str, Path]:
    """A home folder that registers four fixture workflows, and one finished thread of the first, with an alias."""
    pkgs = {n: package(tmp_path / "pkgs", n) for n in NAMES}
    home = home_path()
    home.mkdir(parents=True, exist_ok=True)
    (home / "registry.json").write_text(json.dumps({"schema_version": 1, "workflows": [
        {"name": n, "kind": "local", "path": str(p)} for n, p in pkgs.items()]}))
    ex = standin("claude", steps=[DRAFT], judges=[judge(verdict_block("MET")), judge(verdict_block("MET"))])
    code, _, err = cli(repo, ex, "run", "alpha", "Release 1.2", "--task-id", "N-1", "--alias", "first",
                       catalog=from_registry(home))
    assert code == 0, err
    return pkgs


def loaded_by(repo: Path, monkeypatch: pytest.MonkeyPatch, *argv: str) -> tuple[int, set[str]]:
    """Run a verb on the registered catalog and name the packages the loader was asked for."""
    asked: list[str] = []
    real = catalog_module._load

    def counting(path: Path, *a: object, **k: object) -> object:
        asked.append(Path(path).name)
        return real(path, *a, **k)  # type: ignore[arg-type]

    monkeypatch.setattr(catalog_module, "_load", counting)
    from io import StringIO

    from tempergraph.cli.main import main

    code = main(list(argv), cwd=repo, out=StringIO(), err=StringIO(), signals=({}, False))
    return code, set(asked)


@pytest.mark.parametrize("argv", [
    ("status", THREAD),
    ("status", THREAD, "--detail"),
    ("why", THREAD),
    ("facts", THREAD),
    ("wait", THREAD, "--timeout", "5"),
    ("status", "first"),
    ("why", "first"),
])
def test_a_thread_read_loads_only_its_own_package(  # RVL-AC1, AC 1
        world: dict[str, Path], repo: Path, monkeypatch: pytest.MonkeyPatch, argv: tuple[str, ...]) -> None:
    code, packages = loaded_by(repo, monkeypatch, *argv)
    assert code == 0
    assert packages <= {"alpha"}


@pytest.mark.parametrize("argv", [("events", THREAD), ("logs", THREAD, "--kind", "check"), ("events", "first")])
def test_events_and_logs_load_no_package(  # RVL-AC1
        world: dict[str, Path], repo: Path, monkeypatch: pytest.MonkeyPatch, argv: tuple[str, ...]) -> None:
    code, packages = loaded_by(repo, monkeypatch, *argv)
    assert code in (0, 2)  # a check log may be absent on a fixture run; the point is what was loaded
    assert packages == set()


def test_the_list_still_loads_every_package(  # RVL-AC1
        world: dict[str, Path], repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    code, packages = loaded_by(repo, monkeypatch, "list")
    assert code == 0
    assert packages == set(NAMES)


# RVL-AC2: the modules a verb must not have imported when it ends, by verb. A verb that reads no checkpoint is in the
# table; a verb that reads one is not (it needs the graph library).
FORBIDDEN = {
    ("events", THREAD): GRAPH_LIBRARY,
    ("logs", THREAD, "--kind", "run"): GRAPH_LIBRARY,
    ("events", "first"): GRAPH_LIBRARY,
    ("status", "--turn"): GRAPH_LIBRARY,
    ("attention",): GRAPH_LIBRARY,  # every thread here is finished with a current short record
    ("status", "--short", THREAD): GRAPH_LIBRARY,
}

SCRIPT = textwrap.dedent("""
    import io, json, sys, traceback
    from pathlib import Path
    argv, cwd, names = json.loads(sys.argv[1]), sys.argv[2], json.loads(sys.argv[3])
    sys.path.insert(0, sys.argv[4])  # the source this test run imports, which -I would not find
    first = []

    class Watch:  # names the first-party line that first asks for a forbidden module
        def find_spec(self, name, path=None, target=None):
            if name in names and not first:
                first.append([f.filename + ":" + str(f.lineno) for f in traceback.extract_stack()
                              if "tempergraph" in f.filename][-3:])
            return None

    sys.meta_path.insert(0, Watch())
    from tempergraph.cli.main import main
    out = io.StringIO()
    code = main(argv, cwd=Path(cwd), out=out, err=io.StringIO(), signals=({}, False))
    print(json.dumps({"code": code, "imported": [m for m in names if m in sys.modules], "first": first}))
""")


@pytest.mark.parametrize("argv", sorted(FORBIDDEN))
def test_a_read_without_a_checkpoint_imports_no_graph_library_module(  # RVL-AC2
        world: dict[str, Path], repo: Path, argv: tuple[str, ...]) -> None:
    env = {k: v for k, v in os.environ.items() if not k.startswith("PYTHON")}
    done = subprocess.run([sys.executable, "-I", "-c", SCRIPT, json.dumps(list(argv)), str(repo),
                           json.dumps(list(FORBIDDEN[argv])), str(Path(tempergraph.__file__).resolve().parent.parent)],
                          capture_output=True, text=True, env=env, cwd=repo, check=False)
    assert done.returncode == 0, done.stderr
    result = json.loads(done.stdout.strip().splitlines()[-1])
    assert result["code"] == 0
    assert result["imported"] == [], result["first"]


def test_a_thread_read_in_full_imports_the_graph_library(world: dict[str, Path], repo: Path) -> None:  # RVL-AC2
    """`status --detail` reads the checkpoint, so it is not in the table: it does import the graph library."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("PYTHON")}
    argv = ("status", THREAD, "--detail")
    done = subprocess.run([sys.executable, "-I", "-c", SCRIPT, json.dumps(list(argv)), str(repo),
                           json.dumps(list(GRAPH_LIBRARY)), str(Path(tempergraph.__file__).resolve().parent.parent)],
                          capture_output=True, text=True, env=env, cwd=repo, check=False)
    assert done.returncode == 0, done.stderr
    result = json.loads(done.stdout.strip().splitlines()[-1])
    assert result["code"] == 0 and result["imported"]


def _registry(tmp_path: Path) -> Path:
    home = tmp_path / "home2"
    home.mkdir()
    (home / "registry.json").write_text(json.dumps({"schema_version": 1, "workflows": [
        {"name": "fine", "kind": "local", "path": str(package(tmp_path / "pkgs2", "fine"))},
        {"name": "gone", "kind": "local", "path": str(tmp_path / "missing")}]}))
    return home


@pytest.mark.parametrize("field", ["broken", "packages", "compat"])
def test_the_first_read_of_what_the_catalog_knows_is_complete(  # RVL-AC3
        tmp_path: Path, repo: Path, field: str) -> None:
    got = getattr(from_registry(_registry(tmp_path)), field)
    assert ("gone" in got) if field == "broken" else ("fine" in got and "gone" not in got)
    assert len(got) == 1 and bool(got) and list(got) and dict(got) == dict(got.items())


def test_a_reason_for_one_name_loads_only_that_package(  # RVL-AC3
        tmp_path: Path, repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    asked: list[str] = []
    real = catalog_module._load
    monkeypatch.setattr(catalog_module, "_load", lambda p, *a, **k: (asked.append(Path(p).name), real(p, *a, **k))[1])
    cat = from_registry(_registry(tmp_path))
    assert cat.broken_reason("gone") == ("manifest", "", "") and cat.broken_reason("fine") is None
    assert asked == ["missing", "fine"]


def test_two_threads_asking_for_one_package_load_it_once(  # RVL-AC3
        tmp_path: Path, repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import threading
    import time

    count: list[int] = []
    real = catalog_module._load

    def slow(p: Path, *a: object, **k: object) -> object:
        count.append(1)
        time.sleep(0.2)
        return real(p, *a, **k)  # type: ignore[arg-type]

    monkeypatch.setattr(catalog_module, "_load", slow)
    cat = from_registry(_registry(tmp_path))
    seen: list[bool] = []
    ts = [threading.Thread(target=lambda: seen.append("fine" in cat.specs)) for _ in range(2)]
    [t.start() for t in ts]
    [t.join() for t in ts]
    assert seen == [True, True] and len(count) == 1


def test_the_registered_names_hold_a_package_that_did_not_load(tmp_path: Path, repo: Path) -> None:  # RVL-AC3
    cat = from_registry(_registry(tmp_path))
    before = cat.names()
    assert "gone" not in cat.specs and cat.broken_reason("gone") is not None
    assert cat.names() == before and "gone" in before
