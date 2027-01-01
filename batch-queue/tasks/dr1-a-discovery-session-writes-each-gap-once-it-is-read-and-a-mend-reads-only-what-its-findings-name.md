# A discovery session writes each gap's documents once that gap is read, and a mend reads only what its findings name

Ready (2027-01-01), stream C (a fix of a loop-found cause), TEMPERSPEC package, `plugins/temperspec-tgraph`. Medium size, one run, target 25 USD.

Start note (operator, written by an agent; no decision of the owner is quoted except that on 2026-12-31 the owner asked for the loop issues observed and confirmed to be fixed). Issue #767. Evidence:

- Cause analysis `8c9c5f828450`, recorded 2027-01-01 on engine `0.14.0` at confidence 0.7, covers cluster `763bfe1f9e61ad11` (`discovery`, `idle_burn`, 198 threads). `tempergraph improve show temperspec 8c9c5f828450` gives the analysis.
- **Main cause:** one discovery session re-reads every gap's documents and code and re-confirms each supplied finding. Nothing bounds what it opens, and no order has a gap's documents written before the next gap is read. So the first workspace write follows whole specs, rule files, the capability list, earlier hand-offs and checker source, and every later call replays that context.
- **Sub-causes:**
  1. A retry or a send-back re-runs the whole procedure.
  2. The limits and literal forms the gate checks are not stated, so sessions read the checks' source.
  3. The capability list and other tasks' hand-offs are opened whole.

The analysis offers three candidate changes. They are one reading, not a design this request asks for.

Known to bear on it, read before the plan:
- #767, #134, #316 and #523;
- `prompts/discovery.md` and `prompts/discovery_short.md`;
- `docs/specs/discovery.spec.md`, `discovery-short.spec.md` and the spec that owns the prompt pins (search for the pinned-sentence tests);
- `rules/task-notes.rule.md` (hand-off form) and the fill-in templates;
- the discovery checks in `workflow/temperspec/checks.py`, and the check preview of step 11;
- the decision records that bind prompts and pins (search `docs/decisions/` for `prompt` and `pin`).

## Acceptance criteria

1. A discovery attempt after the first, or a session after a later gate sent the run back, reads the failing findings or the send-back reason, starts from the hand-off and documents already written and the places named, and mends them in place. It reads beyond them only what a named finding needs, and does not read again the gaps no finding names.
2. A first discovery session can write a gap's documents once that gap is read, without first reading every other gap. A gap that depends on another is read with it. A supplied finding is confirmed by reading the place it cites.
3. A discovery session can learn every limit and literal form the discovery gate's checks apply (sizes, counts, fixed words and forms of the hand-off and documents) without opening the checks' or parsers' source. A test compares each stated number with the value the check uses, so a change to either fails the test.
4. A discovery session can find a capability in the capability list, and the hand-off's form, without opening the whole list or another task's hand-off.
5. Every sentence the package's tests pin in `prompts/discovery.md` and `prompts/discovery_short.md` stays word for word; the pin tests pass unchanged. `discovery_short.md` changes only where the same rule applies to it.
6. Each added rule is a behaviour of the spec that owns discovery, with an acceptance criterion. It is proven by a prompt-content test that cites the criterion's id and fails when the rule's sentence is removed. Ids are numbered on with the spec's own prefix; each spec stays within 30,720 bytes and 400 lines.
7. The workflow's free check suite (`tempergraph evals run temperspec --kind check`) passes, and `tempergraph author verify plugins/temperspec-tgraph` passes on the branch.

Version and notes: one note in the package's changes file of the unreleased version (next free id read at the run's base), written for a user. It says discovery now writes each gap's documents as it goes, and a retry mends only what its findings name. The line stays within 25 words.

Verify: the package's declared commands: with `-n 0`, the `plugins/temperspec-tgraph/tests` files the run adds and touches, the discovery prompt and pin tests, `test_spec_form.py`, `test_spec_budget.py`, `test_release_content.py` and `test_docs.py`; `tempergraph evals run temperspec --kind check`. The operator renews the stamp with `tempergraph author verify plugins/temperspec-tgraph` at landing.

## Out of scope

- Splitting the discovery gate (#134), routing to the short visit (#316), the step's effort or model (#523), and child workers (#429).
- The engine, and the discovery checks themselves, beyond reading their values for the test of criterion 3.
- A live trial run. The loop's sightings of the cluster are counted after the change lands.

Must not run beside: nothing known. op2 and rd1 change the engine; ua2 is landing in `improve/analysis.py`.

Likely files (under `plugins/temperspec-tgraph/`): `prompts/discovery.md`, possibly `prompts/discovery_short.md`, `docs/specs/discovery.spec.md`, `tests/test_discovery_*.py` or a new prompt-content test, the changes file.
