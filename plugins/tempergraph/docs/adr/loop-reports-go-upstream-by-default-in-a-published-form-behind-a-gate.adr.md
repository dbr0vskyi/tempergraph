# Loop reports go upstream by default, in a published form behind a gate

Narrowed by [`a-report-to-the-runs-own-repository-may-hold-the-path-of-a-finding`](a-report-to-the-runs-own-repository-may-hold-the-path-of-a-finding.adr.md): that record narrows constraint C2 for a report filed to the run's own repository, which may hold the path of a blocking finding; the rest of this record stands.

Narrowed by [`a-loop-finding-files-on-a-second-run-or-a-remedy-rule`](a-loop-finding-files-on-a-second-run-or-a-remedy-rule.adr.md): that record narrows point 6 for a finding that one run saw, which files only when a remedy rule names its remedy, and names the causes that are never filed; the rest of this record stands.

Stands beside [`a-named-duplicate-binds-on-any-close-and-no-count-holds-a-sighting`](a-named-duplicate-binds-on-any-close-and-no-count-holds-a-sighting.adr.md): that record, proposed by the operating agent and not yet decided by the owner, drops the limit on comments a day that this record names among its risks.

## Context

The improvement loop files what it finds as issues. The written rules held a report back: ids and numbers only, a cap of 3 new issues a day. The owner decided otherwise on 2026-12-02: "without findings for engine it will not progress/be improved, it should be enabled by default; with option to disable or enable with confirmation/review. let agents to report, especially if it is orchestrator on top of tempergraph [...] we need to do it right, not to force users disable it or being afraid of it." On 2026-12-03 he added, in his words: the identifiers stay ("keep everywhere"); a report may carry "both", ids and a cause sentence; "do not set cap."; "notice every time, non blocking always"; a repeat is filed "if retry was caused by something we could fix to avoid next time" and not when it "forced step to polish the work"; a cause of the machine is filed when "potentially fixable" and left out when "completely locally"; the first line is the "shorter line"; filing is enabled now, without waiting for the graded sample: "we should test sooner to fail fast and get data".

This record replaces [`one-loop-issue-per-cause-read-from-the-label-list`](one-loop-issue-per-cause-read-from-the-label-list.adr.md) whole: it is the record on the same subject, how a loop report is filed and what it carries. Its rules are restated under Decision; its options and reasons stay in it. Two records on other subjects stay as accepted. [`improvement-data-is-a-requirement-on-the-run-store`](improvement-data-is-a-requirement-on-the-run-store.adr.md) decides where the loop's data is kept, and its metadata-only rule is for the rows of that store ([IMD-B20](../specs/improvement-data.spec.md)). [`own-observability-first-export-deferred`](own-observability-first-export-deferred.adr.md) decides what ships first, and its words on metadata rows are an assumption about sink rows. A loop report is neither kind of row.

## Current state

- With nothing set, engine- and executor-side findings are filed to the engine's repository and workflow-side findings to the package's declared one ([SIL-B18](../specs/self-improvement.spec.md)).
- A body holds the thread and the machine id ([ISS-B11](../specs/loop-issues.spec.md)) and the operating system (ISS-B8); its run-log excerpt holds no free text (ISS-B10); an issue body holds only names, counts, hashes and words from fixed lists (SEC-B9).
- `infra` and `host` causes are recorded and not filed (SIL-B11, SIL-B46). A trip back, the judge block before it and a spent loop budget are `designed` and never filed (FRC-B1, FRC-B19, FRC-B20; FFD-B18); a check failure its retry repaired does not file by the count (FFD-B11, FFD-B15).
- New issues are capped at 3 a day by default (ICAP-B1, ICAP-B2).
- Every text of the loop names its writer on its first line (LIT-B1).
- An exit that sent reports to another repository gives a notice that never blocks a send, an exit or a run; `improve reports` lists them (SIL-B57, SIL-B58, SIL-B60).
- No setting holds a report for confirmation, and no check withholds one before sending ([issue 367](https://github.com/dbr0vskyi/tempergraph/issues/367), #368).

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

How it works: the earlier rules with the default on: no free text, digests for identifiers outside the run's repository, 3 new issues a day.
For: F2, F4. Against: F1, the first live reports were graded weak or vague for lack of the cause; F3 is met by hiding faults behind a cap.

### C. On by default, a published form behind a gate, every report visible (chosen)

How it works: a fixed form with identifiers and one scanned cause sentence, a model-free gate in the loop's own flow that fails closed, a filing rule on the kind of cause, and a notice and a listing in place of consent.
For: F1, F3, F4, F5. Against: F2 rests on the scan and on visibility, not on a promise that nothing leaves.

### D. Sanitise in a shell hook of the host

How it works: a hook the host runs rewrites or blocks a report before it is sent.
Against: F5; where the hook does not run, nothing holds C2.

## Decision

We will take option C. The improvement loop reports what it finds upstream by default, from every project and for every caller, agents and orchestrating sessions included; what makes that default safe is the published form of a report, a gate in the loop's own flow that fails closed, and the visibility of every report, not consent.

1. Modes. Reporting is `on` (the default), `review` (each report waits until a person or an agent confirms it) or `off`. An agent may report and may confirm. The default does not wait for a graded sample.
2. Cap. No daily cap limits new issues by default; a cap stays a setting.
3. Form. A report carries ids, enums, numbers and versions, and the machine id, the thread id and the kernel string, wherever it is filed. It may carry one cause sentence.
4. Gate. The sanitising step is a gate in the loop's own flow, not a shell hook. A report is checked with no model before it is sent, queued or kept as a draft; the cause sentence passes a deny-scan for home paths, user and host names, e-mail, token shapes and mentions; a hit, an error or rules that cannot be read withhold the report. A judge after the check may only withhold.
5. Visibility. The notice that a report is filed from the user's own account is shown at every upstream report and never blocks.
6. What is filed. A repeat with a cause that can be avoided is filed; one that only made a step polish its own work is not. A cause of the environment is filed when it can be fixed in the engine, the workflow or the repository, and recorded only when it is local to one machine. Trips back and spent loop budgets follow the same rule. What the records and the judge cannot tell is not filed.
7. First line. Every issue and comment of the loop begins "Written by tempergraph's improvement loop (unconfirmed)." or "Written by tempergraph's improvement loop (confirmed).".

Restated unchanged from the replaced record: a loop issue is keyed by its cause without the unit: the key holds the side, the workflow and the cause; a finding goes to the open issue that holds its fingerprint line, else to the one that holds its cause line; the findings of one cause in one filing make one issue or one comment that lists every unit; the loop's issues are read from the label list and matched on the machine, once per repository and state in a filing; a body and a "seen again" comment carry the sections Environment, Run, Steps to reproduce and Run log, built from the run log through fixed record keys; any other value is left out, and a value of such a key that holds a space or a slash is left out (ISS-B7 to ISS-B10). Changed in it: the cause sentence of point 3 is the one field of free text.

## Decision rationale

- C1 holds: the default is `on` for every caller, and no step of consent stands before a report.
- C2 holds by the form and the gate: the fields are a fixed list and the one sentence is scanned.
- C3 holds: the replaced record gains one pointer line; no other record is touched.
- F1 is met by the identifiers and the cause sentence.
- F2 is given up as a guarantee and served by visibility: the notice, the draft, the listing, and the modes `review` and `off`.
- F3 is met by the filing rule on the kind of cause and by the judge, not by a cap.
- F4 is met: the notice never blocks.
- F5 is met: the gate runs inside the loop for every executor and caller.

## Consequences

- The behaviours under Current state and SEC-B8 follow, each with the request that builds it.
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
