---
task: x-q2
complexity: complex
status: planned
specs: [plugins/tempergraph/docs/specs/not-decided-check-results.spec.md, plugins/tempergraph/docs/specs/judge-remarks.spec.md, plugins/tempergraph/docs/specs/judge-block-place.spec.md, plugins/tempergraph/docs/specs/judge-and-verdict.spec.md, plugins/tempergraph/docs/specs/gate-and-human.spec.md, plugins/tempergraph/docs/specs/session-contract.spec.md, plugins/tempergraph/docs/specs/prompt-rendering.spec.md]
---

# Plan: a not-decided check, a judge's remarks, and the place and owner of a block

## 0. Hand-off

- Triage note: `docs/tasks/x-q2.triage.md`
- Hand-off: `docs/tasks/x-q2.handoff.md`
- Specs read: `plugins/tempergraph/docs/specs/not-decided-check-results.spec.md`, `plugins/tempergraph/docs/specs/judge-remarks.spec.md`, `plugins/tempergraph/docs/specs/judge-block-place.spec.md`; for the lines discovery changed, the ids JDG-B12, JDG-B13, JDG-B15 to JDG-B20, JDG-B25, JDG-B26, JDG-AC11 and JDG-AC13 of `plugins/tempergraph/docs/specs/judge-and-verdict.spec.md`. The edits to `gate-and-human.spec.md` (HUM-B7), `session-contract.spec.md` (SSN-B8, SSN-B10) and `prompt-rendering.spec.md` (PRM-B6) are cited by id in the requirements and not read again.
- Code read, from the hand-off's reading list: `run/judging.py`, `contracts.py` (lines 800-855), `run/checks.py` (lines 846-923), `run/check_worker.py` (lines 104-112), `run/gate.py` (lines 1-60, 255-510), `run/nodes.py` (lines 640-690, 1205-1260, 1715-1785, 2195-2300), `render/prompt.py` (lines 85-110), `tests/test_judge_reread.py`, `tests/test_gate_back.py` and parts of `tests/test_judging.py`.
- Extra files opened, for what the list does not answer: `tempergraph.commands.json` (the commands a verification may start with), `tempergraph.regenerations.json` (no output of it is a file of this change), `run/contest.py` (it holds no check branch of its own, so a contest slot's `MAYBE` takes the one gate branch of `run/nodes.py`), `improve/causes.py` lines 505-540 (how an unknown escalation reason is classed), a search of `tests/` for `MAYBE`, `check_only`, `ANSWER_FORMAT` and `unread` (which tests pin what changes), and the two documents under Docs to update.
- Why this design: the engine already stores `MAYBE` and already has the words for "could not start" and "did not finish" (`not_started`, `finished` of a command run), so criterion 2 is a reading of what exists with one new field, `reason`, on the check result. The three rules are separate capabilities with three specs, so the work is three slices (check and gate, remarks, place and owner) built in that order, each with its own engine fixture file that drives `start` and `resume` with a scripted check and judge and names no package. The one existing-behaviour change is the verdict of a marked PARTIAL blocker, which follows criterion 4.
- The two open questions of the hand-off keep their defaults, which the specs state: a block whose defect lies in the criterion itself is left to `h2a` (answer `c`; JBP names no third owner), and a judgement whose only failing blocker is marked `unread` while its `gap` is set and not marked pauses with the reason `no_place` (JBP-B5). So `tests/test_judge_reread.py` lines 72-77 and 125-129 change their asserted verdict from a retry to that pause. Every fixture of JDG-B26 (the flag with nothing unmet, with an unmarked PARTIAL blocker, with an UNVERIFIABLE one) and the fixtures of an unparsed, a discarded and an UNVERIFIABLE judgement keep their verdicts (R7).
- Left to the plan, line by line:
  - U8 (central rows, `judge_error` counts, friction causes): no row. The loop classes an unknown reason as `escalation:<reason>` (`improve/causes.py` line 530), so `not_decided` and `no_place` appear under that name; no criterion asks for a named cause and no spec states one. R6 and R2 keep the marks and reasons the loop reads (`defect_in`, `no_change`, `unread`) as they are.
  - What a retry prompt holds for an unplaced blocker beside a placed one: no row. JBP-B5 retries such a judgement as today, with every blocker handed to the step and to the effort ladder; JBP-AC5 proves the verdict.
  - A BACK target or a `no_change` blocker beside an unplaced one: covered by R6. The place rule sits after the BACK and `no_change` branches of the derivation and replaces only a would-be retry.
  - Contest slots and councils: covered by R2 and R5. A slot's check reads in the same gate branch (searched `run/contest.py`), and remarks are held apart from `notes`, so the pick keys and the finalizer's count of open warnings (`run/finalize.py` line 99, `run/contest.py` lines 45-51) do not change.
  - Records written before the fields: covered by R1 and R5. A `check` record of `MAYBE` with no `not_decided`, and a `judgement` record with no `remarks` or `owner_unknown`, read as none; the recorded thread fixture stays unchanged.
  - The preview printing a result's `reason` (`run/selfcheck.py`): no row; no criterion asks and the preview already prints findings with their messages.
  - The run detail document and the stop document (`observe/detail.py`, `observe/stop_document.py`): no row for the new record keys; no criterion asks. A pause with the reason `not_decided` or `no_place` shows its reason and blockers there already (STD-B8, STD-B10), which R2 and R6 prove through the pause.
  - A `retry` answer at a `not_decided` pause: no row; it reruns the step and its check as at any escalation, and a second `MAYBE` pauses again. No repeat guard is asked.
  - The scaffolded unwritten check (`author/scaffold.py`) and `tests/test_scaffold.py` line 232: no row; the author's verification is unchanged.
  - `tests/test_check_repeat.py` and `tests/test_check_at_base.py` hold no `MAYBE` case; they stay as they are and run in the verification.
  - Version numbers and the change note are assigned at merge (the task), so no row writes one.
- Documents made false: the troubleshoot reference and the running guide (section 4). The specs were edited by discovery, so no row edits a spec.

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1 | A check's `maybe` finding and `MAYBE` result are read as not decided, with the finding's message or the result's new `reason` (or `no reason given`) as the reason, and the `check` record holds `not_decided`, bounded and scrubbed; a `PASS` record has none and a record written before the field reads as none | NDC-B1, NDC-B7, NDC-AC1 |
| R2 | AC 1, AC 2 | At a gate a result `MAYBE` is never a pass, never spends a retry and never sends the step back: it takes the environmental route (marked environmental, or a command run that did not start or did not finish), else the judge route (a judge that grades the criterion of each `maybe` finding), else pauses with kind `escalation` and reason `not_decided`; the pause lists each not-decided finding as a blocker; a check that returns `MAYBE` today gets this with no edit | NDC-B2, NDC-B3, NDC-B5, NDC-B6, NDC-AC2, NDC-AC4, HUM-B7, BUD-B11 |
| R3 | AC 1 | The joined check of a concurrent map that returns `MAYBE` ends the map blocked as a failed one does, with the reason `environmental` or `not_decided`, no retry, no item and no model session | NDC-B8, NDC-AC5, MAP-B13 |
| R4 | AC 1, AC 2 | On the judge route the judge prompt shows, under the criterion of each not-decided finding, the finding with its place and reason and the sentence that the check could not decide it, and never the sentence that a mechanical check's evidence is given; a criterion the judge then grades UNVERIFIABLE pauses with `unresolved_gap` | NDC-B4, NDC-AC3, JDG-B12, JDG-B13 |
| R5 | AC 3 | A judge's answer takes a `remarks` list: at most 10 non-blank texts, each scrubbed to one line of at most 300 characters, kept on the `judgement` record from the judgement the verdict comes from, given as notes to the next attempt or the next unit and to no other prompt, held apart from the unmet-warning notes, and changing no verdict, retry, pause or count; every judge prompt asks for them | RMK-B1, RMK-B2, RMK-B3, RMK-B4, RMK-B5, RMK-AC1, RMK-AC2, RMK-AC3, RMK-AC4, RMK-AC5, PRM-B6, SSN-B8 |
| R6 | AC 4 | A judge's block names its place and owner: the answer format asks for `place`, `defect_in` and a new `owner_unknown`; a blocker marked `unread` or `owner_unknown` names no place in the step's artifact, and a derivation that would retry on such blockers alone pauses with kind `escalation` and reason `no_place` after at most one re-read, spending no retry; `owner_unknown` is kept in the `judgement` record's `marks`; BACK, UNVERIFIABLE and no-change keep their precedence and an unmarked blocker beside a marked one still retries | JBP-B1, JBP-B2, JBP-B3, JBP-B4, JBP-B5, JBP-AC1, JBP-AC2, JBP-AC3, JBP-AC4, JBP-AC5, JDG-B13, JDG-B25, JDG-AC16 |
| R7 | AC 5, AC 4 | The verdicts of today's fixtures for an UNVERIFIABLE blocker, an unparsed judgement, a discarded judgement and the gap flag stay as they are; the re-read fixtures of a marked PARTIAL blocker with an unmarked `gap`, and of a re-read that marks the blocker again, assert the pause with the reason `no_place` | JDG-B15, JDG-B17, JDG-B19, JDG-B20, JDG-B26, JDG-AC11, JDG-AC13, JBP-B5 |
| R8 | AC 1, AC 2, AC 4 | The two documents that describe the gate's reading of a check and of a judge's block state the not-decided routes and the reasons `not_decided` and `no_place` | NDC-B2, NDC-B5, JBP-B5 |

## 2. Phases

### Phase 1: A check says what it did not decide

Goal: a check's `maybe` finding or `MAYBE` result carries a reason through the check worker, normalisation and the `check` record, and the record holds `not_decided` for it (R1), proven by `tests/test_not_decided.py` with a scripted check.
Weight: medium

### Phase 2: What a gate does with a not-decided result

Goal: a result `MAYBE` takes the environmental, judge or person route at the gate and at the joined check of a map, with the pause's blockers and the judge prompt's sentence (R2, R3, R4), proven by `tests/test_not_decided.py` driven through `start` and `resume`; a gate with no judge no longer passes it, and a retry, a judge session and a send-back are never spent on it.
Weight: medium

### Phase 3: A judge's remarks never block

Goal: the judge's `remarks` list is read, bounded, kept on the `judgement` record and given as notes to the next attempt or the next unit, apart from the unmet-warning notes, and every judge prompt asks for it (R5), proven by `tests/test_judge_remarks.py`.
Weight: medium

### Phase 4: A block names its place and owner

Goal: `owner_unknown` is read and recorded, the answer format asks for place and owner, and a block that names no place in the step's artifact pauses with `no_place` instead of retrying, with the re-read fixtures updated and the verdicts of the untouched fixtures kept (R6, R7), proven by `tests/test_judge_block_place.py`, `tests/test_judging.py` and `tests/test_judge_reread.py`.
Weight: medium

### Phase 5: The documents that describe the gate

Goal: the troubleshoot reference and the running guide say what a gate does with a not-decided check and with a block that names no place (R8).
Weight: light

## 3. Verification

- `cd plugins/tempergraph/engine && python -m pytest tests/test_judging.py tests/test_judge_reread.py tests/test_gate_back.py tests/test_check_repeat.py tests/test_check_at_base.py tests/test_not_decided.py tests/test_judge_remarks.py tests/test_judge_block_place.py`
- `cd plugins/tempergraph/engine && ruff check src tests`
- `cd plugins/tempergraph/engine && mypy`

## 4. Docs to update

- `plugins/tempergraph/skills/troubleshoot/references/judge-and-gate.md`: line 7 says only a failing check skips the judge and line 17 says a PARTIAL blocker is retried; a not-decided check now takes the environmental, judge or person route, and a block that names no place pauses with `no_place`
- `plugins/tempergraph/docs/guides/running-workflows.guide.md`: the table of pause reasons gains the reasons `not_decided` and `no_place` with what each lists and how to answer it
