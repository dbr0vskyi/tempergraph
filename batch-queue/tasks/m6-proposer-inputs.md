The cause analysis and the proposer read the gate's judgements of the cluster's runs, and the proposer starts from the cluster's cause record (issues: #278 slice 2, #283)

DRAFT (2026-12-03). Open question: is this a request of its own, or two additions, one to `i283` (the proposer's brief holds the cause record: its criteria 6 and 7 already say so) and one to the reading folder after `i301a` (judgements as files)? Recommended: the additions; this file then closes. Not launched before `i301a` and `i283` have merged. Engine only (`plugins/tempergraph`); the engine names no workflow.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. The accepted decision record `loop-sessions-read-a-scrubbed-reading-folder-with-confined-read-tools` decides how a loop session gets run material: files in a reading folder, never pasted text.

## Measured

Engine 0.11.0, 2026-12-03, two analyses and two proposer runs on machine-filed #384 and #382 (6.11 USD):

- `propose` (`improve/proposals.py`) builds its prompt from `_brief` (cause code, side, unit, counts) and `_observations_block` (kept notes). Cause records `5b6668bc743f` and `460817b2afa4` existed and were not read: the first has class `prompt` at `prompts/phase.md`, and proposal `bb082eefa41a` changed `judges/phase.md`.
- The analysis (CAN-B7, `improve/analysis.py`, `build_prompt`) gets the cluster's facts, the member findings as rows, run ids and kept notes; its read roots are the package and, for an engine cluster, the engine source. It cannot open a run.
- For a `judge_blocked` cluster the evidence is the judgements: per item and attempt the status, evidence, place, fix, `unread` and `defect_in` of the criterion. A reading by hand of 38 and 30 of them found three groups in each cluster; each record names one cause. `i301a` leaves judgements out of the folder ("Out of scope"); `i283` criterion 1 gives counts per criterion and no fix text.
- The cause record has no field for sub-causes with shares (`_KEYS`).

## Acceptance criteria

1. For a cluster whose cause names a criterion, the analysis and the proposer can open, per member run, every judgement of that criterion at the cluster's unit (item, attempt, status, evidence, place, fix, the unread and upstream marks), scrubbed and marked as data, from the run's reading folder.
2. The proposer's prompt holds the cluster's newest recorded cause (cause, place, class, candidates) or says that none is recorded; the proposal record says which candidate it took.
3. A cause record can hold up to three sub-causes, each with a place, a class and the share of the cluster's occurrences it explains, the shares checked against cited occurrences without a model.
4. Fixtures with the stand-in CLI and no model call for each; the specs state the behaviours; each new test carries the id it proves.

Version numbers and change-note ids are assigned at merge. No criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_cause_analysis.py tests/test_proposals.py tests/test_source_rules.py` with each test file the run creates, `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`.

## Proposed design (not binding)

Checked: #301 and `i301a` (the folder's builder and the confined launch; judgements are a later slice), #302 (the reviewer's folder holds the gate's judgement of one attempt), #278 (the proposer starts from the cause record), `i283` (criteria 6 and 7). Discovery may choose otherwise and says why.

- `judgements/<unit>/<item>.<attempt>.md` in the reading folder, built from `evidence/judgements/` with the blocker text whole (today it is clipped at 400 characters when stored, see `i303`).

## Out of scope

The proposal judge (`m3`); what a proposal may change (#397).

Must not run beside: `i283`, `i282`, `i301a`, `i301b`, `i303`, `m3` (`improve/proposals.py`, `improve/analysis.py`, the reading folder's builder). Expected lane: standard.

Order: slot 2, last; after `i301a` and `i283`.
