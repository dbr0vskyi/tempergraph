"""The files the engine publishes: the wheel and the source archive built from the engine folder
(EPP-B7, EPP-B8, EPP-B9, EPP-AC7, EPP-AC8, EPP-AC9; AC 1 to AC 4 of the task).

One `python -m build` on a scratch copy of the engine folder builds both archives, as the publish workflow's plain
build does. `--no-isolation` uses the installed `build` and `setuptools` and fetches nothing."""

from __future__ import annotations

import importlib.util
import io
import json
import re
import shutil
import subprocess
import sys
import tarfile
import tomllib
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest

from tempergraph.cli.main import main
from tempergraph.executors.registry import default_registry

from .conftest import ENGINE_ROOT, nested_env
from .fixtures.packages import minimal_package, write

SPEC = ENGINE_ROOT.parent / "docs" / "specs" / "engine-pypi-publication.spec.md"
PACKAGE = ENGINE_ROOT / "src" / "tempergraph"
IGNORED = shutil.ignore_patterns("__pycache__", "*.egg-info", "*.pyc")


@dataclass
class Built:
    scratch: Path
    wheel: Path
    sdist: Path
    version: str

    def wheel_members(self) -> list[str]:
        with zipfile.ZipFile(self.wheel) as z:
            return [n for n in z.namelist() if not n.endswith("/")]

    def sdist_members(self) -> list[str]:
        with tarfile.open(self.sdist) as t:
            return [m.name for m in t.getmembers() if m.isfile()]


def expected_data_files() -> list[Path]:
    """The package data found, not typed: every file under the package that is neither Python source nor
    bytecode and lies in no `__pycache__` folder."""
    return sorted(
        p.relative_to(PACKAGE) for p in PACKAGE.rglob("*")
        if p.is_file() and p.suffix not in (".py", ".pyc") and "__pycache__" not in p.parts
        and ".egg-info" not in str(p)
    )


# What `python -m build --no-isolation` does when the `build` module is not installed: it calls the two hooks of the
# build backend the engine's `pyproject.toml` names, the source archive first, in the project folder.
BACKEND_PROGRAM = """
import sys
from setuptools import build_meta
build_meta.build_sdist(sys.argv[1])
build_meta.build_wheel(sys.argv[1])
"""


@pytest.fixture(scope="module")
def built(tmp_path_factory: pytest.TempPathFactory) -> Built:
    # `setuptools` is the build backend and is always needed; `build` is the tool the engine's `dev` extra lists
    # and is used when it is installed.
    if importlib.util.find_spec("setuptools") is None:
        pytest.fail("the module setuptools (the build backend of the engine) is not installed; install the engine's "
                    "`dev` extra (`python -m pip install -e '.[dev]'`), which lists `build`")
    scratch = tmp_path_factory.mktemp("distribution")
    engine = scratch / "engine"
    engine.mkdir()
    shutil.copy(ENGINE_ROOT / "pyproject.toml", engine / "pyproject.toml")
    shutil.copy(ENGINE_ROOT / "README.md", engine / "README.md")
    shutil.copytree(ENGINE_ROOT / "src", engine / "src", ignore=IGNORED)
    dist = scratch / "dist"
    if importlib.util.find_spec("build") is not None:
        command = [sys.executable, "-m", "build", "--no-isolation", "--outdir", str(dist), str(engine)]
    else:
        dist.mkdir()
        command = [sys.executable, "-c", BACKEND_PROGRAM, str(dist)]
    done = subprocess.run(command, cwd=engine, env=nested_env(), capture_output=True, text=True,
                          stdin=subprocess.DEVNULL, timeout=600, check=False)
    if done.returncode != 0:
        pytest.fail("the build failed:\n" + (done.stdout + done.stderr)[-3000:])
    (wheel,) = dist.glob("*.whl")
    (sdist,) = dist.glob("*.tar.gz")
    version = tomllib.loads((ENGINE_ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]
    return Built(scratch, wheel, sdist, version)


def test_the_published_files_hold_the_package_data(built: Built) -> None:
    # EPP-AC7, AC 1, AC 2
    expected = expected_data_files()
    assert any(len(p.parts) >= 3 for p in expected), "no package data file lies two folders below the package"
    in_wheel = set(built.wheel_members())
    in_sdist = set(built.sdist_members())
    lacking = [f"wheel lacks tempergraph/{p.as_posix()}" for p in expected
               if f"tempergraph/{p.as_posix()}" not in in_wheel]
    lacking += [f"source archive lacks tempergraph-{built.version}/src/tempergraph/{p.as_posix()}"
                for p in expected if f"tempergraph-{built.version}/src/tempergraph/{p.as_posix()}" not in in_sdist]
    assert not lacking, "\n".join(lacking)


def test_the_published_files_hold_nothing_from_outside_the_engine_folder(built: Built) -> None:
    # EPP-AC9, AC 4
    in_engine = {p.name for p in ENGINE_ROOT.iterdir()}
    beside = {p.name for p in ENGINE_ROOT.parent.iterdir() if p.name != ENGINE_ROOT.name} - in_engine
    wheel = built.wheel_members()
    odd_wheel = [n for n in wheel if not (n.startswith("tempergraph/") or n == "tempergraph_pytest_plugin.py"
                                          or n.split("/")[0].endswith(".dist-info"))]
    root = f"tempergraph-{built.version}/"
    copy = built.scratch / "engine"
    odd_sdist = []
    for n in built.sdist_members():
        if not n.startswith(root):
            odd_sdist.append(n)
            continue
        rel = n[len(root):]
        if rel in ("PKG-INFO", "setup.cfg") or re.match(r"src/[^/]+\.egg-info/", rel):
            continue
        if not (copy / rel).is_file():
            odd_sdist.append(n)
    assert not odd_wheel and not odd_sdist, f"outside the engine folder: {odd_wheel + odd_sdist}"
    named = [n for n in wheel + built.sdist_members()
             if n.split("/")[0] in beside or (n.startswith(root) and n[len(root):].split("/")[0] in beside)]
    assert not named, f"files named as a folder beside the engine folder: {named}"


def test_the_publication_spec_states_what_the_published_files_hold_and_claim() -> None:
    # EPP-B7, EPP-B8, EPP-B9, AC 4
    text = SPEC.read_text(encoding="utf-8")
    for bid in ("EPP-B7", "EPP-B8", "EPP-B9"):
        assert re.search(rf"^### {bid} ", text, re.M), bid
    for cid in ("EPP-AC7", "EPP-AC8", "EPP-AC9"):
        assert re.search(rf"^- {cid} ", text, re.M), cid

    def section(bid: str) -> str:
        m = re.search(rf"^### {bid} .*?(?=^### |^## )", text, re.M | re.S)
        assert m, bid
        return m.group(0).lower()

    assert "wheel" in section("EPP-B7") and "source archive" in section("EPP-B7")
    b8 = section("EPP-B8")
    assert "skills" in b8 and "hooks" in b8 and "workflow package" in b8
    own = re.search(r"^## Does not own\n(.*?)(?=^## )", text, re.M | re.S)
    assert own and any("`install`" in row and "`update`" in row and "engine-update.spec.md" in row
                       for row in own.group(1).splitlines())


PROGRAM = """
import sys
sys.path[:] = [p for p in sys.path if p != {src!r}]
import tempergraph
sys.stderr.write("IMPORTED " + tempergraph.__file__ + "\\n")
from tempergraph.cli.main import main
raise SystemExit(main(sys.argv[1:]))
"""


def run_from(copy: Path, package: Path, work: Path) -> tuple[Any, str]:
    env = nested_env()
    env.update({"PYTHONPATH": str(copy), "TEMPERGRAPH_HOME": str(work / "home"), "TEMPERGRAPH_LOOP": "off"})
    work.mkdir(parents=True, exist_ok=True)
    program = PROGRAM.format(src=str(ENGINE_ROOT / "src"))
    done = subprocess.run([sys.executable, "-c", program, "upgrade-check", str(package), "--format", "json"],
                          cwd=work, env=env, capture_output=True, text=True, stdin=subprocess.DEVNULL,
                          timeout=300, check=False)
    assert done.returncode == 0, done.stderr[-3000:]
    imported = re.search(r"IMPORTED (.+)", done.stderr)
    assert imported, done.stderr[-2000:]
    assert Path(imported.group(1)).resolve().is_relative_to(copy.resolve()), imported.group(1)
    return json.loads(done.stdout), imported.group(1)


def test_upgrade_check_from_the_unpacked_wheel_reads_the_wheels_change_notes(built: Built, tmp_path: Path) -> None:
    # EPP-AC8, AC 3
    package = minimal_package(tmp_path / "pkg")
    write(package, "stamp.json", {"engine_version": "0.1.0"})
    with_notes = built.scratch / "with"
    without_notes = built.scratch / "without"
    for target in (with_notes, without_notes):
        if not target.exists():
            with zipfile.ZipFile(built.wheel) as z:
                z.extractall(target)
    shutil.rmtree(without_notes / "tempergraph" / "data" / "changelog", ignore_errors=True)

    got, _ = run_from(with_notes, package, tmp_path / "work-with")
    out, err = io.StringIO(), io.StringIO()
    assert main(["upgrade-check", str(package), "--format", "json"], registry=default_registry(),
                cwd=tmp_path, out=out, err=err) == 0, err.getvalue()
    staged = json.loads(out.getvalue())
    assert got["compatibility"]["entries"], "the wheel's change notes list no entry"
    for key in ("pending", "compatibility", "changes"):
        assert got[key] == staged[key], key

    bare, _ = run_from(without_notes, package, tmp_path / "work-without")
    assert bare["pending"] == [] and bare["compatibility"]["entries"] == []
