Every loop report passes one deterministic check before it is sent, queued or stored as a draft, and a report that does not pass is not filed (issue: #368, slice 1)

Ready once `f-body-dropped-facts` has merged (shared files; it checks the forms `f1a` defines). Engine only (`plugins/tempergraph`); the engine names no workflow. This check is the prerequisite of reporting by default from other people's projects (owner decision of 2026-12-02; #367). Owner decisions of 2026-12-03 (hand-over, "Decided 2026-12-03"): D3, a report may publish both the ids and numbers with the failed ids and a cause sentence ("both"), so this check covers free text; D2, the thread id, the machine id and the operating system release string are allowed fields of every report; D4, filing is enabled since 2026-12-03, so until this check merges reports are sent with no check in front (the body is still built from the fixed key list).

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner.

Decision record (2026-12-04): `d2-loop-reporting-record` (#399) runs first and writes the record `loop-reports-go-upstream-by-default-in-a-published-form-behind-a-gate`, which states the owner's decision this request builds. Once it has merged, this request follows that record, and where it rewrites a behaviour that carries the mark "changes with request <id>" naming this request, it removes the mark.

## Measured

On the trunk at `d65ac429` (2026-12-02): no scrub or check call in `improve/filing.py`, `improve/issue_context.py`, `improve/codehost.py`, `improve/prebinding.py`, `improve/child.py`; the only filter is `_safe` with one pattern over a fixed key list (`issue_context.py:20-48`); `Outbox.add` stores the body as built (`filing.py:470-477`); outbox entries are redelivered with no new decision (`filing.py:919-920`). 133 rebuilt bodies and 46 held payloads held no free text (research note of the set, F17, F18).

## Acceptance criteria

1. One check with no model call decides for every report before it is sent, before it is put in the outbox, before a dry run stores its draft and before a queued entry is redelivered. A source test fails when a write to the code host or the outbox does not come from a report that passed.
2. The check refuses a report that holds: a field that is not on the list of its form (as `f1a` leaves it: the thread id, the machine id and the operating system release string are on it for every target, D2) or a value that is not of that field's declared shape; a home or absolute path; this machine's user name, host name, home folder, state root, repository path or git identity, compared as values; an e-mail address; a URL with credentials; a token shape; or the character `@`. One canary test for each class plants the value and searches title, body, labels and comment; the tests pass with no model available.
3. A report may hold one cause sentence in free text (D3) beside its ids and numbers. The sentence is published only when a deny-scan with no model call finds in it no home or absolute path, no user name or host name of this machine, no e-mail address, no token shape, no URL with credentials and no mention (`@`); a sentence that hits, or whose scan raises or cannot read its rules, is not published (fails closed). The privacy guarantee for the sentence rests on this scan alone: a canary test for each class plants the value in a sentence, and the specs say so.
4. A refused report, or one whose check raises or cannot read its rules, is recorded as not filed with a reason that names the rule, is neither sent nor queued as sendable, and is kept on the machine where a person can read it. The run's exit code and run records are unchanged, and the loop's summary counts refusals by reason.
5. A report that passes is byte for byte what the outbox entry holds, what a dry-run record holds and what a later send delivers; the fields its form allows and the hidden fingerprint and cause lines are unchanged by the check, so de-duplication behaves as before. The result is the same whichever executor ran the workflow or runs the loop (a fixture for two executors).
6. The behaviour is stated in the engine's specs within their byte budgets, SEC-B8 says that a published report is checked and that a hit refuses it, SEC-B9 and ISS-B10 say that the one free-text field is the cause sentence behind the scan, each new test carries the id of the criterion it proves, and the engine suite, `ruff check src tests` and `mypy` pass.

Generated files: stamps, `authoring.json`, the diagram and the outcome revision are renewed by the regeneration step or by the operator at merge; version numbers and change-note ids are assigned at merge. No criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_filing.py tests/test_loop_issues.py tests/test_loop_issue_context.py tests/test_loop_issue_cap_outbox.py tests/test_loop_summary.py tests/test_scrub.py tests/test_source_rules.py` with each test file the run creates, `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`.

## Proposed design (not binding)

Checked: `security.spec.md` (SEC-B2, SEC-B8, SEC-B9), `loop-issues.spec.md` (ISS-B2, ISS-B10), `self-improvement.spec.md` (SIL-B6, SIL-B19), `loop-issue-cap.spec.md` (ICAP-B3 to ICAP-B10), `lifecycle-hooks.spec.md` (HOK-B2, HOK-B5: not changed), `engine-workflow-boundary.spec.md` (EWB-B1, EWB-B6); decision records `the-engine-names-no-workflow` (accepted), `review-observations-are-candidates-corroborated-before-they-file`. Discovery may choose otherwise and says why.

- A module of its own, called from the send, from `outbox.add` and from the redelivery; it reads the built payload only. No shell hook.
- The token shapes are those of `security/scrub.py`; a hit refuses the report in place of replacing text.
- The spec is likely a new one (`security.spec.md` has room for the SEC-B8 change only): its index line needs `s1-overview-index` merged.
- D3 meets the record `one-loop-issue-per-cause-read-from-the-label-list` (a body value that is not an id, enum, number, version or model name is left out) and the specs SEC-B9 and ISS-B10: discovery checks the record's status and asks the owner before a criterion is built against an accepted record. An accepted record is never rewritten: pointer or superseding record only.

## Out of scope

- The judge, the rebuild and criteria declared by a package or an operator (`f2b-gate-judge-and-criteria.md`).
- Which fields a form holds (`f1a`, `f-body-dropped-facts.md`, `i210b-report-fields.md`); review mode (`f5-review-mode.md`).
- Pull-request text of proposals.

Likely files: a new `improve/publish_gate.py`, `improve/filing.py` (three call sites), `improve/loop_summary.py`, `security.spec.md`, a new spec, tests, the version files and one change note.

Must not run beside: any request that edits `improve/filing.py` or `improve/loop_summary.py` (`f4a`, `i196c-0`, `i196c`, `f1a`, `f8`, `f-rule`, `f-body`, `f5`, `f1b`, `i210`, `i210b`, `i-filing-baserate`, `i-filing-cap`, `i255b`, `i228a`); `security.spec.md` (`i301a`); any request that adds an engine spec or decision record (`d1`, `a3`, `i301a`, `i283`, `i280`); before `s1-overview-index` has merged. May run beside a package-only run (`i134`, `i307b`) and `f-lens-end-commit`. Expected lane: standard.

Order: after `f-body-dropped-facts`; before `f5-review-mode`. No filing test follows it: the first 10 live loop issues are reviewed and graded instead (D4).
