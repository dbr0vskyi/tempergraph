A run that outgrows the quick lane keeps what it built: the later steps are told what exists, the plan counts it as built, and the run does not pay for a discovery of its own change (issue: #83)

DRAFT, not ready: criterion 3 needs the owner's answer (questions at the end). Follows `i83b.md` and `i83c.md`; pairs with `r2-quick-limits.md` (that request makes leaving the lane rarer, this one makes it cheap). The area is the package `plugins/temperspec-tgraph` only; no engine change is asked for.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner.

Measured, trunk at `b02c34c8` (paths under `plugins/temperspec-tgraph` unless said):

- The path today: the code prompt tells a quick session to end with an upstream line naming triage when the change is larger than the lane (`prompts/code.md:15`); the code gate's check fails `ts-code-lane` with the same fix (`workflow/temperspec/checks.py:1750-1779`); the claim is judged in 1 session and the run goes back to triage (`back_targets` at `workflow/temperspec/__init__.py:306`). The work is committed before the gate by the step's `after` scripts (`__init__.py:300`).
- Triage on its second visit may not choose `quick` (`checks.py:822`) and routes by the gap rule: any gap row means `discovery`, none means `plan`. The prompts of discovery and plan receive the request and the triage note and nothing about commits or changed files (`prompts/discovery.md:6,11`, `prompts/plan.md:6,11`).
- First case, thread `temperspec/i304` (2026-12-01): after triage (0.69 USD) the code step built the change in 412 s and 1.61 USD: 2 code files and 87 lines, 2 test files and 137 lines, 5 bookkeeping files, 2 spec files and 11 lines, in commit `4e2ceb15`; the check preview passed 7 criteria and failed 1, and the change is 250 lines as the gate counts them against the limit of 200. The claim was judged met; the run was back at triage at 2.36 USD and 9.6 minutes. The second triage note has the route `discovery`, the same 2 gap rows (`spec update` and `existing behaviour`, both findable) and no Change section: 0 files, 0 tests, 0 Verify commands, 0 spec paths. The run then entered `read_gap`.
- What the second note dropped is the only description of the built change a later step could have read. The plan that follows has no completed mark, and `docs/specs/kept-marks.spec.md` (KMK-B1, KMK-B4) accepts a mark only when a commit of the run wrote it in the plan; a quick run has no plan.
- Expected cost per such run, from the lane medians (9 standard runs, 1 quick): today about 13.4 USD and 59 minutes (2.36 spent, triage 0.55, `read_gap` and discovery 7.07 and 27 minutes, plan 1.10, code 1.79, review and outcome 0.5), against 10.36 USD and 54 minutes for a run that went standard from the start. With the route `plan` and the built rows kept: about 5.0 to 6.3 USD and 20 to 30 minutes (the one run on record that went from triage to plan cost 5.74 USD).
- How often: no size is known at triage but file counts; both quick requests stated their lines and were low by 2.2 and 3.7 times. Of 2 quick runs 1 left the lane. In 43 standard and full runs the code step sent the run back to plan or discovery 6 times.

## Acceptance criteria

1. When a run goes back to triage from the code step of the quick lane, one record of the change it has built exists before the triage session starts, made without a model: the commits since the run's own base, each changed file with its class (code, test, spec, decision record, bookkeeping, other document) and its changed lines, the spec files edited, the lines of the first note's Change section (`Files`, `Tests`, `Verify`, `Specs`), and the measure that sent the run back with its number and its limit. A fixture run proves the record's content against a known change.
2. The triage, discovery, plan and code sessions of that run are each handed the record, and their prompts say that the listed files are the run's own earlier work and not behaviour that existed before the run. In a run that never left the quick lane, and in a run that never entered it, no session is handed one and no prompt mentions it.
3. A run whose second triage note holds only gap rows the quick lane takes (findable, of its two kinds, each naming an existing spec) and no question that blocks or shapes goes from triage to the plan step, not to discovery, when the record shows that each named spec was edited by the run. Any other second note routes as today. A fixture run proves both.
4. The plan of such a run names every acceptance criterion as today, and may mark a row completed when the record lists the row's file as changed by the run; the plan check accepts that mark and refuses one on a file the record does not list. The code step that follows builds only the rows without a mark, and the code gate passes without that session editing the kept files again. A fixture run proves a kept row, a refused mark and a plan with one new row.
5. The plan's verification commands of such a run include every Verify command of the first note, written as it was; a plan that leaves one out fails its check naming the command.
6. A hand-off written by discovery in such a run does not list a behaviour the record shows as added by the run as existing behaviour; the discovery check fails a hand-off that cites, as existing, a behaviour or criterion id that the run itself added.
7. The independent review of such a run reads the whole change from the run's own base and is handed no quick scope (IRV-B2, unchanged); the outcome gate's criteria are unchanged.
8. Replayed on the state of thread `temperspec/i304` at its second triage visit (rebuilt as a fixture: the commit's file list and the two notes), the run takes the route `plan`, the plan marks the rows of the 2 code files and 2 test files, and the code step starts no edit of them.
9. The specs that own the lane's exit, the second triage visit, the plan's marks and the hand-off state the behaviours above with ids of their own and stay within the spec budget; each new test carries the id of the spec criterion it proves. The package's version follows the repository's version rules with one change note (`CONTRIBUTING.md`, Versions).

Generated files: stamps, `authoring.json`, the installed copy of the rules, the diagram and the outcome revision are renewed by the regeneration step; the version number and the change note's id are assigned at merge. No criterion depends on a step running a command outside `tempergraph.commands.json`.

## Proposed design (not binding)

Checked: `docs/specs/triage.spec.md` (`ts-tri-route`), `docs/specs/code.spec.md` (`ts-code-lane`), `docs/specs/kept-marks.spec.md` (KMK-B1 to KMK-B9), `docs/specs/plan.spec.md` (`ts-plan-form`, `ts-plan-trace`), `docs/specs/discovery.spec.md`, `docs/specs/independent-review.spec.md` (IRV-B2, third scenario), `docs/specs/overview.spec.md`; engine `judge-and-verdict.spec.md` JDG-B9 (the upstream claim), `prompt-rendering.spec.md` PRM-B9. Discovery may choose otherwise and says why.

- A `before` script on triage, run when the visit is over 1 and the first note's route was `quick`, writes `docs/tasks/<task id>.carried.md` from `git diff --numstat` and `git log` against `routing.own_base`, and reads the first note with `git show` from the commit that wrote it. It is committed with the triage step.
- A prompt field `{carried}` (empty when the file is absent) in `prompts/triage.md`, `discovery.md`, `plan.md` and `code.md`, with two sentences each.
- `route_triage` takes `plan` for the case of criterion 3; the triage check allows it.
- The mark rule: a completed mark with the date of the carried commit is accepted when the row's file is in the record and unchanged since (KMK-B3 keeps guarding a later change). KMK-B4 gains the carried record as a second source of a mark.
- The plan check compares the plan's commands with the record's Verify lines by text.
- The code session of a quick run finishes its change before it ends with the upstream line, as in the first case, so the record is whole.

## Out of scope

- The limits of the lane (`r2-quick-limits.md`); when the full suite is required (`i83c.md`); a Verify command that cannot start (`i83b.md`).
- Letting a run that is over a size limit stay in the quick lane, or pausing for a person at the exit.
- A run that goes back from the outcome gate or the review of the quick lane; runs that go back from the code step in the other lanes (they have a plan and its marks).
- Any engine file; a setting that forces a lane (#318).

## Later slices

- The same record for any trip back to triage or discovery from the code step, in every lane.
- The exit decided before the code step ends: a session that sees the overrun asks for the plan without a judged claim.

Likely files: `workflow/temperspec/__init__.py`, `workflow/temperspec/routing.py`, `workflow/temperspec/checks.py`, `workflow/temperspec/specfmt.py`, `prompts/triage.md`, `prompts/discovery.md`, `prompts/plan.md`, `prompts/code.md`, `outcome.json`, `rules/task-notes.rule.md`, `README.md`, the specs named above, `tests/test_quick_lane_runs.py` and one new test file, the plugin manifest and one change note.

Order: after `i83b.md` and `i83c.md` have merged; before or straight after `r2-quick-limits.md`, never beside it (`checks.py`, `specfmt.py`, `outcome.json`, the same documents). Not beside `r3-suite-reuse.md`, `i203b`, `i197b`, `i206b`, `i256`. Independent of the live run on #189 (`i189b`, engine only). Expected lane: full or standard (9 criteria, 4 source files).

Measure after: per run that leaves the quick lane, USD and minutes after the exit, the route of the second visit, lines the code step changed after the exit, and review findings on kept files.

Trial without code: once thread `temperspec/i304` has ended, read what its discovery and plan wrote about the files that existed and what its code step changed; for the next such run, stop it at the second triage visit and start a standard run on its branch with a request that lists the commit, the files and the Verify commands as built.

Owner questions before this is ready:

1. May such a run skip discovery (criterion 3)? It is the larger part of the saving, and it sends a spec edit to the plan without a hand-off.
2. Is a row marked built from the record acceptable under the kept-marks rule, or should the built change stay outside the rows and only be listed?
3. When only a size limit was over and the change is built and verified: always plan (this draft), or go on in the lane with the overrun recorded, or pause?
