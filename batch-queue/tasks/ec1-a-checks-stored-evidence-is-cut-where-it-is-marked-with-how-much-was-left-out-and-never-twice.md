# A check's stored evidence is cut only where the cut is marked and says how much was left out, so the judge's own marked cut counts the true size

Ready (2026-12-31), stream A, ENGINE (generic), `plugins/tempergraph`: every criterion is stated for any workflow and proven with an engine fixture that names none. Small size, one run, target 15 USD.

Start note (operator, written by an agent; no decision of the owner is quoted). Issue #752 (narrowed by its correction comment). Evidence: engine 0.14.0, `run/checks.py:1447` keeps the first 8,000 characters of a check's evidence with no mark; the judge's prompt then cuts evidence to a head and a tail of 4,000 and marks it (`run/judging.py`, RDR-B11). Evidence longer than 8,000 characters reaches the judge with a marker whose count of characters left out is too low, and a "tail" that is not the evidence's real tail. A fact a check writes past 8,000 characters is lost to every reader of the result unless the workflow keeps it in a file. The spec (CHK-B14, `docs/specs/check-contract-and-command-runs.spec.md`) names no length for stored evidence.

Known to bear on it, read before the plan: #752, #433 (a workflow now writes its related-spec statements to a file the judge is told to open when it sees the marker), #696, RDR-B11 and the spec that holds it, CHK-B14.

## Acceptance criteria

1. Evidence a check returns that is longer than the stored limit is kept so that the cut is marked where it falls with the number of characters left out, in the same wording family as the judge's marker; evidence within the limit is stored unchanged.
2. The judge's cut of stored evidence counts what was left out of the original evidence, not of the already clipped copy: a fixture with evidence over 8,000 characters shows the judge's input naming the true number left out.
3. A person can read the stored evidence's mark in `status --detail` or `logs --kind check` without a new verb, and the mark holds no text of the evidence.
4. The stored limit is stated once in the spec of CHK-B14 (or the spec that holds the stored evidence), with a behaviour and an acceptance criterion a test can decide; no number appears in the engine without a spec behaviour naming it.
5. A test with a large fixture change shows that a fact written in the check's first part and one written past the old limit are each either in the judge's input or named by the marker as left out; no test depends on a model.
6. The existing behaviours stay: scrubbing of evidence, RDR-B11's head and tail sizes for the judge, `environmental` and the result words.
7. Every changed behaviour has a spec behaviour with an acceptance criterion a test can decide; ids are numbered on with each spec's own prefix; each spec stays within 30,720 bytes and 400 lines.

Version and notes: one note in the engine's changelog file of the unreleased version (`src/tempergraph/data/changelog/`, next free id read at the run's base), written for a user: a check's long evidence is now cut once, with the cut marked and the number left out, so the judge's own cut counts the true size; line within 25 words.

Verify: the repository's declared commands for the engine (`python -m pytest` on the check, judging and spec-form/budget/docs tests and each file the run adds), `ruff check src tests`, `mypy` on the changed source files.

## Out of scope

Raising or removing any limit, changing what a workflow's check writes, the judge's head and tail sizes, files kept by a workflow.

Must not run beside: nothing known.

Likely files (under `plugins/tempergraph/engine/` unless noted): `src/tempergraph/run/checks.py`, `src/tempergraph/run/judging.py`, their tests, `../docs/specs/check-contract-and-command-runs.spec.md`, the changelog file.
