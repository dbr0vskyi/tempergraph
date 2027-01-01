"""Cause analysis of a cluster (CAN): the parameter and the record store."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from tempergraph.improve import analysis, params
from tempergraph.improve.proposals import ProposalError


def test_cap_parameter_can_ac13() -> None:
    """CAN-AC13: `analysis_cap_usd` is a cap that holds no value, source CAN-B26; no built-in size remains."""
    p = params.PARAMS["analysis_cap_usd"]
    assert p.kind == "cap" and p.value is None
    assert "CAN-B26" in p.source
    assert "analysis.cap_usd" not in params.PARAMS
    with pytest.raises(KeyError):
        params.value("analysis_cap_usd")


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
    for k in ("cause", "place", "remedy_class", "evidence", "candidates", "confidence", "sub_causes"):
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
    assert got["sub_causes"] == []  # CAN-AC15: the body always holds the key


def _sub(share: object = 30, evidence: list[str] | None = None, **over: object) -> dict:
    d: dict = {"cause": "A second cause shows in some runs.", "place": "prompts/a.md", "remedy_class": "prompt",
               "share": share, "evidence": ["run:r1"] if evidence is None else evidence}
    d.update(over)
    return d


def test_sub_causes_are_read_and_recorded_can_ac15(tmp_path: Path) -> None:
    """CAN-AC15: sub-causes are read in order; a bad share or pairing reads as no analysis; none records `[]`."""
    two = [_sub(30, ["run:r1"]), _sub(20, ["run:r2", "run:r3"], cause="  Another\n cause. ", place="engine",
                                     remedy_class="engine")]
    got = _judge(tmp_path, sub_causes=two)
    assert got["state"] == "recorded" and got["refusal"] is None
    assert got["sub_causes"] == [
        {"cause": "A second cause shows in some runs.", "place": "prompts/a.md", "remedy_class": "prompt", "share": 30,
         "evidence": ["run:r1"]},
        {"cause": "Another cause.", "place": "engine", "remedy_class": "engine", "share": 20,
         "evidence": ["run:r2", "run:r3"]}]
    assert _judge(tmp_path)["sub_causes"] == []
    for bad in (_sub(0), _sub(101), _sub(0.4), _sub(100.5), _sub(float("nan")), _sub(float("inf")), _sub("28"),
                _sub(None), _sub(True), _sub(remedy_class=5), _sub(evidence="run:r1"), _sub(cause="")):
        assert analysis.read_reply(_text(_block(sub_causes=[bad]))) is None
    assert analysis.read_reply(_text(_block(sub_causes="x"))) is None
    four = _judge(tmp_path, sub_causes=[_sub(10)] * 4)
    assert four["state"] == "refused" and four["refusal"] == "sub_causes"
    # CAN-B33: a sub-cause left out counts toward the limit of three
    mixed = _judge(tmp_path, sub_causes=[_sub(10), _sub(10), _sub(10), _sub(remedy_class="bogus")])
    assert mixed["state"] == "refused" and mixed["refusal"] == "sub_causes"
    assert len(mixed["sub_causes_left_out"]) == 1
    three = _judge(tmp_path, sub_causes=[_sub(10), _sub(remedy_class="bogus"), _sub(remedy_class="bogus")])
    assert three["state"] == "recorded" and len(three["sub_causes"]) == 1 and len(three["sub_causes_left_out"]) == 2
    assert _judge(tmp_path, sub_causes=[_sub(10, ["file:prompts/a.md:3"])])["refusal"] == "uncited"
    assert _judge(tmp_path, sub_causes=[_sub(10, [])])["refusal"] == "uncited"
    got = _judge(tmp_path, sub_causes=[_sub(10, ["run:r1", "finding:other"])])
    assert got["refusal"] == "citation_missing" and got["missing"] == ["finding:other"]
    assert _judge(tmp_path, sub_causes=[_sub(10, place="../x.md")])["refusal"] == "outside_package"
    assert _judge(tmp_path, sub_causes=[_sub(10, cause="See ABC-123.")])["refusal"] == "literal"


def test_a_sub_cause_that_does_not_pair_is_left_out_and_named_can_ac15_can_ac16(tmp_path: Path) -> None:
    """CAN-AC15, CAN-AC16 (AC 1, AC 2, CAD-AC6): a sub-cause that reads and does not pair is left out and named by
    index, place class and remedy class; the kept ones stay in order; a left-out one takes part in no check."""
    kept_a, kept_b = _sub(30, ["run:r1"]), _sub(20, ["run:r2"], place="engine", remedy_class="engine")
    bogus = _sub(remedy_class="bogus", evidence=[])  # no `run:` id, and a file-less share: not checked at all
    unpaired_request = _sub(place="request", remedy_class="prompt", cause="See ABC-123.", evidence=["finding:nope"],
                            share=100)
    got = _judge(tmp_path, sub_causes=[kept_a, bogus, kept_b, ])
    assert got["state"] == "recorded" and got["refusal"] is None
    assert [s["place"] for s in got["sub_causes"]] == ["prompts/a.md", "engine"]
    assert got["sub_causes_left_out"] == [{"index": 2, "place_class": "path", "remedy_class": None}]
    got = _judge(tmp_path, sub_causes=[unpaired_request, _sub(place="environment", remedy_class="prompt"),
                                       _sub(remedy_class="engine")])
    assert got["state"] == "recorded" and got["refusal"] is None and got["sub_causes"] == []
    assert got["sub_causes_left_out"] == [
        {"index": 1, "place_class": "request", "remedy_class": "prompt"},
        {"index": 2, "place_class": "environment", "remedy_class": "prompt"},
        {"index": 3, "place_class": "path", "remedy_class": "engine"}]
    for key in ("cause", "evidence", "share"):
        assert all(key not in e for e in got["sub_causes_left_out"])
    assert _judge(tmp_path)["sub_causes_left_out"] == []
    none = analysis.judge_reply(analysis.NoCause(), root=tmp_path, workflow="wf", cluster=CLUSTER, member_runs=RUNS,
                                package_dir=_pkg(tmp_path), engine_source=None)
    assert none["sub_causes_left_out"] == []
    assert analysis._empty_body()["sub_causes_left_out"] == []
    # a refused body holds the field too
    refused = _judge(tmp_path, evidence=[], sub_causes=[bogus])
    assert refused["refusal"] == "uncited" and len(refused["sub_causes_left_out"]) == 1


def test_a_decimal_share_is_rounded_half_up_and_costs_no_second_session_can_ac15(tmp_path: Path) -> None:
    """CAN-AC15: a share written `28.0` or `12.5` carries the same meaning as 28 or 13 (CAN-B32, the rounding of
    CAN-B35); through `analyse` it is recorded after one session, where it used to cost a re-ask."""
    for written, whole in ((28.0, 28), (12.5, 13), (12.4, 12), (0.5, 1), (100.4, 100), (30, 30)):
        r = analysis.read_reply(_text(_block(sub_causes=[_sub(written)])))
        assert isinstance(r, analysis.Reply), written
        assert r.sub_causes[0]["share"] == whole and isinstance(r.sub_causes[0]["share"], int), written
    state, spec, cid = _world(tmp_path)
    ex = _ex(_reply(sub_causes=[_sub(28.0, ["run:r1"]), _sub(12.5, ["run:r2"])]), "never asked")
    rec = analysis.analyse(state, spec, cid, ex)
    assert rec["state"] == "recorded" and rec["refusal"] is None, rec
    assert [s["share"] for s in rec["sub_causes"]] == [28, 13]
    assert rec["spend"]["sessions"] == 1 and len(ex.calls) == 1
    # the rounded share is what CAN-B35 checks: 1 of 3 member runs is 33 percent, so 33.4 passes and 33.5 does not
    assert analysis.analyse(state, spec, cid, _ex(_reply(sub_causes=[_sub(33.4, ["run:r1"])])))["state"] == "recorded"
    over = analysis.analyse(state, spec, cid, _ex(_reply(sub_causes=[_sub(33.5, ["run:r1"])])))
    assert over["state"] == "refused" and over["refusal"] == "shares"


def _judge_many(tmp_path: Path, n_runs: int, **over: object) -> dict:
    runs = [f"r{i}" for i in range(1, n_runs + 1)]
    r = analysis.read_reply(_text(_block(**over)))
    assert isinstance(r, analysis.Reply)
    return analysis.judge_reply(r, root=tmp_path / "state", workflow="wf", cluster=CLUSTER, member_runs=runs,
                                package_dir=_pkg(tmp_path), engine_source=None)


def test_shares_are_checked_without_a_model_can_ac16(tmp_path: Path) -> None:
    """CAN-AC16: a share above the covered percentage (half up) or a sum above 101 is `shares`; the order holds."""
    cited = lambda k: [f"run:r{i}" for i in range(1, k + 1)]  # noqa: E731
    assert _judge_many(tmp_path, 40, sub_causes=[_sub(28, cited(11))])["refusal"] is None  # 27.5 rounds to 28
    assert _judge_many(tmp_path, 40, sub_causes=[_sub(29, cited(11))])["refusal"] == "shares"
    assert _judge_many(tmp_path, 38, sub_causes=[_sub(13, cited(5))])["refusal"] is None
    assert _judge_many(tmp_path, 38, sub_causes=[_sub(14, cited(5))])["refusal"] == "shares"
    full = cited(3)
    ok = _judge(tmp_path, sub_causes=[_sub(34, full), _sub(34, full), _sub(33, full)])
    assert ok["state"] == "recorded" and ok["refusal"] is None
    over = _judge(tmp_path, sub_causes=[_sub(34, full), _sub(34, full), _sub(34, full)])
    assert over["state"] == "refused" and over["refusal"] == "shares"
    both = _judge(tmp_path, sub_causes=[_sub(90, full)] * 4)
    assert both["refusal"] == "sub_causes"
    uncited_too = _judge(tmp_path, sub_causes=[_sub(100, ["file:prompts/a.md:3"])])
    assert uncited_too["refusal"] == "uncited"
    shares_first = _judge(tmp_path, sub_causes=[_sub(100, ["run:r1"], place="../x.md")])
    assert shares_first["refusal"] == "shares"


def test_the_empty_body_holds_no_sub_causes_can_ac15() -> None:
    assert analysis._empty_body()["sub_causes"] == []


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
    assert analysis.summary(got) == {"analysis_id": "ccc", "state": "recorded", "refusal": None, "reason": None}
    refused = dict(_rec("refused", "2026-01-05T00:00:00Z", "ddd", refusal="unparsed"), reason="keys")
    assert analysis.summary(refused) == {"analysis_id": "ddd", "state": "refused", "refusal": "unparsed",
                                         "reason": "keys"}
    assert analysis.summary(None) is None
    assert analysis.newest(tmp_path, "wf", "nope") is None
    assert analysis.newest(tmp_path, "other-wf", "c1") is None


# -- the read-only session (phase 3) ---------------------------------------------------------------------------------

from dataclasses import replace  # noqa: E402
from types import SimpleNamespace  # noqa: E402

from tempergraph.contracts import SessionResult, Usage  # noqa: E402
from tempergraph.executors.standins import answer, standin  # noqa: E402
from tempergraph.improve import proposals as prp  # noqa: E402

GOOD = {"cause": "The prompt never says to stop early.", "place": "prompts/a.md", "remedy_class": "prompt",
        "evidence": ["finding:fp1", "run:r1", "file:prompts/a.md:3"],
        "candidates": [{"files": ["prompts/a.md"], "change": "Add a stop rule.", "test": "Check the stop rule holds."}],
        "confidence": 0.8}


def _world(tmp_path: Path, side: str = "workflow") -> tuple[Path, SimpleNamespace, str]:
    """A state root with three runs whose findings share one cause, and a package folder."""
    state = tmp_path / "state"
    pkg = tmp_path / "pkg"
    (pkg / "prompts").mkdir(parents=True)
    (pkg / "evals").mkdir()
    (pkg / "prompts" / "a.md").write_text("\n".join(f"line {i}" for i in range(1, 41)), encoding="utf-8")
    (pkg / "evals" / "case.json").write_text("{}", encoding="utf-8")
    for i in (1, 2, 3):
        d = state / "runs" / "wf" / f"r{i}"
        d.mkdir(parents=True)
        f = {"fingerprint": f"fp{i}", "thread": f"wf/r{i}", "class": "fault", "side": side, "workflow": "wf",
             "unit": "draft", "cause": "planted_cause", "at": f"2026-01-0{i}T00:00:00Z"}
        (d / "findings.json").write_text(json.dumps({"findings": [f]}), encoding="utf-8")
    spec = SimpleNamespace(name="wf", version="1", package_root=pkg, default_executor="claude")
    return state, spec, prp.clusters(state, "wf")[0]["cluster_id"]


def _ex(*texts: object, **kw: object):  # type: ignore[no-untyped-def]
    steps = [answer(t, cost=0.01) if isinstance(t, str) else t for t in texts]
    return standin("claude", steps=steps, **kw)


def _reply(**over: object) -> str:
    return _text({**GOOD, **over})


def test_session_is_read_only_can_ac3(tmp_path: Path) -> None:  # AC 3
    """CAN-AC3: only read, search and list; a changed package is refused and put back; the copy is removed."""
    state, spec, cid = _world(tmp_path)
    pkg = spec.package_root
    before = prp.package_digest(pkg)
    ex = _ex(_reply())
    rec = analysis.analyse(state, spec, cid, ex)
    req = ex.calls[0].request
    assert rec["state"] == "recorded"
    assert set(req.tools) == {"read", "search", "list"} and req.enforce_tools
    assert req.workdir != pkg and req.session_dir is not None and req.session_dir in Path(req.workdir).parents
    assert not (Path(req.workdir) / "evals").exists()  # the copy is removed after the session
    assert req.session_dir is not None and (state / "improve" / "analyses" / "sessions") in req.session_dir.parents
    assert prp.package_digest(pkg) == before

    def rewrite(req_: object) -> SessionResult:
        (pkg / "prompts" / "a.md").write_text("changed", encoding="utf-8")
        (pkg / "new.md").write_text("new", encoding="utf-8")
        (pkg / "evals" / "case.json").write_text('{"x": 1}', encoding="utf-8")
        return answer(_reply())

    first = (pkg / "prompts" / "a.md").read_text(encoding="utf-8")
    rec = analysis.analyse(state, spec, cid, _ex(rewrite))
    assert rec["state"] == "refused" and rec["refusal"] == "changed_package"
    assert (pkg / "prompts" / "a.md").read_text(encoding="utf-8") == first
    assert not (pkg / "new.md").exists()
    assert prp.package_digest(pkg) == before
    assert (pkg / "evals" / "case.json").read_text(encoding="utf-8") == '{"x": 1}'  # outside the digest (CAN-B6)

    def boom(req_: object) -> SessionResult:
        (pkg / "prompts" / "a.md").write_text("changed again", encoding="utf-8")
        raise RuntimeError("session died")

    rec = analysis.analyse(state, spec, cid, _ex(boom))
    assert rec["refusal"] == "changed_package"
    assert (pkg / "prompts" / "a.md").read_text(encoding="utf-8") == first
    sessions = state / "improve" / "analyses" / "sessions"
    assert not any(p.name == "before" for p in sessions.rglob("*"))


def test_ask_again_and_failures_can_ac8(tmp_path: Path) -> None:
    """CAN-AC8: one re-ask on an unreadable reply; a session with no reply is not asked again."""
    state, spec, cid = _world(tmp_path)
    ex = _ex("no block here", _reply())
    rec = analysis.analyse(state, spec, cid, ex)
    assert rec["state"] == "recorded" and rec["spend"]["sessions"] == 2
    assert analysis.reask_suffix in ex.calls[1].request.prompt
    rec = analysis.analyse(state, spec, cid, _ex("no block", "still none"))
    assert rec["state"] == "refused" and rec["refusal"] == "unparsed"
    ex = _ex(SessionResult(ok=False, timed_out=True))
    rec = analysis.analyse(state, spec, cid, ex)
    assert rec["refusal"] == "session_failed" and rec["error_class"] == "timed_out" and len(ex.calls) == 1
    ex = _ex(_text({"no_cause_found": True}))
    rec = analysis.analyse(state, spec, cid, ex)
    assert rec["state"] == "no_cause_found" and rec["refusal"] is None and len(ex.calls) == 1


def test_refusal_order_and_one_reask_hold_can_ac8(tmp_path: Path) -> None:  # AC 5
    """CAN-AC8 (CAN-B14 to CAN-B16, CAN-B25, CAN-B27): one re-ask at most, spend holds it, no cause found is no
    refusal, a session with no reply is `session_failed`, and `read_reply` reads every unreadable case as None."""
    state, spec, cid = _world(tmp_path)
    ex = _ex("no block", "still none", _reply())
    rec = analysis.analyse(state, spec, cid, ex)
    assert rec["refusal"] == "unparsed" and rec["spend"]["sessions"] == 2 and len(ex.calls) == 2
    ex = _ex(_text({"no_cause_found": True}))
    rec = analysis.analyse(state, spec, cid, ex)
    assert rec["state"] == "no_cause_found" and rec["refusal"] is None and rec["spend"]["sessions"] == 1
    rec = analysis.analyse(state, spec, cid, _ex(SessionResult(ok=False, timed_out=True)))
    assert rec["refusal"] == "session_failed"
    for text in ("", "  ", "no block", f"{TICK}json\n[1]\n{TICK}\n", _text(_block(confidence=7)),
                 _text(_block(place="environment", remedy_class="tools")), _text({"x": 1})):
        assert analysis.read_reply(text) is None


def _cap(monkeypatch: pytest.MonkeyPatch, value: float) -> float:
    return value


def test_no_cap_given_means_no_limit_can_ac13(tmp_path: Path) -> None:
    """CAN-AC13: with no analysis cap given a session has no cost cap and a 7 USD session is not refused as spent."""
    state, spec, cid = _world(tmp_path)
    ex = _ex(answer("no block", cost=7.0), answer(_reply(), cost=0.1))
    rec = analysis.analyse(state, spec, cid, ex)
    assert [c.request.options.cost_cap_usd for c in ex.calls] == [None, None]
    assert rec["state"] == "recorded" and rec["spend"]["sessions"] == 2
    assert rec["spend"]["reported_cost_usd"] == pytest.approx(7.1)


def test_spend_and_cap_can_ac13(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """CAN-AC13: spend is on every record; each session gets what the earlier ones left of the cap."""
    state, spec, cid = _world(tmp_path)
    rec = analysis.analyse(state, spec, cid, _ex(answer(_reply(), cost=0.20)))
    assert rec["spend"]["sessions"] == 1
    assert rec["spend"]["reported_cost_usd"] == pytest.approx(0.20)
    assert "estimated_cost_usd" in rec["spend"]
    cap = _cap(monkeypatch, 1.0)
    ex = _ex(answer("no block", cost=0.60), answer(_reply(), cost=0.1))
    analysis.analyse(state, spec, cid, ex, cap_usd=cap)
    assert ex.calls[0].request.options.cost_cap_usd == pytest.approx(1.0)
    assert ex.calls[1].request.options.cost_cap_usd == pytest.approx(0.40)
    ex = _ex(answer("no block", cost=1.0), answer(_reply()))
    rec = analysis.analyse(state, spec, cid, ex, cap_usd=cap)
    assert rec["state"] == "refused" and rec["refusal"] == "session_failed" and rec["error_class"] == "cap_reached"
    assert len(ex.calls) == 1 and rec["spend"]["sessions"] == 1
    ended = SessionResult(ok=False, error_kind="cap_reached", usage=Usage(reported_cost_usd=0.5))
    rec = analysis.analyse(state, spec, cid, _ex(ended), cap_usd=cap)
    assert rec["error_class"] == "cap_reached" and rec["spend"]["reported_cost_usd"] == pytest.approx(0.5)
    cap = _cap(monkeypatch, 5.0)
    caps = replace(standin("claude").caps, session_options=frozenset({"effort"}))
    ex = standin("claude", steps=[answer("no block", cost=5.0), answer(_reply())])
    ex.caps = caps
    rec = analysis.analyse(state, spec, cid, ex, cap_usd=cap)
    assert ex.calls[0].request.options.cost_cap_usd is None
    assert len(ex.calls) == 1 and rec["error_class"] == "cap_reached"


def test_prompt_holds_the_cluster_can_ac4(tmp_path: Path) -> None:
    """CAN-AC4: the prompt names the member findings, runs, facts, citable ids and the unit's kept observations."""
    state, spec, cid = _world(tmp_path)
    for run, unit, note in (("r1", "draft", "the writer skipped the check"), ("r2", "other", "unrelated unit note")):
        d = state / "runs" / "wf" / run / "evidence" / "review"
        d.mkdir(parents=True)
        (d / "o.json").write_text(json.dumps({"session_key": f"{unit}.1.step", "observations": [
            {"check": "kept", "category": "habit", "turns": [2], "note": note}]}), encoding="utf-8")
    ex = _ex(_reply())
    rec = analysis.analyse(state, spec, cid, ex)
    p = ex.calls[0].request.prompt
    for needle in ("fp1", "fp2", "fp3", "r1", "r2", "r3", "planted_cause", "draft", "workflow", "finding:fp1", "run:r2",
                   "the writer skipped the check"):
        assert needle in p
    assert "unrelated unit note" not in p
    # CAN-AC4: the kept observation sits between the datamark lines, as a `^`-led data line.
    fenced = re.search(r"^<<(\w+)>>\n(.*?)\n<</\1>>$", p, re.S | re.M)
    assert fenced is not None
    assert "^run r1" in fenced.group(2) and "the writer skipped the check" in fenced.group(2)
    assert all(line.startswith("^") for line in fenced.group(2).splitlines())
    assert p.index("<<" + fenced.group(1) + ">>") < p.index("the writer skipped the check")
    assert rec["cluster_id"] == cid


def test_engine_side_can_ac10(tmp_path: Path) -> None:
    """CAN-AC10: an engine-side cluster reads the engine's source read-only and may name place `engine`."""
    state, spec, cid = _world(tmp_path, side="engine")
    src = tmp_path / "enginesrc"
    src.mkdir()
    (src / "m.py").write_text("a\nb\n", encoding="utf-8")
    before = prp.package_digest(src)
    eng = _reply(place="engine", remedy_class="engine", evidence=["finding:fp1", "file:m.py:2"],
                 candidates=[{"files": [], "change": "Stop early.", "test": "Check it stops."}])
    ex = _ex(eng)
    rec = analysis.analyse(state, spec, cid, ex, engine_source=src)
    assert rec["state"] == "recorded" and rec["place"] == "engine"
    assert ex.calls[0].request.read_roots == (src,)
    past = _reply(place="engine", remedy_class="engine", evidence=["file:m.py:3"],
                  candidates=[{"files": [], "change": "Stop early.", "test": "Check it stops."}])
    assert analysis.analyse(state, spec, cid, _ex(past), engine_source=src)["refusal"] == "citation_missing"
    assert prp.package_digest(src) == before
    wstate, wspec, wcid = _world(tmp_path / "w")
    ex = _ex(eng)
    rec = analysis.analyse(wstate, wspec, wcid, ex, engine_source=src)
    assert rec["refusal"] == "citation_missing" and ex.calls[0].request.read_roots == ()


def test_planted_cause_end_to_end_can_ac9(tmp_path: Path) -> None:
    """CAN-AC9, CAN-AC5, CAN-AC8: a scripted executor, no model; the planted file is named, a stranger's id is refused."""
    state, spec, cid = _world(tmp_path)
    rec = analysis.analyse(state, spec, cid, _ex(_reply()))
    assert rec["state"] == "recorded" and rec["place"] == "prompts/a.md"
    assert rec["candidates"][0]["files"] == ["prompts/a.md"]
    rec = analysis.analyse(state, spec, cid, _ex(_reply(evidence=["finding:otherfp"])))
    assert rec["state"] == "refused" and rec["refusal"] == "citation_missing" and rec["missing"] == ["finding:otherfp"]
    rec = analysis.analyse(state, spec, cid, _ex(_text({"no_cause_found": True})))
    assert rec["state"] == "no_cause_found"
    assert "tempergraph.json" not in {p.name for p in (tmp_path / "pkg").rglob("*")}


def test_refused_before_any_session_can_ac2(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """CAN-AC2: an unknown cluster, a missing package folder or a zero cap refuses before a session and writes nothing."""
    state, spec, cid = _world(tmp_path)

    def snap() -> list[str]:
        return sorted(str(p) for p in state.rglob("*"))

    seen = snap()
    ex = _ex(_reply())
    with pytest.raises(analysis.AnalysisRefused, match="no cluster 'nope'"):
        analysis.analyse(state, spec, "nope", ex)
    with pytest.raises(analysis.AnalysisRefused):
        analysis.analyse(state, SimpleNamespace(name="wf", version="1", package_root=None), cid, ex)
    inner = _ex(_reply())
    stranger = SimpleNamespace(name="nope", capabilities=inner.capabilities, run_step=inner.run_step)
    with pytest.raises(analysis.AnalysisRefused, match="unknown executor 'nope'"):
        analysis.analyse(state, spec, cid, stranger)
    assert not inner.calls
    with pytest.raises(analysis.AnalysisRefused, match="analysis_cap_usd is 0"):
        analysis.analyse(state, spec, cid, ex, cap_usd=0)
    assert not ex.calls and snap() == seen
    assert analysis.analyse(state, spec, cid, ex, cap_usd=5)["state"] == "recorded"


def test_twin_id_is_accepted_can_ac2(tmp_path: Path) -> None:
    """CAN-AC2: the twin of a listed cluster counts; the record keeps the id it was named by."""
    state, spec, cid = _world(tmp_path)
    d = state / "runs" / "wf" / "r4"
    d.mkdir(parents=True)
    f = {"fingerprint": "fp9", "thread": "wf/r4", "class": "fault", "side": "engine", "workflow": "wf",
         "unit": "draft", "cause": "planted_cause", "at": "2026-02-01T00:00:00Z"}
    (d / "findings.json").write_text(json.dumps({"findings": [f]}), encoding="utf-8")
    listed = prp.clusters(state, "wf")
    assert len(listed) == 1 and listed[0]["twin_of"]
    rec = analysis.analyse(state, spec, listed[0]["twin_of"], _ex(_reply()))
    assert rec["cluster_id"] == listed[0]["cluster_id"]


def test_every_criterion_has_a_test_and_the_spec_fits_can_ac1_ac14(tmp_path: Path) -> None:
    """CAN-AC1: AC 14 of the task: each CAN-AC1..13 is carried by a test of the two files; the spec fits its budget
    and names no workflow package."""
    import re

    from .conftest import ENGINE_ROOT, REPO_ROOT, workflow_names

    tests = ENGINE_ROOT / "tests"
    text = "".join((tests / n).read_text(encoding="utf-8") for n in ("test_cause_analysis.py", "test_cause_analysis_cli.py"))
    carried = {int(m) for m in re.findall(r"CAN-AC(\d+)|can_ac(\d+)", text, flags=0) for m in m if m}
    for n in range(1, 14):
        assert n in carried, f"CAN-AC{n} has no test"
    spec = REPO_ROOT / "plugins/tempergraph/docs/specs/cause-analysis.spec.md"
    body = spec.read_bytes()
    assert len(body.decode("utf-8").splitlines()) <= 400 and len(body) <= 30720
    low = body.decode("utf-8").lower()
    for name in workflow_names():
        assert name.lower() not in low, name
