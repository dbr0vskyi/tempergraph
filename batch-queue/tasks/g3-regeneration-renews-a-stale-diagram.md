A run that changes a workflow package's shape finishes its regeneration with no operator: the regeneration a repository declares for a package renews the package's diagram with its stamp and its authoring record, and a package that is wrong in another way still fails (issue: #430; related #203, #313, #259, #392)

Ready (2026-12-04). Slot 2, after `g2`. ENGINE (generic), `plugins/tempergraph`: the behaviour is stated for any workflow package and proven with an engine fixture package that names no workflow. One proof is PACKAGE (`plugins/temperspec-tgraph`, its regeneration unit, criterion 2); the package relies on the engine's model-free verification of a package and on nothing that names it.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Name the record or spec behaviour that owns the constraint, and say whether its stated reason applies.

Known to bear on it, read before the plan:

- `blueprint-and-scaffold.spec.md`: SCF-B18 (the rungs run in order and the ladder stops at the first failing one), SCF-B16 (the generated tests of rung 4 assert that the diagram matches the spec by digest), SCF-B21 (rung 10 runs the stamp). `workflow-upgrade.spec.md`: the stamp's last verification writes `diagram/model.json` and `diagram/workflow.md` (V7), only after the ones before it passed. These spec behaviours are the run's to change where the need asks for it.
- The engine record `check-an-authored-workflow-model-free-then-by-one-consented-trial` names the ladder's order in its Decision; its status in `docs/adr/README.md` is `proposed`. Discovery reads it and says whether the order of rungs is part of what it decides.
- The package record `the-regenerations-of-a-repository-are-declared-beside-its-commands` and `regeneration.spec.md`: a regeneration is one command with its inputs and outputs (RGN-B3), no step session runs a regeneration command (RGN-B1, RGN-B16), an output is never an input of its own regeneration (RGN-B7), a failed pass leaves the workspace unchanged (RGN-B12). These stay.

## Measured

Engine 0.11.0, trunk `36bd95cc`:

- `tempergraph.regenerations.json` declares for each of the three workflow packages the command `tempergraph author verify plugins/<package> --json` with the outputs `stamp.json`, `authoring.json`, `diagram/model.json` and `diagram/workflow.md`.
- `author/verify.py`: `RUNGS` has `generated_tests` as rung 4 and `stamp` as rung 10; rungs 2 to 7 are chained, so a failed rung ends the ladder. Rung 4 runs every package self-test; the first is `diagram_current` (`package/selftest.py`), which fails with `selftest-diagram_current` when `diagram/model.json` does not match the spec's digest. The diagram is written in one place only, the stamp's last verification (`package/stamp.py`, "V7 diagram"), which rung 10 calls.
- So the declared command renews the stamp and the authoring record while the shape is unchanged, and exits 2 whenever the shape changed. The finding's remedy names `tempergraph upgrade-check <workflow> --stamp`, which no step session may run and no regeneration declares.
- Example (one workflow): thread `temperspec/m2` (#392) changed the back targets of one gate. Its regeneration check failed twice on `selftest-diagram_current`; the run paused 3 times on this one cause and its review sent it back to the plan once; an operator settled it outside the run with the two commands above (commit `77f7e0ce`, 4 files). 3 of the run's 5 operator answers.

## Acceptance criteria

1. For a workflow package whose stamp and diagram were current and whose shape was then changed, the regeneration that a repository declares for the package ends with exit 0 with no other command run by hand, and leaves `diagram/model.json` and `diagram/workflow.md` matching the changed shape, with the stamp and the authoring record renewed. An engine fixture package that names no workflow proves it.
2. A run that changes a package's shape passes its regeneration unit with no pause and no operator action, and the unit's commit holds the four renewed files: a stand-in run of the regeneration unit on a fixture repository proves it, with the engine source the fixture declares.
3. A package that is wrong in another way still fails its declared regeneration, each with its own finding and with no stamp written: a failing self-test other than the diagram's currency, an audit error, and a difference from the blueprint.
4. A stale diagram that was committed without regeneration is still reported by a check that writes nothing (the package's generated test of diagram currency), and the finding names a remedy its reader can carry out: in a run, the regeneration; outside one, a command a person may run.

The specs state the behaviour within their byte budgets, each new test carries the id it proves, nothing in the engine names a workflow, and the test files named below and `ruff` and `mypy` pass.

Generated files: stamps, `authoring.json`, the diagram and the outcome revision are renewed by the regeneration step or by the operator at merge, never by a task row; version numbers and change-note ids are assigned at merge. No criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_scaffold.py tests/test_stamp.py tests/test_workflow_packages.py` with each test file the run creates, `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`; `cd plugins/temperspec-tgraph && python -m pytest tests/test_regeneration_run.py tests/test_regeneration_source.py tests/test_regeneration_declaration.py` with each test file the run creates, and `cd plugins/temperspec-tgraph && ruff check .`.

## Proposed design (not binding)

Checked: `blueprint-and-scaffold.spec.md` (SCF-B16, SCF-B18, SCF-B21), `workflow-upgrade.spec.md` (the stamp's verifications), `workflow-package.spec.md` (PKG-AC7: the content digest does not cover `diagram/`); package `regeneration.spec.md` (RGN-B1 to RGN-B20), `regeneration-failures.spec.md` (RGF-B3: a report of the engine's two commands makes one finding for each failure); `author/verify.py`, `package/selftest.py`, `package/stamp.py`, `tempergraph.regenerations.json`. Discovery may choose otherwise and says why.

Two ways, and what each needs:

| Way | What it needs | What to watch |
|---|---|---|
| The verification renews the diagram before it tests its currency, or does not test currency in a call that will stamp | a change of `author verify` and of SCF-B16 or SCF-B18; criterion 4 then needs a way to check that writes nothing | a failed ladder must not leave a renewed diagram beside an old stamp outside a run (in a run RGN-B12 restores the workspace) |
| The repository declares a command that renews the diagram ahead of the verification | a change of `tempergraph.regenerations.json` for each package (two entries in order, or another command), no engine source change | the finding's remedy and RGF-B3 must still read the report of whichever command failed; a repository elsewhere with the old declaration keeps the fault |

The first serves every repository that declares the documented command; the second serves this repository only. Either way the finding of `diagram_current` should name a remedy that exists for its reader (criterion 4).

An accepted record is never rewritten: pointer or superseding record only, or ask the owner.

## Out of scope

The code gate reading generated files before the regeneration unit (#313); which engine a regeneration runs on (#259, landed as `python_path`); the outcome revision's renewal; the diagram's content or drawing; the rungs that need a model (8 and 9).

Likely files: `author/verify.py`, `package/selftest.py`, `package/stamp.py`, `blueprint-and-scaffold.spec.md`, `workflow-upgrade.spec.md`, `tests/test_scaffold.py`, `tests/test_stamp.py` or a new test file; on the second way `tempergraph.regenerations.json` and the package's `regeneration.spec.md`; package `tests/test_regeneration_run.py` or a new test file; the version files and one change note per plugin changed.

Must not run beside: a request that edits `author/verify.py`, `package/selftest.py`, `package/stamp.py` or `blueprint-and-scaffold.spec.md` (`i206b`, `i256`, `i296`, `i228a`); on the second way also `tempergraph.regenerations.json` or the package's `regeneration.spec.md` (`i203b`, `i83c`, `r2`, `r3-suite-reuse`). It shares no file with `g2`, `q8`, `h2a`, `h1`, `q5`, `q6` or `q7` and may run beside each. Expected lane: standard.

After it lands: pauses and trips back whose cause is `selftest-diagram_current` at a regeneration are counted over the next 5 runs that change a package's shape, against 3 pauses and 1 trip back in `m2`, and stated on #430.

Order: slot 2, after `g2`; it is the request slot 2 takes while `h2a` is live in slot 1.
