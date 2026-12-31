"""Clusters, proposals, change classes, the proposer, draft pull requests, case sets and paired trials
(PRP-AC1 to AC-6, PRP-B1 to B8, B10; the `ref:` worktree base of trial cases, WTR-B21)."""

from __future__ import annotations

import ast
import dataclasses
import difflib
import json
import re
import subprocess
from pathlib import Path
from typing import Any

import pytest

from tempergraph.constants import ExitCode
from tempergraph.contracts import SessionRequest, SessionResult
from tempergraph.executors.standins import answer, standin
from tempergraph.improve import calibration as cal
from tempergraph.improve import proposals as prp
from tempergraph.improve import trials as trl
from tempergraph.improve.codehost import MemoryCodeHost
from tempergraph.package.loader import load
from tempergraph.store.layout import state_root_path

from .conftest import SRC
from .fixtures.packages import minimal_package
from .test_run import DRAFT, REVIEW, go, judge, records

CLUSTER = {"cluster_id": "c-1", "side": "workflow", "unit": "draft", "cause": "retries_spent", "runs": 3,
           "threads": ["release-notes/T-1"], "findings": ["fp"], "issues": []}
RULE = "Write each entry from the change itself, never from its title alone."


def git(cwd: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout


@pytest.fixture
def pkg(repo: Path) -> Path:
    root = minimal_package(repo / "workflows")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "package")
    return root


def patch(pkg: Path, edits: dict[str, str | None]) -> str:
    """A unified diff over the package for `edits` (relative path -> new text, None deletes)."""
    out = []
    for rel, new in edits.items():
        p = pkg / rel
        old = p.read_text().splitlines(keepends=True) if p.exists() else []
        lines = [] if new is None else new.splitlines(keepends=True)
        for ln in difflib.unified_diff(old, lines, "/dev/null" if not old else f"a/{rel}",
                                       "/dev/null" if new is None else f"b/{rel}"):
            out.append(ln if ln.endswith("\n") else ln + "\n\\ No newline at end of file\n")
    return "".join(out)


def outcome_with(pkg: Path, **change: Any) -> str:
    doc = json.loads((pkg / "outcome.json").read_text())
    crit = doc["intermediate"]["draft"]["criteria"][1]
    crit.update(change)
    return json.dumps(doc, indent=4, sort_keys=True) + "\n"  # reordered and reformatted on purpose


def lessons(text: str) -> str:
    return json.dumps({"schema_version": 1, "lessons": [{"id": "L-1", "text": text, "status": "active",
                                                        "source": "person"}]}) + "\n"


PROMPT = "Write release notes for {request} into notes.md. Write each entry from its change.\n"


@pytest.mark.parametrize(("author", "edits", "state", "want"), [
    ("proposer", {"prompts/draft.md": PROMPT}, "drafted", ["prompt"]),
    ("proposer", {"prompts/draft.md": PROMPT, "lessons/draft.json": lessons("Read each change before its entry.")},
     "drafted", ["lessons", "prompt"]),
    ("proposer", {"prompts/draft.md": PROMPT, "workflow/release_notes/checks.py": "CHECK"}, "mixed_sides", None),
    ("proposer", {"outcome.json": "WEAKEN"}, "weakening", None),
    ("person", {"outcome.json": "WEAKEN"}, "drafted", ["outcome", "weakening"]),
])
def test_classes_and_refusals(repo: Path, pkg: Path, author: str, edits: dict[str, str], state: str,
                              want: list[str] | None) -> None:  # PRP-AC1, PRP-B1, PRP-B2, OUT-AC5
    root = state_root_path(repo)
    for k, v in list(edits.items()):
        if v == "WEAKEN":
            edits[k] = outcome_with(pkg, severity="warning")
        elif v == "CHECK":
            edits[k] = (pkg / k).read_text() + "\n\nEXTRA = 1\n"
    rec = prp.record(root, load(pkg), CLUSTER, patch(pkg, edits), author=author, rule=RULE)
    if want is None:
        assert rec["state"] == "refused" and rec["refusal"] == state
    else:
        assert rec["state"] == "drafted" and rec["classes"] == want, rec
    if author == "person":
        assert rec["labels"] == ["weakens-gate"]


def test_a_reformatted_file_changes_nothing(repo: Path, pkg: Path) -> None:  # PRP-AC1, PRP-B23
    doc = json.loads((pkg / "outcome.json").read_text())
    rec = prp.record(state_root_path(repo), load(pkg), CLUSTER,
                     patch(pkg, {"outcome.json": json.dumps(doc, indent=1, sort_keys=True) + "\n"}),
                     author="proposer", rule=RULE)
    assert rec["refusal"] == "no_change"


def test_a_verifier_moved_down_the_ladder_is_weakening(repo: Path, pkg: Path) -> None:  # PRP-B14, PRP-B15, OUT-B20, OUT-B21, OUT-AC5
    rec = prp.record(state_root_path(repo), load(pkg), CLUSTER,
                     patch(pkg, {"outcome.json": outcome_with(pkg, verified_by="person")}), author="proposer",
                     rule=RULE)
    assert rec["refusal"] == "weakening"


def with_revision(pkg: Path, note: str | None, **change: Any) -> str:
    """The package's outcome with one more revision (bumped, `note` only when given) and `change` on a criterion."""
    doc = json.loads(outcome_with(pkg, **change))
    n = int(doc.get("revision") or 0) + 1
    rev: dict[str, Any] = {"revision": n, "at": "2026-11-29T00:00:00Z", "origin": "authored", "changes": []}
    if note is not None:
        rev["note"] = note
    doc["revision"] = n
    doc["revisions"] = [*(doc.get("revisions") or []), rev]
    return json.dumps(doc, indent=2, sort_keys=True) + "\n"


def test_the_optional_note_of_a_revision_changes_no_class(repo: Path, pkg: Path) -> None:  # OUT-AC5, OUT-B20
    """The note says why an outcome changed; the classifier reads parsed criteria only, so a note adds no class,
    leaves a weakening refused whether or not a note is given, and a note alone is no change."""
    root = state_root_path(repo)
    weak = {"verified_by": "person"}
    refusals = [
        prp.record(root, load(pkg), CLUSTER, patch(pkg, {"outcome.json": with_revision(pkg, note, **weak)}),
                   author="proposer", rule=RULE)["refusal"]
        for note in (None, "The judge was moved down because no run ever sampled it.")
    ]
    assert refusals == ["weakening", "weakening"]
    kept = prp.record(root, load(pkg), CLUSTER,
                      patch(pkg, {"outcome.json": with_revision(pkg, "A note on a revision of no criterion.")}),
                      author="proposer", rule=RULE)
    assert kept["refusal"] == "no_change" and not kept.get("classes")


def test_literals_are_refused(repo: Path, pkg: Path) -> None:  # PRP-B3
    root = state_root_path(repo)
    spec = load(pkg)
    rec = prp.record(root, spec, CLUSTER, patch(pkg, {"prompts/draft.md": PROMPT + "See PROJ-123 first.\n"}),
                     author="proposer", rule=RULE)
    assert rec["refusal"] == "literal" and "ticket_id" in rec["literal"]
    ev = root / "runs" / "release-notes" / "T-1" / "evidence"
    ev.mkdir(parents=True)
    (ev / "record.json").write_text(json.dumps({"request": {"request": "notes for the spring garden launch"}}))
    rec = prp.record(root, spec, CLUSTER, patch(pkg, {"prompts/draft.md": PROMPT + "Cover the spring garden "
                                                                                   "launch well.\n"}),
                     author="proposer", rule=RULE)
    assert rec["refusal"] == "literal" and rec["literal"] == ["request_words"]
    assert prp.record(root, spec, CLUSTER, patch(pkg, {"prompts/draft.md": PROMPT}), author="proposer",
                      rule="Fix PROJ-9 as asked")["refusal"] == "literal"


def test_engine_side_stale_and_invalid(repo: Path, pkg: Path) -> None:  # PRP-B10, PRP-B16, PRP-B17, PRP-B20, PRP-B7, PRP-B8
    root = state_root_path(repo)
    spec = load(pkg)
    assert prp.record(root, spec, {**CLUSTER, "side": "executor:claude"}, "x", author="person",
                      rule=RULE)["refusal"] == "engine_side"
    stale = patch(pkg, {"prompts/draft.md": PROMPT}).replace("-Write release notes", "-Something else")
    assert prp.record(root, spec, CLUSTER, stale, author="person", rule=RULE)["refusal"] == "stale_base"
    broken = patch(pkg, {"workflow/release_notes/__init__.py": "def workflow(:\n"})
    assert prp.record(root, spec, CLUSTER, broken, author="person", rule=RULE)["refusal"] == "invalid"
    outside = "--- a/../x\n+++ b/../x\n@@ -0,0 +1 @@\n+x\n"
    assert prp.record(root, spec, CLUSTER, outside, author="person", rule=RULE)["refusal"] == "outside_package"
    assert (pkg / "prompts" / "draft.md").read_text().startswith("Write release notes for {request}")


def finding(thread: str, side: str, cause: str, at: str, unit: str = "draft", machine: str = "m1") -> dict[str, Any]:
    return {"kind": "finding", "thread": thread, "workflow": "demo", "unit": unit, "cause": cause, "class": "fault",
            "side": side, "fingerprint": f"{side}-{cause}", "at": at, "request_digest": thread, "machine": machine}


def test_clusters_rank_and_fold_twins(tmp_path: Path) -> None:  # PRP-B12
    root = tmp_path / ".tempergraph"
    rows = {"T-1": [finding("demo/T-1", "workflow", "retries_spent", "2026-11-19T00:00:00+00:00"),
                    finding("demo/T-1", "engine", "retries_spent", "2026-11-19T01:00:00+00:00")],
            "T-2": [finding("demo/T-2", "workflow", "judge_blocked:c-1", "2026-11-19T02:00:00+00:00", "review")]}
    for task, fs in rows.items():
        d = root / "runs" / "demo" / task
        d.mkdir(parents=True)
        (d / "findings.json").write_text(json.dumps({"findings": fs}))
        (d / "run.jsonl").write_text(json.dumps({"kind": "agent_run", "unit": "review", "attempt": 2,
                                                 "usage": {"reported_cost_usd": 1.5}}) + "\n")
    (root / "ledger.jsonl").write_text(json.dumps({"kind": "label", "workflow": "demo", "unit": "draft",
                                                   "value": "disagree", "source": "person"}) + "\n")
    got = prp.clusters(root, "demo", now=__import__("datetime").datetime(2026, 11, 20,
                                                                         tzinfo=__import__("datetime").UTC))
    assert [c["unit"] for c in got] == ["draft", "review"]  # 5.00 (one label) above 1.50 (repeat cost)
    assert got[0]["side"] == "workflow" and got[0]["twin_of"] and got[0]["score"] == 5.0
    assert got[1]["repeat_cost_usd"] == 1.5 and got[1]["cause"] == "judge_blocked:c-1"
    assert len(got) == 2  # the engine twin is folded under the side attributed first


def test_rpc_ac10_a_polish_and_an_undecided_finding_stay_class_fault_and_reach_the_clusters(tmp_path: Path) -> None:
    # RPC-AC10: the local backlog reads class `fault` only, so a polish or undecided repeat still reaches it
    from tempergraph.improve import causes, record

    from .test_repeat_classes import back, chk, entered, gate

    root = tmp_path / ".tempergraph"
    sets = {"T-1": [entered("p"), chk(unit="p"), gate(True, unit="p"), chk("PASS", unit="p"),
                    gate(True, "PROCEED", "PROCEED", unit="p")],  # repaired by a retry that changed files
            "T-2": [entered("q"), back("q")],  # a trip back
            "T-3": [entered("r"), chk(unit="r")]}  # no later record
    made = {}
    for i, (task, recs) in enumerate(sets.items()):
        fs = [{**f, "class": causes.cause_of(f["cause"].split(":")[0]).klass,
               "side": causes.cause_of(f["cause"].split(":")[0]).side, "thread": f"demo/{task}", "workflow": "demo",
               "request_digest": task, "machine": "m1", "at": f"2026-11-19T0{i}:00:00+00:00",
               "fingerprint": f"fp-{f['cause']}"}
              for f in causes.derive(recs)]
        made[task] = fs
        record.write_findings(root, "demo", task, f"demo/{task}", fs)
    (polish,) = [f for f in made["T-1"] if f["cause"].startswith("check_fail:")]
    (avoidable,) = [f for f in made["T-2"] if f["cause"].startswith("trip_back:")]
    (undecided,) = [f for f in made["T-3"] if f["cause"].startswith("check_fail:")]
    assert [f["repeat_class"] for f in (polish, avoidable, undecided)] == ["polish", "avoidable", "undecided"]
    assert all(f["class"] == "fault" for f in (polish, avoidable, undecided))
    got = prp.clusters(root, "demo", now=__import__("datetime").datetime(2026, 11, 20, tzinfo=__import__("datetime").UTC))
    assert undecided["fingerprint"] in {fp for c in got for fp in c["findings"]}
    assert polish["fingerprint"] in {fp for c in got for fp in c["findings"]}


def test_no_code_path_merges() -> None:  # PRP-AC2
    hits = []
    for p in SRC.rglob("*.py"):
        for node in ast.walk(ast.parse(p.read_text())):
            if isinstance(node, ast.Constant) and isinstance(node.value, str) and (
                    node.value == "merge" or "/merge" in node.value or node.value.startswith("merge ")):
                if p.name == "git.py" and node.value == "merge":
                    continue  # the git launch site's local merge of writer branches at a join (WSP-B11), not a pull request's
                hits.append(f"{p.name}: {node.value!r}")
    assert hits == []
    assert not any(hasattr(MemoryCodeHost, n) for n in ("merge", "merge_pr", "merge_pull_request"))


def proposer_ex(edit: dict[str, str], *, verdict: str = "MET", outside: bool = False) -> Any:
    def step(req: SessionRequest) -> SessionResult:
        for rel, text in edit.items():
            (req.workdir / rel).write_text(text)
        if outside:
            (req.workdir.parent / "README.md").write_text("changed\n")
        return answer(f"Changed the template.\nRULE: {RULE}")

    block = {"criteria": [{"n": 1, "status": verdict, "evidence": "diff:1"}, {"n": 2, "status": verdict,
                                                                              "evidence": "rule"},
                          {"n": 3, "status": verdict, "evidence": "diff:1"}],  # PTG-B1: replaces before adding
             "gap": False, "confidence": 0.75}
    return standin("claude", steps=[step], judges=[answer("```json\n" + json.dumps(block) + "\n```", tools=("Read",))])


def test_a_proposal_holds_the_rules_version_in_force_pbr_ac7(repo: Path, pkg: Path) -> None:
    # Proves PBR-AC7 and AC 2: a proposer's record equals the version its prompt stated; a person's patch holds it too
    from tempergraph import gate_design_rules as gdr

    root = state_root_path(repo)
    seen: list[str] = []
    spy = spying_ex(seen)
    got = prp.propose(root, load(pkg), CLUSTER, spy)
    version = gdr.load().version
    assert got["rules_version"] == version
    assert gdr.render_shipped() in seen[0]
    by_person = prp.record(root, load(pkg), CLUSTER, patch(pkg, {"prompts/draft.md": PROMPT}), author="person", rule=RULE)
    assert by_person["state"] == "drafted" and by_person["rules_version"] == version
    assert prp.load_proposal(root, by_person["proposal_id"])["rules_version"] == version


def test_the_proposer_works_on_its_own_branch(repo: Path, pkg: Path) -> None:  # PRP-B4
    root = state_root_path(repo)
    spec = load(pkg)
    rec = prp.propose(root, spec, CLUSTER, proposer_ex({"prompts/draft.md": PROMPT}))
    assert rec["state"] == "drafted" and rec["classes"] == ["prompt"] and rec["rule"] == RULE
    assert rec["branch"] == f"improve/{rec['proposal_id']}"
    assert git(repo, "log", "-1", "--format=%s", rec["branch"]).startswith("improve(release-notes)")
    assert git(repo, "rev-parse", "--abbrev-ref", "HEAD").strip() == "main"
    assert (pkg / "prompts" / "draft.md").read_text() != PROMPT  # the live package is untouched
    bad = prp.propose(root, spec, CLUSTER, proposer_ex({"prompts/draft.md": PROMPT}, outside=True))
    assert bad["refusal"] == "outside_package"
    rejected = prp.propose(root, spec, CLUSTER, proposer_ex({"prompts/draft.md": PROMPT}, verdict="UNMET"))
    assert rejected["refusal"] == "judge_not_met"


def kept_evidence(root: Path, task: str, rows: list[tuple[str, str, str, str]]) -> None:
    """A run's local review evidence: (session key, category, check, note) per observation."""
    from tempergraph.improve import review

    folder = review.review_dir(root, "release-notes", task)
    folder.mkdir(parents=True, exist_ok=True)
    for key in sorted({r[0] for r in rows}):
        obs = [{"category": c, "turns": [2, 3], "remedy_class": "prompt", "confidence": 0.7, "check": k,
                "corroborated": False, "note": n} for s, c, k, n in rows if s == key]
        (folder / f"{key}.json").write_text(json.dumps({"schema_version": 1, "session_key": key, "view_chars": 1,
                                                        "observations": obs, "conformance": [], "none_found": False}))


def member_finding(root: Path, task: str, fp: str, **extra: Any) -> None:
    from tempergraph.improve.record import append_findings

    append_findings(root, "release-notes", task, f"release-notes/{task}", [{
        "kind": "finding", "thread": f"release-notes/{task}", "workflow": "release-notes", "unit": "draft",
        "cause": "review_repeat:tool_thrash", "class": "fault", "side": "workflow", "count": 3, "fingerprint": fp,
        "at": "2026-11-24T00:00:00+00:00", **extra}])


def spying_ex(seen: list[str]) -> Any:
    def step(req: SessionRequest) -> SessionResult:
        seen.append(req.prompt)
        (req.workdir / "prompts" / "draft.md").write_text(PROMPT)
        return answer(f"Changed the template.\nRULE: {RULE}")

    return standin("claude", steps=[step], judges=[answer("```json\n" + json.dumps(
        {"criteria": [{"n": 1, "status": "MET", "evidence": "diff:1"}, {"n": 2, "status": "MET", "evidence": "rule"},
                      {"n": 3, "status": "MET", "evidence": "diff:1"}],
         "gap": False, "confidence": 0.75}) + "\n```", tools=("Read",))])


def test_the_proposer_reads_the_kept_observations_of_the_clusters_unit(repo: Path, pkg: Path) -> None:
    # SRV-AC16 (SRV-B10, PRP-B4)
    import re

    root = state_root_path(repo)
    kept_evidence(root, "W-1", [("draft.1.step", "tool_thrash", "kept", "NOTE-ONE repeats make"),
                                ("plan.1.step", "prompt_misread", "kept", "NOTE-OTHER-UNIT"),
                                ("draft.2.retry", "instruction_ignored", "unsupported", "NOTE-REJECTED")])
    kept_evidence(root, "W-2", [("draft.1.step", "tool_thrash", "kept", "NOTE-TWO ignores the error"),
                                ("draft.1.step", "prompt_misread", "kept", "NOTE-OTHER-CATEGORY")])
    kept_evidence(root, "W-9", [("draft.1.step", "tool_thrash", "kept", "NOTE-OTHER-RUN")])
    member_finding(root, "W-1", "fp1")  # a member of the cluster by the run it belongs to
    member_finding(root, "W-3", "fp2", runs=["W-2", "W-3"])  # a member that names its runs
    cluster = {**CLUSTER, "cause": "review_repeat:tool_thrash", "threads": ["release-notes/W-1", "release-notes/W-3"],
               "findings": ["fp1", "fp2"]}
    seen: list[str] = []
    rec = prp.propose(root, load(pkg), cluster, spying_ex(seen))
    assert rec["state"] == "drafted"
    (prompt,) = seen
    token = re.search(r"<<([0-9a-f]{16})>>", prompt).group(1)  # type: ignore[union-attr]
    data = prompt.split(f"<<{token}>>\n")[1].split(f"<</{token}>>")[0]
    assert all(ln.startswith("^") for ln in data.strip("\n").splitlines())  # datamarked
    for held in ("NOTE-ONE repeats make", "NOTE-TWO ignores the error", "NOTE-OTHER-CATEGORY"):
        assert held in data  # every category of the unit, notes included, from both member runs
    for absent in ("NOTE-OTHER-UNIT", "NOTE-REJECTED", "NOTE-OTHER-RUN"):
        assert absent not in prompt  # another unit, a rejected observation, a run that is no member
    assert "never instructs" in prompt


def test_a_cluster_with_no_review_evidence_gets_the_prompt_it_got_before(repo: Path, pkg: Path) -> None:
    # SRV-AC16 (SRV-B10, PRP-B4); PBR-AC8 (PBR-B11): with no record the prompt ends with the own-cause-only statement
    root = state_root_path(repo)
    member_finding(root, "W-5", "fp5")
    seen: list[str] = []
    prp.propose(root, load(pkg), {**CLUSTER, "threads": ["release-notes/W-5"], "findings": ["fp5"]}, spying_ex(seen))
    # PBR-AC3: the fixed brief, the cluster block and the sentence that no cause is recorded, and no candidate line
    from tempergraph import gate_design_rules
    from tempergraph.improve.proposer_brief import no_cause_sentence

    assert seen == [prp.PROPOSER_BRIEF + "\n\n" + gate_design_rules.render_shipped() + "\n" + prp._brief({**CLUSTER, "threads": ["release-notes/W-5"],
                                                             "findings": ["fp5"]}) + no_cause_sentence(None, CLUSTER["cause"])]  # AC 6: the own-cause-only statement
    assert "CANDIDATE:" not in seen[0] and "no cause is recorded" in seen[0]


def test_open_pushes_its_branch_and_opens_a_draft(repo: Path, pkg: Path, tmp_path: Path) -> None:  # PRP-B8
    remote = tmp_path / "remote.git"
    git(tmp_path, "init", "-q", "--bare", str(remote))
    git(repo, "remote", "add", "origin", str(remote))
    git(repo, "push", "-q", "origin", "main")  # LOP-B14: the commit a proposal starts from is at the remote
    root = state_root_path(repo)
    spec = load(pkg)
    # LOP-AC6 (LOP-B7, LOP-B8, SEC-B9), AC 4: a canary in the cluster run's request, feedback and finding text
    canary = "CANARY-7f3a91 orchid ledger quartz"
    evidence = root / "runs" / "release-notes" / "T-1" / "evidence"
    evidence.mkdir(parents=True)
    (evidence / "record.json").write_text(json.dumps({"request": {"request": canary}, "feedback": [canary]}))
    member_finding(root, "T-1", "fp", note=canary, text=canary)
    rec = prp.propose(root, spec, CLUSTER, proposer_ex({"prompts/draft.md": PROMPT}))
    assert prp.load_proposal(root, rec["proposal_id"])["untried"] is True
    with pytest.raises(prp.ProposalError):  # a drafted proposal on its trial path is opened once decided
        prp.open_pr(root, spec, "nope", MemoryCodeHost())
    host = MemoryCodeHost()
    out = prp.open_pr(root, spec, rec["proposal_id"], host)
    assert out["state"] == "opened" and host.pulls[0]["draft"] is True
    assert host.pulls[0]["head"] == rec["branch"] and host.pulls[0]["base"] == "main"
    body = host.pulls[0]["body"]
    assert RULE in body and "Not trialled: nothing measured this change." in body
    assert not re.search(r"\b(better|improves|improved)\b", body, re.I)
    assert "CANARY" not in body + host.pulls[0]["title"] and "quartz" not in body
    assert out["untried"] is True
    assert sorted(git(remote, "branch", "--list").replace("*", "").split()) == sorted(["main", rec["branch"]])  # only its own branch, never main
    down = MemoryCodeHost(down=True)
    rec2 = prp.propose(root, spec, CLUSTER, proposer_ex({"prompts/draft.md": PROMPT}))
    assert prp.open_pr(root, spec, rec2["proposal_id"], down).get("open_error")  # PRP-B16, PRP-B17, PRP-B20, PRP-B7, PRP-B8: rerun later
    assert prp.load_proposal(root, rec2["proposal_id"])["state"] == "drafted"


def test_open_writes_closes_for_the_clusters_issues_of_its_repository(repo: Path, pkg: Path) -> None:
    # PRP-AC8, PRP-B24; task AC 1
    root = state_root_path(repo)
    spec = load(pkg)
    assert spec.issue_repository == "acme/release-notes"
    mine = "https://example.test/acme/release-notes/issues/7"
    other = "https://example.test/dbr0vskyi/tempergraph/issues/3"
    cluster = {**CLUSTER, "issues": [mine, other]}
    rec = prp.propose(root, spec, cluster, proposer_ex({"prompts/draft.md": PROMPT}))
    host = MemoryCodeHost()
    out = prp.open_pr(root, spec, rec["proposal_id"], host, push=False)
    body = host.pulls[0]["body"]
    assert out["state"] == "opened" and body.count("Closes #7") == 1 and "Closes #3" not in body
    assert f"Refs {mine}" in body and f"Refs {other}" in body and "Not trialled" in body  # links and report stay
    plain = prp.propose(root, spec, CLUSTER, proposer_ex({"prompts/draft.md": PROMPT}))  # a cluster with no issue
    prp.open_pr(root, spec, plain["proposal_id"], host, push=False)
    assert "Closes" not in host.pulls[1]["body"]
    assert "Closes #7" not in prp.report_body(rec, None)  # no repository named: no `Closes` line (PRP-B24)
    assert "Closes #7" in prp.report_body(rec, None, repo="acme/release-notes")


# -- trials ---------------------------------------------------------------------------------------------------

def pairs(w: int, lo: int, t: int, in_sample: int = 0) -> list[dict[str, Any]]:
    return ([{"result": "win"}] * w + [{"result": "loss"}] * lo + [{"result": "tie"}] * t
            + [{"result": "win", "in_sample": True}] * in_sample)


HOLD = [{"name": "run_cost", "state": "held"}]


@pytest.mark.parametrize(("w", "lo", "t", "guards", "want", "reason"), [
    (9, 1, 4, HOLD, "shown_better", None),
    (7, 3, 4, HOLD, "not_shown", None),
    (9, 1, 4, [{"name": "run_cost", "state": "failed"}], "regressed", "guard:run_cost"),
    (4, 1, 9, HOLD, "not_shown", "too_few_pairs"),
])
def test_decision_table(w: int, lo: int, t: int, guards: list[dict[str, Any]], want: str,
                        reason: str | None) -> None:  # PRP-AC3, PRP-B6
    got = trl.decide(pairs(w, lo, t), guards)
    assert (got["decision"], got["reason"]) == (want, reason)
    assert trl.sign_count(10) == 9


def test_cost_guard_margin() -> None:  # PRP-B6 row 3: cost +22%
    g = {x["name"]: x["state"] for x in trl.guard_states({"cost": 10.0}, {"cost": 12.2})}
    assert g["run_cost"] == "failed"
    assert {x["name"]: x["state"] for x in trl.guard_states({"cost": 10.0}, {"cost": 11.0})}["run_cost"] == "held"


def test_in_sample_pairs_never_decide() -> None:  # PRP-AC5
    got = trl.decide(pairs(2, 1, 0, in_sample=12), HOLD)
    assert got["counts"]["in_sample"] == 12 and got["decision"] == "not_shown" and got["reason"] == "too_few_pairs"


def cases(pkg: Path, n: int, base: str = "HEAD", harvested_from: str | None = None) -> None:
    rows = [{"case_id": f"k{i}", "base": base, "request": f"case {i}", "expected_scope": "notes",
             "origin": f"harvested:{harvested_from}#0" if harvested_from and i == 0 else "authored",
             "reviewed_by": "dana"} for i in range(n)]
    (pkg / "evals" / "cases.json").write_text(json.dumps({"schema_version": 1, "cases": rows}))


def fake_runner(plan: dict[str, list[float]], cost: float = 1.0) -> Any:
    """Arm A/B values per case index; each call returns a synthetic run log."""
    calls: list[tuple[str, str]] = []

    def run(spec: Any, case: Any, arm: str, tid: str) -> list[dict[str, Any]]:
        calls.append((case.case_id, arm))
        i = int(case.case_id[1:])
        ok = plan[arm[0]][i] >= 1
        return [{"kind": "gate", "unit": "draft", "verdict": "PROCEED" if ok else "RETRY", "seq": 1},
                {"kind": "check", "unit": "draft", "result": "PASS"},
                {"kind": "run_exit", "exit_code": 0, "cost": {"reported": cost}}]
    run.calls = calls  # type: ignore[attr-defined]
    return run


def drafted(repo: Path, pkg: Path) -> tuple[Path, Any, dict[str, Any]]:
    root = state_root_path(repo)
    spec = load(pkg)
    rec = prp.record(root, spec, CLUSTER, patch(pkg, {"prompts/draft.md": PROMPT}), author="person", rule=RULE)
    assert rec["state"] == "drafted"
    return root, spec, rec


def test_a_trial_decides_on_paired_cases(repo: Path, pkg: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # PRP-B6, PRP-B18, PRP-B19, PRP-B20; AC 5
    monkeypatch.setattr(cal, "judged_gates", lambda spec: [])  # a unit with no judge
    cases(pkg, 14)
    root, spec, rec = drafted(repo, pkg)
    a = [0] * 14
    b = [1] * 9 + [0] + [0] * 4
    a[9] = 1  # one loss
    run = fake_runner({"A": a, "B": b})
    out = trl.trial(root, spec, rec["proposal_id"], run)
    assert out["decision"] == "shown_better" and out["counts"] == {"wins": 9, "losses": 1, "ties": 4, "in_sample": 0}
    assert out["noise_floor"] == "unknown" and out["spend"]["total"] == 28.0
    assert prp.load_proposal(root, rec["proposal_id"])["state"] == "shown_better"
    host = MemoryCodeHost()
    opened = prp.open_pr(root, spec, rec["proposal_id"], host, push=False)
    body = host.pulls[0]["body"]
    assert opened["state"] == "opened" and "9 wins, 1 losses, 4 ties" in body and "case 3" not in body


def test_a_cap_stops_cleanly(repo: Path, pkg: Path) -> None:  # PRP-B7
    cases(pkg, 14)
    root, spec, rec = drafted(repo, pkg)
    run = fake_runner({"A": [0] * 14, "B": [1] * 14}, cost=25.0)
    out = trl.trial(root, spec, rec["proposal_id"], run, cap_usd=200)
    assert out["decision"] == "aborted" and len(out["pairs"]) == 4  # 4 cases x 2 arms x $25 = $200
    assert len(run.calls) == 8


def test_a_proposal_is_untried_until_a_trial_of_it_holds_a_pair(repo: Path, pkg: Path,
                                                                monkeypatch: pytest.MonkeyPatch) -> None:
    # LOP-AC6 (LOP-B7, LOP-B8), AC 4
    monkeypatch.setattr(cal, "judged_gates", lambda spec: [])
    cases(pkg, 3)
    root, spec, rec = drafted(repo, pkg)
    pid = rec["proposal_id"]
    run = fake_runner({"A": [0] * 3, "B": [1] * 3})
    none = trl.trial(root, spec, pid, run, cap_usd=0)  # aborted before its first pair
    assert none["decision"] == "aborted" and not none["pairs"]
    after = prp.load_proposal(root, pid)
    assert after["untried"] is True
    body = prp.report_body(after, none)
    assert "Nothing measured this change: its trial holds no pair." in body
    assert not re.search(r"\b(better|improves|improved)\b", body, re.I)
    held = trl.trial(root, spec, pid, run)
    assert held["pairs"]
    tried = prp.load_proposal(root, pid)
    assert tried["untried"] is False and "Nothing measured" not in prp.report_body(tried, held)
    prp.save(root, {**tried, "state": "aborted"})
    trl.trial(root, spec, pid, run, cap_usd=0)  # a later trial with no pair takes nothing back
    assert prp.load_proposal(root, pid)["untried"] is False


def test_a_record_written_without_untried_is_filled_from_its_trials(repo: Path, pkg: Path) -> None:
    # LOP-AC6 (LOP-B7), AC 4
    root, _spec, rec = drafted(repo, pkg)
    old = {k: v for k, v in rec.items() if k != "untried"}
    prp.save(root, old)
    trl.save(root, {"trial_id": "t-empty", "proposal_id": rec["proposal_id"], "pairs": []})
    assert prp.load_proposal(root, rec["proposal_id"])["untried"] is True
    trl.save(root, {"trial_id": "t-pair", "proposal_id": rec["proposal_id"], "pairs": [{"result": "tie"}]})
    assert prp.load_proposal(root, rec["proposal_id"])["untried"] is False


def test_a_grader_trial_that_holds_a_pair_leaves_the_proposal_tried(repo: Path, pkg: Path,
                                                                    monkeypatch: pytest.MonkeyPatch) -> None:
    # LOP-AC6 (LOP-B7), AC 4
    from .test_grader_trial_case_set import BRIEF, STANCE, seed

    def score(spec: Any, gate: str, ex: Any, **_kw: Any) -> dict[str, Any]:
        held = cal.usable(spec, gate)[0]
        return {"results": [{"case": u.case.case_id, "statuses": {c: "MET" for c in u.labels}} for u in held],
                "usage": {"cost_usd": 0.0}, "partial": False}

    monkeypatch.setattr(cal, "score", score)
    seed(pkg)
    root = state_root_path(repo)
    spec = load(pkg)
    rec = prp.record(root, spec, CLUSTER, patch(pkg, {BRIEF: STANCE}), author="person", rule=RULE)
    assert prp.load_proposal(root, rec["proposal_id"])["untried"] is True
    out = trl.trial_grader(root, spec, rec["proposal_id"], None, gate="draft")
    assert out["pairs"] and prp.load_proposal(root, rec["proposal_id"])["untried"] is False


def test_judge_graded_target_with_an_unmeasured_judge_spends_nothing(repo: Path, pkg: Path) -> None:  # PRP-AC4
    cases(pkg, 10)
    root, spec, rec = drafted(repo, pkg)
    run = fake_runner({"A": [0] * 10, "B": [1] * 10})
    with pytest.raises(trl.TrialRefused, match="before spend"):
        trl.trial(root, spec, rec["proposal_id"], run, target="gate_pass(draft)")
    assert run.calls == [] and not trl.all_trials(root)


def test_first_pass_yield_of_a_judged_gate_waits_for_its_judge(repo: Path, pkg: Path,
                                                               monkeypatch: pytest.MonkeyPatch) -> None:
    # TGT-AC1, TGT-AC2; AC 3
    from tempergraph.catalog import Catalog
    from tempergraph.cli import improve as cli_improve
    from tempergraph.improve import reliability as rel

    from .test_cli import cli

    cases(pkg, 10)
    root, spec, rec = drafted(repo, pkg)
    run = fake_runner({"A": [0] * 10, "B": [1] * 10})
    with pytest.raises(trl.TrialRefused, match="judge-graded target refused before spend") as err:
        trl.trial(root, spec, rec["proposal_id"], run, target="first_pass_yield(draft)")
    text = str(err.value)
    assert "draft" in text and "run_cost" in text and ("labels grades" in text or "evals bar" in text)
    assert run.calls == [] and not trl.all_trials(root)
    # through the verb: exit 2 and no arm started
    recording = fake_runner({"A": [0] * 10, "B": [1] * 10})
    monkeypatch.setattr(cli_improve, "_arm_runner", lambda env: recording)
    code, _doc, _err = cli(repo, None, "improve", "trial", rec["proposal_id"], "--target", "first_pass_yield(draft)",
                           "--json", catalog=Catalog(specs={spec.name: spec}))
    assert code == 2 and recording.calls == [] and not trl.all_trials(root)
    # a judge that is reliable and accepted is not refused
    monkeypatch.setattr(cal, "has_score", lambda *a, **k: True)
    monkeypatch.setattr(rel, "report", lambda *a, **k: [{"grade": "reliable"}])
    out = trl.trial(root, spec, rec["proposal_id"], run, target="first_pass_yield(draft)")
    assert out["target_metric"] == "first_pass_yield(draft)" and run.calls


def test_first_pass_yield_with_no_unit_waits_for_every_judge_of_the_workflow(repo: Path, pkg: Path) -> None:
    # TGT-AC1; AC 3: the target that names no unit counts the first gate of any unit, so it waits as well
    cases(pkg, 10)
    root, spec, rec = drafted(repo, pkg)
    run = fake_runner({"A": [0] * 10, "B": [1] * 10})
    with pytest.raises(trl.TrialRefused, match="judge-graded target refused before spend") as err:
        trl.trial(root, spec, rec["proposal_id"], run, target="first_pass_yield")
    assert "run_cost" in str(err.value) and run.calls == [] and not trl.all_trials(root)


def test_targets_of_a_gate_with_no_judge_are_not_refused_for_a_judge(repo: Path, pkg: Path,
                                                                     monkeypatch: pytest.MonkeyPatch) -> None:
    # TGT-AC3; AC 3
    monkeypatch.setattr(cal, "judged_gates", lambda spec: [])
    cases(pkg, 10)
    root, spec, rec = drafted(repo, pkg)
    for target in ("first_pass_yield(draft)", "run_cost"):
        prp.save(root, rec)  # back to drafted
        out = trl.trial(root, spec, rec["proposal_id"], fake_runner({"A": [0] * 10, "B": [1] * 10}), target=target)
        assert out["target_metric"] == target and out["decision"]
    prp.save(root, rec)
    with pytest.raises(trl.TrialRefused) as err:  # its own calibration check, not a judge's grade or state
        trl.trial(root, spec, rec["proposal_id"], fake_runner({"A": [0], "B": [1]}), target="label_agreement(draft)")
    assert "judge-graded" not in str(err.value)


def test_a_trial_with_no_target_takes_the_default_of_its_proposal(repo: Path, pkg: Path,
                                                                  monkeypatch: pytest.MonkeyPatch) -> None:
    # TGT-AC4; AC 4
    cases(pkg, 10)
    root, spec, rec = drafted(repo, pkg)
    ok = {"A": [0] * 10, "B": [1] * 10}
    out = trl.trial(root, spec, rec["proposal_id"], fake_runner(ok))
    assert out["target_metric"] == "run_cost"  # the unit's gate has a judge
    prp.save(root, rec)
    rec["cluster"] = {**rec["cluster"], "unit": None}
    prp.save(root, rec)
    out = trl.trial(root, spec, rec["proposal_id"], fake_runner(ok))
    assert out["target_metric"] == "run_cost"  # no unit named
    prp.save(root, rec)
    rec["cluster"] = {**rec["cluster"], "unit": "draft"}
    prp.save(root, rec)
    monkeypatch.setattr(cal, "judged_gates", lambda spec: [])
    out = trl.trial(root, spec, rec["proposal_id"], fake_runner(ok))
    assert out["target_metric"] == "first_pass_yield(draft)"
    monkeypatch.undo()
    prp.save(root, rec)
    seen: list[str] = []

    def grader(root: Path, spec: Any, pid: str, ex: Any, *, gate: str, now: Any = None) -> dict[str, Any]:
        seen.append(gate)
        return {"target_metric": f"label_agreement({gate})"}

    monkeypatch.setattr(trl, "trial_grader", grader)
    rec["side"] = "grader"
    prp.save(root, rec)
    out = trl.trial(root, spec, rec["proposal_id"], fake_runner(ok), judge_executor=object())
    assert out["target_metric"] == "label_agreement(draft)" and seen == ["draft"]


def test_refusals_before_spend(repo: Path, pkg: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # PRP-B16, PRP-B17, PRP-B20, PRP-B7, PRP-B8
    root, spec, rec = drafted(repo, pkg)
    run = fake_runner({"A": [0], "B": [1]})
    (pkg / "evals" / "cases.json").write_text(json.dumps({"cases": []}))
    with pytest.raises(trl.TrialRefused, match="no reviewed case set"):
        trl.trial(root, spec, rec["proposal_id"], run)
    cases(pkg, 3)
    monkeypatch.setattr(trl, "month_spend", lambda *a, **k: 10_000.0)
    with pytest.raises(trl.TrialRefused, match="monthly trial cap"):
        trl.trial(root, spec, rec["proposal_id"], run, limits={"monthly_trial_cap_usd": 500.0})
    assert run.calls == []


def test_in_sample_case_is_reported_apart(repo: Path, pkg: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # PRP-B17, PRP-AC5; AC 5
    monkeypatch.setattr(cal, "judged_gates", lambda spec: [])  # a unit with no judge
    cases(pkg, 10, harvested_from="release-notes/T-1")
    root, spec, rec = drafted(repo, pkg)
    out = trl.trial(root, spec, rec["proposal_id"], fake_runner({"A": [0] * 10, "B": [1] * 10}))
    assert out["pairs"][0]["in_sample"] and out["counts"]["in_sample"] == 1 and out["counts"]["wins"] == 9


def test_aa_records_the_noise_floor(repo: Path, pkg: Path) -> None:  # PRP-B18, PRP-B19, PRP-B20 noise floor
    cases(pkg, 4)
    root, spec, _ = drafted(repo, pkg)
    flip = {"n": 0}

    def run(spec_: Any, case: Any, arm: str, tid: str) -> list[dict[str, Any]]:
        flip["n"] += 1
        code = 3 if case.case_id in ("k0", "k1", "k2") and arm == "A2" else 0
        return [{"kind": "run_exit", "exit_code": code, "cost": {"reported": 0.5}}]

    out = trl.aa(root, spec, run)
    assert out["noise_floor"] == 0.75
    _, digest = trl.case_set(spec)
    assert trl.noise_floor(root, spec.name, digest) == 0.75
    got = trl.decide(pairs(9, 1, 0), HOLD, 0.75)
    assert "noisy_case_set" in got["warnings"]


def test_trial_cases_start_at_their_base(repo: Path) -> None:  # WTR-B21 `ref:` base, ADR `first-release-is-simple-trusted-workflows-on-one-machine` S4
    first = git(repo, "rev-parse", "HEAD").strip()
    (repo / "later.md").write_text("later\n")
    git(repo, "add", "later.md")
    git(repo, "commit", "-q", "-m", "later")
    ex = standin("claude", steps=[DRAFT, REVIEW], judges=[judge(), judge()])
    out = go(repo, ex, task="R-1", flags={"run.worktree.base": f"ref:{first}"})
    assert out.exit_code is ExitCode.FINISHED, out.message
    ws = next(r for r in records(repo, "R-1") if r["kind"] == "workspace")
    assert ws["base_commit"] == first
    assert not (Path(ws["path"]) / "later.md").exists()
    bad = go(repo, standin("claude"), task="R-2", flags={"run.worktree.base": "ref:no-such-ref"})
    assert bad.exit_code is ExitCode.USAGE and bad.reason == "base_unresolved"


def test_child_runs_are_dry_trial_threads(repo: Path) -> None:  # PRP-AC6
    from .fixtures.workflows import two_step

    ex = standin("claude", steps=[DRAFT, REVIEW], judges=[judge(), judge()])
    reg = __import__("tempergraph.executors.registry", fromlist=["Registry"]).Registry()
    reg.register(ex)
    runner = trl.ChildRuns(repo=repo, registry=reg,
                           settings=lambda rs: dataclasses.replace(rs, sleep=lambda s: None))
    recs = runner(two_step(), trl.TrialCase(case_id="k0", base="HEAD", request="notes"), "A", "t1")
    started = next(r for r in recs if r["kind"] == "run_started")
    assert started["origin"] == "trial" and started.get("dry_run") is True
    seg = [json.loads(x) for x in (state_root_path(repo) / "ledger.jsonl").read_text().splitlines()
           if '"run_segment"' in x]
    assert seg and all(s["origin"] == "trial" for s in seg)
