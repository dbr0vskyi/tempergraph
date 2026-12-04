# Questions waiting on the owner

The single list of everything that waits on the owner, in priority order.

State on 2026-12-04, evening: every item asked up to Q30 is answered (hand-over, "Decided 2026-12-03", "Decided 2026-12-03 and 2026-12-04", "Decided 2026-12-04, later" and "Decided 2026-12-04, gates and delegation"). The open questions of the gate guidance (G1 to G8) and of the delegation note (D1, D2) are answered too. No question is open. Two actions wait that only the owner can take.

- How to answer a later item: reply with ids and choices, e.g. `Q31 a`.
  Options are lettered; a word from the option works too.
- An answered item moves to the decisions table of `HANDOVER.md`
  and is removed here.
- The orchestrator never answers an item itself.
  Until an answer, the line "Meanwhile" is in force.
- Ids are stable: a removed id is not reused. The next free id is Q31.
- Two requests are drafts with open questions of their own, written in
  their files and not asked here until they are next in the order:
  `tasks/e2-engine-provided-delegation.md` and
  `tasks/e3-discovery-readers.md`.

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
