# Triage of the open machine-filed issues, 2026-12-17

Read only. Sources: `gh issue list` and `gh issue view` of dbr0vskyi/tempergraph (open issues with label `machine-filed` or `tempergraph-loop`), the earlier review of 2026-12-14, code and specs at `origin/dbr0vskyi/trunk` (168881cac), the change notes `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.12.0.json` and `0.12.1.json`, `plugins/temperspec-tgraph/changes/0.9.0.json` and `0.9.1.json`, and the read verbs `tempergraph improve held`, `improve reports`, `improve backlog --json`. Nothing was written on GitHub or in the engine's state.

## 1. Set and method

The union of the two labels is 41 open issues (the 50 of the earlier review minus the nine since closed: #449 #452 #454 #457 #534 #436 #458 #532 #435). All 41 carry both labels and a hidden fingerprint marker. 40 are for workflow `temperspec`, 1 (#528) for another workflow ("other workflow"). Side: 40 `workflow`, 1 `engine` (#528).

Fields. Fingerprint = the marker of the issue body; a finding has one fingerprint per run, so later sightings add more (for example #114 holds 3, #620 holds 9 over its comments). Seen again = old-style one comment per sighting, plus the `Sightings` number of the newer single edited comment (marker `seen_again`); a lower bound where the two forms mix. First = filing date; last = newest sighting comment (created or edited); month-day of 2026. Criteria named = ids found in the lines "Failed by a check", "Blocked by the judge" and Evidence of the body and every comment, most frequent first. The unit of #628 is not recorded.

Time frame. The hold rule (HLF-B1, HLF-B5 in `plugins/tempergraph/docs/specs/loop-held-findings.spec.md`, note E0.12.1-9) reached trunk in the engine commits of 12-15 evening (c5f61963e and neighbours). Sightings of 12-16 and 12-17 are on `0.9.1+...` builds of engine 0.12.1, so they test the notes up to E0.12.1 and E0.9.1. For notes of 0.9.0 the landing time was not read from git (only for E0.9.0-4 12-09, -5 12-10, -17 12-13, -18 12-13, -9 12-14, -19 12-14; E0.9.1-1 12-14, -2 12-14, -3 12-15, -4 12-16; E0.12.0-1 12-04, -18 12-09, -20 12-10, -44 12-13, -43 12-14).

## 2. The 41 issues

| # | fingerprint | workflow | side | cause | unit | criteria named | seen again | first | last | class |
|---|---|---|---|---|---|---|---|---|---|---|
| 114 | f311caf3db44084b | temperspec | workflow | judge_unread_pass | plan,expand,phase | - | 0 | 11-25 | 11-25 | ALREADY FIXED |
| 117 | 54186e3baa20c2cc | temperspec | workflow | check_fail:phase | phase | ts-phs-order,ts-phs-rows,ts-phs-proof | 6 | 11-25 | 12-14 | FIXABLE |
| 382 | 4dd94bd1090e8496 | temperspec | workflow | judge_blocked:ts-rdg-answers | read_gap | ts-rdg-answers | 12 | 12-03 | 12-17 | FIXABLE |
| 383 | 70f737baefa3a195 | temperspec | workflow | check_fail:expand | expand | ts-exp-opened,ts-exp-rows | 9 | 12-03 | 12-17 | FIXABLE |
| 384 | 373ed3dc31f9e47e | temperspec | workflow | judge_blocked:ts-phs-change | phase | ts-phs-change,ts-phs-scope | 8 | 12-03 | 12-16 | FIXABLE |
| 407 | fb6b7ecc1971a0d0 | temperspec | workflow | judge_blocked:ts-plan-spec | plan | - | 1 | 12-04 | 12-12 | FIXABLE |
| 408 | 3af570e839da79e6 | temperspec | workflow | check_fail:outcome | outcome | ts-traced,ts-verify | 4 | 12-04 | 12-12 | FIXABLE |
| 410 | cb15da1a2d29ee5c | temperspec | workflow | judge_blocked:ts-dis-general | discovery | ts-dis-general | 1 | 12-04 | 12-15 | FIXABLE |
| 414 | d4958c1f4127dc8b | temperspec | workflow | retry_passed_unchanged:command_killed | code | ts-code-verify,ts-code-ruleread,ts-code-named,ts-code-order | 6 | 12-04 | 12-17 | FIXABLE |
| 432 | 542ce33a9038315c | temperspec | workflow | judge_blocked:ts-code-tests | code | ts-code-named,ts-code-tests | 3 | 12-04 | 12-17 | FIXABLE |
| 433 | a3ee94d9c7186dab | temperspec | workflow | judge_blocked:ts-code-related | code | - | 3 | 12-04 | 12-09 | ALREADY FIXED |
| 434 | 3477a348c9f07220 | temperspec | workflow | judge_blocked:ts-code-change | code | - | 2 | 12-04 | 12-09 | ALREADY FIXED |
| 451 | c6075ccb9562803f | temperspec | workflow | judge_blocked:ts-rev-blockers | independent_review | ts-rev-blockers,ts-rev-form | 10 | 12-05 | 12-16 | FIXABLE |
| 453 | 84bc556014c28da7 | temperspec | workflow | loop_budget_spent | independent_review | ts-rev-blockers,ts-code-changed | 6 | 12-05 | 12-13 | NOISE |
| 456 | 2b0e0c2cfbffb463 | temperspec | workflow | retry_same_failure | code | ts-code-verify,ts-code-without,ts-code-entry | 3 | 12-05 | 12-16 | NOISE |
| 472 | d2dda1c532e2fb0a | temperspec | workflow | trip_back:plan | outcome | ts-traced,ts-rev-blockers,ts-code-entry,ts-phs-change | 8 | 12-05 | 12-17 | DUPLICATE of #408 |
| 478 | 6dacb557a3b36ca5 | temperspec | workflow | judge_blocked:ts-spec-sync | outcome | ts-spec-sync,ts-accepted | 3 | 12-05 | 12-17 | FIXABLE |
| 479 | cefd3ae824826bc7 | temperspec | workflow | trip_back:discovery | outcome | ts-spec-sync | 3 | 12-05 | 12-17 | DUPLICATE of #478 |
| 493 | 679f87cfa9e75e80 | temperspec | workflow | judge_blocked:ts-code-aligned | code | - | 1 | 12-06 | 12-09 | FIXABLE |
| 494 | ccc4581963c14e84 | temperspec | workflow | check_fail:discovery | discovery | ts-dis-links | 0 | 12-06 | 12-06 | FIXABLE |
| 497 | 578dc57a81d330f5 | temperspec | workflow | check_fail:code | code | ts-code-ruleread,ts-code-named,ts-code-verify,ts-code-rows | 4 | 12-06 | 12-14 | FIXABLE |
| 509 | 01c68fcfb5bc8504 | temperspec | workflow | trip_back:triage | outcome | ts-accepted,ts-spec-sync | 3 | 12-08 | 12-17 | FIXABLE |
| 518 | 6c51ae2d4132d363 | temperspec | workflow | judge_blocked:ts-code-entry | code | ts-code-entry | 3 | 12-08 | 12-14 | FIXABLE |
| 519 | 2b8dc42261e6280a | temperspec | workflow | retry_passed_unchanged:retry_budget | code | ts-code-verify,ts-code-ruleread,ts-code-entry,ts-code-tests | 5 | 12-08 | 12-14 | NOISE |
| 528 | 58ecdef78f8d067e | other workflow | engine | engine_error | render | - | 0 | 12-09 | 12-09 | NEEDS OWNER |
| 546 | 6130e281a9f7d093 | temperspec | workflow | judge_blocked:ts-code-realpath | code | - | 0 | 12-09 | 12-09 | ALREADY FIXED |
| 585 | e4831a2caf4ff24c | temperspec | workflow | retry_passed_unchanged:environmental | code | ts-code-verify,ts-code-without,ts-code-realpath,ts-code-entry | 1 | 12-12 | 12-15 | ALREADY FIXED |
| 620 | a73d2199ad5244b8 | temperspec | workflow | review_repeat:judge_shallow | read_gap | ts-code-tests,ts-code-named | 5 | 12-13 | 12-17 | NOISE |
| 621 | 17d7a1f4c6cd629c | temperspec | workflow | review_repeat:instruction_ignored | phase | ts-phs-change,ts-phs-order,ts-code-named | 5 | 12-13 | 12-17 | NOISE |
| 622 | 5d6b3a278a82a3d6 | temperspec | workflow | review_repeat:tool_thrash | phase | ts-phs-change,ts-rev-form,ts-plan-spec,ts-phs-scope | 9 | 12-13 | 12-17 | NOISE |
| 623 | de1143562e7dc529 | temperspec | workflow | review_repeat:context_bloat | discovery | ts-exp-pins | 9 | 12-13 | 12-17 | NOISE |
| 624 | d922e956779134ae | temperspec | workflow | artifact_observation:output_below_standard | discovery | ts-code-named,ts-code-tests | 11 | 12-13 | 12-17 | NOISE |
| 625 | 32763c1166577f56 | temperspec | workflow | review_repeat:judge_unread | code | ts-code-tests,ts-code-realpath | 7 | 12-13 | 12-17 | NOISE |
| 626 | 2d6a328be1180a10 | temperspec | workflow | review_repeat:wasted_turns | code | ts-code-named | 8 | 12-13 | 12-17 | NOISE |
| 627 | a80a71561577c994 | temperspec | workflow | review_repeat:prompt_misread | read_gap | - | 3 | 12-13 | 12-16 | NOISE |
| 628 | e9fd7c8cf3480e71 | temperspec | workflow | artifact_observation:criterion_met_goal_unmet | outcome | ts-code-tests,ts-code-realpath | 11 | 12-13 | 12-17 | NOISE |
| 629 | 124a9310f1f39ec4 | temperspec | workflow | artifact_observation:prompt_gap | code | - | 1 | 12-13 | 12-16 | NOISE |
| 630 | a15edf40af4d7a11 | temperspec | workflow | review_repeat:dead_end_repeated | independent_review | - | 1 | 12-13 | 12-14 | NOISE |
| 631 | f6dcf90cf6a8ba40 | temperspec | workflow | review_repeat:judge_trusts_report | independent_review | ts-code-verify,ts-code-named,ts-code-realpath | 7 | 12-13 | 12-17 | NOISE |
| 632 | ca4965808c656f52 | temperspec | workflow | check_fail:regeneration | regeneration | ts-rgn-passed | 0 | 12-14 | 12-14 | FIXABLE |
| 633 | f6272b00a8b181f8 | temperspec | workflow | review_repeat:false_completion | phase | ts-phs-proof,ts-phs-change,ts-code-realpath | 2 | 12-14 | 12-17 | NOISE |

## 3. Evidence per issue

| # | class | evidence |
|---|---|---|
| 114 | ALREADY FIXED | judge passed without opening a changed path; E0.12.0-20 (re-ask, then pause) and E0.9.0-4 (judge briefs) landed 12-09/12-10; no sighting since 11-25 (version 0.1.0); cause stays in improve/causes.py |
| 117 | FIXABLE | phase check failures; body names no check, comments name ts-phs-order (5), ts-phs-rows, ts-phs-proof; checks in workflow/temperspec/checks.py; seen to 12-14 |
| 382 | FIXABLE | judge blocks ts-rdg-answers at read_gap, 24 runs; criterion in outcome.json and authoring.json, brief judges/read_gap.md; seen 12-17 on 0.9.1 |
| 383 | FIXABLE | check fails ts-exp-opened (13 mentions) and ts-exp-rows at expand; workflow/temperspec/checks.py; seen 12-17 on 0.9.1 |
| 384 | FIXABLE | judge blocks ts-phs-change at phase; judges/phase.md, checks.py (ts-phs-change also a check); seen 12-16 on 0.9.1 |
| 407 | FIXABLE | ts-plan-spec blocked at plan, one sighting 12-12; brief judges/plan.md; E0.9.0-15 touches the plan judge, recurrence unread; low value |
| 408 | FIXABLE | check fails ts-traced at outcome; checks.py and fileindex.py; E0.9.0-5 (12-10) rebuilt the matrix yet #472 still names ts-traced on 12-17 |
| 410 | FIXABLE | judge blocks ts-dis-general at discovery; judges/discovery.md, outcome.json; seen 12-15 on 0.9.1 |
| 414 | FIXABLE | retry passed with nothing changed; failed ts-code-without, ts-code-named, ts-code-verify; checks.py; E0.12.0-1 (12-04) did not stop it, seen 12-17 on 0.12.1 builds |
| 432 | FIXABLE | judge blocks ts-code-tests (and check ts-code-named) at code; judges/code.md; seen 12-17 on 0.9.1; E0.9.0-12 landed, still seen |
| 433 | ALREADY FIXED | ts-code-related blocked with signal defect_elsewhere, last 12-09; E0.9.0-13 (file-to-spec index, lead for a changed file an untouched spec's test reads) targets exactly this criterion; landing time of the note not read, so confirm |
| 434 | ALREADY FIXED | ts-code-change blocked with signal judge_unread, last 12-09; E0.12.0-20 (12-10) asks an unread judge again and pauses instead of retrying |
| 451 | FIXABLE | judge blocks ts-rev-blockers (check ts-rev-form) at independent_review, ends in a loop_budget pause; judges/independent_review.md; seen 12-16 on 0.9.1; E0.12.0-43 and E0.9.0-17 did not remove it |
| 453 | NOISE | cause loop_budget_spent held never_filed unless a remedy rule holds (HLF-B5, LRR-B5); ids same (ts-rev-blockers), so no rule; the same pause as #451; improve held lists loop_budget_spent code never_filed |
| 456 | NOISE | retry_same_failure is a never-filed cause (HLF-B5) |
| 472 | DUPLICATE of #408 | trip_back:plan failed ts-traced at outcome, same failing check as #408 |
| 478 | FIXABLE | judge blocks ts-spec-sync at outcome; criterion in outcome.json and authoring.json; seen 12-17 on 0.9.1 |
| 479 | DUPLICATE of #478 | trip_back:discovery, failed ts-spec-sync at outcome, same criterion as #478 |
| 493 | FIXABLE | ts-code-aligned blocked, one sighting 12-09, signal defect_elsewhere; judges/code.md; no sighting since; low value |
| 494 | FIXABLE | check ts-dis-links fails at discovery, one sighting 12-06 on 0.8.0, none since; checks.py; low value, check recurrence first |
| 497 | FIXABLE | check ts-code-ruleread fails at code; E0.9.0-2 (12-11) did not remove it, seen 12-14 on 0.9.0+b9f3ee; checks.py |
| 509 | FIXABLE | trip_back:triage; failed ts-accepted and ts-spec-sync at outcome; seen 12-17 on 0.9.1; outcome.json, authoring.json |
| 518 | FIXABLE | judge blocks ts-code-entry at code; judges/code.md; seen 12-14 on 0.9.1 |
| 519 | NOISE | retry_passed_unchanged:retry_budget is a never-filed cause (HLF-B5) |
| 528 | NEEDS OWNER | engine_error (TypeError) in a workflow that is not one of this repository's three, one sighting 12-09, engine older than 0.12.1; the cause is only in that workflow's local run files, which a person must open |
| 546 | ALREADY FIXED | ts-code-realpath blocked with signal judge_unread, one sighting 12-09; E0.12.0-20 (12-10); caution: #625 still lists ts-code-realpath among blocks on 12-17 |
| 585 | ALREADY FIXED | environmental miscount of a verification command; E0.9.0-18 (12-13), E0.9.0-9 and E0.9.1-3 (315f3f123, 12-15 20:12, after the last sighting 12-15 05:56): environmental only when the same tests fail at base |
| 620 | NOISE | review category with remedy 'not determined from the recorded facts'; names no failing check of its own (HLF/LRR-B1) |
| 621 | NOISE | review category with remedy 'not determined from the recorded facts'; names no failing check of its own (HLF/LRR-B1) |
| 622 | NOISE | review category with remedy 'not determined from the recorded facts'; names no failing check of its own (HLF/LRR-B1) |
| 623 | NOISE | review category with remedy 'not determined from the recorded facts'; names no failing check of its own (HLF/LRR-B1) |
| 624 | NOISE | artifact observation, remedy 'not determined' |
| 625 | NOISE | review category judge_unread, remedy 'not determined'; related to E0.12.0-20 and to #434/#546 |
| 626 | NOISE | review category with remedy 'not determined from the recorded facts'; names no failing check of its own (HLF/LRR-B1) |
| 627 | NOISE | review category with remedy 'not determined from the recorded facts'; names no failing check of its own (HLF/LRR-B1) |
| 628 | NOISE | artifact observation, remedy 'not determined', first run only counted 1 |
| 629 | NOISE | artifact observation prompt_gap, remedy 'not determined', one run at filing |
| 630 | NOISE | review category with remedy 'not determined from the recorded facts'; names no failing check of its own (HLF/LRR-B1) |
| 631 | NOISE | review category with remedy 'not determined from the recorded facts'; names no failing check of its own (HLF/LRR-B1) |
| 632 | FIXABLE | check fails ts-rgn-passed at regeneration; workflow/temperspec/regeneration.py; one sighting 12-14; remedy line not determined |
| 633 | NOISE | review category false_completion, remedy 'not determined'; the ids it lists (ts-phs-proof, ts-phs-change) are covered by #384/#117 |

Reading of the classes. FIXABLE means only that the issue names a criterion or check that exists on trunk and still fired after the notes that touch it; the issue text of the older form carries no cause beyond the criterion id and a generic remedy line ("state it in the prompt or add a check"), so the first step of a fix task is `tempergraph improve reports show <thread> <finding>` on the machine that holds the run, to read why the criterion failed. Criterion ids verified on trunk with `git grep` (outcome.json, authoring.json, judges/*.md, workflow/temperspec/checks.py): all named ids exist; ts-rgn-passed lives in workflow/temperspec/regeneration.py.

## 4. Fixable issues ranked, grouped, and the five task sketches

Expected value = sightings (runs) times what a sighting costs. Costliest are exits `loop_budget` and `retry_budget` (a pause for a person, or a spent retry budget with a whole unit redone); a `retry_passed_unchanged` costs one wasted attempt; a wrong verdict is not directly visible in these issues.

Ranking of the groups (seen again, last date, usual exit):
1. Outcome gate (#408 with duplicate #472, #478 with duplicate #479, #509): about 28 sightings, 12-17, exits loop_budget, input, block_repeat.
2. Read gap answers (#382): 12 sightings over 24 runs, 12-17, exits retry_budget, unread_place, input.
3. Code gate checks (#414, #497, #432 in part; #383 and #117 are the same file): about 30 sightings with #383/#117, exits retry_budget, pushed.
4. Independent review blockers (#451): 10 sightings, 12-16, exit loop_budget (a pause for a person).
5. Phase judge (#384): 8 sightings, 12-16, exit retry_budget; with #117 (phase checks) 14.
Below the five: #518 and #432 and #493 (code judge brief, judges/code.md: one task), #410 (discovery judge), #407, #494, #632 (one sighting each).

Task sketches. Main file is the file two tasks must not share at once; tasks 1, 3 share workflow/temperspec/checks.py and run one after the other.

1. Outcome gate. Need: the outcome gate's check for ts-traced, and the criteria ts-spec-sync and ts-accepted, must stop sending runs back when the earlier units' output is in order. Side: package (temperspec). Main file: workflow/temperspec/checks.py (ts-traced; fileindex.py beside it), with outcome.json for the two judge criteria. Recurrence: no new finding with cause check_fail:outcome (criterion ts-traced), judge_blocked:ts-spec-sync or trip_back:triage (ts-accepted) at unit outcome on a version after the landing; fingerprints of #408 (3af570e839da79e6), #478 (6dacb557a3b36ca5), #509 (01c68fcfb5bc8504) and their duplicates (#472 951292f4dbfc7fbc, #479 cefd3ae824826bc7) not in later runs.
2. Read gap answers. Need: the read gap step's brief and the criterion ts-rdg-answers state what an answer to a gap must hold, so the judge stops blocking it. Side: package. Main file: judges/read_gap.md (with prompts/read_gap.md). Recurrence: cause judge_blocked:ts-rdg-answers at unit read_gap (fingerprint 4dd94bd1090e8496) absent from the runs of the next builds; the rate of that cluster per workflow version (`improve rates temperspec <cluster>`) falls under the 12-17 level.
3. Code gate checks. Need: the checks ts-code-named, ts-code-verify, ts-code-without and ts-code-ruleread give the same answer for one result, so no retry passes with nothing changed and the rule-file check is met. Side: package. Main file: workflow/temperspec/checks.py (serial after task 1). Recurrence: cause retry_passed_unchanged:command_killed at code (fingerprint d4958c1f4127dc8b) and check_fail:code with ts-code-ruleread at code (578dc57a81d330f5) not seen again; criteria ts-code-named, ts-code-verify, ts-code-without not listed under Failed by a check in later sightings.
4. Independent review blockers. Need: the independent review judge's use of ts-rev-blockers and ts-rev-form must not end in a loop budget pause over one blocker. Side: package (the engine's block_repeat of E0.12.0-43 exists; this is the brief and the reader's marking). Main file: judges/independent_review.md. Recurrence: judge_blocked:ts-rev-blockers at independent_review (fingerprint c6075ccb9562803f) and exit reason loop_budget at that unit not seen in later runs.
5. Phase judge. Need: the phase judge's reading of "each row has its change in the file the row names" (ts-phs-change, ts-phs-scope) and the phase checks (ts-phs-order, ts-phs-rows, ts-phs-proof) stop sending the phase back. Side: package. Main file: judges/phase.md (the check part in checks.py waits for tasks 1 and 3). Recurrence: judge_blocked:ts-phs-change at phase (fingerprint 373ed3dc31f9e47e) and check_fail:phase (54186e3baa20c2cc) not seen in later runs.

Engine side: none of the 17 FIXABLE issues is an engine defect. The value left on the engine side is outside these issues: the review-category issues #620-#631, #633 recur in tens of runs and carry no remedy; they need a rule of the remedy table (LRR) or a cause analysis (`improve analyse`), a design decision (see 7).

## 5. The evaluation record

One row per issue, kept in one small table (file or issue comment), written by a person or an agent after each check:

| Field | How to read it with today's tools | Readable today? |
|---|---|---|
| issue number | `gh issue list --label machine-filed` | yes |
| fingerprint | hidden marker `tempergraph:fp=` in the issue body; cause key in `tempergraph:cause=`; cluster id from `tempergraph improve backlog --json temperspec` (workflow, side, unit, cause, first_at, findings, threads) | yes; the body fingerprint and the backlog's finding ids are different keys, joined by cause, unit and workflow |
| class | the classes of this document | judgement of a person; no engine field |
| fix request id | the request or thread that fixes it, for example `temperspec/<id>`; `tempergraph status`, `tempergraph why` | only if the request names the issue; no engine link from an issue to the request that fixes it |
| fix commit | merge commit of the fix thread on trunk (`git log --grep` on the thread id; merge subject "merge: tg/temperspec/<id>"), and the change-note id it adds | yes by convention, no engine field |
| runs counted since landing | `tempergraph improve rates temperspec <cluster> [--json]`: runs of the cluster's cause per workflow version, with first and last run of each version; versions after the fix commit give the denominator | partly: per version, not per commit, and "too few runs (needs 10)" below 10 runs |
| seen again | `tempergraph improve reports --json` (sent comments with issue, cause, unit, thread, time) and the `seen_again` comment's `updatedAt` and `Sightings` on the issue; `improve held` for findings held back | yes for sightings; a hold (one_run, never_filed) is not a recurrence-free result and must be read next to it |
| date checked | the date of the check | yes |

Cannot be read today: the link issue to fix request (no field), the class, "recurrence-free" as an engine verdict (`tempergraph report --loop` says precision, time to fix, held after release and saving are "not derived": issue and pull request states are not read from the code host), runs per fingerprint after one commit rather than per workflow version (a dev build string `0.9.1+<hash>` names a package content, so a fix commit maps to a build only where the commit changed the package), and the recurrence of a cause the hold rule now keeps back (held findings list only the findings still held, 1 now).

## 6. Summary numbers

Total open: 41.

| Class | Count | Issues |
|---|---|---|
| FIXABLE | 17 | 117 382 383 384 407 408 410 414 432 451 478 493 494 497 509 518 632 |
| ALREADY FIXED | 5 | 114 433 434 546 585 |
| DUPLICATE | 2 | 472 (of 408), 479 (of 478) |
| NOISE | 16 | 453 456 519 620 621 622 623 624 625 626 627 628 629 630 631 633 |
| NEEDS OWNER | 1 | 528 |

Share FIXABLE or ALREADY FIXED: 22 of 41 (54 percent); FIXABLE alone 17 of 41 (41 percent). Duplicates counted with them: 24 of 41 (59 percent) name a real thing. Limits: it is one reading of titles, criterion ids, counts and note ids, not a test of any fix; FIXABLE says the named thing exists and was still seen after the notes that touch it, not that its cause is known (older issues hold a criterion id and a generic remedy line); the 12 older judge or check issues have no remedy beyond that; ALREADY FIXED rests on sightings stopping after a note landed, with 1 to 3 sightings each, and #433, #434, #546 may only be quiet; 16 of 41 are NOISE because the current rule holds or judges them, so the loop's precision on what it files now is higher than the first reading, and its precision on what it filed in 12-03 to 12-14 (the form of these issues) is the number above; the 13 review-category issues were filed in one burst (12-13) before the hold rule and file again only by count.

Recommend closing after a recurrence check (a build later than the note must run the unit without the fingerprint): ALREADY FIXED #114, #433, #434, #546, #585. Recommend closing now as duplicate: #472 and #479 (keep #408, #478). Recommend closing as noise after the owner agrees (the hold rule would not file them today): #453, #456, #519. Keep open for the owner's call: #620-#631, #633 (see 7).

## 7. Needs the owner

- #528: an engine error (TypeError) in a workflow that is not one of the three of this repository; its cause is only in local run files of a private workflow. A person must open it and decide whether to keep it as an engine issue.
- The 13 review-category issues (#620-#631, #633) are NOISE by the filing rule ("not determined") yet recur in tens of runs; whether to keep them, close them, or ask for remedy rules is the owner's decision (the earlier review made the same point).
- 40 issue bodies show a stable machine id (2 distinct values) on a public repository; the earlier review raised it (LRF-B3); undecided.
