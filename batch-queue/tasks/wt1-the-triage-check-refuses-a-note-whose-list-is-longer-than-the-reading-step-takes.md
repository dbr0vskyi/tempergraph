The triage check refuses a note whose list of items to read is longer than the reading step takes, and the triage step is told the number, so that the note is corrected inside triage and no run stops at the reading step for an operator (found on the operator's machine on 2026-12-23; issues: none filed)

Ready (2026-12-23), small, one run, target 12 USD. PACKAGE, `plugins/temperspec-tgraph` only: no engine source changes.

Start note (operator, 2026-12-23). The reading step is a map over the entries of the triage note and takes at most a declared number of them; a longer list stops the run there (exit 4, reason `map`, `map_too_many`) and only an operator can send it back. The triage check passes such a note today, and the triage prompt names no number. Spec first (`triage.spec.md`, `read-gap.spec.md`), then the check and the prompt. Do not raise the number: each entry is a paid reading, and the remedy is to merge entries one reading answers. If a criterion conflicts with an accepted decision record, the run stops and asks, naming the record. No other stop is expected.

Known to bear on it, read before the plan: `plugins/temperspec-tgraph/docs/specs/triage.spec.md`, `read-gap.spec.md`, `gap-reading-brief.spec.md`, `parallel-reading.spec.md`, `judge-reading.spec.md` (the readers' list of a gate, which has its own limit), the engine's `map-unit.spec.md` and `gate-readers.spec.md` under `plugins/tempergraph/docs/specs/` (what a list over its limit does: read only, nothing of the engine changes), and the code `plugins/temperspec-tgraph/workflow/temperspec/__init__.py` (the reading step's map: `items_from` the triage note, `extract=gap_items`; the limit it declares or inherits), `routing.py` (`gap_items`), `checks.py` (`triage_check`: the criteria `ts-tri-form`, `ts-tri-gaps` and the others; the preview of a step's own check), `prompts/triage.md`, `judges/triage.md`.

## Measured (the operator's machine, 2026-12-23)

- 432 lists were extracted for the reading step over 29 days; one was at the limit of 20 and none above it until today.
- Today two runs stopped there: one at its second visit with 26 entries, one at its first visit with 24. Both were design tasks with ten or more acceptance criteria, and both ran after the model behind the workflow's alias changed to a newer one. Each stop needed an operator to rewind the run to triage with the limit explained; triage then wrote a list within the limit at once.
- The triage check passed both notes; the triage judge passed them too.

## Acceptance criteria

1. The check counts what the reading step would take. The triage check counts the entries of the note with the same function the reading step's map uses to extract them, and fails when there are more than that map takes, under a criterion of the check (an existing form criterion or one of its own, as the spec decides and says why). The finding says how many entries the note holds and how many the reading step takes, and its fix says to merge entries that one reading of the same place answers, to mark as covered with its place an entry already answered, and never to drop an open question.
2. One number, read from one place. The limit the check compares with is the limit of the reading step's map as declared in the workflow (or the engine's default when the workflow declares none), not a second literal; a test changes the declared limit on a fixture workflow and sees the check follow it.
3. The step sees it before it ends. The preview of the triage step's own check shows the same finding, so a step that reads its preview corrects the list without a failed gate.
4. The step is told. The triage prompt says in one sentence how many entries the reading step takes and how to stay within it without losing a question; the number in the prompt comes from the same place as the check's (no number written twice), or a test fails when the two differ.
5. Nothing else moves. A note within the limit passes exactly as before; the entries the reading step takes, their ids and their order are unchanged; the readers' list of a later gate and its own limit are not touched.
6. Tests in the package's suite, each failing at the base: a note with one entry more than the limit (the check fails, with both numbers in the finding); a note at the limit (passes); the fixture of criterion 2; the preview of criterion 3; the prompt and the check agree on the number. No test starts a live model session or pins a fixed change note id.
7. Every changed behaviour has a spec behaviour with an acceptance criterion a test can decide; ids are defined once; each spec stays within 30,720 bytes and 400 lines.

The fails-on-the-base proof is made at the landing review; no criterion asks a step to run a test at the base.

Version and notes: the integration branch holds the unreleased package version 0.10.0; one note in `plugins/temperspec-tgraph/changes/0.10.0.json`, next free id read at the run's base, written for a user: a triage note that lists more items than the reading step takes is now corrected inside triage and no longer stops the run. The package's stamp and generated files are renewed by the repository's declared regeneration if they change.

Verify: the repository's declared commands for this package (`tempergraph.commands.json`), and `python .github/check-versions.py --base origin/main --head HEAD`.

## Proposed design (not binding)

- `triage_check` calls `gap_items` on the note and compares the count with the map's limit read from the workflow's declaration.
- The prompt takes the number as a rendered value.

## Out of scope

Raising the limit; batching the reading step; the readers' list of gates; the engine's behaviour on a list over its limit; any other criterion of triage.

Likely files: `workflow/temperspec/checks.py`, `workflow/temperspec/__init__.py` (only to expose the limit), `prompts/triage.md`, `docs/specs/triage.spec.md`, `docs/specs/read-gap.spec.md`, tests, one change note, the stamp.

Must not run beside: a run that edits the package's `checks.py` or `prompts/triage.md`.
