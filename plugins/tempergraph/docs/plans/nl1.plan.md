---
task: nl1
complexity: complex
status: planned
specs: [plugins/tempergraph/docs/specs/loop-limits.spec.md, plugins/tempergraph/docs/specs/improvement-data.spec.md, plugins/tempergraph/docs/specs/loop-summary-and-review-retries.spec.md, plugins/tempergraph/docs/specs/loop-own-proposals.spec.md, plugins/tempergraph/docs/specs/self-improvement.spec.md, plugins/tempergraph/docs/specs/session-review.spec.md, plugins/tempergraph/docs/specs/cause-analysis.spec.md, plugins/tempergraph/docs/specs/improvement-proposals.spec.md, plugins/tempergraph/docs/specs/cause-prebinding.spec.md, plugins/tempergraph/docs/specs/run-settings-and-overrides.spec.md, plugins/tempergraph/docs/specs/tryout-ends.spec.md, plugins/tempergraph/docs/specs/loop-issue-cap.spec.md]
---

# Plan: the improvement loop has no built-in limit, its spend is shown by kind of work

## 0. Hand-off

- Triage note: `plugins/tempergraph/docs/tasks/nl1.triage.md`; hand-off: `plugins/tempergraph/docs/tasks/nl1.handoff.md`.
- Specs read: `plugins/tempergraph/docs/specs/loop-limits.spec.md` (all of it), and the ids the hand-off names in `improvement-data.spec.md` (IMD-B23, IMD-B28), `cause-analysis.spec.md` (CAN-B26, CAN-B28, CAN-B31, CAN-AC2, CAN-AC13) and `improvement-proposals.spec.md` (PRP-B7, PRP-AC4). The other specs of the hand-off's reading list are taken as the hand-off states them; discovery already wrote every spec and record change, so no row of this plan edits a spec or a record.
- Extra files opened, beyond the reading list: `plugins/tempergraph/engine/src/tempergraph/run/runner.py` (lines 672-756) and `plugins/tempergraph/engine/src/tempergraph/cli/improve.py` (lines 735-830, 1045-1077), to find how a setting reaches the loop child's ticket and how the verbs that start no thread (`improve analyse`, `improve trial`) read a setting (the issue cap's way, ICAP-B13, is the model); `plugins/tempergraph/engine/src/tempergraph/improve/trials.py` (lines 245-265) for the two trial caps; `plugins/tempergraph/engine/src/tempergraph/improve/analysis.py` (lines 495-520) for the analysis cap; `plugins/tempergraph/docs/adr/README.md` (lines 1-12, 37, 150), the index that lists records; `CONTRIBUTING.md` (lines 206-213) for where a change note lives; `tempergraph.commands.json` and `tempergraph.regenerations.json` for the commands and the regenerated files.
- Why this design: the nine caps become run settings with no value (LLIM-B1), so the first phase adds them and carries a given value to the places that read a cap, before any default goes; the next two phases then stop each reader from falling back to a built-in value, work by work, with the tests of that work written first. The parameter record and the spend by kind come after, because the cap values leave the table only when no reader needs them. The last phase holds the guide, the change note and the check of the records.
- The hand-off's open questions are taken at their default `a`: the names of LLIM-B1, `trial.step_cap_usd` left as the table leaves it, one setting for each cap and not one for each mode, and an exit line with no spend for a loop that runs after the exit. No row changes `trial.step_cap_usd` or the exit line of a detached loop.
- Settled from the hand-off's `Left to the plan`: U4 and the guide are covered by R11 (phase 6); the change note by R11 (phase 6); what a given 0 means by R7 (phases 2 and 3); fixtures and tests that pin a default by R2 to R6, R9 and R10 (each phase begins with the tests it changes); criterion 4's before and after fixtures by R10 (phase 4). The size of a new issue's body on the code host needs no requirement: no spec behaviour or criterion asks for a bound and the filing outbox already keeps a refused create (PBD-B7 lists every candidate), so the plan adds nothing. The sentences of LOP-B1 and RST-B20 stay as discovery left them (a later cleanup the task does not ask for). Whether `status` or `attention` shows a summary's spend is not asked by any criterion and has no requirement.
- Reach items checked as leads: `cli/main.py` (the `none` word of `config show`, lines 1713-1726, and the exit output, lines 648-739), `settings.py` (catalog, package layer), `package/manifest.py` (the `improvement` warnings), `runner.py` (`loop_filing`, `hand_to_loop`), `child.py` (ticket and summary), `autonomy.py`, `review.py`, `trials.py`, `analysis.py`, `prebinding.py`, `filing.py` (line 1363), `proposals.py`, `loop_report.py`, `loop_summary.py`, `cli/improve_review.py`. `durability/status.py` (it reads the newest summary) is not tied to a requirement.
- Tests that name an edited file or carry a spec id and are not listed one by one: all of them are run by the full engine suite of section 3. The tests of the workflow packages are run by `tests/test_workflow_packages.py` of that suite; the tests of the `temperspec-tgraph` plugin carry no id of an edited spec and name no edited file, so they are not run again here.
- The index of the records (`plugins/tempergraph/docs/adr/README.md`) is kept by hand: no entry of `tempergraph.regenerations.json` writes it, and tests (`tests/test_interface_decision_record.py`, `tests/test_loop_reporting_record.py`) read single rows of it, so the docs row edits it by hand and the code step runs the full suite after. No new test of documents is planned: no behaviour or criterion asks for one, and the suite's existing form checks of specs and records already run. A trial cap of 0 stays read as not given, as the code reads it today (PRP-B7 says "where one is given" and states no 0 case); no row changes it.
- A change note is a new entry in the engine's change notes of the version being raised (`CONTRIBUTING.md`, "Where change notes live"); the code step reads which version is open and runs `python .github/check-versions.py`. No test pins the note's id.

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1 | The nine caps (`daily_cap_usd`, `loop_min_room_usd`, `analysis_cap_usd`, `trial_cap_usd`, `monthly_trial_cap_usd`, `review_run_cap_usd`, `review_run_share`, `review_max_sessions`, `loop_related_max`) are run settings with no default, given by a flag, a profile or a settings file, refused out of range before any spend, and shown by `config show` with the layer or, when none gives it, as the word `none`; a package declares the eight of them other than `daily_cap_usd` (which stays a workflow field) under `improvement` by the key's own name, and a value out of range gives the warning `manifest-field-invalid` and no cap | LLIM-B1, LLIM-B2, LLIM-B3, LLIM-B6, LLIM-AC1, LLIM-AC2, LLIM-AC3, LLIM-AC6, RST-B20 |
| R2 | AC 1 | With no daily limit given, in `dev` and `stable` mode alike, the loop's judges, its proposals and its trials, and the room a proposal needs, run with no bound, and a proposal's or a trial's session has no spend limit | LLIM-B4, LLIM-AC4, SIL-B20, LOP-B1, LOP-B5, LOP-AC2, LOP-AC4 |
| R3 | AC 1 | With no review cap, no review share and no count of signal sessions given, a review plan drops no session, sets no `cap_usd` (the dry run says `no cap`), lifts nothing and skips nothing for budget, in every mode; a given value bounds the plan as today | SRV-B15, SRV-B21, SRV-B23, SRV-B25, SRV-B33, SRV-AC20 |
| R4 | AC 1 | With neither trial cap given no case of a trial is held back and no trial is refused for its cost; a given cap or monthly cap holds as today | PRP-B7, PRP-AC4, LLIM-B4 |
| R5 | AC 1 | With no analysis cap given a session of `improve analyse` has no spend limit and none is refused as spent; a given cap bounds the verb's sessions as today and a given 0 still exits 2 before any session | CAN-B26, CAN-B28, CAN-B31, CAN-AC2, CAN-AC13 |
| R6 | AC 1 | A new issue lists every related candidate, in the order it has today, unless `loop_related_max` is given; the issue's own record holds all of them either way | PBD-B7, PBD-AC12 |
| R7 | AC 1, AC 2 | A value that is given is honoured exactly as today, including what a given 0 means where a spec states it (an analysis cap of 0 refuses first, a daily limit of 0 leaves no room), a settings layer that holds an old default keeps it as a given value, and a cap that is set and reached still records what it held back | LLIM-B4, CAN-B28, PRP-B7, SRV-B21, SIL-B20, LOP-B1 |
| R8 | AC 2 | `report --loop`, the `loop_summary` record and the output of an exit whose loop ran inline show what the loop spent by kind of work (`judges`, `reviews`, `analyses`, `proposals`, `trials`), the reported and the estimated cost apart, with no cap and with one; an exit line names the loop's spend when it is not zero, and a detached loop's line names none | LLIM-B7, LLIM-AC7, IMD-B28, SIL-B66, SIL-B67, SIL-AC78, SIL-AC79 |
| R9 | AC 3 | A parameter record holds its `kind` (`cap` or `threshold`) and its `why`, a cap holds no `value` and no provenance and is printed so, the report prints the kind of each parameter, and the suite fails a parameter with no kind or no why and a cap that holds a value | LLIM-B5, LLIM-B8, LLIM-B9, LLIM-AC5, LLIM-AC8, LLIM-AC9, IMD-B23, IMD-B28 |
| R10 | AC 4 | Every threshold and the size bound of one session's input (`review.max_input_tokens`) keep their values: fixtures of the rules that read them give the same findings before and after the change | LLIM-B5, LLIM-B8, IMD-B23 |
| R11 | AC 5 | The guide says in one place that the loop has no limit unless one is set, how to set one (the keys, a package's `improvement` fields, `--set`), and what the loop costs on one machine, a figure written by hand from the store's records and pinned in no test; no other line of the guide names a removed default; one change note says it | LLIM-B1, LLIM-B6, LLIM-B7 |
| R12 | AC 6 | Tests are generic and model-free and each fails at the base commit: a fixture run whose reviews pass today's run cap, reviewed whole with no cap, and the same with the cap set; a `stable` workflow drafting with no daily cap; an analysis and a trial with no cap; a new issue naming more than five related items; the parameter record test. No test starts a live model session or pins a change note id | LLIM-AC4, LLIM-AC5, LLIM-AC9, SRV-AC20, CAN-AC13, PRP-AC4, PBD-AC12, LOP-AC2 |
| R13 | AC 7 | Each changed behaviour keeps the spec behaviour and the criterion that discovery wrote for it (ids numbered on by the spec's own prefix, every spec within 400 lines and 30,720 bytes), and the code change leaves them true; the index of the decision records lists the replacing record `the-loop-has-no-built-in-limit-on-its-work` and shows the replaced record as replaced, so that the records the suite already checks stand together; no row edits a spec or an accepted record | LLIM-B1, LLIM-B4, LLIM-AC1, LLIM-AC4 |

## 2. Phases

### Phase 1: The nine caps are settings with no value

Goal: each of the nine keys is in the settings catalog with no default, is refused out of range before any spend, and shows in `config show` with its layer or as the word `none`; the eight keys other than `daily_cap_usd` are read from a package's `improvement` object (a value out of range gives a `manifest-field-invalid` warning and no cap; `daily_cap_usd` stays a workflow field); and a given value reaches the ticket of the loop child and the verbs that start no thread.
Weight: medium

### Phase 2: The daily limit, the review plan and the trial caps have no default

Goal: with no cap given, the loop's judges, proposals, trials, reviews and trial cases run with no bound in `dev` and `stable` mode, a given value bounds them as today, and every fixture or test that pinned a built-in value (a daily limit of 50, review caps and shares, three signal sessions, the room of 5, a trial cap of 200, a month of 500) is rewritten to give the value it needs.
Weight: heavy (many-tests)

### Phase 3: The analysis cap and the list of related items have no default

Goal: an `improve analyse` session has no spend limit unless `analysis_cap_usd` is given (a given 0 still exits 2 first), and a new issue lists every related candidate in its present order unless `loop_related_max` is given, in the issue text and in the dry run, with the issue's own record holding all of them.
Weight: light

### Phase 4: Every parameter says its kind and why

Goal: each parameter record holds `kind` and `why`, the nine caps and `review.max_sessions.signals` leave the table of values, the report prints the kind and, for a cap, no value and no provenance, the suite fails a parameter with no kind or no why and a cap that holds a value, and fixtures of the threshold rules give the same findings as before.
Weight: medium

### Phase 5: The loop's spend is shown by kind of work

Goal: a loop child's cost is kept by kind (`judges`, `reviews`, `analyses`, `proposals`, `trials`, reported and estimated apart) and shown in `report --loop` and its `--json`, in the child's `loop_summary`, and in the output of an exit whose loop ran inline (a line that names the spend only when it is not zero), with a cap set and reached as with none.
Weight: medium

### Phase 6: Guide, change note, index of records and a check of the documents

Goal: the guide says in one place that the loop has no limit unless one is set, how to set one and what it costs on one machine; one change note says it; and the index of the decision records lists the replacing record and shows the replaced one as replaced.
Weight: light

## 3. Verification

- `cd plugins/tempergraph/engine && python -m pytest`
- `cd plugins/tempergraph/engine && ruff check src tests`
- `cd plugins/tempergraph/engine && mypy`
- `cd site && python -m pytest`
- `python .github/check-versions.py`

## 4. Docs to update

- `plugins/tempergraph/docs/guides/improving-workflows.guide.md`: lines 15, 17 and 181 state the 50 USD stable-mode default, `daily_cap_usd` as the way to bound cost and `analysis.cap_usd`; they say that the loop has no limit unless one is set, how to set one, and what it costs on one machine
- `plugins/tempergraph/docs/adr/README.md`: the index lists the replaced record as proposed and has no row for `the-loop-has-no-built-in-limit-on-its-work`; the row of the replaced record says it is replaced and the new record has its row, as the rows of other replaced records read
