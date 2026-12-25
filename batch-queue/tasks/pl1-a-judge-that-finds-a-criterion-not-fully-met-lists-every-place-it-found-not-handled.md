A judge that finds a criterion not fully met lists every scenario it did not find handled, and the step is told to close all of them and to look for their kin, so that one more edge does not cost one more attempt each time (found by the operator in two runs on 2026-12-25; issues: none filed)

Ready (2026-12-25), small to medium, one run, target 20 USD. PACKAGE, `plugins/temperspec-tgraph` only: no engine source changes.

Start note (operator, 2026-12-25; written by an agent, no decision of the owner is quoted). Two runs in one night were stopped by a spent retry budget at the code gate. In each the judge had read the whole change every time and blocked three attempts in a row, each time with one true, small, NEW point of the same kind (a scenario of a specified behaviour that no code handled, a criterion asserted on one of two paths). The step fixed exactly the named point; the next attempt met the next one. The judge's evidence shows that it walks the behaviours one after another and gives one place and one fix per criterion. This is not a wrong judge: it is an answer form that holds one defect. If a criterion conflicts with an accepted decision record, the run stops and asks, naming the record.

Known to bear on it, read before the plan: `plugins/temperspec-tgraph/judges/code.md` and the briefs of the other judged gates, `outcome.json` (the scales of `ts-code-aligned`, `ts-code-tests`, `ts-code-entry`, `ts-code-related`), `prompts/code.md` (what the step does with blockers at a retry), the package's specs of the code gate, the engine's `judge-and-verdict.spec.md` and `gate-judgement-files.spec.md` (what a grade holds and its clip: read only), `evals/calibration/code/`.

## Measured (the operator's machine)

- `es1`: attempts 1, 2 and 3 blocked with one point each (a retention test, a rebound alias with an executor given, files lost with the worktree cleanup): 16.4 USD at the gate; ended by the operator.
- `fr1`: attempts 2 and 3 the same way (a clipped finding, a criterion asserted on one path only).
- Over 30 days the code gate's judge graded `ts-code-tests` not fully met in 63 of 383 gradings and `ts-code-aligned` in 39 of 383 (`tempergraph report --judges temperspec`).

## Acceptance criteria

1. The answer holds all. For a criterion that speaks of several things (every behaviour, every criterion test, every related specification) the brief asks the judge to go through all of them before it grades and to put in the evidence, for each one not handled, its id or name, the place and what is missing, as a numbered list; the fix answers each number. When the list does not fit the size a grade keeps, the judge gives the most consequential first and the number of the others, and says where they are of one kind.
2. One reading, not one defect. The brief says that the grade is given after the last item was read and never at the first defect; the evidence says how many items were read out of how many.
3. Kin. For each point the judge names the kind (for example: a setting that multiplies a scenario, a path that bypasses the asserted one), and the code step is told at a retry to look for further cases of that kind in its own change, to close them in the same attempt, and to report what it looked at and found.
4. No lower bar and no longer list for its own sake: what blocks and what does not is unchanged; style and preference stay out; a point is named only with its place and what fails.
5. The same form for the other gates whose criteria speak of several things (discovery, plan, phase, independent review), where the package's own records of retries show the same pattern; the report names the gates and the counts.
6. Calibration cases for the code gate: at least four built from neutral rewrites, each with two or three independent points under one criterion, labelled by an agent as such; a case counts as right only when all points are named. They are measured by the operator with a cap at the landing, before and after the change of the brief, on the same cases.
7. Tests in the package's suite for what a program can read: the brief and the prompt hold the rule once each; the cases load; the check of the evidence form if the package has one. No test starts a live model session or pins a fixed change note id.
8. Every changed behaviour has a spec behaviour with an acceptance criterion a test can decide; ids are numbered on with the spec's own prefix; each spec stays within 30,720 bytes and 400 lines.

The fails-on-the-base proof is made at the landing review.

Version and notes: one note in `plugins/temperspec-tgraph/changes/0.11.0.json`, next free id at the run's base, for a user: a review inside a run now names everything it found missing at once, so a run needs fewer attempts. Generated files are renewed by the declared regeneration if they change.

Verify: the repository's declared commands for this package (`tempergraph.commands.json`), and `python .github/check-versions.py --base origin/main --head HEAD`.

Must not run beside: a run that edits `judges/code.md`, `prompts/code.md` or `outcome.json` (`wa1`, `rs1`).
