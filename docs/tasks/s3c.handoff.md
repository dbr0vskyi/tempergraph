# Hand-off: s3c

## Problem

With outside results on, the engine compares the bytes of the files that a declared source's command names, but starts the program in the workspace, so whatever the program loads or reads from there (a file that shadows a library module, a helper or data file, a compiled cache, an entry of the interpreter's search path) is a step's to write. The two owner specs now say that a source starts in a base layout, a folder of the base commit's files outside the workspace made once per run, that it is handed nothing of the workspace but four variables and that layout, that a program outside the repository is the operator's own and is not compared, and that the record holds a closed word when a source ran in the layout (`isolation`) or could not be given one (`no base layout`).

## Gaps closed

- G1: `plugins/tempergraph/docs/specs/outside-source-origin.spec.md` (OSO-B8, OSO-AC8); `plugins/tempergraph/docs/specs/outside-command-results.spec.md` (OCR-B8 reworded from "in the workspace" to the base layout; OCR-B5 starts a source only for a call whose base layout OSO-B12 admits)
- G2: `plugins/tempergraph/docs/specs/outside-command-results.spec.md` (OCR-B8: the four variables, the one list of what a source is told of the run) and `plugins/tempergraph/docs/specs/outside-source-origin.spec.md` (OSO-B13, OSO-AC13: nothing else of the workspace, in the start folder or the environment)
- G3: `plugins/tempergraph/docs/specs/outside-source-origin.spec.md` (OSO-B9 where and once per run, OSO-B10 nothing written into the workspace or the repository, OSO-B11 removal; OSO-AC9, OSO-AC10, OSO-AC11)
- G4: `plugins/tempergraph/docs/specs/outside-source-origin.spec.md` (OSO-B12 the case and its word `no base layout`, OSO-B15 the field `isolation`; OSO-AC12, OSO-AC15) and `plugins/tempergraph/docs/specs/outside-command-results.spec.md` (OCR-B16 gains the word; OCR-AC11 names it)
- G5: `plugins/tempergraph/docs/specs/outside-source-origin.spec.md` (OSO-B14, OSO-AC14)
- G6: `plugins/tempergraph/docs/specs/outside-source-origin.spec.md` (OSO-B8, OSO-B10, OSO-B13) and `plugins/tempergraph/docs/specs/outside-command-results.spec.md` (OCR-B8). No behaviour is extracted on its own: the rules `ask` has today (start in the workspace's folder, hand over the engine's whole environment less credentials) are what the task changes, so OSO-B8 and OSO-B13 replace them; what `git.base_checkout` lays out is stated by OSO-B8 and OSO-B10; the launch rules that stay (no shell, standard input closed, environment less credentials, no turn) are CHK-B12's and OCR-B14's

## Uncertainties closed

- U1: Assumed: both a word and a field. OCR-B16 gives one word per call, and a started source can end in nine of its words (`plugins/tempergraph/engine/src/tempergraph/run/outside.py`, lines 31-42 and 162-187), so one more word cannot also say that it ran isolated: the field `isolation` with the closed word `base layout` says it (OSO-B15), and the one outcome in which no source starts for want of a layout is a word of OCR-B16 (OSO-B12). If wrong: OSO-B15 and OSO-AC15 change or go, and the run, its stored row and its entry gain or lose one field
- U2: Answered: the case is none of the three. `no base commit` is a run with no commit to lay out (OSO-B2; `plugins/tempergraph/engine/src/tempergraph/run/outside_origin.py`, lines 106-107), `source program changed` a named file that differs (OSO-B4; lines 119-134 of the same file) and `unavailable` a source that did not start or did not answer (OCR-B16; `outside.py`, lines 154, 163-167 and 186), while `ask` lays out no files (`outside.py`, lines 132-189). The new word is `no base layout` (OSO-B12, OCR-B16)
- U3: Assumed: OSO-B4 and OSO-AC4 stay as they are, as the stricter guard A4 of the triage note allows. With the base layout the program that starts is the base commit's whatever the workspace holds, so the guard no longer protects, and it only costs a call a source that could have answered. If wrong: OSO-B4 and OSO-AC4 are reworded or removed, `source program changed` leaves OCR-B16, and the assertions of `plugins/tempergraph/engine/tests/test_outside_origin.py` (lines 124-141, 193 and 196-207) change, each listed in the report with its reason
- U4: Assumed: the base layout lives in the state root's folder `outside`, under the run's workflow, task id and base commit id (OSO-B9), not in the run's own folder, which `store export` packs (LOS-B15); it is kept through a pause and removed when the run finishes, is stopped or fails (OSO-B11), the leftover of a killed process is used by the resumed run and removed with it, and a base commit that differs gets a folder of its own because the run's base commit is recorded once for the run (WTR-B24). If wrong: a run left paused, stopped or killed for good keeps a copy of the base commit's files in the state root until the operator removes the folder, or the folder name changes and OSO-B9 is reworded
- U5: Assumed: the start folder is the folder that the workspace's folder has in the repository, as `base_checkout` returns it (`plugins/tempergraph/engine/src/tempergraph/git.py`, lines 388-400), and the asked command's `cd` stays text in `TEMPERGRAPH_OUTSIDE_COMMAND`, as today (`outside.py`, lines 45-48, 150 and 159-161; `outside_origin.py`, line 98; `commands.py`, line 385); the environment is the engine's own less credentials (`commands.py`, lines 365-369) less every variable and path-list entry that names the workspace (OSO-B13), so `PATH`, `HOME` and the interpreter's other variables pass when they name no place in the workspace. If wrong: a source that needs a variable naming the workspace loses it, and its call ends `unavailable` and runs on the machine
- U6: Assumed: the base layout is not read-only and is not restored between sources, as the checkout of a check at the base is not (`plugins/tempergraph/engine/src/tempergraph/run/checks.py`, lines 643-663); what a source writes there stays for the run's later sources, no step writes there because it lies outside the workspace, and an answer still counts only when OCR-B10 ties it. If wrong: a source that keeps a file between calls can answer from a stale file, and the plan adds a restore before each start or makes the folder read-only

## Changed documents

- `plugins/tempergraph/docs/specs/outside-source-origin.spec.md`: edited (OSO-B8 to OSO-B15 and OSO-AC8 to OSO-AC15 added; the Purpose, the `Depends on` and `Does not own` rows follow)
- `plugins/tempergraph/docs/specs/outside-command-results.spec.md`: edited (OCR-B5, OCR-B8 and OCR-B16 reworded, OCR-AC11 extended; two rows of `Depends on` and `Does not own`)

## Decisions

- None of the triage note's rows is an owner decision (`Owner decisions: None`) and no owner answer was given, so no decision is `answered` and none is `default taken`
- OSO-B4 stays as a stricter guard (A4 of the triage note); no existing assertion of `tests/test_outside_*.py` is weakened by the specs
- A source that cannot be given a base layout is not used and its command runs on the machine, the same fallback as every other case of OCR-B13; the word is `no base layout`
- A program outside the repository still starts, in the base layout, with the same environment rule; its own file is not compared, a later word of its command that names a file of the base commit still is (OSO-B4)

## Architectural behaviours

- EWB-B2: met. Nothing written names a workflow, a unit or an identifier a package declares; the settings, words and fields are the engine's own
- EWB-B6: met. The base layout is a general mechanism of the engine, stated and tested with fixture repositories and fake sources, without any workflow

## Inferred behaviours

- OSO-B8, the clause that no file the base commit lacks names the workspace: read in `plugins/tempergraph/engine/src/tempergraph/git.py` (lines 388-400), where `git clone --shared` of the workspace's top folder records that folder as the clone's origin and its object store as an alternate, so the layout the task proposes would hand the workspace's path on; criterion 3 asks for nothing else of the workspace
- OSO-B8, the start folder being the workspace's folder inside the repository and the asked command's `cd` not moving it: read in `plugins/tempergraph/engine/src/tempergraph/git.py` (line 400) and `plugins/tempergraph/engine/src/tempergraph/run/outside.py` (lines 45-48, 150 and 159-161)
- OSO-B13, the rule for list variables such as `PATH` and `PYTHONPATH` and for a variable whose whole value is the workspace: criteria 1 and 3 name the interpreter's search path and "nothing else of the workspace"; the shape of the rule follows CRO-B10 in `plugins/tempergraph/docs/specs/command-run-overlay.spec.md`, which cleans the same entries for a run at the base but replaces them by the base checkout's, where a source drops them
- OSO-B11, the cases of a pause kept and of a killed process: read in `plugins/tempergraph/engine/src/tempergraph/run/runner.py` (lines 833-848, where a run is paused, finished or stopped) and WTR-B22; the task asks only when the files are removed
- OSO-B14, the second scenario (a later word of an admitted program's command that names a changed file of the base commit still ends `source program changed`): read in `plugins/tempergraph/engine/src/tempergraph/run/outside_origin.py` (lines 122-133, which test every word of the command)

## Open questions

- Should `store prune` also remove the base layout of a run that is not running (paused, killed or abandoned)? Options: a) no, the layout stays until its run finishes, is stopped or fails, or the operator removes its folder; b) yes, `store prune` removes the layouts of threads that are not running and the resume makes the layout again. Until answered: a

## Left to the plan

- U7: whether the seconds spent making the base layout count against the check's limit and the source's bound (OCR-B7). `ask` reads the bound before it starts anything (`plugins/tempergraph/engine/src/tempergraph/run/outside.py`, lines 140-142), so a slow layout would make the call overrun the seconds that OCR-B7 leaves it; the plan reads the bound after the layout, or takes the layout's seconds off it, and bounds the layout itself by the check's limit
- U8: the value sets are settled by the specs: the field `isolation` holds the one word `base layout` (OSO-B15) and `no base layout` is a word of OCR-B16 (OSO-B12); the plan wires them and chooses where the word `no base layout` stands in the tuple `WORDS` (`outside.py`, lines 31-32) so that `tests/test_outside_origin.py` line 193 (`WORDS[-3:]`) still holds
- Existing assertions the new field and word reach: the word sets that three tests copy (`tests/test_outside_answer.py` line 48, `tests/test_outside_fallback.py` line 22, `tests/test_outside_fields.py` line 16) and the field lists that `test_outside_fields.py` lines 33 and 54 compare; each assertion the plan changes is listed in the report with its reason
- `test_outside_neutral.py` (lines 17-18, 51 and 63-64) scans the change note and the guide's paragraph for `outside_sources` for words that name a host, a pipeline product or a workflow (`actions` among them): the text written for criterion 8 must pass it
- Criterion 8: the text that says what a source can rely on (the base commit's files and the four variables) and what it cannot (anything of the workspace) belongs in `plugins/tempergraph/docs/guides/running-workflows.guide.md` (line 103) and, as an extension of `E0.13.0-4` and no second note, in `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.13.0.json` (lines 57-81); no skill under `plugins/tempergraph/skills/` and no page under `site/docs/` names the feature, so the plan decides whether the settings' own descriptions (`settings.py`, lines 220-222) are the command reference
- The check context has no run-level handle: `base_dir` is a folder per check that the worker removes when it ends (`plugins/tempergraph/engine/src/tempergraph/run/check_worker.py`, lines 186-195), so the plan gives the context the state root's `outside` folder, carries it through `context_doc` and `_context_from` (lines 39-115) and builds it where the context is made (`plugins/tempergraph/engine/src/tempergraph/run/nodes.py`, lines 2135-2181)
- Making the layout is shared by workers that may run at once and may be ended at their limit: how a complete layout is told from a partial one (OSO-B9, third scenario) and how one of two simultaneous makers wins is the plan's
- `git.base_checkout` runs `git clone --shared` of the workspace's top folder (`git.py`, line 398), which by git's own behaviour records that folder as the clone's origin and the repository's object store as an alternate; the plan checks this on a scratch repository, and because OSO-B8 asks that no file the base commit lacks names the workspace, it removes the origin or lays the files out another way, and keeps the shared objects from being a route to the workspace's refs
- A value of the environment that embeds the workspace's path inside a longer text (for instance an option such as `--root=` followed by the path) names the workspace in the sense of OSO-B13; the plan chooses the match, with a path boundary so that a folder beside the workspace whose name begins with the same letters is kept
- Where a run ends: `plugins/tempergraph/engine/src/tempergraph/run/runner.py` (lines 833-848) decides paused, finished or stopped, and `release_workspace` runs at finish (line 841); the plan attaches the removal of OSO-B11 there and for a resumed run that finds a leftover. A run resumed after a stop or a failure makes a new layout, because OSO-B11 counts a stopped or failed run as ended
- `commit_asked` is set when the resolver refuses the source's command although no process started (`outside.py`, lines 152-154), while OCR-B17 says it is written when a source was started; OSO-B15 is written on the process, and the plan keeps `isolation` off that case. Noticed and not changed
- The state root's lists in LOS-B7 and LOS-B8 do not name the folder `outside`, and `store usage` and `store prune` do not count or remove it (LOS-B15, LOS-B16); the plan decides whether the layout needs a mention there or in the open question above. The index line for OSO in `plugins/tempergraph/docs/specs/README.md` (line 84) does not name the layout
- The mode of the `outside` folder (owner-only, as LOS-B7 gives the state root's folders), and what a repository too large to lay out in the seconds left does, are for the plan; a failed attempt may be retried by a later call or remembered for the run, and OSO-B12 gives each call that finds none `no base layout`

## Reach

- `plugins/tempergraph/engine/src/tempergraph/run/checks.py` (lines 310-357, 643-717): the sole caller of `outside.ask`, which reads the marks into the entry, and the checkout life cycle (`_checkout_root`, `cleanup`) that a per-run layout must not share with CHK-B21
- `plugins/tempergraph/engine/src/tempergraph/run/commands.py` (lines 299-325, 365-402): `clean_python_path` is the precedent of CRO-B10 for a `PYTHONPATH`; `command_env` and `run_command` build the environment and the start folder `ask` passes on
- `plugins/tempergraph/engine/src/tempergraph/store/logs.py` (lines 225-258): the plan of `store prune`, which knows no layout
- `plugins/tempergraph/engine/src/tempergraph/workspace.py` (line 653): `release_workspace`, called at finish; a lead as a search found it, not read in full
- `plugins/tempergraph/engine/src/tempergraph/run/recorded.py` (lines 69-70): tests `outside_result == "answered"` when it reads a run's seconds; a lead as a reading session read it, the new word and field change nothing there

## Reading list

- `plugins/tempergraph/docs/specs/outside-source-origin.spec.md` (OSO-B8 to OSO-B15, OSO-AC8 to OSO-AC15; OSO-B2, OSO-B4, OSO-B5 unchanged): the behaviours the plan implements and the guards that stay
- `plugins/tempergraph/docs/specs/outside-command-results.spec.md` (OCR-B5, OCR-B7, OCR-B8, OCR-B16, OCR-B17, OCR-AC4, OCR-AC11): the reworded behaviours, the bound and the closed words
- `plugins/tempergraph/engine/src/tempergraph/run/outside.py` (lines 31-48, 132-189): `ask`, the word list and the start of the source
- `plugins/tempergraph/engine/src/tempergraph/run/outside_origin.py` (lines 75-134): the resolver and the OSO-B4 check that stay
- `plugins/tempergraph/engine/src/tempergraph/git.py` (lines 388-400): `base_checkout`, the helper the layout is made with
- `plugins/tempergraph/engine/src/tempergraph/run/commands.py` (lines 273-325, 365-402): environment, start folder and the `PYTHONPATH` precedent
- `plugins/tempergraph/engine/src/tempergraph/run/checks.py` (lines 89-140, 298-395, 643-717): the context fields, the call site of `ask` and the checkout life cycle
- `plugins/tempergraph/engine/src/tempergraph/run/check_worker.py` (lines 39-115, 186-195): how the context reaches the worker and the worker's own temporary folder
- `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` (lines 2135-2181, 2195-2196): where the check context and the state root's run paths are built
- `plugins/tempergraph/engine/src/tempergraph/run/runner.py` (lines 822-848): where a run is paused, finished or stopped
- `plugins/tempergraph/engine/src/tempergraph/store/logs.py` (lines 225-258): `store prune`, for the open question
- `plugins/tempergraph/engine/tests/test_outside_calls.py` (lines 19-120): the fake source, the fixture repository and the check context the new test file reuses
- `plugins/tempergraph/engine/tests/test_outside_origin.py` (lines 124-141, 193, 196-207): assertions on `source program changed` and the word tuple that must stay
- `plugins/tempergraph/engine/tests/test_outside_fields.py` (lines 16-56): the word set and the field assertions of OCR-AC11
- `plugins/tempergraph/engine/tests/test_outside_neutral.py` (lines 17-64): the scan of the note and the guide for forbidden words
- `plugins/tempergraph/docs/guides/running-workflows.guide.md` (line 103): the paragraph on outside sources that criterion 8 extends
- `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.13.0.json` (lines 57-81): the note `E0.13.0-4` to extend
- `plugins/tempergraph/engine/src/tempergraph/settings.py` (lines 212-228): the settings `outside_results` and `outside_program_folders`
- `plugins/tempergraph/docs/specs/command-run-overlay.spec.md` (CRO-B9, CRO-B10): the precedent for cleaning an interpreter's search path
- `plugins/tempergraph/docs/specs/check-contract-and-command-runs.spec.md` (CHK-B12, CHK-B18, CHK-B21): how a command starts, and the check's base checkout that the layout is not
- `plugins/tempergraph/docs/specs/workspace-and-concurrency.spec.md` (WSP-B8, WSP-B5): the state root
- `plugins/tempergraph/docs/specs/local-observability-store.spec.md` (LOS-B7, LOS-B8, LOS-B15, LOS-B16): the state root's layout and what `store` verbs remove
- `plugins/tempergraph/docs/specs/worktree-mode.spec.md` (WTR-B22, WTR-B23, WTR-B24): the run's base commit and what is kept at a pause, a stop or a failure
- `plugins/tempergraph/docs/adr/a-command-result-from-an-outside-source-must-be-tied-to-the-tree.adr.md` (C2): the accepted record the tie rests on; nothing here changes it
