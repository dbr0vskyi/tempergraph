# Thread continuation

## Purpose

A thread can continue an earlier thread after a caller adjusted the task outside the run: the new thread starts from the adjusted request at the tip of the earlier thread's branch, names that thread and the adjustment, and leaves the earlier thread as it was. An adjustment is a list of labels, each with a reason, that the caller gives at the start: the criteria of the request that changed and the criteria it left out. The engine reads no request text, so a label is whatever the caller names. The task of a thread that exists never changes: `resume` and `rerun` refuse a changed task, so that an adjustment takes effect only with its record on a new thread ([ADR `a-thread-continues-another-from-an-adjustment-given-at-its-start`](../adr/a-thread-continues-another-from-an-adjustment-given-at-its-start.adr.md)).

## Depends on

- `caller-provenance.spec.md`: the caller kind of a start and the caller block that says who gave the adjustment (PRV-B13, PRV-B16, PRV-B17)
- `check-contract-and-command-runs.spec.md`: the context a check receives (CHK-B10)
- `contracts.spec.md`: thread states (CON-B12)
- `decision-reasons.spec.md`: the six words of an operator reason and an agent's duty to give one (CLI-B24, CLI-B30)
- `durability-and-resume.spec.md`: the status row (DUR-B11)
- `engine-cli.spec.md`: `run --check` refuses in the cases `run` refuses (CLI-B1)
- `finalizer-contract.spec.md`: what the finalizer receives (FIN-B6)
- `reruns-and-feedback.spec.md`: a rerun and its resolved input (RRN-B8, RRN-B17)
- `run-detail-document.spec.md`: the `run` block of the detail document (RDD-B7)
- `run-events.spec.md`: the `run_started` record (EVT-B10)
- `security.spec.md`: scrubbing of recorded text (SEC-B8)
- `worktree-mode.spec.md`: the base of a new worktree (WTR-B21)

## Does not own

- How a criterion left out is listed in the outcome record and caps its verdict: `run-outcome.spec.md`
- How the count of criteria left out reaches the rows and `stats`: `central-run-stats.spec.md`
- That no part of a run changes what a gate's criteria say: `criteria-stay-as-stated.spec.md`
- How a step's prompt and a judge's prompt read the adjustment: `step-values-and-template-keys.spec.md`

## Behaviours

### CTN-B1 A start names the thread it continues and its adjustment

WHEN `run`, with or without `--check`, is given `--continues <thread>` (a thread's `<workflow>/<task id>` or its alias) and at least one `--changed <label>=<reason>` or `--left-out <label>=<reason>` THE engine CLI SHALL start a new thread that continues the named thread with those entries as its adjustment.

- GIVEN a finished thread `w/a` WHEN `run w "the request without its third criterion" --continues w/a --left-out c3="needs a service that is down"` runs THEN a new thread starts and its adjustment lists `c3` as left out
- GIVEN the alias of a thread that stopped on a spent budget WHEN `run` names it with `--continues` and one `--changed` entry THEN a new thread starts
- GIVEN `--continues` and `--check` WHEN `run` runs THEN it prints the thread it would start and creates nothing

### CTN-B2 An entry is a label with a reason

WHEN an entry of an adjustment is given THE engine CLI SHALL take a label of 1 to 40 letters, digits, `.`, `_` or `-` and a one-line reason of 1 to 200 characters ([SEC-B8](security.spec.md) scrubs it), and refuse with exit 2, before any write, a label that occurs twice in the adjustment, a label or reason of another form and a twenty-first entry.

- GIVEN the labels `c3` and `c3` WHEN given THEN it exits 2 and writes nothing
- GIVEN a label that no criterion of the request carries WHEN given THEN it is accepted and listed as given
- GIVEN a reason of 201 characters WHEN given THEN it exits 2 and writes nothing

### CTN-B3 A start that cannot continue is refused before spend

WHEN a start that continues a thread names a thread that does not exist or is `running` ([CON-B12](contracts.spec.md)), gives no entry, gives an entry with no reason or names the continued thread as its own THE engine CLI SHALL exit 2 before any spend, write nothing and say which cause applies.

- GIVEN no thread of that name WHEN `run --check --continues` names it THEN it prints `error` and exits 2, and `run` with the same options refuses with the same cause ([CLI-B1](engine-cli.spec.md))
- GIVEN a `running` thread WHEN a start continues it THEN it exits 2 and the running thread is as it was
- GIVEN the entry `--left-out c3` with no reason WHEN `run` runs THEN it exits 2 naming the entry

### CTN-B4 An agent's start gives its reason

WHEN the caller of a start that continues a thread is an agent ([PRV-B13](caller-provenance.spec.md)) THE engine CLI SHALL exit 2 before any write, naming `--reason` and the six words of [CLI-B24](decision-reasons.spec.md), unless `--reason` gives one of them, as [CLI-B30](decision-reasons.spec.md) says of a decision at a pause.

- GIVEN an agent caller WHEN a start with a left-out entry gives no `--reason` THEN it exits 2 naming `--reason` and the six words, and nothing is written
- GIVEN the same start with `--reason plan` WHEN it runs THEN the new thread starts
- GIVEN a person WHEN the start gives no `--reason` THEN the new thread starts

### CTN-B5 The new thread starts at the tip of the earlier branch

WHEN a start continues a thread whose recorded branch exists THE engine SHALL create the new thread's worktree at the tip of that branch and make that branch the pull request base, as `--worktree-base ref:<that branch>` does ([WTR-B21](worktree-mode.spec.md)).

- GIVEN a branch that holds two commits its default branch lacks WHEN a start continues its thread THEN the new worktree starts at the branch's tip and the pull request base is that branch
- GIVEN a commit added to the branch after its thread ended WHEN a start continues the thread THEN the new worktree starts at the commit added

### CTN-B6 No branch to start from is refused

WHEN a start continues a thread that recorded no branch or whose branch is not found, or also gives `--worktree-base`, or would run in place THE engine CLI SHALL exit 2 before any spend, write nothing and say which cause applies.

- GIVEN a thread that ran in place WHEN a start continues it THEN it exits 2
- GIVEN a thread whose branch was deleted WHEN a start continues it THEN it exits 2 naming the branch
- GIVEN `--worktree-base head` WHEN a start continues a thread THEN it exits 2

### CTN-B7 The start record holds the continuation

WHEN a process starts or resumes a thread that continues another THE engine SHALL write in `run_started` ([EVT-B10](run-events.spec.md)) the key `continues`, holding the continued thread's id, the `changed` and `left_out` entries each as `label` and `reason`, and the `operator_reason` word when `--reason` gave one, beside the `caller` block ([PRV-B16](caller-provenance.spec.md)) that says who gave the adjustment and through which host and application.

- GIVEN a person's start with one left-out entry WHEN `run_started` is read THEN `continues` holds the continued thread and that entry, and `caller` the person's block
- GIVEN an agent's start with `--reason plan` WHEN `run_started` is read THEN `continues.operator_reason` is `plan` and `caller.kind` is `agent`
- GIVEN a paused thread resumed WHEN its next `run_started` is read THEN `continues` equals the first one

### CTN-B8 Status and detail show the continuation

WHEN `status` prints a thread that continues another THE engine SHALL show in its row ([DUR-B11](durability-and-resume.spec.md)) the same `continues` that `run_started` holds, and the detail document SHALL hold it in `run` ([RDD-B7](run-detail-document.spec.md)); a thread that continues none shows no `continues`.

- GIVEN a continuing thread WHEN `status` prints it THEN the row's `continues` equals the one in `run_started`
- GIVEN the same thread WHEN `status --detail --json` prints it THEN `run.continues` holds it
- GIVEN a thread that continues none WHEN `status` prints it THEN its row has no `continues`

### CTN-B9 The continued thread is left as it was

WHEN a thread continues another THE engine SHALL leave the continued thread's checkpoint, run folder, status row, pause, branch and workspace as they were, in whatever state it was except `none` and `running`.

- GIVEN a `paused` thread WHEN a start continues it THEN its pause stays open and `resume` still answers it
- GIVEN a `finished` thread WHEN a start continues it THEN its run folder holds the same bytes after the start as it held before the start
- GIVEN a thread that one start already continued WHEN a second start continues it THEN the second start is accepted and the first continuation is as it was

### CTN-B10 A rerun keeps the adjustment

WHEN a thread that continues another is rerun ([RRN-B17](reruns-and-feedback.spec.md)) THE engine SHALL write the same `continues` in the new thread's `run_started` and status row, so that the criteria it left out stay listed.

- GIVEN a continuing thread that left out `c3` WHEN `rerun --from start` runs THEN the new thread's `continues` lists `c3` as left out
- GIVEN a thread that continues none WHEN `rerun --from start` runs THEN the new thread has no `continues` and uses the source's resolved input ([RRN-B8](reruns-and-feedback.spec.md))

### CTN-B11 A changed task is refused on a thread that exists

WHEN `resume`, a rewind (`resume --decision rewind:<unit>`) or `rerun` is given a request word, `--input`, `--continues`, `--changed` or `--left-out` THE engine CLI SHALL exit 2, say that a task changes only on a new thread started with `run --continues`, and write nothing, whoever the caller is.

- GIVEN a `paused` thread WHEN `resume --decision proceed --left-out c3="not needed"` runs THEN it exits 2 and the state root is unchanged
- GIVEN a `finished` thread WHEN `rerun --from start --input goal=x` runs THEN it exits 2 and no thread is made
- GIVEN an agent with `--reason plan` WHEN `resume --decision rewind:a "a new request"` runs THEN it exits 2 as a person's call does

### CTN-B12 The content of a file request is recorded

WHEN a thread starts with a file request THE engine SHALL write in `run_started` the key `request_file_digest`, the SHA-256 of the file's bytes at that moment.

- GIVEN a start with a request file WHEN `run_started` is read THEN `request_file_digest` equals the SHA-256 of the file as it was at the start
- GIVEN a start with a request given as text WHEN `run_started` is read THEN it has no `request_file_digest`

### CTN-B13 A request file that changed is refused

WHEN `resume`, a rewind or `rerun` names a thread whose file request now holds other bytes than its `request_file_digest` THE engine CLI SHALL exit 2, say that the request file changed since the start and that a changed task is continued with `run --continues`, and write nothing; a file that is gone, and a thread with no recorded digest, are not refused.

- GIVEN a thread whose request file was edited after the start WHEN `resume` runs THEN it exits 2 and the state root is unchanged
- GIVEN a thread whose request file holds the bytes of its `request_file_digest` WHEN `resume` runs THEN it resumes
- GIVEN a thread whose request file was deleted WHEN `resume` runs THEN it resumes

### CTN-B14 A check and the finalizer read the adjustment

WHEN a gate's check ([CHK-B10](check-contract-and-command-runs.spec.md)) or the finalizer ([FIN-B6](finalizer-contract.spec.md)) of a thread that continues another is called THE engine SHALL give it `adjustment`: `thread` (the continued thread's id), and `changed` and `left_out`, each a list of entries with `label` and `reason` in the order the start gave them, as `run_started` holds them (CTN-B7).

- GIVEN a start with `--changed c1="the build also runs on Windows"` and `--left-out c3="needs a service that is down"` WHEN a gate's check is called THEN `adjustment` holds the continued thread, `changed` with `c1` and that reason, and `left_out` with `c3` and that reason
- GIVEN the same thread WHEN its finalizer is called THEN its `adjustment` equals the one the check read
- GIVEN a thread that continues none WHEN a check or the finalizer is called THEN `adjustment` is `None`

### CTN-B15 The same adjustment is read after a resume and a rerun

WHEN a thread that continues another is resumed, or rerun ([RRN-B17](reruns-and-feedback.spec.md)) from its start or from a unit, THE engine SHALL give each check and the finalizer that run afterwards the same `adjustment` as CTN-B14 gave before, holding the thread and the entries that the new `run_started` holds in `continues` (CTN-B7, CTN-B10).

- GIVEN a continuing thread paused at a gate WHEN `resume` runs the gate's next check and the finalizer THEN each reads the `adjustment` the first check read
- GIVEN a finished continuing thread WHEN `rerun --from start` runs THEN the new thread's checks and its finalizer read the same `adjustment`
- GIVEN the same thread WHEN `rerun` runs from one of its units THEN the new thread's later checks and its finalizer read the same `adjustment`

## Acceptance criteria

- CTN-AC1 (CTN-B1, CTN-B2, CTN-B3, CTN-B4): A fixture run through `run`, for a person and an agent, starts a continuation of a finished, a stopped and a paused thread, and refuses with exit 2 and an unchanged state root a thread that does not exist, one that is running, an entry with no reason, a repeated label, a twenty-first entry, and an agent's start with no `--reason`, `run --check` giving each refusal that `run` gives
- CTN-AC2 (CTN-B5, CTN-B6): A fixture whose earlier thread's branch holds commits starts the continuation at the branch's tip with that branch as the pull request base, and refuses with exit 2 an earlier thread that ran in place, a deleted branch and `--worktree-base`
- CTN-AC3 (CTN-B7, CTN-B8, CTN-B9, CTN-B10): After a fixture continuation of a paused thread, run through `run` and `resume` with a scripted judge, `run_started`, the status row and the detail document hold the same `continues` and the caller block, the earlier thread's run folder holds the bytes it held before the start and its pause is still open, and a rerun of the continuation holds the same `continues`
- CTN-AC4 (CTN-B11, CTN-B12, CTN-B13): A fixture tries `resume`, a rewind and `rerun`, each with a request word, `--input`, `--continues`, `--changed` and `--left-out`, and with an edited request file, for a person and an agent, and each exits 2 with the state root unchanged, while a thread whose request file is unchanged or gone resumes
- CTN-AC5 (CTN-B14, CTN-B15): A fixture continuation run through `run`, then `resume` after a pause, then `rerun --from start` and `rerun` from a unit, with a scripted judge and a check and a finalizer that record what they read, shows the check and the finalizer each reading `adjustment` with the continued thread and the entries that `run_started` holds, the same in every segment and every new thread, and a thread that continues none reading `None`
