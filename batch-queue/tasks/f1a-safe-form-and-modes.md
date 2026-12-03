A loop report holds the same run identifiers whichever repository it is filed in and never a repository name, a path or text of the run, and reporting has three modes, on, review and off, set for a machine, in the workflow's Python definition and by CLI parameters (issue: #367, slice 1)

Ready once `i196c-0-token-never-binds` has merged (shared file `improve/filing.py`). Engine only (`plugins/tempergraph`); the engine names no workflow. Owner decision of 2026-12-02 (hand-over, "Decided 2026-12-02", row "Loop reporting"): on by default from any project and for every caller. Owner decisions of 2026-12-03 (hand-over, "Decided 2026-12-03"): D2, the machine id, the thread id and the operating system release string stay in every report, also outside the run's own repository ("keep everywhere"); D4, filing is enabled since 2026-12-03 without the graded sample, and temperspec declares no dry run any more (trunk `55c76ae7`). The first 10 live loop issues are reviewed and graded as they arrive; no filing test gates this request.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner.

Decision record (2026-12-04): `d2-loop-reporting-record` (#399) runs first and writes the record `loop-reports-go-upstream-by-default-in-a-published-form-behind-a-gate`, which states the owner's decision this request builds. Once it has merged, this request follows that record, and where it rewrites a behaviour that carries the mark "changes with request <id>" naming this request, it removes the mark.

## Measured

On the trunk at `d65ac429` (2026-12-02), paths under `plugins/tempergraph/engine/src/tempergraph`:

| Fact | Where |
|---|---|
| Engine- and executor-side findings go to the engine's repository, whichever repository the run worked in | `improve/filing.py:25,77-85` |
| A package's declared repository receives the workflow-side findings of every user of the package | `contracts.py` (`issue_repository`), `filing.repository` |
| The body holds the thread id, the machine id and the request digest | `filing.py:297-301`, `issue_context.py:139-150` |
| The thread id is printed in three commands | `filing.py:319-334` (`_steps`) |
| The operating system row is the family and the release string | `issue_context.py:122` |
| Every finding carries `repo`, a digest of the run's remote | `identity.py:28-45` |
| 133 rebuilt bodies and 46 held payloads: machine id, release string and thread id in every one; no home path, user name, host name, e-mail or token shape in any | research note of the set, F17 |
| No mode setting; the exit shows `filing` and `filing_source` only | `settings.py`, `improve/child.py`, `loop-filing-state.spec.md` |

## Acceptance criteria

1. With nothing set, a final exit of a thread whose repository is not the report's target sends the reports that meet the filing rules: engine- and executor-side to the engine's tracker, workflow-side to the package's declared tracker. A fixture proves it against a memory code host for threads started by a person, an agent, an orchestrator and a schedule; de-duplication, the daily cap, mutes and bindings behave as before.
2. A report holds the thread id, the machine id and the operating system release string whichever repository it is filed in (D2): a fixture report filed outside the run's repository and one filed in it show the three alike. A report whose target is not the repository the run worked in holds no repository name, no path of the run's repository and no prompt or model text in its title, body, labels or "seen again" comment, and names the workflow package's version and stamp only when the package is a published one (shown as withheld otherwise). A canary test with a fixture repository name, path and text proves it. A run whose repository cannot be read is treated as filed outside it. Not decided by D2 and unchanged until the owner says otherwise: the request digest stays as it is today.
3. A report filed in the repository the run worked in holds what it holds today (open decision (i) of the issue is answered by D2: the three identifiers stay in every report).
4. Reporting has the modes `on`, `review` and `off`. Each can be set for a machine, in the workflow's Python definition and by parameters of `run` and `resume` listed by `--help`; the machine's value is read at each final exit, reaches threads already started, and is not exceeded by a workflow or an argument. In `off` nothing is written to a code host or the outbox and the findings are still recorded; in `review` every report is put in the outbox and none is sent. The exit output, `status` and the loop's summary state the mode, the input that decided it and the numbers sent, waiting and withheld; a dry run shows the target and the form of each would-be report and writes nothing.
5. The behaviours are stated in the engine's specs within their byte budgets (`self-improvement.spec.md` and `loop-issues.spec.md` have no room: a new spec, or `loop-filing-state.spec.md`, which has), ISS-B8 and ISS-B11 say which form holds which fields, the guide `improving-workflows` states the default, the modes and the safe form, each new test carries the id of the criterion it proves, and the engine suite, `ruff check src tests` and `mypy` pass.

Generated files: stamps, `authoring.json`, the diagram and the outcome revision are renewed by the regeneration step or by the operator at merge; version numbers and change-note ids are assigned at merge. No criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_filing.py tests/test_loop_issues.py tests/test_loop_issue_context.py tests/test_loop_filing_state.py tests/test_loop_summary.py tests/test_loop_dry_run_setting.py tests/test_source_rules.py` with each test file the run creates, `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`.

## Proposed design (not binding)

Checked: `self-improvement.spec.md` (SIL-B2, SIL-B6, SIL-B11, SIL-B18), `loop-issues.spec.md` (ISS-B2, ISS-B8, ISS-B10, ISS-B11), `loop-filing-state.spec.md` (LFS-B1 to LFS-B7), `security.spec.md` (SEC-B8, SEC-B9), `engine-workflow-boundary.spec.md` (EWB-B1, EWB-B2, EWB-B6), `improvement-proposals.spec.md` (PRP-B31), `caller-provenance.spec.md` (PRV-B11, PRV-B22); decision records `the-engine-names-no-workflow` (accepted), `own-observability-first-export-deferred` (accepted), `one-catalog-of-run-settings-over-fixed-layers`. Discovery may choose otherwise and says why.

- The comparison "is the target the run's repository" uses the finding's `repo` digest against the same digest of the target; no new name.
- One run setting with three values (for example `run.loop_reports`, default `on`), a `Workflow(...)` field, named options, and a machine-scope key read as the machine's hold is; order `off` < `review` < `on`, the machine's value a ceiling. `run.loop_dry_run`, `--dry-run` and `--no-dry-run` keep their meaning.
- After D2 the form outside the run's repository differs from today's only in what criterion 2 withholds; whether that needs a second field list beside `ENV_NAMES` and `RUN_NAMES`, and whether the steps to reproduce stay, is discovery's to say. "Published" is a package that declares an `issue_repository`, unless the owner answers otherwise on the issue.
- A decision record for "reports go upstream by default in a safe form, with three modes" is likely needed; it supersedes nothing accepted. No accepted decision record is moved by this. An accepted record is never rewritten: pointer or superseding record only, or ask the owner.

## Out of scope

- The check in front of every send (`f2a-publish-check.md`); sending and dropping single entries in review mode and the cause allow-list (`f5-review-mode.md`); the notice and the listing verb (`f1b-notice-and-listing.md`).
- New facts in the body (`f-body-dropped-facts.md`, `i210b-report-fields.md`); switches for session review, proposals and the whole loop (`i208b-loop-switches.md`).
- Any workflow package (temperspec's declared dry run was removed on 2026-12-03, D4).

Likely files: `improve/filing.py`, `improve/issue_context.py`, `improve/child.py`, `improve/loop_summary.py`, `identity.py`, `settings.py`, `contracts.py`, `api.py`, `cli/main.py`, a spec, the guide, tests beside them, the version files and one change note.

Must not run beside: any request that edits `improve/filing.py`, `improve/issue_context.py` or `improve/child.py` (`f4a`, `i196c-0`, `i196c`, `f8`, `f-rule`, `f-body`, `f2a`, `f2b`, `f5`, `f1b`, `i210`, `i210b`, `i-filing-baserate`, `i-filing-cap`, `i301b`); `cli/main.py` or `settings.py` (`o1b`, `o2`, `o2b`, `o3-detach`, `o1c`, `i208b`, `i295b`, `i296`, `i277c-cost-signal`, `i256`); `contracts.py` (`i301a`); `d1` and any request that adds an engine decision record; before `s1-overview-index` has merged if it adds a spec. May run beside a package-only run (`i134`, `i307b`) and `f-lens-end-commit`. Expected lane: standard.

Order: after `i196c-0`; before `f8`, `f-rule`, `f2a`.
