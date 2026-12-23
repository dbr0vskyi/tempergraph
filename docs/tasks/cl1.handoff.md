# Hand-off: cl1

## Problem

The loop can propose a change of a step's prompt text or lessons, but nothing measures it on the work that follows. The documents specify how it tries such a change on a share of the runs that follow, compares it with the rest, and keeps or reverts it by itself. The owner has not chosen what a kept change gives a following run or the default of the switch: the documents carry `offer` and `off` as working defaults and specify the other value of each. Nothing is built: this route ends after discovery.

## Gaps closed

- G1: `plugins/tempergraph/docs/specs/real-run-tryouts.spec.md` (TRY-B1 to TRY-B8): the word "tryout", its seven states, what may be tried and the refusal words
- G3: `plugins/tempergraph/docs/specs/real-run-tryouts.spec.md` (TRY-B12 to TRY-B18, TRY-B25, TRY-B28)
- G5: `plugins/tempergraph/docs/specs/real-run-tryouts.spec.md` (TRY-B19 to TRY-B24, TRY-B26, TRY-B27)
- G6: `plugins/tempergraph/docs/specs/thread-package-content.spec.md` (TPC-B1, TPC-B2, TPC-B4 name the exception) with TRY-B19 and TRY-B22
- G7: `plugins/tempergraph/docs/specs/tryout-ends.spec.md` (TRE-B1 to TRE-B10, TRE-B15, TRE-B30); the worked example is in the scenarios of TRE-B7, TRE-B8 and TRE-B15
- G8: `plugins/tempergraph/docs/specs/tryout-ends.spec.md` (TRE-B11 to TRE-B13, TRE-B22, TRE-B23) and TRY-B7 to TRY-B11, TRY-B16
- G10: `plugins/tempergraph/docs/specs/tryout-ends.spec.md` (TRE-B13, TRE-B14, TRE-B20, TRE-B24 to TRE-B28) and TRY-B26
- G12: `plugins/tempergraph/docs/specs/tryout-ends.spec.md` (TRE-B16, TRE-B18, TRE-B19, TRE-B21, TRE-B32, TRE-B33)

## Uncertainties closed

- U1: Assumed: a real run is a run on this state root that PRO-B12 (`plugins/tempergraph/docs/specs/promotion-check.spec.md`) counts; a child's run, a rerun and a dry run take no part, a rewind keeps the run's group, another state root is its own, and a pipeline's or a schedule's run is never drawn because nobody there can read the line or refuse (TRY-B13; caller kinds PRV-B11). If wrong: pipeline runs could be drawn and TRY-B12 and TRY-B13 change
- U3: Assumed: a change is kept in the state root that holds its proposal (PRP-B13); a tryout has seven states of its own and changes its proposal's state only when it offers a kept change (`opened`, TRE-B18), so PRP-B23 still skips a cluster with a live proposal; a kept tryout lapses when dropped, declined, in the source, not applying or regraded (TRE-B19, TRE-B20); the engine build (`engine_digest`, DUR-B11) is the only observable sign of a changed gate, so any new build restarts the counts. If wrong: restarts are too frequent or a kept tryout outlives its ground, and TRE-B11 and TRE-B19 change
- U4: Answered: the classifier compares only template text, tools and command prefixes, timeouts, model and executor, budgets, judge brief, model and views, check, criteria, outcome, declared step files and lessons (`plugins/tempergraph/engine/src/tempergraph/improve/proposals.py`, lines 366-461), so a script, a setting or an undeclared file could change beside a prompt unnoticed; TRY-B3 and TRY-B4 therefore take only a patch that alters nothing but template text and lessons entries
- U5: Answered: a run that uses a change reads other content, so its version id differs (VER-B15, `plugins/tempergraph/docs/specs/version-metadata.spec.md`, covers templates and lessons) and no count by version holds it (CRV-B2); PRP-B9 compares the first 10 final exits after a merge whatever their version, so no tryout draws while such a comparison is pending (TRY-B8, TRY-B16)
- U7: Assumed: margins, looks and counts are parameters (TRE-B5 to TRE-B9); evidence past a judged pass is a passing later check, an outcome criterion met by a check or a person, or a person's `agree` label (TRE-B10, over OUT-B18 and FBK-B9); a change that cannot be applied lets the run start without it (TRY-B24). If wrong: the values change by configuration and TRE-B10 gains a kind of evidence
- U11: the owner has not chosen. Working default: a following run gets the package without the change, which is only offered to the source (`tryout.kept_use` `offer`, TRE-B16, TRE-B18); the other value, `use`, is specified in TRY-B29 and TRE-B34
- U12: the owner has not chosen. Working default: trying is off until switched on (`tryout.default` `off`, TRY-B9); `where_proposing` is the other value of the same parameter

## Changed documents

- `plugins/tempergraph/docs/specs/real-run-tryouts.spec.md`: new
- `plugins/tempergraph/docs/specs/tryout-ends.spec.md`: new
- `plugins/tempergraph/docs/specs/thread-package-content.spec.md`: the Purpose, TPC-B1, TPC-B2 and TPC-B4 name the exception; one `Depends on` row
- `plugins/tempergraph/docs/specs/run-state-on-a-branch.spec.md`: CAR-B5 names the exception; one `Depends on` row
- `plugins/tempergraph/docs/specs/run-options.spec.md`: ROP-B2 lists `--no-tryout`
- `plugins/tempergraph/docs/specs/README.md`: two index rows
- `plugins/tempergraph/docs/adr/the-loop-tries-a-prompt-or-lessons-change-on-real-runs.adr.md`: new, status `proposed`
- `plugins/tempergraph/docs/adr/improvement-closes-through-measured-proposals.adr.md`: one pointer line
- `plugins/tempergraph/docs/adr/paired-trial-on-a-fixed-case-set.adr.md`: one pointer line
- `plugins/tempergraph/docs/adr/lessons-are-versioned-workflow-content.adr.md`: one pointer line
- `plugins/tempergraph/docs/adr/a-thread-keeps-the-package-content-it-started-on.adr.md`: one pointer line
- `plugins/tempergraph/docs/adr/a-run-carries-scrubbed-thread-state-on-its-own-branch.adr.md`: one pointer line, because CAR-B5 refuses to carry some threads
- `plugins/tempergraph/docs/adr/README.md`: one index row

## Decisions

- G6: answered a by an operating agent, not the owner, because it follows from the owner's decision that the loop may try a proposal on real runs; the new spec states the exception and TPC-B1 and TPC-B2 name it. TPC-B4 names it too, although the answer names only the first two, because a move would otherwise contradict TRY-B22
- U11: not chosen by the owner; `offer` is the working default and `use` is specified as the other value of `tryout.kept_use`
- U12: not chosen by the owner; `off` is the working default and `where_proposing` the other value of `tryout.default`
- The word is "tryout" and the groups are `with` and `without`; "trial", "candidate", "side" and "arm" already mean other things
- Two specs, `real-run-tryouts` and `tryout-ends`, because one does not fit the 30 KB limit
- Keeping a change in use on the machine is specified as the value `use` of `tryout.kept_use` (TRY-B29, TRE-B34); the decision record puts both values before the owner with what each gives up
- Each parameter's one sentence of why is in the decision record, as the engine's documents README says; the specs give names, defaults and `default_no_data`
- One tryout per workflow at a time; a grader, engine or package change restarts counts, and only a change that cannot run stops
- A tryout changes its proposal's state only by offering a kept change, which leaves it `opened` so that PRP-B26 reads its request
- A thread that uses a change is not carried to a branch (TRY-B23, CAR-B5), since the carried run folder holds the thread's content
- PRP-B23 belongs to a run in flight and is not edited: its "only on `shown_better`", like STT-B29, is about the loop's own step when a trial ends, and TRE-B18 is about the end of a tryout, whose runs are whole runs
- A trial that already bars a request is not overridden: a kept tryout then offers nothing until a new trial (TRE-B32 over TCO-B2 and STT-B25, neither of which changes)
- A run records one reason, the first of a fixed order (TRY-B28), and only a run that the order lets reach a refusal can refuse (TRY-B18), so a scheduled run never counts in the refused share
- A judge or model option given for one run leaves that run out of the counts and restarts nothing (TRE-B11)
- No line was added to `improvement-proposals.spec.md` or `self-improvement.spec.md`: neither has room under the 30 KB limit for a cross-reference with its `Depends on` row
- CAR-B5's and ROP-B2's sentences were already over 500 characters and each gains one clause
- The run key `loop_tryout`, its values and default are stated in TRY-B10. `run-settings-and-overrides.spec.md` has 1 byte free under the 30 KB limit, so it gains no row that points there

## Architectural behaviours

- EWB-B1: met. A tryout reads and changes only what a package declares, and the engine holds no prompt or lesson of its own
- EWB-B2: met. Neither spec names a workflow, unit or criterion of a package
- EWB-B6: met. A workflow created later is tried by declaring `improvement.tryout`, or by nothing under `where_proposing`, with no engine change

## Inferred behaviours

- TRY-B5: the refusals `declined` and `trial_against` follow from PRP-B26 and PRP-B19 (`regressed`, `plugins/tempergraph/docs/specs/improvement-proposals.spec.md`) and from TCO-B2 (`not_comparable`, `plugins/tempergraph/docs/specs/trial-comparability.spec.md`)
- TRY-B28: criterion 10 asks for one closed word a run; the order is chosen here over the neighbouring behaviours (TRY-B13, TRY-B16, TRY-B18, TRY-B23, TRY-B24, TRE-B23), so that a refusal is counted only where it changed what the run read
- TRE-B32: from TCO-B2 and STT-B25 (`plugins/tempergraph/docs/specs/step-level-trials.spec.md`); a new trial runs for such a proposal (`plugins/tempergraph/engine/src/tempergraph/improve/trials.py`, lines 330-332)
- TRY-B6: the refusal `no_measure` follows from CRV-B4 (`plugins/tempergraph/docs/specs/cause-rates-by-version.spec.md`), which counts only a cause at a unit
- TRY-B16: the draw stops while PRP-B9 waits, because its 10 exits after a merge would hold runs of the tryout
- TRY-B22: from TPC-B4 (`plugins/tempergraph/docs/specs/thread-package-content.spec.md`): a move replaces the held content, so the change that TRY-B15 keeps would be lost, unless the new content holds it
- TRY-B23: from CAR-B7 (`plugins/tempergraph/docs/specs/run-state-on-a-branch.spec.md`) and `plugins/tempergraph/engine/src/tempergraph/package/held.py` (lines 29-31): the held content sits in the carried run folder, so a carried `with` thread would publish the change's text
- TRY-B24: answers U7 (d) of the triage note, which no criterion names
- TRE-B19: the lapses `does_not_apply` and `ground_changed` answer U3 (c) of the triage note, which no criterion names
- TRE-B21: a reverted change is noted on an open draft pull request, as PRP-B8 keeps the request a person's to merge (`plugins/tempergraph/docs/specs/improvement-proposals.spec.md`, lines 147-151)

## Open questions

- May a tryout that ended `reverted` or `no_difference` close its proposal, so that the loop may propose another change for the cluster (PRP-B23)? Options: a) no, a person closes it; b) the tryout closes it. Until answered: no. Owner: owner

## Left to the plan

- Which records hold the extra cost of `with` runs for the day's spend (U10, TRE-B22), and what a `with` run adds before any `without` run is counted
- Internal names beyond the ones the specs fix: `--no-tryout`, `loop_tryout`, `improvement.tryout`, `improve tryout list|stop|drop|aa` and the reason words (U13)
- How two runs that start at once read the one live tryout, and how a tryout ending between read and start is handled (U14, TRY-B7)
- `store prune` may remove the logs of counted runs: the tryout record must keep each counted run's figures as numbers, so that a later comparison and the rank-sum test still have them
- Whether another worktree of one repository with a state root of its own tries the same proposal apart
- Which unit a `outcome_unmet:<criterion>` cluster counts as reached (TRY-B6, TRE-B1)
- `open_pr` takes only a `drafted` or `shown_better` proposal (`improve/proposals.py`, lines 1087-1121): TRE-B18 and `improve open` must offer a kept tryout's proposal from `not_shown`, `regressed` and an `aborted` whole-run trial too, and refuse one whose step trial bars it (TRE-B32)
- Whether the loop report's funnel marks equal-groups tryouts apart from the others (TRE-B28, TRE-B29)
- How the engine sees that registered content holds a change (TRY-B22, TRE-B12, TRE-B19)
- A live tryout whose workflow's switch turns off by a new declaration draws nothing (`refused_setting`) and stays `live` until `tryout.max_days`: whether it ends at once
- Criterion 11 asks who did each stop: `stop` and `drop` record the caller; a settings line records its file and the caller of the start or exit that found it (TRE-B13), which need not be who wrote the line, the engine knowing no author of an edit
- The literal rules of criterion 13 bind a tried change where it is recorded (PRP-B3, TRY-B2) and where it is loaded (`validate`, TRY-B6 and TRY-B24): no check of its own is needed
- `drop` on a kept tryout whose request is open leaves the request open: whether it says so there
- A telemetry sink at content `messages` sends prompt text that holds the change to a local receiver only (TEL-B3, TEL-B6): check that no other export path carries it
- Change note, not written here because this step writes no data file: add to `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.13.0.json` `{"id": "E0.13.0-15", "audience": "operator", "kind": "changed", "breaking": false, "surface": "document", "subject": "How the loop would try a proposed change of a step's prompt or lessons on real runs and end it by itself is specified: two specs, reworded thread-content, carrying and run-option rules and one proposed decision record, and none of it is built yet.", "detect": [], "migrate": {"action": "none", "reason": "documents only; no setting, declaration, verb or stored document changes"}, "proof": [], "line": "Specified, not yet built: the loop tries a proposed prompt or lessons change on a share of real runs and keeps or reverts it by itself.", "group": "Improvement loop", "note": "Two specs state what a tryout is, which runs use it, how a person is told and refuses, what is compared and how it ends; a decision record states that a kept change is only offered and that trying is off until switched on. They are a specification, not yet built."}`
- Build list, slice 1, useful alone (a change is tried on real runs, a harmful one reverts, the figures are listed): eligibility, switch, draw, content, telling, refusing, carry, records, guards, revert, `no_difference`, `list` and `stop` (TRY-B1 to TRY-B28, TRE-B1 to TRE-B6, TRE-B11 to TRE-B15, TRE-B24, TRE-B25, TRE-B27, TRE-B30, TRE-B31). Source: `proposals.py`, a new module beside `improve/child.py`, `package/held.py`, `run/rerun.py`, `run/runner.py`, `cli/main.py`, `cli/detach_start.py`, `cli/improve.py`, `settings.py`. Skill sentences: `plugins/tempergraph/skills/run/SKILL.md` and `operate/SKILL.md` relay the `tryout` line with `--no-tryout`; `troubleshoot/SKILL.md` reads `improve tryout list`. Tests: new ones for the two specs' criteria, extended `tests/test_held_content.py` (or the TPC tests), `tests/test_carry.py`, `tests/test_rerun.py`, `tests/test_settings.py`
- Build list, slice 2 (keep): looks, keep rule, confirmed passes, the offered pull request and `drop` (TRE-B7 to TRE-B10, TRE-B16, TRE-B18 to TRE-B21, TRE-B32, TRE-B33); source `improve/pr_later.py`, `improve/proposals.py`
- Build list, slice 3 (limits and reporting): daily limit, skipped steps, funnel and equal groups (TRE-B22, TRE-B23, TRE-B26, TRE-B28, TRE-B29); source `improve/child.py`, `improve/loop_report.py`, tests `tests/test_loop_report_*.py`
- Re-point when the three neighbouring runs land: TRY-B9's `where_proposing` and its second scenario (PRP-B23, PRP-B11's default), TRE-B18 (PRP-B23's "only on `shown_better`"), TRE-B22 and TRE-B23 (the daily limit of SIL-B20 holds in stable mode at this base), TRE-B10 (a pass right only by survival: not yet specified at this base), TRE-B4 and `tryout.guard_defect` (a defect recorded against the run: not yet specified at this base), and assumption A4 of the decision record

## Reach

- `plugins/tempergraph/engine/src/tempergraph/improve/proposals.py` (lines 79-100, 366-461, 534-600, 1087-1121): the autonomy level, the classifier, `apply_patch` and `open_pr`, which eligibility, the content of a `with` run and the offer read
- `plugins/tempergraph/engine/src/tempergraph/package/held.py` (lines 34-180): copies a thread's content at start and reads it at resume
- `plugins/tempergraph/engine/src/tempergraph/run/rerun.py` (lines 141-310): a rerun takes the registered content and no group
- `plugins/tempergraph/engine/src/tempergraph/run/runner.py` (lines 640-700): resolves the loop's settings at a final exit
- `plugins/tempergraph/engine/src/tempergraph/improve/child.py` (lines 147-181): the loop child resolves the level it runs at
- `plugins/tempergraph/engine/src/tempergraph/improve/release.py` (lines 30-63): counts the real exits of the comparison after a release
- `plugins/tempergraph/engine/src/tempergraph/improve/rates.py` (lines 61-63, 129): counts a run under its segment's content version
- `plugins/tempergraph/engine/src/tempergraph/improve/loop_report.py` (line 184): builds the report's funnel
- `plugins/tempergraph/engine/src/tempergraph/cli/main.py` (lines 792-905): `run --check`, the start and its report
- `plugins/tempergraph/engine/src/tempergraph/settings.py` (line 237): the run keys, `loop_autonomy` among them

## Reading list

- `plugins/tempergraph/docs/specs/real-run-tryouts.spec.md` (TRY-B1 to TRY-B28): taking, drawing, content and records
- `plugins/tempergraph/docs/specs/tryout-ends.spec.md` (TRE-B1 to TRE-B33): comparing, ending and offering
- `plugins/tempergraph/docs/specs/trial-comparability.spec.md` (TCO-B2, TCO-B3): the trial that bars a request and the new trial that lifts it
- `plugins/tempergraph/docs/specs/step-level-trials.spec.md` (STT-B25): the step trial that bars a request
- `plugins/tempergraph/docs/adr/the-loop-tries-a-prompt-or-lessons-change-on-real-runs.adr.md` (Decision rationale): the parameters' reasons and the owner's two choices
- `plugins/tempergraph/docs/specs/thread-package-content.spec.md` (TPC-B1, TPC-B2, TPC-B4): the exception the content of a `with` run makes
- `plugins/tempergraph/docs/specs/run-options.spec.md` (ROP-B2): the spelling `--no-tryout`
- `plugins/tempergraph/docs/specs/run-state-on-a-branch.spec.md` (CAR-B5): the carry refusal
- `plugins/tempergraph/engine/src/tempergraph/improve/proposals.py` (lines 366-461, 534-600, 1087-1121): classification, patch application and opening a request
- `plugins/tempergraph/engine/src/tempergraph/package/held.py` (lines 125-180): where the change is applied over a thread's content
- `plugins/tempergraph/engine/src/tempergraph/cli/main.py` (lines 792-905): where the line and the refusal option go
- `plugins/tempergraph/engine/src/tempergraph/settings.py` (line 237): where the run key `loop_tryout` is declared
