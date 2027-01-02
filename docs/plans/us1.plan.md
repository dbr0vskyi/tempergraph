---
task: us1
complexity: complex
status: in-progress
specs: [plugins/tempergraph/docs/specs/outside-source-seconds.spec.md, plugins/tempergraph/docs/specs/outside-command-results.spec.md]
---

# Plan: an outside source's usual time grows after a cut, and a source the limit cannot hold is named before any spend

## 0. Hand-off

- Triage note: `docs/tasks/us1.triage.md`
- Hand-off: `docs/tasks/us1.handoff.md`
- Specs read: `plugins/tempergraph/docs/specs/outside-source-seconds.spec.md` (OSS-B1 to OSS-B7, OSS-AC1 to OSS-AC9, and OCR-B7 which it owns), `plugins/tempergraph/docs/specs/outside-command-results.spec.md` (OCR-B8, OCR-AC4). Not re-read, as the hand-off says they are not edited: `check-contract-and-command-runs.spec.md` (CHK-B13, CHK-B17), `commands-left-to-the-gate.spec.md`, `command-run-reuse.spec.md`, `command-turns.spec.md`.
- Extra files opened beyond the reading list, and why: `plugins/tempergraph/engine/src/tempergraph/run/commands.py` (lines 335-388), to see how a run's fields are written (`CommandRun.to_json` writes a field only when it is set) and where the preview's run can carry the seconds of OSS-B7; `plugins/tempergraph/engine/tests/test_commands_left_to_the_gate.py` (lines 250-305) and `plugins/tempergraph/engine/tests/test_outside_off.py` (lines 66-76), for the way a test drives a preview; `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.14.0.json` for the id of the next note (the file holds E0.14.0-1 to E0.14.0-22 and is the only change-note file, so the next note is E0.14.0-23).
- Why this design: one rule for the bound and the room, kept in `run/outside.py` (`_bound`, `_no_room`), is used by `ask` and by the preview, so OCR-B7 and OSS-B2 stay in one place (hand-off, Left to the plan). The cut call's seconds are read from the stored row's `bound_s` (assumption A2 of the triage note), and OSS-B5 makes that row exist whenever a call is cut. The preview's line is built from the preview's own run document, which the check already returns to `self-check`, so no change reaches `cli/main.py`, `run/runner.py`, `run/nodes.py` or `improve/*.py` (out of scope of the task).
- Why `complex`: phase 2 is marked `heavy (large-context)`: its rows reach `run/checks.py` (about 1,470 non-blank lines, where a cut call's row is written on every path) and the readers of the stored rows in `run/commands.py` (about 500 lines) and `run/recorded.py`, a reading set much larger than the other phases'. The files the rows of all phases will name (those three, `run/outside.py`, `run/selfcheck.py`, four test files and the 513-line change-note file) are also estimated above the 200,000 bytes of a `simple` plan, but the rows do not exist yet, so the heavy phase is the sign the gate can measure. The expand step writes the rows and the proof table.
- Settled from the hand-off's `Left to the plan`:
  - Change note: one `docs` row adds E0.14.0-23 to `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.14.0.json`, in the form of E0.14.0-22 (its `proof` lists OSS-AC1, OSS-AC6 to OSS-AC9 and OCR-AC4).
  - `test_the_spec_is_sound_in_form` (`tests/test_outside_source_seconds.py`, lines 148-158) holds the spec's ids as OSS-B1 to OSS-B4: the phase 1 test row changes it to OSS-B1 to OSS-B7 (requirement R7).
  - `tests/test_outside_answer.py` (line 126, bound 90.6 s read back as 90): the phase 1 test row changes it to read back 91 and adds a bound of 0.4 s read back as 1 (R3).
  - Where the preview works out the room: by `outside._bound` and `outside._no_room`, not a copy; the decision in `CheckContext._run_here` comes after the stored-run answer (`_stored`, line 357) and before the heavy or turn-held returns (line 415), and not for a call that returns at `left < min_start_s` (line 330). The number of OSS-B7 comes from one function of `run/outside.py` that uses the same need as `_no_room`.
  - Repeat of a call in one preview: the line is printed once for each source, prefix and folder (the way CRR-B19's line is, `selfcheck.py` lines 153-156); a command left to the gate by a heavy record (`_recorded_heavy`, `checks.py` line 416) carries the same facts on its own run, so its line prints beside its `not finished` line.
  - A command with no folder: the line prints `.` for the folder, as the preview's other lines do (`selfcheck.py` lines 103 and 156).
  - Floating-point error: 1.25 times a reported time is computed exactly (by decimal arithmetic on the number as written), so a whole number of seconds does not round up by one; the same computation is used for the need in the number of OSS-B7. Only 1.25 (OSS-B1, OSS-B2) and the whole-second rounding (OCR-B7) appear as numbers; no tolerance constant is added.
  - Row for a command that does not start (OSS-B5, the hand-off's `_stored` and `_qualifies` lead): the row is the call's run with `finished` false; `_stored` skips `finished` false (`checks.py` lines 1070-1071) and `recorded._qualifies` returns false for it (line 75), and `latest_record` and `is_short` read only killed or finished runs (lines 1124 and 1147), so no reader answers a call from it or counts it as a duration; the tests of phase 2 pin each reader.
  - Rows written before the rounding hold a fractional `bound_s`: read as stored (OSS-B1), no row. A declared `bound_s` below one second gives 1 s: a scenario of OCR-B7 (0.4 s) covers it. Two units that read the usual time together, `run --check` (it reads no source, `cli/main.py` is out of scope), `.github/ci-suite-source.py` and the guide `running-workflows.guide.md` (it says nothing of the seconds a source is given): no row.
- Notes of the previous review:
  - OSS-AC1 names no `bound_s`: the test fixture declares `bound_s` 3,000, above the 1,250 s the scenario reads, and the test's cases for 1,000 s and 800 s never reach the bound.
  - OSS-B7's third scenario, no minimum start: `outside._no_room` takes the larger of the minimum start and the need, so a minimum start of 0 gives a number of the bound alone. Whether CHK-B12 lets a command declare a minimum of 0 was not readable here (the line is long and was omitted); the test sets the smallest minimum start `CheckContext.run` accepts, and the expand step reads which that is.
  - OSS-B5 stores a row for a command that never started: a new behaviour written by discovery from criterion 1; its readers are pinned in phase 2 (above).
  - The citation of OCR-B12 in OSS-B1 for where a cut call is stored is harmless (OSS-B5 is the source); no row.
- Regenerated, not edited: the index line of `plugins/tempergraph/docs/specs/README.md` (the repository's own refresh).

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1 | The usual time of a source for a command is 1.25 times the longest of the `seconds` its answers reported and the seconds its cut calls were given, read from the stored rows of any thread of the workflow; the next call is given that, at most the declared bound | OSS-B1, OSS-AC1, OSS-AC6, OCR-B7 |
| R2 | AC 1 | A call ended at its bound always leaves its row in the thread's `command_runs.jsonl`, also when the command then does not start (its wait for the turn spent, no time left, or no start), and such a row answers no later call and counts as no duration | OSS-B5, OSS-AC7 |
| R3 | AC 3 | A source that starts is given a whole number of seconds, rounded up and at least 1, is told that same number in `TEMPERGRAPH_OUTSIDE_SECONDS`, and the room check of OSS-B2 reads the rounded number | OCR-B7, OCR-B8, OSS-B2, OSS-AC2, OSS-AC3, OCR-AC4 |
| R4 | AC 2 | The check preview prints, apart from the findings, a line for a call the gate's check would leave `not asked` with `no room`, whether or not a usual time is known: it holds the source's name, the command's declared prefix, its folder, and the words `not asked` and `no room`, and never the argument text; it is not printed for off outside results, a command with no source, a command a stored run answers, or a call the limit holds; no source starts and the gate's record of the call keeps its reason | OSS-B6, OSS-AC8, OSS-B2 |
| R5 | AC 2 | The line gives the seconds the check's limit has to leave at the call for the source to be asked: the bound OCR-B7 would give plus the command's need, rounded up to a whole second | OSS-B7, OSS-AC9 |
| R6 | AC 4 | Model-free tests with a stand-in source, each failing at the base commit: a call cut at its bound followed by a call of the same source and command that is given more (and never more than the declared bound); a source whose declared bound is above the check's limit with no usual time, named by the preview; a usual time under one second told 1 | OSS-AC1, OSS-AC6, OSS-AC7, OSS-AC8, OSS-AC9, OCR-AC4 |
| R7 | AC 5 | The spec's ids and size stay sound (OSS-B1 to OSS-B7, OSS-AC1 to OSS-AC9, under 30,720 bytes), every number of the code comes from a behaviour (1.25 of OSS-B1 and OSS-B2, the whole second of OCR-B7), and the change note of the unreleased version says what changed | OSS-B1, OSS-B5, OSS-B6, OSS-B7, OCR-B7 |

## 2. Phases

### Phase 1: The seconds a source is given

Goal: a call cut at its bound counts in the source's usual time (1.25 times the seconds it was given, capped at the declared bound), the seconds given are whole and at least 1, and the source is told the same number; the spec-form test holds OSS-B1 to OSS-B7.
Weight: medium

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 1.1 | test | R1, R6 | `plugins/tempergraph/engine/tests/test_outside_source_seconds.py` | OSS-AC1 | Add a helper that stores the row of a call cut at its bound (`source`, `outside_result` `unavailable`, `bound_s`, `usual_s`, `used_s`, `finished` false or true) and extend `test_oss_ac1_...` with the cut call of 1,000 s (usual time 1,250 s, source started with 1,250) and of 800 s (1,125), the same rows read for another argument list, another folder and another source name (declared bound 3,000), and a source whose only stored calls were left `not asked` or whose only answer reported 0 s (declared bound) | ✓ 2027-01-02 | |
| 1.2 | test | R1, R6 | `plugins/tempergraph/engine/tests/test_outside_source_seconds.py` | OSS-AC6 | New test: with a stored answer of 80 s and `bound_s` 400, a call given 100 s and cut (stand-in source that sleeps past its bound, stored by the real call) is followed by a call given 125 s, and a call given 387 s and cut is followed by one given 400 s (never above the declared bound) | ✓ 2027-01-02 | |
| 1.3 | test | R3, R6 | `plugins/tempergraph/engine/tests/test_outside_source_seconds.py` | OSS-AC2 | Extend `test_oss_ac2_...` with a usual time of 90.25 s read as 91 s, of 0.4 s as 1 s, and a declared `bound_s` of 15.5 with none known as 16 s, each told the same number in `TEMPERGRAPH_OUTSIDE_SECONDS`; extend the 90.5 s-left case of OSS-AC3 (`ask` called with `usual_s` 90.25) to refuse at 90.5 s left after the need and to start at 95 s | ✓ 2027-01-02 | |
| 1.4 | test | R7 | `plugins/tempergraph/engine/tests/test_outside_source_seconds.py` | AC 5 | Change `test_the_spec_is_sound_in_form` (line 158) to expect the behaviour ids `OSS-B1` to `OSS-B7` and keep the size and criterion checks; the bound of the file size stays 30,720 bytes | ✓ 2027-01-02 | |
| 1.5 | test | R3, R6 | `plugins/tempergraph/engine/tests/test_outside_answer.py` | OCR-AC4 | Change `test_ocr_ac4_the_source_starts_once_...` (line 126-133): `bound_s` 90.6 is read back as `91` in `TEMPERGRAPH_OUTSIDE_SECONDS`; add a call with `bound_s` 0.4 read back as `1` and the seconds the source is given equal the number it is told | ✓ 2027-01-02 | |
| 1.6 | code | R1 | `plugins/tempergraph/engine/src/tempergraph/run/recorded.py` | | In `usual_time` also read the rows of the same source, argument list and folder that hold `bound_s` above 0 with `outside_result` `unavailable` (a call cut at its bound), finished or not, as reported seconds equal to `bound_s`; take 1.25 times the longest, computed by decimal arithmetic on the numbers as written so a whole number does not round up by one; none when none is above 0; update the docstring to OSS-B1 | ✓ 2027-01-02 | |
| 1.7 | code | R3, R1 | `plugins/tempergraph/engine/src/tempergraph/run/outside.py` | | Make `_bound` return the smaller of the declared bound and the usual time rounded up to a whole second and at least 1 (OCR-B7), so `ask`, the `_no_room` room check, the layout's seconds, `announce`, the row's `bound_s` and `str(int(bound))` in `TEMPERGRAPH_OUTSIDE_SECONDS` all read the same whole number; `_bound` keeps its signature (no test pins it by position: `test_outside_source_seconds.py` and `test_outside_answer.py` call `ask`) | ✓ 2027-01-02 | |

### Phase 2: A cut call always leaves its row

Goal: a call ended at its bound writes its row to the thread's `command_runs.jsonl` on every path, including a command not started because its turn wait was spent, no time was left, or it did not start, and no reader answers a call from that row or counts it as a duration.
Weight: heavy (large-context)

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 2.1 | test | R2, R6 | `plugins/tempergraph/engine/tests/test_outside_cut_call.py` | OSS-AC7 | New test: a source that sleeps past `bound_s` 2 and a command whose turn wait is spent (declared long prefix, `turn_off` set on the context, as `test_outside_calls.py` does for the turn) leaves, in `command_runs.jsonl`, a row with `bound_s`, `usual_s` (null when none known) and `used_s`, `finished` false and `outside_result` `unavailable`; the same for a call with a `min_start_s` the seconds left after the source cannot hold (reason `no time left`); and the row of the machine's finished run after a cut call still holds the three fields | ✓ 2027-01-02 | |
| 2.2 | test | R2 | `plugins/tempergraph/engine/tests/test_outside_cut_call.py` | OSS-AC7 | New test: with the row of a cut call that did not start on the machine in the store, a later call of the same command is not answered from it (the source or the command starts), `recorded.recorded_duration` and `recorded_by_unit` count no duration from it, `checkmod.latest_record` and `is_short` ignore it, and `recorded.usual_time` counts its `bound_s` (1.25 times it) | ✓ 2027-01-02 | |
| 2.3 | code | R2 | `plugins/tempergraph/engine/src/tempergraph/run/checks.py` | | In `_run_here`, append the call's run to the thread's store (through `_store`, with an empty key, `no_reuse` and `self._unit()`) whenever `marks` holds a `bound_s` and the command does not finish on the machine: on the `no time left` return after the source's seconds (lines 405-411), on the `spent` return of the turn wait (lines 427-436, after the marks are set) and on a run that did not start (`r.not_started`, lines 457-463); the rows of a killed or a finished machine run keep their present writers. No other `CheckContext` path or reader changes (`_stored`, `latest_record`, `is_short` and `recorded._qualifies` already skip a run with `finished` false) | ✓ 2027-01-02 | |

### Phase 3: The preview names a call the limit cannot hold

Goal: the check preview prints one line for each source, command prefix and folder whose call the limit leaves no room for, with the limit that would let it be asked, and the gate's own check records the call as before; the change note of the unreleased version is written.
Weight: medium

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 3.1 | test | R4, R6 | `plugins/tempergraph/engine/tests/test_outside_room_preview.py` | OSS-AC8 | New file, fixture of `test_outside_calls.py`: a source `elsewhere` with `bound_s` 4,000 for the command, a preview context (`preview` set) with 1,500 s left and reuse, for `cd sub && python3 cmd.py -j 2`; through the `self-check` run (`selfcheck.run` on a ticket, the way `_preview_run` of `test_commands_left_to_the_gate.py` drives it) the output holds one line with `elsewhere`, the prefix, `sub`, `not asked` and `no room` and none with `-j 2`, no source starts, the line is printed once for a repeated call, and the non-preview call of the same fixture records `not asked` with `no room`; the same with a usual time of 2,000 s; no line for `bound_s` 1,000 with none known, outside results off, a command with no source, or a command a stored run answers | ✓ 2027-01-02 | |
| 3.2 | test | R5, R6 | `plugins/tempergraph/engine/tests/test_outside_room_preview.py` | OSS-AC9 | New test: the line gives 4251 s for a bound of 4,000 s and a recorded duration of 200.3 s (need 250.375 s), 4030 s for the same bound, no recorded duration and a minimum start of 30 s, and 2000 s for a usual time of 2,000 s with no recorded duration and a minimum start of 0 (the default of `CheckContext.run`) | ✓ 2027-01-02 | |
| 3.3 | code | R5 | `plugins/tempergraph/engine/src/tempergraph/run/outside.py` | | Add one function that gives the seconds the limit has to leave at a call (the bound of `_bound` plus the need, rounded up to a whole second) and make `_no_room` take its need from the same helper (the larger of the minimum start and 1.25 times the recorded duration, by decimal arithmetic on the number as written, 1.25 being the number of OSS-B2) | ✓ 2027-01-02 | |
| 3.4 | code | R4 | `plugins/tempergraph/engine/src/tempergraph/run/commands.py` | | Add `room_s: float \| None = None` to `CommandRun` (the seconds the limit has to leave, OSS-B7) and write it in `to_json` only when set, so a run that leaves it unset keeps its document (`FIELDS` of `test_outside_off.py` is a disjointness check and `CommandRun` is `kw_only`, so no test pins a position) | ✓ 2027-01-02 | |
| 3.5 | code | R4, R5 | `plugins/tempergraph/engine/src/tempergraph/run/checks.py` | | In `_run_here`, after the stored-run answer and for a preview whose `org` holds a source, work out the usual time (`usual_s`), the recorded duration and `min_start_s` through `outside._bound` and `outside._no_room`; when no room, set `marks` to the source's name, `not asked`, empty commit, `outside_reason` `no room` and the seconds of the helper of row 3.3, and apply them (and `room_s`) where the marks are applied to the run that is returned (the `spent` run, the machine's run and the run left to the gate by `_recorded_heavy`); read `room_s` in `command_run_from`; the non-preview path is not changed | ✓ 2027-01-02 | |
| 3.6 | code | R4, R5 | `plugins/tempergraph/engine/src/tempergraph/run/selfcheck.py` | | In `run`, after the lines of the unfinished commands, print for each source, prefix and folder (`.` for none) of the runs holding `outside_reason` `no room` and `room_s` one line, once each (the way the `before_work` lines are printed): the source's name, the prefix, the folder, `not asked`, `no room` and the limit to leave, as `_secs` writes it, never the argument text | ✓ 2027-01-02 | |
| 3.7 | docs | R7 | `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.14.0.json` | | Add the note E0.14.0-23 after E0.14.0-22, in its form (audience `operator`, kind `changed`, surface `capability`, migrate action `none`, a `line` and a `group` `Outside sources`), saying a call cut at its bound counts in the source's usual time, the seconds given are whole and at least 1, and the check preview names a source the limit cannot hold; `proof` lists OSS-AC1, OSS-AC6, OSS-AC7, OSS-AC8, OSS-AC9 and OCR-AC4 | ✓ 2027-01-02 | |

## 3. Verification

- `cd plugins/tempergraph/engine && python -m pytest`
- `cd plugins/tempergraph/engine && ruff check src tests`
- `cd plugins/tempergraph/engine && mypy`

The whole suite of the engine is the one test command: it runs every test file that carries an id of the two edited specs (the `test_outside_*` files and `test_command_commit_tie.py`), the tests of the specs' form and size (`tests/test_spec_form.py`, `tests/test_spec_budget.py`), the tests that find the changed files by path (`tests/test_repository_forms.py`, `tests/test_release_content.py`, `tests/test_version_places.py`, the preview tests `tests/test_self_check.py` and `tests/test_commands_left_to_the_gate.py`), and the ones that hold the limits of EWB (no workflow named in the engine).

| Criterion | Test | Command |
|---|---|---|
| AC 1 | `plugins/tempergraph/engine/tests/test_outside_source_seconds.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 2 | `plugins/tempergraph/engine/tests/test_outside_room_preview.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 3 | `plugins/tempergraph/engine/tests/test_outside_answer.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 4 | `plugins/tempergraph/engine/tests/test_outside_source_seconds.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 5 | `plugins/tempergraph/engine/tests/test_outside_source_seconds.py` | `cd plugins/tempergraph/engine && python -m pytest` |

## 4. Docs to update

- `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.14.0.json`: the unreleased version's change notes gain the note E0.14.0-23 for these seconds and the preview line (the task asks for it; the notes of E0.14.0-22 describe a source given only its answered usual time)
