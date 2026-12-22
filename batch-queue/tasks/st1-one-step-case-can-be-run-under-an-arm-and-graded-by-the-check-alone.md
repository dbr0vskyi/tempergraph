One step case can be run under an arm (the step as it is, or the step with a proposal's patch) and graded by the unit's check and the case's own expectations alone, for a plain step and for one item of a mapped step, so that a trial can later be built on such runs (second build slice of the step-level trial specs; issues: none filed)

Ready after tc1 is landed (2026-12-22), medium, one run, target 25 USD. ENGINE (generic), `plugins/tempergraph`: no workflow, unit or criterion of a package is named in source or tests; fixtures are made by the tests; the executor in every test is a stand-in that records its calls.

Start note (operator, 2026-12-22). The specs `step-level-trials.spec.md` (STT), `step-trial-evidence.spec.md` (STE), `trial-case-intake-and-review.spec.md` (TCR) and `eval-suites.spec.md` (EVS-B10, EVS-B30) are landed and are the basis; this request builds the runner part and changes none of their behaviours. If the code cannot be built as a behaviour states, the run stops and asks, naming the behaviour; it does not rewrite the behaviour to fit. If a criterion conflicts with an accepted decision record, the run stops and asks, naming the record. No other stop is expected.

Known to bear on it, read before the plan: the specs above, `map-unit.spec.md` (MAP-B9), `trial-comparability.spec.md`, `security.spec.md` (SEC-B9), and the code that exists: `improve/suites.py` (`run_step_trial`, the step suite of `evals run --kind step`), the case reader and "is this case reviewed" function the previous slice built, `improve/trials.py` (how a whole-run arm applies a proposal's patch; read only).

## Acceptance criteria

1. Arms: the step runner can run a reviewed step case as arm A (the package as it is) and as arm B (the package with a given patch applied), the two differing only by the patch, as STT-B2 states; the patch is applied to a copy and the package, the repository and the case's files hold the bytes they held afterwards. A test shows it with a stand-in executor that records what each arm was given.
2. Mapped step: a step case of a mapped unit runs the step on the one item the case holds (MAP-B9, TCR-B6) and its gate's check on that item's result; a test covers a mapped unit beside a plain one. This is the gap the design review named: today one item of a mapped step cannot be run alone.
3. Grading by the check alone: the result of one step trial holds, per criterion of the unit's check, pass or fail at each attempt, the number of attempts used, whether every `expect` assertion of the case held, and the step's cost; no judge is started for it, also when the unit's gate declares one (STT-B9). A first-attempt pass is the check passing at attempt 1 and every `expect` assertion holding (STT-B10); attempts are counted as STT-B11 states.
4. A step trial with no verdict: a step trial that ends paused, invalid or with an infrastructure failure is recorded as ungraded with a closed word, is no first-attempt pass and counts as the retry budget plus one attempts (STT-B4); it does not stop the other step trials of the set. The part of STT-AC2 that concerns one step trial holds as a test.
5. Repeats in turn: for one case, k step trials of each arm run in the order STT-B3 states, each from the same starting state, none seeing a file an earlier one wrote. A test shows the order and the isolation with the recording stand-in.
6. Only reviewed cases run under an arm: a case that is not reviewed (TCR-B3, TCR-B4) is refused by the runner with a closed word and starts no session.
7. No text leaves: the result records hold ids, counts, statuses, figures and digests only (TCR-B8, SEC-B9); a canary planted in the case's files and in the stand-in's output is in no result record.
8. One measured use by a person is possible without `improve trial`: a verb or an option of an existing `evals` verb runs the step cases of a unit as arm A, k times each, at a stated cap, prints the estimate before spend and refuses above the cap, and prints per case the first-attempt pass count out of k and the share of cases that are neither always-pass nor never-pass. It writes its result under the state root. (This is what lets the operator measure a real step once, by hand, before the trial verbs exist; it decides nothing and opens nothing.)
9. Every behaviour built has at least one test that fails at the base; no test starts a live model session, calls a code host or pins a fixed change note id. The run's report names what of STT and STE is still not built.

Not built here, and said so in the run's report: `improve trial` and `improve aa` on a step target, pairs and the decision, the guards, the A/A record and its refusals, the caps of a trial, the outcome field, the pull request texts, and TCR-B5.

The fails-on-the-base proof is made at the landing review; no criterion asks a step to run a test at the base. No criterion asks for a whole-suite measurement beyond the repository's declared commands.

Version and notes: the integration branch holds the unreleased engine 0.13.0; one note of kind `added` in `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.13.0.json`, next free id read at the run's base, written for a user (what they can now do: measure how often one step passes its check at the first attempt on their reviewed cases).

Verify: the repository's declared commands for the engine (`tempergraph.commands.json`).

## Proposed design (not binding)

- Extend the existing one-step runner with an arm argument (a patch or none) and an item argument, and return a small result object; the trial verbs of the next slice only loop over it.
- The patch is applied to a copy of the package under the state root, as the whole-run arm does.

## Out of scope

Everything listed as not built; step cases for any workflow; any change to a spec behaviour; the loop's switches and caps (the owner's).

Likely files: `improve/suites.py`, the `evals` verbs of the command line, tests, the `evals` skill, the command reference, one change note.

Must not run beside: a run that edits `improve/suites.py` or the `evals` verbs (tc1 must be landed first).
