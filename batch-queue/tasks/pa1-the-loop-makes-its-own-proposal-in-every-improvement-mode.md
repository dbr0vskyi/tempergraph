The loop makes its own proposal in every improvement mode, by default, under a spend limit that holds in every mode, so that a workflow's findings lead to a proposed change just by running it, without anyone switching a mode (owner's decision of 2026-12-23; issues: none filed)

Ready (2026-12-23), small, one run, target 15 USD. ENGINE (generic), `plugins/tempergraph`: no workflow, unit or criterion of a package is named in source or tests; fixtures are made by the tests.

Start note (operator, 2026-12-23). The owner's decision, verbatim: "we should have proposal not only in stable mode but always", said together with "our goal is to build self-improved workflows which could be better just by running them". It is DECIDED and is the ground for changing PRP-B23 ("propose nothing in dev mode") and what follows from it; it is not a conflict to ask about. The operator reads "always" as: the improvement mode no longer decides whether the loop proposes, and a machine that was never configured proposes too (the default level of the loop's autonomy allows it); the owner may correct the default at the landing. Where an ACCEPTED decision record states the old rule, its body is not edited: a new record, one pointer paragraph in the old one. `improvement-proposals.spec.md` is at 30,668 of 30,720 bytes: edit in place and add no length there (move text to a neighbouring spec if a behaviour needs room). If a criterion cannot be met without contradicting a behaviour this note does not name, the run stops and asks, naming it. No other stop is expected.

Known to bear on it, read before the plan: `plugins/tempergraph/docs/specs/improvement-proposals.spec.md` (PRP-B23 "The loop's own proposals", PRP-B7 caps, PRP-B4 what the proposer is given), `self-improvement.spec.md` (SIL: the loop child, SIL-B19 and SIL-B20 the daily cap, the autonomy levels `record`, `file`, `propose`, `trial`), the spec that owns the improvement modes (`lifecycle-and-evals.spec.md`), `security.spec.md` (SEC-B9: what a pull request text may hold), the decision records `improvement-closes-through-measured-proposals` and any record that says a `dev` workflow proposes nothing, and the code `engine/src/tempergraph/improve/autonomy.py` (`act`: it returns at once unless the level is `propose` or `trial` AND the mode is `stable`, line 134; the daily cap applies in stable mode only, lines 49-53 and 92-95), `improve/proposals.py` (`propose`), `improve/params.py`, `settings.py` (the default of the autonomy setting), `improve/loop_report.py` (the funnel line "proposals N (M by the loop)").

## Measured (this machine, 2026-12-23)

- The loop report for the main workflow over 30 days: 7,741 findings, 331 clusters, 51 issues, 5 proposals of which 0 were made by the loop, 0 trials.
- The loop proposes only at autonomy `propose` or `trial` and only in `stable` mode. `stable` needs every judged gate accepted, which until today needed a person's labels that nobody gave: the loop could never start proposing. The mode of every shipped workflow is `dev` and the autonomy setting is at its default, `file`.
- The five proposals a person started cost 7.70 USD in proposer sessions together.

## Acceptance criteria

1. Mode no longer gates. The loop's own proposal step runs in `dev` as in `stable` whenever the autonomy level allows it; the wording of PRP-B23 and of every other behaviour, refusal text, skill sentence and guide sentence that says a `dev` workflow proposes nothing is restated. What the proposal step does (which cluster it takes, one proposal per workflow per day, no second proposal for a cluster with a live one, the draft pull request at `propose`, the trial at `trial`) is otherwise unchanged.
2. Proposing is the default. A loop whose autonomy was never set proposes: the default level is `propose`. The levels `record` and `file` remain and switch proposing off; the change of default is said in the change note as a change a user must know about, with the one setting that restores the old behaviour.
3. A spend limit holds in every mode. The loop's own proposer sessions and trials count against a daily limit in `dev` as in `stable`; the parameter is named, has a default and one sentence of why, and a day without room skips the step with the closed reason word that exists today. No path lets a `dev` workflow spend on its own proposals without a limit.
4. An untried proposal says so. A proposal the loop made and did not try is recorded and shown as untried: its record, the listing a person reads and the draft pull request text say that nothing measured it, and make no claim that it improves anything. With no code host, or no right to open a pull request, the proposal is recorded locally and listed where items waiting for a person are listed; nothing fails.
5. What the loop skipped is visible. Each time the proposal step does not run or stops early, one record says why by a closed word (level, daily limit, one per day, no cluster, a live proposal for the cluster, no package, dry run, refused), and a reading verb shows the counts per reason over a window; the loop report's funnel line shows proposals made by the loop.
6. Trials keep their own rules. At `trial` in `dev` the loop tries a proposal exactly as the trial rules allow today and records a refusal where they refuse; nothing about what a trial may conclude is loosened.
7. Tests, generic and model-free, each failing at the base, with a stand-in proposer and a fake code host: `dev` at the default level makes one proposal and one draft pull request; a second run on the same day is skipped as one per day; a day without room is skipped in `dev`; level `file` proposes nothing; no code host records the proposal locally and lists it; the pull request text of an untried proposal carries the untried wording and no text of a run (the existing canary test extended). No test starts a live model session, calls a real code host or pins a fixed change note id.
8. Every changed behaviour has a spec behaviour with an acceptance criterion a test can decide; ids are defined once; each spec stays within 30,720 bytes and 400 lines.

The fails-on-the-base proof is made at the landing review; no criterion asks a step to run a test at the base.

Version and notes: the integration branch holds the unreleased engine 0.13.0; one note in `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.13.0.json`, next free id read at the run's base, written for a user: the loop now drafts a proposed change after a run in any mode, what it may cost per day, and how to switch it off.

Verify: the repository's declared commands for the engine (`tempergraph.commands.json`), and `python .github/check-versions.py --base origin/main --head HEAD`.

## Proposed design (not binding)

- Drop the mode from the condition at the head of `act`; make the daily limit read one parameter in every mode.
- The default of the autonomy setting becomes `propose` in `settings.py`.

## Out of scope

Trying a proposal on the runs that follow it and keeping or reverting it without a person (a design that follows the evidence rules now being specified); what counts as evidence about a judge; the proposer's brief; any workflow package.

Likely files: `improve/autonomy.py`, `improve/params.py`, `settings.py`, `improve/loop_report.py`, the command line's reading verb, the specs named above, the operate and evals skills and the improving-workflows guide where they state the old rule, tests, one change note.

Must not run beside: a run that edits `improve/autonomy.py` or `improvement-proposals.spec.md`.
