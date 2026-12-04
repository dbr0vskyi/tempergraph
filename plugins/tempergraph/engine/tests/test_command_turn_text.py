"""Texts and change note of the machine's turn (AC 5 of task g1)."""

import json
from pathlib import Path

import tempergraph

ENGINE = Path(__file__).resolve().parents[1]
PLUGIN = ENGINE.parent
SRC = ENGINE / "src" / "tempergraph"


def test_ac5_texts_name_machine_busy():
    # AC 5
    for path in (
        PLUGIN / "docs" / "guides" / "running-workflows.guide.md",
        PLUGIN / "skills" / "run" / "references" / "pauses.md",
        PLUGIN / "skills" / "troubleshoot" / "references" / "judge-and-gate.md",
    ):
        assert "machine_busy" in path.read_text(encoding="utf-8"), path


def test_ac5_change_note_names_the_turn():
    # AC 5
    from tempergraph.constants import ENGINE_VERSION

    note = json.loads((SRC / "data" / "changelog" / f"{ENGINE_VERSION}.json").read_text(encoding="utf-8"))
    assert note["engine_version"] == ENGINE_VERSION
    assert any(
        "TRN-AC1" in e.get("proof", [])
        and "TRN-AC12" in e.get("proof", [])
        and "command_turn_wait_s" in e.get("note", "")
        and "TRN-B24" in e.get("note", "")
        for e in note["entries"]
    )


def test_ac5_versions_agree():
    # AC 5
    from tempergraph.constants import ENGINE_VERSION

    release = json.loads((SRC / "data" / "release.json").read_text(encoding="utf-8"))
    plugin = json.loads((PLUGIN / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
    assert release["engine_version"] == ENGINE_VERSION == plugin["version"]
    assert f'version = "{ENGINE_VERSION}"' in (ENGINE / "pyproject.toml").read_text(encoding="utf-8")


def test_ac5_turn_module_names_no_workflow():
    # AC 5
    text = (SRC / "run" / "command_turn.py").read_text(encoding="utf-8").lower()
    for package in PLUGIN.parent.glob("*/tempergraph.json"):
        name = package.parent.name.removesuffix("-tgraph")
        assert name not in text, name
    assert tempergraph is not None
