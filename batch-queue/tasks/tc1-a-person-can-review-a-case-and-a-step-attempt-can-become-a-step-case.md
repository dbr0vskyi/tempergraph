A person can record a review of a trial case, a changed case loses its review, and an attempt of a step in a thread can be drafted and added as a step case, so that a set of reviewed step cases can exist before any step trial is built (first build slice of the step-level trial specs; issues: none filed)

Ready (2026-12-22), medium, one run, target 25 USD. ENGINE (generic), `plugins/tempergraph`: no workflow, unit or criterion of a package is named in source or tests; fixtures are made by the tests.

Start note (operator, 2026-12-22). The spec `trial-case-intake-and-review.spec.md` (TCR) is landed and is the basis; this request builds part of it and changes none of its behaviours. If the code cannot be built as a behaviour states, the run stops and asks, naming the behaviour; it does not rewrite the behaviour to fit. If a criterion conflicts with an accepted decision record, the run stops and asks, naming the record. No other stop is expected.

Known to bear on it, read before the plan: `plugins/tempergraph/docs/specs/trial-case-intake-and-review.spec.md`, `step-level-trials.spec.md` (for what the cases will be used by; not built here), `eval-suites.spec.md` (EVS-B10, EVS-B30: the form of a step case), `calibration-case-intake.spec.md` and `calibration-case-comparison.spec.md` (the draft and add verbs for judge cases and their refusals, which the step forms reuse), `caller-provenance.spec.md` (PRV-B13), `map-unit.spec.md` (MAP-B9), `security.spec.md` (SEC-B9); and the code that exists: the `evals` verbs of the command line (`draft`, `add`, `label`, `harvest`), `improve/intake.py`, `improve/harvest.py`, `improve/suites.py`, `improve/trials.py` (where the case set is read).

## Acceptance criteria

1. Review: `evals review` exists as TCR-B1 states, for a case of `evals/cases.json` and for a step case, and calls no model. TCR-AC1 holds as a test.
2. Only a person: a call whose kind is not `person` is refused with exit 2 and changes no byte, whatever it declares of itself, as TCR-B2 states; the test covers a host marker, the agent argument and a job with no terminal.
3. Counting: wherever a trial reads the case set today, a case counts only when reviewed with a digest equal to its content's, as TCR-B3 and TCR-B4 state; a rewritten file with the same content keeps its review. TCR-AC2 holds as a test over the whole-run case set and over step cases read by the function a later step trial will call. The cases the repository's packages hold today are not changed by this run: a case set that loses cases by this rule is reported by the existing refusal or count, not repaired here.
4. Step draft: `evals draft <thread> <unit> --step --attempt <n> [--item <id>]` writes a draft as TCR-B6 and TCR-B9 state, under the state root only, with no model call, including for a mapped step's item and for a unit whose gate has no judge. TCR-AC4 holds as a test.
5. Step add: `evals add <workflow>/<unit>/<case> --step --draft <draft> --fixture <folder>` writes a step case only as a rewrite, with the origin and no review, and refuses what TCR-B7 names with exit 2 and no change. TCR-AC5 holds as a test.
6. No thread text leaves the state root through these verbs: the part of TCR-AC6 that concerns the draft, the rewrite and the add holds as a test with a canary (the trial part belongs to the slice that builds the step trial and is named as owed in the report).
7. The person's path is told: the engine's `evals` skill and the command reference say, in the order a person does it, how an attempt becomes a reviewed step case (harvest or pick an attempt, draft, rewrite, add, review), and that an agent never runs `evals review`. `tempergraph evals report` or `evals bar` shows, per unit with step cases, how many are reviewed and how many are not.
8. Every behaviour built has at least one test that fails at the base; no test starts a live model session, calls a code host or pins a fixed change note id.

Not built here, and said so in the run's report: TCR-B5 (the minimum of reviewed cases at `improve trial` on a step target) and everything of `step-level-trials.spec.md`.

The fails-on-the-base proof is made at the landing review; no criterion asks a step to run a test at the base. No criterion asks for a whole-suite measurement beyond the repository's declared commands.

Version and notes: the integration branch holds the unreleased engine 0.13.0; one note of kind `added` in `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.13.0.json`, next free id read at the run's base, written for a user (what they can now do), not for the mechanism.

Verify: the repository's declared commands for the engine (`tempergraph.commands.json`).

## Proposed design (not binding)

- The digest of a case's content: a canonical form of its fields without the two review fields, plus, for a step case, the sorted paths and bytes of `workspace/`.
- One function "is this case reviewed" used by every reader of cases.
- The step draft reuses the judge draft's reading of the checkpoint history for the attempt's start commit and upstream values.

## Out of scope

Building the step arm, targets, guards, A/A and caps; step cases for any workflow; any change to a spec behaviour; the loop's switches and caps (the owner's).

Likely files: the command line's `evals` verbs, `improve/intake.py`, `improve/suites.py`, `improve/trials.py` (the case reader only), the `evals` skill, the command reference, tests, one change note.

Must not run beside: a run that edits the `evals` verbs or the case reader in `improve/trials.py` (tm1 edits targets in `improve/trials.py`: start tm1 after this lands or accept a merge by the landing review).
