---
task: o2b
complexity: complex
status: in-progress
specs: [plugins/tempergraph/docs/specs/contracts.spec.md, plugins/tempergraph/docs/specs/durability-and-resume.spec.md, plugins/tempergraph/docs/specs/wait-verb.spec.md, plugins/tempergraph/docs/specs/cli-help.spec.md, plugins/tempergraph/docs/specs/version-metadata.spec.md]
---

# Plan: `wait` exits 124 at its time limit, waits with no limit on 0, and skips threads already stopped

## 0. Hand-off

- Triage note: `docs/tasks/o2b.triage.md`; hand-off: `docs/tasks/o2b.handoff.md`
- Specs read: `plugins/tempergraph/docs/specs/contracts.spec.md` (CON-B13, CON-AC6, CON-AC10), `plugins/tempergraph/docs/specs/durability-and-resume.spec.md` (DUR-B5, DUR-B16, DUR-B18, DUR-AC3, DUR-AC14, DUR-AC18, DUR-AC21), `plugins/tempergraph/docs/specs/wait-verb.spec.md` (WTV-B1 to WTV-B13, WTV-AC1 to WTV-AC9), `plugins/tempergraph/docs/specs/cli-help.spec.md` (CLI-B33, CLI-B34, CLI-AC24, CLI-AC25), `plugins/tempergraph/docs/specs/version-metadata.spec.md` (VER-B9), and the CLI-B12 sentence of `plugins/tempergraph/docs/specs/engine-cli.spec.md`.
- Why this design: discovery already wrote the behaviours, so the plan edits no spec. The code adds one `ExitCode` member (124) and two small changes to the two waits in `durability/status.py`: 0 skips the time test, and an optional `--skip-stopped` narrows which threads can end `wait_any`. `cmd_wait` and the parser carry the refusal and the option. The documents that state a wait's exit code gain a 124 row.
- Extra files opened beyond the hand-off's reading list: `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.11.0.json` (the shape of an entry marked `breaking`; 0.12.0 holds none), `plugins/tempergraph/engine/tests/test_release_content.py` (the limit of a `line`), `tempergraph.commands.json` and `tempergraph.regenerations.json` (the declared commands; `constants.py` and the change notes are bookkeeping), and a search of `.github`, hooks, scripts and `src` for `wait` callers and for uses of `ExitCode`. The search found no caller outside the hand-off's Reach.
- Settled from the hand-off's `Left to the plan` and the triage `Detail` rows:
  - U1 (open question 1): the option's behaviour is WTV-B13's third scenario as written; R5 covers it, and the plan takes option a of the open question.
  - U2: the name is `--skip-stopped` (WTV-B13, CLI-B34); R5 and R4.
  - U3: R1 and R7 (the listed tests and tables; the change note names them).
  - U4: R3. The refusal test is `not (timeout >= 0)`, so `nan` is refused with the same exit 2 as a negative value. `inf` and `-0.0` need no rule: `inf` never passes the time test and `-0.0 == 0` waits with no limit.
  - U5: R2. The recorded-exit-code filter in both waits excludes 124, so a recorded 124 can never read as a thread's own code.
  - `--skip-stopped` without `--any`: accepted with no effect. WTV-B13 reads the same for one thread (a lone stopped thread is "every named thread when none was running"), and no spec states a refusal, so the plan adds none. R5 covers it with no new test of its own.
  - No limit in the code, the 124 member, the help text, the skip set: R3, R2, R4, R5. The no-limit test uses a fake clock and a bound on the polls so an unbounded wait cannot hang the suite.
  - CLI-B12 (`plugins/tempergraph/docs/specs/engine-cli.spec.md`, line 156): not edited. Its phrase "the first of the named threads" stays true without the option and links DUR-B5 and DUR-B16, which say which threads a `wait --any` watches. The sentence is over the 500-character rule, so rewording it is a spec change outside this task.
  - A thread that is stopped at the first poll and runs again, and a paused thread whose lock a resume holds: no requirement; WTV-B5 already reads the second as running.
  - The wait document keeps `schema_version` 1 (R1): `exit_code` keeps its meaning and takes the new value 124.
  - Skill wording, the `timeout(1)` remark: R6. Version numbers, change-note ids, stamps, `authoring.json`, the diagram and the outcome revision: no row (the task leaves them to merge and to the regeneration).
- Complexity: `complex`. The change reaches three source files, at least six test files, six documents and one change note (more than 10 files and more than 12 rows once written), so the plan carries phases only and the expand step writes the rows. Phase 1 is `heavy (large-context)`: it needs `durability/status.py`, `cli/main.py` and six test files read together, which is the largest reading set of the plan.
- A person's step after the run: `python site/build.py` is not a declared command, so no row runs it; run it before the commit that touches `site/`.
- No file under `.claude/` changes.

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1 | A `wait` or `wait --any` that ends because its time limit passed exits 124, also when the thread's run lock is held, and its document keeps `reason` `timeout`, `state` `running`, `stops` empty and `threads` naming each named thread with its state; a run's own exit 5 is still read from `exit.json` and stays 5 | CON-B13, CON-AC10, DUR-B5, DUR-B16, DUR-B18, WTV-B1, WTV-B5, WTV-AC3, WTV-AC4, DUR-AC14, DUR-AC18, DUR-AC21 |
| R2 | AC 1 | The exit-code table has 124 for a wait alone: `ExitCode` holds the member and equals the CON-B13 row, no run outcome or recorded run exit reads as 124, and a wait over a thread whose run ended in an infrastructure failure exits 5 at once | CON-B13, CON-AC6, CON-AC10 |
| R3 | AC 2 | `wait --timeout 0` waits with no time limit for one thread and for `--any`, ends on a state of a named thread as before, and a `--timeout` below 0 is refused with exit 2 before any thread is read, the message saying the timeout must not be negative | WTV-B9, WTV-B10, WTV-B12, WTV-AC6, WTV-AC8 |
| R4 | AC 2, AC 3 | `wait --help` states the default timeout, the meaning of 0 and the refusal of a negative value, `--skip-stopped`, and the exit codes 0, 2, 3, 4, 5 and 124 with 124 as the timeout and 5 not a timeout, naming no behaviour id | CLI-B33, CLI-B34, CLI-AC24, CLI-AC25 |
| R5 | AC 4 | `wait --any --skip-stopped` watches only the named threads that were running at its first poll, or every named thread when none was; without the option `wait --any` ends as before; skipped threads still appear in `threads` and `stops` | WTV-B13, WTV-AC9, DUR-B16, WTV-B4 |
| R6 | AC 3 | The running guide, the `run`, `operate` and `troubleshoot` skills and the site's exit table and `wait` page say that a wait that timed out exits 124 and that 5 is a run's spent budget or infrastructure failure; none leaves 5 as a wait's timeout | CON-B13 |
| R7 | AC 3 | One entry marked `breaking` in the 0.12.0 change notes, with a `line` of at most 25 words and a `group`, names every caller that tested a wait for 5 at a timeout (the help constant, the listed tests, the tables) and what each does now | VER-B9 |
| R8 | AC 5 | `wait` and `wait --any` write nothing to the state root or the home folder: the hash test of DUR-AC3 stays, and a plain wait that ends at 124 and the three waits of WTV-AC9 each leave every file hash unchanged | DUR-AC3, DUR-AC18, WTV-AC1, WTV-AC9 |
| R9 | AC 5 | Each new or changed test carries the id of the criterion it proves, and the engine suite, `ruff check src tests` and `mypy` pass | DUR-AC3, CON-AC6 |

## 2. Phases

### Phase 1: The exit code 124 and the wait with no limit

Goal: a wait that passes its time limit exits 124, `--timeout 0` waits with no limit, a negative `--timeout` is refused, no recorded exit reads as 124, and every test that pinned 5 at a timeout asserts 124. Files: `constants.py`, `durability/status.py`, `cli/main.py`, and the tests `test_wait_verb.py`, `test_wait_runner_frees_lock.py`, `test_wait_lock_release.py`, `test_operator_surface.py`, `test_command_turn_status.py`, `test_cli_help.py`, all under `plugins/tempergraph/engine/`.
Weight: heavy (large-context)

| Row | Kind | Req | File | Proves | Change | Completed |
|---|---|---|---|---|---|---|
| 1.1 | test | R1, R9 | `plugins/tempergraph/engine/tests/test_wait_verb.py` | WTV-AC3, WTV-AC4 | In `test_wait_timeout_names_the_running_threads_and_prints_no_stop_wtv_ac3`, `test_wait_does_not_end_on_the_pause_a_resume_is_answering_wtv_ac4` and `test_wait_text_form_wtv_ac5`, assert exit 124 (`ExitCode.WAIT_TIMEOUT`) and `exit_code` 124 at a timeout, keeping `reason` `timeout`, state `running`, empty `stops` and the `threads` entries; the lock-held wait of WTV-AC4 exits 124. Tests in other files that pin a signature: none for this row | ✓ 2026-12-10 |
| 1.2 | test | R3, R8, R9 | `plugins/tempergraph/engine/tests/test_wait_verb.py` | WTV-AC6, WTV-AC8, DUR-AC3 | In `test_wait_default_timeout_and_refused_timeouts_wtv_ac6` assert 124 at 3,600 s with the default and 3,599 s still waiting, and refuse only `-5` (exit 2, no document, no call of `wait`, `wait_any` or `row`, the message saying the timeout must not be negative); add `test_wait_timeout_zero_waits_with_no_limit_wtv_ac8` that uses a fake clock past 3,601 s with a bound on the polls so an unbounded wait cannot hang, then pauses the thread and expects exit 3 with `reason` `state`, for one thread and for `--any`, and a paused thread with `--timeout 0` that exits 3 at its first poll; add a test that hashes the state root and the home folder around a plain `wait` ending at 124 and expects no change | ✓ 2026-12-10 |
| 1.3 | test | R1, R2, R9 | `plugins/tempergraph/engine/tests/test_wait_runner_frees_lock.py` | DUR-AC18, CON-AC10 | In `test_wait_times_out_while_the_lock_stays_held_and_writes_nothing` assert `ExitCode.WAIT_TIMEOUT` for `wait` and `wait_any`; add `test_no_run_outcome_exits_124_con_ac10` that runs a pausing, a finishing and a failing fixture run through the CLI and expects each exit code to differ from 124, and keeps the failing run's wait at exit 5 (line 71 stays a run's own 5) | ✓ 2026-12-10 |
| 1.4 | test | R1, R2, R9 | `plugins/tempergraph/engine/tests/test_wait_lock_release.py` | DUR-AC18, CON-AC10 | In `test_wait_times_out_on_a_held_lock_and_writes_nothing` assert `ExitCode.WAIT_TIMEOUT` (124); add `test_a_recorded_124_is_not_a_threads_exit_con_ac10` that writes `exit.json` with `exit_code` 124 for a stopped fixture thread and expects `wait` and `wait_any` to return the code the state gives, never 124 | ✓ 2026-12-10 |
| 1.5 | test | R1, R9 | `plugins/tempergraph/engine/tests/test_operator_surface.py` | DUR-AC14 | In `test_wait_any_ignores_verdicts_and_times_out` expect `ExitCode.WAIT_TIMEOUT` and fix the comment to say exit 124; line 41 (a run's own 5) stays | ✓ 2026-12-10 |
| 1.6 | test | R1, R9 | `plugins/tempergraph/engine/tests/test_command_turn_status.py` | DUR-AC21 | In `test_dur_ac21_a_resumed_thread_with_an_old_open_wait_shows_none` and `test_dur_ac21_wait_that_times_out_returns_the_same_turn_wait` expect `out.exit_code == 124` at the timeout | ✓ 2026-12-10 |
| 1.7 | test | R2, R4, R9 | `plugins/tempergraph/engine/tests/test_cli_help.py` | CLI-AC24 | In `test_wait_help_shows_the_default_timeout_and_the_exit_codes` pin the words of 124 (the timeout passed with a thread still running) and of 5 (budget spent or infra failure, with no mention of the timeout), drop the check for "timeout passed with the run still alive", keep the default, "new gate verdict", "without --any" and no behaviour id | ✓ 2026-12-10 |
| 1.8 | code | R2, R4 | `plugins/tempergraph/engine/src/tempergraph/constants.py` | | Add `WAIT_TIMEOUT = 124` to `ExitCode` with a comment that it belongs to a wait alone; in `WAIT_EXIT_MEANING` drop the timeout from the line of 5 and add a line for 124 saying the timeout passed with a thread still running | ✓ 2026-12-10 |
| 1.9 | code | R1, R2, R3 | `plugins/tempergraph/engine/src/tempergraph/durability/status.py` | | In `wait` and `wait_any` return `ExitCode.WAIT_TIMEOUT` at the timeout, skip the time test when `timeout_s` is 0, and take a thread's recorded `exit_code` only when it is in `set(ExitCode)` and is not 124 | ✓ 2026-12-10 |
| 1.10 | code | R3 | `plugins/tempergraph/engine/src/tempergraph/cli/main.py` | | In `cmd_wait` refuse `not (a.timeout >= 0)` with `UsageError("--timeout must not be negative")` before any thread is read (a `nan` is refused with the negative value), and let 0 through | ✓ 2026-12-10 |

### Phase 2: `--skip-stopped` and the help of `wait`

Goal: `wait --any --skip-stopped` ends on the first of the threads that were running at its first poll, and `wait --help` names the option and states `--timeout 0` and the refusal of a negative value. Files: `durability/status.py` (`wait_any`), `cli/main.py` (the parser and `cmd_wait`), `constants.py`, and the tests `test_wait_verb.py` and `test_cli_help.py`.
Weight: medium

| Row | Kind | Req | File | Proves | Change | Completed |
|---|---|---|---|---|---|---|
| 2.1 | test | R5, R8, R9 | `plugins/tempergraph/engine/tests/test_wait_verb.py` | WTV-AC9, DUR-AC3 | Add `test_wait_any_skip_stopped_wtv_ac9` with the three scenarios of WTV-B13: a finished and a running thread, the running one pauses (exit 3, its `thread_id`, `stops` holds both, the finished entry `stopped_before_wait` true); the same with the second staying running and `--timeout 5` (exit 124, `reason` `timeout`); two finished threads (ends at the first poll with the first named exit code, both entries `stopped_before_wait` true); hash the state root and home folder around the three waits and expect no change; also assert that without `--skip-stopped` the first scenario ends at once on the finished thread | ✓ 2026-12-10 |
| 2.2 | test | R4, R9 | `plugins/tempergraph/engine/tests/test_cli_help.py` | CLI-AC25 | Add `test_wait_help_says_what_timeout_zero_and_skip_stopped_do` that prints `wait --help` and expects "--timeout 0" waiting with no time limit, a negative value refused, `--skip-stopped` named with the leaving out of threads not running when the wait began, and no behaviour id | ✓ 2026-12-10 |
| 2.3 | code | R5 | `plugins/tempergraph/engine/src/tempergraph/durability/status.py` | | Give `wait_any` a keyword `skip_stopped: bool = False`; after the first pass over every thread, when set, end only on a thread whose first state was `running`, or on any named thread when none was; make no extra `row` reads, so the iterator tests keep passing; `entries()` still lists every named thread | ✓ 2026-12-10 |
| 2.4 | code | R4, R5 | `plugins/tempergraph/engine/src/tempergraph/cli/main.py` | | Add `--skip-stopped` (store_true) to the `wait` parser with help saying it leaves out the named threads that were not running when the wait began (for `--any`), extend the `--timeout` help with 0 meaning no time limit and a negative value refused, and pass `skip_stopped=a.skip_stopped` to `wait_any` in `cmd_wait` | ✓ 2026-12-10 |

### Phase 3: Documents and the change note

Goal: every guide, skill and page that holds an exit table or tells how `wait` ends says 124, and one breaking change note names the callers. Files: the documents under Docs to update and `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.12.0.json`.
Weight: light

| Row | Kind | Req | File | Proves | Change | Completed |
|---|---|---|---|---|---|---|
| 3.1 | docs | R6 | `plugins/tempergraph/docs/guides/running-workflows.guide.md` | | In "Watch and inspect" say that `wait` exits 124 at its time limit, that `--timeout 0` waits with no limit and a negative value is refused, that `wait --any --skip-stopped` leaves out threads not running at the start, and that a caller wrapping `wait` in `timeout(1)` gets 124 from either command; the "How a run ends" table keeps its row for 5 | ✓ 2026-12-10 |
| 3.2 | docs | R6 | `plugins/tempergraph/skills/run/SKILL.md` | | Add a row `124` to the exit table: a `wait` timed out with the run still alive, not a failed run, wait again or tell the person; the 5 row keeps its words | ✓ 2026-12-10 |
| 3.3 | docs | R6 | `plugins/tempergraph/skills/operate/SKILL.md` | | Add the 124 row to the exit table, and in step 3 and the `wait --any` bullet say that exit 5 of a wait is a run's infrastructure failure and 124 means keep waiting or tell the person | ✓ 2026-12-10 |
| 3.4 | docs | R6 | `plugins/tempergraph/skills/troubleshoot/SKILL.md` | | Add a 124 row to the exit table: the exit of a `wait` whose timeout passed with a thread still running | ✓ 2026-12-10 |
| 3.5 | docs | R6 | `site/docs/cli/index.md` | | Add the 124 row to the exit-code table (a `wait` timed out; a run did not fail) and keep 5 as a run's spent budget or infrastructure failure | ✓ 2026-12-10 |
| 3.6 | docs | R6 | `site/docs/cli/wait.md` | | Add to the overlay the exit 124 at the time limit, `--timeout 0` for no limit and `--skip-stopped` with an example | ✓ 2026-12-10 |
| 3.7 | docs | R7 | `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.12.0.json` | | Append one entry to `entries` with `audience` `operator`, `kind` `behaviour`, `breaking` true, `surface` `cli`, a `subject`, a `line` of at most 25 words, `group` `Run state`, `detect` and `migrate` (`action` `owner`, with a reason) as the breaking entry of 0.11.0 does, `proof` listing CON-AC10, WTV-AC3, WTV-AC8, WTV-AC9 and CLI-AC25, and a `note` that names every caller that tested a wait for 5 at a timeout (`WAIT_EXIT_MEANING`, the tests `test_wait_verb.py`, `test_wait_lock_release.py`, `test_wait_runner_frees_lock.py`, `test_operator_surface.py`, `test_command_turn_status.py`, `test_cli_help.py`, and the exit tables of the guide, three skills and the site) with what each does now | ✓ 2026-12-10 |

## 3. Verification

- `cd plugins/tempergraph/engine && python -m pytest`
- `cd plugins/tempergraph/engine && ruff check src tests`
- `cd plugins/tempergraph/engine && mypy`

| Criterion | Test | Command |
|---|---|---|
| AC 1 | `plugins/tempergraph/engine/tests/test_wait_verb.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 2 | `plugins/tempergraph/engine/tests/test_wait_verb.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 3 | `plugins/tempergraph/engine/tests/test_cli_help.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 4 | `plugins/tempergraph/engine/tests/test_wait_verb.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 5 | `plugins/tempergraph/engine/tests/test_wait_verb.py` | `cd plugins/tempergraph/engine && python -m pytest` |

## 4. Docs to update

- `plugins/tempergraph/docs/guides/running-workflows.guide.md`: "Watch and inspect" says when `wait` returns and gains exit 124 at the time limit, `--timeout 0` for no limit, `--skip-stopped`, and that a caller wrapping `wait` in `timeout(1)` gets 124 from either command; the "How a run ends" table is a run's table and its row for 5 stays
- `plugins/tempergraph/skills/run/SKILL.md`: the exit table gains a 124 row so that a timed-out `wait <thread>` is not reported as a failed run
- `plugins/tempergraph/skills/operate/SKILL.md`: the exit table gains a 124 row and step 3 and the `wait --any` text say that exit 5 of a wait is a run's infrastructure failure and 124 means keep waiting or tell the person
- `plugins/tempergraph/skills/troubleshoot/SKILL.md`: the exit table lists 124 as the exit of a `wait` whose timeout passed
- `site/docs/cli/index.md`: the site's table of exit codes gains the 124 row, true to the CLI
- `site/docs/cli/wait.md`: the overlay of the `wait` page gains the exit 124, `--timeout 0` and `--skip-stopped`
