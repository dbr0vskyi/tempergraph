---
task: h2e
complexity: complex
status: planned
specs: [plugins/tempergraph/docs/specs/repeated-block-pause.spec.md, plugins/tempergraph/docs/specs/criterion-cannot-be-met.spec.md, plugins/tempergraph/docs/specs/criteria-stay-as-stated.spec.md, plugins/tempergraph/docs/specs/gate-and-human.spec.md, plugins/tempergraph/docs/specs/judge-and-verdict.spec.md, plugins/tempergraph/docs/specs/stop-document-bound.spec.md]
---

# Plan: a repeated block pauses once, a judge can say a criterion cannot be met, no run changes a criterion

## 0. Hand-off

- Triage note: `plugins/tempergraph/docs/tasks/h2e.triage.md`; hand-off: `plugins/tempergraph/docs/tasks/h2e.handoff.md`
- Specs read: `plugins/tempergraph/docs/specs/repeated-block-pause.spec.md`, `plugins/tempergraph/docs/specs/criterion-cannot-be-met.spec.md`, `plugins/tempergraph/docs/specs/criteria-stay-as-stated.spec.md`, and HUM-B15, HUM-B17 and HUM-AC12 of `plugins/tempergraph/docs/specs/gate-and-human.spec.md`. FRC-B19, FRC-B20, FRC-AC19 and FRC-AC20 of `plugins/tempergraph/docs/specs/friction-causes.spec.md` were opened to check the friction fixtures (the previous review's note): they already use two criteria for a spent loop budget and say only "a pause" for a repeated judge block, so they stay true and need no edit.
- Extra files opened beyond the reading list: `plugins/tempergraph/engine/src/tempergraph/compiler/state.py` (where the run's channels and reducers are, for the memory), `plugins/tempergraph/engine/src/tempergraph/improve/causes.py` (how a pause reason becomes a finding) and the `pauses.md`, `judge-and-gate.md` and `running-workflows.guide.md` files named under Docs to update (they list pause reasons).
- Why this design: the repeat is a gate decision made from state, so the memory is a new run channel `blocks` (unit, then criterion, then the visit numbers that ended BACK on it) with its own reducer, kept apart from `clear_from` as `rulings` is, so a trip back, a rewind, a resume and a person's answer leave it alone; the gate decision adds a visit on each BACK and drops a criterion graded MET. The judge's statement is one more key on a criterion's row, parsed and recorded beside `gap`, and derived to ESCALATE with the reason `cannot_be_met` before the `unresolved_gap` rule. The criteria-stay-as-stated rule is proved by fixtures; an engine change follows only where a fixture finds a route that changes a criterion.
- Settled here from the hand-off's `Left to the plan`:
  - Wording of the lines (U9): detail `lines` and the stop document's text give, for each repeating criterion, `block repeat, <criterion>: visits <v1>, <v2> cost <total> USD` (`cost unknown` when a figure is not complete), and for each statement `cannot be met, <criterion>: <fact>`; the `question` of the statement is the sentence of CNM-B5 and the repeat pause has none of its own (the detail's `question` falls back to its reason as it does today). Covered by R4, R5, R9 and R10.
  - Where the memory lives, and a thread from before the channel: the channel is part of each checkpoint, so a `rerun` that forks a checkpoint carries what that checkpoint held, and a thread with no `blocks` reads as an empty memory, so its next block is a first block; no setting switches the rule off (RST-B5). Covered by R3.
  - A criterion with no id is counted by its number among the gate's criteria, a map's items share the memory of their unit, and a blocker the engine makes for a failure that names no declared criterion counts as none (U1). Covered by R2.
  - Two criteria that repeat in one decision give two `block_repeat` entries and two gates of a parallel block pause one each; no further row, R4 states the entry per criterion and HUM-B3 already gives one pause per gate.
  - A visit with no session (a script unit) shows its cost as not known and not 0 (CON-B1); R4 covers it with the fixture of RBP-B5.
  - A statement on a row that names no criterion of the gate is read as no statement; the number of statements is bounded by the gate's criteria (R7, with the bound of STD-B21 in R10).
  - The outcome unit's gate (`loop_budget` 1): it is a gate like any other, so a second block on one criterion pauses with `block_repeat`; phase 2 searches the outcome tests for fixtures that block twice and changes them by the criterion (R1).
  - A trip back for a confirmed upstream claim has no failing blocker, so it is untouched; the loop budget alone bounds it (R1).
  - Consumers of a pause reason: `improve/report_sets.py` takes the two words into its closed list of pause reasons (R14); `improve/causes.py` already turns an unlisted reason into `escalation:<reason>` and no spec asks for a class of the two reasons, so it is not changed; the report's gap-flag count (OBS-B19) counts the `gap` key, which this work leaves as it is.
  - Existing tests that pin two failures of one criterion at a spent budget change by the one rule, each named in the code report with its reason (R1): `tests/test_gate_back.py`, `tests/test_friction_causes.py`, `tests/test_repeat_classes.py`, `tests/test_filing_rule_from_runs.py`, `tests/test_attempt_cap.py`; the tests that read recorded `loop_budget` pauses (`tests/test_improve.py`, `tests/test_loop_failure_facts.py`, `tests/test_friction_replay.py`) stay.
  - The fixture of CRS-AC1 includes the engine's switch re-arm: a criterion with a declared condition on that switch is then selected as CSL-B3 says, which is no adjustment (R11).
  - The index `plugins/tempergraph/docs/adr/README.md` is left out of the plan: it lists 130 of 154 records, so it is not kept complete by hand and `documents.rule.md` rule 3 says nobody edits an index by hand. The changelog note is bookkeeping in `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.12.0.json` (R14).
  - A pause of either reason with no person present exits 3 as any escalation does (TCK-B4); no row.
- No scope is cut: the task's three criteria are each covered by the requirements below.

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1 | A gate that decides BACK on a criterion that an earlier visit of its unit ended blocked on pauses with kind `escalation` and reason `block_repeat` instead of going back, charges no loop count and exits 3 under `on_budget_spent: stop`; a block on another criterion still goes back; the existing fixtures that pinned two failures of one criterion at a spent budget change to this rule | RBP-B1, RBP-AC1, HUM-B15, HUM-B17, HUM-AC12 |
| R2 | AC 1 | A visit counts only when its gate decided BACK, on the declared criteria its failing blockers name; a criterion graded MET is forgotten and one graded N/A or not graded is not; a visit's own retries, a visit that paused for another reason and another criterion add nothing | RBP-B2, RBP-B3, RBP-AC2, RBP-AC3 |
| R3 | AC 1 | A person's answer (`proceed`, `retry`, `back`, `rewind`, `stop`), a resume, a trip back and a rewind keep the memory, so the next BACK on a blocked criterion pauses again | RBP-B4, RBP-AC4 |
| R4 | AC 1 | The pause payload gives `block_repeat`: one entry per repeating criterion with its visits, the cost of each visit and the total, a cost not reported shown as not complete and never as 0, and only the repeating criteria named while `blockers` lists all | RBP-B5, RBP-AC5 |
| R5 | AC 1 | `why` and `status --detail` give the repeat, in text and JSON, with the criterion, the visits and the cost, scrubbed, clipped and counted; a pause of another reason has no `block_repeat` key | RBP-B6, RBP-B7, RBP-AC6 |
| R6 | AC 2 | The judge's answer format offers `cannot_be_met` on a criterion's row with the three instructions, every template row holds it empty, and a re-read prompt carries the same | CNM-B1, CNM-AC1 |
| R7 | AC 2 | A non-empty `cannot_be_met` of a row of a criterion of the gate is kept in the `judgement` record as one scrubbed line of at most 300 characters per criterion, with no key otherwise, and the statuses and blockers are those of the grades alone, beside a `gap` and its statement | CNM-B2, CNM-B4, CNM-AC2, CNM-AC4 |
| R8 | AC 2 | A judgement with a statement derives ESCALATE with reason `cannot_be_met` whatever the grades (also over `unresolved_gap`), spends no retry, changes no loop count and is never a pass or a trip back | CNM-B3, CNM-AC3 |
| R9 | AC 2 | The pause payload gives `cannot_be_met` (criterion and fact, in the order of the gate's criteria) and the `question` sentence; a pause of another reason has neither | CNM-B5, CNM-AC5 |
| R10 | AC 2 | `why` and `status --detail` show the question, the criterion and the fact of the statement, scrubbed, clipped and counted, with a line per entry in the detail | CNM-B6, CNM-B7, CNM-AC6, CNM-AC7, STD-B21 |
| R11 | AC 3 | What a step or judge session writes, says, stores or claims changes no criterion, and its words about an adjustment are read as text and leave no record that holds an adjusted criterion | CRS-B1, CRS-B4, CRS-AC1 |
| R12 | AC 3 | The engine's retry, trip back and re-open change no criterion | CRS-B2, CRS-AC2 |
| R13 | AC 3 | The answers `proceed`, `retry`, `back`, `rewind` and `stop` change no criterion | CRS-B3, CRS-AC3 |
| R14 | AC 1, AC 2 | The reports read the two new pause reasons as written, and the changelog of 0.12.0 holds one note for the repeat pause and the statement | RBP-B1, CNM-B3, LRF-B4 |

## 2. Phases

### Phase 1: The judge's statement

Goal: a judge's `cannot_be_met` on a criterion's row is offered in the prompt, kept in the `judgement` record, derived to the escalation `cannot_be_met` and given in the gate's pause payload, with the grades unchanged.
Weight: medium

### Phase 2: The repeated block pause

Goal: the memory of blocked visits exists, a repeated block pauses with `block_repeat` and its payload instead of going back, and the existing fixtures that pinned the old loop-budget pause follow the rule.
Weight: heavy (many-tests)

### Phase 3: The pauses in the stop document, the detail document and the reports

Goal: `why`, `status --detail` and the closed list of pause reasons show both new pauses with the facts of their payloads and nothing else.
Weight: medium

### Phase 4: Criteria stay as stated

Goal: fixtures through `run` and `resume` prove that no session, no engine retry, trip back or re-open and none of the five answers changes a criterion, and any route a fixture finds is closed.
Weight: medium

### Phase 5: Documents and changelog

Goal: the guide, the two skill references and the changelog say what the engine now does.
Weight: light

## 3. Verification

- `cd plugins/tempergraph/engine && python -m pytest`
- `cd plugins/tempergraph/engine && ruff check src tests`
- `cd plugins/tempergraph/engine && mypy`

## 4. Docs to update

- `plugins/tempergraph/docs/guides/running-workflows.guide.md`: its table of pause reasons gains the escalations `block_repeat` and `cannot_be_met`, with what each pause lists and that no decision changes a criterion
- `plugins/tempergraph/skills/run/references/pauses.md`: the list of what to show at a pause gains the repeated-block pause and the pause of a judge's statement
- `plugins/tempergraph/skills/troubleshoot/references/judge-and-gate.md`: the account of the judge's marks gains the `cannot_be_met` statement beside `gap`, and the account of the gate gains the repeat pause

