# A cause analysis whose main cause reads is recorded when one sub-cause does not pair, and the sub-cause left out is named

Ready (2027-01-01), stream C (loop improvement, confirmed), ENGINE (generic), `plugins/tempergraph`: every criterion is stated for any workflow and proven with an engine fixture that names none. Small size, one run, target 15 USD.

Start note (operator, written by an agent; no decision of the owner is quoted except: on 2026-12-31 the owner asked that stream C improve the loop and fix the engine issues observed and confirmed). Issue #750 and its comment of 2027-01-01. Evidence: `improve analyse temperspec a5b9b5fd3b6c284d` gave analysis `c40ae016d6d6`, refused `unparsed`, reason `pair`, `reason_field` `sub_causes`, `second_session` `skipped_repeats`, 1 session, 3.90 USD, every field empty. In `improve/analysis.py` `read_reply`, a sub-cause with every key and type whose place and remedy class do not pair sets `pair_fault`. After the main fields have read, that returns `Unreadable("pair", "sub_causes")`, so a reply whose main cause, place, remedy class, evidence, candidates and confidence all read is discarded because of one sub-cause. The record says `sub_causes` but not which one failed.

Known to bear on it, read before the plan: #750 with its comments, #278, #468; the specs `cause-analysis-diagnosis.spec.md` (CAD-B1 to CAD-B6, CAD-AC3) and the spec that holds CAN-B16 to CAN-B18 (the pairing of place and remedy class, the record fields); `improve/analysis.py` (`read_reply`, `_paired`, `ask`, `base_record`); `improve show` and `improve analyses`, which read the record; the proposer's reading of a recorded cause (PBR-B2, PBR-B4).

## Acceptance criteria

1. A reply whose main cause, place, remedy class, evidence, candidates and confidence read, and whose main place and remedy class pair, is recorded even when one or more of its sub-causes do not pair. Each sub-cause that reads and pairs is kept.
2. Each sub-cause left out is named in the record by its index, the class of its place and its remedy class, with no text of the reply, and `improve show` prints it. A pair fault of the main place and remedy class still refuses the analysis as today.
3. `improve analyses <workflow>` counts, per cause kind, the analyses recorded with a sub-cause left out, beside the refusals per reason.
4. The proposer starts from a record with sub-causes left out as from any recorded cause; a spec sentence says so.
5. A second session is still skipped for a reason a second session would repeat (CAD-B5), and started for the others, as today.
6. Tests, model-free, each failing at the base: a reply with one unpaired sub-cause and a reading main cause (recorded, one sub-cause named as left out); a reply with every sub-cause unpaired (recorded, no sub-cause kept); a reply whose main place and remedy class do not pair (refused `pair` as today); the count of criterion 3.
7. Every changed behaviour has a spec behaviour with an acceptance criterion a test can decide; ids are numbered on with each spec's own prefix; each spec stays within 30,720 bytes and 400 lines.

Version and notes: one note in the engine's changelog file of the unreleased version (`src/tempergraph/data/changelog/`, next free id read at the run's base), written for a user: a cause analysis is no longer lost when only one of its sub-causes is malformed; the sub-cause left out is named; line within 25 words.

Verify: the repository's declared commands for the engine (`python -m pytest` on the analysis, improve-show and spec-form/budget/docs/release-content tests and each file the run adds, with `-n 0`), `ruff check src tests`, `mypy` on the changed source files.

## Out of scope

Changing the pairing rule itself (which places pair with which remedy classes), the prompt of the analysis session, the re-ask of other reasons, the proposer's brief, items 2, 5 and 6 of #750.

Must not run beside: nothing known. op2 (live) changes `improve/record.py`; if this run must change it, it says so in the plan. ec2 (live) changes check evidence; cc1 is landing (temperspec package).

Likely files (under `plugins/tempergraph/engine/` unless noted): `src/tempergraph/improve/analysis.py`, the reader of `improve show` and `improve analyses`, their tests, `../docs/specs/cause-analysis-diagnosis.spec.md` and the spec that holds CAN-B16 to CAN-B18, the changelog file.
