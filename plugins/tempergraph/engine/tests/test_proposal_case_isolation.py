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


def test_pci_ac1_a_session_moving_a_file_into_evals_is_refused(repo: Path, pkg: Path) -> None:
    # PCI-AC1: git writes a pure rename with no `---`/`+++` lines, so the path is read from its `rename` lines
    root, spec = state_root_path(repo), load(pkg)

    def step(req: Any) -> Any:
        src, dst = req.workdir / "prompts/draft.md", req.workdir / "evals/draft.md"
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_text(src.read_text())
        src.unlink()
        return answer(f"Changed it.\nRULE: {RULE}")

    rec = prp.propose(root, spec, CLUSTER, standin("claude", steps=[step]))
    assert "rename to evals/draft.md" in rec["patch"] and "--- " not in rec["patch"], rec["patch"]
    assert rec["state"] == "refused" and rec["refusal"] == "evals_touched", rec


@pytest.mark.parametrize("header", [
    f"diff --git a/{CASES} b/notes/cases.json\nsimilarity index 100%\nrename from {CASES}\nrename to notes/cases.json\n",
    f"diff --git a/{CASES} b/{CASES}\nold mode 100644\nnew mode 100755\n",
    f"diff --git a/{CASES} b/{CASES}\nindex 1111111..2222222 100644\nBinary files a/{CASES} and b/{CASES} differ\n",
])
def test_pci_ac1_a_patch_without_file_headers_is_read_by_its_git_lines(repo: Path, pkg: Path, header: str) -> None:
    root, spec = state_root_path(repo), load(pkg)
    rec = prp.record(root, spec, CLUSTER, header, author="proposer", rule=RULE)
    assert rec["refusal"] == "evals_touched", rec


@pytest.mark.parametrize("header", [
    "diff --git a/Evals/calibration/draft/x/case.json b/Evals/calibration/draft/x/case.json\nnew file mode 100644\n",
    'diff --git "a/evals/\\303\\251" "b/evals/\\303\\251"\nnew file mode 100644\nindex 0000000..e69de29\n',
    "--- a/EVALS/cases.json\n+++ b/EVALS/cases.json\n@@ -1 +1 @@\n-x\n+y\n",
])
def test_pci_ac1_a_case_folded_or_quoted_evals_path_is_refused(repo: Path, pkg: Path, header: str) -> None:
    # PCI-AC1: on a case-insensitive folder `Evals/` is `evals/`; git quotes a name with a non-ASCII character
    root, spec = state_root_path(repo), load(pkg)
    rec = prp.record(root, spec, CLUSTER, header, author="proposer", rule=RULE)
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
            (req.workdir / rel).parent.mkdir(parents=True, exist_ok=True)  # `evals/` is not there to be edited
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


def add_cases(repo: Path, pkg: Path) -> dict[str, str]:
    """Two reviewed `holdout` cases under `evals/calibration`, committed so a worktree holds them."""
    from .test_proposals import git

    for sid in ("draft-good", "draft-bad"):
        folder = pkg / "evals" / "calibration" / "draft" / sid
        folder.mkdir(parents=True)
        (folder / "case.json").write_text(json.dumps(
            {"schema_version": 1, "case_id": sid, "gate": "draft", "labels": [], "provenance": "synthetic",
             "state": "reviewed", "split": "holdout"}, indent=2) + "\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "cases")
    return evals_bytes(pkg)


def evals_bytes(pkg: Path) -> dict[str, str]:
    return {str(p.relative_to(pkg)): p.read_text() for p in sorted((pkg / "evals").rglob("*")) if p.is_file()}


def splits(pkg: Path) -> dict[str, str]:
    return {p.parent.name: json.loads(p.read_text()).get("split", "holdout")
            for p in (pkg / "evals" / "calibration").rglob("case.json")}


def judge_block() -> str:
    block = {"criteria": [{"n": n, "status": "MET", "evidence": "diff:1"} for n in (1, 2, 3)],
             "gap": False, "confidence": 0.75}
    return "```json\n" + json.dumps(block) + "\n```"


def test_pci_ac2_the_session_is_given_no_case_and_the_judge_gets_them_back(repo: Path, pkg: Path) -> None:
    # PCI-AC2 (PCI-B2)
    root, spec = state_root_path(repo), load(pkg)
    held = add_cases(repo, pkg)
    seen: dict[str, Any] = {}

    def step(req: Any) -> Any:
        files = {str(p.relative_to(req.workdir)) for p in req.workdir.rglob("*") if p.is_file()}
        for rel in files:
            (req.workdir / rel).read_bytes()
        seen["files"] = files
        (req.workdir / "prompts/draft.md").write_text(PROMPT)
        return answer(f"Changed it.\nRULE: {RULE}")

    def judge(req: Any) -> Any:
        seen["judge"] = evals_bytes(req.workdir)
        return answer(judge_block(), tools=("Read",))

    rec = prp.propose(root, spec, CLUSTER, standin("claude", steps=[step], judges=[judge]))
    everything = {str(p.relative_to(pkg)) for p in pkg.rglob("*") if p.is_file()}
    assert seen["files"] == {f for f in everything if not f.startswith("evals/")}
    assert rec["state"] == "drafted", rec
    assert not any(ln[6:].lstrip("ab/").startswith("evals/") for ln in rec["patch"].splitlines()
                   if ln.startswith(("--- ", "+++ ")))
    wt = Path(rec["worktree"])
    assert evals_bytes(wt / pkg.relative_to(pkg.parent.parent)) == held
    assert seen["judge"] == held
    assert not list(wt.parent.glob("*.evals"))


def test_pci_ac2_a_session_writing_under_evals_is_refused(repo: Path, pkg: Path) -> None:
    # PCI-AC2 (PCI-B2)
    root, spec = state_root_path(repo), load(pkg)
    add_cases(repo, pkg)
    for rel in ("evals/calibration/draft/made-up/case.json", "evals/calibration/draft/draft-bad/case.json"):
        def step(req: Any, rel: str = rel) -> Any:
            target = req.workdir / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text('{"split": "tune"}\n')
            return answer(f"Changed it.\nRULE: {RULE}")

        rec = prp.propose(root, spec, CLUSTER, standin("claude", steps=[step]))
        assert rec["state"] == "refused" and rec["refusal"] == "evals_touched", (rel, rec)


def test_pci_ac2_a_package_without_evals_is_proposed_on_as_before(repo: Path, pkg: Path) -> None:
    from .test_proposals import git

    git(repo, "rm", "-rq", str(pkg / "evals"))
    git(repo, "commit", "-q", "-m", "no evals")
    root, spec = state_root_path(repo), load(pkg)
    rec = prp.propose(root, spec, CLUSTER, session(pkg, {"prompts/draft.md": PROMPT}))
    assert rec["state"] == "drafted", rec


def test_pci_ac3_no_case_is_marked_tune_by_a_drafted_refused_or_failed_session(repo: Path, pkg: Path) -> None:
    # PCI-AC3 (PCI-B3)
    root, spec = state_root_path(repo), load(pkg)
    held = add_cases(repo, pkg)
    assert set(splits(pkg).values()) == {"holdout"}
    drafted = prp.propose(root, spec, CLUSTER, session(pkg, {"prompts/draft.md": PROMPT}))
    assert drafted["state"] == "drafted" and set(splits(pkg).values()) == {"holdout"}
    refused = prp.propose(root, spec, CLUSTER, session(pkg, both_edits(pkg)))
    assert refused["state"] == "refused" and set(splits(pkg).values()) == {"holdout"}
    assert evals_bytes(pkg) == held

    seen: dict[str, Path] = {}

    def boom(req: Any) -> Any:
        seen["work"] = req.workdir
        raise RuntimeError("the session failed")

    with pytest.raises(RuntimeError):
        prp.propose(root, spec, CLUSTER, standin("claude", steps=[boom]))
    assert set(splits(pkg).values()) == {"holdout"}
    assert evals_bytes(seen["work"].parent / seen["work"].name) == held
    assert not list(seen["work"].parents[len(pkg.relative_to(pkg.parent.parent).parts)].glob("*.evals"))


GATE = "draft"
CRIT = "rn-faithful"


def reviewed(pkg: Path, case_id: str, expected: str) -> str:
    """A reviewed case of the `draft` gate with one label, as the text of its `case.json`."""
    return json.dumps({"schema_version": 1, "case_id": case_id, "gate": GATE, "state": "reviewed",
                       "labels": [{"criterion_id": CRIT, "expected": expected}]}, indent=2) + "\n"


def case_path(case_id: str) -> str:
    return f"evals/calibration/{GATE}/{case_id}/case.json"


def write_cases(pkg: Path, **labels: str) -> None:
    for cid, expected in labels.items():
        (pkg / case_path(cid)).parent.mkdir(parents=True, exist_ok=True)
        (pkg / case_path(cid)).write_text(reviewed(pkg, cid, expected))


def judge_says_met(monkeypatch: pytest.MonkeyPatch) -> None:
    """The judge calls are replaced by one that finds every criterion MET in every case the arm holds."""
    from tempergraph.improve import calibration as cal

    def score(spec: Any, gate: str, ex: Any, **_kw: Any) -> dict[str, Any]:
        rows = [{"case": u.case.case_id, "statuses": {c: "MET" for c in u.labels}} for u in cal.usable(spec, gate)[0]]
        return {"results": rows, "usage": {"cost_usd": 0.0}}

    monkeypatch.setattr(cal, "score", score)


def grader_trial(repo: Path, pkg: Path, edits: dict[str, str | None]) -> tuple[dict[str, Any], dict[str, Any]]:
    root, spec = state_root_path(repo), load(pkg)
    rec = prp.record(root, spec, CLUSTER, patch(pkg, edits), author="person", rule=RULE)
    assert rec["state"] == "drafted", rec
    return rec, trl.trial_grader(root, spec, rec["proposal_id"], None, gate=GATE)


def test_pci_ac4_arm_b_is_scored_on_the_labels_and_cases_before_the_patch(
        repo: Path, pkg: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # PCI-AC4 (PCI-B4)
    write_cases(pkg, keep="MET", gone="MET")
    judge_says_met(monkeypatch)
    before = evals_bytes(pkg)
    edits = {"judges/draft.md": "# Stance\n\nVerify harder.\n\n# Brief\n\nRead notes.md.\n",
             case_path("keep"): reviewed(pkg, "keep", "UNMET"),
             case_path("added"): reviewed(pkg, "added", "MET"),
             case_path("gone"): None}
    _rec, out = grader_trial(repo, pkg, edits)
    by_case = {p["case"]: p for p in out["pairs"]}
    assert set(by_case) == {"keep", "gone"}  # the added case is in no pair, the removed one is
    assert by_case["keep"]["a"] == 1.0 and by_case["keep"]["b"] == 1.0  # the label before the patch, not UNMET
    assert evals_bytes(pkg) == before


def test_pci_ac4_a_patch_with_no_evals_part_and_the_digests_are_as_on_the_base(
        repo: Path, pkg: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # PCI-AC4 (PCI-B4)
    write_cases(pkg, one="MET", two="UNMET")
    judge_says_met(monkeypatch)
    spec = load(pkg)
    cases_before, digest_before = trl.case_set(spec)
    base = prp.package_digest(pkg)
    files = evals_bytes(pkg)
    rec, out = grader_trial(repo, pkg, {"judges/draft.md": "# Stance\n\nVerify harder.\n\n# Brief\n\nRead it.\n"})
    assert {p["case"]: (p["a"], p["b"]) for p in out["pairs"]} == {"one": (1.0, 1.0), "two": (0.0, 0.0)}
    cases_after, digest_after = trl.case_set(spec)
    assert digest_after == digest_before and [c.case_id for c in cases_after] == [c.case_id for c in cases_before]
    assert rec["base_digest"] == base == prp.package_digest(pkg)
    assert evals_bytes(pkg) == files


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
