# Phases 7 to 9: approval, scaffold, verify

## Phase 7: one yes on three things together

1. `tempergraph author check <id>` has no error and an empty `sufficiency`.
2. `tempergraph blueprint draw <session folder>/blueprint.json --outcome <session folder>/outcome.json`, and show the printed Markdown as it is: the diagram, the units table, the outcome table, the verification table with its unverified section, and the defaults.
3. Ask for one yes on the drawing and both tables. Any change redraws and asks again.

On the yes, run `tempergraph author approve <id> 7`.

## Phase 8: scaffold

`tempergraph scaffold <id> --out <folder>`, where the folder is where the person keeps the workflow's source (empty, or new). Show `to_write`: each hand-written check and routing default the person or you must complete. Write them now, in the package, then continue.

## Phase 9: verify, register, stamp

`tempergraph author verify <folder> --json`. It runs, and stops at the first failing rung:

| Rung | When it fails |
|---|---|
| 1 Load and validate | Show each finding and fix the package. A criteria lint error means the outcome needs the guidance ladder again |
| 2 Blueprint comparison | Each difference says what moved. Fix the workflow, or change the blueprint with the person's yes and record the accepted difference as a decision |
| 3 Literals | A ticket id, URL, e-mail, path or a run of words from one case. Generalise it, or record a decision with its `literal_digest` |
| 4 Generated tests | Fix the package: a check fixture, a summary, a start example. A diagram that no longer matches does not fail here: rung 10 renews it |
| 5 Coverage and trust | A final criterion uncovered, or a blocker nobody verifies, with no decision. Add a check with fixtures, a sign-off, or record the decision |
| 6 Audit | Fix each error. Show each warning with its remedy, for the person to fix or ignore with a reason |
| 7 Register | Show the refusal and follow it |
| 8 Judge seeds | Each judged criterion's two seeds, graded twice. A flip or a wrong grade names the criterion: go back to the guidance ladder for its text or scale. A missing seed: ask for one example of each, saved with `--seed` |
| 9 First trial | One run of a case from `evals/cases.json`. A pause goes back to the person through the run driver |
| 10 Stamp and diagram | Written when every rung passed; a diagram that no longer matches is renewed here, not tested at rung 4 |

Rungs 8 and 9 spend. Before `--judge-seeds`, say how many judge sessions the seeds need (two per seed). Before `--trial --case <id>`, say that each step attempt is two sessions plus the outcome judge, and give the cap (`--cap`, $5 by default). Pass the flag only after the person's yes.

After the trial, run `tempergraph author trial <workflow>` and show each criterion's status. Ask the person to grade the same output criterion by criterion, without showing them the verifier's status first. Record each grade with `tempergraph author grade <workflow> --unit <unit> --criterion <id> --status <status> --reason "<one sentence>"`, using unit `outcome` for a final criterion. Show the disagreements first: each one is the likeliest place where the outcome or its verification is wrong. If the trial paused, help the person answer it through the run driver, then run `author verify` again without `--trial` to stamp.

Passing means "ready to run and be measured", never "trusted". The workflow stays in `dev` mode.

Before you call the workflow verified, read the last line of the report to the person. It says one of five states:

- `not measured`: no seed pair was graded (a trial may still have run). Measure with `author verify <workflow> --judge-seeds` and `--trial --case <id>` (both spend).
- `measured`: every seed pair got its expected status, and rung 8 and the trial passed.
- `partly measured`: every seed pair got its expected status, but the trial did not run or pass, or rung 8 did not pass.
- `misgraded`: some seed pairs did not get their expected status; the line gives both counts. `evals reasons <workflow> <gate>` shows the judge's reasons.
- `interrupted`: the seed grading stopped before it reached every pair. Run `--judge-seeds` again; passes already earned are kept.

A judge is scored against the bar with `evals score`. Passing never means the judges are right.
