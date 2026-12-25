# A named duplicate binds on any close, and no count holds a sighting back

Status: proposed. The operating agent proposes it; the owner has not decided it.

Stands beside [`loop-reports-go-upstream-by-default-in-a-published-form-behind-a-gate`](loop-reports-go-upstream-by-default-in-a-published-form-behind-a-gate.adr.md): a loop issue carries no bound of comments a day; that record names a bound among what limits one fault filing many times.

## Context

This record replaces [`a-closed-loop-issue-mutes-its-fingerprint-or-links-a-regression`](a-closed-loop-issue-mutes-its-fingerprint-or-links-a-regression.adr.md) whole, replaces [`a-close-as-a-duplicate-mutes-a-loop-issues-cause`](a-close-as-a-duplicate-mutes-a-loop-issues-cause.adr.md) whole and replaces [`a-duplicate-close-binds-a-cause-to-the-issue-its-comment-names`](a-duplicate-close-binds-a-cause-to-the-issue-its-comment-names.adr.md) whole. All three decide what follows a closed loop issue, and three of their rules change: a named duplicate is read on a close as a duplicate only, never from an agent's comment, and an issue gets at most one comment a day. So a close as not planned or completed that names the repeated issue is not heard, later sightings are muted or open a second issue, and the bound hides how often a fault returns. The owner asks for matching by cause and for no numeric limit (task `dc1`).

## Current state

- With no open issue of the cause, a close as not planned or as a duplicate mutes for `mute.days`, a close as completed opens a new issue that links the old one, and any other close opens a new issue: `plugins/tempergraph/engine/src/tempergraph/improve/filing.py` lines 1954-1977.
- The loop reads `duplicate of #<n>` only from a close as a duplicate, in the newest comment of a person that holds it: `filing.py` lines 1957-1973 and `plugins/tempergraph/engine/src/tempergraph/improve/bindings.py` lines 162-173.
- A comment that starts with the agent marker line or holds a hidden line of the loop is not a person's: BND-B15, `bindings.py` lines 38-52.
- A comment's author is a person when the host gives an owner, member or collaborator not classed as a bot, and no write permission is read: BND-B14, `plugins/tempergraph/engine/src/tempergraph/improve/codehost.py` lines 83-94, `dc1-commenter-write-access.rsrch.md` F1.
- One issue gets at most `seen_again.max_per_issue_per_day` comments a UTC day, 1 by default, and the rest are recorded `comment_capped`: `plugins/tempergraph/engine/src/tempergraph/improve/params.py` line 36 and `filing.py` lines 2019-2021.
- The loop edits one comment per cause on its own open issue, with a count and the units: `filing.py` lines 2003-2052 and 1295-1313.
- The learned target is kept in `filing-bindings.json` of the state root: BND-B8.

## Forces

- C1 (constraint): reads are REST by list argv, with no search and no GraphQL. Source: SEC-B7, ISS-B9
- C2 (constraint): only an account with standing (owner, member or collaborator) steers the loop. Source: OUT-B25
- C3 (constraint): no sighting is held back by a count, and no new numeric limit is added. Source: the task `dc1`
- C4 (constraint): a record and a comment hold ids, numbers and times, no text of a run or of a person. Source: ISS-B10
- F1: a person's "duplicate of" is honoured however the issue was closed.
- F2: one place shows one fault, how often it returns and since when.
- F3: an issue is not filled with a comment for every sighting.
- F4: the closes made so far bind as they are, on a machine that never saw them.
- F5: a wrong binding is easy to see and to end.
- F6: a comment names a target only when its author may write to the repository, as the task's third criterion words it.
- F7: a binding is decided with the reads the loop makes today, also on a repository where this machine has no push access, as that of an upstream report.

## Options considered

### A. Bind on the words under any close, and edit one comment (chosen)

How it works: the newest comment of a person or an agent with standing that names a duplicate binds the cause to that issue whatever the close reason; each sighting edits one running comment of that issue, with no bound.
For: F1, F2, F3, F4, F5, F7. Against: a close as completed or not planned with the words gives up its regression link or mute, and F6 is met only as far as standing means write access.

### B. Keep the reason, and ask a person to close as a duplicate

How it works: only a close as a duplicate reads the words, as today, and the guide says to use it.
For: no new comment is read (F5). Against: F1, and the closes already made as not planned stay muted (F4).

### C. Comment on every sighting

How it works: no bound and a new comment each time.
For: F2. Against: F3.

### D. As A, and count only an account the host gives write access

How it works: before a comment names a target, the loop reads the permission of its account (`dc1-commenter-write-access.rsrch.md`, F2) and counts it only at `write` or `admin`.
For: F6, F5. Against: F7, since it adds a read for each naming account, one whose caller requirement the host does not state (same note, F4 and F5): where it is refused, a named target cannot be decided.

## Decision

We will take option A.

1. A named duplicate binds. When no open issue of a cause takes the sighting, the cause's closed issue is read for `duplicate of #<n>` whatever its close reason, none included. The newest comment that holds the words decides, the first number written in it. A comment counts when its account is an owner, member or collaborator: a person's (not classed as a bot), or an agent's that starts with the agent marker line; a comment of the loop never counts. This standing stands for write access, so a read-only member or collaborator counts too.
2. A close that names no target keeps its reading. With no matching issue open, the matching issue closed most recently decides: not planned, or a duplicate, mutes for `mute.days` (30, provenance `default_no_data`, from the close time the host gives); completed opens a new issue that names it a possible regression, at any age, a link only; any other reason or none opens a new issue with no link and no mute; a read of closed issues that fails twice keeps the create waiting (ISS-B6). An open issue wins over any closed one, so reopening ends a mute.
3. The target takes the sighting while it is open, and a closed target decides as a closed loop issue does, whatever its comments say. A number that is the closed issue itself, a pull request or no issue binds nothing. Reopening the closed issue ends the binding.
4. The learned target is kept in a record of the state root, keyed by repository and cause, holding numbers and times only, and replaced from the host when the closed issue changes.
5. No count holds a sighting back: a state root keeps one comment on an issue, which each of its sightings edits, with no bound a day.

## Decision rationale

- C1: the same two REST reads. C2: only standing accounts are read. C3: the bound goes and nothing takes its place. C4: the words are read for a number and never kept.
- F1: met for every close reason and for agents that write for the owner. F2: met by the one comment that counts. F3: met, since an edit adds none.
- F4: met: comments already written bind, and a machine with no record reads the host.
- F5: met in part: a `bound` result names the target and its comments say how to end it, but a wrong number binds until a reopening or a newer comment.
- F6: given up in part: a read-only account can name a target; closing this costs option D's read.
- F7: met, no read is added.
- The regression link and the mute of a close that names a target are given up, since the person said where the fault is tracked.
- Item 4 saves reading an unchanged closed issue's comments and marks the first learning for the results.

Item 2 keeps the replaced records' reasons:

- Not planned and completed are the reasons `CONTRIBUTING.md` asks a person to choose between, so one gesture teaches the loop.
- A duplicate close says the fault is tracked elsewhere; a new issue would ask for the same close again.
- A completed close keeps the history in view as a "possible" regression, for a person to judge. Another reason says nothing.
- 30 days is the pattern rule's window (SIL-B3), so an issue after a mute rests on later runs; 7 would bring a declined fault back weekly and 90 has no data.

## Consequences

- A sighting of a bound cause reaches the named issue, also after a close as not planned or completed.
- `comment_capped` and the bound's parameter are gone; an issue grows by at most one comment of the loop for each state root.
- A read-only member or collaborator can bind a cause, which is wider than the task's wording of write access.

## Risks

- A comment such as "not a duplicate of #5" names issue 5. Limited by: only standing accounts' comments on a closed loop issue are read; reopening it ends the binding. Noticed by: the `bound` result and the comment on the named issue.
- A read-only member names a target. Limited by: it is an issue of the same repository, whose comment says where it comes from. Noticed by: the same result.
- A frequent fault edits one comment many times. Limited by: one comment per issue and state root, and an edit adds no timeline entry. Noticed by: the comment's count and the filing's results.

## Assumptions

- A1: the standing accounts that write the words are ones the owner trusts to name a target. Check: read the permission of each account a binding came from. If wrong: an account that may not write decides where sightings go, and only option D meets the task's wording.
- A2: people and agents who close loop issues as duplicates write `duplicate of #<n>`. Check: count `bound` against `muted` results over a month. If wrong: such closes mute as before.
- A3: a `#<n>` in a comment names an issue of the same repository. Check: none, the form is repository-local. If wrong: a comment reaches an issue nobody meant.

## Revisit when

- The code host's REST answers for an issue or its timeline hold the target of a duplicate close.
- A person reports a comment sent to an issue the closing comment did not mean.
- A binding comes from an account that holds read only.
