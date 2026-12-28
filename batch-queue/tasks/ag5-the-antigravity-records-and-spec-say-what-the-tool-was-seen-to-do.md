The engine's records and spec of the Antigravity executor say what the `agy` tool was seen to do on 1.5.15 and 1.6.0, name its two sets of tool names, and list the tools it must never be given, so that the slice that launches it builds on true facts (issues: #86; parent #35)

Ready (2026-12-28), small, one run, target 15 USD. ENGINE (generic), `plugins/tempergraph`: documents, one table of the executor's capabilities and the tests that pin it; nothing that launches the tool.

Start note (operator, 2026-12-28; written by an agent, no decision of the owner is quoted except: the owner's sign-in is on this machine and `agy` may be used, and only Gemini models are used on it for our work). Issue #86 records what a proof of concept saw on `agy` 1.5.15 and what of the spec, a decision record and a research note it made false; observed streams of 1.6.0 were captured on 2026-12-18 and are fixtures now. The tool installed on this machine reads `agy --version` 1.6.4; nothing was observed on it yet: a live reading of it is a later step, not this run. Spec first. If a criterion conflicts with an accepted decision record, the run stops and asks, naming the record. No other stop is expected.

Known to bear on it, read before the plan: issue #86 whole (its findings P-AG-1, P-AG-2, A13, the hard deny, P-AG-5, P-AG-7, `init`, the result's usage keys; drift points 1 to 5; its split into two parts), `executor-antigravity.spec.md` (Purpose, EAG-B5, B6, B9, B10, B13, B14), `executor-antigravity-outcome.spec.md` (AGO-B17 to B19: shapes assumed, not observed), `executor-antigravity-command.spec.md` (AGC-B7 to B11: the deny rules given at launch), the decision record `isolated-config-home-for-antigravity` (proposed), the research notes `antigravity-cli-headless.rsrch.md` and `rationale-carried-from-the-engine-specs.rsrch.md` (its EAG probe table), `executors/capabilities.py` (`ANTIGRAVITY`, `tool_map`), the fixtures under `engine/tests/fixtures/agy/` (`observed/` from 1.6.0, `assumed/`) and their README, and the tests `test_antigravity_*.py`.

## Acceptance criteria

1. The research notes hold the facts of #86 with the version (1.5.15) and the date, a probe seen only in part marked partial, and the facts the 1.6.0 fixtures show where they differ from 1.5.15; nothing is stated as seen on 1.6.4. Each fact names where it was seen (the issue, a fixture file).
2. The two sets of tool names are named: the names of permission actions in steps and hooks, and the names of `init.tools`. The capability table says which set each of its entries uses, a mapping between the two is given where both name one action, and the spec (EAG-B9) says the same; a test fails when a name of either set is mapped two ways.
3. A list of tools the executor never grants a session, whatever its declared capabilities, in the spec and in the capability table: at least `run_workflow` (it runs arbitrary code) and every tool that writes, runs code or reaches the network outside a declared capability; each with a one-line reason. A test pins the list against the table. What launching does with the list is the next slice's.
4. The credential route (EAG-B10) says what was seen (on macOS the tool signs in from the keychain; copying its sign-in files did not work) and that placing a credential is the owner's, never the engine's or an agent's; what this means on Linux is stated as not yet seen.
5. Classification (EAG-B14, AGO-B17 to B19) says that the tool gives no typed error field on the versions seen, and which result shapes are seen and which assumed, each naming its fixture.
6. The `--settings` option: a new proposed decision record says whether a deny list given by `--settings` replaces part of the isolated home or serves the operator's own home only, from what #86 saw; the record `isolated-config-home-for-antigravity` gets a pointer line to it and nothing else. Whether `--settings` can carry hooks stays an open question with its probe (#87).
7. The fixtures' README says which shapes are observed (with version and date) and which assumed; no fixture holds an absolute path of a machine.
8. Every changed behaviour has a spec behaviour with an acceptance criterion a test can decide; ids are numbered on with each spec's own prefix; each spec stays within 30,720 bytes and 400 lines. No engine behaviour outside the capability table changes; the existing tests of the three slices pass unchanged except where criterion 2 or 3 changes the fact they assert.

The fails-on-the-base proof is made at the landing review; no criterion asks a step to run a test at the base.

Version and notes: the integration branch holds the unreleased engine 0.14.0; one note in `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.14.0.json`, next free id read at the run's base, written for a user: the Antigravity executor's documents now say what the tool was seen to do and which of its tools are never given; it still cannot be chosen; its `line` within 25 words and 200 characters.

Verify: the repository's declared commands for the engine (`tempergraph.commands.json`), and `python .github/check-versions.py --base origin/main --head HEAD`.

## Out of scope

Launching the tool (`ag4`), live probes and readings of 1.6.4, the session home and the gatekeeper hook, judges on the executor, any model choice.

Likely files: `executor-antigravity*.spec.md`, the two research notes, one new decision record and a pointer line, `executors/capabilities.py` (its `ANTIGRAVITY` entry only), `engine/tests/fixtures/agy/README.md`, the tests that pin the table, one change note.

Must not run beside: a run that edits `executors/capabilities.py` or an `executor-antigravity` spec (`ag4`).
