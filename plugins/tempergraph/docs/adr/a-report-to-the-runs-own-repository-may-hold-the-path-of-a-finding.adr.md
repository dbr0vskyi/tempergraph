# A report filed to the run's own repository may hold the path of a blocking finding

Stands beside [`loop-reports-go-upstream-by-default-in-a-published-form-behind-a-gate`](loop-reports-go-upstream-by-default-in-a-published-form-behind-a-gate.adr.md), which decides that loop reports go upstream by default in a published form behind a gate; this record decides what a report filed to the run's own repository may hold of where a finding blocked, and narrows constraint C2 of that record for that one case, leaving the rest of it standing.

## Context

Criterion 2 of the request `batch-queue/tasks/l2-report-shows-what-differed-and-the-requirement.md` asks a loop report for the place of each blocking finding as a repository-relative path with a line. Constraint C2 of [the accepted record](loop-reports-go-upstream-by-default-in-a-published-form-behind-a-gate.adr.md) says no report holds a path of the user's project, and its `Revisit when` names a published report found to hold a path, so the criterion needed the owner.

The owner decided on 2026-12-10: the place is published only in a report filed to the run's own repository, the repository the path belongs to; in every other report, upstream ones included, the path reads `withheld` and the line number and a digest of the path are stated, so that a reader can tell two findings at one place without seeing it. The run's own repository is decided by a fact the engine holds about where a report is filed, never by a text of the run, and the digest of a path follows the minimum text length of other digests.

This record is the revisit that the accepted record names for that case. It does not replace the accepted record: it narrows C2 for a report filed to the run's own repository and leaves every other part standing. The rules are in [`loop-report-requirement-and-place.spec.md`](../specs/loop-report-requirement-and-place.spec.md).

## Current state

- C2 of [the accepted record](loop-reports-go-upstream-by-default-in-a-published-form-behind-a-gate.adr.md) says no report holds a repository name, a path, request text or model output of the user's project.
- The closed list of report field types has none that admits a path ([LRF-B2](../specs/loop-report-fields.spec.md), [SEC-B9](../specs/security.spec.md)).
- A judge's `place` is free text, kept scrubbed and cut to 400 characters in a local evidence file that no publishing code opens, and the `judgement` record holds none of it ([GJF-B1](../specs/gate-judgement-files.spec.md); `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` lines 2351-2372 and 2476-2503).
- The engine reads a place as naming a file when a token of it, with or without `:N` or `:N-M`, is a file the workspace holds ([JUO-B1](../specs/judge-unopened-places.spec.md); `plugins/tempergraph/engine/src/tempergraph/run/unopened.py` lines 16-64).
- The engine knows the run's own repository and the one a report goes to, and a run whose repository cannot be read counts every repository as another ([SIL-B57](../specs/loop-summary-and-review-retries.spec.md); `plugins/tempergraph/engine/src/tempergraph/improve/child.py` lines 719-732).
- Of 25 judgement files read for the request, 12 held a place in the form of a path with a line (the `Measured` table of `batch-queue/tasks/l2-report-shows-what-differed-and-the-requirement.md`).

## Forces

- C1 (constraint): A report filed to the run's own repository may hold the path of a blocking finding and its line; every other report, upstream ones included, holds `withheld` in its place, with the line number and a digest of the path. Source: the owner, 2026-12-10
- C2 (constraint): The rest of the accepted record stands for every report. Source: the owner, 2026-12-10
- C3 (constraint): Only the path of a file that the repository tracks is published. Source: criterion 2 of `batch-queue/tasks/l2-report-shows-what-differed-and-the-requirement.md`
- C4 (constraint): Which repository is the run's own is decided by where the report goes, never by a text of the run. Source: the owner, 2026-12-10; [SIL-B57](../specs/loop-summary-and-review-retries.spec.md)
- C5 (constraint): The digest of a path follows the minimum text length of other digests. Source: the owner, 2026-12-10; [LFF-B16](../specs/loop-failure-facts.spec.md)
- C6 (constraint): The body of an accepted record is not edited beyond a pointer line. Source: `plugins/temperspec-tgraph/rules/decision.rule.md`
- F1: A maintainer who reads a report in the run's own tracker opens the file at the line.
- F2: A report that leaves for another tracker shows nothing of the project but a count, a line number and a digest.
- F3: Two findings at one place can be told apart upstream.
- F4: One fixture proves each side.

## Options considered

### A. A record that stands in place of the accepted one, with a path in every report

How it works: it restates what still holds of the accepted record, drops the words of C2 on paths and gives every report the path of a tracked file.
For: F1, F3, F4. Against: breaks C1 and C2; F2.

### B. The accepted record as it stands, with no path in any report

How it works: the place stays in local evidence and every report holds the line number and a digest of the path.
For: C2, C6, F2, F4. Against: breaks C1; F1.

### C. A record beside the accepted one that narrows C2 for the run's own repository (chosen)

How it works: the judgement record keeps the place of a blocker whose place is a path of a tracked file with a line; a report to the run's own repository shows the path and line, any other report `withheld`, the line number and the digest; each record carries a pointer line to the other.
For: C1 to C6, F1, F2, F4. Against: F3 for a path shorter than the minimum text length, which has no digest.

## Decision

We will take option C: a loop report filed to the repository the run worked in may hold the path of the tracked file where a judge placed a blocking finding, with its line; every other report holds `withheld` in its place, with the line number and a digest of the path. This record narrows constraint C2 of the accepted record for that one case and leaves the rest of that record standing.

1. A path is published only when the repository tracks it and the judge's place is that path and a line.
2. A report is filed to the run's own repository when the repository it goes to is the one the run's ticket names as the run's own; one that cannot be read counts as another.
3. The digest of a path is shown for a path of the minimum text length and as `too short` for a shorter one.

## Decision rationale

- C1: met by the path in a report to the run's own repository, and `withheld`, the line and the digest in every other.
- C2: met: only the path of a tracked file is let through, and a repository name, request text and model output stay out.
- C3: met: the judgement record keeps a place only when git tracks its path, and a report reads the path there alone.
- C4: met: the test is the comparison that SIL-B57 already makes for the notice.
- C5: met: the minimum is the one of LFF-B16, stated once.
- C6: met: the accepted record gains one pointer line.
- F1: met for a place of the form of a path with a line.
- F2: met for every report to another tracker.
- F3: given up for a path shorter than the minimum; the line number still tells two findings apart when their lines differ. Option A would meet it and breaks C1 and C2.
- F4: met by one fixture with a canary path.

## Consequences

A report in the run's own tracker names the file and line of each blocking finding whose place has the form, and a report upstream never holds a path of a project. Most repository paths are shorter than the minimum text length, so upstream the line number alone tells two findings at one file apart. The list of report field types gains a type, the publish gate reads it as it reads every string type, and the judgement record holds the place of a blocker.

## Risks

- A path of a tracked file shows something that the readers of the run's own tracker should not see. Limited by: the report goes only to the repository that holds the file, and reporting can be set to `review` or `off` (point 1 of the accepted record). Noticed by: `improve reports` lists each report ([SIL-B60](../specs/loop-summary-and-review-retries.spec.md)).
- A report for another repository is taken for one to the run's own. Limited by: a repository that cannot be read counts as another (SIL-B57), and the publish gate refuses a path in any other report ([LRG-B2](../specs/loop-report-gate.spec.md)). Noticed by: the canary fixture of an upstream report.
- A judge's place is seldom a path with a line, so the field mostly reads `not recorded`. Limited by: the form is the one the engine already reads (JUO-B1). Noticed by: the share of `not recorded` among graded reports.

## Assumptions

- A1: The readers of the run's own tracker may read its tracked files. Check: ask the owner at the first graded reports filed to a run's own repository. If wrong: the narrowing is withdrawn and every report reads `withheld`.
- A2: A digest of 16 hexadecimal digits of a path of at least 40 characters tells an upstream reader nothing of the project. Check: a guess needs a list of the project's paths. If wrong: the minimum rises, which is one number in LFF-B16.
- A3: The two repositories compare equal exactly when the report is meant for the run's own tracker. Check: `plugins/tempergraph/engine/src/tempergraph/improve/reports.py` lines 66-70 compare them without regard to case. If wrong: a report meant for the run's own tracker reads `withheld`, which is the safe side.

## Revisit when

A report filed to a repository other than the run's own is found to hold a path of the run's repository
A report filed to the run's own repository is found to hold a path that the repository does not track
Another decision record on what a loop report holds is accepted
