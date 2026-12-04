# Questions waiting on the owner

The single list of everything that waits on the owner, in priority order.

State on 2026-12-04, evening: every item asked up to Q30 is answered (hand-over, "Decided 2026-12-03", "Decided 2026-12-03 and 2026-12-04", "Decided 2026-12-04, later" and "Decided 2026-12-04, gates and delegation"). The open questions of the gate guidance (G1 to G8) and of the delegation note (D1, D2) are answered too. Two actions wait that only the owner can take.

State on 2026-12-04, night: one question is open, Q31 (section A); it holds the launch of `g2` (#437). Two notes for the owner follow it.

- How to answer a later item: reply with ids and choices, e.g. `Q31 a`.
  Options are lettered; a word from the option works too.
- An answered item moves to the decisions table of `HANDOVER.md`
  and is removed here.
- The orchestrator never answers an item itself.
  Until an answer, the line "Meanwhile" is in force.
- Ids are stable: a removed id is not reused. The next free id is Q32.
- Two requests are drafts with open questions of their own, written in
  their files and not asked here until they are next in the order:
  `tasks/e2-engine-provided-delegation.md` and
  `tasks/e3-discovery-readers.md`.

## A. Open questions

### Q31. May a command's first start wait for the machine's turn? (`g2`, #437)

`g1` (#400) has landed: a command already recorded as long waits while another run's long command runs. The landing review found that this leaves most real suite runs unprotected (a first run of a command, a suite run inside 0.8 of its limit, a preview's command, a script command), so two runs' suites still overlap and gates are still staggered by hand. The request `tasks/g2-long-commands-never-overlap.md` closes that. Its criterion 2 lets a command with no record wait for the turn. That reverses one clause of criterion 4 of `g1` ("a command the engine does not know to be long is never made to wait") and the force F5 that the decision record of `g1` gave up (`a-long-command-takes-a-turn-that-every-run-on-the-machine-shares`).

- a. Yes (recommended): a first start may wait, bounded by the same setting as today (`run.command_turn_wait_s`); a run alone on the machine still starts every command at once and its records are unchanged. The run of `g2` writes a superseding decision record; the body of the record of `g1` is not edited. Gain: two runs need no operator staggering, which is the need of #400. Price: beside another run, a short command may wait for a long one (bounded; spent waits pause as `machine_busy`, charged no retry), and a clause the owner's request accepted two days ago is reversed.
- b. No: the clause stays; `g2` is narrowed to what does not make an unknown command wait (a lower or separate threshold for "long", the turn for a preview's and a script's command). Gain: no command waits unless the engine has a record that it is long; no record is superseded. Price: the first suite run of every thread stays unprotected, so the first code gates of two runs started together can still end each other, and staggering by hand stays for them.

Meanwhile: `g2` is held and not launched; slot 2 runs `g3` (#430) and then `q8` (#431). Code and outcome gates of two runs are staggered by hand (workaround named by the landing review, not verified: `--set run.self_check_defer_share=0.5`).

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
