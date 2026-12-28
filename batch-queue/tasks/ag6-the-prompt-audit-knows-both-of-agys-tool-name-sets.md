The prompt audit knows both sets of tool names the Antigravity executor uses, so that a prompt for an `antigravity` step that names a real tool is not flagged as naming an unknown one, and a name in neither set still is (issues: #342; parent #91, #35)

Ready (2026-12-28), small, one run, target 12 USD. ENGINE (generic), `plugins/tempergraph`: no workflow, unit or criterion of a package is named in source or tests; fixtures are made by the tests.

Start note (operator, 2026-12-28; written by an agent, no decision of the owner is quoted except: `agy` may be used, with Gemini models only, and the Antigravity work is one of the three streams now). The change that records the two sets landed on the integration branch before this run starts (request `ag5`, issue #86): the executor's capability table says which set each of its entries uses, with a mapping where both name one action, and the spec of the executor says the same. Today the audit's rule `tool-name-unknown` takes its known names from that table's tool map. Nothing launches `agy` in this change. Spec first (`prompt-audit.spec.md`). If a criterion conflicts with an accepted decision record, the run stops and asks, naming the record. No other stop is expected.

Known to bear on it, read before the plan: issue #342 whole; `prompt-audit.spec.md` (the rule `tool-name-unknown` and the prompt lint `lint-tool-name-foreign` it defers to); `executor-antigravity.spec.md` and `executor-antigravity-tools.spec.md` (the two sets, the mapping, the never-granted list); the research note `antigravity-cli-headless.rsrch.md`; the code `audit/` (the rule and where it reads known names), `executors/capabilities.py` (`ANTIGRAVITY`); the tests that name `tool-name-unknown`.

## Acceptance criteria

1. For a step whose executor is `antigravity`, `tool-name-unknown` passes a prompt that names a tool of either set (the names of permission actions in steps and hooks, and the names of `init.tools`), and flags a name in neither set, naming it.
2. A name on the executor's never-granted list is not passed as a usable tool name: the audit either flags it with its own reason or the spec says why it is passed, in one place.
3. The audit of a `claude` step is unchanged: the same prompts give the same findings before and after.
4. The known names come from the executor's own declaration, not from a list the audit keeps: a name added to or removed from the table changes what the rule accepts with no change to the audit's code.
5. `prompt-audit.spec.md` states the rule for an executor with two sets of names, as a behaviour with an acceptance criterion a test can decide.
6. Tests, generic and model-free, each failing at the base: a prompt naming a permission-action name, one naming an `init.tools` name, one naming a name in neither, one naming a never-granted tool, a `claude` prompt unchanged, and a table changed by the test that changes what the rule accepts. No test starts a live model session or pins a fixed change note id.
7. Every changed behaviour has a spec behaviour with an acceptance criterion a test can decide; ids are numbered on with each spec's own prefix; each spec stays within 30,720 bytes and 400 lines.

The fails-on-the-base proof is made at the landing review; no criterion asks a step to run a test at the base.

Version and notes: the integration branch holds the unreleased engine 0.14.0; one note in `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.14.0.json`, next free id read at the run's base, written for a user: the prompt audit accepts both of the Antigravity tool's sets of tool names; the executor still cannot be chosen; its `line` within 25 words and 200 characters.

Verify: the repository's declared commands for the engine (`tempergraph.commands.json`), and `python .github/check-versions.py --base origin/main --head HEAD`.

## Out of scope

Which set of names the model itself sees (P-AG-11 in #87) and the tools block of a rendered prompt (#91); launching the tool (`ag4`); any model choice.

Likely files: `audit/` (the rule), `prompt-audit.spec.md`, tests, one change note.

Must not run beside: a run that edits `executors/capabilities.py`, an `executor-antigravity` spec or `prompt-audit.spec.md` (`ag4`).
