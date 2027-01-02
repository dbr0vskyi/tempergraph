# Triage: aq1

## Task

`batch-queue/tasks/aq1-an-antigravity-session-that-ends-on-the-tools-quota-error-is-a-usage-limit-pause.md` (issue #765): an `agy` session that ends on the tool's real quota error is read as `usage_limit` false and `unknown`, so the gate spends retries; it should be a usage-limit pause with the tool's reset.

## Acceptance criteria

1. An antigravity session that ends with the tool's quota error, read from the structured error line (`status` `RESOURCE_EXHAUSTED` or `error_code` 429) with the wording of the result's `error` as a second sign, is given `usage_limit` true and the class `allowance_spent`, whether it ended at once or part-way through.
2. The reset the tool gives (`Resets in <h>h<m>m<s>s`) is carried as the usage limit's reset instant, counted from the session's end; a quota error without a readable reset keeps a null reset instant.
3. The run then pauses as on a usage limit on `claude`: no retry of the item is spent, no decision is needed to continue, and the pause names the reset.
4. An `AGY_ERROR` line of another status or code keeps the class it has today; a stderr first line read for other wordings is matched whatever the case of its `error:` prefix.
5. AGO-B18 and the fixtures' table state the observed wording and fields with the tool version they were seen on (1.6.7), in place of the assumed wording.
6. Tests, model-free, on recorded fixtures built from the lines above (ids replaced), each failing at the base: an at-once quota end; a part-way quota end; a quota end without a readable reset; an unrelated `AGY_ERROR`; the pause of criterion 3 with no retry spent.
7. Every changed behaviour has a spec behaviour with an acceptance criterion a test can decide; ids are numbered on with each spec's own prefix; each spec stays within 30,720 bytes and 400 lines.

## Intent

- Goal: a run on Antigravity that reaches its quota waits for the reset, as a run on `claude` does, and does not spend its retries.
- In scope: reading the quota error from the stderr `AGY_ERROR` line and the result's `error` wording; the reset instant; the class and marks; the specs and fixture table that state the wording; the changelog note.
- Out of scope: live probes of `agy` (#87); other wordings marked assumed (sign-in, timeout, stop); what the operator does after the reset; quota use across runs; a change to the pause code itself unless the tests show it is needed.
- Assumptions:
  - A1: the existing usage-limit pause (HUM-B14, BUD-B17) already pauses with no retry spent and prints the reset once the outcome carries `usage_limit` true and a reset instant, so no pause code changes. If wrong: the pause code changes and the plan says so (`ob1` and `op2` touch nearby code).
  - A2: a part-way quota end has the same result shape (status ERROR, exit 1, finished reason `error`) as an at-once end. If wrong: another shape rule is written.
  - A3: the reset instant is the session's end time plus the parsed duration. If wrong: the instant is off by the session's length.

## Existing documents

- `plugins/tempergraph/docs/specs/executor-antigravity-outcome.spec.md`: the outcome of a session. AGO-B18 states the assumed `quota exceeded` wording with a null reset; AGO-B5 says the error line decides no mark; AGO-B19 marks the class assumed; AGO-AC13, AGO-AC14 and AGO-AC15 prove them.
- `plugins/tempergraph/docs/specs/session-contract.spec.md`: SSN-B11 already states `usage_limit` and `usage_limit_resets_at` with and without a reset.
- `plugins/tempergraph/docs/specs/budgets-and-failures.spec.md`: BUD-B17 spends no counter on a usage limit.
- `plugins/tempergraph/docs/specs/gate-and-human.spec.md`: HUM-B14 pauses for a usage limit with the reset in the payload and no `--decision`.
- `plugins/tempergraph/docs/specs/durability-and-resume.spec.md`: DUR-B13 puts the reset on the status row.
- `plugins/tempergraph/docs/specs/executor-antigravity.spec.md`: EAG-B35 (table of shapes observed or assumed) and EAG-B36 (fixtures hold no machine text).
- `plugins/tempergraph/docs/specs/engine-workflow-boundary.spec.md`: marked architectural.
- A search of the plugin for `AGY_ERROR`, `RESOURCE_EXHAUSTED` and `Resets in` found nothing.

## Architectural behaviours

- EWB-B6: meets. The need is a general engine capability, proven with an engine fixture that names no workflow.

## Uncertainties

- U1 existing behaviour: does a part-way quota end (non-empty response, non-zero usage) have the same result shape and exit code as an at-once end? Shapes whether AGO-B18 gets a second rule. Route: code
- U2 failures: when the stderr `AGY_ERROR` line and the result's `error` disagree (one says quota, the other not), or the stderr line is missing, which wins? Shapes the rule of criterion 1. Route: code
- U3 terms: what is "the session's end" the reset is counted from, and which clock does the executor have? Detail of the reset instant. Route: plan
- U4 existing behaviour: does the pause print or record the reset from the outcome today, or does a pause path need a change for criterion 3? Shapes whether pause code changes. Route: code

## Gaps

- G1 spec update: AGO-B18 names only the assumed `quota exceeded` wording with a null reset, and AGO-B19 marks `allowance_spent` assumed; the observed wording, fields and version 1.6.7 are not stated. Owner spec `executor-antigravity-outcome.spec.md`. Searched the specs for `Individual quota`, `RESOURCE_EXHAUSTED`: nothing. Findable
- G2 spec gap: reading the structured `AGY_ERROR` line of stderr (status, code) as a fact of the outcome, and matching the first error line whatever the case of its `error:` prefix. Owner spec `executor-antigravity-outcome.spec.md`. Searched `docs/specs/` and the engine source for `AGY_ERROR`: nothing. Findable
- G3 spec update: AGO-B5 says two sessions differing only in the first error line give the same `usage_limit`, which criterion 1 contradicts for the structured error line. Owner spec `executor-antigravity-outcome.spec.md`; the criterion outranks the spec. Findable
- G4 spec gap: parsing the reset `Resets in <h>h<m>m<s>s` into a reset instant counted from the session's end. Owner spec `executor-antigravity-outcome.spec.md` (SSN-B11 states only that the instant is carried). Searched for `Resets in` and `resets_at` parsing in the specs: nothing. Findable
- G5 spec update: the table of shapes and fixtures (EAG-B35) must mark the quota row observed with version 1.6.7; AGO-AC13 and AGO-AC15 say it is assumed. Owner spec `executor-antigravity.spec.md` with `executor-antigravity-outcome.spec.md`. Findable

## Owner decisions

None

## Route

- Deliver: code
- Route: discovery
