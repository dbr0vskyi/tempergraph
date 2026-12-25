"""The specs of the read surface stay within the size limits and their criteria name their behaviours (AC 11)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

SPECS = Path(__file__).resolve().parents[2] / "docs" / "specs"
NEW = (
    "read-verb-loading", "status-lines", "partial-log-reads", "last-gate-decisions",
    "command-turn-reading", "outside-result-reading",
)
EDITED = (
    "local-observability-store", "engine-cli", "improvement-data", "plugin-shell",
)


def prefix_of(text: str) -> str:
    found = re.findall(r"^### ([A-Z0-9]{2,8})-B\d+ ", text, re.M)
    assert found
    assert len(set(found)) == 1
    return found[0]


@pytest.mark.parametrize("name", NEW + EDITED)
def test_a_spec_stays_within_its_limits(name: str) -> None:  # AC 11
    path = SPECS / f"{name}.spec.md"
    data = path.read_bytes()
    assert len(data) <= 30_720
    assert len(data.decode("utf-8").splitlines()) <= 400


def test_each_new_spec_has_a_prefix_of_its_own() -> None:  # AC 11
    prefixes = [prefix_of((SPECS / f"{n}.spec.md").read_text(encoding="utf-8")) for n in NEW]
    assert len(set(prefixes)) == len(NEW)
    for edited in EDITED:
        assert prefix_of((SPECS / f"{edited}.spec.md").read_text(encoding="utf-8")) not in prefixes


@pytest.mark.parametrize("name", NEW)
def test_every_criterion_names_a_behaviour_the_spec_defines(name: str) -> None:  # AC 11
    text = (SPECS / f"{name}.spec.md").read_text(encoding="utf-8")
    prefix = prefix_of(text)
    defined = set(re.findall(rf"^### ({prefix}-B\d+) ", text, re.M))
    criteria = re.findall(rf"^- {prefix}-AC\d+ \(([^)]*)\):", text, re.M)
    assert criteria
    for names in criteria:
        ids = re.findall(rf"{prefix}-B\d+", names)
        assert ids and set(ids) <= defined
