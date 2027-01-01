# The setup fallback check reads the reason under Not covered however the sentence is capitalised, and no check of the package compares a fixed sentence case by case

Ready (2027-01-01), stream B (live check B2: the reading steps of a real run on the antigravity executor), TEMPERSPEC package, `plugins/temperspec-tgraph`. Small size, one run, target 12 USD.

Start note (operator, written by an agent; no decision of the owner is quoted). Issue #761. The stream runs `read_component` and `read_gap` on the antigravity executor by the operator's choice; this changes nothing in what the run must deliver. Evidence: on 2027-01-01 thread `temperspec/agylive4` paused at `setup` with `check_repeat`. Both attempts failed `ts-set-fallback`, although the setup note's Not covered section held "The request names no component folder, so setup read and specified every component." `workflow/temperspec/checks.py:947` tests `str(scope["reason"]) in " ".join(note.split())`: a case-sensitive substring of `routing.NAMES_NONE` (lower case "the") anywhere in the note. The fix text the check gives ("write under Not covered that the request names no component folder") leads a step to exactly the sentence that fails.

Known to bear on it, read before the plan: #761; `workflow/temperspec/checks.py` `_setup_scope` and the setup note reader; `workflow/temperspec/routing.py` (`NAMES_NONE`, `list_components`); the spec that owns `ts-set-fallback` (search the package's specs for the id); `rules/task-notes.rule.md` (the setup note's sections).

## Acceptance criteria

1. `ts-set-fallback` passes a setup note whose Not covered section states the scope reason, whatever the letter case of the sentence and however it is broken over lines; other words in the same sentence do not hide it.
2. `ts-set-fallback` fails a note that states the reason only outside Not covered, and a note that does not state it, with a fix text that a step following it word for word passes.
3. The spec behaviour that owns `ts-set-fallback` says where the reason is written and how the check reads it, with an acceptance criterion a test can decide.
4. Every other check of the package that compares a fixed sentence or phrase of a step's note with a case-sensitive or whole-document substring is listed in the code report with its place; each one whose fix text a step could follow and still fail is fixed the same way in this run, with a test; each one left as it is gets a reason in the report.
5. Tests, model-free, each failing at the base: a note with the reason capitalised at the start of a Not covered bullet (passes); the reason only in another section (fails); no reason (fails); one case for each check fixed under criterion 4.
6. Every changed behaviour has a spec behaviour with an acceptance criterion a test can decide; ids are numbered on with each spec's own prefix; each spec stays within 30,720 bytes and 400 lines; no test only searches a document's text.

Version and notes: one note in the package's changes file of the unreleased version (next free id read at the run's base), written for a user: the setup step's fallback check now accepts the reason however the sentence is capitalised; line within 25 words.

Verify: the package's declared commands (`plugins/temperspec-tgraph/tests` files the run adds and touches, `test_spec_form.py`, `test_spec_budget.py`, `test_release_content.py`, `test_docs.py` with `-n 0`), and the stamp renewed with `tempergraph author verify plugins/temperspec-tgraph` by the operator at landing.

## Out of scope

What setup specifies, the scope modes, `routing.NAMES_NONE`'s wording, the engine.

Must not run beside: cc1 only if it touches `_setup_scope` (it does not: its change is in the code step's checks).

Likely files (under `plugins/temperspec-tgraph/` unless noted): `workflow/temperspec/checks.py`, `tests/test_setup*.py` or the file that tests `_setup_scope`, the spec that owns `ts-set-fallback`, the changes file.
