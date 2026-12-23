# Suite results from the repository's CI

## Purpose

A command that runs a whole test suite (the engine's, a workflow package's or the site's, as the repository's file of commands lists them) takes its result from the repository's CI through one outside source ([OCR-B1](outside-command-results.spec.md)): a program of the repository, called the CI source here. It answers for exactly the commit it is started with, from a run of the CI on that commit, so that a run does not hold the machine's turn for a suite the CI has run or can run. This spec owns the declaration of that one source, which commands it answers, the jobs it reads for each, what it asks of the code host when the CI holds no run of the commit, its answers (a pass, a fail, and the fail-safe answers that leave the command to the machine, each with a word of a closed list), what it leaves on the code host, what its answer text holds, and the agreement of the jobs it reads with the CI file. What a source is started with, how an answer is tied to the tree and used, the seconds a source may take and the folder it starts in are in the specs it depends on. Operators and the people who read a run's check depend on it.

## Depends on

- `outside-command-results.spec.md`: the declaration of a source (OCR-B1), what a source is started with (OCR-B8), the answer form (OCR-B9), when an answer is used (OCR-B10), the fallback to the machine (OCR-B13)
- `outside-source-origin.spec.md`: the base layout a source starts in (OSO-B8)
- Outside: git, which holds the commit, its files and the remote, and takes the push
- Outside: the code host's command-line tool, which lists and starts runs of the CI and reads their jobs
- Outside: the repository's CI workflow file and the code host's CI service, which runs it on a push, a pull request or a manual dispatch

## Does not own

- What a source is started with, what it answers, the tie of an answer to the tree and the fallback to a run on the machine: `outside-command-results.spec.md`
- Where a source's declaration and program are read from and the base layout it starts in: `outside-source-origin.spec.md`

## Behaviours

### CIS-B1 The declaration holds one source for the whole-suite commands

WHEN the repository's file of commands is read THE declaration SHALL hold one outside source, whose program is the CI source and whose `prefix` is the words that every whole-suite command has after its `cd`, and no other outside source.

- GIVEN the repository's file at a commit WHEN its `outside_sources` list is read THEN it holds one entry that [OCR-B1](outside-command-results.spec.md) accepts and whose `command` names a file of the repository
- GIVEN that entry WHEN the engine selects a source for the engine's suite, for a workflow package's suite and for the site's suite THEN it selects the same entry for all three

### CIS-B2 The last line names the commit and the command asked

WHEN the CI source ends THE CI source SHALL print as the last line of its output one answer of the form of [OCR-B9](outside-command-results.spec.md) whose `commit` and `command` are the commit and the command it was started with ([OCR-B8](outside-command-results.spec.md)), whatever it answered.

- GIVEN a started command and commit WHEN it answers a pass, a fail or a fail-safe answer THEN each answer's `commit` and `command` are those it was started with
- GIVEN a code host that cannot be reached WHEN the CI source ends THEN its last line is still such an answer

### CIS-B3 A command that is not a whole suite is left to the machine

WHEN the command it was started with is not, word for word, a whole-suite command of the repository THE CI source SHALL answer fail-safe with the word `not a suite command` and make no request of the code host or of the remote.

- GIVEN the engine's whole-suite command WHEN it is asked THEN the CI is read
- GIVEN that command followed by a test file, a selection or an option, or a command of another tool WHEN it is asked THEN the word is `not a suite command` and no request is made

### CIS-B4 A fail-safe answer leaves the command to the machine

WHEN the CI source cannot read a pass or a fail for the command from a run of the CI on the commit THE CI source SHALL answer with `finished` false, `exit_code` null, an empty `output` and as `tail` one word of this list and no other text: `not a suite command`, `CI file differs`, `not pushable`, `host unavailable`, `no answer in time`, `job still running`, `run cancelled`, `job missing`, `job skipped`, `other commit`, `failure not attributable`.

- GIVEN any case of this spec that names a word WHEN it occurs THEN `finished` is false, `exit_code` is null, `output` is empty and `tail` is that word
- GIVEN a fail-safe answer WHEN the engine reads it THEN the call is `not finished` ([OCR-B16](outside-command-results.spec.md)) and the command runs on the machine ([OCR-B13](outside-command-results.spec.md))

### CIS-B5 A finished run of the commit is read, and nothing is pushed

WHEN the CI holds a finished run of its workflow whose head is the commit and whose event is a push or a manual dispatch THE CI source SHALL read the newest such run for its answer and push no ref and ask for no run.

- GIVEN a finished run from a push to the main branch WHEN the commit is asked THEN the answer comes from it and the remote's refs are as they were
- GIVEN two such runs, the older failed and the newer passed WHEN the commit is asked THEN the answer comes from the newer
- GIVEN a finished run of a pull request whose head is the commit and no other run WHEN the commit is asked THEN that run is not read

### CIS-B6 A commit with no such run is pushed to a ref and run

WHEN the CI holds no run that CIS-B5 reads THE CI source SHALL push to the remote one ref that names the commit, ask the CI to run its workflow on that ref and read the run it asked for.

- GIVEN no run of the commit WHEN it is asked THEN the remote holds one new ref at the commit, the CI holds one manual run on that ref and the answer comes from that run
- GIVEN only a run of a pull request on the commit WHEN it is asked THEN the same holds

### CIS-B7 A command is answered from the jobs that run its tests

WHEN the CI source reads a run for a whole-suite command THE CI source SHALL answer from the jobs that run that command's tests and from no other job: for the engine's suite, the jobs that run its shares on each Python version; for a workflow package's suite, the same jobs, which hold the package's tests among the engine's; for the site's suite, the site's job.

- GIVEN a run in which the engine's jobs succeeded and the site's job failed WHEN the engine's suite is asked THEN the site's job is not read
- GIVEN the same run WHEN the site's suite is asked THEN only the site's job is read

### CIS-B8 A pass

WHEN every job of the command has concluded and every one of them succeeded THE CI source SHALL answer `finished` true with `exit_code` 0.

- GIVEN the engine's jobs all succeeded WHEN the engine's suite and a workflow package's suite are asked THEN each answer has `exit_code` 0
- GIVEN the site's job succeeded and an engine job failed WHEN the site's suite is asked THEN `exit_code` is 0

### CIS-B9 A fail

WHEN every job of the command has concluded, one of them failed and every job that failed runs no tests outside the command THE CI source SHALL answer `finished` true with `exit_code` 1.

- GIVEN one share of the engine's suite failed on one Python version and the others succeeded WHEN the engine's suite is asked THEN `exit_code` is 1
- GIVEN the site's job failed WHEN the site's suite is asked THEN `exit_code` is 1

### CIS-B10 A failure outside the command's own tests is not attributed

WHEN every job of the command has concluded and a job that failed also runs tests outside the command THE CI source SHALL answer fail-safe with the word `failure not attributable`.

- GIVEN one share of the engine's suite failed WHEN a workflow package's suite is asked THEN the word is `failure not attributable`
- GIVEN every share succeeded WHEN a workflow package's suite is asked THEN the answer is a pass (CIS-B8)

### CIS-B11 A CI file that is not the base layout's is not trusted

WHEN the CI workflow file at the commit cannot be read or does not hold, byte for byte, the bytes of that file in the base layout ([OSO-B8](outside-source-origin.spec.md)) THE CI source SHALL answer fail-safe with the word `CI file differs`, push no ref and ask the CI for nothing.

- GIVEN a commit whose workflow file differs from the base layout's by one character WHEN it is asked THEN the word is `CI file differs` and the remote's refs are as they were
- GIVEN a commit that changes other files and leaves the workflow file as the base layout has it WHEN it is asked THEN the CI is read

### CIS-B12 A run that was cancelled, or a job that is absent or skipped

WHEN the run has ended and it was cancelled, or a job of the command is absent from it, was cancelled or was skipped THE CI source SHALL answer fail-safe with the word `run cancelled`, `job missing` or `job skipped` for the cancellation, the absence or the skip.

- GIVEN a run that was cancelled WHEN it is read THEN the word is `run cancelled`
- GIVEN a run with no job of the command, and one in which a job of the command was skipped WHEN each is read THEN the words are `job missing` and `job skipped`

### CIS-B13 The wait ends before the seconds the CI source was started with

WHEN the jobs of the command have not all concluded within the seconds the CI source was started with ([OCR-B8](outside-command-results.spec.md)) THE CI source SHALL end before those seconds have passed, having removed any ref it made, and answer fail-safe with the word `job still running` when a run of the commit exists and `no answer in time` when none does.

- GIVEN 20 seconds and a run whose jobs never conclude WHEN the commit is asked THEN the CI source ends inside 20 seconds with `job still running` and the ref it made is gone
- GIVEN 20 seconds and a CI that starts no run WHEN the commit is asked THEN it ends inside 20 seconds with `no answer in time`

### CIS-B14 A run of another commit is not read

WHEN the run that the CI source asked for has a head that is not the commit THE CI source SHALL answer fail-safe with the word `other commit`.

- GIVEN a ref that moved to another commit after the push WHEN the run on it is read THEN the word is `other commit`
- GIVEN a run whose head is the commit WHEN it is read THEN the answer comes from its jobs

### CIS-B15 A code host that cannot answer leaves the command to the machine

WHEN the code host's command-line tool is missing, or a request made through it is not answered or is refused, THE CI source SHALL answer fail-safe with the word `host unavailable`.

- GIVEN a machine with no such tool WHEN a whole-suite command is asked THEN the word is `host unavailable`
- GIVEN a tool that refuses a request WHEN a whole-suite command is asked THEN the word is `host unavailable`

### CIS-B16 A commit that cannot be pushed leaves the command to the machine

WHEN the CI holds no run that CIS-B5 reads and the repository has no remote to push to, or the push of the ref fails, THE CI source SHALL answer fail-safe with the word `not pushable`.

- GIVEN a repository with no remote and no run of the commit WHEN it is asked THEN the word is `not pushable`
- GIVEN a remote that refuses the push WHEN it is asked THEN the word is `not pushable`

### CIS-B17 A ref it made is removed

WHEN the CI source has made a ref on the remote THE CI source SHALL remove that ref before it ends, whether it ends with an answer, with the wait over or after a request failed.

- GIVEN a run that passes WHEN the CI source ends THEN the remote holds no ref the CI source made
- GIVEN a tool that fails after the push, and a wait that ends with the jobs still running WHEN the CI source ends THEN the remote holds no ref it made

### CIS-B18 One ref and one run are all it asks of the code host

WHEN the CI source ends THE CI source SHALL have changed the code host only by making and removing one ref that names the commit and by asking for one run of the CI's workflow on that ref, with no pull request, issue, comment, tag or release made and no other ref pushed.

- GIVEN a stand-in that records every change WHEN a commit with no run is asked and its run passes THEN the changes are one ref made, one run asked for and that ref removed
- GIVEN a commit with a finished run WHEN it is asked THEN the stand-in records no change

### CIS-B19 It holds no credentials of its own

WHEN the CI source reaches the code host or the remote THE CI source SHALL do so only through the code host's command-line tool and git's remote as the machine holds them, read no file of credentials and print no token.

- GIVEN a tool and a remote that hold the sign-in WHEN a commit is asked THEN the CI is reached with no credential handed to the CI source
- GIVEN a token written to files named like credential stores in the home folder WHEN a commit is asked THEN the token is in none of the CI source's output

### CIS-B20 The text of an answer holds job names and conclusions only

WHEN the CI source answers a pass or a fail THE CI source SHALL put in its `tail` and its `output` only the name of each job it read and that job's conclusion, one job to a line, and no line of a job's log, no token, no user name and no home path.

- GIVEN a run in which one job failed WHEN the answer is read THEN its text holds the name and conclusion of each job read and nothing else
- GIVEN a failing run whose log holds a token, a user name and a home path WHEN the answer is read THEN none of them is in it

### CIS-B21 The jobs it reads agree with the CI file

WHEN the repository's tests run THE repository SHALL fail them when a job of the CI file that runs `python -m pytest` is read by the CI source for no command, or when a job it reads for a command is no job of the CI file, and SHALL pass them otherwise.

- GIVEN a CI file with one more job that runs `python -m pytest` and a CI source unchanged WHEN the repository's tests run THEN one of them fails
- GIVEN a CI file whose suite job gains a Python version in its matrix and a CI source unchanged WHEN the repository's tests run THEN one of them fails
- GIVEN the CI file and the CI source as the repository holds them WHEN the repository's tests run THEN they pass

## Acceptance criteria

- CIS-AC1 (CIS-B1): The repository's file of commands at a commit holds one `outside_sources` entry that OCR-B1 accepts, whose `prefix` begins the words after the `cd` of every whole-suite command the file lists and whose `command` names a file the repository holds, and the engine selects that entry for each of those commands
- CIS-AC2 (CIS-B2, CIS-B4): With a stand-in for the code host and the remote, the last output line is one JSON object of the form of OCR-B9 that names the started commit and command for a pass, a fail, a host that cannot be reached and each word of CIS-B4's list; each fail-safe answer has `finished` false, `exit_code` null, an empty `output` and a `tail` equal to its word
- CIS-AC3 (CIS-B3): The engine's whole-suite command followed by a test file, by a selection and by an option, a command of another tool and an empty command are each answered `not a suite command` while the stand-in records no request; each whole-suite command of the repository's file is read from the CI
- CIS-AC4 (CIS-B5): With a stand-in that holds finished runs, a run from a push to the main branch and one from a manual dispatch, each with the commit as head, are read with no push and no request for a run; of two such runs the newer decides; a run of a pull request is not read
- CIS-AC5 (CIS-B6): With a stand-in that holds no run of the commit, and with one that holds only a run of a pull request, the CI source pushes one ref at the commit, asks for one run on that ref and answers from that run
- CIS-AC6 (CIS-B7): With a run in which the engine's jobs succeed, the site's job fails and a job of another kind fails, the engine's suite and a workflow package's suite are answered with `exit_code` 0 and the site's suite with 1
- CIS-AC7 (CIS-B8, CIS-B9, CIS-B10): A run in which every job of the command succeeded gives `exit_code` 0; one in which a job that runs only the command's tests failed gives 1; one in which a share of the engine's suite failed gives 1 for the engine's suite and `failure not attributable` for a workflow package's suite
- CIS-AC8 (CIS-B11): A commit whose CI workflow file differs from the base layout's by one character, and one whose file cannot be read, are answered `CI file differs` while the stand-in records no push and no request; a commit that leaves the file as it is and changes another file is read from the CI
- CIS-AC9 (CIS-B12): A run that was cancelled gives `run cancelled`, a run with no job of the command gives `job missing` and a run in which a job of the command was skipped gives `job skipped`
- CIS-AC10 (CIS-B13): With 20 seconds and a stand-in whose run never concludes, the CI source ends inside 20 seconds with `job still running` and the ref it made removed; with 20 seconds and a stand-in that starts no run it ends inside 20 seconds with `no answer in time`
- CIS-AC11 (CIS-B14): A run whose head differs from the commit, because the ref moved after the push, gives `other commit`, and a run whose head is the commit is answered from its jobs
- CIS-AC12 (CIS-B15, CIS-B16): With no code-host tool on the path and with a tool that refuses a request the word is `host unavailable`; with a repository that has no remote and with a remote that refuses the push the word is `not pushable`
- CIS-AC13 (CIS-B17, CIS-B18): After a pass, a fail, a wait that ends, a failed request after the push and a commit with a finished run, the stand-in's record holds no ref the CI source made, at most one run asked for, and no pull request, issue, comment, tag or release made
- CIS-AC14 (CIS-B19, CIS-B20): With a token written to files named like credential stores in the test's home folder and a stand-in run whose log holds a token, a user name and a home path, none of the three is in the CI source's output; the `tail` and `output` of a pass and of a fail hold only job names and conclusions; and the program's text names no credential file and no token variable
- CIS-AC15 (CIS-B21): A copy of the CI file with one more job that runs `python -m pytest`, one whose suite job gains a Python version in its matrix and one that drops a job the CI source reads each fail a test of the repository, and the CI file as the repository holds it passes
