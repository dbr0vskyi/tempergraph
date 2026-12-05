In review mode each would-be loop report waits in the outbox and is sent or dropped one at a time by a person or an agent, and an allow-list limits which causes may file (issue: #370)

Ready once `f2a-publish-check` has merged (it needs the mode of `f1a`, the stored draft of `f4a` and the passed report of `f2a`). Engine only (`plugins/tempergraph`); the engine names no workflow. Owner decision of 2026-12-02: a confirmation may be given by a person or an agent. Owner decision of 2026-12-03 (D4): filing is enabled now, so no filing test waits for this mode; the first 10 live loop issues are reviewed and graded instead. Never restore the held outbox files.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner.

## Measured

On the trunk at `d65ac429`: a filing sends directly (`improve/filing.py:1028-1034`); `improve outbox send` sends everything waiting (`cli/improve.py:483-493`); `improve outbox list` shows no body (`cli/improve.py:131,459-474`); outbox entries are redelivered at the next filing pass with no new decision (`filing.py:919-920`).

## Acceptance criteria

1. In review mode a final exit sends nothing: each would-be new issue and comment is in the outbox with an id and the text a filing would send; the exit output, `status` and the loop's summary give the number waiting and the command that lists them.
2. One waiting entry is shown in full by its id and that entry alone is sent or dropped. A send is checked as a queued entry is today (expiry, mute, binding, an open issue for the cause, the daily cap) and by the publish check; the other entries stay; a second send of the same id sends nothing.
3. A send or a drop may be made by a person or by an agent, and the entry's record holds the kind of caller that made it. An entry that waits for a confirmation is never delivered by a later exit's redelivery, by a send of everything, or by a change of the mode; a fixture proves the three.
4. With an allow-list of causes in force for a thread, a finding whose cause is not on it is recorded with a reason that names the list and is neither sent, queued nor shown as a would-be report; the list can name a cause code alone or with its detail; the list and the input that set it are shown as the mode is.
5. The specs state the behaviours within their byte budgets, the guide `improving-workflows` says how to confirm and how to set the list, each new test carries the id of the criterion it proves, and the engine suite, `ruff check src tests` and `mypy` pass.

Generated files: stamps, `authoring.json`, the diagram and the outcome revision are renewed by the regeneration step or by the operator at merge; version numbers and change-note ids are assigned at merge. No criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_filing.py tests/test_loop_issue_cap_outbox.py tests/test_cause_bindings_outbox.py tests/test_loop_filing_state.py tests/test_operator_surface.py` with each test file the run creates, `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`.

## Proposed design (not binding)

Checked: `loop-filing-state.spec.md` (LFS-B4 to LFS-B7), `loop-issue-cap.spec.md` (ICAP-B3 to ICAP-B10), `loop-issues.spec.md` (ISS-B16 to ISS-B18), `engine-cli.spec.md` (CLI-B21 to CLI-B26), `caller-provenance.spec.md` (PRV-B11, PRV-B14, PRV-B19, PRV-B22), `engine-workflow-boundary.spec.md` (EWB-B2); decision records `the-engine-names-no-workflow` (accepted), `a-relayed-decision-counts-as-a-persons-only-with-host-turn-evidence`. Discovery may choose otherwise and says why.

- Entry ids, `improve outbox show|send|drop <id>`; `send` with no id keeps today's meaning for entries that do not wait for a confirmation. The allow-list is a run setting of cause codes with an optional detail pattern.
- The caller block of the send is recorded, never refused on its kind (PRV-B22); PRV-B19 still refuses a call from an engine session.
- No accepted decision record is moved by this. An accepted record is never rewritten: pointer or superseding record only, or ask the owner.

## Out of scope

The mode's setting and where it is declared (`f1a`); grading (`f4b-report-grades.md`); the listing of sent reports (`f1b-notice-and-listing.md`); #266 findings 3 to 8.

Likely files: `improve/filing.py`, `cli/improve.py`, `improve/child.py`, `improve/loop_summary.py`, `settings.py`, specs, the guide, tests, the version files and one change note.

Must not run beside: any request that edits `improve/filing.py`, `improve/child.py` or `cli/improve.py` (`f4b`, `f1b`, `f2b`, `i210b`, `i196c`, `i301b`, `i295b`, `i296`, `i256`, `i-filing-baserate`, `i-filing-cap`), `settings.py` (`i208b`). May run beside a package-only run (`i307b`) and `f-lens-end-commit`. Expected lane: standard.

Order: after `f2a-publish-check`.
