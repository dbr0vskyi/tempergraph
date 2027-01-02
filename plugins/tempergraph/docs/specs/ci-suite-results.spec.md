# Suite results from the repository's CI

## Purpose

A command that runs a whole test suite (the engine's, the site's or a workflow package's, as the repository's file of commands lists them) takes its result from the repository's CI through one outside source ([OCR-B1](outside-command-results.spec.md)): a program of the repository, called the CI source here. It answers for exactly the commit it is started with, from a run of the CI on that commit, so that a run does not hold the machine's turn for a suite the CI has run or can run. A run or a job has ended when the code host gives it a conclusion; the jobs of a command are the jobs of the CI's workflow that run that command, or a share of its tests, in its folder; a run is ready for a command when it has ended or lists every job of the command with each of them ended, and the CI source answers from a ready run whatever the run's other jobs are doing. This spec owns the declaration of that one source, which commands it answers, the jobs it reads for each and the order in which what it finds decides its answer, when it answers, what it asks of the code host when the CI holds no run of the commit, its answers (a pass, a fail, and the fail-safe answers that leave the command to the machine, each with a word of a closed list), what it leaves on the code host, and the agreement of the jobs it reads with the CI file and the file of commands. What a source is started with, how an answer is tied to the tree and used, the seconds a source may take and the folder it starts in are in the specs it depends on. Operators and the people who read a run's check depend on it.

## Depends on

- `outside-command-results.spec.md`: the declaration of a source (OCR-B1), what a source is started with (OCR-B8), the answer form (OCR-B9), the fallback to the machine (OCR-B13), what came of a source (OCR-B16)
- `outside-source-origin.spec.md`: the base layout a source starts in (OSO-B8)
- `ci-package-suite-jobs.spec.md`: how the CI runs a workflow package's command (CPJ-B1)
- Outside: git, which holds the commit and its files, and takes the push at the repository's own address
- Outside: the code host's command-line tool, which lists and starts runs of the CI and reads their jobs
- Outside: the repository's CI workflow file and the code host's CI service, which runs it on a push, a pull request or a manual dispatch

## Does not own

- What a source is started with, what it answers, the tie of an answer to the tree and the fallback to a run on the machine: `outside-command-results.spec.md`
- Where a source's declaration and program are read from and the base layout it starts in: `outside-source-origin.spec.md`
- What a CI job of a workflow package's command runs and that these jobs agree with the file of commands: `ci-package-suite-jobs.spec.md`
- What the text of a pass or a fail holds, the lines that name the failing tests, the words for a failed job whose log yields none and the logs read for them: `ci-suite-answer-text.spec.md`

## Behaviours

### CIS-B1 The declaration holds one source for the whole-suite commands

WHEN the repository's file of commands is read THE declaration SHALL hold one outside source, whose program is the CI source and whose `prefix` is the words that every whole-suite command has after its `cd`, and no other outside source.

- GIVEN the repository's file at a commit WHEN its `outside_sources` list is read THEN it holds one entry that [OCR-B1](outside-command-results.spec.md) accepts and whose `command` names a file of the repository
- GIVEN that entry WHEN the engine selects a source for the engine's suite, for a workflow package's suite and for the site's suite THEN it selects the same entry for all three

### CIS-B2 An answer is the last line of the output and names the commit and the command asked

WHEN the CI source gives an answer THE CI source SHALL end with the exit code 0, the last line of its output that is not blank being one answer of the form of [OCR-B9](outside-command-results.spec.md) whose `commit` and `command` are the commit and the command it was started with ([OCR-B8](outside-command-results.spec.md)), whatever it answered.

- GIVEN a started command and commit WHEN it answers a pass, a fail or a fail-safe answer THEN each answer's `commit` and `command` are those it was started with and its exit code is 0
- GIVEN a code host that cannot be reached WHEN the CI source answers THEN its last line is such an answer and its exit code is 0

### CIS-B3 A command that is not a whole suite is left to the machine

WHEN the command it was started with is not, word for word, a whole-suite command of the repository that the CI runs as the machine runs it (the engine's, the site's and, as [CPJ-B1](ci-package-suite-jobs.spec.md) says, each workflow package's that the file of commands lists) THE CI source SHALL answer fail-safe with the word `not a suite command` and make no request of the code host or of the remote.

- GIVEN the engine's whole-suite command, or a listed one of a workflow package, WHEN it is asked THEN the CI is read
- GIVEN such a command followed by a test file, a selection or an option, or a command of another tool WHEN it is asked THEN the word is `not a suite command` and no request is made

### CIS-B4 A fail-safe answer leaves the command to the machine

WHEN the CI source cannot read a pass or a fail for the command from a run of the CI on the commit THE CI source SHALL answer with `finished` false, `exit_code` null, an empty `output` and as `tail` one word of this list and no other text: `not a suite command`, `CI file differs`, `not pushable`, `host unavailable`, `no answer in time`, `job still running`, `run cancelled`, `job missing`, `job skipped`, `other commit`, `failure not attributable`.

- GIVEN any case of this spec that names a word WHEN it occurs THEN `finished` is false, `exit_code` is null, `output` is empty and `tail` is that word
- GIVEN a fail-safe answer WHEN the engine reads it THEN the call is `not finished` ([OCR-B16](outside-command-results.spec.md)) and the command runs on the machine ([OCR-B13](outside-command-results.spec.md))

### CIS-B5 A run of the commit that is ready is read, and nothing is pushed

WHEN the CI holds a run of its workflow that is ready for the command, whose head is the commit and whose event is a push or a manual dispatch THE CI source SHALL answer from the one of such runs that was created last, pushing no ref and asking for no run.

- GIVEN an ended run from a push to the main branch WHEN the commit is asked THEN the answer comes from it and the remote's refs are as they were
- GIVEN two such runs, the one created earlier failed and the one created later passed WHEN the commit is asked THEN the answer comes from the later
- GIVEN an ended run of a pull request whose head is the commit and no other run WHEN the commit is asked THEN that run is not read

### CIS-B6 A commit with no such run is run by the CI on a ref

WHEN the CI holds no run that CIS-B5 reads THE CI source SHALL answer from a run that it asks for, once that run is ready for the command, by pushing to one of the repository's own addresses (an HTTPS and an SSH address fixed in the program, tried in that order, the first at which a dry-run push is taken; never read from a remote, the environment or the repository's git configuration) one ref that names the commit and requesting a manual run of the CI's workflow on that ref.

- GIVEN no run of the commit WHEN it is asked THEN the remote holds one new ref at the commit, the CI holds one manual run on that ref and the answer comes from that run
- GIVEN only a run of a pull request on the commit WHEN it is asked THEN the same holds
- GIVEN only a run of the commit that is not ready for the command (a push or a manual dispatch) WHEN it is asked THEN the CI source waits for that run within its seconds, asks for no other, pushes no ref and cancels nothing; when the wait ends the word is `job still running`
- GIVEN a run the CI source asked for that is not ready for the command when the wait ends WHEN it ends THEN it cancels that run, and no other, and removes its ref

### CIS-B27 A command is answered when its own jobs have ended

WHEN a run of the commit, of a push or a manual dispatch, has not ended and is ready for the asked command THE CI source SHALL answer from that run at once, whatever the run's other jobs are doing.

- GIVEN a run that lists every job of the engine's suite, each ended, and a job of another command still working WHEN the engine's suite is asked THEN the answer is given at once, a pass or a fail as those jobs decide (CIS-B8, CIS-B9)
- GIVEN a run in which every job of the command but one has ended and that one still works WHEN the command is asked THEN the CI source waits for that job and, when the wait ends first, the word is `job still running`
- GIVEN a run that has not ended and lists all but one of the command's jobs, the listed ones having ended, WHEN the command is asked THEN the CI source waits and does not answer `job missing` (CIS-B22)

### CIS-B28 A run it asked for is left to end

WHEN the CI source answers from a run that it asked for and that has not ended THE CI source SHALL cancel no run, so that the run goes on to its end.

- GIVEN a run the CI source asked for in which the jobs of the command have ended and another job still works WHEN it answers THEN the code host records no cancellation of any run and the remote holds no ref the CI source made
- GIVEN that run left to end and another command of the same commit asked next WHEN it is asked THEN the CI source reads that run and asks for no other (CIS-B5, CIS-B6)
- GIVEN a run the CI source asked for that is not ready for the command when the wait ends WHEN it ends THEN it cancels that run (CIS-B6)

### CIS-B7 A command is answered from the jobs that run it

WHEN the CI source reads a run for a whole-suite command THE CI source SHALL answer from the jobs of the CI's workflow that run that command, or a share of its tests, in its folder, and from no other job of the run, one that runs the command's tests inside another command included.

- GIVEN a run in which the engine's suite jobs succeeded and the site's job failed WHEN each of the two suites is asked THEN the engine's answer is a pass and the site's is a fail
- GIVEN a run in which every job of a package's command succeeded and a job of the engine's suite, which runs that package's tests too, failed WHEN the package's command is asked THEN the answer is a pass
- GIVEN a run in which a job that runs no suite failed WHEN a whole-suite command is asked THEN that job is not read

### CIS-B8 A pass

WHEN the CI source reads a run ready for the command and every job of the command ended in success THE CI source SHALL answer with `finished` true and `exit_code` 0.

- GIVEN every job that runs the engine's suite succeeded WHEN the engine's suite is asked THEN `exit_code` is 0
- GIVEN a job that runs the tests of command a and of command b, and every other job of both commands, succeeded WHEN a is asked and b is asked THEN each answer has `exit_code` 0
- GIVEN the site's job succeeded and an engine job failed WHEN the site's suite is asked THEN `exit_code` is 0

### CIS-B9 A fail

WHEN the CI source reads a run ready for the command, a job of the command ended in a way other than success, cancellation or a skip, and every such job runs tests of that command alone, THE CI source SHALL answer with `finished` true and `exit_code` 1.

- GIVEN one of the jobs that run the engine's suite failed and the others succeeded WHEN the engine's suite is asked THEN `exit_code` is 1
- GIVEN the site's job failed WHEN the site's suite is asked THEN `exit_code` is 1

### CIS-B10 A failure that is not the command's alone is not attributed

WHEN the CI source reads a run ready for the command and a job of the command ended in a way other than success, cancellation or a skip and runs tests outside the command too THE CI source SHALL answer fail-safe with the word `failure not attributable`.

- GIVEN a job that runs the tests of command a and tests that are not a's, and that failed WHEN a is asked THEN the word is `failure not attributable`
- GIVEN the same job succeeded and every other job of a succeeded WHEN a is asked THEN the answer is a pass (CIS-B8)

### CIS-B11 A CI file that is not the base layout's is not trusted

WHEN the command is a whole-suite command and the CI workflow file at the commit cannot be read or does not hold, byte for byte, the bytes of that file in the base layout ([OSO-B8](outside-source-origin.spec.md)) THE CI source SHALL answer fail-safe with the word `CI file differs`, reading no run, pushing no ref and asking the CI for nothing.

- GIVEN a commit whose workflow file differs from the base layout's by one character WHEN it is asked THEN the word is `CI file differs` and the remote's refs are as they were
- GIVEN a commit that changes other files and leaves the workflow file as the base layout has it WHEN it is asked THEN the CI is read
- GIVEN a commit whose workflow file differs from the base layout's and an ended run of that commit WHEN it is asked THEN the word is `CI file differs`

### CIS-B12 A run or a job that was cancelled

WHEN the CI source reads a run ready for the command that was cancelled or in which a job of the command was cancelled THE CI source SHALL answer fail-safe with the word `run cancelled`.

- GIVEN a run that was cancelled WHEN it is read THEN the word is `run cancelled`
- GIVEN a run that was not cancelled in which one job of the command was cancelled WHEN it is read THEN the word is `run cancelled`
- GIVEN a run that was cancelled after every job of the command had succeeded WHEN it is read THEN the word is `run cancelled`

### CIS-B22 A job that is absent

WHEN the run the CI source reads has ended and does not list a job of the command THE CI source SHALL answer fail-safe with the word `job missing`.

- GIVEN a run that has ended and lists no job of the command WHEN it is read THEN the word is `job missing`
- GIVEN a run that has ended and lists all but one of the jobs of the command, the others having succeeded, WHEN it is read THEN the word is `job missing`

### CIS-B23 A job that was skipped

WHEN the CI source reads a run ready for the command in which a job of the command was skipped THE CI source SHALL answer fail-safe with the word `job skipped`.

- GIVEN a run in which a job of the command was skipped and the others succeeded WHEN it is read THEN the word is `job skipped`
- GIVEN a run in which only a job that is no job of the command was skipped and every job of the command succeeded WHEN it is read THEN the answer is a pass

### CIS-B24 When several conditions hold, the first in a fixed order decides

WHEN more than one of the conditions of CIS-B3, CIS-B8, CIS-B9, CIS-B10, CIS-B11, CIS-B12, CIS-B14, CIS-B22 and CIS-B23 holds THE CI source SHALL answer for the first that applies of: `not a suite command`, `CI file differs`, `other commit`, `run cancelled`, `job missing`, `job skipped`, `failure not attributable`, a fail, a pass.

- GIVEN a run in which one job of the command failed and another job of the command was skipped WHEN it is read THEN the word is `job skipped`
- GIVEN a run whose head is another commit and that was cancelled WHEN it is read THEN the word is `other commit`
- GIVEN a commit whose workflow file is not the base layout's and an ended run of it in which every job of the command succeeded WHEN it is asked THEN the word is `CI file differs`

### CIS-B13 The wait ends inside the seconds the CI source was started with

WHEN no run that the CI source reads is ready for the command at the moment it must stop waiting so as to end inside the seconds it was started with ([OCR-B8](outside-command-results.spec.md)) THE CI source SHALL end inside those seconds, answering fail-safe with the word `job still running` when the code host lists a run it asked for and with the word `no answer in time` when it lists none.

- GIVEN 20 seconds and a run, asked for, in which a job of the command does not end WHEN the commit is asked THEN the CI source ends inside 20 seconds with `job still running` and the ref it made is gone
- GIVEN 20 seconds and a CI that starts no run WHEN the commit is asked THEN it ends inside 20 seconds with `no answer in time`

### CIS-B14 A run of another commit is not read

WHEN the run that the CI source asked for has a head that is not the commit THE CI source SHALL answer fail-safe with the word `other commit`.

- GIVEN a ref that moved to another commit after the push WHEN the run on it is read THEN the word is `other commit`
- GIVEN a run whose head is the commit WHEN it is read THEN the answer comes from its jobs

### CIS-B15 A code host that cannot answer leaves the command to the machine

WHEN the code host's command-line tool is missing, or a call of it ends with a non-zero exit code, THE CI source SHALL answer fail-safe with the word `host unavailable`.

- GIVEN a machine with no such tool WHEN a whole-suite command is asked THEN the word is `host unavailable`
- GIVEN a tool that refuses a request WHEN a whole-suite command is asked THEN the word is `host unavailable`
- GIVEN a machine with no such tool and a repository with no remote WHEN a whole-suite command is asked THEN the word is `host unavailable`

### CIS-B16 A commit that cannot be pushed leaves the command to the machine

WHEN the CI holds no run that CIS-B5 reads and the ref cannot be pushed (no address takes the push, the ref's name is taken, or the push fails), THE CI source SHALL answer fail-safe with the word `not pushable`.

- GIVEN a repository with no remote and no run of the commit WHEN it is asked THEN the word is `not pushable`
- GIVEN a remote that refuses the push WHEN it is asked THEN the word is `not pushable`

### CIS-B17 A ref it made is removed

WHEN the CI source has made a ref on the remote THE CI source SHALL remove that ref before it ends, whether it ends with an answer, with the wait over or after a request failed.

- GIVEN a run that passes WHEN the CI source ends THEN the remote holds no ref the CI source made
- GIVEN a tool that fails after the push, and a wait that ends with the run not ended WHEN the CI source ends THEN the remote holds no ref it made

### CIS-B18 One ref and one run are all it asks of the code host

WHEN the CI source ends THE CI source SHALL have made on the code host no change other than one ref that names the commit, removed before it ended, and one request for a run of the CI's workflow on that ref: no pull request, issue, comment, tag or release and no other ref.

- GIVEN a code host that records every change WHEN a commit with no run is asked and its run passes THEN the changes are one ref made, one run asked for and that ref removed
- GIVEN a commit with an ended run WHEN it is asked THEN the code host records no change

### CIS-B19 It holds no credentials of its own

WHEN the CI source reaches the code host or the remote THE CI source SHALL do so only through the code host's command-line tool, naming the repository on every call, and through git run in a repository of its own that holds no configuration a step can write, with the machine's own sign-in, reading no file of credentials and printing no token; it SHALL read a run only when the run's address is in that repository.

- GIVEN a tool and a machine that hold the sign-in WHEN a commit is asked THEN the CI is reached with no credential handed to the CI source
- GIVEN a remote, an address rewrite, an ssh command, a credential helper, a monitor program and a hook folder written into the repository's configuration WHEN a commit is asked THEN none of them is read or run and the push goes to the repository's own address
- GIVEN a run whose address is in another repository WHEN it is read THEN it is not used
- GIVEN a token written to files named like credential stores in the home folder WHEN a commit is asked THEN the token is in none of the CI source's output

### CIS-B21 The jobs it reads agree with the CI file

WHEN the repository's tests run THE repository SHALL fail them when a job of the CI file that runs `python -m pytest` is read by the CI source for no command, when a job the CI source reads is not a job of the CI file, or when the CI source reads jobs for a command that the file of commands does not list, a job being named as the code host names it.

- GIVEN a CI file in which one more job runs `python -m pytest`, as a new job or through one more matrix value, and a CI source unchanged WHEN the repository's tests run THEN one of them fails
- GIVEN a command that the CI source reads jobs for and that the file of commands does not list WHEN the repository's tests run THEN one of them fails
- GIVEN the CI file, the CI source and the file of commands as the repository holds them WHEN the repository's tests run THEN they pass

## Acceptance criteria

- CIS-AC1 (CIS-B1): The repository's file of commands at a commit holds one `outside_sources` entry that OCR-B1 accepts, whose `prefix` begins the words after the `cd` of every whole-suite command the file lists and whose `command` names a file the repository holds, and the engine selects that entry for each of those commands
- CIS-AC2 (CIS-B2, CIS-B4): With a stand-in for the code host and the remote, the last output line is one JSON object of the form of OCR-B9 that names the started commit and command, and the exit code is 0, for a pass, a fail, a host that cannot be reached and each word of CIS-B4's list; each fail-safe answer has `finished` false, `exit_code` null, an empty `output` and a `tail` equal to its word
- CIS-AC3 (CIS-B3): The engine's whole-suite command followed by a test file, by a selection and by an option, a command of another tool and an empty command are each answered `not a suite command` while the stand-in records no request; the engine's, the site's and each listed workflow package's whole-suite commands are read from the CI
- CIS-AC4 (CIS-B5): With a stand-in that holds ended runs, a run from a push to the main branch and one from a manual dispatch, each with the commit as head, are read with no push and no request for a run; of two such runs the one created later decides; a run of a pull request is not read
- CIS-AC5 (CIS-B6): With a stand-in that holds no run of the commit, with one that holds only a run of a pull request and with one that holds only a run of a pull request, the CI source pushes one ref at the commit, asks for one run on that ref and answers from that run
- CIS-AC6 (CIS-B7): With a run in which the engine's suite jobs succeed and the site's job and a job that runs no suite fail, the engine's suite is answered with `exit_code` 0 and the site's with 1; with a run in which a job of the engine's suite fails and the jobs of a package's command succeed, the package's command is answered with 0
- CIS-AC7 (CIS-B8, CIS-B9, CIS-B10): A run in which every job of the command succeeded gives `exit_code` 0; one in which a job that runs only the command's tests failed gives 1; one in which a job that also runs tests outside the command failed gives `failure not attributable`, and the same run with that job succeeded gives 0
- CIS-AC8 (CIS-B11): A commit whose CI workflow file differs from the base layout's by one character, one whose file cannot be read and one whose file differs and which has an ended run are each answered `CI file differs` while the stand-in records no push and no request; a commit that leaves the file as it is and changes another file is read from the CI
- CIS-AC9 (CIS-B12, CIS-B22, CIS-B23): A run that was cancelled and one in which only a job of the command was cancelled give `run cancelled`; an ended run that lists no job of the command and one that lists all but one give `job missing`; a run in which a job of the command was skipped gives `job skipped` and one in which only a job of another command was skipped gives a pass
- CIS-AC10 (CIS-B13): With 20 seconds and a stand-in in which a job of the command never ends, the CI source ends inside 20 seconds with `job still running` and the ref it made removed; with 20 seconds and a stand-in that starts no run it ends inside 20 seconds with `no answer in time`
- CIS-AC11 (CIS-B14): A run whose head differs from the commit, because the ref moved after the push, gives `other commit`, and a run whose head is the commit is answered from its jobs
- CIS-AC12 (CIS-B15, CIS-B16): With no code-host tool on the path, with no such tool and no remote, and with a tool that refuses a request the word is `host unavailable`; with a repository that has no remote and with a remote that refuses the push the word is `not pushable`
- CIS-AC13 (CIS-B17, CIS-B18): After a pass, a fail, a wait that ends, a failed request after the push and a commit with an ended run, the stand-in's record holds no ref the CI source made, at most one run asked for, and no pull request, issue, comment, tag or release made
- CIS-AC14 (CIS-B19): With a token written to files named like credential stores in the test's home folder and a stand-in run whose log holds a token, a user name and a home path, none of the three is in the CI source's output, and the program's text names no credential file and no token variable
- CIS-AC15 (CIS-B21): A copy of the CI file with one more job that runs `python -m pytest`, one in which such a job gains a matrix value that adds jobs, one that drops a job the CI source reads and a file of commands that lacks a command the CI source reads jobs for each fail a test of the repository, and the repository as it is passes
- CIS-AC16 (CIS-B24): A run in which a job of the command failed and another job of the command was skipped gives `job skipped`; a cancelled run that lacks a job of the command gives `run cancelled`; a cancelled run whose head is another commit gives `other commit`; a commit whose workflow file is not the base layout's, with an ended run of it in which every job of the command succeeded, gives `CI file differs`; a command that is not a whole-suite command, asked at such a commit, gives `not a suite command`
- CIS-AC18 (CIS-B4, CIS-B8, CIS-B9): For each workflow package's command the file of commands lists, a stand-in run gives `exit_code` 0 when all its jobs succeeded and 1 when one failed, and the command is answered with each word of CIS-B4's list but `failure not attributable` in a case that names it
- CIS-AC20 (CIS-B27): With a stand-in whose run has not ended and lists every job of a command with each ended, while a job of another command still works, the command is answered at once, with `exit_code` 0 when those jobs succeeded and 1 when one failed; with one job of the command still working the CI source waits and, when the wait ends, answers `job still running`; with a run that has not ended and lists all but one of the command's jobs it answers `job still running` and not `job missing`
- CIS-AC21 (CIS-B28): After an answer from a run the CI source asked for that had not ended, the stand-in's record holds no cancellation of any run and no ref the CI source made, and a later ask for another command of the same commit reads that run and asks for no other; a run it asked for that is not ready for the command when the wait ends is cancelled, and no other run is
