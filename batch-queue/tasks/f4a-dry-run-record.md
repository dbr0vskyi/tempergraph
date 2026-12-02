A dry run records the whole would-be write: new issue or comment, target, title and body as a filing would send them (issue: #369, part 1)

Ready. Engine only (`plugins/tempergraph`); the engine names no workflow. Writes nothing to a code host. First request of the loop reporting sequence (owner decision of 2026-12-02): it lets every later step be measured on stored drafts.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner.

## Measured

On the trunk at `d65ac429`: a `would_file` record holds `op`, `repo`, `title`, `fingerprint`, `reason`, `capped`, `note` (`improve/filing.py:883-885`). A group that matches an open loop issue is recorded as `would_file` although a filing would comment (`filing.py:833-834,845-848,868-870`): 30 of 156 records on one machine. No body is stored. `would_bind` holds `cause_key`, `repo`, `number`, `rule`.

## Acceptance criteria

1. A dry-run record of a group that a filing would send as a new issue says so and holds the target repository, title, labels and body; one that a filing would send as a comment on an open loop issue says so and holds the repository, the issue number and the comment text. A pre-bind record holds the comment text as well.
2. For one fixture, the title and body of the dry-run record equal, byte for byte, what a filing sends to a memory code host; the draft is kept on the machine where the thread's owner can read it and is written to no code host.
3. The records hold ids, enums and numbers only: the canary test for free text (ISS-B10) covers them. Existing readers of `would_file` and `would_bind` (the loop's summary, the cap count of ICAP-B11) give the same figures as before, with new issues and comments counted apart.
4. The behaviour is stated in the engine's specs within their byte budgets (`self-improvement.spec.md` has no room: `cause-prebinding.spec.md` or `loop-filing-state.spec.md`), each new test carries the id of the criterion it proves, and the engine suite, `ruff check src tests` and `mypy` pass.

Generated files: stamps, `authoring.json`, the diagram and the outcome revision are renewed by the regeneration step or by the operator at merge; version numbers and change-note ids are assigned at merge. No criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_filing.py tests/test_loop_issue_cap_dry_run.py tests/test_cause_prebinding.py tests/test_loop_summary.py` with each test file the run creates, `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`.

## Proposed design (not binding)

Checked: `self-improvement.spec.md` (SIL-B6), `cause-prebinding.spec.md` (PBD-B9, PBD-B10), `loop-issue-cap.spec.md` (ICAP-B11), `loop-issues.spec.md` (ISS-B10), `security.spec.md` (SEC-B9); decision record `the-engine-names-no-workflow` (accepted). Discovery may choose otherwise and says why.

- The payload is stored in the run's folder, owner-only; the record names it. A matched group is written as `would_comment`.
- No accepted decision record is moved by this. An accepted record is never rewritten: pointer or superseding record only, or ask the owner.

## Out of scope

The grading verb (`f4b-report-grades.md`); the publish check (`f2a-publish-check.md`: when it merges, the stored body is the passed report); the token rule of a pre-bind (`i196c-0-token-never-binds.md`); any workflow package.

Likely files: `improve/filing.py` (`_dry_group`), `improve/child.py` (the record), one spec, `tests/test_filing.py` or a new test file, the version files and one change note. Two code files.

Must not run beside: any request that edits `improve/filing.py` or `improve/child.py` (`i196c-0`, `i196c`, `f1a`, `f8`, `f-rule`, `f-body`, `f2a`, `f5`, `i210`, `i-filing-baserate`, `i-filing-cap`, `i301b`, `i255b`, `i228a`). May run beside a package-only run (`i134`, `i307b`), `d1`, `s1-overview-index` and `f-lens-end-commit`. Expected lane: quick (4 criteria, 2 code files, under 100 code lines expected).

Order: first of the loop reporting sequence, directly after `d1-interface-decisions-record`.
