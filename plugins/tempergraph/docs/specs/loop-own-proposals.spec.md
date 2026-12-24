# The loop's own proposals

## Purpose

The proposals the self-improvement loop makes without a person: when it makes one, what bounds the spend, what it records when it makes none, and how a proposal that nothing has measured is told apart and reaches a person ([ADR `the-loop-proposes-in-every-mode-under-a-daily-limit`](../adr/the-loop-proposes-in-every-mode-under-a-daily-limit.adr.md)).

## Depends on

- `self-improvement.spec.md`: final exits (SIL-B9); what the loop spends in a day (SIL-B20)
- `improvement-proposals.spec.md`: the trial cap (PRP-B7), the draft pull request (PRP-B8), reading a pull request (PRP-B26)
- `engine-cli.spec.md`: what waits on a person (CLI-B6)
- `security.spec.md`: what a pull request's text may hold (SEC-B9)

## Does not own

- The autonomy levels, their default and what a machine or a run setting may do to them: `improvement-proposals.spec.md`
- A proposal's record, its draft pull request, trials and their caps: `improvement-proposals.spec.md`
- The loop child, its judges and their daily cap: `self-improvement.spec.md`
- The figures that `report --loop` prints: `improvement-data.spec.md`

## Behaviours

### LOP-B1 One daily limit in every mode

WHEN what the loop spent on a workflow that UTC day, counted as [SIL-B20](self-improvement.spec.md) counts it, leaves less than `autonomy.min_room_usd` ($5) under `daily_cap_usd` THE loop SHALL start no proposal of its own, in `dev` mode as in `stable` mode, and SHALL give the proposer session, and each judge session after it, what the day leaves at that moment as its cost cap, so that no session passes the limit; a session that ends at its cap is a failed session (LOP-B6), its spend counted and the day taken, and a judge session with nothing left does not start. An executor that cannot take a cost cap starts no proposer session of the loop's (`no_cap`). A person's own proposal has no such cap.

- GIVEN a `dev` workflow with no `daily_cap_usd` set and 46 USD spent that day WHEN a final exit with a finding of a workflow-side cluster is handled THEN no proposer session starts
- GIVEN the same workflow with 40 USD spent that day WHEN such an exit is handled THEN the proposer runs
- GIVEN 40 USD spent that day WHEN the proposer runs THEN its session is capped at 10 USD, and after it spent 7 USD its judge session is capped at 3 USD
- GIVEN an executor that takes no cost cap WHEN such an exit is handled THEN no proposer session starts and one record holds `no_cap`

### PRP-B23 The loop's own proposals

WHEN the loop handles a final exit ([SIL-B9](self-improvement.spec.md)) at autonomy `propose` or `trial` and a finding of the run is in a workflow-side cluster with no live proposal THE loop SHALL run the proposer on the top-ranked such cluster and record the proposal with `author` `loop`, in `dev` mode as in `stable` mode.

- GIVEN a `dev` workflow at `propose` and a run with a finding of a workflow-side cluster WHEN its final exit is handled THEN the proposer runs on that cluster and the proposal's `author` is `loop`
- GIVEN a run whose only finding is in an `outcome_unmet` cluster WHEN its final exit is handled THEN the proposer runs on that cluster
- GIVEN a cluster whose proposal is `drafted`, `trialling`, `shown_better` or `opened` WHEN a run with its finding ends THEN the loop proposes nothing for that cluster

### LOP-B2 One proposal a day

WHEN the loop has made a proposal for a workflow on a UTC day THE loop SHALL start no further proposal of its own for that workflow that day.

- GIVEN a proposal the loop made this morning WHEN a later run of the workflow ends with a finding THEN no proposer session starts
- GIVEN only a proposal that a person started today WHEN such a run ends THEN the proposer runs
- GIVEN two loop children of the workflow whose runs ended together WHEN both reach the proposal step THEN one proposer session starts and the other records `one_per_day`
- GIVEN a proposal record of today that cannot be read, or that a newer engine wrote, and does not name another workflow WHEN such a run ends THEN no proposer session starts, since what it spent is not known

### LOP-B3 At propose the pull request opens without a trial

WHEN the loop drafts a proposal at autonomy `propose` THE loop SHALL open its draft pull request ([PRP-B8](improvement-proposals.spec.md)) without a trial.

- GIVEN a drafted proposal at `propose` WHEN the loop goes on THEN no trial starts and a draft pull request is asked of the code host
- GIVEN a patch that is refused as a proposal WHEN the loop goes on THEN no pull request is asked for

### LOP-B4 At trial the pull request waits for a better result

WHEN the loop drafts a proposal at autonomy `trial` THE loop SHALL open its draft pull request only after a trial of it ends `shown_better`.

- GIVEN a trial of the loop's proposal that ends `not_shown` WHEN it ends THEN no pull request opens
- GIVEN a `dev` workflow at `trial` with no reviewed case WHEN the loop has drafted a proposal THEN the trial is refused, as a person's trial would be, and no pull request opens

### LOP-B5 A trial of the loop fits the day

WHEN the loop starts a trial of its own proposal THE loop SHALL cap it at the lower of the trial cap ([PRP-B7](improvement-proposals.spec.md)) and what the day leaves under `daily_cap_usd`, in `dev` mode as in `stable` mode.

- GIVEN 30 USD left of the day and a trial cap of 200 USD WHEN the trial starts THEN its cap is 30 USD
- GIVEN 300 USD left and the same trial cap WHEN it starts THEN its cap is 200 USD

### LOP-B6 A run with no proposal says why

WHEN the proposal step of a loop child, other than one that only reads pull requests ([PRP-B26](improvement-proposals.spec.md)), drafts no proposal, has its proposal or trial refused or ends with an error THE loop SHALL write one `loop_skipped` record of the step whose reason is the first that holds of `level`, `dry_run`, `no_package`, `daily_cap`, `one_per_day`, `no_cluster`, `live_proposal`, `no_cap`, `refused` and `error`.

- GIVEN a workflow at `file` WHEN a run with a finding ends THEN one record holds `level` and no proposer session starts
- GIVEN every workflow-side cluster of the run's findings holds a live proposal WHEN the run ends THEN one record holds `live_proposal`
- GIVEN a proposer session that fails WHEN the loop child ends THEN one record holds `error` and the run's exit code is unchanged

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

WHEN the engine records a proposal of the loop whose rule sentence holds four consecutive words of a request of a run of its cluster THE engine SHALL refuse it `literal`, name `rule` as the place and keep no word of the sentence on the record.

- GIVEN a rule sentence that repeats five words of a member run's request WHEN the proposal is recorded THEN it is `refused` `literal` and its record holds an empty rule
- GIVEN a rule sentence that shares no four words with a request WHEN the proposal is recorded THEN it is `drafted`

### LOP-B12 A proposal no judge has passed is taken by nothing

WHEN a proposal of the loop has no judge's pass, because its judge is still reading it, its judge session failed or the child that made it was stopped, THE engine SHALL hold it `refused` with `judge_not_run`, so that `attention` does not list it, `improve open` does not open it and no trial starts on it.

- GIVEN a proposal whose judge session is running WHEN `attention` runs and a person runs `improve open` THEN it is not listed and is refused
- GIVEN a proposal whose judge session raised WHEN a trial is asked for THEN it is refused

### LOP-B13 A level that names none does no more than filing

WHEN a declared level, a `TEMPERGRAPH_AUTONOMY` value or a `loop_autonomy` value names none of `record`, `file`, `propose` and `trial`, or a package's `tempergraph.json` cannot be read, THE engine SHALL read it as `file`, and the loop SHALL write one `loop_skipped` record whose reason is `level` and whose `unreadable` names each such source as `declared`, `machine` or `setting`.

- GIVEN `improvement.autonomy` of `Propose` WHEN the level is read THEN it is `file`
- GIVEN `TEMPERGRAPH_AUTONOMY=propoes` and a workflow at `trial` WHEN a run ends THEN issues are filed, no proposer session starts and one record holds `level` and `machine` under `unreadable`
- GIVEN an empty `TEMPERGRAPH_AUTONOMY` WHEN the level is read THEN the declared level holds

## Acceptance criteria

- LOP-AC1 (PRP-B23, LOP-B2, LOP-B3): Against a stand-in proposer and a fake code host, the first run of a `dev` workflow that declares no autonomy level leaves one proposal with `author` `loop` and one draft pull request, and a second run that day starts no proposer session and records `one_per_day`
- LOP-AC2 (LOP-B1): With no `daily_cap_usd` set and 46 USD of the day spent, a run in `dev` mode and a run in `stable` mode each start no proposer session and record `daily_cap`
- LOP-AC3 (PRP-B23, LOP-B6): A workflow at `file` starts no proposer session and records `level`
- LOP-AC4 (LOP-B4, LOP-B5): A `dev` workflow at `trial` caps the trial at the lower of the trial cap and what the day leaves, and one with no reviewed case records `refused` and asks for no pull request
- LOP-AC5 (LOP-B6): A fixture for each reason of LOP-B6 leaves exactly one record of the proposal step with that reason
- LOP-AC6 (LOP-B7, LOP-B8): An untried proposal's record holds `untried` `true`, and the body of its draft pull request says that nothing measured the change, claims no improvement and holds none of a canary text planted in the run ([SEC-B9](security.spec.md))
- LOP-AC7 (LOP-B9): With a code host that refuses or cannot be reached, and with no `gh`, the loop's proposal stays `drafted` with no pull request and the run's exit code is unchanged
- LOP-AC8 (LOP-B10): `attention --json` holds the waiting proposal under `proposals` with `untried` and its `improve open` command, drops it once its pull request has opened, and holds no proposal of a person

- LOP-AC9 (LOP-B1, LOP-B2, LOP-B10): A proposal record that cannot be read or that a newer engine wrote holds the day of its workflow, one of another workflow does not, a proposal dated the day before leaves the UTC day free and its spend uncounted, and `attention` leaves such a record out
- LOP-AC10 (LOP-B11): A rule sentence that repeats four words of a member run's request is refused `literal` at `rule` with an empty rule on the record, and one that does not is drafted
- LOP-AC11 (LOP-B12): While its judge runs, and after its judge session raised, a proposal of the loop is not in `attention`, is refused by `improve open` and by a trial
- LOP-AC12 (LOP-B13): A declared level of the wrong spelling or type, a `tempergraph.json` that cannot be read and a `TEMPERGRAPH_AUTONOMY` of `recrod` each give `file`, an empty variable gives the declared level, and the loop records `level` and the source once and starts no proposer session

- LOP-AC13 (LOP-B14): With a bare local remote, the base is the default branch for a checkout at it and the pushed branch for one ahead of it with a diff of one commit; a branch with a local commit, a detached head, an unreachable remote and a stale tracking ref leave every ref of the remote as it was, record `publish_blocked`, list the proposal in `attention`, and leave the loop's exit code; a dirty checkout publishes no uncommitted text
- LOP-AC14 (LOP-B1): The proposer session of the loop holds a cost cap equal to what the day leaves, its judge session what remains after the sessions before it, a judge with nothing left does not start, an executor that takes no cap starts no session, and a person's proposal holds none

## Open questions

- Should the loop's own proposals (PRP-B23) skip a cluster whose issues the owner closed as not planned ([ISS-B3](loop-issues.spec.md))? Until answered: no, so at autonomy `propose` or `trial` a muted cluster can still get a draft pull request. Owner: owner.
