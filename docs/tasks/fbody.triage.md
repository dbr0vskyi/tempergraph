# Triage: fbody

## Task

`batch-queue/tasks/f-body-dropped-facts.md` (issue #210, slice 2): the body, the "seen again" comment and the run-log excerpt of a loop report drop facts that the finding or the run's records already hold (failed ids, the error class of an engine error, the statuses of a judgement, the item of a mapped unit, the records the finding came from, the figures of a session digest). Engine only (`plugins/tempergraph`).

## Acceptance criteria

1. A report of a finding that holds failed ids (FFD-B20) names them in its body, and so does a "seen again" comment; a report of an engine error names the error class, the finding itself carries it, and the filing rule counts it as a named failing thing (FFD-B17); the lines of a mapped unit name their item. A fixture run for each proves the value in the report.
2. A report of a judge block states each criterion id of the judgement with its status, not the blockers alone.
3. The run-log excerpt of a report holds the records the finding was derived from, and says how many records it left out; a finding derived from a session digest names the session and the figures the cause was computed from. A fixture with more records than the excerpt's limit proves the failing record is shown.
4. Every added value is an id, an enum or a number: the canary test for free text (ISS-B10) covers each new field; a "seen again" comment carries the same facts; a fact the records do not hold is shown as not recorded; a check's evidence text is never shown.
5. The specs state the behaviour within their byte budgets (`loop-issues.spec.md` has little room), each new test carries the id of the criterion it proves, and the engine suite, `ruff check src tests` and `mypy` pass.

## Intent

- Goal: a person who reads a loop report can see what failed, without opening the run's records.
- In scope: showing `failed`, the error class, the item, and criterion id/status pairs in the issue body and the "seen again" comment; choosing the excerpt around the finding's own records and counting what it leaves out; naming the session and figures of a digest-derived finding; carrying the error class on an `engine_error` finding so the filing rule counts it as a failing thing; specs, tests.
- Out of scope: the environment and failure blocks with new recorded values (`i210b-report-fields.md`); the metrics block and the redaction level (`i210.md`); the filing rule beyond criterion 1's error class (`f-rule-filing-rule.md`); the publish check (`f2a-publish-check.md`); any model-written sentence in a report; showing a check's evidence text; a backfill of `failed` onto findings made before 2026-12-03; changing the cause key `check_fail:<unit>` or its fingerprint.
- Assumptions:
  - A1: the engine error class is an enum or id that passes the safe-string pattern. If wrong: a value is left out and shown as not recorded, and FFD-B17 would not count it.
  - A2: an `engine_error` finding that gets an error class keeps its cause key and fingerprint. If wrong: open issues stop matching and the fingerprint spec changes.
  - A3: a finding made before 2026-12-03 without `failed` shows "not recorded". If wrong: a backfill from check records is needed.
  - A4: "not recorded" is a fixed word, the same wherever a fact is missing. If wrong: the wording differs per field and the criteria name each.
  - A5: no accepted decision record or architectural spec is contradicted (the task's proposed design says none is; the capability list marks no spec `Kind: architecture`). If wrong: the run stops for the owner.

## Existing documents

- `plugins/tempergraph/docs/specs/loop-issues.spec.md`: body sections (ISS-B2), environment and run (ISS-B8, ISS-B11), run-log excerpt with no free text, last 40 lines (ISS-B10, ISS-AC10), segment (ISS-B14), what answered the pause (ISS-B15), what was answered (ISS-B19). States no `failed`, error class, item or statuses in the body and takes the last 40 lines only.
- `plugins/tempergraph/docs/specs/friction-filing-decisions.spec.md`: a finding holds the ids of what failed (FFD-B20), a finding files only when it names a failing thing (FFD-B17). The failing-thing list names no engine-error class.
- `plugins/tempergraph/docs/specs/friction-causes.spec.md`: the causes of findings; it states no error class for an engine error.
- `plugins/tempergraph/docs/specs/loop-issue-text.spec.md`: first line, no `@`, a cause detail that is not an id is not shown (LIT-B1 to LIT-B3).
- `plugins/tempergraph/docs/specs/check-contract-and-command-runs.spec.md`: the check record names the criteria that failed (CHK-B26).
- `plugins/tempergraph/engine/src/tempergraph/improve/issue_context.py`: `LOG_KEYS` has no `failed`, `error` or `item`; `statuses` maps are dropped by `_safe`; the excerpt is the last `LOG_LINES` (40) matching lines.

## Uncertainties

- U1 data: what exactly is "the records the finding was derived from" for each cause (the check records, the judgement, the decisions)? Shapes which records the excerpt must always show and so the behaviour of ISS-B10. Route: code
- U2 names: where does the error class of an `engine_error` finding live (a field of the finding, or a detail of the cause) and does the cause key stay? Shapes FRC and FFD-B17 and whether open issues still match. Route: code
- U3 data: which figures of a session digest are "the figures the cause was computed from" (the task's table names read, total and overlap, and the session key)? Shapes the new behaviour for digest findings. Route: code
- U4 failures: what is shown when a fact is missing ("shown as not recorded"): one fixed word or a per-field form, in the body and in the comment? Shapes the wording of the behaviours. Route: docs
- U5 limits: how do the shown ids stay bounded (at most 20 failed ids exist; what of statuses, which hold one pair per criterion) in the body and in a comment with a size limit? Shapes ISS-B10 and the comment's size. Route: code
- U6 existing behaviour: ISS-B10 and ISS-AC10 say "the last 40 lines" and a unit's own records only; criterion 3 changes the choice of lines. Which of the existing scenarios (55 records, last 40, 16 left out) remain true? Shapes a rewrite of ISS-B10. Route: docs
- U7 limits: the specs have byte budgets and `loop-issues.spec.md` has little room; does the new behaviour go there or in a new capability spec? Shapes where behaviours are written. Route: docs
- U8 terms: "the item" of a mapped unit: which field names it and in what form does a line show it? Detail of the line. Route: plan

## Gaps

- G1 spec update: which facts a loop report's body and "seen again" comment show for a finding (failed ids, error class, item, criterion id and status pairs, the statuses of a judge block, a fixed word for a fact not recorded). Owner: `loop-issues.spec.md` (ISS-B2, ISS-B10, ISS-B11); it states none of them. Searched `plugins/tempergraph/docs/specs/` for "failed", "statuses", "item", "error class": only FFD-B20 (finding side) and ISS-B19 (answered causes). Findable
- G2 spec update: the excerpt of the run-log holds the records the finding was derived from and says how many it left out (instead of the last 40 matching lines). Owner: `loop-issues.spec.md` (ISS-B10, ISS-AC10), which states "the last 40". Findable
- G3 existing behaviour: a finding derived from a session digest names the session and the figures of its cause. `improve/digest.py` returns unit, cause and count only; searched the specs for "digest", "overlap", "session key": no behaviour states what a digest finding carries. Owner: `friction-causes.spec.md`. Findable
- G4 spec update: an engine error finding carries its error class and the filing rule counts it as a named failing thing. Owner: `friction-filing-decisions.spec.md` (FFD-B17, FFD-B20) and `friction-causes.spec.md`; FFD-B17 lists the failing things and none is an error class. Findable

## Owner decisions

None

## Route

- Deliver: code
- Route: discovery
