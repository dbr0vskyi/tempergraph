# Triage: ag5

## Task

`batch-queue/tasks/ag5-the-antigravity-records-and-spec-say-what-the-tool-was-seen-to-do.md`: the engine's records and specs of the Antigravity executor say what `agy` was seen to do on 1.5.15 and 1.6.0, name its two sets of tool names and list the tools it must never be given (issue #86, parent #35). Documents, one capability table and the tests that pin it; nothing that launches the tool.

## Acceptance criteria

1. The research notes hold the facts of #86 with the version (1.5.15) and the date, a probe seen only in part marked partial, and the facts the 1.6.0 fixtures show where they differ from 1.5.15; nothing is stated as seen on 1.6.4. Each fact names where it was seen (the issue, a fixture file).
2. The two sets of tool names are named: the names of permission actions in steps and hooks, and the names of `init.tools`. The capability table says which set each of its entries uses, a mapping between the two is given where both name one action, and the spec (EAG-B9) says the same; a test fails when a name of either set is mapped two ways.
3. A list of tools the executor never grants a session, whatever its declared capabilities, in the spec and in the capability table: at least `run_workflow` (it runs arbitrary code) and every tool that writes, runs code or reaches the network outside a declared capability; each with a one-line reason. A test pins the list against the table. What launching does with the list is the next slice's.
4. The credential route (EAG-B10) says what was seen (on macOS the tool signs in from the keychain; copying its sign-in files did not work) and that placing a credential is the owner's, never the engine's or an agent's; what this means on Linux is stated as not yet seen.
5. Classification (EAG-B14, AGO-B17 to B19) says that the tool gives no typed error field on the versions seen, and which result shapes are seen and which assumed, each naming its fixture.
6. The `--settings` option: a new proposed decision record says whether a deny list given by `--settings` replaces part of the isolated home or serves the operator's own home only, from what #86 saw; the record `isolated-config-home-for-antigravity` gets a pointer line to it and nothing else. Whether `--settings` can carry hooks stays an open question with its probe (#87).
7. The fixtures' README says which shapes are observed (with version and date) and which assumed; no fixture holds an absolute path of a machine.
8. Every changed behaviour has a spec behaviour with an acceptance criterion a test can decide; ids are numbered on with each spec's own prefix; each spec stays within 30,720 bytes and 400 lines. No engine behaviour outside the capability table changes; the existing tests of the three slices pass unchanged except where criterion 2 or 3 changes the fact they assert.

## Intent

- Goal: the slice that launches `agy` (ag4) builds on documents, a capability table and tests that state only what the tool was seen to do, with its tool names and its never-granted tools settled.
- In scope: research notes with versioned, sourced facts; the two tool-name sets and their mapping in the table, EAG-B9 and a test; the never-granted list in spec, table and a pinning test; credential route and classification wording; one new proposed decision record on `--settings` and a pointer line in the existing record; the fixtures' README and fixture paths; one change note in `0.14.0.json`.
- Out of scope: launching the tool (ag4), live probes and readings of 1.6.4, the session home and gatekeeper hook, judges on the executor, any model choice, what launching does with the never-granted list, engine behaviour outside the capability table.
- Assumptions:
  - A1: issue #86 is readable by this run (through `gh`) and holds the facts the criteria cite. If wrong: criterion 1 cannot be met and the run stops for the owner.
  - A2: the existing decision record counts as accepted (the base branch holds it and no record replaces it); criterion 6's pointer line is the "beside" relation, so no criterion conflicts with it. If wrong: the new record needs the other relation and an owner decision.
  - A3: the change note's next free id is read at the run's base. If wrong: the version check fails and the id is renumbered.

## Existing documents

- `plugins/tempergraph/docs/specs/executor-antigravity.spec.md`: EAG-B8 and B33 (capabilities), B9 (tool map, with a partial never-grant list), B10 (session home and credentials), B19 (tool names), B7 (version drift); 262 lines and 25,976 bytes today.
- `plugins/tempergraph/docs/specs/executor-antigravity-command.spec.md`: AGC-B6 to B11 (deny rules given at launch), B15, B17, B18 (observed shapes only).
- `plugins/tempergraph/docs/specs/executor-antigravity-outcome.spec.md`: EAG-B14, AGO-B17 to B19 (sign-in, usage allowance, assumed outcomes marked); 211 lines and 23,774 bytes.
- `plugins/tempergraph/docs/adr/isolated-config-home-for-antigravity.adr.md`: proposed, accepted by the rule; the pointer line goes under its title.
- `plugins/tempergraph/docs/research/antigravity-cli-headless.rsrch.md` and `rationale-carried-from-the-engine-specs.rsrch.md`: facts and the EAG probe table that #86 makes partly false.
- `plugins/tempergraph/engine/src/tempergraph/executors/capabilities.py` (the `ANTIGRAVITY` entry and its `tool_map`), `plugins/tempergraph/engine/tests/fixtures/agy/` (`observed/`, `assumed/`, `command/`, README) and the `test_antigravity_*.py` tests.

## Architectural behaviours

- EWB-B2: meets. The change is a generic engine capability table and names no workflow package.

## Uncertainties

- U1 data: which facts of issue #86 go into the research notes, and in which of the two notes each belongs, with their version and date. Shapes the facts and probe rows written. Route: source
- U2 names: which actions the two name sets both name (`view_file` and `read_file` are one; others are not shown), and whether any name is now mapped two ways. Shapes the mapping behaviour and the test. Route: code
- U3 limits: what "every tool that writes, runs code or reaches the network outside a declared capability" covers, given the tools named in `init.tools` of the fixtures and the never-granted names EAG-B9 already holds. Two readers could list different tools. Shapes the list and the test that pins it. Route: code
- U4 limits: whether the added behaviours keep each of the three specs within 30,720 bytes and 400 lines (the main spec holds about 4.7 KB of room). Shapes whether a spec is split or compressed. Route: code
- U5 existing behaviour: what the existing tests of the three slices assert about the tool names the criteria change. Detail for the tests changed. Route: plan

## Gaps

- G1 spec update: the two tool-name sets, which set each table entry uses and the mapping where both name one action. Owner spec `plugins/tempergraph/docs/specs/executor-antigravity.spec.md`; EAG-B9 and EAG-B19 state one mapping and name no second set. Findable
- G2 spec gap: the list of tools never granted, each with a reason, pinned to the table. Owner spec `plugins/tempergraph/docs/specs/executor-antigravity.spec.md`; searched it for "never grant" and found a partial list in EAG-B9 with no reasons and no `run_workflow`. Findable
- G3 spec update: the credential route (keychain on macOS, copied sign-in files failing, the owner places credentials, Linux not seen). Owner spec `plugins/tempergraph/docs/specs/executor-antigravity.spec.md`; EAG-B10 says only "the credentials of P-AG-1". Findable
- G4 spec update: classification says no typed error field, and which shapes are seen or assumed with fixtures. Owner spec `plugins/tempergraph/docs/specs/executor-antigravity-outcome.spec.md`; AGO-B19 marks assumed outcomes, but EAG-B14 and AGO-B17 and B18 do not name fixtures. Findable
- G5 research needed: the facts of #86 with version, date and source, partial probes marked, 1.6.0 differences. Owner notes `plugins/tempergraph/docs/research/antigravity-cli-headless.rsrch.md` and `rationale-carried-from-the-engine-specs.rsrch.md`. Findable
- G6 decision needed: whether a deny list given by `--settings` replaces part of the isolated home or serves the operator's own home only. Searched `plugins/tempergraph/docs/adr/` for "--settings": the record on the isolated home says nothing of it. The criterion asks a new proposed record from what #86 saw, so the run can write it. Findable
- G7 existing behaviour: the fixtures' README lists which shapes are observed (version, date) and which assumed, and no fixture holds an absolute path. Owner spec `plugins/tempergraph/docs/specs/executor-antigravity.spec.md` (EAG-AC3 covers the observed and assumed split in part). Findable

## Owner decisions

None

## Route

- Deliver: code
- Route: discovery
