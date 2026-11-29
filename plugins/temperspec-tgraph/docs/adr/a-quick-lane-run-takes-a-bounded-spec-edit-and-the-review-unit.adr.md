# A quick-lane run takes a bounded spec edit and the review unit

## Context

The quick lane (triage, then the code step, with no discovery and no plan) refuses a fix that adds one behaviour and one criterion to a spec and touches the files a version rule requires, and it ends with no reader other than the session that wrote the change. The owner has decided that the lane stays the lane of no plan and a small amount of change, which may include a small change to specs, that a reader that did not write the change reads it, and that the files a version rule requires do not count against its file limit (`batch-queue/tasks/i83.md`). This record replaces [the decision that a quick-lane run takes no review](a-quick-lane-run-takes-no-review.adr.md), whose reason was that the lane's size limits were the bound.

## Current state

- The lane's limits, 3 acceptance criteria, 2 code files and 200 changed lines, sit in one constant (`workflow/temperspec/specfmt.py`, line 48); the triage check applies the first two and refuses `quick` for any gap row (same file, lines 604-629).
- The code gate's measure fails any changed spec or decision record, any code file the note does not name, more than 2 code files and more than 200 changed lines (`workflow/temperspec/checks.py`, lines 1684-1709).
- The version rule adds the constants file, the project file, the plugin manifest, the release file and a change note to a change, so a task of one or two code files measured six or seven and was refused (`batch-queue/tasks/i83.md`, line 7).
- The join sends a quick run past the review to the outcome gate (`workflow/temperspec/routing.py`, lines 306-311; [the earlier decision](a-quick-lane-run-takes-no-review.adr.md)).
- The review is one unit with one findings document, five `ts-rev-*` criteria and a loop budget of 1 (`workflow/temperspec/__init__.py`, lines 315-326), and a blocking finding on a file the change does not touch goes to `plan` (`workflow/temperspec/review.py`, lines 294-301; IRV-B10).
- The reader is handed the change, a file list and the numbered criteria (IRV-B3, IRV-B4, IRV-B20), and a unit's model and effort are fixed when the workflow is built (`workflow/temperspec/__init__.py`, lines 147-149).
- The declaration of regenerations is read by this package alone and ignores keys it does not know (`workflow/temperspec/regeneration.py`, lines 50-74).

## Forces

- C1 (constraint): a quick-lane run has no discovery and no plan, and a task that needs either leaves the lane for good. Source: `rules/task-notes.rule.md` (The quick lane); `ts-tri-route` in `docs/specs/triage.spec.md`
- C2 (constraint): the quick lane's review is built as the review of the other lanes is: a reader that did not write the change, given the change and the criteria, independent by its inputs and its session record. Source: the owner, `batch-queue/tasks/i83.md`; [the decision on independence](review-independence-is-held-by-inputs-and-the-session-record.adr.md)
- C3 (constraint): no engine file changes and the engine names no workflow. Source: `batch-queue/tasks/i83.md` (out of scope); [the engine names no workflow](../../../tempergraph/docs/adr/the-engine-names-no-workflow.adr.md)
- C4 (constraint): the files a version rule requires do not count against the file limit. Source: the owner, `batch-queue/tasks/i83.md`
- F1: a fix of one behaviour, one criterion and one code file, with its version files, costs a triage, a code and one reader session
- F2: a defect that every gate passes is found by a reader that did not write the change, and here one session writes the spec edit and the code that must agree with it
- F3: a review is paid on every run that takes it, whatever the change's size
- F4: the limits have one measured run behind them, so each number is held in one place and is easy to change
- F5: one findings document, criteria set, loop budget and pull request listing are fewer things to keep true than two

## Options considered

### A. Leave the lane as it is

How it works: no spec edit, the version rule's files count as code files, no review.
For: nothing to build or keep true (F5). Against: the measured task runs the full lane (F1); a quick change is read by no other session (F2).

### B. A bounded spec edit and bookkeeping files, still no review

How it works: the lane allows a spec edit inside numeric limits, leaves declared bookkeeping files out of its file count and keeps skipping the review.
For: F1 at the lowest cost per run (F3). Against: the code and the spec edit that must agree are written by one session and read by no other (F2).

### C. As B, with a review unit of its own for the lane

How it works: a second review unit, with its own prompt, findings document and checks, sized by itself.
For: F1 and F2, and a cheaper tier for this reader is possible (F3). Against: a second findings document, criteria set, loop budget and pull request listing to keep alike (F5).

### D. As B, with the existing review unit

How it works: the join sends a quick run to the existing unit; its `before` script writes one more input for that run, its one prompt gives the brief for a run that has it, and every blocking finding of that run goes back to the code step.
For: F1, F2 and F5, with C1 to C4 held. Against: the review is paid on every quick run at the model and effort of every other run (F3).

## Decision

We will take option D. A quick-lane run may edit at most 2 spec files, adding or rewording at most 2 behaviour ids and 3 criterion ids, removing none, changing at most 30 spec lines, adding or removing no spec file and changing no decision record; the files its note names are the only files it changes. A repository may declare bookkeeping paths in its regenerations file; they are left out of the lane's count of code files and of its test that the note names each changed file, and their lines still count toward the 200. Every run that passes the code step and the regeneration goes to the one review unit, which hands the reader of a quick-lane run the lines of the note's Change section and sends every blocking finding of that run to the code step.

## Decision rationale

C1 is met: the lane still has no discovery or plan, and a run over a limit leaves it for good. C2 is met: the reader, its inputs, findings document and session check are those of the other lanes, plus one input that holds the note's Change section and nothing else of the note. C3 is met: nothing in the engine changes, because one prompt holds the brief for both cases. C4 is met for the file count; the lines of those files still count, so the exemption cannot carry a large change. F1 is met: a triage, a code and a reader session. F2 is met: the reader checks each criterion and each edited spec line against the code. F3 is given up: every quick run pays for a review at the model and effort of every other run, and a cheaper tier by lane needs a second unit or an engine change. F4 is met: each number is held once, in the constant that the triage check, the code gate and the rule's table read, and the numbers are the owner's first values, about twice the measured case (1 behaviour, 1 criterion, 1 file, about 10 lines) with one criterion more because a behaviour may need two. F5 is met: one document, one set of criteria, one budget, one listing.

## Consequences

A quick run with a one-behaviour spec edit and a version bump goes through triage, code, regeneration, one review and the outcome gate, and the outcome gate's spec checks and the reader read its spec edit. The pull request lists the review's findings that block nothing, as for every other lane. The triage check, the code gate, the rule's table, the README and the prompts state the same numbers, and a test reads them against the constant.

## Risks

- The review costs more than the change it reads. Limited by: the brief's reading bound for a quick run and the loop budget of 1. Noticed by: the live run that compares the lane's cost with the standard lane's.
- The limits are wrong. Limited by: a run over a limit goes to triage and is planned, and the 200 lines and 2 code files bound a limit set too high. Noticed by: the share of quick runs that the code gate sends back to triage.
- The scope input weakens independence. Limited by: it holds only the Change section's lines, and the prompt and values hold no code report, earlier judgement or session. Noticed by: `ts-rev-session` failing for a reader that opened a hand-over document.
- A finding that needs a plan can only go back to the code step. Limited by: a second blocking review pauses the run for the owner (IRV-B13). Noticed by: pauses at the review in quick-lane runs.

## Assumptions

- A1: twice the measured case covers the usual fix that fits the lane. Check: the share of quick runs sent back to triage. If wrong: those runs lose a code session and are planned.
- A2: the reader needs only the change, the criteria, the Change section and the repository to judge a quick run. Check: blocking findings the owner calls wrong, and defects the review missed. If wrong: false blocking findings send runs back to the code step and then to a pause.
- A3: a repository's bookkeeping list stays to the few files a version rule requires. Check: the list in each declaration. If wrong: a long list lets a wider change through the file count, and only the 200 lines bound it.

## Revisit when

- A recorded run of the quick lane shows a review that cost more than the run's code session.
- More than half of the quick runs recorded are sent back to triage by the code gate.
- The engine lets one unit take its model and effort from the route.
