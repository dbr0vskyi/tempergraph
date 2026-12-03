A judge block that the next attempt clears is recorded as recovered and not filed; the loop files a judge block that pauses, repeats or could not read (issue: #396)

Ready (2026-12-03), under owner question Q21 (`OWNER-QUESTIONS.md`): the recommended answer is this request; until the owner answers, such findings file as today and this run's result does not land. Slot 2. Engine only (`plugins/tempergraph`); the engine names no workflow.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner.

## Measured

Engine 0.11.0, one machine's records on 2026-12-03:

- `judge_blocked:ts-phs-change` at `phase` (#384): 38 blocking gate records in 364 judgements, all PARTIAL; the item's next judgement no longer blocks on it in 27. `judge_blocked:ts-rdg-answers` at `read_gap` (#382): 34 in 559, all PARTIAL; 32.
- FFD-B17 names `judge_blocked:<criterion id>` a failing thing, so it files (`improve/filing.py:32`, `NAMING_CAUSES`). FFD-B18 holds back a block after which the gate sent the run back; FFD-B11 and FFD-B15 hold back a `check_fail` its retry repaired (`recovered`, FRC-B17). A judge block its retry repaired has no mark.
- The blocks that mattered: the ones followed by a pause (threads `o3`, `i271`, `i259`), and the ones the judge marked `unread` (12 of 50 raw answers on the first criterion, 11 of 43 on the second).

## Acceptance criteria

1. A judge-block finding whose criterion is met at the same unit and item on the next attempt, with no pause between, is marked recovered: it does not file by count or by attribution, is recorded with that reason and still reaches the local backlog and what reads it.
2. A judge-block finding files as today when the block is followed by a pause, when the same criterion blocks again on the next attempt, or when the judge marked the grade unread; the record and the issue body say which of the three it was.
3. A dry run shows the same decisions with no write, the loop's summary counts the findings held back as recovered, and a "seen again" comment on an open loop issue follows the same rule.
4. A replay test over fixture records with one case of each (cleared by the next attempt; repeated; paused; unread) gives exactly the filings of criteria 1 and 2. The specs state the rule within their byte budgets, each new test carries the id it proves, and nothing names a workflow, unit or criterion.

Version numbers and change-note ids are assigned at merge. No criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_filing.py tests/test_friction_causes.py tests/test_friction_replay.py tests/test_friction_base_rate.py tests/test_filing_rule_from_runs.py tests/test_dry_run_matches_filing.py tests/test_loop_summary.py` with each test file the run creates, `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`.

## Proposed design (not binding)

Checked: `friction-filing-decisions.spec.md` (FFD-B10 to FFD-B18), `friction-causes.spec.md` (FRC-B16, FRC-B17); decision record `review-observations-are-candidates-corroborated-before-they-file` (not touched). Discovery may choose otherwise and says why.

- `judge_blocked` joins the causes that can be marked `recovered`, the test read from the run's `judgement` and `pause` records.
- The recovered count per criterion is kept where `m5` can read it as the numerator of a rate.

## Out of scope

The rate itself (`m5`); one finding per failed check id (#389); the possibly-related search (#390).

Likely files: `improve/causes.py`, `improve/filing.py`, `improve/loop_summary.py`, `friction-filing-decisions.spec.md`, `friction-causes.spec.md`, the test files above; the version files and one change note.

Must not run beside: a request that edits `improve/filing.py`, `improve/causes.py` or `improve/loop_summary.py` (the loop reporting requests `f1a`, `f2a`, `f5`, `f4b`, `f2b`; `i196c`, `i210b`, `i255b`, `i228a`, `i-filing-cap`). May run beside `f1b` (`cli/improve.py`, `improve/child.py`) and a package run. Expected lane: standard (4 criteria; two specs at their budgets).

Order: slot 2, after `m2`.
