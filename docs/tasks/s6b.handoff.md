# Hand-off: s6b

## Problem

The CI source asks the code host for a failed job's log in a form the host refuses while the run still works, and the source answers early, so an early fail names no test and every failed job ends `(log unreadable)`; and a log line shaped like a failing-test line puts whatever follows the test into the answer as its id (a token, a home path, any length), while a tab in a message loses the test. The answer-text spec now states that the log of an ended job is read while its run goes on, what an id may hold and how long it may be, how many test lines a text holds, and that a tab after the id keeps the test; and the three ids whose rule s6 rewrote under the same id are retired into new ones.

## Gaps closed

- G1: `plugins/tempergraph/docs/specs/ci-suite-answer-text.spec.md` (CSA-B7, CSA-B2; CSA-AC11, CSA-AC2): the log of each failed job of the command is read while its run has not ended, as for a run that has ended; a message that holds a tab after the id keeps the test. The host's own line format needs no new behaviour: CSA-B2 already removes whatever the host puts in front of a line and any colour code, before the test's id is cut
- G2: `plugins/tempergraph/docs/specs/ci-suite-answer-text.spec.md` (CSA-B5, CSA-B6, CSA-B1, CSA-B10; CSA-AC1, CSA-AC7 to CSA-AC10): an id names a test only when it is a path inside the command's folder followed by test parts and parameters, is at most 300 characters and holds no whitespace, no `..` part and no absolute or home path; a line that breaks this names no test; the text holds at most 100 test lines; the count line is written only when no failing test of the logs is left unnamed (a refused id, the cap), so a fail that may not name every failing test is compared as a whole command
- G3: `plugins/tempergraph/docs/specs/ci-suite-answer-text.spec.md` (CSA-B8, CSA-B9, CSA-B10; CSA-AC5 to CSA-AC7) and `plugins/tempergraph/docs/specs/README.md` (line 103): the behaviours of the CIS prefix numbered 20, 25 and 26 are retired (written here by number, so that no check reads a retired id as a link), and their present rules are CSA-B8, CSA-B9 and CSA-B10 in that order; no spec defines the three ids and no document of the specs names them

## Uncertainties closed

- U1: Answered: s6 changed eleven ids. Three were rewritten under the same id while they moved, and their old cases now have another result: the CIS behaviour 20 held no log line and now holds the lines of CSA-B1 (`docs/tasks/s4.handoff.md` line 15, `docs/tasks/s6.handoff.md` lines 9 and 25), the CIS behaviour 25 ended the `tail` with the failed jobs and now puts the name lines after them (`docs/tasks/s4.handoff.md` line 44), and the CIS behaviour 26 counted failed jobs (`K failed job of N:`) and now counts tests (`docs/tasks/s5.handoff.md` line 24, `docs/tasks/s6.review.md` line 8). These three are retired. Eight were widened from an ended run to a run ready for the command (CIS-B5, CIS-B6, CIS-B8, CIS-B9, CIS-B10, CIS-B12, CIS-B13, CIS-B23; `plugins/tempergraph/docs/specs/ci-suite-results.spec.md` lines 53-68, 94-114, 124-130, 139-144, 154-159): an ended run is ready, so the cases they gave for an ended run keep their result, their result clause is unchanged (a pass, a fail, a word) and a citation of one still names the same rule; the new cases (a run that is ready while it goes on) are stated by CIS-B27 and CIS-B28, which are new ids. These eight keep their ids. CIS-B11 was not changed by s6 (lines 116-122)
- U2: Assumed: the bounds are 300 characters for an id and 100 lines for the test lines of a text (A2 of the triage; a few hundred characters and the order of a hundred lines; no file holds either, `.github/ci-suite-source.py` lines 370-383 check only `/` and `..`). If wrong: one number in CSA-B5 or CSA-B6, CSA-AC9 or CSA-AC10, the program and the tests

## Changed documents

- `plugins/tempergraph/docs/specs/ci-suite-answer-text.spec.md`: edited. Purpose (the term failing-test line, the bounds, the log read while a run goes on); `Depends on` (CIS-B27, and the code host gives the log of an ended job whether or not its run has ended); CSA-B1 (the id's rules moved to CSA-B5, the cap of CSA-B6); CSA-B2 (a tab scenario); CSA-B5, CSA-B6 and CSA-B7 new; the CIS behaviours 20, 25 and 26 retired and their present rules written as CSA-B8, CSA-B9 and CSA-B10, with the count line of CSA-B10 withheld when a refused id or the cap leaves a failing test unnamed; CSA-AC1, CSA-AC2, CSA-AC5 to CSA-AC7 reworded and CSA-AC8 to CSA-AC11 new. CSA-B3 and CSA-B4 are unchanged
- `plugins/tempergraph/docs/specs/README.md`: the index line of the spec (line 103) names no retired id and says the text holds the form and number of the ids
- `docs/tasks/s6b.triage.md`: the four mentions of the retired behaviours (Existing documents twice, U1, G2) are reworded by number, because the link check reads a retired id as a link to nothing; the criteria, the intent and the rows' meaning are untouched

## Decisions

- None: the triage note lists no owner decision, and the run made no pause
- The retired ids are the CIS behaviours 20, 25 and 26 only; the test is in U1 (an id is retired when a case its old text gave now has another result, kept when the change adds cases and leaves the result clause). The ids of the criteria (CSA-AC5 to CSA-AC7) stay and name the new behaviours, because each still states the same observation
- A test id keeps a relative path in a parameter and refuses an absolute or home path: the engine's own suite has ids whose parameter is a package's folder name and a test file's name joined by `/` (`plugins/tempergraph/engine/tests/test_workflow_packages.py` lines 52-59, 82-86), so a rule that refused every `/` after the file would drop real failing tests. Where a path begins inside a parameter is stated by one rule in CSA-B5: a `/`, `\` or `~` that no letter, digit, `.` or `_` directly precedes
- The count line is withheld when a failing-test line of a log names no test (a refused id) or the cap leaves a test without a line (CSA-B10). The declared reading runs failing tests by name only when no whole number its pattern finds exceeds the names read, and a name with whitespace is never run by name (FTC-B7), so a count line over a partial list would let a failing test that the text cannot name pass unseen; with no line the code check compares the whole command at the base. Reading taken from criterion 2 ("its job counts as naming none"): a job with a refused line counts as not having named every failing test, and the word `no failing test named` is written only when no test of the job is left, as the criterion says. If wrong (the owner wants the count line written for such a job): a fail with one refused id and other named tests is compared as a whole command at the base where names could have been run by name; the cost is time, never a wrong verdict (Q1)
- A1 of the triage is taken as stated: the log of an ended job of a run in progress is asked of the code host's interface for one job's log. The spec states the result (CSA-B7) and the outside fact (`Depends on`), not the request form. If wrong: the request form is another and CSA-B4's single request is rewritten

## Architectural behaviours

- EWB-B2: met. The new lines name no workflow or package and hold no identifier a package declares; they read the declared `names` and `pattern` of `test_file_failures`, as the count line of the CIS behaviour 26 already did
- PNT-B1: met. No package text is touched; the package specs named below were read only

## Inferred behaviours

- CSA-B5, the boundary of an absolute or home path inside a parameter: criterion 2 asks for "no absolute or home path" and does not say where a path begins inside a parameter; the rule is drawn from the repository's own ids with a relative path in a parameter (`plugins/tempergraph/engine/tests/test_workflow_packages.py` lines 52-59, 82-86)
- CSA-B10, the count line withheld for a refused id or the cap: read in `plugins/temperspec-tgraph/workflow/temperspec/checks.py` (lines 3470-3488) and stated by FTC-B7 (`plugins/temperspec-tgraph/docs/specs/failing-test-comparison.spec.md` lines 78-87); the task asks for the cap and for a refused id to name no test, and asks how the cap meets the count line (G2) without saying what the count line does then

## Open questions

- Q1: Does a job whose log holds a refused failing-test line beside one that names a test keep the count line? Options: a) no, the count line is withheld and the code check compares the whole command at the base (CSA-B10); b) yes, the count line counts the tests named and a refused one is left out. Until answered: a
- Q2: Are CIS-B5, CIS-B6, CIS-B8, CIS-B9, CIS-B10, CIS-B12, CIS-B13 and CIS-B23 retired as well, because s6 reworded them from an ended run to a run ready for the command? Options: a) no, they keep their ids (U1 gives the test); b) yes, each gets a new id in `plugins/tempergraph/docs/specs/ci-suite-results.spec.md` and every citation in the specs, the program and the tests follows. Until answered: a

## Left to the plan

- U2 (Detail): how the program enforces the two bounds and which tests pin their edges (300 and 301 characters, 100 and 101 lines: CSA-AC9, CSA-AC10)
- The request form for the log of one job and how it names the repository: CIS-B19 asks that every call name the repository, and a call of the code host's interface for one job names it in its path, not with `-R`; the stand-in's `-R` check (`plugins/tempergraph/engine/tests/test_ci_suite_source_reads.py` lines 72-76, `plugins/tempergraph/engine/tests/test_ci_suite_source_landing.py` lines 203-212), its allowed verbs (`plugins/tempergraph/engine/tests/test_ci_suite_source_asks.py` lines 30-31, 51-54) and its handler for the log (`test_ci_suite_source_reads.py` lines 95-109, which gives a tab-separated form) change, each change explained (criterion 5)
- The line format of the log that the new request gives: a time stamp in front of each line and no job or step column, a byte order mark that may stand before the first line's time stamp, and a tab after the id that belongs to the message (`.github/ci-suite-source.py` line 375 cuts everything up to the last tab). The plan states where the host's prefix ends for the form it asks for
- A log that the host gives a moment after the job's conclusion: CSA-B4 allows one request, so a first refusal is `(log unreadable)` and no count line; the plan decides whether that one request waits inside the seconds (CSA-B3)
- An id that ends in whitespace or a carriage return: refused as holding whitespace, or stripped first (the declared reading strips names, `plugins/temperspec-tgraph/workflow/temperspec/traceability.py` lines 209-223); the plan states which and pins it
- The tests that change because CSA-B5 refuses a space in an id: the `[x y]` case (`test_ci_suite_source_reads.py` lines 984-1002) and the `[a b-1::c]` case (lines 1026-1032); each change is explained (criterion 5). New tests carry CSA-AC2, CSA-AC8 to CSA-AC11 and the cases of criterion 5
- Citations of ids that no longer exist: `test_ci_suite_source_reads.py` line 662 (the CIS criterion 17), line 687 (the CIS behaviour 25) and line 702 (the CIS criterion 19) name retired ids; the plan names the ids that exist (CSA-AC5 to CSA-AC7, CSA-B9, CIS-AC18) and checks every CIS and CSA id that the program, the three test files and the guide name against the two specs (criterion 4)
- The program's docstring (`.github/ci-suite-source.py` lines 17-22) and the guide's section (`plugins/tempergraph/docs/guides/running-workflows.guide.md` line 223, and the phrases `plugins/tempergraph/engine/tests/test_ci_suite_source_documents.py` lines 48-55 hold) say that the count line is written only when every failed job named a test; they state the conditions of CSA-B10, the id's rules and the two bounds
- The empty and first-time states: a fail whose every id is refused has a word on every failed job, no test line and no count line, and the code check compares the whole command at the base as for any fail with no name; a pass reads no log
- `test_ci_suite_source_reads.py` lines 912-921 (a run in progress, a failed job with no log): the answer stays a fail, and the stand-in answers the new request for that job's log
- The byte cap is checked after the call returns (`.github/ci-suite-source.py` lines 357-367, finding 1 of `docs/tasks/s6.review.md`): not changed by this task

## Reach

- `plugins/tempergraph/engine/src/tempergraph/run/outside.py` (lines 31, 221-229): reads the last 4 MiB of the source's output, keeps the last 40 lines and 8,000 characters of `tail` scrubbed and writes the scrubbed `output` file; the count line is the last line, so at most 100 test lines and it stay in that window
- `plugins/tempergraph/engine/src/tempergraph/run/commands.py` (lines 25-27): the credential filter of the source's environment and the `tail` limits
- `plugins/temperspec-tgraph/workflow/temperspec/checks.py` (lines 3304, 3470-3488): `_named_run` runs 1 to 10 failing names by name, refuses a name with whitespace or a leading `-`, and compares the largest whole number of the `pattern` with the names read
- `plugins/temperspec-tgraph/workflow/temperspec/traceability.py` (lines 139-152, 209-223): `names_pattern` (line-anchored, one group) and `failing_names` (the whole output file, each name once)
- `plugins/tempergraph/engine/tests/test_ci_suite_source_documents.py` (lines 48-55): holds phrases of the guide's section

## Reading list

- `plugins/tempergraph/docs/specs/ci-suite-answer-text.spec.md` (CSA-B1 to CSA-B10, CSA-AC1 to CSA-AC11): the behaviours the plan implements and the tests carry
- `plugins/tempergraph/docs/specs/ci-suite-results.spec.md` (Purpose, CIS-B19, CIS-B27, CIS-B28, CIS-AC14, CIS-AC20): which run is read and when the source answers, and the rule that every call names the repository
- `.github/ci-suite-source.py` (lines 17-22, 206-220, 292-306, 334-348, 351-420): the docstring of the text, the call of the code host, the views, the host's patterns, `declared_reading`, `job_log`, `names_in` and `classify`
- `tempergraph.commands.json` (lines 38-69): the declared `names` and `pattern` that the program reads and the plan does not change
- `plugins/tempergraph/engine/tests/test_ci_suite_source_reads.py` (lines 60-130, 662, 687, 702, 905-925, 967-1079): the stand-in host, the citations of retired ids and the tests of the text of a fail
- `plugins/tempergraph/engine/tests/test_ci_suite_source_asks.py` (lines 30-31, 51-54): the host verbs the stand-in allows
- `plugins/tempergraph/engine/tests/test_ci_suite_source_landing.py` (lines 203-212): the test that every call names the repository with `-R`
- `plugins/tempergraph/engine/tests/test_ci_suite_source_documents.py` (lines 28-64): the phrases the guide's section and the contributing notes must hold
- `plugins/tempergraph/docs/guides/running-workflows.guide.md` (lines 217-228): the section on the CI source, whose line 223 states the text of a fail
- `plugins/tempergraph/docs/specs/README.md` (line 103): the index line of the answer-text spec, already changed
- `docs/tasks/s6.review.md` (lines 5-11): the review findings this task answers (tab, id of a parameter, reused ids, citations of retired ids)
- `plugins/tempergraph/engine/tests/test_workflow_packages.py` (lines 52-59, 82-86): the ids with a relative path in a parameter that CSA-B5 keeps
- `plugins/temperspec-tgraph/docs/specs/failing-test-comparison.spec.md` (FTC-B7 lines 78-87, FTC-B15 lines 143-149): how the declared reading uses the names and the count of an answer; read only
- `plugins/temperspec-tgraph/workflow/temperspec/checks.py` (lines 3304, 3470-3488): the bound of ten names and the comparison of the count with the names read; read only
