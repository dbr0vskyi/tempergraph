---
paths:
  - "**/*.adr.md"
---

# Decision record

A decision record says why: the problem, what exists today, the forces that pull on the choice, the options measured against them, the one chosen and what follows from it, for one decision that affects structure, is costly to change, or will be questioned later. One decision per record.

## Structure

The example below is also installed as the fill-in template `docs/templates/decision.template.md`, generated from this file. Change this rule, never the template.

The sections run in the order a decision is reasoned, so the options are weighed before the choice is written: options written after the decision tend to be built to lose. The title already tells the reader what was decided.

```markdown
# <The decision in a few words>

## Context

The problem, and why it needs deciding now. A new record has two relations to an accepted one, and no third relation. A record stands beside an accepted one when each of the two records carries a pointer line that names the other by path. A record replaces it whole when it says `replaces` or `supersedes` followed by a link or a code span, and restates what still holds.

## Current state

What exists today, each sentence with a path, a link or an id. `Nothing exists yet.` when that is the case.

## Forces

- C1 (constraint): what every option must satisfy. Source: the spec id, document, file or person it comes from
- F1: what pulls one way
- F2: what pulls the other

## Options considered

### <Option A>

How it works: one to three sentences on what would be built or changed.
For: … (F1). Against: … (F2).

### <Option B>

How it works: …
Against: breaks C1.

## Decision

We will ...

## Decision rationale

Why this option over the others, answering each force by its id: met by the chosen option, or given up and why.

## Consequences

What becomes easier and what becomes harder.

## Risks

- <What could go wrong>. Limited by: … Noticed by: …

## Assumptions

- A1: what was taken as true without being checked. Check: how it could be checked. If wrong: what it costs

## Revisit when

The event or measurement that reopens the decision.
```

## Rules

- The record holds the decision and its reasons. It links the specs it affects by path or id and restates none of their behaviours.
- `Current state` holds facts only, and every sentence cites the code or a document by a path, a link or an id, so that a reader can check it and the writer has read the code before proposing. `Nothing exists yet.` is the whole section when nothing does.
- `Forces` is one list, constraints first. A constraint (`C1`, `C2`, …) is a force no option may trade away, and it names its source after `Source:`; one with no source is an assumption and goes under `Assumptions`. Every other force (`F1`, `F2`, …) is something an option can do better or worse. The ids are local to the record.
- At least two options are compared under `Options considered`, each under its own `###` heading with a `How it works:` line and its `For:` and `Against:` in terms of the forces, citing their ids. The chosen option is one of them, described like the others. Each option is one a competent person would defend; doing nothing counts when it is plausible. An option that breaks a constraint is set aside in one line.
- `Decision` names the chosen option.
- `Decision rationale` answers every force by its id: met by the chosen option, or given up and why. A table of forces against options is allowed.
- `Consequences` are what follows for certain. `Risks` are what may follow: each carries what limits it (`Limited by:`) and how it would be noticed (`Noticed by:`). `None known.` is a valid `Risks` section, written after the risks were looked for.
- `Assumptions` lists what was taken as true without being checked, each with an id, how it could be checked (`Check:`) and what it costs if it is wrong (`If wrong:`). `None.` is a valid section. An assumption whose cost is high is a candidate for `Revisit when`.
- `Revisit when` names something observable: an event or a measurement, never "if needs change".
- A `Revisit when` line the audit can watch is written in one of these forms, one per line: ``Live check `L-12` has a result``, `Issue #12 is closed`, `` `prompts/plan.md` chars above 12000`` (or `prohibitions`, `reasons`, `prohibitions_per_reason`, `goal_branch_share`; `above`, `below`, `at or above`, `at or below`), `The engine version moves`, `Claude Code version reaches 3.0.0`. Any other line is kept, and `tempergraph audit decisions` lists it as not machine-readable.
- A position that turns down a capability of a tool or a framework the project uses (a flag, a feature, a mode) is a decision, and gets its record, so the reason can be checked when the tool changes.
- A small decision fills each section with one line. The sections are a checklist of thought, not a quota of text. A record is at most about 10 KB; a longer one holds two decisions.
- A decision that only a person can take is not taken by a step. Write it as an open question in the hand-off, with the options and what each would mean, and do not write a record for it.
- The body of an accepted record is not edited: no section is added, rewritten or brought to a newer form, also when a spec later states its rules or the code moves on. Other documents cite the record as it was accepted, and an edit to it makes each of them a claim nobody checked.
- When a spec takes over the rules of an accepted record, the record gains one pointer line directly under its title that names the spec by path, and nothing else in it changes. When the decision itself changes, a new record replaces it.
- A new record has two relations to an accepted one, and no third relation. It stands beside it when it only draws a boundary the accepted record did not address: each of the two then carries a pointer line directly under its title (or directly under a pointer line it already holds) that names the other by path. It replaces it whole when it changes any part of that record's decision: it then restates every part that still holds, so that it is read without the replaced record, and the replaced record gains only a pointer line to the new one. A record never overrides another in part.
- A record that replaces an earlier one says so in its `Context`: `replaces` or `supersedes` directly followed by a link or a code span that names the earlier record. The words `the record` may stand between. A record that does not replace a record it names says `does not replace`; `replaces` or `supersedes` after `neither`, `nor` or `never` is not read as a replacement either.
- A record counts as accepted when the run's base branch holds it and no other record there replaces it. A record replaces only the record named by a link or code span directly after `replaces` or `supersedes` in its `Context`; a record it says it does not replace, a record its `Context` names otherwise and a record listed in a table stay accepted. Two records whose pointer lines name each other are both accepted, whatever their `Context` says. A record's own status text is not read, so a repository whose records carry no status uses this rule. A record that a branch other than the base holds is not accepted: a record on another branch is not accepted until the base branch holds it.
- A spec states what is verified, a decision record gives the reason for it, and a record that another record replaces is read as the reason for an earlier decision and never as a requirement.
- A change of decision lands with its spec change. Whoever writes a record that replaces another changes, in the same run or the same change, every spec that names the replaced record by path: the spec states the decision as the new record gives it and names the new record, not the replaced one. The specs never hold both readings.
- The file name is a slug of the decision, or the task id and a topic. Never a claimed "next number".
