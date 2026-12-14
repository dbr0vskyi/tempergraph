# Published run rows

## Purpose

What the run statistics aggregate takes from the rows an operator publishes for their runs: one row for each segment of a thread that ended, one line of a rows file on a branch of a repository. This spec states the facts the aggregator reads from a row, how it tells one segment from another, and what it refuses. The program that publishes the rows is outside this repository and its allow-list decides which fields a row may hold; the aggregator reads a fixed set of facts and nothing else, and guesses no fact a row does not give. A segment is the stretch of a thread's run from a start or a resume to the exit that ended it. A step is a unit of a workflow as the rows name it. A build is one run of the aggregator over a set of rows.

## Depends on

- `run-events.spec.md`: how segments are numbered (EVT-B9)
- `gate-and-human.spec.md`: a decision at a pause (HUM-B19)
- `contracts.spec.md`: the exit code of a refusal (CON-B13)
- Outside: the rows file and the program that publishes it, whose allow-list decides which fields a row holds

## Does not own

- What a sink row holds, how its identifiers are hashed and how the engine's `stats` verb reads sink rows, repeated row ids and rows of a newer schema included: `central-run-stats.spec.md`
- What the aggregator counts from the facts of a row, and the file it writes: `run-statistics-aggregate.spec.md`

## Behaviours

### PRR-B1 Rows come from a file or a folder

WHEN the aggregator is given a rows file, or a folder that holds the file `accumulated/runs.jsonl`, such as a checkout of the branch the rows are published on, THE aggregator SHALL read every row of that file, one row to a line, whatever machine published it.

- GIVEN a rows file of three lines WHEN the aggregator is given it THEN it reads three rows
- GIVEN a folder whose `accumulated/runs.jsonl` holds three lines WHEN the aggregator is given the folder THEN it reads the same three rows
- GIVEN a rows file whose rows name two machines WHEN the aggregator is given it THEN it reads the rows of both

### PRR-B2 The facts a row gives

WHEN the aggregator reads a row THE aggregator SHALL take from it its schema version, machine, thread id, segment number, engine version, workflow version, start time, end time and exit code, and the exit reason when the code is 4; the decision at a pause that started its segment, when one did, with its cause, its step and its caller's kind; the steps its segment reached, with their counters as they stand when it ends; its cost and its running time; and the number of model sessions its segment ran, when the row gives it.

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

WHEN a row's schema version is not the number 1 written without a fraction or an exponent, the one version the aggregator knows, THE aggregator SHALL refuse the build, whatever else the row holds.

- GIVEN a row of schema version 2 WHEN the aggregator is given it THEN it refuses and names the row and the schema version
- GIVEN a row whose schema version is `1.0`, `true` or the text `1` WHEN the aggregator is given it THEN it refuses and names the row and the schema version, as it does for 2
- GIVEN rows of schema version 1 WHEN the aggregator is given them THEN it reads them

### PRR-B7 A row without a fact is refused

WHEN a row lacks a fact of PRR-B2, the decision that started its segment excepted, or gives that decision without its cause, its step or its caller's kind, or holds null for its machine, thread id, segment number, versions, start time, end time or exit code, THE aggregator SHALL refuse the build.

- GIVEN a row with no end time WHEN the aggregator is given it THEN it refuses and names the row and the end time
- GIVEN a row that ended with exit code 4 and gives no exit reason WHEN the aggregator is given it THEN it refuses and names the row and the exit reason
- GIVEN a row that ended with exit code 0 and gives no exit reason WHEN the aggregator is given it THEN it reads the row

### PRR-B8 A null measure is unmeasured

WHEN a row holds null for a counter, a cost or a running time THE aggregator SHALL read the fact as unmeasured and not as zero, and not refuse the row, except that a row whose segment ran no model session (its number of sessions is 0) and whose costs are both null gives a measured cost of 0, since a segment that called no model spent nothing.

- GIVEN a row whose cost is null WHEN the aggregator reads it THEN the row is read and its cost is unmeasured
- GIVEN a row whose cost is 0 WHEN the aggregator reads it THEN its cost is a measured zero
- GIVEN a row whose sessions are 0 and whose costs are null WHEN the aggregator reads it THEN its cost is a measured zero
- GIVEN a row whose sessions are 3 and whose costs are null WHEN the aggregator reads it THEN its cost is unmeasured

### PRR-B9 A value outside its type is refused

WHEN a fact of a row is outside the type the published format gives it THE aggregator SHALL refuse the build: a text of more than 80 characters, a text that begins with a slash, or a text with a character other than letters, digits, space, the less-than and greater-than signs and any of `_.:+=/-`; a count that is not a whole number; a cost or running time that is not a number; or a start or end time that is not an ISO 8601 date and time.

- GIVEN a step name of 81 characters WHEN the aggregator is given the row THEN it refuses and names the row and the step
- GIVEN a step name that begins with a slash WHEN the aggregator is given the row THEN it refuses and names the row and the step
- GIVEN a workflow version `0.11.0+abc` WHEN the aggregator is given the row THEN it reads the version

### PRR-B10 A refused row is reported

WHEN the aggregator refuses a build because of rows THE aggregator SHALL report on the error stream each such row by its line in the file and the field at fault, and no text of the row.

- GIVEN two rows that each lack a fact WHEN the aggregator is given them THEN it reports both, each by its line and its fact
- GIVEN a row with no thread id WHEN the aggregator is given it THEN it reports the row by its line
- GIVEN a blank line above a refused row WHEN the aggregator is given the file THEN it reports the row by its line counted from the top of the file, the blank line included

### PRR-B11 A refusal writes nothing

WHEN the aggregator refuses a build THE aggregator SHALL exit with code 2 ([CON-B13](contracts.spec.md)) and give no aggregate: it writes no file, prints none on standard output and leaves a file already at its output path as it was.

- GIVEN a file at the output path and a rows file with a refused row WHEN the aggregator runs THEN it exits with code 2 and the file holds the bytes it held
- GIVEN no file at the output path and a refused build WHEN the aggregator ends THEN no file exists there
- GIVEN a refused build and no output path WHEN the aggregator ends THEN standard output holds nothing

### PRR-B12 A source that gives no row is refused

WHEN the source the aggregator is given does not exist, is a folder without `accumulated/runs.jsonl`, cannot be read as text or holds no row THE aggregator SHALL refuse the build and name the file it looked for.

- GIVEN a path that does not exist WHEN the aggregator is given it THEN it refuses and names the path
- GIVEN a folder without `accumulated/runs.jsonl` WHEN the aggregator is given the folder THEN it refuses and names that file in the folder
- GIVEN a rows file of blank lines only WHEN the aggregator is given it THEN it refuses and says the file holds no row

### PRR-B13 A line that is not a row is refused

WHEN a line of the rows file is not blank and is not one JSON object THE aggregator SHALL refuse the build and report the line as PRR-B10 says.

- GIVEN a line of text that is not JSON WHEN the aggregator is given the file THEN it refuses and reports the line
- GIVEN a line that is a JSON array WHEN the aggregator is given the file THEN it refuses and reports the line
- GIVEN a blank line between two rows WHEN the aggregator is given the file THEN it reads the two rows and counts the blank line as no row

### PRR-B14 A time with no offset is UTC

WHEN a row's start or end time carries no offset THE aggregator SHALL read it as UTC, so that the time zone of the machine changes no figure and no time in the file.

- GIVEN a start time with no offset and another that carries the offset `+01:00` for the same clock time WHEN the aggregator orders the runs THEN the one with no offset is the later
- GIVEN rows whose times carry no offset WHEN the aggregator runs under two time zones THEN the two files hold the same bytes

## Acceptance criteria

- PRR-AC1 (PRR-B1): A fixture rows file and a fixture folder whose `accumulated/runs.jsonl` holds the same lines give the aggregator the same rows, and a fixture whose rows name two machines is read whole
- PRR-AC2 (PRR-B2, PRR-B3): A row with an extra field holding a marker value gives the same file as the row without it, and the marker is in no string of the file
- PRR-AC3 (PRR-B4, PRR-B5): A fixture with a segment published twice counts one segment, and the same fixture with the two copies differing in their end time is refused with the line and the fact named
- PRR-AC4 (PRR-B6): A row of schema version 2, a row whose schema version is `1.0`, a row whose schema version is `true` and a row whose schema version is the text `1` are each refused, naming the row and the schema version, and a row of schema version 1 is read
- PRR-AC5 (PRR-B7, PRR-B8): A row with no end time, a row with a null thread id and a row that ended with exit code 4 and gives no exit reason are each refused, naming the fact; a row that ended with exit code 0 and gives no exit reason is read; a row with a null cost is read with its cost unmeasured, and a row of no model session with null costs is read with a measured cost of 0
- PRR-AC6 (PRR-B9): A step name of 81 characters and a step name beginning with a slash are each refused, naming the row and the step, and a version with a plus sign is read
- PRR-AC7 (PRR-B10, PRR-B11): Two refused rows are both reported on the error stream, a row with no thread id is reported by its line, a blank line above a refused row is counted in its line, the exit code is 2, standard output holds nothing, and a file already at the output path keeps its bytes
- PRR-AC8 (PRR-B12, PRR-B13): A path that does not exist, a folder without `accumulated/runs.jsonl`, a rows file of blank lines only, a line of text that is not JSON and a line that is a JSON array are each refused with exit code 2 and no file written, and a rows file with a blank line between two rows is read as two rows
- PRR-AC9 (PRR-B14): Rows whose times carry no offset give the same bytes under two time zones, and a start time with no offset orders as UTC against one that carries an offset
