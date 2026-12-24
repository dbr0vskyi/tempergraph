# Triage: wt1

## Task

Source: `batch-queue/tasks/wt1-the-triage-check-refuses-a-note-whose-list-is-longer-than-the-reading-step-takes.md`. The triage check refuses a note whose list of items for the reading step is longer than that step takes, and the triage step is told the number. Package `plugins/temperspec-tgraph` only; no engine source changes. Spec first, then the check and the prompt. A criterion that conflicts with an accepted decision record stops the run and asks, naming the record.

## Acceptance criteria

1. The check counts what the reading step would take. The triage check counts the entries of the note with the same function the reading step's map uses to extract them, and fails when there are more than that map takes, under a criterion of the check (an existing form criterion or one of its own, as the spec decides and says why). The finding says how many entries the note holds and how many the reading step takes, and its fix says to merge entries that one reading of the same place answers, to mark as covered with its place an entry already answered, and never to drop an open question.
2. One number, read from one place. The limit the check compares with is the limit of the reading step's map as declared in the workflow (or the engine's default when the workflow declares none), not a second literal; a test changes the declared limit on a fixture workflow and sees the check follow it.
3. The step sees it before it ends. The preview of the triage step's own check shows the same finding, so a step that reads its preview corrects the list without a failed gate.
4. The step is told. The triage prompt says in one sentence how many entries the reading step takes and how to stay within it without losing a question; the number in the prompt comes from the same place as the check's (no number written twice), or a test fails when the two differ.
5. Nothing else moves. A note within the limit passes exactly as before; the entries the reading step takes, their ids and their order are unchanged; the readers' list of a later gate and its own limit are not touched.
6. Tests in the package's suite, each failing at the base: a note with one entry more than the limit (the check fails, with both numbers in the finding); a note at the limit (passes); the fixture of criterion 2; the preview of criterion 3; the prompt and the check agree on the number. No test starts a live model session or pins a fixed change note id.
7. Every changed behaviour has a spec behaviour with an acceptance criterion a test can decide; ids are defined once; each spec stays within 30,720 bytes and 400 lines.

The task adds: the fails-on-the-base proof is made at the landing review, so no criterion asks a step to run a test at the base. One note in `plugins/temperspec-tgraph/changes/0.10.0.json` (next free id read at the run's base), written for a user: a triage note that lists more items than the reading step takes is now corrected inside triage and no longer stops the run. Stamp and generated files are renewed by the declared regeneration if they change. Verify with the package's commands in `tempergraph.commands.json` and `python .github/check-versions.py --base origin/main --head HEAD`.

## Intent

- Goal: no run stops at the reading step, waiting for an operator, because triage listed too many items; triage corrects the list itself
- In scope: a finding of the triage check and of its preview for a list over the limit; one sentence in the triage prompt; the specs, tests, change note and generated files that follow
- Out of scope: raising the limit; batching the reading step; the readers' list of gates and its limit; the limits of the other maps (component folders, plan phases); the engine's behaviour on a list over its limit; any other criterion of triage; any engine source
- Assumptions:
  - A1: the check fails a list over the limit whatever route the note takes, including a note whose rows are all `Covered by` and would take the short visit. If wrong: notes that never reach the reading step are refused, and the finding has to depend on the route
  - A2: the limit meant is that of the map `read_gap` over the entries `gap_items` extracts from the note, and nothing else in the note is counted. If wrong: the check compares the wrong list and the run still stops

## Existing documents

- `plugins/temperspec-tgraph/docs/specs/triage.spec.md`: the criteria of the triage check (`ts-tri-form`, `ts-tri-route` and others) and of the preview (`ts-tri-preview`, `ts-tri-previewed`, the latter naming only `ts-tri-route` findings); nothing on a limit of rows
- `plugins/temperspec-tgraph/docs/specs/parallel-reading.spec.md`: which rows the reading step reads, one session each (PRL-B1, PRL-B2); no limit stated
- `plugins/temperspec-tgraph/docs/specs/read-gap.spec.md`: the criteria of one gap's findings; nothing on how many rows are read
- `plugins/tempergraph/docs/specs/map-unit.spec.md`: a list longer than `max_items` stops the run with exit 4 (MAP-B7, MAP-B19); read only
- `plugins/tempergraph/docs/specs/gate-readers.spec.md`: the separate limit of a gate's readers' list; not touched
- Code read: `plugins/temperspec-tgraph/workflow/temperspec/__init__.py` lines 261-266 (the map `read_gap` declares no `max_items`, so the engine's default of 20 in `plugins/tempergraph/engine/src/tempergraph/api.py` line 313 applies); `plugins/temperspec-tgraph/workflow/temperspec/routing.py` lines 77-96 (`gap_items` takes every gap row, `Covered by` ones included, plus the readable working uncertainty rows, and gives none for fewer than two); `plugins/temperspec-tgraph/workflow/temperspec/checks.py` lines 1008-1083 (`triage_check` and its preview)

## Architectural behaviours

- PNT-B1: meets. The new finding, spec lines and prompt sentence name no repository's documents

## Uncertainties

- U1 existing behaviour: criterion 1's fix says to mark an already answered entry as covered with its place, while `gap_items` still counts a gap row that says `Covered by`; in which cases does that remedy shorten the list (for example several answered entries folded into one covered row, or an answered uncertainty row no longer listed), given that criterion 5 keeps the extraction unchanged? Shapes what the finding's fix and the prompt sentence tell the step to do. Route: code
- U2 names: is the finding under an existing form criterion (`ts-tri-form`) or a new criterion of the triage check, and why (the task leaves this to the spec)? Shapes which acceptance criterion the spec adds or rewords, and what the preview criterion names. Route: docs
- U3 dependencies: how do the check and the prompt obtain the declared limit (a value rendered into the prompt, or a test that the two agree)? Detail of the implementation, within criteria 2 and 4. Route: plan

## Gaps

- G1 spec gap: the triage check refuses a note with more items to read than the reading step takes, with both numbers and the remedy in the finding; owner `plugins/temperspec-tgraph/docs/specs/triage.spec.md`. Searched the package's specs for "max_items", "map_too_many", "20", "at most N rows/entries/items": no such rule. Findable
- G2 spec gap: the triage step is told how many items the reading step takes and how to stay within it, from the same number the check uses; owner `plugins/temperspec-tgraph/docs/specs/triage.spec.md`. Same search: nothing. Findable
- G3 spec update: the preview of the triage check shows the finding; `plugins/temperspec-tgraph/docs/specs/triage.spec.md` states the preview, but `ts-tri-previewed` names only the findings of `ts-tri-route`. Findable
- G4 existing behaviour: the reading step takes at most the limit of its list and a longer list stops the run before any reading session; owner `plugins/temperspec-tgraph/docs/specs/parallel-reading.spec.md` (PRL-B1 says one session for each row, with no limit; the task also names `read-gap.spec.md`). Searched the package's specs for "max_items", "map_too_many", "20": only other limits. The engine's MAP-B7 states the general stop. Findable

## Owner decisions

None

## Route

- Deliver: code
- Route: discovery
