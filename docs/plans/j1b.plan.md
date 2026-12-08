---
task: j1b
complexity: complex
status: planned
specs: [plugins/tempergraph/docs/specs/label-proposals-and-bulk-confirmation.spec.md, plugins/tempergraph/docs/specs/judge-calibration.spec.md, plugins/tempergraph/docs/specs/engine-cli.spec.md, plugins/tempergraph/docs/specs/plugin-shell.spec.md, plugins/tempergraph/docs/specs/caller-provenance.spec.md]
---

# Plan: a person confirms an agent's proposed labels in bulk from a review sheet

## 0. Hand-off

- Triage note: `docs/tasks/j1b.triage.md`
- Hand-off: `docs/tasks/j1b.handoff.md`
- Specs read: `plugins/tempergraph/docs/specs/label-proposals-and-bulk-confirmation.spec.md` (LPC-B1 to LPC-B15, LPC-AC1 to LPC-AC11), `plugins/tempergraph/docs/specs/judge-calibration.spec.md` (JCL-B9, JCL-B11, JCL-B12, JCL-B18, JCL-B23, JCL-B24, JCL-AC14, JCL-AC15), `plugins/tempergraph/docs/specs/plugin-shell.spec.md` (SHL-B18, SHL-B19), `plugins/tempergraph/docs/specs/engine-cli.spec.md` (CLI-B14), `plugins/tempergraph/docs/specs/caller-provenance.spec.md` (PRV-B14, PRV-B16). Discovery already wrote and changed these specs, so no spec row is planned.
- Code read from the reading list: `improve/calibration.py`, `cli/improve.py`, `provenance.py` (`decide`), `tests/test_calibration.py`, `tests/test_contract_tables.py`, `skills/evals/SKILL.md`, the guide `improving-workflows.guide.md`.
- Extra files opened, each for one answer the list lacked: `cli/main.py` (lines 411-430 and 857-880: `Env.caller`, `_emit`, `_root`, `_root_or_none`, and that a `UsageError` ends with exit 2); `docs.py` (lines 29-41: `write_json` is an atomic write); `tests/fixtures/workflows.py` (`crit`, the fixture criterion); `tempergraph.commands.json` and `tempergraph.regenerations.json` (declared commands; none of the planned files is a regeneration output); `tests/test_shell_skills.py` (no test reads the evals skill text).
- Why this design: the sheet and the confirmation are two new verbs of `evals` (CLI-B14), and their logic lives in a new module `improve/label_proposals.py` (the name `improve/proposals.py` belongs to improvement proposals). `calibration.py` keeps the case, the label write, the state rule and the figures. A proposed label is a `proposals` entry in the case's `case.json`: `Case.save` keeps a key it does not know (`**self.doc`), and the fixture digest covers `fixture/` only, so no digest changes. The plan is `complex`: four phases, more than 12 task rows and more than 6 test rows.

Settled for the rows, each line of the hand-off's `Left to the plan` and the triage note's U8:

- Storage (U8): a proposal holds `criterion_id`, `expected`, `reason`, `proposer` (the caller's block without `host_session`, `trace_id` and `call_id`, the default of the open question), `criterion_digest`, `fixture_digest` and `at`. A later proposal for the same criterion replaces it (LPC-B2). Every case write goes through `write_json`, the atomic write, once per case.
- The record of a printed sheet (LPC-B9, LPC-B12): `evals sheet` writes `evals/sheets/<workflow>/<gate>/<digest>.json` under the state root, never in the package. It holds, for each entry, the pair and a hash of the entry and no text. The change is kept as long as the state root is. With no state root (outside a repository) the sheet prints and records nothing, and a refusal says that no sheet of that digest was printed in this state root. A refusal names a pair as added, changed, made stale, answered or removed by comparing the record with the current proposals.
- Writers (LPC-B12, race): `evals confirm` checks the person, then the digest against the sheet computed at that moment, then the names, and only then writes. It writes one case at a time and re-reads each case file just before writing it. If an entry no longer equals the sheet's, it stops with exit 2 and names the cases written and the cases not written. A failure after some cases were written leaves those cases confirmed and the rest waiting; a new sheet gives a new digest for the rest.
- Labels written before this change with `by_person` false stay in `labels[]`: they count as no person's label, are no proposal and are on no sheet. They are left as they are.
- A proposal for a criterion the gate no longer declares is stale; a proposal of a removed case is removed. No verb removes a proposal; a later proposal replaces a stale one.
- A confirmed label holds `reviewer` (the `--reviewer` option, default `$USER`, as `evals label` has it), `by_person` true, `confirmed` `bulk`, `prepared_by` (the proposer) and `caller` (the confirmation's block without the same three fields). The person test is `decided_by` `person` with any relay, as `evals label` applies it, with the words `evals` and `confirm`.
- Documents of the verbs: the sheet text lists entries then stale pairs and ends with the fixed line; its `--json` ends with the same line as its last key. The confirmation text and `--json` list each case's state afterwards and the criteria it still lacks a label for.
- The figures: `labels_read` and `labels_bulk_confirmed` are two keys of the score record's `figures`, stored at a score and recomputed by `evals bar` for a gate that is not `stale`; `evals score` and `evals bar` print them in their text. A `stale` gate shows the figures of its score.
- Unchanged on purpose: JCL-B9 ("one per criterion", check-verified criteria included, answer a of the open question); `author/trial.py` `_candidate` (its own writer, LPC-B1 covers `evals label` only); `mark_tune` and `read_for_edit`, so a case shown in an authoring edit stays `tune` as JCL-B11 has it (JCL-AC4 proves it). The restamp of the fixture digest at a label write is an existing defect outside every criterion and is not touched.
- Tests that pin what changes: `tests/test_calibration.py` (line 426) asserts the label an agent's `evals label` writes; it is rewritten. `tests/test_contract_tables.py` needs no change, since `--digest`, `--case` and `--except` are named in LPC-B10 and LPC-B11. Every call of `write_label` in the tests passes `person=True`, so a new keyword argument pins none.
- Not planned, by the task's scope: no verb derives proposals from a recorded check, none removes a proposal, and the version files, the change note and every generated file are written at merge or by the regeneration.

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1 | `evals label` run by a caller that is no person records a proposed label for the criterion of the case, with the status, the reason and its own caller block, apart from the case's labels; a later one replaces an earlier one; a case that holds proposals only stays `candidate`, is not scored and counts in no figure and no state of a gate; a person's label is never replaced or changed by it | LPC-B1, LPC-B2, LPC-B3, JCL-B18, LPC-AC1, LPC-AC2, LPC-AC3 |
| R2 | AC 2 | `evals sheet <workflow> <gate> [--json]` prints with no model call each proposal that waits for a person (case, criterion, proposed status, reason, proposer), the judged criteria ahead of the check-verified ones, one digest, and apart from the entries the stale proposals; it leaves every file of the package as it was and ends with the fixed line | LPC-B4, LPC-B5, LPC-B6, LPC-B7, LPC-B9, LPC-B15, LPC-AC4, LPC-AC5, LPC-AC6 |
| R3 | AC 3 | `evals confirm <workflow> <gate> --digest <digest>` run by a person writes, with no model call, each waiting proposal of the set (the gate, `--case` cases or cases with criteria, less `--except` pairs) as that person's label with the person as `reviewer`, the confirmation's caller block, the proposer and the bulk mark; a case becomes `reviewed` when a person's label holds for every criterion the gate declares, so one confirmation makes both cases of a fixture gate `reviewed` and among the cases a score reads | LPC-B10, LPC-B11, JCL-B23, LPC-AC8, LPC-AC9, JCL-AC14 |
| R4 | AC 4 | A confirmation covers only what the person was shown: a digest that is not the current sheet's, a caller that is no person, a name that matches no entry and an empty set each end with exit 2, no label written and no case state changed, and the digest refusal names each pair added, changed, made stale, answered or removed since the sheet was printed, or says that no sheet of that digest was printed | LPC-B12, LPC-B13, LPC-B14, LPC-AC10, LPC-AC11 |
| R5 | AC 5 | Recording, printing and confirming make no case `tune`, change no split and record no second review, so `review_agreement` stays empty; a case shown to an authoring edit or the proposer stays `tune` as JCL-B11 has it | LPC-B8, JCL-B11, LPC-AC7, JCL-AC4 |
| R6 | AC 5 | Each score and `evals bar` show for a gate, in their text and `--json`, `labels_read` and `labels_bulk_confirmed`, counting only labels of the reviewed cases a score reads that are not stale, and not counting a label a person rewrote singly | JCL-B24, JCL-AC15 |
| R7 | AC 1, AC 4 | The evals skill and the guide say that the skill prepares proposed labels only when a person asks and says they are proposals, never runs `evals confirm`, and never writes a gold label; the person runs `evals sheet` and `evals confirm` | SHL-B18, SHL-B19, SHL-AC7 |

## 2. Phases

### Phase 1: A caller that is no person proposes a label

Goal: `evals label` run by an agent records a proposed label apart from the labels, a later one replaces an earlier one, the proposal counts nowhere, and the label write is one atomic write per case that a confirmation reuses.
Weight: medium

### Phase 2: The review sheet

Goal: `evals sheet` prints a gate's waiting proposals under one digest, the judged criteria first, with the stale proposals apart and the fixed line last, in text and `--json`, leaves the package as it was and keeps a record of what it printed under the state root.
Weight: medium

### Phase 3: The confirmation in bulk and the figures

Goal: `evals confirm` run by a person writes the waiting proposals of the chosen set as that person's labels, refuses by exit 2 with nothing written every digest, caller and name it should refuse, leaves split and reviews as they were, and `evals score` and `evals bar` show `labels_read` and `labels_bulk_confirmed`.
Weight: medium

### Phase 4: The skill text and the guide

Goal: the evals skill and the guide state when proposals are prepared and that the person alone confirms them, in the words of SHL-B18 and SHL-B19.
Weight: light

## 3. Verification

- `cd plugins/tempergraph/engine && python -m pytest tests/test_calibration.py tests/test_judge_risk_calibration.py tests/test_label_proposals.py tests/test_contract_tables.py`
- `cd plugins/tempergraph/engine && ruff check src tests`
- `cd plugins/tempergraph/engine && mypy`

The proof table, one row for each of AC 1 to AC 5, is written by the expand step.

## 4. Docs to update

- `plugins/tempergraph/skills/evals/SKILL.md`: it says the skill "never writes a gold label itself", that "a label you invent keeps the case a candidate" and "Never write the label yourself"; it must say when proposals are prepared and that the person alone runs `evals sheet` and `evals confirm` (SHL-B18, SHL-B19)
- `plugins/tempergraph/docs/guides/improving-workflows.guide.md`: its calibration sections name `evals label` as a person's command only; they must show the proposed label, the sheet and the confirmation, and the two counts of `evals score` and `evals bar`
