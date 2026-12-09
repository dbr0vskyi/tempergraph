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


def case_doc(spec: Any, case_id: str) -> dict[str, Any]:
    p = cal.calibration_dir(spec.package_root, "review") / case_id / "case.json"
    return json.loads(p.read_text(encoding="utf-8"))


def propose(spec: Any, case_id: str, criterion: str, expected: str = "UNMET", reason: str = "Looks planted.",
            caller: dict[str, Any] | None = None) -> Any:
    return cal.write_label(spec, "review", case_id, criterion, expected, reason, "agent", person=False,
                           caller=caller or AGENT)


def test_proposal_leaves_everything_but_proposals_as_it_was(tmp_path: Path) -> None:  # AC 1, LPC-AC1, LPC-AC2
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


def test_a_later_proposal_replaces_an_earlier_one(tmp_path: Path, repo: Path) -> None:  # AC 1, LPC-AC2
    spec = pkg_spec(tmp_path, "a")
    code, text, ex = label_cli(spec, repo, "a", "c1", "UNMET", "first")
    assert code == 0 and "proposed label" in text
    code, _, _ = label_cli(spec, repo, "a", "c1", "MET", "second", "--caller-app", "other")
    assert code == 0 and ex.calls == []
    [p] = case_doc(spec, "a")["proposals"]
    assert (p["expected"], p["reason"], p["proposer"]["caller_app"]) == ("MET", "second", "other")
    [e] = json.loads(sheet_cli(spec, repo, "--json")[1])["entries"]  # the sheet shows the later one only
    assert (e["case"], e["criterion"], e["expected"], e["reason"]) == ("a", "c1", "MET", "second")
    assert label_cli(spec, repo, "a", "c2")[0] == 0
    entries = json.loads(sheet_cli(spec, repo, "--json")[1])["entries"]
    assert sorted(x["criterion"] for x in entries) == ["c1", "c2"]


def test_proposals_count_nowhere(tmp_path: Path, repo: Path) -> None:  # AC 1, LPC-AC3
    spec = pkg_spec(tmp_path, "ab")
    executor = standin("claude")
    for cid in "ab":
        for crit_id in IDS:
            assert label_cli(spec, repo, cid, crit_id, executor=executor)[0] == 0

    def gate_row() -> dict[str, Any]:
        code, text, _ = run_cli(spec, repo, ["evals", "bar", "demo", "--json"], executor=executor)
        assert code == 0
        return {g["gate"]: g for g in json.loads(text)["workflows"][0]["gates"]}["review"]

    row = gate_row()
    assert row["state"] == "unscored" and not (row["figures"] or {}).get("known_bad")
    assert all(case_doc(spec, c)["state"] == "candidate" for c in "ab")
    # a reviewed case whose proposal differs from the person's label is scored with the person's label
    make_case(spec, "r", True)
    assert label_cli(spec, repo, "r", "c1", "MET", "disagrees", executor=executor)[0] == 0
    assert executor.calls == []
    from .test_calibration import judge_ex

    code, text, _ = run_cli(spec, repo, ["evals", "score", "demo", "review", "--repeat", "1", "--variants", "none",
                                         "--json"], executor=judge_ex())
    assert code == 0, text
    figs = json.loads(text)["figures"]
    assert figs["labels_read"] == 3 and figs["known_bad"] == 3 and figs["labels_bulk_confirmed"] == 0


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


def test_classification_of_waiting_answered_and_stale(tmp_path: Path, repo: Path) -> None:  # AC 2, LPC-AC4
    spec = pkg_spec(tmp_path, "abcd")
    for cid, crit_id in (("a", "c1"), ("d", "c3")):  # a person's labels, written singly
        assert label_cli(spec, repo, cid, crit_id, "UNMET", "Seen.", "--reviewer", "dana", signals=PERSON)[0] == 0
    label_cli(spec, repo, "a", "c1")  # answered by a person's label that is not stale
    label_cli(spec, repo, "b", "c1")  # waiting
    label_cli(spec, repo, "b", "c2")  # made stale by a reworded criterion
    label_cli(spec, repo, "c", "c1")  # made stale by a changed fixture file
    (cal.calibration_dir(spec.package_root, "review") / "c" / "fixture" / "request.md").write_text("changed")
    spec2 = sheet_spec(tmp_path / "pkg", reword=("c2", "c3"))
    assert label_cli(spec2, repo, "d", "c3")[0] == 0  # its only person's label is stale, so it waits
    code, text, _ = sheet_cli(spec2, repo, "--json")
    assert code == 0
    doc = json.loads(text)
    pair = lambda x: (x["case"], x["criterion"])  # noqa: E731
    assert sorted(pair(x) for x in doc["entries"]) == [("b", "c1"), ("d", "c3")]
    assert sorted(pair(x) for x in doc["stale"]) == [("b", "c2"), ("c", "c1")]
    assert ("a", "c1") not in [pair(x) for x in doc["entries"] + doc["stale"]]  # answered: on no list


def test_a_persons_label_written_after_a_rewording_or_a_fixture_change_answers_the_proposal(
        tmp_path: Path, repo: Path) -> None:  # LPC-AC4, LPC-B4, LPC-B12
    spec = pkg_spec(tmp_path, "ab")
    label_cli(spec, repo, "a", "c1")  # proposed before the criterion was reworded
    label_cli(spec, repo, "b", "c2")  # proposed before the fixture changed
    label_cli(spec, repo, "b", "c3")  # stays waiting-then-stale: no person's label for it
    digest = sheet_digest(spec, repo)
    (cal.calibration_dir(spec.package_root, "review") / "b" / "fixture" / "request.md").write_text("changed")
    spec2 = sheet_spec(tmp_path / "pkg", reword=("c1",))
    # a person labels after the rewording (a:c1) and after the fixture change (b:c2)
    assert label_cli(spec2, repo, "a", "c1", "UNMET", "Seen.", "--reviewer", "dana", signals=PERSON)[0] == 0
    assert label_cli(spec2, repo, "b", "c2", "UNMET", "Seen.", "--reviewer", "dana", signals=PERSON)[0] == 0
    code, text, _ = sheet_cli(spec2, repo, "--json")
    assert code == 0
    doc = json.loads(text)
    pair = lambda x: (x["case"], x["criterion"])  # noqa: E731
    assert [pair(x) for x in doc["entries"]] == []
    assert [pair(x) for x in doc["stale"]] == [("b", "c3")]  # answered ones are on neither list
    code, text, _ = confirm_cli(spec2, repo, digest)  # and the confirmation names them answered, not made stale
    assert code == 2 and "a:c1 answered" in text and "b:c2 answered" in text and "made stale" in text


def test_sheet_orders_judged_first_and_digest_follows_entries(tmp_path: Path, repo: Path) -> None:  # AC 2, LPC-AC5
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


def test_sheet_lists_a_judged_criterion_of_any_severity_before_a_checked_one(tmp_path: Path, repo: Path) -> None:
    # AC 2, LPC-AC5, LPC-B5: c1 is verified by a check, c2 is judged and is no blocker
    spec = sheet_spec(tmp_path / "pkg", check=("c1",))
    u = spec.units["review"]
    crits = tuple(dataclasses.replace(c, severity="major") if c.id == "c2" else c for c in u.gate.criteria)
    spec = dataclasses.replace(spec, units={**spec.units, "review": dataclasses.replace(
        u, gate=dataclasses.replace(u.gate, criteria=crits))})
    make_case(spec, "a", True, label=False)
    for crit_id in ("c1", "c2"):
        propose(spec, "a", crit_id)
    doc = json.loads(sheet_cli(spec, repo, "--json")[1])
    assert [(e["case"], e["criterion"]) for e in doc["entries"]] == [("a", "c2"), ("a", "c1")]


def test_text_sheet_shows_the_proposers_kind_host_and_app(tmp_path: Path, repo: Path) -> None:  # LPC-AC5, LPC-B5
    spec = pkg_spec(tmp_path, "a")
    assert label_cli(spec, repo, "a", "c1", "UNMET", "Seen.", "--caller", "agent", "--caller-app", "triage-bot",
                     signals=({}, False))[0] == 0
    [entry] = json.loads(sheet_cli(spec, repo, "--json")[1])["entries"]
    assert (entry["proposer"]["kind"], entry["proposer"]["host"], entry["proposer"]["caller_app"]) == (
        "agent", "messages-api-app", "triage-bot")
    line = next(x for x in sheet_cli(spec, repo)[1].splitlines() if x.startswith("a c1"))
    assert "agent" in line and "messages-api-app" in line and "triage-bot" in line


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


# -- the confirmation in bulk and the figures (phase 3) -----------------------------------------------------------

PERSON = ({}, True)
AGENT_SIGNALS = ({"CLAUDECODE": "1"}, False)


def run_cli(spec: Any, repo: Path, argv: list[str], signals: Any = PERSON, executor: Any = None) -> tuple[int, str, Any]:
    ex = executor or standin("claude")
    reg = Registry()
    reg.register(ex)
    out, err = io.StringIO(), io.StringIO()
    code = main(argv, catalog=Catalog(specs={"demo": spec}), registry=reg, cwd=repo, out=out, err=err,
                signals=signals)
    return code, out.getvalue() + err.getvalue(), ex


def label_cli(spec: Any, repo: Path, case: str, criterion: str, expected: str = "UNMET", reason: str = "Looks planted.",
              *extra: str, signals: Any = AGENT_SIGNALS, executor: Any = None) -> tuple[int, str, Any]:
    """`evals label` of a case of the `review` gate; by default run by an agent, so it proposes."""
    return run_cli(spec, repo, ["evals", "label", f"demo/review/{case}", "--criterion", criterion, "--expected",
                                expected, "--reason", reason, *extra], signals, executor)


def sheet_digest(spec: Any, repo: Path) -> str:
    return str(json.loads(sheet_cli(spec, repo, "--json")[1])["digest"])


def confirm_cli(spec: Any, repo: Path, digest: str, *extra: str, signals: Any = PERSON) -> tuple[int, str, Any]:
    return run_cli(spec, repo, ["evals", "confirm", "demo", "review", "--digest", digest, *extra], signals)


def propose_all(spec: Any, cases: str = "ab", crits: tuple[str, ...] = IDS) -> None:
    for cid in cases:
        for crit_id in crits:
            propose(spec, cid, crit_id, "UNMET" if cid == "a" else "MET")


def pkg_spec(root: Path, cases: str = "ab", **kw: Any) -> Any:
    spec = sheet_spec(root / "pkg", **kw)
    for cid in cases:
        make_case(spec, cid, cid == "a", label=False)
    return spec


def test_confirmation_makes_no_case_tune_and_no_second_review(tmp_path: Path, repo: Path) -> None:  # LPC-AC7, JCL-AC4
    spec = pkg_spec(tmp_path, "abc")
    root = spec.package_root
    cal.mark_tune(root, "review", ["c"], "someone")
    propose_all(spec, "abc")
    before = {c.case_id: c.split for c in cal.cases(root, "review")}
    code, _, ex = confirm_cli(spec, repo, sheet_digest(spec, repo))
    assert code == 0 and ex.calls == []
    after = cal.cases(root, "review")
    assert {c.case_id: c.split for c in after} == before == {"a": "holdout", "b": "holdout", "c": "tune"}
    assert all(c.state == "reviewed" and c.second_review is None for c in after)
    assert [c.case_id for c in after if "tuned" in c.doc] == ["c"]
    assert cal.figures({"gate": "review", "results": []}, spec)["review_agreement"] is None
    # a case read through an authoring edit becomes tune as before
    cal.read_for_edit(root, "review", "author")
    assert {c.split for c in cal.cases(root, "review")} == {"tune"}


def test_one_confirmation_makes_both_cases_reviewed(tmp_path: Path, repo: Path) -> None:  # AC 3, LPC-AC8, JCL-AC14
    spec = pkg_spec(tmp_path, "abz")
    propose_all(spec, "ab")
    propose(spec, "z", "c1")
    propose(spec, "z", "c2")  # no proposal for c3
    code, text, ex = confirm_cli(spec, repo, sheet_digest(spec, repo))
    assert code == 0 and ex.calls == []
    assert "z" in text and "c3" in text  # the criteria it still lacks a label for
    ok, skipped = cal.usable(spec, "review")
    assert sorted(u.case.case_id for u in ok) == ["a", "b"]
    assert [(s["case"], s["why"]) for s in skipped] == [("z", "candidate")]
    for cid in "ab":
        doc = case_doc(spec, cid)
        assert doc["state"] == "reviewed" and len(doc["labels"]) == 3
        for lab in doc["labels"]:
            assert lab["by_person"] is True and lab["confirmed"] == "bulk" and lab["reviewer"]
            assert lab["prepared_by"]["agent"] == "claude" and isinstance(lab["caller"], dict)
            for dropped in ("host_session", "trace_id", "call_id"):
                assert dropped not in lab["caller"]
            for kept in ("decided_by", "relay", "person_turn_at"):  # FBK-AC8
                assert kept in lab["caller"]
    assert case_doc(spec, "z")["state"] == "candidate"
    assert json.loads(sheet_cli(spec, repo, "--json")[1])["entries"] == []


def test_case_and_except_pick_the_set(tmp_path: Path, repo: Path) -> None:  # LPC-AC9
    spec = pkg_spec(tmp_path, "ab")
    propose_all(spec, "ab")

    def waiting() -> set[tuple[str, str]]:
        return {(e["case"], e["criterion"]) for e in json.loads(sheet_cli(spec, repo, "--json")[1])["entries"]}

    def written() -> set[tuple[str, str]]:
        return {(c.case_id, x["criterion_id"]) for c in cal.cases(spec.package_root, "review") for x in c.labels}

    everything = waiting()
    assert len(everything) == 6
    assert confirm_cli(spec, repo, sheet_digest(spec, repo), "--case", "a:c1")[0] == 0
    assert written() == {("a", "c1")} and waiting() == everything - {("a", "c1")}
    assert confirm_cli(spec, repo, sheet_digest(spec, repo), "--case", "a")[0] == 0
    assert written() == {("a", "c1"), ("a", "c2"), ("a", "c3")}
    assert confirm_cli(spec, repo, sheet_digest(spec, repo), "--except", "b:c1")[0] == 0
    assert written() == everything - {("b", "c1")} and waiting() == {("b", "c1")}
    # a label a person wrote singly after the print is kept as written and unmarked
    d = sheet_digest(spec, repo)
    cal.write_label(spec, "review", "b", "c1", "UNMET", "Mine.", "dana", person=True)
    assert confirm_cli(spec, repo, d)[0] == 2
    assert waiting() == set()
    [lab] = [x for x in case_doc(spec, "b")["labels"] if x["criterion_id"] == "c1"]
    assert lab["expected"] == "UNMET" and lab["reason"] == "Mine." and "confirmed" not in lab


def test_a_digest_that_is_not_the_current_sheet_is_refused(tmp_path: Path, repo: Path) -> None:  # AC 4, LPC-AC10
    def setup(name: str) -> tuple[Any, str]:
        spec = pkg_spec(tmp_path / name, "ab")
        propose(spec, "a", "c1", "UNMET")
        propose(spec, "a", "c2", "UNMET")
        propose(spec, "b", "c1", "MET")
        return spec, sheet_digest(spec, repo)

    def refused(spec: Any, d: str, *words: str) -> None:
        before = tree_hash(spec.package_root)
        code, text, ex = confirm_cli(spec, repo, d)
        assert code == 2 and ex.calls == [] and tree_hash(spec.package_root) == before, text
        for w in words:
            assert w in text, text

    spec, d = setup("added")
    propose(spec, "a", "c3")
    refused(spec, d, "a:c3", "added")
    spec, d = setup("changed")
    propose(spec, "a", "c1", reason="A new reason.")
    refused(spec, d, "a:c1", "changed")
    spec, d = setup("stale")
    refused(sheet_spec(tmp_path / "stale" / "pkg", reword=("c2",)), d, "a:c2", "stale")
    spec, d = setup("answered")
    cal.write_label(spec, "review", "a", "c1", "UNMET", "Mine.", "dana", person=True)
    refused(spec, d, "a:c1", "answered")
    spec, d = setup("removed")
    path = cal.calibration_dir(spec.package_root, "review") / "b" / "case.json"
    held = json.loads(path.read_text())
    held["proposals"] = []
    path.write_text(json.dumps(held))
    refused(spec, d, "b:c1", "removed")
    spec, _ = setup("unknown")
    refused(spec, "0" * 16, "no sheet of that digest was printed")
    spec, d = setup("twice")
    assert confirm_cli(spec, repo, d)[0] == 0
    refused(spec, d, "a:c1", "answered")


def test_a_caller_that_is_no_person_and_names_that_match_nothing_are_refused(
        tmp_path: Path, repo: Path) -> None:  # LPC-AC11
    spec = pkg_spec(tmp_path, "ab")
    propose(spec, "a", "c1")
    propose(spec, "a", "c2")
    d = sheet_digest(spec, repo)
    before = tree_hash(spec.package_root)
    code, text, ex = confirm_cli(spec, repo, d, signals=AGENT_SIGNALS)
    assert code == 2 and tree_hash(spec.package_root) == before and ex.calls == []
    for extra, name in ((("--except", "a:c3"), "a:c3"), (("--case", "zz"), "zz"), (("--case", "a:c3"), "a:c3"),
                        (("--case", "b"), "b"), (("--case", "a:c1", "--except", "a:c1"), "a:c1")):
        code, text, _ = confirm_cli(spec, repo, d, *extra)
        assert code == 2 and name in text and tree_hash(spec.package_root) == before, (extra, text)
    # a case whose proposals are all stale
    reworded = sheet_spec(tmp_path / "pkg", reword=("c1", "c2"))
    code, text, _ = confirm_cli(reworded, repo, sheet_digest(reworded, repo), "--case", "a")
    assert code == 2 and tree_hash(spec.package_root) == before
    # a sheet with no entry
    empty = pkg_spec(tmp_path / "e", "a")
    before = tree_hash(empty.package_root)
    code, _, _ = confirm_cli(empty, repo, sheet_digest(empty, repo))
    assert code == 2 and tree_hash(empty.package_root) == before


CHILD = """
import sys
from pathlib import Path
from tempergraph.catalog import Catalog
from tempergraph.cli.main import main
from tempergraph.executors.registry import Registry
from tempergraph.executors.standins import standin
from tests.test_label_proposals import sheet_spec

mode, pkg, repo, digest, *extra = sys.argv[1:]
spec = sheet_spec(Path(pkg))
reg = Registry()
reg.register(standin("claude"))
signals = ({}, True) if mode == "direct" else None
sys.exit(main(["evals", "confirm", "demo", "review", "--digest", digest, *extra],
              catalog=Catalog(specs={"demo": spec}), registry=reg, cwd=Path(repo), signals=signals))
"""


def child_confirm(mode: str, spec: Any, repo: Path, digest: str, home: Path, *extra: str) -> Any:
    import os
    import subprocess
    import sys

    env = {k: v for k, v in os.environ.items() if not k.startswith(("CLAUDE", "TEMPERGRAPH"))}
    env["TEMPERGRAPH_HOME"] = str(home)
    if mode != "direct":
        env.update(CLAUDE_CODE_CHILD_SESSION="1", CLAUDE_CODE_SESSION_ID="sess-1")
    engine = Path(__file__).resolve().parents[1]
    return subprocess.run([sys.executable, "-c", CHILD, mode, str(spec.package_root), str(repo), digest, *extra],
                          cwd=engine, env=env, capture_output=True, text=True, check=False)


def write_journal(home: Path, *turns: dict[str, Any]) -> None:
    """The host session's journal, written by the producer the hook uses (`append`), not by hand."""
    from tempergraph.observe.supervision_cost import append

    append(home, "claude-code", "sess-1", [{"entry": "person_turn", **t} for t in turns])


def sheet_record(repo: Path, digest: str) -> Path:
    from tempergraph.store.layout import state_root_path

    return state_root_path(repo) / "evals" / "sheets" / "demo" / "review" / f"{digest}.json"


def turn_after_print(repo: Path, digest: str) -> str:
    """A turn time one hour after the sheet of `digest` was last printed."""
    from datetime import datetime, timedelta

    at = datetime.fromisoformat(json.loads(sheet_record(repo, digest).read_text(encoding="utf-8"))["at"])
    return (at + timedelta(hours=1)).isoformat()


def print_sheet_at(repo: Path, digest: str, at: str) -> None:
    """Make the record of the sheet say it was last printed at `at` (a repeated print writes the record again)."""
    p = sheet_record(repo, digest)
    rec = json.loads(p.read_text(encoding="utf-8"))
    rec["at"] = at
    p.write_text(json.dumps(rec), encoding="utf-8")


CHILD_LABEL = """
import sys
from pathlib import Path
from tempergraph.catalog import Catalog
from tempergraph.cli.main import main
from tempergraph.executors.registry import Registry
from tempergraph.executors.standins import standin
from tests.test_label_proposals import sheet_spec

mode, pkg, repo, *argv = sys.argv[1:]
spec = sheet_spec(Path(pkg))
reg = Registry()
reg.register(standin("claude"))
signals = ({}, True) if mode == "direct" else None
sys.exit(main(["evals", "label", "demo/review/a", "--criterion", "c1", "--expected", "UNMET",
               "--reason", "Looks planted.", *argv],
              catalog=Catalog(specs={"demo": spec}), registry=reg, cwd=Path(repo), signals=signals))
"""


def child_label(mode: str, spec: Any, repo: Path, home: Path, *extra: str) -> Any:
    import os
    import subprocess
    import sys

    env = {k: v for k, v in os.environ.items() if not k.startswith(("CLAUDE", "TEMPERGRAPH"))}
    env["TEMPERGRAPH_HOME"] = str(home)
    if mode != "direct":
        env.update(CLAUDE_CODE_CHILD_SESSION="1", CLAUDE_CODE_SESSION_ID="sess-1")
    engine = Path(__file__).resolve().parents[1]
    return subprocess.run([sys.executable, "-c", CHILD_LABEL, mode, str(spec.package_root), str(repo), *extra],
                          cwd=engine, env=env, capture_output=True, text=True, check=False)


def minutes_ago(minutes: int) -> str:
    from datetime import UTC, datetime, timedelta

    return (datetime.now(UTC) - timedelta(minutes=minutes)).isoformat()


def test_a_relayed_label_needs_the_level_of_a_confirmation(tmp_path: Path, repo: Path) -> None:  # LPC-AC13, PRV-AC8, AC 1
    at = minutes_ago(2)
    case_file = lambda s: cal.calibration_dir(s.package_root, "review") / "a" / "case.json"  # noqa: E731
    # a turn that names `evals label`: the person's label is written
    spec = pkg_spec(tmp_path / "named", "a")
    write_journal(tmp_path / "h-named", {"at": at, "names": ["evals label"]})
    done = child_label("agent", spec, repo, tmp_path / "h-named", "--relayed")
    assert done.returncode == 0, done.stderr + done.stdout
    doc = case_doc(spec, "a")
    assert [(x["criterion_id"], x["by_person"]) for x in doc["labels"]] == [("c1", True)] and "proposals" not in doc
    # a turn about something else, or `evals` and `label` as two names of the old rule: refused, nothing written
    for name, names in (("else", ["proceed"]), ("none", []), ("old-pair", ["evals", "label"])):
        spec = pkg_spec(tmp_path / name, "a")
        write_journal(tmp_path / f"h-{name}", {"at": at, "names": names})
        before = case_file(spec).read_bytes()
        done = child_label("agent", spec, repo, tmp_path / f"h-{name}", "--relayed")
        text = done.stderr + done.stdout
        assert done.returncode == 2 and case_file(spec).read_bytes() == before, text
        assert "no label was written" in text and "evals label" in text and "last message" not in text, text
    # no turn: a proposed label, no label
    spec = pkg_spec(tmp_path / "noturn", "a")
    done = child_label("agent", spec, repo, tmp_path / "h-noturn", "--relayed")
    assert done.returncode == 0, done.stderr + done.stdout
    doc = case_doc(spec, "a")
    assert not doc.get("labels") and [p["criterion_id"] for p in doc["proposals"]] == ["c1"]
    # a turn that names `evals label` before the relay window (PRV-B27): no turn counts, a proposed label
    spec = pkg_spec(tmp_path / "stale", "a")
    write_journal(tmp_path / "h-stale", {"at": minutes_ago(30), "names": ["evals label"]})
    done = child_label("agent", spec, repo, tmp_path / "h-stale", "--relayed")
    assert done.returncode == 0, done.stderr + done.stdout
    doc = case_doc(spec, "a")
    assert not doc.get("labels") and [p["criterion_id"] for p in doc["proposals"]] == ["c1"]
    # the old turn and a later turn about something else: the later one counts and names nothing
    spec = pkg_spec(tmp_path / "stale-else", "a")
    write_journal(tmp_path / "h-stale-else", {"at": minutes_ago(30), "names": ["evals label"]},
                  {"at": at, "names": []})
    before = case_file(spec).read_bytes()
    done = child_label("agent", spec, repo, tmp_path / "h-stale-else", "--relayed")
    assert done.returncode == 2 and case_file(spec).read_bytes() == before, done.stderr + done.stdout
    # no `--relayed`: an agent's call proposes, as before, whatever the journal holds
    spec = pkg_spec(tmp_path / "plain", "a")
    write_journal(tmp_path / "h-plain", {"at": at, "names": ["evals label"]})
    done = child_label("agent", spec, repo, tmp_path / "h-plain")
    doc = case_doc(spec, "a")
    assert done.returncode == 0 and not doc.get("labels") and len(doc["proposals"]) == 1


def test_a_relayed_confirmation_counts_the_turns_after_the_last_print(
        tmp_path: Path, repo: Path) -> None:  # LPC-AC14, PRV-AC10, LPC-B17
    spec = pkg_spec(tmp_path, "ab")
    propose_all(spec, "ab")
    digest = sheet_digest(spec, repo)
    before = tree_hash(spec.package_root)
    turn = "2026-12-01T10:05:00+00:00"
    home = tmp_path / "home"
    write_journal(home, {"at": turn, "names": ["evals confirm"]})
    # the turn came before the print
    print_sheet_at(repo, digest, "2026-12-01T10:10:00+00:00")
    done = child_confirm("agent", spec, repo, digest, home, "--relayed")
    assert done.returncode == 2 and tree_hash(spec.package_root) == before, done.stderr + done.stdout
    assert "evals confirm" in done.stderr + done.stdout and "last message" not in done.stderr + done.stdout
    # the turn came before a repeated print, though after the first
    print_sheet_at(repo, digest, "2026-12-01T10:00:00+00:00")
    print_sheet_at(repo, digest, "2026-12-01T10:07:00+00:00")
    done = child_confirm("agent", spec, repo, digest, home, "--relayed")
    assert done.returncode == 2 and tree_hash(spec.package_root) == before, done.stderr + done.stdout
    # the turn came after the last print
    print_sheet_at(repo, digest, "2026-12-01T10:04:00+00:00")
    done = child_confirm("agent", spec, repo, digest, home, "--relayed")
    assert done.returncode == 0, done.stderr + done.stdout
    for cid in "ab":
        assert {lab["caller"]["relay"] for lab in case_doc(spec, cid)["labels"]} == {"turn_named"}


def test_a_relayed_confirmation_needs_the_level_and_records_it(
        tmp_path: Path, repo: Path) -> None:  # LPC-AC12, LPC-B13, AC 2, AC 3
    runs = {
        "direct": (None, "direct"),
        "turn_named": (["evals confirm"], "turn_named"),
    }
    for mode, (names, level) in runs.items():
        spec = pkg_spec(tmp_path / mode, "ab")
        propose_all(spec, "ab")
        home = tmp_path / f"home-{mode}"
        digest = sheet_digest(spec, repo)
        at = turn_after_print(repo, digest)  # a turn counts only after the sheet was printed
        write_journal(home, *(({"at": at, "names": names},) if names is not None else ()))
        done = child_confirm(mode, spec, repo, digest, home, *(("--relayed",) if mode != "direct" else ()))
        assert done.returncode == 0, done.stderr + done.stdout
        for cid in "ab":
            labels = case_doc(spec, cid)["labels"]
            assert len(labels) == 3
            for lab in labels:
                assert lab["caller"]["relay"] == level and lab["caller"]["decided_by"] == "person"
                for dropped in ("host_session", "trace_id", "call_id"):
                    assert dropped not in lab["caller"]
                assert lab["caller"]["person_turn_at"] == at if names is not None else lab["caller"]["person_turn_at"] is None  # FBK-AC8
    # turn_only: a turn that names nothing, or `confirm` alone; and claimed: no journal
    for name, names in (("none", []), ("alone", ["confirm"]), ("old-pair", ["confirm", "evals"]), ("claimed", None)):
        spec = pkg_spec(tmp_path / f"only-{name}", "ab")
        propose_all(spec, "ab")
        home = tmp_path / f"home-{name}"
        d = sheet_digest(spec, repo)
        if names is not None:
            write_journal(home, {"at": turn_after_print(repo, d), "names": names})
        before = tree_hash(spec.package_root)
        for digest in (d, "0" * 16):
            done = child_confirm("turn_only", spec, repo, digest, home, "--relayed")
            text = done.stderr + done.stdout
            assert done.returncode == 2 and tree_hash(spec.package_root) == before, text
            assert "no label was written" in text and "evals confirm" in text, text


def test_a_persons_confirmation_stores_its_level_and_an_agent_without_relay_is_refused(
        tmp_path: Path, repo: Path) -> None:  # LPC-AC8, LPC-AC11
    spec = pkg_spec(tmp_path, "ab")
    propose_all(spec, "ab")
    d = sheet_digest(spec, repo)
    before = tree_hash(spec.package_root)
    code, text, _ = confirm_cli(spec, repo, d, signals=AGENT_SIGNALS)
    assert code == 2 and "only a person confirms proposed labels; nothing was written" in text
    assert tree_hash(spec.package_root) == before
    assert confirm_cli(spec, repo, d)[0] == 0
    for cid in "ab":
        for lab in case_doc(spec, cid)["labels"]:
            assert lab["caller"]["decided_by"] == "person" and lab["caller"]["relay"] == "direct"
            for dropped in ("host_session", "trace_id", "call_id"):
                assert dropped not in lab["caller"]
            assert "person_turn_at" in lab["caller"] and lab["caller"]["person_turn_at"] is None  # FBK-AC8


def test_a_relayed_label_records_how_it_was_decided(tmp_path: Path, repo: Path) -> None:  # FBK-AC8, AC 3
    at = minutes_ago(2)
    spec = pkg_spec(tmp_path, "a")
    write_journal(tmp_path / "h", {"at": at, "names": ["evals label"]})
    done = child_label("agent", spec, repo, tmp_path / "h", "--relayed")
    assert done.returncode == 0, done.stderr + done.stdout
    [lab] = case_doc(spec, "a")["labels"]
    assert lab["caller"]["decided_by"] == "person" and lab["caller"]["relay"] == "turn_named"
    assert lab["caller"]["person_turn_at"] == at
    for dropped in ("host_session", "trace_id", "call_id"):
        assert dropped not in lab["caller"]


def test_a_label_without_the_decided_fields_is_read_as_before(tmp_path: Path, repo: Path) -> None:  # FBK-AC9
    spec = pkg_spec(tmp_path, "ab")
    propose_all(spec, "ab")
    assert confirm_cli(spec, repo, sheet_digest(spec, repo))[0] == 0
    # a case whose labels hold none of the three fields, and one whose labels hold only two
    for cid, keep in (("a", ()), ("b", ("decided_by", "relay"))):
        p = cal.calibration_dir(spec.package_root, "review") / cid / "case.json"
        doc = json.loads(p.read_text(encoding="utf-8"))
        for lab in doc["labels"]:
            lab["caller"] = {k: v for k, v in lab["caller"].items() if k in keep}
        p.write_text(json.dumps(doc), encoding="utf-8")
    ok, skipped = cal.usable(spec, "review")
    assert sorted(u.case.case_id for u in ok) == ["a", "b"] and not skipped
    for cid in "ab":
        assert len(cal.load_case(cal.calibration_dir(spec.package_root, "review") / cid, "review").labels) == 3
    figs = cal.figures({"gate": "review", "results": []}, spec)
    assert figs["labels_read"] == 6 and figs["labels_bulk_confirmed"] == 6


def test_score_and_bar_show_the_label_counts(tmp_path: Path, repo: Path) -> None:  # AC 5, JCL-AC15
    from .test_calibration import judge_ex

    spec = pkg_spec(tmp_path, "")
    for i in range(3):
        make_case(spec, f"bad-{i}", True, label=False)
        make_case(spec, f"good-{i}", False, label=False)
    make_case(spec, "open", True, label=False)
    cal.write_label(spec, "review", "open", "c1", "UNMET", "Mine.", "dana", person=True)  # a case no score reads
    for cid in [f"bad-{i}" for i in range(3)] + [f"good-{i}" for i in range(3)]:
        for crit_id in IDS:
            propose(spec, cid, crit_id, "UNMET" if cid.startswith("bad") else "MET")
    assert confirm_cli(spec, repo, sheet_digest(spec, repo))[0] == 0
    cal.write_label(spec, "review", "bad-0", "c1", "UNMET", "Rewritten.", "dana", person=True)  # singly
    code, text, _ = run_cli(spec, repo, ["evals", "score", "demo", "review", "--repeat", "1", "--variants", "none",
                                         "--json"], executor=judge_ex())
    assert code == 0, text
    figs = json.loads(text)["figures"]
    assert figs["labels_read"] == 18 and figs["labels_bulk_confirmed"] == 17
    code, text, _ = run_cli(spec, repo, ["evals", "bar", "demo", "--json"])
    gate = {g["gate"]: g for g in json.loads(text)["workflows"][0]["gates"]}["review"]
    assert gate["figures"]["labels_read"] == 18 and gate["figures"]["labels_bulk_confirmed"] == 17
    plain = run_cli(spec, repo, ["evals", "bar", "demo"])[1]
    assert "labels read 18" in plain and "17 bulk-confirmed" in plain
    code, text, _ = run_cli(spec, repo, ["evals", "score", "demo", "review", "--repeat", "1", "--variants", "none"],
                            executor=judge_ex())
    assert "labels read 18" in text and "17 bulk-confirmed" in text
    # a stale label counts in neither
    rec = cal.scores(spec.package_root, "review")[-1]
    fig = cal.figures(rec, sheet_spec(tmp_path / "pkg", reword=("c3",)))
    assert fig["labels_read"] == 12 and fig["labels_bulk_confirmed"] == 11
