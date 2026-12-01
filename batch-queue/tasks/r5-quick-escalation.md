A run that leaves the quick lane goes back to the route decision and takes the bigger flow, and that flow knows what is already built and committed: it neither rebuilds nor contradicts it (issue: #83)

Reworked on the owner's decision of 2026-12-01 (recorded on #83): a run that leaves the quick lane does not skip discovery. When its change is too large for the lane it goes back to the bigger flow. No mechanism is added for this case: the run returns to the decision point the state graph already has (triage and its route) and takes a different branch, and the built change is input to that branch, not a side record. One point is left for the owner to confirm (end of file); it does not block.

Follows `i83b.md` and `i83c.md`; pairs with `r2-quick-limits.md` (that request makes leaving the lane rarer). The area is the package `plugins/temperspec-tgraph` only; no engine change is asked for.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner.

## Measured: what a return carries today, trunk at `b02c34c8`

Package paths are under `plugins/temperspec-tgraph`, engine paths under `plugins/tempergraph`.

- The returns the workflow declares (`workflow/temperspec/__init__.py`): the plan's gate to `discovery` (`:269`); the expand gate to `plan`, `discovery` (`:283`); the code gate to `plan`, `discovery`, `triage` (`:306`); the regeneration gate to `code` on a failed check, 1 trip (`:315`); the independent review to `plan`, `code`, 1 trip (`:335`). The quick lane's exit is the code gate's return to `triage`, taken through the session's upstream line, judged alone in 1 session (engine JDG-B9, PRM-B9).
- What the engine gives the target of a return: a new visit (`unit_entered` with `visit` and `entered_from: back:<unit>`), `ctx.visit` in its check, a counter `loops:<target>`, and a prompt section "Why this unit runs again (sent back by `<unit>`)" that holds the reason: the judged upstream defect, the failing findings of a check numbered (HUM-B16), or a person's feedback (`engine/src/tempergraph/render/prompt.py:97-100`). The section is shown to the first session of that visit of the target only. No unit after the target is told anything about the return.
- What the branch holds: every step's `after` script commits (`_commit`), so the quick code step's work is on the branch before its gate decides. Every check measures the run's change from the run's own base (`routing.own_base`, SBS-B5), so the earlier commits count as the run's change at the code gate and in the review. No prompt names the commits or the files they changed: discovery and plan receive `{request}` and `{triage_note}`, the code step `{triage_note}` and `{plan}`.
- What carries built work across a return today: the plan's Completed marks (spec `kept-marks`, KMK-B1 to KMK-B9). After a return from the code step or the review to the plan, a mark that a commit of the run wrote is kept, the planning steps are told to keep it, and the code step builds only the rows without one. This works where a plan exists; a quick run has none.
- The decision point: `route_triage` (`workflow/temperspec/routing.py:52`) reads the note's values and has four arms: `code` (quick), `plan` (no gap), `discovery_short` (every gap row says `Covered by` a behaviour and a criterion of one spec, `ts-tri-covered`, decision record `short-discovery-visit`) and `read_gap` (full discovery). On a visit after a return the check refuses `quick` (`workflow/temperspec/checks.py:822`); the other three arms are open as on a first visit.
- What the second triage note must hold about the first visit: nothing. The first note's `## Change` section (`Files`, `Tests`, `Verify`, `Specs`) is overwritten.

## Measured: thread `temperspec/i304`, finished 2026-12-01

The first run to leave the lane, read to its end: finished, pushed, 18.53 USD, 33 sessions, 79 minutes from first record to last, no pause.

| Part | USD | Minutes of session time | What it did |
|---|---|---|---|
| Triage, visit 1 (route `quick`) | 0.69 | 2.5 | 1 retry on `ts-tri-route` |
| Code, visit 1 | 1.66 | 7.1 | Built the change, commit `4e2ceb15`: 2 code files 87 lines, 2 test files 137 lines, 2 spec files 11 lines, bookkeeping. Left the lane on the 200-line total |
| Triage, visit 2 | 0.55 | 1.5 | 1 retry on `ts-tri-covered`; route `discovery`; the note lists 0 files, 0 tests, 0 Verify commands |
| `read_gap` | 0.57 | 1.5 | 2 items, 1 retry |
| Discovery | 11.76 | 54.3 | 5 sessions, 2 retries (1 failed check, 1 judge blocker `ts-dis-general`). Changed 6 lines in the 2 spec files the code step had already edited (one criterion id that was defined twice renumbered, one scenario reworded) and wrote a hand-off of 87 lines |
| Plan, 2 visits | 0.85 | 2.6 | 3 rows, all tests: 3 tests renamed to the new id, 2 tests added. No row for the 2 code files |
| Code, visits 2 to 4 | 1.69 | 6.5 | Visit 2: 44 test lines, 0 code lines, then one return to the plan (3 plan lines). Visit 4, after the review: 52 lines in 1 code file, 19 test lines |
| Review, 2 visits; outcome | 0.75 | 2.2 | 1 return to the code step |

- Nothing was rebuilt and nothing contradicted: the 2 code files of commit `4e2ceb15` were not edited again until the review's finding.
- The cost is discovery: 63% of the run's money and 69% of its session time went to a discovery of a change that existed, to end with 6 spec lines. The run cost 18.53 USD against 10.36 USD for the median run that is standard from the start, and against the 13.4 USD the first version of this draft expected.
- The later steps knew of the built change by the sessions' own choice, not by rule: the second triage session wrote in free text that the note "comes back from the code step" with the measured lines, and the code report of visit 1 was in the tree, so the hand-off and the plan say that an earlier code step of the run built the change. No check asks for either sentence, and the second note's lists were empty.
- The second triage visit failed `ts-tri-covered` once and then took the full discovery. The hand-off records that the criterion id of the edited behaviour was defined in two specs.

## Acceptance criteria

1. A run whose change is over a limit of the quick lane returns to triage through the code gate's existing return and leaves triage by one of the arms the route already has, never `quick`. The workflow gains no unit, no route arm, no artifact key and no kind of note or record for this case; a test compares the unit and target lists with today's.
2. The triage note of the visit after that return states what the run has built: that it came back from the code step, on which measure with its number and its limit, each code and test file the branch changed since the run's own base, the spec files it edited, and each Verify command of the first note as it was written. The triage check fails a note that leaves out a changed code or test file or a Verify command, naming it. A note of a first visit, and of a return that changed no file, is checked as today.
3. The route of that visit is decided by today's rule from the note's gap rows and open questions. The built change opens no way from triage to the plan for a note that holds a gap row.
4. The discovery that follows does not describe the run's own work as behaviour that existed before the run: its check fails a hand-off that cites, as existing, a behaviour or criterion id that the run itself added since its own base. A spec line the run already edited is kept, or changed with the reason stated in the hand-off.
5. The plan that follows names every acceptance criterion as today, says which of them the branch already proves and by which test, and holds rows only for what is left to build. Its verification commands include every Verify command the note of criterion 2 lists; a plan that leaves one out fails its check naming the command.
6. The code step that follows changes only what the plan's rows name, and the code gate passes without that session editing the files built before the return. The independent review reads the whole change from the run's own base with no quick scope (IRV-B2, unchanged), and the outcome gate's criteria are unchanged.
7. Replayed on thread `temperspec/i304` at its second triage visit (rebuilt as a fixture: the file list of commit `4e2ceb15` and the first note): a note without the 2 code files, the 2 test files or the first note's Verify commands fails the triage check; a hand-off that cites an id the commit added as existing fails the discovery check; a plan without the Verify commands fails the plan check.
8. The specs that own the lane's exit, the triage note, the hand-off and the plan state the behaviours above with ids of their own and stay within the spec budget; each new test carries the id of the spec criterion it proves. The package's version follows the repository's version rules with one change note (`CONTRIBUTING.md`, Versions).

Generated files: stamps, `authoring.json`, the installed copy of the rules, the diagram and the outcome revision are renewed by the regeneration step; the version number and the change note's id are assigned at merge. No criterion depends on a step running a command outside `tempergraph.commands.json`.

## Proposed design (not binding)

Checked: `docs/specs/triage.spec.md` (`ts-tri-route`, `ts-tri-covered`), `docs/specs/code.spec.md` (`ts-code-lane`), `docs/specs/kept-marks.spec.md` (KMK-B1 to KMK-B9), `docs/specs/plan.spec.md`, `docs/specs/discovery.spec.md`, `docs/specs/side-by-side-runs.spec.md` (SBS-B5), `docs/specs/independent-review.spec.md` (IRV-B2); decision record `short-discovery-visit`; engine `gate-and-human.spec.md` (HUM-B16), `judge-and-verdict.spec.md` (JDG-B9), `prompt-rendering.spec.md` (PRM-B9, PRM-B10). Discovery may choose otherwise and says why.

- The carrier is the triage note, which every later step already receives as `{triage_note}`. The built change is written into it by the triage session of the return visit, which is the one session the engine hands the reason of the return. No prompt field, no file under `docs/tasks/` and no script is added.
- The reason of the visit holds the measure: the code prompt's upstream line for the quick lane names the count, the number and the limit, as the finding of `ts-code-lane` does.
- `prompts/triage.md` says what a visit with a reason from the code step writes: the note's `## Change` section is kept and means "built" (its `Files`, `Tests`, `Verify`, `Specs` lines as the first note had them, corrected to what the branch holds). `rules/task-notes.rule.md` states it.
- `triage_check`, when `ctx.visit > 1`: the note's `Files` and `Tests` are compared with `git diff --name-only` from the run's own base (documents and declared bookkeeping left out, with the one classing function `i83c` adds), and its `Verify` lines with the first note's, read with `git show` from the commit that wrote it.
- The route function does not change. For a note whose every gap row is answered by a spec, the arm `discovery_short` exists today and is open on a return visit: after the quick code step the run's own spec edits are in the branch, so such rows can carry `Covered by`. That arm is a discovery visit with its own gate, not a way around discovery.
- The plan keeps the built work outside its rows, as the plan of `i304` did, so `kept-marks` is unchanged: no mark is written for work that no plan row asked for.
- The discovery check already reads every Markdown file changed since the run's own base (`workflow/temperspec/checks.py:356-365`, `:670-687`); the ids those changes added are the set criterion 4 needs.
- `prompts/discovery.md` and `prompts/plan.md` gain one sentence each: when the triage note says the run came back from the code step, its `## Change` section lists the run's own work.

## Out of scope

- A route from triage to the plan for a run that left the quick lane with a gap row (skipping discovery): refused by the owner.
- A carried-change record, a new prompt field, or a plan mark for work built before the plan existed.
- The limits of the lane (`r2-quick-limits.md`); when the full suite is required (`i83c.md`); a Verify command that cannot start (`i83b.md`).
- Letting a run that is over a size limit stay in the quick lane, or pausing for a person at the exit.
- Any change to the rule of the short discovery visit, and what a discovery of a built change costs (#316, `r1-discovery.md`).
- Any engine file; a setting that forces a lane (#318).

## Later slices

- The same statement in the note for a return to triage or discovery from the code step in the other lanes (6 such returns in 43 runs).
- The exit decided before the code step ends.

Likely files: `workflow/temperspec/checks.py`, `workflow/temperspec/specfmt.py`, `prompts/triage.md`, `prompts/discovery.md`, `prompts/plan.md`, `prompts/code.md`, `judges/triage.md`, `outcome.json`, `rules/task-notes.rule.md` and its installed copy, `README.md`, the specs named above, `tests/test_quick_lane_runs.py` and one new test file, the plugin manifest and one change note.

Order: after `i83b.md` and `i83c.md` have merged; straight after `r2-quick-limits.md`, never beside it (`checks.py`, `specfmt.py`, `outcome.json`, the same documents). Not beside `r3-suite-reuse.md`, `i203b`, `i197b`, `i206b`, `i256`. Independent of the run on #189 (`i189b`, engine only). Expected lane: standard (8 criteria, 2 source files, 4 prompts).

Measure after, per run that leaves the quick lane, against `i304`: USD and minutes of discovery after the return (11.76 USD, 54.3 minutes); the arm of the second visit; lines the code step changed in files built before the return (0 before the review); review findings on those files; the run's total against the standard median (18.53 against 10.36 USD).

To confirm with the owner, not blocking: a return visit whose every gap row is covered by a spec takes the short discovery arm by today's rule. Until answered: today's rule stands and this request does not touch it.
