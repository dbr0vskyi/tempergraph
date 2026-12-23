A ruling is stated everywhere as a way to read a criterion or to settle a dispute between judges, never to leave one out or change it, a paused thread shows the one command that does, and every ruling given is counted in the run's outcome record and statistics row (owner question Q60)

Ready (2026-12-15), light. ENGINE (generic), `plugins/tempergraph`, and its operate and run skills: every criterion is stated for any workflow and proven with an engine fixture that names no workflow; the engine names no workflow, no suite and no command of a repository.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Name the record or spec behaviour that owns the constraint, and say whether its stated reason applies.

Start note (2026-12-15, operator): the owner decided the direction of this request on 2026-12-15 (queue documents, the decisions of that day). Where this request says a new test must be shown to fail on the base commit, that proof is made at the landing review, outside the run; inside the run the report says, by reading the base code, why each new test would fail there, and a missing base run is not a blocker for any gate.

Owner's decision, 2026-12-15, on Q60: "A ruling may clarify how to read a criterion or settle a dispute between judges; leaving a criterion out or changing it always goes through a new continued thread."

Known to bear on it, read before the plan:

- Record `feedback-can-be-a-lasting-ruling` and RRN-B14, RRN-B15 (`reruns-and-feedback.spec.md`, 17,395 bytes): a ruling reaches every later attempt and judge "as direction that wins over a reference", with one engine blocker that the output follows it. The record's sentences: "so a run can spend attempts and human retries on a gap a person has already ruled on" and "a person's decision is not re-litigated by the next attempt or the next judge". Neither lets a ruling leave a criterion out, so no new record is expected; the plan quotes them and says. If the run reads them as allowing it, stop and ask the owner.
- `thread-continuation.spec.md` (CTN-B1 to CTN-B4, CTN-B8; 14,978), `criteria-stay-as-stated.spec.md` (CRS-B3; 11,481), `stop-document.spec.md` (STD-B9; 30,212, near budget), `run-detail-document.spec.md` (30,657, near budget), `run-outcome.spec.md` (OUT-B18; 30,711, near budget), `published-run-rows.spec.md` (PRR-B2, PRR-B6 to PRR-B8; 12,717).

## Measured

Base: trunk `238876cc1`, engine 0.12.1 (unreleased). Paths under `plugins/tempergraph/`. The engine cannot read a ruling's meaning and is not asked to.

- Words today. `engine/src/tempergraph/cli/main.py` near line 182: `resume --ruling` reads "the feedback is a lasting ruling for this unit and every later one"; `rerun --ruling` near 207 says less. `skills/run/references/pauses.md` near line 74 says a ruling "should hold on every later attempt"; `skills/operate/SKILL.md` (4,116 bytes) names no ruling and no continuation. Nothing says what a ruling may not do.
- Continuation. `run --continues <workflow>/<task id> --left-out <label>=<reason>` or `--changed <label>=<reason>`, with `--reason` one of six words for an agent (`main.py` near 148 to 156; CTN-B1, CTN-B4). The stop document's `resume` holds decision commands only (STD-B9; `observe/stop_document.py`); `run.continues` of the detail document is set only on a thread that already continues (CTN-B8).
- Rulings recorded. State `rulings` with id, feedback, `given_at` and `by` (RRN-B15); the ledger's `intervention` row has `ruling` (`run/runner.py` near 1679). `OutcomeRecord` (`run/outcome_record.py` `build` near 51; OUT-B18) and the `run` row (`observe/rows.py` `run_row` near 161) hold no ruling.
- Use. Since 2026-12-13 the operator gives each scope-narrowing decision as a ruling; a run that ended `met` after rulings looks the same as one that ended `met` with none.

## Acceptance criteria

1. One sentence, kept as one constant and printed in the same words, says that a ruling may say how to read a criterion or settle a dispute between judges, does not change what a run must deliver, and that leaving a criterion out or changing it is done by starting a continued thread, with the exact form `tempergraph run <workflow> <request> --continues <workflow>/<task id> --left-out <label>=<reason>` (`--changed` for a change). It stands in the help of `resume --ruling` and `rerun --ruling`, in the stop document of a pause that a person or agent can answer, in `skills/operate/SKILL.md` and in `skills/run/references/pauses.md`. MUST-FAIL: a test reads the four places and finds the same sentence in each, and it fails on a word changed in one.
2. The stop document of a thread that can be continued (paused, stopped, unfinished or finished; never running, CTN-B3) and `status --detail`, in text and JSON, print the continuation command with the thread's `<workflow>/<task id>` filled in; the request, label and reason stay named placeholders, and for an agent caller the `--reason` words are named. No label, reason or request text is invented. MUST-FAIL: a fixture paused thread shows the command with its id, and a running one shows none.
3. Each ruling given is listed in the run's outcome record (id, unit it applies to, the caller's kind, time; no text) and its count is in the run's row of the statistics (`run_row`, PRR-B2); the text stays local. A row or record of an earlier engine, with no count, is read as unmeasured and never refused (PRR-B6 to PRR-B8). MUST-FAIL: a fixture run with two rulings that ends `met` shows both in the record and the count 2 in the row; one with none shows no change in bytes.

Everything else is as on the base, proven by the existing tests unchanged. Existing tests that change are, by rule, only a test that pins the exact text of the `--ruling` help, the stop document's key list or the outcome record's key list; each is listed in the report with its reason, and any other changed assertion is a finding.

New behaviour goes to a spec of its own (`ruling-and-continuation-words.spec.md`); the near-budget specs above get a pointer line, each measured with `wc -c` within 30,720 bytes; generated files as the generators write them. One change note, with a human `line` of at most 25 words and the `group` `Run state`, goes to `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.12.1.json`. No criterion depends on a step running the verification verb, a generator script, a command outside `tempergraph.commands.json` or the full suite.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_stop_document.py tests/test_why_verb.py tests/test_detail.py tests/test_continuation_outcome.py tests/test_continuation_refusals.py tests/test_feedback.py tests/test_outcome_record.py tests/test_sinks.py` with each test file the run creates, `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`.

## Proposed design (not binding)

- The sentence as a constant in one module that the help, `stop_document` and a test import; the skills carry it as text that the test reads.
- `rulings` as a list in the outcome record built from state; the count from the log's `intervention` rows.

## Out of scope

Reading a ruling's text; refusing a ruling; changing the criteria a gate shows; the temperspec package's own wording.

Likely files: `cli/main.py`, `observe/stop_document.py`, `observe/detail.py`, `run/outcome_record.py`, `observe/rows.py`, `skills/operate/SKILL.md`, `skills/run/references/pauses.md`, a new spec, tests, one change note.

Must not run beside a request that edits `observe/stop_document.py`, `observe/rows.py` or `run/outcome_record.py`.
