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

from .test_proposals import CLUSTER, PROMPT, RULE, fake_runner, patch
from .test_proposals import pkg as pkg  # noqa: PLC0414  (a fixture, re-exported for pytest)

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


def session(pkg: Path, edits: dict[str, str | None]) -> Any:
    def step(req: Any) -> Any:
        for rel, text in edits.items():
            (req.workdir / rel).write_text(str(text))
        return answer(f"Changed it.\nRULE: {RULE}")

    block = {"criteria": [{"n": n, "status": "MET", "evidence": "diff:1"} for n in (1, 2, 3)],
             "gap": False, "confidence": 0.75}
    return standin("claude", steps=[step], judges=[answer("```json\n" + json.dumps(block) + "\n```", tools=("Read",))])


def test_pci_ac1_a_proposer_session_editing_a_case_is_refused(repo: Path, pkg: Path) -> None:
    root, spec = state_root_path(repo), load(pkg)
    before = cases_text(pkg)
    rec = prp.propose(root, spec, CLUSTER, session(pkg, both_edits(pkg)))
    assert rec["state"] == "refused" and rec["refusal"] == "evals_touched", rec
    assert cases_text(pkg) == before
    assert_untrialled(root, spec, rec)


def test_pci_ac1_a_proposer_session_editing_only_the_brief_is_drafted(repo: Path, pkg: Path) -> None:
    root, spec = state_root_path(repo), load(pkg)
    rec = prp.propose(root, spec, CLUSTER, session(pkg, {"prompts/draft.md": PROMPT}))
    assert rec["state"] == "drafted" and rec["refusal"] is None, rec


def test_pci_ac1_the_loops_proposal_through_act_is_refused(repo: Path, pkg: Path) -> None:
    from tempergraph.improve import autonomy

    from .test_proposal_literal_check import finding_for
    from .test_run import registry

    finding_for(repo)
    root = state_root_path(repo)
    before = cases_text(pkg)
    ticket = {"state_root": str(root), "workflow": "release-notes", "autonomy": "propose", "mode": "stable",
              "package_root": str(pkg), "executor": "claude", "fingerprints": ["workflow-retries_spent"]}
    out = autonomy.act(ticket, registry(session(pkg, both_edits(pkg))), None, repo / "loop.jsonl")
    rec = prp.load_proposal(root, str(out["proposal"]))
    assert rec["author"] == "loop" and rec["state"] == "refused" and rec["refusal"] == "evals_touched", rec
    assert out["trial"] is None and out["pull_request"] is None
    assert cases_text(pkg) == before


def test_pci_ac1_the_commands_refuse_a_refused_proposal_and_take_a_persons_patch(
        repo: Path, pkg: Path, tmp_path: Path) -> None:
    from tempergraph.catalog import Catalog

    from .test_cli import cli
    from .test_proposal_literal_check import finding_for

    root, spec = state_root_path(repo), load(pkg)
    catalog = Catalog(specs={"release-notes": spec})
    rec = prp.record(root, spec, CLUSTER, patch(pkg, both_edits(pkg)), author="proposer", rule=RULE)
    code, _out, _err = cli(repo, None, "improve", "trial", str(rec["proposal_id"]), catalog=catalog)
    assert code == 2 and not trl.all_trials(root)
    diff = tmp_path / "change.diff"
    diff.write_text(patch(pkg, both_edits(pkg)))
    cid = finding_for(repo)
    code, doc, err = cli(repo, None, "improve", "propose", "release-notes", cid,
                         "--patch", str(diff), "--rule", RULE, "--json", catalog=catalog)
    assert code != 2 and doc["state"] == "drafted", (doc, err)
