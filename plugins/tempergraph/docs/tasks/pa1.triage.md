# Triage: pa1

## Task

`batch-queue/tasks/pa1-the-loop-makes-its-own-proposal-in-every-improvement-mode.md`: the loop proposes in every improvement mode, by default, under a daily spend limit that holds in every mode.

## Acceptance criteria

1. Mode no longer gates. The loop's own proposal step runs in `dev` as in `stable` whenever the autonomy level allows it; the wording of PRP-B23 and of every other behaviour, refusal text, skill sentence and guide sentence that says a `dev` workflow proposes nothing is restated. What the proposal step does (which cluster it takes, one proposal per workflow per day, no second proposal for a cluster with a live one, the draft pull request at `propose`, the trial at `trial`) is otherwise unchanged.
2. Proposing is the default. A loop whose autonomy was never set proposes: the default level is `propose`. The levels `record` and `file` remain and switch proposing off; the change of default is said in the change note as a change a user must know about, with the one setting that restores the old behaviour.
3. A spend limit holds in every mode. The loop's own proposer sessions and trials count against a daily limit in `dev` as in `stable`; the parameter is named, has a default and one sentence of why, and a day without room skips the step with the closed reason word that exists today. No path lets a `dev` workflow spend on its own proposals without a limit.
4. An untried proposal says so. A proposal the loop made and did not try is recorded and shown as untried: its record, the listing a person reads and the draft pull request text say that nothing measured it, and make no claim that it improves anything. With no code host, or no right to open a pull request, the proposal is recorded locally and listed where items waiting for a person are listed; nothing fails.
5. What the loop skipped is visible. Each time the proposal step does not run or stops early, one record says why by a closed word (level, daily limit, one per day, no cluster, a live proposal for the cluster, no package, dry run, refused), and a reading verb shows the counts per reason over a window; the loop report's funnel line shows proposals made by the loop.
6. Trials keep their own rules. At `trial` in `dev` the loop tries a proposal exactly as the trial rules allow today and records a refusal where they refuse; nothing about what a trial may conclude is loosened.
7. Tests, generic and model-free, each failing at the base, with a stand-in proposer and a fake code host: `dev` at the default level makes one proposal and one draft pull request; a second run on the same day is skipped as one per day; a day without room is skipped in `dev`; level `file` proposes nothing; no code host records the proposal locally and lists it; the pull request text of an untried proposal carries the untried wording and no text of a run (the existing canary test extended). No test starts a live model session, calls a real code host or pins a fixed change note id.
8. Every changed behaviour has a spec behaviour with an acceptance criterion a test can decide; ids are defined once; each spec stays within 30,720 bytes and 400 lines.

## Intent

- Goal: a workflow's findings lead to a proposed change just by running it, with no one switching a mode; the loop's autonomy is bounded by a spend limit instead of by the mode
- In scope: dropping the mode from the loop's proposal condition; the default autonomy level `propose`; a daily limit in every mode; marking untried proposals; skip-reason records and a reading verb; restating every sentence that says `dev` proposes nothing (specs, skills, guide, refusal text); tests; one change note in the unreleased 0.13.0
- Out of scope: trying a proposal on later runs and keeping or reverting it without a person; what counts as evidence about a judge; the proposer's brief; any workflow package; loosening what a trial may conclude
- Assumptions:
  - A1: the owner's decision of 2026-12-23 ("proposal not only in stable mode but always") is settled, so PRP-B23's "propose nothing in dev mode" is changed, not asked about. If wrong: the spec edits to PRP-B23 and SIL-B20 are reverted
  - A2: the daily limit in `dev` reuses the `daily_cap_usd` mechanism, with a default that discovery names. If wrong: a second parameter and its settings entry are added
  - A3: the closed reason word "that exists today" for a day without room is `daily_cap`. If wrong: the skip record of PRP-B23 and SIL-B20 names another word
  - A4: the daily limit in `dev` bounds only the loop's own proposer sessions and trials, not its judges. If wrong: SIL-B20's wording on judges changes for `dev` and more code paths are capped
  - A5: `improvement-closes-through-measured-proposals.adr.md` carries status `proposed`, so no accepted record states the old rule and no conflict decision is needed. If wrong: another accepted record that says a `dev` workflow proposes nothing needs a new record and a pointer paragraph in the old one

## Existing documents

- `plugins/tempergraph/docs/specs/improvement-proposals.spec.md`: PRP-B23 says the loop proposes only in stable mode and "propose nothing in dev mode or at `record`", with the scenario "GIVEN dev mode WHEN the loop runs THEN it proposes nothing"; line 31 and PRP-AC7 name the levels; it is at its byte limit
- `plugins/tempergraph/docs/specs/self-improvement.spec.md`: SIL-B20 caps spend in stable mode only ("dev mode has no daily limit") and writes `loop_skipped` with reason `daily_cap`; SIL-AC10 and SIL-AC35 prove it
- `plugins/tempergraph/docs/specs/lifecycle-and-evals.spec.md`: owns the improvement modes (`dev`, `stable`)
- `plugins/tempergraph/docs/specs/review-repeats.spec.md`: SRV-B28 and SRV-AC18 describe proposing in a stable-mode fixture, which is only a case and need not change unless it says dev proposes nothing
- `plugins/tempergraph/docs/specs/loop-filing-state.spec.md`: LFS-B4 and LFS-AC4 on `record` and `--no-dry-run`, which is unchanged
- `plugins/tempergraph/docs/adr/improvement-closes-through-measured-proposals.adr.md`: the decision record that frames the proposals; status `proposed`
- `plugins/tempergraph/docs/guides/improving-workflows.guide.md`: states levels and what a thread proposes
- `plugins/tempergraph/engine/src/tempergraph/improve/autonomy.py`: `act` returns at line 134 unless the level is `propose` or `trial` and the mode is `stable`; `daily_cap` and `room` return None outside stable mode; `loop_skipped` reasons today are `dry_run`, `no_package`, `daily_cap`, `one_per_day`, `no_cluster` and `refused`; `level` defaults to `file`
- `plugins/tempergraph/engine/src/tempergraph/settings.py` (line 237): `loop_autonomy` has no default and only lowers autonomy

## Architectural behaviours

- EWB-B2: meets. The change and its tests name no workflow and copy no identifier a package declares; criterion 7 asks for engine fixtures
- EWB-B6: meets. The need (proposing in every mode) is stated as a general engine capability without a workflow

## Uncertainties

- U1 limits: what is the `dev` daily limit's parameter name and default, and does it share `daily_cap_usd` (now default 50 USD, stable only) or take its own? Shapes which SIL-B20 and `params` behaviours are written. Route: code
- U2 terms: the closed reason words of criterion 5 are "level", "live proposal for the cluster" and the rest, while the code writes `dry_run`, `no_package`, `daily_cap`, `one_per_day`, `no_cluster`, `refused` and nothing for level or a live cluster. Which words are new, and is a skip at `record` or `file` recorded on every run? Shapes the reason set of PRP-B23. Route: code
- U3 names: which reading verb shows the counts per reason over a window (a new one or a flag of an existing `improve` verb or `report`)? Shapes the command behaviour. Route: code
- U4 existing behaviour: where are "items waiting for a person" listed today (for example `improve backlog` or `attention`), and how is a locally recorded, unopened proposal listed there? Shapes criterion 4's listing behaviour. Route: code
- U5 life cycle: how does the new default `propose` interact with a workflow's declared autonomy, with `loop_autonomy` (a hold with no default) and with machines that already set `file`? Shapes the default's behaviour and the change note's restoring setting. Route: code
- U6 existing behaviour: how does a proposal record mark "untried" today (state `drafted`/`opened`, and the pull request text of `open_pr`), and does the canary test (`test_proposals.py`) already hold the text of a run out? Shapes the untried-wording behaviours. Route: code
- U7 limits: in `dev` at `trial`, the trial cap is the lower of the trial cap and the day's room, which is unbounded today. Which sentence says the room is bounded? Detail of how room is read for a trial. Route: plan
- U8 limits: `improvement-proposals.spec.md` has 48 bytes free, so which behaviours move to a neighbouring spec to make room? Detail of where the new rules sit. Route: plan

## Gaps

- G1 spec update: the loop's own proposals in every mode. PRP-B23 of `plugins/tempergraph/docs/specs/improvement-proposals.spec.md` says dev mode proposes nothing; the owning capability is improvement proposals. Findable
- G2 spec update: the daily limit in every mode. SIL-B20 of `plugins/tempergraph/docs/specs/self-improvement.spec.md` says dev mode has no daily limit; searched `docs/specs/` for "daily_cap" and "daily limit". Findable
- G3 spec gap: the default autonomy level. Searched `docs/specs/` for "autonomy" and "default level": no behaviour states that an unset level is `file` today or `propose` later; the owner is `plugins/tempergraph/docs/specs/improvement-proposals.spec.md` (levels, PRP-B11) and the setting is read by `run-settings-and-overrides.spec.md`. Findable
- G4 spec gap: an untried proposal says so. Searched `docs/specs/` for "untried" and "nothing measured": nothing; owner `plugins/tempergraph/docs/specs/improvement-proposals.spec.md`. Findable
- G5 spec gap: a proposal with no code host or no right to open a pull request is recorded locally and listed. Searched `docs/specs/` for "open_error" and "no code host": nothing about proposals; owner `plugins/tempergraph/docs/specs/improvement-proposals.spec.md`. Findable
- G6 spec gap: each skip of the proposal step is recorded with a closed reason, and a reading verb counts them. Searched `docs/specs/` for "loop_skipped" and "per reason": only `daily_cap` is stated (SIL-B20); owner `plugins/tempergraph/docs/specs/self-improvement.spec.md`. Findable
- G7 spec update: the loop report's funnel line shows proposals made by the loop. Searched the specs for "funnel" and "by the loop"; owner is the loop report capability (`loop-summary-and-review-retries.spec.md` or `self-improvement.spec.md`, discovery confirms). Findable
- G8 existing behaviour: the improvement modes' effect on the loop (`dev` versus `stable`) in `plugins/tempergraph/docs/specs/lifecycle-and-evals.spec.md`, plus skill and guide sentences that say a `dev` workflow proposes nothing (operate and evals skills, `improving-workflows.guide.md`). Searched for "proposes nothing"; the code at `autonomy.py` lines 134 and 49-53 does it. Findable
- G9 spec gap: a decision record for the new rule (the mode does not decide whether the loop proposes). Searched `docs/adr/` for "dev" with proposals: `improvement-closes-through-measured-proposals.adr.md` is `proposed`, and a new record sits beside it with a pointer paragraph in each. Findable

## Owner decisions

None

## Route

- Deliver: code
- Route: discovery
