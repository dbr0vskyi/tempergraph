A reading before the design starts from what a program has already found, is started only for a point that is still open, and is not read again by the steps after it once it is confirmed, so that a run pays for each reading once and the design gets facts it can rely on (found by the operator from the store on 2026-12-25; issues: none filed)

Ready (2026-12-25), medium, one run, target 35 USD. PACKAGE, `plugins/temperspec-tgraph`; engine source only if a criterion cannot be met without it: then the run stops and asks, naming the missing capability.

Start note (operator, 2026-12-25; written by an agent, no decision of the owner is quoted). The owner's standing order is quality before cost, and no limits by a number. So this task cuts no reading that changes the result: it removes what is paid twice and gives each reading a better start. If a criterion conflicts with an accepted decision record, the run stops and asks, naming the record.

Known to bear on it, read before the plan: `plugins/temperspec-tgraph/docs/specs/{read-gap,gap-reading-brief,parallel-reading,judge-reading,triage,discovery}*.spec.md`, `prompts/{triage,read_gap,discovery,plan}.md`, `judges/{read_gap,discovery}.md`, `workflow/temperspec/{routing,checks,fileindex,places,traceability}.py` (what a program can already say about files, ids and places), the unit list in `workflow/temperspec/__init__.py`.

## Measured (the operator's machine; a read-only study by an agent, its central figures checked against `tempergraph report`)

- 30 days, 203 threads, 4,573 USD: discovery 34 %, read_gap 15 %. The last 7 days: read_gap 6.41 USD a thread against 3.68 over the month. The main cause is the newer model behind the workflow's alias since 2026-12-23: a reading's judge makes 17 tool calls against 7 before and costs 0.32 USD against 0.12.
- 62 % of the files discovery opens in its first session, and 51 % of the plan's, had been opened by the readings of the same run. Discovery's prompt calls a finding "a claim to confirm in the file", and nothing tells a confirmed finding from an unconfirmed one.
- 93 of 109 points of nine threads carry places into the hand-off or the plan that were in neither the task nor the note. Read by hand for one thread: 7 of 19 points brought a new fact or decision, 9 confirmed what the task or the note already said, 2 were not used.
- 75 of 80 gap rows were marked findable by a triage step that had already run the search.
- 34 of 45 uncertainties that were read came back as not answered, and the hand-off then wrote an assumption.
- Every one of nine plans opened files beyond the reading list: tests that pin the old behaviour and the places that read or write a record. About a third of the findings of three landing reviews are answers to "who reads, writes or calls this".
- A reading's judge blocked 125 of 2,139 readings (5.8 %), mostly for a wrong claim it found by opening a place the reading had not cited; it is 40 % of the cost.

## Acceptance criteria

1. A packet first. Before a point is read, a program gathers for it, with no model call: which behaviour and criterion ids the point names exist and where; which specs name each file it names; for each function, record kind, field or setting it names, where it is defined, called, written and read; which tests mention it. The reading gets the packet; the brief says what it is and that an empty line means "not found by this search", not "does not exist".
2. The packet serves the design too: the hand-off's reading list and the plan get the places that read, write or call what the change touches, and the tests that pin it, from the same program.
3. No session for a settled point. A gap row whose search the triage step already did and whose answer a program can confirm (the id does not exist; no spec owns it) becomes a stated fact with its evidence and starts no reading; the triage check decides which rows qualify by fields, never by a count; the step can still ask for a reading and says why.
4. A confirmed reading is marked. A finding whose cited lines a program found as quoted and whose judge passed it reaches discovery and plan marked as confirmed, with the quoted lines in it; the prompts say to rely on it and to open the file again only for something the finding does not hold, and to name that in the report. An unconfirmed or partly confirmed finding is marked as such and is a claim, as today.
5. An uncertainty is read only if reading can answer it. The triage note says for each uncertainty what in the repository could settle it; one that nothing there can settle goes to the owner's questions or becomes an assumption at once.
6. What is not weakened: the judge of a reading still opens places the reading did not cite when it claims that something does not exist or is the only one; the number and kind of owner questions; the criteria of discovery.
7. Seen by the loop: the run's records say for each point whether it was settled by a program, read, confirmed, and whether the hand-off or plan names it, so that the share that brought something new can be counted later with no model call.
8. Tests in the package's suite, each failing at the base, with stand-in executors: a packet for a named function with two callers and a test; an id that does not exist; a row settled without a session; a confirmed and an unconfirmed finding as discovery sees them; the record of criterion 7. No test starts a live model session or pins a fixed change note id.
9. Every changed behaviour has a spec behaviour with an acceptance criterion a test can decide; ids are numbered on with each spec's own prefix; each spec stays within 30,720 bytes and 400 lines.

The operator compares ten runs after the landing with the ten before: cost of read_gap and discovery per thread, the share of repeated reads, first-attempt passes of discovery, and blocking findings at reviews that a reading should have answered.

The fails-on-the-base proof is made at the landing review.

Version and notes: one note in `plugins/temperspec-tgraph/changes/0.11.0.json`, next free id at the run's base, for a user: a run looks up with a program what it can before it pays for reading, and does not read the same place twice. Generated files are renewed by the declared regeneration if they change.

Verify: the repository's declared commands for this package (`tempergraph.commands.json`), and `python .github/check-versions.py --base origin/main --head HEAD`.

## Out of scope

Another model for a step or a judge (a measurement of its own, decided by the owner); a limit on the number of readings.

Must not run beside: a run that edits the package's `checks.py`, `routing.py`, `prompts/triage.md` or `prompts/discovery.md` (`wa1`, `rs1`, `sp1`, `jb1`).
