"""The build label and the source of the running engine (EID-B1, EID-B2; EID-AC1, EID-AC2)."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

import tempergraph
from tempergraph.constants import ENGINE_VERSION
from tempergraph.engine_identity import build_label, identity, source_label
from tempergraph.install.environment import source_digest

ENGINE_ROOT = Path(tempergraph.__file__).resolve().parents[2]


def _engine_folder(tmp_path: Path, name: str = "eng") -> Path:
    root = tmp_path / name
    (root / "src").mkdir(parents=True)
    (root / "pyproject.toml").write_text('[project]\nname = "x"\nversion = "1.2.3"\n')
    (root / "src" / "mod.py").write_text("X = 1\n")
    return root


def test_eid_ac1_the_label_is_the_version_a_hyphen_and_twelve_digest_characters(tmp_path: Path) -> None:
    # EID-AC1
    root = _engine_folder(tmp_path)
    label = build_label(root)
    digest = source_digest(root)
    assert label == f"{ENGINE_VERSION}-{digest[:12]}"
    assert len(label.split("-")[-1]) == 12 and all(c in "0123456789abcdef" for c in label.split("-")[-1])


def test_eid_ac1_without_a_digest_the_label_is_the_version_alone(tmp_path: Path) -> None:
    # EID-AC1
    bare = tmp_path / "bare"
    bare.mkdir()
    assert build_label(bare) == ENGINE_VERSION


def test_eid_ac1_a_copy_first_on_the_import_path_gives_its_own_version_and_digest(tmp_path: Path) -> None:
    # EID-AC1
    copy = tmp_path / "copy"
    copy.mkdir()
    shutil.copy(ENGINE_ROOT / "pyproject.toml", copy / "pyproject.toml")
    shutil.copytree(ENGINE_ROOT / "src", copy / "src",
                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "*.egg-info"))
    constants = copy / "src" / "tempergraph" / "constants.py"
    constants.write_text(constants.read_text().replace(f'ENGINE_VERSION = "{ENGINE_VERSION}"',
                                                       'ENGINE_VERSION = "9.9.9"', 1))
    env = {**os.environ, "PYTHONPATH": str(copy / "src")}
    run = subprocess.run([sys.executable, "-c", "from tempergraph.engine_identity import build_label; "
                          "print(build_label())"], cwd=tmp_path, env=env, capture_output=True, text=True, check=True)
    label = run.stdout.strip()
    assert label == f"9.9.9-{source_digest(copy)[:12]}"
    assert label != build_label()


def test_eid_ac2_a_folder_inside_the_working_folder_reads_relative_with_slashes(tmp_path: Path) -> None:
    # EID-AC2
    nested = tmp_path / "vendor" / "engine" / "src"
    nested.mkdir(parents=True)
    assert source_label(tmp_path, nested) == "vendor/engine/src"
    assert source_label(tmp_path, str(tmp_path) + "/vendor/engine/src/") == "vendor/engine/src"
    assert source_label(tmp_path, tmp_path / "vendor" / ".." / "vendor" / "engine" / "src") == "vendor/engine/src"
    assert not source_label(tmp_path, nested).startswith("./")
    # on the platform's own separator the label still reads with "/"
    assert source_label(tmp_path, os.sep.join([str(tmp_path), "vendor", "engine", "src"])) == "vendor/engine/src"
    assert "\\" not in source_label(tmp_path, nested)


def test_eid_ac2_a_folder_outside_the_working_folder_reads_installed(tmp_path: Path) -> None:
    # EID-AC2
    work = tmp_path / "work"
    work.mkdir()
    outside = tmp_path / "other" / "src"
    outside.mkdir(parents=True)
    assert source_label(work, outside) == "installed"
    assert source_label(work) in ("installed", source_label(work, Path(tempergraph.__file__).resolve().parents[1]))


def test_eid_ac2_the_identity_holds_both_fields(tmp_path: Path) -> None:
    # EID-AC1, EID-AC2
    doc = identity(tmp_path)
    assert set(doc) == {"engine", "source"}
    assert doc["engine"] == build_label() and doc["source"] == source_label(tmp_path)
