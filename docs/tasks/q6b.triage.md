# Triage: q6b

## Task

`batch-queue/tasks/q6b-a-traceability-matrix-of-criteria-and-tests.md`: a program builds a traceability matrix of which collected test proves which acceptance criterion and how the test enters the code, and temperspec's gates read that fact where they now read an id typed in a file (issue #426, slice `q6b`; package `plugins/temperspec-tgraph`).

## Acceptance criteria

1. A traceability matrix is built by a program and checked: each added or changed acceptance criterion of the task maps to the spec behaviour it belongs to and to a collected test that is not skipped, with how the test enters the code (through a public entry or around it).
2. A criterion with no such test is a finding of the check that names the criterion; a test that goes around the public entry is listed for the code verdict, which answers it.
3. `ts-phs-proof`, `ts-code-proof` and `ts-traced` read the matrix's fact where the test collection can be read, and no longer pass on an id typed in a comment or in a file that is not a test. The three cases recorded under "Measured" (an id in a comment of a file that is not a test) fail under a must-fail fixture; a real test that carries its criterion passes under a must-pass fixture.
4. The test collection is read through a declared command of the repository; where a repository declares none, the three criteria behave exactly as today, proven by an existing test, and the hand-off says the matrix was not built and why. A run on the quick lane is given exactly what it is given today.
5. The matrix is an artifact of the run a person can read (which criterion, which behaviour, which test, how it enters), written by the program and never by a step; the time the program adds is recorded per run.

## Intent

- Goal: a gate's proof that a criterion has a test rests on what the test runner collects and on how each test starts, not on an id someone typed in a comment. Landing fixes that are a test not proving the requirement it cites (16 of 59) then fall.
- In scope: a program-built matrix (criterion, spec behaviour, collected test that runs, how it enters); a check finding for a criterion with no such test; the list of tests that go around the public entry for the code verdict; `ts-phs-proof`, `ts-code-proof` and `ts-traced` reading the matrix's fact; reading the collection through a command the repository declares; the matrix as a readable run artifact with the added time recorded per run; one change note in `changes/0.9.0.json`; tests changed that pin a pass on an id in a comment, listed in the report.
- Out of scope: the readers before the code gate and their hand-over to the verdict (`q6a`); delegation in the executor interface (`e1`, `e2`); discovery's readers (`e3`); plan rows as data; the independent review's input (`i307b`); what a test must do to go through the real path (`h1`); any engine change that names this workflow; running the verification verb or a command outside `tempergraph.commands.json`; version numbers and change-note ids (assigned at merge).
- Assumptions:
  - A1: "criterion" means both the task's `AC <n>` and a spec's `<PREFIX>-AC<n>`, as `criterion-tests.spec.md` defines it, and the gates keep reading the criteria each reads today. If wrong: the matrix covers the wrong set of criteria and the spec text changes.
  - A2: The accepted record `ts-spec-sync` and GRD-B2, IRV-B3 to IRV-B6 do not conflict with a program-built matrix, because no judge starts a child and the review's input is not changed. If wrong: an owner decision is needed before discovery.
  - A3: The quick lane keeps its test files from the triage note's `Tests` line and is given no matrix (criterion 4, last sentence). If wrong: CRT-B1's quick-lane wording is rewritten.
  - A4: "Not skipped" is read from the collection or the file as today; a runner whose collection does not show skips falls back to today's behaviour. If wrong: a skipped test passes as proof.

## Existing documents

- `plugins/temperspec-tgraph/docs/specs/criterion-tests.spec.md`: defines carrying and proving a criterion by an id in a name or comment (CRT-B1, CRT-B4), the leads for a test that replaces a function or writes a file by hand (CRT-B5, CRT-B6), the evidence listing the tests per criterion (CRT-B7), the judge's reading of entry points (CRT-B8, CRT-B13, CRT-B14). It says nothing of a collection, a matrix or a declared collection command.
- `plugins/temperspec-tgraph/docs/specs/side-by-side-runs.spec.md`: `ts-traced` compares an edited spec with the run's own base (SBS-B6) and reports an existing gap (SBS-B7). It names a criterion by an id in a test.
- `plugins/temperspec-tgraph/docs/specs/code.spec.md` and `phase.spec.md`: criteria `ts-code-proof` and `ts-phs-proof` ask that a test in the row's file carry the id; no behaviours.
- `plugins/temperspec-tgraph/docs/specs/overview.spec.md`: criterion `ts-traced`.
- `plugins/temperspec-tgraph/docs/specs/repository-commands.spec.md`: which commands a run may use, a declared command accepted (RCM-B1, RCM-B4); it names no command that collects tests.
- `plugins/temperspec-tgraph/docs/specs/code-join.spec.md`, `judge-reading.spec.md` (the check evidence the judge gets), `outcome-gate.spec.md` (`ts-traced` in the outcome check), `code-mode.spec.md` (CDM-B9, the quick lane takes no arm).
- `plugins/temperspec-tgraph/docs/specs/architectural-behaviours.spec.md` (marked): the sentence in each judge brief (ABH-B15, ABH-B22).
- `plugins/temperspec-tgraph/docs/specs/package-neutrality.spec.md`: no prompt, brief, check or fixture names a repository's spec or folder.
- Code read: `workflow/temperspec/checks.py` `_traced` (line 2737) reads ids from test files with `fmt.linked_ids` and `fmt.carried`; `_proof` serves `ts-code-proof` and `ts-phs-proof`.

## Architectural behaviours

- ABH-B15: meets. A change to `judges/code.md` keeps the sentence that a conflict is asked of the owner and the truth ranking in order.
- ABH-B22: meets. The same change keeps the sentence that a spec states what is verified and a record gives the reason.

## Uncertainties

- U1 terms: what "a declared command of the repository" is for reading the collection. `tempergraph.commands.json` declares verification commands (RCM-B1), and none of them is a command that lists collected tests. Shapes whether a new declaration key is needed, and which runners' output is parsed. Route: code
- U2 terms: how a program decides that a test "enters through a public entry or around it". Two readers could measure it differently (a hand-written record, a patched function, a call below a command). Shapes which behaviours are written and what the code verdict reads. Route: owner
- U3 scope: whether "each added or changed acceptance criterion of the task" is the task's `AC <n>` rows, the spec criteria `ts-traced` reads, or both. Shapes the matrix rows and A1. Route: docs
- U4 existing behaviour: how a collection that does not mark a skipped test or a conditional skip is read, and how a runner that cannot collect (no declared command) is told from one whose collection failed. Shapes criterion 4's fallback behaviour. Route: code
- U5 names: the file name and place of the matrix artifact and the field that records the added time per run. Detail. Route: plan
- U6 limits: how long the collection command may take and what happens when it exceeds the check's time limit. Detail. Route: plan

## Gaps

- G1 spec gap: a matrix of criteria, spec behaviours and collected tests, with how each test enters the code. Owner: `criterion-tests.spec.md` (extend CRT; no near-duplicate). Searched `docs/specs/` and the capability list for "matrix", "traceab", "collect", "enters": nothing. Findable
- G2 spec update: a criterion is proved by a collected test that runs and enters through a public entry, not by an id typed in a comment or in a file that is not a test (`ts-phs-proof`, `ts-code-proof`, `ts-traced`). `criterion-tests.spec.md` (CRT-B1 and the Purpose definition of "carries") and `side-by-side-runs.spec.md` (SBS-B6, SBS-B7) state the id-in-a-file rule. Findable
- G3 spec gap: reading the test collection through a command the repository declares, and the unchanged behaviour where none is declared. Owner: `repository-commands.spec.md`. Searched "collect", "declared", "commands" in specs: only RCM-B1 and RCM-B4 for verification commands. Findable
- G4 spec gap: the matrix as a run artifact written by the program, and the time the program adds recorded per run. Owner: `criterion-tests.spec.md` for the artifact and the evidence (CRT-B7 lists tests per criterion in evidence only). Searched "artifact", "recorded per run", "time" in package specs: nothing for a matrix. Findable
- G5 existing behaviour: the quick lane's test files come from the triage note's `Tests` line and are read by id (CRT-B1 quick-lane wording); the lane's evidence is stated by CRT-B1 and CDM-B9 only in part. Read `checks.py` `_proof` and `_traced`. Owner: `criterion-tests.spec.md`. Findable
- G6 decision needed: how the program decides that a test enters around the public entry (U2). Owner: `criterion-tests.spec.md`. Owner decision

## Owner decisions

- G6: How does the program decide that a collected test goes around the public entry?
  - Options: a) reuse the leads CRT-B5 and CRT-B6 (a patched function the change defines, a file written by hand that a source file writes) and mark every other test as entering through a public entry, leaving the rest to the code judge; b) read each test's imports and calls statically to the first call a command, request or exported function starts; c) the program records only the collected test and leaves `enters_through` as unknown for the code judge to fill
  - Default: a
  - If wrong: tests that bypass the entry in a way the leads do not read show as through a public entry, so the matrix understates the bypasses and the code verdict must still find them
- U2: What is the definition of "around the public entry" that the matrix and the criteria's wording measure (the same question as G6, seen as the term the task uses)?
  - Options: a) a test is around the entry when it replaces a function the change defines or writes by hand a file that a source file writes (the leads of CRT-B5 and CRT-B6); b) a test is around the entry when its first call is not one a command, request or exported function starts; c) a test is around the entry when the code judge says so, and the program lists every collected test without a verdict
  - Default: a
  - If wrong: the spec words a narrower or wider term than the owner means, and the must-fail fixtures of criterion 3 and the list for the code verdict are cut at the wrong line

## Route

- Deliver: code
- Route: discovery
