"""The package states the lowest engine it works with (PEM-B1)."""

import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENGINE_SRC = ROOT.parent / "tempergraph" / "engine" / "src"

# The manifest is read by the repository's engine source in its own process: another test module of the suite may have
# imported an older installed copy of the engine, which has no such field.
READ = (
    "import json, sys\n"
    "from pathlib import Path\n"
    "from tempergraph.package.manifest import read_manifest\n"
    "manifest = read_manifest(Path(sys.argv[1]))\n"
    "print(json.dumps(getattr(manifest, 'min_engine', 'not read')))\n"
)


def test_ac3_the_package_states_its_lowest_engine() -> None:
    """AC 3, PEM-B1: the first release that holds the overlay and the adjustment."""
    env = {**os.environ, "PYTHONPATH": str(ENGINE_SRC)}
    done = subprocess.run([sys.executable, "-c", READ, str(ROOT)], env=env, capture_output=True, text=True, check=True)
    assert json.loads(done.stdout) == "0.12.1"  # AC 7


def test_ac9_the_change_note_for_the_verdict_unit_says_the_minimum_engine() -> None:
    """AC 9: changes/0.9.1.json holds one entry for the verdict unit and the new minimum engine, found by its proof ids."""
    notes = json.loads((ROOT / "changes" / "0.9.1.json").read_text(encoding="utf-8"))
    entries = [entry for entry in notes["entries"] if "RBV-AC1" in entry.get("proof", [])]
    assert len(entries) == 1
    entry = entries[0]
    assert entry["kind"] == "behaviour"
    assert entry["group"]
    assert len(entry["line"].split()) <= 25
    assert "0.12.1" in entry["line"]
