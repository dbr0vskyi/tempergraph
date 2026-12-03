# Triage: f1b

## Task

`batch-queue/tasks/f1b-notice-and-listing.md` (issue #367, slice 2): every report the loop sends to another repository comes with a non-blocking notice, one verb lists the machine's reports (sent, waiting, withheld), and a final exit's output names what it sent, with links.

## Acceptance criteria

1. Every report sent to a repository other than the run's is accompanied by a notice, at every such send and not once for a machine: what a report holds, the tracker it went to, that the issue or comment is authored by the code-host account signed in on the machine, the verb that lists reports, and how to switch to `review` or `off`. The notice never waits for input and never delays or stops a send, an exit or a run, is the same for every kind of caller, and a person who was not at the exit can still read it afterwards, in text and in a `--json` form. A fixture with two exits that each send upstream shows the notice twice.
2. One verb lists the reports of the machine, newest first: for each, sent, waiting or withheld (with the reason), new issue or comment, the target, the issue number and link when sent, the cause and the time. Text and `--json` forms hold the same facts; the verb writes nothing to a code host.
3. The exit output of a final exit names each report sent at that exit with its link, and the number waiting and withheld, in the words of the listing.
4. The behaviours are stated in the engine's specs within their byte budgets, the guide `improving-workflows` shows the notice text and the verb, each new test carries the id of the criterion it proves, and the engine suite, `ruff check src tests` and `mypy` pass.

## Intent

- Goal: a person can see, without having been at the exit, what the improvement loop reported from their machine and under whose account, so that visibility replaces consent (owner decisions of 2026-12-02 and D5).
- In scope: a fixed notice at every upstream send (text and `--json`, readable afterwards); one read-only listing verb under `improve`; the final exit's output naming sent, waiting and withheld reports; spec behaviours, the `improving-workflows` guide and tests for these. Engine only.
- Out of scope: grading and the grade column (`f4b`); sending or dropping entries and the `review` mode itself (`f5`); any workflow package; any consent step or blocking prompt.
- Assumptions:
  - A1: the `review` and `off` modes the notice points to exist, or exist by the time this merges (`f1a`, `f2a`). If wrong: the notice's switch instructions name modes that do not exist and the text and its behaviour are rewritten.
  - A2: "a repository other than the run's" is judged by comparing the target tracker with the run's own repository. If wrong: the set of sends that get a notice changes and the behaviour is rewritten.
  - A3: the existing result records and the outbox hold enough facts (cause, time, target, link) for the listing. If wrong: a new record or field is needed, which widens the change.
  - A4: the listing is a new `improve` action, not a change to `improve outbox list` (CLI-B21). If wrong: CLI-B21 is reworded instead.

## Existing documents

- `plugins/tempergraph/docs/specs/engine-cli.spec.md`: CLI-B21 to CLI-B26 list and clear the outbox (waiting entries only); no verb lists sent or withheld reports.
- `plugins/tempergraph/docs/specs/loop-filing-state.spec.md`: LFS-B5 to LFS-B7 state the filing state and its source at an exit; no notice.
- `plugins/tempergraph/docs/specs/loop-summary-and-review-retries.spec.md`: SIL-B22, SIL-B52 to SIL-B54 state the loop's summary and how the exit filed; no sent-report links or waiting and withheld counts in the listing's words.
- `plugins/tempergraph/docs/specs/loop-issue-cap.spec.md`: ICAP-B5, ICAP-B13 say how a create over the cap waits in the outbox and is delivered.
- `plugins/tempergraph/docs/specs/security.spec.md` (SEC-B9) and decision record `the-engine-names-no-workflow`: named by the task as checked; the notice must name no workflow.
- A search for "notice", "own account", "authored by" in `plugins/tempergraph/docs/specs/` found only unrelated notices (resume, stop requests).

No spec in `.tempergraph/capabilities.md` is marked `Kind: architecture`, so there is no Architectural behaviours section. I read no accepted decision record that a criterion contradicts.

## Uncertainties

- U1 goal: where is the notice shown, given that the send happens in a background job after the exit output is printed (loop summary, `status`, `attention`, the listing)? Shapes which behaviours are written and in which specs, since criterion 1 requires that a person who was not at the exit can read it. Route: code
- U2 terms: what is a "withheld" report and what are its reasons (cap, held, dry run, binding unreadable, mode `off`)? Shapes the listing's states and criterion 2's "with the reason". Route: docs
- U3 data: does a report that went to the outbox and was later delivered count as one entry, and does a dry-run draft count as a report? Shapes the listing's rows. Route: code
- U4 actors: "the same for every kind of caller" — does this mean person, agent and CI (caller provenance), with no variation of text or behaviour? Shapes the notice rule. Route: docs
- U5 names: the verb's name and place (`improve reports`, `improve sent`, or a view of `improve outbox list`), and whether `f4b`'s grade column is already merged. Shapes the CLI behaviour and its ids. Route: code
- U6 limits: how many reports does the listing show by default and is there a bound or a filter? The task states none. Detail of the listing. Route: plan
- U7 life cycle: what does the listing show when no report was ever sent (empty state), and for reports made before the notice existed? Detail. Route: plan
- U8 failures: what does a send do when the notice cannot be written (unwritable store)? Criterion 1 says the notice never stops a send; the failure path is not stated. Shapes whether a behaviour is written for it. Route: code
- U9 terms: "in the words of the listing" (criterion 3) — are the exit output and the listing meant to share one phrase source? Detail. Route: plan

## Gaps

- G1 spec gap: a notice at every upstream send (content, never blocking, same for every caller, readable afterwards in text and `--json`). The owning capability is `loop-filing-state.spec.md`. Searched `plugins/tempergraph/docs/specs/` for "notice", "own account", "authored by", "signed in": nothing about reports. Findable
- G2 spec update: a verb listing every report (sent, waiting, withheld), newest first, read-only. `engine-cli.spec.md` CLI-B21 lists only waiting outbox entries. Findable
- G3 spec update: the final exit output names sent reports with links and the waiting and withheld counts. `loop-summary-and-review-retries.spec.md` SIL-B52 to SIL-B54 state how the exit filed and the held counts, not the sent links. Findable
- G4 existing behaviour: the code host write is made with the engine user's own sign-in, and the result records and the outbox hold what was sent (`improve/codehost.py`, `cli/improve.py:131,459-474`); no spec states which facts a sent report leaves behind. Owner capability: `loop-filing-state.spec.md`. Searched the specs for "sign-in", "codehost", "sent": no behaviour. Findable

## Owner decisions

None

## Route

- Deliver: code
- Route: discovery
