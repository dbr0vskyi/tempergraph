# Text of a CI suite answer

## Purpose

The CI source ([CIS-B1](ci-suite-results.spec.md)) answers a whole-suite command with a pass or a fail of the form of [OCR-B9](outside-command-results.spec.md), and the `tail` and the `output` of that answer are one text. This spec owns what that text holds: a line for each job read, for a fail the lines that name the failing tests, the word for a failed job whose log yields none and the line that counts the tests named, which logs the CI source asks the code host for and how long one may be, and what the text never holds. A fail is written so that the repository's declared reading of failing tests (the `names` and the `pattern` of the `test_file_failures` entry for the command) finds in it what it finds in the output of a run of the command on the machine. Which run and which jobs are read, when the CI source answers and the fail-safe words are in the spec it depends on.

## Depends on

- `ci-suite-results.spec.md`: the CI source (CIS-B1), the jobs it reads (CIS-B7), a fail (CIS-B9), the end of its wait (CIS-B13)
- `outside-command-results.spec.md`: the form of the answer the text belongs to (OCR-B9)
- Outside: the code host's command-line tool, which gives the log of a job
- Outside: the repository's file of commands, whose `test_file_failures` entry for a command declares how the failing tests of an output are named and how the end of a failed run reads

## Does not own

- Which run is read, when the CI source answers, what a pass and a fail are and the fail-safe words: `ci-suite-results.spec.md`
- What the engine does with an answer and its text, and how it scrubs them: `outside-command-results.spec.md`

## Behaviours

### CSA-B1 A fail names its failing tests

WHEN the CI source answers a fail THE CI source SHALL write, after the lines of the jobs, one line for each failing test of the command's folder (an id that begins with no `/` and holds no `..` part) that the logs of the command's jobs that did not succeed name in the form the `names` of `test_file_failures` declares for the command, each test once at its first place in the order of the jobs' lines and then of the log.

- GIVEN two jobs that did not succeed, the first naming tests `a`, `b` and `c` and the second `c` and `d` WHEN the answer is read THEN after the job lines come four lines, for `a`, `b`, `c` and `d` in that order
- GIVEN a log that names a test whose id begins with `/`, one whose id holds a `..` part and one whose id is a path inside the command's folder WHEN the answer is read THEN only the last has a line

### CSA-B2 A line names the test as a run on the machine does

WHEN the CI source writes the line of a failing test THE CI source SHALL write the line of the log cut at the end of the test's id, with whatever the code host puts in front of a line of its log (a time stamp, for instance) and any colour code removed, so that the test has the name it has in the output of a run of the command on the machine.

- GIVEN a log line that a time stamp precedes and whose id is followed by an assertion text WHEN the answer is read THEN the text holds the words of that line up to the end of the id, and neither the time stamp nor the assertion text
- GIVEN a log line whose words a colour code surrounds WHEN the answer is read THEN the line written holds no colour code and the `names` that `test_file_failures` declares finds the same id in it

### CSA-B3 A failed job whose log yields no test says why

WHEN the log of a job that did not succeed is not given by the code host before the wait of [CIS-B13](ci-suite-results.spec.md) ends, is longer than 8 MiB (8,388,608 bytes) or holds no line that names a failing test THE CI source SHALL end the line of that job with the word `log unreadable`, `log too long` or `no failing test named` respectively, in parentheses.

- GIVEN a job that did not succeed whose log the code host refuses WHEN the answer is read THEN that job's line ends with `(log unreadable)` and the answer has `finished` true and `exit_code` 1
- GIVEN a log of 8,388,608 bytes that names a test and a log of 8,388,609 bytes WHEN the answers are read THEN the first is read, its test is named and its job's line has no word, and the line of the second ends with `(log too long)`
- GIVEN a log that holds no line that names a failing test WHEN the answer is read THEN that job's line ends with `(no failing test named)` and the answer is a fail

### CSA-B4 Only the logs of the failed jobs are asked for, once each

WHEN the CI source answers for a command THE CI source SHALL ask the code host at most once for the log of each job of the command that did not succeed and for no other log, so that a pass asks for none.

- GIVEN a run in which two jobs of the command failed, a job of another command failed and the others succeeded WHEN the command is asked THEN the code host is asked for the logs of the two jobs, once each, and for no other
- GIVEN a run in which every job of the command succeeded WHEN the command is asked THEN the code host is asked for no log
- GIVEN a job of the command whose log the code host refuses WHEN the command is asked THEN that request is not made a second time

### CIS-B20 The text of an answer holds no other line of a log

WHEN the CI source answers a pass or a fail THE CI source SHALL put in the `tail` and the `output` of its answer ([OCR-B9](outside-command-results.spec.md)) the name of each job it read and that job's conclusion, one job to a line, and besides them only the word of CSA-B3, the lines of CSA-B1 and the line of CIS-B26 where those behaviours give them, with no other line of a job's log, no token, no user name, no home path and no path outside the command's folder.

- GIVEN a run in which a job of the engine's suite failed and its log names a failing test WHEN the answer is read THEN its text holds the name and conclusion of each job read, the line of that test and the line of CIS-B26, and nothing else
- GIVEN a failing run whose log holds a token, a user name, a home path and an assertion text WHEN the answer is read THEN none of them is in it
- GIVEN a run in which every job of the command succeeded WHEN the answer is read THEN its text holds one line for each job read and nothing else

### CIS-B25 The jobs that did not succeed come last among the job lines of a fail

WHEN the CI source answers a fail THE CI source SHALL write the lines of the jobs that did not succeed after the lines of the jobs that did and before the lines of CSA-B1.

- GIVEN a fail in which the first job read failed and the others succeeded WHEN the answer is read THEN the last line of a job names the failed job and the lines of the failing tests follow it
- GIVEN a fail in which two jobs failed and one succeeded WHEN the answer is read THEN the lines of the two failed jobs follow the line of the other

### CIS-B26 A fail counts the tests it names

WHEN the CI source answers a fail THE CI source SHALL end its `tail` and its `output` with one line that the `pattern` of `test_file_failures` declared for the command finds and whose whole number is the number of failing tests the text names, when the log of every job that did not succeed named a failing test, and otherwise write no line that the pattern finds.

- GIVEN a fail in which two jobs did not succeed and their logs name five tests in all WHEN the answer is read THEN the last line of its `tail` is one that the pattern finds and its whole number is 5
- GIVEN a fail in which two jobs did not succeed and both logs name the same one test WHEN the answer is read THEN that whole number is 1 and the text holds one line for the test
- GIVEN a fail in which one job that did not succeed has a log that cannot be read and another such job named a test WHEN the answer is read THEN no line of its text is one that the pattern finds

## Acceptance criteria

- CSA-AC1 (CSA-B1): With a stand-in code host whose run has two jobs of the command that did not succeed, the first log naming tests `a`, `b` and `c` and the second `c` and `d`, the text of the answer holds after the job lines one line for each of the four, in the order a, b, c, d; a log that names tests with an id that begins with `/` or holds a `..` part adds no line for them
- CSA-AC2 (CSA-B2): A log line that a time stamp precedes and whose id is followed by an assertion text, and a log line whose words a colour code surrounds, are each written as the words up to the end of the id with no time stamp, colour code or assertion text, and the `names` that `test_file_failures` declares for the command finds in each written line the id it finds in the log line
- CSA-AC3 (CSA-B3): A job whose log the stand-in refuses, and a job whose log it gives only after the wait of CIS-B13 ends, each end with `(log unreadable)`; a log of 8,388,608 bytes is read and one of a byte more ends its job's line with `(log too long)`; a log with no line that names a failing test ends with `(no failing test named)`; each of these answers has `finished` true and `exit_code` 1
- CSA-AC4 (CSA-B4): The stand-in's record holds one request for the log of each job of the command that did not succeed, none for the log of any other job, none for a pass and no second request for a log it refused
- CSA-AC5 (CIS-B20): The text of a pass holds one line for each job read; the text of a fail holds those lines, the lines of CSA-B1, the words of CSA-B3 and the line of CIS-B26 and no other; with a log that holds a token, a user name, a home path and an assertion text none of the four is in the answer
- CSA-AC6 (CIS-B25): In the answer to a fail the lines of the jobs that did not succeed follow the lines of the jobs that did and come before the lines of the failing tests, also when the first job read is the one that failed
- CSA-AC7 (CIS-B26): For each whole-suite command the file of commands lists, the last line of the text of a fail whose failed jobs each named a test is one that the `pattern` of `test_file_failures` finds, and its whole number is the number of distinct tests named, a test named in two jobs counting once; a fail in which a failed job has a word of CSA-B3 holds no line that the pattern finds; a pass holds none
