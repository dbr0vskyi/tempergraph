---
task: lt1
complexity: complex
status: planned
specs: [plugins/temperspec-tgraph/docs/specs/gap-finding-check.spec.md, plugins/temperspec-tgraph/docs/specs/judge-reading.spec.md, plugins/temperspec-tgraph/docs/specs/read-gap.spec.md, plugins/temperspec-tgraph/docs/specs/parallel-reading.spec.md, plugins/temperspec-tgraph/docs/specs/owner-questions.spec.md]
---

# Plan: a reading finding is checked by a program before its judge, and the step is told so

## 0. Hand-off

- Triage note: `docs/tasks/lt1.triage.md`; hand-off: `docs/tasks/lt1.handoff.md`
- Specs read: `plugins/temperspec-tgraph/docs/specs/gap-finding-check.spec.md` (GFC-B1 to GFC-B11, GFC-AC1 to GFC-AC10, both open questions), `plugins/temperspec-tgraph/docs/specs/judge-reading.spec.md` (JRD-B23, JRD-AC25), `plugins/temperspec-tgraph/docs/specs/read-gap.spec.md`. The hand-off's reading list also names PRL-B9, PRL-B13, PRL-B15, OWQ-B11, JDG-B1, CHK-B1, CHK-B2, PRM-B11, VAL-B6 and OUT-B10; the new spec links each and restates none, so the plan relies on the hand-off's reading of them. `overview.spec.md` was not opened: its edit is one clause, per the hand-off.
- Extra files opened, and why: `checks.py` lines 1-130 and 4053-4087 (the helpers and the check beside which the new one goes); `__init__.py` lines 160-280 (the gate to wire); `outcome.json` lines 195-235, 640-690 and 765-830 and the `ts-dsh-cited` precedent; `tests/test_gate_criteria.py`, `tests/test_temperspec.py` (lines 55-110, 250-290, 1365-1400) and `tests/test_read_component_check.py` for what pins outcome records, seeds and fixtures; `tempergraph.commands.json` and `tempergraph.regenerations.json` for the commands and the regeneration outputs; `engine/.../run/judging.py` lines 160-220 for how a check's findings reach the judge's input; `evals/checks/read_component/` for the shape of a check's fixtures.
- Why this design: the unit's gate gets a check, `read_gap_check`, in `workflow/temperspec/checks.py` beside `read_component_check`. It reads the finding the way that check does (the step's value, else an artifact file as the eval fixtures keep it) and reports under `ts-rdg-cited`, which becomes check-verified. The judge keeps `ts-rdg-answers`. Both briefs are extended in place. The plan is `complex`: four phases, and the rows name more than ten files (the check, the gate, the outcome record, the unit page, two briefs, the change note, three test files and the check's fixtures).

Lines left to the plan, each settled here or given a reason:

| Line | Settled by |
|---|---|
| U4: v1b on the base | Landed: `changes/0.9.1.json` ends at E0.9.1-8 (lines 176-202). R6 takes the next free id, E0.9.1-9, read again when the row is built; a taken id moves to the next free one |
| U5: `ts-rdg-cited` and its seeds | R6. The record gets `verified_by` `check` and `verifier` `{"check": "tgwf_temperspec.checks:read_gap_check"}`, with no `scale` and no `seeds`, as `ts-dsh-cited` has. The two seed folders `met-ts-rdg-cited` and `unmet-ts-rdg-cited` stay: no test or spec reads a case that no scale lists (`test_every_named_seed_has_a_case` walks the scales, and the met-seed test lists no `read_gap`), and a folder is many `remove` rows with no requirement that asks for them. `authoring.json`, `stamp.json`, the diagram and `revision` and `revisions` of `outcome.json` are the regeneration's: no row edits them |
| Criterion that carries GFC-B6 | R6. `ts-rdg-cited` is widened, not a new criterion: text `The findings name each file they rest on with its line ranges or ids, and list no file that exists in the workspace as not read`, check method `Open each file the findings cite and each place listed after Not read:`; the row of the unit page `read-gap.spec.md` carries the same text, because the engine's docs check ties rows to records by id and text |
| A finding that cites nothing (GFC-AC1) | `pass` under `ts-rdg-cited`: GFC-B1 reads no other wording as a citation. A finding that says nothing about the gap is the judge's under `ts-rdg-answers`. No `maybe` and no `n_a`: a check-verified criterion carries no scale a judge could use |
| Grammar of a citation (GFC-B1) | R1. After a colon in the span or in the brackets after it: `N`, `N-M`, `line N`, `lines N-M`, comma lists and `and` between them. A range with a start after its end, or a line 0, fails naming the range. An id is read by `ANY_ID` of `specfmt.py` as written (case kept; a lower-case id of a spec is no id), and in a slash list such as `PRL-AC13/14` the first id is read. Each rule is one test of R1 |
| How many failing places a finding lists, and the fix texts | At most 6 places, as `read_component_check` does. Fixes: missing file `name only files that exist in the workspace, as a path from its root`; range `cite lines inside the file`, with its line count; id `cite an id the file holds, or cite its lines without an id`; unread place, the words of the task: `read it and answer from it, or say what stops you from reading it` |
| A cited file that cannot be read as text or is over the read limit | R1. A path that resolves inside the workspace and exists counts as present. When `read_text` cannot return its text, its lines and ids cannot be decided, and the check passes that citation |
| The value and its fallback | R1, as `read_component_check`: the step's value `gap_finding`, else the artifact file of that key; neither readable fails `ts-rdg-cited` naming `gap_finding` |
| Where an item's check runs | R1. A fixture run proves that the check of an item sees the files of the repository the run starts from; if it does not, the code step stops and says so |
| Budget spent by a finding that fails every attempt | No requirement. The gate's `on_budget_spent="stop"` and the retry limit are the engine's, the task leaves them out, and the fixes say what to change |
| Existing tests that change | `tests/test_parallel_reading.py` line 98 pins `unit.gate.check is None` (R1, R3). Lines 116-137 keep passing, the new prompt keeps `at most 2,400 characters`; `tests/test_intent_and_uncertainties.py` lines 150-155 and `tests/test_judge_reading.py` lines 174-181 keep passing because both briefs keep their words. Its `_spec` swaps every gate check for one that passes, so the new tests build a spec that keeps the check of `read_gap` |
| Fixtures and notes | R1, R2 (check fixtures under `evals/checks/read_gap/`, each must-fail finding naming `ts-rdg-cited`, as OUT-B10 asks) and R6 (the change note) |
| A thread in flight at `read_gap` | R6: the note's `migrate` block says `none` and gives the engine's rule for a changed workflow, as E0.9.1-8 does |
| Wording of the briefs | R3, R4: keeps JRD-B5 to JRD-B12 and the words `tests/test_parallel_reading.py`, `tests/test_intent_and_uncertainties.py` and `tests/test_judge_reading.py` pin. The ten-run recurrence measurement is outside the run and has no requirement |

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1 | The check of the `read_gap` gate fails a finding that cites a file the workspace does not hold, a range past the end of its file or an id its file does not hold (or holds only far from the cited lines), naming the place; no judge session starts for that attempt, the retry's brief names the place, and a retry that cites a place that exists passes to the judge | GFC-B1, GFC-B2, GFC-B3, GFC-B4, GFC-B5, GFC-AC1, GFC-AC2, GFC-AC3, GFC-AC4, GFC-AC5, PRL-B13 |
| R2 | AC 2 | A finding that lists an existing file after `Not read:` fails the check with the fix of the task; one that lists a file that does not exist, or says what it searched, passes; the finding of an uncertainty row that opens `Not answered:` and lists no place passes and reaches the judge | GFC-B6, GFC-AC6, OWQ-B11, OWQ-AC11 |
| R3 | AC 3 | The brief of the judge of a gap's reading says what the check settled and what the judge still decides, and keeps the `unread` rule; the judge's input for a finding the check passes holds the check's result | JRD-B23, JRD-AC25, JRD-B9, GFC-B7, GFC-AC7 |
| R4 | AC 4 | The reading prompt, on the first attempt, names the four refusals, shows how to write a citation and the `Not read:` list, and says that the reply ends with the marker line at the start of its line, with no markup, holding the whole finding with no line break; a first reply that obeys passes on its first attempt | GFC-B8, GFC-B9, GFC-B10, GFC-B11, GFC-AC8, GFC-AC9, GFC-AC10, PRL-B9, OWQ-B11 |
| R5 | AC 5 | Unchanged: a finding over 2,400 characters is kept whole with its `value_overflow` record; a finding that says what was searched still passes; the findings of uncertainty rows still reach the owner questions; a judge that blocks `ts-rdg-answers` for a wrong claim has the retry run once and pass | PRL-B15, PRL-AC15, PRL-B13, OWQ-B11, GFC-AC7 |
| R6 | AC 3 | The outcome record of `ts-rdg-cited` names the check as its verifier (its text widened for GFC-B6) and that of `ts-rdg-answers` the judge; the unit page and the 0.9.1 change note say the same | GFC-B7, GFC-AC7, GFC-B6 |

## 2. Phases

### Phase 1: A cited file, range and id are decided by the check before the judge

Goal: in fixture runs of the package through its public run entry, a scripted reply that cites a missing file, a range past the end of a file and an id the file does not hold, each in its own run, fails the check naming the place with no judge session for that attempt, the retry's brief names the place, and the scripted retry that cites a place that exists reaches the judge; the outcome record and the unit page carry `ts-rdg-cited` as check-verified with its widened text (R1, R6).
Weight: heavy (many-tests)

### Phase 2: A file that exists is not listed as not read

Goal: a finding that lists an existing file after `Not read:` fails the check with the fix of the task, one that lists a missing file or says what it searched passes, a file named after `Reach:` is not read as unread, and the finding of an uncertainty row that opens `Not answered:` reaches the judge; the check's fixtures under `evals/checks/read_gap/` hold each must-fail finding naming `ts-rdg-cited` (R2).
Weight: medium

### Phase 3: The step and the judge are told

Goal: the prompt of the first attempt of a reading item names the four refusals, the citation form, the `Not read:` list, the one-line marker rule and the words of OWQ-B11, a first reply that obeys passes on its first attempt, and the judge's brief says what the check settled while the judge's input of a finding that passes the check holds the check's result (R3, R4).
Weight: medium

### Phase 4: What stays, and the records

Goal: the existing stand-in runs of `tests/test_parallel_reading.py` and `tests/test_owner_pause.py` pass as on the base, a fixture run in which a scripted judge blocks `ts-rdg-answers` for a wrong claim has the retry run once and pass, the pin `unit.gate.check is None` is replaced, and the change note E0.9.1-9 records the check, the briefs and the changed `verified_by` (R5, R6).
Weight: light

## 3. Verification

- `cd plugins/temperspec-tgraph && python -m pytest`
- `cd plugins/temperspec-tgraph && ruff check .`
- `cd plugins/tempergraph/engine && python -m pytest tests/test_workflow_packages.py`

The first command runs every test file of the package, among them every file that carries an id of `gap-finding-check.spec.md`, `judge-reading.spec.md` or `read-gap.spec.md`, every test that globs the spec files of `plugins/temperspec-tgraph/docs/specs/` and every test that names a file the rows change by its path. The third runs the engine's test that loads each workflow package and runs its tests. The expand step writes the proof table.

## 4. Docs to update

- `plugins/temperspec-tgraph/docs/specs/read-gap.spec.md`: the row of `ts-rdg-cited` carries the widened text of the outcome record, because the docs check ties each row to its record by id and text
