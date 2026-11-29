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


import json  # noqa: E402

from tempergraph.improve.record import evidence_path  # noqa: E402

TICK = "`" * 3


def _text(d: dict) -> str:
    return f"Some prose.\n{TICK}json\n{json.dumps(d)}\n{TICK}\n"


def _block(**over: object) -> dict:
    d: dict = {"cause": "The prompt never says to stop early.", "place": "prompts/a.md", "remedy_class": "prompt",
               "evidence": ["finding:fp1"],
               "candidates": [{"files": ["prompts/a.md"], "change": "Add a stop rule.", "test": "Check the stop rule holds."}],
               "confidence": 0.7}
    d.update(over)
    return d


def test_read_reply_blocks_can_ac8() -> None:
    """CAN-AC8: the last fenced block counts; no cause found reads; unreadable cases read as None."""
    first = _text(_block(cause="First cause."))
    both = first + _text(_block(cause="Second cause."))
    got = analysis.read_reply(both)
    assert isinstance(got, analysis.Reply) and got.cause == "Second cause."
    assert isinstance(analysis.read_reply(_text({"no_cause_found": True})), analysis.NoCause)
    assert analysis.read_reply("no block at all") is None
    assert analysis.read_reply(f"{TICK}json\n{{not json\n{TICK}\n") is None
    missing = _block()
    del missing["confidence"]
    assert analysis.read_reply(_text(missing)) is None
    assert analysis.read_reply(_text(_block(confidence=1.5))) is None
    assert analysis.read_reply(_text(_block(extra=1))) is None


def test_read_reply_pairs_can_ac9() -> None:
    """CAN-AC9: place and remedy class pairs of CAN-B18; every field of CAN-B29 is read."""
    r = analysis.read_reply(_text(_block(cause="  one   two\nthree ")))
    assert isinstance(r, analysis.Reply)
    assert r.cause == "one two three"
    assert (r.place, r.remedy_class, r.evidence, r.confidence) == ("prompts/a.md", "prompt", ["finding:fp1"], 0.7)
    assert r.candidates == [{"files": ["prompts/a.md"], "change": "Add a stop rule.", "test": "Check the stop rule holds."}]
    assert isinstance(analysis.read_reply(_text(_block(remedy_class="weakening"))), analysis.Reply)
    assert isinstance(analysis.read_reply(_text(_block(place="engine", remedy_class="engine"))), analysis.Reply)
    assert analysis.read_reply(_text(_block(place="request", remedy_class="prompt"))) is None
    assert analysis.read_reply(_text(_block(place="environment", remedy_class="engine"))) is None
    assert analysis.read_reply(_text(_block(place="prompts/a.md", remedy_class="bogus"))) is None


def _pkg(tmp_path: Path) -> Path:
    pkg = tmp_path / "pkg"
    if pkg.exists():
        return pkg
    (pkg / "prompts").mkdir(parents=True)
    (pkg / "prompts" / "a.md").write_text("\n".join(f"line {i}" for i in range(1, 41)), encoding="utf-8")
    (pkg / "bin.dat").write_bytes(b"\xff\xfe\n")
    (tmp_path / "outside.md").write_text("x\ny\n", encoding="utf-8")
    (pkg / "link.md").symlink_to(tmp_path / "outside.md")
    return pkg


CLUSTER = {"side": "workflow", "findings": ["fp1", "fp2"]}
RUNS = ["r1", "r2", "r3"]


def test_check_citations_can_ac5(tmp_path: Path) -> None:
    """CAN-AC5: failing ids are listed as written, in order, and only them."""
    pkg = _pkg(tmp_path)
    ids = ["finding:fp1", "run:r2", "file:prompts/a.md:40"]
    assert analysis.check_citations(ids, CLUSTER, RUNS, pkg, None) == []
    bad = ["finding:other", "run:zzz", "file:prompts/a.md:41", "file:../outside.md:1", "file:link.md:1",
           "file:bin.dat:1", "weird:thing", "file:prompts/a.md:0", "file:prompts/a.md"]
    got = analysis.check_citations([*ids[:1], *bad, *ids[1:]], CLUSTER, RUNS, pkg, None)
    assert got == bad


def test_check_citations_engine_source_can_ac10(tmp_path: Path) -> None:
    """CAN-AC10: a `file:` id of the engine's source holds only for an engine-side cluster."""
    pkg = _pkg(tmp_path)
    src = tmp_path / "src"
    src.mkdir()
    (src / "m.py").write_text("a\nb\n", encoding="utf-8")
    eng = {"side": "engine", "findings": []}
    assert analysis.check_citations(["file:m.py:2"], eng, [], pkg, src) == []
    assert analysis.check_citations(["file:m.py:3"], eng, [], pkg, src) == ["file:m.py:3"]
    assert analysis.check_citations(["file:m.py:2"], CLUSTER, RUNS, pkg, src) == ["file:m.py:2"]


def _judge(tmp_path: Path, **over: object) -> dict:
    pkg = _pkg(tmp_path)
    r = analysis.read_reply(_text(_block(**over)))
    assert isinstance(r, analysis.Reply)
    return analysis.judge_reply(r, root=tmp_path / "state", workflow="wf", cluster=CLUSTER, member_runs=RUNS,
                                package_dir=pkg, engine_source=None)


def test_refusals_by_shape_can_ac6(tmp_path: Path) -> None:
    """CAN-AC6: uncited, candidates and outside_package by the shape of the reply."""
    cand = {"files": ["prompts/a.md"], "change": "Add a stop rule.", "test": "Check the stop rule holds."}
    assert _judge(tmp_path, evidence=[])["refusal"] == "uncited"
    assert _judge(tmp_path, candidates=[{**cand, "files": []}])["refusal"] == "uncited"
    got = _judge(tmp_path, place="request", remedy_class="request", candidates=[{**cand, "files": []}])
    assert got["refusal"] is None and got["state"] == "recorded"
    assert _judge(tmp_path, candidates=[])["refusal"] == "candidates"
    assert _judge(tmp_path, candidates=[cand] * 4)["refusal"] == "candidates"
    assert _judge(tmp_path, candidates=[cand] * 3)["refusal"] is None
    assert _judge(tmp_path, candidates=[{**cand, "files": ["../x.md"]}])["refusal"] == "outside_package"
    assert _judge(tmp_path, candidates=[{**cand, "files": ["/etc/x"]}])["refusal"] == "outside_package"
    assert _judge(tmp_path, place="../x.md")["refusal"] == "outside_package"
    assert _judge(tmp_path, candidates=[{**cand, "files": ["prompts/a.md"]}])["refusal"] is None


def test_literal_refusal_can_ac6(tmp_path: Path) -> None:
    """CAN-AC6: a ticket id, request words or a literal in a sentence give `literal`."""
    state = tmp_path / "state"
    for r in RUNS:
        p = evidence_path(state, "wf", r)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps({"request": {"ask": "please summarise the quarterly revenue report"}}), encoding="utf-8")
    cand = {"files": ["prompts/a.md"], "change": "Add a stop rule.", "test": "Check the stop rule holds."}
    assert _judge(tmp_path, cause="Caused by ABC-123 again.")["refusal"] == "literal"
    got = _judge(tmp_path, candidates=[{**cand, "test": "It must summarise the quarterly revenue report well."}])
    assert got["refusal"] == "literal"
    assert _judge(tmp_path, candidates=[{**cand, "change": "Open https://example.com/x now."}])["refusal"] == "literal"
    assert _judge(tmp_path)["refusal"] is None


def test_refusal_order_can_ac7(tmp_path: Path) -> None:
    """CAN-AC7: one refusal only, the first in the order of CAN-B14; `missing[]` only for citation_missing."""
    cand = {"files": ["prompts/a.md"], "change": "Add a stop rule.", "test": "Check the stop rule holds."}
    got = _judge(tmp_path, candidates=[], evidence=["finding:nope"])
    assert got["refusal"] == "candidates" and "missing" not in got
    got = _judge(tmp_path, candidates=[{**cand, "files": ["../x"]}], cause="See ABC-123.")
    assert got["refusal"] == "outside_package"
    got = _judge(tmp_path, evidence=[])
    assert got["refusal"] == "uncited"
    got = _judge(tmp_path, evidence=["finding:fp1", "finding:nope"])
    assert got["refusal"] == "citation_missing" and got["missing"] == ["finding:nope"]
    got = _judge(tmp_path, evidence=["finding:fp1", "run:r1", "file:prompts/a.md:40"])
    assert got["state"] == "recorded" and got["refusal"] is None
    for k in ("cause", "place", "remedy_class", "evidence", "candidates", "confidence"):
        assert k in got
    assert "missing" not in got


def test_judge_no_cause_can_ac8(tmp_path: Path) -> None:
    """CAN-AC8: no cause found is a state with no candidate and no refusal."""
    got = analysis.judge_reply(analysis.NoCause(), root=tmp_path, workflow="wf", cluster=CLUSTER, member_runs=RUNS,
                               package_dir=_pkg(tmp_path), engine_source=None)
    assert got["state"] == "no_cause_found" and got["refusal"] is None and got["candidates"] == []
    for k in ("cause", "place", "remedy_class"):
        assert got[k] is None
    assert got["evidence"] == []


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
