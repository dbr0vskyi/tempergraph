# Triage: rd1

## Task

`batch-queue/tasks/rd1-the-loops-session-review-reads-the-turns-of-a-session-on-any-registered-executor.md` (issue #762): the session digest and the full review skip every session that ran on the Antigravity executor as `infra_only`, because the digest rebuilds turns only from one executor's stream shape.

## Acceptance criteria

1. The session digest holds the turns and tool calls of a session on any registered executor whose capabilities say it streams events, read from that session's recorded stream or from the events the run already mapped from it. No executor is named in the generic digest or review code beyond what the registry's capabilities give.
2. A full review of a run with a session on such an executor names that session as a target, as it does a session on any other executor.
3. A session whose stream holds nothing the digest can read is skipped with a reason of its own (not `infra_only`). `improve review show` and the review record name that reason and the session's executor.
4. `infra_only` keeps its meaning: a session with no turns because it held only infrastructure (for example a timed-out start).
5. Tests, model-free, each failing at the base: a recorded antigravity stream fixture gives a digest with its turns and tool calls; a full review plan names that session as a target; a stream the digest cannot read gives the new skip reason with the executor; a Claude-shaped stream gives the same digest as today.
6. Every changed behaviour has a spec behaviour with an acceptance criterion a test can decide; ids are numbered on with each spec's own prefix; each spec stays within 30,720 bytes and 400 lines.

## Intent

- Goal: the improvement loop reviews every session whose executor streams events, whichever executor it is, and says plainly why a session it cannot read was left out.
- In scope: the digest's turn reading (`turns()` in `improve/digest.py`) for any executor that declares `streams_events`; the full-review plan's choice of targets and its skip reasons (`improve/review.py`, the same skip in the signals plan); a new skip reason that carries the executor, shown by `improve review show` and the review record; the spec edits, tests with an antigravity stream fixture, and one changelog note.
- Out of scope: judges on the antigravity executor (#90), what the review lenses look for, the review's money caps, costs of antigravity sessions, any live agy session in a test.
- Assumptions:
  - A1: the session's recorded `activity.jsonl` (the events the run already mapped) holds the antigravity turns and tool calls, so the digest can read them without a second stream parser. If wrong: the generic digest needs a per-executor stream reader selected through the registry and the plan grows.
  - A2: the new skip applies in both the full plan and the signals plan, as `infra_only` does today. If wrong: the signals plan keeps a skip with no reason of its own and SRV-B16 is left as is.
  - A3: the changelog note goes in the unreleased version file (0.14.0 is the highest present; the code step reads the base for the unreleased one). If wrong: the release-content test fails and the note moves.

## Existing documents

- `plugins/tempergraph/docs/specs/session-review.spec.md`: SRV-B11 (session digest, reads `activity.jsonl`, `raw.jsonl` only for turn boundaries and usage; says nothing of executors), SRV-B15 (plan record with `skipped[]` reasons `saturated`, `budget`, `not_captured`, `pruned`, `infra_only`, `provider`; `infra_only` scenario for a `slow_host` timeout), SRV-B9 (no capture, no review), SRV-AC1. 
- `plugins/tempergraph/docs/specs/executor-antigravity.spec.md`: the antigravity executor declares `streams_events` and `reports_actions` true; says nothing of the digest.
- `plugins/tempergraph/docs/specs/run-events.spec.md`: EVT-B4/EVT-AC3, events mapped from an executor that declares `reports_actions`.
- `plugins/tempergraph/docs/specs/executor-interface.spec.md`: capability declarations (listed by the capability list; the registry capabilities are the source for criterion 1).
- `plugins/tempergraph/docs/specs/engine-workflow-boundary.spec.md`: architectural; engine holds no identifier a package declares.

## Architectural behaviours

- EWB-B2: meets. The task names an executor, not a workflow package, and asks that generic code name none beyond the registry's capabilities; no package identifier is added.

## Uncertainties

- U1 names: what is the new skip reason called and what fields does the skipped row carry for the executor? Shapes SRV-B15's list of reasons and the record readers (`improve review show`). Route: owner
- U2 existing behaviour: which executors' sessions hold turns in `activity.jsonl` but not in a Claude-shaped `raw.jsonl`, and does `_from_raw` on a non-Claude stream yield zero turns or wrong turns? Shapes whether the digest reads the journal first or a per-shape reader. Route: code
- U3 existing behaviour: does the digest's `executor` field exist for every session so the skip row can name it? Shapes SRV-B11 and the skip row. Route: code
- U4 terms: "holds nothing the digest can read" (criterion 3) against `infra_only` (criterion 4): what separates a session with no events from an unreadable stream with events? Shapes the two skip conditions. Route: code
- U5 limits: the digest's `turns` count for a session whose stream gives tool calls but no turn boundary. Detail of how turns are counted for such streams. Route: plan

## Gaps

- G1 spec update: the digest reads turns and tool calls of a session on any executor whose capabilities say `streams_events`, from the recorded stream or the mapped events, and names no executor. Owner `plugins/tempergraph/docs/specs/session-review.spec.md` (SRV-B11). Searched `docs/specs/` for "streams_events", "digest" and "turns": SRV-B11 names `activity.jsonl` and `raw.jsonl` but no executor rule. Findable
- G2 spec update: the skip reasons of a plan and their meaning, with a new reason that names the executor; `infra_only` meaning only infrastructure. Owner `plugins/tempergraph/docs/specs/session-review.spec.md` (SRV-B15). Searched for "infra_only" in `docs/specs/`: SRV-B15 lists it and one scenario, no definition. Findable
- G3 existing behaviour: `review.py` skips a session with no digest turns as `infra_only` in the full plan and the signals plan, and `improve review show` prints the skipped rows. Owner `plugins/tempergraph/docs/specs/session-review.spec.md` (SRV-B15, SRV-B23). Searched `src` for "infra_only": review.py lines 329, 350, 393; read them. Findable
- G4 decision needed: the name of the new skip reason and the executor field (U1). Owner decision

## Owner decisions

- G4: What is the new skip reason called, for a session whose stream the digest cannot read?
  - Options: a) `unreadable_stream`; b) `no_readable_turns`; c) `unreadable`
  - Default: a
  - If wrong: one rename across the spec, code, tests and changelog, and readers of review records written meanwhile keep the old name
- U1: Which field carries the executor on a skipped row?
  - Options: a) `executor`, beside `session_key` and `reason`; b) `detail` holding the executor as text
  - Default: a
  - If wrong: the record shape is renamed in the spec, the code and `improve review show`

## Route

- Deliver: code
- Route: discovery
