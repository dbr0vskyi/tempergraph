# Triage: ag6

## Task

`batch-queue/tasks/ag6-the-prompt-audit-knows-both-of-agys-tool-name-sets.md`: the prompt audit accepts the names of both of the Antigravity executor's tool-name sets in a prompt for an `antigravity` step, and still flags a name in neither (issues #342; parent #91, #35).

## Acceptance criteria

1. For a step whose executor is `antigravity`, `tool-name-unknown` passes a prompt that names a tool of either set (the names of permission actions in steps and hooks, and the names of `init.tools`), and flags a name in neither set, naming it.
2. A name on the executor's never-granted list is not passed as a usable tool name: the audit either flags it with its own reason or the spec says why it is passed, in one place.
3. The audit of a `claude` step is unchanged: the same prompts give the same findings before and after.
4. The known names come from the executor's own declaration, not from a list the audit keeps: a name added to or removed from the table changes what the rule accepts with no change to the audit's code.
5. `prompt-audit.spec.md` states the rule for an executor with two sets of names, as a behaviour with an acceptance criterion a test can decide.
6. Tests, generic and model-free, each failing at the base: a prompt naming a permission-action name, one naming an `init.tools` name, one naming a name in neither, one naming a never-granted tool, a `claude` prompt unchanged, and a table changed by the test that changes what the rule accepts. No test starts a live model session or pins a fixed change note id.
7. Every changed behaviour has a spec behaviour with an acceptance criterion a test can decide; ids are numbered on with each spec's own prefix; each spec stays within 30,720 bytes and 400 lines.

## Intent

- Goal: a prompt for an `antigravity` step that names a real tool of the executor is not reported as naming an unknown tool, and a made-up name still is, with the known names read from the executor's own declaration.
- In scope: the rule `tool-name-unknown` and where it takes its known names; the rule's statement in `prompt-audit.spec.md`; generic tests; one change note in the unreleased 0.14.0 changelog.
- Out of scope: which set of names the model itself sees (P-AG-11, #87) and the tools block of a rendered prompt (#91); launching the tool (`ag4`); any model choice; making the executor choosable; edits to `executors/capabilities.py` or the `executor-antigravity` specs (they landed with `ag5`).
- Assumptions:
  - A1: the two sets are recorded on the base as `ANTIGRAVITY_TOOL_SETS`, `ANTIGRAVITY_TOOL_PAIRS` and `ANTIGRAVITY_NEVER_GRANTED` in `executors/capabilities.py`, and the audit can read them without changing that file. If wrong: the run needs a change to a file the task says another run owns, and stops.
  - A2: "tool name in a prompt" means a backticked token, as the name reader of PRA-B6 finds it today. If wrong: the rule's reading of a prompt differs and PRA-B6 is touched.
  - A3: the second set is the step-side name of each pair (`read_file`, `write_file`, `run_command`), the only names seen so far in permission actions. If wrong: criterion 1's second set is wider than the table holds and the table, not the audit, changes.

## Existing documents

- `plugins/tempergraph/docs/specs/prompt-audit.spec.md`: PRA-B8 defines `tool-name-unknown` as rendered from prompt lint's `lint-tool-name-foreign` for a name in neither the executor's current tool map nor the view catalog; PRA-B3 has the `antigravity` scenario "use Grep" firing it; PRA-B6 is the shared name reader; no behaviour covers two sets of names or the never-granted list.
- `plugins/tempergraph/docs/specs/executor-antigravity-tools.spec.md`: AGT-B1 (tool map uses list names), AGT-B2 (pairs), AGT-B3, AGT-B4 to AGT-B9 (never-granted list); AGT-AC1 to AGT-AC4.
- `plugins/tempergraph/docs/specs/executor-antigravity.spec.md`: the executor's capability table (EAG-B9).
- `plugins/tempergraph/docs/specs/engine-workflow-boundary.spec.md`: the engine names no workflow (EWB-B2).
- Code read: `audit/host.py` (`tool-name-unknown` is skipped as owned by the lint; `stale_tools` reads `tool_map` values), `model/prompt_lint.py` (`_tool_names`, `lint-tool-name-foreign` read `tool_map` only, so a pair's step-side name is unknown), `executors/capabilities.py`.

## Architectural behaviours

- EWB-B2: meets. The rule reads names from the executor's declaration and the tests build fixtures, so the engine holds no identifier a package declares.
- EWB-B6: meets. The change is a general mechanism for an executor with two name sets, stated without a workflow.

## Uncertainties

- U1 existing behaviour: the audit's `tool-name-unknown` is skipped in the host layer and its findings come from `lint-tool-name-foreign`, which flags only a name of another executor's map. Does a name in no executor's map (a made-up name) fire today? Shapes where the rule is implemented and how PRA-B8 is reworded. Route: code
- U2 scope: criterion 2 allows two outcomes for a never-granted name (flag it with its own reason, or the spec says why it is passed). Which one, and does a name in `browser_*` form match by prefix? Shapes which behaviours are written and what the never-granted test checks. Route: docs
- U3 terms: "a tool of either set" and "the names of permission actions in steps and hooks": whether the table's pairs, with the rule-spelling MCP entry of neither set, hold every name of the second set, and whether the MCP spelling counts as known. Shapes the rule's definition of known names. Route: docs
- U4 existing behaviour: criterion 3 says a `claude` step's findings are the same before and after; whether the lint's finding for a `claude` step that names an `antigravity`-only name (message listing executors) stays word for word. Shapes the shape of the change. Route: code
- U5 life cycle: the format and the next free id of the 0.14.0 change note. Detail, settled at the run's base. Route: plan

## Gaps

- G1 spec update: the rule for an executor with two sets of names (a name of either set is known, a name in neither is flagged and named). Owner: `plugins/tempergraph/docs/specs/prompt-audit.spec.md` (PRA-B8 states only the current tool map). Searched it and `executor-antigravity-tools.spec.md` for "either set", "two sets", "pair": no rule for the audit. Findable
- G2 spec update: a never-granted tool name in a prompt (flag with its own reason, or one place says why it is passed). Owner: `plugins/tempergraph/docs/specs/prompt-audit.spec.md`; the list is owned by `executor-antigravity-tools.spec.md` (AGT-B4). Searched `docs/specs/` for "never granted" in the audit: nothing. Findable
- G3 existing behaviour: `tool-name-unknown` is skipped in `audit/host.py` and delegated to `lint-tool-name-foreign` in `model/prompt_lint.py`, which reads only `tool_map`. Owner: `plugins/tempergraph/docs/specs/prompt-audit.spec.md`. Searched the code for `tool-name-unknown` and `_tool_names`; no spec states how a name in no executor's map is treated. Findable

## Owner decisions

None

## Route

- Deliver: code
- Route: discovery
