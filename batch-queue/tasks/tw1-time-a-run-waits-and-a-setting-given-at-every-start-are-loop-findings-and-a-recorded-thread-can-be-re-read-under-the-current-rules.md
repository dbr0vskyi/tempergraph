# Time a run waits, and a setting given the same way at start after start, are loop findings, and what the current rules make of a recorded thread can be read without writing anything

Draft (2027-01-01), stream A (loop and engine), ENGINE (generic), `plugins/tempergraph`. Every criterion is stated for any workflow and proven with an engine fixture that names none. Medium to large; one run, target 40 USD. If the plan finds it too big, it splits at plan: criteria 1 to 3 first, because the later requests are checked through them.

Start note (operator, written by an agent; the owner's words quoted are "we should make sure our engine and workflows provide all the data needed for self-improvement; we should not loose signals" (2026-12-23) and "We should treat orchestration (one which above runs) guidance, comments as feedback, are we doing it already?" (2026-12-24)). The request covers new issues #781 (waits make no finding) and #782 (repeated overrides make no finding), with the comment on #699.

Evidence:
- The engine records every wait for the machine's command turn (`turn_wait`) and for an outside source's answer (`outside_wait`). No cause reads either: inside `improve/` the kinds appear only in the list of record kinds (`improve/report_sets.py:79`).
- Every finding carries `overridden_keys` (`improve/record.py:402-403`). Nothing counts them.
- Measured on the 36 `temperspec` threads with an event since 2026-12-28:
  - 135,109 s of turn wait in 10 threads (`temperspec/nl1` 55,094 s, `temperspec/ag4` 31,819 s, `temperspec/dr1` 17,348 s);
  - 69 of 138 outside calls in 19 threads ended `not finished`;
  - 91 to 93 of 95 segment starts carried the same seven overridden keys.
- Over the whole store: 471.8 h of turn wait; 34 resumes in 28 threads gave a check time limit again (`code.check_timeout_s` or `outcome.check_timeout_s`; 7,200 s in 27 of them); 14 resumes with no decision, in 13 threads, followed an exit at the attempt cap or the budget.
- No verb today says what the rules in force make of a recorded thread's records without running the loop. `improve review --dry-run` prints a plan and an estimate. The loop's own dry run writes drafts and calls the judge.

Known to bear on it, read before the plan:
- the specs of run settings and overrides (`run-settings-and-overrides`), the command turn (`command-turns` and its siblings), outside command results (`outside-command-results`), improvement data (`improvement-data`, IMD-B23 for a parameter's provenance), the loop report (`loop-report-conditions`, `loop-limits`), held findings (`loop-held-findings`), friction causes (`friction-causes`) and environment causes (`environment-causes`);
- the decision records on the loop's simple counting (`the-loop-has-no-built-in-limit-on-its-work`) and on settings layers (`one-catalog-of-run-settings-over-fixed-layers`);
- the code `run/nodes.py` (where the two waits are written), `run/check_worker.py`, `improve/causes.py`, `improve/record.py`, `improve/filing.py`, `improve/report_sets.py`, `improve/lenses.py`;
- #535, #763, #778, #415, #699, #707, #22.

Several specs of the loop are near the spec rule's size limit (`friction-causes`, `improvement-data`, `post-pass-defect-records`, `loop-held-findings`): a new behaviour goes to a new spec there.

## Acceptance criteria

1. For a recorded thread, one read-only command prints what the rules in force make of its stored records. For each finding it shows the cause, class, side and unit, and the decision the filing rules would give it with its reason word. The command makes no model call, sends nothing to a code host and leaves the state root byte for byte as it was. A decision that needs a model's answer is shown from the stored answer, or as not known.
2. That reading agrees with what the loop recorded at the thread's exits for every finding whose rule has not changed since. Where it differs, it says which rule differs.
3. A wait for the machine's command turn, and a wait for an outside source's answer, are findings of the engine's side. Each names what was waited for (the command and whether another thread held the turn, or the outside source) and carries the seconds waited. An outside call that ended without an answer says how it ended (cut at its bound, refused, failed) where its record tells.
4. A setting key overridden with the same value at the starts of more than one run of a workflow in one repository is a finding. It names the key, the value, its share of that workflow's starts in the repository, and the settings layers that could hold it instead.
5. A setting raised on resume is a finding that names the key, the value before and after, and whether the gate that had stopped the run then passed. A run that a cap ended and that was resumed with the cap's setting unchanged is a finding of that cap's setting, with what the resumed segment then did.
6. The findings of criteria 3 to 5 are grouped by what they name, counted over runs and decided by the filing rules every finding follows. No rule, count or threshold is added for them alone, and none is held back without a reason word that `improve held` lists.
7. `report --loop` shows, per window, the time waited by kind (command turn, outside answer, cut at a bound) beside the money figures, as text and `--json`.
8. Nothing of a run's text enters these findings: they hold ids, keys, values, closed words and numbers (SEC-B9).
9. Tests, model-free, each failing at the base. The fixture threads are:
   - turn waits behind another thread;
   - an outside call answered, and one cut at its bound;
   - a thread with no wait (no finding);
   - the same override at the starts of two runs (one finding, two runs), and a different value at each start;
   - a limit raised on resume and then passed;
   - a cap that ended a run, then a resume with no decision.

   For criterion 1, a test proves that the state root is unchanged and no host call is made.
10. No number appears in code without a spec behaviour that names it. Every changed behaviour has a spec behaviour with an acceptance criterion a test can decide. Ids are numbered on with each spec's own prefix, and each spec stays within the spec rule's size limit.

The fails-on-the-base proof is made at the landing review; no criterion asks a step to run a test at the base.

Version and notes: one note in the engine's changelog file of the unreleased version (`src/tempergraph/data/changelog/`, next free id read at the run's base), written for a user. It says that the loop now tells you how long runs waited for the machine or for CI, and which settings you give at every start that could live in a settings file, and that a past run can be re-read under today's rules without changing anything. The line stays within the limit the release-content rule sets.

Verify: the repository's declared commands for the engine, each whole-suite command written exactly as `tempergraph.commands.json` declares it (no added option); the test files the run adds or touches may also be run alone with `-n 0`; `ruff check src tests`; `mypy` on the changed source files.

## Out of scope

- How long an outside call is given (#763, request `ob1`).
- The command turn's order (#535, #778).
- Settings holding across resumes (#707, request `op2`).
- What a default value should be.
- Any change to a cap or a limit.
- Cause analysis or proposals for these findings.

Must not run beside:
- `op2` (live): it changes `run/runner.py`, `cli/main.py` and resume settings, and criterion 1 adds a read command.
- `ob1` (queued): it changes the outside call's record that criterion 3 reads; start from a base that holds it.
- Any other stream A run that edits `improve/*.py` (`sg3`, `lx1`, `la1`, `of1`, `dc2`, `sg1`, `rc1`), and `en1` (both touch `improve/filing.py` readers).

`dr1`, `aq1`, `vo1` and `s6` touch other files.

Likely files (under `plugins/tempergraph/engine/` unless noted): `src/tempergraph/improve/causes.py` or a new cause module beside it, `improve/record.py`, `improve/report_sets.py`, `improve/loop_summary.py`, the `report --loop` printer, `cli/main.py` (one read command), their tests, one new spec under `../docs/specs/`, and the changelog file.
