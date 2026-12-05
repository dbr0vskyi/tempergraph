temperspec: a hand-off that states an assumption, a default or another value for a question the owner answered fails the discovery check, and the discovery briefs say that the answers are given, not a file to open (issue: #287, package part)

Ready when `i287a-answers-reach-sessions` has landed (2026-12-05). Slot 1, at the place `i287` had: after `rel1-releases-follow-tags`, before `r1-discovery`. PACKAGE (temperspec), `plugins/temperspec-tgraph`. This file is the package part of `i287.md`, split by that file's own split rule (rule 16).

Generic first (owner, 2026-12-04; `HANDOVER.md`, rule 18): this request is PACKAGE. It relies on one generic engine capability, which does not exist until `i287a` lands: the answers of an ask unit reach a later step and its judge in a form the session can read. It also relies on the check contract as it is (a check reads the answers file, which the check process can open). Where it needs something else of the engine, it stops and states the need in workflow-neutral terms.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Name the record or spec behaviour that owns the constraint, and say whether its stated reason applies. Known to bear on it: `owner-questions.spec.md` (OWQ-B9, OWQ-B10: discovery closes each owner decision on its answer, and on its default when it has no answer) and `ask-owner.spec.md`; both stay.

## Measured

- The discovery check accepts `Assumed:` for any question and does not compare the hand-off with the answers (`workflow/temperspec/checks.py`). In `temperspec/i306a` the hand-off recorded `U4: Assumed` for an answered question and the check and the judge accepted it; in `temperspec/d1` the run wrote the default into a decision record in place of the owner's answer and every gate passed it (comments on #287).
- The discovery brief calls what it is given "an answers file" (`prompts/discovery.md:17-19`); in 3 threads of 2026-12-04 and 2026-12-05 every discovery session tried to open it and was refused (12 refused reads, #287).

## Acceptance criteria

1. A hand-off or note that states an assumption, a default or a different value for a question the owner answered fails the step's own check with a finding that names the question; a question the owner did not answer may still be recorded as assumed. Must-fail fixtures for both cases and a must-pass fixture, with records as a run writes them.
2. The discovery brief and its judge's brief say what the session is given (each question's name and answer, and the names answered by a default) and tell no session to open a file outside its workspace: a fixture of the rendered prompt of the step and of its judge, after an answered pause, holds the answer and no path under the state root.
3. The package's specs state the behaviour within their byte budgets, each new test carries the id it proves, and the package test files named below and `ruff check .` pass.

Generated files: stamps, `authoring.json`, the diagram, the outcome revision and the installed copies of the rule files and templates are renewed by the regeneration step or by the operator at merge, never by a task row; version numbers and change-note ids are assigned at merge. No criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`. The package is used on other repositories: no prompt, brief, rule file, check or fixture names a spec, record, behaviour id or folder of a particular repository (`tests/test_package_neutrality.py`).

Verify: `cd plugins/temperspec-tgraph && python -m pytest tests/test_owner_pause.py tests/test_intent_and_uncertainties.py tests/test_package_neutrality.py` with each test file the run creates, and `cd plugins/temperspec-tgraph && ruff check .`.

## Proposed design (not binding)

Checked: `workflow/temperspec/checks.py`, `prompts/discovery.md`, `judges/discovery.md`, `owner-questions.spec.md`, `ask-owner.spec.md`, `discovery.spec.md`. Discovery may choose otherwise and says why.

- The check compares each `Owner:` and `Assumed:` line of the hand-off with the answers file.
- The brief's sentence on the answers is reworded to what `i287a` delivers.
- An accepted record is never rewritten: pointer or superseding record only, or ask the owner.

## Out of scope

How the engine delivers the answers (`i287a`); an answer that defers criteria and does not reach the independent review (#359).

Likely files: the package's `workflow/temperspec/checks.py`, `prompts/discovery.md`, `judges/discovery.md`, `docs/specs/discovery.spec.md` or `owner-questions.spec.md`, the check fixtures; tests; the version file and one change note.

Must not run beside: a request that edits the package's `checks.py`, `discovery.spec.md`, `prompts/discovery.md` or `judges/discovery.md` (`h2a` unless its engine part is the one live, `d3`, `h1`, `q5`, `q6`, `q7`, `q8`, `h4`, `h3`, `e3`, `i307b`, `i134j`, `r1-discovery`, `r3-suite-reuse`, `i83b`, `i83c`, `i203b`, `r2`, `r4`, `r5`, `r6`, #441). May run beside an engine-only run. Expected lane: quick if within the limits.

Order: slot 1, after `rel1-releases-follow-tags` and before `r1-discovery`, and only when `i287a` has landed.
