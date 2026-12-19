"""Puts the package's own code on the path, so its tests run from the package folder without an install."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "workflow"))
