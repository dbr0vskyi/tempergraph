A traceability matrix built by a program says which collected test proves which acceptance criterion and how the test enters the code, and temperspec's gates read that fact where they now read an id typed in a file (issue: #426, slice `q6b`)

Ready (2026-12-04). PACKAGE (temperspec), `plugins/temperspec-tgraph`. Owner decisions of 2026-12-04: D2 (the first step of delegation is the per-requirement reading before the code gate), G5 (the code judge reads the specs that own the components the change touches, bounded by a count) and G3 (third change: the traceability matrix and the cross-checks). This request is the slice `q6b`, split before launch on 2026-12-10 (rule 16): it holds the traceability matrix only. The readers before the code gate are the separate request `q6a` (its run is paused at plan: the readers need an engine capability first, a question open with the owner): nothing of the readers is built, asked about or graded here, and their absence is not a finding. `q5a` has landed (trunk `8ecacc74d`): 27 criteria that stated facts of the package left the gates; discovery counts the criteria again on the base.

Generic first (owner, 2026-12-04; `HANDOVER.md`, "Decided 2026-12-04, gates and delegation"): nothing specific to one workflow is built into the engine. This request is PACKAGE (`plugins/temperspec-tgraph`): it changes one workflow's own criteria, checks, briefs and units and asks nothing of the engine that names this workflow. Where it needs something the engine does not do, it stops and states the need in workflow-neutral terms (EWB-B6, EWB-B7; record `the-engine-names-no-workflow`), as `h4` (#420) asks of discovery.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Name the record or spec behaviour that owns the constraint, and say whether its stated reason applies. Known to bear on it: GRD-B2 (no judge session starts a child; unchanged here, the readers are a unit before the gate), IRV-B3 to IRV-B6 (what the independent review's reader is given), the package's accepted record `ts-spec-sync`.

## Measured

- The code judge grades alignment with every behaviour of every edited spec, among 29 criteria, from a median of 6 file reads in 36 seconds (33 first-attempt sessions; 0.3 USD).
- `ts-code-related` fired 18 times in 118 judgements; 11 of the 18 blocks say the judge had not read the related specs. In 39 of the 59 blocker records of its four value criteria the judge's block was about its own reading.
- The related specs are selected by links between specs and the plan, at most 40 (`checks.py`, `_related`); no program selects the specs that own the files the change touched, and requirements are handed over as file paths, not by id and statement.
- 46 of 59 landing fixes passed every gate, 29 of them the code gate. 27 were a mismatch between two artifacts both in the repository: 11 code or text against a written requirement, 16 a test against the requirement it cites (12 tests that bypass the real path, 4 that prove the wrong thing).
- `ts-phs-proof` and `ts-code-proof` ask that a file carry a criterion's id: 16 fires fixed by typing an id, 3 passed with the id in a comment of a file that is not a test.
- A reading session of the existing map costs 0.2 USD and 0.5 min (median); a change that touches 20 behaviours would cost about 2 to 3 USD of readers (estimated).

## Acceptance criteria

1. A traceability matrix is built by a program and checked: each added or changed acceptance criterion of the task maps to the spec behaviour it belongs to and to a collected test that is not skipped, with how the test enters the code (through a public entry or around it).
2. A criterion with no such test is a finding of the check that names the criterion; a test that goes around the public entry is listed for the code verdict, which answers it.
3. `ts-phs-proof`, `ts-code-proof` and `ts-traced` read the matrix's fact where the test collection can be read, and no longer pass on an id typed in a comment or in a file that is not a test. The three cases recorded under "Measured" (an id in a comment of a file that is not a test) fail under a must-fail fixture; a real test that carries its criterion passes under a must-pass fixture.
4. The test collection is read through a declared command of the repository; where a repository declares none, the three criteria behave exactly as today, proven by an existing test, and the hand-off says the matrix was not built and why. A run on the quick lane is given exactly what it is given today.
5. The matrix is an artifact of the run a person can read (which criterion, which behaviour, which test, how it enters), written by the program and never by a step; the time the program adds is recorded per run.

Generated files: stamps, `authoring.json`, the diagram and the outcome revision are renewed by the regeneration step or by the operator at merge; version numbers and change-note ids are assigned at merge. No criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`. The package is used on other repositories: no prompt, brief, rule file, check or fixture names a spec, record, behaviour id or folder of a particular repository (`tests/test_package_neutrality.py`).

Verify: `cd plugins/temperspec-tgraph && python -m pytest tests/test_temperspec.py tests/test_temperspec_generated.py tests/test_package_neutrality.py tests/test_independent_review.py` with each test file the run creates, and `cd plugins/temperspec-tgraph && ruff check .`.

## Proposed design (not binding)

Checked: `workflow/temperspec/__init__.py` (the two reading maps), `checks.py` (`_related`, the code check's evidence), `judges/code.md`, `review.py` (`write_inputs`); package specs `code.spec.md`, `code-join.spec.md`, `parallel-reading.spec.md` (PRL-B6, PRL-B7), `read-gap.spec.md`, `judge-reading.spec.md`, `independent-review.spec.md` (IRV-B3 to IRV-B6, IRV-B20), `architectural-behaviours.spec.md` (ABH-B13), `overview.spec.md`; engine `map-unit.spec.md` (MAP-B9 to MAP-B12), `independence-guard.spec.md` (GRD-B1, GRD-B2), `judge-and-verdict.spec.md` (JDG-B11); `drafts/gate-design-guidance.md` (section 3A, rules `x-*`) and `drafts/subagents-in-steps-and-judges.md` (R3, points 3 and 4). Discovery may choose otherwise and says why.

- How `h1` fits: `h1` (#418) asks that tests go through the real path; the matrix's `enters_through` is the fact its judge criterion reads.
- Criterion 3 replaces the sign with the fact in `ts-phs-proof`, `ts-code-proof` and `ts-traced` (the id typed in a file) where the test runner's collection can be read; the package is used on repositories with other test runners, so the collection is read through a declared command of the repository and the criterion is not applicable where none is declared.
An accepted record is never rewritten: pointer or superseding record only, or ask the owner.

## Out of scope

The readers before the code gate and their hand-over to the verdict (`q6a`); delegation in the executor interface (`e1`, `e2`); discovery's readers (`e3`); plan rows as data; the independent review's input (`i307b`); what a test must do to go through the real path (`h1`).

Likely files: `workflow/temperspec/__init__.py`, `checks.py`, `specfmt.py`, a new prompt for the reader, `judges/code.md`, `outcome.json`, `code.spec.md`, `code-join.spec.md`, a new spec for the reading before the code gate, tests; the version files and one change note.

Must not run beside: a request that edits the package's `__init__.py`, `checks.py` or `outcome.json` (`h1`, `h2a` unless its engine part is the one live, `q5`, `q7`, `e3`, `i287`, `i307b`, `i134j`, `r1-discovery`, `r3-suite-reuse`, `h4`, `h3`, `i83b`, `i83c`, `i203b`, `m2`, `r2`, `r4`, `r5`, `r6`), `judges/code.md` or `code.spec.md` (`i291`), the review's files (`i206b`, `h2b`). May run beside an engine-only run. Expected lane: standard.

After it lands: landing fixes that are a test that does not prove the requirement it cites are counted over the next 10 runs against 16 of 59, and stated on #426 and on #277 (outside the run).

Order: after `q5a` (landed). The engine on trunk is 0.12.0 and temperspec 0.9.0, both unreleased: the change adds one note, with a short human `line` of at most 25 words and a `group`, to `plugins/temperspec-tgraph/changes/0.9.0.json`; its id is assigned at merge. Existing tests that pin a pass on an id typed in a comment change with criterion 3 and are listed in the report with the reason; a change to any other existing assertion is a finding.
