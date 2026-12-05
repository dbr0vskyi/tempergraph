"""Calibration cases from a judged visit: the reach setter and what the intake verbs leave alone (CCI)."""

from __future__ import annotations

import dataclasses
import json
from pathlib import Path
from typing import Any

import pytest

from tempergraph.improve import calibration as cal

from .fixtures.workflows import crit, two_step
from .test_calibration import make_case


def intake_spec(root: Path) -> Any:
    """two_step whose `review` gate holds judged blockers c1 and c2, a check-verified blocker c3 and a warning w1."""
    spec = two_step()
    u = spec.units["review"]
    criteria = (crit("c1", "Reads `spec`"), crit("c2", "Covers point two"),
                dataclasses.replace(crit("c3", "A check holds"), verified_by="check"),
                crit("w1", "Tidy", severity="warning"))
    gate = dataclasses.replace(u.gate, criteria=criteria)
    return dataclasses.replace(spec, units={**spec.units, "review": dataclasses.replace(u, gate=gate)},
                               package_root=root)


def case_json(spec: Any, case_id: str) -> Path:
    return cal.calibration_dir(spec.package_root, "review") / case_id / "case.json"


def reach_of(spec: Any, case_id: str) -> dict[str, str]:
    return dict(json.loads(case_json(spec, case_id).read_text()).get("reach") or {})


def test_the_reach_setter_records_a_judged_blockers_reference(tmp_path: Path) -> None:  # CCI-AC9
    spec = intake_spec(tmp_path)
    make_case(spec, "new-0", True, label=False)
    _no_reach(spec, "new-0")
    cal.set_reach(spec, "review", "new-0", "c1", "spec")
    assert reach_of(spec, "new-0") == {"c1": "spec"}
    g, _, _ = cal.gate_spec(spec, "review")
    case = cal.load_case(case_json(spec, "new-0").parent, "review")
    base = cal.base_subject(case, g.criteria)
    one = cal.variant(base, "out_of_reach", g.criteria, case.reach)
    two = cal.variant(cal.base_subject(case, g.criteria), "out_of_reach", g.criteria, case.reach)
    assert one is not None and two is not None and one.digest() == two.digest() and "spec" not in one.references
    cal.set_reach(spec, "review", "new-0", "c1", "notes")
    assert reach_of(spec, "new-0") == {"c1": "notes"}  # the key named last is recorded


def _no_reach(spec: Any, case_id: str) -> None:
    p = case_json(spec, case_id)
    doc = json.loads(p.read_text())
    doc["reach"] = {}
    p.write_text(json.dumps(doc))


@pytest.mark.parametrize(("criterion", "key"), [("w1", "spec"), ("c3", "spec"), ("zz", "spec"), ("c1", "nokey")])
def test_the_reach_setter_refuses_and_leaves_the_case(tmp_path: Path, criterion: str, key: str) -> None:  # CCI-AC9
    spec = intake_spec(tmp_path)
    make_case(spec, "new-0", True, label=False)
    before = case_json(spec, "new-0").read_bytes()
    with pytest.raises(cal.CalibrationError):
        cal.set_reach(spec, "review", "new-0", criterion, key)
    assert case_json(spec, "new-0").read_bytes() == before
    with pytest.raises(cal.CalibrationError):
        cal.set_reach(spec, "review", "missing", "c1", "spec")


def test_a_new_case_and_its_reach_leave_a_reviewed_case_as_it_was(tmp_path: Path) -> None:  # CCI-AC10
    spec = intake_spec(tmp_path)
    make_case(spec, "old-0", True, label=False)
    for cid in ("c1", "c2", "c3", "w1"):
        cal.write_label(spec, "review", "old-0", cid, "UNMET", "Planted.", "dana", person=True)
    make_case(spec, "new-0", True, label=False)
    _no_reach(spec, "new-0")
    old = case_json(spec, "old-0").read_bytes()
    scores = cal.calibration_dir(tmp_path, "review") / "scores.jsonl"
    cal.set_reach(spec, "review", "new-0", "c2", "spec")
    assert case_json(spec, "old-0").read_bytes() == old
    us, _ = cal.usable(spec, "review")
    assert [u.case.case_id for u in us] == ["old-0"] and us[0].stale_labels == []
    assert all(c.split == "holdout" and c.state != "tune" for c in cal.cases(tmp_path, "review"))
    new = cal.load_case(case_json(spec, "new-0").parent, "review")
    assert new.state == "candidate" and new.labels == [] and not scores.exists()
