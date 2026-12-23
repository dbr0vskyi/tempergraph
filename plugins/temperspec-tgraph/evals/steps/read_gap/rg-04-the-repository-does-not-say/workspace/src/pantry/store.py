"""The saved inventory."""

from __future__ import annotations

import json
from pathlib import Path

FILE = "pantry.json"


def load(folder: Path) -> list[dict]:
    path = folder / FILE
    return json.loads(path.read_text()) if path.exists() else []


def save(folder: Path, items: list[dict]) -> None:
    (folder / FILE).write_text(json.dumps(items, indent=2))


def remove(folder: Path, name: str) -> None:
    save(folder, [i for i in load(folder) if i["name"] != name])
