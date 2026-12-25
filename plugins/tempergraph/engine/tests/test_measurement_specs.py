"""The specs of a live measurement keep a criterion for each behaviour and stay within their budget (AC 9)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

SPECS = Path(__file__).resolve().parents[2] / "docs" / "specs"


@pytest.mark.parametrize("stem", ["live-measurements", "case-workspaces", "judge-calibration"])
def test_each_behaviour_has_a_criterion_and_the_spec_is_within_budget(stem: str) -> None:  # AC 9
    data = (SPECS / f"{stem}.spec.md").read_bytes()
    assert len(data) <= 30_720 and data.count(b"\n") <= 400, (len(data), data.count(b"\n"))
    text = data.decode("utf-8")
    behaviours = re.findall(r"^### ([A-Z0-9]+-B\d+) ", text, re.MULTILINE)
    named = {i for ids in re.findall(r"^- [A-Z0-9]+-AC\d+ \(([^)]*)\):", text, re.MULTILINE)
             for i in ids.split(", ")}
    assert behaviours and set(behaviours) <= named, sorted(set(behaviours) - named)
