A repeat that only made a step polish its own work is not filed; a repeat with a cause that can be fixed is filed and names the kind of cause (issue: #396)

Ready (2026-12-03). Owner decision of 2026-12-03 (was Q21; hand-over, "Decided 2026-12-03", D9): "it should depend on type of retry, if retry was caused by something we could fix to avoid next time fill it, if it is retry which returned feedback and forced step to polish the work, it should be fine." And D10 (was Q2): "we should analyze if issue is potentially fixable, then fill, if not and it's completely locally, we can omit". Slot 2. Engine only (`plugins/tempergraph`); the engine names no workflow.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Known before the start, for the owner (not resolved here): FRC-B1, FRC-B19, FRC-B20 and FFD-B18 record a trip back, the judge block before it and a spent loop budget as `designed` and never file them; FFD-B11 and FFD-B15 never file a `check_fail` its retry repaired; SIL-B11 records every `infra` and `host` cause without filing. The owner's rule files some of each. The specs are changed by this request; no accepted decision record is known to be moved.

Decision record (2026-12-04): `d2-loop-reporting-record` (#399) runs first and writes the record `loop-reports-go-upstream-by-default-in-a-published-form-behind-a-gate`, which states the owner's decision this request builds. Once it has merged, this request follows that record, and where it rewrites a behaviour that carries the mark "changes with request <id>" naming this request, it removes the mark.

## Measured

Engine 0.11.0, one machine's records on 2026-12-03:

- `judge_blocked:ts-phs-change` at `phase` (#384): 38 blocking gate records in 364 judgements, all PARTIAL; the item's next judgement no longer blocks on it in 27. `judge_blocked:ts-rdg-answers` at `read_gap` (#382): 34 in 559, all PARTIAL; 32. `check_fail:expand` (#383) was graded vague: one finding for every failed id of the check.
- FFD-B17 names `judge_blocked:<criterion id>` a failing thing, so it files (`improve/filing.py`, `NAMING_CAUSES`). A judge block its retry repaired has no mark; a `check_fail` its retry repaired has one (`recovered`, FRC-B17).
- What a finding can read today: the `judgement` record holds `statuses`, `blockers`, `gap` and `reread`, and the `gate` record the verdict and target. It does not hold, for a blocker, the judge's marks `defect_in`, `no_change` and `unread`; and whether an attempt changed files is kept in the run's state (`changed`, used by BUD-B16) and written to no record.
- An operator's `proceed` over a failed check with the reason word `environment` files as `answer_overrode:check` (4 of 4 such records on this machine were noise).

## Acceptance criteria

1. A repeat that only made the step improve its own work is not filed, by count or by attribution: the feedback of a check or a judge was answered by the next attempt of the same unit and item, with a change, and nothing paused between. It is recorded with that reason, counted, and still reaches the local backlog and what reads it.
2. A repeat with a cause that can be fixed so that it does not happen again is filed as today's rules allow, and the finding, the record of the decision and the issue body name the kind of cause from a fixed list of words.
3. Every finding made from a repeat holds its class, polish or avoidable, and the recorded signal that decided it, as ids, words and numbers only. A repeat whose records do not decide it is recorded as undecided and is not filed by this rule alone.
4. A cause that the records show to be of one machine only (load from another process, the network, credentials, the disk, the account's limit) is recorded and not filed; one that recurs in the same form across threads or machines is filed. An operator's `proceed` with the reason word `environment` follows the same rule and no longer files on the word or against it.
5. A test reclassifies the causes of the three live loop issues (#382, #383, #384) from records as the engine wrote them and shows which of their findings file under the rule. The loop's summary, a dry run and a "seen again" comment follow the same decisions; the summary's other figures are unchanged. The specs state the rule within their byte budgets, each new test carries the id it proves, and nothing names a workflow, a unit or a criterion.

Version numbers and change-note ids are assigned at merge. No criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_filing.py tests/test_friction_causes.py tests/test_friction_replay.py tests/test_friction_base_rate.py tests/test_filing_rule_from_runs.py tests/test_dry_run_matches_filing.py tests/test_loop_summary.py` with each test file the run creates, `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`.

## Proposed design (not binding)

Checked: `friction-filing-decisions.spec.md` (FFD-B10 to FFD-B20), `friction-causes.spec.md` (FRC-B1, FRC-B14, FRC-B16 to FRC-B20), `budgets-and-failures.spec.md` (BUD-B1, BUD-B8, BUD-B11, BUD-B16, BUD-B17), `judge-and-verdict.spec.md` (JDG-B1, JDG-B2, JDG-B8, JDG-B13, JDG-B15, JDG-B17), `killed-commands.spec.md` (KIL-B4 to KIL-B15), `gate-and-human.spec.md` (HUM-B15, HUM-B17, HUM-B19), `self-improvement.spec.md` (SIL-B11); `improve/causes.py`, `run/nodes.py`, `run/gate.py`, `run/judging.py`; decision record `review-observations-are-candidates-corroborated-before-they-file` (not touched). Discovery may choose otherwise and says why.

The kinds of repeat the engine has, and the proposed class of each:

| Kind of repeat | Record that shows it | What the record holds | Polish or avoidable | Deciding signal |
|---|---|---|---|---|
| Retry after a failed deterministic check, same visit | `check` with `result` FAIL, `environmental` false; `budget` with `counter` `retries`, `cause` `check_fail`; `attempt_start` of kind `retry`; finding `check_fail:<unit>` | `failed` ids (form, contract and verification ids), `notes`; per command: exit code, `at_base` (run at the run's base for comparison), reused or not; the finding's `recovered` | polish when the next check of the same unit and item passes with no pause between and the failed ids were not covered by the step's preview; avoidable otherwise | the next `check` record of the unit and item (`recovered`, FRC-B17); a `self_check` record of the attempt that covers a failed id; a `pause` between |
| The same check failure twice although files changed | `pause` with `reason` `check_repeat`; finding `check_repeat` | the repeated failing ids in the pause payload | avoidable | the pause itself (BUD-B16): no retry can fix it |
| A check failure marked environmental | `check` with `environmental` true; `pause` with `reason` `environmental`; no retry by the engine, only a person's `retry` | `failed` ids; the decision row's `answered` facts and `operator_reason` | by the fixable-or-local rule below | recurrence of the same `failed` ids across threads and machines |
| A command ended at its time limit, and its run alone | `check` with `reason` `command_killed`; `pause` with `reason` `command_killed`; `budget` with `counter` `command_killed` (cap 2) | per command: `prefix`, `cwd`, `at_base`, `limit_s`, `elapsed_s`, `last_finished_s` | not polish; by the fixable-or-local rule below | killed again in its run alone (KIL-B12), or the same `prefix` killed in several threads: fixable; finished in its run alone (KIL-B11): local load |
| Retry after a judge's blocker | `judgement` with `blockers` and `statuses` (PARTIAL or UNMET per criterion), `gap`, `reread`; `gate` with `verdict` RETRY; `budget` with `counter` `retries`, `cause` `verdict`; finding `judge_blocked:<criterion>` | criterion ids and statuses; whether a re-read ran and for which criteria; the next judgement of the unit and item | polish when the next judgement of the same unit and item no longer blocks on the criterion, no pause between, the defect was in the step's own work and the retry changed it; avoidable otherwise | next `judgement` blocks on the same criterion; a `pause` follows; `reread` names the criterion (the judge had not read); the retry changed nothing; the defect is elsewhere |
| A judge's blocker whose defect is in an earlier unit: a trip back | `gate` with `verdict` BACK, `token` BACK, `route_target`; `budget` with `counter` `loops:<target>`; `unit_entered` with `entered_from` `back:<unit>`; findings `trip_back:<to>` and `judge_blocked:<criterion>` (class `designed` today) | the target unit; the sessions the trip began; trips so far | avoidable, at the unit the trip goes to: its gate passed work that a later gate sent back | the `gate` record's `verdict` BACK and target |
| The loop budget of trips back is spent | `pause` with `pause_kind` `budget`, `reason` `loop_budget`; finding `loop_budget_spent` (class `designed` today) | the unit, the target, the count | avoidable | the pause |
| The retry budget is spent | `pause` with `pause_kind` `budget`, or `run_exit` with `reason` `budget`; finding `retries_spent` with `failed` | last failed ids and last blockers | avoidable | the pause or exit |
| The judge says the step cannot fix it | `pause` with `reason` `no_change`; finding `no_change` | the blocker ids | avoidable | the pause (JDG-B8) |
| An output value is missing or invalid | `budget` with `cause` `output_contract`; the retry's `attempt_start` | the unit and attempt; the declared values are in the workflow | avoidable: the value's form is known before the step runs | the `budget` record's cause |
| The step's session failed: time limit, stall, turn or cost cap | `agent_run` with `timed_out`, `stalled` or `error_kind`; `budget` with `cause` `step_failed`; finding `step_timeout` | duration, limit, `tool_wall_share`, `slow_host` | by the fixable-or-local rule below | the same unit ends at its limit in several threads: fixable; `slow_host`: local |
| A refused tool | `pause` with `reason` `tool_access` and `tool_access` entries; finding `tool_access:<class>` | tool `name`, `capability`, `class`; no retry is spent | avoidable | the pause: the step was told to use what it was not given |
| An unparsed judge answer and its re-ask | `attempt_start` of kind `judge_reask`; if it fails again `gate` with no verdict and `token` ESCALATE, `pause` with `reason` `unparsed`; finding `judge_unparsed` | counts only | neither when the re-ask parses (counted for a rate); avoidable when it ends in a pause | the pause |
| A judge re-read | `attempt_start` of kind `judge_reread`; `judgement` with `reread` (`criteria`, `gap`) | the criteria marked unread | avoidable: the judge graded before it opened the place | `reread` present |
| A session the usage limit refused | `agent_run` with `usage_limit`; `pause` with `reason` `usage_limit`, `usage_limit_resets_at`; finding `usage_limit` | no counter is spent | local (the account): not filed | `usage_limit` true |
| An infrastructure rerun | `agent_run` with `infra_cause`; infra tries (3 in a row, backoff); findings `infra:<cause>`, `slow_host` | the cause word, the executor and its version | local, unless the same cause recurs with one executor version across machines | `infra_cause` and its recurrence |
| A person's `retry` at a pause | the decision row (`decision` `retry`, `answered`, `operator_reason`); findings `retry_passed_unchanged:<reason>`, `retry_same_failure` | whether the workspace was unchanged; whether the same pause followed | avoidable in both findings; a retry that passes after a change follows the kind it retried | the two findings |
| Three or more retries in one visit; a retry that repeats the previous attempt | findings `retry_burst`, `retry_same_path` (from the session digest, `prior_overlap`) | counts, the overlap share | avoidable | the findings |

Trips back a workflow declares are of the sixth kind. The loop budget is 1 for each unit and target by default (BUD-B8). In the workflow this repository runs: `plan` → `discovery`; `expand` → `plan`, `discovery`; `code` → `plan`, `discovery`, `triage`; `regeneration` → `code` (on a failed check, once, then a pause); `independent_review` → `plan`, `code` (once each, then a pause); the outcome gate → the unit that serves the unmet criterion; a `phase` item has no line back (MAP-B11; request `m2`).

Fixable or local, where the records decide (criterion 4):

| Fixable in the engine, the workflow or the repository | Local to the machine |
|---|---|
| the same `failed` ids of a check in 2 or more threads, or on 2 or more machine ids | `usage_limit` true; `error_kind` `auth` |
| a command with the same `prefix` ended at its limit in 2 or more threads, or again in its run alone | a command that finished in its run alone (KIL-B11) |
| a refused tool (`tool_access`) that the step's declaration or prompt names | `slow_host`; an `infra_cause` of `connection`, `out_of_memory`, `spawn_failed`, `broken_pipe` seen on one machine only |
| the same `infra_cause` with one executor version on 2 or more machine ids | a check marked environmental whose `failed` ids are seen in one thread only |

Where the records do not decide, the loop's publish judge decides "fixable as written" or "local" from the report (request `f2b`); "cannot tell" is recorded and not filed.

- The `judgement` record gains, for each blocker, the judge's marks as ids and booleans (`defect_in` as a unit name or a fixed word, `no_change`, `unread`), and the attempt's record says whether the step changed files; no text of a finding reaches a cause (FRC-B18).
- `judge_blocked` and `check_fail` share one mark with a reason word in place of today's `recovered` for `check_fail` alone; the count of polish repeats per criterion is kept where `m5` can read it as the numerator of a rate.
- The kinds of cause of criterion 2, as words: `defect_elsewhere`, `judge_unread`, `unchanged`, `repeated`, `paused`, `preview_covered`, `contract`, `tool`, `recurring_environment`.

## Out of scope

The rate itself (`m5`); one finding per failed check id (#389); the possibly-related search (#390); the judge's fixable-or-local criterion (`f2b`); the route back from a phase item (`m2`).

Likely files: `improve/causes.py`, `improve/filing.py`, `improve/loop_summary.py`, `run/nodes.py` (the two record fields), `friction-filing-decisions.spec.md`, `friction-causes.spec.md`, `run-events.spec.md`, the test files above; the version files and one change note.

Must not run beside: a request that edits `improve/filing.py`, `improve/causes.py` or `improve/loop_summary.py` (the loop reporting requests `f1a`, `f2a`, `f5`, `f4b`, `f2b`, `f9`, `f10`; `i196c`, `i210b`, `i255b`, `i228a`, `i-filing-cap`), or `run/nodes.py` (`m1`, `i303`, `i295a`, `i295b`, `o1b`, `o1c`). May run beside `f1b` (`cli/improve.py`, `improve/child.py`) and a package run. Expected lane: standard (5 criteria; two specs at their budgets).

Order: slot 2, after `m3`.
