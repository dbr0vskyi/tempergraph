---
task: le1
complexity: complex
status: planned
specs: [plugins/tempergraph/docs/specs/post-pass-defect-records.spec.md, plugins/tempergraph/docs/specs/plugin-shell.spec.md, plugins/tempergraph/docs/specs/filed-finding-recurrence.spec.md, plugins/tempergraph/docs/specs/improvement-data.spec.md, plugins/tempergraph/docs/specs/caller-provenance.spec.md]
---

# Plan: a defect found after a run passed is recorded against the run and reaches the loop

## 0. Hand-off

- Triage note: `docs/tasks/le1.triage.md`; hand-off: `docs/tasks/le1.handoff.md`
- Specs read: `plugins/tempergraph/docs/specs/post-pass-defect-records.spec.md` (PPD-B1 to PPD-B21, PPD-AC1 to PPD-AC11), `plugins/tempergraph/docs/specs/plugin-shell.spec.md` (SHL-B21, SHL-AC10)
- Extra files opened beside the hand-off's reading list: `tempergraph.commands.json` and `tempergraph.regenerations.json` (the declared commands; `data/changelog` is bookkeeping, so the change note gets no regeneration row), `plugins/tempergraph/engine/src/tempergraph/improve/params.py` and `improve/loop_report.py` (where the figure and the switch stand), `plugins/tempergraph/engine/src/tempergraph/improve/record.py` (lines 318-351: a segment's findings are appended to the findings document, so a finding of a record that stands in it is kept), `README.md` and the guide `plugins/tempergraph/docs/guides/improving-workflows.guide.md` (the `improve` verbs they name).
- Why this design: the record store is a new module beside the fix store (`improve/fixes.py`: one JSON-lines file under `improve/`, one lock, append only), so no existing label, escape or harvest behaviour changes (triage A1). The finding of a record is appended to the thread's `findings.json` at the write, as `escape.record` appends an escape, and removed from it at a withdrawal, so every reader (`improve backlog`, `fix`, `filed`, `held`, the loop child) reads it with no change to its reading and a removed thread has none (PPD-B15, PPD-B18). The loop decides it in a pass of its own that makes a ticket with a lens flag of its own and no session.
- Names settled here (U7): the record verb `improve defect` (one record from options, or many with `--file`), the withdraw verb `improve defect-withdraw <id>`, the reading verb `improve defects` with a thread (the listing) or `--workflow` (the table); the writer comes from `env.caller(a)` and the options of `improve fix` (`_caller_options`), so `--relayed` is refused as that verb refuses it (PRV-B14: the writer depends on the caller's kind only). The module is `improve/defects.py`; the store `improve/defects.jsonl`, its lock `improve/defects.lock`, the notes `improve/defect-notes.jsonl` (owner-only mode, scrubbed, capped at 2,000 characters); the lens word is `defect`; the cause code is `defect:<kind>:<criterion or none>` with the registry entry `defect` (class `fault`, side `workflow`, a remedy line, detail type `id`), so `cause_of` reads its base; the fingerprint is `record.fingerprint("workflow", workflow, cause, "")`, the unit slot fixed empty so that PPD-B16 holds; the finding's `at` is the record's time, so a record written after a fix counts as a sighting since it (FFR-B12).
- Detail rows and "Left to the plan" lines, each settled:
  - U6 (refusals): requirement R1 and R2; order: words, thread (a finished thread of the state root), version read, unit, criterion, commit; the thread's workflow version and criteria are read as `child.hand_off` reads them (`record.unit_decls` and the outcome's final criteria of the spec of the thread's version); a version that cannot be read refuses with exit 2 and writes nothing; every message names the option, never the value.
  - U7 (names): R1, R5, R9, R12 (help lines, README, guide).
  - Cause code, registry entry, fingerprint, lens word, the friction exclusion (`record.py` line 250, `child.py` line 577, `kept_findings.py`, `report_sets.LENSES`): R6.
  - Where the finding is kept, withdrawal and a removed thread: R6, R2.
  - How the loop is told (ticket, `TEMPERGRAPH_LOOP`, autonomy, dry run, daily cap), the candidate of the new lens and `agent_record`: R8.
  - The time of the finding: R11. `--relayed`: R3. Two writes at once: R5 (the duplicate check and the append take one lock). The note: R4. The import (a blank line, a line that is no JSON object, a missing or unknown member, an unreadable file and a cap of 5,000 lines or 1 MiB all refuse the whole file with exit 2 naming the line): R5. A rerun or a sub-workflow child: R6 (a record names the workflow of the thread's folder and a unit of that workflow's version; a rerun is a thread of its own).
  - The loop report line and `FIGURE_PARAMS`, with the assertions of `plugins/tempergraph/engine/tests/test_autonomy.py` lines 327-349 holding unchanged: R10. The two operator sentences in `plugins/tempergraph/skills/operate/SKILL.md` step 4: R12. The change note in `0.13.0.json`: R12. The fixtures (stand-in executor that fails on any call, a fake code host, a state root of 600 finished runs and 400 records): R9, R8. The size of the new spec: not edited by the plan; the form test runs in the full suite.
- Tests not named by an id: the whole engine suite runs (`cd plugins/tempergraph/engine && python -m pytest`), so each test that names an edited file by its path, `test_spec_form.py`, `test_autonomy.py`, the skill structure test and `test_improve_fix.py` run with it.

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1, AC 9 | One verb appends a record of a defect found after a pass, with no model call; the kind, severity and decidability come from closed lists; an unknown or paused thread, a unit or criterion the version does not declare, a word outside its list and a commit that is no full commit id are refused with exit 2 naming the option, before any write | PPD-B1, PPD-B2, PPD-B3, PPD-AC1 |
| R2 | AC 1, AC 9 | Records are only appended; a record is withdrawn by a second record, shown marked withdrawn in the listing of its thread; an unknown or withdrawn id is refused | PPD-B5, PPD-B6, PPD-AC3 |
| R3 | AC 2, AC 9 | The writer is `person` only for a caller of kind `person`, else `agent`, taken from provenance, with no option that sets it | PPD-B4, PPD-AC2 |
| R4 | AC 3, AC 9 | A free-text note is kept in a local file of the state root, shown only by the listing of the thread, and reaches no finding, issue, comment, report, cluster name, aggregate row or carried thread; a canary test proves it | PPD-B7, PPD-AC4 |
| R5 | AC 4, AC 9 | Many records are imported from a file of JSON lines, all checked before any is written, one bad line refusing the whole file with exit 2 naming its number; a second import adds nothing and two identical lines are two records | PPD-B8, PPD-B9, PPD-AC5 |
| R6 | AC 5, AC 9 | Each record not withdrawn makes one fault finding of its thread with the cause code naming kind and criterion, a fingerprint of workflow, kind and criterion alone, a lens and cause told apart from an escape, and no finding for a withdrawn record | PPD-B15, PPD-B16, PPD-B17, PPD-B18, PPD-AC8 |
| R7 | AC 6, AC 9 | The backlog lists a cluster for a record seen by one thread, merges two threads' records of the same workflow, unit, kind and criterion, and `improve analyse` accepts the cluster | PPD-B19, PPD-AC9 |
| R8 | AC 6, AC 9 | The loop decides a record's finding in a pass of its own with no model session by the rules of any fault finding, honouring `TEMPERGRAPH_LOOP`; an agent's record is recorded `agent_record` and not filed while `defects.agent_may_file` is 0 and the parameter is listed with its provenance and its reason | PPD-B20, PPD-B21, PPD-AC11 |
| R9 | AC 7, AC 9 | The reading verb lists a thread's records (text and JSON) and a workflow's table of criteria, largest first, with counts by severity, decidability and writer, asking no host and starting no session, within 5 seconds on 600 finished runs and 400 records | PPD-B10, PPD-B11, PPD-B13, PPD-B14, PPD-AC6, PPD-AC7 |
| R10 | AC 7, AC 9 | `report --loop` prints, per workflow, records per real run finished inside the window beside its other figures, with the two writers' counts and `not enough runs` when no run finished | PPD-B12, PPD-B13, PPD-B14, PPD-AC7 |
| R11 | AC 8, AC 9 | The fix verb accepts the fingerprint of a record's finding and `improve filed` follows it (runs since, sightings since) | PPD-B15, PPD-B16, PPD-AC10 |
| R12 | AC 9 | The operator skill says in two sentences when and how to record such a defect; the README and the guide name the verbs; one change note of kind `added` in the 0.13.0 changelog; no test starts a live session, calls a code host or pins a note id; every new test carries its criterion id | SHL-B21, SHL-AC10 |

## 2. Phases

### Phase 1: The record store and its write verbs

Goal: `improve defect` appends one record or imports a file, `improve defect-withdraw` withdraws one, the writer comes from provenance, and the note stays local, all with no model call.
Weight: heavy (many-tests)

### Phase 2: The finding of a record

Goal: each record not withdrawn gives its thread one fault finding with its own cause code, lens and fingerprint, which every reader reads, which the backlog clusters at its first sighting and which the fix verb follows; a withdrawal removes it.
Weight: medium

### Phase 3: The loop decides it

Goal: a stored record is handed to the loop in a pass of its own, decided by the rules of any fault finding, with an agent's record recorded `agent_record` unless `defects.agent_may_file` is 1.
Weight: medium

### Phase 4: The reading verb and the figures

Goal: a person reads a thread's records, the table of criteria and the per-run figure on the loop report, within the time bound and with the two writers' counts apart.
Weight: medium

### Phase 5: Skill, guides and change note

Goal: the operator skill, the README, the guide and the 0.13.0 changelog tell a user when and how to record such a defect.
Weight: light

## 3. Verification

- `cd plugins/tempergraph/engine && python -m pytest`
- `cd plugins/tempergraph/engine && ruff check src tests`
- `cd plugins/tempergraph/engine && mypy`

## 4. Docs to update

- `README.md`: the list of `improve` verbs (line 107) gains `improve defect`, `improve defect-withdraw` and `improve defects`
- `plugins/tempergraph/docs/guides/improving-workflows.guide.md`: the guide's `improve` verbs (lines 140-142 and 185) gain the three verbs, the two writers' counts and the switch `defects.agent_may_file`
- `plugins/tempergraph/skills/operate/SKILL.md`: step 4, for a run that exited 0, gains the two sentences that say when and how to record a defect found after a pass (SHL-B21)
