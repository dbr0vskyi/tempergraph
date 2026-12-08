"""Proposed labels (LPC): a caller that is no person proposes; the proposal counts nowhere."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from tempergraph.executors.standins import standin
from tempergraph.improve import calibration as cal

from .test_calibration import IDS, make_case, spec_at

AGENT = {"kind": "agent", "decided_by": "agent", "host_session": "s1", "trace_id": "t1", "call_id": "k1",
         "agent": "claude"}
AGENT2 = {**AGENT, "agent": "other"}


def case_doc(spec: Any, case_id: str) -> dict[str, Any]:
    p = cal.calibration_dir(spec.package_root, "review") / case_id / "case.json"
    return json.loads(p.read_text(encoding="utf-8"))


def propose(spec: Any, case_id: str, criterion: str, expected: str = "UNMET", reason: str = "Looks planted.",
            caller: dict[str, Any] | None = None) -> Any:
    return cal.write_label(spec, "review", case_id, criterion, expected, reason, "agent", person=False,
                           caller=caller or AGENT)


def test_proposal_leaves_everything_but_proposals_as_it_was(tmp_path: Path) -> None:  # LPC-AC1, LPC-AC2
    spec = spec_at(tmp_path)
    make_case(spec, "a", True)
    before = case_doc(spec, "a")
    assert before["state"] == "reviewed"
    propose(spec, "a", "c2", "MET", "Fine here.")
    after = case_doc(spec, "a")
    assert {k: v for k, v in after.items() if k != "proposals"} == before
    [p] = after["proposals"]
    assert p["criterion_id"] == "c2" and p["expected"] == "MET" and p["reason"] == "Fine here."
    for dropped in ("host_session", "trace_id", "call_id"):
        assert dropped not in p["proposer"]
    assert p["proposer"]["agent"] == "claude"
    assert {"criterion_digest", "fixture_digest", "at"} <= set(p)


def test_person_label_writes_a_label_and_no_proposal(tmp_path: Path) -> None:  # LPC-AC1
    spec = spec_at(tmp_path)
    make_case(spec, "a", True, label=False)
    cal.write_label(spec, "review", "a", "c1", "UNMET", "Planted.", "dana", person=True)
    doc = case_doc(spec, "a")
    assert [x["criterion_id"] for x in doc["labels"]] == ["c1"] and doc["labels"][0]["by_person"] is True
    assert "proposals" not in doc


def test_a_later_proposal_replaces_an_earlier_one(tmp_path: Path) -> None:  # LPC-AC2
    spec = spec_at(tmp_path)
    make_case(spec, "a", True, label=False)
    propose(spec, "a", "c1", "UNMET", "first")
    propose(spec, "a", "c1", "MET", "second", caller=AGENT2)
    [p] = case_doc(spec, "a")["proposals"]
    assert (p["expected"], p["reason"], p["proposer"]["agent"]) == ("MET", "second", "other")
    propose(spec, "a", "c2")
    assert sorted(x["criterion_id"] for x in case_doc(spec, "a")["proposals"]) == ["c1", "c2"]


def test_proposals_count_nowhere(tmp_path: Path) -> None:  # LPC-AC3
    spec = spec_at(tmp_path)
    ex = standin("claude")
    for cid in ("a", "b"):
        make_case(spec, cid, True, label=False)
        for crit_id in IDS:
            propose(spec, cid, crit_id)
    ok, skipped = cal.usable(spec, "review")
    assert ok == [] and {s["case"]: s["why"] for s in skipped} == {"a": "candidate", "b": "candidate"}
    assert all(case_doc(spec, c)["state"] == "candidate" for c in ("a", "b"))
    st = cal.state(spec, "review")
    assert st.state == "unscored" and st.score is None
    # a reviewed case whose proposal differs from the person's label is read with the person's label
    make_case(spec, "r", True)
    propose(spec, "r", "c1", "MET", "disagrees")
    ok, _ = cal.usable(spec, "review")
    assert [u.case.case_id for u in ok] == ["r"] and ok[0].labels["c1"] == "UNMET"
    assert ex.calls == []
