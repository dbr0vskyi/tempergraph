The first line of every issue and comment the loop writes reads "Written by tempergraph's improvement loop (unconfirmed)." or "… (confirmed)." (issue: #371)

Ready (2026-12-03), small. Owner decision of 2026-12-03 (D13, was Q4): "shorter line"; the labels `tempergraph-loop` and `machine-filed` are unchanged. A request of its own, not folded into `f1a`: `f1a` does not edit this text (`improve/loop_text.py`, `loop-issue-text.spec.md`). Slot 2, after `f9`. Engine only (`plugins/tempergraph`); the engine names no workflow.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner.

Decision record (2026-12-04): `d2-loop-reporting-record` (#399) runs first and writes the record `loop-reports-go-upstream-by-default-in-a-published-form-behind-a-gate`, which states the owner's decision this request builds. Once it has merged, this request follows that record, and where it rewrites a behaviour that carries the mark "changes with request <id>" naming this request, it removes the mark.

## Measured

Engine 0.11.0: `improve/loop_text.py:12-13` returns "Filed by tempergraph's improvement loop, sent with no confirmation." or "… sent after a confirmation." (LIT-B1 to LIT-B5; change note `E0.10.0-8`). Issues #382, #383 and #384 were filed with the first of the two. `CONTRIBUTING.md`, section 5.4, and the guide `improving-workflows` describe the line.

## Acceptance criteria

1. Every new issue and comment the loop writes begins, on its first line or on its second line after the hidden agent marker, with "Written by tempergraph's improvement loop (unconfirmed)." when it is sent with no confirmation and with "Written by tempergraph's improvement loop (confirmed)." when a person or an agent decided the send.
2. The loop recognises its own issues and comments as before: one written with the earlier line (as #382, #383 and #384 are) is still read as the loop's own, takes its "seen again" comment and is never read as a person's; a test holds a text with each of the four lines. The labels are unchanged.
3. The spec, the guide and `CONTRIBUTING.md` state the new line, each new test carries the id it proves, and no title, body or comment gains a mention character.

Version numbers and change-note ids are assigned at merge. No criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_loop_issues.py tests/test_filing.py` with each test file that holds the line (`git grep -l "improvement loop" tests`) and each the run creates, `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`.

## Proposed design (not binding)

Checked: `loop-issue-text.spec.md` (LIT-B1 to LIT-B5), `cause-bindings.spec.md` (BND-B15); `improve/loop_text.py`, `improve/bindings.py` (`is_loop_comment`). Discovery may choose otherwise and says why.

- The two new lines replace the two old ones in `loop_text.py`; the recogniser keeps the old pair as a second accepted form. An entry that waits in the outbox with an old line is sent as it is.

## Out of scope

The labels; the body's sections; editing issues already filed.

Likely files: `improve/loop_text.py`, `improve/bindings.py`, `loop-issue-text.spec.md`, `docs/guides/improving-workflows.guide.md`, `CONTRIBUTING.md` (section 5.4), tests; the version files and one change note.

Must not run beside: a request that edits `improve/loop_text.py`, `improve/bindings.py` or `loop-issue-text.spec.md`; `CONTRIBUTING.md` section 5 (`i307b`: check the section). Expected lane: quick if its sizes fit (3 criteria), else standard.

Order: slot 2, after `f9`.
