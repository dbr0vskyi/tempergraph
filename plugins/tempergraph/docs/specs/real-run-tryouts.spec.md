# Tryouts on real runs

## Purpose

A tryout is the use of one proposed change of a step's prompt text or lessons on a stated share of a workflow's real runs, beside the runs that do not use it, until it ends. A workflow then gets better by being run, with nobody starting, watching or ending a comparison. The engine decides with no model which proposals may be tried and which run uses the change, tells whoever starts a run, lets them refuse, and leaves the package's source as it was. This spec owns the word, its states, what may be tried, the switch, which runs take part, the content a run reads and what each run records; how a tryout is compared and ended is `tryout-ends.spec.md`. A tryout can fool itself: a prompt can learn to satisfy a weak judge, so fewer judge blocks alone never keep a change. Most tryouts end with no difference shown, which is a result and not a failure. Only a run whose starter can be told and can refuse is drawn into a tryout, so a pipeline's or a schedule's run never is; a kept change that stays in use (`tryout.kept_use` `use`, TRY-B29) is read by any run, and `offer`, the other value and the working default, leaves later runs as they are. The person who starts runs and the loop depend on it.

## Depends on

- `tryout-ends.spec.md`: the offer of a kept change, the comment on a reverted one and the daily limit (TRE-B18, TRE-B21, TRE-B23)
- `improvement-proposals.spec.md`: proposals, clusters, change classes, the literal refusal and the draft pull request (PRP-B3, PRP-B8, PRP-B9, PRP-B11, PRP-B12, PRP-B13, PRP-B14, PRP-B23, PRP-B26)
- `self-improvement.spec.md`: final exits (SIL-B9)
- `workflow-lessons.spec.md`: the budget of active lessons (LSN-B2)
- `thread-package-content.spec.md`: the content a thread holds and a move (TPC-B1, TPC-B2, TPC-B4)
- `version-metadata.spec.md`: the version id (VER-B15)
- `run-settings-and-overrides.spec.md`: settings layers (RST-B22)
- `run-options.spec.md`: named options (ROP-B2)
- `engine-cli.spec.md`: `run --check` (CLI-B1)
- `caller-provenance.spec.md`: caller kinds (PRV-B11)
- `promotion-check.spec.md`: real runs (PRO-B12)
- `run-state-on-a-branch.spec.md`: carrying a thread (CAR-B5)
- `durability-and-resume.spec.md`: the status row (DUR-B11)
- `run-events.spec.md`: `run_started` (EVT-B10)
- `security.spec.md`: the publish boundary (SEC-B9)

## Does not own

- What is counted, the ends, the kept change, the listing of tryouts and the loop report: `tryout-ends.spec.md`
- Proposals, their classes, the trials of a change on kept cases and the draft pull request: `improvement-proposals.spec.md`

## Behaviours

### TRY-B1 The states of a tryout

WHEN a tryout changes state THE engine SHALL move it only from `waiting` to `live` or `stopped`, from `live` to `kept`, `reverted`, `no_difference` or `stopped`, and from `kept` to `reverted` or `lapsed`, these seven words being every state a tryout has.

- GIVEN a tryout that is `reverted`, `no_difference`, `stopped` or `lapsed` WHEN a later run, verb or record arrives THEN its state does not change
- GIVEN a `kept` tryout WHEN a person drops it THEN it is `lapsed`

### TRY-B2 Each proposal is considered once

WHEN a final exit ([SIL-B9](self-improvement.spec.md)) of a workflow with trying on is recorded, outside a dry run, THE engine SHALL consider once each of its proposals not yet considered and not `refused`, `trialling`, `merged` or `closed`, and take it for a tryout or refuse it the tryout with one reason word, the first that applies of those TRY-B5, TRY-B4 and TRY-B6 list, in that order.

- GIVEN a proposal in state `trialling` WHEN a final exit is recorded THEN it is not considered, and it is at the first final exit after the trial ends
- GIVEN a proposal refused a tryout WHEN later final exits are recorded THEN none of them considers it
- GIVEN a proposal refused `literal` for a URL that its lesson adds ([PRP-B3](improvement-proposals.spec.md)) WHEN a final exit is recorded THEN it is not considered

### TRY-B3 Only prompt text and lessons are taken

WHEN a proposal is considered THE engine SHALL take it only when `proposer` or `loop` wrote it, its classes ([PRP-B14](improvement-proposals.spec.md)) are `prompt`, `lessons` or both, and its patch alters nothing in the package but steps' template text and lessons entries, deciding this with no model call.

- GIVEN a loop proposal that rewords one step's template WHEN it is considered THEN it is taken and no model session starts
- GIVEN a proposer's patch that adds one lesson WHEN it is considered THEN it is taken

### TRY-B4 What a proposal changes can refuse it

WHEN a considered proposal changes anything besides steps' template text and lessons entries THE engine SHALL refuse it the tryout with `grader_side` where a grader class is among its changes, else `other_change`, and leave it on the path it has without tryouts.

- GIVEN a proposal that only sharpens a judge's brief WHEN it is considered THEN the refusal is `grader_side`
- GIVEN a patch that rewords a template and also widens that step's tools, edits a script or edits a file the package does not declare WHEN it is considered THEN the refusal is `other_change`

### TRY-B5 Who wrote it and how it was received can refuse it

WHEN a considered proposal is a person's patch, has a pull request closed without a merge ([PRP-B26](improvement-proposals.spec.md)), or had a trial decide `regressed` or `not_comparable` THE engine SHALL refuse it the tryout with `person_patch`, `declined` or `trial_against`.

- GIVEN a loop proposal whose trial decided `not_shown` or `aborted` WHEN it is considered THEN it is taken
- GIVEN a loop proposal whose trial decided `regressed` WHEN it is considered THEN the refusal is `trial_against`
- GIVEN a person's patch that also edits a script WHEN it is considered THEN the refusal is `person_patch`

### TRY-B6 A change that cannot be loaded or counted is refused

WHEN a considered proposal's patch does not apply to the registered content, the changed content fails to load or `validate`, or its cluster ([PRP-B12](improvement-proposals.spec.md)) names no unit THE engine SHALL refuse it the tryout with `stale_base`, `invalid` or `no_measure`.

- GIVEN a proposed lesson that, with lessons registered since it was recorded, would be a thirteenth active entry of its step ([LSN-B2](workflow-lessons.spec.md)) WHEN it is considered THEN the refusal is `invalid`
- GIVEN a patch whose changed lines differ from the registered content WHEN it is considered THEN the refusal is `stale_base`

### TRY-B7 One tryout of a workflow is live at a time

WHEN more than one proposal of a workflow is taken THE engine SHALL keep at most one of their tryouts `live`, or `kept` and in use (TRY-B29), and the others `waiting`.

- GIVEN two taken proposals of one workflow WHEN runs start THEN one tryout is `live` and the other `waiting`
- GIVEN taken proposals of two workflows WHEN runs start THEN each workflow has its own `live` tryout

### TRY-B8 The longest waiting tryout goes live

WHEN a workflow has no `live` tryout, none `kept` and in use (TRY-B29) and no merged proposal of it still waits for its comparison after release ([PRP-B9](improvement-proposals.spec.md)) THE engine SHALL make `live` the `waiting` tryout of it that was taken first.

- GIVEN two waiting tryouts WHEN the live one ends THEN the one taken first is `live`
- GIVEN a merged proposal whose comparison is not yet made WHEN a proposal is taken THEN its tryout stays `waiting`
- GIVEN a `kept` tryout and a `waiting` one and no live one WHEN a final exit is recorded THEN at `offer` the waiting one is `live`, and at `use` it stays `waiting` until the kept one is `lapsed` or `reverted`

### TRY-B9 A workflow's switch is declared or defaulted

WHEN the engine decides whether a workflow tries THE engine SHALL read `on` or `off` from `improvement.tryout` in its `tempergraph.json` and, where it declares none, take the parameter `tryout.default`: `off`, its other value `where_proposing` being on where the loop may propose its own ([PRP-B23](improvement-proposals.spec.md)).

- GIVEN a package that declares nothing and `tryout.default` `off` WHEN a loop proposal is recorded THEN no tryout is taken and runs start as the package is
- GIVEN that package with `tryout.default` `where_proposing`, at autonomy `propose`, in either mode, WHEN a final exit is recorded THEN the proposal is considered
- GIVEN a package that declares `off` at autonomy `trial` WHEN a final exit is recorded THEN no tryout is taken

### TRY-B10 A machine can switch trying off and never on

WHEN a machine's settings or environment bear on a workflow's switch THE engine SHALL let them turn trying off and never on: the run key `loop_tryout` (`on` or `off`, default `on`, [RST-B22](run-settings-and-overrides.spec.md)) at `off`, an effective autonomy ([PRP-B11](improvement-proposals.spec.md)) of `record` or `TEMPERGRAPH_LOOP=off` turns it off.

- GIVEN a workflow that tries and `loop_tryout: off` in the user's override file WHEN a run starts THEN it takes no tried change
- GIVEN a workflow that declares `off` and `--set run.loop_tryout=on` WHEN a run starts THEN trying stays off
- GIVEN `TEMPERGRAPH_AUTONOMY=record` WHEN a final exit is recorded THEN no proposal is considered

### TRY-B11 The switch is shown beside the autonomy

WHEN `improve backlog` prints a workflow's autonomy level THE engine SHALL print beside it whether the workflow tries, what set that (the declaration, `tryout.default`, a setting or a variable) and the id of its `live` tryout.

- GIVEN a workflow that declares `on` and has a live tryout WHEN `improve backlog` runs THEN its row holds `on`, `declaration` and the tryout id

### TRY-B12 Which runs a live tryout draws

WHEN a run of a workflow with a `live` tryout and trying on starts on this machine after the tryout went `live`, from a `person`, `agent` or `orchestrator` caller ([PRV-B11](caller-provenance.spec.md)) and outside TRY-B13, TRY-B16, TRY-B18, TRY-B23, TRY-B24 and TRE-B23, THE engine SHALL draw it into the group `with`, which uses the change, or `without`, which does not.

- GIVEN a live tryout WHEN a person and then an agent each start a run THEN each run has a group
- GIVEN a run started before the tryout went `live` WHEN it is resumed after THEN it has no group

### TRY-B13 Runs that are never drawn

WHEN a run is a trial, eval, scenario or dry run ([PRO-B12](promotion-check.spec.md)), is a rerun or a child workflow's run, or has a caller of kind `pipeline`, `scheduler`, `engine` or `unknown`, THE engine SHALL draw it into no group and give it no change of a `live` tryout, a `kept` one in use being read by the runs TRY-B29 names.

- GIVEN a live tryout WHEN a scheduled tick starts a run THEN it uses no tried change and records `caller`
- GIVEN a live tryout WHEN `rerun` starts a thread THEN it records `rerun`

### TRY-B14 The group comes from the ids alone

WHEN a run is drawn THE engine SHALL give it `with` when the first 8 bytes, read as a big-endian number, of the SHA-256 of `<tryout id>/<thread id>` leave a remainder below 1000 × `tryout.share` (0.5) on division by 1000, and `without` otherwise.

- GIVEN a recorded tryout id and thread id WHEN a test computes the rule THEN it gets the group the run's record holds
- GIVEN one thread id WHEN two tryouts draw it THEN each draws it by its own hash, whatever the change or a step says

### TRY-B15 A run keeps its group

WHEN a run that has a group, `in_use` included, is resumed or rewound, in any process and whatever settings the resume changes, THE engine SHALL keep the run's group, and the change of a `with` or `in_use` run, until the run ends, whatever the tryout's state has become.

- GIVEN a paused `with` run whose tryout has since `reverted` WHEN it is resumed THEN it uses the change
- GIVEN a paused `without` run whose tryout has since `kept` WHEN it is resumed THEN it uses no change

### TRY-B16 No run is drawn while a merged change is measured

WHEN a run starts while a merged proposal of its workflow still waits for its comparison after release ([PRP-B9](improvement-proposals.spec.md)) THE engine SHALL draw it into no group of the live tryout and give it no change of a kept one in use, with the reason `release_comparison`.

- GIVEN a live tryout and a merged proposal whose comparison is not yet made WHEN a person starts a run THEN it uses no tried change and records `release_comparison`

### TRY-B17 The person starting a run is told

WHEN `run --check` ([CLI-B1](engine-cli.spec.md)), the start of `run` or `status` reports a run that would use or uses a tried change, a kept one in use included, THE engine SHALL say in one line that it does, naming the tryout, the proposal and the units it changes, and that `--no-tryout` starts a run without it.

- GIVEN a live tryout and a thread id that draws `with` WHEN `run --check` runs THEN its `warnings` hold one `tryout` line and nothing is created
- GIVEN that run started in the background with `--json` WHEN the start report is printed THEN it holds the same line
- GIVEN a thread id that draws `without` WHEN `run --check` runs THEN no such line is given

### TRY-B18 A run can refuse

WHEN a run that TRY-B25 records, and that no reason before `refused_option` in TRY-B28 keeps out, is started with `--no-tryout`, a spelling ([ROP-B2](run-options.spec.md)) of `--set run.loop_tryout=off`, or with trying off for it (TRY-B9, TRY-B10) THE engine SHALL give it no change and record `refused_option` for that option or its `--set` form, else `refused_setting`, with the group it would have had, counting it in neither group.

- GIVEN a thread id that draws `with` WHEN it starts with `--no-tryout` THEN it reads the package without the change and records `refused_option` and `with`, and is counted in neither group
- GIVEN the same thread id WHEN it starts with `--set run.loop_tryout=off` THEN it records `refused_option`
- GIVEN a live tryout WHEN a scheduled tick starts a run with `--no-tryout` THEN it records `caller` and no refusal

### TRY-B19 A change is read over the registered content

WHEN a thread starts in group `with` THE engine SHALL take as its content the content registered at that moment with that change applied over it, the one exception to [TPC-B1](thread-package-content.spec.md) and [TPC-B2](thread-package-content.spec.md), for template text and lessons entries only.

- GIVEN a `with` run and a `without` run started beside it WHEN each renders the changed step THEN the first prompt holds the new text and the second the registered text
- GIVEN a paused `with` run and a later registration without the change WHEN it resumes THEN it reads the content it started on

### TRY-B20 Trying leaves the source as it was

WHEN a proposal is taken, a run uses its change or its tryout ends THE engine SHALL write no file of the package's source, make no commit in a person's repository and change nothing another machine reads, save the draft pull request of a kept change ([TRE-B18](tryout-ends.spec.md)) and the comment on an open one for a reverted change ([TRE-B21](tryout-ends.spec.md)).

- GIVEN a tryout that ran and was `reverted` WHEN the package's files, the registry and the repository's history are read THEN each holds what it held when the proposal was taken
- GIVEN a live tryout WHEN the state root is read THEN the change is in the proposal's record ([PRP-B13](improvement-proposals.spec.md)) and in the content of `with` threads only, and at `use` of `in_use` threads too

### TRY-B21 A run that uses a change has its own version

WHEN a run that uses a change records its content version ([VER-B15](version-metadata.spec.md)) THE engine SHALL record the version id of the content it reads.

- GIVEN a `with` run and a `without` run of one registration WHEN their records are read THEN their `content_version` differ and the `without` run's is the registered one
- GIVEN a count by the current version, a promotion window among them, WHEN runs are counted THEN no run that used a change is in it

### TRY-B22 A move takes the change with it while it is tried

WHEN a thread that uses a change is resumed with `--use-registered` ([TPC-B4](thread-package-content.spec.md)) THE engine SHALL, where its tryout is `live`, or `kept` and in use, apply the change over the content it moves to, or move to that content alone where it holds the change, and exit 2 naming the tryout and writing nothing where that content does not hold the change and the change does not apply to it, or the result fails to load or `validate`; where the tryout has `reverted`, `no_difference`, `stopped` or `lapsed`, or is `kept` and not in use, it SHALL move the thread to the registered content alone.

- GIVEN a `with` thread and a registration that rewords another step WHEN it is moved THEN its content holds both that and the change
- GIVEN a registration that rewrote the changed lines WHEN it is moved THEN it exits 2 and the thread is as it was
- GIVEN a registration that holds the change WHEN it is moved THEN it resumes on the registered content
- GIVEN a `with` thread whose tryout has since `reverted` WHEN it is moved THEN it resumes on the registered content, which holds no change

### TRY-B23 A tried change is not carried

WHEN carrying is asked for ([CAR-B5](run-state-on-a-branch.spec.md)) THE engine SHALL keep a tried change, a kept one in use included, on this machine: `run … --carry` starts without it, recording `carried`, and `resume … --carry` or `carry push` of a thread that uses one exits 2, writing and pushing nothing.

- GIVEN a live tryout WHEN `run … --carry` starts a run THEN it has no group and records `carried`
- GIVEN a `with` thread WHEN `resume … --carry` or `carry push` runs THEN it exits 2 naming the tryout

### TRY-B24 A change that does not apply does not stop a run

WHEN a run would use a change that does not apply to the registered content, or whose result fails to load or `validate`, THE engine SHALL start the run without it, recording `does_not_apply`.

- GIVEN a registration that rewrote the lines of a live change WHEN a thread id that draws `with` starts THEN it reads the registered content and records `does_not_apply`

### TRY-B25 Each run records its group or why it has none

WHEN a run of a workflow with a `live` tryout, or a `kept` one in use, starts, and is no trial, eval, scenario, dry run or child's run, THE engine SHALL write `tryout` in its `run_started` record ([EVT-B10](run-events.spec.md)) and status row ([DUR-B11](durability-and-resume.spec.md)): the tryout id, its group (`with`, `without` or `in_use`) or the one it would have had, and why it has none.

- GIVEN a drawn run WHEN `status --json` runs THEN its row holds `tryout` with the id, the group and a null reason
- GIVEN a run that was not drawn WHEN its record is read THEN its reason is one of `refused_option`, `refused_setting`, `caller`, `rerun`, `daily_cap`, `does_not_apply`, `carried` or `release_comparison`

### TRY-B28 One reason says why a run has no group

WHEN more than one reason keeps a run out of both groups THE engine SHALL record the first that applies of `rerun`, `caller`, `release_comparison`, `daily_cap`, `carried`, `refused_option`, `refused_setting` and `does_not_apply`.

- GIVEN a scheduled rerun WHEN it starts THEN it records `rerun`
- GIVEN a merged proposal whose comparison is pending and the day's spend at the limit WHEN a person starts a run THEN it records `release_comparison`
- GIVEN a live tryout WHEN `run … --carry --no-tryout` starts a run THEN it records `carried`

### TRY-B26 Every decision is a record with closed words

WHEN a proposal is taken or refused, a tryout changes state or a run is drawn or left out THE engine SHALL append it to `improve/tryouts.jsonl` under the state root and keep the tryout's record in `improve/tryouts/<id>.json`, holding ids, closed words, counts, figures, times and digests only, never text of a change or a request.

- GIVEN a refused proposal WHEN the log is read THEN one `tryout_refused` line holds the proposal id and the reason
- GIVEN a taken proposal WHEN its tryout record is read THEN it holds the proposal id, the digest of its patch, the units, the state and the times
- GIVEN a fixture tryout WHEN its log lines are read THEN each kind is `tryout_taken`, `tryout_refused`, `tryout_live`, `tryout_run`, `tryout_compared`, `tryout_restarted`, `tryout_ended` or `tryout_skipped`

### TRY-B27 A tried change's text stays on the machine

WHEN a change is tried THE engine SHALL send its text to no other machine, save as a prompt of the sessions that use it and in the draft pull request of [PRP-B8](improvement-proposals.spec.md) under [SEC-B9](security.spec.md).

- GIVEN a proposal never opened WHEN its tryout ends `reverted` THEN its branch is not pushed and no pull request names it

### TRY-B29 A kept change can stay in use

WHEN a tryout is `kept` and the parameter `tryout.kept_use` (`offer`, the working default; `use`; read as TRE-B30 says) is `use` THE engine SHALL draw every run of its workflow that starts on this machine into the group `in_use`, which reads the content of TRY-B19 with the change, whatever its caller and a rerun included, outside a trial, eval, scenario, dry run and child workflow's run and the reasons `release_comparison`, `daily_cap`, `carried`, `refused_option`, `refused_setting` and `does_not_apply` of TRY-B28, until the tryout is `reverted` or `lapsed` ([TRE-B34](tryout-ends.spec.md)), writing no file of the source (TRY-B20) and holding every other tryout of the workflow `waiting` (TRY-B7).

- GIVEN a `kept` tryout at `use` WHEN a person, a scheduled tick and a rerun each start a run THEN each reads the change and records `in_use`
- GIVEN that tryout WHEN a run starts with `--no-tryout` THEN it reads the registered content and records `refused_option` and `in_use`
- GIVEN that tryout WHEN a merged package holds the change, a person drops it or a guard reverts it THEN the next run reads the registered content and a run in flight keeps the change
- GIVEN that tryout WHEN another engine build runs THEN it stays `kept` and in use
- GIVEN a `kept` tryout at `offer` WHEN a run starts THEN it has no group and reads the registered content

## Acceptance criteria

- TRY-AC1 (TRY-B1): Over fixture tryouts driven through every end, no state change outside those TRY-B1 lists is recorded, and a verb on an ended tryout changes no state
- TRY-AC2 (TRY-B2): Final exits of a fixture workflow take or refuse each eligible proposal once, with a reason word, and leave a `trialling`, `refused`, `merged` or `closed` one unconsidered
- TRY-AC3 (TRY-B3): A loop proposal that rewords one step's template and a proposer's that adds a lesson are taken, and no model session starts while they are considered
- TRY-AC4 (TRY-B4): Proposals that change only a criterion, check, brief, judge model or outcome file are refused `grader_side`, and patches adding a tools, limits, model, flow, standard file, script or undeclared file change to a template change are refused `other_change`
- TRY-AC5 (TRY-B5, TRY-B2): A person's patch, a proposal whose pull request closed unmerged and one whose trial decided `regressed` are refused `person_patch`, `declined` and `trial_against`, and a person's patch that also edits a script is refused `person_patch`
- TRY-AC6 (TRY-B6): A change that does not apply, one that fails `validate` and one whose cluster names no unit are refused `stale_base`, `invalid` and `no_measure`
- TRY-AC7 (TRY-B7, TRY-B8): With three taken proposals of one workflow one is `live`, its end makes the longest waiting one `live`, and a merged proposal whose comparison is pending keeps the rest `waiting`
- TRY-AC8 (TRY-B9): A package with no declaration runs unchanged under `tryout.default` `off` and has its proposals considered under `where_proposing` at autonomy `propose`, and one declaring `off` has none considered under either
- TRY-AC9 (TRY-B10): `loop_tryout: off` in an override file, autonomy `record` and `TEMPERGRAPH_LOOP=off` each keep a workflow declaring `on` from being tried, and `--set run.loop_tryout=on` does not turn on one declaring `off`
- TRY-AC10 (TRY-B11): `improve backlog` of a fixture workflow with a live tryout shows the switch, what set it and the tryout id beside the autonomy level
- TRY-AC11 (TRY-B12, TRY-B13): Runs of `person`, `agent` and `orchestrator` callers have a group, and runs of `pipeline`, `scheduler`, `engine` and `unknown` callers, trials, evals, scenarios, dry runs, reruns and child runs have none and use no tried change
- TRY-AC12 (TRY-B14): For 100 fixture thread ids each recorded group equals the one computed from the two ids by TRY-B14, and at `tryout.share` 0 none is `with` and at 1 all are
- TRY-AC13 (TRY-B15): Paused `with` and `without` runs keep group and content through a resume, a rewind and `--set run.loop_tryout=off` after their tryout ended
- TRY-AC14 (TRY-B16): A run started while a merged proposal's comparison is pending records `release_comparison` and reads no tried change
- TRY-AC15 (TRY-B17): `run --check`, the start output and `status` of a `with` run each hold one line with the tryout, the proposal, the units and `--no-tryout`, and `run --check` for a `without` thread id holds none
- TRY-AC16 (TRY-B18): A run with `--no-tryout`, one with `--set run.loop_tryout=off` and one under `loop_tryout: off` in a file read no change, record `refused_option`, `refused_option` and `refused_setting`, and are in neither group's counts
- TRY-AC17 (TRY-B19, TRY-B20): After a tryout with runs in both groups the package files, registry entry and repository history have the hashes they had when the proposal was taken, and each `with` thread's held content differs from the registered content only in the changed templates and lessons
- TRY-AC18 (TRY-B21): A `with` run's `content_version` differs from the registered version id, and a promotion window by the current version holds no `with` run
- TRY-AC19 (TRY-B22): `resume --use-registered` of a `with` thread applies the change over the new content, moves to content that holds the change as it is, and exits 2 writing nothing where neither is so
- TRY-AC20 (TRY-B23): `run … --carry` records `carried` and reads no change, and `resume … --carry` and `carry push` of a `with` thread exit 2 and push nothing
- TRY-AC21 (TRY-B24): A start whose drawn change does not apply runs on the registered content and records `does_not_apply`
- TRY-AC22 (TRY-B25): The `run_started` record and status row of every run in TRY-AC11, TRY-AC14 and TRY-AC16 that is no trial, eval, scenario, dry run or child run hold `tryout` with the id, the group and the reason
- TRY-AC23 (TRY-B26): After a fixture tryout from take to end every line of `improve/tryouts.jsonl` has a listed kind and no line holds a sentence of the change or of a request
- TRY-AC24 (TRY-B27): With a fake remote and code host, a never-opened proposal's tryout that ends `reverted` pushes no branch and sends no text of the change
- TRY-AC25 (TRY-B28, TRY-B18): A scheduled rerun records `rerun`, a scheduled run with `--no-tryout` records `caller` and no refusal, a start with a pending release comparison and the daily limit reached records `release_comparison`, and `run … --carry --no-tryout` records `carried`
- TRY-AC26 (TRY-B29, TRY-B7, TRY-B8): At `use` every run of a `kept` tryout's workflow, a scheduled tick and a rerun among them, reads the change and records `in_use`, a run with `--no-tryout` or `loop_tryout: off` reads none and records its refusal, a run in flight keeps the change after the use ends, no other tryout of the workflow goes `live`, and at `offer` no later run has a group
- TRY-AC27 (TRY-B22): `resume --use-registered` of a `with` thread whose tryout is `reverted`, `no_difference`, `stopped` or `lapsed` moves it to the registered content with no change
