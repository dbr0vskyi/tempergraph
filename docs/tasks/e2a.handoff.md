# Hand-off: e2a

## Problem

A gate has one check and one judge session, and nothing stands between them, so a judge that grades files it never opened returns PARTIAL and costs an operator answer. The task asks the engine for gate readers: read-only sessions, one for each item of a published list, run after the gate's check and before its judge, whose results reach the judge as evidence and whose failure is neutral to the verdict. No spec stated the capability; discovery wrote it as `gate-readers.spec.md` (prefix RDR), put the cost rule in the observability spec that owns the totals, and left the guard, map, judge and gate specs as they are, because they are applied here and not changed.

For the paused run that needs the names: the gate declares `readers` (built `Readers(items_from=(unit, key), instruction=text)`, RDR-B1) and the judge receives the results under the heading `Reader results` (RDR-B10, RDR-B12).

## Gaps closed

- G1: `plugins/tempergraph/docs/specs/gate-readers.spec.md` (RDR-B1 to RDR-B19, RDR-AC1 to RDR-AC12): the declaration, the list, the order before the judge, what a reader is given, the result block, the items not read, failure neutrality, the record, the resume and the later attempt
- G2: `plugins/tempergraph/docs/specs/gate-readers.spec.md` (RDR-B7, RDR-B9, RDR-AC4, RDR-AC5): a reader's view set, readable folders and discard rule are its gate judge's, stated by reference to GRD-B1, GRD-B2, GRD-B10, GRD-B11 and GRD-B13; GRD-B1 and GRD-B2 are applied and not changed, so `plugins/tempergraph/docs/specs/independence-guard.spec.md` is left as it is (the pointer line the triage note allowed is not written: an edit to it makes the check list pairs of decision records that the spec names, which are no part of this task)
- G3: `plugins/tempergraph/docs/specs/observability-and-cost.spec.md` (OBS-B22, OBS-AC9): a reader session is an `agent_run` of kind `reader`, counted in the unit's cost, the run's cost and the spend the run cost cap is checked against; BUD-B9 already counts every session, so `budgets-and-failures.spec.md` is unchanged
- G4: `plugins/tempergraph/docs/specs/gate-readers.spec.md` (RDR-B11, RDR-AC12): the extracted rule that the check's evidence is cut to 4,000 characters, head and tail around a marker that names the omitted count, written once with the cut of a reader's result; the owner `judge-and-verdict.spec.md` is left unchanged because JDG-B11's sentence is already over 500 characters and the spec is 446 bytes from its limit
- G5: `plugins/tempergraph/docs/specs/gate-readers.spec.md` (RDR-B3, RDR-B4, RDR-B2) read a gate's list by the rules MAP-B7, MAP-B11 and MAP-B19 give a map's list; `plugins/tempergraph/docs/specs/map-unit.spec.md` is unchanged because MAP-B7, MAP-B8, MAP-B19 and MAP-B20 already state every rule of the list that the code applies (read in `run/mapping.py`, lines 26 to 98)

## Uncertainties closed

- U1: Assumed: the declaration is the gate's optional `readers` and the heading is `Reader results`; no file names either (the task, lines 28 and 41, says only that the report states them). If wrong: RDR-B1, RDR-B10, RDR-B12, RDR-B19 and RDR-AC1, RDR-AC5, RDR-AC6, RDR-AC11 are reworded and the report to the paused run changes; no code exists yet, so it costs only spec text
- U2: Assumed: `max_items` default 20 and at most 50, ids and item text as a map's (`run/mapping.py` 26-28 and 88-98; MAP-B7; validation 581-582 of `model/validate.py`); `timeout_s` default 600 (`DEFAULT_TIMEOUT_S`, `run/nodes.py` line 105); each reader's budget is the declared `session_options` (cost cap, turn cap), with no default cap; one result is shown in at most 4,000 characters, the cut the code gives the check's evidence (`run/judging.py` line 192, `security/scrub.py` 50-58). If wrong: the numbers of RDR-B1, RDR-B2 and RDR-B11 change; the worst judge prompt grows to `max_items` times 4,000 characters of results
- U3: Assumed: a reader belongs to one attempt. A resume of the same attempt, after a cost-cap drain, a usage limit, a stop or a crash, starts only the readers that have not ended; a retry or a visit after a trip back is a later attempt and reads every item (RDR-B16, RDR-B17). Read: a session key is unit, attempt, kind and item (`run/nodes.py` 2327-2338), a cut-off attempt reruns under its own number (DUR-B2, `durability-and-resume.spec.md` 52-56) and a usage-limit resume keeps it (DUR-B12, lines 58-60). If wrong: a retry that reads only unread items would show the judge results of files the retry may have changed; RDR-B17 is rewritten
- U4: Assumed: a reader is given an engine brief that names no workflow, the declared instruction, and its item's id and text, and nothing of the step's account, the check's evidence or the criteria (RDR-B8); a result is the reader's final text and reaches the judge inside its prompt, because the judge may not read engine state (GRD-B13), so no result file is specified. If wrong: RDR-B8 and RDR-B10 change and a file form needs a folder the judge may read
- U5: Assumed: when every reader fails, the judge still runs and its prompt names every item with its reason (RDR-B12, RDR-B13); a reader with an outside call differs from a timed-out one by the reason, `outside_call` against `timed_out`, in the prompt and in the run log (RDR-B9, RDR-B12, RDR-B18). A reader that the usage limit ends pauses the gate as HUM-B14 says (RDR-B15). If wrong: the judge would be skipped when no result stands, and RDR-B12 and RDR-B13 change
- U6: Answered: the gate node derives its judge's view set from the step spec and the step's tools after the step has ended (`plugins/tempergraph/engine/src/tempergraph/run/nodes.py` 2271-2280), and `view_set` reads only `step.tools` and gives the base read, search and list views for a unit with no step (`run/guard.py` 28-51); a reader takes that set, so no case of "no step calls" arises (RDR-B7). `view_set` never reads `step_calls` although GRD-B1 says "declared or actually called" (`guard.py` 33-43): a suspected mismatch outside this task, and no behaviour written here rests on "actually called"
- U7: Answered: the self-check ticket is issued in the step node and closed when the step's session ends (`run/nodes.py` 756-764 and 804-810), and its preview runs the check only (`run/selfcheck.py` 110-156); in the gate node every early return for a FAIL, a kill, a busy machine, an environmental or repeated failure and a not-decided result lies before the judge call (`run/nodes.py` 1815-1876), so readers that start just before that call start after all of them. The reuse key of a command run is the tree's content outside the state root (CRR-B1, CRR-B2, `command-run-reuse.spec.md` 33 and 41), and a reader that changes the tree is discarded in a worktree (GRD-B3), so the key is unchanged. RDR-B5 and RDR-B6 state it

## Changed documents

- `plugins/tempergraph/docs/specs/gate-readers.spec.md`: new
- `plugins/tempergraph/docs/specs/observability-and-cost.spec.md`: OBS-B22, OBS-AC9 and a `Depends on` row for the new spec
- `plugins/tempergraph/docs/specs/README.md`: one index line for the new spec, as the overview spec asks of a new spec (an index edit, not a behaviour change)

## Decisions

- The triage note lists no owner decision; none was answered and none took a default
- Readers give no verdict and add no node, as the accepted record `new-node-kinds-keep-the-gated-unit` and the task say; no decision record is written because no criterion conflicts with a record or a spec

## Architectural behaviours

- EWB-B2: met. The declaration `readers` and the heading `Reader results` are generic names; the spec names no workflow and holds no identifier a package declares
- EWB-B6: met. The paused workflow's need is written as a mechanism that any gate can declare, to be proven with an engine fixture
- EWB-B7: met. Any gate may declare readers, so the need is not one workflow's

## Inferred behaviours

- RDR-B2: the refusals follow MAP-B11 (`map-unit.spec.md` line 118) and WFM-B14 (`workflow-model.spec.md` 119-125), read in `plugins/tempergraph/engine/src/tempergraph/model/validate.py` 581-597; the task asks only for the list's bound
- RDR-B3: the list is read once for the attempt as MAP-B8 reads a map's list once for a visit (`map-unit.spec.md` 33-37; `run/mapping.py` 57-98)
- RDR-B4: exit 4 and a stop that names the unit, the value and `missing` or `unusable` follow MAP-B8 and MAP-B19; the reason word `readers` is new and is chosen by the spec
- RDR-B5: the order is the task's; that an upstream claim starts no reader follows JDG-B9 (`judge-and-verdict.spec.md` 80-82) and the claim's route past the check (`plugins/tempergraph/engine/src/tempergraph/run/nodes.py` 1742-1744)
- RDR-B7: the executor, alias, plugin folders and time limit follow the judge's launch, read in `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` 2271-2280 and 2339-2342; the task asks for the tool rules only
- RDR-B8: no source; assumption U4
- RDR-B11: the 4,000-character cut of the check's evidence is the code's, basis `read` in `plugins/tempergraph/engine/src/tempergraph/run/judging.py` 189-194 and `plugins/tempergraph/engine/src/tempergraph/security/scrub.py` 50-58 (no test pins it: `tests/test_judging.py` 341-346 asserts the label and a short evidence only); the same size for a reader's result is the spec's choice, the task giving none
- RDR-B12: the four reason words are new; the task asks that the prompt name each item not read
- RDR-B14: the cost cap before each reader extends BUD-B9 (`budgets-and-failures.spec.md` 74-78), read in `run/nodes.py` 430-448; the task asks for a drained run to start no finished reader
- RDR-B15: HUM-B14 (`gate-and-human.spec.md` 79-85), BUD-B17 and DUR-B12 treat a session of an attempt that the usage limit ends alike
- RDR-B19: an empty list starts no reader and leaves the prompt as it is; the task names no empty case

## Open questions

- An empty list: a) no reader starts and the prompt holds nothing of readers (written in RDR-B19); b) the run stops with exit 4 as a map's empty list does under `on_empty: stop`. Until answered: a
- A reader's model: a) the judge's alias (written in RDR-B7); b) an alias declared in `readers` beside `timeout_s`. Until answered: a

## Left to the plan

- U8: how readers are scheduled, one after another or up to some number at once, and what "a kind any executor can run" needs. RDR-B7 gives them the judge's executor and the base read, search and list views that every executor has (GRD-B7); only RDR-B5 and RDR-B14 bind the order; `run/nodes.py` `_hold` (450-470) reserves for a block branch, a map item or a council member only, so concurrent readers under a run cost cap need a reservation (BUD-B12)
- U9: the calibration seeds and the judge's criteria set keyed by the unit's name must stay as they are (RDR-B13, RDR-B19); no existing test that pins them was found, and the plan finds them
- A4: the tests that pin the list of keys a gate may declare; the places that list gate keys are `settings.py` 287 (`VERIFICATION`), `author/blueprint.py` 48 and `author/compare.py` 92 of `plugins/tempergraph/engine/src/tempergraph/`
- A gate of a map, contest, council, ask or sub-workflow unit that declares readers: RDR-B2 refuses only a gate with no judge; the plan decides whether validation refuses the others
- A gate whose judge is launched with no tools (GRD-B14): its readers inherit no tool; the plan decides whether validation refuses `readers` there
- The stop of RDR-B4 in the stop document and the detail document (a map has `map_list`, STD-B29 and RDD-B25), the pause at the list's unit that leaves out `proceed` when no list was published (HUM-B27), and a record of the list read as the map's `map_items` is: the spec writes none of them
- The list is read once for the attempt (RDR-B3): the plan keeps it with the attempt so that a resumed attempt reads the same items
- A judge's `unread` mark and the engine's count of opened files (JDG-B15 to JDG-B17, JUO-B4) for a place a reader read: no change is stated, so a mark on such a place starts a re-read as written
- Whether a raised judge level (JRK) changes the readers' alias: the spec gives them the judge's alias as the gate declares it
- An operator layer for a reader's limits (BUD-B10): the declaration is the only source
- The session kind `reader` in `SessionKind`, `improve/digest.py` (`KINDS`, `JUDGE_KINDS`), `observe/detail.py` and `observe/report.py`: a kind none of them lists lands in the wrong bucket or is dropped
- The new input of `render_judge` must default to nothing, because calibration and proposals call it too
- A thread that began before readers were declared and is resumed after: no reader state exists, and RDR-B19 holds
- A test that pins the 4,000-character cut of the check's evidence and carries JDG-B11
- The change note in `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.12.1.json` (group `Runs`, a line of at most 25 words), as the task asks
- The report to the paused run names `readers` and `Reader results` (U1)

## Reach

- `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` (1735-1778, 1789-1876): the gate node; the early returns of the check and the one call of `_judge_session`; readers start before line 1876, and the upstream claim goes to `_judge_claim` before any check (1742-1744)
- `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` (561-566, 430-470): `_cost` adds only the results it is given; `_boundary` reads `state["run"]["cost"]`; `_hold` reserves only for a block branch, a map item or a council member
- `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` (2396-2420): the guard on the judge's calls, and the re-read built from the first prompt, so a re-read carries the reader block by construction
- `plugins/tempergraph/engine/src/tempergraph/improve/calibration.py` (line 520) and `plugins/tempergraph/engine/src/tempergraph/improve/proposals.py` (line 939): the other two callers of `render_judge`
- `plugins/tempergraph/engine/src/tempergraph/observe/detail.py` (34, 228, 469-492), `plugins/tempergraph/engine/src/tempergraph/observe/report.py` (20) and `plugins/tempergraph/engine/src/tempergraph/improve/digest.py` (26-28): sort session kinds into step and judge buckets, which the unit's cost is built from
- `plugins/tempergraph/engine/src/tempergraph/run/selfcheck.py` (110-156): the preview runs the check only, so it starts no reader whatever the gate declares

## Reading list

- `plugins/tempergraph/docs/specs/gate-readers.spec.md` (RDR-B1 to RDR-B19, RDR-AC1 to RDR-AC12): the behaviours the plan builds
- `plugins/tempergraph/docs/specs/observability-and-cost.spec.md` (OBS-B22, OBS-AC9, OBS-B1, OBS-B20): where a reader's cost is counted
- `plugins/tempergraph/docs/specs/judge-and-verdict.spec.md` (JDG-B9, JDG-B11, JDG-B14, JDG-B17): the judge prompt the block joins, the claim path that starts no reader, and the re-read
- `plugins/tempergraph/docs/specs/map-unit.spec.md` (MAP-B7, MAP-B8, MAP-B11, MAP-B19, MAP-B20): the list's rules a gate's readers follow
- `plugins/tempergraph/docs/specs/independence-guard.spec.md` (GRD-B1, GRD-B2, GRD-B10, GRD-B11, GRD-B13, GRD-B14): the tool and folder rules a reader takes from its judge
- `plugins/tempergraph/docs/specs/budgets-and-failures.spec.md` (BUD-B9, BUD-B12, BUD-B17): the cost cap, reservations and the usage limit
- `plugins/tempergraph/docs/specs/durability-and-resume.spec.md` (DUR-B2, DUR-B12): what a resume reruns
- `plugins/tempergraph/docs/specs/gate-and-human.spec.md` (HUM-B14, HUM-B27): the usage-limit pause and the pause that leaves out `proceed`
- `plugins/tempergraph/docs/specs/contracts.spec.md` (CON-B7, CON-B17, CON-AC11): the gate's fields and the pattern for a gate-level declaration
- `plugins/tempergraph/docs/specs/check-contract-and-command-runs.spec.md` (CHK-B17, CHK-AC6): the self-check preview
- `plugins/tempergraph/docs/adr/new-node-kinds-keep-the-gated-unit.adr.md` (Decision): why readers add no node and no verdict
- `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` (430-470, 561-566, 756-764, 1735-1876, 2256-2420): the gate node, the judge session, the cost fold and the reservations
- `plugins/tempergraph/engine/src/tempergraph/run/judging.py` (14-38, 177-218): the constants and `render_judge`, where the block goes after the check's evidence
- `plugins/tempergraph/engine/src/tempergraph/run/mapping.py` (26-98): `read_items`, tied to `MapSpec`, which the gate's list reuses or mirrors
- `plugins/tempergraph/engine/src/tempergraph/run/guard.py` (28-89): `view_set` and `guard`
- `plugins/tempergraph/engine/src/tempergraph/contracts.py` (162-203, 338-366, 635): `JudgeSpec`, `GateSpec`, `MapItem`, `MapSpec` and `SessionKind`
- `plugins/tempergraph/engine/src/tempergraph/api.py` (118-165, 301): the `Judge`, `Gate` and `Map` builders, where `Readers` joins
- `plugins/tempergraph/engine/src/tempergraph/model/validate.py` (444-473, 580-597): the pattern of a gate-level declaration's refusals and the map's `items_from` refusals
- `plugins/tempergraph/engine/src/tempergraph/security/scrub.py` (50-58): `head_tail`, the cut of RDR-B11
- `plugins/tempergraph/engine/tests/test_judging.py` (341-346): the one test of the check's evidence block, which passes unchanged
