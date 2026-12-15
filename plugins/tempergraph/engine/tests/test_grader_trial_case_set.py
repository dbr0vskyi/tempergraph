"""A grader trial scores the cases the package held before the patch, lists the ones the patch left
unscorable and records the digest of its case set (PCI-B9 to PCI-B12, PCI-AC10 to PCI-AC13)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from tempergraph.catalog import Catalog
from tempergraph.executors.standins import standin
from tempergraph.improve import calibration as cal
from tempergraph.improve import proposals as prp
from tempergraph.improve import trials as trl
from tempergraph.improve.codehost import MemoryCodeHost
from tempergraph.package.loader import load
from tempergraph.store.layout import state_root_path

from .test_cli import cli
from .test_proposal_case_isolation import GATE, case_path, judge_says_met
from .test_proposals import CLUSTER, RULE, drafted, fake_runner, patch
from .test_proposals import cases as producer_cases
from .test_proposals import pkg as pkg  # noqa: PLC0414  (a fixture, re-exported for pytest)

BRIEF = "judges/draft.md"
STANCE = "# Stance\n\nVerify harder.\n\n# Brief\n\nRead notes.md.\n"
MARK = "MARKER-LINE"


def outcome_doc(pkg: Path) -> dict[str, Any]:
    return json.loads((pkg / "outcome.json").read_text())


def draft_criteria(doc: dict[str, Any]) -> list[dict[str, Any]]:
    return doc["intermediate"]["draft"]["criteria"]  # type: ignore[no-any-return]


def add_third_criterion(pkg: Path) -> None:
    """A third criterion of the draft gate, so that no patch leaves arm B with no label at all (uncommitted)."""
    doc = outcome_doc(pkg)
    extra = json.loads(json.dumps(draft_criteria(doc)[1]))
    extra.update(id="rn-extra", text="Every entry names its author")
    draft_criteria(doc).append(extra)
    (pkg / "outcome.json").write_text(json.dumps(doc, indent=2))


def outcome_edit(pkg: Path, *, reword: bool = False, rename: bool = False) -> str:
    doc = outcome_doc(pkg)
    for c in draft_criteria(doc):
        if reword and c["id"] == "rn-faithful":
            c["text"] = "Every entry states what its merged change did, in the change's own words"
        if rename and c["id"] == "rn-sections":
            c["id"] = "rn-headings"
    return json.dumps(doc, indent=2)


def digest_of(pkg: Path, criterion: str) -> str:
    crit = [c for c in cal.gate_spec(load(pkg), GATE)[0].criteria if c.id == criterion][0]
    return cal.criterion_digest(crit)


def put_case(pkg: Path, case_id: str, criterion: str, expected: str = "MET", state: str = "reviewed") -> None:
    path = pkg / case_path(case_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    label = {"criterion_id": criterion, "expected": expected, "criterion_digest": digest_of(pkg, criterion)}
    path.write_text(json.dumps({"schema_version": 1, "case_id": case_id, "gate": GATE, "state": state,
                                "labels": [label]}, indent=2) + "\n")


def seed(pkg: Path) -> None:
    add_third_criterion(pkg)
    put_case(pkg, "c-faith", "rn-faithful")
    put_case(pkg, "c-sect", "rn-sections")
    put_case(pkg, "c-extra", "rn-extra")
    put_case(pkg, "c-cand", "rn-extra", state="candidate")


def run_grader(repo: Path, pkg: Path, edits: dict[str, str | None]) -> dict[str, Any]:
    root, spec = state_root_path(repo), load(pkg)
    rec = prp.record(root, spec, CLUSTER, patch(pkg, edits), author="person", rule=RULE)
    assert rec["state"] == "drafted", rec
    return trl.trial_grader(root, spec, rec["proposal_id"], None, gate=GATE)


def pair_ids(out: dict[str, Any]) -> list[str]:
    return [p["case"] for p in out["pairs"]]


def test_pci_ac10_cases_a_patch_left_unscorable_are_listed_and_the_rest_are_paired(
        repo: Path, pkg: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # AC 1, PCI-AC10 (PCI-B9, PCI-B4)
    seed(pkg)
    judge_says_met(monkeypatch)
    base = run_grader(repo, pkg, {BRIEF: STANCE})
    assert "unscorable" not in base and pair_ids(base) == ["c-extra", "c-faith", "c-sect"]
    for reword, rename, listed, pairs in [
            (True, False, [{"case": "c-faith", "why": "labels_stale"}], ["c-extra", "c-sect"]),
            (False, True, [{"case": "c-sect", "why": "invalid"}], ["c-extra", "c-faith"]),
            (True, True, [{"case": "c-faith", "why": "labels_stale"}, {"case": "c-sect", "why": "invalid"}],
             ["c-extra"])]:
        out = run_grader(repo, pkg, {"outcome.json": outcome_edit(pkg, reword=reword, rename=rename), BRIEF: STANCE})
        assert out["unscorable"] == {"count": len(listed), "cases": listed}
        assert pair_ids(out) == pairs  # the cases both arms score; the candidate case is in no pair and not listed


def put_two_label_case(pkg: Path, case_id: str) -> None:
    """A reviewed case labelled on two criteria of the draft gate: rn-faithful MET, rn-sections UNMET."""
    put_case(pkg, case_id, "rn-faithful")
    path = pkg / case_path(case_id)
    doc = json.loads(path.read_text())
    doc["labels"].append({"criterion_id": "rn-sections", "expected": "UNMET",
                          "criterion_digest": digest_of(pkg, "rn-sections")})
    path.write_text(json.dumps(doc, indent=2) + "\n")


def test_pci_ac16_improve_trial_lists_a_two_label_case_a_patch_left_on_fewer_labels(
        repo: Path, pkg: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # AC 1, PCI-AC16 (PCI-B14, PCI-B10): through `improve trial` and `--json`, a two-label case whose patch rewords
    # one criterion, renames one or rewords both is listed whole and paired in no figure; a patch that keeps both
    # labels pairs it with one figure over the same two labels
    from tempergraph.cli import improve as cli_improve

    seed(pkg)
    put_two_label_case(pkg, "c-two")
    judge_says_met(monkeypatch)
    monkeypatch.setattr(cli_improve, "_host", lambda: MemoryCodeHost())
    root, spec = state_root_path(repo), load(pkg)
    catalog = Catalog(specs={spec.name: spec})
    both = json.loads(outcome_edit(pkg, reword=True))
    for c in draft_criteria(both):
        if c["id"] == "rn-sections":
            c["text"] = c["text"] + " (reworded)"

    def drafted_grader(edits: dict[str, str | None]) -> str:
        rec = prp.record(root, spec, CLUSTER, patch(pkg, edits), author="person", rule=RULE)
        assert rec["state"] == "drafted", rec
        return str(rec["proposal_id"])

    for edit, why in [(outcome_edit(pkg, reword=True), "labels_stale"), (outcome_edit(pkg, rename=True), "invalid"),
                      (json.dumps(both, indent=2), "labels_stale")]:
        edits = {"outcome.json": edit, BRIEF: STANCE}
        code, text, err = cli(repo, standin("claude"), "improve", "trial", drafted_grader(edits), catalog=catalog)
        assert code == 0, err
        assert f"c-two ({why})" in text
        code, doc, err = cli(repo, standin("claude"), "improve", "trial", drafted_grader(edits), "--json",
                             catalog=catalog)
        assert code == 0, err
        listed = {c["case"]: c["why"] for c in doc["unscorable"]["cases"]}
        assert listed["c-two"] == why and doc["unscorable"]["count"] == len(listed)
        assert "c-two" not in pair_ids(doc) and "c-extra" in pair_ids(doc)
        assert [list(c) for c in doc["unscorable"]["cases"]] == [["case", "why"]] * len(listed)

    code, doc, err = cli(repo, standin("claude"), "improve", "trial", drafted_grader({BRIEF: STANCE}), "--json",
                         catalog=catalog)
    assert code == 0, err
    two = [p for p in doc["pairs"] if p["case"] == "c-two"][0]
    assert "unscorable" not in doc and two["a"] == two["b"] == 0.5


def test_pci_ac16_a_label_stale_before_the_patch_and_restored_by_it_leaves_both_figures_over_the_current_labels(
        repo: Path, pkg: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # AC 1, PCI-AC16 (PCI-B14): arm A holds rn-sections only (its other label is stale), arm B holds both labels
    seed(pkg)
    original = (pkg / "outcome.json").read_text()
    put_two_label_case(pkg, "c-two")  # both labels are current here; rn-faithful is relabelled UNMET below
    path = pkg / case_path("c-two")
    doc = json.loads(path.read_text())
    doc["labels"] = [{**lab, "expected": "UNMET" if lab["criterion_id"] == "rn-faithful" else "MET"}
                     for lab in doc["labels"]]
    path.write_text(json.dumps(doc, indent=2) + "\n")
    (pkg / "outcome.json").write_text(outcome_edit(pkg, reword=True))  # rn-faithful's label is now stale
    assert [u.labels for u in cal.usable(load(pkg), GATE)[0] if u.case.case_id == "c-two"] == [{"rn-sections": "MET"}]
    judge_says_met(monkeypatch)
    out = run_grader(repo, pkg, {"outcome.json": original, BRIEF: STANCE})
    two = [p for p in out["pairs"] if p["case"] == "c-two"][0]
    assert two["a"] == two["b"] == 1.0  # over rn-sections alone: the stale label, UNMET, scores in neither figure
    assert "c-two" not in [c["case"] for c in out.get("unscorable", {}).get("cases", [])]


def test_pci_ac17_a_case_with_a_renamed_label_and_a_reworded_one_is_listed_once_as_invalid(
        repo: Path, pkg: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # AC 4, PCI-AC17 (PCI-B15): the patch renames rn-sections and rewords rn-faithful
    seed(pkg)
    put_two_label_case(pkg, "c-two")
    judge_says_met(monkeypatch)
    out = run_grader(repo, pkg, {"outcome.json": outcome_edit(pkg, reword=True, rename=True), BRIEF: STANCE})
    assert [c for c in out["unscorable"]["cases"] if c["case"] == "c-two"] == [{"case": "c-two", "why": "invalid"}]
    assert "c-two" not in pair_ids(out)


def test_pci_ac17_every_case_arm_b_does_not_score_is_listed_once_with_a_reason_of_the_set(
        repo: Path, pkg: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # AC 4, PCI-AC17 (PCI-B15)
    seed(pkg)
    put_two_label_case(pkg, "c-two")
    put_case(pkg, "c-zok", "rn-extra")
    judge_says_met(monkeypatch)
    real = cal.usable
    live = pkg.resolve()

    def usable(spec: Any, gate: str) -> Any:
        ok, skipped = real(spec, gate)
        if spec.package_root.resolve() == live:
            return ok, skipped
        reasons = {"c-extra": {"case": "c-extra", "why": "no-such-reason"},
                   "c-faith": {"case": "c-faith", "why": "candidate"},
                   "c-sect": {"case": "c-sect", "why": "fixture_changed"}}
        kept = []
        for u in ok:
            if u.case.case_id in reasons:
                skipped.append(reasons[u.case.case_id])
            else:
                if u.case.case_id == "c-two":
                    u.labels = {"rn-sections": u.labels["rn-sections"]}
                kept.append(u)
        return kept, skipped

    monkeypatch.setattr(cal, "usable", usable)
    out = run_grader(repo, pkg, {BRIEF: STANCE})
    assert out["unscorable"] == {"count": 4, "cases": [
        {"case": "c-extra", "why": "other"}, {"case": "c-faith", "why": "candidate"},
        {"case": "c-sect", "why": "fixture_changed"}, {"case": "c-two", "why": "labels_stale"}]}
    assert pair_ids(out) == ["c-zok"]


def test_pci_ac12_a_listed_case_is_counted_nowhere(
        repo: Path, pkg: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # AC 1, PCI-AC12 (PCI-B11)
    def judged_by_brief(spec: Any, gate: str, ex: Any, **_kw: Any) -> dict[str, Any]:
        marked = MARK in (spec.package_root / BRIEF).read_text()  # the marked arm judges as labelled, the other not
        flip = {"MET": "UNMET", "UNMET": "MET"}
        rows = [{"case": u.case.case_id, "statuses": {c: (e if marked else flip[e]) for c, e in u.labels.items()}}
                for u in cal.usable(spec, gate)[0]]
        return {"results": rows, "usage": {"cost_usd": 0.0}}

    monkeypatch.setattr(cal, "score", judged_by_brief)
    add_third_criterion(pkg)
    for i in range(8):
        put_case(pkg, f"e{i}", "rn-extra")
    for i in range(2):
        put_case(pkg, f"f{i}", "rn-faithful")
    marked = STANCE + MARK + "\n"
    out = run_grader(repo, pkg, {"outcome.json": outcome_edit(pkg, reword=True), BRIEF: marked})
    assert out["decision"] == "not_comparable" and out["reason"] == "unscorable_cases"
    assert out["counts"] == {"wins": 8, "losses": 0, "ties": 0, "in_sample": 0}
    assert out["unscorable"]["count"] == 2

    for i in range(8, 10):  # 3 lost cases against 7 won pairs: too few pairs once the lost ones are not counted
        put_case(pkg, f"e{i}", "rn-extra")
    for i in range(2, 3):
        put_case(pkg, f"f{i}", "rn-faithful")
    for i in range(7, 10):
        (pkg / case_path(f"e{i}")).unlink()
    out = run_grader(repo, pkg, {"outcome.json": outcome_edit(pkg, reword=True), BRIEF: marked})
    assert out["unscorable"]["count"] == 3
    assert out["decision"] == "not_comparable" and out["reason"] == "unscorable_cases"
    assert out["counts"]["wins"] == 7


def test_ac_4_a_trial_that_loses_no_case_has_the_record_it_had(
        repo: Path, pkg: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # AC 4 (PCI-B1, PCI-B4)
    seed(pkg)
    judge_says_met(monkeypatch)
    out = run_grader(repo, pkg, {BRIEF: STANCE})
    assert "unscorable" not in out and out["kind"] == "trial" and out["noise_floor"] == "unknown"
    assert set(out) == {"schema_version", "kind", "trial_id", "proposal_id", "workflow", "target_metric", "at",
                        "noise_floor", "pairs", "guards", "spend", "counts", "warnings", "need", "decision",
                        "reason", "case_set_digest"}
    assert pair_ids(out) == ["c-extra", "c-faith", "c-sect"]


def test_ac_4_a_producer_trial_is_as_before_and_an_arm_with_no_case_is_refused(
        repo: Path, pkg: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # AC 4 (PCI-B1)
    producer_cases(pkg, 3)
    root, spec, rec = drafted(repo, pkg)
    out = trl.trial(root, spec, rec["proposal_id"], fake_runner({"A": [0] * 3, "B": [1] * 3}))
    assert "unscorable" not in out and out["case_set_digest"] and out["kind"] == "trial"

    seed(pkg)
    before = len(trl.all_trials(root))
    # the patch renames both ids the cases label and rewords the third: arm B holds no case it can score
    doc = outcome_doc(pkg)
    for c in draft_criteria(doc):
        c["id"] = {"rn-sections": "s-1", "rn-faithful": "s-2", "rn-extra": "s-3"}[c["id"]]
    def score(spec: Any, gate: str, ex: Any, **_kw: Any) -> dict[str, Any]:  # as `score`: no usable case is refused
        us = cal.usable(spec, gate)[0]
        if not us:
            raise cal.CalibrationError(f"{gate} has no reviewed calibration case to score")
        return {"results": [{"case": u.case.case_id, "statuses": {c: "MET" for c in u.labels}} for u in us],
                "usage": {"cost_usd": 0.0}}

    monkeypatch.setattr(cal, "score", score)
    rec2 = prp.record(root, load(pkg), CLUSTER, patch(pkg, {"outcome.json": json.dumps(doc, indent=2)}),
                      author="person", rule=RULE)
    assert rec2["state"] == "drafted"
    with pytest.raises(trl.TrialRefused):
        trl.trial_grader(root, load(pkg), rec2["proposal_id"], None, gate=GATE)
    assert len(trl.all_trials(root)) == before


def recorded_digest(monkeypatch: pytest.MonkeyPatch) -> None:
    """The scoring call is replaced by one that records the digest of the cases it scores, as `score` does."""
    def score(spec: Any, gate: str, ex: Any, **_kw: Any) -> dict[str, Any]:
        us = cal.usable(spec, gate)[0]
        return {"results": [{"case": u.case.case_id, "statuses": {c: "MET" for c in u.labels}} for u in us],
                "usage": {"cost_usd": 0.0}, "case_set_digest": cal.case_set_digest(us)}

    monkeypatch.setattr(cal, "score", score)


def test_pci_ac13_the_record_holds_the_digest_of_the_cases_before_the_patch(
        repo: Path, pkg: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # AC 2, PCI-AC13 (PCI-B12)
    seed(pkg)
    recorded_digest(monkeypatch)
    want = cal.case_set_digest(cal.usable(load(pkg), GATE)[0])
    first = run_grader(repo, pkg, {BRIEF: STANCE})
    relabelled = (pkg / case_path("c-extra")).read_text().replace('"MET"', '"UNMET"')
    second = run_grader(repo, pkg, {"outcome.json": outcome_edit(pkg, reword=True), case_path("c-extra"): relabelled})
    assert first["case_set_digest"] == second["case_set_digest"] == want  # a patch of `evals/` changes nothing

    (pkg / case_path("c-extra")).write_text(relabelled)
    third = run_grader(repo, pkg, {BRIEF: STANCE})
    assert third["case_set_digest"] == cal.case_set_digest(cal.usable(load(pkg), GATE)[0]) != want
    put_case(pkg, "c-cand", "rn-extra", state="reviewed")
    assert cal.case_set_digest(cal.usable(load(pkg), GATE)[0]) != third["case_set_digest"]  # a candidate was in none


def test_pci_ac11_improve_trial_shows_the_listing_and_json_holds_the_record(
        repo: Path, pkg: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # PCI-AC11 (PCI-B10)
    from tempergraph.cli import improve as cli_improve

    seed(pkg)
    judge_says_met(monkeypatch)
    monkeypatch.setattr(cli_improve, "_host", lambda: MemoryCodeHost())
    root, spec = state_root_path(repo), load(pkg)
    catalog = Catalog(specs={spec.name: spec})

    def drafted_grader(edits: dict[str, str | None]) -> str:
        rec = prp.record(root, spec, CLUSTER, patch(pkg, edits), author="person", rule=RULE)
        assert rec["state"] == "drafted", rec
        return str(rec["proposal_id"])

    both = {"outcome.json": outcome_edit(pkg, reword=True, rename=True), BRIEF: STANCE}
    code, text, err = cli(repo, standin("claude"), "improve", "trial", drafted_grader(both), catalog=catalog)
    assert code == 0, err
    assert "2 unscorable" in text and "c-faith (labels_stale)" in text and "c-sect (invalid)" in text
    code, doc, err = cli(repo, standin("claude"), "improve", "trial", drafted_grader(both), "--json", catalog=catalog)
    assert code == 0, err
    assert doc["unscorable"]["count"] == 2
    assert {c["case"]: c["why"] for c in doc["unscorable"]["cases"]} == {"c-faith": "labels_stale",
                                                                          "c-sect": "invalid"}
    code, text, err = cli(repo, standin("claude"), "improve", "trial", drafted_grader({BRIEF: STANCE}),
                          catalog=catalog)
    assert code == 0, err
    assert "unscorable" not in text and "c-faith" not in text
