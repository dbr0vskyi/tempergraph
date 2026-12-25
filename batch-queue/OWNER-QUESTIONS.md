# Questions waiting on the owner

The single list of everything that waits on the owner, in priority order.

State on 2026-12-04, evening: every item asked up to Q30 is answered (hand-over, "Decided 2026-12-03", "Decided 2026-12-03 and 2026-12-04", "Decided 2026-12-04, later" and "Decided 2026-12-04, gates and delegation"). The open questions of the gate guidance (G1 to G8) and of the delegation note (D1, D2) are answered too. Two actions wait that only the owner can take.

State on 2026-12-04, night: one question is open, Q31 (section A); it holds the launch of `g2` (#437). Two notes for the owner follow it.

State on 2026-12-05: Q31 is answered, option (a) ("Yes, command first start can be waited"; D40 in the hand-over, "Decided 2026-12-04 and 2026-12-05"); `g2` is released. The 50 proposed labels of `independent_review` are approved and the operator runs the label script (D41). Six questions are open, Q32 to Q37 (section A); none holds a live run.

State on 2026-12-05, later: one more question is open, Q38 (section A); it holds no run.

State on 2026-12-05, evening: Q32 is answered (D42 in the hand-over, "Decided 2026-12-05, a criterion that cannot be met": a run only flags a criterion it cannot reach, with the reason; a person or an orchestrating agent adjusts the task outside the run). `h2a` (#402) was stopped and is parked. One question is added, Q39; it holds the launch of the follow-up request `h2a2`. Open: Q33 to Q39.

State on 2026-12-05, night: Q39 is answered (D43 in the hand-over, "Decided 2026-12-05, after the task is adjusted"; asked to compare the options, the owner said "Go with recommended": part 1, option c, a new run from the adjusted request on the old run's branch; part 2, option x, a criterion left out is kept as one form of adjusting the task and listed as not met). `h2a2` no longer waits for the owner. Open: Q33 to Q38.

State on 2026-12-05, night, later: six questions are added, Q40 to Q45 (section A); none holds a live run. Q40 and Q41 ask the owner to confirm two decisions the operator took at landings (the flood path of `f9`, landed; the narrowed record-pair check of `d3`, on a side branch). Q42 to Q44 are the three decisions of the research on making the orchestration deterministic (`drafts/deterministic-orchestration.md` of the operator's folder). Q45 settles the status of two decision records that requests already treat as accepted. Open: Q33 to Q38 and Q40 to Q45.

State on 2026-12-06: Q51 is answered, option (a) ("Accept it"; D49 in the hand-over, "Decided 2026-12-06, the first start of an undeclared long command"); D47 is confirmed and the landing of `g2b` no longer waits for the owner.

State on 2026-12-06, later: the owner accepted the recommendation for every open question, Q33 to Q53 (D51 in the hand-over, "Decided 2026-12-06, the open questions (D51)"), and asked to prepare the pull request and finish current work (weekly usage limit). No question is open. Wind-down: no new run starts.

State on 2026-12-06, end of the day: one question is open, Q54 (section A); it holds the start of `l1b` only in the sense that the recommended answer starts it. The owner's earlier answers stand.

State on 2026-12-11: four questions are open in section A, Q55, Q56, Q52 and the g4b limit question (the last two carried from earlier states; they hold no live run). Q55 holds the resume of `q6a`, which is paused at plan. The owner's decisions of 2026-12-09 to 2026-12-11 (four runs at once, the hybrid pilot on #537, "Own repo only" for `l2`, "Score judge, no cap", "Pause runs for now", "Proceed working in standalone, run as much runs as efficiently possible") are in `HANDOVER.md`, "Decided 2026-12-10 and 2026-12-11". The two `author approve` commands and the PyPI approval for engine 0.11.1 are in section B.

State on 2026-12-13 (holds over the line of 2026-12-11 where they differ): nine questions are open in section A: Q55 (holds `q6a` and `e2a`), Q56 (holds `v1`), Q57 (holds `o1c2`), Q58, Q59, Q60 (holds the narrow rewrite of `u1`), Q61, and the carried Q52 and g4b limit question. Q58, Q59 and Q61 hold no run. The owner's 2026-12-12 decision ("Own repo only" for `l2`, given 2026-12-10) is built and landed. Decisions of the operator on 2026-12-12 and 2026-12-13 are in `HANDOVER.md`, "Decided 2026-12-12 and 2026-12-13" (D65 to D76).

State on 2026-12-14 (holds over the lines of 2026-12-13 where they differ): nineteen questions are open in section A: Q55 (holds `q6a` and `e2a`), Q56 (holds `v1`), Q57 (holds `o1c2`), Q58, Q59, Q60 (holds the narrow rewrite of `u1`), Q61, Q62 to Q71 (new, below), and the carried Q52 and g4b limit question. Q65 holds `n2` and Q66 holds the main part of #591; Q62 and Q63 concern what #586 merges to `main`; Q64, Q67 to Q71 hold no run (Q67 to Q69 and Q71 state what the operator chose for now). The owner's instructions of 2026-12-13 ("merge the open pull requests into trunk for a single one", "Read issue #617", "Do the re-score when appropriate", "Prioritize quality over cost", "You're on your own till tomorrow, do your best effort to find answers and make best decisions based on our goals") are D77 to D81 in `HANDOVER.md`, "Decided 2026-12-13 and 2026-12-14" (D77 to D94); the operator's decisions taken under the last one are marked as open to the owner's correction. Q56 stays the owner's: an attempt to land the label files was denied by the permission system and not retried (D92).

State on 2026-12-16 (holds over the lines of 2026-12-14 where they differ): the owner answered in an interactive session on 2026-12-15 (D100 to D112): Q55, Q56, Q57, Q59, Q60, Q62, Q65, Q66, Q67, Q70 and Q72; each question carries its answer at its end. The owner delegated seven questions ("You decide, I review after"): Q58, Q63, Q64, Q68, Q69, Q71 and Q73, which the operator decided (D114 to D120); each is marked as the operator's decision, open to the owner's correction, and none is an owner decision. Open for the owner in section A: Q74 (is a new gate capability a minor version), Q61, and the carried Q52 and g4b limit question. Q74 holds the release of 0.12.1 and 0.9.1 only if the answer is a minor version (D110); the others hold no run.

State on 2026-12-18, evening (holds over the lines of 2026-12-16 where they differ): the owner answered in interactive sessions Q75 ("No: keep the judge, add a real criterion"; D139) and Q76 ("Raise the engine's limit"; D141); they are answered below. The owner's sentence of 2026-12-18 ("apply your best judgement and efforts to find answers and proceed in standalone recording the decisions made", D152) puts the operator in standalone mode: Q74 (release as 0.13.0 and 0.10.0), Q77 (exit code stays 1) and Q78 (usage across a resume, decided per slice) are the operator's decisions, each open to the owner's correction. The other decisions of the operator in this period are D131 to D164 in `HANDOVER.md`, "Decided 2026-12-16 to 2026-12-18". Still open for the owner: whether the HITL branch `tg/temperspec/sync-ids` (local commits only) is wanted; whether the CI jobs `site` and `monitor` become required checks of the ruleset; the stable machine id in the bodies of old loop issues (D108); engine faults in the loop (kept as built, D152); the 13 review-category loop issues (to close after `lr1`, D152) and #528; the carried Q61, Q52 and the g4b limit question; the sign-in and credentials of `agy` (owner-only, never an agent). No question holds a live run.

State on 2026-12-22 (holds over the lines of 2026-12-18 where they differ): the operator's choice of the version on Q74 was reversed by the deadline of the release (D175): engine 0.12.1 and temperspec 0.9.1 were released on 2026-12-19 and the next versions 0.13.0 and 0.10.0 are open. Seven questions are new, Q79 to Q85, all from the loop closure analysis, the `tm2` landing review and the release: Q79 (autonomy `propose` or `trial`), Q80 (`stable` mode or an amendment of PRP-B23), Q81 (the caps), Q82 (bulk-confirmed labels as gold) and Q84 (twelve reviewed step cases, a person's act) are the owner's and hold no live run; Q83 (a pull request for a step win with outcome `unknown`) is the operator's decision, open to the owner's correction; Q85 is the approval of the PyPI publish of 0.12.1. The two other open items the notes name, whether the local branch of the HITL repository is wanted and whether the CI jobs `site` and `monitor` become required checks, are already in section B and were not given new numbers. The operator's decisions of this period are D165 to D186 in `HANDOVER.md`, "Decided 2026-12-18 to 2026-12-22". No question holds a live run.

State on 2026-12-23 (holds over the lines of 2026-12-22 where they differ): nine questions are new, Q86 to Q94, all from the landings and pauses of 2026-12-22 and 2026-12-23. Q86 (the new proposed record about short commands that replaces an accepted record, landed by the operator as proposed-and-built) and Q88 (whether `run.outside_results` is switched on, with the stated limits) are the owner's; Q89 (the fixture script of `jm1`) holds the landing of `jm1` only if editing the fixture files cannot close the difference; Q87, Q90, Q91, Q92, Q93 and Q94 hold no run. Q85 (the PyPI publish of 0.12.1) is still open and carries a dated note instead of a new number. Q79 to Q84 are as on 2026-12-22. The owner's sentence of 2026-12-22 ("simplify it in case it will increase efficiency of the loop", D200) shelves the step-trial build, which does not change what Q79 to Q84 ask. The operator's decisions of this period are D187 to D215 in `HANDOVER.md`, "Decided 2026-12-22 to 2026-12-23". No question holds a live run.

State on 2026-12-23, night (holds over the lines of 2026-12-23 where they differ): seven questions are new, Q95 to Q101, from the landings and decisions of 2026-12-23 (D216 to D248). Q88 is answered by the owner ("I'm fine use ci runs", D222). The owner's sentences of 2026-12-23 bear on Q79, Q80 and Q82 (see each question; the notes do not say they answer them). Q95 (the record on the loop's max effort and the efforts now sent), Q96 (the default autonomy `propose`), Q97 (what "kept" means when the loop tries a change on real runs, and the switch's default), Q98 (design points of the telemetry export), Q99 (the new proposed record on traces with text) and Q100 (design points of the evals landing) are the owner's; Q101 (pinning the model command) needs no answer unless the owner wants it. Only Q95 and Q96 hold queued work (`ef1`; the landing flag of `pa1`); the others hold no run.

State on 2026-12-24, early morning (holds over the lines of 2026-12-23, night, where they differ): eight questions are new, Q102 to Q109, from the audit of owner attributions, the landings of `ev1` and `cl1` and the pauses at `ask_owner` that the operator answered as an agent (D249 to D271). The owner asked for each to be put plainly with the operator's advice: Q102, Q103 and Q104 are one record each that names the owner as a source though an agent chose (confirm or reverse; advice: confirm all three); Q105 (may the loop close a tried proposal itself), Q106 (may a trace without text go beyond the machine), Q107 (the proposed records that wait for a yes), Q108 (two evidence points of `ev1`) and Q109 (what an agent answered for `st2`, `tel2`, `s5`, `cl1`, `ck1`). Q95 and Q97 carry dated updates that replace their recommendations (the effort measurement; the simulation and the changed advice). Q88 and Q101 carry short updates. NO QUESTION OF Q88 TO Q101 IS NEWLY ANSWERED: the notes record only the operator's own decisions about them. Q102 to Q104 hold no run; Q105 holds the build `cl2`; Q106 holds `tel3`; Q109 holds the landings of `st2`, `tel2` and `ck1` only in the sense that the owner may overturn an answer there.

State on 2026-12-25, early morning (holds over the lines of 2026-12-24, early morning, where they differ): nine questions are new, Q110 to Q118, from the owner's sentences of 2026-12-24 evening (no limits, duplicates and equal root causes, the native command line, the landing workflow, two runs at once and standalone mode for the night: D272 to D280) and from the landings of `pa1`, `st2` and `fl1`. Q110 (does stable mode's 50 USD a day stay), Q111 (the new proposed records of `pa1`, `fr1` and `es1`), Q112 (when proposing becomes the default), Q113 (the other numeric limits of the loop), Q114, Q115 and Q116 (the three questions of phase 1 of the authoring session `land-branch-20261224-c900`: the process, repairs, who decides after `land`), Q117 (a crash in the code under test) and Q118 (a weaker point of `fl1`). Q85, Q96, Q107 and Q109 carry dated updates. NO EARLIER QUESTION IS NEWLY ANSWERED: the notes record the owner's sentences only as stated in D272 to D280, and they answer none of Q79 to Q109 (the sentence "I mean we should not have limits" bears on Q81 and on Q110; the notes do not say it answers Q81). The earlier open questions stay open. Only Q112 (default level of `pa1`) and Q114 to Q116 (`lw1`) hold queued work; the others hold no run.

- How to answer a later item: reply with ids and choices, e.g. `Q32 a`.
  Options are lettered; a word from the option works too.
- An answered item moves to the decisions table of `HANDOVER.md`
  and is removed here.
- The orchestrator never answers an item itself.
  Until an answer, the line "Meanwhile" is in force.
- Ids are stable: a removed id is not reused. The next free id is Q119.
- Two requests are drafts with open questions of their own, written in
  their files and not asked here until they are next in the order:
  `tasks/e2-engine-provided-delegation.md` and
  `tasks/e3-discovery-readers.md`.

## A. Open questions

### Q54. Is `l1` landed as built, or continued as `l1b`? (D53, #473, run `l1`)

`l1` is not landed: a single word from a run could be published through fields checked only for shape. Continued as `l1b` with closed sets (D53). The same weakness is in the released engine 0.11.0.

- a. Recommended: `l1b` first in slot 2, and until it lands no change to filing. Trade-off: one more run (the earlier 30.2 USD counts, this run has 25 USD); reports keep going out in the released form meanwhile.
- b. Also switch the loop's filing to review-before-send by default until `l1b` lands (reverses a 2026-12-02 decision for a time). Trade-off: no single-word value leaves unseen; every report waits for a person.
- c. Land `l1` as built and fix after. Trade-off: sooner, but a branch with the known gap becomes the engine on trunk.

Meanwhile: a (`l1b` is queued at the front of slot 2).

### Q55. Does `q6a` wait for an engine capability, or is the readers' work split inside the package? (D60, #426, #428, run `q6a`)

`q6a` (the readers before the code gate; 17.08 USD) is paused at plan. The plan step found that the readers cannot be built in the package without loss: the calibration seeds are keyed by the unit name `code` (21 folders, about 290 files), a failed check would no longer return to the build step, the judge's criteria set changes, and the step loses its self-check. The need it states, in workflow-neutral terms: a gate that runs read-only sessions, one per item, between its check and its judge, and hands their results to the judge in its evidence. This is open question 1 of the draft `e2` (#428), which you reserved ("state it after q6 has shown...").

- a. Recommended: the engine capability first, as a narrow request `e2a` (read-only items between a gate's check and judge, one verdict; GRD-B2 stands), then `q6a` resumes from plan on it. Trade-off: one more run (engine only, to be written and launched on your yes) before `q6a` goes on; the package keeps its seeds and its self-check.
- b. The package-only split: accept the losses above and move the seeds by hand. Trade-off: no engine change, sooner; the losses are real and a hand move of about 290 files is a ledger row.

Meanwhile: `q6a` stays paused; `q6b` and the other three slots go on. The request draft `e2a` is owed and ready to launch on a yes.

**Answered 2026-12-15 (D105), by the owner in an interactive choice: "ENGINE CAPABILITY FIRST".** Request `e2a` (read-only sessions per item between a gate's check and its judge) is built first, then `q6a` resumes. `e2a` landed (`2975cc727`); `q6a` restarts as a fresh thread from trunk with a start note, because its branch predates the capability.

### Q56. Is the branch `land/review-labels` pushed with the reviewer's login in 200 labels as the engine wrote it, or held? (D63, ledger row of 2026-12-10)

The branch holds one local commit, `fcf21b70b` (trunk `58edd494d`): the 50 reviewed calibration cases of `independent_review` (200 labels, each with `reviewer` set to your login by the engine) and the first judge score. It is not pushed because the login is your name in the repository.

- a. Push as the engine wrote it, then land it on trunk through the pipeline. Trade-off: the labels reach trunk and the calibration is shared; your login is in 200 case files.
- b. Hold. Trade-off: the labels and the score stay on the Pi; the main checkout holds the same changes uncommitted, so any move of that checkout must keep them.

The operator's notes give no recommendation. Meanwhile: b (nothing is pushed).

**Answered 2026-12-15 (D100), by the owner in an interactive choice: "Push as they are".** The 51 label files landed on trunk (`238876cc1`, CI 49529173214 green; a privacy check found only the approved reviewer login and signal words). The evals bar now says `independent_review` is "stale: brief_digest changed"; the re-score is owed, best after `v1`.

### Q57. Does `o1c2` replace the accepted record on the lost-runner hand-over, or is the record kept and `o1c2` dropped? (#319, request `o1c`, run `o1c2`)

`o1c2` (4.78 USD) is paused at triage, left unanswered. Its criterion 1 says no read verb (`status`, `attention`, `why`) writes or spends for a thread whose runner was lost: the hand-over to the loop moves to a verb named for it, and CLI-B12 is stated without an exception. The accepted record `a-thread-that-ends-without-a-final-exit-is-handed-to-the-loop` (on trunk since 2026-11-23) decided the other way: option A, the hand-over happens when `status`, `stop` or `attention` first finds the lost runner, once, and its five exceptions to the read-only specs were taken because the task of that time ranked above them; its own option "no read-only verb writes" is listed there with the reason against: a thread nobody resumes never gets its loop. The request carries your decision of 2026-12-02, recorded on #319: the write moves to a verb of its own and the read verbs write nothing. The request is later than the record. An accepted record is never rewritten (the owner's rule), so the run cannot do (a) unless you decide it here.

- a. Follow the request: a new record replaces the accepted one whole (the older one gets a pointer line, not a rewrite), read verbs never write, the hand-over gets a verb of its own. Trade-off: something must then call that verb, because a lost runner is no longer handed to the loop by a monitor's poll of `status`; a lost thread nobody hands over is not analysed until someone does; the monitor's own record that calls `status` read-only becomes true again.
- b. Keep the record and drop `o1c2`. Trade-off: the read verbs keep writing for a lost runner (one ledger row, records, one loop child, which can spend), CLI-B12 keeps its exception, and your decision of 2026-12-02 is not built.

The operator's notes give no recommendation beyond the dates above: the request and your decision of 2026-12-02 are later than the record of 2026-11-23. Meanwhile: b (the run's default; `o1c2` stays paused and holds no slot).

**Answered 2026-12-15 (D106), by the owner in an interactive choice: "READ VERBS NEVER WRITE".** A new record replaces the one of 2026-11-23 (a pointer in the old one) and the hand-over gets its own verb. `o1c2` resumed with that answer and landed `f221c0c9d` with the verb `tempergraph handover`.

### Q58. Is a command prefix that a workflow declares published in reports to other repositories, or withheld there? (#475, run `l3`)

The landing review of `l3` found that a command prefix a workflow DECLARES (type `tool name`, words only, no `/`) is published in the conditions section of a report to any repository, with no `withheld` rule like the one for a finding's path (your choice "Own repo only" for `l2`). The request asked for the prefix and LRF-B22 allows it. A prefix that names something private (a customer, a host) would be published upstream. `declared_tools` also admits every declared prefix as a granted tool name for all `tool name` fields.

- a. Withhold the prefix in a report filed to a repository other than the run's own (the same rule as the path: shown only to the run's own repository, `withheld` elsewhere). Trade-off: a report upstream cannot name the command the finding is about; one more rule and a new record narrowing the one that allows it.
- b. Keep it as built. Trade-off: a workflow author who names a private tool in a command prefix publishes it; nothing in the engine can tell.

The review suggests (a) ("consider withholding it when the repository is not the run's own"); the operator's notes give no recommendation of their own. Meanwhile: b (as landed; nothing is changed until you answer).

**Delegated 2026-12-15 (D113): the owner said "You decide, I review after". The OPERATOR'S decision (D120), open to the owner's correction:** a command prefix that a workflow declares is withheld in reports to other repositories, as thread ids are. Built in the same request as the ids (`f13`, after `f12`).

### Q59. Does one pause become one issue with a row per cause (`l4` criterion 3), or does the accepted one-issue-per-cause rule stand? (#476, run `l4`)

Criterion 3 of `l4` has three cases: a finding per failed id of a check (built), one issue per judgement, and one report per pause with a row per cause. The last two conflict with the accepted rule ISS-B7 and its record: one issue per cause key. At triage the operator answered `g3=b`: the accepted rule stands and the two cases are not built; the review raised them again twice (the fifth and sixth instances filed under #536, the second three minutes after the ruling) and the ruling was restated. What was built from the case: the other cause keys of a pause are named in the `## Run` section of an issue (`filing._other_causes`). The two cases stay open on #476 and in the landing record.

- a. Replace the rule: a new record replaces ISS-B7 whole, one issue per pause with a row per cause, and a follow-up request builds the two cases. Trade-off: a pause with five causes becomes one issue that cannot be closed until all five are fixed; the issue count falls and the causes stop being tracked one by one; every open issue keyed by cause would need a migration.
- b. Keep the rule (taken for now). Trade-off: a pause with several causes still files one issue per cause, up to the per-repository cap; the pause is not read in one place except through the new `## Run` line.

The operator's notes give no recommendation beyond "kept for now". Meanwhile: b.

**Answered 2026-12-15 (D109), by the owner in an interactive choice: "FILE LESS, HOLD THE REST"** (together with the loop ids and noise). Only a cause seen in more than one run or with a remedy rule is filed; never operator answers or generic buckets; the rest stays local; the one-issue-per-cause record stays. The noise issues were closed with a pointer, this once (nine, ledger row). Built as `f12`.

### Q60. May a lasting ruling stand in for an adjustment of the task? (D42 point 3, #402, #536, request `h2e`)

D42 point 3 says no decision at a pause is given to later gates: a criterion is changed only by an adjustment of the TASK, from outside the run, by a person or an orchestrating agent after verifying that the run's reason is true. The accepted record `feedback-can-be-a-lasting-ruling` (`resume --ruling`, `--ruling-for`, `--revoke-ruling`) does exactly that as direction: feedback given at a pause is shown to every later attempt and judge of the run, so none of them raises again what the ruling covered. Since 2026-12-13 the operator gives every decision that narrows scope or rules a finding out as a ruling; the first use, on `l5` (criteria 3 and 4 deferred by your answer to Q50), held through the final gate, where the one-time feedback of 2026-12-08 to 2026-12-12 had not (D68). The request `h2e` (a repeat block pauses once; a judge can say a criterion cannot be met; nothing inside a run changes a criterion) leaves rulings as built. The narrow rewrite of `u1` (a ruling or an answer that narrows scope reaches every later gate) waits on this answer.

- a. Yes: a lasting ruling given by a person or an agent outside the run may stand in for an adjustment of the task for a criterion that is deferred or ruled out; it is recorded with who gave it, through what and why, and the run's own steps and judges still never change a criterion. Trade-off: the written task and the criteria the run is graded on can differ for the life of the thread; a ruling that outlives the reason for it hides an unmet criterion unless the stop document names it.
- b. No: a narrowed scope is always an adjustment of the task (D42, D43); a ruling stays direction for how to build and what to read, and a deferred criterion is removed from the task before the run starts. Trade-off: every deferral is a new request file and a new thread; the runs that stopped under #536 would be avoided only by writing the narrower task first.

The operator's notes give no recommendation; the operator's own rule (D68) follows (a) in the meantime and marks every such ruling as the operator's, open to your correction. Meanwhile: a, as the operator's practice only; `h2e` is built without touching rulings.

**Answered 2026-12-15 (D107), by the owner in an interactive choice: "NO".** A ruling may clarify, never narrow; leaving out or changing a criterion always goes through a continued thread. A rule for the operator from now on; a small engine and skill request (`h3`, live) states or refuses it.

### Q61. Is the test-collection command declared for this repository, so that the traceability matrix of `q6b` stops being dormant?

`q6b` (landed, trunk `5ad3b3499`) builds a matrix of criterion, behaviour, collected unskipped test and entry, and three checks (`ts-phs-proof`, `ts-code-proof`, `ts-traced`) that read it. It collects tests through a `collect_commands` list in the repository's `tempergraph.commands.json`; with none declared the checks read test ids as before. This repository declares none, so the matrix is dormant here. If declared as `python -m pytest --collect-only -q`, the command matches the declared long command `python -m pytest`, so it waits for the machine's turn; it collects about 6,500 engine tests; the duration is not measured (estimated at tens of seconds) and it is paid once per check: the phase item, the code gate and the outcome gate. A failing collection falls back silently to the weak id reading with the reason in the evidence only (a follow-up issue is owed).

- a. Declare it (to be measured on the first run that uses it). Trade-off: a collect-only per gate that waits for the machine's turn, which the slots already contend for (D73); the matrix then works on this repository's own runs.
- b. Leave it undeclared. Trade-off: the feature stays dormant here and its check on a comment id or an uncollected file does not run.

The operator's notes give no recommendation. Meanwhile: b.

### Q62. Are the task ids of other threads that a cross-run report names published in reports to other repositories, or withheld there? (#579, batch C, D83)

The landing of #579 (batch C) widened one gate on purpose and the landing review asks that the owner judge it. A cross-run finding names the runs and sessions it rests on; the runs are the folder names of OTHER threads of the same workflow, that is their task ids (word-shaped, up to 64 characters, at most 20 a report). Before, a report published only the finding's own thread id. `issue_context.finding_names` now admits the runs and sessions a finding names, and a credential-shaped or spaced value is still refused by the type. The change is on trunk and so in what #586 merges to `main`. It is the same class as the thread id a report already published, but wider, and your decision of 2026-12-10 for `l2` ("Own repo only", D65) withholds a finding's path and a declared criterion text in a report to any other repository.

- a. Keep as built: other threads' task ids are published in a cross-run report to any repository that receives reports. Trade-off: a task id is a name the operator chose for a piece of work; a reader of another repository sees up to 20 of them in a report.
- b. Withhold there: in a report to a repository other than the run's own, the runs and sessions read `withheld` (with a count), as D65 does for paths; the own repository shows them. Trade-off: a cross-run finding in another repository loses the names of the runs that corroborate it; a small request builds it on the `l2` rule.

The operator's notes give no recommendation ("withhold there?"). Meanwhile: a (as built on trunk).

**Answered 2026-12-15 (D108), by the owner in an interactive choice: "WITHHOLD ON OTHER REPOSITORIES"** (the loop ids, including this question). Thread and task ids, and the machine id as a digest, are not written in reports to a repository other than the workflow's own. Built as `f13`; the thread id in #528 was blanked by hand (ledger row).

### Q63. Is a closed remedy rule added so that the cost and rare-arm caution is published in an issue body? (#579, batch C, LRR-B1)

#579 added findings for a cost rule and for a rare route arm, each with a remedy sentence that carries a caution ("measure a cheaper model", "the share may be right", "do not remove the arm"). Trunk's rule LRR-B1 decides what an issue's remedy line may be: a rule's words from a closed table, or "not determined from the recorded facts", never the cause's own sentence. The landing fitted the PR's tests to that rule, so the caution stays on the finding's own `remedy` (local) and the issue says "not determined from the recorded facts" (specs LCR-B5 and RAS-B4 say so). The landing decided this as the orchestrator's; the owner has not.

- a. Add a rule to the closed `remedy_rules` table for the cost and the rare-arm cause, with the caution as its words. Trade-off: a person who reads the issue sees the caution that a share alone is no reason to remove an arm or a judge; the closed table grows by rules whose words are part of what the engine publishes.
- b. Keep it as landed. Trade-off: the issue states no remedy for these two causes; a reader may take the share as a reason to remove an arm or a judge; the caution is only in the local finding.

The operator's notes give no recommendation. Meanwhile: b (as landed).

**Delegated 2026-12-15 (D113): "You decide, I review after". The OPERATOR'S decision (D119), open to the owner's correction:** add fixed remedy rules for the cost and rare-arm findings, so the caution is published in closed wording (option a).

### Q64. Does the ratchet on oversized steps stay at 6, or are blockers demoted or split so that it goes back to 3? (#583, #584, batch B)

`tests/test_gate_criteria.py` holds a ratchet: no more oversized steps (over 8 blockers) than at the base commit, `OVERSIZED_CEILING`. After batch B it finds six, not three: setup, triage, discovery, plan, expand and code. The new blockers of #583 (setup: `ts-set-scope`, `ts-set-later`) and #584 (plan: `ts-plan-pins`, `ts-plan-budget`, `ts-plan-arch`; expand: `ts-exp-pins`) push setup, plan and expand over. The landing raised the ceiling from 3 to 6 to keep CI green and demoted no author's severity; the stamp baseline shows three new `oversized-step` rows.

- a. Keep 6. Trade-off: the ratchet no longer reports the growth of the three steps that were under it; the six steps are named and counted, and a seventh fails.
- b. Demote or split the blockers of setup, plan and expand (a request), then lower the ceiling. Trade-off: it changes what the authors of #583 and #584 meant to block on, or splits a step; the ceiling is 3 again and protects against growth.

The operator's notes give no recommendation. Meanwhile: a.

**Delegated 2026-12-15 (D113): "You decide, I review after". The OPERATOR'S decision (D118), open to the owner's correction:** bring the limit back toward 3 by moving the judge blockers that a program can decide into checks (`v1` is the first), never by demoting a blocker's severity; the ratchet stays at 6 until then.

### Q65. Does PRP-B20 widen to first-pass yield for a judged unit, and does the default target of a trial move? (#589, request `n2`)

PRP-B20 refuses a trial before spend when its target is a judge grade (`gate_pass`, `criterion_met`, `outcome_met`) and the judge is not graded `reliable`. #589 asks that `first_pass_yield(unit)` of a unit whose gate has a judge be refused as well, because its first verdict is the judge's whenever the check passes (the reason of the record `paired-trial-on-a-fixed-case-set`). On trunk the code does what PRP-B20 says: it names three targets and leaves that one out, so this is a change to a stated rule, not a fix. It has a visible effect: `first_pass_yield(<unit>)` is the default target of a step-side trial (`improve/trials.py` near line 336), so every default trial of a judged unit would be refused until its judge is reliable and accepted, and two existing tests (`test_a_trial_decides_on_paired_cases`, `test_in_sample_case_is_reported_apart` in `tests/test_proposals.py`) run exactly that trial and would need a target or an accepted judge.

- a. Widen PRP-B20 to `first_pass_yield` of a unit with a judge and move the default target of a step-side trial to one that stays open (`run_cost` is the one PRP-B20 leaves open), by a request. Trade-off: no default trial spends on a target the judge decides; every default trial of a judged unit changes target, and the two tests change.
- b. Keep PRP-B20 as written. Trade-off: a default trial on a judged unit starts and spends with no accepted judge.

The operator's notes give no recommendation. Meanwhile: b. `n2` is HELD; its draft holds only the undisputed part (a refusal that names `run_cost` as a target that stays open, and a trial on `first_pass_yield` of a unit whose gate has no judge keeps the target), too thin to run alone.

**Answered 2026-12-15 (D104), by the owner in an interactive choice: first-pass yield on a judged gate WAITS for an accepted judge, and the default trial target moves to one that needs no judge** (option a). Built as `t1b` (landed `ab196a2f4`). The notes do not say what became of the held draft `n2`.

### Q66. Is the accepted record on environmental failures superseded, so that failing test ids are compared with the base? (#591, request `n4`)

The accepted record `a-failing-command-the-change-did-not-cause-is-environmental` chose the same exit code at the base (its option A) and rejected comparing failing lines (option D: a parser per tool, and the run record keeps only 40 lines); it states as a consequence that a new failure behind an old one with the same exit code escalates, and `ts-code-base` repeats it. #591 asks for more: compare the failing test ids at the gate with those at the base, and make the same exit code not enough when the ids cannot be read. The part nobody disputes landed as `n4` (a command whose runner never started is "verified nothing"). The main part changes a decided rule and needs a superseding record (the old one gets a pointer line, never an edit). Its engine need, a command run at the base with named files laid over it, landed as `n5`.

- a. Supersede: a new record states that the gate compares the failing test ids with the base's where it can read them, and the once-per-run answer covers only base failures; a request builds it on `n5`. Trade-off: a new failure behind an old one is found; a parser per test tool, and the 40-line limit of the run record, come back as costs.
- b. Keep the record. Trade-off: the same exit code stays enough, so a new failure behind an old one with the same exit code is read as environmental.

The operator's notes give no recommendation. Meanwhile: b; #591 stays open and assigned.

**Answered 2026-12-15 (D101), by the owner in an interactive choice: "Supersede: compare failures".** A new record supersedes `a-failing-command-the-change-did-not-cause-is-environmental` (a pointer in the old one), failing tests are compared with the base, the exit-code rule is the fallback where the repository declares no reading. Built as `p5` (finished, landing review in progress).

### Q67. Does a case that a grader patch made unscorable count as a loss, bar "shown better", or only get listed? (#590, request `n3c`, PRP-B19)

A grader trial compares the cases that both arms score. A patch that rewords a criterion whose label a reviewed case holds makes that case `labels_stale`; one that renames a criterion id makes it `invalid`; the case is not scored for the patched arm and so leaves the pairs unseen. `n3c` fixes the pair set by arm A and lists these cases (count, case ids, the JCL-B12 reason) in the trial record and the output. PRP-B19 (the decision counts out-of-sample non-tied pairs; `too_few_pairs` under 8) is an accepted rule and `n3c` does not change it.

- a. Listed, not counted (taken for now, as the request states). Trade-off: a patch can make hard cases unscorable and still be `shown_better` on the rest; a reader sees the list and decides.
- b. Count each such case as a loss of the patch in PRP-B19. Trade-off: a patch that rewords a criterion needs its cases relabelled first or it loses them; the rule changes an accepted behaviour.
- c. Bar `shown_better` when any case was made unscorable. Trade-off: the strictest; a harmless rewording blocks the decision.

The operator answered the run's own question at its pause (U1 = a, G4 = a: listed, not counted) and leaves the rule to you. Meanwhile: a.

**Answered 2026-12-15 (D102), by the owner in an interactive choice: a case a patch made unscorable BARS "shown better"** (option c): the trial says "not comparable" until a person relabels. Built as `t1b` (landed `ab196a2f4`).

### Q68. Does "verified nothing" pause at once instead of two retries? (#591, `n4`)

Since `n4`, a code-gate command whose runner never started (an interpreter that names a module it cannot find, with no test count, and the same exit at the base) reads "verified nothing": a plain failure of the check, so the code step is sent back twice (retry budget 2) and then the gate pauses; it never passes by itself. A retry cannot install the module, so the two retries are spent for nothing, with a possible effort escalation; the spec is silent on what happens when the retries run out.

- a. Pause at once as an environment fault. Trade-off: no retries are spent; a false "verified nothing" (a count-less runner whose test prints a line that starts `pythonN: No module named`; rare) also pauses at once.
- b. Keep as built: retry twice, then pause. Trade-off: two useless retries per such incident, and the cost of the step sessions they start.

The operator's notes give no recommendation. Meanwhile: b.

**Delegated 2026-12-15 (D113): "You decide, I review after". The OPERATOR'S decision (D115), open to the owner's correction:** "verified nothing" pauses at once when the runner did not start (a retry cannot install it); it still retries when the runner started and ran no test (a step can fix a selector). Built as `p6`.

### Q69. Is a collection error that fails the same at the base "verified nothing" or environmental? (#582, `n4` landing review)

Since #582 the package's reading of a run that ran no test includes a pattern for "error during collection": a test collection that fails the same at the base reads "verified nothing" (sent back, never environmental). The accepted record `a-failing-command-the-change-did-not-cause-is-environmental` says the same exit code at the base is environmental. The two differ for a collection error, for example an import error in a conftest. `n4` did not change it; the record was not edited.

- a. Keep the reading of #582 (the collection error is "verified nothing"). Trade-off: the code step is sent back for a fault it cannot fix; the gate pauses after the retries.
- b. Restore the record's wording: the same exit code at the base is environmental, a collection error included (the pattern is removed from the reading, or a superseding record states the exception). Trade-off: a command that ran no test at all passes as environmental when it fails the same at the base.

The operator's notes give no recommendation. Meanwhile: a (as built).

**Delegated 2026-12-15 (D113): "You decide, I review after". The OPERATOR'S decision (D116), open to the owner's correction:** a collection error that fails the same at the base stays "verified nothing" (nothing was verified, so nothing may pass); the record that supersedes the environmental rule (Q66) states it.

### Q70. May a command run at the base get an environment other than the engine's own, the base checkout first? (CHK-B18's open question, request `n5b`)

A command a check runs at the base (with or without files laid over it, `n5`) gets the engine's own environment less credential names, on purpose (CRE-B1, CHK-B12). With `PYTHONPATH` at the workspace, or an editable install of the project, a command at the base imports the live workspace's source and writes `__pycache__` into it; measured at the `n5` landing, also with `python_path=["."]`. CHK-B18 holds the question open ("should a run at the base put the checkout ahead of an installed copy; until answered: no"). `n5b` is written so that it is met without changing the environment: it states the limit and detects the exposure, and a call that was exposed is reported as not valid as a base run.

- a. Yes: a command run at the base gets an environment in which the base checkout comes first and no variable points at the workspace. Trade-off: every base run changes, against CRE-B1's decision that a command gets the engine's own environment; a package could no longer rely on an installed copy in a base run.
- b. No (taken for now): the environment stays the engine's own; the package passes `python_path` for its source folders and the exposure is stated and detected. Trade-off: on a repository with an editable install a base run can still import the live source; its result reads "may have used the changed source" and counts as not verified.

The operator's notes give no recommendation. Meanwhile: b.

**Answered 2026-12-15 (D111), by the owner in an interactive choice: "YES for base runs only".** A command at the base gets the base checkout's declared source folders first and the known path variables into the live workspace removed; a new behaviour and a new decision record; ordinary commands unchanged. Built as `c2` (landed `cfa3766d8`).

### Q71. Does a proving test that passes at the base fail the gate when the source folders are unknown, or read "not verified"? (#592, request `n6`)

`n6` (landed) runs each proving test file at the base with only the change's test files laid over it; a proving test that passes there sends the run back, because it proves nothing about the change. Where the repository declares no `python_path`, the base run may have imported the changed source (Q70), so a pass cannot be trusted. `n6` reads such a pass as "not verified", with the evidence, and never fails the gate for it; only an exit 0 with a declared `python_path` fails it. On THIS repository nothing is declared (`python_path`, `test_file_commands`, `test_helpers`), so the check is active, costs a base run for each proving file whose plan row names a command, and cannot enforce. Declaring them is the request `n6b` (to be written); the traceability matrix has the same kind of declaration open (Q61).

- a. Fail the gate when the source folders are unknown. Trade-off: the check enforces at once on this repository; a proving test that is sound but imports through an editable install is sent back falsely.
- b. "Not verified" (as built). Trade-off: no false block; the check enforces only where a repository declares its source folders, and until `n6b` it does not enforce here.

The operator's notes give no recommendation. Meanwhile: b.

**Delegated 2026-12-15 (D113): "You decide, I review after". The OPERATOR'S decision (D117), open to the owner's correction:** a proving test that passes at the base while the source folders are unknown stays "not verified" (option b); with Q70 (D111) and `n6c` the declared folders make it decidable on this repository.

### Q72. Does a proving test that fails at collection at the base because it imports a module the change adds count as proof, or read "not verified"? (#592, request `n6b`)

A proving test file is run at the base with only the change's test files laid over it. A file that imports a module the change adds fails there at collection: it ran no test. PTB-B4's second scenario (unreleased, from `n6`) says such a run still counts as proof. A fixture error may also not count as "ran and failed" (the package's `RAN_SOME` counts only passed and failed tests, a doubt the operator noted).

- a. Proof (as PTB-B4's second scenario says). Trade-off: a feature that adds a module is not sent back for a test that only imports it; a vacuous test that only imports the new module counts as proof, the case #592 is about.
- b. "Not verified": an import or collection error at the base is never proof. Trade-off: nothing is lost at the gate (only an exit 0 at the base fails it); a test that imports a new module proves nothing and the code judge may read the base proof as a shortfall (D127).

The request `n6b` first kept it as proof and asked the run to tell it from an undeclared helper or stop and ask. The operator decided b at the run's pause (D121, open to the owner's correction).

**Answered 2026-12-15 (D103), by the owner in an interactive choice: "KEEP"**: an import or collection error at the base is "not verified". It confirms the operator's decision. Built in `n6b` (landed in `open-next`, `9171c9b42`).

### Q73. Do the plan's trace and proof-table checks demand rows for a criterion that the thread's adjustment leaves out? (#402, `h2pb` landing review)

`ts-plan-trace` fails "acceptance criterion n is named by no requirement" and `ts-exp-tests` fails a proof table with no row `AC n`, for every criterion, also one that the start record of a continued thread leaves out. A left-out criterion is not built, so a plan cannot name it.

- a. Skip a criterion the adjustment leaves out (it is held against no criterion). Trade-off: the plan checks no longer force a row for it; the listing of left-out criteria in the hand-off and the pull request text carries it.
- b. Keep demanding rows. Trade-off: a continued thread must invent a row for what it does not build, or the plan gate fails.

**Delegated 2026-12-15 (D113): the owner said "You decide, I review after". The OPERATOR'S decision (D114), open to the owner's correction:** a. Built as `p6` (after the landing of `p5`, same package files).

### Q74. Is a new gate capability a minor version (0.13.0), rather than a patch note of kind "behaviour"? (`e2a`, E0.12.1-5)

`e2a` adds readers to a gate: a new declaration `Readers(...)` on a gate and a block "Reader results" in the judge's prompt. The landing review found the change note's kind "added" needs a minor version, so the note was set to kind "behaviour" at landing and the capability is in the open 0.12.1 (E0.12.1-5, ledger row of 2026-12-15). Limits that go with it: 20 readers per gate by default (50 at most), run one after another, re-read on every retry, reports cut at 4,000 characters with no total bound (82,700 characters at 20); nothing stops a "met" when every reader failed (the judge is told). Gates without readers are byte-identical.

- a. Release it as a minor version (0.13.0 and a matching temperspec version). Trade-off: the version says that a gate gained a capability and the open 0.12.1 would be renamed before the release (D110).
- b. Keep it in 0.12.1 as a patch note of kind "behaviour". Trade-off: no rename; the version line understates a new declaration for workflow authors.

The operator's notes give no recommendation. Meanwhile: b (as landed). The release of 0.12.1 and 0.9.1 waits for `k2` (D110), so the answer is needed before it.

**Decided 2026-12-18 by the operator (D152), open to the owner's correction: a.** The content goes on trunk as engine 0.13.0 and temperspec 0.10.0 at the release preparation (added capabilities are on trunk: `readers` of `e2a`, the back target and `cannot_be_met` of `g7`, `improve held` of `f12`, the 30-unit blueprint of `g9`), to confirm with the owner; the merge of #586 is the owner's.

Update of 2026-12-19 by the operator (D175), not an answer of the owner: the release went out as engine 0.12.1 and temperspec 0.9.1, not renamed to 0.13.0 and 0.10.0, because renumbering ids, version pins and the declared minimum engine safely did not fit the owner's deadline; the minor-version question moves to the next release, and the next versions 0.13.0 and 0.10.0 were opened on trunk on 2026-12-22 (D182).

### Q75. May a model step's gate hold no judge when a check verifies every criterion? (`v1b`, the engine's judge rule)

The engine refuses a model step's gate with no judge (`validate.py` judge-missing; the rule is OVR-B6, WFM-B8, the opening of `judge-and-verdict.spec.md` and assumption B2 of an accepted record). `v1b` wanted the review blockers decided by a check, which left the reader's gate with no honest judged criterion. The operator first decided to land an engine request `g8` (a model step's gate may hold no judge when its check verifies every criterion) before `v1b` went on (D140), then asked the owner and corrected its own earlier statement that no spec states the rule.

The owner was asked with three options; the notes record the question and the answer, not the lettered options.

**Answered 2026-12-17 (D139), by the owner in an interactive choice: "No: keep the judge, add a real criterion"**: the rule stands. Built in `v1b` (landed `3ed735a3b`): the reader keeps its judge with one new honest criterion, `ts-rev-examined` (the review examined each acceptance criterion), which is unscored until a person labels cases; a script unit decides blockers, step and statement. `g8` was not started.

### Q76. Does the engine's blueprint limit of 20 units stay, or is it raised? (`v1b`, SCF-B9)

The two-unit design of `v1b` makes the workflow 21 units. The blueprint takes 1 to 20 (SCF-B9, `MAX_UNITS` in `author/blueprint.py`); three tests compare the blueprint with the built workflow and fail, and the run did not weaken them. No record or stated reason for 20 was found.

The owner was asked with three options; the notes record the question and the answer, not the lettered options.

**Answered 2026-12-17 (D141), by the owner in an interactive choice: "Raise the engine's limit"**. Built as `g9` (landed `168881cac`): up to 30 units. The spec does not say why 30 (small follow-up).

### Q77. Should a workflow that is not loaded exit 2 instead of 1? (`e3`, CLI-B1 and the exit table)

CLI-B1 says a not-loaded workflow exits 1 by a stated spec rule; the exit table says 2 for refused-before-spend. The request `e3` was written to change messages and records only, so the operator edited its criterion 5: the exit code stays 1.

- a. Leave it as CLI-B1 says (exit 1). Trade-off: the table and the rule differ in one place.
- b. Change it to 2. Trade-off: a changed exit code is a behaviour change for scripts that read it.

**Decided by the operator (D147, D152), open to the owner's correction: a.** `e3` landed (`23132c95a`) with no exit code changed.

### Q78. How is usage summed across a resume for an executor that reports cumulative figures? (`ag1b`, SSN-B6)

`agy` reports usage that is CUMULATIVE on a resumed conversation. No behaviour states how a resume's usage is counted (SSN-B6 lists fields only).

- a. Report as the tool gives it and mark it cumulative; no subtraction in the parser; decide the summing in the slice that connects the executor to session records. Trade-off: the double count is possible until that slice.
- b. Subtract in the parser. Trade-off: the parser needs the previous figure.

**Decided by the operator (D151, D152), open to the owner's correction: a**, per slice (G4 and U2 of `ag1b`).

### Q79. Is the improvement autonomy of temperspec set to `propose` or `trial`? (loop closure analysis, D180)

The loop proposes nothing today: the proposing code is built (`improve/autonomy.py`) but returns at once unless autonomy is `propose` or `trial` and the improvement mode is `stable`. Here autonomy is the default `file` (a package test pins it). At `propose` or `trial` the loop pushes a branch and opens draft pull requests from this account without a person asking each time (PRP-B8, PRP-B23, SIL-B57 notices); a machine setting can only lower the level. The operator did not decide it: it is prepared for the owner (D180).

- a. `propose`: the loop proposes, a person starts every trial. Trade-off: no automatic trial spend; the loop still opens pull requests.
- b. `trial`: the loop proposes and runs trials by itself within the caps (Q81). Trade-off: spend without a person asking, and it needs Q80, Q81, Q82 and Q84 answered first.
- c. Stay at `file`. Trade-off: no proposal by the loop; a person starts `improve propose` and `improve trial`.

The operator's notes give no recommendation (recommendation: none recorded). Meanwhile: c (as it is). The first demonstration can run with a person-started proposal.

Update of 2026-12-23, night: the owner said the loop should propose in every mode (D221) and may try a proposal on real runs (D222). `pa1` builds the first and flags the default autonomy `propose` for correction (Q96); the notes do not say the owner has chosen between a, b and c above.

### Q80. Is temperspec made `stable`, or is PRP-B23 amended so that the loop may propose in dev mode? (loop closure analysis, D180)

PRP-B23 says: propose nothing in dev mode or at `record`. The package runs in mode `dev` (`contracts.py` defaults to it; no file of the package sets it). Mode `stable` has side effects (inference from SIL-B10, `definition.py` and `promotion-check.spec.md`): the friction lens narrows to named signals, so findings fall; the audit asks for a run cost cap; `docs_check` turns warnings into errors; the stage becomes `local-stable`.

- a. Switch the whole workflow to `stable`. Trade-off: the side effects above for every run.
- b. Amend PRP-B23 so that the loop may propose in dev mode (a spec change, the owner's). Trade-off: a rule written to keep dev mode quiet is loosened.
- c. Keep both; a person starts proposals. Trade-off: the loop does not close by itself.

The operator's notes give no recommendation (recommendation: none recorded). Meanwhile: c.

Update of 2026-12-23, night: the owner said "we should have proposal not only in stable mode but always" (D221). The operator reads this as option b (the loop may propose in dev mode) and `pa1` is built on it; the notes do not say the owner marked Q80 answered. Meanwhile: b as built in `pa1`, until it lands.

### Q81. What are the trial, monthly and daily caps for improvement spend, and the cap of a step trial? (loop closure analysis, D180; `tm2` landing review, D183)

The defaults are 200 USD per trial, 500 USD per month and 50 USD per day (the daily cap in stable mode only), with 5 USD of room needed (`autonomy.min_room_usd`); all are `default_no_data` parameters. A whole-run trial costs about 19 to 37 USD a run, about 520 USD for 14 cases, above the per-trial cap, so the cap prevents a verdict. The `tm2` landing review estimates one reading-step trial at about 60 USD plus about 60 for the A/A run (assumed 0.2 to 0.8 USD per step trial, not measured) and names a step-trial cap of about 100 USD and an A/A cap as things a person provides. The owner's rule of 2026-12-13 says caps are not a reason to cut verification (quality over cost).

- a. Keep the defaults (200, 500, 50 USD) and add a step-trial cap of about 100 USD and an A/A cap. Trade-off: whole-run trials stay out of reach; step trials fit.
- b. Raise the caps to what a whole-run trial needs. Trade-off: about 520 USD for one trial of 14 cases.
- c. Another set of numbers by the owner.

The operator's notes give no recommendation (recommendation: none recorded). Meanwhile: no trial runs.

### Q82. Do labels that a person confirmed in bulk count as gold for accepting a judge? (loop closure analysis, D180)

The 200 labels of `independent_review` (50 cases times 4 criteria) were recorded as proposals and bulk-confirmed (D41). No judge is accepted; `evals bar temperspec` shows 11 gates `unscored` and `independent_review` `stale`. Judge acceptance needs catch and clean rates on labelled gold with lower bounds (the decision record `judges-accepted-on-labelled-error-rates`).

- a. Yes: the bulk confirmation is gold. Trade-off: a judge could be accepted on labels no one read one by one.
- b. No: a sample or all must be read case by case first. Trade-off: no judge-graded trial target until then.

The operator's notes give no recommendation (recommendation: none recorded). Meanwhile: b (no judge is accepted).

Update of 2026-12-23, night: the owner decided "1. Allow, person is optional in case we have real runs" for judge evidence (D217). The notes do not say that bulk-confirmed labels now count as gold; `ev1` designs how evidence counts by kind, and the labelling step for the owner is dropped.

### Q83. May the loop itself open a pull request for a step-level win whose outcome effect is unknown? (`tm2` landing review, D183)

A step-level trial can say "better at the step, outcome effect unknown". The owner's question is whether the loop may open a pull request for such a win by itself.

- a. No: the loop opens no pull request for a step win with outcome `unknown`; a person may. Trade-off: a person is the step between a step win and a change.
- b. Yes, as a draft. Trade-off: a proxy win can reach a pull request without a person.

**Decided 2026-12-22 by the operator (D183), open to the owner's correction: a.** Written into the request `tm3`.

### Q84. Who provides at least twelve reviewed step cases for the reading step? (`tm2` landing review, D183)

A first step-level demonstration on the reading-step problem (#647) needs at least 12 reviewed discriminating step cases; with 12 cases the power is 63 percent for 0.5 to 0.75 on alike cases, about 29 percent on a realistic mix and 13 percent for 0.5 to 0.6 (D183). The review of a case is a person's act (the request `tc1` builds `evals draft --step` and `evals add --step`, and a review by a person only; the operator and the agents do not confirm cases or write gold labels). The operator's decision in `tc1`: existing case sets are not repaired by the run (D185).

- a. The owner reviews the cases (the operator prepares proposals). Trade-off: the owner's time.
- b. Fewer cases and an honest lower power. Trade-off: a verdict is unlikely.

The operator's notes give no recommendation (recommendation: none recorded). Meanwhile: no step trial runs.

### Q85. Does the owner approve the PyPI publish of engine 0.12.1? (release of 2026-12-19, D177)

The tag `tempergraph--v0.12.1` exists on `main` `2c5ba04e3`; the publish run waits for the owner's approval in the `pypi` environment; PyPI shows 0.12.0 (checked 2026-12-22). The approval is the owner's act.

The operator's notes give no recommendation (recommendation: none recorded). Meanwhile: the publish run waits.

Still open on 2026-12-23 (no change; a dated note, not a new number): the notes of the pass record no approval; the publish run for 0.12.1 still waits and PyPI shows 0.12.0 as last checked on 2026-12-22.

Update of 2026-12-25: engine 0.13.0 and temperspec 0.10.0 were released on 2026-12-24 (you merged #673 at 16:38 UTC, D275). The notes record your plan: ignore the old waiting approvals and approve the PyPI job of 0.13.0 after the merge; they do not say whether the old 0.12.1 approval was dropped, whether the 0.13.0 job was approved, or what PyPI shows. This update marks no answer; the approval stays yours.

### Q86. Is the new proposed record about short commands kept, when it replaces an accepted record? (`hand/short-turns`, landed `ad8b92279`, D209)

The accepted record `the-turn-goes-to-the-longest-waiter-and-a-wait-ends-when-it-stalls` says a declared prefix makes a command long. The landing of 2026-12-23 added a NEW proposed record `a-short-command-takes-a-slot-and-not-the-machines-turn` that replaces it: a command naming test files that the thread's records show short (or, with no record, at most 40 existing test files) takes one of two slots (`run.command_turn_short_slots`) and not the machine's turn; a command of a prefix plus options only is the whole suite and always long; the reuse key is retaken after a wait. The accepted record gained one pointer line only (its body is untouched, as the owner's rule requires). The new record holds a keep and a change list. Two existing assertions changed (the rule itself). Measured before it: 139 of 178 turns ran under 10 minutes and waited 45.5 hours for 0.8 hours of running. Not shown live at the landing; the first live evidence is `s3c` on 2026-12-23 (D212).

- a. Keep the new record: the slot rule stands. Trade-off: two short commands run beside a suite; see Q94.
- b. Reject it: the slot part is reverted and the key fix (the key retaken after a wait) stays. Trade-off: short commands wait behind long ones again.
- c. Change the record's rules (the owner names how). Trade-off: another landing.

The operator's notes give: "OPERATOR'S DECISION: land it as proposed-and-built, flagged for the owner; if rejected, the slot part is reverted and the key fix stays." Meanwhile: a (as landed).

### Q87. Is the new record that replaces the proposed step-trial record kept? (`tm3` landing, D183)

The run of `tm3` wrote a NEW record that replaces the one that was `proposed` (the notes do not give its file name): three pointer paragraphs in the new record; the two accepted records got a pointer only. Also open from the landing: the attempts guard (STT-B28) can still move on one trial at small n, and every new parameter default is a guess. The step-trial build itself is shelved (D200), so the specs stay as specification only (note E0.13.0-2 and E0.13.0-3).

- a. Keep the new record as proposed until a first build needs it. Trade-off: a record that nothing uses stays proposed.
- b. The owner reviews and accepts or rejects it now. Trade-off: the owner's time for code that is shelved.

The operator's notes give no recommendation (recommendation: none recorded). Meanwhile: a.

### Q88. Is `run.outside_results` switched on, and are its stated limits accepted? (`s3`, `s3b`, `s3c`, landed `fd2a396c7`, D212, D213)

The switch is OFF by default. The landing states its limits: a writer with the same OS user OUTSIDE the workspace (test code the gate runs on the machine, or a shell a step is allowed) can alter the kept layout, and, with the feature off, on trunk before this landing, can forge the reuse store (probe P24) or plant a git object; the feature adds no new reach beyond that. The source's environment is not a closed list. The reviewer did not probe the engine process's environment, the object store, a planted compiled cache (the last is in criterion 2 of `s3c`) or other interpreters. The wider class, code a gate runs on the machine writing the state root, needs the decision on isolation of machine-run commands. Turning the feature on stays the owner's (D213); `s4` adds a program that asks the repository's CI (a throwaway ref on the public repository, said plainly in its documents).

- a. Keep it off. Trade-off: no suite result from CI; suites run on the machine.
- b. Switch it on for a workflow whose steps' test code is trusted. Trade-off: the stated limits hold; only as far as the code is trusted.
- c. Decide the isolation of machine-run commands first (state root out of a step's reach, or the layout verified before each start), then switch on. Trade-off: a design and a request first.

The operator's notes give: "OWNER: (1) do not switch the feature on for a workflow whose steps' test code is untrusted until the state root is out of a step's reach or the layout is verified before each start; (2) the wider class (code a gate runs on the machine can write the state root) needs a decision: isolation of machine-run commands." Meanwhile: a (it stays off).

**Answered 2026-12-23 by the owner (D222), in the notes' words: "I'm fine use ci runs".** The operator put `run.outside_results=true` into its start script for new runs (not for `le1` and `jm1`, whose bases lack the program). The notes do not say that the owner chose between the options above one by one or saw each limit; the owner's point (2), the wider class (code a gate runs on the machine can write the state root), is not answered. The first real push of a throwaway ref by the program has not happened; it is left to the first run with the switch on.

Update of 2026-12-24, early morning: the use of CI results is shown on real runs: `pa1`'s engine suite answered in 1,538 s from CI (all six shards) and `rv1`'s twice; three CI runs of the program succeeded; the push path, proven only by stand-ins at the landing of `s4`, works; `s5` (landed `8f35f0d34`) adds the temperspec package suite as an answer from CI. This overtakes the sentence above that the first real push has not happened. The answer of D222 stands; the owner's point (2) (the wider class: code a gate runs on the machine can write the state root) is still not answered.

### Q89. Does `jm1` get the repository's fixture script, or is the script declared an allowed command? (`jm1` pause, D207, D208)

`jm1` was denied the repository's own fixture script (`plugins/tempergraph-monitor/tests/fixtures/make_fixtures.py`; the operator read it: it writes only to a temporary folder and its fixtures folder). The operator's `--allow-command` for it was REFUSED by the engine (`widening_by_agent`: only a person may widen a step's tools; RST-B28 to RST-B30, PRV-B21 and PRV-B22) and was neither worked around nor run by hand. The run retried without the grant: the step edits the fixture files directly until the comparing test passes and names them for regeneration at the landing review; if editing cannot close the difference the run waits for the owner's grant.

- a. The owner grants `jm1` the script for this run (a person's `--allow-command`). Trade-off: one run, one script.
- b. The script is declared an allowed command of the repository (`tempergraph.commands.json`), so a run that changes a document's form can regenerate the fixtures without a pause. Trade-off: every run may start it.
- c. Neither: the fixtures are regenerated at the landing review. Trade-off: a landing step by hand.

The operator's notes give no recommendation (recommendation: none recorded); the operator's decision is the retry without the grant. Meanwhile: c.

### Q90. May an agent's post-pass defect records file loop issues? (`le1`, D198, D201)

`le1` records a defect found after a run passed against the run (one verb or a file import) and the loop reads it as a finding, counted per run and per criterion. An agent's records are counted apart and, by default, not filed as issues. The first records would be the 393 catalogued landing findings (agent-marked, imported after `le1` lands) and each new landing finding (D201 (d): weakened assertions, code defects and security holes are recorded through `le1` and counted per criterion).

- a. Keep the default: agent records are counted and never filed. Trade-off: the loop sees counts, a person decides issues.
- b. Let agent records file issues after a stated number of sightings. Trade-off: the issue list grows by machine-filed issues from an agent's judgement.
- c. Let them file at once. Trade-off: as b, with no second sighting.

The operator's notes give no recommendation (recommendation: none recorded). Meanwhile: a.

### Q91. Do the design points of the `lt2` landing stand? (`lt2` landing, trunk `1f65032b3`)

The reader bound is 20 and the place budget 8 of 30, both without a stated reason; readers have no cost cap and start again at each gate attempt; JS and TS files are now `undecided` for the program (more readers). Not shown: no live run with readers had finished at the landing (`le1` is the first).

- a. Keep them and read the cost over the next runs. Trade-off: an unknown reader cost for some runs.
- b. State the reasons or change the numbers (the owner names them). Trade-off: another request on the package's checks file.
- c. Add a cost cap for readers. Trade-off: a capped reader may stop before it has read.

The operator's notes give no recommendation (recommendation: none recorded). Meanwhile: a.

### Q92. Are the unprobed forms of `agy` probed, or stated as limits? (`ag3b` landing, trunk `26cc1c579`)

Two forms in the goldens were never given to the tool: `--print-timeout` with a prompt on standard input, and an empty deny list. The read-only object over standard input was not probed 4 times (the spec now states the 4-of-4 as an observation of another form). BUD-B18 duplicates RST-B29. A further probe is a live use of the owner's sign-in and quota; the owner permitted such use on 2026-12-18 and again for the second probe, and the sign-in itself stays the owner's.

- a. A further probe by a sub-agent (few prompts, nested scratch folder, no sign-in, no credential read). Trade-off: quota.
- b. Keep the honest limits in the specs. Trade-off: the forms stay unobserved.

The operator's notes give no recommendation (recommendation: none recorded). Meanwhile: b.

### Q93. Is the default of 12 step cases kept, or raised to 14 alike and 20 mixed? (`tm3` landing, STE-B7, D183, Q84)

STE-B7 now says the default 12 cases does NOT reach 70 percent power (63 percent on alike cases, 32 percent on a realistic mix) and that 14 alike or 20 mixed cases (3 in 4 discriminating) do. The power table was recomputed by exact enumeration (within a point). Q84 asks who provides the reviewed cases; the build is shelved (D200).

- a. Keep 12 as the default and say the power. Trade-off: a verdict is unlikely on a mixed set.
- b. Default 14 alike and 20 mixed. Trade-off: more reviewed cases by a person.

The operator's notes give no recommendation (recommendation: none recorded). Meanwhile: a (nothing is built).

### Q94. Is `run.command_turn_short_slots` 2 or 1 on a four-core machine? (`le1` pause, D214)

Two short slots beside a 4-worker suite on 4 cores slow the suite: the engine suite of `le1` took about 105 minutes at load 9 and the check worker ended at its limit of 7200 s (the thread's limit was raised to 14400 for it).

- a. 2 (the landed default). Trade-off: short commands never wait; the suite is slower.
- b. 1. Trade-off: short commands may wait one behind another.

The operator's notes give: "WATCH: two short slots beside a 4-worker suite on 4 cores slow the suite; if suites keep passing 90 min, lower run.command_turn_short_slots to 1." Meanwhile: a, the operator watching.

### Q95. Is the accepted record on the loop's max effort superseded, and do the loop's sessions without tools get their declared effort? (`hand/judge-records`, landed in `a579445c4`; D229, D240)

The accepted record `the-loop-thinks-at-max-effort-on-the-medium-tier` says the loop thinks at max. The code does not send an effort to a loop session without tools (the landing records it as `held_for_owner`). Before the landing a judge's declared effort was never sent on the `claude` executor; now judges of ordinary runs and of scoring get it: discovery_short, discovery, plan and code `high`, the others `medium`; the proposal judge declares `max` and is now sent it. Cost and time per judge session are NOT measured. A superseding record is the owner's call (an accepted record's body is never edited). The operator's decision D229 (2): the loop's own review sessions stay as they run today and their records say so; sending `max` would raise the loop's bill. The operator told the owner it would write `ef1` (loop sessions without tools are sent their declared effort) unless told otherwise.

- a. Supersede the record and send the declared effort to the loop's sessions (`ef1`). Trade-off: the loop's bill goes up; the record matches the code.
- b. Supersede the record with the rule as the code has it (no effort for tool-less loop sessions). Trade-off: the loop's sessions think at the command's default.
- c. Keep the record and change the code to match it by another request. Trade-off: the same as a.

The operator's recommendation as the notes give it: `ef1` is to be written unless the owner says otherwise (the notes do not name the record's replacement). What waits: `ef1` (not written; after `rv1`); nothing else. Meanwhile: the loop's sessions run as they do today.

Update of 2026-12-24, early morning (it replaces the recommendation and the "What waits" lines above): the operator measured it (D265): 30 stored sessions, three arms (the command's default, `high`, `max`), two repeats, graded by sub-agents blind to the arm, 11.25 USD. Default 0.037 USD a review, 31 kept observations, 19 useful; `high` 0.044, 35, 13; `max` 0.105, 32, 12. Known later defects pointed at: 0 of 16 at every effort. At `max` a fixed budget reviews 35 percent of the sessions (11,216 reviews cost 428.29 USD in 29 days and the budget already skipped 250 sessions). Only the cost gap and the "0 of 16" are solid. The operator decided that loop reviews keep the command's default and `max` is not sent; `ef1` is NOT queued. The accepted record `the-loop-thinks-at-max-effort-on-the-medium-tier` is contradicted by the measurement. QUESTION NOW: may a new record replace it ("the loop's tool-less sessions run at the command's default effort")? The operator's advice: yes. What waits: a small request that removes the `max` declaration and the word `held_for_owner`. Meanwhile: the loop's sessions run at the default, a. This update marks no answer: only the operator decided.

### Q96. Is the default improvement autonomy `propose`? (`pa1`, D221; Q79, Q80)

The owner said "we should have proposal not only in stable mode but always". `pa1` makes the loop propose in every improvement mode, with a spend limit in every mode, an untried proposal saying so and skips counted by reason. The operator read "always" as also the default autonomy level becoming `propose` (it is `file` today and a package test pins it); the request flags this for the owner's correction at the landing. At `propose` the loop pushes a branch and opens draft pull requests from this account without a person asking each time.

- a. Default `propose`. Trade-off: draft pull requests open without a person asking.
- b. Default stays `file`; the loop proposes in every mode only where a person or a setting sets `propose`. Trade-off: the loop closes only on a setting.

The operator's recommendation: none recorded; the operator's reading is a (flagged). What waits: the landing of `pa1` (the owner's correction is asked at the landing). Meanwhile: a, as built.

Update of 2026-12-25: `pa1` landed (`cae8d8916`) with the default level `file`, not `propose` (the operator's decision, D312; the notes do not say you saw it). Proposals run in every mode where a package declares `propose`; the default moves with `dc2` (Q112). The correction the operator owes you: `run.loop_autonomy` can only lower the level. This update marks no answer.

### Q97. What does "kept" mean when the loop tries its own change on real runs, and what is the default of the switch? (`cl1`, D220, D222)

The owner answered "Loop may try a proposal on real runs" to the operator's question whether the loop may propose and try changes by itself for prompts and lessons only with automatic revert. The operator reads this as yes, within what it proposed: one small change to a workflow's prompt or lessons as a candidate version; a share of the following real runs go through it; the recurrence of the targeted cause is compared with guards on cost, pauses and escapes; kept or reverted by itself; no case sets and no separate spend; only frequent causes decidable at about ten runs a day; a change to what grades the work needs stricter evidence. The notes do not say whether the owner's sentence also covers each limit. `cl1` (documents only; 2.48 USD at 21:45 UTC, rewound to triage after a list stop) puts "kept" and the default of the switch before the owner as options; its options are not in the notes yet.

The operator's recommendation: none recorded. What waits: the build request after `cl1` lands and after `ev1` lands (the design sits on top of `ev1`). Meanwhile: nothing is tried on real runs.

Update of 2026-12-24, early morning (it replaces the recommendation and the "What waits" lines above): `cl1` landed (`6e0bf21fa`, D263). Its documents were corrected: they had said you chose "only offered" (U11) and "off" (U12); you chose neither; an agent answered (D253). The two choices are yours. U11: a kept change is (a) only offered to the source, or (b) kept in use on this machine and offered (the option `use`, the second value of `tryout.kept_use`). U12: the switch is (a) off, or (b) on wherever the loop may propose. WHAT THE SIMULATION SHOWED (20,000 tryouts a cell, 5.5 final exits a day): the cause rule alone keeps a change that does nothing 1 to 2 times in 100, and a change that halves a cause seen in half of the runs 6 times in 10; with the 7 guard margins under an assumed noise a harmless change is wrongly reverted about 1 time in 5 and the halving change is kept only about 1 time in 4; a cause seen in 10 percent of runs is practically never provable; a change that harms every run reaches at least 8 runs, about 3 days, before it is reverted. So the guards' noise must be measured on two equal groups before a default margin is trusted (request `cl2`, to write). THE OPERATOR'S CHANGED ADVICE: use a kept change on this machine only after one person has read the change once (one yes per kept change), or offer only; reason: with "use", text that came from a repository or an issue could reach later prompts through a proposal nobody read, and only the change classes and the literal rules stand in the way. For U12 the notes give no changed advice; the earlier advice was on, on the owner's own machines. What waits: `cl2`. Meanwhile: U11 offer only, U12 off, as written.

### Q98. Which design points of the telemetry export stand? (`tel1` landing review, trunk `228b8c724`, D239)

The review lists design points for the owner:
1. which semantic-conventions version to pin (criterion 4 is "partly": the version is named nowhere);
2. link-local addresses (refused, but unstated) and IPv4-mapped IPv6 addresses (refused even when private);
3. `private_hosts` skips the re-resolution check by design;
4. the literal text of the cut marker is not fixed;
5. trust in the state-root config file: the build must prove that no session can write `<state root>/config`;
6. metrics stay in the export spec though named later work.

Not verified by the review: Phoenix with a real trace; the singular `gen_ai.output.message` on Phoenix's page against the registry's plural.

The operator's recommendation: none recorded. What waits: the notes do not say; `tel2` (a trace without text) started without waiting for these, and `tel3` (levels with text) is to be written after `tel2`, so points 4 and 5 meet it. Meanwhile: the spec as landed.

### Q99. Is the new proposed record on traces with text accepted? (`tel1`, `trace-export-may-carry-text-to-the-operators-own-network`, D217, D239)

The owner allowed trace text to a local receiver the owner names ("2. Allow"). `tel1` wrote a NEW PROPOSED decision record, `trace-export-may-carry-text-to-the-operators-own-network`, which the landing review leaves for the owner's review. The accepted record `own-observability-first-export-deferred` gained exactly one pointer paragraph, its body untouched.

- a. Accept it. Trade-off: the rule that text may leave only to a named local receiver becomes a standing decision.
- b. Change it (the owner names how). Trade-off: another landing.
- c. Leave it proposed until `tel3` builds the levels with text. Trade-off: the build stands on a proposed record.

The operator's recommendation: none recorded. What waits: nothing is held by it; `tel2` sends no text. Meanwhile: c.

### Q100. Do the design points of the `land/evals` landing stand? (landing review of `a579445c4`, D242)

Left by the review as design points: (1) three reading step cases (rg-05, rg-07, rg-08) are marked `covered` though their assertions cannot tell a well-cited wrong finding from a right one; (2) `SBD-AC9` is defined twice in `site-build.spec.md` (already so on trunk before the landing); (3) the efforts now sent to judges (Q95); (4) the 430 proposed labels of `hand/real-cases` are agent proposals, unconfirmed, and by the owner's rule of D217 nobody has to label them (a reading list for the 44 gate escapes exists and is optional); (5) the five `code` step cases wait for `st2` and a package change.

The operator's recommendation: none recorded. What waits: nothing waits on the owner; points 1 and 2 are for a later request. Meanwhile: as landed.

### Q101. Is the model command pinned? (D237)

The model command on the machine changed from cli 2.1.332 to cli 2.1.357 at about 19:13 UTC on 2026-12-23, and sessions run on `claude-sonnet-5-6` (they ran on `claude-sonnet-5-5`). The engine's tested range for this executor is `>=2.1.329,<=2.1.332`. Runs work. The new stream shapes of an expired sign-in are the defect of request `au1`. Every judge score recorded on the older model is stale by model; counts that compare runs before and after 19:13 UTC compare two models.

- a. Do not pin; watch the stream shapes. Trade-off: further changes arrive without notice.
- b. Pin the command to a version the engine's range names. Trade-off: the machine stops getting the newer model's behaviour.

The notes say: "OWNER: nothing to decide unless the owner wants the command pinned." The operator's recommendation: none recorded. What waits: nothing. Meanwhile: a.

Update of 2026-12-24, early morning: the owner's sentence "Fallback to opus with extra effort, proceed as is in standalone till tomorrow morning" (D249) is about the operator's own session, not about the model command of runs; it does not answer this question.

Update of 2026-12-25, about 09:40 UTC (OWNER, answers this question; recorded by the project thread session): the owner's words, in the project chat, reply to a note on the guide: "in case you will use sonnet model for threads or in tempergraph runs use sonnet 5.5 instead of 5.6, 5.6 looks more expensive without result gains". Earlier the same day the owner said: "Fallback in temperspec and overall to previous sonnet model 5.5". Decision: option a stands (the command is not pinned), and Sonnet means `claude-sonnet-5-5` everywhere; do not move to a newer Sonnet unasked, also not when a tool updates. Where it is set (both at 10:31 CET, 2026-12-25): `~/.tempergraph/config/bindings.json` (tier `medium` = `claude-sonnet-5-5`, for every workflow, its judges and the loop) and `~/.claude/settings.json` (`env.ANTHROPIC_DEFAULT_SONNET_MODEL` = `claude-sonnet-5-5`, for the alias `sonnet` in Claude Code sessions and sub-agents; it holds also under `--setting-sources project`, shown by a probe that returned `claude-sonnet-5-5` in its stream). Live runs `dc1` and `fr1` were started before the change and still read `claude-sonnet-5-6` in their records; they change only after `tempergraph stop` (drain) and `resume`, which the operator may do at a point of its choosing, never by killing. Judge scores recorded on 5.6 are stale by model for 5.5 and the reverse; counts that compare runs before and after 19:13 UTC on 2026-12-23 and after this change compare different models. Opus and Haiku are unchanged.

### Q102. Do you confirm the record that an outside result counts only when it names exactly the commit asked? (`a-command-result-from-an-outside-source-must-be-tied-to-the-tree`; run `s3`, U8; D260)

The record says an outside (CI) result counts only when it names exactly the commit that was asked. The notes' audit found that it names you as its source, but the choice was an agent's (the operator answered `s3`'s question U8 as an agent, `a`). The rule is live and tonight's CI answers rest on it. It is the strict choice.

- a. Confirm: one pointer line "confirmed by the owner on <date>" is added to the record.
- b. Reverse: a new record replaces it. Trade-off: the live CI answers lose their ground until the new record says otherwise.

The operator's recommendation: confirm (a). What waits: nothing. Meanwhile: a, as live.

### Q103. Do you confirm the record that a step working through a list may send the run back from an item? (`a-sequential-map-may-send-the-run-back-from-an-item`; run `m2`, G4; D260)

The record says a step that works through a list may send the run back to an earlier step only when the items run one after another. It names you as its source; the choice was an agent's (G4 = b).

- a. Confirm (a pointer line). b. Reverse (a new record).

The operator's recommendation: confirm (a). What waits: nothing. Meanwhile: a, as live.

### Q104. Do you confirm the record that a rule file counts as read when any session of the same visit opened it? (`a-step-check-counts-a-rule-file-opened-by-any-session-of-the-visit`; run `k1`, G1; D260)

The record says a rule file counts as read when any session of the same visit opened it, not only the last one. It names you as its source; the choice was an agent's (G1 = a).

- a. Confirm (a pointer line). b. Reverse (a new record).

The operator's recommendation: confirm (a). What waits: nothing. Meanwhile: a, as live.

The five records the audit calls overstated are not named in the notes; a one-line pointer each is planned after you have seen the audit's list (section B).

### Q105. May the loop close a tried proposal itself, so that it may propose another change for the same cluster? (`cl1`, D263)

A tryout can end reverted, or with no difference. The question is whether such a tryout closes its proposal by itself, so that the loop may propose a new change for the same cluster of findings, or whether a person closes it first.

The operator's recommendation: none recorded. What waits: the build of the loop's tries (request `cl2`, to write). Meanwhile: no; the loop proposes nothing new for that cluster until you answer.

### Q106. May a trace without text go to a host beyond this machine (a hosted trace service)? (`tel2`, U1, D252)

Until the rule for a local receiver is built, `tel2` sends traces without text only to loopback. The question asked was whether a text-free trace may go to any endpoint in the operator's sink file, a public host included (the default) or only to loopback. The operator answered as an agent (not you): loopback only. Reason: what may leave the machine is your decision; you allowed text to a local receiver and have not decided on text-free traces to a public host; the stricter choice gives up nothing in use, because the trace browser runs on the same machine. The next slice (`tel3`) is where a host beyond the machine would open.

- a. Yes, a hosted service may receive traces without text. Trade-off: run structure, ids, costs and timing leave the machine.
- b. No, only the machine and the local network. Trade-off: no hosted trace service.

The operator's recommendation: none recorded (the agent's answer was the stricter one). What waits: `tel3`. Meanwhile: b.

### Q107. Which proposed decision records do you accept? (D217, D262, D263, D266; Q86, Q87, Q99)

Each of these waits for a yes of yours. Their body is the run's text; none replaces an accepted record's body (only pointer paragraphs were added to accepted records).

1. `evidence-about-a-judge-counts-by-kind-and-a-person-is-optional` (from `ev1`; read from trunk): it replaces `judges-accepted-on-labelled-error-rates` WHOLE. It rests on your "1. Allow, person is optional in case we have real runs" (D217). The two points of Q108 belong to it.
2. `the-loop-tries-a-prompt-or-lessons-change-on-real-runs` (from `cl1`; read from trunk): it rests on your "Loop may try a proposal on real runs" (D222); its two open values are Q97, and Q105 is a further point.
3. The new proposed record that `ck1` is writing (the notes name neither it nor the three accepted records that got a pointer): the commit is part of the key of a stored result for a command that reads a commit. The operator answered `ck1`'s question as an agent, `a` for all three accepted records, form narrowed (D266).
4. Those named earlier and still waiting: `trace-export-may-carry-text-to-the-operators-own-network` (Q99), `a-short-command-takes-a-slot-and-not-the-machines-turn` (Q86), the record that replaces the proposed step-trial record (Q87).

The operator's recommendation: none recorded for 1, 2 and 3 (the notes mark them as waiting for you). What waits: nothing blocks a run; every build stands on a proposed record. Meanwhile: each stays proposed.

Update of 2026-12-25: the record of `ck1` is `a-command-that-reads-a-commit-is-keyed-on-that-commit` (on trunk since `bb051a64e`); `pa1`'s is `the-loop-proposes-for-each-cause-it-finds-in-every-mode`; the records of `fr1` and `es1` are asked in Q111. The record of `cl1` (`the-loop-tries-a-prompt-or-lessons-change-on-real-runs`) and `ev1`'s are unchanged and still wait for your yes.

### Q108. Two points of `ev1`'s evidence rules need your reading. (`ev1` landing, D262)

(1) A seed's note is not a "built answer": the 133 shipped cases count only after `evals answer` is recorded per criterion. The build (`ev3`) should offer recording in bulk. The notes list this as a point for the owner.
(2) An agent's send-back counts as evidence AGAINST a judge. An agent could lower the share of built cases by sending back needlessly; it also costs the judge's false-pass rate. The notes require a guard in the build (`ev2`, criterion 4 closes the needless send-back path); whether the rule itself stands is the point.

The operator's recommendation: none recorded beyond the guard. What waits: `ev2` and `ev3` are written with the guard. Meanwhile: as written.

### Q109. Do you accept what an agent, not you, answered for five runs? (`st2`, `tel2`, `s5`, `cl1`, `ck1`; D251, D252, D253, D255, D266, D259)

At `ask_owner` the operator answered each question as an agent. Over all stored runs 64 of 64 answers at `ask_owner` were an agent's; the workflow wrongly wrote them down as yours (request `wa1`). What was answered:

- `st2`, five questions, all `a`: an unexpected stop stays `paused` and counts in no rate; an expected send-back is met by the gate's decision and an expected stop-and-ask by the step saying it is blocked; code grades how the unit ended; value assertions take the existing forms (exists, absent, pattern); `--unit` on a kind other than `step` is refused with exit 2. The notes: "OWNER may overturn any at the landing".
- `tel2`, U1: `b`, text-free traces go only to loopback (Q106).
- `s5`, G4: `a`, a red package job's answer is "<K> failed job(s) of <N>".
- `cl1`: G6 `a` (a run that carries a tried change reads it over the registered package content; the operator holds that it follows from your "Loop may try a proposal on real runs"); U11 `b` and U12 `a` as placeholders only (kept = only offered, switch off); the documents were corrected at landing so they no longer say you chose them (Q97).
- `ck1`: `a` for all three accepted records, the commit joins the key by one new proposed record (Q107).

The operator's recommendation: none recorded (the notes say only that you may overturn any at the landing). What waits: the landing of `st2`, `tel2` and `ck1`. Meanwhile: as answered.

Update of 2026-12-25: two more runs paused at `ask_owner` and the operator answered as an agent, not you (D305, D311): `fr1`, G9 `a` (the new record replaces the accepted `a-failure-is-environmental-only-when-the-same-tests-fail-at-the-base`) and U1 `a` (the CI source unchanged there; request `s6`); `es1`, G9 `a` (a new record beside `review-depth-follows-the-improvement-mode-and-named-signals`), U3 `b`, U4 `a` (a package follow-up so that temperspec declares its rule files) and U5 `c` (the notes do not give the texts of U3 to U5). Since 22:45 UTC on 2026-12-24 the operator answers every pause as an agent from the documents (D280). The package still writes such answers down as yours until `wa1` lands.

### Q110. Does the 50 USD a day of stable mode stay, or is it dropped too? (`pa1`, D276, D303)

You said "I mean we should not have limits" and "magic number limit is silly" (D276). `pa1` landed (`cae8d8916`) with no count limit and no default money limit in dev mode. Where a limit is in force (a person's `daily_cap_usd` in any mode, or stable mode's default of 50 USD a day) each proposer and judge session gets what is left as its cost cap, a judge with nothing left does not start, and an executor with no cost cap starts nothing. The operator read your sentences as not touching stable mode's existing default and told you so.

- a. Keep the 50 USD default of stable mode. Trade-off: a number chosen by hand stays in one mode.
- b. Drop it: no default money limit in any mode; the volume is read in `report --loop`. Trade-off: a first run can start many sessions (D312: 30 to 60, about 50 USD, a draft pull request each) until `dc1` and `dc2` recognise equal causes.

The operator's recommendation: a (the operator's reading: it stays unless you say otherwise); the notes give no further advice. What waits: nothing. Meanwhile: a.

### Q111. Do you accept the new proposed records of `pa1`, `fr1` and `es1`? (D282, D301, D305, D311; Q107)

Each is a NEW PROPOSED record that the operator or an agent added; none edits an accepted record's body. Yours is the yes:

1. `the-loop-proposes-for-each-cause-it-finds-in-every-mode` (from `pa1`, landed; read from trunk): the loop proposes for each cause that a finding of a run belongs to and that has no live proposal, in every mode where the level is `propose` or `trial`; it records what it proposed and why not. The default level is `file` (Q112).
2. A record from `fr1` (not landed; the notes do not name it): it replaces the accepted `a-failure-is-environmental-only-when-the-same-tests-fail-at-the-base`. The operator answered `fr1`'s question G9 as an agent (D305): the replacement is proposed, you are to accept.
3. A record from `es1` (not landed; the notes do not name it): beside `review-depth-follows-the-improvement-mode-and-named-signals`; the operator answered G9 as an agent (D311).
4. `a-command-that-reads-a-commit-is-keyed-on-that-commit` (from `ck1`, landed; Q107 item 3).

For 2 and 3: the question can only be answered once the run lands. The operator's recommendation: none recorded. What waits: nothing blocks a run. Meanwhile: each stays proposed.

### Q112. When does proposing become the default of a package? (`pa1` round 3, D312; `dc2`)

`pa1` landed with the package default `file`: proposals start only where a package declares `improvement.autonomy` as `propose` (or `trial`) in its `tempergraph.json`; the setting `run.loop_autonomy` can only LOWER the level (the operator had written the opposite and corrects it, D319). The operator measured on the real store that a finished run's findings belong to 32 open causes on average, so a default of `propose` would start 30 to 60 proposer sessions after the first run. `dc1` and `dc2` (equal root causes, duplicates) are planned to decide when proposing becomes the default. You said "we should have proposal not only in stable mode but always" (D221); the operator read "always" as the modes, not as the default level; this is Q96's second half.

- a. The default becomes `propose` when `dc2` has measured that equal causes are recognised (a threshold the operator names after the measurement). Trade-off: the loop waits for the measurement.
- b. The default becomes `propose` now. Trade-off: a first run opens many draft pull requests.
- c. The default stays `file`; each package switches it on. Trade-off: the loop closes by itself only where someone declared it.

The operator's recommendation: a (the notes: "default level stays `file` until dc1/dc2 recognise equal root causes"). What waits: `dc2`. Meanwhile: `file`.

### Q113. Which of the other numeric limits of the loop stay? (`pa1` and `jm1` landing reviews, D312)

You called a "magic number limit" silly. The reviewers found these others (the notes list them, with no advice):
1. `seen_again`, one comment a day on an issue: `dc1` removes it.
2. The outbox, 30 days.
3. `MAX_OTHER_CAUSES`, 20 (`filing.py`): causes beyond 20 are DROPPED from the list, which is a silent filter by D219's rule.
4. Review shares and caps; trial and analysis caps.
5. Display limits of `jm1`: a minimum of 10 cases in the judge counts, the top three in `report --loop`, a limit of 5 s on `report --judges`, a place clip of 200 characters in `status --detail` (and an entry cut).

The operator's recommendation: none recorded (the notes say: put to the owner, then a request). What waits: the request after your answer. Meanwhile: as landed.

### Q114. Phase 1 of the landing-review authoring session: is the process the right one? (`lw1`, authoring session `land-branch-20261224-c900`, D310)

The session read three examples and a study of the landing reviews (992 findings in 124 reviews). Its drafted outcome has 14 final criteria; NOTHING is approved. The landing review as the operator describes it (D279) is: merge, attack, fix, CI, report; phase 1 plays the process back to you. The notes give only the three topics of phase 1 (the process, the repairs, who decides after `land`), not their texts.

The operator's recommendation: none recorded. What waits: `author approve` for phase 1, then phase 2 (the draft), then `lw1`. Meanwhile: nothing is approved.

### Q115. Phase 1: may the landing workflow repair what it finds? (`lw1`, D310)

Today a landing reviewer (a sub-agent outside the engine) repairs what it finds, with tests, and the ledger records the repairs (D316, D319, D320). The notes name the topic only: may the workflow repair, or only report.

The operator's recommendation: none recorded. What waits: as Q114. Meanwhile: nothing is approved.

### Q116. Phase 1: who decides after `land`? (`lw1`, D310)

After the workflow's `land` step: whether a person or the workflow decides what lands on trunk, and who merges. The notes give the topic only.

The operator's recommendation: none recorded. What waits: as Q114. Meanwhile: nothing is approved.

### Q117. Should a crash in the code under test make `evals run` fail? (`st2` landing, D292)

Now a trial that stops at an escalation offer is `paused` (it was graded) and a trial lost to infrastructure is `infra_failed`. For a crash in the code under test `evals run` ends `paused` or incomplete with exit 0. The question is whether it should fail instead (a non-zero exit).

The operator's recommendation: none recorded. What waits: nothing. Meanwhile: exit 0, as landed.

### Q118. Is the weaker point of `fl1` accepted? (`fl1` landing review, D295)

The new forms of the three tests fail 0 of 50 alone and loaded; the old forms failed 1 of 50 once. The change is weaker in one point, which the operator accepted: a detail build that waits a constant time is no longer caught by the test.

- a. Accept. b. Ask for a test that still catches it.

The operator's recommendation: a (accepted by the operator). What waits: nothing; it is on trunk. Meanwhile: a.

### Q52 (carried). What happens to `q7` and `q7b`? (D48, #391)

Neither is landed. `q7` met its three criteria but the landing review found two defects (D48); `q7b` was stopped because its criterion needs an engine change: a unit cannot read the gate verdict of one item of a map (comment on #391; branch `tg/temperspec/q7b`). The hand-over of 2026-12-09 still lists Q52 as the owner's. The options and the recommendation are in D48 and the comment on #391; the operator's notes of this pass do not restate them.

Meanwhile: neither starts again.

### The g4b limit question (carried, no id)

Whether an explicit limit given to a command is exact or a floor (#450 part 2, run `g4b`; #502 holds the follow-ups). The hand-over of 2026-12-09 lists it as the owner's; the operator's notes of this pass do not restate the options.

Meanwhile: the limit behaves as the landed code says.

### Notes for the owner (no answer needed)

- A new decision record was added by the run of `m2` (#392) and is on `dbr0vskyi/trunk`, to read: `plugins/tempergraph/docs/adr/a-sequential-map-may-send-the-run-back-from-an-item.adr.md` (88 lines; it lifts the refusal of MAP-B11 for maps whose items run one after another, the operator's decision in the table "Taken in standalone mode" of `HANDOVER.md`).
- The decision record of `g1` (`plugins/tempergraph/docs/adr/a-long-command-takes-a-turn-that-every-run-on-the-machine-shares.adr.md`) has no status line and no row in the records index (`plugins/tempergraph/docs/adr/README.md`). To be fixed at the next landing, as a status line and an index row only; its body is not edited.
- The loop issues the review left open on purpose (D125): #383, #453, #456, #519 and #451, which the review says need the owner's eye or are to keep. A privacy item without a decision: an operating-system release string in loop report bodies shows the machine class (D124).
- Operator's decisions of 2026-12-16 to 2026-12-18 open to correction (D131 to D164): the design answers at pauses (D132, D133, D138, D140, D142, D151, D156, D157, D161), F1 of the `v1b` landing (D143), the release version 0.13.0 and 0.10.0 (Q74), the loop issue closures of #472 and #479 (D146), G4 and U2 usage marking (D151), G7 and U1 check purity (D156), the run on the second repository and its limits (D154), the friction-lens engine faults waiting for a second run (D137), the narrowing of a task by a ruling not enforced (D136).
- A known gap of Q60 (D136): `resume --ruling` accepts any text, so "a ruling clarifies and never narrows" holds as an operator rule and skill text, not as enforcement.
- Q68 points for review (D136): a module the change was meant to create reads as missing at the base and pauses a person; module detection matches Python interpreters only.
- The unscored judge `ts-rev-examined` needs labelled cases by a person (D143); the loop issue measures (precision, effect, latency) wait for `lr1` (D145).
- Terms of a scripted consumer sign-in for `agy` (D150): not legal advice; the sign-in, the isolated config home probe P-AG-1 and any credential are the owner's.
- Operator's decisions of 2026-12-18 to 2026-12-22 open to correction (D165 to D186): the design answers at pauses (D165, D166, D168, D169, D174, D184), the start notes of `ag2` and `ag3` and the probe-based decisions (D167, D172, D173), not landing `s3` (D171), the release as 0.12.1 and 0.9.1 (D175, reversing the choice on Q74), the streams (D178), the loop closure decisions (D179 to D183), the hand landing of the reading-step fix (D181), `tc1` (D185), and the no-pull-request rule for a step win with outcome unknown (Q83).
- Operator's decisions of 2026-12-22 to 2026-12-23 open to correction (D187 to D215): the answers at pauses (D187, D189, D192, D194 to D197, D202, D203, D205, D211, D214, D215), the landing decisions (D190, D209, D212), the shelving of the step-trial build and the stop of `tc1` (D200), the plan for the mechanical landing findings (D201), the queue rule of D204, the owner's sentences read by the operator (D206), the grant that the engine refused (D207, D208), and the decisions in the request `s4` (D213).
- Operator's decisions of 2026-12-23, night, open to correction (D225 to D248): the landing decisions (D225, D226, D228, D238, D239, D242), the answers at pauses (D227, D236, D241, D244, D245), the five evals branches and the integration (D229, D230, D238), the stop of the sub-agent on #655 and the run `rv1` (D219, D231), the expired sign-in (D234, D235), the order of requests and the night's starts (D233, D246, D247). The owner's sentences are D216 to D224. To read: `plugins/tempergraph/docs/adr/` holds the new proposed record `trace-export-may-carry-text-to-the-operators-own-network` (Q99). A new possible flaky test: `tests/test_self_check.py::test_a_preview_writes_no_state_and_spends_no_budget` (seen once in CI). The Pi holds 71 old engines that could be pruned only if the owner asks. `main` moved by pull request #651 (engine 0.12.2, another session); it is merged into trunk. The PyPI publish of 0.12.1 (Q85) still waits.
- Operator's decisions of 2026-12-23 to 2026-12-24 open to correction (D251 to D271): the answers at `ask_owner` by the operator as an agent (D251, D252, D253, D255, D266; Q109), the answers at pauses (D266, D269), the landing decisions (D262, D263, D268, D271), the plan change for `ef1` and the review effort (D256, D265; Q95), the audit and the false attributions (D259, D260), the paid measurements (D258, D264), `ag4` and the order of requests (D250, D261). Read the new proposed records on trunk: `evidence-about-a-judge-counts-by-kind-and-a-person-is-optional` and `the-loop-tries-a-prompt-or-lessons-change-on-real-runs` (Q107). A read-only audit table of the owner attributions is in the operator's drafts folder. The model command's tested range and the version in use are still apart (Q101).
- Operator's decisions of 2026-12-24 to 2026-12-25 open to correction (D281 to D321): the answers at pauses (D281, D285, D286, D288, D289, D302, D315), the stops of `st2`, `pa1`, `le1`, `jm1` and `tel2` before their last gates (D285, D298, D304, D309, D317; the cause each time: whole suites of hours on the Pi), the answers at `ask_owner` of `fr1` and `es1` by an agent (D305, D311; Q109), the landing decisions (D282, D287, D292, D294, D295, D296, D316, D319, D320), the measured default level of `pa1` (D312; Q112), the request order and the new requests (D290, D297, D299, D300, D306, D307, D308), the contradiction of `jm1` settled by the operator as an agent (D309), the non-import of the 393 landing findings (D321). The owner's sentences are D272 to D280. Correction owed to the owner: `run.loop_autonomy` can only lower the level; proposals are switched on in the package (D319). Read on trunk: the proposed records `the-loop-proposes-for-each-cause-it-finds-in-every-mode` and `a-command-that-reads-a-commit-is-keyed-on-that-commit` (Q111, Q107).
- Known limits recorded at the landings of 2026-12-22 and 2026-12-23: the guard of the engine's names cannot tell an outside tool's argument from an engine option (one sighting, D187); two timing tests now flake in CI on loaded runners (`test_detail.py::test_read_only_and_fast` and the known one); the first-attempt measure of reading checks is one run after `rg1`, to be counted to ten (see `HANDOVER.md`, state of 2026-12-23).
- Known limits recorded at the landings of 2026-12-19 and 2026-12-22 (D186), among them: a deny-rule failed write is accepted as ok unless a check catches it, and quota detection rests on an assumed wording (`ag2c`); a step's reply is stored cut to 8,000 characters from the head (`o4`); a step trial's power with 12 cases is low (D183).
- Source archive of the engine: it ships 464 test files (5.3 MB; 9.3 MB unpacked), as before `k3`; whether to lean it is the owner's (a `k3` follow-up). Also from `k3`: an installed engine that finds no change notes shows nothing instead of saying so.

## B. Actions only the owner can take

No answer is needed; each is done by the owner when the time comes.

- PyPI publish approval (#276, `rel1-releases-follow-tags`, D14): in
  the repository settings, set the required reviewers of the
  protected environment the publish job uses. Until it is set, the
  publish that follows an engine tag has no approval step to wait
  on. Until `rel1` lands the publish stays the owner's manual run of
  the publish workflow.
- Run `tempergraph author approve` for the two authoring packets: `temperspec-review-20261208-660c` and `issue-research-20261208-b0b6` (you answered "All recommended" on 2026-12-09; the commands are yours).
- PyPI publish approval for engine 0.11.1 (tag `tempergraph--v0.11.1`): in the `pypi` environment, as in the item above.
- Run the label script for the 50 `independent_review` labels (D41).
- Review the three blog drafts on branch `blog/threads-posts`.
- Close the 14 issues of the grooming audit (section 1a) if wanted; the close is the owner's (D51, Q33).
- Merge of a stage pull request (now #385, draft): the permission
  system refuses `gh pr ready` and `gh pr merge` from an agent. The
  orchestrator prepares it (the release date is the merge day, D26)
  and says when it is ready.
- Delete the old revision of the body of #528 in the web interface if wanted: GitHub keeps the edit history of an issue body, and only the owner can delete a revision (D125). The body now says "(workflow withheld)" and "(thread withheld)".
- Review the seven decisions the owner delegated on 2026-12-15 (D114 to D120; Q58, Q63, Q64, Q68, Q69, Q71, Q73): each is the operator's, open to correction.
- The release of 0.12.1 and 0.9.1 (D110): the merge of #586 is the release, and the operator's own steps come first and are confirmed (D96). It waits for `k2` and for Q74.
  Update of 2026-12-18: `k2` has landed and Q74 is the operator's decision (0.13.0 and 0.10.0, D152); the release content is written at the preparation, on trunk before the merge, and confirmed with the owner first.
- Sign in to `agy` and run the owner-only probe P-AG-1 (an isolated config home needs its own interactive sign-in); no agent signs in or handles credentials (D150).
- Decide whether the CI jobs `site` and `monitor` are required checks of the ruleset (the ruleset is the owner's setting; D135, D160).
- Review the operator's decisions D131 to D164 (each marked open to correction); decide whether the local branch of the HITL repository is wanted (D154, D155).
- PyPI publish approval for engine 0.12.1 (tag `tempergraph--v0.12.1`, `main` `2c5ba04e3`): in the `pypi` environment, as in the item above (Q85).
- Review the operator's decisions D165 to D186 (each marked open to correction); the answers to Q79 to Q84 decide whether the loop can propose and be tried by itself.
- Review the operator's decisions D187 to D215 (each marked open to correction); the owner's answers to Q86 and Q88 decide the short-command rule and whether outside results are switched on; Q89 holds the landing of `jm1` only if editing the fixture files cannot close the difference.
- Review the operator's decisions D216 to D248 (each of D225 to D248 marked open to correction; D216 to D224 are the owner's sentences as the notes quote them); the proposed decision record `trace-export-may-carry-text-to-the-operators-own-network` waits for the owner's review (Q99); a superseding record for `the-loop-thinks-at-max-effort-on-the-medium-tier` is the owner's call (Q95); the answers to Q95 to Q101 decide the effort sent to the loop's sessions, the default autonomy `propose`, what the loop may keep after a try on real runs and the telemetry design points.
- Say confirm or reverse for each of the three records that name the owner falsely (Q102 to Q104), one word each: confirmed is one pointer line "confirmed by the owner on <date>" and reversed is a new record; then read the audit's list of the five overstated records (the notes do not name them), for which a one-line pointer each follows.
- Review the operator's decisions D249 to D271 (D251 to D271 are the operator's, each marked open to correction; D249 and D250 are the owner's sentences); the answers at `ask_owner` of `st2`, `tel2`, `s5`, `cl1` and `ck1` were an agent's (Q109); the proposed records wait for the owner's yes (Q107); a superseding record for `the-loop-thinks-at-max-effort-on-the-medium-tier` is the owner's call (Q95).
- PyPI approval of engine 0.13.0 and temperspec 0.10.0 (released on 2026-12-24 by your merge of #673): in the `pypi` environment, as in the items above; the notes tell the operator to ignore the old waiting approvals (Q85 update); whether it was approved is not in the notes.
- Say yes or no to each new proposed record (Q111) and to the earlier ones named in Q107; they are the owner's alone.
- Phase 1 of the authoring session `land-branch-20261224-c900` waits for you (Q114 to Q116); `author approve` is the owner's act for each phase and is never given by the operator.
- Review the operator's decisions D272 to D321 (D281 to D321 are the operator's and marked open to correction; D272 to D280 are the owner's sentences or acts as the notes quote them); the stops of five runs before their last gates, and the contradiction of `jm1` settled by the operator as an agent, are in D285, D298, D304, D309, D317.
