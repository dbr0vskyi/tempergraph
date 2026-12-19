"""The number of cases a grader trial listed stands beside its verdict where the verdict is read, in reason words
only (PCI-B10, PCI-B16, PCI-B17; PCI-AC11, PCI-AC18, PCI-AC19)."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

from tempergraph.catalog import Catalog
from tempergraph.executors.standins import standin
from tempergraph.improve import loop_report
from tempergraph.improve import proposals as prp
from tempergraph.improve import trials as trl
from tempergraph.improve.codehost import MemoryCodeHost
from tempergraph.package.loader import load
from tempergraph.store.layout import state_root_path

from .test_cli import cli
from .test_grader_trial_case_set import BRIEF, STANCE, outcome_edit, put_two_label_case, seed
from .test_proposal_case_isolation import judge_says_met
from .test_proposals import CLUSTER, RULE, patch
from .test_proposals import pkg as pkg  # noqa: PLC0414  (a fixture, re-exported for pytest)

MARK = "SECRET-FIXTURE-TEXT"


def trial_doc(trial_id: str, cases: list[dict[str, str]] | None, *, decision: str = "shown_better",
              count: int | None = None) -> dict[str, Any]:
    doc: dict[str, Any] = {
        "schema_version": 1, "kind": "trial", "trial_id": trial_id, "proposal_id": "p-1", "workflow": "wf",
        "target_metric": "judge", "at": datetime.now(UTC).isoformat(), "noise_floor": "unknown", "pairs": [],
        "guards": [], "spend": {"total": 0.0, "A": 0.0, "B": 0.0},
        "counts": {"wins": 5, "losses": 0, "ties": 0, "in_sample": 0}, "warnings": [], "decision": decision,
        "reason": ""}
    if cases is not None:
        doc["unscorable"] = {"count": len(cases) if count is None else count, "cases": cases}
    return doc


def test_pci_ac18_the_texts_state_the_counts_and_reason_words_and_no_case(
        tmp_path: Path) -> None:
    # AC 2, PCI-AC18 (PCI-B16)
    root = tmp_path / "state"
    cases = [{"case": f"case-{MARK}-1", "why": "labels_stale", "label": MARK, "fixture": MARK},
             {"case": f"case-{MARK}-2", "why": "invalid"}]
    trial = trial_doc("t-1", cases)
    prp.save(root, {"proposal_id": "p-1", "workflow": "wf", "rule": "r", "classes": [], "side": "workflow",
                    "author": "loop", "cluster_id": "c-1",
                    "cluster": {"issues": ["https://github.com/o/r/issues/5"], "cause": "x", "unit": "u", "runs": 1}})
    host = MemoryCodeHost()
    trl.comment_result(root, trial, host, autonomy="file")
    texts = {"result": trl.result_text(trial), "body": prp.report_body(prp.load_proposal(root, "p-1"), trial),
             "comment": host.comments[0]["body"]}
    for name, t in texts.items():
        assert "Unscorable cases: 2 (invalid 1, labels_stale 1)." in t, name
        assert MARK not in t and "case-" not in t, name
    assert texts["result"].index("Pairs:") < texts["result"].index("Unscorable")
    assert texts["body"].index("Pairs:") < texts["body"].index("Unscorable")

    for plain in (trial_doc("t-2", None), trial_doc("t-3", [], count=0)):  # a trial that lists none: as before
        assert "Unscorable" not in trl.result_text(plain)
        assert "Unscorable" not in prp.report_body(prp.load_proposal(root, "p-1"), plain)


def test_pci_ac19_the_loop_report_gives_listed_cases_of_shown_better_trials(tmp_path: Path) -> None:
    # AC 1, PCI-AC19 (PCI-B17): `not_comparable` trials are counted apart from `shown_better`, with their cases
    root = tmp_path / "state"
    case = {"case": "c", "why": "invalid"}
    for tid, decision, cases in [("t-1", "shown_better", [case, case]), ("t-2", "shown_better", [case]),
                                 ("t-3", "not_shown", [case] * 4), ("t-4", "shown_better", None),
                                 ("t-6", "not_comparable", [case] * 2), ("t-7", "not_comparable", [case])]:
        trl.save(root, trial_doc(tid, cases, decision=decision))
    fig = loop_report.workflow_figures(root, "wf", None)["funnel"]
    assert fig["shown_better"] == 3 and fig["shown_better_unscorable"] == 3  # a stored record still counts here
    assert fig["not_comparable"] == 2 and fig["not_comparable_unscorable"] == 3
    doc = loop_report.report(root, ["wf"], None)
    assert doc["workflows"][0]["funnel"]["not_comparable_unscorable"] == 3
    text = loop_report.text(doc)
    assert "shown better 3 (3 cases unscorable)" in text
    assert "not comparable 2 (3 cases unscorable)" in text

    empty = tmp_path / "other"
    trl.save(empty, trial_doc("t-5", None))
    fig = loop_report.workflow_figures(empty, "wf", None)["funnel"]
    assert fig["shown_better_unscorable"] == 0 and fig["not_comparable"] == 0 == fig["not_comparable_unscorable"]


def test_pci_ac11_the_cli_shows_the_listing_of_a_two_label_case(
        repo: Path, pkg: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # AC 2, PCI-AC11 (PCI-B10)
    from tempergraph.cli import improve as cli_improve

    seed(pkg)
    put_two_label_case(pkg, "c-two")
    judge_says_met(monkeypatch)
    monkeypatch.setattr(cli_improve, "_host", lambda: MemoryCodeHost())
    root, spec = state_root_path(repo), load(pkg)
    catalog = Catalog(specs={spec.name: spec})

    def drafted_grader(edits: dict[str, str | None]) -> str:
        rec = prp.record(root, spec, CLUSTER, patch(pkg, edits), author="person", rule=RULE)
        assert rec["state"] == "drafted", rec
        return str(rec["proposal_id"])

    edit = {"outcome.json": outcome_edit(pkg, reword=True), BRIEF: STANCE}
    code, text, err = cli(repo, standin("claude"), "improve", "trial", drafted_grader(edit), catalog=catalog)
    assert code == 0, err
    assert "unscorable" in text and "c-two (labels_stale)" in text
    code, doc, err = cli(repo, standin("claude"), "improve", "trial", drafted_grader(edit), "--json", catalog=catalog)
    assert code == 0, err
    assert {c["case"]: c["why"] for c in doc["unscorable"]["cases"]}["c-two"] == "labels_stale"
    code, shown, err = cli(repo, standin("claude"), "improve", "show", doc["trial_id"], catalog=catalog)
    assert code == 0, err
    assert json.dumps(shown).count("c-two") >= 1 and shown["unscorable"]["count"] == doc["unscorable"]["count"]
    code, text, err = cli(repo, standin("claude"), "improve", "trial", drafted_grader({BRIEF: STANCE}),
                          catalog=catalog)
    assert code == 0, err
    assert "unscorable" not in text and "c-two" not in text
