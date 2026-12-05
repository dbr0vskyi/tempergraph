Before temperspec's code gate decides, each group of requirements is read against the code on its own by read-only readers, a generated traceability matrix says which test proves which criterion, and the one code verdict is given both (issue: #426)

Ready (2026-12-04). PACKAGE (temperspec), `plugins/temperspec-tgraph`. Owner decisions of 2026-12-04: D2 (the first step of delegation is the per-requirement reading before the code gate), G5 (the code judge reads the specs that own the components the change touches, bounded by a count) and G3 (third change: the traceability matrix and the cross-checks). Split before launch if triage finds it too large (rule 16): `q6a` (criteria 1 to 3), `q6b` (criterion 4); criterion 5 holds for both. It starts when `q5` has landed.

Generic first (owner, 2026-12-04; `HANDOVER.md`, "Decided 2026-12-04, gates and delegation"): nothing specific to one workflow is built into the engine. This request is PACKAGE (`plugins/temperspec-tgraph`): it changes one workflow's own criteria, checks, briefs and units and asks nothing of the engine that names this workflow. Where it needs something the engine does not do, it stops and states the need in workflow-neutral terms (EWB-B6, EWB-B7; record `the-engine-names-no-workflow`), as `h4` (#420) asks of discovery.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Name the record or spec behaviour that owns the constraint, and say whether its stated reason applies. Known to bear on it: GRD-B2 (no judge session starts a child; unchanged here, the readers are a unit before the gate), IRV-B3 to IRV-B6 (what the independent review's reader is given), the package's accepted record `ts-spec-sync`.

## What the engine gives, and what it does not yet

- Exists, and is all this request relies on: a concurrent map of read-only sessions whose items a program extracts from an earlier unit's artifact, each item gated on its own, with one joined check (MAP-B9, MAP-B10, MAP-B12), as the package's reading step before discovery uses; a later unit's prompt reading the items' values (record `a-template-after-a-map-reads-its-items-values-one-line-each`); a check's evidence handed to the gate's judge "to be taken as given" (JDG-B11, CHK-B14).
- Does not exist, and is not asked for here: delegation as a capability of the executor interface (`e1`) and a gate's judgement by requirement run by the engine (`e2`, draft). When `e2` exists, this unit is its first candidate; nothing here waits for it.
- If discovery finds that the map cannot do what a criterion needs (for example items from a program's output and not from an artifact), it stops and states the need in workflow-neutral terms.

## Measured

- The code judge grades alignment with every behaviour of every edited spec, among 29 criteria, from a median of 6 file reads in 36 seconds (33 first-attempt sessions; 0.3 USD).
- `ts-code-related` fired 18 times in 118 judgements; 11 of the 18 blocks say the judge had not read the related specs. In 39 of the 59 blocker records of its four value criteria the judge's block was about its own reading.
- The related specs are selected by links between specs and the plan, at most 40 (`checks.py`, `_related`); no program selects the specs that own the files the change touched, and requirements are handed over as file paths, not by id and statement.
- 46 of 59 landing fixes passed every gate, 29 of them the code gate. 27 were a mismatch between two artifacts both in the repository: 11 code or text against a written requirement, 16 a test against the requirement it cites (12 tests that bypass the real path, 4 that prove the wrong thing).
- `ts-phs-proof` and `ts-code-proof` ask that a file carry a criterion's id: 16 fires fixed by typing an id, 3 passed with the id in a comment of a file that is not a test.
- A reading session of the existing map costs 0.2 USD and 0.5 min (median); a change that touches 20 behaviours would cost about 2 to 3 USD of readers (estimated).

## Acceptance criteria

1. Before the code gate decides, each group of requirements is read against the code on its own, at the same time as the others, by a read-only session that is given the requirements by id and statement and nothing of the code step's reasoning: the task's acceptance criteria, the behaviours of each spec the run edited, and the behaviours of each spec that owns a component the change touches.
2. The groups are selected by a program, with a declared bound on how many specs and behaviours beyond the edited ones are read; what falls outside the bound is listed as not read, in the gate's record and in the run's hand-off.
3. A reader's mismatch names the requirement's id, the place in the code and the difference in one sentence. The findings are handed to the one code verdict as claims to verify; a requirement a reader found unmet cannot pass unseen: the verdict answers each, and its record holds one status per requirement read.
4. A traceability matrix is built by a program and checked: each added or changed acceptance criterion maps to the behaviour it belongs to and to a collected test that is not skipped, with how the test enters the code (through a public entry or around it). A criterion with no such test is a finding of the check; a test that goes around the public entry is listed for the verdict.
5. On a repository with no marked specs, and on a run that takes the quick lane, the code gate is given exactly what it is given today, proven by an existing test; the cost and the wall time the readers add are recorded per run.

Generated files: stamps, `authoring.json`, the diagram and the outcome revision are renewed by the regeneration step or by the operator at merge; version numbers and change-note ids are assigned at merge. No criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`. The package is used on other repositories: no prompt, brief, rule file, check or fixture names a spec, record, behaviour id or folder of a particular repository (`tests/test_package_neutrality.py`).

Verify: `cd plugins/temperspec-tgraph && python -m pytest tests/test_temperspec.py tests/test_temperspec_generated.py tests/test_package_neutrality.py tests/test_independent_review.py` with each test file the run creates, and `cd plugins/temperspec-tgraph && ruff check .`.

## Proposed design (not binding)

Checked: `workflow/temperspec/__init__.py` (the two reading maps), `checks.py` (`_related`, the code check's evidence), `judges/code.md`, `review.py` (`write_inputs`); package specs `code.spec.md`, `code-join.spec.md`, `parallel-reading.spec.md` (PRL-B6, PRL-B7), `read-gap.spec.md`, `judge-reading.spec.md`, `independent-review.spec.md` (IRV-B3 to IRV-B6, IRV-B20), `architectural-behaviours.spec.md` (ABH-B13), `overview.spec.md`; engine `map-unit.spec.md` (MAP-B9 to MAP-B12), `independence-guard.spec.md` (GRD-B1, GRD-B2), `judge-and-verdict.spec.md` (JDG-B11); `drafts/gate-design-guidance.md` (section 3A, rules `x-*`) and `drafts/subagents-in-steps-and-judges.md` (R3, points 3 and 4). Discovery may choose otherwise and says why.

- Shape: a read-only concurrent map before the code gate, like the reading map before discovery: one item per requirement group, each returning one findings value; the code judge's brief takes the findings as claims.
- How `i307b` fits: `i307b` (#307, slice 2) gives the independent review's reader the architectural behaviours the triage note lists, by id and statement, after the code gate. This request reads the edited and owning specs' behaviours against the code before the code gate. They are two readers at two places with one rule in common (requirements verbatim, nothing of the run's reasoning). They share `review.py`'s way of writing a requirements file and must not run side by side; whichever lands second reuses the first's extraction of a behaviour by id and statement. Nothing in `i307b` is replaced.
- How `h1` fits: `h1` (#418) asks that tests go through the real path; criterion 4's `enters_through` is the fact its judge criterion reads.
- Ownership of a component: there is no component-to-spec data today. Sources to weigh: each spec's "Does not own" and file lists, the overview's index. The bound: the guidance proposes 5 specs or 40 behaviours as a first figure.
- Criterion 4 replaces the sign with the fact in `ts-phs-proof`, `ts-code-proof` and `ts-traced` (the id typed in a file) where the test runner's collection can be read; the package is used on repositories with other test runners, so the collection is read through a declared command of the repository and the criterion is not applicable where none is declared.
- Readers on the tier of the existing reading step; a cheaper tier is a later question.

An accepted record is never rewritten: pointer or superseding record only, or ask the owner.

## Out of scope

Delegation in the executor interface (`e1`, `e2`); discovery's readers (`e3`); plan rows as data; the independent review's input (`i307b`); what a test must do to go through the real path (`h1`).

Likely files: `workflow/temperspec/__init__.py`, `checks.py`, `specfmt.py`, a new prompt for the reader, `judges/code.md`, `outcome.json`, `code.spec.md`, `code-join.spec.md`, a new spec for the reading before the code gate, tests; the version files and one change note.

Must not run beside: a request that edits the package's `__init__.py`, `checks.py` or `outcome.json` (`h1`, `h2a` unless its engine part is the one live, `q5`, `q7`, `e3`, `i287`, `i307b`, `i134j`, `r1-discovery`, `r3-suite-reuse`, `h4`, `h3`, `i83b`, `i83c`, `i203b`, `m2`, `r2`, `r4`, `r5`, `r6`), `judges/code.md` or `code.spec.md` (`i291`), the review's files (`i206b`, `h2b`). May run beside an engine-only run. Expected lane: standard.

After it lands: landing fixes that are a mismatch with a written requirement or a test that does not prove what it cites are counted over the next 10 runs against 27 of 59, with the readers' cost per run, and stated on #426 and on #277.

Order: slot 1, after `q5`.
