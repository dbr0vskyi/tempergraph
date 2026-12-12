A loop report's remedy line is derived from its facts by a named rule or says it is not determined, one pause files one report, and a cause analysis is written back to the open issue (issue: #476; related #389, #390, #471, #195, #368, #210; owner direction D46, 2026-12-05)

Ready once `l3-report-conditions-and-frequency` has merged (the facts the rules read; shared files). Slot 2, fourth of five (`l1` to `l5`, #473 to #477), after #471's place in the line. ENGINE (generic), `plugins/tempergraph`: every criterion is stated for any workflow and proven with an engine fixture workflow that names no workflow. Owner direction of 2026-12-05 (D46, `HANDOVER.md`): reports must give enough to fix, without exposing sensitive details. Cost class: large (four behaviours over the report builder, the cause table and the filing pass); if triage finds it too large at the plan gate, the operator splits it there into criteria 1, 2 and 5 and criteria 3, 4 (`l4a`, `l4b`), as the cost rule says.

Note of 2026-12-12 (start of the run): `l3` has merged (trunk `d9b4fee09`, engine 0.12.0 unreleased), so the order condition holds. The publishing rules this request builds on and does not change: every published value is a field of a declared type that passes the publish boundary and its closed sets; no free text of a run, of a model or of a person leaves the machine; a path, a criterion's declared text and anything else of the user's project is shown only in a report filed to the run's own repository and reads `withheld` elsewhere; a digest is shown only for a text of 40 characters or more; a declared text is written on one line with no markup characters; a setting of kind text, list or path is named by key only. So a remedy line is one of a closed set of named rules and their fixed wording, never a sentence a model wrote; and "a cause analysis written back to the open issue" holds only fields of declared types: if the request's wording of that criterion can only be met by publishing a model's or a person's text, stop and ask the owner, naming the accepted record `loop-reports-go-upstream-by-default-in-a-published-form-behind-a-gate` and its constraint. Each new field gets a canary test for a report to another repository, and its key is added to the canary fixtures. Facts under "Measured" date from 2026-12-05 and are measured again at discovery on the base. The change adds one note to `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.12.0.json` with a human `line` of at most 25 words, a `group` and a `kind` the version check accepts; its id is assigned at merge. A change to an existing assertion is listed in the report with its reason; a test about what a report shows is never weakened to pass. Run the test files of the loop's reports that exist on the base (`tests/test_loop_failure_facts.py`, `tests/test_loop_report_ids.py`, `tests/test_loop_report_closed_sets.py`, `tests/test_report_canary.py`) before the report: two earlier runs of this series passed their gates with one of them failing.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Name the record or spec behaviour that owns the constraint, and say whether its stated reason applies.

Known to bear on it, read before the plan:

- The table of fields and its types (`l1`), the facts of `l2` and `l3`: the rules read those fields and nothing else. A rule's basis is a list of field names.
- `loop-issues.spec.md` (ISS-B2: the section "Suggested remedy" prints the cause's `remedy`; ISS-B16 to ISS-B18) and `improve/causes.py` (the canned sentence per cause name, one per row of the cause table). The sentences become the rules' text only where a rule's condition holds; a sentence tied to a cause name alone is removed.
- `f2b-gate-judge-and-criteria` (queued): a judge may only withhold; it does not choose a remedy. `f2a` (queued): a cause sentence may be published only behind a deny-scan; a rule's line is engine text and needs none.
- `self-improvement.spec.md` (SIL-B2: one issue per cause by fingerprint), `loop-issue-cap.spec.md` and the open requests #389 (one finding per failed check id, no request file) and #390 (the possibly-related search): criterion 3 states the split of #389 as its last case; when #389 gets a request file the two are read together so the split is built once.
- The cause analysis (`improve/analysis.py`; records under the state root's `improve/analyses/`): state (`recorded`, refused), class, place, confidence, spend, and the text of its cause sentence and candidate changes. Request `m6` (landed) lets the proposer read these records. The text is not a type and is not written back.
- The record `the-engine-names-no-workflow`: a package may add a rule by declaration; the engine names none.

## Measured

Over the 31 loop-filed issues (#114 to #472), engine 0.11.0, trunk `113c7a51`:

| Fact | Count |
|---|---|
| Bodies that end with the one sentence of the cause name (`improve/causes.py`) | 31 of 31 |
| Of them, wrong or half wrong on the records read | 9: #382 (a size cut), #384 (three groups), #435, #451, #453, #454, #456, #414, #458; undecided 19; fitting 3 |
| Pauses filed as several issues | 13 issues: #451 to #454 (one pause), #432 to #435 (one pause), #406, #408, #409 (one exit); #383 holds two unrelated checks under one name, #414 two situations |
| Cause analyses recorded | 3 of 244 clusters; two of them for the clusters of #384 and #382, which reached their issues only as hand-written comments |

Case #453 (thread `f9`): two different blocking findings, the loop budget (limit 1, used 1) spent; the remedy "tighten the gate criterion" points at the wrong side. Case #435 (thread `g1`): the retries were spent by check failures (`check_fail`) of one id and the judge blocked another; the remedy points at the criterion. Case #414 (thread `i325`): a command ended at 1,800 s after a last finished run of 1,262 s; the remedy points at the criterion.

## Acceptance criteria

1. A report's remedy line states a rule id and the ids of the facts it rests on, or `not determined from the recorded facts`; no remedy sentence depends on the cause code alone, and a cause code no rule mentions gets the second form.
2. Fixtures: a spent loop budget with two different blocking findings (the #453 shape) gives a remedy that names the budget rule and not the criterion; retries spent by a check of one id and a judge block of another (the #435 shape) names the retry accounting; a command ended at its limit that had finished well inside it before (the #414 shape) names the environment. Each fixture gives a different rule id.
3. One pause files one report: a judgement with three blocked criteria gives one issue; a pause whose retries were spent by check failures and which ended in a judge block gives one report with a row per cause; a check failure with two unrelated failed check ids gives one finding per id.
4. When a cause analysis exists for the cause, its typed result (class, place, confidence and, where the record holds them, the shares of its sub-causes) is written to the open issue once per analysis as an update whose fields are typed by the contract of `l1`; with no analysis, or a refused one, nothing is written; a second filing pass writes nothing more.
5. No text of the analysis (its cause sentence, its candidate changes) and no canary reaches a body, comment, title or label; a rule's line holds engine text and ids only.

The specs state the behaviour within their byte budgets (`loop-issues.spec.md` has little room: a new spec for the rules), each new test carries the id of the criterion it proves, the fingerprint and the hidden cause lines are unchanged so de-duplication behaves as before, nothing in the engine names a workflow, and the engine test files named below, `ruff check src tests` and `mypy` pass.

Generated files: stamps, `authoring.json`, the diagram and the outcome revision are renewed by the regeneration step or by the operator at merge; version numbers and change-note ids are assigned at merge. No criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_filing.py tests/test_loop_issues.py tests/test_loop_issue_context.py tests/test_friction_causes.py tests/test_cause_analysis.py tests/test_loop_filing_state.py tests/test_loop_summary.py tests/test_source_rules.py` with each test file the run creates, `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`.

## Proposed design (not binding)

Checked: `improve/causes.py`, `improve/filing.py`, `improve/child.py`, `improve/analysis.py`, `improve/repeat.py`, `loop-issues.spec.md`, `self-improvement.spec.md`. Discovery may choose otherwise and says why.

- A small table of rules in the engine: id, a condition over typed fields and the side it points to (budget accounting, criterion, environment, an earlier unit, the judge). Examples of conditions: retries spent by a check id other than the blocker's; two blockers on one criterion with different digests and a changed head; a command's elapsed seconds within 1 % of its limit and a last finished run at 70 % of it; `defect_in` naming another unit; more than half the criteria changing from not applicable to unmet in one answer. A package may add a rule by declaration and cannot remove or weaken one.
- The grouping key is (thread, segment end, pause reason); the fingerprint stays per cause and the body is per pause.
- The write-back is a step of the filing pass that reads the analysis record; it is no model call.
- An accepted record is never rewritten: pointer or superseding record only, or ask the owner.

## Out of scope

The typed table (`l1`); the digests, the requirement's wording and the deltas (`l2`); the settings and rates (`l3`); a fuller local report (`l5`); the cause analysis itself (`improve analyse`, #468); the trip budget that counts trips and not progress (#471, `run/gate.py`); a judge that withholds reports (`f2b`); the scan of a cause sentence (`f2a`); the possibly-related search (#390).

Likely files: `improve/causes.py`, `improve/filing.py`, `improve/child.py`, `improve/analysis.py`, `improve/repeat.py`, a new `improve/remedy_rules.py`, `improve/report_fields.py` (from `l1`), `improve/loop_summary.py`, `loop-issues.spec.md`, a new spec, tests, the version files and one change note.

Must not run beside: `l1`, `l2`, `l3`, `l5`; a request that edits `improve/filing.py`, `improve/child.py`, `improve/causes.py` or `improve/loop_summary.py` (`f1a`, `f2a`, `f2b`, `f5`, `f4b`, `i210b`, `i-filing-baserate`, `i-filing-cap`, `i196c`, `i301b`, `i255b`, `i228a`, #466), `improve/proposals.py` or `improve/analysis.py` (`q1`, `p1`, `i283`, `i282`, #468), `improve/repeat.py` (#415, #389); a request that adds an engine spec or decision record (`d1`, `a3`, `i283`, `i280`, `g2`, `p1`, `j1a` if it writes a record). May run beside a package-only run and `m7`. Expected lane: standard; cost class: large (decision point 80 USD).

After it lands: the issues #453, #435, #414 and #382 are rebuilt as bodies from their threads and the rule id each gets is stated on #476; the next 10 reports are graded for whether the remedy line points at the side the maintainer then fixed (`f4b`'s grades, or by hand on the issues until it exists).

Order: slot 2, after #471 and `l3`; before #438 and #439.
