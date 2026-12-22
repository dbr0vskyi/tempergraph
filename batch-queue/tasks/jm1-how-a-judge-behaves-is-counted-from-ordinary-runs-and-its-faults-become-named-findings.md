How each judge behaves is counted from the records of ordinary runs at no model cost, every grade keeps its reason and place, and a judge's repeatable faults become findings that name the criterion, so that an unreliable judge is measured by the loop and not noticed by a person (owner's direction of 2026-12-22; issues: none filed)

Ready (2026-12-22), medium, one run, target 25 USD. ENGINE (generic), `plugins/tempergraph`: no workflow, unit or criterion of a package is named in source or tests; fixtures are made by the tests.

Start note (operator, 2026-12-22). If a criterion conflicts with an accepted decision record or spec, the run stops and asks, naming it; a changed accepted record takes the form "a new record, pointer in the old one". No other stop is expected. This request adds measures and records; it changes no gate's routing and no judge's verdict.

Known to bear on it, read before the plan: the specs that own judgement records and files (the behaviour that says only blockers are written to the judgement evidence), judge reading and unread places, the loop's lenses, causes and filing (the pattern rule, the attribution answer, the rule that a finding names a failing thing), reliability and labels, the evals report and the loop report; and the code: `run/judging.py` (where a warning criterion keeps only its text and status; where UNVERIFIABLE and PARTIAL grades become an escalation), `improve/causes.py` (the catch-all cause for an escalation), `improve/filing.py` (attribution and "no failing thing"), `improve/reliability.py`, `improve/lenses.py`, `improve/loop_report.py`, `improve/judgement_files.py`.

## Measured (a read-only survey of the engine and this machine's records, 2026-12-22)

- A judge graded a warning criterion UNMET with evidence, place and fix; the engine kept only the status. Two pauses showed a person "UNMET" with no reason. 188 of 4,723 judgement records hold a non-met status that is not among the blockers and so has no reason kept.
- A pause because a judge graded without opening the places its grade rests on is a finding today, but its cause is a catch-all word with no criterion id, so it can never pass the rule that a filed finding names a failing thing; and the loop's own model judge answered "not attributed" for a pattern seen in 8 runs, so it was only recorded. A review blocker repeated on two visits is likewise unnamed.
- All 12 judged gates of the workflow in use read as unmeasured: 11 have no labelled case and one is stale; every one of 77 labels was written by an agent and counts in no figure. Nothing about a judge is counted from the runs themselves, although the records hold what is needed: statuses, blockers, re-reads, opened places, cited places, and what the next attempt, a later gate, or the answer at a pause did with a grade.
- First-pass grades are not kept once a re-read replaces them.

## Acceptance criteria

1. Every grade keeps its reason: for every criterion a judge grades other than met or not applicable, of any severity, the judgement record keeps the evidence, place and fix the judge gave, under the same privacy rules as a blocker's today; `why --full` and `status --detail` show them. A pause never shows a non-met grade without its reason when the judge gave one, and says "the judge gave none" when it gave none.
2. Both passes are kept: when a re-read replaces a first grade, the first grade is kept in the record beside the final one, marked as replaced.
3. A table per judged gate and criterion is computed from run records alone, with no model call, over a stated window: how often it was graded and with which statuses; how often its grade could not be verified or was partial; how often it paused a run for an unread place; how often a re-read changed its status; how often a non-met grade of it was followed, with no change to the files it names, by a met grade at the next attempt (a flip); how often the answer at a pause it caused was recorded with the reason "judge error"; and how often a later gate or a recorded post-pass defect contradicted a met grade of it, where such records exist. Each figure carries its count and its denominator; a figure with too few cases says so and shows no percentage.
4. The table is read with one verb in a few seconds on a store of this size, largest fault share first, and the loop report shows per workflow the three criteria with the largest share beside its existing figures. It is labelled as a count from runs, not a calibration: it does not change what `evals bar` says of a judge, and the texts say so.
5. Named findings: a pause for an unread place, a grade that could not be verified, a blocker repeated across visits and a flip each give a finding whose cause names the gate and the criterion id, with a fingerprint equal across threads for the same workflow, gate, criterion and fault word. For these program-decided causes the finding is attributed by the program: no model answer is asked and none can set it aside.
6. Which side is at fault is not guessed: a repeated blocker's finding carries what a program can tell (the same blocker text digest on both visits; whether the files it names changed between the visits; whether the answer at the pause was recorded as a fault of the request, the judge or the step) and no more; the cluster shows these counts so that a person or a cause analysis can tell a criterion's fault from a step's.
7. Existing findings, fingerprints, filed issues and their fix records keep working: a fingerprint that existed before still matches its issue, and the new named findings do not file a second issue for a cluster already filed under the catch-all cause (the spec states the rule that links them).
8. Nothing here files more by itself than the existing caps allow, and no text of a judge's evidence leaves the state root in an issue, a report sent upstream or a cluster name: ids, closed words, counts and digests only. A canary test proves it.
9. Every behaviour has a spec behaviour with an acceptance criterion a test can decide and a test that fails at the base; no test starts a live model session, calls a code host or pins a fixed change note id.

The fails-on-the-base proof is made at the landing review; no criterion asks a step to run a test at the base.

Version and notes: the integration branch holds the unreleased engine 0.13.0; one note of kind `added` in `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.13.0.json`, next free id read at the run's base, written for a user (they can now see which criteria their judges grade unreliably, from the runs they already paid for).

Verify: the repository's declared commands for the engine (`tempergraph.commands.json`).

## Proposed design (not binding)

- Keep the non-blocker grades in the same judgement file as the blockers, under a second key.
- One pure function from the records of a window to the table; the lens emits its findings from the same rows.

## Out of scope

Calibration, scoring, replay and labels (exist; they need spend or a person); changing any judge brief or criterion; proposing or trying a change from these findings; records of defects found after a run passed (a separate request; criterion 3 only reads them where they exist).

Likely files: `run/judging.py`, `improve/judgement_files.py`, `improve/causes.py`, `improve/lenses.py`, `improve/filing.py`, a new module for the table, `improve/loop_report.py`, the command line, specs, tests, one change note.

Must not run beside: a run that edits `run/judging.py`, `improve/causes.py`, `improve/filing.py` or the loop report's figures (start after lr2 is landed; le1 edits `improve/lenses.py` and the loop report: land one before the other's landing review, or merge there).
