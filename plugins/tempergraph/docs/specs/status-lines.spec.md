# Status lines

## Purpose

`status` can answer for several threads at once in one line each, so that a person or an agent who operates runs sees at a glance which threads run, wait or ended, what each has cost, where it is and what it waits for. This spec owns the line form of `status`, which adds to the forms that [CLI-B12](engine-cli.spec.md) states: the selectors it takes, when it is printed, the facts of a line, what a waiting thread waits for, the JSON document of the same facts, the options that choose the form, and the finished threads that a list leaves out. The status document and the detail document are owned by the specs named below and print as they do without the line form.

## Depends on

- `contracts.spec.md`: the thread states (CON-B12); a fact not recorded is never zero (CON-B1)
- `durability-and-resume.spec.md`: the status document (DUR-B11); a usage-limit pause (DUR-B13); a wait for the machine's turn (DUR-B21)
- `engine-cli.spec.md`: read-only verbs (CLI-B8); a selector that names no thread (CLI-B29)
- `local-observability-store.spec.md`: the short record (LOS-B23, LOS-B24)
- `outside-result-reading.spec.md`: a wait for an outside result on the status row (ORD-B3)
- `run-detail-document.spec.md`: units, visits and attempts (RDD-B9)
- `stop-document.spec.md`: the exit reason (STD-B6)

## Does not own

- The status document and its fields: `durability-and-resume.spec.md`
- The detail document of one thread: `run-detail-document.spec.md`
- What a read of every thread opens for a finished thread: `local-observability-store.spec.md`
- Which verbs are read-only and how a selector that names no thread is refused: `engine-cli.spec.md`

## Behaviours

### STL-B1 One line for each thread of several selectors

WHEN `status` is given more than one selector and no `--full` THE engine CLI SHALL print one line for each thread the selectors select, in the order of the selectors, a thread that two selectors select once.

- GIVEN the selectors `w/a` and `w/b` WHEN `status w/a w/b` runs THEN it prints two lines, the first for `w/a`
- GIVEN the selectors `w/a` and the alias of `w/a` WHEN `status` runs with both THEN it prints one line for `w/a`

### STL-B2 The default form

WHEN `status` is given at most one selector and none of `--short`, `--full`, `--json` and `--detail` THE engine CLI SHALL print the lines when standard output is a terminal and the status document ([DUR-B11](durability-and-resume.spec.md)) when it is not.

- GIVEN a thread and standard output that is a terminal WHEN `status <thread>` runs THEN it prints one line
- GIVEN the same thread and standard output that is a file or a pipe WHEN `status <thread>` runs THEN it prints the status document
- GIVEN standard output that is a terminal WHEN `status <thread> --json` runs THEN it prints the status document

### STL-B3 Options that choose the form

WHEN `--short` or `--full` is given THE engine CLI SHALL print the line form, or the status document with every field of every row, whatever the number of selectors and whether standard output is a terminal.

- GIVEN a pipe as standard output WHEN `status <thread> --short` runs THEN it prints one line
- GIVEN two selectors and a terminal WHEN `status --full w/a w/b` runs THEN it prints the status document with two rows

### STL-B4 The facts of a line

WHEN the line form is printed THE engine CLI SHALL give each thread one line of its thread id and the facts `state` ([CON-B12](contracts.spec.md), or `unreadable`), `exit` ([STD-B6](stop-document.spec.md)), `cost`, `unit`, `visit` and `attempt` of its newest attempt ([RDD-B9](run-detail-document.spec.md)), `last` (the kind of its newest run-log record) and `age_s` (whole seconds since that record), each as `name=value` and a fact not recorded as `-` ([CON-B1](contracts.spec.md)).

- GIVEN a running thread at attempt 2 of the first visit of unit `a`, with 1.20 reported and a newest record `attempt_start` written 30 s ago WHEN its line is printed THEN it holds `state=running`, `cost=1.20`, `unit=a`, `visit=1`, `attempt=2`, `last=attempt_start` and `age_s=30`
- GIVEN a thread that reported no cost and estimated 0.80 WHEN its line is printed THEN it holds `cost=~0.80`, and `cost=-` when it has neither figure
- GIVEN a thread with no recorded exit and one whose checkpoint cannot be read WHEN their lines are printed THEN the first holds `exit=-` and the second `state=unreadable`

### STL-B5 What a paused thread waits for

WHEN a thread is paused THE line SHALL end with `waits=person:<pause kind>` for a pause that a person answers or `waits=usage_limit:<instant>` for a pause for a usage limit ([DUR-B13](durability-and-resume.spec.md)), the instant being `-` when none was reported.

- GIVEN a thread paused at an approval WHEN its line is printed THEN it ends with `waits=person:approval`
- GIVEN a thread paused for a usage limit that resets at a reported instant WHEN its line is printed THEN it ends with `waits=usage_limit:` and that instant
- GIVEN a thread paused for a usage limit with no reported instant WHEN its line is printed THEN it ends with `waits=usage_limit:-`

### STL-B11 What a running thread waits for

WHEN a running thread waits for the machine's turn ([DUR-B21](durability-and-resume.spec.md)) or for a call to an outside source that has not ended ([ORD-B3](outside-result-reading.spec.md)) THE line SHALL end with `waits=turn:<place>:<holder>` or `waits=outside:<source>`.

- GIVEN a thread whose long command waits at place 2 behind the thread `w/h` WHEN its line is printed THEN it ends with `waits=turn:2:w/h`
- GIVEN a thread whose check has asked the source `elsewhere` and has no answer yet WHEN its line is printed THEN it ends with `waits=outside:elsewhere`
- GIVEN a running thread that waits for neither WHEN its line is printed THEN it holds no `waits`

### STL-B6 The JSON document of the lines

WHEN `--json` is given and the line form is chosen, by `--short` or by more than one selector, THE engine CLI SHALL print one JSON document with `schema_version`, `threads` (one object for each thread, holding `thread_id` and the facts of STL-B4, STL-B5 and STL-B11 under the names `state`, `exit`, `cost`, `unit`, `visit`, `attempt`, `last`, `age_s` and `waits`) and `left_out` (STL-B8), and no other fact of the status row.

- GIVEN two threads WHEN `status w/a w/b --json` runs THEN the document's first key is `schema_version` and `threads` holds two objects with those keys
- GIVEN a thread that reported 1.20 and estimated 1.50 WHEN it is printed THEN its `cost` holds `reported` 1.20 and `estimated` 1.50 as the status row does
- GIVEN a fact not recorded WHEN it is printed THEN its key holds null

### STL-B7 A selector that selects no thread among several

WHEN `status` is given several selectors and some select no thread THE engine CLI SHALL print the lines of the threads the others select, name each selector that selects none as [CLI-B29](engine-cli.spec.md) says, and exit 2.

- GIVEN the selectors `w/a` and `nosuch` WHEN `status w/a nosuch` runs THEN it prints the line of `w/a`, names `nosuch` on standard error and exits 2
- GIVEN the selectors `nosuch` and `other` WHEN it runs THEN it prints no line, names both and exits 2

### STL-B8 Finished threads are left out of a list

WHEN the line form lists the threads of one workflow or of every workflow THE engine CLI SHALL leave out each thread whose state is `finished` and print one line that gives their number and names `--finished`, the option that lists them, never leaving out a thread that a selector names by its thread id or alias.

- GIVEN a state root of five finished threads and two others WHEN `status --short` runs THEN it prints two lines and one line that says five finished threads are left out and names `--finished`
- GIVEN the same state root WHEN `status --short --json` runs THEN `left_out` holds `finished` 5 and `option` `--finished`
- GIVEN a finished thread WHEN `status <thread> --short` runs THEN its line is printed and no thread is left out

### STL-B9 The option that lists finished threads

WHEN `--finished` is given with the line form THE engine CLI SHALL list the threads whose state is `finished` with the others and print no line about threads left out.

- GIVEN the state root of STL-B8 WHEN `status --short --finished` runs THEN it prints seven lines and no left-out line

### STL-B10 Options that choose different forms are refused

WHEN `--short` and `--full`, or either of them and `--detail`, are given together THE engine CLI SHALL exit 2 naming both options, before it reads any thread.

- GIVEN `--short` and `--full` WHEN `status <thread>` runs THEN it exits 2 naming both and the state root is unchanged
- GIVEN `--short` and `--detail` WHEN `status <thread>` runs THEN it exits 2 naming both

## Acceptance criteria

- STL-AC1 (STL-B1, STL-B2, STL-B3, STL-B10): On a fixture state root of three threads, `status` with two or three selectors prints one line for each, in order, once for a thread two selectors name; with one selector it prints one line on a stubbed terminal and the status document on a pipe, with `--short` a line and with `--full` the status document on either, and `--short --full` and `--short --detail` exit 2 naming both options
- STL-AC2 (STL-B4): Fixture threads that are running, paused at a gate, paused for a usage limit, stopped, unfinished, finished and unreadable print lines whose `state`, `exit`, `cost`, `unit`, `visit`, `attempt`, `last` and `age_s` equal the facts of their status rows and run logs, a finished thread prints the same line whether its short record is current ([LOS-B24](local-observability-store.spec.md)) or missing, and a fact not recorded prints as `-`, never as 0
- STL-AC3 (STL-B5, STL-B11): Fixture threads that wait for an approval, for a usage limit, for the machine's turn behind a holder with two other threads waiting, and for an outside source, print each its `waits` as STL-B5 and STL-B11 say, and a thread that waits for none prints none
- STL-AC4 (STL-B6): `--json` with `--short` or with several selectors prints one document whose first key is `schema_version`, whose `threads` hold, for each fixture thread, the same facts as its text line, and which holds no key of the status row beyond them
- STL-AC5 (STL-B7): `status` with a selector that selects no fixture thread among selectors that select two prints the two lines, names the unknown selector and exits 2, and leaves the state root's hash unchanged
- STL-AC6 (STL-B8, STL-B9): On a fixture state root of five finished threads and two others, the line form prints two lines and a line that gives 5 and names `--finished`, with `--finished` it prints seven lines and no such line, and a finished thread named by its thread id or its alias is always printed
