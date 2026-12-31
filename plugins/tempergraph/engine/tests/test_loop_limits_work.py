"""The loop's work has no built-in limit (spec `loop-limits`, LLIM; AC 1, AC 6).

With no cap given the loop's reviews, judges, proposals and trials run with no bound, in `dev` and `stable` mode; a
given value bounds them as before. Stand-in sessions only: no model session and no real code host."""

# ruff: noqa: F811 - the fixtures `own_pkg` and `trial_pkg` are imported from the files that define them
from __future__ import annotations

import dataclasses
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

from tempergraph.constants import ExitCode
from tempergraph.executors.standins import standin
from tempergraph.improve import calibration as cal
from tempergraph.improve import proposals as prp
from tempergraph.improve import review
from tempergraph.improve import trials as trl
from tempergraph.improve.codehost import MemoryCodeHost
from tempergraph.package.loader import load
from tempergraph.store.layout import state_root_path

from .fixtures.workflows import two_step
from .test_loop_own_proposals import (
    WF,
    act,
    drafting,
    finding,
    finished_run,
    friction,
    judged,
    proposer,
    saved,
    skips,
    spent,
    ticket,
)
from .test_loop_own_proposals import pkg as own_pkg  # noqa: F401 - a fixture
from .test_proposals import cases, drafted, fake_runner
from .test_proposals import pkg as trial_pkg  # noqa: F401 - a fixture
from .test_review_budget import build_run, reviewer, run_ticket, signal_run, skipped
from .test_run import DRAFT, REVIEW, go, judge, registry
from .test_session_review import d

SIGNALS = [{"unit": "code", "cause": "tool_repeat"}]


def given_none(t: dict[str, Any]) -> dict[str, Any]:
    """The ticket of a run in which a person gave no limit: the shared fixtures of test_review_budget give some."""
    return {k: v for k, v in t.items() if k not in ("limits", "daily_cap_usd")}


# -- (a) reviews: no cap given, the plan is read whole ---------------------------------------------------------

@pytest.mark.parametrize("mode", ["dev", "stable"])
def test_ac1_srv_ac20_reviews_that_pass_todays_run_cap_are_reviewed_whole_with_no_cap(tmp_path: Path, mode: str) -> None:
    # AC 1, AC 6, LLIM-AC4 (LLIM-B4), SRV-AC20 (SRV-B21, SRV-B25): 18 reviews of 0.40 USD are 7.20 USD, over the old $5 dev run cap
    build_run(tmp_path, "W-1", 18)
    t = {**given_none(run_ticket(tmp_path, "W-1", 100.0)), "mode": mode}
    ex = reviewer(0.40, 18)
    out = review.run(t, registry(ex))
    assert out["plan"]["cap_usd"] is None
    assert len(out["plan"]["targets"]) == 18 and len(out["done"]) == 18 and not skipped(out)


def test_ac1_srv_ac20_the_same_run_with_the_cap_given_is_held_as_before(tmp_path: Path) -> None:
    # AC 1, AC 6, SRV-AC20 (SRV-B21, SRV-B25)
    build_run(tmp_path, "W-2", 18)
    t = {**run_ticket(tmp_path, "W-2", 100.0), "limits": {"review_run_cap_usd": 5.0}}
    out = review.run(t, registry(reviewer(0.40, 18)))
    assert out["plan"]["cap_usd"] == 5.0
    assert 0 < len(out["done"]) < 18 and skipped(out)
    assert set(out["done"]).isdisjoint(skipped(out))


def test_srv_ac20_a_given_cap_under_one_review_is_lifted_to_one_review(tmp_path: Path) -> None:
    # SRV-AC20 (SRV-B33): a share of 0.01 of a 0.04 run is a cap of 0.0004 USD; the first review still runs
    build_run(tmp_path, "W-3", 3)
    t = {**run_ticket(tmp_path, "W-3", 0.04), "limits": {"review_run_share": 0.25}}
    out = review.run(t, registry(reviewer(0.01, 3)))
    assert out["plan"]["cap_usd"] > 0.001 and len(out["done"]) >= 1
    assert skipped(out) == [x["session_key"] for x in out["plan"]["targets"]][len(out["done"]):]


def test_srv_ac19_a_given_share_of_0_is_a_cap_of_0_lifted_to_one_review(tmp_path: Path) -> None:
    # SRV-AC19 (SRV-B33): a share of 0 of a 4 USD run is given, so it bounds the plan: one review, the rest `budget`
    build_run(tmp_path, "W-7", 3)
    t = {**run_ticket(tmp_path, "W-7", 4.0), "limits": {"review_run_share": 0}}
    out = review.run(t, registry(reviewer(0.01, 3)))
    assert out["plan"]["cap_usd"] is not None and out["plan"]["cap_usd"] < 0.5
    assert len(out["done"]) == 1 and len(skipped(out)) == 2


def test_srv_ac20_a_signals_plan_keeps_every_session_unless_a_count_is_given(tmp_path: Path) -> None:
    # SRV-AC20 (SRV-B21): stable mode, five sessions with a signal each
    t = given_none(signal_run(tmp_path, "W-4", 5))
    whole = review.plan_for(t)
    assert len(whole["targets"]) == 5 and whole["skipped"] == [] and whole["cap_usd"] is None
    held = review.plan_for({**t, "limits": {"review_max_sessions": 3}})
    assert len(held["targets"]) == 3
    assert [s["reason"] for s in held["skipped"]] == ["budget", "budget"]


def test_srv_ac20_a_limit_given_to_one_run_holds_for_that_run_only(tmp_path: Path) -> None:
    # SRV-AC20 (SRV-B21): limits given in one call, none in the next, in that order, in one process
    t = signal_run(tmp_path, "W-6", 5)  # gives a share, a run cap, three sessions and a daily limit
    held = review.plan_for(t)
    assert len(held["targets"]) == 3 and held["cap_usd"] is not None
    later = review.plan_for(given_none(t))
    assert len(later["targets"]) == 5 and later["skipped"] == [] and later["cap_usd"] is None
    assert review.plan_for(t)["cap_usd"] == held["cap_usd"]


def test_srv_ac20_the_daily_limit_bounds_a_stable_plan_only_where_one_is_given(tmp_path: Path) -> None:
    # SRV-AC20 (SRV-B21, SIL-B20): the day's room is a cap of a stable plan only where a daily limit is given
    t = given_none(signal_run(tmp_path, "W-5", 1))
    assert review.plan_for(t)["cap_usd"] is None
    assert review.plan_for({**t, "daily_cap_usd": 50.0})["cap_usd"] == 50.0
    assert review.plan_for({**t, "daily_cap_usd": 50.0}, room=0.3)["cap_usd"] == 0.3
    assert review.plan({**t, "mode": "dev", "review": "full"}, [d("u0.1.step")])["cap_usd"] is None


def test_llim_ac3_improve_review_honours_a_package_declared_cap_and_a_settings_file_wins_over_it(
        repo: Path, tmp_path: Path) -> None:
    # LLIM-AC3 (LLIM-B2, LLIM-B6): the package's `improvement.review_run_cap_usd` bounds a person's review; a settings
    # file's value ranks above it, as for `improve analyse`
    from tempergraph.catalog import Catalog

    from .test_autonomy import write_setting
    from .test_cli import cli

    ex = standin("claude", steps=[DRAFT, REVIEW], judges=[judge(), judge()])
    base = dataclasses.replace(two_step(), session_review="off")
    assert go(repo, ex, spec=base, task="V-8").exit_code is ExitCode.FINISHED
    pkg = tmp_path / "pkg"
    pkg.mkdir()
    (pkg / "tempergraph.json").write_text(json.dumps({"improvement": {"review_run_cap_usd": 2.0}}))
    cat = Catalog(specs={"demo": dataclasses.replace(base, package_root=pkg)})

    code, doc, err = cli(repo, standin("claude"), "improve", "review", "demo/V-8", "--dry-run", "--json", catalog=cat)
    assert code == 0, err
    assert doc["plan"]["cap_usd"] == 2.0
    write_setting(repo, review_run_cap_usd=1.0)
    code, doc, err = cli(repo, standin("claude"), "improve", "review", "demo/V-8", "--dry-run", "--json", catalog=cat)
    assert code == 0, err
    assert doc["plan"]["cap_usd"] == 1.0


# -- (b), (c) the daily limit and the room a proposal needs ----------------------------------------------------

def test_ac1_lop_ac2_a_stable_workflow_with_no_daily_limit_drafts_whatever_it_spent(repo: Path, own_pkg: Path) -> None:
    # AC 1, AC 6, LOP-AC2 (LOP-B1): 46 USD of loop spend that day, no limit given, stable mode; a final exit handed to
    # the loop child (`child.hand_off`), which drains it
    spent(repo, 46.0)
    caps: list[Any] = []

    def step(req: Any) -> Any:
        caps.append(req.options.cost_cap_usd)
        return drafting(0.0)(req)

    def judge(req: Any) -> Any:
        caps.append(req.options.cost_cap_usd)
        return judged(0.0)

    ex = standin("claude", steps=[step], judges=[friction, judge, friction])
    recs = finished_run(repo, own_pkg, "T-1", ex, MemoryCodeHost(), mode="stable")
    assert ("propose", "daily_cap") not in skips(recs)
    assert caps and set(caps) == {None} and [p["author"] for p in saved(repo)] == ["loop"]


def test_lop_ac2_a_given_daily_limit_of_50_leaves_no_room_after_46_in_both_modes(repo: Path, own_pkg: Path) -> None:
    # LOP-AC2 (LOP-B1): a given limit holds as before, with the room of 5 given
    spent(repo, 46.0)
    finding(repo, "T-1")
    for mode in ("dev", "stable"):
        ex = standin("claude", judges=[friction])
        t = ticket(repo, own_pkg, mode=mode, daily_cap_usd=50.0, limits={"loop_min_room_usd": 5.0})
        assert skips(act(repo, t, ex, name=f"{mode}.jsonl")) == [("propose", "daily_cap")]
        assert not ex.calls and saved(repo) == []


def test_lop_ac2_a_proposal_starts_while_the_day_leaves_anything_when_no_room_is_given(
        repo: Path, own_pkg: Path) -> None:
    # LOP-AC2 (LOP-B1): no `loop_min_room_usd` given: 4 USD left of a given 50 is room (with 5 given it is none, above)
    spent(repo, 46.0)
    finding(repo, "T-1")
    recs = act(repo, ticket(repo, own_pkg, daily_cap_usd=50.0), proposer(step=drafting(0.0), judges=[judged(0.0)]),
               name="free.jsonl")
    assert ("propose", "daily_cap") not in skips(recs)
    assert [p["author"] for p in saved(repo)] == ["loop"]


def test_lop_ac2_a_day_that_is_spent_leaves_no_room_whatever_the_room_given(repo: Path, own_pkg: Path) -> None:
    # LOP-AC2 (LOP-B1): a given limit of 0 leaves no room, with no `loop_min_room_usd` given
    finding(repo, "T-1")
    ex = standin("claude", judges=[friction])
    assert skips(act(repo, ticket(repo, own_pkg, daily_cap_usd=0.0), ex)) == [("propose", "daily_cap")]
    assert not ex.calls


# -- (d) trials: no cap given, no case is held back --------------------------------------------------------------

def test_ac1_prp_ac4_a_trial_with_no_trial_cap_runs_every_case_and_records_no_cap(
        repo: Path, trial_pkg: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # AC 1, AC 6, LLIM-AC4 (LLIM-B4), PRP-AC4 (PRP-B7): 14 cases of 50 USD a pair are 700 USD, over the old $200
    monkeypatch.setattr(cal, "judged_gates", lambda spec: [])
    cases(trial_pkg, 14)
    root, spec, rec = drafted(repo, trial_pkg)
    run = fake_runner({"A": [0] * 14, "B": [1] * 14}, cost=25.0)
    out = trl.trial(root, spec, rec["proposal_id"], run)
    assert out["decision"] != "aborted" and len(out["pairs"]) == 14 and len(run.calls) == 28
    assert out["spend"]["total"] == 700.0 and out["spend"]["cap"] is None


@pytest.mark.parametrize("how", ["limits", "requested"])
def test_prp_ac4_a_given_trial_cap_stops_a_trial_as_before(
        repo: Path, trial_pkg: Path, monkeypatch: pytest.MonkeyPatch, how: str) -> None:
    # LLIM-AC4 (LLIM-B4), PRP-AC4 (PRP-B7): with only the trial cap given the trial alone is held; 4 cases x 2 arms x 25 USD is the cap of 200
    monkeypatch.setattr(cal, "judged_gates", lambda spec: [])
    cases(trial_pkg, 14)
    root, spec, rec = drafted(repo, trial_pkg)
    run = fake_runner({"A": [0] * 14, "B": [1] * 14}, cost=25.0)
    given: dict[str, Any] = {"limits": {"trial_cap_usd": 200.0}} if how == "limits" else {"cap_usd": 200}
    out = trl.trial(root, spec, rec["proposal_id"], run, **given)
    assert out["decision"] == "aborted" and len(out["pairs"]) == 4 and out["spend"]["cap"] == 200


def test_llim_ac1_a_trial_cap_of_zero_is_a_given_cap(
        repo: Path, trial_pkg: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # LLIM-AC1 (LLIM-B1), PRP-AC4 (PRP-B7): a given 0 is a cap: a 0 monthly cap refuses the trial before any case, a 0
    # trial cap starts no case
    monkeypatch.setattr(cal, "judged_gates", lambda spec: [])
    cases(trial_pkg, 3)
    root, spec, rec = drafted(repo, trial_pkg)
    run = fake_runner({"A": [0] * 3, "B": [1] * 3})
    with pytest.raises(trl.TrialRefused, match="monthly trial cap"):
        trl.trial(root, spec, rec["proposal_id"], run, limits={"monthly_trial_cap_usd": 0.0})
    out = trl.trial(root, spec, rec["proposal_id"], run, limits={"trial_cap_usd": 0.0})
    assert out["decision"] == "aborted" and out["pairs"] == [] and out["spend"]["cap"] == 0
    assert run.calls == []


def test_prp_ac4_no_trial_is_refused_for_its_month_unless_a_monthly_cap_is_given(
        repo: Path, trial_pkg: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # PRP-AC4 (PRP-B7): 10,000 USD spent this month, as a saved trial record of the workflow says
    monkeypatch.setattr(cal, "judged_gates", lambda spec: [])
    cases(trial_pkg, 3)
    root, spec, rec = drafted(repo, trial_pkg)
    trl.save(root, {"trial_id": "tr-earlier", "proposal_id": "p-earlier", "workflow": spec.name,
                    "at": datetime.now(UTC).isoformat(), "decision": "not_shown", "spend": {"total": 10_000.0}})
    assert trl.month_spend(root, spec.name) == 10_000.0
    run = fake_runner({"A": [0] * 3, "B": [1] * 3})
    with pytest.raises(trl.TrialRefused, match="monthly trial cap"):
        trl.trial(root, spec, rec["proposal_id"], run, limits={"monthly_trial_cap_usd": 500.0})
    assert run.calls == []
    out = trl.trial(root, spec, rec["proposal_id"], run)
    assert len(out["pairs"]) == 3


def test_prp_ac4_the_caps_read_the_given_limits_then_the_package_and_none_otherwise(trial_pkg: Path) -> None:
    # PRP-AC4 (PRP-B7); LLIM-AC2 (LLIM-B2): a package's declaration is the lowest rank
    spec = load(trial_pkg)
    assert trl.caps(spec, None) == (None, None)
    assert trl.caps(spec, 9.0) == (9.0, None)
    assert trl.caps(spec, None, {"trial_cap_usd": 7.0, "monthly_trial_cap_usd": 70.0}) == (7.0, 70.0)
    assert trl.caps(spec, 3.0, {"trial_cap_usd": 7.0}) == (3.0, None)
    assert trl.caps(spec, None, {"trial_cap_usd": 0.0, "monthly_trial_cap_usd": 0}) == (0.0, 0.0)
    assert trl.caps(spec, None, {"trial_cap_usd": -1, "monthly_trial_cap_usd": True}) == (None, None)
    manifest = trial_pkg / "tempergraph.json"
    doc = json.loads(manifest.read_text())
    manifest.write_text(json.dumps({**doc, "improvement": {**(doc.get("improvement") or {}), "trial_cap_usd": 11}}))
    assert trl.caps(load(trial_pkg), None, {"trial_cap_usd": 7.0}) == (7.0, None)
    assert trl.caps(load(trial_pkg), None, {"monthly_trial_cap_usd": 70.0}) == (11.0, 70.0)
    assert trl.caps(load(trial_pkg), None) == (11.0, None)


def test_ac1_prp_ac4_the_loops_own_trial_is_refused_once_a_given_monthly_cap_is_reached(
        repo: Path, own_pkg: Path) -> None:
    # AC 1, PRP-AC4 (PRP-B7, LLIM-B1): the month's spend is 600 USD, as a saved trial record says, and the monthly cap
    # given by a settings file is 500; a final exit handed to the loop child drafts the proposal and its trial is
    # refused before any case runs
    from .test_loop_own_proposals import at_trial

    at_trial(repo, own_pkg)
    trl.save(state_root_path(repo), {"trial_id": "tr-earlier", "proposal_id": "p-earlier", "workflow": WF,
                                     "at": datetime.now(UTC).isoformat(), "decision": "not_shown",
                                     "spend": {"total": 600.0}})
    assert trl.month_spend(state_root_path(repo), WF) == 600.0
    ex = standin("claude", steps=[drafting(0.0)], judges=[friction, judged(0.0), friction])
    recs = finished_run(repo, own_pkg, "T-1", ex, MemoryCodeHost(), limits={"monthly_trial_cap_usd": 500.0})
    refused = [r for r in recs if r["kind"] == "loop_skipped" and r["step"] == "trial"]
    assert [r["reason"] for r in refused] == ["refused"] and "monthly trial cap" in refused[0]["detail"]
    assert [p["author"] for p in saved(repo)] == ["loop"] and not [r for r in recs if r["kind"] == "loop_trialled"]


def test_ac1_lop_ac2_the_loops_trial_has_no_cap_with_no_trial_cap_and_no_daily_limit(
        repo: Path, own_pkg: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # AC 1, AC 6, LOP-AC2 (LOP-B4, LOP-B5): the trial of a loop proposal gets the lower of what is given
    from .test_loop_own_proposals import at_trial

    at_trial(repo, own_pkg)
    finding(repo, "T-1")
    seen: list[Any] = []

    def trial(root: Path, spec: Any, pid: str, run_arm: Any, **kw: Any) -> dict[str, Any]:
        seen.append(kw["cap_usd"])
        return {"trial_id": f"tr{len(seen)}", "proposal_id": pid, "workflow": WF, "at": "2026-01-01T00:00:00+00:00",
                "decision": "not_shown", "spend": {"total": 0.0}}

    monkeypatch.setattr(trl, "trial", trial)
    spent(repo, 40.0)
    mk = lambda **o: ticket(repo, own_pkg, autonomy="trial", **o)  # noqa: E731
    act(repo, mk(), proposer(step=drafting(0.0), judges=[judged(0.0)]), MemoryCodeHost(), name="a.jsonl")
    assert seen == [None]
    for rec in saved(repo):  # one live proposal per cause: the next ticket needs a clean state
        (prp.proposals_dir(state_root_path(repo)) / f"{rec['proposal_id']}.json").unlink()
    act(repo, mk(limits={"trial_cap_usd": 200.0}), proposer(step=drafting(0.0), judges=[judged(0.0)]),
        MemoryCodeHost(), name="b.jsonl")
    assert seen == [None, 200.0]


# -- (e) what a given 0 does for the keys that no test above states ----------------------------------------------

def test_llim_ac10_a_given_0_of_the_review_cap_and_count_the_room_and_the_related_list(
        repo: Path, own_pkg: Path, tmp_path: Path) -> None:
    # LLIM-AC10 (LLIM-B1): a run cap of 0 is lifted to one review, a count of 0 keeps no session, a room of 0 is none
    # given, and a related count of 0 lists no candidate
    build_run(tmp_path, "W-9", 3)
    t = {**run_ticket(tmp_path, "W-9", 4.0), "limits": {"review_run_cap_usd": 0}}
    out = review.run(t, registry(reviewer(0.01, 3)))
    assert out["plan"]["cap_usd"] is not None and out["plan"]["cap_usd"] < 0.5
    assert len(out["done"]) == 1 and len(skipped(out)) == 2
    whole = given_none(signal_run(tmp_path, "W-10", 5))
    none_kept = review.plan_for({**whole, "limits": {"review_max_sessions": 0}})
    assert none_kept["targets"] == [] and [s["reason"] for s in none_kept["skipped"]] == ["budget"] * 5
    from tempergraph.improve import prebinding

    item = {"ref": "#1", "source": "issue", "fields": ["title"]}
    assert prebinding.related_lines([item], [], 0) == []
    assert prebinding.related_lines([item], ["issues"], 0) == ["## Possibly related", "- not read: issues"]
    spent(repo, 46.0)
    finding(repo, "T-1")
    recs = act(repo, ticket(repo, own_pkg, daily_cap_usd=50.0, limits={"loop_min_room_usd": 0}),
               proposer(step=drafting(0.0), judges=[judged(0.0)]), name="room0.jsonl")
    assert ("propose", "daily_cap") not in skips(recs)
