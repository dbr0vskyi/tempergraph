# Code report: j1a

## Verification

Phase runs (plain commands, `-n 0` where noted), as the phases saw them:

- Phase 1: `tests/test_judgement_commit.py` passed.
- Phase 2: `tests/test_eval_harvest_replay.py` passed, 6 tests (`-n 0`).
- Phase 3: `tests/test_calibration_case_intake.py` and `tests/test_calibration.py` passed, 25 tests.
- Phase 4: `tests/test_calibration_case_intake.py` passed, 12 tests (`-n 0`); `ruff check` on `improve/intake.py` and the test file and `mypy` were clean.
- Phase 5: `tests/test_calibration_case_intake.py` passed, 20 tests (`-n 0`); ruff clean on the two files.
- Phase 6: `tests/test_cli.py` and `tests/test_eval_harvest_replay.py` passed (`-n 0`).

Plan verification commands (each run once, through the check preview, after the plan was marked completed and this report written; the preview's result is the gate's evidence):

- `cd plugins/tempergraph/engine && python -m pytest tests/test_calibration_case_intake.py tests/test_judgement_commit.py tests/test_eval_harvest_replay.py tests/test_calibration.py tests/test_cli.py`
- `cd plugins/tempergraph/engine && python -m pytest`
- `cd plugins/tempergraph/engine && ruff check src tests`
- `cd plugins/tempergraph/engine && mypy`

This visit built no row: every row of every phase already carried its mark from an earlier visit. It set the plan's status to `completed` and wrote this report.

Specs read for step 7 outside the plan's front matter: `plugins/tempergraph/docs/specs/run-outcome.spec.md` (OUT line 143: an escape is a harvest candidate for `evals harvest outcome`, still true) and `plugins/tempergraph/docs/specs/blueprint-and-scaffold.spec.md` (line 159: a trial's candidate case becomes `reviewed` only through `evals label`, still true; the authoring trial's own writer was left as it is). Neither is made false. The two example packages' fixture copies of specs under `plugins/temperspec-tgraph/evals/` are recorded data and not read.

## Preview result

The preview of `cd plugins/tempergraph/engine && python -m pytest` ended with 1 failed, 5313 passed, 22 skipped. The failing test is `tests/test_engine_names_no_workflow_setting.py::test_ac4_no_live_document_or_test_cites_a_removed_id`. It holds that no live document or test cites `ROP-B16` to `ROP-B19`, `ROP-AC14` to `ROP-AC17`, `DUR-B19`, `DUR-B20`, `DUR-AC19` or `DUR-AC20` (`REMOVED_IDS`, line 158), ids an earlier task retired. This task's spec and plan reuse `ROP-B16` and `ROP-AC14` for the new synopses of `evals draft`, `add` and `reach`: they are in `plugins/tempergraph/docs/specs/run-options.spec.md` (lines 132 and 154), which discovery wrote, and in `cli/improve.py` and `tests/test_cli.py` (row 6.1 proves `ROP-AC14`). A retired id is never reused (`documents.rule.md`), so the plan is at fault: the ids belong to discovery's spec edit. I did not edit the spec, the plan's ids or the other task's test. The other three commands of the plan: the first (5 files) was reused, `ruff check` and `mypy` ran and the preview listed no failure for them.

## Deviations

- The plan's `ROP-B16`/`ROP-AC14` collide with the retired ids pinned by `test_ac4_no_live_document_or_test_cites_a_removed_id`; see above. Unresolved: it needs new ids in `run-options.spec.md` and in rows 6.1, 6.3 and 6.4 of the plan, or a decision from the owner to take the ids out of that test's list.

- Row 4.6: the metadata `writes` of the observer graph's snapshots is empty, so the snapshot is chosen by `next` holding the gate's judge-gate node plus `attempts[gate].attempt`, which is the snapshot the judge node wrote.
- Row 4.7: the workspace export reads the recorded workspace path and falls back to the state root's repository; it uses `git ls-tree` and `cat-file`, regular files only.
- Phase 5: an account is stored as one flattened line, so the refusal test offers that whole line; the feedback canary sits in `evidence/record.json`, since feedback cannot be injected into a fixture run; the importer test allows only `improve.py`, the CLI verb module, to import `intake.py`; a missing evidence folder is read as no lines, an evidence path that is not a folder refuses; `intake.add(root, spec, gate, case_id, draft_id, fixture)` is the signature the CLI calls.
- Phase 2: a test added to row 2.2's file asserts that the `labels grades` figures are equal before and after a harvest.
- A map or contest unit with the same attempt number on more than one `judgement` record: `evals draft` exits 2 before writing and says the attempt is ambiguous (no spec states more).
- `evals add` fails closed: a source it needs and cannot read (checkpoint, evidence, commit) gives exit 2 and writes nothing; a link in the offered folder is refused.
- Where text is read from: the request, inputs and accounts from the checkpoint history; answers and feedback from the thread state and run evidence; reviews from `evidence/pull_request.jsonl` and the files under `evidence/`.
- Phase 6: the step-7 search of the spec folders was not done by that phase; it was done in this visit (above), with no spec found false.
- No row left unmarked. No file outside the plan's rows was changed in this visit beyond the plan's status and this report.
