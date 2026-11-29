"""Cause analysis of a cluster (CAN): the parameter and the record store."""

from __future__ import annotations

from pathlib import Path

import pytest

from tempergraph.improve import analysis, params
from tempergraph.improve.proposals import ProposalError


def test_cap_parameter_can_ac13() -> None:
    """CAN-AC13: `analysis.cap_usd` is 5 with provenance `default_no_data`, source CAN-B26."""
    p = params.PARAMS["analysis.cap_usd"]
    assert p.value == 5
    assert p.provenance == "default_no_data"
    assert "CAN-B26" in p.source
    assert params.value("analysis.cap_usd") == 5


FIELDS = ("analysis_id", "workflow", "cluster_id", "base_version", "author", "at", "state", "refusal", "spend")


def _rec(state: str, at: str, aid: str | None = None, cluster: str = "c1", refusal: str | None = None) -> dict:
    rec = analysis.base_record(
        analysis_id=aid or analysis.new_analysis_id(), workflow="wf", cluster_id=cluster, base_version="1",
        author="person", state=state, refusal=refusal,
        spend={"sessions": 1, "reported_cost_usd": 0.0, "estimated_cost_usd": 0.0})
    rec["at"] = at
    return rec


def test_record_store_can_ac12(tmp_path: Path) -> None:
    """CAN-AC12: a record of each state is written, read by id and listed; reading writes nothing."""
    for state, refusal in (("recorded", None), ("no_cause_found", None), ("refused", "unparsed")):
        rec = _rec(state, "2026-01-01T00:00:00Z", refusal=refusal)
        analysis.write_record(tmp_path, rec)
        path = tmp_path / "improve" / "analyses" / f"{rec['analysis_id']}.json"
        assert path.is_file()
        got = analysis.load_analysis(tmp_path, rec["analysis_id"])
        assert got["schema_version"] == 1
        for f in FIELDS:
            assert f in got
        assert got["refusal"] == refusal
    before = sorted(p.name for p in tmp_path.rglob("*"))
    analysis.list_records(tmp_path, "wf")
    analysis.load_analysis(tmp_path, rec["analysis_id"])
    assert sorted(p.name for p in tmp_path.rglob("*")) == before


def test_load_refuses_unsafe_or_missing_can_ac12(tmp_path: Path) -> None:
    """CAN-AC12: an id that is not path-safe or not found is refused."""
    with pytest.raises(ProposalError):
        analysis.load_analysis(tmp_path, "../x")
    with pytest.raises(ProposalError):
        analysis.load_analysis(tmp_path, "nothere")


def test_newest_can_ac12(tmp_path: Path) -> None:
    """CAN-AC12: newest is the latest `at`, then the greater id; unreadable files are skipped."""
    assert analysis.newest(tmp_path, "wf", "c1") is None
    analysis.write_record(tmp_path, _rec("recorded", "2026-01-01T00:00:00Z", "aaa"))
    analysis.write_record(tmp_path, _rec("refused", "2026-01-02T00:00:00Z", "bbb", refusal="unparsed"))
    analysis.write_record(tmp_path, _rec("recorded", "2026-01-02T00:00:00Z", "ccc"))
    analysis.write_record(tmp_path, _rec("recorded", "2026-03-01T00:00:00Z", "zzz", cluster="other"))
    (tmp_path / "improve" / "analyses" / "broken.json").write_text("{not json", encoding="utf-8")
    got = analysis.newest(tmp_path, "wf", "c1")
    assert got is not None and got["analysis_id"] == "ccc"
    assert analysis.summary(got) == {"analysis_id": "ccc", "state": "recorded"}
    assert analysis.newest(tmp_path, "wf", "nope") is None
    assert analysis.newest(tmp_path, "other-wf", "c1") is None
