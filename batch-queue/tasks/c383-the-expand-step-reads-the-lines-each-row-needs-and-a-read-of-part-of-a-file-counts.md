The expand step opens the file of every row the gate asks for, reads the lines each row needs instead of whole large files, and knows that a read of part of a file in any session of the visit counts and a search never does, so the opened-files check passes at the first attempt (issues: #383; loop analysis 39e9262bd8d7, loop proposal af13eaa85618)

Ready (2026-12-29), small, one run, target 15 USD. PACKAGE, `plugins/temperspec-tgraph` only: no engine source changes.

Start note (operator, 2026-12-29; written by an agent, no decision of the owner is quoted except: this stream fixes the issues the improvement loop filed, with the loop drafting each fix, so that the loop's value can be measured). The cause comes from the loop's analysis `39e9262bd8d7` of cluster `ec0a6f7b2942d542` (cause `check_fail:expand`, base version 0.11.0): place `prompts/expand.md`, class `prompt`, confidence 0.7. The expand prompt tells the step to open every existing file a task row names, but never says that a ranged read, or a read made in an earlier session of the visit, counts; so the step reads whole large files until its context fills, then greps or skips the rest, and a retry re-opens only the few files the clipped finding quotes. The change was drafted by the loop: proposal `af13eaa85618`, branch `improve/af13eaa85618`, step 2 of `prompts/expand.md` and a test in `tests/test_session_record_checks.py`. Its rule, as the loop wrote it: "A step that must show it opened files is told which rows the gate asks it for, whether it changes the row or not, and that a read of part of a file counts and a search never does, so it reads the lines it needs instead of crowding out the files that follow." Take the drafted change as the change to make; change its wording only where a spec, a decision record or a gate shows it wrong, and say why in the plan. Spec first (`session-record-checks.spec.md`, `expand.spec.md` or the spec that owns the expand brief). If a criterion conflicts with an accepted decision record, the run stops and asks, naming the record. No other stop is expected.

Operator's additions to the loop's draft: none.

Known to bear on it, read before the plan: issue #383 with its comments; the proposal's patch (`git diff dbr0vskyi/trunk improve/af13eaa85618 -- plugins/temperspec-tgraph`, keeping in mind it was made from an older trunk); `prompts/expand.md` whole (the kept marks, the visit's reason, the table-writing step); `workflow/temperspec/checks.py` (`expand_check`, `_opened_rows`: what `ts-exp-opened` counts); `outcome.json` (`ts-exp-opened`); `docs/specs/session-record-checks.spec.md` (SRC-B5, SRC-B12); `tests/test_session_record_checks.py`; the kept-marks phrases a test already pins in `prompts/expand.md`.

## Acceptance criteria

1. The expand prompt tells the step to open, with the read tool, the file of each row it writes and of each row it leaves as it is whose Completed cell is empty (the rows the gate asks for), that a read of part of a file counts in any session of the visit and a search never does, and to find the lines with a search and read those, with the reason (a whole large file read for one row leaves no room for the files of the rows after it). It repeats and contradicts no sentence of the prompt, and the phrases the kept-marks test pins stay true.
2. The rule is stated in the spec that owns the expand brief as a behaviour with an acceptance criterion, and a test fails when the prompt drops one of its phrases.
3. No criterion of `outcome.json`, no judge brief and no check changes.
4. Every changed behaviour has a spec behaviour with an acceptance criterion a test can decide; ids are numbered on with each spec's own prefix; each spec stays within 30,720 bytes and 400 lines.

The fails-on-the-base proof is made at the landing review; no criterion asks a step to run a test at the base.

Version and notes: the integration branch holds the unreleased package version 0.11.0; one note in `plugins/temperspec-tgraph/changes/0.11.0.json`, next free id read at the run's base, written for a user: the expand step now reads only the lines each row needs and opens every file the check asks for; its `line` within 25 words and 200 characters. The package's stamp and generated files are renewed by the repository's declared regeneration if they change.

Verify: the repository's declared commands for this package (`tempergraph.commands.json`), and `python .github/check-versions.py --base origin/main --head HEAD`.

## Out of scope

The analysis's other candidates (a per-phase loop of reading and writing; listing every unopened file in the check's finding); a trial of the proposal; recording the fix (`improve fix`, the operator's, after the landing).

Likely files: `prompts/expand.md`, the owning spec, `tests/test_session_record_checks.py`, one change note, the stamp files.

Must not run beside: a run that edits `prompts/expand.md` of this package.
