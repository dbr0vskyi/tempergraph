"""Proposed labels (LPC): a caller that is no person proposes; the proposal counts nowhere."""

from __future__ import annotations

import dataclasses
import io
import json
from pathlib import Path
from typing import Any

from tempergraph.catalog import Catalog
from tempergraph.cli.main import main
from tempergraph.executors.registry import Registry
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


# -- the review sheet (phase 2) ---------------------------------------------------------------------------------

def sheet_spec(root: Path, reword: tuple[str, ...] = (), check: tuple[str, ...] = ()) -> Any:
    """spec_at with the criteria in `reword` reworded and the criteria in `check` verified by a check."""
    spec = spec_at(root)
    u = spec.units["review"]
    crits = tuple(
        dataclasses.replace(c, text=c.text + " (reworded)" if c.id in reword else c.text,
                            verified_by="check" if c.id in check else None)  # type: ignore[arg-type]
        for c in u.gate.criteria)
    gate = dataclasses.replace(u.gate, criteria=crits)
    return dataclasses.replace(spec, units={**spec.units, "review": dataclasses.replace(u, gate=gate)})


def tree_hash(root: Path) -> dict[str, bytes]:
    return {str(p.relative_to(root)): p.read_bytes() for p in sorted(root.rglob("*")) if p.is_file()}


def sheet_cli(spec: Any, repo: Path, *extra: str) -> tuple[int, str, Any]:
    ex = standin("claude")
    reg = Registry()
    reg.register(ex)
    out = io.StringIO()
    code = main(["evals", "sheet", "demo", "review", *extra], catalog=Catalog(specs={"demo": spec}), registry=reg,
                cwd=repo, out=out, err=io.StringIO(), signals=({}, True))
    return code, out.getvalue(), ex


def test_classification_of_waiting_answered_and_stale(tmp_path: Path) -> None:  # LPC-AC4
    from tempergraph.improve import label_proposals as lp

    spec = sheet_spec(tmp_path / "pkg")
    for cid in "abcd":
        make_case(spec, cid, True, label=False)
    cal.write_label(spec, "review", "a", "c1", "UNMET", "Seen.", "dana", person=True)
    cal.write_label(spec, "review", "d", "c3", "UNMET", "Seen.", "dana", person=True)
    propose(spec, "a", "c1")  # answered by a person's label that is not stale
    propose(spec, "b", "c1")  # waiting
    propose(spec, "b", "c2")  # made stale by a reworded criterion
    propose(spec, "c", "c1")  # made stale by a changed fixture file
    (cal.calibration_dir(spec.package_root, "review") / "c" / "fixture" / "request.md").write_text("changed")
    spec2 = sheet_spec(tmp_path / "pkg", reword=("c2", "c3"))
    propose(spec2, "d", "c3")  # its only person's label is stale, so it waits
    got = lp.classify(spec2, "review")
    pair = lambda x: (x["case"], x["criterion"])  # noqa: E731
    assert sorted(pair(x) for x in got.entries) == [("b", "c1"), ("d", "c3")]
    assert sorted(pair(x) for x in got.stale) == [("b", "c2"), ("c", "c1")]
    assert [pair(x) for x in got.answered] == [("a", "c1")]


def test_sheet_orders_judged_first_and_digest_follows_entries(tmp_path: Path, repo: Path) -> None:  # LPC-AC5
    spec = sheet_spec(tmp_path / "pkg", check=("c3",))
    for cid in "ab":
        make_case(spec, cid, True, label=False)
    for case_id, crit_id in (("a", "c3"), ("a", "c1"), ("b", "c3"), ("b", "c2")):
        propose(spec, case_id, crit_id)
    code, text, _ = sheet_cli(spec, repo, "--json")
    doc = json.loads(text)
    assert code == 0
    assert [(e["case"], e["criterion"]) for e in doc["entries"]] == [
        ("a", "c1"), ("b", "c2"), ("a", "c3"), ("b", "c3")]
    for key in ("case", "criterion", "expected", "reason", "proposer"):
        assert all(key in e for e in doc["entries"])
    _, again, _ = sheet_cli(spec, repo, "--json")
    assert json.loads(again)["digest"] == doc["digest"]
    plain = sheet_cli(spec, repo)[1]
    assert doc["digest"] in plain and all(e["reason"] in plain for e in doc["entries"])
    assert plain.index("a c1") < plain.index("b c2") < plain.index("a c3") < plain.index("b c3")
    seen = {doc["digest"]}
    propose(spec, "a", "c2")  # added
    seen.add(json.loads(sheet_cli(spec, repo, "--json")[1])["digest"])
    propose(spec, "a", "c2", reason="Another reason.")  # replaced
    seen.add(json.loads(sheet_cli(spec, repo, "--json")[1])["digest"])
    path = cal.calibration_dir(spec.package_root, "review") / "b" / "case.json"
    held = json.loads(path.read_text())
    held["proposals"] = [p for p in held["proposals"] if p["criterion_id"] != "c2"]  # removed
    path.write_text(json.dumps(held))
    seen.add(json.loads(sheet_cli(spec, repo, "--json")[1])["digest"])
    assert len(seen) == 4
    # reworded criterion text: entries move to the stale list and the digest changes
    reworded = sheet_spec(tmp_path / "pkg", reword=("c1",), check=("c3",))
    after = json.loads(sheet_cli(reworded, repo, "--json")[1])
    assert [(e["case"], e["criterion"]) for e in after["stale"]] == [("a", "c1")]
    assert all(e["criterion"] != "c1" for e in after["entries"]) and after["digest"] != doc["digest"]


def test_sheet_with_no_proposal_prints_a_digest_and_no_entry(tmp_path: Path, repo: Path) -> None:  # LPC-AC5
    spec = sheet_spec(tmp_path / "pkg")
    make_case(spec, "a", True, label=False)
    code, text, _ = sheet_cli(spec, repo, "--json")
    doc = json.loads(text)
    assert code == 0 and doc["entries"] == [] and doc["stale"] == [] and doc["digest"]
    assert doc["digest"] in sheet_cli(spec, repo)[1]


def test_sheet_writes_nothing_into_the_package_and_ends_with_the_fixed_line(
        tmp_path: Path, repo: Path) -> None:  # LPC-AC6
    from tempergraph.improve import label_proposals as lp

    spec = sheet_spec(tmp_path / "pkg")
    make_case(spec, "a", True, label=False)
    propose(spec, "a", "c1", reason="Secret reason text.")
    before = tree_hash(tmp_path / "pkg")
    code, text, ex = sheet_cli(spec, repo, "--json")
    assert code == 0 and tree_hash(tmp_path / "pkg") == before and ex.calls == []
    doc = json.loads(text)
    assert list(doc)[-1] == "line" and doc["line"] == lp.FIXED_LINE
    plain = sheet_cli(spec, repo)[1]
    assert plain.rstrip("\n").splitlines()[-1] == lp.FIXED_LINE
    record = repo / ".tempergraph" / "evals" / "sheets" / spec.name / "review" / f"{doc['digest']}.json"
    held = json.loads(record.read_text())
    assert [(p["case"], p["criterion"]) for p in held["entries"]] == [("a", "c1")] and held["entries"][0]["hash"]
    assert "Secret reason text." not in record.read_text()
    empty = sheet_spec(tmp_path / "pkg2")
    make_case(empty, "a", True, label=False)
    assert sheet_cli(empty, repo)[1].rstrip("\n").splitlines()[-1] == lp.FIXED_LINE
