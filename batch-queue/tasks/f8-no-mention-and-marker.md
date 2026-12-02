A loop report cannot mention a user, and says in its body and by a label that a machine filed it (issue: #371)

Ready once `f1a-safe-form-and-modes` has merged (shared files `improve/filing.py`, `improve/issue_context.py`). Engine only (`plugins/tempergraph`); the engine names no workflow. The filing hold of this repository stays until its first filing test.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner.

## Measured

On the trunk at `d65ac429`: the safe-string pattern admits `@` (`improve/issue_context.py:20`; `_ANSWERED_ID`, `improve/filing.py:377`); `title()` builds `[loop] <workflow>: <cause>` with no pattern check (`filing.py:265-267`); the cause `unknown_tool_name:<name>` takes a tool name as a session recorded it (`improve/causes.py:326`, `run/nodes.py:451`); a loop issue is marked by labels and hidden lines only (`filing.py:26,440-454`).

## Acceptance criteria

1. No title, body or comment the loop writes holds the character `@`: a value that holds it is left out, and a cause detail that holds it or is not an id is replaced by a fixed word in the title and the summary while the fingerprint and the cause key stay as computed. Tests cover a tool name, a model id and a unit name.
2. Every new issue and every comment the loop writes, a pre-bind and a bound comment included, begins with one visible line of fixed words that says tempergraph's improvement loop wrote it and whether it was sent with no confirmation or after a confirmation; the hidden fingerprint and cause lines stay where their readers expect them, and the loop still recognises its own comments.
3. Every new issue carries a label that says it is machine-filed; an issue filed before this change still matches by its hidden lines and its label, and a filing of the same cause comments on it. The canary test for free text (ISS-B10) covers the new line.
4. `loop-issues.spec.md` changes only where it would be false (ISS-B1, ISS-B2, ISS-B10); each new test carries the id of the criterion it proves; the engine suite, `ruff check src tests` and `mypy` pass.

Generated files: stamps, `authoring.json`, the diagram and the outcome revision are renewed by the regeneration step or by the operator at merge; version numbers and change-note ids are assigned at merge. No criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_loop_issue_context.py tests/test_loop_issues.py tests/test_filing.py tests/test_cause_bindings.py tests/test_cause_prebinding.py` with each test file the run creates, `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`.

## Proposed design (not binding)

Checked: `loop-issues.spec.md` (ISS-B1, ISS-B2, ISS-B7, ISS-B9, ISS-B10), `cause-bindings.spec.md` (the loop-comment marker), `cause-prebinding.spec.md` (PBD-B4), `security.spec.md` (SEC-B9); decision records `one-loop-issue-per-cause-read-from-the-label-list`, `the-engine-names-no-workflow` (accepted). Discovery may choose otherwise and says why.

- Drop `@` from both patterns; the title's parts and the cause's detail pass the same check. `bindings.is_loop_comment` must still recognise the loop's comments with the new first line.
- The line's second half reads the mode of `f1a`; the words for a confirmation by a person or by an agent are completed by `f5-review-mode.md`.
- No accepted decision record is moved by this. An accepted record is never rewritten: pointer or superseding record only, or ask the owner.

## Out of scope

The publish check (`f2a-publish-check.md`, which takes the `@` rule over); `.github/labels.yml` of this repository is edited by the operator at merge if a new label is chosen.

Likely files: `improve/issue_context.py`, `improve/filing.py`, `loop-issues.spec.md`, one or two test files, the version files and one change note.

Must not run beside: any request that edits `improve/filing.py` or `improve/issue_context.py` (`f4a`, `i196c-0`, `i196c`, `f1a`, `f-rule`, `f-body`, `f2a`, `f5`, `i210`, `i210b`, `i-filing-baserate`, `i-filing-cap`). May run beside a package-only run (`i134`, `i307b`) and `f-lens-end-commit`. Expected lane: quick (4 criteria, 2 code files, under 100 code lines expected).

Order: after `f1a-safe-form-and-modes`; before `f-rule-filing-rule`.
