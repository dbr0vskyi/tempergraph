# Code report: j1a

## Verification

Phase runs (plain commands, `-n 0` where noted), as the phases saw them:

- Phase 1: `tests/test_judgement_commit.py` passed, 3 tests.
- Phase 2: `tests/test_eval_harvest_replay.py` passed, 6 tests (`-n 0`).
- Phase 3: `tests/test_calibration.py` and `tests/test_calibration_case_intake.py` passed, 39 tests.
- Phase 4: `tests/test_calibration_case_intake.py` passed, 20 tests (`-n 0`).
- Phase 5: `tests/test_calibration_case_intake.py` passed, 20 tests (`-n 0`).
- Phase 6: `tests/test_cli.py` and `tests/test_eval_harvest_replay.py` passed.

Plan verification commands (each run once, through the check preview, after the plan was marked completed and this report written; the preview's result is the gate's evidence):

- `cd plugins/tempergraph/engine && python -m pytest tests/test_calibration_case_intake.py tests/test_judgement_commit.py tests/test_eval_harvest_replay.py tests/test_calibration.py tests/test_cli.py`
- `cd plugins/tempergraph/engine && python -m pytest`
- `cd plugins/tempergraph/engine && ruff check src tests`
- `cd plugins/tempergraph/engine && mypy`

This visit built no row: every row of every phase already carried its mark from earlier visits. It kept the plan's status `completed` and rewrote this report. It fixed one finding of the earlier gate: `improve/intake.py` `check_rewrite` compared an offered line with the graded workspace for every file, and CCI-B7 compares it only for a file under `workspace/` (the local evidence is still compared for every file). The new test `test_a_workspace_line_is_compared_only_for_files_under_workspace` (CCI-AC7, in `tests/test_calibration_case_intake.py`) was seen to fail first (`request.md` and `account.md` refused) and then passed with the fix; the file's 21 tests passed (`-n 0`).

This visit fixed the two blocking findings of the independent review (no row was built; every row already carried its mark):

- `improve/harvest.py` `_trip_backs` took the attempt of a gate's `PROCEED` and the later gate's attempt from the `gate` record, which the engine writes with a null `attempt` (`RunLog` sets the envelope key to null), so no trip back was found on a real run log. It now reads the attempt of the `judgement` record written just before the gate when the gate record names none. The new test `test_a_trip_back_is_found_in_the_log_of_a_real_run` (LIF-AC17, in `tests/test_eval_harvest_replay.py`) runs a real two-visit thread, asserts its gate records carry a null attempt, and was seen to fail first (no candidate) and then pass; it asserts the candidate's origin attempt and the later gate's attempt equal those of the `judgement` records, a second harvest is idempotent, and the last gate has no candidate. The hand-written logs of the earlier tests, which set `attempt` on the gate record, still pass.
- `cli/improve.py` `_case_verbs` took the part of the thread before the first `/` as the workflow and refused an alias with exit 2. It now resolves the selector with `_one` (`cli/main.py`), the helper the other thread verbs use, so `evals draft` takes `<workflow>/<task id>` or an alias, and a selector that names no thread is refused with exit 2 and the usual message. The new test `test_evals_draft_takes_a_thread_by_its_alias` (ROP-AC18, in `tests/test_cli.py`) drafts by alias and by thread id (same draft) and checks an unknown selector exits 2 with the state root byte-equal; it failed first (exit 2 for the alias) and passed with the fix.
- Test runs of this visit (plain commands, `-n 0`): `tests/test_eval_harvest_replay.py`, `tests/test_cli.py` and `tests/test_calibration_case_intake.py` passed.

The earlier failure of `tests/test_engine_names_no_workflow_setting.py::test_ac4_no_live_document_or_test_cites_a_removed_id` (two retired ids reused for the synopses) was fixed by the trip back to discovery: the spec now holds ROP-B20 and ROP-AC18, and a search of `plugins/` outside `docs/plans` and `docs/tasks` finds no ROP-B16 or ROP-AC14. The docstring of `_case_verbs` (`cli/improve.py` line 341) cites ROP-B20 and the comment on `test_calibration_case_verbs_synopses_and_refusals` (`tests/test_cli.py` line 153) cites ROP-AC18 (ROP-B20).

Specs read for step 7 outside the plan's front matter: `plugins/tempergraph/docs/specs/run-outcome.spec.md` (OUT line 143: an escape is a harvest candidate for `evals harvest outcome`, still true) and `plugins/tempergraph/docs/specs/blueprint-and-scaffold.spec.md` (line 159: a trial's candidate case becomes `reviewed` only through `evals label`, still true; the authoring trial's own writer was left as it is). Neither is made false. Also read behaviour by behaviour against `improve/harvest.py` and `improve/intake.py`: LIF-B14 and LIF-B17 in `lifecycle-and-evals.spec.md` (candidates hold origin, suggested statuses, produced keys and workspace and no request or review text; an escape names no criterion) and FBK-B15 in `feedback-and-judge-reliability.spec.md` (review text stays in local evidence: `intake.py` reads it only to compare lines and prints, logs and writes no line). None is made false. `skills/evals/SKILL.md` steps 3 and 5 and `docs/guides/improving-workflows.guide.md` lines 153 to 168 were opened and agree with the verbs.

## Deviations

- Row 4.6: the metadata `writes` of the observer graph's snapshots is empty, so the snapshot is chosen by `next` holding the gate's judge-gate node plus `attempts[gate].attempt`, which is the snapshot the judge node wrote.
- Row 4.7: the workspace export reads the recorded workspace path and falls back to the state root's repository; it uses `git ls-tree` and `cat-file`, regular files only.
- Phase 5: an account is stored as one flattened line, so the refusal test offers that whole line; the feedback canary is written into the checkpoint state by a state write after the run (`plant_feedback`), since a fixture run holds no person's feedback; the importer test allows only `improve.py`, the CLI verb module, to import `intake.py`; a missing evidence folder is read as no lines, an evidence path that is not a folder refuses; `intake.add(root, spec, gate, case_id, draft_id, fixture)` is the signature the CLI calls.
- Phase 2: a test added to row 2.2's file asserts that the `labels grades` figures are equal before and after a harvest.
- A map or contest unit with the same attempt number on more than one `judgement` record: `evals draft` exits 2 before writing and says the attempt is ambiguous (no spec states more).
- `evals add` fails closed: a source it needs and cannot read (checkpoint, evidence, commit) gives exit 2 and writes nothing; a link in the offered folder is refused.
- Where text is read from: the request, inputs and accounts from the checkpoint history; answers and feedback from the thread state and run evidence; reviews from `evidence/pull_request.jsonl` and the files under `evidence/`.
- Visit after the second independent review (no row built; every row already carried its mark):

- Finding 1 (blocking, fixed): `improve/intake.py` `reach_of` counted every backticked identifier, so "Reads `notes` and checks `verdict`" (one reference key, one subject key) got no reach. It now keeps only the backticked keys that are keys of the references the attempt held and records a reach when exactly one remains (CCI-B5, task criterion 4). The test is the CCI-AC4 test `test_a_reach_is_drafted_for_a_blocker_that_names_one_held_reference`: a criterion `ce` "Reads `notes` and checks `verdict`" was added and the draft's reach is asserted as `{"ca": "notes", "ce": "notes"}`, while two reference keys, none, and a key the references lack still give none. I edited the test before the source in this visit but did not run the test against the old source, so I did not see it fail first.
- Finding 5 (fixed): the feedback canary of `run_with_canaries` is now written where a person's feedback is kept, the checkpoint state's `feedback` channel (new helper `plant_feedback` in `tests/test_calibration_case_intake.py`, using `open_saver`, `observer_graph` and `update_values` of `durability/checkpoint.py`), and no longer in `evidence/record.json`; the helper asserts the canary is in the checkpoint's state and in no evidence file. I checked that the CCI-AC6 test `test_a_line_of_the_threads_text_is_refused_by_file_and_line_only` fails (`DID NOT RAISE CalibrationError` for the feedback line) when `_thread_lines` leaves out the `feedback` channel of the snapshots, and passes with the reader restored (a temporary edit, undone; `intake.py` differs from the last commit only in `reach_of`).
- Test run of this visit (plain command, `-n 0`): `tests/test_calibration_case_intake.py` passed, 21 tests.
- Open, not fixed here, to be filed as issues: finding 2 (`improve/harvest.py` line 131: a label candidate written before this change keeps its old `suggested` list until its origin changes, so LIF-B22 holds only for new candidates); finding 3 (`improve/harvest.py` line 72: a trip back is recognised only for a later gate whose verdict and token are both `BACK`, and the re-arm path of `gate.py`, which returns the token `BACK` with another verdict, gets no candidate; no test covers it); finding 4 (`improve/calibration.py` line 1026: `needed` lists the reviewed cases that lack a reach only once the rule `variant out_of_reach scored` fails, which needs a score, so an unscored gate does not list them). The earlier review's finding 3 (a first trip back overwritten by a later one for the same attempt) is also still open.

This visit changed `improve/harvest.py` (row 2.4's file), `cli/improve.py` (rows 6.3 and 6.4's file), `tests/test_eval_harvest_replay.py` (rows 2.1, 2.2, 6.2's file) and `tests/test_cli.py` (row 6.1's file) to fix the review's findings; those rows keep their marks, since each file is the one its row names and the rows' change cells still describe what the files hold. The plan was not edited.
- No row left unmarked. No file outside the plan's rows was changed in this visit beyond this report.
