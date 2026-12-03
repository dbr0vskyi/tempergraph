A loop report names what failed: the failed check finding ids, the error class, the criterion statuses, the item and the record that shows the failure (issue: #210, slice 2)

Ready: `f-rule-filing-rule` has merged (#372, change note `E0.10.0-6`). Engine only (`plugins/tempergraph`); the engine names no workflow. Slice 1 (`i210.md`) is not built and is not needed for this. Owner decisions of 2026-12-03 (hand-over, "Decided 2026-12-03"): D3, a report may publish both the ids and numbers with the failed ids and a cause sentence; this request adds the ids and numbers, and the sentence waits for the scan of `f2a-publish-check`. D4: filing is enabled since 2026-12-03, so what this request adds reaches live issues at once.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner.

## Already on the trunk (landed with `f-rule-filing-rule`, 2026-12-03)

- A finding carries `failed`, ids only and at most 20 (FFD-B20, FFD-AC21): `check_fail:<unit>` the ids of the unit's failing check records, `retries_spent` those of its last failed check and the blockers of its last judgement, and `upstream_confirmed`, `retry_passed_unchanged`, `retry_same_failure` and `resume_no_progress` the ids of their decisions' answered facts. `answer_overrode` keeps `criteria`. The record path writes the field (`record.ANSWER_FIELDS`); `tests/test_filing_rule_from_runs.py` proves it from fixture runs.
- The filing rule reads the field (FFD-B17). This request does not change which findings file, except through criterion 1's error class.
- Not done there, and the subject of this request: no body, comment or excerpt shows `failed`; a finding made before 2026-12-03 has no `failed` (its run's check records hold the ids); an `engine_error` finding names no error class and is therefore recorded `no_failing_thing`; an id that is not id-shaped is squeezed to its word characters (`causes._id`), not left out.

## Measured

On the trunk at `d65ac429` (2026-12-02), over 133 would-be bodies rebuilt from one machine's records (research note of the set, F3 to F5):

| Fact | Where it is dropped |
|---|---|
| A `check` record holds `failed`, a list of ids, and the finding now carries them; `failed` is not a shown key, so the body and the excerpt still lack them. 16 distinct failed ids over the six `check_fail` causes | `improve/issue_context.py:22-25` |
| An engine error's record holds the error class; the body says the cause and the unit only | `issue_context.py:22-25` |
| A judgement's `statuses` is a list of maps, which the safe filter drops; only `blockers` shows | `issue_context.py:37-39` |
| `item` of a mapped unit is not a shown key | `issue_context.py:22-25` |
| The excerpt is the last 40 matching lines of the segment; in one body 141 earlier records were left out and no line showed the blocker | `issue_context.py:98-99` |
| Digest causes return unit, cause and count; the session key and the read, total and overlap figures stay in the digest | `improve/digest.py:461-472` |

Every value above is an id, an enum or a number and passes the safe-string pattern.

## Acceptance criteria

1. A report of a finding that holds failed ids (FFD-B20) names them in its body, and so does a "seen again" comment; a report of an engine error names the error class, the finding itself carries it, and the filing rule counts it as a named failing thing (FFD-B17); the lines of a mapped unit name their item. A fixture run for each proves the value in the report.
2. A report of a judge block states each criterion id of the judgement with its status, not the blockers alone.
3. The run-log excerpt of a report holds the records the finding was derived from, and says how many records it left out; a finding derived from a session digest names the session and the figures the cause was computed from. A fixture with more records than the excerpt's limit proves the failing record is shown.
4. Every added value is an id, an enum or a number: the canary test for free text (ISS-B10) covers each new field; a "seen again" comment carries the same facts; a fact the records do not hold is shown as not recorded; a check's evidence text is never shown.
5. The specs state the behaviour within their byte budgets (`loop-issues.spec.md` has little room), each new test carries the id of the criterion it proves, and the engine suite, `ruff check src tests` and `mypy` pass.

Generated files: stamps, `authoring.json`, the diagram and the outcome revision are renewed by the regeneration step or by the operator at merge; version numbers and change-note ids are assigned at merge. No criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_loop_issue_context.py tests/test_loop_issues.py tests/test_filing.py tests/test_friction_causes.py tests/test_friction_no_finding_text.py tests/test_source_rules.py` with each test file the run creates, `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`.

## Proposed design (not binding)

Checked: `loop-issues.spec.md` (ISS-B2, ISS-B8, ISS-B10, ISS-B14, ISS-B15), `friction-causes.spec.md`, `security.spec.md` (SEC-B9), `stop-document.spec.md` (the failed ids it already reads), `engine-workflow-boundary.spec.md` (EWB-B2); decision record `the-engine-names-no-workflow` (accepted). Discovery may choose otherwise and says why.

- Add `failed`, `error`, `item` to the shown keys; show the finding's own `failed` in the body; render `statuses` as id and status pairs; choose the excerpt around the finding's own records before the tail; keep the cause key `check_fail:<unit>` and its fingerprint as they are, so open issues still match.
- Decision (ii) on the issue of the publish gate is answered (D3, "both"): the failed ids and numbers are published, and a cause sentence may be published behind the deny-scan of `f2a`. No sentence is added here, because that scan does not exist yet.
- No accepted decision record is moved by this. An accepted record is never rewritten: pointer or superseding record only, or ask the owner.

## Out of scope

The environment and failure blocks with new recorded values (`i210b-report-fields.md`); the metrics block and the redaction level (`i210.md`); the filing rule (`f-rule-filing-rule.md`); the check (`f2a-publish-check.md`).

Likely files: `improve/issue_context.py`, `improve/digest.py`, `improve/filing.py` (`body`), `improve/causes.py` (the error class only), `loop-issues.spec.md` or the spec `f1a` added, tests, the version files and one change note.

Must not run beside: any request that edits `improve/issue_context.py`, `improve/causes.py` or `improve/filing.py` (`f4a`, `i196c-0`, `i196c`, `f1a`, `f8`, `f-rule`, `f2a`, `f5`, `i210`, `i210b`, `i255b`, `i-filing-baserate`). May run beside a package-only run (`i134`, `i307b`) and `f-lens-end-commit`. Expected lane: standard; quick if discovery finds the sizes fit.

Order: after `f8-no-mention-and-marker` (shared files `improve/filing.py`, `improve/issue_context.py`); before `f2a-publish-check`.
