"""The pointer of RDR-B11 to RDR-B20, the budget of both edited specs and the changelog note of the count (model-free, no workflow named)."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]  # the engine folder
SPECS = ROOT.parents[0] / "docs" / "specs"
CHANGELOG = ROOT / "src" / "tempergraph" / "data" / "changelog" / "0.14.0.json"
WANTED = ["CEV-AC4", "CEV-AC5", "CEV-AC6", "CEV-AC7", "CEV-AC8"]


def _entries() -> list[dict[str, Any]]:
    return json.loads(CHANGELOG.read_text())["entries"]


def test_rdr_b11_names_the_exception_of_rdr_b20_RDR_AC12_AC_5() -> None:  # RDR-AC12, AC 5
    text = (SPECS / "gate-readers.spec.md").read_text()
    (block,) = re.findall(r"### RDR-B11 .*?(?=\n### )", text, flags=re.S)
    sentences = [line for line in block.splitlines() if line.startswith("WHEN ")]
    assert len(sentences) == 1
    assert "RDR-B20" in sentences[0]


def test_both_edited_specs_stay_within_their_budget_AC_7() -> None:  # CEV-AC8, AC 7
    for name in ("check-evidence", "gate-readers"):
        raw = (SPECS / f"{name}.spec.md").read_bytes()
        assert len(raw) <= 30_720, f"{name}: {len(raw)} bytes"
        assert len(raw.decode().splitlines()) <= 400, f"{name}: {len(raw.decode().splitlines())} lines"


def test_one_unreleased_note_names_cev_ac4_to_ac8_CEV_AC8_AC_7() -> None:  # CEV-AC8, AC 7
    entries = _entries()
    named = [e for e in entries if "CEV-AC4" in e.get("proof", [])]
    assert len(named) == 1
    entry = named[0]
    assert entry["id"] == "E0.14.0-18"
    assert sorted(entry["proof"]) == WANTED
    assert "CEV-AC1" not in entry["proof"]
    assert len(entry["note"].split()) <= 25
    assert len({e["id"] for e in entries}) == len(entries)
    (earlier,) = [e for e in entries if e["id"] == "E0.14.0-17"]
    assert sorted(earlier["proof"]) == ["CEV-AC1", "CEV-AC2", "CEV-AC3", "RDR-AC13"]
