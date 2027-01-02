---
task: s6b
complexity: complex
status: planned
specs: [plugins/tempergraph/docs/specs/ci-suite-answer-text.spec.md, plugins/tempergraph/docs/specs/ci-suite-results.spec.md]
---

# Plan: the CI source reads an ended job's log while its run works, and an answer line holds a bounded test id only

## 0. Hand-off

- Triage note: `docs/tasks/s6b.triage.md`
- Hand-off: `docs/tasks/s6b.handoff.md`
- Specs read: `plugins/tempergraph/docs/specs/ci-suite-answer-text.spec.md` (CSA-B1 to CSA-B10, CSA-AC1 to CSA-AC11, already written by discovery), `plugins/tempergraph/docs/specs/ci-suite-results.spec.md` (CIS-B19, CIS-B27, CIS-B28, CIS-AC14, CIS-AC20; read only, no edit)
- Code read: `.github/ci-suite-source.py` (lines 1-60, 200-430), `plugins/tempergraph/engine/tests/test_ci_suite_source_reads.py` (lines 1-480, 655-745, 840-1134), `test_ci_suite_source_asks.py` (lines 1-80), `test_ci_suite_source_landing.py` (lines 190-230), `test_ci_suite_source_documents.py` (lines 20-65), the guide (lines 215-230)
- Extra files opened beyond the hand-off's list: `tempergraph.commands.json` (lines 1-40), to take the declared commands for the verification list; `CONTRIBUTING.md` (searched for the text of a fail: it holds none, so no row edits it). Searches of the tests found the files that name the program, the guide or a `CSA` id; they are in the verification list below.
- Why `complex`: the files the rows will name (the program of 618 lines, the reads test of about 1,130 lines, the guide whose section line 223 is one long line, the asks test and the documents test) are together over 200,000 bytes by their line counts. The phases (3), the verification commands (2) and the absence of a heavy phase are within the limits. The expand step measures and writes the rows.
- Why this design: the host refuses `run view --job --log` while the run works, so the program asks the host's interface for one job's log (`gh api repos/<repository>/actions/jobs/<id>/logs`), which names the repository in its path as CIS-B19 asks and gives lines with a time stamp and no job or step column. The test id is then checked by the rules of CSA-B5 in the program, the text is capped by CSA-B6, and the count line follows CSA-B10. The stand-in host of the tests is changed to serve and to refuse as the real host does, so each new test fails at the base.

How each line the hand-off and the triage note leave to the plan is settled:

- U2 (the bounds): the program holds 300 characters for an id and 100 for the test lines, as constants; R2 covers them; the edges (300 and 301 characters, 100 and 101 tests) are pinned by CSA-AC9 and CSA-AC10.
- The request form: R1. One read request for one job's log, the repository in the path. The stand-in's `-R` check keeps holding for every other verb and, for the log request, checks that the path names the pinned repository (a request that names another is recorded as a call with no repository, which the existing helper reports). `test_ci_suite_source_asks.py` allows the new verb (its set of allowed verbs is keyed by the first two words, and the log request's second word is a path). `test_ci_suite_source_landing.py` is not edited: its `-R` test runs a scenario in which no log is asked for; it stays in the verification list.
- The line format: R1 and R3. The stand-in gives the host's own form: a time stamp in front of each line, a byte order mark before the first stamp, no job or step column. The program removes colour codes, then the byte order mark and the time stamp at the start of a line, and cuts nothing at a tab, so a tab in a message stays in the message.
- A log the host gives a moment after the conclusion: R1. One request, no retry and no wait inside the seconds beyond the existing end of the wait; a first refusal is `(log unreadable)` (CSA-B3, CSA-B4).
- An id that ends in whitespace: R2. It is refused as holding whitespace (CSA-B5) and nothing is stripped; a carriage return ends a line and is no part of an id. A test pins both.
- The two tests that change because CSA-B5 refuses a space (the `[x y]` case and the `[a b-1::c]` case): R5. Each keeps its purpose with an id that holds no space, and the refused space is a case of the new tests; the reason is written in the test's comment.
- The three citations of retired ids (lines 662, 687 and 702 of the reads test): R4. They name CSA-AC5 to CSA-AC7, CSA-B9 and CIS-AC18. A new test reads every `CIS` and `CSA` id that the program, the five CI-source test files and the guide name and finds each defined by the two specs.
- The docstring of the program and the guide's section: R4 and R2. Both state the conditions of CSA-B10, the id rules and the two bounds; the documents test holds the phrases.
- The empty and first-time states: R2. A fail whose every id is refused has a word on every failed job, no test line and no count line; a pass reads no log (CSA-AC4 keeps it).
- The existing test of a run in progress with a failed job and no log (`test_a_command_whose_jobs_ended_is_answered_at_once_while_the_run_goes_on`): stays a fail; the stand-in answers the new request for that job's log.
- The byte cap after the call returns is not changed.
- Q1 and Q2 of the hand-off are taken as its defaults: a job whose log holds a refused line beside a named one withholds the count line (CSA-B10), and the eight widened `CIS` ids keep their ids, so no row edits `ci-suite-results.spec.md`.

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1 | The CI source asks the code host once for the log of each failed job of the command, once the job has a conclusion, whether or not its run has ended, through the host's interface for one job's log with the repository named in the path; it reads the log in the host's own line format (byte order mark, time stamp and colour removed) before any failing-test line is looked for | CSA-B7, CSA-B2, CSA-B3, CSA-B4, CSA-AC2, CSA-AC4, CSA-AC11, CIS-B19, CIS-B27 |
| R2 | AC 2 | A line of the text that names a failing test holds the id only: a path inside the command's folder followed by test parts and parameters, at most 300 characters, with no whitespace, no `..` part and no absolute or home path; a line whose id breaks this names no test, and a job left with none ends `(no failing test named)`; the text holds at most 100 test lines; the count line is written only when no failing-test line is refused and no test is left out; the same test has the name a machine run gives it | CSA-B1, CSA-B5, CSA-B6, CSA-B8, CSA-B10, CSA-AC1, CSA-AC7, CSA-AC8, CSA-AC9, CSA-AC10 |
| R3 | AC 3 | A failing-test line whose message holds a tab keeps its test | CSA-B2, CSA-AC2 |
| R4 | AC 4 | Every behaviour id keeps its meaning: the program, the five CI-source test files and the guide name only ids the two specs define, the retired ones replaced by CSA-B8, CSA-B9, CSA-B10 and the criteria CSA-AC5 to CSA-AC7, and the program's docstring and the guide state the new rules | CSA-B8, CSA-B9, CSA-B10, CSA-AC5, CSA-AC6, CSA-AC7 |
| R5 | AC 5 | Tests with no network and a stand-in code host prove a failed job of a run in progress read and naming its test, a log in the host's own line format, an id with a token-like text, one with a home path in a parameter and one over the length bound (none in the answer), and a message with a tab; each new test fails at the base commit; each existing test is unchanged or its change is explained in its comment | CSA-AC2, CSA-AC8, CSA-AC9, CSA-AC10, CSA-AC11 |
| R6 | AC 6 | A whole-suite command asked while other jobs of the run still work answers a fail that names the failing test; the landing review checks this once for real and no step does, so the offline test of the same case carries AC 6 and replaces nothing of that check | CSA-B7, CSA-AC11 |

## 2. Phases

### Phase 1: The ended job's log is read while its run works

Goal: the stand-in host serves one job's log as the real host does (refused while the job works, the host's line format, the repository in the path), and the program asks for the log that way, so a failed job of a run in progress names its test, a byte order mark and a time stamp are removed, and a tab in a message keeps the test.
Weight: medium

### Phase 2: Bounded test ids

Goal: the program takes a failing-test line as naming a test only when its id keeps CSA-B5 (300 characters, no whitespace, no `..` part, no absolute or home path), writes at most 100 test lines, gives a job left with no test the word `no failing test named`, and writes the count line only when no refused line and no left-out test exists; the tests pin both edges and the refused forms.
Weight: medium

### Phase 3: Ids that exist, and the text that states the rules

Goal: the citations of retired ids in the tests are replaced by ids that exist, a test reads every `CIS` and `CSA` id named by the program, the CI-source tests and the guide against the two specs, and the program's docstring and the guide's section state the conditions of CSA-B10, the id rules and the two bounds.
Weight: light

## 3. Verification

- `cd plugins/tempergraph/engine && python -m pytest tests/test_ci_suite_source_reads.py tests/test_ci_suite_source_text.py tests/test_ci_suite_source_asks.py tests/test_ci_suite_source_documents.py tests/test_ci_suite_source_landing.py tests/test_ci_suite_source_declaration.py tests/test_command_turn_text.py tests/test_outside_neutral.py tests/test_ruling_words.py tests/test_telemetry_extra.py tests/test_spec_form.py tests/test_spec_budget.py tests/test_package.py tests/test_ci_tags_job.py tests/test_cause_bindings_documents.py`
- `ruff check plugins/tempergraph/engine/tests`

## 4. Docs to update

- `plugins/tempergraph/docs/guides/running-workflows.guide.md`: the section on the CI source (line 223) says the count line is written only when every failed job named a test and does not state that a failed job's log is read while its run works, what a test id may hold, the length bound or the cap of test lines
