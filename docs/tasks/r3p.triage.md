# Triage: r3p

## Task

`batch-queue/tasks/r3p-the-last-gate-starts-no-suite-the-code-gate-passed.md` (issue #189, package slice, related #535): temperspec's last gate starts no verification command that the code gate passed when only the run's own notes changed since, and it refuses a command list that differs from the code gate's. Package work only (`plugins/temperspec-tgraph`); the engine half (`r3e`) has landed.

## Acceptance criteria

1. In a run whose only changes after the code gate's pass are the run's own notes, the last gate starts no verification command that the code gate finished and passed: its evidence names each as reused, and the check record shows it. A fixture run with a declared slow script proves 0 starts at the last gate, and 1 start when a source, test or spec file changed in between.
2. The paths the package leaves out of the question are fixed in the package's own source and are the run's notes only. They are read from no file of the workspace, no plan, no note and no setting, and a test fails if a generated file, a spec, a test or a source path is among them, or if the list can match a file outside the run's notes.
3. Generated files a repository declares are renewed before the code gate's verification commands read the tree, so the tree those commands pass on is the tree the last gate sees. A fixture run whose change makes a declared regeneration due passes the code gate's commands on the first attempt and reuses them at the last gate. What happens when a regeneration fails or is refused is as `regeneration-failures.spec.md` says today, proven by its existing tests; where the new order changes a record or a route, the spec says so.
4. The last gate fails `ts-verify` when the list of verification commands it is given is not the list the code gate last passed (a command removed, added or narrowed), naming the command; the failure pauses for a person and is never sent to a step that can edit the list. A fixture run that shortens its plan's list after the code gate proves it.
5. On a repository that declares no regeneration, and on a run that takes the quick lane, the gates start the same commands as today, except that a command the code gate passed is reused at the last gate under criterion 1. The seconds a run spends in verification commands and the number of starts are readable from its records, and the report of a run states them.

## Intent

- Goal: a run stops paying twice (2,200 to 3,000 s per suite) for a verification result the code gate already obtained on the same content, without weakening what the last gate proves, and a silently shortened command list cannot pass the last gate.
- In scope: the package passes `leave_out` (run's notes only, constant of the package) when both gates ask for commands; generated files renewed before the code gate's commands read the tree (so RGN-B1 and the order of units change); a last-gate comparison of its command list with the code gate's last passing list; verification seconds and starts readable from records and stated in the run's report; the spec edits those need; one change note in `plugins/temperspec-tgraph/changes/0.9.0.json`; tests.
- Out of scope: any engine change; running gate commands in a pipeline outside the machine (#535); a command that did not finish at a gate (rest of #189); the traceability matrix (`q6b`) and form-only checks (`q5b`); version numbers and change-note ids (assigned at merge).
- Assumptions:
  - A1: "the run's notes" are the triage, hand-off, plan, code report and review notes the package writes after the code gate, named from the task id as exact paths. If wrong: the leave-out list is too wide (unsound reuse) or too narrow (a second start remains), and the fixed list and its test change.
  - A2: the engine's `leave_out` and the `left_out` record field work as the task states. If wrong: the run stops and states the need in workflow-neutral terms (EWB-B6, EWB-B7).
  - A3: the move of generated-file renewal keeps the regeneration unit's own behaviours (RGN-B2 to RGN-B20) and the failure routing of `regeneration-failures.spec.md` as they are; only the moment changes. If wrong: more spec ids change than criterion 3 implies.
  - A4: the quick lane's gate-measure rules (RGN-B13, B17, B18) hold when regeneration commits come before the code gate. If wrong: the quick-lane measure changes.

## Existing documents

- `plugins/temperspec-tgraph/docs/specs/regeneration.spec.md`: RGN-B1 states the unit follows the code step (and RGN-AC1 pins it); RGN-B6, B8, B11, B12, B13 depend on when the unit runs. Its Purpose says "once a run's code step has passed".
- `plugins/temperspec-tgraph/docs/specs/regeneration-failures.spec.md`: RGF-B1 (send back to the code step), RGF-B6 (code step only; unit runs again before the review), RGF-B7 (second failure pauses; a review-sent-back run), RGF-B8 (environment pause); all assume the unit follows the code step.
- `plugins/temperspec-tgraph/docs/specs/outcome-gate.spec.md`: OGT-B13 to OGT-B17 cover `ts-verify` failing commands, base comparison and escalation; nothing states reuse at the last gate or a comparison of command lists.
- `plugins/temperspec-tgraph/docs/specs/code.spec.md`: package fact `ts-code-reuse` (a retry or later visit on an unchanged tree runs nothing again) and `ts-code-ran` (evidence names each command `reused` or `run`); no behaviour for what the last gate reuses from the code gate.
- `plugins/temperspec-tgraph/docs/specs/code-join.spec.md`: named by the task; no behaviour headings of the `X-B<n>` form found by search, so its relevance is for discovery to read.
- `plugins/tempergraph/docs/specs/check-contract-and-command-runs.spec.md`, `command-run-reuse.spec.md` and ADR `a-stored-command-run-leaves-out-the-paths-a-check-names.adr.md`: the engine's `leave_out`, `left_out` and reuse rules (landed in `r3e`).
- `plugins/temperspec-tgraph/docs/specs/package-neutrality.spec.md`: no prompt, brief, rule, check or fixture names a particular repository's spec, record, id or folder.

## Uncertainties

- U1 scope: which files are "the run's own notes" exactly (triage, hand-off, plan, code report, review notes; the change note is not one)? Shapes the fixed leave-out list and its test (criterion 2). Route: docs
- U2 life cycle: what does a thread that started on the older unit order do at a resume (the task says the spec states it)? Shapes the behaviours written for the new order. Route: code
- U3 existing behaviour: where is the regeneration moved: the unit ahead of the code gate, or the code check runs declared regenerations first and the unit keeps the commit? The task leaves it to the run, and it decides which of RGN-B1, RGF-B1, RGF-B6, RGF-B7 and the quick-lane gate behaviours change. Shapes. Route: code
- U4 failures: when a regeneration fails or is refused before the code gate, what are the records and the route (the task: "where the new order changes a record or a route, the spec says so")? Shapes RGF behaviours. Route: code
- U5 terms: "narrowed" in criterion 4 (a command changed to a shorter or different one, or a command with fewer arguments) is not defined, and two readers could measure it differently. Shapes the comparison rule. Route: docs
- U6 data: what is "the list the code gate last passed" when the code gate passed several times in a run, or after a phase-by-phase build? Shapes criterion 4's behaviour. Route: code
- U7 terms: which "report of a run" states the verification seconds and starts (criterion 5), and from which records are they read? Shapes where the behaviour is written. Route: code
- U8 failures: which pause kind and which evidence name the command on a list mismatch (criterion 4 says only "pauses for a person")? Detail; the plan settles it. Route: plan

## Gaps

- G1 spec update: the unit's position relative to the code gate. `regeneration.spec.md` (RGN-B1, RGN-AC1, Purpose) and `regeneration-failures.spec.md` (RGF-B1, B6, B7) state the unit follows the code step. Searched `docs/specs/` for "follows the code", "before the independent review". Owner: `regeneration.spec.md`. Findable
- G2 spec gap: reuse of a passed verification command at a later gate when only the run's own notes changed, with the evidence naming it reused. Searched `docs/specs/` for "reused", "leave_out", "left_out", "reuse" (only `ts-code-reuse` and `ts-code-ran` of `code.spec.md` and the engine specs). Owner: `outcome-gate.spec.md`. Findable
- G3 spec gap: the fixed set of paths left out of a command's tree key (the run's notes only, read from nothing in the workspace). Searched the package specs for "leave out", "notes": nothing. Owner: `code.spec.md`. Findable
- G4 spec gap: comparison of the last gate's command list with the code gate's last passing list, failing `ts-verify` with a pause and no trip back to a step that can edit the list. Searched `outcome-gate.spec.md` and `code.spec.md` for "list of verification commands", "differs": nothing. Owner: `outcome-gate.spec.md`. Findable
- G5 spec gap: seconds in verification commands and the number of starts readable from a run's records and stated in its report. Searched for "seconds", "starts", "report" in the package specs: nothing. Owner: `code.spec.md`. Findable
- G6 existing behaviour: the code gate and the last gate ask for commands through one helper that passes no path to leave out; the units run code, regeneration, code_join, review, outcome. Read the task's measured section; no spec states the helper's reuse rule beyond `ts-code-reuse`. Owner: `code.spec.md`. Findable

## Owner decisions

None

## Route

- Deliver: code
- Route: discovery
