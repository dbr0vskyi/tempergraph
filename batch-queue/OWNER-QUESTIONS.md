# Questions waiting on the owner

The single list of everything that waits on the owner, in priority order.

State on 2026-12-04: every item asked up to Q26 is answered (hand-over, "Decided 2026-12-03", "Decided 2026-12-03 and 2026-12-04" and "Decided 2026-12-04, later"). One item is open, Q27, and it holds no ready request back. Two actions wait that only the owner can take.

- How to answer: reply with ids and choices, e.g. `Q27 a`.
  Options are lettered; a word from the option works too.
- An answered item moves to the decisions table of `HANDOVER.md`
  and is removed here.
- The orchestrator never answers an item itself.
  Until an answer, the line "Meanwhile" is in force.
- Ids are stable: a removed id is not reused.

## A. Loop proposals: the rule set for structural changes (`p1`, #397)

### Q27. The first rule set for structural changes a loop proposal may make

Read `drafts/structure-change-rules.md`: the first rule set for
structural changes a loop proposal may make. Which rules to drop,
change or add before `p1` is built? Recommended: accept as a first
version; it grows through the loop.

You asked for it in your answer to Q24 ("a whole set of rules"). It
has one section per operation (split a step, new unit, route, arm,
artifact, criteria, limits, skill, dynamic adjustment), 87 rules; 52
are stated in the repository today and the rest are marked proposed.
Your example is rule `unit-verifiable-outcome`. `p1` builds the
sections for flow and artifact changes first.

- a. Accept as a first version (recommended): `p1` builds it as it
  stands; later changes come through the loop (a rule, the case that
  showed the need, an acceptance).
- b. Accept with changes: name the rule ids to drop or change, or
  the rule to add.
- c. Hold `p1` until you have read it.

Meanwhile: (a). `p1` is ready and is last in slot 2, so it does not
start soon; what you change before its launch is taken in.

Answer:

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
