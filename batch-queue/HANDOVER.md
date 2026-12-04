# Hand-over: state on 2026-12-04 (read this section first; where it differs from the sections below, this one holds)

## State

- 2026-12-04, night (holds over the next lines): `f10-first-line-wording` (#371; merge `50de63b1`, 1.95 USD, no operator answer) and `m2-phase-row-back-to-plan` (#392; merge `19bd77c5`, 22.20 USD, 5 operator answers: 3 for the stale generated diagram, #430; 1 for the expand check's misread, #431) have landed. Trunk `dbr0vskyi/trunk` at `36bd95cc`, pushed (was `efd86cc5`). Fixed at the landing: `f10`: the record's test still asked for the mark the run removed (`01be7620`), the package README stated the earlier line (`7220815e`); `m2`: the engine fixture of MAP-AC15 had two items and read no finding (`60605750`), the README row and the module description (`0950ac01`). Change notes now to `E0.11.0-11` (engine) and `E0.8.0-5` (`temperspec-tgraph`) (`ca7fe3b4`, `28eb36f9`); the three package stamps renewed (`36bd95cc`). Installed engine 0.11.0, digest `f4f1fe263dbc`. Both issues are released free with a result comment; they stay open (an issue closes on the merge into `main`). Ledger: `HAND-CHANGES.md`, 96 rows.
- `g1-gates-share-the-machine` (#400) has ended (49.51 USD, 6 operator answers) and its **landing is in progress** by another agent: its ledger rows and its result comment are not written yet, and its change note takes the next free id after `E0.11.0-11`. #400 stays open after the landing for #437. No run is live in either slot.
- Note of the landing review of `g1`, not verified: until the follow-up #437 lands, code and outcome gates are staggered by hand; workaround `--set run.self_check_defer_share=0.5`. (The review's reason: the turn is taken only by a command whose latest run was killed or ran over 0.8 of its limit; recorded suite runs of 1,206 to 1,435 s against a threshold of 1,440 s would not take it. The workaround's price by the same review: previews leave the suite to the gate.)
- New issues of the three landing reviews, none with a request file yet, none assigned: from `g1`: #437 (the turn is taken only by a command already recorded as long), #438 (a stop request is not seen during a wait for the turn), #439 (a token whose owner died in a live run keeps others waiting), #440 (`wait --any`, commands left after a second kill, no order between waiters, spec and test ids). From `m2`: #441 (the expand step is not told how to correct a row sent back, and its checks refuse the natural correction; the highest risk, the loop budget is 1), #442 (each trip back starts a step and a judge session again for every earlier phase), #443 (four cases of a row at fault that still spend the item's retries; criterion 3 of #392 is met for a spent loop budget only), #444 (tests left out). From the run of `m2`: #430, #431. `f10` left no issue; one point for the owner is on #371 (an outbox entry queued with the earlier line is sent as it is; related #411).
- Owed: the count on #384 over the next 10 runs that reach `phase` (blocks on `ts-phs-change` with `defect_in: phases` that end in a pause, and the sessions of earlier phases after a trip, #442). Not recorded by this bookkeeping, to check with the landing agent: the stats rows of `f10` and `m2` (`publish-stats.sh`), the prune of their worktrees, the registered `temperspec` version after the stamps.
- `drafts/structure-change-rules.md`: the rule `back-not-from-a-map-item` is in force as reworded; MAP-B11 is lifted for sequential maps and kept for concurrent ones.
- 2026-12-04, evening (holds over the next lines): the owner accepted every recommendation of the gate guidance (G1 to G8), of the delegation note (D1, D2) and of Q27 to Q30, with one condition, generic first ("Decided 2026-12-04, gates and delegation" below; rule 18). Ten requests were written from the two notes: `q1` to `q7` (gates) and `e1` to `e3` (delegation), each marked ENGINE (generic) or PACKAGE (temperspec); issues #421 to #429, and #391 for `q7`. The three drafts were swept for engine text that named one workflow's specifics. `OWNER-QUESTIONS.md` holds no open question, only the owner's own actions. `needs: owner-decision` is off #391.
- 2026-12-04, later (holds over the next line): `g1-gates-share-the-machine` is live in slot 1 and `m2-phase-row-back-to-plan` in slot 2. New requests from the ledger of hand changes (`HAND-CHANGES.md`, 89 rows): `h2a-unmeetable-criterion` (#402, ready), `h1-tests-through-the-real-path` (#418, ready), `h4-discovery-proposes-capability` (#420, ready), `h3-second-python-version` (#419, ready, small); the umbrella `tasks/h2-landing-as-a-unit.md` (#322) with the drafts `drafts/h2b-landing-review-unit.md` and `drafts/h2c-merge-duties.md`. The order below puts `h2a` and `h1` next in slot 1 (Q30, confirmed by the owner, D37).
- No run is live (2026-12-04, morning). Next by the order below: `g1-gates-share-the-machine` in slot 1; `m7-gap-flag-escalation` is first in slot 2 and shares `run/gate.py` with `g1`, so beside `g1` slot 2 takes `f10-first-line-wording` (`f9` shares `settings.py` with `g1`) and `m7` starts when `g1` has landed.
- Landed on 2026-12-04, morning, as one merge of the side branch `land/d2m3` (removed, with its worktree; merge `91c4952c`): `d2-loop-reporting-record` (#399; merge `a86013c2`, 9.58 USD), `m3-proposal-judge-reads` (#394; merge `79c09476`, 10.96 USD), `m4-polish-or-avoidable-repeat` as thread `m4b` (#396; merge `e7082eae`; stopped by the operator at its fourth review visit, 40.13 USD, and landed with a review) and `i325` (#325; merge `731ff104`, 12.76 USD, four operator answers). #399, #394 and #325 are released free; #396 is released `queued` (the four kinds of repeat not built are #415; the fixable-or-local judge is in `f2b`). Result comments are on the four. The worktrees of `d2`, `m3`, `m4`, `m4b` and `i325` are pruned; the stats rows are published (`dbr0vskyi/stats` at `eec430f2`, 226 rows). Thread `temperspec/m4` ended with exit 5 (3.08 USD) and could not be re-opened (#413).
- Fixed at this landing, each with a test that fails without it. `i325`: the pointer match asked for a line that ends with the path, so the pointer lines `d1` and `d2` wrote failed the landed check (`707400ef`); a run that removed an accepted record passed (`daaf70a2`); eight stand-in runs put the cases through the real gate (`93b76e12`); a bare `pytest` in the package folder exited 2 at collection, now `pytest.ini` names `tests` (`9b0d0655`). `d2`: the record states that filing is enabled without the graded sample and the deny-scan's classes, and the restated rules the restatement had dropped (`f8ca9000`); its test asked for marks #396 had built (`2ea34638`). `m4b`: a `defect_in` that is not a string ended the run (`8b9f266d`); a pause for a spent loop budget left `retries_spent` with no unit (`2431a677`). `m3`: a judge folder that cannot be written left a `drafted` record with no judge (`b66ef9c0`, PJG-B10). Suites at the landing: engine 5,093 passed, 22 skipped (1,582 s); package 1,259 passed (1,305 s, a bare `python -m pytest` in the package folder); `ruff`, `mypy` and the version check clean.
- Left from this landing: #415 (four kinds of repeat), #416 (a verification command that verifies nothing is marked environmental), #417 (a plan adds a command no step has run). On #325: a record is read as replaced when another base record's `Context` names its file beside a word starting `replac` or `supersed`; a replaced record that gains a pointer line is read for every section (ABH-B9). The artifact review of the stopped thread `m4b` did run (1 observation kept, 0.40 USD): its record came 23 minutes after the stop, at the end of the loop pass, and a report read before that shows none; no issue was filed for it.
- Landed on 2026-12-04, as one merge of the side branch `land/f1b` (removed, with its worktree): `f1b-notice-and-listing` (part of #367; merge `3d874fdc`) and `m1-output-over-cap` (#391; merge `18c5f978`, 13.70 USD). #367 is released `queued` (the modes `f1a`, the publish check `f2a` and the rest remain), #391 is released free; result comments are on both. The worktrees of both threads are pruned; the stats rows are published (`dbr0vskyi/stats` at `0c51d4a7`, 213 rows).
- Trunk `dbr0vskyi/trunk` at `fda0da95`, pushed: `main` (`729263d1`) + `d1`, `fbody`, `o3`, `f1b`, `m1`, the fix of `m1`'s regression (`2f297bb5`, `16042fdc`), `d2`, `m3`, `m4b`, `i325` + `batch-queue/`. The trunk's copy of `batch-queue/` is refreshed with `git rm -r -q batch-queue && git checkout origin/dbr0vskyi/batch-queue -- batch-queue/`, so removed files disappear. Engine 0.11.0, not released (change notes `E0.11.0-1` to `E0.11.0-9`); `temperspec-tgraph` 0.8.0, not released (change notes `E0.8.0-1` to `E0.8.0-3`). Installed engine: 0.11.0, digest `6705029216bd`; `temperspec` registered as `0.8.0+d9297e11550c`; `run temperspec --check` is `ok` for `g1-gates-share-the-machine.md` and `f1a-safe-form-and-modes.md`. Stage 9 pull request: #385 (draft; body updated 2026-12-04 with the four landings; its Pages check is red until 0.11.0 has a date, set when the merge is prepared).
- `f1b` was stopped by the operator at its seventh independent-review visit (38.52 USD; 7 review visits, 3 discovery visits): criterion 3 (the exit output names each report sent at that exit) cannot be met in the default mode, where the loop files after the exit. **Operator's amendment of criterion 3, open to the owner's word:** at every final exit whose filing is on, one line on standard error (and `loop: {after_exit, repositories, notice}` with `--json`) says that the loop runs after this exit, may file reports to the named repositories from the signed-in code-host account unless turned off, and that `tempergraph improve reports` lists what was filed; the notice is given with each report sent to another repository; `status` names reports. The notice names today's switches (`--dry-run`, `loop_dry_run`, `TEMPERGRAPH_AUTONOMY=record`, `TEMPERGRAPH_LOOP=off`, `loop_autonomy` at `record`); `f1a` updates the wording when the modes land. The need the stop shows is #402 (a gate that keeps sending a run back for a criterion that cannot be met; related #359, #360).
- Left from the two landings: a draft pull request and a reopen are not reports (#403); script results are not sized (#404); the exit line omits child workflows' repositories (`run/runner.py:640`) and is printed also when every target is the run's own repository (on #367); EVT-B13 omits `value_overflow` and old `value_clipped` issue names have no reader (on #391). Regression risk of `m1` from recorded values: `gap_finding` 5 of 546 over 2,400; `phase_note` 0 of 430; `component_finding` not measured; no records for the two other packages.
- **Owed: the recurrence count for #382** after the next runs (first `d2` and `m3`), posted on #382 until `m5` (#395) lands: the share of `gap_finding` values over 2,400, the `value_overflow` records at `read_gap`, and the `judge_blocked:ts-rdg-answers` blocks per judgement. Baseline before: 235 of 565 reading findings over 1,500 characters.
- **First run after a landing:** read what the loop filed with `tempergraph improve reports`, then review and grade each report. On this machine the verb lists 17 sent, 0 waiting, 0 withheld on 2026-12-04 (13 new issues: #198 to #200, #382 to #384, #405 to #410, #414; 4 "seen again" comments: #382 from `temperspec/f1b`, #382 and #405 from `temperspec/m4`, #384 from `temperspec/i325`); the outbox is empty. The runs after this landing are the first on an engine that holds the rule of #396. The loop's review of `f1b` (104 sessions) kept 3 artifact findings, one of them the blocked criterion, and found none of the 5 ledger defects the landing fixed.
- Operator tools: `launch.sh` is retired (`~/tg-runs/retired/launch.sh`); `run --detach` and `resume --detach` have both been used on real runs. Starts and resumes are `tempergraph run|resume … --detach` with `~/tg-runs/bin` first on `PATH` and `TMPDIR=/var/tmp/batchruns`. `tempergraph why <thread>` and `tempergraph improve reports` exist. `why.sh`, `waitany.sh`, `after.sh` and `land.sh` stay until their requests land. Where the sections below name `launch.sh`, this line holds.
- Runs are started with `tempergraph run … --detach --set run.loop_issue_cap=50` until `f9` lands.
- `--pause-before` holds for the call that carries it only, by design (`run/runner.py:119`, `:404`; documentation gap #401): given at `run`, it does not hold after a resume that does not repeat it (seen on `m1`), so it cannot be used to stagger suites. Until `g1` lands the orchestrator starts the second run only when the first is past its code gate, or accepts the risk for a run whose verification is short.
- The owner answered every item of `OWNER-QUESTIONS.md` on 2026-12-03 and 2026-12-04 ("Decided 2026-12-03 and 2026-12-04" below). He answered Q23 to Q26 later on 2026-12-04 ("Decided 2026-12-04, later" below). Q27 to Q30 were answered on 2026-12-04, evening (D34 to D37). What is in that file now: the actions only the owner can take.
- Old engine copies on this machine were pruned on 2026-12-04; 4 remain.
- Labels on 2026-12-04: `needs: owner-decision` is off #189 and `needs-triage` is off the closed #281. Priorities were set in standalone mode on 2026-12-04 (table below): #360 `priority: P1`; #359, #363, #379, #380, #381 `priority: P2`; `needs-triage` is off the six. `needs: owner-decision` is on #391 (Q28).
- New requests of 2026-12-04: `m7-gap-flag-escalation` (#412), `d2-loop-reporting-record` (#399), `i287` (#287), `g1-gates-share-the-machine` (#400), `i301b` (#301 slice 2); `r1-discovery` (#316) is unparked and rewritten in the request form. Changed: `f9` (criterion 5, the test of #195), `f2b`, `f4b` (the owner's answers written in).

## Taken in standalone mode on 2026-12-04, owner may overrule

The orchestrator worked alone on the night of 2026-12-04. Each line is a decision it took in the owner's place; the owner's word replaces any of them.

| Decision | Why | How to undo |
|---|---|---|
| The question `d2` asked at its owner pause was answered `a`: one record is replaced (`one-loop-issue-per-cause-read-from-the-label-list`); the run-store record is left untouched | D33: a record on another subject that is touched outside its decision is left as it is | A small follow-up record that restates the run-store record with the point changed and replaces it whole |
| The form-check and outcome pauses of `d2`, and those of the same kind as on `d1`, were answered `proceed` | Every criterion was met or not applicable, or one was PARTIAL and asked only for a suite run; the pause is the gap flag (#412) | Review the point at the landing (held on `land/d2m3`), or `rerun --from <unit>` |
| `i325` was moved ahead of the loop-filing requests in slot 1 and started | The loop-filing requests share spec files with `d2`, whose landing is held; `i325` shares none | Stop the thread; the order line above goes back to `f1a` first |
| The exit line that says the loop files after the exit keeps printing when every target is the run's own repository | Left from the `f1b` landing (on #367); one line, and it is true in that case too | A comment on #367 that asks for the line to be left out in that case; one request |
| Six issues were given their suggested priorities: #360 `priority: P1`; #359, #363, #379, #380, #381 `priority: P2`; `needs-triage` removed from the six | The same as D27 for their neighbours; the queue reads priorities | Change the labels |
| The reading findings (`gap_finding`, `component_finding`) are kept whole when over their size (commit `2f297bb5`); the engine default "fail and retry" stays | `m1`'s new default ended thread `m4` with exit 5 on its first run (3 of 6 reading items over 2,400) | Revert `2f297bb5`; the engine is unchanged |
| `m4` was started again as thread `m4b` | The stopped thread could not be re-opened: `retry` ended at once with exit 4 and `back:read_gap` was refused (#413); 3.08 USD of work was paid again | Nothing to undo; the stopped thread `temperspec/m4` is kept |
| #406 was closed as not planned; #405 and #409 were left open until `m4` landed (closed since, the row below) | #406 is noise (a recovered check failure sent from the outbox, #411); the close mutes `check_fail:plan` for 30 days (ISS-B3). #405 and #409 are polish under the rule of 2026-12-03, which `m4` (#396) will enforce | Reopen #406 (ends the mute); close or keep #405 and #409 by hand |
| The landings of `d2` and `m3` were prepared on the side branch `land/d2m3` and held while runs were live | The merge needs the trunk's stamp files and then a re-stamp, which must not happen under a live run | Landed since (the row on the merge of four runs below) |
| The code pause of `i325` (`environmental`) was answered `retry`, with the working test command in the feedback | The plan's third command, a bare `python -m pytest` in the package folder, exits 2 at collection at the head and at the base, so it verified nothing; `proceed` would have gone on unverified (#416, #417) | `rerun temperspec i325 --from code`; the cause of the failing command is gone on the trunk (`pytest.ini`, `9b0d0655`) |
| `m4b` was answered `proceed` at its pause in phase `p6`, where the judge's open point was an optional remark, then STOPPED at its fourth independent-review visit (40.13 USD) and landed with the review's fixes | The review kept sending the run back; each visit cost more than the fix by hand (as `f1b`, #402) | Revert merge `e7082eae` and the fixes `4e9c129b`, `34cf67cb`, `8b9f266d`, `2431a677`; `rerun temperspec m4b --from independent_review` |
| Four runs were landed together as one merge of `land/d2m3` (`91c4952c`): `d2`, `m3`, `m4b`, `i325` | `d2` and `m3` were held while runs were live; `m4b` and `i325` finished the same night, and one pass of the suites and one re-stamp serve the four | Revert `91c4952c`; each run's own merge commit is inside it (`a86013c2`, `79c09476`, `e7082eae`, `731ff104`) and can be merged again alone |
| #405 and #409 were closed as not planned by the rule of #396, now on the trunk | Both are polish: the block was cleared by the next attempt with no pause. The close mutes each cause for 30 days (ISS-B3) | Reopen the issue (ends the mute) |
| `g1-gates-share-the-machine` was moved to the front of slot 1 and the new request `m7-gap-flag-escalation` (#412) to the front of slot 2 | Two runs' suites ended each other on three pairs in two days, and the operator staggers gates by hand; the gap flag cost 8 pauses in 7 of 31 threads in a week, three with nothing unmet | Put `g1` back after `r1-discovery` and `m7` after `m6` in the order lines |
| `m2`'s questions were answered with the narrow engine route (2026-12-04): a route back from an item of a map whose items run one after another is the map's own trip, counted on the map's loop budget; the refusal of MAP-B11 is kept for maps whose items run at the same time | The operator's decision under the owner's hand-change rule of 2026-12-04 ("if we really need to do it or it's conceptual constraint"), after an analysis: MAP-B11's stated reason, a reset of siblings, holds for concurrent maps only; MAP-B11 is a spec behaviour and no accepted record is replaced. The run writes the spec edit and the decision record | Stop `m2`, or at its landing keep the package-only route and leave MAP-B11 as it is |
| `h2a-unmeetable-criterion` (#402) and `h1-tests-through-the-real-path` (#418) were put next in slot 1, ahead of the remaining loop-filing requests | They remove the two largest groups of hand changes a request can remove now and the two 40 USD loops (the Order section; confirmed by the owner, D37) | Put `h2a` and `h1` after `r1-discovery` in the order line |

Filed from this landing's records: #415 (the four kinds of repeat #396 left), #416 (a verification command that ends at collection at the head and at the base is marked environmental), #417 (a plan adds a verification command no step has run). Filed and commented from the night's records: #411 (an outbox entry is sent as it was queued), #412 (a judgement with nothing unmet pauses on the gap flag: 8 pauses in 7 of 31 threads, 2026-11-30 to 2026-12-04), #413 (a thread stopped at a spent retry budget cannot be re-opened); a question on #391 (Q28) and a note on #395 (the estimate of `m1`'s regression risk did not hold: 4 of 11 first reading attempts over 2,400 in `m4` and `i325`, against 5 of 546 estimated).

## Live loop issues, graded (state on 2026-12-04)

Ten live loop issues and one "seen again" comment are graded: #382 to #384 on 2026-12-03 (table in the section of 2026-12-03 below), #405 to #410 on 2026-12-04 (delivered from the outbox by the loop pass of `temperspec/d2`, #411), and #414 with the comment on #384, both from the loop pass of `temperspec/i325`. The passes of `m3`, `d2`, `m4` and `m4b` sent nothing else after 2026-12-04T00:30Z. Each has a comment "Grade of 2026-12-04".

| Issue | Cause | Unit | Recorded by | Grade | Filed under the rule? | Action |
|---|---|---|---|---|---|---|
| #405 | `judge_blocked:ts-rdg-cited` | `read_gap` | `f1b` | actionable (weak) | no: polish (items `U2` and `U4`, each met on the next attempt, no pause) | closed as not planned by the rule of #396 (mutes the cause for 30 days) |
| #406 | `check_fail:plan` | `plan` | `f1b` | noise | no: the delivering pass had ruled it `recovered` | closed as not planned (mutes the cause for 30 days) |
| #407 | `judge_blocked:ts-plan-spec` | `plan` | `f1b` | actionable | yes: the block paused (`retry_budget`; the retries were spent by two `ts-plan-form` check failures) | open |
| #408 | `check_fail:outcome` | `outcome` | `f1b` | actionable | yes: `ts-traced` sent the run back to the plan (4.67 USD) and it never reached the outcome again | open; related #151, #197, #402 (the same run, another criterion) |
| #409 | `judge_blocked:ts-exp-design` | `expand` | `f1b` | vague | no: polish (met on the next attempt, no pause) | closed as not planned by the rule of #396 (mutes the cause for 30 days) |
| #410 | `judge_blocked:ts-dis-general` | `discovery` | `m1` | actionable | yes: the block paused (`unresolved_gap`, 0 of 2 retries used); the step's part was polish, the pause is #412 | open |
| #414 | `retry_passed_unchanged:command_killed` | `code` | `i325` | actionable | yes: the cause is not one the repeat rule classifies, so it files by its pattern (1 machine, 3 requests, 3 runs) | open; two causes under one name: a command ended at its limit while a second run's suite ran (`g1`, #400; the recurrence count is #415), and `ts-code-order` with `ts-code-ruleread`, which a retry cannot change and which passed at the next attempt (one retry session, 0.22 USD, and one more run of the commands); related #402 |
| #384, comment | `judge_blocked:ts-phs-change` | `phase` | `i325` | noise (polish) | no: 1 block at item `p1`, met at the next attempt, no pause at the unit; `repaired` with the changed-files record, `undecided` on this thread's older records | the issue stays open on its earlier grade |

- Rates over the 10 graded issues: 7 actionable (2 of them weak), 2 vague, 1 noise; the one graded comment is noise. The bar is read over 20 graded.
- All loop issues so far, 17: 7 of 2026-11-25 and 2026-11-26 (#114 and #117 open; #115, #116, #198, #199, #200 closed as duplicates, not graded on this scale) and the 10 graded. Open now: #114, #117, #382, #383, #384, #407, #408, #410, #414. Closed as not planned (cause muted for 30 days): #405, #406, #409.
- By the owner's rule of 2026-12-03, 5 of the 10 should have been filed: #384, #407, #408, #410 and #414. Not by the rule: #382, #405 and #409 (cleared by the next attempt), #383 (vague; two unrelated check ids), #406 (recovered). The rule as built (#396) agrees on 8 of the first 9: it files #384, #407, #408, #410, holds back #383, #405, #406, #409, and holds back #382 (graded actionable, weak) as `undecided`, because that thread's records were written before the fields the rule reads.
- Reports on 2026-12-04: 17 sent, 0 waiting, 0 withheld; the outbox is empty.

## Order

Slot 1 (the queue): `g1-gates-share-the-machine` (ended; landing in progress) → `h2a-unmeetable-criterion` → `h1-tests-through-the-real-path` → `q5-temperspec-gate-noise` (`q5a`, `q5b`) → `q6-requirement-reading-before-code-gate` → `q2-not-decided-and-remarks` → `q4-criteria-selected-before-judging` → `q3-normalise-before-check` → `q1-gate-rules-and-audit` → `f1a-safe-form-and-modes` → `f2a-publish-check` → `f5-review-mode` → `f4b-report-grades` → `f2b-gate-judge-and-criteria` → `rel1-releases-follow-tags` → `i287` → `r1-discovery` → `h4-discovery-proposes-capability` → `h3-second-python-version` → `e1-delegation-capability` → `e2-engine-provided-delegation` (DRAFT) → `e3-discovery-readers` (DRAFT) → the rest as before: `o1b-stop-document-2` → `o2-wait-for-agents` → `o4-operate-skill` → `o2b-wait-timeout` → `o1c-stop-document-3` → `s1-overview-index` → `a1-attention-document` → `a2-question-shape` → `a3-attention-page-file` → `a3b-attention-page-progress` → `i307b` → `r3-suite-reuse` → `i303` → `i301a` → `i301b` → `i210b-report-fields` → `i208b-loop-switches` → `i283` → `i228a` → `i83b`, `i83c` → `r6-lane-setting`, `r4-code-mode`, `r2-quick-limits`, `r5-quick-escalation` → `i280` → `i277c-cost-signal` → `i295b` → `i296`, `i256`, `i211a`, `i203b`, `i282`, `i255b`, `i196c`; after the measure of `i134` (10 runs): `i134j-judge-retry`; parked: `i134a`, `i134b`. Landed and out of the order: `d2`, `i325`.

Slot 2 (the loop's own issues and what blocks the loop from fixing them): no run is live. The follow-up of `g1` (#437: the command turn is taken only by a command already recorded as long; no request file yet; starts when `g1` has landed) → #430 (`author verify` cannot heal a stale diagram; no request file yet) → #431 (`ts-exp-links` reads prose; no request file yet) → #441 (the expand step's correction of a row sent back; no request file yet) → `m7-gap-flag-escalation` (#412) → `f9-no-issue-cap` → #443 (rows at fault that still spend retries; no request file yet) → #438, #439 (a stop during a wait for the turn; a token whose owner died; no request files yet) → `m5-cause-rate-per-version` → `m6-proposer-inputs` → the rerun of the loop's proposer for #384 (an operator step, about 2 USD; Q29: once the proposal judge, landed with `m3`, and the proposer's inputs, `m6`, are on the trunk) → the follow-up of #396 (#415; no request file yet) → #442 (sessions of earlier items after a trip back; no request file yet) → #440, #444 (small follow-ups of the two landing reviews; no request files yet) → `p1-proposal-flow-changes` (two runs, `p1a` then `p1b`), falling back to slot 1's next request that shares no file with the run in slot 1. An issue with no request file is passed over until its request is written (at most 5 criteria, the need and not the design); it keeps its place. Landed and out of the order: `m3`, `m4`, `f10`, `m2`.

- Order of 2026-12-04, evening (owner: every recommendation accepted, Q30 confirmed; the orchestrator's lines). The lines above are as given. No place in them was changed for shared files; these timing constraints follow from shared files:
  - `m7` and `h2a` both edit `run/gate.py` and `run/judging.py`: they do not run side by side. While `h2a` is live, slot 2 takes `f9` (free once `g1` has landed), `m5` or `m6`; `m7` runs beside `h1`, `q5` or `q6`, which are package only.
  - `q2` starts only when `h2a` and `m7` have both landed (the note on `m7` and `q2` below). If slot 1 reaches `q2` earlier, it takes `f1a` first and comes back.
  - `q2`, `q4` and `q3` share `run/judging.py`, `run/gate.py`, `contracts.py` and the judge and check contract specs: one at a time, in that order, and none beside `m7`.
  - `h1`, `q5`, `q6` and `q7` edit the package's `checks.py`, `outcome.json` or `__init__.py`: none runs beside another of them (`m2` has landed); each may run beside an engine-only run.
  - `q1` shares `improve/proposals.py` with `m6` and `p1` and does not run beside either. `q1` and `p1` both put a rule set into the engine: whichever lands first builds the home and the rendering into the proposer's brief, the second adds its rule set.
  - `e2` and `e3` are DRAFT (rule 5): they keep their place and are passed over until their open questions are answered; `e3` also waits for `e1` and `e2`.
  - Added 2026-12-04, night, with the new issues of the landings of `f10`, `m2` and `g1` (the limits above are kept):
    - #437 is first in slot 2 because it removes the by-hand staggering of code and outcome gates. Its fix touches the same engine files as `g1` (`run/checks.py`, `run/command_turn.py`, `run/nodes.py`, `settings.py` and the command turn spec), so it starts only when `g1` has landed, and it takes `g1`'s limits: not beside `r3-suite-reuse`, `a2`, `i287`, `i303`, `i211a`, `i255b` (the command runner), `f9`, `i208b`, `e1` (`settings.py`), `q3`, `e2` (`run/nodes.py`), nor beside #438, #439 or #440, which edit the same files; those three run one at a time.
    - #430 (the `author verify` ladder and the package's regeneration declaration) and #431 and #441 (the package's `specfmt.py`, `checks.py`, `prompts/expand.md`) do not run beside `h1`, `q5`, `q6`, `q7`, `h4`, `h3`, `i287`, `r1-discovery` or each other; each may run beside an engine-only run.
    - #443 edits `run/judging.py` and the package's phase files: not beside `m7`, `h2a`, `q2`, `q4`, #441. #442 edits `run/nodes.py`, `run/mapping.py` and `map-unit.spec.md`: not beside `q3`, `i287`, `i303`, `e2`, #437, #444.
- `q7-reading-gate-asks` (#391, Q28; small, package only) is not in the lines the orchestrator gave. It takes the second slot beside an engine-only run in slot 1 from `q2` on (rule 2), or follows `q6`.
- **`m7` (#412) and `q2` (#422) both change how a gate treats what a judge flags; they do not contradict, and `m7` goes first.** `m7` decides the gap flag: a judgement with nothing unmet goes on, one whose only open point is a PARTIAL blocker with a fix is retried, a real gap asks a person. `q2` leaves the gap flag as `m7` leaves it (its criterion 5) and adds what `m7` puts out of scope: a remarks list that never blocks, a check result that is not decided, and a block that names its place and owner. One point to watch at `q2`'s discovery: `m7`'s criterion 2 retries a PARTIAL blocker with a stated fix, and `q2`'s criterion 4 does not retry a block that names no place in the step's artifact; the two meet on a PARTIAL blocker whose fix is "read this file". `q2` is written to take that case (a re-read, as JDG-B15 to JDG-B20 already do when the judge sets its mark); if `m7`'s run settles it otherwise, `q2`'s criterion 4 is checked against the landed spec before launch. `h2a` (#402) also lands before `q2`: its "the criterion cannot be met as written" is the third owner `q2`'s criterion 4 names.
- New requests of 2026-12-04, evening, each ENGINE (generic) or PACKAGE (temperspec): `q1` (#421, engine, ready), `q2` (#422, engine, ready), `q3` (#423, engine, ready), `q4` (#424, engine, ready), `q5` (#425, package, ready, two slices), `q6` (#426, package, ready), `q7` (#391, package, ready, small), `e1` (#427, engine, ready), `e2` (#428, engine, DRAFT), `e3` (#429, package, DRAFT).

- Why `h2a` and `h1` go first (operator, 2026-12-04; confirmed by the owner, D37): of the 89 hand changes of 2026-12-01 to 2026-12-04, they remove the two largest groups that a ready request can remove now. `h1` (#418): 16 rows, tests that bypass the real path. `h2a` (#402): 11 rows, and the two loops that cost the most of any run of the four days (`f1b` 38.52 USD, `m4b` 40.13 USD, both stopped by the operator); it is also the base of the largest group, 26 rows the run's reviews did not see, whose slice (`h2b`) is a draft that needs `h2a`'s "fix at landing". The loop-filing requests after them are then built by runs with both in force.
- `h2a` shares `run/gate.py` with `g1` and `m7`: it starts when `g1` has landed, and `m7` does not run beside it. `h1` is package only and does not run beside `m2` (the package's `checks.py`); beside `h2a` it runs only if `h2a` is split and its engine part (`h2a1`) is the one live.
- `f10-first-line-wording` has landed (2026-12-04, night) and is out of the order.
- `m7` shares `run/gate.py` with `g1`, and `f9` shares `settings.py` with `g1`: neither runs beside it, nor before its landing is done (`f10` ran beside it and has landed).
- `d2` has landed: the loop-filing requests (`f1a`, `f2a`, `f2b`, `f5`, `f9`, `f10`) no longer wait for it.
- `p1-proposal-flow-changes` (#397 slice 1) is ready (D30 to D32) and is last in slot 2, after `m6` and not earlier: it shares `improve/proposals.py` with `m3` and `m6` (and with `i283`, `i282`, `i228a`), and it adds a decision record (`d2` has merged). Its rule set is `drafts/structure-change-rules.md`, accepted by the owner as a first version that grows through the loop (D34).
- Not drafted as requests, after the P1 queue: #355 (its first step is the record that supersedes `observers-read-files-not-sockets`, D29), #356, #357, #358.

## Decided 2026-12-03 and 2026-12-04 (the rest of `OWNER-QUESTIONS.md`)

The owner's words: "Q1: keep recommended. Q5: do now. Q8, Q9, Q10, Q11, Q12, Q19: go with recommendation. Q13: do. Q14: do. Q15: do. Q16: go with recommendation. Q17: prune. Q18: go with recommendation." Another agent posts the decision comments on the issues.

| Decision | Where |
|---|---|
| D16 (was Q5). The paperwork for the owner's overriding decisions on loop reporting is done at once ("do now"), as one decision record, before the requests that build the behaviour | #399 (new); `d2-loop-reporting-record.md` (ready, first in slot 1; Q26 answered, D33) |
| D17 (was Q8). #287 and #325 run right after the loop-filing sequence | `i287.md` (new, ready), `i325.md` (kept) |
| D18 (was Q9). Proportional discovery (#316) is unparked after the loop sequence; the risk the owner accepts is thinner discovery where it was needed, so a run that turns out larger returns to triage and takes the bigger flow | `r1-discovery.md` (ready, 5 criteria; criterion 3) |
| D19 (was Q10). A request lets two runs' gates share the machine; one run at a time by hand until it lands | #400 (new; related #189); `g1-gates-share-the-machine.md` (ready) |
| D20 (was Q11). Friction judge: it runs on paused segments only; the owner marks a filed finding actionable or noise until 20 are graded; the money cap stays 0.25 USD per judged exit | `i301b.md` (new, ready once `i301a` has merged) |
| D21 (was Q12). The decision rule keeps whole replacement only; `decision.rule.md` is not changed | `d2-loop-reporting-record.md` ("Which records the new record replaces"), rule 13 |
| D22 (was Q19). (a) A package or an operator may add publish-gate criteria; an added criterion may withhold or require, never loosen. (b) The owner's grade counts toward the bar; an agent's is a suggestion. (c) A first graded sample of 9 is enough for a first test in review mode; the bar's 20 are waited for before a declared dry run is dropped for good. (d) #195 gets a test with two overlapping filings of one cause and is then closed | `f2b-gate-judge-and-criteria.md` (criterion 4), `f4b-report-grades.md` (criteria 2 and 3), `f9-no-issue-cap.md` (criterion 5: it edits the filing lock) |
| D23 (was Q1). The refusal of a detached-start ticket that disagrees with what the process sees itself is kept ("keep recommended") | DTR-B11 (`detached-runs.spec.md`), #321; no request |
| D24 (was Q13). The prepared executor answers are posted as the owner's decisions ("do"): an API key is the supported sign-in and an own sign-in is for attended probes only (#35); API and cloud credentials only (#37); the gateway wrapper is a launch route of `claude`, its plugin on step sessions only (#107) | #35, #37, #107 |
| D25 (was Q14). #173, #271 and #281 are closed as completed ("do"). #114 and #117 are not duplicates; #39 is kept for the question counts | #173, #271, #281 |
| D26 (was Q15). The orchestrator picks the merge day as each stage's release date in `site/blog/releases.json` ("do"), as for 0.10.0 (D1) | rule 7; the stage pull request |
| D27 (was Q16). The suggested priorities of the issues filed 2026-12-01 to 2026-12-03 are accepted in bulk; `needs-triage` comes off them | #352 to #358, #361, #367 to #373, #379 to #381, #386 to #388 |
| D28 (was Q17). Old engine copies on this machine: "prune". Pruned on 2026-12-04; 4 remain | this machine |
| D29 (was Q18). The attention page's server gets a record that supersedes `observers-read-files-not-sockets`; that record's status text does not make it open to amendment | #355 (its first step) |

## Decided 2026-12-04, later (Q23 to Q26)

The owner's words: Q26: "in case they are about same, keep one, no otherwise". Q23: "go with recommendation with further re review of decision." Q24: "go with recommended but we should define criteria for something like splitting and other operations, like 'new node should have verifiable outcome', I think we will need to create a whole set of rules and extend them with the time with loop". Q25: "go with recommendation".

| Decision | Where |
|---|---|
| D30 (was Q23). A flow change that fewer than 8 recorded cases of the case set reach lands on a person's review with no trial required, and says so with the count. The decision is re-reviewed ("To re-review" below) | #397; `p1-proposal-flow-changes.md` (criterion 3) |
| D31 (was Q24). A proposed new unit, or a pass of a split, comes with its own gate and is admitted as a whole unit. And the owner asks for criteria for splitting and the other structural operations, as a set of rules that grows through the loop | #397; `p1-proposal-flow-changes.md` (criteria 4, 5 and 6); first rule set drafted in `drafts/structure-change-rules.md` (Q27) |
| D32 (was Q25). The reviewed case set (#180) is needed only before the first trial; until then every flow or artifact proposal is review only | #397, #180; `p1-proposal-flow-changes.md` (criterion 3) |
| D33 (was Q26). The orchestrator's reading of the owner's words: a new decision record replaces whole only the older records on the same subject; a record on another subject that is touched in one point of its decision gets a small record of its own that restates it with that point changed and replaces it whole; one touched outside its decision is left as it is, with the reason stated. For `d2`: `one-loop-issue-per-cause-read-from-the-label-list` is replaced; `improvement-data-is-a-requirement-on-the-run-store` and `own-observability-first-export-deferred` are left as they are | #399; `d2-loop-reporting-record.md` ("Which records the new record replaces", criteria 2 and 4) |

## Decided 2026-12-04, gates and delegation (G1 to G8, D1, D2, Q27 to Q30)

The owner's words (2026-12-04): "I accept the recommendations. the only thing that we need to make sure that we don't have specs related things hardcoded in engine/tempergraph, we should not build engine on specifics of given workflow, we need to extract generic approaches that helps us to create better workflows and improve existing with time based on self-improvement loop and apply those in engine." Decision comments are on #277, #397, #391 and #384.

| Decision | Where |
|---|---|
| Generic first (the owner's condition; it holds for every row below). Nothing specific to one workflow is built into the engine. The engine gets the generic capability or rule, stated in workflow-neutral terms and proven with an engine fixture that names no workflow; the workflow package applies it. An approach that proves itself in one workflow is extracted into a generic engine rule or capability over time, through the improvement loop: evidence in a workflow, a neutral statement, an engine rule or capability with a fixture, the audit checks it for every workflow, the loop measures and proposes changes | Rule 18; accepted record `the-engine-names-no-workflow`, `engine-workflow-boundary.spec.md` (EWB-B2, EWB-B6, EWB-B7; the engine suite scans its source for the names packages declare, EWB-B3 to EWB-B5); `drafts/gate-design-guidance.md`, section 0 |
| G1. A check may be preceded by a recorded normalising step that repairs pure form in place; the check still writes no state | `q3-normalise-before-check.md` (#423, engine) |
| G2. The gate design rule files live in the engine; a package may be stricter, never looser | `q1-gate-rules-and-audit.md` (#421, engine) |
| G3. First changes in temperspec, in order: remove the meta criteria (27) and the blocks about the judge's own reading; then tolerant parsing and demotions; then the traceability matrix and the cross-checks | `q5-temperspec-gate-noise.md` (#425, package), `q6-requirement-reading-before-code-gate.md` (#426, package) |
| G4. A judge has at most 5 criteria of its own | `q1` (the audit rule), `q4-criteria-selected-before-judging.md` (#424, engine) |
| G5. A cross-check reads the requirement artifacts that own the parts the change touches, bounded by a count (in temperspec: the code judge and the specs that own touched components) | `q6` (#426); guidance rules `x-requirements-selected-by-a-program`, `x-bounded` |
| G6. A measured demotion of a criterion is not a weakening; it lands on a person's review. It meets PRP-B2 and PRP-B14 (a blocker lowered to a warning is `weakening`, refused from the proposer): the request that builds the classifier puts that to the owner | `drafts/structure-change-rules.md` (`criterion-demotion-on-measured-noise`), `q1`, `q5`, `p1` |
| G7. A check's "maybe" is defined as "not decided": not a pass, not the step's failure | `q2-not-decided-and-remarks.md` (#422, engine) |
| G8. Judges get a separate remarks list; a remark never blocks | `q2` (#422) |
| D1. A unit that declares delegation on an executor that offers neither a native nor an engine-provided form is refused before spend | `e1-delegation-capability.md` (#427, engine; criterion 5) |
| D2. Delegation is built in this order: the per-requirement reading before the code gate (a concurrent map the package declares); the capability in the executor interface; the engine-provided form; discovery's readers | `q6` (#426), `e1` (#427), `e2-engine-provided-delegation.md` (#428, DRAFT), `e3-discovery-readers.md` (#429, DRAFT); `drafts/subagents-in-steps-and-judges.md` |
| D34 (was Q27). The structural rule set is accepted as a first version that grows through the loop | #397; `drafts/structure-change-rules.md`; `p1-proposal-flow-changes.md` builds it |
| D35 (was Q28). The reading step's gate asks a person when its retry budget is spent | #391; `q7-reading-gate-asks.md` (package, small) |
| D36 (was Q29). The loop's proposer is rerun for #384 once its judge (landed with `m3`) and its inputs (`m6`) are on the trunk; an operator step, about 2 USD | #384; slot 2, after `m6` |
| D37 (was Q30). `h2a` and `h1` go ahead of the remaining loop-filing requests | the Order section |

## To re-review

Decisions the owner took with a re-review. Each is put to him again on its line's condition, as an item of `OWNER-QUESTIONS.md`.

- 2026-12-04, D30 (Q23, review with no trial below 8 reaching cases): re-review after the first 5 flow proposals have been reviewed, or on 2027-01-03, whichever comes first.

## Rules added 2026-12-04

- Note of the landing review of `g1` (2026-12-04), not verified: until the follow-up #437 lands, code and outcome gates are staggered by hand; workaround `--set run.self_check_defer_share=0.5`. This holds in place of the next line once `g1` has landed.
- Until `g1` lands: the second run starts only when the first is past its code gate, or the risk is accepted for a run whose verification is short. `--pause-before` is not a way to stagger (it does not survive a resume).
- Until `i287` lands: compare the hand-off with the answers at every landing of a run that had an `ask` pause.
- A new decision record replaces whole only the older records on the same subject (D33). Before a request names a record as replaced, read that record's Decision and write the sentence that settles its subject into the request.
- A structural change of a workflow (a new unit, a split, a route, an arm, an artifact's shape, a moved criterion) is read against `drafts/structure-change-rules.md` until `p1` has built the rule file.
- When `d2` has merged, each request that builds a point of its record (`f1a`, `f2a`, `f2b`, `f9`, `f10`, `m4`) removes the mark "changes with request <id>" the record's run left in the spec it rewrites.
- A change made by a sub-agent outside a run is allowed; it gets a row in `HAND-CHANGES.md` when it is made, with why a run could not do it and a verdict; hand changes are reported to the owner with the run results (owner, 2026-12-04).
- Generic first (owner, 2026-12-04; rule 18 below): nothing specific to one workflow is built into the engine. A request says whether it is ENGINE (generic) or PACKAGE; an engine request states every criterion for any workflow (a unit, a gate, a check, a judge, a criterion, an artifact, a map, a route, an executor), is proven with an engine fixture that names no workflow, and keeps one workflow's specifics under "Example (one workflow)". A package request says which generic engine capability it relies on and whether that exists.
- A request names the record or spec behaviour that owns a constraint it meets, and says whether that source's stated reason applies to the case; a refusal states the condition it depends on (lessons of the MAP-B11 analysis, 2026-12-04; `h4`, #420; `drafts/structure-change-rules.md`, "How this rule set grows", point 6).

# Hand-over: state on 2026-12-03, evening (superseded by the section above where they differ)


## Two run slots (owner, 2026-12-03, night)

Owner: the second run slot goes first to issues the loop reported itself, to test the self-improvement loop fully and to test that the issues being fixed do not occur again. Goal: a loop that needs no orchestration or babysitting and can improve any workflow, structure included (new units and lanes, adjustment, better prompts, prompts split into skills, judges that are robust and not narrow).

- Slot 1: the queue as ordered (section "Order").
- Slot 2: first, open issues the loop filed itself that graded actionable, and what blocks the loop from fixing them (the `m*` requests). It falls back to the queue when none of them is ready.
- A fix of a machine-filed issue is followed by a recurrence check over the next runs that reach its unit (10 unless the request says otherwise). Until `m5` lands the orchestrator counts it from the cluster's run records and states it on the issue.
- Code and outcome gates still run one run at a time on this machine: slot 2's run is started so that its suite does not overlap slot 1's.
- Order of slot 2 now: `m1-output-over-cap` (#391, live) → `m3-proposal-judge-reads` (#394) → `m4-polish-or-avoidable-repeat` (#396) → `f9-no-issue-cap` (#398) → `f10-first-line-wording` (#371) → `m2-phase-row-back-to-plan` (#392) → `m5-cause-rate-per-version` (#395, slice 1) → `m6-proposer-inputs` (draft; #278, #283).
- Until `f9` lands, runs are started with `--set run.loop_issue_cap=50`, the highest value the setting allows (owner: no cap).
- `f1b` was stopped at its review by the operator on 2026-12-03 (38.52 USD; one criterion could not be met in the default mode) and is being landed with a review on a side branch.

Where this comes from: the loop's second half was run on its own issues #384 and #382 on 2026-12-03 (engine 0.11.0; 6.11 USD: analyses 2.38 and 1.75, proposer runs 1.55 and 0.43) and produced no usable proposal.

- Cause records `5b6668bc743f` (#384) and `460817b2afa4` (#382), both class `prompt`, confidence 0.5 and 0.55. Proposal `bb082eefa41a` refused `judge_not_met` (the proposal judge's reads were refused; the record keeps the verdict only); proposal `830062896004` refused `empty_patch` (the session ended on a connection error). Their worktrees `improve--bb082eefa41a` and `improve--830062896004` are left as they are, the first with its change staged.
- A reading of the blocking judgements by hand gave three groups per issue (comments on #384 and #382). Filed from it: #391 (a value over its size is cut and nothing reads the note; 235 of 565 reading findings were over 1,500 characters), #392 (a phase item whose plan row is at fault has no route back), #393 (a judge that did not open its files is asked again on the engine's count; not queued), #394 (the proposal judge's reach and the refusal's reason), #395 (rate per version, the "stopped" comment, a hand merge), #396 (a repeat that only polished is not filed, one with a fixable cause is: D9), #397 (what a proposal can express: flow, artifact shape, a step with its gate; later skills, lanes, adjustment; order decided, D15; slice 1 drafted as `p1-proposal-flow-changes`, not queued).
- Evidence added to #283, #278 (sub-causes with shares; judgements in the reading folder), #282 (an infrastructure failure recorded as `empty_patch`), #180 (what a trial needs: 8 untied pairs, a base and a reviewer per case, labels for a judge-graded target), #372, #203, #204; rows for the track on #277.
- Open owner questions from it: Q21 and Q22.

## Decided 2026-12-03

The owner's words in substance; each is recorded as a comment "Owner decision of 2026-12-03" on its issue and written into the requests. D9 to D15 were given late on 2026-12-03 as answers to `OWNER-QUESTIONS.md`; Q1 and Q5 were not answered ("I don't understand this one") and are asked again there in plainer words.

| Decision | Where |
|---|---|
| D1. Release date of engine 0.10.0: the orchestrator picks it; 2026-12-03, the day of the merge | `site/blog/releases.json` (`a0689304`, on `main` with #327) |
| D2. Loop reports keep the machine id, the thread id and the kernel string everywhere, also outside the run's own repository ("keep everywhere") | #367 (open decision (i) answered with (c)); `f1a-safe-form-and-modes.md` |
| D3. A report may publish both: ids and numbers with the failed ids, and a cause sentence ("both"). The publish check then covers free text: the sentence passes a deny-scan (home paths, user and host names, e-mail, token shapes, mentions) that fails closed, and the privacy guarantee for the sentence rests on that scan | #368 (open decision (ii) answered), #210; `f2a-publish-check.md`, `f2b-gate-judge-and-criteria.md`, `f-body-dropped-facts.md` |
| D4. Filing is enabled now, without waiting for the graded sample: "we should test sooner to fail fast and get data, I would enable it with accepting that we might have more clean up for issues, but people are start trying it we SHOULD ALREADY have it" | #369, #208, #277; `55c76ae7` (temperspec declares no `loop_dry_run`; change note `E0.7.0-4`); live for every temperspec run since the merge of #327; `f5-review-mode.md`, `f4b-report-grades.md` |
| D5. The notice that a report is filed from the user's own account is shown every time and never blocks ("notice every time, non blocking always") | #367; `f1b-notice-and-listing.md` (live) |
| D6. `d1` answered: the new record restates the host-turn rule and replaces the old record whole; relay value `interface` | landed, merge `9f86b2ca`; the run had written `page` (the defaults), fixed in `f7dfe12d` (#287) |
| D7. Stage 8 is merged: the owner merged pull request #327 on 2026-12-03 | `main` `729263d1`; tags for engine 0.10.0 and `temperspec-tgraph` 0.7.0 |
| D8. GitHub Releases (was Q6): create the missing ones now and automate them ("let's create github release - I thought it was automated") | created by hand on 2026-12-03 for the nine tags without one; #276 (comment of 2026-12-03); `rel1-releases-follow-tags.md` |
| D9 (was Q21). Whether a repeat is filed depends on its kind: "it should depend on type of retry, if retry was caused by something we could fix to avoid next time fill it, if it is retry which returned feedback and forced step to polish the work, it should be fine. Explain what type of retries we have." A repeat that only made the step polish its own work is not filed; one with a cause that can be fixed is filed. The kinds of repeat are listed for the owner on #396 | #396 (comment with the table of kinds), #372; `m4-polish-or-avoidable-repeat.md` (ready) |
| D10 (was Q2). A cause of the machine or the environment: "we should analyze if issue is potentially fixable, then fill, if not and it's completely locally, we can omit". Filed when it can be fixed in the engine, the workflow or the repository; recorded and not filed when it is of one machine only; where the records do not decide, the loop's judge decides, and "cannot tell" is not filed | #372, #368; `m4-polish-or-avoidable-repeat.md` (criterion 4), `f2b-gate-judge-and-criteria.md` (criterion 1) |
| D11 (was Q3). The daily cap on new loop issues: "do not set cap." No cap by default; a cap stays a setting. Until the request lands, runs start with `--set run.loop_issue_cap=50`, the highest value the setting allows | #398 (new), #271, #369; `f9-no-issue-cap.md` (ready) |
| D12 (was Q20). Loop issue #383: "go with recommended, keep open". Kept open with its grade comment; closed when the split per check id (#389) lands | #383 |
| D13 (was Q4). First line of the loop's issues and comments: "shorter line". It reads "Written by tempergraph's improvement loop (unconfirmed)." or "… (confirmed)."; labels unchanged | #371; `f10-first-line-wording.md` (ready) |
| D14 (was Q7). PyPI: "go with recommendations". The publish follows the engine tag by itself, with one approval step the owner clicks (a protected environment; the owner sets its required reviewers in the repository settings) | #276; `rel1-releases-follow-tags.md` (criterion 5 ready) |
| D15 (was Q22). Width of a loop proposal: "recommended approach." Flow changes and artifact shapes next, in that order; a step together with its gate after them; then skills and prompt decomposition, lanes and dynamic adjustment | #397; `p1-proposal-flow-changes.md` (DRAFT, slice 1, for the owner to read) |

Earlier (2026-12-02): loop reporting is on by default for every project and caller, modes on, review and off, agents may report and confirm.

## State

- `main` at `729263d1`: stage 8 (#327) merged by the owner on 2026-12-03. CI tagged engine 0.10.0 and `temperspec-tgraph` 0.7.0. Loop filing is live for every temperspec run since this merge.
- GitHub Releases: created by hand on 2026-12-03 for the nine tags that had none (engine 0.7.0, 0.7.1, 0.8.0, 0.8.1, 0.9.0, 0.10.0; `temperspec-tgraph` 0.6.0, 0.7.0; `tempergraph-monitor` 0.4.1), bodies from each version's change notes at the tag, in the form of the older ones. All 20 tags on the remote have a release; "Latest" is `tempergraph--v0.10.0`. CI still creates tags only: until `rel1-releases-follow-tags` lands, the release of each new tag is made by hand in the same form (title `<plugin> <version>`; only the newest engine release marked latest).
- PyPI: `tempergraph` 0.7.1 (2026-12-02) and 0.10.0 (2026-12-03, a manual run of the publish workflow on `729263d1`); 0.8.0, 0.8.1 and 0.9.0 were never published. The publish is the owner's manual step until `rel1` lands; then it follows the engine tag with one approval (D14).
- Trunk `dbr0vskyi/trunk` at `0edacbc2`, pushed: `main` plus the stage 9 landings `d1` (#363, merge `9f86b2ca`), `fbody` (#210 slice 2, merge `20cc0a04`), `o3` (#321, merge `4314940f`), plus the restored `batch-queue/`. Engine 0.11.0, unreleased (notes `E0.11.0-1` to `E0.11.0-3`); `temperspec-tgraph` 0.7.0 (released).
- Stage 9 pull request: #385, draft. Its Pages check is red until engine 0.11.0 has a date in `site/blog/releases.json` (added when the merge is prepared; the date is the owner's). `batch-queue/` is removed before the merge.
- Installed: engine 0.11.0, digest `6ba5cde7a1c2`. The plugins in Claude Code are at 0.10.0 / 0.7.0 / 0.4.1 and take effect in a new session.
- Live: `temperspec/f1b` (#367 part: the notice and the listing verb), started with the engine's own `tempergraph run ... --detach` (its first use; it worked).
- Released on 2026-12-03: #363 (free; #355 builds on the record), #210 (queued; `i210b` remains), #321 (free). The worktrees of `d1`, `fbody` and `o3` are pruned; the side worktree and branch `stage9` are removed; stats published (201 rows).
- Suites on the stage 9 branch: engine 4,893 passed, 1 failed (#386: a package test calls `python` from PATH; it fails on the trunk too and passes with the engine's environment first on PATH); package 1,214 passed.
- Loop against landing review, 2026-12-03: these are the first runs where the artifact review ran (#373). `fbody` 47 observations, artifact review 1 finding; `d1` 16 and 3; `o3` 54 and 4. On `o3` the artifact review found 2 of the 3 defects the landing review fixed (the JSON on standard error, the secret split in two parts) and missed the forged caller in a ticket.
- Operator answers: `o3` 8 (3 pauses with `ts-phs-scope` PARTIAL as the only blocker after a ruling had allowed the files, #360); `d1` 4 (the owner's two, the form check of #325, an outcome judge that could not diff); `fbody` 2 (both: the suite ended at its time limit while another run's suite ran, #189).

## Left from the stage 9 landings

- `d1`: the package check gives four findings of #325 on the older record (no test fails); request `i325` is drafted.
- `fbody`: the id pattern is defined three times; `statuses_left_out` is miscounted at `improve/issue_context.py:88`; `answer_overrode:check` with the operator's word `environment` still files (owner decision open).
- `o3`: `launch_failed` after 120 s while the process lives, and ticket file copies left after a kill (#387); the guide is not updated; `resume --detach` has no use on a real run yet. Older: a refused foreground `resume --carry` at a breakpoint deletes `breakpoint.json` (#388).
- #287 (a session in worktree mode cannot read the run's answers file and takes the defaults) is now a correctness defect: it put a wrong value in `d1`'s record. Until it is fixed, compare the hand-off with the answers at every landing of a run that had an `ask` pause.

## Live loop issues, graded

The first live loop issues, graded 2026-12-03 from the run records. All three were filed by one loop pass of thread `temperspec/o3`, with bodies built before the body change of `fbody` (merge `20cc0a04`). Each has a comment "Grade of 2026-12-03" with the facts its body lacks.

| Issue | Cause | Unit | Runs | Grade | Action |
|---|---|---|---|---|---|
| #382 | `judge_blocked:ts-rdg-answers` | `read_gap` | 24 | actionable (weak) | open; the body omits the item (`G3`, `PARTIAL`, met on the retry) |
| #383 | `check_fail:expand` | `expand` | 15 | vague | open; two unrelated failed ids (`ts-exp-links`, `ts-exp-opened`) in one cause; kept open by the owner (D12); closed when the split (#389) lands; related #212, #149 |
| #384 | `judge_blocked:ts-phs-change` | `phase` | 23 | actionable | open; related #203, #192 (not a duplicate) |

- Rates, n=3: 2 of 3 actionable, 1 vague, 0 misleading or noise. The bar is read over 20 graded; 3 of the first 10 are graded.
- All three were created with an empty related list: the search reads title and body only and skips an issue that names two cause codes.
- Rule: each landing is followed by grading what the run's loop pass filed (a grade comment on each issue, the table here extended, the outbox checked).
- Filed from the grading: #389 (one finding per failed check id), #390 (the possibly-related search reads comments and issues that name two cause codes). Comments on #208 (the filing state changed at a resume boundary in `o3` and `d1` when the declared dry run was removed; an example under LFS-B7 and a line at the exit summary are asked for) and #210.
- Outbox: one create waited (`retries_spent` at `phase`, fingerprint `5d0c63d4f9ddafc8`, built before the body change, overlapping #384); cleared by fingerprint on 2026-12-03. The outbox is empty.

## Rules added 2026-12-03

- Runs are started with `tempergraph run ... --detach`. `launch.sh` is kept only for a resume, until `resume --detach` has been used once on a real run; then it is deleted.
- Code and outcome gates run one run at a time on this machine: two suites ended each other twice on 2026-12-03. Hold the other run before those gates. Do not start the full engine suite, or anything with parallel test workers, while a run is at its code or outcome gate; single test files with `-n 0` are fine.
- Nothing lands on the trunk while a stage pull request waits for the owner's merge: land on a side branch and merge it into the trunk after.
- Fetch `main` before each landing.
- After each landing: review and grade the loop issues the run filed, and clean up what should not have been filed. The first 10 live loop issues are graded by the owner's bar: actionable / duplicate / vague / misleading / noise.
- The operator shim `gh` in the tools folder no longer holds `gh api` writes since 2026-12-03; its pull-request block stays. Held outbox files (`filing-outbox.held-*.jsonl` in the tools folder) are never restored, sent or cleared.
- Do not date an engine version in `site/blog/releases.json` before the owner names the release.

## Order

`f1b-notice-and-listing` (live) → `f1a-safe-form-and-modes` → `f2a-publish-check` → `f5-review-mode` → `f4b-report-grades` → `f2b-gate-judge-and-criteria` → `rel1-releases-follow-tags` (#276: CI creates the GitHub Release with each tag) → `i325` (drafted from #325: an older accepted record must not fail the form check when a run adds a pointer) → `o1b-stop-document-2` → `o2-wait-for-agents` → `o4-operate-skill` → `o2b-wait-timeout` → `o1c-stop-document-3` → `s1-overview-index` → `a1-attention-document` → `a2-question-shape` → `a3-attention-page-file` → `a3b-attention-page-progress` → `i307b` → `r3-suite-reuse` → the rest as in "Queue order" below.

## Open owner decisions (2026-12-03, evening)

All open owner decisions are in `batch-queue/OWNER-QUESTIONS.md` (ids Q1, Q2, …), each with its options, the recommendation and the default in force. Read `OWNER-QUESTIONS.md`; never answer one of its items yourself. When the owner answers an item, add it to "Decided" above and remove it from that file.

# Hand-over: state on 2026-12-03, morning (superseded by the section above where they differ)

- Landed on the trunk since the text below was written: `f4a` (#369 part 1), `i196c-0` (#196) and `f-rule` (#372, change note `E0.10.0-6`). No run is live.
- `temperspec/d1` is paused on two owner questions, deadline 2026-12-03T18:57Z; the defaults apply at the deadline. Do not answer it for the owner.
- Next: `f8-no-mention-and-marker` with `f-lens-end-commit` beside it, then `f-body-dropped-facts` (trimmed on 2026-12-03 to what `f-rule` left), `f1a`, `f2a`, `f5`.
- The trunk's engine is 0.10.0, unreleased (notes `E0.10.0-1` to `E0.10.0-6`); `main` releases independently. Before each landing: `git fetch origin main`, and merge it into the trunk first when it moved, keeping the trunk's unreleased engine one step ahead of the released version. Do not date engine 0.10.0 in `site/blog/releases.json`.
- Evidence for #316 (cost of discovery): discovery cost 8.08 USD in `frule` and 8.43 USD in `f4a`; `i196c0`, which ran no discovery, cost 3.62 USD in total.
- `f-rule` at merge: a judge block that met the spent loop budget was classed a fault and would have filed (fixed, `FRC-B19`); the loop's own review of the run recorded 2 findings, both about the code judge's reading, and neither this defect nor the first review's blocking one.

# Hand-over for a fresh orchestrator session (2026-12-02, evening; `i134` and `f4a` live)

Start a new session per batch: the context stays small and the plugin skills load only at session start.

## First steps

Read this file and the top of `batch-queue/NEXT-ORDER.md`; read `OWNER-QUESTIONS.md`; never answer one of its items yourself; check that the skills `tempergraph:operate`, `tempergraph:run` and `tempergraph:troubleshoot` are listed (if not, stop and tell the owner); invoke `tempergraph:operate` before answering any pause. Then, in order:

1. Check the CI result of the stage 8 pull request #327 on `34d49003`. Its Pages check fails until the owner dates engine 0.9.0 in `site/blog/releases.json`; that failure is expected. The engine suite passed at the merge commit except one test, fixed in `89bc96b6`, and was not run again in full after that fix: read the suite result first.
2. Stop report on each live thread: `tempergraph why <thread>` beside `why.sh <thread>` (the verb is installed; the script prints more until `o1b` lands).
3. Live: `temperspec/i134` and `temperspec/f4a` ("Live runs"). Nothing lands on the trunk while a run is live (rule 14): when both have stopped, fetch `main`, then land both with their reviews ("After each run"). `i134` is run 5 of 5 for the measure of loop proposal `c5cd99849caf` (#279).
4. Then `d1` with `s1-overview-index` beside it, then the rest of the loop reporting sequence (owner, 2026-12-02; "Queue order"): `i196c-0` → `f1a` → `f8` → `f-rule` → `f-body` → `f2a` → `f5`, one at a time, with a small request in the second slot where files allow (`f-lens-end-commit`, then `o3-detach`, then `i307b`), and the first filing test on this repository on the owner's word. Then the operator requests one at a time, each beside a run it shares no file with: `o1b-stop-document-2`, `o2-wait-for-agents` (after `o1b` has merged), `o4-operate-skill` (#324, after the others), `o2b-wait-timeout` (#320 slice 2), `o1c-stop-document-3` (#319 slice 2 part 2). When one lands, reinstall the engine, use the engine's verb from then on and delete its script from the tools folder (table under "Operating loop"). Then `r3-suite-reuse` and the rest of the order.
5. Two runs at most: one standard plus one small (quick-size) request that shares no file with it (rule 2). `i307b` does not run beside `i134`.
6. Another agent wants to land #86 (it touches `executor-antigravity.spec.md`, `executors/capabilities.py`, tests and fixtures): only when no run is live (rule 14).

To do beside these:

- The tools-folder page `OPERATING.md` still says engine 0.6.1; the installed engine is 0.9.0. Correct it there and add the new answer row and rules 2, 14 and 15 (not done in this hand-over: the tools folder was not edited).
- `agy` 1.5.22 is installed on this machine in the user's local bin (the official Linux arm64 build), not signed in. Probe P-AG-1 (#87) can run here in API-key mode once the owner sets a key.
- `waitany.sh` started within seconds of a resume exits 75 after 3 s: the engine's `wait --any` returns at once with the old pause row (`reason: state`, `state: paused`). Seen 3 times on 2026-12-01. Start the wait again; the need is in `tasks/o2-wait-for-agents.md`.

## State on 2026-12-02

- `main` at `fbbe7c70`. Another session merged #362, #364 and #365: the public site under `site/`, `.claude/rules/site.md`, `pages.yml`, `publish-pypi.yml` (manual, the owner's), monitor 0.4.1, and the released engine 0.7.1 and engine 0.8.0 (tag `tempergraph--v0.8.0`). Engine 0.8.0 on `main` is the suite `--shard K/N` feature, not the trunk's work.
- Trunk `dbr0vskyi/trunk` at `34d49003`, pushed, with `main` merged in. Landed since stage 7: `o1` (#319 slice 1), the fix of #326, `i189c`, `i300`, `i307a`. The trunk's engine is 0.9.0, unreleased (its notes are `E0.9.0-1` to `E0.9.0-3` in `data/changelog/0.9.0.json`); temperspec-tgraph is 0.7.0, unreleased, with the owner-accepted audit finding `oversized-step` at `triage` (outcome revision 34, commit `361d5f35`).
- Stage 8 pull request: #327, draft. Its Pages check fails until the owner dates engine 0.9.0 in `site/blog/releases.json` ("Open owner decisions"). The engine suite passed at the merge commit except one test, fixed in `89bc96b6`; the full suite was not run again after that fix (first step 1).
- Versions: CI tags each plugin version that reaches `main` and never moves a tag; the PyPI publish is a manual owner step per release. A queue request or plan that names 0.8.0 or 0.8.1 as the next version is stale: versions are assigned at merge and the next slot is after 0.9.0.
- Installed: engine 0.9.0, digest `68392d2bc563`; temperspec `0.7.0+e37f985f6806`. `tempergraph why` is installed.
- `why.sh` is NOT deleted yet: the verb lacks what the script prints (budgets used; the last events; cost by unit and session count; the gate verdict and repeat cause; earlier attempts of the unit; the last answered pause's kind and reason; engine version, segment and sequence number; the `events --since` pointer). It goes when `o1b` lands. Until then use `tempergraph why` beside `why.sh` on each live pause.
- Loop proposal `c5cd99849caf` (#279), hand-run full suites over 5 runs against the 29-run base: the runs after the change so far are `o1`, `i189c`, `i300`, `i307a` (4 of 5); `i134` is the fifth.
- The trunk's copy of `batch-queue/` is older than branch `dbr0vskyi/batch-queue`.

## Live runs

| Thread | Issue | State | Started |
|---|---|---|---|
| `temperspec/i134` | #134, claimed | live (standard) | 2026-12-02, from trunk `34d49003` |
| `temperspec/f4a` | #369 part 1, claimed | live (small) | 2026-12-02, from trunk `34d49003` |

- Launched with `--worktree --worktree-base head --carry --as-agent --set run.attempt_cap=30 --set settings.delivery=push`.
- `f4a` took the second slot instead of `o3-detach`: the pair is one standard run plus one small request (rule 2), and loop filing is the owner's top priority after critical work. `o3-detach` follows in a later second slot.
- Nothing lands while either is live (rule 14). Next: `d1` with `s1-overview-index` beside it.

## Saw against missed, 2026-12-01 to 2026-12-02 (evidence; candidate for #277)

- 6 runs landed: `i304`, `i189b`, `o1`, `i189c`, `i300`, `i307a`. The gates passed all six.
- The landing reviews found 8 product defects and 3 test gaps; the loop found 0 of them. The last two landings: a live-check crash and a dropped-row defect.
- The loop recorded only process findings: 36 for `i189c`, 34 for `i300`, 16 for `i307a`.
- Cause found 2026-12-02: the artifact review never ran. 16 of 16 were skipped with `no_commit` (#373, request `f-lens-end-commit`).
- Candidate for #277 (quality measure): a merge-time review lens that runs the new behaviour on real state (a thread a real run wrote, the real command path) before the merge. Not filed on the issue yet. `o1b` and `o1c` carry the same need as a criterion.

## Left open

- Worktree and branch `improve/c5cd99849caf` remain: no engine verb removes them.
- `i304`: its leftovers are listed on #304.
- `o1`: three review findings, none blocking (`docs/tasks/o1.review.md` on the trunk); a criterion with status `N/A` is listed as unmet; a gate-only check has no logs command. All are in `o1b-stop-document-2.md`.
- `i189b`: two review findings, neither blocking: `gate.py:524` holds a second copy of the default cap; no stop or drain check runs between the commands that are run alone.
- `i189c` leftovers: CHK-B17 does not name the new preview line or the `commands` field, and that spec is at its budget; a stale docstring in `test_commands_left_to_the_gate.py`; the new proposed decision record cites line ranges that have moved.
- `plugins/tempergraph/docs/specs/overview.spec.md` is 10 bytes under its size budget (30,710 of 30,720): the index line of the next new spec will not fit. Decided 2026-12-02: compress the index, by the rule. Request `tasks/s1-overview-index.md` (#361, ready) merges before `a3-attention-page-file`, the first queued request that adds an engine spec.
- Six other engine specs are within 200 bytes of the budget (trunk `d65ac429`): `executor-claude-code` 30,719, `check-contract-and-command-runs` 30,717, `session-review` 30,711, `self-improvement` 30,705, `run-settings-and-overrides` 30,600, `improvement-proposals` 30,521. No request yet: each gets one when a run next needs room in it.
- Candidate sweep after #326: other test files with short gate limits and checks defined in heavy test modules may flake the same way.
- #325: the discovery form check asks an accepted decision record in an older form for the ten sections when a run touches it. Until it is fixed, rule 13 is held by hand at landing.

## Operating loop

The tools are in the tools folder `tg-runs`, outside the repository. `OPERATING.md` there is the one-page loop with the answer policy table.

| Step | Tool | What it does |
|---|---|---|
| Start | `launch.sh <name> <tempergraph args>` | Detached start, after `tempergraph run <workflow> --check …` passed |
| Wait | `waitany.sh <thread>…` | Waits again on a timeout; prints the stop report of each stopped thread |
| Why | `why.sh <thread>` | The stop report, about 15 lines |
| After | `after.sh <thread>` | The post-run digest |
| Land | `land.sh <thread>` | Mechanical landing: prints a plan unless `--apply`. Never applied yet: the first use needs care |
| Issue | `claim.sh`, `release.sh` | Assignment per `CONTRIBUTING.md`: claim at start, release at landing |

Each script is deleted from the tools folder when the request that closes its engine gap lands (owner, 2026-12-01, third round); the one-page loop in `OPERATING.md` is cut to match.

| Script | Deleted when | Then use |
|---|---|---|
| `why.sh` | `o1b-stop-document-2` lands (`o1` landed; the verb lacks facts the script prints) | `tempergraph why <thread> [--json]` |
| `launch.sh` | `o3-detach` lands | the detached start of `run` and `resume`; pass the temp folder in the environment; clear old test temp by hand until #296 |
| `waitany.sh` | `o2-wait-for-agents` lands | one `tempergraph wait <thread>… --any --timeout <under 2 hours>`; a timeout is named in the output, wait again |
| `after.sh` | `o4-operate-skill` lands | the skill's "after a run" verbs. The reason words and check durations have no verb until `o1c` (draft): keep `after.sh` for those two facts only, or leave them out |
| `land.sh`, `claim.sh`, `release.sh` | not in this round | repository process (#322, `CONTRIBUTING.md`) |

- Prefer engine verbs over reading run files: `status --detail --unit <unit>`, `logs --kind check --session <unit>.<attempt>`, `improve review show`, `facts`.
- Every resume carries `--reason` and `--as-agent`; feedback goes through `--feedback-file`.
- A request file must be inside the workspace: `batch-queue/tasks/<id>.md` (#314).

## Standing answer policy (from 90 past pauses)

| Pause | Answer | Reason |
|---|---|---|
| Owner input, every question with a default | proceed with the defaults | `request` |
| `tool_access` | retry, feedback naming a path inside the workspace | `environment` |
| Review loop budget | `back:code` | `plan` |
| `unresolved_gap` | proceed, unless a blocker names a fix | `judge_error` or `plan` |
| `retry_budget` at code | proceed only if the failures are environmental | `environment` |
| Outcome `environmental` with `ts-spec-fresh` only, suite green | `proceed`; the base is merged at landing | `environment` |
| `environmental` otherwise, `blocked` | case by case: read the failed ids | by cause |

## After each run

1. `after.sh <thread>`.
2. Compare what the loop recorded with what went wrong (pauses, retries, merge-time fixes, cost by unit) and report "saw vs missed".
3. Land with the review fixes (never a hand merge without the review, #315, #322).
4. Add the landing's fixes to the ledger (`HAND-CHANGES.md`: one row per fix, one for the day's versions, notes and stamps).
5. `release.sh`.
6. Reinstall the tools: `plugins/tempergraph/bin/tempergraph update --json`, then `workflows register`.
7. Prune the worktree.

## Queue order

live `i134` ∥ `f4a-dry-run-record` → `d1-interface-decisions-record` ∥ `s1-overview-index` → `i196c-0-token-never-binds` → `f1a-safe-form-and-modes` → `f8-no-mention-and-marker` → `f-rule-filing-rule` → `f-body-dropped-facts` → `f2a-publish-check` → `f5-review-mode` (second slot candidates, in this order where files allow: `f-lens-end-commit`, `o3-detach`, `i307b`) → first filing test on this repository (operator, on the owner's word) → `o1b-stop-document-2` → `o2-wait-for-agents` → `o4-operate-skill` → `o2b-wait-timeout` → `o1c-stop-document-3` → `f1b-notice-and-listing` → `f4b-report-grades` → `f2b-gate-judge-and-criteria` → `i210b-report-fields` → `i208b-loop-switches` → `a1-attention-document` → `a2-question-shape` → `a3-attention-page-file` → `a3b-attention-page-progress` → `r3-suite-reuse` → `i303` → `i301a` → `i301b` (to draft) → `i283` → `i228a` → `i83b`, `i83c` → `r6-lane-setting`, `r4-code-mode`, `r2-quick-limits`, `r5-quick-escalation` → `i280` → `i277c-cost-signal` → `i295b` → `i296`, `i256`, `i211a`, `i203b`, `i282`, `i255b`, `i196c` (rebased on `i196c-0`); after the measure of `i134` (10 runs): `i134j-judge-retry`; parked: `r1-discovery` (#316), `i134a`, `i134b` (behind `i134j`).

- The second slot takes a small (quick-size) request that shares no file with the live run (rule 2). Candidates in order, where files allow: `f-lens-end-commit`, `o3-detach`, `i307b` (package only: beside an engine-only run, not beside `i134`). Starting a run is free; landing one waits (rule 14).
- To check before the launch of `d1` ∥ `s1-overview-index`: both are expected in the standard lane (documents only; documents and one test). If that pair does not fit rule 2, run them one after the other.
- Loop reporting sequence (owner, 2026-12-02: on by default from any project and for every caller; "one of the most important features we have"; wanted soon, after critical work). `f4a` is live beside `i134` (filing is the owner's top priority after critical work); the rest follow `d1`, ahead of the remaining operator requests and the attention requests. Eight requests, one at a time, because each edits `improve/filing.py` or a file beside it: `f4a-dry-run-record.md` (#369 part 1, live, 4 criteria: the dry run keeps the draft and tells a new issue from a comment), `i196c-0-token-never-binds.md` (#196, 3: a word match never binds), `f1a-safe-form-and-modes.md` (#367 slice 1, 5: the safe form outside the run's repository and the modes on, review, off), `f8-no-mention-and-marker.md` (#371, 4), `f-rule-filing-rule.md` (#372, 4: a named failing thing at one unit; the system working is not filed), `f-body-dropped-facts.md` (#210 slice 2, 5), `f2a-publish-check.md` (#368 slice 1, 5: the deterministic, fail-closed check; the prerequisite of default-on for foreign projects), `f5-review-mode.md` (#370, 5: send or drop one entry, by a person or an agent; the cause allow-list). Each is ready once the one before has merged. Second slot beside them: `f-lens-end-commit.md` (#373, ready, 4: the artifact review's end commit; no shared file), then `o3-detach` (not beside `f1a`: `cli/main.py`), then `i307b`, each only where its files allow and the pair stays one standard plus one small (rule 2); `d1` and `s1` not beside `f1a` or `f2a`; `o1b` only beside `f4a`, `i196c-0`, `f8`, `f-rule` or `f-body`. None beside `i301b` (`improve/child.py`); `f1a` and `f2a` not beside `i301a`. `s1-overview-index` moves up beside `d1`: `f1a` and `f2a` may add a spec. Later, drafts: `f1b-notice-and-listing.md` (#367 slice 2), `f4b-report-grades.md` (#369 part 2), `f2b-gate-judge-and-criteria.md` (#368 slice 2), `i210b-report-fields.md` (#210 slice 3), `i208b-loop-switches.md` (#208), placed after the operator requests by default. Table and limits: top of `NEXT-ORDER.md`.
- First filing test on this repository: after `f5` has merged, on the owner's word, in review mode with a cause allow-list and issue cap 1 (live check #40). That is this repository's choice as an operator, not the product default (`on`). Rule 10 holds until then. temperspec's declared `loop_dry_run=True` goes when 20 reports are graded and the bar reads met (70% actionable, at most 10% misleading or noise), or on the owner's word.
- `o1b-stop-document-2.md` (#319 slice 2 part 1, ready, 5 criteria): the stop document gains what `why.sh` prints; reads existing records only, nothing in `run/nodes.py` or `run/runner.py`. Not beside `o2`, `o3`, `i295b`, `i296`, `i277c-cost-signal`, `i256`, `i228a`, `i211a`; before `o2`, which prints the document. May run beside `i134`, `i300`, `i303`, `r3-suite-reuse`.
- `o1c-stop-document-3.md` (#319 slice 2 part 2, ready once `o1b` and `o2` have merged, 5 criteria): the exit output and `attention` print the document, an answered pause read back, preview ids, check durations, and the lost-runner write moved to a verb named for it (owner, 2026-12-02; CLI-B12 without exception). It changes records in `run/nodes.py` and `run/runner.py`: not beside `i300`, `i303`, `i211a`, `i255b`, `r3-suite-reuse`. If triage finds it too large, the file is split before launch (rule 16).
- Attention page requests (owner, 2026-12-02), after `o1c` and before `i307b`, one at a time: `a1-attention-document.md` (#352, 5 criteria, ready once `o1c` has merged), `a2-question-shape.md` (#353, 5), `a3-attention-page-file.md` (#354 part 1, 5; adds the spec `attention-page`, so it waits until `s1-overview-index.md` has merged), `a3b-attention-page-progress.md` (#354 part 2, 4: the counts and the running line, cut from `a3` to keep five criteria). None beside another of them or beside `o1b`, `o1c`, `o2`, `o2b`, `o3`, `i295b`, `i296`, `i277c-cost-signal`, `i256`, `i282`; `a1` also not beside `i228a`; `a2` changes `run/nodes.py` and `run/gate.py`: not beside `i300`, `i303`, `i211a`, `i255b`, `r3-suite-reuse`, `i228a`. `a1`, `a3` and `a3b` may run beside `i307b`, `i134`, `i303`, `r3-suite-reuse`; `a2` beside `i307b` and `i134`. Not queued, after the P1 queue: #355 (served page), #356 (remote), #357 (question store), #358 (hook facts).
- `d1-interface-decisions-record.md` (#363, ready, owner read the draft on 2026-12-02 and it stands, 5 criteria, expected lane standard: a quick run takes no decision record): a new decision record, `a-decision-given-through-an-interface-made-for-people-is-a-persons`, says an answer given through an interface the engine provides for people only (first: the attention page) is the person's whoever started the interface, with the interface as a relay value and the starter's caller facts kept apart. The earlier record `a-relayed-decision-counts-as-a-persons-only-with-host-turn-evidence` gains one pointer line and no other change; `caller-provenance.spec.md` (PRV-B14, PRV-B16) gains the interface case, marked not built with #355; `overview.spec.md` is not edited (OVR-B8 already says "only from a person"), so it does not wait for `s1`. Documents only. After the live pair `i134` ∥ `f4a`, with `s1-overview-index` beside it. Not beside `i255b` or a request that adds an engine decision record. #355 is drafted as a request only after it has merged.
- `s1-overview-index.md` (#361, ready, 5 criteria, expected lane standard: 109 spec lines changed): the engine's overview spec gets room for at least 40 more index lines by compressing its 109 index lines (15,585 of the file's 30,710 bytes; 8,845 are descriptions); goals, behaviours, criteria and every spec's link and prefix stay. Documents and one test only. It merges before `a3`; a free second slot may take it earlier beside `i134`, `o3`, `o1b`, `o2`, `o4`, `o2b`, `o1c`, `a1`, `a2`, `i307b` or `i303`. Not beside a request that adds an engine spec: `a3`, `i301a`, `i283`, `i280`, `i277c-cost-signal`, `i296`, `i211a`, `i282`; `r3-suite-reuse` if it takes a new engine spec.
- `o2b-wait-timeout.md` (#320 slice 2, ready once `o2` and `o4` have merged, 5 criteria): a timeout exits 124, `--timeout 0` is no limit, the exit-code contract (CON-B12, CON-B13) changes with a breaking change note that names the callers testing for 5. Not beside any other operator request.
- `i307b.md` (#307 slice 2, ready: `i307a` has merged; 5 criteria): the independent review's reader gets the listed architectural behaviours; `CONTRIBUTING.md` states the request form. Package only: not beside `i134`, `i134j`, `r3-suite-reuse`, `i83b`, `i83c`, `i203b`, `r2`, `r4`, `r5`, `r6`, `i197b`, `i206b`; may run beside the engine-only requests.
- `i134` (#134 slice 1, discovery form retries, 86 USD of history) is live. Package only: not beside `i307b`, `r3-suite-reuse` or any run that edits the package's `checks.py` or `outcome.json`.
- `i301b` (to draft, #301 slice; the money cap is decided, 0.25 USD per judged exit; two parts open, see "Open owner decisions"): the friction judge gets read tools held to its run's reading folder and the package folder (not engine source), the pause facts (blockers, feedback, reason word, wait), a citation and a "cannot tell" option per answer (uncited answers do not count toward filing) and a money cap. Scrubbed blocker and feedback text may reach it: SIL-B37 is changed in that slice. Until then the metadata-only judge keeps running but does not file. Research: `research/friction-judge-tools.md` in the tools folder.
- `i295b`: not beside `r6-lane-setting.md` or `i277c-cost-signal.md`.
- Operator requests (third round; now after the loop reporting sequence and before `r3-suite-reuse`, with `o3-detach` in a later second slot): `o1-stop-document.md` (#319 slice 1, landed), `o3-detach.md` (#321, ready, 6), `o1b-stop-document-2.md` (#319 slice 2 part 1, ready, 5), `o2-wait-for-agents.md` (#320 slice 1, ready once `o1b` has merged, 5), `o4-operate-skill.md` (#324, ready, 5; after the other three). No two of them run beside each other (`cli/main.py`, `engine-cli.spec.md`; `o2` and `o4` build on merges). Each may run beside `i134`, `i300`, `i303` and `r3-suite-reuse`; none beside `i295b` or `i282`; `o1` to `o3` not beside `i296`, `i256`, `i277c-cost-signal`. Full lists: each file's "Must not run beside" and the table in `NEXT-ORDER.md`.
- #134 later slices, none launched before slice 1 is measured over 10 runs: `i134j-judge-retry.md` (slice 2, ready after the measurement: owner, 2026-12-02; it was `i-discovery-selfcheck.md`) is next; `i134a.md`, `i134b.md` (the split into passes, old request form) stay parked behind it. The audit's threshold of 8 blockers is a heuristic default (`audit/catalog.py`); the split is its proper fix.
- To draft: `i301b`; #312 with suite reuse; #287; #314; #302; #278 slice 2. The lost-runner write against CLI-B12 needs no issue of its own: it is criterion 4 of `o1c`.
- Shared-file limits per request: `batch-queue/NEXT-ORDER.md` ("Must not run beside").

## Rules

1. The orchestrator delegates (runs or sub-agents) and never edits inline.
2. Two runs at most: one standard run plus one small (quick-size) request that shares no file with it. A standard run beside a standard run hit the suite time limit twice (`i300` ∥ `i307a`).
3. Request criteria state the need and observable behaviour; a design goes under "Proposed design (not binding)".
4. Requests are small: aim for quick-lane size (5 criteria or fewer) where the work allows. Only 1 of 16 ready requests is quick-eligible.
5. A draft marked "DRAFT" waits on owner decisions and is not launched.
6. Never hand-merge a stopped run without the review (#315, #322).
7. Change-note ids and versions are assigned at merge; the next version slot is after 0.9.0. Every engine change-note file needs a dated entry in `site/blog/releases.json` (the date is the owner's). A change to a fact the site states updates `site/` in the same pull request (`.claude/rules/site.md`).
8. `batch-queue/` is removed from the trunk before a stage pull request merges and restored after.
9. The permission system refuses `gh pr ready` and `gh pr merge` from the agent: prepare the pull request and ask the owner to merge.
10. The filing hold of the loop stays on this repository until the first filing test of the loop reporting sequence (after `f5`, on the owner's word). Never restore the held outbox files. The product default is reports on (owner, 2026-12-02).
11. GitHub privacy: ids, enums, numbers, commit hashes, repository paths, tool names and versions only. No home paths, user names, prompt text, model output or tokens.
12. Loop check after each run: what the loop saw against what it missed.
13. A run's edit to the body of an accepted decision record is a defect: restore it at landing; pointer or superseding record only. The discovery form check pushes a run the other way (#325).
14. Nothing lands on the trunk while a run is live: hold a finished run's landing until the other run stops, or land both together. A moved base costs the live run a pause at outcome (`ts-spec-fresh`) that no unit can repair (#291, #207). Before a landing, fetch `main`: another session merges to it. Merge `main` into the trunk only when no run is live.
15. Never ask a code step to run a git merge: it may not, and the run pauses with `tool_access`.
16. A scope question from a run is not answered with a slice: stop the run, split the request file and launch the parts. A request that says "two runs are likely" is split before launch. Evidence: `i307a` was narrowed by an operator answer to 9 of 12 criteria; it took 14 operator answers and 31.45 USD, and the narrowed scope did not reach the independent review, which reported the two left-out criteria as blocking (owner, 2026-12-02).
17. A change made by a sub-agent outside a run is allowed; it gets a row in `HAND-CHANGES.md` when it is made, with why a run could not do it and a verdict; hand changes are reported to the owner with the run results (owner, 2026-12-04).
18. Generic first (owner, 2026-12-04). Nothing specific to one workflow is built into the engine: no unit name, criterion id, artifact name or step of a workflow in engine source, an engine spec's behaviour, an engine skill or an engine test. The engine gets the generic capability or rule, stated in workflow-neutral terms and proven with an engine fixture that names no workflow; the workflow package applies it. An approach that proves itself in one workflow is extracted into a generic engine rule or capability over time, through the improvement loop (evidence in a workflow → a neutral statement → an engine rule or capability with a fixture → the audit checks it for every workflow → the loop measures and proposes changes). Owned by the accepted record `the-engine-names-no-workflow` and `engine-workflow-boundary.spec.md` (EWB-B1 to EWB-B7); the engine suite already scans the engine's source for the names packages declare. Every request is marked ENGINE (generic) or PACKAGE.

## Open owner decisions

Moved to `batch-queue/OWNER-QUESTIONS.md`, the single list of what waits on the owner. No open decision is kept in this file.

## Taken by default, owner may overrule

- Suite reuse (`r3-suite-reuse.md`, now ready): regeneration runs before the code gate's commands; the time limit is per command.
- Carry-forward (`r5-quick-escalation.md`): a return visit whose gap rows are all covered takes the existing short discovery arm.
- The text fields of the stats branch stay held.
- #156 and #166: verify the unverified fixture criterion of #156, then close both as completed if they hold.

## Decided 2026-12-02

The owner, of the open questions listed with a recommendation: "follow with recommended". Each is recorded on its issue as an "Owner decision of 2026-12-02" section and written into the request.

| Decision | Where |
|---|---|
| #307, step size: the audit finding `oversized-step` at `triage` (10 blocker criteria, `oversized_blockers` = 8) is accepted for now, as it is for `discovery` and `code` (17 each), unless two of the new criteria test the same fact; those are merged. The threshold 8 is a heuristic default (`audit/catalog.py`; research `why-runs-fail-stall-repeat-or-overspend` F1.2, marked inferred); the proper fix is the split into passes (`i134a`, `i134b`, parked) | `i307a.md`, #307; recorded in the package (temperspec-tgraph 0.7.0, outcome revision 34, commit `361d5f35`); candidate measurement on #277 (first-pass yield per gate against blocker count) |
| #307, scope: the slice stands. `i307a` built criteria 1 to 6, 8, 9, 11; criteria 7 and 10 are a second run | `i307b.md` (new, ready, after `i307a` merges); rule 16 |
| #320: `wait` at its time limit exits 124, `reason: timeout` kept, `--timeout 0` means no limit; the exit-code contract (CON-B12, CON-B13) changes in that slice and the callers that test for 5 are named in the change note | `o2b-wait-timeout.md` (new, ready, after `o2` and `o4` merge) |
| #319: the write that `status` and `attention` do for a lost runner moves to a verb named for it; the read verbs write nothing (CLI-B12 without exception) | `o1c-stop-document-3.md`, ready, after `o1b` and `o2` merge |
| #134: after slice 1 (`i134`) is measured, the judge-retry slice is next; the split into passes stays parked behind it | `i134j-judge-retry.md`, ready after the measurement; `i134a.md`, `i134b.md` parked |
| #301, friction judge: the money cap is 0.25 USD per judged exit. The other two parts stay open: no default is stated for them | `i301b` (to draft) |
| #233 is narrowed: the sweep to the ten-section form covers only records that are not accepted (proposed, draft); an accepted record's body is not edited (`plugins/temperspec-tgraph/rules/decision.rule.md`; #325 is the check-side defect) | #233 |
| Attention page, 1: the engine may serve the page, bound to this machine only (loopback) and started only by an explicit command; recorded in a new decision record (`observers-read-files-not-sockets` has the status text `proposed`: the new record supersedes or amends it as the decision rules allow). The file page goes first | #355, #354; `a3-attention-page-file.md` |
| Attention page, 2: "html is for person, so in case decisions made from html it's human". An answer submitted from the page is recorded as a person's decision (`decided_by person`) with a relay kind for the page; no downgrade when an agent started the server. The risk (an agent session that reaches the page) and its mitigations are the builder's, under the proposed design | #355 |
| Attention page, 2b: "For adr - we need to have new, which will clarify cases such as interfaces created for humans only, despite interface startup could be initiated by agent, human is using interface and providing decision, which propagates back to run and agent who orchestrate it". A new decision record states it: a decision through an interface the engine provides for people only is the person's, whoever started the interface; who decided and who started it are recorded apart; the decision goes back to the run as `resume` does and the orchestrating session reads it. The host-turn record gains a pointer only. This settles how the page rule stands beside that record and OVR-B8; no conflict on it is left for the owner beyond reading the draft | `d1-interface-decisions-record.md` (#363, ready), after the live pair `i134` ∥ `f4a`; #355 |
| Attention page, 3: the engine binds no network address; the owner reaches the page through their own tunnel. A page marked as remote shows ids and fixed words only by default (SEC-B8, SEC-B9); the per-start secret stays | #356 |
| Attention page, 4: engine verbs under `attention`, not a separate plugin. This answers the question of #251 (comment there; left open for the owner) | #354, #355, #251 |
| Attention page, 5: questions of a supervising session get a store in the engine, one source for the page and the agent; listing issues labelled `needs: owner-decision` is left for later | #357 |
| Attention page, 6: #352 and #353 right after the operator requests, #354 after them (P2); #355 to #358 after the P1 queue (P3) | `a1-attention-document.md`, `a2-question-shape.md`, `a3-attention-page-file.md`, `a3b-attention-page-progress.md`; "Queue order" |
| `overview.spec.md` of the engine at its budget (30,710 of 30,720 bytes): compress the index lines, as the spec rule allows ("Length"; "The overview spec" asks only for each spec's path); the budget stays, no split, no owner decision needed | `s1-overview-index.md` (#361, new, ready), before `a3-attention-page-file` |
| Loop reporting: "without findings for engine it will not progress/be improved, it should be enabled by default; with option to disable or enable with confirmation/review. let agents to report, especially if it is orchestrator on top of tempergraph - our goal to have those issues reported, it's one of the most important features we have, we need to do it right, not to force users disable it or being afraid of it." In substance: reports about the engine or an executor go upstream from any project by default, for every caller, agents and orchestrating sessions included; three modes, on, review (a person or an agent confirms each report) and off, set for a machine, in the workflow's Python definition and by CLI parameters; what makes the default right is a form that cannot identify the user's project, behind a deterministic fail-closed check, and visibility in place of consent (the dry-run draft, the exit summary, a listing verb, a one-time notice that does not block and says the issue is authored by the user's own code-host account). Earlier the same day: the sanitising step is a gate or judge in the loop's own flow, not a shell hook; reports carry the facts crucial for a fix, executor type and version included; on by default, disabled in the workflow's Python definition or by CLI parameters. It overrules the first drafts' consent step, home-only target and person-only confirmation, and removes the research note's conflict with SIL-B11, SIL-B18, FFD-B8 and #208 | #367 to #373 (new), comments on #210, #196, #208, #195, #277; requests `f4a`, `i196c-0`, `f1a`, `f8`, `f-rule`, `f-body`, `f2a`, `f5`, `f-lens`, and the drafts `f1b`, `f4b`, `f2b`, `i210b`, `i208b`; "Queue order"; two decisions left open ("Open owner decisions") |
| Priorities: #324 P2, #325 P1, #326 P2; `needs-triage` removed. #326 is fixed on the trunk (`0d8e7e79`) and closes with pull request #327 | labels |

## Decided 2026-12-01

Each is recorded on its issue as an "Owner decision of 2026-12-01" section and written into the request.

| Decision | Request |
|---|---|
| Cost signal: a run is compared with runs of the same route; the routes are compared with each other as a window report, not as a finding of a run. Money and time. One retry or trip back over 2 USD or 30 minutes, and a unit over 3 times its usual figure on the same route; the share rule is not built. Minimum sample 5. The findings feed the backlog rank and file nothing while the hold stands | `i277c-cost-signal.md` (#277), ready, after `i280` |
| #317: quality first, at the lowest cost; pauses and human touches are not the target. Slice 1 as researched; no limit changes until a 5-run trial shows quality holds (review findings and code-gate retries per run, defects fixed at merge) | `r4-code-mode.md`, ready |
| #318: a requested quick lane that the check refuses falls back to the routed lane; the fall-back is in the records, the triage note and wherever the engine shows declared settings | `r6-lane-setting.md`, ready |
| Quick-lane limits land now: 5 criteria, 2 code files, 100 code lines, 400 test lines, bookkeeping reported and not counted, 2 spec files and 60 spec lines, 3 behaviours and 5 criterion ids. Tuned over time on measures every quick run records | `r2-quick-limits.md` (#83), ready, after `i83b`, `i83c` |
| A run that leaves the quick lane does not skip discovery: it returns to triage and takes the bigger flow through the existing return and route, with no new mechanism; the bigger flow knows what is built | `r5-quick-escalation.md` (#83), reworked |
| Suite reuse: a check may name paths outside the reuse key; decision record `a-stored-command-run-is-keyed-on-the-trees-content` is amended in the same change. The preview slice of #189 goes first | `r3-suite-reuse.md`; `i189c-previews.md` (new, ready, after `i189b`) |
| `status` shows declared settings and the end step's result at every outcome only for a stated benefit: both kept as proposed design with the reader named | `i295b` (#295), reworked, ready |

Second round, same day:

| Decision | Where |
|---|---|
| #316 proportional discovery is parked and stays P1 until discovery's retries (#134) are dealt with; then re-measure. The rule matches 2 to 4 of 42 runs (26 to 37 USD of 935); discovery retries cost 86 USD on the same history | `r1-discovery.md`, parked |
| #134 discovery retries is first: drafted and run right after `i300` | `i134.md`, ready |
| Loop proposal `c5cd99849caf` is approved: apply it, then measure over 5 runs | merged; the measure is first step 3, #279 |
| Accepted decision record `the-engine-names-no-workflow` must not be rewritten: restore its body, pointer or superseding record only | done (`77e8ab51`), #306, rule 13, #325 |
| Friction judge gets tools: tool-less interim in `i300`, then `i301b` after `i301a` | `i300.md`, `i301b` (to draft), #300, #301 |

Third round, same day:

| Decision | Where |
|---|---|
| "Adjust the queue to get rid of the operator scripts sooner, but after critical work." The operator requests run right after `i134` and before `r3-suite-reuse`, in the order `o1-stop-document`, `o3-detach`, `o2-wait-for-agents`, `o4-operate-skill`; each script is deleted from the tools folder when its request lands | "Queue order", first step 4, the script table under "Operating loop"; `NEXT-ORDER.md` |

## Pointers

- Issues filed on 2026-12-02 for loop reporting: #367 (safe upstream report and modes, P0), #368 (publish gate), #369 (dry-run record and grades), #370 (review mode), #371 (no mention, machine-filed line), #372 (filing rule), #373 (artifact review's end commit: the review never ran, 16 of 16 skipped `no_commit`; request `f-lens`); comments on #210, #196, #208, #195 and #277. Drafts and the research note (F1 to F23, path E) are in the tools folder, `drafts/loop-filing/`; the overruled first drafts in `drafts/loop-filing-superseded-2026-12-02/`.
- Tools folder: research notes `research/r1` to `r6`, `research/friction-judge-tools.md`, `lane-analysis-2026-12-01.txt`, `orchestrator-usage-2026-12-01.txt`.
- Issue #363 (2026-12-02): the decision record for interfaces made for people; draft in `tasks/d1-interface-decisions-record.md` and in the tools folder, `drafts/attention-page/08-record-draft.md`; comment on #355.
- Issues filed on 2026-12-02 for the attention page: #352 to #358 (drafts and research in the tools folder, `drafts/attention-page/`); comments on #251 and #319.
- Issues filed on 2026-11-30 and 2026-12-01: #306 to #322, then #324 (the operate skill, for `o4-operate-skill.md`), #325 (accepted records and the discovery form check) and #326 (flaky test). #323 is the stage 7 pull request (merged); #327 is the stage 8 pull request (draft). Merged to `main` by another session on 2026-12-02: #362, #364, #365 (the public site under `site/`, `.claude/rules/site.md`, `pages.yml`, `publish-pypi.yml`, monitor 0.4.1, engine 0.7.1 and 0.8.0).
- Evidence added on 2026-12-01 to #83 (twice: the lane measure, then the finished run `i304`), #189, #255, #257, #272; the three pauses of `i189c` are on #291.
