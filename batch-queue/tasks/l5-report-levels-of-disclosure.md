A loop report names the read-only command that prints its fuller local report, and richer content leaves the machine only after a person there has confirmed the exact excerpt (issue: #477; related #367, #368, #369, #370, #210; owner direction D46, 2026-12-05; owner question Q50)

Ready once `l4-report-remedy-derived-and-one-per-pause` has merged (shared files), and once the owner has answered Q50 for criteria 3 and 4 (whether the confirmed excerpt is wanted at all; if the answer is no, the run builds criteria 1, 2 and 5 only and the request is read as three criteria). Slot 2, last of five (`l1` to `l5`, #473 to #477). ENGINE (generic), `plugins/tempergraph`: every criterion is stated for any workflow and proven with an engine fixture workflow that names no workflow. Owner direction of 2026-12-05 (D46, `HANDOVER.md`): reports must give enough to fix, without exposing sensitive details; the owner's rule of 2026-12-03 (D4) stays: reporting is on by default and the typed body has no consent wall.

Note of 2026-12-13 (start of the run): `l4` has merged (trunk `40f9abb05`, engine 0.12.0 unreleased). The owner answered Q50 with "later: read the next 10 reports built by `l1` to `l4`, then ask again" (2026-12-06, D51), so the confirmed excerpt is NOT built: this run builds criteria 1, 2 and 5 only, and the request is read as those three criteria. Criteria 3 and 4 are not built, not asked about and not graded; their absence is not a finding, and the report says they wait for the owner. Nothing richer than today's typed report leaves the machine by this change. The fuller local report of criterion 2 prints local text on the machine only: it is written to the terminal and to no file, no outbox and no code host, and a test with a canary proves that running the command changes nothing under the state root and sends nothing. Before the plan, discovery searches the specs, the decision records and the help text of the verbs for what already exists (a read verb that prints a finding, `improve review show`, `improve reports`, the outbox verbs), and a criterion already met on the base is shown met by a test, not built again. The publishing rules of `l1c` to `l4` stand unchanged. The change adds one note to `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.12.0.json` with a human `line` of at most 25 words, a `group` and a `kind` the version check accepts (`behaviour` or `added`, not `fixed`); its id is assigned at merge. Before the report, run every test file under `tests/` whose name starts with `test_loop_`, `test_report_`, `test_filing`, `test_friction_` or `test_repeat_`: three earlier runs of this series passed their gates with one of them failing. A change to an existing assertion is listed in the report with its reason.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Name the record or spec behaviour that owns the constraint, and say whether its stated reason applies.

Known to bear on it, read before the plan, and what they already ask for (checked for this request; nothing is built twice):

- `f1a-safe-form-and-modes` (queued): the form outside the run's repository, the identifiers every report keeps, and the modes `on`, `review`, `off`. It asks for no fuller local report and no excerpt.
- `f5-review-mode` (queued): in review mode a person or an agent sends or drops one whole would-be report, shown in full by its id (`improve outbox show|send|drop`). The report shown is the report that would be sent; there is no content beyond it, and `on` mode has no confirmation. This request reuses its confirmation record and its refusal to redeliver an unconfirmed entry; it does not build review mode.
- `f4b-report-grades` (queued) and `f1b-notice-and-listing` (landed; `improve reports`): list and show sent and would-be reports and grade them; the report shown is the one sent. A fuller local report for one finding is not shown by any of them.
- `f2a-publish-check` (queued): one check in front of every send, the outbox and the stored draft; it is the check an excerpt passes before it is shown.
- `loop-issues.spec.md` (ISS-B8, ISS-B10), `loop-filing-state.spec.md`, `security.spec.md` (SEC-B9: request text, prompts, step output, a person's feedback and review text stay in local evidence unless a person releases them).

## Measured

Over the 31 loop-filed issues (#114 to #472), engine 0.11.0, trunk `113c7a51`:

| Fact | Count |
|---|---|
| Bodies that name how to get the evidence | 27 of 31 (thread id and three commands: `status --detail --unit`, `logs --kind run`, `rerun --check`); none of the commands prints the typed facts of the finding or the text a maintainer would ask for |
| Bodies that say what stays on the machine | 27 of 31: "the request, outputs and session logs stay on that machine" |
| Verbs that print a fuller local report for one finding | 0 |
| Paths by which content beyond the typed form leaves a machine with a person's confirmation | 0 (review mode, once built, confirms a whole report) |
| Issues on which an agent, with local access, wrote a comment that supplied what the body lacked | 12; the facts were ids, enums and numbers in each, the texts (a judge's evidence and fix, a check's message) were read locally |

A maintainer without the reporter's machine can ask for more but has no named way to receive it, and the reporter has no named way to give it that shows what leaves.

## Acceptance criteria

1. Every report names one command, with the thread id and the finding's id, that prints the fuller local report for that finding; a "seen again" comment names the same.
2. The command is read-only: it prints the typed facts of the report and the local text the report left out (a finding's evidence and fix and the check message), writes nothing, sends nothing, and refuses with exit 2 for an unknown finding or a finding of another machine.
3. Richer content leaves the machine only after a person on that machine has been shown the exact excerpt and has confirmed it: a fixture with a confirmed and an unconfirmed excerpt proves that the unconfirmed one is never sent, queued as sendable, redelivered or written to the code host, and that what leaves equals what was shown (equal digests of the two).
4. An excerpt passes the checks of a report (`f2a`'s check once it has merged; the deny-scan for paths, user and host names, e-mail, token shapes and mentions) before it is shown; a canary in the local text reaches no body, comment, title or label unless it lies inside a confirmed excerpt that the check passed, and an excerpt that fails the check is not offered for confirmation.
5. The default report (typed body, the command named) is sent with no confirmation and no new setting; the modes of `f1a` and the review of `f5` behave as before; a fixture with the default settings shows no prompt, no wait and an unchanged body apart from the named command.

The specs state the behaviour within their byte budgets, the guide `improving-workflows` says how to read the fuller report and how to confirm an excerpt, each new test carries the id of the criterion it proves, nothing in the engine names a workflow, and the engine test files named below, `ruff check src tests` and `mypy` pass.

Generated files: stamps, `authoring.json`, the diagram and the outcome revision are renewed by the regeneration step or by the operator at merge; version numbers and change-note ids are assigned at merge. No criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_filing.py tests/test_loop_issues.py tests/test_loop_issue_cap_outbox.py tests/test_reports.py tests/test_loop_filing_state.py tests/test_source_rules.py` with each test file the run creates, `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`.

## Proposed design (not binding)

Checked: `cli/improve.py` (`cmd_reports`, the outbox verbs), `improve/reports.py`, `improve/filing.py`, `improve/issue_context.py`, `loop-filing-state.spec.md` (LFS-B4 to LFS-B7). Discovery may choose otherwise and says why.

- A subcommand of `improve reports`, for example `show --local <finding id>`, built from the same table of fields (`l1`) and the local records; the local text is read from the run's evidence under the state root.
- The excerpt is an entry in the outbox of `f5`, kind `excerpt`, bound to the finding and to the issue it adds to; `send` confirms it, shows its text first and sends exactly the shown bytes (digest equal); a mode of `off` or `review` holds it.
- An accepted record is never rewritten: pointer or superseding record only, or ask the owner.

## Out of scope

What the typed report holds (`l1` to `l4`); the modes and the review outbox themselves (`f1a`, `f5`); the check and the scan of a cause sentence (`f2a`); grading (`f4b`); sending request text, prompts or model output as a rule (they stay local; an excerpt is the only way and a person confirms it); a consent wall on the typed body.

Likely files: `cli/improve.py`, `improve/reports.py`, `improve/filing.py`, `improve/issue_context.py`, `improve/report_fields.py` (from `l1`), the guide `improving-workflows`, `loop-issues.spec.md`, `loop-filing-state.spec.md`, a spec, tests, the version files and one change note.

Must not run beside: `l1`, `l2`, `l3`, `l4`; a request that edits `cli/improve.py` (`j1a`, `j1b`, `j1c`, `f5`, `f4b`, `f2b`, `i282`, `i280`, `i295b`, `i296`, `i256`, `i210b`, `i196c`, `i301b`, #467), `improve/filing.py` or `improve/issue_context.py` (`f1a`, `f2a`, `f2b`, `i210b`, `i-filing-baserate`, `i-filing-cap`, `i255b`, `i228a`, #466), `engine-cli.spec.md` where a verb is added there (`a1`, `a3`, `a3b`, `o1b`, `o1c`, `o2`, `o2b`, `o4`, `i277c`). May run beside a package-only run, `m7` and `q8`. Expected lane: standard. Cost class: standard.

After it lands: a maintainer's request for more on one of the next 10 reports is answered by the named command and, where the owner allows level 2, by a confirmed excerpt; the number of excerpts offered, confirmed and refused is stated on #477.

Order: slot 2, after #467 and `l4`; before #469.

Note on scope: the check of the existing requests shows that `f5` and `f1a` cover the mode and the confirmation of a whole report, and not the fuller local report or the excerpt; this is a request, not a pointer.
