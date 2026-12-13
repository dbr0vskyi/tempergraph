"""A proposal of the proposer or the loop cannot change the calibration cases under `evals/` (PCI-B1, PCI-AC1)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from tempergraph.executors.standins import answer, standin
from tempergraph.improve import proposals as prp
from tempergraph.improve import trials as trl
from tempergraph.package.loader import load
from tempergraph.store.layout import state_root_path

from .test_proposals import CLUSTER, PROMPT, RULE, fake_runner, git, patch, pkg  # noqa: F401

CASES = "evals/cases.json"


def cases_text(pkg: Path) -> str:
    return (pkg / CASES).read_text()


def both_edits(pkg: Path) -> dict[str, str | None]:
    doc = json.loads(cases_text(pkg))
    doc["relabelled"] = True
    return {"prompts/draft.md": PROMPT, CASES: json.dumps(doc, indent=2) + "\n"}


def assert_untrialled(root: Path, spec: Any, rec: dict[str, Any]) -> None:
    run = fake_runner({"A": [0], "B": [1]})
    with pytest.raises(trl.TrialRefused):
        trl.trial(root, spec, rec["proposal_id"], run)
    assert run.calls == [] and not trl.all_trials(root)


@pytest.mark.parametrize("author", ["proposer", "loop"])
def test_pci_ac1_a_patch_touching_evals_is_refused(repo: Path, pkg: Path, author: str) -> None:
    root, spec = state_root_path(repo), load(pkg)
    before = cases_text(pkg)
    rec = prp.record(root, spec, CLUSTER, patch(pkg, both_edits(pkg)), author=author, rule=RULE)
    assert rec["state"] == "refused" and rec["refusal"] == "evals_touched", rec
    assert cases_text(pkg) == before
    assert_untrialled(root, spec, rec)
    ok = prp.record(root, spec, CLUSTER, patch(pkg, {"prompts/draft.md": PROMPT}), author=author, rule=RULE)
    assert ok["state"] == "drafted", ok


def test_pci_ac1_a_person_patch_is_recorded_as_on_the_base(repo: Path, pkg: Path) -> None:
    root, spec = state_root_path(repo), load(pkg)
    rec = prp.record(root, spec, CLUSTER, patch(pkg, both_edits(pkg)), author="person", rule=RULE)
    assert rec["state"] == "drafted" and rec["refusal"] is None, rec


def test_pci_ac1_adding_or_removing_a_case_file_is_refused(repo: Path, pkg: Path) -> None:
    root, spec = state_root_path(repo), load(pkg)
    for edits in ({"evals/new/extra.md": "x\n"}, {CASES: None}):
        rec = prp.record(root, spec, CLUSTER, patch(pkg, edits), author="proposer", rule=RULE)
        assert rec["refusal"] == "evals_touched", (edits, rec)


def test_pci_ac1_a_rename_counts_by_both_paths(repo: Path, pkg: Path) -> None:
    root, spec = state_root_path(repo), load(pkg)
    text = "a\n"
    moved = (f"--- a/{CASES}\n+++ b/notes/cases.json\n@@ -1 +1 @@\n-x\n+{text}")
    rec = prp.record(root, spec, CLUSTER, moved, author="loop", rule=RULE)
    assert rec["refusal"] == "evals_touched", rec


def test_pci_ac1_a_deeper_folder_named_evals_is_not_refused(repo: Path, pkg: Path) -> None:
    root, spec = state_root_path(repo), load(pkg)
    rec = prp.record(root, spec, CLUSTER, patch(pkg, {"prompts/evals/extra.md": "x\n"}), author="proposer", rule=RULE)
    assert rec["refusal"] != "evals_touched", rec


def test_pci_ac1_earlier_refusals_keep_their_code(repo: Path, pkg: Path) -> None:
    root, spec = state_root_path(repo), load(pkg)
    outside = patch(pkg, both_edits(pkg)) + "--- a/../x\n+++ b/../x\n@@ -1 +1 @@\n-a\n+b\n"
    assert prp.record(root, spec, CLUSTER, outside, author="proposer", rule=RULE)["refusal"] == "outside_package"
    assert prp.record(root, spec, CLUSTER, "  \n", author="proposer", rule=RULE)["refusal"] == "empty_patch"


def test_pci_ac1_a_proposer_session_editing_a_case_is_refused(repo: Path, pkg: Path) -> None:
    root, spec = state_root_path(repo), load(pkg)
    before = cases_text(pkg)
    edits = both_edits(pkg)

    def step(req: Any) -> Any:
        for rel, text in edits.items():
            (req.workdir / rel).write_text(str(text))
        return answer(f"Changed it.\nRULE: {RULE}")

    block = {"criteria": [{"n": n, "status": "MET", "evidence": "diff:1"} for n in (1, 2, 3)],
             "gap": False, "confidence": 0.75}
    ex = standin("claude", steps=[step], judges=[answer("```json\n" + json.dumps(block) + "\n```", tools=("Read",))])
    rec = prp.propose(root, spec, CLUSTER, ex)
    assert rec["state"] == "refused" and rec["refusal"] == "evals_touched", rec
    assert cases_text(pkg) == before
    assert_untrialled(root, spec, rec)
