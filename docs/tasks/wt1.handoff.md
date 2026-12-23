# Hand-off: wt1

## Problem

The reading step of the full discovery takes at most 20 rows to read: every gap row, and each `Blocks` or `Shapes` uncertainty row routed to code, docs or source. The triage check passes a longer note and the triage prompt names no number, so the run stops at the reading step until an operator sends it back. The triage check and its preview must refuse such a note, against the number the workflow declares, and the triage step must be told that number.

## Gaps closed

- G1: `plugins/temperspec-tgraph/docs/specs/parallel-reading.spec.md` (PRL-B17, PRL-B18, PRL-B19; PRL-AC18 to PRL-AC21 and PRL-AC23) and `plugins/temperspec-tgraph/docs/specs/triage.spec.md` (`ts-tri-form` holds the number; its Overview says why)
- G2: `plugins/temperspec-tgraph/docs/specs/parallel-reading.spec.md` (PRL-B20, PRL-AC24) and `plugins/temperspec-tgraph/docs/specs/triage.spec.md` (package fact `ts-tri-told`)
- G3: `plugins/temperspec-tgraph/docs/specs/triage.spec.md` (`ts-tri-previewed` names `ts-tri-form`) and `plugins/temperspec-tgraph/docs/specs/parallel-reading.spec.md` (PRL-B18, PRL-AC22)
- G4: `plugins/temperspec-tgraph/docs/specs/parallel-reading.spec.md` (PRL-B16, PRL-AC16, PRL-AC17). `read-gap.spec.md` is unchanged: its two criteria judge the findings of one reading, and which rows are read is a rule of parallel reading

## Uncertainties closed

- U1: Answered: marking a gap row `Covered by` alone does not shorten the list, because `gap_item_texts` takes every gap row, covered or not, once under its first number (`plugins/temperspec-tgraph/workflow/temperspec/routing.py`, lines 86-96; `plugins/temperspec-tgraph/tests/test_parallel_reading.py`, lines 71-84). The list gets shorter when rows are merged into one line, rows covered at the same place included, or when a question that a read document answers is no uncertainty row (`plugins/temperspec-tgraph/prompts/triage.md`, line 41). So PRL-B19 has the fix say that a covered row still counts
- U2: Assumed: the number is held by the existing form criterion `ts-tri-form`, not by a criterion of its own (criterion 1 allows either and asks the spec to say why). It changes the least: no new id and no further blocker in the triage gate. If wrong: a failure for the number is not told apart by its id from other form failures, and moving the rule later costs a new blocker, a revision of `outcome.json` and new pinned counts

## Changed documents

- `plugins/temperspec-tgraph/docs/specs/parallel-reading.spec.md`: new PRL-B16 to PRL-B20 and PRL-AC16 to PRL-AC24; PRL-B1 bounded by PRL-B16 so the two agree; a `Depends on` row for the engine's map spec; a `Does not own` row; the open question that said a list takes 50 items now says 20
- `plugins/temperspec-tgraph/docs/specs/triage.spec.md`: `ts-tri-form` and `ts-tri-previewed` reworded (`each open question as a row` is now `in a row`, since merged questions share one), `ts-tri-told` added, one sentence of reason in the Overview, a `Depends on` section

## Decisions

- The triage note lists no owner decision
- The number is not raised and no list is cut to fit (stated by the task)
- A note over the number fails whatever route it takes (assumption A1 of the triage note; PRL-B17)

## Architectural behaviours

- PNT-B1: met. The new spec lines name no repository's documents, and the finding and the prompt sentence they ask for need none

## Inferred behaviours

- PRL-B16: extracted for G4; read in `plugins/temperspec-tgraph/workflow/temperspec/__init__.py` (lines 261-268, no `max_items`), `plugins/tempergraph/engine/src/tempergraph/api.py` (lines 312-325) and `plugins/tempergraph/engine/src/tempergraph/run/mapping.py` (lines 97-99); the counting of rows is tested in `plugins/temperspec-tgraph/tests/test_parallel_reading.py` (lines 64-84)
- PRL-B19, `a covered row still counts`: the task asks only for the three instructions; read in `plugins/temperspec-tgraph/workflow/temperspec/routing.py` (lines 86-96), tested in `plugins/temperspec-tgraph/tests/test_parallel_reading.py` (lines 82-84)
- PRL-B19 and PRL-B20, `one row with one number`: read in `plugins/temperspec-tgraph/workflow/temperspec/specfmt.py` (line 118): an uncertainty line that opens `U2, U3` is not read as a row

## Open questions

- None

## Left to the plan

- How the check and the prompt get the declared number: a value rendered into the prompt, or a test that the two agree (U3)
- Criterion 1 asks for the map's own function, but `gap_items` reads the file at `ctx.artifact`, which a preview does not have; the preview reads the note from the tasks folder, and `gap_item_texts` takes the note's text and applies no two-row rule
- A list of one row gives no item (`gap_items`), so the fixture of criterion 2 declares two or more
- A badly merged uncertainty line (`U2, U3 …`, `U2/U3 …`) matches no row form, and while another row is read no form finding reports it, so both questions drop out and the count falls (`specfmt.py`, lines 118 and 674-706; read, not run). PRL-B19 only tells the step to keep one number; no criterion asks the check to catch it
- The rule file says one row per gap and one row for each question (`plugins/temperspec-tgraph/rules/task-notes.rule.md`, lines 58 and 63), and so does the prompt for questions (line 41). A merged row departs from that; decide whether those sentences change, and refresh `.claude/rules/temperspec/` with `install_rules.py --update` if the rule does
- A merged gap row has only its first `Covered by` pair read and verified (`specfmt.py`, lines 568-573); a partly covered gap is not marked; `Owner decisions` entries answer rows by number
- A merged uncertainty row has one category, one impact and one route
- A note that cannot be brought within the number by merging: the triage retries are spent and the run stops at triage; nobody is asked
- A run already past the triage gate when the package is upgraded, or when the declared number is lowered, still stops at the reading step
- PRL-B16 and the open question of `parallel-reading.spec.md` state 20; a changed declaration changes those lines too

## Reach

- `plugins/temperspec-tgraph/outcome.json` (lines 485-495): the `ts-tri-form` record mirrors the spec row; its text and check method change, with a revision entry
- `plugins/temperspec-tgraph/tests/test_gate_criteria.py` (lines 117-121): counts 34 package facts; `ts-tri-told` makes 35 and needs a test that carries its id (GCR-B3)
- `plugins/temperspec-tgraph/tests/test_triage_preview.py` (lines 129-138): compares only the `ts-tri-route` failures of preview and gate
- `plugins/temperspec-tgraph/tests/test_intent_and_uncertainties.py` (lines 240-249): reads the text of `ts-tri-form` in the outcome record
- `plugins/temperspec-tgraph/workflow/temperspec/checks.py` (line 4419): the reading gate's check takes its item's row from `gap_item_texts`
- `plugins/temperspec-tgraph/workflow/temperspec/places.py` (line 338): the readers' list has its own number, not touched

## Reading list

- `plugins/temperspec-tgraph/docs/specs/parallel-reading.spec.md` (PRL-B1, PRL-B16 to PRL-B20, PRL-AC16 to PRL-AC24): the behaviours to build
- `plugins/temperspec-tgraph/docs/specs/triage.spec.md` (`ts-tri-form`, `ts-tri-previewed`, `ts-tri-told`): the gate criterion and the package facts
- `plugins/temperspec-tgraph/workflow/temperspec/__init__.py` (lines 217-268): the triage step, how a value reaches its prompt, and the `read_gap` map
- `plugins/temperspec-tgraph/workflow/temperspec/routing.py` (lines 77-96): `gap_items` and `gap_item_texts`, the counting
- `plugins/temperspec-tgraph/workflow/temperspec/checks.py` (lines 1008-1083): `triage_check` and how its preview reads the note
- `plugins/temperspec-tgraph/workflow/temperspec/specfmt.py` (lines 97-118, 536-600): the row forms and the rows that are read
- `plugins/tempergraph/engine/src/tempergraph/run/mapping.py` (lines 28, 57-99): where the map reads and refuses a long list; engine, read only
- `plugins/tempergraph/engine/src/tempergraph/api.py` (lines 312-325): the default `max_items` of 20; engine, read only
- `plugins/temperspec-tgraph/prompts/triage.md` (lines 10, 41, 46-50, 70): where the sentence goes, the row rule and the preview
- `plugins/temperspec-tgraph/outcome.json` (lines 485-495): the `ts-tri-form` record
- `plugins/temperspec-tgraph/tests/test_triage_preview.py` (lines 80-138): runs the gate's check and its preview on a note
- `plugins/temperspec-tgraph/tests/test_parallel_reading.py` (lines 55-100): notes for `gap_items` and the declaration of `read_gap`
- `plugins/temperspec-tgraph/tests/test_temperspec.py` (lines 194-213): a test that holds a number a prompt states
- `plugins/temperspec-tgraph/changes/0.10.0.json` (lines 1-60): the shape of a change note; the next free id is read at the end of the file
- `tempergraph.commands.json` (line 26): the package's test command
