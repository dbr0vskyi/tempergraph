# Published run rows

## Purpose

What the run statistics aggregate takes from the rows an operator publishes for their runs: one row for each segment of a thread that ended, one line of a rows file on a branch of a repository. This spec states the facts the aggregator reads from a row, how it tells one segment from another, and what it refuses. The program that publishes the rows is outside this repository and its allow-list decides which fields a row may hold; the aggregator reads a fixed set of facts and nothing else, and guesses no fact a row does not give. A segment is the stretch of a thread's run from a start or a resume to the exit that ended it. A step is a unit of a workflow as the rows name it. A build is one run of the aggregator over a set of rows.

## Depends on

- `run-events.spec.md`: how segments are numbered (EVT-B9)
- `gate-and-human.spec.md`: a decision at a pause (HUM-B19)
- Outside: the rows file and the program that publishes it, whose allow-list decides which fields a row holds

## Does not own

- What a sink row holds, how its identifiers are hashed and how the engine's `stats` verb reads sink rows, repeated row ids and rows of a newer schema included: `central-run-stats.spec.md`
- What the aggregator counts from the facts of a row, and the file it writes: `run-statistics-aggregate.spec.md`

## Behaviours

### PRR-B1 Rows come from a file or a checkout

WHEN the aggregator is given a rows file, or a checkout of the branch the rows are published on, THE aggregator SHALL read the rows of that file, or of the checkout's file `accumulated/runs.jsonl`, one row to a line.

- GIVEN a rows file of three lines WHEN the aggregator is given it THEN it reads three rows
- GIVEN a checkout whose `accumulated/runs.jsonl` holds three lines WHEN the aggregator is given the checkout THEN it reads the same three rows

### PRR-B2 The facts a row gives

WHEN the aggregator reads a row THE aggregator SHALL take from it its schema version, machine, thread id, segment number, engine version, workflow version, end time and exit code, and the exit reason when the code is 4; the decision at a pause that started its segment, when one did, with its cause, its step and its caller's kind; the steps its segment reached, with their counters as they stand when it ends; and its cost and its running time.

- GIVEN a row of a segment that a decision at a pause ([HUM-B19](gate-and-human.spec.md)) started WHEN the aggregator reads it THEN it takes the decision, its cause, its step and its caller's kind
- GIVEN a row of a thread's first segment, which no decision started WHEN the aggregator reads it THEN the row gives no decision and is not refused

### PRR-B3 Fields outside those facts are not read

WHEN a row holds a field other than the facts of PRR-B2 THE aggregator SHALL read the row without it, so that its value reaches no figure and no string of the file the aggregator writes.

- GIVEN a row with an extra field holding a marker value WHEN the aggregator builds the file THEN the marker is in no string of the file
- GIVEN the same rows with and without the extra field WHEN the aggregator builds the file THEN the two files hold the same bytes

### PRR-B4 One machine, thread and segment is one segment

WHEN rows hold the same machine, thread id and segment number ([EVT-B9](run-events.spec.md)) and agree in every fact the aggregator reads THE aggregator SHALL count them as one segment.

- GIVEN a row published twice WHEN the aggregator counts segments THEN it counts one
- GIVEN one thread id and one segment number on two machines WHEN the aggregator counts segments THEN it counts two
- GIVEN segment numbers 0 and 1 of one thread on one machine WHEN the aggregator counts segments THEN it counts two

### PRR-B5 Copies that differ are refused

WHEN rows hold the same machine, thread id and segment number and differ in a fact the aggregator reads THE aggregator SHALL refuse the build.

- GIVEN two rows of one segment that differ in their end time WHEN the aggregator is given them THEN it refuses and names the segment and the fact
- GIVEN the same two rows made equal WHEN the aggregator is given them THEN it counts one segment

### PRR-B6 A schema version the aggregator does not know is refused

WHEN a row's schema version is not one the aggregator knows, which is 1, THE aggregator SHALL refuse the build, whatever else the row holds.

- GIVEN a row of schema version 2 WHEN the aggregator is given it THEN it refuses and names the row and the schema version
- GIVEN rows of schema version 1 WHEN the aggregator is given them THEN it reads them

### PRR-B7 A row without a fact is refused

WHEN a row lacks a fact of PRR-B2, the decision that started its segment excepted, or gives that decision without its cause, its step or its caller's kind, or holds null for its machine, thread id, segment number, versions, end time or exit code, THE aggregator SHALL refuse the build.

- GIVEN a row with no end time WHEN the aggregator is given it THEN it refuses and names the row and the end time
- GIVEN a row that ended with exit code 4 and gives no exit reason WHEN the aggregator is given it THEN it refuses and names the row and the exit reason
- GIVEN a row that ended with exit code 0 and gives no exit reason WHEN the aggregator is given it THEN it reads the row

### PRR-B8 A null measure is unmeasured

WHEN a row holds null for a counter, a cost or a running time THE aggregator SHALL read the fact as unmeasured and not as zero, and not refuse the row.

- GIVEN a row whose cost is null WHEN the aggregator reads it THEN the row is read and its cost is unmeasured
- GIVEN a row whose cost is 0 WHEN the aggregator reads it THEN its cost is a measured zero

### PRR-B9 A value outside its type is refused

WHEN a fact of a row is outside the type the published format gives it THE aggregator SHALL refuse the build: a text of more than 80 characters, a text that begins with a slash, or a text with a character other than letters, digits, space, the less-than and greater-than signs and any of `_.:+=/-`; a count that is not a whole number; a cost or running time that is not a number; or an end time that is not an ISO 8601 date and time.

- GIVEN a step name of 81 characters WHEN the aggregator is given the row THEN it refuses and names the row and the step
- GIVEN a step name that begins with a slash WHEN the aggregator is given the row THEN it refuses and names the row and the step
- GIVEN a workflow version `0.11.0+abc` WHEN the aggregator is given the row THEN it reads the version

### PRR-B10 A refused row is reported

WHEN the aggregator refuses a build because of rows THE aggregator SHALL report each such row by its machine, thread id and segment number, or by its line in the file when the row lacks one of them, and the fact at fault.

- GIVEN two rows that each lack a fact WHEN the aggregator is given them THEN it reports both, each by its segment and its fact
- GIVEN a row with no thread id WHEN the aggregator is given it THEN it reports the row by its line

### PRR-B11 A refusal writes nothing

WHEN the aggregator refuses a build THE aggregator SHALL exit with a code other than 0, write no file and leave a file already at its output path as it was.

- GIVEN a file at the output path and a rows file with a refused row WHEN the aggregator runs THEN it exits with a code other than 0 and the file holds the bytes it held
- GIVEN no file at the output path and a refused build WHEN the aggregator ends THEN no file exists there

## Acceptance criteria

- PRR-AC1 (PRR-B1): A fixture rows file and a fixture checkout whose `accumulated/runs.jsonl` holds the same lines give the aggregator the same rows
- PRR-AC2 (PRR-B2, PRR-B3): A row with an extra field holding a marker value gives the same file as the row without it, and the marker is in no string of the file
- PRR-AC3 (PRR-B4, PRR-B5): A fixture with a segment published twice counts one segment, and the same fixture with the two copies differing in their end time is refused with the segment and the fact named
- PRR-AC4 (PRR-B6): A row of schema version 2 is refused, naming the row and the schema version
- PRR-AC5 (PRR-B7, PRR-B8): A row with no end time, a row with a null thread id and a row that ended with exit code 4 and gives no exit reason are each refused, naming the fact; a row that ended with exit code 0 and gives no exit reason is read; and a row with a null cost is read with its cost unmeasured
- PRR-AC6 (PRR-B9): A step name of 81 characters and a step name beginning with a slash are each refused, naming the row and the step, and a version with a plus sign is read
- PRR-AC7 (PRR-B10, PRR-B11): Two refused rows are both reported, a row with no thread id is reported by its line, the exit code is not 0, and a file already at the output path keeps its bytes
