"""The loop's own proposals in every mode, under the day's limit (spec `loop-own-proposals`, LOP; PRP-AC17).

Stand-in sessions and `MemoryCodeHost` only: no model session and no real code host."""

from __future__ import annotations

import dataclasses
import json
import re
import shutil
from pathlib import Path
from typing import Any

import pytest

from tempergraph import detach
from tempergraph.catalog import Catalog
from tempergraph.contracts import SessionRequest, SessionResult
from tempergraph.durability import lock as durability_lock
from tempergraph.executors.standins import answer, standin
from tempergraph.improve import autonomy, cause_ids, child, record
from tempergraph.improve import calibration as cal
from tempergraph.improve import proposals as prp
from tempergraph.improve import trials as trl
from tempergraph.improve.codehost import LOOP_LABEL, CodeHostError, GhCodeHost, MemoryCodeHost
from tempergraph.package.loader import load
from tempergraph.store.layout import home_path, now_iso, state_root_path

from .conftest import SRC
from .fixtures.packages import minimal_package
from .test_cli import cli
from .test_grader_trial_case_set import BRIEF, STANCE, seed
from .test_proposals import CLUSTER, PROMPT, RULE, git, patch
from .test_run import registry

WF = "release-notes"
SPECS = SRC.parents[2] / "docs" / "specs"


@pytest.fixture
def pkg(repo: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.delenv("TEMPERGRAPH_AUTONOMY", raising=False)
    monkeypatch.setenv("TEMPERGRAPH_LOOP", "detached")
    monkeypatch.setattr(detach, "start", lambda *a, **k: True)
    root = minimal_package(repo / "workflows")
    doc = json.loads((root / "tempergraph.json").read_text())  # the level is set, never taken from the default
    (root / "tempergraph.json").write_text(json.dumps({**doc, "improvement": {**doc.get("improvement", {}),
                                                                              "autonomy": "propose"}}))
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "package")
    return root


def with_origin(repo: Path, tmp_path: Path) -> None:
    remote = tmp_path / "origin.git"
    git(tmp_path, "init", "-q", "--bare", str(remote))
    git(repo, "remote", "add", "origin", str(remote))
    git(repo, "push", "-q", "origin", "main")  # LOP-B14: the commit a proposal starts from is at the remote


def finding(repo: Path, task: str, cause: str = "retries_spent") -> None:
    record.append_findings(state_root_path(repo), WF, task, f"{WF}/{task}", [{
        "kind": "finding", "thread": f"{WF}/{task}", "workflow": WF, "unit": "draft", "cause": cause,
        "class": "fault", "side": "workflow", "count": 1, "fingerprint": "fp", "at": now_iso()}])


def ticket(repo: Path, pkg: Path, **over: Any) -> dict[str, Any]:
    return {"ticket_id": "t1", "thread": f"{WF}/T-1", "workflow": WF, "task_id": "T-1", "mode": "dev",
            "state_root": str(state_root_path(repo)), "autonomy": "propose", "dry_run": False,
            "package_root": str(pkg), "executor": "claude", "fingerprints": ["fp"], **over}


def spent(repo: Path, usd: float) -> None:
    root = state_root_path(repo)
    root.mkdir(parents=True, exist_ok=True)
    with (root / "ledger.jsonl").open("a") as fh:
        fh.write(json.dumps({"ts": now_iso(), "kind": "loop", "workflow": WF, "cost": {"reported": usd}}) + "\n")


def judged(cost: float | None = 0.01, **kw: Any) -> SessionResult:
    block = {"criteria": [{"n": n, "status": "MET", "evidence": "diff:1"} for n in (1, 2, 3)], "gap": False,
             "confidence": 0.75}
    return answer("```json\n" + json.dumps(block) + "\n```", tools=("Read",), cost=cost, **kw)


def drafting(cost: float | None = 0.01, **kw: Any) -> Any:
    def step(req: SessionRequest) -> SessionResult:
        (req.workdir / "prompts" / "draft.md").write_text(PROMPT)
        return answer(f"Changed the template.\nRULE: {RULE}", cost=cost, **kw)

    return step


def proposer(*, step: Any = None, judges: list[Any] | None = None) -> Any:
    return standin("claude", steps=[step or drafting()], judges=judges if judges is not None else [judged()])


def rows(path: Path) -> list[dict[str, Any]]:
    return [json.loads(ln) for ln in path.read_text().splitlines()] if path.is_file() else []


def act(repo: Path, t: dict[str, Any], ex: Any, host: Any = None, name: str = "l.jsonl") -> list[dict[str, Any]]:
    """The proposal step of one ticket; its records."""
    log = state_root_path(repo) / name
    autonomy.act(t, registry(ex), host or MemoryCodeHost(), log)
    return rows(log)


def skips(recs: list[dict[str, Any]]) -> list[tuple[str, str]]:
    return [(r["step"], r["reason"]) for r in recs if r["kind"] == "loop_skipped"]


def saved(repo: Path) -> list[dict[str, Any]]:
    folder = prp.proposals_dir(state_root_path(repo))
    return [json.loads(p.read_text()) for p in sorted(folder.glob("*.json"))] if folder.is_dir() else []


def finished_run(repo: Path, pkg: Path, task: str, ex: Any, host: MemoryCodeHost, mode: str = "dev",
                 **hand: Any) -> list[dict[str, Any]]:
    """A final exit of the package's workflow with one finding, handed to the loop child, which then drains it."""
    finding(repo, task)
    summary = {"lenses": {"friction": True}, "fault_fingerprints": ["fp"], "fingerprints": ["fp"],
               "outcome_fingerprints": []}
    spec = dataclasses.replace(load(pkg), improvement_mode=mode)
    path = child.hand_off(state_root_path(repo), spec, task, f"{WF}/{task}", summary, dry_run=False,
                          judge_executor="claude", home=home_path(), **hand)
    assert path is not None
    doc = json.loads(path.read_text())
    doc.pop("artifact", None)
    path.write_text(json.dumps({**doc, "review": "off"}))
    child.drain(registry=registry(ex), host=lambda: host)
    return rows(child.loop_log(state_root_path(repo), WF, task))


def friction(req: Any) -> SessionResult:
    return answer('```json\n{"findings": []}\n```', session_id="loop")


# -- one proposal and one draft pull request a day ---------------------------------------------------------------

def test_lop_ac1_a_dev_run_with_no_level_proposes_once_a_day(repo: Path, pkg: Path, tmp_path: Path) -> None:
    # LOP-AC1 (PRP-B23, LOP-B2, LOP-B3), AC 1, AC 7
    with_origin(repo, tmp_path)
    ex = standin("claude", steps=[drafting()], judges=[friction, judged(), friction])
    host = MemoryCodeHost()
    finished_run(repo, pkg, "T-1", ex, host)
    (rec,) = saved(repo)
    assert rec["author"] == "loop" and rec["state"] == "opened"
    assert len(host.pulls) == 1 and host.pulls[0]["draft"] is True
    second = finished_run(repo, pkg, "T-2", ex, host)
    assert [c.kind for c in ex.calls].count("step") == 1 and len(host.pulls) == 1 and len(saved(repo)) == 1
    assert skips(second) == [("propose", "live_proposal")]


@pytest.mark.parametrize("how", ["variable", "setting"])
@pytest.mark.parametrize("level", ["record", "file"])
def test_prp_ac17_record_and_file_switch_proposing_off(repo: Path, pkg: Path, monkeypatch: pytest.MonkeyPatch,
                                                       how: str, level: str) -> None:
    # PRP-AC17 (PRP-B11, PRP-B31, PRP-B32), AC 2
    spec = load(pkg)
    code, doc, err = cli(repo, None, "improve", "backlog", WF, "--json", catalog=Catalog(specs={WF: spec}))
    assert code == 0 and doc["autonomy"] == {WF: "propose"}, err
    setting: dict[str, Any] = {}
    if how == "variable":
        monkeypatch.setenv("TEMPERGRAPH_AUTONOMY", level)
    else:
        setting = {"loop_autonomy": level}
    ex = standin("claude", judges=[friction])
    recs = finished_run(repo, pkg, "T-1", ex, MemoryCodeHost(), **setting)
    assert [c.kind for c in ex.calls if c.kind == "step"] == [] and saved(repo) == []
    assert ("propose", "level") in skips(recs)


# -- the day's limit ---------------------------------------------------------------------------------------------

@pytest.mark.parametrize("mode", ["dev", "stable"])
def test_lop_ac2_a_day_without_room_starts_no_proposer(repo: Path, pkg: Path, mode: str) -> None:
    # LOP-AC2 (LOP-B1), AC 3: a limit in force is one a person gave (here 50 USD, with 5 USD of room needed); 46 spent
    spent(repo, 46.0)
    ex = standin("claude", judges=[friction])
    recs = finished_run(repo, pkg, "T-1", ex, MemoryCodeHost(), mode=mode, daily_cap_usd=50.0,
                        limits={"loop_min_room_usd": 5.0})
    assert [s for s in skips(recs) if s[0] == "propose"] == [("propose", "daily_cap")]
    assert [c.kind for c in ex.calls if c.kind == "step"] == [] and saved(repo) == []


def test_lop_ac2_a_stable_run_with_no_limit_given_starts_the_proposer_after_46_usd(repo: Path, pkg: Path) -> None:
    # LOP-AC2 (LOP-B1), AC 1: stable mode has no built-in daily limit
    spent(repo, 46.0)
    ex = standin("claude", steps=[drafting()], judges=[friction, judged(), friction])
    recs = finished_run(repo, pkg, "T-1", ex, MemoryCodeHost(), mode="stable")
    assert ("propose", "daily_cap") not in skips(recs)
    assert [c.kind for c in ex.calls].count("step") == 1 and [p["author"] for p in saved(repo)] == ["loop"]


def test_lop_ac2_no_limit_is_in_force_in_dev_mode_with_none_set(repo: Path, pkg: Path) -> None:
    # LOP-AC2 (LOP-B1): 500 USD spent and the proposer still runs, with no cost cap on any of its sessions
    spent(repo, 500.0)
    finding(repo, "T-1")
    caps, ex = capturing()
    act(repo, ticket(repo, pkg), ex)
    assert caps == [None, None] and [p["author"] for p in saved(repo)] == ["loop"]


def at_trial(repo: Path, pkg: Path) -> None:
    """The package declares autonomy `trial`."""
    manifest = pkg / "tempergraph.json"
    doc = json.loads(manifest.read_text())
    manifest.write_text(json.dumps({**doc, "improvement": {**(doc.get("improvement") or {}), "autonomy": "trial"}}))
    git(repo, "commit", "-q", "-am", "at trial")


@pytest.mark.parametrize(("judge_usd", "trial_cap"), [(46.0, None), (30.0, 20.0)])
def test_lop_ac2_what_this_loop_child_has_spent_counts_against_the_day(
        repo: Path, pkg: Path, monkeypatch: pytest.MonkeyPatch, judge_usd: float, trial_cap: float | None) -> None:
    # LOP-AC2 (LOP-B1, LOP-B5), AC 3: the child's own judge is paid before its ledger row is written
    at_trial(repo, pkg)
    seen: list[float] = []

    def trial(root: Path, spec: Any, pid: str, run_arm: Any, **kw: Any) -> dict[str, Any]:
        seen.append(kw["cap_usd"])
        return {"trial_id": "tr1", "proposal_id": pid, "workflow": WF, "at": now_iso(), "decision": "not_shown",
                "spend": {"total": 0.0}}

    monkeypatch.setattr(trl, "trial", trial)

    def dear(req: Any) -> SessionResult:
        return answer('```json\n{"findings": []}\n```', session_id="loop", cost=judge_usd)

    ex = standin("claude", steps=[drafting(0.0)], judges=[dear, judged(0.0)])
    recs = finished_run(repo, pkg, "T-1", ex, MemoryCodeHost(), daily_cap_usd=50.0, limits={"loop_min_room_usd": 5.0})
    if trial_cap is None:  # 4 USD of the given 50 is left, and 5 are needed
        assert skips(recs) == [("propose", "daily_cap")] and saved(repo) == []
        assert [c.kind for c in ex.calls if c.kind == "step"] == []
    else:
        assert seen == [pytest.approx(trial_cap)]


def test_lop_ac3_a_workflow_at_file_records_level(repo: Path, pkg: Path) -> None:
    # LOP-AC3 (PRP-B23, LOP-B6), AC 2
    finding(repo, "T-1")
    ex = standin("claude")
    assert skips(act(repo, ticket(repo, pkg, autonomy="file"), ex)) == [("propose", "level")]
    assert not ex.calls


@pytest.mark.parametrize(("cap", "left"), [(50.0, 10.0), (1000.0, None)])
def test_lop_ac4_the_trial_is_capped_at_the_lower_of_the_trial_cap_and_the_day(
        repo: Path, pkg: Path, monkeypatch: pytest.MonkeyPatch, cap: float, left: float | None) -> None:
    # LOP-AC4 (LOP-B4, LOP-B5), AC 6
    finding(repo, "T-1")
    spent(repo, 40.0)
    seen: list[float] = []

    def trial(root: Path, spec: Any, pid: str, run_arm: Any, **kw: Any) -> dict[str, Any]:
        seen.append(kw["cap_usd"])
        return {"trial_id": "tr1", "proposal_id": pid, "workflow": WF, "at": now_iso(), "decision": "not_shown",
                "spend": {"total": 0.0}}

    monkeypatch.setattr(trl, "trial", trial)
    host = MemoryCodeHost()
    per = 200.0  # the trial cap, given
    act(repo, ticket(repo, pkg, autonomy="trial", daily_cap_usd=cap, limits={"trial_cap_usd": per}),
        proposer(step=drafting(0.0), judges=[judged(0.0)]), host)
    assert per > 10 and seen == [pytest.approx(left if left is not None else per)]
    assert not host.pulls


def test_lop_ac4_a_trial_with_no_reviewed_case_is_refused_and_opens_nothing(repo: Path, pkg: Path) -> None:
    # LOP-AC4 (LOP-B4, LOP-B5), AC 6; LOP-AC5 (LOP-B6): the refused trial's one record
    (pkg / "evals" / "cases.json").write_text(json.dumps({"schema_version": 1, "cases": []}))
    manifest = pkg / "tempergraph.json"
    doc = json.loads(manifest.read_text())
    manifest.write_text(json.dumps({**doc, "improvement": {**(doc.get("improvement") or {}), "autonomy": "trial"}}))
    git(repo, "commit", "-q", "-am", "no case, at trial")
    ex = standin("claude", steps=[drafting()], judges=[friction, judged(), friction])
    host = MemoryCodeHost()
    recs = finished_run(repo, pkg, "T-1", ex, host)
    assert [s for s in skips(recs) if s[0] in ("propose", "trial")] == [("trial", "refused")]
    assert [p["author"] for p in saved(repo)] == ["loop"] and not host.pulls


# -- why a run has no proposal (LOP-AC5, AC 5) -------------------------------------------------------------------

def live_proposal(repo: Path, pkg: Path) -> None:
    """A proposal that `propose` itself saved: drafted, its pull request not opened."""
    act(repo, ticket(repo, pkg), proposer(), name="first.jsonl")
    assert [p["state"] for p in saved(repo)] == ["drafted"]


@pytest.mark.parametrize(("reason", "over"), [
    ("level", {"autonomy": "record"}),
    ("dry_run", {"dry_run": True}),
    ("no_package", {"package_root": None}),
    ("daily_cap", {"daily_cap_usd": 1.0}),
    ("no_cluster", {"fingerprints": ["another"]}),
    ("live_proposal", {}),
    ("refused", {}),
])
def test_lop_ac5_each_reason_leaves_one_record(repo: Path, pkg: Path, reason: str, over: dict[str, Any]) -> None:
    # LOP-AC5 (LOP-B6), AC 5
    finding(repo, "T-1")
    if reason == "live_proposal":
        live_proposal(repo, pkg)
    ex = standin("claude")
    if reason == "refused":  # a session that changes nothing: the proposal is not drafted
        ex = standin("claude", steps=[answer("Nothing to change.\nRULE: " + RULE)])
    if reason == "daily_cap":
        spent(repo, 2.0)
    assert skips(act(repo, ticket(repo, pkg, **over), ex)) == [("propose", reason)]


def dies(req: SessionRequest) -> SessionResult:
    raise RuntimeError("the session died")


def fails_after_editing(req: SessionRequest) -> SessionResult:
    """A session that says it failed, with an edit already made."""
    return dataclasses.replace(drafting(0.5)(req), ok=False)


@pytest.mark.parametrize(("step", "counted"), [(dies, 0.0), (fails_after_editing, 0.5)], ids=["raises", "returns"])
def test_lop_ac5_a_proposer_session_that_fails_records_error(
        repo: Path, pkg: Path, tmp_path: Path, step: Any, counted: float) -> None:
    # LOP-AC5 (LOP-B6), AC 5: whether the session raises or returns its failure, nothing is judged or opened
    with_origin(repo, tmp_path)
    finding(repo, "T-1")
    ex, host = standin("claude", steps=[step], judges=[judged()]), MemoryCodeHost()
    child.process({**ticket(repo, pkg), "issue_repository": "acme/release-notes", "review": "off",
                   "lenses": {"friction": False, "outcome": False}}, registry(ex), host)
    assert skips(rows(child.loop_log(state_root_path(repo), WF, "T-1"))) == [("propose", "error")]
    assert [c.kind for c in ex.calls] == ["step"] and not host.pulls
    assert [p["state"] for p in saved(repo)] == ["refused"]
    assert autonomy.day_spend(state_root_path(repo), WF) == counted


def test_lop_ac15_a_second_child_waits_for_the_first_and_looks_again(repo: Path, pkg: Path) -> None:
    # LOP-AC15 (LOP-B2): the second child waits for the lock, then finds the cause live and starts no session
    import threading
    import time

    finding(repo, "T-1")
    ex = proposer()
    lock = state_root_path(repo) / "locks" / "loop-proposal" / f"{WF}.lock"
    done: list[list[tuple[str, str]]] = []
    with durability_lock.exclusive(lock):
        worker = threading.Thread(target=lambda: done.append(skips(act(repo, ticket(repo, pkg), ex))))
        worker.start()
        time.sleep(0.5)
        assert worker.is_alive() and not ex.calls  # waiting, not skipping
        (real,) = prp.clusters(state_root_path(repo), WF)  # the first child's proposal, made while this one waits
        made = prp.propose(state_root_path(repo), load(pkg), real, proposer(), author="loop")
        assert made["state"] == "drafted" and prp.proposal_cluster(made) == real["cluster_id"]
    worker.join(timeout=120)
    assert not worker.is_alive() and done == [[("propose", "live_proposal")]] and not ex.calls


def test_lop_ac15_two_children_that_start_together_leave_one_proposal_for_a_cause(repo: Path, pkg: Path) -> None:
    # LOP-AC15 (LOP-B2)
    import threading

    finding(repo, "T-1")
    ex = proposer()
    out: list[Any] = []
    threads = [threading.Thread(target=lambda n=n: out.append(act(repo, ticket(repo, pkg), ex, name=f"{n}.jsonl")))
               for n in "ab"]
    [t.start() for t in threads]
    [t.join(timeout=300) for t in threads]
    assert [c.kind for c in ex.calls].count("step") == 1 and len(saved(repo)) == 1


def unmet() -> SessionResult:
    block = {"criteria": [{"n": n, "status": "UNMET", "evidence": "diff:1"} for n in (1, 2, 3)], "gap": False,
             "confidence": 0.75}
    return answer("```json\n" + json.dumps(block) + "\n```", tools=("Read",))


@pytest.mark.parametrize(("state", "extra", "reason"), [
    ("drafted", {}, "live_proposal"), ("trialling", {}, "live_proposal"), ("shown_better", {}, "live_proposal"),
    ("opened", {"pr_state": "open"}, "live_proposal"),
    ("opened", {"pr_state": "closed"}, "live_proposal"),  # closed without a merge stays `opened` (PRP open question)
    ("merged", {}, "nothing_new")])
def test_lop_ac16_a_cause_with_a_proposal_that_propose_saved_is_passed_over(
        repo: Path, pkg: Path, state: str, extra: dict[str, Any], reason: str) -> None:
    # LOP-AC16 (LOP-B2, LOP-B15): the record is the one `propose` saved, its state moved as the engine moves it
    finding(repo, "T-1")
    act(repo, ticket(repo, pkg), proposer(), name="first.jsonl")
    (rec,) = saved(repo)
    assert prp.proposal_cluster(rec) == prp.clusters(state_root_path(repo), WF)[0]["cluster_id"]
    prp.save(state_root_path(repo), {**rec, "state": state, **extra})
    again = standin("claude")
    assert skips(act(repo, ticket(repo, pkg), again, name="again.jsonl")) == [("propose", reason)]
    assert not again.calls


def refused_by_the_judge(repo: Path, pkg: Path) -> None:
    finding(repo, "T-1")
    act(repo, ticket(repo, pkg), proposer(judges=[unmet()]), name="first.jsonl")
    assert [(p["state"], p["refusal"]) for p in saved(repo)] == [("refused", "judge_not_met")]


def test_lop_ac16_a_cause_refused_with_nothing_new_is_not_proposed_again_after_each_run(repo: Path, pkg: Path) -> None:
    # LOP-AC16 (LOP-B15): without this the top cause would be proposed and refused after every run
    refused_by_the_judge(repo, pkg)
    for n in range(3):
        again = standin("claude")
        recs = act(repo, ticket(repo, pkg), again, name=f"run{n}.jsonl")
        assert skips(recs) == [("propose", "nothing_new")] and not again.calls
    assert len(saved(repo)) == 1


def test_lop_ac16_a_further_sighting_of_the_same_finding_is_no_change(repo: Path, pkg: Path) -> None:
    # LOP-AC16 (LOP-B15)
    refused_by_the_judge(repo, pkg)
    finding(repo, "T-2")
    assert skips(act(repo, ticket(repo, pkg), standin("claude"), name="b.jsonl")) == [("propose", "nothing_new")]


@pytest.mark.parametrize("what", ["finding", "package", "brief"])
def test_lop_ac16_a_cause_refused_is_proposed_again_when_something_it_reads_changed(
        repo: Path, pkg: Path, monkeypatch: pytest.MonkeyPatch, what: str) -> None:
    # LOP-AC16 (LOP-B15)
    refused_by_the_judge(repo, pkg)
    prints = ["fp"]
    if what == "finding":
        other_cluster(repo, "fp2", "retries_spent")  # the same cause at the same unit: one more finding in it
        prints = ["fp", "fp2"]
    if what == "package":
        (pkg / "prompts" / "draft.md").write_text(PROMPT + "\nMore.\n")
        git(repo, "commit", "-q", "-am", "package moved")
    if what == "brief":
        monkeypatch.setattr(prp, "brief_version", lambda: "a newer brief")
    ex = proposer()
    recs = act(repo, ticket(repo, pkg, fingerprints=prints), ex, name="b.jsonl")
    assert [c.kind for c in ex.calls].count("step") == 1 and ("propose", "nothing_new") not in skips(recs)


def test_lop_ac16_a_change_elsewhere_in_the_package_brings_no_cause_back(repo: Path, pkg: Path) -> None:
    # LOP-AC16 (LOP-B15): the evidence is what the cause's unit reads, not the whole package
    refused_by_the_judge(repo, pkg)
    (pkg / "README.md").write_text("a note that no unit reads\n")
    (pkg / "other").mkdir()
    (pkg / "other" / "x.txt").write_text("nor this\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "elsewhere")
    again = standin("claude")
    assert skips(act(repo, ticket(repo, pkg), again, name="b.jsonl")) == [("propose", "nothing_new")] and not again.calls


def other_cluster(repo: Path, fingerprint: str, cause: str, unit: str = "draft") -> None:
    record.append_findings(state_root_path(repo), WF, "T-1", f"{WF}/T-1", [{
        "kind": "finding", "thread": f"{WF}/T-1", "workflow": WF, "unit": unit, "cause": cause,
        "class": "fault", "side": "workflow", "count": 1, "fingerprint": fingerprint, "at": now_iso()}])


def test_lop_ac15_each_cause_of_the_run_gets_a_proposal_with_no_limit(repo: Path, pkg: Path) -> None:
    # LOP-AC15 (LOP-B2): three causes, best ranked first, one after the other
    finding(repo, "T-1")
    other_cluster(repo, "fp2", "tool_thrash")
    other_cluster(repo, "fp3", "judge_blocked")
    steps = [drafting(), drafting(), drafting()]
    ex = standin("claude", steps=steps, judges=[judged(), judged(), judged()])
    recs = act(repo, ticket(repo, pkg, fingerprints=["fp", "fp2", "fp3"]), ex)
    assert [c.kind for c in ex.calls].count("step") == 3
    assert len([r for r in recs if r["kind"] == "loop_proposed"]) == 3
    assert len({prp.proposal_cluster(p) for p in saved(repo)}) == 3 and "" not in {prp.proposal_cluster(p) for p in saved(repo)}


# -- what a proposal of the loop spends --------------------------------------------------------------------------

def test_lop_b1_the_days_spend_counts_every_session_of_the_loops_proposal(repo: Path, pkg: Path) -> None:
    # LOP-B1, AC 3
    finding(repo, "T-1")
    ex = proposer(step=drafting(0.5), judges=[judged(None, model="claude-sonnet-4-5", tokens=(1000, 500))])
    act(repo, ticket(repo, pkg, autonomy="propose"), ex)
    (rec,) = saved(repo)
    assert rec["author"] == "loop"
    assert rec["spend"]["sessions"] == 2 and rec["spend"]["reported"] == 0.5 and rec["spend"]["estimated"] > 0
    assert autonomy.day_spend(state_root_path(repo), WF) == pytest.approx(0.5 + rec["spend"]["estimated"])


def test_lop_b1_a_judge_session_that_fails_leaves_the_spend_counted(repo: Path, pkg: Path) -> None:
    # LOP-B1, PRP-B23, AC 3
    finding(repo, "T-1")

    def broken(req: Any) -> Any:
        raise RuntimeError("the judge died")

    with pytest.raises(RuntimeError):
        act(repo, ticket(repo, pkg), proposer(step=drafting(0.5), judges=[broken]))
    (rec,) = saved(repo)
    assert rec["author"] == "loop" and autonomy.day_spend(state_root_path(repo), WF) == 0.5


def not_text(req: SessionRequest) -> SessionResult:
    (req.workdir / "prompts" / "draft.md").write_bytes(b"\xff\xfe not text\n")  # the diff cannot be read
    return answer(f"Changed.\nRULE: {RULE}", cost=0.5)


@pytest.mark.parametrize(("step", "counted"), [(not_text, 0.5), (dies, 0.0)], ids=["after", "during"])
def test_lop_b1_a_proposer_that_breaks_leaves_its_spend_and_takes_the_day(
        repo: Path, pkg: Path, step: Any, counted: float) -> None:
    # LOP-B1, LOP-B2, AC 3: a raise during or after the proposer session loses neither
    left = repo.parent / f"{repo.name}.worktrees" / "improve--old.evals"  # PCI-B18: the record names it
    left.mkdir(parents=True)
    finding(repo, "T-1")
    with pytest.raises((RuntimeError, UnicodeDecodeError)):
        act(repo, ticket(repo, pkg), standin("claude", steps=[step]))
    assert autonomy.day_spend(state_root_path(repo), WF) == counted
    (rec,) = saved(repo)
    assert rec["author"] == "loop" and rec["state"] == "refused"
    assert [e["path"] for e in rec["leftover_evals"]] == [str(left)]
    assert rec["refusal"] == "proposer_not_finished"  # the environment's reason: the next run may try again
    assert not [r for r in skips(act(repo, ticket(repo, pkg), proposer(), name="again.jsonl")) if r[1] != "refused"]
    assert [p["state"] for p in saved(repo) if p["proposal_id"] != rec["proposal_id"]] == ["drafted"]


@pytest.mark.parametrize("ends", ["passes", "dies"])
def test_lop_ac11_a_proposal_no_judge_has_passed_is_neither_listed_nor_opened_nor_trialled(repo: Path, pkg: Path,
                                                                             ends: str) -> None:
    # LOP-AC11 (LOP-B12), AC 4: while its judge runs, and after a judge session that fails
    finding(repo, "T-1")
    root = state_root_path(repo)
    host = MemoryCodeHost()
    seen: list[Any] = []

    def look() -> None:
        code, doc, err = cli(repo, None, "attention", "--json", catalog=Catalog(specs={WF: load(pkg)}))
        assert code == 0, err
        (rec,) = saved(repo)
        with pytest.raises(prp.ProposalError):
            prp.open_pr(root, load(pkg), rec["proposal_id"], host, push=False)
        with pytest.raises(trl.TrialRefused):
            trl.trial(root, load(pkg), rec["proposal_id"], trl.ChildRuns(repo=root.parent, registry=registry(ex)))
        seen.append(doc["proposals"])

    def judge(req: Any) -> SessionResult:
        look()
        if ends == "dies":
            raise RuntimeError("the judge died")
        return judged()

    ex = proposer(judges=[judge])
    if ends == "dies":
        with pytest.raises(RuntimeError):
            act(repo, ticket(repo, pkg), ex, host)
        look()  # the record stays as it was while the judge ran
        assert seen == [[], []]
    else:
        act(repo, ticket(repo, pkg), ex, host)  # no origin to push to: the passed proposal stays drafted
        assert seen == [[]] and saved(repo)[0]["state"] == "drafted"
    assert not host.pulls


def test_lop_b5_a_grader_trial_under_a_cap_shares_it_between_its_arms(
        repo: Path, pkg: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # LOP-B5, AC 6
    seed(pkg)
    seen: list[float | None] = []

    def score(spec: Any, gate: str, ex: Any, *, cap_usd: float | None = None, **_kw: Any) -> dict[str, Any]:
        seen.append(cap_usd)
        us = cal.usable(spec, gate)[0]
        return {"results": [{"case": u.case.case_id, "statuses": {c: "MET" for c in u.labels}} for u in us],
                "usage": {"cost_usd": 12.0}, "partial": len(seen) == 2}

    monkeypatch.setattr(cal, "score", score)
    root, spec = state_root_path(repo), load(pkg)
    rec = prp.record(root, spec, CLUSTER, patch(pkg, {BRIEF: STANCE}), author="person", rule=RULE)
    out = trl.trial(root, spec, rec["proposal_id"], None, cap_usd=30.0, judge_executor=object())  # type: ignore[arg-type]
    assert seen == [30.0, 18.0] and out["decision"] == "aborted"


# -- a pull request that cannot open, and the proposal that waits -----------------------------------------------

class Refusing(MemoryCodeHost):
    def create_draft_pr(self, repo: str, head: str, base: str, title: str, body: str, labels: list[str]) -> str:
        raise CodeHostError("no right to open a pull request")


@pytest.mark.parametrize("opens", [True, False])
def test_lop_ac7_the_runs_exit_code_is_the_same_whether_the_pull_request_opens(
        repo: Path, pkg: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, opens: bool) -> None:
    # LOP-AC7 (LOP-B9), AC 4: the loop runs inside the command here, so its failure could reach the exit code
    with_origin(repo, tmp_path)
    monkeypatch.setenv("TEMPERGRAPH_LOOP", "inline")
    host = MemoryCodeHost() if opens else Refusing()

    def run_step(req: SessionRequest) -> SessionResult:
        (req.workdir / "notes.md").write_text("# Added\n# Changed\n# Fixed\n# Removed\n")
        return answer("Wrote notes.md\nARTIFACT notes: notes.md")

    ex = standin("claude", steps=[run_step, drafting()], judges=[judged(), judged(), judged()])
    drain = child.drain

    def with_a_finding(**kw: Any) -> list[dict[str, Any]]:
        for path in child.tickets_dir(home_path()).glob("*.json"):  # a clean run has nothing to propose from
            doc = json.loads(path.read_text())
            doc.pop("artifact", None)
            path.write_text(json.dumps({**doc, "review": "off", "fingerprints": ["fp"],
                                        "lenses": {"friction": False, "outcome": False}}))
        return drain(**kw, host=lambda: host)

    monkeypatch.setattr(child, "drain", with_a_finding)
    finding(repo, "T-0")
    code, _, err = cli(repo, ex, "run", WF, "v1.2", "--task-id", "T-1", catalog=Catalog(specs={WF: load(pkg)}))
    assert code == 0, err
    (opened,) = [r for r in rows(child.loop_log(state_root_path(repo), WF, "T-1")) if r["kind"] == "loop_opened"]
    assert bool(opened["pull_request"]) is opens


class Unreachable(MemoryCodeHost):
    """Answers every read and cannot be reached to open a pull request (LOP-AC7)."""

    def create_draft_pr(self, repo: str, head: str, base: str, title: str, body: str, labels: list[str]) -> str:
        raise CodeHostError("unreachable")


def test_lop_ac7_with_no_gh_the_run_ends_with_its_exit_unchanged_and_drafts_nothing(
        repo: Path, pkg: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # LOP-AC7 (LOP-B9, LOP-B21): the reads for the look cannot be made, so no proposal is drafted
    with_origin(repo, tmp_path)
    monkeypatch.setattr(shutil, "which", lambda name, *a, **k: None if name == "gh" else f"/usr/bin/{name}")
    finding(repo, "T-1")
    ex = proposer()
    out = child.process({**ticket(repo, pkg), "issue_repository": "acme/release-notes", "review": "off",
                         "lenses": {"friction": False, "outcome": False}}, registry(ex), GhCodeHost())
    recs = rows(child.loop_log(state_root_path(repo), WF, "T-1"))
    assert not ex.calls and saved(repo) == [] and out["acted"]["pull_request"] is None
    assert [s for s in skips(recs) if s[0] == "propose"] == [("propose", "error")]


@pytest.mark.parametrize("how", ["refuses", "unreachable"])
def test_lop_ac7_a_pull_request_that_cannot_open_fails_nothing(repo: Path, pkg: Path, tmp_path: Path,
                                                               how: str) -> None:
    # LOP-AC7 (LOP-B9), AC 4
    with_origin(repo, tmp_path)
    hosts: dict[str, Any] = {"refuses": Refusing(), "unreachable": Unreachable()}
    finding(repo, "T-1")
    out = child.process({**ticket(repo, pkg), "issue_repository": "acme/release-notes", "review": "off",
                         "lenses": {"friction": False, "outcome": False}}, registry(proposer()), hosts[how])
    recs = rows(child.loop_log(state_root_path(repo), WF, "T-1"))
    (opened,) = [r for r in recs if r["kind"] == "loop_opened"]
    assert opened["pull_request"] is None and opened["error"]
    assert [s for s in skips(recs) if s[0] == "propose"] == [] and out["acted"]["pull_request"] is None
    (rec,) = saved(repo)
    assert rec["state"] == "drafted" and not rec.get("pull_request")


@pytest.mark.parametrize(("how", "says"), [("no_checkout", "git repository"), ("no_repository", "issue_repository")])
def test_lop_ac7_nowhere_to_open_it_leaves_the_proposal_waiting(
        repo: Path, pkg: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, how: str, says: str) -> None:
    # LOP-AC7 (LOP-B9), AC 4: no git checkout to push from, or no repository to open it in. The proposer and the
    # package's validation need both, so the drafted proposal stands in for one that lost them
    package = pkg
    if how == "no_checkout":
        package = tmp_path / "outside" / pkg.name
        shutil.copytree(pkg, package)

    def drafted(root: Path, spec: Any, cl: Any, ex: Any, **_kw: Any) -> dict[str, Any]:
        rec = prp.record(root, spec, cl, patch(package, {"prompts/draft.md": PROMPT}), author="loop", rule=RULE)
        if how == "no_repository":
            object.__setattr__(spec, "issue_repository", "")
        return rec

    monkeypatch.setattr(prp, "propose", drafted)
    finding(repo, "T-1")
    recs = act(repo, ticket(repo, package), standin("claude"))
    (opened,) = [r for r in recs if r["kind"] == "loop_opened"]
    assert opened["pull_request"] is None and says in opened["error"]
    (rec,) = saved(repo)
    assert rec["state"] == "drafted" and not rec.get("pull_request")


def made(repo: Path, pkg: Path, author: str = "loop", judges: list[Any] | None = None, **over: Any) -> dict[str, Any]:
    """A proposal that `propose` saved, for the cause of finding `fp`, with fields the engine moves later set."""
    root = state_root_path(repo)
    if not prp.clusters(root, WF):
        finding(repo, "T-1")
    ex = proposer(judges=judges)
    rec = prp.propose(root, load(pkg), prp.clusters(root, WF)[0], ex, author=author)
    if over:
        rec = {**prp.load_proposal(root, rec["proposal_id"]), **over}
        prp.save(root, rec)
    return rec


def test_lop_ac8_attention_lists_the_loops_waiting_proposals(repo: Path, pkg: Path, tmp_path: Path) -> None:
    # LOP-AC8 (LOP-B10), AC 4
    with_origin(repo, tmp_path)
    spec = load(pkg)
    catalog = Catalog(specs={WF: spec})
    root = state_root_path(repo)

    def listing() -> tuple[dict[str, Any], str]:
        code, doc, err = cli(repo, None, "attention", "--json", catalog=catalog)
        assert code == 0, err
        code, text, err = cli(repo, None, "attention", catalog=catalog)
        assert code == 0, err
        return doc, str(text)

    doc, text = listing()
    assert doc["proposals"] == [] and "Nothing is waiting" in text
    finding(repo, "T-1")
    act(repo, ticket(repo, pkg), proposer(), Refusing())
    (rec,) = saved(repo)
    pid = rec["proposal_id"]
    older = made(repo, pkg, at="2026-01-01T00:00:00+00:00", state="shown_better", untried=False)
    made(repo, pkg, author="proposer")  # a person's proposal is not listed
    made(repo, pkg, judges=[unmet()])  # refused by its judge
    made(repo, pkg, pull_request="https://example.test/a/b/pull/1", state="opened")
    (prp.proposals_dir(root) / "p-broken.json").write_text("{not json")
    before = {p: p.read_bytes() for p in root.rglob("*") if p.is_file()}
    doc, text = listing()
    assert {p: p.read_bytes() for p in root.rglob("*") if p.is_file()} == before  # nothing written
    assert [p["id"] for p in doc["proposals"]] == [older["proposal_id"], pid]  # oldest first
    got = doc["proposals"][1]
    assert got["workflow"] == WF and got["untried"] is True and got["age_s"] >= 0
    assert got["command"] == f"tempergraph improve open {pid}" and got["state_root"] == str(root)
    assert doc["proposals"][0]["untried"] is False
    assert "Nothing is waiting" not in text and doc["items"] == []
    for line in (got["command"], f"tempergraph improve open {older['proposal_id']}", "untried", "shown_better", "drafted"):
        assert line in text
    oid = older["proposal_id"]
    ages = {p: ln for ln in text.splitlines() for p in (oid, pid) if ln.split()[1:2] == ["proposal"] and p in ln}
    assert re.fullmatch(r"\d+h\d\dm", ages[oid].split()[0])  # the text form holds the age
    assert re.fullmatch(r"\d+m", ages[pid].split()[0])
    prp.save(root, {**prp.load_proposal(root, oid), "state": "opened"})
    assert prp.open_pr(root, spec, pid, MemoryCodeHost())["state"] == "opened"
    doc, text = listing()
    assert doc["proposals"] == [] and "improve open" not in text


# -- the report counts why nothing was proposed -----------------------------------------------------------------

def test_imd_ac11_the_report_counts_why_the_loop_proposed_nothing(repo: Path, pkg: Path) -> None:
    # IMD-AC11 (IMD-B22, IMD-B33), AC 5
    root = state_root_path(repo)
    catalog = Catalog(specs={WF: load(pkg)})
    old = "2020-01-01T00:00:00+00:00"

    def report() -> tuple[dict[str, Any], str]:
        code, doc, err = cli(repo, None, "report", "--loop", "30d", "--json", catalog=catalog)
        assert code == 0, err
        code, text, err = cli(repo, None, "report", "--loop", "30d", catalog=catalog)
        assert code == 0, err
        (entry,) = [w for w in doc["workflows"] if w["workflow"] == WF]
        return entry, str(text)

    log = child.loop_log(root, WF, "T-1")
    log.parent.mkdir(parents=True)
    log.write_text("")
    entry, text = report()
    assert entry["proposal_skips"] == {} and "proposals skipped" not in text
    lines = [("propose", "nothing_new"), ("propose", "nothing_new"), ("propose", "level"), ("trial", "refused"),
             ("judges", "daily_cap"), ("trial_comment", "error"), ("pull_request_read", "error")]
    recs = [{"ts": now_iso(), "kind": "loop_skipped", "step": step, "reason": reason} for step, reason in lines]
    recs.append({"ts": old, "kind": "loop_skipped", "step": "propose", "reason": "no_cluster"})
    log.write_text("".join(json.dumps(r) + "\n" for r in recs))
    finding(repo, "T-1")
    made(repo, pkg)
    made(repo, pkg, author="proposer")
    entry, text = report()
    assert entry["proposal_skips"] == {"level": 1, "nothing_new": 2, "refused": 1}
    assert entry["funnel"]["proposals"] == 2 and entry["funnel"]["by_loop"] == 1
    assert "proposals 2 (1 by the loop)" in text
    assert "  proposals skipped: level 1, nothing_new 2, refused 1\n" in text
    made(repo, pkg, judges=[unmet()])
    made(repo, pkg, state="merged")
    made(repo, pkg, state="opened", pr_state="closed", spend={"sessions": 1, "reported": 2.0, "estimated": 0.0})
    entry, text = report()  # IMD-AC12 (IMD-B34)
    vol = entry["proposal_volume"]
    assert vol["refused"] == {"judge_not_met": 1} and vol["drafted"] == 4 and vol["merged"] == 1
    assert vol["closed_unmerged"] == 1 and vol["opened"] == 2 and vol["cost_usd"] >= 2.0
    assert "  volume: causes seen " in text and "refused judge_not_met 1" in text


# -- a level that cannot be read does no more than file (PRP-B32), what leaves the machine (LOP-B11) -------------

def declare(pkg: Path, level: Any) -> None:
    doc = json.loads((pkg / "tempergraph.json").read_text())
    doc["improvement"] = {**doc.get("improvement", {}), "autonomy": level}
    (pkg / "tempergraph.json").write_text(json.dumps(doc))


def test_lop_ac12_a_package_that_declares_no_level_is_at_file(repo: Path, pkg: Path) -> None:
    # LOP-AC12 (LOP-B13, PRP-B32): the default, kept as released until equal root causes are recognised
    doc = json.loads((pkg / "tempergraph.json").read_text())
    doc["improvement"].pop("autonomy")
    (pkg / "tempergraph.json").write_text(json.dumps(doc))
    spec = load(pkg)
    assert prp.autonomy(spec) == "file" and prp.unreadable_level(spec) == []
    code, out, err = cli(repo, None, "improve", "backlog", WF, "--json", catalog=Catalog(specs={WF: spec}))
    assert code == 0 and out["autonomy"] == {WF: "file"}, err


@pytest.mark.parametrize("level", ["Propose", "proposed", "", 3, ["propose"]])
def test_lop_ac12_a_declared_level_that_names_none_is_file(pkg: Path, level: Any) -> None:
    # LOP-AC12 (LOP-B13): the spelling of a level never does more than filing
    declare(pkg, level)
    spec = load(pkg)
    assert prp.autonomy(spec) == "file" and prp.unreadable_level(spec) == ["declared"]
    assert prp.autonomy(spec, "trial") == "file"  # a machine never raises it


def test_lop_ac12_a_package_file_that_cannot_be_read_is_file(pkg: Path) -> None:
    # LOP-AC12 (LOP-B13)
    spec = load(pkg)
    (pkg / "tempergraph.json").write_text("{not json")
    assert prp.autonomy(spec) == "file" and prp.unreadable_level(spec) == ["declared"]


@pytest.mark.parametrize("declared", [None, "trial", "propose", "file"])
def test_lop_ac12_a_machine_value_that_names_none_lowers_to_file(pkg: Path, declared: str | None) -> None:
    # LOP-AC12 (LOP-B13): a misspelled `TEMPERGRAPH_AUTONOMY`
    if declared:
        declare(pkg, declared)
    spec = load(pkg)
    assert prp.autonomy(spec, "recrod") == "file" and prp.unreadable_level(spec, "recrod") == ["machine"]
    assert prp.unreadable_level(spec, "record") == [] and prp.unreadable_level(spec, "") == []
    assert prp.autonomy(spec, "") == (declared or "propose")  # an empty variable is no variable


def test_lop_ac12_the_loop_says_once_that_it_read_file(repo: Path, pkg: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # LOP-AC12 (LOP-B13): one record of the step, naming the source, and no proposer session
    monkeypatch.setenv("TEMPERGRAPH_AUTONOMY", "propoes")
    ex = standin("claude", judges=[friction])
    recs = finished_run(repo, pkg, "T-1", ex, MemoryCodeHost())
    assert [c.kind for c in ex.calls if c.kind == "step"] == [] and saved(repo) == []
    (one,) = [r for r in recs if r["kind"] == "loop_skipped" and r.get("step") == "propose"]
    assert one["reason"] == "level" and one["unreadable"] == ["machine"]


def test_lop_ac9_a_record_that_cannot_be_read_blocks_nothing_and_is_counted(repo: Path, pkg: Path) -> None:
    # LOP-AC9 (LOP-B2): what it holds is not known, so it is named, and the loop goes on
    finding(repo, "T-1")
    folder = prp.proposals_dir(state_root_path(repo))
    folder.mkdir(parents=True)
    (folder / "broken.json").write_text("{not json")
    (folder / "newer.json").write_text(json.dumps({"schema_version": 99, "proposal_id": "n1", "workflow": WF}))
    recs = act(repo, ticket(repo, pkg), proposer())
    (note,) = [r for r in recs if r.get("reason") == "unreadable_record"]
    assert note["count"] == 2 and [r["kind"] for r in recs].count("loop_proposed") == 1


def test_lop_ac9_the_utc_day_bounds_what_a_limit_counts(repo: Path, pkg: Path) -> None:
    # LOP-AC9 (LOP-B1): the day is the UTC date, whatever the machine's own clock says
    import datetime as dt

    root = state_root_path(repo)
    prp.save(root, {"schema_version": 1, "proposal_id": "old", "workflow": WF, "author": "loop", "state": "refused",
                    "at": "2026-12-23T23:59:59.000Z", "spend": {"sessions": 1, "reported": 49.0, "estimated": 0.0}})
    now = dt.datetime(2026, 12, 24, 0, 0, 1, tzinfo=dt.UTC)
    assert autonomy.day_spend(root, WF, now) == 0.0
    assert autonomy.day_spend(root, WF, now - dt.timedelta(seconds=5)) == 49.0


def test_lop_ac9_attention_survives_a_proposal_written_by_a_newer_engine(repo: Path, pkg: Path) -> None:
    # LOP-AC9 (LOP-B10): a record that cannot be read is left out, it does not stop `attention`
    from tempergraph.observe.attention import waiting_proposals

    root = state_root_path(repo)
    folder = prp.proposals_dir(root)
    folder.mkdir(parents=True)
    (folder / "n1.json").write_text(json.dumps({"schema_version": 99, "proposal_id": "n1"}))
    (folder / "n2.json").write_text("{not json")
    assert waiting_proposals(root, 0.0) == []


def test_lop_ac10_a_rule_that_copies_the_runs_words_is_refused_literal(repo: Path, pkg: Path) -> None:
    # LOP-AC10 (LOP-B11, SEC-B9): the rule sentence is in the pull request's text and the commit message
    root = state_root_path(repo)
    evidence = root / "runs" / WF / "T-1" / "evidence"
    evidence.mkdir(parents=True)
    (evidence / "record.json").write_text(json.dumps({"request": {"request": "orchid ledger quartz velvet harbor"}}))
    spec = load(pkg)
    ok = prp.record(root, spec, CLUSTER, patch(pkg, {"prompts/draft.md": PROMPT}), author="loop", rule=RULE)
    assert ok["state"] == "drafted"
    bad = prp.record(root, spec, CLUSTER, patch(pkg, {"prompts/draft.md": PROMPT}), author="loop",
                     rule="Never repeat the orchid ledger quartz velvet again.")
    assert bad["state"] == "refused" and bad["refusal"] == "literal"
    assert bad["literal_hits"][0]["file"] == "rule" and "orchid" not in json.dumps(bad)


# -- what a proposal publishes (LOP-B14) and what a session may spend (LOP-B1) ----------------------------------

def remote_of(repo: Path, tmp_path: Path, *, push_main: bool = True) -> Path:
    remote = tmp_path / "origin.git"
    git(tmp_path, "init", "-q", "--bare", str(remote))
    git(repo, "remote", "add", "origin", str(remote))
    if push_main:
        git(repo, "push", "-q", "origin", "main")
    return remote


def remote_refs(remote: Path) -> str:
    return git(remote, "for-each-ref", "--format=%(refname) %(objectname)")


def drafted_by_loop(repo: Path, pkg: Path) -> dict[str, Any]:
    rec = prp.propose(state_root_path(repo), load(pkg), CLUSTER, proposer(), author="loop")
    assert rec["state"] == "drafted", {k: rec.get(k) for k in ("refusal", "validation", "outside")}
    return rec


def local_commit(repo: Path, name: str = "local.txt") -> None:
    (repo / name).write_text("work\n")
    git(repo, "add", name)
    git(repo, "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-q", "-m", name)


def open_it(repo: Path, pkg: Path, rec: dict[str, Any], host: MemoryCodeHost) -> dict[str, Any]:
    return prp.open_pr(state_root_path(repo), load(pkg), rec["proposal_id"], host)


def test_lop_ac13_a_checkout_at_the_default_branch_bases_on_it(repo: Path, pkg: Path, tmp_path: Path) -> None:
    # LOP-AC13 (LOP-B14)
    remote = remote_of(repo, tmp_path)
    before = remote_refs(remote)
    rec, host = drafted_by_loop(repo, pkg), MemoryCodeHost()
    out = open_it(repo, pkg, rec, host)
    assert out["state"] == "opened" and host.pulls[0]["base"] == "main"
    added = set(remote_refs(remote).splitlines()) - set(before.splitlines())
    assert [ln.split()[0] for ln in added] == [f"refs/heads/{rec['branch']}"]
    assert git(remote, "rev-list", "--count", f"main..{rec['branch']}").strip() == "1"


def test_lop_ac13_a_pushed_work_branch_ahead_of_the_default_is_the_base(repo: Path, pkg: Path, tmp_path: Path) -> None:
    # LOP-AC13 (LOP-B14)
    remote = remote_of(repo, tmp_path)
    git(repo, "checkout", "-q", "-b", "work")
    local_commit(repo)
    git(repo, "push", "-q", "origin", "work")
    rec, host = drafted_by_loop(repo, pkg), MemoryCodeHost()
    assert rec["start_branch"] == "work"
    git(repo, "checkout", "-q", "main")  # the checkout moved on since: the proposal remembers where it started
    out = open_it(repo, pkg, rec, host)
    assert out["state"] == "opened" and host.pulls[0]["base"] == "work"
    assert git(remote, "rev-list", "--count", f"work..{rec['branch']}").strip() == "1"
    assert git(remote, "diff", "--name-only", f"work..{rec['branch']}").split() == ["workflows/release-notes/prompts/draft.md"]


@pytest.mark.parametrize("how", ["unpushed", "detached", "stale_tracking_ref", "unreachable", "no_remote"])
def test_lop_ac13_nothing_is_pushed_or_opened_when_the_start_is_not_at_the_remote(
        repo: Path, pkg: Path, tmp_path: Path, how: str) -> None:
    # LOP-AC13 (LOP-B14, LOP-B10): the refs of the remote before and after are the same
    remote = remote_of(repo, tmp_path, push_main=how != "no_remote") if how != "no_remote" else None
    if how in ("unpushed", "stale_tracking_ref"):
        git(repo, "checkout", "-q", "-b", "work")
    if how == "detached":
        git(repo, "checkout", "-q", "--detach")
    if how != "no_remote":
        local_commit(repo)
    if how == "stale_tracking_ref":  # a tracking ref that claims the commit is at the remote
        git(repo, "update-ref", "refs/remotes/origin/work", git(repo, "rev-parse", "HEAD").strip())
    rec, host = drafted_by_loop(repo, pkg), MemoryCodeHost()
    if how == "unreachable":
        git(repo, "remote", "set-url", "origin", str(tmp_path / "gone.git"))
    before = remote_refs(remote) if remote else ""
    with pytest.raises(prp.ProposalError) as exc:
        open_it(repo, pkg, rec, host)
    assert not host.pulls and (remote_refs(remote) if remote else "") == before
    want = {"unreachable": "remote_unreachable", "no_remote": "no_remote"}.get(how, "start_not_at_remote")
    assert prp.load_proposal(state_root_path(repo), rec["proposal_id"])["publish_blocked"] == want
    assert "nothing was pushed" in str(exc.value) and (how in ("unreachable", "no_remote") or "push" in str(exc.value))
    code, doc, err = cli(repo, None, "attention", "--json", catalog=Catalog(specs={WF: load(pkg)}))
    assert code == 0, err
    assert [(p["id"], p["blocked"]) for p in doc["proposals"]] == [(rec["proposal_id"], want)]


def test_lop_ac13_the_loop_that_cannot_publish_leaves_its_exit_and_the_remote_alone(
        repo: Path, pkg: Path, tmp_path: Path) -> None:
    # LOP-AC13 (LOP-B14): the loop's own step, at `propose`
    remote = remote_of(repo, tmp_path)
    git(repo, "checkout", "-q", "-b", "work")
    local_commit(repo)
    before = remote_refs(remote)
    finding(repo, "T-1")
    host = MemoryCodeHost()
    recs = act(repo, ticket(repo, pkg), proposer(), host)
    (opened,) = [r for r in recs if r["kind"] == "loop_opened"]
    assert opened["pull_request"] is None and "nothing was pushed" in opened["error"]
    assert remote_refs(remote) == before and not host.pulls
    (rec,) = saved(repo)
    assert rec["state"] == "drafted" and rec["publish_blocked"] == "start_not_at_remote"


def test_lop_ac13_an_uncommitted_change_of_the_checkout_is_in_no_proposal(repo: Path, pkg: Path, tmp_path: Path) -> None:
    # LOP-AC13 (LOP-B14): the proposal is made from the last commit, so a dirty checkout publishes nothing of it
    remote = remote_of(repo, tmp_path)
    (repo / "README.md").write_text("scratch\nSECRET-UNCOMMITTED\n")
    (repo / "untracked-secret.txt").write_text("SECRET-UNTRACKED\n")
    rec, host = drafted_by_loop(repo, pkg), MemoryCodeHost()
    open_it(repo, pkg, rec, host)
    tree = git(remote, "ls-tree", "-r", "--name-only", rec["branch"]).split()
    assert "untracked-secret.txt" not in tree
    assert "SECRET" not in git(remote, "show", f"{rec['branch']}:README.md")
    assert "SECRET" not in git(remote, "log", "-p", f"main..{rec['branch']}")
    (pkg / "prompts" / "draft.md").write_text("changed but not committed\n")  # a package edit: nothing is made
    with pytest.raises(prp.ProposalError, match="Nothing was spent"):
        prp.propose(state_root_path(repo), load(pkg), CLUSTER, proposer(), author="loop")


def capturing() -> tuple[list[Any], Any]:
    caps: list[Any] = []

    def step(req: SessionRequest) -> SessionResult:
        caps.append(req.options.cost_cap_usd)
        (req.workdir / "prompts" / "draft.md").write_text(PROMPT)
        return answer(f"Changed the template.\nRULE: {RULE}", cost=7.0)

    def judge(req: SessionRequest) -> SessionResult:
        caps.append(req.options.cost_cap_usd)
        return judged(cost=1.0)

    return caps, standin("claude", steps=[step], judges=[judge])


def test_lop_ac14_each_session_of_the_loops_proposal_is_capped_at_what_the_day_leaves(repo: Path, pkg: Path) -> None:
    # LOP-AC14 (LOP-B1)
    finding(repo, "T-1")
    spent(repo, 40.0)
    caps, ex = capturing()
    act(repo, ticket(repo, pkg, daily_cap_usd=50.0), ex)
    assert caps == [pytest.approx(10.0), pytest.approx(3.0)]


def test_lop_ac14_a_judge_with_nothing_left_does_not_start(repo: Path, pkg: Path) -> None:
    # LOP-AC14 (LOP-B1): the proposer session spent what the day left
    finding(repo, "T-1")
    spent(repo, 43.0)
    caps, ex = capturing()
    with pytest.raises(prp.ProposalError):  # the existing failed-session path: the child records `error`
        act(repo, ticket(repo, pkg, daily_cap_usd=50.0), ex, name="a.jsonl")  # the step spends 7 of the 7 left
    assert caps == [pytest.approx(7.0)] and [c.kind for c in ex.calls] == ["step"]
    (rec,) = saved(repo)
    assert rec["state"] == "refused" and rec["refusal"] == "judge_not_run"
    assert autonomy.day_spend(state_root_path(repo), WF) == pytest.approx(43.0 + 7.0)


def test_lop_ac14_an_executor_that_takes_no_cap_starts_no_proposer(repo: Path, pkg: Path) -> None:
    # LOP-AC14 (LOP-B1, LOP-B6)
    finding(repo, "T-1")
    ex = standin("antigravity")
    recs = act(repo, ticket(repo, pkg, executor="antigravity", daily_cap_usd=50.0), ex)
    assert skips(recs) == [("propose", "no_cap")] and not ex.calls and saved(repo) == []


def test_lop_ac14_a_persons_proposal_holds_no_cap(repo: Path, pkg: Path) -> None:
    # LOP-AC14 (LOP-B1)
    caps, ex = capturing()
    prp.propose(state_root_path(repo), load(pkg), CLUSTER, ex)
    assert caps == [None, None]


# -- what a session reserves, what fails twice, what cannot be applied, who waits (LOP-B1, LOP-B2, LOP-B15 to B17) --

KILL = """
import json, os, signal, sys
from tempergraph.executors.registry import Registry
from tempergraph.executors.standins import standin
from tempergraph.improve import autonomy
from tempergraph.improve.codehost import MemoryCodeHost

def step(req):
    os.kill(os.getpid(), signal.SIGKILL)

reg = Registry()
reg.register(standin("claude", steps=[step]))
autonomy.act(json.loads(sys.argv[1]), reg, MemoryCodeHost(), sys.argv[2])
"""


def test_lop_ac17_a_proposer_that_is_killed_keeps_its_reservation_for_the_day(repo: Path, pkg: Path, tmp_path: Path) -> None:
    # LOP-AC17 (LOP-B1): a limit in force, a child killed in the proposer session
    import subprocess
    import sys

    finding(repo, "T-1")
    spent(repo, 10.0)
    t = ticket(repo, pkg, daily_cap_usd=50.0)
    proc = subprocess.run([sys.executable, "-c", KILL, json.dumps(t), str(tmp_path / "k.jsonl")],
                          capture_output=True, text=True, timeout=300)
    assert proc.returncode == -9, proc.stderr
    (rec,) = saved(repo)
    assert rec["refusal"] == "proposer_not_finished" and rec["reserved_usd"] == pytest.approx(40.0)
    assert autonomy.day_spend(state_root_path(repo), WF) == pytest.approx(50.0)  # 10 spent, 40 reserved
    again = standin("claude")
    assert skips(act(repo, t, again, name="next.jsonl")) == [("propose", "daily_cap")] and not again.calls


def test_lop_ac17_a_session_that_ends_replaces_its_reservation_by_its_cost(repo: Path, pkg: Path) -> None:
    # LOP-AC17 (LOP-B1): the day counts the reservation while the session runs, and the real cost after
    finding(repo, "T-1")
    seen: list[float] = []
    root = state_root_path(repo)

    def step(req: SessionRequest) -> SessionResult:
        seen.append(autonomy.day_spend(root, WF))
        return dataclasses.replace(drafting(0.5)(req))

    ex = standin("claude", steps=[step], judges=[judged(0.25)])
    act(repo, ticket(repo, pkg, daily_cap_usd=50.0), ex)
    (rec,) = saved(repo)
    assert seen == [pytest.approx(50.0)] and "reserved_usd" not in rec
    assert autonomy.day_spend(root, WF) == pytest.approx(0.75)


def test_lop_ac17_a_trial_in_flight_counts_its_cap_as_spent(repo: Path, pkg: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # LOP-AC17 (LOP-B1, LOP-B5): a second child reads the room while the trial runs
    at_trial(repo, pkg)
    finding(repo, "T-1")
    root = state_root_path(repo)
    seen: list[float] = []

    def watching(root_: Path, spec: Any, pid: str, run_arm: Any, **kw: Any) -> dict[str, Any]:
        seen.append(autonomy.day_spend(root, WF))
        return {"trial_id": "tr1", "proposal_id": pid, "workflow": WF, "at": now_iso(), "decision": "not_shown",
                "spend": {"total": 0.0}}

    monkeypatch.setattr(trl, "trial", watching)
    act(repo, ticket(repo, pkg, autonomy="trial", daily_cap_usd=50.0), proposer())
    assert seen and 49.9 < seen[0] <= 50.0  # the trial's cap, what the day left, counts as spent while it runs
    assert all("reserved_usd" not in p for p in saved(repo))


def test_lop_ac18_a_proposer_that_fails_the_same_way_twice_waits_for_something_new(repo: Path, pkg: Path) -> None:
    # LOP-AC18 (LOP-B15): no limit in force; the failure of the environment is tried twice
    finding(repo, "T-1")
    starts: list[int] = []

    def timeout(req: SessionRequest) -> SessionResult:
        starts.append(1)
        raise RuntimeError("the session timed out")

    def run(name: str, **over: Any) -> list[tuple[str, str]]:
        ex = standin("claude", steps=[timeout])
        try:
            return skips(act(repo, ticket(repo, pkg, **over), ex, name=name))
        except RuntimeError:
            return []

    assert run("1.jsonl") == [] and run("2.jsonl") == [] and len(starts) == 2  # tried at each of the first two runs
    assert run("3.jsonl") == [("propose", "failed_again")] and len(starts) == 2
    assert run("4.jsonl") == [("propose", "failed_again")] and len(starts) == 2
    other_cluster(repo, "fp2", "retries_spent")  # one more finding in the cause: something new
    run("5.jsonl", fingerprints=["fp", "fp2"])
    assert len(starts) == 3
    assert all(p["refusal"] == "proposer_not_finished" and p["worktree"] and p["branch"] for p in saved(repo))


def test_lop_ac19_a_package_that_differs_from_its_commit_starts_no_proposer(repo: Path, pkg: Path) -> None:
    # LOP-AC19 (LOP-B16): known before any spend; the next run with a clean package proposes
    finding(repo, "T-1")
    (pkg / "prompts" / "draft.md").write_text("an edit not committed yet\n")
    ex = proposer()
    assert skips(act(repo, ticket(repo, pkg), ex, name="a.jsonl")) == [("propose", "package_dirty")] and not ex.calls
    with pytest.raises(prp.ProposalError, match="package_dirty"):  # a person's `improve propose` says the same
        prp.propose(state_root_path(repo), load(pkg), CLUSTER, ex)
    assert not ex.calls and saved(repo) == []
    git(repo, "commit", "-q", "-am", "the edit")
    skips(act(repo, ticket(repo, pkg), ex, name="b.jsonl"))
    assert [c.kind for c in ex.calls].count("step") == 1


def test_lop_ac20_a_third_child_hands_its_findings_to_the_one_that_waits(repo: Path, pkg: Path) -> None:
    # LOP-AC20 (LOP-B2): no finding is lost and no more than two children of a workflow stay
    import threading
    import time

    finding(repo, "T-1")
    other_cluster(repo, "fp3", "judge_blocked")
    ex = standin("claude", steps=[drafting(), drafting()], judges=[judged(), judged()])
    lockdir = state_root_path(repo) / "locks" / "loop-proposal"
    out: dict[str, Any] = {}
    with durability_lock.exclusive(lockdir / f"{WF}.lock"):
        waiter = threading.Thread(target=lambda: out.update(a=skips(act(repo, ticket(repo, pkg), ex, name="a.jsonl"))))
        waiter.start()
        time.sleep(1.0)
        third = skips(act(repo, ticket(repo, pkg, fingerprints=["fp3"]), ex, name="c.jsonl"))
        assert third == [("propose", "waiting_child")] and waiter.is_alive() and not ex.calls
        assert json.loads((lockdir / f"{WF}.pending.json").read_text()) == ["fp3"]
    waiter.join(timeout=300)
    assert not waiter.is_alive() and not (lockdir / f"{WF}.pending.json").exists()
    assert [c.kind for c in ex.calls].count("step") == 2  # the waiter's own cause and the third child's
    assert len({prp.proposal_cluster(p) for p in saved(repo)}) == 2


def test_imd_ac14_a_finding_that_arrives_during_the_pass_is_proposed_for(
        repo: Path, pkg: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # IMD-AC14 (IMD-B38)
    """A run that ends while the pass proposes hands its findings over; the clusters the pass kept do not hold them."""
    finding(repo, "T-1")
    lockdir = state_root_path(repo) / "locks" / "loop-proposal"
    real = prp.propose
    arrived: list[int] = []

    def propose(*a: Any, **k: Any) -> Any:
        if not arrived:
            arrived.append(1)
            other_cluster(repo, "fp3", "judge_blocked")  # recorded by a run that ended meanwhile
            lockdir.mkdir(parents=True, exist_ok=True)
            (lockdir / f"{WF}.pending.json").write_text(json.dumps(["fp3"]))
        return real(*a, **k)

    monkeypatch.setattr(prp, "propose", propose)
    ex = standin("claude", steps=[drafting(), drafting()], judges=[judged(), judged()])
    act(repo, ticket(repo, pkg), ex)
    assert [c.kind for c in ex.calls].count("step") == 2
    assert len({prp.proposal_cluster(p) for p in saved(repo)}) == 2


def test_lop_ac21_a_record_without_a_unit_digest_is_proposed_for_once_more(repo: Path, pkg: Path) -> None:
    # LOP-AC21 (LOP-B15): an old refused record compares as different
    refused_by_the_judge(repo, pkg)
    (rec,) = saved(repo)
    old = {k: v for k, v in rec.items() if k != "unit_digest"}
    prp.save(state_root_path(repo), old)
    ex = proposer()
    act(repo, ticket(repo, pkg), ex, name="b.jsonl")
    assert [c.kind for c in ex.calls].count("step") == 1


def test_lop_b15_a_judge_fault_cause_is_proposed_for_again_when_the_judge_of_its_gate_changes(
        repo: Path, pkg: Path) -> None:
    """LOP-B15, JFF-B1: a cause of the judge `judge_unread_place:<criterion>` names the gate's unit, whose digest holds
    the judge's stance and brief, so a refused cause is proposed for again once the package's judge file changed."""
    cluster = {**CLUSTER, "cause": "judge_unread_place:c-file", "unit": "draft"}
    before = prp.evidence_now(cluster, load(pkg))
    (pkg / "judges" / "draft.md").write_text("# Stance\n\nVerify the notes against the changes.\n\n# Brief\n\n"
                                              "Open notes.md before you grade.\n")
    after = prp.evidence_now(cluster, load(pkg))
    assert before[0] != after[0] and before[1:] == after[1:]  # only the unit's digest moved


def test_lop_ac10_a_person_is_told_which_words_matched_and_the_record_holds_none(repo: Path, pkg: Path) -> None:
    # LOP-AC10 (LOP-B11): the words are on the returned value for a terminal, never on disk
    root = state_root_path(repo)
    evidence = root / "runs" / WF / "T-1" / "evidence"
    evidence.mkdir(parents=True)
    (evidence / "record.json").write_text(json.dumps({"request": {"request": "orchid ledger quartz velvet harbor"}}))
    spec = load(pkg)
    for author, told in (("proposer", True), ("loop", False)):
        got = prp.record(root, spec, CLUSTER, patch(pkg, {"prompts/draft.md": PROMPT}), author=author,
                         rule="Never repeat the orchid ledger quartz velvet again.")
        assert got["refusal"] == "literal" and ("matched_words" in got) is told
        assert "orchid" not in (prp.proposals_dir(root) / f"{got['proposal_id']}.json").read_text()


def test_lop_ac22_the_cause_of_a_defect_record_is_proposed_for_by_the_next_ordinary_run(repo: Path, pkg: Path) -> None:
    # LOP-AC22 (LOP-B18): the pass of a record starts no session (PPD-B20); the cluster it makes is a cause like another
    from tempergraph.improve import defects

    root = state_root_path(repo)
    fnd = defects.finding({"unit": "draft", "defect_kind": "stray_file", "criterion": "c1", "run_ended_at": now_iso(),
                           "writer": "person", "id": "d1", "workflow_version": "0.1.0"}, f"{WF}/T-1", WF)
    record.append_findings(root, WF, "T-1", f"{WF}/T-1", [fnd])
    (cl,) = prp.clusters(root, WF)
    assert cl["writer"] == {"person": 1, "agent": 0}
    ex = standin("claude", steps=[])
    ticket_of_the_pass = ticket(repo, pkg, fingerprints=[fnd["fingerprint"]], lenses={"defect": True})
    child.process({**ticket_of_the_pass, "review": "off"}, registry(ex), MemoryCodeHost())
    assert not ex.calls and saved(repo) == []  # the pass of the record: no session, no proposer
    run = proposer()
    recs = act(repo, ticket(repo, pkg, fingerprints=["another"]), run, name="ordinary.jsonl")  # an ordinary run
    assert [c.kind for c in run.calls].count("step") == 1 and ("propose", "no_cluster") not in skips(recs)
    (rec,) = saved(repo)
    assert prp.proposal_cluster(rec) == cl["cluster_id"] and rec["author"] == "loop"


# -- a cause that live work already covers (LOP-B17, LOP-B19 to LOP-B21; AC 8) ----------------------------------

ISSUES = "acme/release-notes"
CAUSE = cause_ids.cause_key({"side": "workflow", "workflow": WF, "cause": "retries_spent"})


def loop_issue(host: MemoryCodeHost, number: int, state: str = "open", **over: Any) -> None:
    host.issues.append({"repo": ISSUES, "number": number, "title": "loop", "body": cause_ids.line(CAUSE) + "\n",
                        "labels": [LOOP_LABEL], "state": state, "url": f"https://example.test/{ISSUES}/issues/{number}",
                        **over})


def persons_issue(host: MemoryCodeHost, number: int, body: str, state: str = "open") -> None:
    host.issues.append({"repo": ISSUES, "number": number, "title": "mine", "body": body, "labels": ["bug"],
                        "state": state, "url": f"https://example.test/{ISSUES}/issues/{number}"})


def proposal_elsewhere(repo: Path, state: str = "drafted") -> None:
    """A proposal of the same cause at another unit, as an earlier engine saved it (no cause key on it)."""
    prp.save(state_root_path(repo), {"schema_version": 1, "proposal_id": "p-other", "workflow": WF, "state": state,
                                     "author": "person", "cluster_id": "elsewhere", "at": now_iso(),
                                     "cluster": {"side": "workflow", "cause": "retries_spent", "unit": "other"}})


def passed_over(recs: list[dict[str, Any]]) -> dict[str, Any]:
    (one,) = [r for r in recs if r["kind"] == "loop_skipped" and r.get("step") == "propose"]
    return one


def test_lop_ac23_a_live_proposal_at_another_unit_stops_the_proposer(repo: Path, pkg: Path) -> None:
    # LOP-AC23 (LOP-B17), AC 8
    finding(repo, "T-1")
    proposal_elsewhere(repo)
    ex = proposer()
    one = passed_over(act(repo, ticket(repo, pkg), ex, MemoryCodeHost()))
    assert one["reason"] == "work_exists" and one["cluster"] and not ex.calls
    assert [p["proposal_id"] for p in saved(repo)] == ["p-other"]
    again = proposer()  # a proposal that ended (merged) is no live work
    proposal_elsewhere(repo, "merged")
    act(repo, ticket(repo, pkg), again, MemoryCodeHost(), name="m.jsonl")
    assert [c.kind for c in again.calls].count("step") == 1


def test_lop_ac23_an_open_pull_request_that_names_the_causes_open_issue_stops_the_proposer(
        repo: Path, pkg: Path) -> None:
    # LOP-AC23 (LOP-B17), AC 8
    finding(repo, "T-1")
    host = MemoryCodeHost()
    loop_issue(host, 7)
    host.pulls.append({"repo": ISSUES, "number": 3, "title": "A fix", "body": "Fixes #7.", "state": "open"})
    ex = proposer()
    one = passed_over(act(repo, ticket(repo, pkg), ex, host))
    assert one["reason"] == "work_exists" and one["found"]["pull_requests"] == [3] and not ex.calls
    host.pulls[0]["state"] = "closed"  # a closed pull request is no live work
    done = proposer()
    act(repo, ticket(repo, pkg), done, host, name="b.jsonl")
    assert [c.kind for c in done.calls].count("step") == 1


@pytest.mark.parametrize("how", ["bind_line", "bound_target"])
def test_lop_ac24_anothers_open_issue_stops_the_proposer(repo: Path, pkg: Path, how: str) -> None:
    # LOP-AC24 (LOP-B19), AC 8: nobody is assigned to the issue in either case
    finding(repo, "T-1")
    host = MemoryCodeHost()
    if how == "bind_line":
        persons_issue(host, 9, f"tempergraph:bind={WF}/retries_spent\n")
    else:  # the loop's issue was closed as a duplicate of a person's open issue
        loop_issue(host, 5, "closed", state_reason="not_planned", closed_at="2026-01-01T00:00:00+00:00")
        host.add_comment(ISSUES, 5, "duplicate of #9", "person", "2026-01-02T00:00:00+00:00")
        persons_issue(host, 9, "A fault somebody tracks.\n")
    ex = proposer()
    one = passed_over(act(repo, ticket(repo, pkg), ex, host))
    assert one["reason"] == "work_exists" and one["found"]["issues"] == [9] and not ex.calls


def test_lop_ac24_the_loops_own_open_issue_stops_nothing_and_is_linked(repo: Path, pkg: Path) -> None:
    # LOP-AC24 (LOP-B19), LOP-AC25 (LOP-B20): the drafted proposal names the issue it was drafted beside
    finding(repo, "T-1")
    host = MemoryCodeHost()
    loop_issue(host, 7)
    ex = proposer()
    recs = act(repo, ticket(repo, pkg), ex, host)
    assert [c.kind for c in ex.calls].count("step") == 1 and not [s for s in skips(recs) if s[0] == "propose"]
    (rec,) = saved(repo)
    assert rec["found"]["own_issues"] == [7] and rec["cause_key"] == CAUSE


def test_lop_ac25_a_cause_passed_over_names_the_proposal_and_the_issue_found(repo: Path, pkg: Path) -> None:
    # LOP-AC25 (LOP-B20): the loop's own issue is named with the other work
    finding(repo, "T-1")
    proposal_elsewhere(repo)
    host = MemoryCodeHost()
    loop_issue(host, 7)
    one = passed_over(act(repo, ticket(repo, pkg), proposer(), host))
    assert one["found"]["proposals"] == ["p-other"] and one["found"]["own_issues"] == [7]


def test_lop_ac26_a_read_that_fails_twice_drafts_nothing_and_says_what_it_could_not_read(
        repo: Path, pkg: Path) -> None:
    # LOP-AC26 (LOP-B21)
    finding(repo, "T-1")
    host = MemoryCodeHost(fail_pulls=2)
    ex = proposer()
    recs = act(repo, ticket(repo, pkg), ex, host)
    assert skips(recs) == [("propose", "error")] and not ex.calls and saved(repo) == []
    assert "pull requests" in json.dumps(passed_over(recs))
    retried = proposer()  # one failed read is retried and the look goes on
    act(repo, ticket(repo, pkg), retried, MemoryCodeHost(fail_pulls=1), name="b.jsonl")
    assert [c.kind for c in retried.calls].count("step") == 1


# -- the spec itself (AC 8) --------------------------------------------------------------------------------------

def test_the_spec_is_within_budget_and_each_behaviour_has_a_criterion() -> None:
    # AC 8: the spec of the changed behaviours
    text = (SPECS / "loop-own-proposals.spec.md").read_bytes()
    assert len(text) <= 30720 and len(text.decode().splitlines()) <= 400
    body = text.decode()
    behaviours = re.findall(r"^### (\S+-B\d+)", body, re.M)
    criteria = re.findall(r"^- (LOP-AC\d+) \(([^)]*)\)", body, re.M)
    named = {b.strip() for _, ids in criteria for b in ids.split(",")}
    assert set(behaviours) <= named
    everywhere = [i for p in SPECS.glob("*.spec.md")
                  for i in re.findall(r"^(?:### |- )(LOP-(?:B|AC)\d+)\b", p.read_text(), re.M)]
    assert len(everywhere) == len(set(everywhere))
