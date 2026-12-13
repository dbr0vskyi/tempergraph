---
task: n3b
complexity: complex
status: planned
specs: [plugins/tempergraph/docs/specs/proposal-case-isolation.spec.md, plugins/tempergraph/docs/specs/cause-analysis.spec.md, plugins/tempergraph/docs/specs/caller-provenance.spec.md, plugins/tempergraph/docs/specs/improvement-proposals.spec.md, plugins/tempergraph/docs/specs/proposer-brief.spec.md]
---

# Plan: the cause analysis and an agent's patch reach no calibration case

## 0. Hand-off

- Triage note: `docs/tasks/n3b.triage.md`; hand-off: `docs/tasks/n3b.handoff.md`
- Specs read: `plugins/tempergraph/docs/specs/proposal-case-isolation.spec.md` (PCI-B1 to PCI-B8, PCI-AC1 to PCI-AC9), `plugins/tempergraph/docs/specs/cause-analysis.spec.md` (CAN-B5, CAN-B6, CAN-B30), `plugins/tempergraph/docs/specs/caller-provenance.spec.md` (read through PCI-B7 and PCI-B8), `plugins/tempergraph/docs/specs/improvement-proposals.spec.md` (PRP-B2, PRP-B13, PRP-B16 through the code), `plugins/tempergraph/docs/specs/proposer-brief.spec.md` (PBR-B3 through `cause_offer`)
- Extra files opened beyond the reading list: `plugins/tempergraph/engine/src/tempergraph/cli/improve.py` lines 165-185 (the `propose` parser), `tempergraph.commands.json` and `tempergraph.regenerations.json` (the allowed commands and the bookkeeping list), `plugins/tempergraph/engine/tests/test_spec_form.py`, `test_spec_budget.py`, `test_cause_bindings_documents.py`, `test_contract_tables.py` (greps for tests that glob the specs folder), and `plugins/temperspec-tgraph/tests/test_package_neutrality.py` (it globs every plugin's `docs/specs`)
- Why this design: the session's folder becomes a copy of the package made for each session under the analysis's own session folder (CAN-B22 allows `improve/analyses/`), so the live `evals/` is never moved and a trial or run reads it while the analysis runs; the live package stays guarded as it is (CAN-B6, CAN-B30). `improve propose --patch` reads the caller once through `Env.caller` before any write and passes the author from the kind, so `record` keeps its three author rules and no author value is added.
- Complexity: `complex`. Four verification commands (the limit for `simple` is 3): the engine's tests, the temperspec package's neutrality test (a test that globs every plugin's specs and so must run from the repository root), `ruff check` and `mypy`. The files the rows will name (the 0.12.0 change-note file, `cli/improve.py`, `analysis.py`, the guide and the tests) probably also pass the byte limit. No phase is heavy.

Settled lines of the hand-off's `Left to the plan` (each names the requirement that covers it, or says why it needs none):

- U3 (marker fixture): R1. The stand-in lists and opens every file of the folder it is given and repeats what it opened in its reply; a case text reaching the record another way is not measured.
- The existing test that changes: `plugins/tempergraph/engine/tests/test_cause_analysis.py` line 370 (`assert req.workdir == pkg`), under R5; it asserts that the folder is a folder under the session folder that holds the package's files and no `evals/` and not the live package. Lines 374-386 are not changed: the live package stays guarded and the live `evals/` is not put back by this verb (a stand-in that writes the live `evals/` through its own path is outside the tools; no criterion asks for a restore, and the restore of `evals/` in `propose` is request `n3c`).
- A change a session makes to a file of its own folder: R2. The package files of the folder are compared before and after as the live package is, and a difference is `refused` with `changed_package` (PCI-B6, third scenario); without it a session that rewrites a file of the folder it was given could not meet that scenario.
- A folder that cannot be made: R1. The session does not start, never falls back to the live folder, and the record is `refused` with `session_failed` as for a session that failed (the existing failed-session record); no new refusal word.
- Place and life of the folder: R1. One folder for each session (`sessions/<analysis_id>.<n>/`, below it the copy), removed when the session ends, as the `before` copy is; a re-ask is a second session with a second folder.
- What the copy leaves out: R1. `.git`, `__pycache__`, the package's top-level `evals/`, and a link whose target lies under `evals/` or outside the package (its text is not copied); every other file is copied as a regular file.
- "Under `evals/`" is the package's top-level folder, as `package_digest` and `_covered` read it; no deeper folder of that name.
- A `file:` citation under `evals/` and a place or candidate file under `evals/`: no row. `judge_reply` checks ids against the live package and keeps ids and no file text, so the record holds no case text; no criterion asks that such a citation fail, and the plan adds no refusal word.
- Two analyses at once and an analysis while a trial or run reads `evals/`: R2. Each session has its own folder and the live `evals/` is only read, never written.
- Caller options without `--patch`: R4. The options are added to the verb's one parser and the caller is classified only with `--patch` (PCI-B8 states `--patch` only); a call without `--patch` is as on the base.
- The text a refused call shows: no row. The refused proposal prints the existing line (`proposal <id>: refused (evals_touched)`) and a refused classification prints the message of `provenance.py` unchanged; no spec states other wording.
- The caller block on the record, and `review_only` of a `tools`-class patch from a non-person: no row. No spec states a caller block on a proposal record (PRV-B17 lists none), and `record` already sets `review_only` for the author `proposer`.
- Fixture (e) and the other four: R3 and R4 drive `main(...)` in a subprocess as `tests/test_label_proposals.py` lines 442-535 do: (a) the child's environment holds `CLAUDE_CODE_CHILD_SESSION=1`, (b) `--as-agent` with the terminal signals, (c) the real standard streams of a captured child (no terminal, no marker), (d) the marker with `--caller person`, (e) the terminal signals `({}, True)` with no marker. A person in an IDE terminal is not a fixture: no criterion asks.
- Proposals an agent recorded through `--patch` before this change: no row; they stay as recorded, no migration.
- The guide: R6, one `docs` row (section 4). The change note: R6, one row in `0.12.0.json`, group `Improvement loop`, a `line` of at most 25 words, `proof` PCI-AC5 to PCI-AC9.
- EWB-B2 and EWB-B6: the new fixtures take a package name of their own through `minimal_package(parent, name=...)` and the engine code names no workflow; neither spec file nor test types a workflow name.
- MUST-FAIL proof: the code step runs each new test file once against the base commit's source (a detached worktree of `138131603`) and the code report says what failed there. This is a step of the report, not a verification command.

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1 | The cause analysis's session works in a copy of the package that holds every file except those under the top-level `evals/`, its prompt holds no text taken from `evals/`, neither the analysis record nor the cause file the proposer is offered holds a marker that the reviewed cases hold, and every case is still `holdout` afterwards; a folder that cannot be made ends the analysis `refused` with `session_failed` and no session | PCI-B5, PCI-AC5 |
| R2 | AC 1 | The live `evals/` is kept in place and byte for byte before, during and after the analysis, also when the session fails and when it rewrites a package file (`refused` with `changed_package`, a change to a file of the folder it was given counting as a change); the live package stays guarded and put back | PCI-B6, PCI-AC6, CAN-B6, CAN-B30 |
| R3 | AC 2 | `improve propose <workflow> <cluster> --patch` records the patch under the author `person` only when the caller's kind is `person`, and under the author `proposer` for every other kind (a host marker, `--as-agent`, no terminal with or without a marker, `--relayed` of any kind), so a patch that touches `evals/` is `refused` with `evals_touched`, a weakening patch is `refused` with `weakening`, and a patch that breaks no rule is `drafted` | PCI-B7, PCI-AC7, PCI-AC8, PRP-B2, PRP-B16 |
| R4 | AC 2 | `improve propose` takes the caller options of PRV-B18 and reads the caller once before it writes anything, so `--caller person` with a host marker exits 2 with `caller_conflict` and `--caller scheduler` exits 2 with `caller_reserved`, each writing no proposal | PCI-B8, PCI-AC9 |
| R5 | AC 3 | Everything else is as before: a person's patch from a terminal, the proposer's and the loop's drafting, the refusals of PRP-B16 and PCI-B1 to PCI-B4, and the analysis of a package with no `evals/`, its records and its cap, proven by the existing tests unchanged except the one assertion that pins the live folder as the session's folder, which the code report lists with its reason | PCI-B1, PCI-B2, PCI-B3, PCI-B4, PCI-AC1, PCI-AC2, PCI-AC3, PCI-AC4 |
| R6 | AC 1, AC 2 | The improving guide states the session's folder and the caller rule of `--patch`, and one change note in `0.12.0.json` records the change | PCI-B5, PCI-B6, PCI-B7, PCI-B8, PCI-AC5, PCI-AC6, PCI-AC7, PCI-AC8, PCI-AC9 |

## 2. Phases

### Phase 1: The analysis session is given no case

Goal: `improve analyse` runs its session in a copy of the package without `evals/`, with the live `evals/` readable and unchanged meanwhile, after a failure and after a changed package, and the record and the cause file hold no marker of a case (R1, R2, R5).
Weight: medium

### Phase 2: A patch is read for its caller

Goal: `improve propose --patch` takes the caller options, reads the caller before it writes, and records a patch of any caller that is no person under the author `proposer`, so the proposer's refusals apply to it (R3, R4, R5).
Weight: light

### Phase 3: The guide and the change note

Goal: the improving guide and the 0.12.0 change notes say what phases 1 and 2 changed (R6).
Weight: light

## 3. Verification

- `cd plugins/tempergraph/engine && python -m pytest tests/test_analysis_case_isolation.py tests/test_propose_caller_kind.py tests/test_proposal_case_isolation.py tests/test_proposals.py tests/test_cause_analysis.py tests/test_cause_analysis_cli.py tests/test_provenance.py tests/test_label_proposals.py tests/test_proposal_literal_check.py tests/test_cli.py tests/test_claude_executor.py tests/test_gate_judgement_files.py tests/test_spec_form.py tests/test_spec_budget.py tests/test_contract_tables.py tests/test_cause_bindings_documents.py tests/test_engine_workflow_boundary.py tests/test_engine_names_no_workflow_setting.py tests/test_answer_docs.py tests/test_hold_filing_guide.py tests/test_improving_guide_reports.py tests/test_loop_issue_cap_guide.py tests/test_loop_issues.py tests/test_pause_findings_at_final_exit.py tests/test_calibration_case_intake.py tests/test_loop_finding_local_report.py tests/test_release_content.py tests/test_version_places.py`
- `python -m pytest plugins/temperspec-tgraph/tests/test_package_neutrality.py`
- `cd plugins/tempergraph/engine && ruff check src tests`
- `cd plugins/tempergraph/engine && mypy`

The proof table and the rows are written by the expand step.

## 4. Docs to update

- `plugins/tempergraph/docs/guides/improving-workflows.guide.md`: it describes `improve propose` and `improve analyse` and does not say that the analysis session is given no file of `evals/`, nor that `--patch` from a caller that is no person is held to the proposer's rules and takes the caller options
