One decision record states the owner's decisions of 2026-12-02 and 2026-12-03 on loop reporting and replaces the records that say otherwise (issue: #399)

Ready (2026-12-04). Owner answer of 2026-12-04 to Q5 ("When the paperwork for three decisions of 2026-12-03 is done"): "do now". The paperwork is done at once, as one decision record, before the requests that build the behaviour. Engine documents only (`plugins/tempergraph/docs`); no source file changes; the engine names no workflow. First in slot 1.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner.

## Open point (for the owner; the run does not choose)

Asked as Q26 in `OWNER-QUESTIONS.md`. Until the owner answers, (a) is in force.

The decision rule (`plugins/temperspec-tgraph/rules/decision.rule.md`) knows only whole replacement of a record (kept so by the owner's answer to Q12) and asks for one decision per record. This record replaces three, and of each only a part is changed by the owner's decision:

| Record | What the owner's decision changes in it | What stands of it |
|---|---|---|
| `one-loop-issue-per-cause-read-from-the-label-list` | Decision, third bullet: "Any other value, and any value with a space or a slash in it, is left out" (a cause sentence is now allowed behind the scan) | the cause key, the read from the label list, the body built from the run log |
| `improvement-data-is-a-requirement-on-the-run-store` | Decision: "Every record that may leave a machine is metadata only, keyed by a pseudonymous machine id, a repository digest and a keyed request digest" (a report keeps the thread id and may hold a sentence) | no store of the loop's own; requirements on the shared run store |
| `own-observability-first-export-deferred` | Assumptions: "only metadata rows cross machines, through the owner's own shared folder" (reports go upstream by default) | own observability first; the telemetry exporter deferred |

- (a) Recommended, and how the draft below is written: the one record replaces all three whole and restates in one sentence each what stands, as `d1` did for the host-turn record; the replaced records keep their options and reasons and gain a pointer line. Cost: the new record carries three restated rules beside its own decision, and a reader of the index sees three records "replaced" whose main decisions still hold.
- (b) The record replaces only `one-loop-issue-per-cause-read-from-the-label-list` (the one whose Decision the owner changed in so many words) and says in its Context that a loop report is neither a row of the run store nor a telemetry export, so the other two are not contradicted and are not touched. Cost: the two records keep sentences that read against the owner's decision, with no pointer.
- (c) Three records, one for each replaced record. Cost: three runs and the owner's decision split over three files; against "as ONE decision record".

If the rule's check or the discovery judge reads (a) as against "one decision per record", stop and ask the owner with these three options.

## Read on the trunk (2026-12-04, `origin/dbr0vskyi/trunk` at `0e69912e`)

Records (`plugins/tempergraph/docs/adr/`; each is on the base branch and no record says it replaces it, so each counts as accepted by the rule, whatever its status text):

- `one-loop-issue-per-cause-read-from-the-label-list` (no status table): "fill each issue and comment from the run log through an allow-list"; "Any other value, and any value with a space or a slash in it, is left out"; "The privacy rule stays: no request text in any issue or comment".
- `improvement-data-is-a-requirement-on-the-run-store` (status text `proposed`): "Every record that may leave a machine is metadata only, keyed by a pseudonymous machine id, a repository digest and a keyed request digest; evidence text never leaves."
- `own-observability-first-export-deferred` (status text `accepted`): Assumptions, "only metadata rows cross machines, through the owner's own shared folder".
- Read and found to stand, not replaced: `a-closed-loop-issue-mutes-its-fingerprint-or-links-a-regression`, `a-close-as-a-duplicate-mutes-a-loop-issues-cause`, `a-duplicate-close-binds-a-cause-to-the-issue-its-comment-names`, `review-observations-are-candidates-corroborated-before-they-file`, `a-review-category-kept-in-several-sessions-never-files-alone`, `the-loop-judges-the-findings-of-earlier-pauses-at-every-final-exit`, `a-pause-finding-is-handed-on-until-a-loop-has-dealt-with-it`, `a-thread-that-ends-without-a-final-exit-is-handed-to-the-loop`, `a-decision-by-the-caller-that-started-a-run-is-designed`, `audit-joins-existing-checks-and-files-nothing`, `cross-machine-stats-through-opt-in-sinks` (statistics sinks, not reports), `telemetry-export-as-otel-genai-without-content`, `first-release-is-simple-trusted-workflows-on-one-machine` ("filing is to the repositories the workflow and engine declare"), `loop-sessions-read-a-scrubbed-reading-folder-with-confined-read-tools`. No record states a consent step, a daily cap as a decision, the first line, or a shell hook for sanitising.

Behaviours (each id exists on the trunk; what it says today, and what the record does to it):

| Id | Spec | Says today | Under the record | Request that builds it |
|---|---|---|---|---|
| SIL-B18 | `self-improvement.spec.md` | engine and executor findings file to the engine's repository, workflow findings to the package's; friction files by attribution or count | stands (already upstream by default); gains the modes | `f1a` |
| FFD-B8 | `friction-filing-decisions.spec.md` | `resume_no_progress` files as an engine fault at 2 or more in a thread | stands, no change | none |
| ISS-B8 | `loop-issues.spec.md` | Environment section, with the operating system | the same fields whichever repository it is filed in | `f1a` |
| ISS-B11 | `loop-issues.spec.md` | Run section with thread, request digest, machine id | the same fields whichever repository it is filed in | `f1a` |
| SEC-B9 | `security.spec.md` | issue bodies hold only names, counts, hashes and words from fixed lists | one cause sentence is allowed behind the deny-scan | `f2a` |
| ISS-B10 | `loop-issues.spec.md` | the run-log excerpt holds no free text | the excerpt stands; the one free-text field of a report is the cause sentence | `f2a` |
| SIL-B11 | `self-improvement.spec.md` | `infra` and `host` causes are recorded only | filed when fixable, recorded when local | `m4` (the judge's part: `f2b`) |
| FFD-B11, FFD-B15 | `friction-filing-decisions.spec.md` | a `check_fail` marked `recovered` does not file by the count and is not counted by the pattern rule | one rule for check and judge repeats: polish is not filed, avoidable is | `m4` |
| FFD-B18 | `friction-filing-decisions.spec.md` | a `designed` finding files nothing | trips back and spent loop budgets are no longer `designed` as a kind | `m4` |
| FRC-B1, FRC-B19, FRC-B20 | `friction-causes.spec.md` | a trip back, the judge block before it and a spent loop budget are `designed` | filed by the avoidable rule | `m4` |
| ICAP-B1, ICAP-B2 | `loop-issue-cap.spec.md` | `loop_issue_cap` default 3, read at each final exit | no cap by default; a cap stays a setting | `f9` |
| LIT-B1 | `loop-issue-text.spec.md` | first line "Filed by tempergraph's improvement loop, sent with no confirmation." or "… sent after a confirmation." | "Written by tempergraph's improvement loop (unconfirmed)." or "… (confirmed)." | `f10` |

- The notice (shown at every upstream report, never blocking) and the listing are `f1b` (#367 slice 2), stopped at its review and being landed on the side branch `land/f1b`; when this run starts, read what the trunk then holds and cite it under "Current state".
- Spec sizes against the 30,720-byte budget: `self-improvement.spec.md` 30,687 (33 bytes free), `friction-filing-decisions.spec.md` 30,180, `loop-issues.spec.md` 29,769, `friction-causes.spec.md` 29,675, `loop-issue-cap.spec.md` 19,580, `security.spec.md` 12,754, `loop-issue-text.spec.md` 7,957. A mark for SIL-B11 has to fit in 33 bytes or the spec is compressed as the spec rule allows; if neither holds, stop and ask the owner.
- Index: `plugins/tempergraph/docs/adr/README.md` (one row per record: link, decision, status; the row of `d1`'s record names the record it replaces).
- Tests that read records or these specs (`plugins/tempergraph/engine/tests/`): `test_contract_tables.py` (suffix and slug of every file in `docs/adr`, at most 80 characters: the name below has 69), `test_decision_revisit.py` (the `Revisit when` forms), `test_spec_form.py`, `test_spec_budget.py`, `test_docs.py`, `test_interface_decision_record.py`.

## Acceptance criteria

1. The record `plugins/tempergraph/docs/adr/loop-reports-go-upstream-by-default-in-a-published-form-behind-a-gate.adr.md` exists in the form the decision rule asks for and states the owner's decisions of 2026-12-02 and 2026-12-03 as drafted below: on by default for every project and caller, with the modes on, review and off and agents allowed to report and confirm; no daily cap by default; the identifiers kept everywhere; ids and numbers with one cause sentence behind a deny-scan that fails closed; the gate in the loop's own flow; the notice at every upstream report that never blocks; what is filed; the first line; safety from the form, the gate and visibility, not from consent. The owner's wording in the draft is kept; a change to its sense is a question for the owner.
2. Each record the new record replaces carries one pointer line to it directly under its title, and every other byte of each is as on the base branch. No other decision record changes.
3. No spec silently contradicts the record. Each behaviour in the table above either says the same thing as the record, or a reader of its spec finds at the behaviour, or in the spec's "Not built yet" line, that it changes with the named queued request (`f1a`, `f2a`, `f2b`, `f9`, `f10`, `m4`). Every spec stays within its byte budget, and no acceptance criterion of a spec claims a test that does not exist.
4. The index `plugins/tempergraph/docs/adr/README.md` lists the record with its decision, its status and the records it replaces.
5. The tests that read decision records and specs pass with their assertions unchanged, and the engine suite, `ruff check src tests` and `mypy` pass.

Generated files: stamps, `authoring.json`, the diagram and the outcome revision are renewed by the regeneration step or by the operator at merge; version numbers and change-note ids are assigned at merge. No criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_contract_tables.py tests/test_decision_revisit.py tests/test_spec_form.py tests/test_spec_budget.py tests/test_docs.py tests/test_interface_decision_record.py` (the full suite runs at the code gate), `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`; and for criterion 2, from the repository root, for each of the three replaced records, `git diff --numstat <base> -- plugins/tempergraph/docs/adr/<record>.adr.md` shows lines added and none removed, all directly under the title.

## Proposed design (not binding)

Checked: the records and behaviours under "Read on the trunk"; `plugins/temperspec-tgraph/rules/decision.rule.md` and `spec.rule.md`; `lifecycle-hooks.spec.md` (HOK-B2, HOK-B5: not changed, the gate is not a hook); `loop-filing-state.spec.md` (LFS-B1 to LFS-B7); `improvement-data.spec.md`; the hand-over's decision tables (rows D2, D3, D4, D5, D9, D10, D11, D13 of 2026-12-03 and the row "Loop reporting" of 2026-12-02); requests `f1a`, `f1b`, `f2a`, `f2b`, `f9`, `f10`, `m4`; issues #367 to #372, #396, #398. Discovery may choose otherwise and says why.

- The record is the draft below, as a new file. "Current state" is brought to what the base branch holds when the run starts (the notice of `f1b`, if landed).
- Pointer line for each replaced record, after the precedent of `a-relayed-decision-counts-as-a-persons-only-with-host-turn-evidence.adr.md` (one line under the title, the table and body untouched), proposed: "Replaced by [`loop-reports-go-upstream-by-default-in-a-published-form-behind-a-gate`](loop-reports-go-upstream-by-default-in-a-published-form-behind-a-gate.adr.md), which restates this record's rule on <what stands> unchanged and changes <what changes>. This record stays as it was accepted and holds the reasons."
- Spec marks, smallest change: where a spec has a "Not built yet" line, one clause there names the ids and the request ("SIL-B11: changes with request `m4`"); a behaviour's own text is not rewritten by this request, since the requests that build the behaviour rewrite it with its tests. FFD-B8 and SIL-B18 need no mark.
- Not in this request: any source file; any behaviour's new text; the notice's behaviours (`f1b`); the request digest (not decided by D2, unchanged).
- An accepted record is never rewritten: pointer or superseding record only, or ask the owner.

## Out of scope

- Building any point of the decision (`f1a`, `f1b`, `f2a`, `f2b`, `f5`, `f9`, `f10`, `m4`).
- Any change to `decision.rule.md` (owner, Q12: whole replacement only) or to a spec's byte budget.
- Bringing a replaced record to the ten-section form (#233: accepted records are not edited).

Likely files: `plugins/tempergraph/docs/adr/loop-reports-go-upstream-by-default-in-a-published-form-behind-a-gate.adr.md` (new); one line in each of the three replaced records; `plugins/tempergraph/docs/adr/README.md` (one row); a clause in `security.spec.md`, `loop-issues.spec.md`, `self-improvement.spec.md`, `friction-filing-decisions.spec.md`, `friction-causes.spec.md`, `loop-issue-cap.spec.md`, `loop-issue-text.spec.md`; perhaps one test; the version files and one change note. No file under `engine/src/`.

Must not run beside: any request that adds an engine decision record or edits `docs/adr/README.md`; a request that edits one of the seven specs above (`f1a`, `f2a`, `f2b`, `f5`, `f9`, `f10`, `m4`, `i301a`, `i210b`, `i255b`); the landing of `f1b` (land it first or after). May run beside `m3` (`improve/proposals.py`, `improvement-proposals.spec.md`), a package-only run (`i325`, `i307b`) and `rel1`. Expected lane: standard (a quick run takes no added or changed decision record; seven spec files).

Order: first in slot 1, before `f1a`.

## Draft of the record (owner's wording to be kept)

File: `plugins/tempergraph/docs/adr/loop-reports-go-upstream-by-default-in-a-published-form-behind-a-gate.adr.md` (9,847 bytes; the rule's lead is at 10,240). Index row: status `proposed` until the merge; the rule counts it as accepted from then. The hand-over's rows it states: "Loop reporting" (2026-12-02), D2 ("keep everywhere"), D3 ("both"), D4 (enabled now), D5 ("notice every time, non blocking always"), D9 and D10 (what is filed), D11 ("do not set cap."), D13 ("shorter line").

Everything from the next line to the end of this file is the record.

# Loop reports go upstream by default, in a published form behind a gate

## Context

The improvement loop files what it finds as issues. The written rules treated a report as something to hold back: ids and numbers only, digests for whatever leaves a machine, only metadata rows across machines. The owner decided otherwise on 2026-12-02: "without findings for engine it will not progress/be improved, it should be enabled by default; with option to disable or enable with confirmation/review. let agents to report, especially if it is orchestrator on top of tempergraph [...] we need to do it right, not to force users disable it or being afraid of it." On 2026-12-03 he added, in his words: the identifiers stay ("keep everywhere"); a report may carry "both", ids and a cause sentence; "do not set cap."; "notice every time, non blocking always"; a repeat is filed "if retry was caused by something we could fix to avoid next time" and not when it "forced step to polish the work"; a cause of the machine is filed when "potentially fixable" and left out when "completely locally"; the first line is the "shorter line".

This record replaces three records whole, as the decision rule reads a replacement: [`one-loop-issue-per-cause-read-from-the-label-list`](one-loop-issue-per-cause-read-from-the-label-list.adr.md), [`improvement-data-is-a-requirement-on-the-run-store`](improvement-data-is-a-requirement-on-the-run-store.adr.md) and [`own-observability-first-export-deferred`](own-observability-first-export-deferred.adr.md). What stands of each is restated under Decision; their options and reasons stay in them.

## Current state

- With nothing set, engine- and executor-side findings are filed to the engine's repository and workflow-side findings to the package's declared one ([SIL-B18](../specs/self-improvement.spec.md)).
- A body holds the thread and the machine id ([ISS-B11](../specs/loop-issues.spec.md)) and the operating system (ISS-B8); its run-log excerpt holds no free text (ISS-B10); an issue body holds only names, counts, hashes and words from fixed lists ([SEC-B9](../specs/security.spec.md)).
- `infra` and `host` causes are recorded and not filed (SIL-B11). A trip back, the judge block before it and a spent loop budget are `designed` and never filed ([FRC-B1, FRC-B19, FRC-B20](../specs/friction-causes.spec.md); [FFD-B18](../specs/friction-filing-decisions.spec.md)); a check failure its retry repaired does not file by the count (FFD-B11, FFD-B15).
- New issues are capped at 3 a day by default ([ICAP-B1, ICAP-B2](../specs/loop-issue-cap.spec.md)).
- Every text of the loop names its writer on its first line ([LIT-B1](../specs/loop-issue-text.spec.md)).
- No setting chooses between sending, reviewing and not sending a report, and nothing checks a report before it is sent ([issue 367](https://github.com/dbr0vskyi/tempergraph/issues/367), [issue 368](https://github.com/dbr0vskyi/tempergraph/issues/368)).

## Forces

- C1 (constraint): Reports about the engine or an executor go upstream by default from any project and for every caller, agents included. Source: the owner, 2026-12-02
- C2 (constraint): No report holds a repository name, a path, request text or model output of the user's project. Source: SEC-B9; the owner, 2026-12-02
- C3 (constraint): The body of an accepted record is not edited. Source: `plugins/temperspec-tgraph/rules/decision.rule.md`
- F1: A report holds enough to fix the fault without asking the reporter.
- F2: A user is not afraid of the feature and does not turn it off.
- F3: The tracker is not filled with reports nobody can act on.
- F4: No step is asked of the user for each report.
- F5: The safety of a report does not depend on the host, the shell or the executor.

## Options considered

### A. Off until a person consents

How it works: no report leaves a machine before a person agrees, once or for each report.
Against: breaks C1.

### B. On by default, ids and numbers only, capped

How it works: the earlier rules with the default turned on: no free text, digests in place of identifiers outside the run's repository, 3 new issues a day.
For: F2, F4. Against: F1, the first live reports were graded weak or vague for lack of the cause and the item; F3 is met by hiding faults behind a cap.

### C. On by default, a published form behind a gate, every report visible (chosen)

How it works: a fixed form with identifiers and one scanned cause sentence, a model-free gate in the loop's own flow that fails closed, a filing rule on the kind of cause, and a notice and a listing in place of consent.
For: F1, F3, F4, F5. Against: F2 rests on the scan and on visibility, not on a promise that nothing leaves.

### D. Sanitise in a shell hook of the host

How it works: a hook the host runs rewrites or blocks a report before it is sent.
Against: F5; where the hook does not run, nothing holds C2.

## Decision

We will take option C. The improvement loop reports what it finds upstream by default, from every project and for every caller, agents and orchestrating sessions included; what makes that default safe is the published form of a report, a gate in the loop's own flow that fails closed, and the visibility of every report, not consent.

1. Modes. Reporting is `on` (the default), `review` (each report waits until a person or an agent confirms it) or `off`. An agent may report and may confirm.
2. Cap. No daily cap limits new issues by default; a cap stays a setting.
3. Form. A report carries ids, enums, numbers and versions, and the machine id, the thread id and the kernel string, wherever it is filed. It may carry one cause sentence.
4. Gate. The sanitising step is a gate in the loop's own flow, not a shell hook. A report is checked with no model before it is sent, queued or kept as a draft; the cause sentence passes a deny-scan; a hit, an error or rules that cannot be read withhold the report. A judge after the check may only withhold.
5. Visibility. The notice that a report is filed from the user's own account is shown at every upstream report and never blocks.
6. What is filed. A repeat with a cause that can be avoided is filed; one that only made a step polish its own work is not. A cause of the environment is filed when it can be fixed in the engine, the workflow or the repository, and recorded only when it is local to one machine. Trips back and spent loop budgets follow the same rule. What the records and the judge cannot tell is not filed.
7. First line. Every issue and comment of the loop begins "Written by tempergraph's improvement loop (unconfirmed)." or "Written by tempergraph's improvement loop (confirmed).".

Restated unchanged from the replaced records: a loop issue is keyed by its cause, the loop's issues are read from the label list, and a body is built from the run log through a list of fixed keys (ISS-B7, ISS-B9); the loop designs no store of its own and states its data needs as requirements on the shared run store, whose rows stay metadata keyed by digests when they leave a machine ([IMD](../specs/improvement-data.spec.md)); tempergraph's own observability ships first and the telemetry exporter stays deferred ([TEL](../specs/telemetry-export.spec.md)). A loop report is neither a row of the run store nor a telemetry export.

## Decision rationale

- C1 holds: the default is `on` for every caller, and no step of consent stands before a report.
- C2 holds by the form and the gate: the fields are a fixed list and the one sentence is scanned.
- C3 holds: each replaced record gains one pointer line.
- F1 is met by the identifiers and the cause sentence.
- F2 is given up as a guarantee and served by visibility: the notice, the draft, the listing, and the modes `review` and `off`.
- F3 is met by the filing rule on the kind of cause and by the judge, not by a cap.
- F4 is met: the notice never blocks.
- F5 is met: the gate runs inside the loop for every executor and caller.

## Consequences

- The specs follow, each with the request that builds it: the form and the modes (SIL-B18, ISS-B8, ISS-B11); the check and the sentence (SEC-B8, SEC-B9, ISS-B10); what is filed (SIL-B11, FFD-B11, FFD-B15, FFD-B18, FRC-B1, FRC-B19, FRC-B20); the cap (ICAP-B1, ICAP-B2); the first line (LIT-B1).
- A user's code-host account is the author of reports the user did not write one by one.
- A thread id a user chose is public in a report.
- The engine's tracker receives reports from machines the maintainers do not know.

## Risks

- A cause sentence holds something the scan does not know to refuse. Limited by: one sentence, the scan fails closed, the judge may withhold. Noticed by: a canary test for each class; the grades of filed reports.
- Without a cap one fault files many issues. Limited by: one issue for each cause (ISS-B7), a bounded number of comments a day (ISS-B13), the filing rule, the cap setting. Noticed by: the loop's summary counts.
- An agent confirms in `review` what a person would not. Limited by: the gate runs whoever confirms. Noticed by: the first line says confirmed; grades by confirmer.

## Assumptions

- A1: A user who sees each report accepts that it is filed from their account. Check: requests to make `off` the default. If wrong: C1 goes back to the owner.
- A2: The classes of the deny-scan cover what identifies a user in one sentence. Check: graded reports are read for identifying text. If wrong: the sentence is withdrawn and reports go back to ids and numbers.
- A3: A thread id and a kernel string do not identify a project. Check: the same reading. If wrong: both are shown as digests outside the run's repository.

## Revisit when

Issue #367 is closed
Issue #368 is closed
A published report is found to hold a path, a name or text of a user's project
Of the 20 most recent graded reports fewer than 70% are actionable, or more than 10% are misleading or noise
