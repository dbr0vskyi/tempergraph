# Triage: cc1

## Task

`batch-queue/tasks/cc1-the-code-step-repairs-a-failed-gate-by-checking-its-repair-the-way-the-gate-reads-it-and-the-gates-findings-say-which-part-failed.md` (issue #757): a repair visit of the code step checks its repair the way the gate reads it, and the gate's findings say which part failed. Package change only (`plugins/temperspec-tgraph`).

## Acceptance criteria

1. The code prompt tells a visit that repairs the gate's numbered findings: take every finding in turn; check a repaired verification command by running the failing test files its evidence names plainly and then one more preview call (a lint or type command only through the preview); write or edit the proving test file before the source it proves, because the order check reads this visit's own calls; fix a naming finding in both the report's note and the test's literal criterion marker. Each statement is true of the check as it is, in the conditions where it is made (verify each against the code and say where it holds).
2. A test pins each rule of criterion 1 in the prompt, and a session-record test shows that a repair session which edits the test file before the source passes the order criterion.
3. The check preview decides the naming criterion from the code report found by task id in the triage note's folder (as the notes lookup already does), so the session sees a naming miss before its visit ends; with no report yet it returns no failure.
4. The naming finding says which condition failed: no row, no code span, file or test not found, test without the literal criterion marker, test skipped.
5. The fix text of a failing verification command lists the failing test files its evidence names and the allowed way to check them; the order finding names the first source file changed before its test file.
6. Every changed behaviour has a spec behaviour with an acceptance criterion a test can decide; ids are numbered on with each spec's own prefix; each spec stays within 30,720 bytes and 400 lines; no test depends on a model; no test only searches a document's text.

## Intent

- Goal: a code-step visit that must repair a failed gate can check its repair as the gate reads it and gets findings that say which part failed, so the repair stops repeating the failure.
- In scope: the code prompt's repair paragraph (the loop's drafted change is part of it); the preview's decision of the naming criterion from the report found by task id; the naming finding's condition-specific messages; the fix text of the verification and order findings; specs, tests and the changes-file note.
- Out of scope: the judges of the code step, the plan and phase checks, the engine, raising any limit, running a whole suite in the session.
- Assumptions:
  - A1: the existing criteria in `code.spec.md` (ts-code-named, ts-code-order, ts-code-verify, ts-code-previewed, ts-code-evidence) are reworded in place, with new package facts for the prompt rules, and no new spec is made. If wrong: a new spec and an overview edit are needed.
  - A2: the package's `PNT-B1` is met by the new prompt text, since it names no outside repository's documents. If wrong: the suite fails on the prompt.
  - A3: the run may exceed the size of one run; the split named in the task (package part, then check part) is taken at plan if needed. If wrong: one oversized plan.

## Existing documents

- `plugins/temperspec-tgraph/docs/specs/code.spec.md`: owns the code prompt facts and the code check; states ts-code-named, ts-code-order, ts-code-previewed, ts-code-verify and ts-code-evidence, but says nothing of a repair visit, of the naming condition that failed, of a preview that reads the report by task id, or of the fix text naming test files or the first source file changed before its test
- `plugins/temperspec-tgraph/docs/specs/package-neutrality.spec.md`: architectural; the prompt text must name no spec or id of another repository

## Architectural behaviours

- PNT-B1: meets. The new prompt paragraph and the messages name no spec, id or folder of a repository outside the package.

## Uncertainties

- U1 existing behaviour: which statements of criterion 1 hold in the check as it is, and under which conditions (what the order check reads in a repair visit's own calls; whether a plain run of failing test files and one preview call is allowed in the visit; whether the naming criterion is decided only at the gate today)? Shapes which prompt rules and which check behaviours are written. Route: code
- U2 existing behaviour: how does the preview look up the code report by task id today (the notes lookup), and what does it return before the report exists? Shapes the behaviour of criterion 3. Route: code
- U3 limits: does `code.spec.md` stay within 30,720 bytes and 400 lines after the added behaviours, or must a rule go to another spec? Detail settled when the spec is edited. Route: plan

## Gaps

- G1 spec update: the code prompt's rules for a visit that repairs the gate's numbered findings (every finding in turn, how to check a repaired command, test file before source, a naming finding fixed in both places). Owner spec `plugins/temperspec-tgraph/docs/specs/code.spec.md`, whose package facts (ts-code-once, ts-code-preview, ts-code-left) state the first build only. Searched `docs/specs/` and `plugins/temperspec-tgraph/docs/specs/` for "repair", "numbered findings", "findings in turn": nothing. Findable
- G2 spec update: the preview decides the naming criterion from the code report found by task id, and returns no failure with no report. Owner spec `code.spec.md` (ts-code-previewed lists what the preview reports, ts-code-named states the criterion). Searched for "found by task id" and "no report": ts-code-previewed says only that no failure is reported for the report not yet handed over. Findable
- G3 spec update: the naming finding names the failed condition (no row, no code span, file or test not found, no literal marker, skipped). Owner spec `code.spec.md` (ts-code-named). Searched for "no code span", "literal criterion marker": ts-code-named states one outcome only. Findable
- G4 spec update: the fix text of a failing verification command lists the failing test files and the allowed way to check them, and the order finding names the first source file changed before its test file. Owner spec `code.spec.md` (ts-code-verify, ts-code-evidence, ts-code-order). Searched for "fix", "first source": ts-code-order states the rule, not its finding. Findable
- G5 existing behaviour: what the order check reads (this visit's own calls) and the conditions in which the prompt's statements are true. Owner spec `code.spec.md`. Searched `checks.py` and the specs for `ts-code-order`: the rule is in ts-code-order and the reading of calls only in code. Findable

## Owner decisions

None

## Route

- Deliver: code
- Route: discovery
