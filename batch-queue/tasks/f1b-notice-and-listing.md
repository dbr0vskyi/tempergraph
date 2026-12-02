A person sees what the loop reported from a machine: a one-time notice at the first upstream report, and a verb that lists what was sent, waits or was withheld, with links (issue: #367, slice 2)

Draft until `f1a-safe-form-and-modes` and `f2a-publish-check` have merged. Engine only (`plugins/tempergraph`); the engine names no workflow. Owner decision of 2026-12-02: visibility in place of consent; the notice is not a consent step.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner.

## Measured

On the trunk at `d65ac429`: the write to the code host is made with the sign-in of whoever runs the engine (`improve/codehost.py`); the exit output names `filing` and `filing_source` and no target; `improve outbox list` shows waiting entries without their text (`cli/improve.py:131,459-474`); no verb lists what was filed.

## Acceptance criteria

1. The first report a machine sends to a repository other than the run's is accompanied, once for that machine, by a notice in the exit output and in the `--json` form: what a report holds, the tracker it went to, that the issue is authored by the code-host account signed in on the machine, the verb that lists reports, and how to switch to `review` or `off`. The notice never waits for input, is the same for every kind of caller, and is not shown again once recorded.
2. One verb lists the reports of the machine, newest first: for each, sent, waiting or withheld (with the reason), new issue or comment, the target, the issue number and link when sent, the cause and the time. Text and `--json` forms hold the same facts; the verb writes nothing to a code host.
3. The exit output of a final exit names each report sent at that exit with its link, and the number waiting and withheld, in the words of the listing.
4. The behaviours are stated in the engine's specs within their byte budgets, the guide `improving-workflows` shows the notice text and the verb, each new test carries the id of the criterion it proves, and the engine suite, `ruff check src tests` and `mypy` pass.

Generated files: stamps, `authoring.json`, the diagram and the outcome revision are renewed by the regeneration step or by the operator at merge; version numbers and change-note ids are assigned at merge. No criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_filing.py tests/test_loop_summary.py tests/test_operator_surface.py tests/test_source_rules.py` with each test file the run creates, `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`.

## Proposed design (not binding)

Checked: `loop-filing-state.spec.md` (LFS-B5 to LFS-B7), `engine-cli.spec.md` (CLI-B12, CLI-B21 to CLI-B26), `loop-summary-and-review-retries.spec.md` (SIL-B52), `security.spec.md` (SEC-B9); decision record `the-engine-names-no-workflow` (accepted). Discovery may choose otherwise and says why.

- The notice is one record per machine in the engine's home and a fixed text; the listing reads the loop's result records and the outbox, both existing.
- The verb sits under `improve`; if `f4b-report-grades` has merged, it is the same listing with the grade column.
- No accepted decision record is moved by this. An accepted record is never rewritten: pointer or superseding record only, or ask the owner.

## Out of scope

Grading (`f4b-report-grades.md`); sending and dropping entries (`f5-review-mode.md`); any workflow package.

Likely files: `cli/improve.py`, `improve/child.py`, `improve/loop_summary.py`, a spec, the guide, tests, the version files and one change note.

Must not run beside: requests that edit `cli/improve.py` or `improve/child.py` (`f5`, `f4b`, `f2b`, `i301b`, `i295b`, `i296`, `i256`). Expected lane: standard; quick if discovery finds two code files suffice.

Order: after `f2a`; before reporting is announced as on by default in a release.
