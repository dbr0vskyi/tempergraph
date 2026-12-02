Each part of the loop (session review, reporting, proposals) and the whole loop is on or off by the workflow's Python definition and by named options of one run, and the exit says which input decided each (issue: #208, addition of 2026-12-02)

Draft until `f1a-safe-form-and-modes` has merged: reporting's three modes and their setting are built there and are not built again here. Engine only (`plugins/tempergraph`); the engine names no workflow. No workflow package changes: temperspec keeps `loop_dry_run=True` (its test `plugins/temperspec-tgraph/tests/test_loop_filing_hold.py` pins it).

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner.

## Measured

Read on the trunk on 2026-12-02: `Workflow(session_review="off")` and `--set run.session_review=off` exist (`contracts.py:547`, `settings.py:220`, `improve/review.py:84-88`: lowers only); `--dry-run` and `--no-dry-run` exist (`cli/main.py:310-312`); `loop_autonomy` holds a machine (`improve/child.py:176`); the autonomy level is declared in `tempergraph.json` only (`improve/proposals.py:75-91`); the whole loop is off only by `TEMPERGRAPH_LOOP=off` (`improve/child.py:103-104`, `run/runner.py:574-579`). Session review is the largest part of the loop's spend on one machine (98% of a median 1.91 USD per exit; taken from the audit, not re-measured).

## Acceptance criteria

1. With nothing declared and no option, a final exit writes the findings, runs the session review at the depth its mode gives and reports what meets the filing rules; it makes no proposal and runs no trial. A fixture proves the four.
2. A workflow's Python definition can turn off session review and proposals each on its own, and the whole loop at once, beside reporting's mode; the package's `tempergraph.json` value for the autonomy level keeps working, and a workflow that states both differently is refused at load with a message naming both. Findings and the ledger rows are written in every case.
3. `run` and `resume` take named options, listed by `--help`, that turn off session review or the whole loop for that thread; an option never raises a part above what the workflow declares and the machine allows, except the existing lift of a dry run (LFS-B4), which is unchanged. The values are in the thread's settings snapshot and survive a resume.
4. The exit output, `status` and the loop's summary state for session review, reporting and proposals whether each was on, off, in review or dry, and the input that decided it, in the words LFS-B5 to LFS-B7 use for filing today.
5. `TEMPERGRAPH_LOOP` keeps working for tests and is not the documented way; the guide `improving-workflows` gives the declarations and options in one table; the specs state the behaviours within their byte budgets; each new test carries the id of the criterion it proves; the engine suite, `ruff check src tests` and `mypy` pass.

Generated files: stamps, `authoring.json`, the diagram and the outcome revision are renewed by the regeneration step or by the operator at merge; version numbers and change-note ids are assigned at merge. No criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_loop_filing_state.py tests/test_loop_dry_run_setting.py tests/test_loop_summary.py tests/test_loop_child.py tests/test_artifact_loop_child.py tests/test_hold_filing_guide.py` with each test file the run creates, `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`.

## Proposed design (not binding)

Checked: `loop-filing-state.spec.md` (LFS-B1 to LFS-B7), `session-review.spec.md` (SRV-B13 to SRV-B15), `improvement-proposals.spec.md` (PRP-B11, PRP-B23, PRP-B31), `run-options.spec.md` (ROP-B9, ROP-B14), `run-settings-and-overrides.spec.md` (RST-B22, RST-B26), `contracts.spec.md` (CON-B4), `engine-workflow-boundary.spec.md` (EWB-B1); decision records `one-catalog-of-run-settings-over-fixed-layers`, `review-depth-follows-the-improvement-mode-and-named-signals`, `overrides-never-change-what-verifies-the-work`, `the-engine-names-no-workflow` (accepted). Discovery may choose otherwise and says why.

- Options are names for existing run settings where one exists: `--no-review` for `run.session_review=off`; `--no-loop` for a new run setting that starts no loop child. A new `Workflow(...)` field for the autonomy level mirrors `improvement.autonomy`.
- "Lowers only" stays the rule for review and the level (SRV-B13, PRP-B31).
- `session-review.spec.md` and `run-settings-and-overrides.spec.md` are within 200 bytes of their budgets.
- No accepted decision record is moved by this. An accepted record is never rewritten: pointer or superseding record only, or ask the owner.

## Out of scope

- Reporting's modes (`f1a`), review mode's mechanics (`f5`), the notice (`f1b`).
- Removing temperspec's declared dry run: done on the owner's word or when the bar of `f4b` reads `met`.
- A switch for the friction judge alone: named in the report if discovery finds a need.

Likely files: `contracts.py`, `api.py`, `settings.py`, `cli/main.py`, `run/runner.py`, `improve/child.py`, `improve/loop_summary.py`, specs `loop-filing-state`, `run-options`, the guide, tests, the version files and one change note.

Must not run beside: requests that edit `cli/main.py`, `settings.py` or `run/runner.py` (`o1b`, `o2`, `o2b`, `o3-detach`, `o1c`, `a2`, `f1a`, `f5`, `f2b`, `i295b`, `i296`, `i277c-cost-signal`, `i256`), `improve/child.py` (`f1b`, `i301b`), `contracts.py` (`i301a`). Expected lane: standard.

Order: last of the loop reporting requests; not required before the first filing test.
