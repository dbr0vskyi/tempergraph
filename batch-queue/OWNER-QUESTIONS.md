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

- How to answer a later item: reply with ids and choices, e.g. `Q32 a`.
  Options are lettered; a word from the option works too.
- An answered item moves to the decisions table of `HANDOVER.md`
  and is removed here.
- The orchestrator never answers an item itself.
  Until an answer, the line "Meanwhile" is in force.
- Ids are stable: a removed id is not reused. The next free id is Q57.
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

### Q56. Is the branch `land/review-labels` pushed with the reviewer's login in 200 labels as the engine wrote it, or held? (D63, ledger row of 2026-12-10)

The branch holds one local commit, `fcf21b70b` (trunk `58edd494d`): the 50 reviewed calibration cases of `independent_review` (200 labels, each with `reviewer` set to your login by the engine) and the first judge score. It is not pushed because the login is your name in the repository.

- a. Push as the engine wrote it, then land it on trunk through the pipeline. Trade-off: the labels reach trunk and the calibration is shared; your login is in 200 case files.
- b. Hold. Trade-off: the labels and the score stay on the Pi; the main checkout holds the same changes uncommitted, so any move of that checkout must keep them.

The operator's notes give no recommendation. Meanwhile: b (nothing is pushed).

### Q52 (carried). What happens to `q7` and `q7b`? (D48, #391)

Neither is landed. `q7` met its three criteria but the landing review found two defects (D48); `q7b` was stopped because its criterion needs an engine change: a unit cannot read the gate verdict of one item of a map (comment on #391; branch `tg/temperspec/q7b`). The hand-over of 2026-12-09 still lists Q52 as the owner's. The options and the recommendation are in D48 and the comment on #391; the operator's notes of this pass do not restate them.

Meanwhile: neither starts again.

### The g4b limit question (carried, no id)

Whether an explicit limit given to a command is exact or a floor (#450 part 2, run `g4b`; #502 holds the follow-ups). The hand-over of 2026-12-09 lists it as the owner's; the operator's notes of this pass do not restate the options.

Meanwhile: the limit behaves as the landed code says.

### Notes for the owner (no answer needed)

- A new decision record was added by the run of `m2` (#392) and is on `dbr0vskyi/trunk`, to read: `plugins/tempergraph/docs/adr/a-sequential-map-may-send-the-run-back-from-an-item.adr.md` (88 lines; it lifts the refusal of MAP-B11 for maps whose items run one after another, the operator's decision in the table "Taken in standalone mode" of `HANDOVER.md`).
- The decision record of `g1` (`plugins/tempergraph/docs/adr/a-long-command-takes-a-turn-that-every-run-on-the-machine-shares.adr.md`) has no status line and no row in the records index (`plugins/tempergraph/docs/adr/README.md`). To be fixed at the next landing, as a status line and an index row only; its body is not edited.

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
