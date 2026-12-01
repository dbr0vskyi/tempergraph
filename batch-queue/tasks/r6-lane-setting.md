A run can be told its lane through a setting the package declares; the deterministic lane checks still apply, and the records say which lane was asked for and which was taken (issue: #318)

Ready. Package only (`plugins/temperspec-tgraph`); no engine change. For experiments: the quick lane has one run in 44, and the same request cannot be run on two lanes to compare them.

Owner decision of 2026-12-01 (recorded on #318): a requested quick lane that the deterministic check refuses falls back to the routed lane, and the fall-back is observable: it is in the run's records and notes with the limit that refused it, in the triage note, and wherever the engine shows declared settings.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Engine spec `engine-workflow-boundary` (EWB-B2, EWB-B6) applies: the setting is declared by the package and set with the general option; nothing in the engine is named for it.

Measured, trunk at `b02c34c8` (paths under `plugins/temperspec-tgraph`; 44 threads of this machine):

- No value named lane exists. A lane is read from two records: the `route` record of `triage` with target `code` (quick), and the arm of the switch `code_mode` (`single`: standard, `phases`: full).
- Quick is the triage model's route word, bounded by `checks.triage_check` (`workflow/temperspec/checks.py:818-824`, `ts-tri-route`), which calls `specfmt.quick_problems` (`workflow/temperspec/specfmt.py:643-690`) and refuses `quick` on a second visit to triage. The check refuses; it never proposes. The code gate measures the change with `checks._lane` (`checks.py:1750-1781`, `ts-code-lane`, limits `specfmt.QUICK_MAX`) and sends a larger change back to triage.
- The arm can be named today: `--arm code_mode=<arm>` or `--set code_mode.arm=<arm>`. A named `single` on a plan over the limits fails `ts-code-rows` (spec `code-mode`, Open question 2; request `r4-code-mode.md`). Nothing can tell triage to take, or not to take, the quick lane.
- The engine's general means for a declared setting: declaration with choices, default and meaning; `--set settings.<name>=<value>`, an unknown value refused with exit 2 before spend, reapplied on resume (RST-B7, RST-B25); read in a check and a script (`ctx.settings`), in a route function (`view.settings`), in a prompt (`{settings.<name>}`), in a switch (`setting(<name>)`, CXR-B9); the resolved value is on the `settings_resolved` record. The package declares `delivery` and `conversation` this way.
- The stats row holds 21 fields and none for a setting, an arm or a check fact.
- No engine string literal equals `lane` and no engine option is `--lane` (EWB-AC3 stays met with a setting of that name).
- History: quick 1 of 44 (`i288`: 2.89 USD, 10.6 min, no trip to triage); a quick route refused by the check: 0; `ts-code-lane` failures: 0; named arms: 0 of 43. Triage costs a median 0.31 to 0.42 USD and 2 to 3 sessions in every lane; the standard lane's median run 10.36 USD.
- Queued requests inside the quick limits: `i83b` (3 criteria); every other queued request has 8 to 14 criteria, so a chosen quick lane would be refused for them by the limit of 3.

## Acceptance criteria

1. The package declares a lane setting with its values, a default that means "triage decides", and a meaning for each value; a run started with no value behaves in every recorded respect as a run does today.
2. A start with a value the package does not declare is refused before anything is created or spent, and the message lists the values.
3. A run told to take the quick lane takes it exactly when its triage note is inside every limit the deterministic triage check holds today. No limit is waived or changed, at triage or at the code gate, and a note that is inside the limits may not take another route.
4. A run told to take the quick lane whose note is over a limit falls back without a pause: it goes on in the lane its gaps and questions give. The fall-back is observable in three places: the run's records name the lane asked for, the lane taken and each limit that refused it with the number measured; the triage note states the same in a line of its own, and the triage check fails a note that leaves it out; and every place where the engine shows a run's declared settings shows the lane asked for (the value of the setting) as it shows any other. A run sent back to triage by the code gate's lane check goes on as today, and the record and the second triage note say the lane was left at the code gate and on which limit.
5. A run told not to take the quick lane never routes from triage to the code step, whatever its note says.
6. The run's records hold which lane was asked for, which was taken, and what decided it (the setting, triage, the triage check or the code gate), and one command over finished runs prints them. A person who reads only the thread's facts or its triage note can tell a fall-back from a run that was never asked to be quick.
7. The improvement loop files and proposes nothing for an outcome that the lane choice asked for (a refusal under criterion 4, a trip back under criterion 4).
8. A resume keeps the lane value of the start.
9. A spec of the package states the setting as behaviours with acceptance criteria, `triage`'s `ts-tri-route` and `code`'s `ts-code-lane` link it, and the README's "Three lanes" names it; each new test carries the id of the criterion it proves.
10. No file outside the package changes; the package's own tests, `ruff check` and `mypy` pass; the package version follows the repository's version rules.

Generated files: stamps, `authoring.json`, the diagram and the outcome revision are renewed by the regeneration step or by the operator at merge; no criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`.

## Proposed design (not binding)

Checked: package specs `triage`, `code`, `code-mode` (CDM-B8, CDM-B9), `independent-review` (IRV-B2, IRV-B27), `conversation` and `delivery-level` (how a setting is stated), `side-by-side-runs`; engine specs `run-settings-and-overrides` (RST-B7, RST-B19, RST-B25), `complexity-routing` (CXR-B6, CXR-B9), `engine-workflow-boundary`. Discovery may choose otherwise and says why.

- `lane`: a choice of `auto` (default), `quick`, `planned`. Standard against full stays on the key `code_mode.arm`; lane values `standard` and `full` wait for `r4-code-mode.md`, because a named `single` arm fails on a large plan today.
- The triage prompt receives `{settings.lane}`: under `quick` it writes the Change section and the route `quick` when the note qualifies; under `planned` it does not consider the quick lane.
- `triage_check` holds the route to the setting: `quick` plus an empty `quick_problems` requires the route `quick` on a first visit; `quick` plus a non-empty list requires the route the gaps give and records the list; `planned` refuses the route `quick`. On a second visit the setting is ignored, as `ctx.visit > 1` already refuses quick.
- Records: facts of the triage check (`lane_requested`, `lane_taken`, `lane_origin`, `lane_refused` with the limit and the number) and one fact of the code check when `ts-code-lane` fails; `tempergraph facts` prints them. No stats-row field: that would be an engine change.
- The note: a line `Lane` in the triage note's route section (`rules/task-notes.rule.md`, `specfmt.parse_triage`), required by `ts-tri-route` when the setting is not `auto`.
- Declared settings shown by the engine: today the resolved value is on the `settings_resolved` record only. Request `i295b` (#295) proposes that `status` show every declared setting; when it lands the lane asked for is there with no change to this package, and this request adds nothing to the engine for it.
- The loop: the precedent is how `delivery-level` (DLV-AC11) keeps the loop from filing an outcome a setting asked for.

## Out of scope

- The quick lane's limits and what counts toward them (#83, `i83b`, `i83c`).
- Lane values for standard and full, and a named `single` arm on a large plan (#317, `r4-code-mode.md`).
- Proportional discovery (#316, `r1-discovery.md`).
- A stats-row field for settings, and any other engine change.
- Ending or pausing the run when quick is refused: the owner chose the fall-back.
- Running one request on two lanes in one command: two starts with two task ids do it.

## Later slices

- `standard` and `full` as lane values once a named `single` arm passes on any plan.
- A report by lane (cost, time, trips back, review findings) once 10 quick runs exist.

Likely files: `workflow/temperspec/__init__.py` (the declaration), `checks.py` (`triage_check`, the facts), `routing.py` (only if the route reads the setting), `prompts/triage.md`, `judges/triage.md`, `README.md`, a new spec under `docs/specs/`, `docs/specs/triage.spec.md`, `code.spec.md`, `outcome.json`, the stamp, `evals/checks/triage`, `tests/`; the plugin manifest and one change note.

Order: first of the three requests of this family (`r6-lane-setting.md`, then `r4-code-mode.md`, then `r1-discovery.md`): the other two and the #83 limit changes read the recorded lane. After `i83b` and `i83c` merge, or before both (same function of `checks.py`, `outcome.json`); not beside them, `i307a` or `i203b`. Expected lane: standard, or full if its plan passes 3 phases.
