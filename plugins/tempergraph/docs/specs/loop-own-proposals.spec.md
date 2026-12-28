# The loop's own proposals

## Purpose

The proposals the self-improvement loop makes without a person: when it makes one, what bounds the spend where a limit is in force, what it records when it makes none, and how a proposal that nothing has measured is told apart and reaches a person ([ADR `the-loop-has-no-built-in-limit-on-its-work`](../adr/the-loop-has-no-built-in-limit-on-its-work.adr.md)).

## Depends on

- `self-improvement.spec.md`: final exits (SIL-B9); what the loop spends in a day (SIL-B20)
- `improvement-proposals.spec.md`: the trial cap (PRP-B7), the draft pull request (PRP-B8), reading a pull request (PRP-B26)
- `engine-cli.spec.md`: what waits on a person (CLI-B6)
- `security.spec.md`: what a pull request's text may hold (SEC-B9)
- `loop-cause-identity.spec.md`: what makes two findings one cause (CID-B2)
- `loop-limits.spec.md`: the daily limit and the room a proposal needs are run settings with no default (LLIM-B1, LLIM-B4)
- `loop-issues.spec.md`: the cause line (ISS-B7)
- `cause-prebinding.spec.md`: the bind line of a person's issue (PBD-B3)
- `cause-bindings.spec.md`: the target a cause is bound to (BND-B3)
- `post-pass-defect-records.spec.md`: the finding of a defect record and the pass that decides it (PPD-B15, PPD-B20)

## Does not own

- The autonomy levels, their default and what a machine or a run setting may do to them: `improvement-proposals.spec.md`
- A proposal's record, its draft pull request, trials and their caps: `improvement-proposals.spec.md`
- The loop child, its judges and their daily cap: `self-improvement.spec.md`
- The figures that `report --loop` prints: `improvement-data.spec.md`

## Behaviours

### LOP-B1 A daily limit binds where one is in force

WHEN `daily_cap_usd` is given, in any mode ([LLIM-B1](loop-limits.spec.md)), and what the loop spent on a workflow that UTC day, counted as SIL-B20 counts it, leaves less than `loop_min_room_usd` under it, or nothing when that is not given, THE loop SHALL start no proposal of its own and record `daily_cap`; and it SHALL give the proposer session, and each judge session after it, what the day leaves at that moment as its cost cap, so that no session passes the limit. A session that ends at its cap is a failed session (LOP-B6), its spend counted; a judge session with nothing left does not start. Before a paid session or a trial starts, its cap SHALL be written on the proposal's record as reserved; the day counts a reservation as spent, the real cost replaces it when it is known, and a record a killed child left keeps its reservation for its day. An executor that cannot take a cost cap starts no proposer session of the loop's (`no_cap`). Where no limit is in force (no `daily_cap_usd` given, in either mode) the loop SHALL pass no cap, and a person's own proposal has none.

- GIVEN a `dev` workflow with `daily_cap_usd` 50, `loop_min_room_usd` 5 and 46 USD spent that day WHEN a final exit with a finding of a workflow-side cluster is handled THEN no proposer session starts and one record holds `daily_cap`
- GIVEN a workflow with no `daily_cap_usd`, in `dev` or in `stable` mode, and 500 USD spent that day WHEN such an exit is handled THEN the proposer runs with no cost cap
- GIVEN a limit of 50 USD and 40 USD spent WHEN the proposer runs THEN its session is capped at 10 USD, and after it spent 7 USD its judge session is capped at 3 USD
- GIVEN a limit of 50 USD and a loop child killed in the proposer session WHEN the day is read THEN the 40 USD it reserved count as spent and a later run starts no session
- GIVEN a trial that runs WHEN a second child reads the day THEN the trial's cap counts as spent
- GIVEN a limit in force and an executor that takes no cost cap WHEN such an exit is handled THEN no proposer session starts and one record holds `no_cap`

### PRP-B23 The loop's own proposals

WHEN the loop handles a final exit ([SIL-B9](self-improvement.spec.md)) at autonomy `propose` or `trial` and a finding of the run is in a workflow-side cluster THE loop SHALL run the proposer, best ranked first and one after the other, on each such cluster that LOP-B2, LOP-B15, LOP-B17, LOP-B19 and LOP-B21 leave open, and record each proposal with `author` `loop`, in `dev` mode as in `stable` mode.

- GIVEN a `dev` workflow at `propose` and a run with a finding of a workflow-side cluster WHEN its final exit is handled THEN the proposer runs on that cluster and the proposal's `author` is `loop`
- GIVEN a run whose only finding is in an `outcome_unmet` cluster WHEN its final exit is handled THEN the proposer runs on that cluster
- GIVEN a cluster whose proposal is `drafted`, `trialling`, `shown_better` or `opened` WHEN a run with its finding ends THEN the loop proposes nothing for that cluster

### LOP-B2 One cause after another, one child at a time

WHEN a loop child of a workflow has a cluster to propose for THE loop SHALL take the clusters of the run's findings one at a time, with no limit on their number, passing over one that holds a live proposal (`live_proposal`) and one that LOP-B15 closes (`nothing_new`), and SHALL run the proposer for one workflow in one child at a time: a second child waits for the first, which ends the wait when it ends or dies (the operating system frees the lock), and then looks again at which clusters are open; a third child of the workflow, with one already waiting, hands the findings of its run to the waiting one and ends with `waiting_child`, so that no finding is lost and no more than two children of a workflow stay. A proposal record that cannot be read, or that a newer engine wrote, blocks nothing; one record `unreadable_record` holds how many.

- GIVEN a run with findings of three clusters WHEN its final exit is handled THEN the proposer runs three times, best ranked first
- GIVEN two loop children of the workflow whose runs ended together WHEN both reach the proposal step THEN each cluster gets one proposer session in all, and the second records `live_proposal` for what the first drafted
- GIVEN a child that waits and a third that ends WHEN the first lets go THEN the waiting one proposes for the causes of both runs' findings
- GIVEN only a proposal that a person started WHEN such a run ends THEN the proposer runs
- GIVEN a proposal record that cannot be read WHEN such a run ends THEN the proposer runs and one record holds `unreadable_record` with a count

### LOP-B18 A defect record's cluster is open to every run

WHEN the loop handles a final exit and a workflow-side cluster holds the finding of a defect record ([PPD-B15](post-pass-defect-records.spec.md)) THE loop SHALL take that cluster for its proposal step as one with a finding of the run, whether or not the run has a finding in it.

- GIVEN a cluster of a defect record and a final exit of a run with no finding in it WHEN the exit is handled THEN the proposer runs on that cluster
- GIVEN the pass that decides the record's own finding ([PPD-B20](post-pass-defect-records.spec.md)) WHEN it runs THEN no proposer starts

### LOP-B3 At propose the pull request opens without a trial

WHEN the loop drafts a proposal at autonomy `propose` THE loop SHALL open its draft pull request ([PRP-B8](improvement-proposals.spec.md)) without a trial.

- GIVEN a drafted proposal at `propose` WHEN the loop goes on THEN no trial starts and a draft pull request is asked of the code host
- GIVEN a patch that is refused as a proposal WHEN the loop goes on THEN no pull request is asked for

### LOP-B4 At trial the pull request waits for a better result

WHEN the loop drafts a proposal at autonomy `trial` THE loop SHALL open its draft pull request only after a trial of it ends `shown_better`.

- GIVEN a trial of the loop's proposal that ends `not_shown` WHEN it ends THEN no pull request opens
- GIVEN a `dev` workflow at `trial` with no reviewed case WHEN the loop has drafted a proposal THEN the trial is refused, as a person's trial would be, and no pull request opens

### LOP-B5 A trial of the loop fits the day

WHEN the loop starts a trial of its own proposal THE loop SHALL cap it at the lower of the trial cap ([PRP-B7](improvement-proposals.spec.md)), where one is given, and what the day leaves under a limit in force (LOP-B1), and give it no cap where neither is.

- GIVEN 30 USD left of the day and a trial cap of 200 USD WHEN the trial starts THEN its cap is 30 USD
- GIVEN 300 USD left and the same trial cap WHEN it starts THEN its cap is 200 USD
- GIVEN no trial cap and no limit in force WHEN the trial starts THEN it has no cap

### LOP-B6 A run with no proposal says why

WHEN the proposal step of a loop child, unless it only reads pull requests ([PRP-B26](improvement-proposals.spec.md)), drafts no proposal, has one or its trial refused or errs THE loop SHALL write one `loop_skipped` record whose reason is the first that holds of `level`, `dry_run`, `no_package`, `daily_cap`, `no_cluster`, `live_proposal`, `work_exists`, `package_dirty`, `waiting_child`, `nothing_new`, `failed_again`, `no_cap`, `refused` and `error`, each cluster passed over leaving its own.

- GIVEN a workflow at `file` WHEN a run with a finding ends THEN one record holds `level` and no proposer session starts
- GIVEN every workflow-side cluster of the run's findings holds a live proposal WHEN the run ends THEN one record for each holds `live_proposal`
- GIVEN a proposer session that fails WHEN the loop child ends THEN one record holds `error` and the run's exit code is unchanged

### LOP-B15 A cause is proposed again only on new evidence

WHEN a cluster's last proposal was refused by a rule or by its judge, or its trial did not show it better, THE loop SHALL propose for it again only when something its proposer would read or change differs from what that proposal rested on: what the cluster's unit reads or is judged by (its prompt, tools and limits, judge, check, criteria and lessons, and the files the package declares its steps read; for a cluster whose unit the package does not hold, the whole package, a known coarse point), the set of findings of the cluster (a further sighting of a finding is no change) or the version of the proposer's brief and rules; otherwise it SHALL pass the cluster over as `nothing_new`. A proposal that ended for a reason of the environment (`proposer_not_finished`, `judge_not_run`) may be tried again at the next run that sees the cluster, except that a cluster whose last two proposals ended the same way with this evidence waits for something new (`failed_again`). A record with no unit digest, written before it was kept, compares as different, so a cause it refused is proposed for once more.

- GIVEN a cluster whose proposal the judge refused and a later run with the same findings and package WHEN its final exit is handled THEN no proposer session starts and one record holds `nothing_new` with the cluster
- GIVEN the same, with one more finding in the cluster, or the unit's prompt changed, or a new brief WHEN it is handled THEN the proposer runs
- GIVEN the same, with only a file changed that no unit reads WHEN it is handled THEN `nothing_new` holds
- GIVEN a proposal that ended `proposer_not_finished` WHEN the next run sees the cluster THEN the proposer runs
- GIVEN two such proposals in a row with this evidence WHEN the next run sees the cluster THEN no session starts and one record holds `failed_again`

### LOP-B17 A proposal or pull request for the cause stops a second draft

WHEN the loop is about to propose for a cluster and a live proposal of its cause key ([CID-B2](loop-cause-identity.spec.md)) for another cluster, as one at another unit, exists, or an open pull request holds the cause line ([ISS-B7](loop-issues.spec.md)) or the bind line (PBD-B3) of the cause or names the number of an open loop issue of it, THE loop SHALL draft no proposal for it and pass it over as `work_exists`.

- GIVEN a live proposal of the cause at unit `a` WHEN a finding of that cause at unit `b` is handled THEN no proposer starts and one record holds `work_exists` with the cluster
- GIVEN an open pull request that names the number of the cause's open loop issue WHEN the cause would be proposed for THEN no proposer starts

### LOP-B19 Another's open issue of the cause stops a draft

WHEN the cause the loop is about to propose for has an open issue that the loop did not write, holding its bind line (PBD-B3) or bound as its target (BND-B3), THE loop SHALL draft no proposal for it and pass it over as `work_exists`.

- GIVEN an open issue a person wrote that holds the cause's bind line, which nobody is assigned to, WHEN the cause would be proposed for THEN no proposer starts and one record holds `work_exists` with the cluster
- GIVEN only the loop's own open issue of the cause WHEN the cause is proposed for THEN the proposer runs and the proposal links that issue

### LOP-B20 The record says what was found

WHEN the loop has looked for work on a cause THE loop SHALL write on the skip record, or on the proposal it drafts, the ids of the live proposals, open pull requests and open issues it found, the loop's own issue included.

- GIVEN a cause passed over for a live proposal and an open loop issue WHEN its record is read THEN it names the proposal and the issue

### LOP-B21 No draft when the look fails

WHEN a read of the open pull requests or issues that LOP-B17 or LOP-B19 needs fails twice THE loop SHALL draft no proposal for that cluster and write its record with `error` and what it could not read.

- GIVEN a code host whose read of open pull requests fails twice WHEN a cause would be proposed for THEN no proposer starts and one record holds `error` naming pull requests

### LOP-B16 A package that differs from its commit gets no proposal

WHEN the files of a workflow's package, `evals/` apart, differ from the checkout's last commit THE loop SHALL start no proposer session and record `package_dirty`, and `improve propose` SHALL refuse before it spends, because a patch made from that commit could not be applied to them (`stale_base`); the next run with the package committed proposes.

- GIVEN an uncommitted edit of the package's prompt WHEN a final exit is handled THEN no session starts and one record holds `package_dirty`

### LOP-B14 Only a proposal that rests on published work is pushed

WHEN a draft pull request of a proposal is asked for, by the loop or by `improve open` ([PRP-B8](improvement-proposals.spec.md)), THE engine SHALL read from the remote's own refs, not from a tracking ref, whether the commit the proposal starts from is on the remote, and push the proposal's branch only when it is and the branch holds that commit and exactly one more, the proposal's own. The pull request's base SHALL be the default branch when that holds the starting commit, else the branch the checkout stood on when the proposal was made when its remote copy holds it. With neither, or with a remote that cannot be read, nothing SHALL be pushed or opened, the record SHALL hold `publish_blocked` with `start_not_at_remote`, `remote_unreachable`, `no_remote` or `not_one_commit`, `attention` SHALL list the proposal with it, and the loop's run SHALL end as it would otherwise; for a person the message says what to push first. A proposal is made from the last commit, so a change of the checkout that is not committed is in no proposal.

- GIVEN a checkout on the default branch, at the remote WHEN the proposal opens THEN its base is the default branch and the remote gains one branch
- GIVEN a checkout on a pushed branch ahead of the default branch WHEN it opens THEN the base is that branch and the pull request holds one commit
- GIVEN a checkout on a branch with a commit the remote lacks, or a detached head, WHEN it opens THEN no ref of the remote changes and the record holds `start_not_at_remote`
- GIVEN a tracking ref that is ahead of the remote WHEN it opens THEN the remote's own state decides

### LOP-B7 A proposal nothing measured says so on its record

WHEN a proposal has no trial that holds a pair THE engine SHALL hold `untried` `true` on the proposal's record.

- GIVEN a proposal opened without a trial WHEN `improve show` prints it THEN it holds `untried` `true`
- GIVEN a proposal whose trial holds a pair WHEN `improve show` prints it THEN it does not hold `untried` `true`
- GIVEN a trial that ends `aborted` before its first pair WHEN the proposal is shown THEN it holds `untried` `true`

### LOP-B8 Its pull request claims no improvement

WHEN the engine writes the draft pull request of an untried proposal THE engine SHALL state in its text that nothing measured the change, and claim no improvement.

- GIVEN an untried proposal WHEN its pull request opens THEN its body says that nothing measured the change
- GIVEN that pull request WHEN a reviewer reads its title and body THEN neither says that the change is better or improves a figure

### LOP-B9 A pull request that cannot open fails nothing

WHEN the draft pull request of the loop's proposal cannot be opened, for no repository to open it in, no sign-in to the code host, no right to open it or a host that cannot be reached, THE loop SHALL leave the proposal with no pull request in the state it had and end as it would otherwise.

- GIVEN a code host that refuses the pull request WHEN the loop asks for it THEN the proposal stays `drafted` and holds no pull request
- GIVEN no `gh` on the machine WHEN a run of a workflow at `propose` ends THEN the run's exit code is unchanged and the loop child ends without an error

### LOP-B10 A proposal of the loop that waits is listed

WHEN `attention` runs THE engine SHALL list in its text and under `proposals` in its `--json`, apart from the items ([CLI-B6](engine-cli.spec.md)), each proposal of the loop that is `drafted` or `shown_better` and has no pull request, with its workflow, id, age, whether it is untried and the command that opens it.

- GIVEN a proposal of the loop whose pull request could not open WHEN `attention` runs THEN it is listed as untried, with `improve open` and its id
- GIVEN that proposal after its pull request opens WHEN `attention` runs THEN it is not listed
- GIVEN a proposal that a person started WHEN `attention` runs THEN it is not listed

### LOP-B11 The rule sentence leaves no run text

WHEN the engine records a proposal, of the loop or of a person, whose rule sentence holds four consecutive words of a request of a run of its cluster THE engine SHALL refuse it `literal`, name `rule` as the place and keep no word of the sentence on the record; to a person it SHALL return the matched words, for their terminal only.

- GIVEN a rule sentence that repeats five words of a member run's request WHEN the proposal is recorded THEN it is `refused` `literal` and its record holds an empty rule
- GIVEN a rule sentence that shares no four words with a request WHEN the proposal is recorded THEN it is `drafted`

### LOP-B12 A proposal no judge has passed is taken by nothing

WHEN a proposal of the loop has no judge's pass, because its judge is still reading it, its judge session failed or the child that made it was stopped, THE engine SHALL hold it `refused` with `judge_not_run`, so that `attention` does not list it, `improve open` does not open it and no trial starts on it.

- GIVEN a proposal whose judge session is running WHEN `attention` runs and a person runs `improve open` THEN it is not listed and is refused
- GIVEN a proposal whose judge session raised WHEN a trial is asked for THEN it is refused

### LOP-B13 A level that names none does no more than filing, and none declared is `file`

WHEN a package declares no level THE engine SHALL read `file`, so that the loop proposes where a person set `propose` or `trial`, in any mode; and WHEN a declared level, a `TEMPERGRAPH_AUTONOMY` value or a `loop_autonomy` value names none of `record`, `file`, `propose` and `trial`, or a package's `tempergraph.json` cannot be read, THE engine SHALL read it as `file`, and the loop SHALL write one `loop_skipped` record whose reason is `level` and whose `unreadable` names each such source as `declared`, `machine` or `setting`.

- GIVEN a package that declares no level WHEN the level is read THEN it is `file`
- GIVEN `improvement.autonomy` of `Propose` WHEN the level is read THEN it is `file`
- GIVEN `TEMPERGRAPH_AUTONOMY=propoes` and a workflow at `trial` WHEN a run ends THEN issues are filed, no proposer session starts and one record holds `level` and `machine` under `unreadable`
- GIVEN an empty `TEMPERGRAPH_AUTONOMY` WHEN the level is read THEN the declared level holds

## Acceptance criteria

- LOP-AC1 (PRP-B23, LOP-B2, LOP-B3): Against a stand-in proposer and a fake code host, the first run of a `dev` workflow that declares autonomy `propose`, with no `daily_cap_usd`, leaves one proposal with `author` `loop` and one draft pull request, and a second run with the same finding starts no proposer session and records `live_proposal`
- LOP-AC2 (LOP-B1): With 46 USD of the day spent, a run in `dev` mode and a run in `stable` mode, each with `daily_cap_usd` 50 and `loop_min_room_usd` 5, start no proposer session and record `daily_cap`, and a `dev` run and a `stable` run with no `daily_cap_usd` propose and pass no cost cap
- LOP-AC3 (PRP-B23, LOP-B6): A workflow at `file` starts no proposer session and records `level`
- LOP-AC4 (LOP-B4, LOP-B5): A `dev` workflow at `trial` caps the trial at the lower of the trial cap and what the day leaves, each where one is given, and at none where neither is, and one with no reviewed case records `refused` and asks for no pull request
- LOP-AC5 (LOP-B6): A fixture for each reason of LOP-B6 leaves exactly one record of the proposal step with that reason
- LOP-AC6 (LOP-B7, LOP-B8): An untried proposal's record holds `untried` `true`, and the body of its draft pull request says that nothing measured the change, claims no improvement and holds none of a canary text planted in the run ([SEC-B9](security.spec.md))
- LOP-AC7 (LOP-B9, LOP-B21): With a code host whose reads for LOP-B17 and LOP-B19 answer and that then refuses the pull request or cannot be reached for it, the loop's proposal stays `drafted` with no pull request and the run's exit code is unchanged, and with no `gh` the run's exit code is unchanged
- LOP-AC8 (LOP-B10): `attention --json` holds the waiting proposal under `proposals` with `untried` and its `improve open` command, drops it once its pull request has opened, and holds no proposal of a person

- LOP-AC9 (LOP-B2, LOP-B10): A proposal record that cannot be read or that a newer engine wrote blocks no proposal and is counted as `unreadable_record`, and `attention` leaves it out
- LOP-AC10 (LOP-B11): A rule sentence that repeats four words of a member run's request is refused `literal` at `rule` with an empty rule on the record, and one that does not is drafted
- LOP-AC11 (LOP-B12): While its judge runs, and after its judge session raised, a proposal of the loop is not in `attention`, is refused by `improve open` and by a trial
- LOP-AC12 (LOP-B13): A declared level of the wrong spelling or type, a `tempergraph.json` that cannot be read and a `TEMPERGRAPH_AUTONOMY` of `recrod` each give `file`, an empty variable gives the declared level, and the loop records `level` and the source once and starts no proposer session

- LOP-AC15 (LOP-B2): A run with findings of three clusters of three causes gets three proposals, best ranked first, with no limit on their number, and two loop children that start together leave one proposal for each cluster
- LOP-AC16 (LOP-B15): A cluster whose proposal the judge refused is passed over as `nothing_new` at each later run until a finding joins the cluster, the cluster's unit changes or the brief changes, and one that ended `proposer_not_finished` is tried again
- LOP-AC17 (LOP-B1): A loop child killed in the proposer session leaves its reserved cap counted for the day, a session that ends replaces its reservation by its cost, and a trial that runs counts its cap
- LOP-AC18 (LOP-B15): A proposer that fails the same way at two runs is not started at a third until something new
- LOP-AC19 (LOP-B16): A package with an uncommitted edit starts no proposer session of the loop's and none of a person's, and proposes once it is committed
- LOP-AC20 (LOP-B2): A third child hands its findings to the waiting one, which proposes for both causes
- LOP-AC21 (LOP-B15): A refused record with no unit digest is proposed for once more
- LOP-AC22 (LOP-B18): The cluster of a defect record gets a proposal at the next ordinary final exit and none at the pass of the record
- LOP-AC23 (LOP-B17): Against a fake code host and a stand-in proposer, a live proposal of the cause at another unit, and an open pull request naming the cause's open loop issue, each leave no proposer session and one `work_exists` record with the cluster
- LOP-AC24 (LOP-B19): Against a fake code host, another's open issue that holds the cause's bind line, or that the cause is bound to, stops the proposer whether or not anybody is assigned to it, and the loop's own open issue stops nothing and is named on the proposal
- LOP-AC25 (LOP-B20): The skip record of a cause passed over, and the proposal record of one drafted, name the live proposals, pull requests and issues found, the loop's own included
- LOP-AC26 (LOP-B21): Against a fake code host whose read of open pull requests fails twice, no proposer session starts and one record holds `error` and names what could not be read
- LOP-AC13 (LOP-B14): With a bare local remote, the base is the default branch for a checkout at it and the pushed branch for one ahead of it with a diff of one commit; a branch with a local commit, a detached head, an unreachable remote and a stale tracking ref leave every ref of the remote as it was, record `publish_blocked`, list the proposal in `attention`, and leave the loop's exit code; a dirty checkout publishes no uncommitted text
- LOP-AC14 (LOP-B1): The proposer session of the loop holds, where a limit is in force, a cost cap equal to what the day leaves and none where it is not, its judge session what remains after the sessions before it, a judge with nothing left does not start, an executor that takes no cap starts no session, and a person's proposal holds none

## Open questions

- Should the loop's own proposals (PRP-B23) skip a cluster whose issues the owner closed as not planned ([ISS-B3](loop-issues.spec.md))? Until answered: no, so at autonomy `propose` or `trial` a muted cluster can still get a draft pull request. Owner: owner.
