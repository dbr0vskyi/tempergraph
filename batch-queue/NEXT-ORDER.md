# Order of the next runs

## State and order on 2026-12-04 and 2026-12-05 (holds over the sections below)

- 2026-12-05, evening, owner decision D42 (was Q32; holds over the lines below): a run only flags a criterion it cannot reach, with the reason; the task is adjusted outside the run by a person or an orchestrating agent who verifies the reason (hand-over, "Decided 2026-12-05, a criterion that cannot be met"). `h2a` (#402) was STOPPED by the operator at its code gate (32.92 USD; its suite ended at its limit four times, #450; its code never judged); its landing review has five blocking findings (hand-over, State); it is PARKED and does not land as built. New request `h2a2-run-flags-task-adjusted-outside` (#402, 5 criteria, ENGINE with a package part) replaces its branch: slot 1, after `d3` (live), ahead of `h1`; it starts only when the owner has answered Q39 (the same thread or a new run; whether "fixed at landing" is kept), and while it waits slot 1 takes `h1` and comes back. No run waits for `h2a` to land any more: `d3` is live; `g4a` starts when `f9` has landed; `i287a` when `g4a` has landed; `g2` when `g4a` and `f9` have landed, after `d3` where possible. Where a line or a table row below names `h2a` as a run not to run beside, read `h2a2`. `h2a2` runs beside none of `g4a`, `i287a`, `g2`, `g4b`, `q8`, `m7`, `d3`, `h1`; it does not hold slot 2, and is started when the run then live in slot 2 shares no file with it.
- 2026-12-05, an owner's answers (#287; operator's decision; holds over the lines below): `i287.md` is split before launch (rule 16). `i287a-answers-reach-sessions` (ENGINE, 5 criteria) goes to slot 2 after `g4a`, ahead of `g2`: 3 of the last 5 runs asked their owner a question and each cost an operator answer or a retry session at `discovery` (`temperspec/h2a`, `temperspec/m5`, `temperspec/m6`; 12 refused reads of the answers file). It starts when `h2a` and `g4a` have landed and may run beside the package-only runs of slot 1. `i287b-handoff-against-answers` (PACKAGE, 3 criteria) keeps the place of `i287` in slot 1 and waits for `i287a`. Until `i287a` lands, the operator's rule for such a pause is in the hand-over ("Rules added 2026-12-04", first line). New issue #455 (a judge's answer that leaves out criteria), no request file yet.
- 2026-12-05, state of the runs (holds over the lines below): `m5` (#395) finished (14.41 USD), prepared on the side branch `land/m5` (head `4189419d`), change note `E0.11.0-15`; `f9` (#398) is being prepared on `land/f9` (`E0.11.0-14`) and lands first; `m6` (#283) is live in slot 2; `h2a` is live in slot 1. Owner question Q38 is open (threads with a `loop_dry_run` segment and cause rates).
- 2026-12-05, a gate's limit (#450; operator's decision; holds over the lines below): two new ENGINE requests, both ready. `g4a-gate-limit-settable-and-reported` goes to the FRONT of slot 2, ahead of `g2`: every run that changes the engine now pauses at its code gate or its outcome gate (the engine suite alone took 1,634.66 s of a limit of 1,800 s; `h2a` had it ended three times in one visit, twice with no other run on the machine). `g4b-gate-limit-follows-durations` follows `g2`. Slot 2: `f9` (live) → `g4a` → `g2` → `g4b` → `q8` → as below. `g4a` starts when `h2a` (`run-outcome.spec.md`, the pause block, an engine decision record) and `f9` (`settings.py`) have landed; it may run beside `d3`. `g4a` and `g2` share `run/checks.py`, `run/check_worker.py`, `run/nodes.py`, `settings.py` and the command specs and do not run side by side; `g4a` is first because the run of `g2` changes the engine and would pause at its own gates, and because the waits `g2` adds lengthen a command's time on the clock (the engine already leaves a wait out of every limit, TRN-B5, and `g4a` keeps that for each limit it makes settable). `g2` keeps its other conditions (after `d3` where possible). Stop-gap meanwhile: the code gate of `temperspec` has 3,600 s on the side branch `land/g3-and-review-cases` (`2849b00a`); the outcome gate's 1,800 s is fixed in the engine until `g4a` lands. Rule for operators meanwhile: at a `command_killed` pause with no other run on the machine, `retry` is answered once at most; after a second kill land and register the stop-gap, or wait for `g4a` (hand-over, "Rules added 2026-12-04").
- 2026-12-05, owner decision D40 (was Q31; holds over the lines below): a command's first start may wait for the machine's turn ("Yes, command first start can be waited"). `g2` (#437) is released: it starts when `h2a` has landed (not side by side: each adds an engine decision record), at the front of slot 2, and after `d3` has landed where possible; its record replaces the record of `g1` whole and restates the parts that still hold (D38, rule 1). It shares `settings.py` with `f9`, so it also waits for `f9` to land.
- 2026-12-05, state (holds over the lines below): `g3` (#430) finished with no pause (13.06 USD) and is merged with the 48 calibration cases on the side branch `land/g3-and-review-cases` (head `d751651c`: merges `3bd9ebb1` and `26a90ecd`, landing fix `d6f9461c`, change notes `fa75cc2a` (`E0.11.0-13`) and `263ee0e1` (`E0.8.0-6`), stamps `d751651c`). Targeted checks passed; the full engine and package suites and the fast-forward of trunk are still to do, when no run's gate is running. `f9` (#398) is live in slot 2 (started in place of `q8`, which may not run beside `h2a`); it is paused at its independent review on the loop budget with a valid new blocking finding, to be answered `back:code` when the code check of `h2a` has finished. `h2a` (#402) is live in slot 1, in its code step.
- 2026-12-05, owner decision D41: the 50 labels of `independent_review` are approved as written; the operator runs `drafts/label-ir.sh dbr0vskyi` once the cases are on trunk and the registered package points at them (relayed form if the label verb has one; no workaround if the engine does not count them: they wait for `j1b` or the owner), then `evals bar`, then `evals score temperspec independent_review --cap 12`.
- 2026-12-05, owed at the next landing: the ledger rows, the result comment on #430, seven follow-up issues from the landing review of `g3` and three from the review of `f9` (hand-over, State).
- 2026-12-04, night, owner decisions D39 on judge calibration (added beside the lines below, which stand): three new ENGINE requests under the umbrella `j1-judges-scored-from-real-runs`, all ready, in slot 2 after `g3` (live) and `q8`, one at a time: `j1a-case-from-a-judged-visit` (#446; a case from a judged visit, text only as a neutral rewrite, the reach declaration) → `j1b-prepared-labels-confirmed-in-bulk` (#447) → `j1c-defects-no-criterion-covers` (#448). They are what blocks the loop from testing its own judges (`evals bar`: 12 of 12 gates `unscored`). Limits: the three share `cli/improve.py` (not beside each other, `f5`, `f4b`, `f2b`, `m5`, `i282`, `i280`, `i295b`, `i296`, `i256`, `i210b`, `i196c`, `i301b`); `j1a`, `j1b`: `improve/calibration.py` (`i296`, `i303`), `judge-calibration.spec.md`, the evals skill; `j1a`, `j1c`: `improve/harvest.py`, `lifecycle-and-evals.spec.md`; `j1c`: `observe/labels.py`, the feedback spec, `run-outcome.spec.md` (`h2a`, `q4`, `q1`, `i280`); a verb added to `engine-cli.spec.md`: not beside `a1`, `a3`, `a3b`, `o1b`, `o1c`, `o2`, `o2b`, `o4`, `i277c`; `j1a` with a decision record: not beside `h2a`, `g2`, `p1`. They may run beside `g3`, `q8`, #441, `m7`, `f9`, `m6` and a package-only run (`d3`, `h1`, `q5`, `q6`, `q7`). `g2` keeps its rule and goes to the front of slot 2 when it is released. Meanwhile, by hand: the owner calibrates `independent_review` first (5 criteria per case, 48 real visits; neutral rewrites by a sub-agent on a side branch as a tracked hand change; labels confirmed by the owner from the review sheet; scoring under a 12 USD cap); `code` waits for `j1a` and `j1b`.
- 2026-12-04, night, owner decision D38 on decision records (holds over the next lines): new request `d3-records-never-override-in-part` (#445, PACKAGE, ready) is next in slot 1 after `h2a`, ahead of `h1`; it starts when `h2a` has landed (the package's `checks.py`). Beside it slot 2 takes an engine-only request (`g3` while live, then `m7`, `f9`, `m5`, `m6`), not `q8` or #441. `g2` is launched after `d3` has landed where possible. Until `d3` lands the operator applies rule 1 of D38 by hand at each landing review (first: `h2a` stands beside `overrides-never-change-what-verifies-the-work`; `g2` replaces the record of `g1` whole).
- 2026-12-04, night, after the landing of `g1` (holds over the next lines): `g1` (#400) has landed (merge `c96060df`; landing commits `a9a30fdc`, `f4c30d4b`, `29df62dc`, `1cc7c4b7`; 49.51 USD); trunk `dbr0vskyi/trunk` at `d4679eee`; change notes to `E0.11.0-12` and `E0.8.0-5`; installed engine 0.11.0, digest `1bb74d0b7df2`. #400 stays open, `queued`, for #437.
- Live: `temperspec/h2a` (#402) in slot 1 and `temperspec/g3` (#430) in slot 2, both claimed. Wait: `~/tg-runs/waitany.sh temperspec/h2a temperspec/g3` in the background (exit 75: call it again).
- `g2` (#437) is released (owner, 2026-12-05, D40, was Q31: a command's first start may wait for the machine's turn); it starts when `h2a` has landed and does not run beside `h2a`.
- Next (changed by the D38 line above: slot 1 takes `d3`, then `h1`): slot 1 `h1`; slot 2 `q8`, then #441 (no request file yet) and on as in the line below.
- Staggering stays by hand until `g2` lands: the code and outcome gates of the two live runs must not overlap.
- At the next landing: the decision record of `g1` gets a status line and a row in `plugins/tempergraph/docs/adr/README.md` (pointer and status only).
- 2026-12-04, night, later (holds over the next lines): request files are written for #437 (`g2-long-commands-never-overlap`), #430 (`g3-regeneration-renews-a-stale-diagram`) and #431 (`q8-docs-to-update-reads-the-list`); they take the places of those issues in slot 2. Shared-file limits corrected with them: `g2` not beside `h2a` or `p1` (an engine decision record); `g3` is engine only and may run beside `q8`, `h2a` and the package requests; `q8` may run beside `q7`. One point for the owner before `g2` is launched: its criterion 2 (a first start may wait) reverses one clause of criterion 4 of `g1` and what the record of `g1` gave up (F5); the run writes a superseding record.
- 2026-12-04, night (holds over the next lines): `f10` (#371, merge `50de63b1`, 1.95 USD) and `m2` (#392, merge `19bd77c5`, 22.20 USD, 5 operator answers) have landed; trunk `dbr0vskyi/trunk` at `36bd95cc`; change notes to `E0.11.0-11` and `E0.8.0-5`; installed engine 0.11.0, digest `f4f1fe263dbc`. `g1` (#400) has ended (49.51 USD, 6 operator answers) and its landing is in progress; #400 stays open for #437. No run is live.
- Note of the landing review of `g1`, not verified: until the follow-up #437 lands, code and outcome gates are staggered by hand; workaround `--set run.self_check_defer_share=0.5`.
- New issues, none with a request file yet: #437 to #440 (`g1`), #441 to #444 (`m2`), #430 and #431 (the run of `m2`). #437 is first in slot 2.
- 2026-12-04, evening (holds over the next lines): the owner accepted every recommendation (G1 to G8, D1, D2, Q27 to Q30) with the rule generic first; ten requests `q1` to `q7` and `e1` to `e3` are in the order below.
- 2026-12-04, later: `g1` is live in slot 1 and `m2` in slot 2. Order below; `h2a` and `h1` are next in slot 1 (confirmed by the owner, D37).
- No run is live (2026-12-04, morning). Next: `g1` in slot 1; `m7` is first in slot 2 and does not run beside `g1` (both edit `run/gate.py`), so beside `g1` slot 2 takes `f10`.
- Landed 2026-12-04, morning, as one merge (`91c4952c`): `d2` (#399, merge `a86013c2`, 9.58 USD), `m3` (#394, merge `79c09476`, 10.96 USD), `m4` as thread `m4b` (#396, merge `e7082eae`; stopped by the operator at its fourth review visit, 40.13 USD, landed with a review) and `i325` (#325, merge `731ff104`, 12.76 USD). Earlier that day: `f1b` (part of #367, merge `3d874fdc`) and `m1` (#391, merge `18c5f978`). Trunk `dbr0vskyi/trunk` at `fda0da95`; engine 0.11.0 (change notes to `E0.11.0-9`) and `temperspec-tgraph` 0.8.0 (to `E0.8.0-3`), not released; installed engine 0.11.0, digest `6705029216bd`; `temperspec` registered as `0.8.0+d9297e11550c`; stage pull request #385 (draft).
- Owed after the next runs: the recurrence count for #382 (the share of `gap_finding` values over 2,400, `value_overflow` records at `read_gap`, `judge_blocked:ts-rdg-answers` blocks per judgement), posted on #382.
- First run after a landing: review and grade what the loop filed, read with `tempergraph improve reports`.
- `launch.sh` is retired from the operator's tools: starts and resumes are `tempergraph run|resume … --detach`.
- New issues of the landings: #401 (`--pause-before` is per call by design; documentation), #402 (a criterion that cannot be met), #403 (a draft pull request and a reopen are not reports), #404 (script results are not sized). Of the landing of 2026-12-04, morning: #415 (four kinds of repeat #396 left), #416 (a command that verifies nothing is marked environmental), #417 (a plan adds a command no step has run).
- Runs are started with `tempergraph run … --detach --set run.loop_issue_cap=50` until `f9` lands.
- `--pause-before` holds for the call that carries it only (by design; #401), so it does not survive a resume (seen on `m1`) and cannot stagger suites: until `g1` lands the second run starts only when the first is past its code gate, or the risk is accepted for a run whose verification is short.
- Owner answers of 2026-12-03 and 2026-12-04: hand-over, D16 to D33. Q27 to Q30 answered on 2026-12-04, evening (D34 to D37); `OWNER-QUESTIONS.md` holds the owner's own actions only.

Slot 1 (the queue): `d3` (LIVE, #445) → `h2a2` (#402, the follow-up of the stopped `h2a`; D42; only when Q39 is answered; while it waits slot 1 takes `h1` and comes back) → `h1` → `q5` (`q5a`, `q5b`) → `q6` → `q2` → `q4` → `q3` → `q1` → `f1a` → `f2a` → `f5` → `f4b` → `f2b` → `rel1` → `i287b` (when `i287a` has landed) → `r1-discovery` → `h4` → `h3` → `e1` → `e2` (DRAFT) → `e3` (DRAFT) → the rest as before (`o1b` → `o2` → `o4` → `o2b` → `o1c` → `s1` → `a1` → `a2` → `a3` → `a3b` → `i307b` → `r3-suite-reuse` → `i303` → `i301a` → `i301b` → `i210b` → `i208b` → `i283` → `i228a` → `i83b`, `i83c` → `r6`, `r4`, `r2`, `r5` → `i280` → `i277c-cost-signal` → `i295b` → `i296`, `i256`, `i211a`, `i203b`, `i282`, `i255b`, `i196c`; after the measure of `i134`: `i134j`; parked: `i134a`, `i134b`). Landed: `d2`, `i325`, `g1`. Stopped and parked, not landing as built: `h2a` (2026-12-05; replaced by `h2a2`). Small, beside an engine-only run from `q2` on, or after `q6`: `q7` (#391).

Slot 2 (the loop's own issues and what blocks the loop from fixing them): `g3` (ended, merged on the side branch `land/g3-and-review-cases`, #430) → `f9` (LIVE, #398; started in place of `q8`) → `g4a` (#450, part 1; FRONT, ahead of `g2`: when `f9` has landed; beside `d3`) → `i287a` (#287, the engine part; after `g4a`, ahead of `g2`: when `g4a` has landed) → released (D40), when `g4a` and `f9` have landed, and after `d3` has landed where possible: `g2` (#437, the follow-up of `g1`) → `g4b` (#450, part 2) → `q8` (#431) → #441 → `m7` (#412) → #443 → #438, #439 → `m5` → `m6` → the rerun of the loop's proposer for #384 (an operator step, about 2 USD; D36) → the follow-up of #396 (#415; no request file yet) → #442 → #440, #444 → `p1` (`p1a`, then `p1b`; after `m6` because it shares `improve/proposals.py` with `m6`), falling back to slot 1's next request that shares no file. The issues named by number have no request file yet: each is passed over until its request is written and keeps its place. Landed: `m3`, `m4`, `f10`, `m2`.

Owner, 2026-12-04, evening: every recommendation accepted (G1 to G8, D1, D2, Q27 to Q30; hand-over, "Decided 2026-12-04, gates and delegation"), with the rule generic first (hand-over, rule 18): each request below is ENGINE (generic: stated for any workflow, proven with an engine fixture that names no workflow) or PACKAGE (temperspec).

What shared files force (no place in the lines above was changed):

- `m7` and `h2a` (`run/gate.py`, `run/judging.py`) do not run side by side: beside `h2a` slot 2 takes `f9`, `m5` or `m6`; `m7` runs beside `h1`, `q5` or `q6`.
- `q2` starts when `h2a` and `m7` have landed; if slot 1 reaches it earlier it takes `f1a` first. `q2`, `q4`, `q3` run one at a time and none beside `m7`.
- `h1`, `q5`, `q6`, `q7` (the package's `checks.py`, `outcome.json`, `__init__.py`) do not run beside each other (`m2` has landed).
- `q1` does not run beside `m6` or `p1` (`improve/proposals.py`); `q1` and `p1` share the home of the engine's rule files, and the first to land builds it.
- Added 2026-12-04, night, with the new issues of the landings of `f10`, `m2` and `g1` (the limits above are kept):
  - `g2` (#437) is first in slot 2 because it removes the by-hand staggering of code and outcome gates. Its fix touches the same engine files as `g1` (`run/checks.py`, `run/command_turn.py`, `run/check_worker.py`, `run/nodes.py`, `settings.py`, the command turn spec and `commands-left-to-the-gate.spec.md`), so it starts only when `g1` has landed, and it takes `g1`'s limits: not beside `r3-suite-reuse`, `a2`, `i287`, `i303`, `i211a`, `i255b` (the command runner), `f9`, `i208b`, `e1` (`settings.py`), `q3`, `e2`, `i295a`, `i295b` (`run/nodes.py`), nor beside #438, #439 or #440, which edit the same files; those three run one at a time. Corrected with the request file (2026-12-04): `g2` supersedes the record of `g1` with a new engine decision record, so it also does not run beside `h2a` or `p1`. `g2` and `h2a` do not run side by side either (each adds an engine decision record): while one is live the other slot takes its next request that shares no file (beside `g2`: `h1`; beside `h2a`: `g3`).
  - Corrected with the request files (2026-12-04): `g3` (#430) edits engine files only (`author/verify.py`, `package/selftest.py`, `package/stamp.py`, `blueprint-and-scaffold.spec.md`; if it takes the declaration instead, `tempergraph.regenerations.json` and the package's `regeneration.spec.md`): not beside `i206b`, `i256`, `i296`, `i228a`, and on the declaration's way `i203b`, `i83c`, `r2`, `r3-suite-reuse`; it shares no file with `g2`, `q8`, `h2a`, `h1`, `q5`, `q6`, `q7` or #441 and may run beside each. `q8` (#431; the package's `specfmt.py`, `checks.py`, `rules/plan.rule.md`, `prompts/plan.md`, `prompts/expand.md`, the plan and expand fixtures, perhaps `outcome.json`) and #441 (`prompts/expand.md`, `checks.py`) do not run beside `h1`, `q5`, `q6`, `h4`, `h3`, `i287`, `r1-discovery`, `i203b`, `r4` or each other; `q8` shares no file with `q7` (the package's `__init__.py`, the reading files) and may run beside it; each may run beside an engine-only run.
  - #443 edits `run/judging.py` and the package's phase files: not beside `m7`, `h2a`, `q2`, `q4`, #441. #442 edits `run/nodes.py`, `run/mapping.py` and `map-unit.spec.md`: not beside `q3`, `i287`, `i303`, `e2`, `g2`, #444.
- Added 2026-12-04, night, with `d3` (#445, D38): `d3` (the package's `rules/decision.rule.md`, `checks.py`, `specfmt.py`, `outcome.json`, the triage and discovery briefs, `judges/discovery.md`, `discovery.spec.md`, `architectural-behaviours.spec.md`) does not run beside `h2a` (unless its engine part is the one live), `h1`, `q5`, `q6`, `q7`, `q8`, `h4`, `h3`, `e3`, `i287`, `i307b`, `i134j`, `r1-discovery`, `r3-suite-reuse`, `i83b`, `i83c`, `i203b`, `r2`, `r4`, `r5`, `r6` or #441. No other queued request edits the decision rule or its template; the installed copies are renewed at merge. It may run beside an engine-only run (`g3`, `m7`, `f9`, `m5`, `m6`, `g2`); `g2` is launched after it has landed where possible.
- Added 2026-12-05 with `i287a` and `i287b` (#287): where a limit line or a table row names `i287`, read `i287a` for the engine's files and `i287b` for the package's. `i287a` (`run/asking.py`, `run/gate.py`, `run/nodes.py` or `render/`, `run/judging.py`, `model/validate.py`, the stop document and `status`, `ask-unit.spec.md`): not beside `h2a`, `m7`, `q2`, `q3`, `r3-suite-reuse`, `a2`, `g4a`, `g4b`, `g2`, `e2`, `i303`, `i295a`, `i295b`, `q4`, `i204b`, `o1b`, `o1c`, `o2`, #442, #443; it shares no file with `d3`, `h1`, `q5`, `q6`, `q7`, `q8`, `e3`, `r1-discovery`, `j1b`, `m6` and may run beside each. `i287b` (the package's `checks.py`, `prompts/discovery.md`, `judges/discovery.md`, `discovery.spec.md`): not beside `h2a` (unless its engine part is the one live), `d3`, `h1`, `q5`, `q6`, `q7`, `q8`, `h4`, `h3`, `e3`, `i307b`, `i134j`, `r1-discovery`, `r3-suite-reuse`, `i83b`, `i83c`, `i203b`, `r2`, `r4`, `r5`, `r6`, #441.
- Added 2026-12-05 with `g4a` and `g4b` (#450): both edit the command runner and take the limits of `g2` (`run/checks.py`, `run/check_worker.py`: not beside `g2`, each other, `r3-suite-reuse`, `a2`, `i287`, `i303`, `i211a`, `i255b`, #438, #439, #440; `run/nodes.py`: `q3`, `e2`, `i295a`, `i295b`, #442; `settings.py`: `f9`, `i208b`, `e1`; `contracts.py` or the check contract spec: `q1` to `q4`, `e1`). `g4a` also edits `run/outcome.py`, `run-outcome.spec.md` and the pause block of the stop document and `status`: not beside `h2a`, `j1c`, `q1`, `q4`, `i280`, `m7`, `o1b`, `o1c`, `o2`, `i295b`. A run of the two that writes an engine decision record does not run beside `h2a`, `p1`, `j1a` (or `g2`). Both may run beside a package-only run (`d3`, `h1`, `q5`, `q6`, `q7`, `q8`), `j1b`, `m5`, `m6`; `g4a` beside `j1a` if neither writes a record; `g4b` beside `m7` and `j1c`. `g3` has landed on its side branch and shares no file with either. So beside `g4a` slot 1 takes `d3`, then `h1`; `m7` and `j1c` wait for `g4a` to land.
- Added 2026-12-05, evening, with `h2a2` (#402, D42): `h2a2` takes the limits of `h2a` (`run/gate.py`, `run/judging.py`, `run/rerun.py`, the stop document and `status`, `gate-and-human.spec.md`, the package's `checks.py` and the review's files, an engine decision record) and adds `run/nodes.py`, `run/outcome_record.py`, `run-outcome.spec.md`, the package's `outcome.json` and `judges/code.md`. Not beside: `g4a` (`run/nodes.py`, `run-outcome.spec.md`, the stop document and `status`), `i287a` (`run/gate.py`, `run/judging.py`, `run/nodes.py`, the stop document and `status`), `g2` and `g4b` (`run/nodes.py`, an engine decision record), `m7` (`run/gate.py`, `run/judging.py`), `q8`, `d3`, `h1` (the package's `checks.py`; `outcome.json`; the review's brief), and `q2`, `q3`, `q4`, `j1c`, `q1`, `i280`, #443, #441, `i287b`, `q5`, `q6`, `h4`, `h3`, `p1`, `j1a` if it writes a record. May run beside `m5`, `m6`, `j1b`, and `j1a` if it writes no record. `q2` starts when `h2a2` and `m7` have landed. `h2a2` does not hold slot 2: `g4a`, `i287a` and `g2` go ahead beside `d3` and `h1`. The operator's note: `h2a2` is started when `g4a` has landed or the stop-gap limit of the code gate is on trunk and registered, because the stopped run ended at that limit.
- `m7` (#412) and `q2` (#422) both change how a gate treats what a judge flags. They do not contradict; `m7` goes first, and `q2` leaves the gap flag as `m7` leaves it. The point to check at `q2`'s launch is in the hand-over's Order section.

Why `h2a` and `h1` go first (confirmed by the owner, D37): they remove the two largest groups of hand changes a ready request can remove now (`HAND-CHANGES.md`, 89 rows: 16 rows of tests that bypass the real path for `h1`; 11 rows for `h2a`, which is also the base of the 26 rows the run's reviews did not see) and the two 40 USD loops (`f1b` 38.52 USD, `m4b` 40.13 USD). `h2a` starts when `g1` has landed (both edit `run/gate.py`).

| Request | Issue | State | Criteria | Must not run beside |
|---|---|---|---|---|
| `d3-records-never-override-in-part.md` | #445 (D38; related #325, #399, #402, #437) | LIVE in slot 1 (2026-12-05); PACKAGE; ahead of `h2a2` and `h1`; before `g2` is launched where possible | 5 | the package's `checks.py`, `specfmt.py`, `outcome.json`: `h2a` (unless its engine part is the one live), `h1`, `q5`, `q6`, `q8`, `h4`, `h3`, `i287`, `i307b`, `i134j`, `r1-discovery`, `r3-suite-reuse`, `i83b`, `i83c`, `i203b`, `r2`, `r4`, `r5`, `r6`, #441; `prompts/triage.md`, `prompts/discovery.md`, `judges/discovery.md`, `discovery.spec.md`, `architectural-behaviours.spec.md`: `q7`, `e3`, `r1-discovery`, `h4`, `i287`, `i307b`; `rules/decision.rule.md`: no other queued request; shares no file with `g2`, `g3`, `m7`, `f9`, `m5`, `m6`; expected lane standard |
| `g4a-gate-limit-settable-and-reported.md` | #450, part 1 (related #400, #437, #288, #415) | ready; ENGINE; FRONT of slot 2, ahead of `g2` (operator, 2026-12-05); starts when `f9` has landed; not beside `h2a2` | 5 | the command runner (`run/checks.py`, `run/check_worker.py`): `g2`, `g4b`, `r3-suite-reuse`, `a2`, `i287`, `i303`, `i211a`, `i255b`, #438, #439, #440; `run/nodes.py`: `q3`, `e2`, `i295a`, `i295b`, #442; `settings.py`: `f9`, `i208b`, `e1`; `contracts.py`, the check contract spec: `q1` to `q4`, `e1`; `run/outcome.py`, `run-outcome.spec.md`: `h2a`, `j1c`, `q1`, `q4`, `i280`; the stop document and `status`: `h2a`, `m7`, `o1b`, `o1c`, `o2`, `i295b`; if it writes an engine decision record: `h2a`, `g2`, `p1`, `j1a`; may run beside a package-only run, `j1b`, `m5`, `m6`; expected lane standard |
| `g4b-gate-limit-follows-durations.md` | #450, part 2 | ready; ENGINE; slot 2, after `g2` (it states its rule on what `g2` leaves in `run/checks.py`) | 5 | as `g2`, and `g2`, `g4a`; the check contract spec: `q1` to `q4`, `e1`; if it writes an engine decision record: `h2a`, `p1`, `j1a`; may run beside a package-only run, `m7`, `j1b`, `j1c`, `m5`, `m6`; expected lane standard |
| `g2-long-commands-never-overlap.md` | #437 (follow-up of #400) | released (owner, 2026-12-05, D40, was Q31: a first start may wait; it reverses one clause of criterion 4 of `g1` and takes up the force F5 its record gave up); ENGINE; slot 2 after `g4a` and `i287a`, when `g4a` and `f9` have landed, after `d3` where possible; not beside `h2a2`; its record replaces the record of `g1` whole (D38, rule 1) | 5 | the files of `g1` (`run/checks.py`, `run/command_turn.py`, `run/check_worker.py`): `r3-suite-reuse`, `a2`, `i287`, `i303`, `i211a`, `i255b`, #438, #439, #440; `run/nodes.py`: `q3`, `e2`, `i295a`, `i295b`, #442; `settings.py`: `f9`, `i208b`, `e1`; a request that adds an engine decision record or edits `docs/adr/README.md`: `h2a`, `p1`; may run beside a package-only run and `g3`; expected lane standard |
| `g3-regeneration-renews-a-stale-diagram.md` | #430 (related #203, #313, #259) | LIVE in slot 2 (2026-12-04, night); ENGINE, with one proof in the package's tests | 4 | `author/verify.py`, `package/selftest.py`, `package/stamp.py`, `blueprint-and-scaffold.spec.md`: `i206b`, `i256`, `i296`, `i228a`; if it changes the declaration instead, `tempergraph.regenerations.json` and the package's `regeneration.spec.md`: `i203b`, `i83c`, `r2`, `r3-suite-reuse`; shares no file with `g2`, `q8`, `h2a`, `h1`, `q5`, `q6`, `q7`; expected lane standard |
| `q8-docs-to-update-reads-the-list.md` | #431 (related #425) | ready, small; PACKAGE | 4 | the package's `specfmt.py`, `checks.py`, perhaps `outcome.json`: `h1`, `q5`, `q6`, `h2a` (unless its engine part is the one live), `h4`, `h3`, `i287`, `i307b`, `i134j`, `r1-discovery`, `r3-suite-reuse`, `i83b`, `i83c`, `r2`, `r5`, `r6`; `rules/plan.rule.md`, `prompts/plan.md`, `prompts/expand.md`, the plan and expand fixtures: `i203b`, `r4`, #441; shares no file with `q7`, `g2`, `g3`; expected lane standard, small |
| none yet | #441 (follow-up of #392) | no request file; PACKAGE | 4 | the package's `prompts/expand.md`, `checks.py`, `phase-coding.spec.md`: as `q5`, and `q8`, #443 |
| none yet | #443 (follow-up of #392; #203 item 3) | no request file; ENGINE with a package part | 4 | `run/judging.py`: `m7`, `h2a`, `q2`, `q4`, `i303`, `i204b`; the package's phase files: #441 |
| none yet | #438, #439 (follow-ups of #400) | no request files; ENGINE; one at a time | 3, 4 | as `g2`, and `g2` |
| none yet | #442 (follow-up of #392) | no request file; ENGINE with a package part | 4 | `run/nodes.py`, `run/mapping.py`, `map-unit.spec.md`: `q3`, `i287`, `i303`, `e2`, `g2`, #444 |
| none yet | #440 (follow-ups of #400), #444 (follow-ups of #392) | no request files; small | 4, 4 | #440 as `g2`; #444 as #442 |
| `q5-temperspec-gate-noise.md` | #425 (related #134, #379, #203) | ready; PACKAGE; two slices `q5a` (criteria 1, 2), `q5b` (3, 4) | 5 | the package's `checks.py`, `specfmt.py`, `outcome.json`: `h1`, `h2a` (unless its engine part is the one live), `q6`, `q7`, `i287`, `i307b`, `i134j`, `r1-discovery`, `r3-suite-reuse`, `h4`, `h3`, `i83b`, `i83c`, `i203b`, `m2`, `r2`, `r4`, `r5`, `r6`; `judges/code.md`, `code.spec.md`: `i291`; expected lane standard |
| `q6-requirement-reading-before-code-gate.md` | #426 (related #307, #418) | ready; PACKAGE; relies on the existing concurrent map (MAP-B9 to MAP-B12) and check evidence to the judge (JDG-B11); split `q6a` (1 to 3), `q6b` (4) if too large | 5 | the package's `__init__.py`, `checks.py`, `outcome.json`: as `q5`, and `q5`, `e3`; the review's files: `i206b`, `h2b`; expected lane standard |
| `q2-not-decided-and-remarks.md` | #422 (related #412, #416, #402) | ready; ENGINE; after `h2a` and `m7` have landed | 5 | `run/gate.py`: `g1`, `h2a`, `m7`, `q3`, `r3-suite-reuse`, `a2`, `i287`; `run/judging.py`, `judge-and-verdict.spec.md`: `h2a`, `m7`, `q4`, `i303`, `i204b`; `contracts.py`, the check contract spec: `q1`, `q3`, `q4`, `e1`; the stop document and `status`: `o1b`, `o1c`, `o2`, `i295b`; `gate-and-human.spec.md`: `a1`, `a2`, `i211a`; expected lane standard |
| `q4-criteria-selected-before-judging.md` | #424 | ready; ENGINE; after `q2` | 5 | `run/judging.py`, `judge-and-verdict.spec.md`: `h2a`, `m7`, `q2`, `i303`, `i204b`; `contracts.py`, `run-outcome.spec.md`: `q1`, `q2`, `q3`, `e1`; expected lane standard |
| `q3-normalise-before-check.md` | #423 | ready; ENGINE | 5 | `run/gate.py`: `g1`, `h2a`, `m7`, `q2`, `r3-suite-reuse`, `a2`, `i287`; `run/nodes.py`: `i287`, `i303`, `i295a`, `i295b`, `e2`; `contracts.py`, the check contract spec: `q1`, `q2`, `q4`, `e1`; expected lane standard |
| `q1-gate-rules-and-audit.md` | #421 | ready; ENGINE; findings advisory at first | 5 | `improve/proposals.py`: `m6`, `p1`, `i283`, `i282`, `i228a`; the audit's files: `i134j`; `contracts.py`, `run-outcome.spec.md`: `q2`, `q3`, `q4`, `e1`; expected lane standard |
| `q7-reading-gate-asks.md` | #391 (D35; related #413) | ready, small; PACKAGE; relies on MAP-B10 (exists) | 3 | the package's `__init__.py`, `prompts/discovery.md`, the reading specs: `q5`, `q6`, `e3`, `r1-discovery`, `h4`, `i287`, `m2`; expected lane quick if within the limits |
| `e1-delegation-capability.md` | #427 | ready; ENGINE; split `e1a` (1, 5), `e1b` (2 to 4) if too large | 5 | `executors/` and the executor specs: the landing of #86, `i211a`; `contracts.py`: `q1` to `q4`; `settings.py`: `g1`, `f9`, `i208b`; `run/guard.py`: `i303`; `improve/digest.py`: `m5`, `m6`; expected lane standard |
| `e2-engine-provided-delegation.md` | #428 | DRAFT; ENGINE; 3 open questions (a judged fan-out in the engine's general form; children that write; the calling tool's time limit); after `e1` | 5 (draft) | `run/nodes.py`: `q3`, `i287`, `i303`, `i295a`, `i295b`; `run/mapping.py`, `map-unit.spec.md`: `m2`; `executors/`: `e1` |
| `e3-discovery-readers.md` | #429 (related #316, #224) | DRAFT; PACKAGE; needs `e1` and `e2`; 2 open questions (order against `r1-discovery` and #224; the trial's design) | 4 (draft) | the package's `__init__.py`, `prompts/discovery.md`, `discovery.spec.md`, `outcome.json`: `q5`, `q6`, `q7`, `r1-discovery`, `h4`, `i287`, `i307b`, `m2` |
| `h2a-unmeetable-criterion.md` | #402 (slice (a) of the umbrella `h2-landing-as-a-unit.md`, #322) | STOPPED by the operator at its code gate and PARKED (2026-12-05; 32.92 USD; branch `tg/temperspec/h2a`, head `436494ec`); does not land as built; replaced by `h2a2` (D42) | 5 | `run/gate.py`: `g1`, `m7`, `r3-suite-reuse`, `a2`, `i287`; `run/judging.py`: `m7`, `i303`, `i204b`; the stop document and `status`: `o1b`, `o1c`, `o2`, `i295b`; `gate-and-human.spec.md`: `a1`, `a2`, `i211a`; `run/rerun.py`: `i206b`; the package's `checks.py` and the review's files: `h1`, `i287`, `i307b`, `i206b`, `r1-discovery`, `m2`; a request that adds an engine decision record (`p1`); expected lane standard; split into `h2a1` (engine) and `h2a2` (package) before launch if triage finds it too large |
| `h2a2-run-flags-task-adjusted-outside.md` | #402 (D42; follow-up of the stopped `h2a`; related #322, #359, #360, #450) | ready when Q39 is answered; ENGINE with a package part; slot 1, after `d3`, ahead of `h1` | 5 | `run/gate.py`: `i287a`, `m7`, `q2`, `q3`, `r3-suite-reuse`, `a2`; `run/judging.py`, `judge-and-verdict.spec.md`: `i287a`, `m7`, `q2`, `q4`, `i303`, `i204b`, #443; `run/nodes.py`: `g4a`, `g4b`, `g2`, `i287a`, `e2`, `i295a`, #442; the stop document and `status`: `g4a`, `i287a`, `m7`, `o1b`, `o1c`, `o2`, `i295b`; `run-outcome.spec.md`, `run/outcome_record.py`: `g4a`, `j1c`, `q1`, `q4`, `i280`; `gate-and-human.spec.md`: `a1`, `a2`, `i211a`; `run/rerun.py`: `i206b`; the package's `checks.py`, `outcome.json`, the review's files: `d3`, `h1`, `q5`, `q6`, `q8`, `i287b`, `i307b`, `i206b`, `r1-discovery`, `h4`, `h3`, #441; an engine decision record or `docs/adr/README.md`: `g2`, `p1`, `j1a` if it writes one; may run beside `m5`, `m6`, `j1b`; expected lane standard; split into an engine run and a package run before launch if triage finds it too large |
| `h1-tests-through-the-real-path.md` | #418 (related #206 item 4, #344) | ready (operator's order, 2026-12-04; confirmed by the owner, D37) | 5 | the package's `checks.py`: `i287`, `i307b`, `i134j`, `r1-discovery`, `r3-suite-reuse`, `i83b`, `i83c`, `i203b`, `m2`, `r2`, `r4`, `r5`, `r6`; `judges/code.md`, `code.spec.md`: `i291`, `r3-suite-reuse`; the review's brief and spec: `i206b`, `i307b`, `h2a`, `h2b`; may run beside an engine-only run; expected lane standard |
| `h4-discovery-proposes-capability.md` | #420 (related #392, #307) | ready | 5 | the package's `checks.py`, `prompts/discovery.md`, `discovery.spec.md`, `architectural-behaviours.spec.md`: `h1`, `h3`, `i287`, `i307b`, `i134j`, `r1-discovery`, `r3-suite-reuse`, `i83b`, `i83c`, `i203b`, `m2`, `r2`, `r4`, `r5`, `r6`; expected lane standard |
| `h3-second-python-version.md` | #419 | ready, small | 4 | the package's `checks.py`, `code.spec.md`: `h1`, `h4`, `i287`, `i291`, `i307b`, `i134j`, `r1-discovery`, `r3-suite-reuse`, `i83b`, `i83c`, `i203b`, `m2`, `r2`, `r4`, `r5`, `r6`; expected lane standard, quick if within the limits |
| `drafts/h2b-landing-review-unit.md` | #322, #124, #206 | DRAFT (4 open questions; needs `h2a2` and the answer to Q39) | 5 (draft) | `h1`, `h2a`, `i206b`, `i307b` |
| `drafts/h2c-merge-duties.md` | #322, #313, #315 | DRAFT (4 open questions) | 5 (draft) | `rel1`, a request that edits `CONTRIBUTING.md` section 4 or `.github/check-versions.py` |
| `m7-gap-flag-escalation.md` | #412 | ready (standalone, 2026-12-04; first in slot 2) | 5 | `run/judging.py`, `judge-and-verdict.spec.md`: `i303`, `i204b`; `run/gate.py`: `g1`, `r3-suite-reuse`, `a2`, `i287`; the stop document and `status`: `o1b`, `o1c`, `o2`, `i295b`; expected lane standard |
| `d2-loop-reporting-record.md` | #399 | ready (owner, D16: "do now"; D33: it replaces one record, the two on other subjects are left) | 5 | a request that adds an engine decision record or edits `docs/adr/README.md`; the seven loop specs it marks: `f1a`, `f2a`, `f2b`, `f5`, `f9`, `f10`, `m4`, `i301a`, `i210b`, `i255b`; the landing of `f1b`; may run beside `m3`, `i325`, `i307b`, `rel1`; expected lane standard |
| `i287a-answers-reach-sessions.md` | #287, engine part (related #412, #455) | ready; ENGINE; slot 2 after `g4a`, ahead of `g2` (operator, 2026-12-05); starts when `g4a` has landed; not beside `h2a2` | 5 | `run/gate.py`: `h2a`, `m7`, `q2`, `q3`, `r3-suite-reuse`, `a2`; `run/nodes.py`: `g4a`, `g4b`, `g2`, `e2`, `i303`, `i295a`, `i295b`, #442; `run/judging.py`: `q4`, `i204b`, #443; the stop document and `status`: `o1b`, `o1c`, `o2`; may run beside a package-only run; expected lane standard |
| `i287b-handoff-against-answers.md` | #287, package part | ready when `i287a` has landed; PACKAGE; slot 1 at the place of `i287` | 3 | the package's `checks.py`, `prompts/discovery.md`, `judges/discovery.md`, `discovery.spec.md`: `h2a` (unless its engine part is the one live), `d3`, `h1`, `q5`, `q6`, `q7`, `q8`, `h4`, `h3`, `e3`, `i307b`, `i134j`, `r1-discovery`, `r3-suite-reuse`, `i83b`, `i83c`, `i203b`, `r2`, `r4`, `r5`, `r6`, #441; expected lane quick if within the limits |
| `i287.md` | #287 | split 2026-12-05 into `i287a` and `i287b`, not launched (was: ready, owner, D17) | 5 | `run/nodes.py`, `run/gate.py`, `render/`: `m1`, `m4`, `i303`, `i295a`, `i295b`, `o1b`, `o1c`, `a2`; the package's `checks.py`, `discovery.spec.md`, `prompts/discovery.md`: `i325`, `i307b`, `i134j`, `r1-discovery`, `r3-suite-reuse`, `i83b`, `i83c`, `i203b`, `m2`, `r2`, `r4`, `r5`, `r6`; expected lane standard; split into `i287a` and `i287b` before launch if triage finds it too large |
| `i325.md` | #325 | ready (kept) | 4 | as below |
| `r1-discovery.md` | #316 | ready (owner, D18: unparked; rewritten to 5 criteria) | 5 | the package's `checks.py`, `specfmt.py`, `routing.py`, `outcome.json`, `prompts/triage.md`, `triage.spec.md`: `i287`, `i325`, `i307b`, `i134j`, `i83b`, `i83c`, `i203b`, `i134a`, `i134b`, `m2`, `r2`, `r4`, `r5`, `r6`, `r3-suite-reuse`; a request that adds a package decision record; expected lane standard |
| `g1-gates-share-the-machine.md` | #400 (related #189) | landed 2026-12-04 (merge `c96060df`); #400 open for #437 (owner, D19) | 5 | `run/gate.py` and the command runner: `r3-suite-reuse`, `a2`, `i287`, `i303`, `i211a`, `i255b`; `settings.py`: `f9`, `i208b`; the stop document and `status`: `o1b`, `o1c`, `o2`, `i295b`; expected lane standard |
| `i301b.md` | #301, slice 2 | ready once `i301a` has merged (owner, D20) | 5 | `improve/child.py`, `improve/filing.py`, `improve/reading.py`: `f1a`, `f1b`, `f2a`, `f2b`, `f5`, `f9`, `m4`, `m6`, `i301a`, `i255b`, `i228a`, `i210b`, `i196c`; `improve/loop_report.py`: `m5`; expected lane standard |
| `f9-no-issue-cap.md` | #398 (and #195) | ready; criterion 5 added (D22 (d): two overlapping filings of one cause, then #195 is closed) | 5 | as below |
| `p1-proposal-flow-changes.md` | #397, slice 1 | ready (owner, D30 to D32); slot 2, last; two runs (`p1a`, `p1b`); rule set `drafts/structure-change-rules.md` (accepted as a first version, D34) | 6 | `improve/proposals.py`: `m3`, `m6`, `i283`, `i282`, `i228a`; `d2` or a request that adds an engine decision record or edits `docs/adr/README.md`; expected lane standard |

## Two slots (owner, 2026-12-03, night; superseded by the section above where they differ)

- Slot 1: the queue as ordered below.
- Slot 2: first, open issues the loop filed itself that graded actionable, and what blocks the loop from fixing them (the `m*` requests); it falls back to the queue when none is ready.
- A fix of a machine-filed issue is followed by a recurrence check over the next runs (until `m5` lands: counted by the orchestrator from the cluster's records and stated on the issue).
- Code and outcome gates still run one at a time on this machine: slot 2's run is started so its suite does not overlap slot 1's.

Order of slot 2 (owner decisions of 2026-12-03, late: hand-over, D9 to D15): `m1-output-over-cap` (live) → `m3-proposal-judge-reads` → `m4-polish-or-avoidable-repeat` → `f9-no-issue-cap` → `f10-first-line-wording` → `m2-phase-row-back-to-plan` → `m5-cause-rate-per-version` → `m6-proposer-inputs`.

Order of slot 1: `f1a-safe-form-and-modes` → `f2a-publish-check` → `f5-review-mode` → `f4b-report-grades` → `f2b-gate-judge-and-criteria` → `rel1-releases-follow-tags` → `i325` → the rest as in the section below.

- `f1b-notice-and-listing` was stopped at its review by the operator on 2026-12-03 (38.52 USD; one criterion could not be met in the default mode) and is being landed with a review on a side branch; it is no longer live in slot 1.
- Until `f9` lands, every run is started with `--set run.loop_issue_cap=50` (the highest value the setting allows; owner: "do not set cap.").
- `p1-proposal-flow-changes.md` (#397, slice 1) is a DRAFT for the owner to read and is in no slot.

| Request | Issue | State | Criteria | Must not run beside |
|---|---|---|---|---|
| `m1-output-over-cap.md` | #391 (part of #382) | ready (drafted 2026-12-03) | 4 | `run/nodes.py`, `render/`: `i303`, `i295a`, `i295b`, `o1b`, `o1c`; the package's `__init__.py` and reading prompts: `r2`, `r4`, `r5`, `r6`, `i134j`, `i83b`, `i83c`, `m2`; may run beside `f1b`; expected lane quick if its sizes fit, else standard |
| `m3-proposal-judge-reads.md` | #394 | ready (drafted 2026-12-03) | 4 | `improve/proposals.py`: `i283`, `i282`, `i228a`, `m6`; `cli/improve.py`: `f1b`, `f5`, `f4b`, `i295b`, `i296`, `i256`, `m5` (beside `f1b` only if the print of criterion 3 is left to the landing); expected lane standard |
| `m4-polish-or-avoidable-repeat.md` | #396 | ready (owner decisions D9, D10 of 2026-12-03) | 5 | `improve/filing.py`, `improve/causes.py`, `improve/loop_summary.py`: `f1a`, `f2a`, `f5`, `f4b`, `f2b`, `f9`, `f10`, `i196c`, `i210b`, `i255b`, `i228a`; `run/nodes.py`: `m1`, `i303`, `i295a`, `i295b`, `o1b`, `o1c`; may run beside `f1b`; expected lane standard |
| `f9-no-issue-cap.md` | #398 | ready (owner decision D11) | 4 | `improve/filing.py`, `improve/child.py`, `improve/loop_summary.py`, `settings.py`: `f1a`, `f1b`, `f2a`, `f2b`, `f5`, `f4b`, `m4`, `f10`, `i208b`, `i210b`, `i196c`; expected lane standard |
| `f10-first-line-wording.md` | #371 | ready (owner decision D13) | 3 | `improve/loop_text.py`, `improve/bindings.py`, `loop-issue-text.spec.md`, `CONTRIBUTING.md` section 5 (`i307b`: check the section); expected lane quick if its sizes fit |
| `m2-phase-row-back-to-plan.md` | #392 (third group of #384; #203 item 3) | ready; open point for discovery: package only, or an engine change to MAP-B11 (then stop and ask the owner) | 5 | the package's `__init__.py`, `checks.py`, `judges/phase.md`, `phase-coding.spec.md`: `i325`, `i307b`, `i134j`, `r3-suite-reuse`, `i83b`, `i83c`, `i203b`, `r2`, `r4`, `r5`, `r6`, `m1`; expected lane standard |
| `m5-cause-rate-per-version.md` | #395, slice 1 | ready (slice 2, the "stopped" comment and the hand merge: DRAFT inside the file, three open questions) | 4 | `cli/improve.py`, `improve/loop_report.py`: `f1b`, `f5`, `f4b`, `i295b`, `i296`, `i256`, `m3`; expected lane standard |
| `m6-proposer-inputs.md` | #278 slice 2, #283 | DRAFT: a request of its own, or additions to `i283` and to the reading folder after `i301a` (recommended)? Not before `i301a` and `i283` merge | 4 | `i283`, `i282`, `i301a`, `i301b`, `i303`, `m3`; expected lane standard |

`m1` is live. `m3` (`cli/improve.py`) starts after the side-branch landing of `f1b`, or before it without the print of its criterion 3.

## State on 2026-12-03, evening (this section holds where the ones below differ)

- Stage 8 is merged: the owner merged #327 on 2026-12-03 (`main` `729263d1`; engine 0.10.0 and `temperspec-tgraph` 0.7.0 tagged). Loop filing is live for every temperspec run since the merge.
- Trunk `dbr0vskyi/trunk` at `0edacbc2`, pushed: `main` plus the stage 9 landings `d1` (#363), `fbody` (#210 slice 2) and `o3` (#321), plus `batch-queue/`. Engine 0.11.0, unreleased (`E0.11.0-1` to `E0.11.0-3`); `temperspec-tgraph` 0.7.0. Installed engine 0.11.0, digest `6ba5cde7a1c2`. Stage 9 pull request #385, draft.
- Live: `temperspec/f1b` (#367 part), started with `tempergraph run ... --detach`.
- GitHub Releases: the nine missing ones were created by hand on 2026-12-03 (all 20 tags have a release; "Latest" is `tempergraph--v0.10.0`); nothing creates them automatically until `rel1-releases-follow-tags` lands. PyPI holds engine 0.7.1 and 0.10.0.
- Owner decisions of 2026-12-03: hand-over, "Decided 2026-12-03" (D1 to D8). Open ones: hand-over, "Open owner decisions (2026-12-03, evening)".

Order: `f1b-notice-and-listing` (live) → `f1a-safe-form-and-modes` → `f2a-publish-check` → `f5-review-mode` → `f4b-report-grades` → `f2b-gate-judge-and-criteria` → `rel1-releases-follow-tags` → `i325` → `o1b-stop-document-2` → `o2-wait-for-agents` → `o4-operate-skill` → `o2b-wait-timeout` → `o1c-stop-document-3` → `s1-overview-index` → `a1-attention-document` → `a2-question-shape` → `a3-attention-page-file` → `a3b-attention-page-progress` → `i307b` → `r3-suite-reuse` → the rest as before: `i210b-report-fields` → `i208b-loop-switches` → `i303` → `i301a` → `i301b` (to draft) → `i283` → `i228a` → `i83b`, `i83c` → `r6-lane-setting`, `r4-code-mode`, `r2-quick-limits`, `r5-quick-escalation` → `i280` → `i277c-cost-signal` → `i295b` → `i296`, `i256`, `i211a`, `i203b`, `i282`, `i255b`, `i196c`; after the P1 queue, not drafted as requests: #355 (`d1` has merged), #356, #357, #358; after the measure of `i134` (10 runs): `i134j-judge-retry`; parked: `r1-discovery` (#316), `i134a`, `i134b`.

| Request | Issue | State | Criteria | Must not run beside |
|---|---|---|---|---|
| `f1b-notice-and-listing.md` | #367, slice 2 | stopped at its review by the operator on 2026-12-03 (38.52 USD); being landed with a review on a side branch | 4 | `cli/improve.py`, `improve/child.py`: `f5`, `f4b`, `f2b`, `i301b`, `i295b`, `i296`, `i256` |
| `rel1-releases-follow-tags.md` | #276, releases slice | ready, all 5 criteria (owner decision D14: the PyPI publish follows the engine tag, with one approval) | 5 | a request that edits `.github/`, `version-tags.spec.md` or the versions section of `CONTRIBUTING.md` (`i307b`: check the section); may run beside an engine-source or package run; expected lane standard |
| `i325.md` | #325 | ready (drafted 2026-12-03) | 4 | a request that edits the package's `checks.py`, `discovery.spec.md` or `judges/discovery.md`: `i307b`, `i134j`, `r3-suite-reuse`, `i83b`, `i83c`, `i203b`, `r2`, `r4`, `r5`, `r6`; may run beside an engine-only run |

Rules of the day:

- Runs are started with `tempergraph run ... --detach`; `launch.sh` is kept only for a resume until `resume --detach` has been used once, then deleted.
- Code and outcome gates run one run at a time on this machine.
- Nothing lands on the trunk while a stage pull request waits for the owner's merge: land on a side branch. Fetch `main` before each landing.
- After each landing: review and grade the loop issues the run filed (the first 10 live loop issues by the owner's bar: actionable / duplicate / vague / misleading / noise) and clean up what should not have been filed.
- Landed and no longer in the order: `d1`, `fbody`, `o3`, and before them `f8`, `f-lens-end-commit`, `f-rule`, `i196c-0`, `f4a`. Follow-ups filed on 2026-12-03: #386 (a package test calls `python` from PATH), #387 (`launch_failed` while the process lives; ticket copies after a kill), #388 (a refused `resume --carry` at a breakpoint deletes `breakpoint.json`); evidence on #287 (suggested first among the to-draft requests: it put a wrong value in `d1`'s record), #360, #325, #373, #189.

## State on 2026-12-03, morning

- Landed: `f4a`, `i196c-0`, `f-rule`. No run is live. `d1` is paused on two owner questions (deadline 2026-12-03T18:57Z, the defaults apply).
- Order now: `f8-no-mention-and-marker` ∥ `f-lens-end-commit` → `f-body-dropped-facts` → `f1a-safe-form-and-modes` → `f2a-publish-check` → `f5-review-mode`, then as below.
- The trunk's engine is 0.10.0, unreleased; `main` releases independently: fetch `main` before each landing.
- Evidence for #316: discovery cost 8.08 USD (`frule`) and 8.43 USD (`f4a`) of those runs; `i196c0` had no discovery and cost 3.62 USD in total.

## Top of the queue (2026-12-02, evening; `i134` and `f4a` live)

Everything in the sections below holds, except where this one says otherwise. State, rules, to-dos and operating commands: `batch-queue/HANDOVER.md`.

- Live: `temperspec/i134` (#134) and `temperspec/f4a` (#369 part 1), both started 2026-12-02 from trunk `34d49003`. `i300` and `i307a` have landed. Nothing lands while a run is live; before a landing, fetch `main` (another session merges to it) and merge it into the trunk only when no run is live.
- Two runs at most: one standard plus one small (quick-size) request. A standard run beside a standard run hit the suite time limit twice (`i300` ∥ `i307a`). `f4a` took the second slot instead of `o3-detach`, which follows in a later second slot.
- `main` at `fbbe7c70` holds the released engine 0.7.1 and 0.8.0 (the suite `--shard K/N` feature) and the public site under `site/`. The trunk's engine is 0.9.0, unreleased; installed engine 0.9.0 (digest `68392d2bc563`), temperspec `0.7.0+e37f985f6806`. Versions are assigned at merge; the next slot is after 0.9.0. Stage 8 pull request #327, draft: its Pages check fails until the owner dates engine 0.9.0 in `site/blog/releases.json`.
- Loop reporting (owner, 2026-12-02): on by default from any project and for every caller, with the modes on, review and off; "one of the most important features we have, we need to do it right" (hand-over, "Decided 2026-12-02", row "Loop reporting"). The requests run ahead of the remaining operator requests and the attention requests; `s1-overview-index` runs beside `d1`.

Order: live `i134` ∥ `f4a-dry-run-record` → `d1-interface-decisions-record` ∥ `s1-overview-index` → `i196c-0-token-never-binds` → `f1a-safe-form-and-modes` → `f8-no-mention-and-marker` → `f-rule-filing-rule` → `f-body-dropped-facts` → `f2a-publish-check` → `f5-review-mode` (second slot candidates, in this order where files allow: `f-lens-end-commit`, `o3-detach`, `i307b`) → first filing test on this repository (operator, on the owner's word) → `o1b-stop-document-2` → `o2-wait-for-agents` → `o4-operate-skill` → `o2b-wait-timeout` → `o1c-stop-document-3` → `f1b-notice-and-listing` → `f4b-report-grades` → `f2b-gate-judge-and-criteria` → `i210b-report-fields` → `i208b-loop-switches` → `a1-attention-document` → `a2-question-shape` → `a3-attention-page-file` → `a3b-attention-page-progress` → `r3-suite-reuse` → `i303` → `i301a` → `i301b` (to draft) → `i283` → `i228a` → `i83b`, `i83c` → `r6-lane-setting`, `r4-code-mode`, `r2-quick-limits`, `r5-quick-escalation` → `i280` → `i277c-cost-signal` → `i295b` → `i296`, `i256`, `i211a`, `i203b`, `i282`, `i255b`, `i196c` (rebased on `i196c-0`); after the P1 queue, not drafted as requests: #355 (after `d1` has merged), #356, #357, #358; after the measure of `i134` (10 runs): `i134j-judge-retry`; parked: `r1-discovery` (#316), `i134a`, `i134b` (behind `i134j`).

| Request | Issue | State | Criteria | Must not run beside |
|---|---|---|---|---|
| `f4a-dry-run-record.md` | #369, part 1 | live since 2026-12-02 (trunk `34d49003`) | 4 | any request that edits `improve/filing.py` or `improve/child.py`: the other loop reporting requests, `i196c`, `i210`, `i-filing-baserate`, `i-filing-cap`, `i301b`, `i255b`, `i228a` |
| `i196c-0-token-never-binds.md` | #196, quick slice of `i196c` | ready, after `f4a` merges; launched after `d1` ∥ `s1` | 3 | `improve/filing.py`, `improve/prebinding.py`: the other loop reporting requests, `i196c`, `i210`, `i-filing-baserate`, `i-filing-cap` |
| `f1a-safe-form-and-modes.md` | #367, slice 1 | ready, after `i196c-0` merges; after `s1` if it adds a spec | 5 | the other loop reporting requests; `cli/main.py`, `settings.py`: `o1b`, `o2`, `o2b`, `o3`, `o1c`, `i208b`, `i295b`, `i296`, `i277c-cost-signal`, `i256`; `contracts.py`: `i301a`; `i301b`; `d1` and any request that adds an engine decision record or spec |
| `f8-no-mention-and-marker.md` | #371 | ready, after `f1a` merges | 4 | `improve/filing.py`, `improve/issue_context.py`: the other loop reporting requests, `i196c`, `i210`, `i-filing-baserate`, `i-filing-cap` |
| `f-rule-filing-rule.md` | #372 | ready, after `f8` merges | 4 | `improve/filing.py`, `improve/causes.py`: the other loop reporting requests, `i196c`, `i210`, `i255b`, `i-filing-baserate`, `i-filing-cap` |
| `f-body-dropped-facts.md` | #210, slice 2 | ready, after `f-rule` merges | 5 | `improve/issue_context.py`, `improve/causes.py`, `improve/filing.py`: the other loop reporting requests, `i196c`, `i210`, `i255b`, `i-filing-baserate` |
| `f2a-publish-check.md` | #368, slice 1 | ready, after `f-body` and `s1` merge | 5 | the other loop reporting requests; `improve/loop_summary.py`: `i255b`, `i228a`; `security.spec.md` and a new spec: `i301a`, `a3`, `i283`, `i280`; `d1` |
| `f5-review-mode.md` | #370 | ready, after `f2a` merges | 5 | the other loop reporting requests; `cli/improve.py`: `i295b`, `i296`, `i256`; `i301b`; `i-filing-baserate`, `i-filing-cap` |
| `f-lens-end-commit.md` | #373 | ready | 4 | a request that edits `improve/pr_later.py`, `improve/artifact.py` or `run/finalize.py` (`i124b` if launched again); beside every loop reporting request by files |
| `f1b-notice-and-listing.md` | #367, slice 2 | draft until `f1a` and `f2a` merge | 4 | `cli/improve.py`, `improve/child.py`: `f5`, `f4b`, `f2b`, `i301b`, `i295b`, `i296`, `i256` |
| `f4b-report-grades.md` | #369, part 2 | draft until `f4a` merges and the owner answers the open decision on #369 | 5 | `cli/improve.py`: `f5`, `f1b`, `i295b`, `i296`, `i256` |
| `f2b-gate-judge-and-criteria.md` | #368, slice 2 | draft until `f2a` merges and the first filing test has run | 5 | `improve/child.py`, `improve/publish_gate.py`, `settings.py`: `f1b`, `f5`, `i301b`, `i255b`, `i228a`, `i208b` |
| `i210b-report-fields.md` | #210, slice 3 | draft until `f2a` merges | 5 | any request that edits `improve/filing.py`, `improve/issue_context.py` or `run/runner.py` |
| `i208b-loop-switches.md` | #208, addition | draft until `f1a` merges | 5 | `cli/main.py`, `settings.py`, `run/runner.py`: `o1b`, `o2`, `o2b`, `o3`, `o1c`, `a2`, `f5`, `f2b`, `i295b`, `i296`, `i277c-cost-signal`, `i256`; `improve/child.py`: `f1b`, `i301b`; `contracts.py`: `i301a` |

- The eight requests from `f4a` to `f5` all edit `improve/filing.py` or a file beside it (research path E): they run one after another, each launched from a trunk that holds the one before. None runs beside `i301b` (`improve/child.py`); `f1a` and `f2a` not beside `i301a` (`contracts.py`, `security.spec.md`, a new spec).
- Second slot beside them, a small request only, in this order where files allow: `f-lens-end-commit` (engine, no shared file), `o3-detach` (not beside `f1a`), `i307b` (package only, not beside `i134`). `d1` and `s1-overview-index` (documents only) may be live beside `i196c-0`; not beside `f1a` or `f2a`, which may add a decision record and a spec. An operator request may take the slot only where its files allow: `o1b` beside `f4a`, `i196c-0`, `f8`, `f-rule` or `f-body`; none beside `f1a` (`cli/main.py`).
- `s1-overview-index` moves up beside `d1` (it was before `a3`): `f1a` and `f2a` are now the first queued requests that may add an engine spec, and `self-improvement.spec.md` (30,705 of 30,720 bytes) and `loop-issues.spec.md` (29,199) have no room for their behaviours.
- `i196c-0` is criterion 3 of `i196c.md` taken ahead; `i196c.md` keeps its place and its file is not edited: at launch it is rebased and its criterion 3 reads as already met.
- First filing test on this repository: after `f5` merges, in review mode with a cause allow-list, issue cap 1, on the owner's word (live check #40). This repository's choice as an operator; the product default is `on`. Rule 10 holds until then; the held outbox files stay discarded. temperspec's declared `loop_dry_run=True` is removed only when 20 reports are graded and the bar reads met, or on the owner's word.
- The five later requests (`f1b`, `f4b`, `f2b`, `i210b`, `i208b`) are placed after the operator requests and before the attention requests as a default; the owner may move them. Before reporting is announced as on by default in a release: `f1a`, `f2a`, `f1b` and `f2b` merged.
- Expected lanes: quick for `f4a`, `i196c-0`, `f8`, `f-lens`, and `f-rule` if its sizes fit; standard for the rest.
- Owner decisions are open with a recommended default each (hand-over, "Open owner decisions"): the thread id, machine id and kernel string in a report (#367); ids and numbers only, with the failed ids (#368, #210); the bar's sample size (9 for the first test, 20 before temperspec's declared dry run is removed); the one-time notice at the first upstream report. Each request is built on the default.
- Drafts, research and the superseded first drafts: tools folder, `drafts/loop-filing/` and `drafts/loop-filing-superseded-2026-12-02/`.

## Top of the queue (2026-12-02, decision record for interfaces made for people added)

Everything in the sections below holds, except where this one says otherwise; it adds one request after `i134` ∥ `o3-detach`. Owner, 2026-12-02: a new decision record is needed for interfaces created for people only (hand-over, "Decided 2026-12-02", row "Attention page, 2b").

Order: landing `i300`, `i307a` → `i134` ∥ `o3-detach` → `d1-interface-decisions-record` → `o1b-stop-document-2` → `o2-wait-for-agents` → `o4-operate-skill` → `o2b-wait-timeout` → `o1c-stop-document-3` → `a1-attention-document` → `a2-question-shape` → `s1-overview-index` → `a3-attention-page-file` → `a3b-attention-page-progress` → `i307b` → `r3-suite-reuse` → `i303` → `i301a` → `i301b` (to draft) → `i283` → `i228a` → `i83b`, `i83c` → `r6-lane-setting`, `r4-code-mode`, `r2-quick-limits`, `r5-quick-escalation` → `i280` → `i277c-cost-signal` → `i295b` → `i296`, `i256`, `i211a`, `i203b`, `i282`, `i255b`, `i196c`; after the P1 queue, not drafted as requests: #355 (after `d1` has merged), #356, #357, #358; after the measure of `i134` (10 runs): `i134j-judge-retry`; parked: `r1-discovery` (#316), `i134a`, `i134b` (behind `i134j`).

| Request | Issue | State | Criteria | Must not run beside |
|---|---|---|---|---|
| `d1-interface-decisions-record.md` | #363 | ready (owner read the draft on 2026-12-02: the draft stands) | 5 | `i255b` (`caller-provenance.spec.md`); any request that adds an engine decision record or edits `docs/adr/README.md`; a request that edits `gate-and-human.spec.md` if the run cites the record there |

- What it adds: the record `a-decision-given-through-an-interface-made-for-people-is-a-persons` (full draft in the request, 10,237 bytes), one pointer line in `a-relayed-decision-counts-as-a-persons-only-with-host-turn-evidence` (its body byte-identical), the interface case in PRV-B14 and PRV-B16 marked not built with #355, one index row. Documents only.
- It does not edit `overview.spec.md` (OVR-B8 says "only from a person", which a page answer is), so it does not wait for `s1-overview-index` and may run beside it. If discovery finds OVR-B8's wording must change, the run stops and the request moves after `s1`.
- Expected lane: standard. The sizes fit the quick lane, but a quick run takes no added or changed decision record.
- A free second slot may take it beside `i134` or `o3-detach`; it may also run beside `o1b`, `o2`, `o4`, `o2b`, `o1c`, `a1`, `a2`, `a3`, `a3b`, `s1-overview-index`, `i307b`, `i303` and `r3-suite-reuse`.
- The merge puts the record on the base branch, and the decision rule counts it as accepted from then. The owner read the draft on 2026-12-02 and it stands. One point is open and is asked by the run only if the rule refuses: partial replacement of the host-turn-evidence record (see the request, under the conflict line).

## Top of the queue (2026-12-02, overview index request added)

Everything in the sections below holds, except where this one says otherwise; it adds one request before `a3-attention-page-file`, the first queued request that adds an engine spec. Decided 2026-12-02: the index of `plugins/tempergraph/docs/specs/overview.spec.md` is compressed, as the spec rule allows; no owner decision is open on it.

Order: landing `i300`, `i307a` → `i134` ∥ `o3-detach` → `o1b-stop-document-2` → `o2-wait-for-agents` → `o4-operate-skill` → `o2b-wait-timeout` → `o1c-stop-document-3` → `a1-attention-document` → `a2-question-shape` → `s1-overview-index` → `a3-attention-page-file` → `a3b-attention-page-progress` → `i307b` → `r3-suite-reuse` → `i303` → `i301a` → `i301b` (to draft) → `i283` → `i228a` → `i83b`, `i83c` → `r6-lane-setting`, `r4-code-mode`, `r2-quick-limits`, `r5-quick-escalation` → `i280` → `i277c-cost-signal` → `i295b` → `i296`, `i256`, `i211a`, `i203b`, `i282`, `i255b`, `i196c`; after the P1 queue, not drafted as requests: #355, #356, #357, #358; after the measure of `i134` (10 runs): `i134j-judge-retry`; parked: `r1-discovery` (#316), `i134a`, `i134b` (behind `i134j`).

| Request | Issue | State | Criteria | Must not run beside |
|---|---|---|---|---|
| `s1-overview-index.md` | #361 | ready | 5 | every request that adds an engine spec: `a3`, `i301a`, `i283`, `i280`, `i277c-cost-signal`, `i296`, `i211a`, `i282`; `r3-suite-reuse` if it takes a new engine spec |

- Measured on trunk `d65ac429`: the overview is 30,710 of 30,720 bytes; its 109 index lines take 15,585 bytes, 8,845 of them descriptions. Link and prefix only frees 8,845 bytes; descriptions held to 40 bytes free 4,735. The request asks for at least 4,400 bytes free and room for 40 more index lines.
- Expected lane: standard (109 changed spec lines against the quick limit of 60). Documents and one test; no source file.
- A free second slot may take it earlier, beside `i134`, `o3`, `o1b`, `o2`, `o4`, `o2b`, `o1c`, `a1`, `a2`, `i307b` or `i303`. `a3` waits for its merge; the notes below that say no compression request exists are replaced by this.
- Later candidates, no request yet (bytes of 30,720): `executor-claude-code.spec.md` 30,719, `check-contract-and-command-runs.spec.md` 30,717, `session-review.spec.md` 30,711, `self-improvement.spec.md` 30,705, `run-settings-and-overrides.spec.md` 30,600, `improvement-proposals.spec.md` 30,521.

## Top of the queue (2026-12-02, attention page requests added)

Everything in the section below holds; this section adds four requests between `o1c-stop-document-3` and `i307b` (owner, 2026-12-02; hand-over, "Decided 2026-12-02", rows "Attention page").

Order: landing `i300`, `i307a` → `i134` ∥ `o3-detach` → `o1b-stop-document-2` → `o2-wait-for-agents` → `o4-operate-skill` → `o2b-wait-timeout` → `o1c-stop-document-3` → `a1-attention-document` → `a2-question-shape` → `a3-attention-page-file` → `a3b-attention-page-progress` → `i307b` → `r3-suite-reuse` → `i303` → `i301a` → `i301b` (to draft) → `i283` → `i228a` → `i83b`, `i83c` → `r6-lane-setting`, `r4-code-mode`, `r2-quick-limits`, `r5-quick-escalation` → `i280` → `i277c-cost-signal` → `i295b` → `i296`, `i256`, `i211a`, `i203b`, `i282`, `i255b`, `i196c`; after the P1 queue, not drafted as requests: #355, #356, #357, #358; after the measure of `i134` (10 runs): `i134j-judge-retry`; parked: `r1-discovery` (#316), `i134a`, `i134b` (behind `i134j`).

| Request | Issue | State | Criteria | Must not run beside |
|---|---|---|---|---|
| `a1-attention-document.md` | #352 | ready, after `o1c` merges | 5 | `o1b`, `o1c`, `o2`, `o2b`, `o3`, `a2`, `a3`, `a3b`; `i295b`, `i296`, `i277c-cost-signal`, `i256`, `i228a`, `i282` |
| `a2-question-shape.md` | #353 | ready, after `a1` merges (shared files only) | 5 | `i300`, `i303`, `i211a`, `i255b`, `r3-suite-reuse` (`run/nodes.py`); `o1b`, `o1c`, `o2`, `a1`, `a3`, `a3b`; `i228a` |
| `a3-attention-page-file.md` | #354, part 1 | ready, after `a1`, `a2` and `s1-overview-index` merge | 5 | `o1b`, `o1c`, `o2`, `o2b`, `o3`, `a1`, `a2`, `a3b`; `i295b`, `i296`, `i277c-cost-signal`, `i256`, `i282`; any request that adds an engine spec |
| `a3b-attention-page-progress.md` | #354, part 2 | ready, after `a3` merges | 4 | `o1b`, `o1c`, `o2`, `o2b`, `o3`, `a1`, `a2`, `a3`; `i295b`, `i296`, `i277c-cost-signal`, `i256`, `i282` |

- `a3` was split before launch (rules 4 and 16): #354 has five dense criteria; the counts and the running line are `a3b`.
- `a3` adds the spec `attention-page`: it waits until `s1-overview-index.md` (#361, section above) has merged; until then `a3` and `a3b` wait and `i307b` and `r3-suite-reuse` go ahead of them.
- `a1`, `a3` and `a3b` may run beside `i307b`, `i134`, `i303` and `r3-suite-reuse`; `a2` beside `i307b` and `i134` only.

## Top of the queue (2026-12-02; owner decisions of the day, `i300` and `i307a` being landed) — superseded by the first section where they differ

State, rules, to-dos and operating commands: `batch-queue/HANDOVER.md`.

- No run is live. The landing of `i300` (#300) and `i307a` (#307) is in progress; nothing else lands or starts until both are on the trunk. Another agent wants to land #86 (`executor-antigravity.spec.md`, `executors/capabilities.py`, tests, fixtures): only when no run is live.
- Next: `i134` with `o3-detach` beside it.
- Owner, 2026-12-02: "follow with recommended" (hand-over, "Decided 2026-12-02"). New requests: `i307b.md` (#307 slice 2), `o2b-wait-timeout.md` (#320 slice 2). Made ready: `o1c-stop-document-3.md`; `i134j-judge-retry.md` is ready after the measure of `i134`.
- Rule 16: a scope question from a run is not answered with a slice; the request file is split before launch.

Order: landing `i300`, `i307a` → `i134` ∥ `o3-detach` → `o1b-stop-document-2` → `o2-wait-for-agents` → `o4-operate-skill` → `o2b-wait-timeout` → `o1c-stop-document-3` → `i307b` → `r3-suite-reuse` → `i303` → `i301a` → `i301b` (to draft) → `i283` → `i228a` → `i83b`, `i83c` → `r6-lane-setting`, `r4-code-mode`, `r2-quick-limits`, `r5-quick-escalation` → `i280` → `i277c-cost-signal` → `i295b` → `i296`, `i256`, `i211a`, `i203b`, `i282`, `i255b`, `i196c`; after the measure of `i134` (10 runs): `i134j-judge-retry`; parked: `r1-discovery` (#316), `i134a`, `i134b` (behind `i134j`).

| Request | Issue | State | Criteria | Must not run beside |
|---|---|---|---|---|
| `o2b-wait-timeout.md` | #320, slice 2 | ready, after `o2` and `o4` merge | 5 | `o1b`, `o2`, `o3`, `o1c`, `o4`; `i295b`, `i296`, `i277c-cost-signal`, `i256`, `i282` |
| `o1c-stop-document-3.md` | #319, slice 2 part 2 | ready, after `o1b` and `o2` merge | 5 | `i300`, `i303`, `i211a`, `i255b`, `r3-suite-reuse` (records in `run/nodes.py`, `run/runner.py`); `o1b`, `o2`, `o2b`, `o3`, `i295b`, `i296`, `i277c-cost-signal`, `i256`, `i228a`, `i282` |
| `i307b.md` | #307, slice 2 | ready, after `i307a` merges | 5 | `i134`, `i134j`, `r3-suite-reuse`, `i83b`, `i83c`, `i203b`, `r2`, `r4`, `r5`, `r6`, `i197b`, `i206b`; may run beside the engine-only requests |
| `i134j-judge-retry.md` | #134, slice 2 | ready after `i134` is measured over 10 runs | 5 | the list of `i134.md` |

- `o2b` and `o1c` are placed with the operator requests, before `r3-suite-reuse` (third round of 2026-12-01: the operator requests run before it); `o1c` does not run beside `r3-suite-reuse`.
- The rows of `o3`, `o1b`, `o2` and `o4` in the table of the section below still hold; the row of `o1c` there is replaced by the one above.

## Top of the queue (2026-12-02, early; `i189c` landed, `i300` and `i307a` live) — superseded by the section above where they differ

State, rules, to-dos and operating commands: `batch-queue/HANDOVER.md`.

- `main` at `c4b09fbb`: stage 7 pull request #323 merged by the owner (engine 0.7.0, temperspec-tgraph 0.6.0; tags and releases are the owner's, #276).
- Trunk `dbr0vskyi/trunk` at `dcedfdc4`, pushed = `main` + `o1` (#319 slice 1) + the fix of the flaky `tests/test_command_killed.py` (#326, `0d8e7e79`) + `i189c` (#189 slice 3, merge `97d08d04`, fix `718eb551`). Engine 0.8.0 and temperspec-tgraph 0.7.0, unreleased. Stage 8 pull request #327, draft; CI on `dcedfdc4` was pending: check the result first.
- Installed engine 0.8.0 (digest `afe4841a969a`), temperspec-tgraph 0.7.0; `tempergraph why` is installed.
- Live: `temperspec/i300` (#300, P0) and `temperspec/i307a` (#307), both started 2026-12-02 from trunk `dcedfdc4`. Nothing lands on the trunk while a run is live: hold the first to finish until the other stops, or land both together (hand-over rule 14; #291, #207).
- `i189c` finished at 20.84 USD with 3 pauses, all caused by the operator or the flaky file (evidence on #291). Loop proposal `c5cd99849caf` (#279): `o1` and `i189c` are runs 1 and 2 of 5 after the change.
- `why.sh` is not deleted yet: it goes when `o1b` lands. Use `tempergraph why` beside `why.sh` on each live pause.
- `overview.spec.md` of the engine is 10 bytes under its size budget: an owner decision is open (hand-over, "Open owner decisions") and is needed before the next new spec.

Order: live `i300` ∥ `i307a` → `i134` → `o3-detach` → `o1b-stop-document-2` → `o2-wait-for-agents` → `o4-operate-skill` → `r3-suite-reuse` → `i303` → `i301a` → `i301b` (to draft) → `i283` → `i228a` → `i83b`, `i83c` → `r6-lane-setting`, `r4-code-mode`, `r2-quick-limits`, `r5-quick-escalation` → `i280` → `i277c-cost-signal` → `i295b` → `i296`, `i256`, `i211a`, `i203b`, `i282`, `i255b`, `i196c`; parked: `r1-discovery` (#316), `i134j-judge-retry` (draft), `o1c-stop-document-3` (draft), `i134a`, `i134b`.

A free second slot may take the next request that shares no file with the live run: `o3-detach` may run beside `i300`; `i134` does not run beside `i307a`. Two runs at most.

| Request | Issue | State | Criteria | Removes | Must not run beside |
|---|---|---|---|---|---|
| `o1-stop-document.md` | #319, slice 1 | landed (`5a892519`) | 5 | nothing yet: the verb `why` lacks facts `why.sh` prints | |
| `o3-detach.md` | #321 | ready | 6 | `launch.sh` (its temp folder goes into the caller's environment; clearing old temp stays a hand step until #296) | `o1b`, `o2`; `i295b`, `i296`, `i256`, `i211a`, `i255b`, `i277c-cost-signal`, `i301a`, `i282` |
| `o1b-stop-document-2.md` | #319, slice 2 part 1 | ready | 5 | `why.sh`, and the second read at a stop | `o2`, `o3`; `i295b`, `i296`, `i277c-cost-signal`, `i256`, `i228a`, `i211a`; `i282` only if it edits `engine-cli.spec.md` |
| `o2-wait-for-agents.md` | #320, slice 1 | ready, after `o1b` merges | 5 | `waitany.sh` | `o1b`, `o3`; `i295b`, `i296`, `i277c-cost-signal`, `i256`, `i282` |
| `o4-operate-skill.md` | #324 | ready, after `o1b`, `o2`, `o3` merge | 5 | `after.sh` and the one-page loop of `OPERATING.md`, but for the facts no verb prints yet (reason words, check durations: `o1c`) | `o1b`, `o2`, `o3` (it needs their merges); `i295b`, `i282` |
| `o1c-stop-document-3.md` | #319, slice 2 part 2 | DRAFT: the CLI-B12 owner decision (read verbs writing for a lost runner) | 5 | the two facts `after.sh` is kept for | changes records in `run/nodes.py`, `run/runner.py`: `i300`, `i303`, `i211a`, `i255b`, `i189c`, `r3-suite-reuse`; and every request in the `o1b` cell |

- Where `o1b` sits: its files (`observe/stop_document.py`, `cli/main.py`, the stop document spec) keep it from running beside `o3` and `o2`; `o2` prints the document, so `o1b` merges before `o2` starts. It reads existing records only, so it may run beside `i134`, `i300`, `i303` and `r3-suite-reuse.md`.
- Saw against missed for 2026-12-01 to early 2026-12-02: 4 runs landed (`i304`, `i189b`, `o1`, `i189c`) and the gates passed all four; the landing reviews found 6 product defects and 3 test gaps, all behind tests on synthetic or bypassing paths; the loop recorded only process findings (36 for `i189c`). Evidence and the #277 candidate (a merge-time review lens: run the new behaviour on real state): hand-over, "Saw against missed".

## Top of the queue (2026-12-01, late; third round of owner decisions) — superseded by the section above where they differ

State, rules, to-dos and operating commands: `batch-queue/HANDOVER.md`. Live: `i189c` (#189) and `o1` (#319), both started 2026-12-01. `o1` took the second slot because `i189c` runs alone among the runs that edit `run/checks.py` or `run/nodes.py` (so not beside `i300`) and shares package files with `i307a`; `o1` shares no file with `i189c`. Landed and pushed on the trunk (tip `44778b8a`): `i304` (#304), `i189b` (#189 slice 2), the restored decision record `the-engine-names-no-workflow` (#306), loop proposal `c5cd99849caf` (#279; the measure runs over the next 5 runs, counted from `i189c` and `o1`). Engine 0.7.0, unreleased; stage 7 pull request #323, draft. Two runs at most: two standard runs that share no files.

Order: live `i189c`, `o1-stop-document` → `i300` ∥ `i307a` (when `i189c` lands; if `o1` still runs, `i300` first) → `i134` → `o3-detach` → `o2-wait-for-agents` → `o4-operate-skill` → `r3-suite-reuse` → `i303` → `i301a` → `i301b` (to draft) → `i283` → `i228a` → `i83b`, `i83c` → `r6-lane-setting`, `r4-code-mode`, `r2-quick-limits`, `r5-quick-escalation` → `i280` → `i277c-cost-signal` → `i295b` → `i296`, `i256`, `i211a`, `i203b`, `i282`, `i255b`, `i196c`; parked: `r1-discovery` (#316), `i134j-judge-retry` (draft), `i134a`, `i134b`.

Third round (owner, 2026-12-01): "Adjust the queue to get rid of the operator scripts sooner, but after critical work." The critical work stays first (`i189b`, landed since; `i189c`, the P0 security fix `i300` beside `i307a`, then `i134`). The four operator requests follow `i134` directly, ahead of `r3-suite-reuse`, in the order that removes the most script use first. Each script is deleted from the tools folder when its request lands.

| Request | Issue | State | Criteria | Removes | Must not run beside |
|---|---|---|---|---|---|
| `o1-stop-document.md` | #319, slice 1 | live | 5 | `why.sh`, and the reads of `status --detail` at a stop | `o2`, `o3`; `i295b`, `i296`, `i277c-cost-signal`, `i256`, `i228a`, `i211a`, `i282` |
| `o3-detach.md` | #321 | ready | 6 | `launch.sh` (its temp folder goes into the caller's environment; clearing old temp stays a hand step until #296) | `o1`, `o2`; `i295b`, `i296`, `i256`, `i211a`, `i255b`, `i277c-cost-signal`, `i301a`, `i282` |
| `o2-wait-for-agents.md` | #320, slice 1 | ready, after `o1` merges | 5 | `waitany.sh` | `o1`, `o3`; `i295b`, `i296`, `i277c-cost-signal`, `i256`, `i282` |
| `o4-operate-skill.md` | #324 | ready, after `o1` to `o3` merge | 5 | `after.sh` and the one-page loop of `OPERATING.md`, but for the facts no verb prints yet (reason words, check durations: `o1` slice 2) | `o1`, `o2`, `o3` (it needs their merges); `i295b`, `i282` |

- No two of the four run beside each other: `o1`, `o2` and `o3` share `cli/main.py` and `engine-cli.spec.md`, `o2` prints the document of `o1`, and `o4` is written against the three as merged.
- Each of the four may run beside `i134` (package only), `i300`, `i303`, `i189c-previews.md` and `r3-suite-reuse.md` (no shared file). So: `o1` beside `i134`; `o4` beside `r3-suite-reuse`; `o3` and `o2` each beside whichever of these is live.
- The order is the proposed one; the files' dependencies ask for no change (`o2` after `o1`; `o3` independent; `o4` last).
- Dropped from the four as already built in engine 0.6.1: `wait --any` and its end on a released run lock, the operate skill itself with its exit table and the `--reason` rule, `CLAUDE.md` "Operating runs", the `next` reads at a pause. Moved to later slices, not dropped: `o1` slice 2 (the exit output and `attention` print the stop document; an answered pause read back; preview ids; check durations; the lost-runner write against CLI-B12, an owner question) and `o2` slice 2 (a timeout's own exit code, a no-limit wait, ignoring threads already stopped; DRAFT on the owner question whether the exit-code contract may change, recommended yes with code 124).

- `i134.md` (#134, slice 1: a discovery attempt that fails only on form is mended in its own session) is drafted and ready; first after the security fix `i300`. Package only. Not beside `i307a`, `i189c-previews.md`, `r3-suite-reuse.md`, `i83b`, `i83c`, `i203b`, `r2`, `r4`, `r5`, `r6` (the package's `checks.py`, `outcome.json`; with `i307a` also `prompts/discovery.md`, `discovery.spec.md`); may run beside `i300` and the operator requests. Later slices, none launched before slice 1 is measured over 10 runs: `i134j-judge-retry.md` (slice 2, DRAFT: the session holds its documents against the judge's criteria, and a retry after the judge is narrow; it was `i-discovery-selfcheck.md`, whose first two criteria are slice 1), then `i134a.md` and `i134b.md` (the split into passes, parked, old request form).
- `i301b` (to draft, #301): the friction judge with read tools, after `i301a`.
- `r3-suite-reuse.md` is ready (its two open questions were taken by default).
- `r1-discovery.md` (#316) is parked until #134 is dealt with; then re-measure.
- `i295b`: not beside `r6-lane-setting.md` or `i277c-cost-signal.md`.
- Done and pushed (trunk tip `44778b8a`): `i304` and `i189b` merged, decision record `the-engine-names-no-workflow` restored, loop proposal `c5cd99849caf` merged, the stage 7 pull request opened as a draft (#323). Full suite on `50600999`: 4468 passed, 21 skipped, 1 failed (flaky, #326).
- #325: the discovery form check asks an accepted decision record in an older form for the ten sections when a run touches it; until fixed, an accepted record's body is restored at landing (hand-over rule 13).

To draft, high first: `i301b`; `o1` slice 2 (`o1b`) and, on the owner's answer, `o2` slice 2 (`o2b`); #312 with suite reuse; #287; #314; #302; #278 slice 2; an issue for `status` and `attention` writing and spending for a lost runner, against CLI-B12.

## Top of the queue (2026-11-30, after the stage 6 merge): the engine/workflow boundary

Owner's direction: the boundary between the engine and a workflow is stated as an engine spec that runs read, and a run asks the owner when a criterion contradicts it. These run before everything listed below.

1. `i295r` (#295): the `--delivery` argument and the `delivery` status row leave the engine. Running; alone.
2. `i306a` (#306): the boundary as an engine spec, proved by a scan for declared setting names. After `i295r` is merged (the scan fails until the named parts are gone); alone.
3. `i307a` (#307): a change that touches an architectural spec lists its behaviours, and a criterion that contradicts one is asked of the owner. After `i306a` is merged.
4. `i295b` (#295): a declared setting carries its own option; `status` shows declared settings. Not ready: rework it to the need and proposed-design form first (its criteria prescribe the design), then run it after `i306a`.

Request form from here on: acceptance criteria state the need and observable behaviour; a design goes in `## Proposed design (not binding)` with the records and specs checked; each request carries the line "If a criterion conflicts with an accepted decision record or spec, stop and ask the owner".

## State at the merge of the stage 6 pull request (2026-11-30)

Landed in this pull request (#298): `i288` (#288, load-proof time tests), `i259` (#259, regeneration on the run's own engine), `i124b` (#124 slice 2, prompts in the artifact review), `i295a` (#295 slice 1, delivery levels). No run is in flight.

Rules added in this stage:
1. One standard-lane run at a time, with at most a quick-lane run beside it, until #189 slice 2 lands. The engine suite takes 36–43 minutes when anything else runs on the machine, against the gates' 1800 s limit.
2. Launch runs with `--delivery push`. The `gh` wrapper is no longer needed to stop pull-request creation; keep it only as a guard against other writes.
3. An issue is assigned and `in progress` only while a run works on it. At landing use `~/tg-runs/release.sh <issue> <queued|free> …` (unassign, label, status comment).
4. A quick-lane request must give its Verify commands with their folder.
5. Do not resume a run with a different engine source on the Python path than the installed workflow package expects. After #259 the regeneration declares its own engine source.

Next, in order:
1. `i189b` (#189 slice 2: a killed command is recorded and re-run alone): FIRST and alone.
2. `i300` (#300, judges' read reach, P0 security).
3. `i304` (#304, quick lane).
4. `i303` (#303).
5. `i301a` (#301).
6. #302.
7. `i83b` (quick lane), `i83c`.
8. `i296`, `i256`.
9. `i203b`, `i211a`.
10. `i283`, `i282`.
11. `i228a`, `i280`, `i255b`.
12. `i196c`.

To draft:
- #278 slice 2 (sub-causes with shares, dated evidence).
- The plan-edits-per-phase check proposed by the first cause record (analysis `7a2a59595994`, candidate 3).
- #295 slice 2 (skippable units).
- #276 release slice.
- #101 next slice.
- #124 next slice (filing on a person's confirmation; sampling).
- #272 follow-up.

## Owner P0 family of 2026-11-30: how loop sessions and judges read

Owner's direction: these sessions are given the tools to read what they need, and no character cut decides what they see. #299 is done: pull request #305 is merged, and the trunk holds `main` since `ff452d9f`. Decision record `loop-sessions-read-a-scrubbed-reading-folder-with-confined-read-tools` (it replaces `the-reviewer-is-tool-less-and-reads-a-condensed-datamarked-view`); research note `how-loop-sessions-and-judges-get-their-material`.

What the record decides: the engine builds a reading folder of whole, scrubbed, marked copies of a run's material with an index, under the run's evidence. A loop session works in it with `Read`, `Grep` and `Glob` held to that folder and named roots, and nothing else. A money cap per session replaces fixed cuts. No launch ever sends a read rule without a path. An executor that cannot confine reads keeps today's pasted view.

| Issue | Wanted | Status | Waits on |
|---|---|---|---|
| #299 | Research note and decision record | Done, merged (#305) | nothing |
| #300 | No judge launch sends a pathless read rule (security) | Request ready: `i300.md` (9 criteria) | A free slot |
| #304 | Reviewer sees the whole prompt, the lens the whole request | Request ready: `i304.md` (3 criteria, quick lane) | The merge of `i124b` |
| #303 | Gate judge: cut parts written whole, the attempt's folder as a root | Request ready: `i303.md` (8 criteria) | `i300` merged |
| #301 | The reading folder and the confined launch | Slice 1 ready: `i301a.md` (11 criteria): the builder, and the cause analysis as first reader | `i300` and `i303` merged |
| #302 | Session reviewer reads from the reading folder | Scheduled, not drafted: listed under later slices of `i301a.md` | `i301a` and `i304` merged; the cost report of `i304` |
| #283 | The proposer's brief | `i283.md` redrafted (10 criteria): the grouped, pasted and cut notes moved to "Later slices: after #301" | A free slot; before `i282` |

Order: `i300` in the next free slot, ahead of everything queued (live defect, see below) → `i304` when `i124b` has merged → `i303` → `i301a` → #302, then the rows added to #124, #278 and #283. Three runs are live (`i259`, `i295a`, `i124b`), one over the rule of 2: start nothing until one ends.

Found while drafting: the stored prompt copy is clipped at 32,000 characters (`improve/record.py:30`, `:48`; 29 of 1,206 copies on this machine sit at the clip), so the "whole prompt" of `i304` is whole up to that size. `i301a` criterion 3 removes the clip.

Security triage of #300 (confirmed in the code):
- `executors/claude.py:240` and `:241-243`: both branches of `judge_argv` send the bare tool names as allow rules under `dontAsk`. Affected: the gate judge (`run/nodes.py:424`), the calibration judge (`improve/calibration.py:484`), the proposal judge (`improve/proposals.py:778`), the friction judge (`improve/child.py:499`, working folder = the state root). Not affected: the session reviewer and the artifact review (`--tools ""`), steps and the cause analysis (`Read(./**)` plus named roots).
- Reach: any file the user can read: other runs' unscrubbed `raw.jsonl`, the engine home, `~/.claude/.credentials.json`, `~/.config/gh/hosts.yml`, `~/.ssh`. Nothing limits it: `--bare` or `--setting-sources ""` drops the operator's own deny rules, the working folder is no limit, and the `gh` shim guards commands, not reads. The launch has no shell, write or network tool, so what is read leaves only through the model provider, `raw.jsonl` and the judgement text (which reaches gate records and pull request text).
- Use today, from 6,839 recorded gate judge tool calls on this machine: 5 outside the workspace (4 reads of `answers/ask_owner.json` in the state root, 1 search in another checkout). 49 friction judge sessions: 0 tool calls.
- Fix in `i300`: path rules as `step_argv` writes them; the friction judge gets no tools (owner's choice, flagged in the request; the other option makes the unscrubbed run folder a root). It breaks one thing: a gate judge can no longer open the owner's answer file (#287, #303); such a read is refused and recorded.
- Left open: a run in place whose state root is inside its workspace is still readable by a step and a judge (a later slice in `i300`).

Must not run beside (shared files):
- `i300`: not beside `i303` or `i301a` (`executors/claude.py`, `tests/fixtures/standin_cli.py`, `tests/test_claude_executor.py`, `tests/test_source_rules.py`, `independence-guard.spec.md`, `docs/plans/live-checks.plan.md`), `i189b`, `i211a`, `i197b`, `i206b` (`run/nodes.py`), `i196c`, `i255b` (`improve/child.py`). It shares one line of `improve/child.py` (`:499`) with the live `i124b`: merge `i300` first and bring the base into `i124b` at its next pause.
- `i304`: only after `i124b` merges (`improve/artifact.py`, `artifact-lens.spec.md`); not beside `i228a` or the #302 slice (`improve/review.py`, `session-review.spec.md`). May run beside `i300`, `i303`, `i301a` and `i283`.
- `i303`: not beside `i300` (above), `i301a` (`durability/carry.py`), `i189b`, `i211a`, `i197b`, `i206b` (`run/nodes.py`). No shared source file with the live runs.
- `i301a`: not beside `i300`, `i303` (above), `i283` (`improve/proposals.py`: `_member_runs` and `_observations_block`, which the analysis calls; `improve/analysis.py`) or `i282` (`contracts.py`). No shared source file with `i259`, `i295a`, `i124b` or `i304`.
- #302 (when drafted): not beside `i304`, `i228a` (`improve/review.py`), `i301a` (`improve/reading.py`).
- Every run of the family edits the engine's version files and adds a change note, as the live runs do: ids and versions are assigned at merge, and the base is brought into each in-flight run after a merge.

Other conflicts:
- `i124b` (live): let it finish, no amendment. Its pasted prompt parts and cut order are later replaced by the reading folder for executors that confine reads and stay as the fallback view. It keeps `REQUEST_CHARS`; `i304` removes it after the merge. It edits `local-observability-store.spec.md`, so `i303` and `i301a` state their folders in `judge-and-verdict.spec.md` and a new spec.
- `i283`: no longer edits `improve/review.py` (the category filter lives in `improve/proposals.py`). `i282` still follows it.
- `i296` edits `improve/calibration.py` and `improve/proposals.py` for temp folders only; no request of the family edits either (the calibration judge is a later slice of `i303`). `i280`, `i256`, `i83b`, `i83c`, `i203b`: no shared file with the family.
- Spec room: `executor-claude-code.spec.md` has 14 bytes left and `self-improvement.spec.md` 72, so the judge's reach is in `independence-guard.spec.md` (`i300`, criterion 7) and the confined launch in the new spec of `i301a`.

## State at the merge of the stage 5 pull request (2026-11-30)

Landed since pull request 290: `i276` (#276, CI creates version tags) and `i291` (#291 slice 1, what a run changed is measured from its own base). No run is in flight. The owner asked to stop after these two.

Added to the rules below:
- Clear test temp before runs: on 2026-11-29 the file system ran out of file entries (15.4 million in use) from pytest temp folders and engine base checkouts; the launcher now removes temp older than a day (#296).
- Tags and releases: after a merge to `main` the CI job `tags` creates the tags; releases are still made by hand from the change-note files (next slice of #276).

Next, changed from the list below: #295 (delivery levels and skippable units, request to draft) and #296 (out of file entries, request to draft) join the top group after #259 and #256; #291 slice 2 (the run merges the base in itself; generated spec list in the overview) waits on #207.

Requests drafted since (2026-11-30):
- #288 fixed time limits in tests: request ready, `i288.md` (the two tests that stopped runs; shaped for the quick lane).
- #295 (slice 1) delivery levels of the end step: request ready, `i295a.md`; skippable units are slice 2, not drafted.
- #296 out of file entries: request ready, `i296.md`; start it after the live run on #259 merges (shared engine files).
- First real quick-lane run: `i288`; record lane chosen, cost, wall time, operator answers against the standard-lane baseline (55 min, 9.58 USD, 1 answer)

Requests drafted on 2026-11-30 (files touched; what each must not run beside). Live runs: `i259` and `i295a`.
- `i83b.md` (#83, shaped for the quick lane): triage refuses a Verify command that cannot start. Package `checks.py`, `outcome.json`, `tests/test_quick_lane_triage.py`, `triage.spec.md`. After `i295a` (`outcome.json`); not beside `i83c`, `i203b`, `i197b`, `i206b`.
- `i83c.md` (#83): when the full suite is required, one file count, lists read at the base, lines over all files. Package `specfmt.py`, `checks.py`, `regeneration.py`, `outcome.json`, 4 documents, 3 specs. After `i83b`, `i259` (`regeneration.py`) and `i295a` (`outcome.json`); not beside `i256`, `i203b`, `i197b`, `i206b`. The operator adds the root `verification` list at merge.
- `i189b.md` (#189 slice 2): a killed command is recorded, pauses with its own reason, `retry` runs it alone. Engine `run/commands.py`, `run/checks.py`, `run/check_worker.py`, `run/nodes.py`, `run/gate.py`, `run/ladder.py`, `run/runner.py`, `observe/detail.py`, `settings.py`, a new spec. After `i259`; not beside `i296`, `i197b`, `i206b`, `i211a`, `i256`.
- `i124b.md` (#124 slice 2): the prompts of the writing steps in the artifact reviewer's view, a fourth category, three open points of slice 1. Engine `improve/artifact.py`, `improve/child.py`, `improve/pr_later.py`, `improve/review.py`, `artifact-lens.spec.md`. May run beside both live runs; not beside `i255b`, `i228a`, `i-filing-baserate`, `i196c`.
- `i283.md` (#283): the proposer's brief (criterion counts, the cluster's own notes counted, the cause record). Engine `improve/proposals.py`, a new spec. May run beside both live runs; before `i282`; not beside `i280`, `i301a`.
- `i282.md` (#282): a refused proposer run (exit 6, no leftovers, resubmit route, listing, earlier proposals in the prompt). Engine `improve/proposals.py`, `cli/improve.py`, `contracts.py`, CON-B13, the CLI spec, a new spec. After `i283`; not beside `i280`, `i101`'s next slice; beside `i295a` only while it leaves `cli/improve.py` and `engine-cli.spec.md` alone.
- `i196c.md` (#196): binding on the explicit line only, an unbind line, token matches listed as related, one failed comment read, a queued create checked again. Engine `improve/prebinding.py`, `improve/filing.py`, `improve/loop_summary.py`, `improve/child.py`, `cause-prebinding.spec.md`. May run beside both live runs; not beside `i124b`, `i255b`, `i228a`, `i-filing-cap`, `i-filing-baserate`.

## State at the merge of pull request 290 (2026-11-29)

Landed in pull request 290: `i271` (#271), `i272` (#272), `i285` (#285), `i281` (#281), `i101` (#101), `i124a` (#124), `i278a` (#278), `i83` (#83). No run is in flight.

Rules learned in this stage (apply them when starting runs):
- At most 2 runs at once on this machine until the suite fits the gate limit beside neighbours; 3 suites at once exceed the 1800 s gate limit.
- When a change to the suite, the gates or the versions lands, bring the base into each in-flight run's branch at its next pause; do not let a run fight the old base.
- No request may ask a step to run a command it is not allowed to run (`tempergraph author verify`, generator scripts, `bun test`, writes under `.claude/`).
- Change-note ids and versions are assigned at merge: next free id, no gap.
- Default is a temperspec run. A hand finish at merge only when a run's gates are blocked by causes outside its change; a hand fix only for a defect that blocks runs in flight.

Next, in order (request file exists unless marked):
1. #291 a change merged in from the base is not the run's own (request ready: `i291.md`; the run bringing the base in itself is a later slice that waits on #207's decision). Largest source of operator work: 5 runs in 3 days.
2. #295 (P1): a run ends at a chosen delivery level (pull request, push, commit, none); skippable units are declared by the workflow (request to draft).
3. #259, then #256: regeneration uses the run's own engine; a stale registry entry does not block registration (`i259.md`, `i256.md`). 4 runs paused on #259.
4. #203 slice 2 (`i203b.md`), then #211 slice 1 (`i211a.md`): plan rows a step cannot carry out; a one-time command grant. 6 pauses.
5. #288 fixed time limits in tests (request to draft); #189 slice 2: a killed command is recorded and re-run alone (request to draft).
6. Self-improvement track #277: #279 second proposer run and first `improve analyse` run on cluster `822e363ced9244c3` (one command each, no request); #124 slice 2 with the prompts of the steps in the reviewer's view (to draft; owner question open: before or after filing on confirmation); #228 slice 1 (`i228a.md`); #280 (`i280.md`); #255 follow-up (`i255b.md`); #283 proposer brief, #282 refused-run handling (to draft).
7. Filing readiness: #196 next slice (explicit bind line, judged comparison; to draft), #266, #267.
8. Versions: #101 next slice (previous version from the package's own release record; to draft), #276 CI creates the version tags (request ready: `i276.md`), #273 point: ids assigned at merge.
9. Follow-ups of #83 (quick lane): a run can exempt its own files by editing the bookkeeping list; the line limit reads the first 20 files only (to file and draft). First live quick-lane run on a small fix, with its cost against the standard lane (baseline: 55 min, 9.58 USD).
10. Then: `i197b.md`, `i206b.md`, `i204b.md`, #208 follow-up, #209, #210, discovery self-check, #253, #205 part 3, #172 slice 2, #285 leftovers, #287, #286.


## Order after the re-analysis of 2026-11-29 (trunk at `a10c502a`; owner's P0 track #277)

Live when this was written: `i101`, `i271`, `i272`. Each line: why, files touched, what it must not run beside.

First: `i281` (#281, P1) — it blocks every prompt-class proposal: 1 of 1 real proposals was refused by the literal check (an apostrophe read as a quotation mark, whole changed lines read). Touches `improve/lessons.py`, `improve/proposals.py` (`classify`, `literal_hits`, `record`), `cli/improve.py` (the printed hits), two specs. Not beside `i278a` (#278 slice 1 shares `improve/proposals.py`) or `i280`.

1. `i101` (#101, running) — versions and change notes in `upgrade --check`, `update --check`, `workflows list`. Touches `cli/main.py`, `package/registry.py`, `package/changelog.py`, `package/upgrade.py`, four specs. Not beside `i278a`.
2. `i278a` (#278 slice 1, P0) — nothing names a cause before the proposer; a person's verb writes a checked cause record. Touches `cli/improve.py` (its parser is built from `cli/main.py`), `engine-cli.spec.md`, `improve/proposals.py` (`clusters`), new `improve/analysis.py` and `cause-analysis.spec.md`. After `i101` (the CLI and its spec); not beside `i280`.
3. `i124a` (#124 slice 1, P0) — the loop reads what a run delivered; three checked categories, kept locally. Touches `improve/review.py`, `improve/child.py`, new `improve/artifact.py` and `artifact-lens.spec.md`. After `i271` (`improve/child.py`); not beside `i255b` or `i-filing-baserate`. It does not edit `improve/lenses.py`.
4. `i203b` (#203 slice 2) — 5 pauses on 2026-11-29 came from rows no session can build; the plan and expand gates refuse them first. Touches the package's `checks.py`, `specfmt.py`, `outcome.json`, two prompts, two briefs, `plan-rows.spec.md`. Not beside `i197b`, `i206b`, `i259`, `i256`.
5. `i211a` (#211 slice 1) — the in-run half of the same cases: a one-time grant of an exact command by a declared rule, or a pause that offers it. Touches `run/commands.py`, `run/tool_access.py`, `run/nodes.py`, `run/gate.py`, `run/runner.py`, `improve/causes.py`, new `one-time-command-grants.spec.md`. May run beside `i203b` (no shared file); not beside `i272`, `i197b`, `i204b`, `i206b`, `i228a`, `i255b`. One point to settle with the owner first (an agent decider may answer `grant`).
6. `i228a` (#228 slice 1, P0) — kept prompt observations listed by the section they name; the stamp keeps text measures; growth recorded, never filed. Touches `improve/causes.py`, `improve/loop_summary.py`, `improve/review.py`, `package/stamp.py`, `package/upgrade.py`, `audit/prompts.py`, `observe/detail.py`. After `i272` (`improve/causes.py`, `observe/detail.py`); not beside `i255b`, `i-filing-baserate`.
7. `i259` then `i256` — regeneration runs the run's own engine, then a stale registry entry stops blocking it; every run that changes engine and package together pays for both. Same package file (`regeneration.py`), `author/verify.py`, `regeneration-failures.spec.md`. Not beside each other, `i203b`, `i197b` or `i206b` (the package's `outcome.json`).
8. `i280` (#280) — the backlog ranks on four measures, so what the loop picks follows the owner's goals. Touches `improve/proposals.py` (`clusters`), `improve/params.py`, `cli/improve.py`, new `backlog-ranking.spec.md`. After `i278a` (same function and output); it does not wait for #99.
9. `i206b` (#206 slice 2) — a same-branch rerun reviews an empty change and passes. Touches `run/nodes.py`, `run/checks.py`, the package's `checks.py`, `outcome.json`. Not beside `i203b`, `i211a`, `i197b`.
10. `i197b` (#197 slice 2) — `retry` becomes a way out of an environmental pause. Touches `run/nodes.py`, `run/checks.py`, `run/check_worker.py`, the package's `checks.py`. After `i272`; not beside `i203b`, `i211a`, `i206b`, `i259`.
11. `i196b` (#196 next slice) — a first sighting binds to a person's open issue instead of opening a duplicate. Touches `improve/filing.py`, `improve/bindings.py`, `improve/codehost.py`, `improve/child.py`. Not beside `i124a`, `i271`, `i-filing-baserate`.
12. #189 slice 2 (`i189b`, not drafted) — a command ended at the gate's limit is recorded and retried alone. Touches `run/checks.py`, `run/nodes.py`, `run/gate.py`. Not beside `i211a`, `i197b`, `i206b`.
13. `i255b` (#255 follow-up) — the five answer causes file in stable mode; a retry that did work is not "passed unchanged"; an answer-only resume takes `--relayed`. Touches `improve/lenses.py`, `improve/causes.py`, `run/runner.py`, three specs. After `i272` and `i228a`; not beside `i124a`, `i211a`. It owns the change to the stable-mode lens in `improve/lenses.py`; the stable-mode triggers of the artifact lens (`i124c`) start after it.

No request file: #279 (run the proposer by hand on one top cluster and record what blocks it) is one command, `improve propose`, which is refused to an agent session; it needs the owner's permission for that one command, or the owner runs it.

Owner's answers still open in these drafts: #280's priority (its body suggests P1); in `i211a`, whether an agent decider may answer `grant`; in `i203b`, the launcher list.

## Critical: plugin and workflow versions (2026-11-28; #273, owner: critical)

No plugin version has moved since it was added (engine 0.2.0, 679 commits since; temperspec 0.1.0, 328), and Claude Code updates an installed plugin only when that string changes. Run these before the list below, in this order:

1. `i274` (#274) — the catch-up bump with change notes and the version policy: until it lands no installed copy can update. Needs the owner's numbers first (drafted: engine 0.3.0, temperspec 0.2.0, monitor 0.4.0, examples 0.1.1). Touches the five `plugins/*/.claude-plugin/plugin.json`, `engine/pyproject.toml`, `constants.py`, `data/release.json`, `data/changelog/`, every package's `stamp.json` and a new `changes/`, the literal `0.2.0` in 9 engine test files, `CONTRIBUTING.md`.
2. `i275` (#275) — the CI check that stops the next silent change (VER-B6, never built). Touches `.github/check-versions.py` (new), `.github/workflows/ci.yml`, `tests/test_repository_versions.py` (new), `version-metadata.spec.md`, `CONTRIBUTING.md`. Its own pull request passes only after `i274`.
3. `i101` (#101) — previous and current version of a workflow with the change notes between, in `upgrade --check`, `update --check` and `workflows list`. Touches `package/registry.py`, `package/changelog.py`, `package/upgrade.py`, `install/update.py`, `cli/main.py`, `author/scaffold.py`, one audit rule, four specs.

Not drafted: #276 (tags and release notes per plugin version) waits on the owner (may CI push tags).

Beside the live runs (`i189a`: `tests/test_workflow_packages.py`, `tests/test_suite_isolation.py`; `i270`: `improve/filing.py`, `improve/causes.py`): `i275` and `i101` share no file with either and may start now. `i274` starts after both live runs merge: it restamps every package (`stamp.json`, renumbered at each merge) and moves the engine version that their tests and stamps read. `i274` and `i275` share `CONTRIBUTING.md`; `i275` and `i101` share `version-metadata.spec.md`; `i274` and `i101` share the packages' `changes/` folders — so the three run one after another, or `i275` first if the owner's numbers are not in yet (its check then fails on the trunk's pull request until `i274` lands, which is the point).

Recommended order, one line of reasoning each:

1. `i189a` — first: the suite does not fit the gate beside live runs, and every later run pays for it (5 pauses, 2 hand verifications measured). Test folder only.
2. `i-pause-facts` — small, engine only; `i197b` reads its blockers, and every later pause is cheaper to answer.
3. `i259` — removes 2 pauses and a wasted trip from every run that changes the engine and a package together, which most of these are.
4. `i256` — after `i259` (same package file; reads the names it adds to a finding).
5. `i197b` — after `i-pause-facts`; makes `retry` a way out of an environmental pause.
6. `i206b` — fixes a regression (a same-branch rerun reviews an empty change and passes).
7. `i204b` — engine only; removes the judge-gap pause that the briefs still let through.
8. `i196b` — first of the three filing requests: it changes what a create is.
9. `i-filing-baserate` — second: fewer findings reach the filing step.
10. `i-filing-cap` — last before the filing hold is lifted: the bound on whatever still files.

May run in parallel (no shared file): `i189a` with any one other; `i196b` with any one of 2 to 7; `i-filing-cap` or `i-filing-baserate` with one of `i259`, `i256`, `i197b`, `i206b`.

Must not run in parallel (shared files):

| Requests | Files |
|---|---|
| `i196b`, `i-filing-cap`, `i-filing-baserate` | `improve/filing.py`, `improve/child.py`, `loop-issues.spec.md` |
| `i-pause-facts`, `i204b`, `i-filing-baserate` | `improve/causes.py`, `friction-causes.spec.md` |
| `i-pause-facts`, `i197b`, `i204b`, `i206b` | `run/nodes.py` |
| `i-pause-facts`, `i197b`, `i259` | `check-contract-and-command-runs.spec.md` (at its budget) |
| `i197b`, `i259`, `i206b` | `run/checks.py`, `run/check_worker.py` |
| `i259`, `i256` | `workflow/temperspec/regeneration.py`, `author/verify.py`, `regeneration-failures.spec.md` |
| `i197b`, `i206b` | `workflow/temperspec/checks.py` |
| `i206b`, `i256` | `blueprint-and-scaffold.spec.md` |
| `i197b`, `i206b`, `i259`, `i256` | the package's `outcome.json` and `stamp.json` (revision renumbered at the merge) |
| `i-pause-facts`, `i204b`, `i-filing-cap` | `observe/detail.py` |

Need an issue filed first (line 1 says "to be filed"): `i-pause-facts`, `i-filing-cap`, `i-filing-baserate`. The others name an open issue: #189, #196, #197, #204, #206, #256, #259.

To settle before a start: `i-pause-facts` needs the two thread ids of the empty `pause` blocks; `i-filing-cap` the default (drafted as 3); `i196b` the token rule (drafted: one candidate binds, a listing issue never does).

Later slices named in the drafts and not drafted: `i189b` (a command ended at the limit; edits `run/checks.py`, `run/nodes.py`, `run/gate.py`), `i204c`, `i197c`, `i197d`, `i206c`.
