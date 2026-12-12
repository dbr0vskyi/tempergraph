temperspec's last gate starts no verification command that the code gate passed when only the run's own notes and renewed generated files changed since, and it refuses a command list that differs from the code gate's (issue: #189, package slice `r3p`; related #535)

Ready (2026-12-11), standard. PACKAGE (temperspec), `plugins/temperspec-tgraph`: it changes one workflow's own checks, units and specs and asks nothing of the engine. The engine half, request `r3e`, has landed (trunk `5f25f9037`): a check may name workspace paths that do not count when a stored command result is looked up, and a check's record says for each command whether it was run, reused or killed. Where this request needs something the engine does not do, it stops and states the need in workflow-neutral terms (EWB-B6, EWB-B7; record `the-engine-names-no-workflow`).

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Name the record or spec behaviour that owns the constraint, and say whether its stated reason applies.

This request changes behaviour that a spec on the base states on purpose: RGN-B1 of `regeneration.spec.md` says the regeneration unit follows the code step. Criterion 3 changes when the generated files are renewed. Changing RGN-B1 and the tests that pin the order is the work and is not a conflict to ask about; where the unit sits in the declaration is the run's choice.

Known to bear on it, read before the plan:

- Engine, as landed: `check-contract-and-command-runs.spec.md` (the stored run, its key, the paths a check names, the record of each command) and the decision record that widens `a-stored-command-run-is-keyed-on-the-trees-content`. The call is `ctx.run("<command>", reuse=True, leave_out=[<workspace-relative file or folder paths>])`; `leave_out` works only with `reuse=True` and not at the base commit; a path matches a file or a folder by whole path components; each command's entry in the check record then holds `left_out`.
- Package: `code.spec.md`, `outcome-gate.spec.md`, `regeneration.spec.md` (RGN-B1), `regeneration-failures.spec.md`, `code-join.spec.md`.
- The package is used on other repositories: no prompt, brief, rule file, check or fixture names a spec, record, behaviour id or folder of a particular repository (`tests/test_package_neutrality.py`).

## Measured

Base: trunk `5f25f9037`, temperspec 0.9.0 (unreleased). Paths under `plugins/temperspec-tgraph/`.

- Both gates ask for their verification commands through `_run_commands` (`workflow/temperspec/checks.py`, near line 2481; `ctx.run(cmd, reuse=True)` near line 2492): the code check near line 2598, the last gate's `ts-verify` near line 2835. Neither names a path to leave out.
- The units run in the order code, regeneration, code_join, independent_review, outcome (`workflow/temperspec/__init__.py`, near lines 175 and 311). So between the code gate's pass and the last gate the tree always changes: the review writes one notes file, and the regeneration unit renews generated files and commits them.
- Four finished threads on one machine, 2026-12-09 and 2026-12-10 (a "suite" is a verification command of 2,000 to 3,500 s):

| Thread | Suite starts | Seconds in suites | Seconds waited for the machine's turn | Wall seconds |
|---|---|---|---|---|
| A | 9 | 25,625 | 64 | 31,764 |
| B | 4 | 8,636 | 20,831 | 32,796 |
| C | 5 | 12,175 | 31,235 | 54,512 |
| D | 0 (short commands only) | 0 | 37,723 | 51,540 |

- In each of threads A, B and C the last gate started the suite again (2,200 to 3,000 s each) after the code gate had passed it. Between the two gates thread B's tree differed in one notes file and in 6 generated files that the regeneration unit renewed after the pass; no stored result was returned.
- The suite reads the generated files (a test compares them with their inputs), so they cannot be left out of the question without proof; they are the same at both gates only if they are renewed before the code gate's commands read the tree.
- Nothing compares the list of verification commands the last gate is given with the list the code gate passed (`ts-verify` uses the plan's commands as given).

## Acceptance criteria

1. In a run whose only changes after the code gate's pass are the run's own notes, the last gate starts no verification command that the code gate finished and passed: its evidence names each as reused, and the check record shows it. A fixture run with a declared slow script proves 0 starts at the last gate, and 1 start when a source, test or spec file changed in between.
2. The paths the package leaves out of the question are fixed in the package's own source and are the run's notes only. They are read from no file of the workspace, no plan, no note and no setting, and a test fails if a generated file, a spec, a test or a source path is among them, or if the list can match a file outside the run's notes.
3. Generated files a repository declares are renewed before the code gate's verification commands read the tree, so the tree those commands pass on is the tree the last gate sees. A fixture run whose change makes a declared regeneration due passes the code gate's commands on the first attempt and reuses them at the last gate. What happens when a regeneration fails or is refused is as `regeneration-failures.spec.md` says today, proven by its existing tests; where the new order changes a record or a route, the spec says so.
4. The last gate fails `ts-verify` when the list of verification commands it is given is not the list the code gate last passed (a command removed, added or narrowed), naming the command; the failure pauses for a person and is never sent to a step that can edit the list. A fixture run that shortens its plan's list after the code gate proves it.
5. On a repository that declares no regeneration, and on a run that takes the quick lane, the gates start the same commands as today, except that a command the code gate passed is reused at the last gate under criterion 1. The seconds a run spends in verification commands and the number of starts are readable from its records, and the report of a run states them.

Generated files: stamps, `authoring.json`, the diagram and the outcome revision are renewed by the regeneration step or by the operator at merge; version numbers and change-note ids are assigned at merge. The package is temperspec 0.9.0 and unreleased, so the change adds one note, with a human `line` of at most 25 words and a `group`, to `plugins/temperspec-tgraph/changes/0.9.0.json`. No criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`. Existing assertions change only where they pin the order of the regeneration unit (criterion 3) or a second start of a passed command at the last gate (criterion 1); each is listed in the report with its reason, and a change to any other existing assertion is a finding.

Verify: `cd plugins/temperspec-tgraph && python -m pytest tests/test_temperspec.py tests/test_regeneration.py tests/test_regeneration_records.py tests/test_outcome_pause.py tests/test_outcome_pause_run.py tests/test_code_base.py tests/test_package_neutrality.py` with each test file the run creates, and `cd plugins/temperspec-tgraph && ruff check .`.

## Proposed design (not binding)

- `_run_commands` passes `leave_out` with the run's notes: the task notes and review notes the package writes after the code gate. The list is a constant of the package built from the task id, never a glob over the workspace.
- Regeneration before the code gate's commands: either the regeneration unit moves ahead of the code gate, or the code check runs the declared regenerations first and the unit keeps the commit. The spec states which, and what a thread that started on the older order does at a resume.
- Criterion 4 reads the digest and the list of commands that the engine now records for a check, compared at the last gate with the code gate's last passing record.

## Out of scope

- Any change to the engine (`r3e` landed it).
- Running a gate's commands in a pipeline outside the machine (#535).
- A verification command that did not finish at a gate: what it is reported as and where the run goes (a separate request, the remaining part of #189).
- The traceability matrix (`q6b`) and the form-only checks (`q5b`).

Likely files: `workflow/temperspec/checks.py` (`_run_commands`, the code check, `ts-verify`), `workflow/temperspec/regeneration.py`, `workflow/temperspec/__init__.py` (the order of the units), `blueprint.json` if it is generated from it, `docs/specs/code.spec.md`, `outcome-gate.spec.md`, `regeneration.spec.md`, `code-join.spec.md`, tests, one change note.

Must not run beside a run that edits `workflow/temperspec/checks.py`, `__init__.py` or `outcome.json` of the package (`q6b`, `q5b`, `h2a2`, the request that makes `ts-rev-blockers` check-verified). May run beside an engine-only run.

After it lands (outside the run): the suite starts and the seconds in suites per thread are counted over the next 10 runs against the table above and stated on #189 and #277.
