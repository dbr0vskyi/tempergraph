# Questions waiting on the owner

The single list of everything that waits on the owner, in priority order.

State on 2026-12-04, evening: every item asked up to Q30 is answered (hand-over, "Decided 2026-12-03", "Decided 2026-12-03 and 2026-12-04", "Decided 2026-12-04, later" and "Decided 2026-12-04, gates and delegation"). The open questions of the gate guidance (G1 to G8) and of the delegation note (D1, D2) are answered too. Two actions wait that only the owner can take.

State on 2026-12-04, night: one question is open, Q31 (section A); it holds the launch of `g2` (#437). Two notes for the owner follow it.

State on 2026-12-05: Q31 is answered, option (a) ("Yes, command first start can be waited"; D40 in the hand-over, "Decided 2026-12-04 and 2026-12-05"); `g2` is released. The 50 proposed labels of `independent_review` are approved and the operator runs the label script (D41). Six questions are open, Q32 to Q37 (section A); none holds a live run.

State on 2026-12-05, later: one more question is open, Q38 (section A); it holds no run.

State on 2026-12-05, evening: Q32 is answered (D42 in the hand-over, "Decided 2026-12-05, a criterion that cannot be met": a run only flags a criterion it cannot reach, with the reason; a person or an orchestrating agent adjusts the task outside the run). `h2a` (#402) was stopped and is parked. One question is added, Q39; it holds the launch of the follow-up request `h2a2`. Open: Q33 to Q39.

State on 2026-12-05, night: Q39 is answered (D43 in the hand-over, "Decided 2026-12-05, after the task is adjusted"; asked to compare the options, the owner said "Go with recommended": part 1, option c, a new run from the adjusted request on the old run's branch; part 2, option x, a criterion left out is kept as one form of adjusting the task and listed as not met). `h2a2` no longer waits for the owner. Open: Q33 to Q38.

State on 2026-12-05, night, later: six questions are added, Q40 to Q45 (section A); none holds a live run. Q40 and Q41 ask the owner to confirm two decisions the operator took at landings (the flood path of `f9`, landed; the narrowed record-pair check of `d3`, on a side branch). Q42 to Q44 are the three decisions of the research on making the orchestration deterministic (`drafts/deterministic-orchestration.md` of the operator's folder). Q45 settles the status of two decision records that requests already treat as accepted. Open: Q33 to Q38 and Q40 to Q45.

- How to answer a later item: reply with ids and choices, e.g. `Q32 a`.
  Options are lettered; a word from the option works too.
- An answered item moves to the decisions table of `HANDOVER.md`
  and is removed here.
- The orchestrator never answers an item itself.
  Until an answer, the line "Meanwhile" is in force.
- Ids are stable: a removed id is not reused. The next free id is Q52.
- Two requests are drafts with open questions of their own, written in
  their files and not asked here until they are next in the order:
  `tasks/e2-engine-provided-delegation.md` and
  `tasks/e3-discovery-readers.md`.

## A. Open questions

### Q33. The grooming pass over the issues

An audit of the open issues is written (the operator's drafts folder, `issue-grooming-audit.md`). It proposes four groups of changes; none is made until the owner says so, each group can be answered on its own:

- about 90 label edits that carry no decision;
- closing keywords for #321, #325, #363, #371, #392, #394, #399 in the body of pull request #385;
- closing 14 issues the audit says are on `main`;
- the model output quoted in #204 and #189.

Meanwhile: no label, body or issue state is changed for it.

### Q34. Does a fixture's workspace count as project text? (D39, rule 1)

D39, rule 1 keeps text of the project out of a workflow package. It does not say whether the workspace of a fixture (the files a case's judge reads) is such text.

### Q35. Do check-verified criteria need a person's label?

A criterion whose result a deterministic check verifies is labelled by a person today like every other criterion of a case.

### Q36. Provenance of a calibration case that is a neutral rewrite of a real visit

- a. `synthetic`: it caps the gate at `provisional`.
- b. `harvested`.

### Q37. Where do the P1 bugs #253, #165 and #308 go in the order?

Their place in the current order of `NEXT-ORDER.md` (slot 1 or slot 2, and before or after what) is not decided.

### Q38. Do threads with a `loop_dry_run` segment count for cause rates?

The cause rate per version (`m5`, #395) counts real runs as PRO-B8 does, and PRO-B8 leaves out every thread that holds a segment run with `loop_dry_run`. On this machine that is 45 of 74 threads, 35 of them only because the workflow declared the dry run as its default at the time. A dry run changes what the loop files, not how the run's steps and gates behave.

- a. Keep: such threads stay out of every count. One rule for promotion and for rates; the rates rest on 29 threads, and most of the history before the default changed is not counted.
- b. Count them for rates only (the operator's recommendation): a thread with a `loop_dry_run` segment is counted for cause rates and stays out of the promotion check. The rates rest on 74 threads; two readings of "a real run" have to be stated and kept apart, and a thread whose dry run was a person's own trial is counted with the rest.

Meanwhile: such threads stay out (a), and a rate is stated with the number of threads it rests on.

### Q40. With no cap, is a create held when the issue list cannot be read? (`f9`, #398, landed; confirm)

The request of `f9` said that a count which cannot be read stops no create. The run read it as "no failed read stops a create", so with no cap a create went out when the list of open or closed loop issues could not be read twice: no match by cause and no mute, so a burst of exits could open one duplicate set of issues per exit, and every cause closed as not planned could be filed again. The landing review found it. The operator changed it at the landing (`5aecaaab`): the create is held in the outbox as `list_unreadable`, never `capped`, and is sent, commented or dropped as muted by the next filing that can read the lists.

- a. Hold (landed; the operator's recommendation): a create waits while an issue list cannot be read.
- b. Send unchecked, the literal reading of criterion 1: the request's own bounds (one issue per cause, the mute) do not hold in that case, and the guide would say so.

Meanwhile: a, as landed.

### Q41. Is the record-pair advisory check narrowed to the pairs the run bears on? (`d3`, #445; not yet on the trunk)

The advisory check `ts-dis-adrpair` of `d3` would put every pair of a record and the record that replaces it into every discovery judge's prompt: 104 pairs on this repository, about 59 KB at every discovery gate, and the record's own revisit trigger (more than 20 pairs) had fired. The operator narrowed it on the side branch `land/d3` (`c30da065`): a pair is reported only when the run added or changed one of its two records, or a spec the run added or changed names one of them in a link or a code span; with no such record the criterion is not applicable. Narrower than the decision as worded in one point, chosen by the agent that built it: of the documents a run changes, only specs are read for the records they name.

- a. Narrow (the operator's recommendation).
- b. Keep every pair at every discovery gate.

Meanwhile: a; `d3` lands narrowed after its pipeline run passes.

### Q42. Are six requests brought ahead of the gate-quality set? (research on deterministic orchestration)

The research counts what the orchestrator reads by hand before each answer: 205 investigation calls for 91 answers, about 140 of them the stop-report read, the clipped `why` and the stage found from `events`. Six requests remove that and sit behind the q-series today: `o2`, `o1b`, `o1c`, `m7`, `h2a2` and `g4a` (`g4a` is live and `h2a2` is next already).

- a. Bring `o2`, `o1b`, `o1c` and `m7` ahead of `q5`, `q6`, `q2`, `q4`, `q3`, `q1` (the research's recommendation; no other request is moved).
- b. Keep the order.

Meanwhile: b.

### Q43. Is the request for a richer stop document written?

A new request `stop-document-history-and-stage` (stage 1 of the research plan, about 40 of the 205 calls): a bounded `why --json` field with each blocker's text, the earlier pauses of the unit with their decisions and reasons, a running thread's unit, attempt, time in unit and last verdict, and the cause as one value of a closed set. It touches the stop document that `o1b`, `o1c` and `a3b` also change.

- a. Write it (ENGINE, generic; at most 5 criteria), after `h2a2`.
- b. Do not write it; `o1b` and `o1c` are enough.

Meanwhile: not written.

### Q44. May a model-free supervisor answer pauses by declared rules?

The research finds rules that read only fields the records hold fire on 60 of 174 pauses and give the answer the operator gave on 46 (26 percent); a second tier would add about 18. The governing record `pauses-stay-with-the-person-failures-follow-node-policy` says pauses stay with the person and failures follow a declared node policy; it is `proposed` (Q45). The proposed request `answer-by-declared-rules` records a rule id on each automatic answer, caps their number per thread, never answers an unjudged gate, an exit 5, a widening of tools or a repeated finding, and lists each in the next stop document.

- a. No: pauses stay with the person and with the operator who answers as today; no rule-based answers.
- b. Yes, for the classes a rule file declares, with the guards above (the research's design).
- c. Later: first the defects behind most of the pauses (killed commands, stale generated files, the gap flag, unread answers) are fixed, then ask again.

Meanwhile: a.

### Q45. What is the status of two decision records that requests treat as accepted?

`overrides-never-change-what-verifies-the-work` and `pauses-stay-with-the-person-failures-follow-node-policy` say `proposed` in their status lines and in the index of `plugins/tempergraph/docs/adr/README.md`, while requests (`g4a`, `g4b`, `h2a2`, `d1`, `q4`) and the spec RST-B5 treat them as accepted and a run refuses in their name.

- a. Accept both: the status line becomes `accepted` and the index row follows, at the next landing, as a status and index change only (no body edited).
- b. Accept the first and keep the second `proposed` until Q44 is answered.
- c. Keep both `proposed`; requests stop calling them accepted.

Meanwhile: requests keep treating both as accepted; no file is edited.

### Q46. Are the cost decision points and the ceiling right? (D45, 2026-12-05)

The operator's rule on cost (hand-over, "Rules added 2026-12-05, cost"): a decision point of 20 USD for a light request, 40 USD for a standard one, 80 USD for a large one; past it a run continues only while it converges; a hard ceiling of 100 USD at which the operator stops the run. Your words were "I think we should increase cost cup to 80-100 usd as some tasks are really bigger, evaluate if it will help, apply your recommendations based on analysis"; the evaluation is in "Decided 2026-12-05, the cost ceiling (D45)".

- a. Keep the three numbers as written (20 / 40 / 80, ceiling 100).
- b. Other numbers: give them.

Meanwhile: the rule is in force as written.

### Q47. Are the operator's decisions at the landing of `g4a` right?

Taken by the operator, not asked before: (1) the list that names every spec moved from `overview.spec.md` to `plugins/tempergraph/docs/specs/README.md` and was not compressed in place, which departs from the decision of 2026-12-02 recorded in the request `s1-overview-index` (that request is superseded unless you say otherwise); (2) the wording added to the package's spec rule that allows it; (3) the limit of 3600 s for the outcome gate (`outcome.check_timeout_s`, as for `code.check_timeout_s`).

- a. Confirm all three.
- b. Undo one or more: name them.

Meanwhile: all three stand.

### Q48. Is the stage pull request #385 prepared for merging now?

Preparing it means: the release date of 0.11.0 set, the queue folder removed from trunk, closing keywords for the issues the landings finish. The merge itself stays yours (the permission system refuses it from an agent). The next merge into `main` creates the tag and the release for engine 0.11.0 and starts the PyPI publish, which waits in the environment `pypi`.

- a. Yes, prepare it now.
- b. Wait: say until when or for what.

Meanwhile: not prepared; runs go on.

### Q49. Should `l1` (the typed fields of a loop report) go ahead of `g4b` as well? (D46, 2026-12-05)

You called loop reporting one of the most important features. The order written: `l1` (#473) follows the live requests and `g4b` (#450, part 2) in slot 2 and goes ahead of `q8`, `j1b`, `j1c`, `m7` and the leftovers; `l2` to `l5` follow, interleaved with `j1b` and `m7`. `g4b` makes the gate's limit follow what a command is known to take; it shares no file with `l1`, so the two could also run side by side if a slot is free.

- a. Keep the order as written.
- b. `l1` goes ahead of `g4b`.
- c. Another order: give it.

Meanwhile: a.

### Q50. Is level 2 of the disclosure levels wanted: a person confirms an excerpt before richer content leaves the machine? (D46, `l5`, #477)

The three levels: the typed body (always, no consent wall, as decided on 2026-12-03); a fuller local report printed by one read-only command on the reporter's machine (level 1); richer content (the local text a maintainer would ask for) that leaves the machine only after a person there has been shown the exact excerpt and has confirmed it (level 2).

- a. Level 2 is wanted: `l5` builds the command and the confirmed excerpt.
- b. Not wanted: the typed body and the local command are enough; `l5` builds criteria 1, 2 and 5 only and the maintainer asks the reporter for text by hand.
- c. Later: first read the next 10 reports built by `l1` to `l4`, then ask again.

Meanwhile: c (`l5` is last in the order; it builds the command and the typed default first).

### Q51. Which rule decides when a command waits for the machine's turn? (D47, #437, run `g2`)

The run of `g2` built "every command takes the turn unless its records show it short; a command with no record waits at its first start" (your D40 allowed a first start to wait). The landing review found that a command which leaves no record (the package's `git` and `gh` calls and every script command) then waits at every start, up to 3,600 s behind another run's suite, and a spent wait pauses the run `machine_busy`. The operator decided, under your mandate, not to land the branch as built and to continue it as `g2b`: a command waits only when its records show it long or the repository declares it long (for example a mark on a prefix in `tempergraph.commands.json`, which this repository would put on its test suites); a command with no record and no declaration starts at once; every finished command leaves a duration record.

- a. This (the operator's choice). Trade-off: bookkeeping and quick checks never queue; a long command that nobody declared and the engine has never timed starts beside another run's suite once, and is protected afterwards.
- b. The review's option (c): land the branch as built. Trade-off: every first start is protected, but a `git status` can wait an hour and pause a run, and the preview cannot read git while another run holds the turn.
- c. Declare the SHORT commands instead of the long ones (the review's option b). Trade-off: nothing long goes unprotected, but every repository must list its quick commands and a missed one waits up to an hour.

Meanwhile: a (`g2b` is queued at the front of slot 2).

### Q52. What happens after `proceed` past a reading item with no accepted finding? (D48, #391, run `q7`)

After `proceed` past a reading item with no accepted finding, I adjusted the task so the run names the unread subject in its result and a check fails if the writing step does not account for it (D48); a finding the reading gate rejected is withheld or marked, never passed as an ordinary one. The branch of `q7` is not landed as built and is continued as `q7b`.

- a. This (the operator's choice, recommended: keep). Trade-off: a run cannot report success without saying a subject was never read; one more small run (the earlier 18.26 USD counts).
- b. Land `q7` as built and treat the gap as a follow-up issue. Trade-off: no new run now, but until it is fixed a run can proceed past an unread subject and report success without saying so.

Meanwhile: a (`q7b` is queued).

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
- Merge of a stage pull request (now #385, draft): the permission
  system refuses `gh pr ready` and `gh pr merge` from an agent. The
  orchestrator prepares it (the release date is the merge day, D26)
  and says when it is ready.
