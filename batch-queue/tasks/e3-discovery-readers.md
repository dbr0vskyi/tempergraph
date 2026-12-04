temperspec's discovery step hands the confirming reads of each gap to read-only child workers and writes from their findings, kept only if a before-and-after trial shows it cheaper and no worse (issue: #429)

DRAFT (2026-12-04): not launched until `e1` and `e2` have landed and its open questions are answered. PACKAGE (temperspec), `plugins/temperspec-tgraph`. Owner decision of 2026-12-04: D2 (discovery's readers are the third step of delegation). Source: `drafts/subagents-in-steps-and-judges.md` (request R3, points 1, 2 and 5; finding F10).

Generic first (owner, 2026-12-04; `HANDOVER.md`, "Decided 2026-12-04, gates and delegation"): nothing specific to one workflow is built into the engine. This request is PACKAGE (`plugins/temperspec-tgraph`): it changes one workflow's own criteria, checks, briefs and units and asks nothing of the engine that names this workflow. Where it needs something the engine does not do, it stops and states the need in workflow-neutral terms (EWB-B6, EWB-B7; record `the-engine-names-no-workflow`), as `h4` (#420) asks of discovery.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Name the record or spec behaviour that owns the constraint, and say whether its stated reason applies. Known to bear on it: PRL-B6 (reading sessions only read), the package's accepted record `short-discovery-visit`, and `r1-discovery` (#316, proportional discovery), which changes the same step.

## What the engine gives, and what it does not yet

Does not exist yet: delegation declared on a unit with its guarantees (`e1`) and the engine-provided form that every executor has (`e2`). This request declares child kinds and bounds only; it names no executor and no tool, and it is not started before both have landed.

## Open questions

1. `r1-discovery` (#316) and #224 (method skills, piloted in discovery with a before-and-after trial) change the same step. Which lands first, and is the trial of this request run on the step as they leave it? Recommended: after `r1-discovery`; one trial design shared with #224.
2. The trial: which tasks, how many, and what counts as "no worse" for the gate's first-attempt pass rate. Recommended: the same tasks before and after, at least 8, from the recorded runs.

## Measured

64 first-attempt discovery sessions on one machine (F10): median wall time 25.6 min, cost 6.1 USD, 178 turns; 16.7 min (66 %) before the first write; context at the first write 320k tokens, at the peak 435k; 23.4 M cache-read tokens a session, about 13 M of them from writing calls that re-read the context. The reading map before it: 10 items a run, 0.5 min and 0.2 USD each. Discovery still makes about 144 read and search calls of its own. The effect of readers on time and cost is inferred from token volumes; no session was run with children.

## Acceptance criteria (draft)

1. The discovery step hands the confirming reads of each gap to read-only child workers and writes from their findings; a behaviour still rests only on a claim confirmed in the file it names, with path and lines.
2. On the same tasks, discovery's wall time, cost and context at its first write are lower than before (medians 25.6 min, 6.1 USD, 320k tokens) and its gate's first-attempt pass rate is not; the trial's figures are recorded for each implementation that ran.
3. If the trial does not show it, the change is not kept, and the figures are stated on the issue.
4. The package declares child kinds and bounds only: it names no executor and no tool, and the run completes on any executor the engine accepts for it.

Generated files: stamps, `authoring.json`, the diagram and the outcome revision are renewed by the regeneration step or by the operator at merge; version numbers and change-note ids are assigned at merge. No criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`. The package is used on other repositories: no prompt, brief, rule file, check or fixture names a spec, record, behaviour id or folder of a particular repository (`tests/test_package_neutrality.py`).

Verify: `cd plugins/temperspec-tgraph && python -m pytest tests/test_temperspec.py tests/test_temperspec_generated.py tests/test_package_neutrality.py tests/test_architectural_discovery.py` with each test file the run creates, and `cd plugins/temperspec-tgraph && ruff check .`.

## Proposed design (not binding)

Checked: `prompts/discovery.md` (procedure step 2), `workflow/temperspec/__init__.py`, package specs `discovery.spec.md`, `parallel-reading.spec.md`, `read-gap.spec.md`; `drafts/subagents-in-steps-and-judges.md` (options A to D). Discovery may choose otherwise and says why.

- One reader kind, read-only, on the tier of the existing reading step; the writing session starts writing below about 100k tokens of context.
- A second trial with the native form on the same executor shows what the native form saves; both are recorded by the name of the implementation that ran.

An accepted record is never rewritten: pointer or superseding record only, or ask the owner.

## Out of scope

The per-requirement reading before the code gate (`q6`); the engine's capability (`e1`, `e2`).

Likely files: `workflow/temperspec/__init__.py`, `prompts/discovery.md`, a reader's brief, `discovery.spec.md`, `parallel-reading.spec.md`, `outcome.json`, tests; the version files and one change note.

Must not run beside: a request that edits the package's `__init__.py`, `prompts/discovery.md`, `discovery.spec.md` or `outcome.json` (`q5`, `q6`, `q7`, `r1-discovery`, `h4`, `i287`, `i307b`, `m2`). Expected lane: standard.

Order: slot 1, after `e2`.
