A gate with no judge may declare several back targets and its check chooses which one a failed result goes to, and a gate's check can state that a criterion cannot be met as written, treated as a judge's statement (issues: #527, #393; follow-up of `h2e`; unblocks the continuation of `v1`)

Ready (2026-12-15), standard. ENGINE (generic), `plugins/tempergraph`: every criterion is stated for any workflow and proven with an engine fixture that names no workflow; the engine names no workflow, no test framework and no command of a repository.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Name the record or spec behaviour that owns the constraint, and say whether its stated reason applies.

Start note (2026-12-15, operator): the owner decided the direction of this request on 2026-12-15 (queue documents, the decisions of that day). Where this request says a new test must be shown to fail on the base commit, that proof is made at the landing review, outside the run; inside the run the report says, by reading the base code, why each new test would fail there, and a missing base run is not a blocker for any gate.

Owner's decision (2026-12-15), the chosen option's words: "One engine request gives a gate's CHECK two abilities: choose the back target from the gate's declared targets by its findings, and state that a criterion cannot be met (treated as a judge's statement). A new decision record replaces the one-target record (pointer in the old one). Then v1 continues as a new thread."

Known to bear on it, read before the plan:

- `gate-and-human.spec.md`: HUM-B15 to HUM-B18 (HUM-B18 refuses more than one back target), HUM-B12, HUM-B13 (a pause's decisions). `repeated-block-pause.spec.md`: RBP-B1, RBP-B2. `criterion-cannot-be-met.spec.md`: CNM-B1 to CNM-B7. `check-contract-and-command-runs.spec.md`: CHK-B15 (a check that raises is a FAIL, a workflow fault for the loop), CHK-B26.
- Record `a-gate-with-no-judge-may-send-the-run-back-with-its-findings`: its body has no status line and the records index does not list it; the queue treats it as accepted, so never edit its body. Its assumption A1 and "Revisit when" name this case. The new record replaces its one-target rule.
- Research note `plugins/temperspec-tgraph/docs/research/check-states-criterion-cannot-be-met.rsrch.md` (Conclusions 2 to 4, Open questions). Records `the-engine-names-no-workflow` and `a-run-only-flags-a-criterion-and-an-adjustment-is-made-outside-it`.

## Measured

Base: trunk `238876cc1`, engine 0.12.1 (unreleased). Paths under `plugins/tempergraph/engine/src/tempergraph/`.

- One target: the check branch of the judge node (`run/nodes.py`, near line 1848) derives BACK only when `g.judge is None and g.on_fail == "back" and blockers and len(g.back_targets) == 1`; the numbered reason is built near `run/gate.py` line 550; validation refuses more than one target in `_back` (`model/validate.py`, near line 416; `tests/test_validate.py`, HUM-AC13).
- Statement: `derive` (`run/judging.py`, near lines 413 and 430) keeps one only from a judge's row (`contracts.py`, near line 856); the payload is built from the judgement record (`run/gate.py`, near line 342). `CheckResult` and `CheckFinding` (`contracts.py`, near lines 871 to 889) cannot hold one; a gate with no judge takes the `check_only` branch (`run/nodes.py`, near line 1868) and writes no judgement row.
- `cannot_be_met` is already a closed pause reason of the loop's reports (`improve/report_sets.py`, near line 84).
- Free bytes against 30,720: `gate-and-human.spec.md` 1,300, `check-contract-and-command-runs.spec.md` 70, `judge-and-verdict.spec.md` 450, `criterion-cannot-be-met.spec.md` 20,000.

## Acceptance criteria

1. A gate with no judge may declare several back targets, and its check's result names the one a failed result goes to. Proven through a fixture driven through `run`: a script unit with two earlier targets whose check fails once naming each goes back to each, with the findings as the reason (HUM-B16) and no retry. A result naming none, or one the gate does not declare, is refused as a workflow fault (CHK-B15) and sends the run nowhere, never to a guessed target. The loop budget, the repeated-block pause and the pause's decisions work for each target as for a judged gate; an environmental result still pauses first. A gate declaring one target is byte for byte as today. Must-fail: two targets are refused on trunk; a result naming an undeclared target must not go back.
2. A check's result may state, for a criterion of its gate, the fact that prevents it from being met as written, and the engine treats it exactly as a judge's (CNM-B2 to CNM-B7): one scrubbed line cut as CNM-B2 says, the verdict a pause with reason `cannot_be_met` whatever the grades and the check's own result, no grade changed, no retry spent, the criterion and the fact in the pause payload, the stop document, `status --detail` and `why`; also when the gate has no judge and when a judge ran and stated nothing. A statement for a criterion the gate does not declare, or not text, is refused as a workflow fault. Must-fail: a gate with no judge whose check passes and states a fact pauses (trunk proceeds); a judged gate whose judge grades all MET and states nothing pauses.
3. Readers and cost. When a check and a judge both state a fact for one criterion neither is lost, and a reader of the records, the pause and `why` can tell which stated it. No model session is started for a criterion whose gate's check already ended the gate in a pause (the fixture counts sessions). The loop publishes the closed reason word only: a canary in the fact is in no report. Must-fail: canary planted in the fact.
4. A new decision record in `plugins/tempergraph/docs/adr/` replaces the one-target rule (restating what holds: no model session for a model-free gate, numbered findings, loop budget, environmental first, no target on a map's gate); the old record gains one pointer line and nothing else; the specs that pin one target say the new rule.

Everything else is as on the base: a judged gate, `defect_in`, a person's `back:<unit>`, a map's gate (MAP-B11), a judge's statement (CNM-B1).

Existing tests change by one rule: only one that pins the refusal of a second back target, or a gate with no judge writing no `cannot_be_met`, may change; each is listed with its reason. Each new test carries its behaviour id, drives a real fixture run through `run` (never a function on a hand-built context), and the report says why it fails on the base.

Specs stay within 30,720 bytes (`wc -c`): those named above that are near it get a pointer at most; new behaviour goes to `criterion-cannot-be-met.spec.md` or a spec of its own. Generated files as the generators write them or renewed by the regeneration step. One change note (`line` at most 25 words, `group` `Checks`) goes in `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.12.1.json` (`0.12.0.json` is released and never edited). No criterion depends on a step running the verification verb, a generator script, a command outside `tempergraph.commands.json` or the full suite.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_gate_back.py tests/test_criterion_cannot_be_met.py tests/test_repeated_block_pause.py tests/test_validate.py tests/test_checks.py tests/test_contract_tables.py` (add each test file the run creates), `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`.

## Proposed design (not binding)

- A field of the check's result for the target and one mapping a criterion id to its fact; the judge node writes the judgement row for a check-only gate when a statement exists, so derive, payload and documents are reused.

## Out of scope

- The package request `v1` and its continuation; a judge's format (CNM-B1); a check changing a grade; a judged gate's line back from its check.

Likely files: `contracts.py`, `run/nodes.py`, `run/gate.py`, `run/judging.py`, `model/validate.py`, the specs above, a new decision record with a pointer in the old one, tests, one change note.

Must not run beside a request that edits `run/nodes.py`, `run/gate.py`, `run/judging.py` or `contracts.py`, nor one that edits the check result in `run/checks.py`. May run beside a package-only request and beside engine requests that edit only `run/commands.py` or `improve/trials.py`.
