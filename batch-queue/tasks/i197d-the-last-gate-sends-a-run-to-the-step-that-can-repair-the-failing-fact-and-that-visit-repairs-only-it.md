The last gate sends a run back to the step that can repair the failing fact, and that visit repairs the fact and nothing else, so that a missing line does not make most of the run happen again (items 2 and 3 of #197; measured by the operator from the store on 2026-12-25; issues: #197)

Ready after `i197c` has landed (2026-12-25), medium, one run, target 40 USD. PACKAGE, `plugins/temperspec-tgraph` only: no engine source changes. The engine half, a last gate that can be told which step to go back to, is `i197c`.

Start note (operator, 2026-12-25; written by an agent, no decision of the owner is quoted). The first slice of #197 is built: a fact that no step can change pauses the gate and sends nothing back (OGT-B13 to B15). This slice is about facts a step CAN change. Two halves, and the first without the second saves little: where the run goes, and how much is done again after that. Spec first (`outcome-gate.spec.md`, 24,686 of 30,720 bytes: split it by subject before adding), then code. If a criterion conflicts with an accepted decision record, the run stops and asks, naming the record. No other stop is expected.

Known to bear on it, read before the plan: issue #197 whole with its comments (the three cases, the measurements of 2026-11-26 and 2026-12-24); the package's `outcome-gate.spec.md` (OGT-B6 to B12: today's targets; OGT-B11 and B12: the place and the fix the step is told), `outcome.json` (`serves`), `code.spec.md` and `phase-coding.spec.md` (what makes a finished row count as undone), `review-verdict.spec.md` and `review-blockers.spec.md` (the independent review's way back); the engine's `gate-and-human.spec.md` (back targets, the reason of a visit), `check-chosen-back-target.spec.md` (CBT: a check may name the target), `budgets-and-failures.spec.md` (BUD-B8: loop budgets), `repeated-block-pause.spec.md` (RBP); `run-outcome.spec.md` (OUT-B15 to B17 as `i197c` leaves them); the decision records `a-run-is-measured-at-a-final-outcome-gate` (proposed), `claims-may-target-a-route-skipped-back-target`, `a-gate-with-no-judge-sends-the-run-back-to-the-target-its-check-names`; and the related issues #441 (marks of finished rows emptied after a trip to the plan) and #151.

## Measured (one machine, every stored run of the workflow, 2026-12-25, no model call)

170 runs reached the last gate. 40 of them were sent back, in 43 trips. From the trip to the next visit of the last gate, or to the end of the run, they cost 317 USD and 972 sessions; 34 trips came back to the gate.

| What failed | Sent to | Trips | USD | Median USD | Sessions |
|---|---|---|---|---|---|
| a fact the gate's check decides (mostly `ts-traced`: a criterion is named by no test) | plan | 14 | 74.2 | 4.67 | 326 |
| `ts-spec-sync` (a spec and the code differ) | discovery | 11 | 111.7 | 10.06 | 198 |
| a fact the gate's check decides (mostly `ts-verify`) | expand | 8 | 19.4 | 2.20 | 99 |
| `ts-accepted` (a criterion of the task is not met) | triage | 6 | 67.1 | 10.21 | 238 |
| `ts-spec-sync` and `ts-accepted` | triage | 3 | 44.2 | 8.40 | 109 |
| a fact the gate's check decides | code | 1 | 0.5 | 0.53 | 2 |

- The one trip to the code step cost 0.53 USD and ended with the outcome met.
- Example of 2026-12-25: every criterion was met but `ts-accepted`, PARTIAL for one function that the code step had written; the independent review had named the same file and line. The run went to triage, and 16 readings were made again (43 sessions, about 6.4 USD) before anything touched the function.
- Example of 2026-12-24 (comment on #197): a test lacked one comment line with a criterion's id. The run went to the plan step, which may not edit a test; the marks of about 20 finished rows were emptied; 5.61 USD, and the run paused with nothing repaired.

## Acceptance criteria

1. The target can repair the fact. For each final criterion, and for each route a run can take (setup, short visit, full discovery, no gap, quick lane, phases), the spec states in one table which step a failure goes to: the latest step of the run's path that is allowed to change the thing named as the place of the defect. A step that may not change that thing is never the target. Where the place is a file of the code or a test, that is the code step; where it is a spec, the latest step that may edit a spec on that route.
2. The place decides, not the criterion's name alone. When the judge or the check names a place, the target follows from what the place is; when a failing criterion has no place, or places that belong to different steps, the rule for it is stated and gives one step. A place the judge names that does not exist, or that lies outside the run's change, is not trusted without a stated rule.
3. An earlier step only for its own fault. The run goes to triage, discovery or plan only when what is wrong is what that step decided (the task was read wrongly, a behaviour was specified wrongly, a row is missing), and the judge is asked to say which of the two it is, with its reason. When it cannot tell, the later step is taken, and a second failure for the same criterion goes one step earlier or asks a person: the spec says which, and says how the loop budget counts it.
4. The visit is narrow. A visit that came from the last gate with one or more places and fixes repairs those and nothing else: the step is told so, its check refuses a change that touches no named place and serves none, and the readings, marks and artifacts of steps whose input did not change stand. In particular a row built before stays built, and no reading whose question is unchanged is made again.
5. What follows a narrow visit is only what its change can affect: the spec states which steps and gates run again after a change to a test's text, to code, and to a spec that changes no behaviour the code implements. The independent review sees the new change and not the whole run again. No gate is skipped that could find a defect in the new change, and the spec says for each one left out why it could not.
6. The same rule at the other late gate. The independent review's way back (its findings carry a file and a line) follows the same table, or the spec says why it differs.
7. A fact that can be known earlier is asked earlier. A fact the last gate's check decides from files alone and that the code step can repair (`ts-traced` first) is also decided at the code gate, so that it never reaches the last gate as a surprise; the check is one function used in both places.
8. Proof on the stored runs: a reader with no model call takes the 43 trips of the store it is given and prints for each the step the new rule would choose; on a fixture of records in the repository the output is asserted. The report states how many trips would have gone to another step. No figure of the operator's store is asserted in a test.
9. Stand-in runs, each failing at the base: for each row of the table of criterion 1 one run in which the last gate fails and the next step entered is the one the table names; the two examples above; a second failure of the same criterion; a place in a file that does not exist; two failing criteria with places of different steps; the quick lane; a narrow visit after which every earlier reading and every row mark is unchanged. No test starts a live model session or pins a fixed change note id.
10. Every changed behaviour has a spec behaviour with an acceptance criterion a test can decide; OGT-B6 to B10 are changed or replaced with their old ids handled as the rule file says; ids are numbered on with each spec's own prefix; each spec stays within 30,720 bytes and 400 lines. If the change of targets needs a decision record, it is a new proposed record; no accepted record is rewritten.

The fails-on-the-base proof is made at the landing review; no criterion asks a step to run a test at the base.

Version and notes: the integration branch holds the unreleased package version 0.11.0; one note in `plugins/temperspec-tgraph/changes/0.11.0.json`, next free id read at the run's base, written for a user: when the last gate finds something wrong, the run now goes to the step that can fix it and repairs only that, in place of doing most of its work again. The package's stamp and generated files are renewed by the repository's declared regeneration.

Verify: the repository's declared commands for this package (`tempergraph.commands.json`), and `python .github/check-versions.py --base origin/main --head HEAD`.

## Proposed design (not binding)

- The judge already states a place and a fix in one line (OGT-B12); the target follows from the place by a function over the run's changed paths and each step's writable paths.
- A narrow visit as a value the step's prompt and check read, set by the gate that sent the run back.
- For criterion 7, `ts-traced` moved into the code gate's check beside `ts-code-verify`.

## Out of scope

Facts no step can change (built, OGT-B13); `retry` after an environmental pause (`i197b`); what the independent review looks for; the engine's loop budgets.

Likely files: `workflow/temperspec/routing.py`, `checks.py`, `outcome.json`, `__init__.py`, the outcome judge's stance in `outcome.json`, `prompts/`, `docs/specs/outcome-gate.spec.md` (split), `code.spec.md`, tests, one change note, the stamp.

Must not run beside: a run that edits the package's `checks.py`, `routing.py` or `outcome.json` (`fr1` until it has landed, `i197b`, `rs1`, `wa1`, `pe1`, `sp1`).
