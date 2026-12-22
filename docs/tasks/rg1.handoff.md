# Hand-off: rg1

## Problem

A reading session of the discovery step fails its citation check at the first attempt in about 31 percent of the checks of the ten measured runs, mostly for forms the check could resolve (a short path that ends one file) or that the brief never showed how to write; each failure costs a model session and some end in a stop for a person. The task makes the check accept a path that ends exactly one tracked file and write the full path in its result, brief the step once with the rule and one worked example of each of four forms, and print how many readings pass at the first attempt with no model call.

## Gaps closed

- G1: `plugins/temperspec-tgraph/docs/specs/gap-finding-check.spec.md` (GFC-B2 reworded, GFC-B9 reworded, GFC-B15, GFC-B16, GFC-B17, GFC-AC14, GFC-AC15, GFC-AC16)
- G2: `plugins/temperspec-tgraph/docs/specs/gap-reading-brief.spec.md` (GRB-B1, GRB-B2, GRB-B3, GRB-AC1, GRB-AC2, GRB-AC3), new; the four forms are the four failures listed in the task's measured section (a short path that ends one file, a line past the end of a file, an existing file listed as not read, a file to be created or a place not found written in a code span), which the triage note names only as "the four forms above"
- G3: `plugins/temperspec-tgraph/docs/specs/reading-first-attempt-count.spec.md` (RFA-B1, RFA-B2, RFA-AC1, RFA-AC2), new
- G4: `plugins/temperspec-tgraph/docs/specs/gap-finding-check.spec.md` (GFC-B3 states that the failure names the file's length, GFC-AC3); the check already does it (`plugins/temperspec-tgraph/workflow/temperspec/checks.py` lines 4437 and 4443-4445, tested in `plugins/temperspec-tgraph/tests/test_gap_finding_check.py` lines 129-135)

## Uncertainties closed

- U1: Answered: a package cannot add a verb. The engine accepts exactly the verbs of one list and exits 2 on any other (`plugins/tempergraph/docs/specs/engine-cli.spec.md`, CLI-B7, lines 125-129; `plugins/tempergraph/engine/src/tempergraph/cli/main.py`, line 36), and neither a package's parts nor its manifest fields name a command (`plugins/tempergraph/docs/specs/workflow-package.spec.md`, lines 98, 104 and 110). Criterion 5's fallback therefore applies: RFA-B2 is a documented command line over the engine's `events` verb, which prints one JSON object per line of a thread's run log, read-only and with no model call (`plugins/tempergraph/docs/specs/run-events.spec.md`, EVT-B22, line 212; `plugins/tempergraph/engine/src/tempergraph/cli/main.py`, lines 224-229 and 1162-1194). The records it needs are there: a `check` record of an item holds `unit`, `item`, `attempt` and `result` (`run-events.spec.md`, EVT-B8 and EVT-B12; `plugins/tempergraph/engine/src/tempergraph/run/nodes.py`, line 1810) and `unit_entered` marks each entry of the unit (`nodes.py`, lines 627-630). The need that no verb meets is stated in workflow-neutral terms under Open questions.
- U2: Assumed: the counting rule is RFA-B1: an item's first attempt is its first check after each entry of the run into the reading step; a later check of the item before the next entry is a retry; a rewind to the step is a new entry, so the item's first check after it counts again; a retry answered at a pause runs in the same visit and does not restart the count. This follows how the engine numbers and briefs attempts: an item's `attempt` continues across visits so a first attempt is not "attempt 1" after a rewind (`run/nodes.py`, lines 913-919 and 1161-1171), the unit's entry is written once per visit and not per item of a concurrent map (`nodes.py`, lines 627-630), and the attempt that gets the first-attempt brief is the first of a visit (`nodes.py`, line 643). The engine's own first-try rule counts one check for each unit and visit, not for each item (`plugins/tempergraph/engine/src/tempergraph/improve/lenses.py`, lines 260-272; LCR-B4), so it cannot be reused. The request's 54 failed and 120 passed are read as every check of a reading item, retries included: a failure "costs one more model session", which only a retry check implies, and 174 distinct items in ten runs would be about 17 for each run. RFA-B2 therefore prints the every-attempt pair beside the first-attempt pair, so the request's figures can be reproduced exactly on the same threads and the first-attempt pair read against them. If wrong: when the request's figures were first-attempt counts, the first-attempt pair reproduces them and the every-attempt pair is spare; when a rewound visit should not restart the count, the second scenario of RFA-B1 and RFA-AC1 change. The records of the ten threads are not in the repository, so only the operator can run the reproduction.
- U4: Answered: the check decides a cited path by presence on disk today (`plugins/temperspec-tgraph/workflow/temperspec/checks.py`, lines 4405-4423 and 4458-4466), calls no command and uses no overlay, and nothing in the specs says what "tracked" means. The task words it: criterion 1 says "tracked file" and its proposed design says to resolve by `git ls-files`. GFC-B15 reads it as a file that git lists for the workspace and the workspace holds: a path from the root keeps the presence test of GFC-B2, so an untracked file cited in full still passes; only the ending lookup needs a tracked file, and a tracked file removed from the workspace does not count, because no finding may rest on a file nobody could open. In a worktree `git ls-files` lists that worktree's index, so a staged file counts and an untracked one does not. Outside git the check's context holds no git facts (`plugins/tempergraph/engine/src/tempergraph/run/checks.py`, line 101), and GFC-AC15 pins that a short path then fails as today.

## Changed documents

- `plugins/temperspec-tgraph/docs/specs/gap-finding-check.spec.md`: edited (Purpose, Depends on, Does not own, GFC-B2, GFC-B3, GFC-B9, GFC-AC3, GFC-AC9; new GFC-B15, GFC-B16, GFC-B17, GFC-AC14, GFC-AC15, GFC-AC16)
- `plugins/temperspec-tgraph/docs/specs/gap-reading-brief.spec.md`: new
- `plugins/temperspec-tgraph/docs/specs/reading-first-attempt-count.spec.md`: new
- `plugins/temperspec-tgraph/docs/specs/overview.spec.md`: edited (the two new specs are named in the list of component specs, line 31)
- `docs/tasks/rg1.triage.md`: one phrase of its Existing documents reworded, so that the brief's behaviours are named with their prefix (GFC-B8 to GFC-B11, GFC-B14) and not as a bare range, which the link check of this step read as an id no spec defines; no criterion, assumption, uncertainty or gap changed

## Decisions

- None: the triage note lists no owner decision (its `Owner decisions` section holds `None`).

## Architectural behaviours

- EWB-B1: met. Only declarations tell the engine about the package: the check, the brief and the specs are the package's, and the count is a documented command line over an existing engine verb.
- EWB-B6: met. What the package cannot do itself (a verb that prints the count, and a check that replaces a value its step produced) is stated in workflow-neutral terms under Open questions, and the engine is asked for nothing in this change.
- EWB-B7: met. The citation rule and the count are one workflow's and stay in its package's specs, which name no engine internals beyond the engine's own records and verb.

## Inferred behaviours

- GFC-B15, the words "the workspace holds it" and "no path of a file from the root": read in `plugins/temperspec-tgraph/workflow/temperspec/checks.py` (lines 4418-4430), where a path is decided by whether the file exists; the task asks for tracked files, and the check's purpose and criterion 6 allow no file nobody could open
- GFC-B17, the number five and the order "sorted by path": the task asks for "at most a stated number" and triage assumption A4 leaves the number to the spec; five keeps one failure readable inside the check's own cap of six failures for each result (`checks.py`, lines 4342 and 4469)
- GFC-B16, the full path in the evidence of the result: criterion 1 says "the finding it passes on"; the judge reads the check's evidence and findings (`plugins/tempergraph/engine/src/tempergraph/run/judging.py`, lines 201-209, and CHK-B2), the engine lets a check return findings, evidence and facts only (`plugins/tempergraph/engine/src/tempergraph/contracts.py`, lines 895-905), so the evidence is where the check can write it
- GRB-B2, the number 20 and the counting of non-blank lines: the section that states the rule today has 14 lines (`plugins/temperspec-tgraph/prompts/read_gap.md`, lines 39-52); four worked examples add about six, and a count of non-blank lines cannot be measured two ways
- GRB-B3: criterion 4 says "no listing of the whole repository"; "the same brief whatever files the workspace holds" is the form a test can decide
- RFA-B1: read in `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` (lines 627-643, 913-919 and 1161-1171) and `plugins/tempergraph/engine/src/tempergraph/improve/lenses.py` (lines 260-272); see U2
- RFA-B2, the every-attempt pair of counts: the request's own figures (see U2)

## Open questions

- The writing session of the discovery step reads each reading's line as the reading wrote it, so a short path the check accepted stays short there. Need, in workflow-neutral terms: a check that accepts a short form of a reference cannot replace it with the full form in the value its step produced, because a value declaration carries no rewrite (`plugins/tempergraph/engine/src/tempergraph/contracts.py`, lines 64-74) and a check result carries findings, evidence and facts (lines 895-905). Options: a) the check names the full path in its evidence, which the judge and the retry's brief read (GFC-B16), and the writing session confirms a short path by search as it confirms every claim; b) the engine gives a check a way to replace a produced value, which is an engine feature to be filed with the label `area: engine`. Until answered: a
- No verb prints how many items of a unit passed their first check. Need, in workflow-neutral terms: a reader of a thread needs, for a unit that runs a list of items, the number of items whose first check passed and failed, with no model call; the engine's verbs print records and the loop's per-unit finding (LCR-B4), not this count. Options: a) the documented command line over `events` (RFA-B2); b) an engine verb or an option of `status --detail` that prints it, to be filed with the label `area: engine`. Until answered: a

## Left to the plan

- U3 (Detail): the two numbers are stated, five candidates in GFC-B17 and twenty non-blank lines in GRB-B2, with their tests in GFC-AC16 and GRB-AC2; the plan keeps them and changes them only with the owner
- U5 (Detail): a path with `..` is the last names of no tracked file, so it fails as GFC-B2 says and GFC-AC15 pins `../run.py`; the lines and ids cited with a short path are decided on the full path (GFC-B15, GFC-B3 to GFC-B5)
- How the check lists the tracked files (the check's context holds an allow list of commands, `ALLOW` at `plugins/temperspec-tgraph/workflow/temperspec/__init__.py` line 195, and `_untracked_paths` and `regeneration.py` line 175 already call git), once for each run of the check and only for a path that needs the lookup; the cost on a large index; symlinks, submodules and case-insensitive names are not stated by any criterion
- Tests of GFC-B15 to GFC-B17 need a workspace that git tracks; the helpers of `plugins/temperspec-tgraph/tests/test_gap_finding_check.py` (lines 59-67) build plain folders, and the fixture folders of `plugins/temperspec-tgraph/evals/checks/read_gap/` cannot hold a repository, so a unique-ending case there needs another way or none
- The brief keeps the strings the existing tests read: lines 315-317 (`` `src/a.py:30-45` ``, `` `docs/a.spec.md` (lines 3-9, GFC-B2) ``, "root of the workspace", `Not read: `` ` ``, `` `Answered:` ``, `` `Not answered:` ``, "at most 2,400 characters", "one line") and lines 463-476 ("read it before anything else", "act on every line", "fix:", "plain text without a code span", "will create"); the brief's wording of the rule changes to say a path starts at the root or is the ending of one file's path (GFC-B9)
- A short ending listed after `Not read:` is not read as a place: GFC-B6 decides only paths from the root, so it passes today and still does; no criterion asks to change it
- A reading whose session ended with no check (a step failure) has no first attempt to count
- The command line of RFA-B2: its tool must run wherever the engine runs (the engine is Python, `jq` may be absent), and the plan chooses where it is documented, in the package's `README.md` or `docs/`; the test runs the documented line on a fixture thread and reads no live session
- The reproduction of the request's figures (U2) is an operator check on ten threads whose records are not in the repository; no cloud test can prove it, and the fixture test of RFA-AC1 and RFA-AC2 proves the counting rule
- The change note: one note in `plugins/temperspec-tgraph/changes/0.10.0.json` with the next free id read at the run's base (the notes there run `E0.10.0-1` to `E0.10.0-3` at this base), written for a user, and no test that pins its id
- A lead from the readings, not asked by a criterion: `_NOT_READ` (`checks.py` line 4341) reads the words `Not read:` anywhere in a finding, inside prose or a code span included, so a finding that quotes them and then cites existing files fails the check although nothing is wrong; the brief's rule section could say to write the marker only as the start of the list

## Reach

- `plugins/temperspec-tgraph/workflow/temperspec/checks.py` (lines 1824-1838): `_untracked_paths` runs git through the context's command runner, the precedent for a git call in a check
- `plugins/temperspec-tgraph/workflow/temperspec/regeneration.py` (line 175): runs `git ls-files --error-unmatch` for one path, the only other use of `ls-files` in the package's workflow code
- `plugins/temperspec-tgraph/workflow/temperspec/routing.py` (line 325): reads the item-keyed findings (`gap_finding[G1]`) that reach the writing session; a finding is kept as the reading wrote it
- `plugins/temperspec-tgraph/prompts/discovery.md` (line 15): renders `{gap_finding}` for the writing session, which reads short paths as written
- `plugins/tempergraph/engine/src/tempergraph/run/judging.py` (lines 201-209): writes the check's evidence and each finding into the judge's input, which is where GFC-B16's full path is read
- `plugins/tempergraph/engine/src/tempergraph/improve/lenses.py` (lines 253-314): the engine's first-try rule, per unit and visit and over many runs; a neighbour of RFA-B1 that it cannot replace
- `plugins/temperspec-tgraph/tests/test_independent_review.py` (line 75): a separate citation case ("past the end") of the review step's check, as a reading session saw it; not read here
- `plugins/temperspec-tgraph/docs/specs/read-gap.spec.md` (line 12): the earlier-layout criterion `ts-rdg-cited` ("name each file they rest on with its line ranges or ids, and list no file that exists as not read"), which the new citation form does not contradict

## Reading list

- `plugins/temperspec-tgraph/docs/specs/gap-finding-check.spec.md` (GFC-B2, GFC-B3, GFC-B9, GFC-B15, GFC-B16, GFC-B17, GFC-AC3, GFC-AC9, GFC-AC14, GFC-AC15, GFC-AC16): the behaviours of the check that the plan implements and tests
- `plugins/temperspec-tgraph/docs/specs/gap-reading-brief.spec.md` (GRB-B1, GRB-B2, GRB-B3, GRB-AC1, GRB-AC2, GRB-AC3): the behaviours of the brief
- `plugins/temperspec-tgraph/docs/specs/reading-first-attempt-count.spec.md` (RFA-B1, RFA-B2, RFA-AC1, RFA-AC2): the counting rule and the printed count
- `plugins/temperspec-tgraph/workflow/temperspec/checks.py` (lines 4336-4472): the check, whose resolution (4405-4430), range test (4437-4445), unread list (4458-4466) and result (4467-4472) change
- `plugins/temperspec-tgraph/prompts/read_gap.md` (lines 39-52 and 62): the section that states the rule and the line limit of the finding
- `plugins/temperspec-tgraph/tests/test_gap_finding_check.py` (lines 33-67, 129-135, 305-317 and 463-476): the helpers that build the workspace, the range tests and the brief strings that must stay
- `plugins/temperspec-tgraph/evals/checks/read_gap/must-fail/range-past-end/gap_finding.md` (line 1): one of the fixture cases of the check, whose old failing forms must keep failing
- `plugins/temperspec-tgraph/workflow/temperspec/__init__.py` (lines 195 and 261-268): the allow list of commands and the declaration of the reading step and its gate
- `plugins/tempergraph/docs/specs/run-events.spec.md` (EVT-B8, EVT-B12, EVT-B22): the records the count reads and the verb that prints them
- `plugins/tempergraph/docs/specs/engine-cli.spec.md` (CLI-B7 and CLI-B12, lines 125-129 and 156-161): the closed list of verbs and what `events` prints
- `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` (lines 627-643, 913-919, 1161-1171 and 1810): where an entry, an item's attempt number and a check record are written
- `plugins/tempergraph/engine/src/tempergraph/run/checks.py` (lines 89-101): the context a check is given (`workdir`, `item`, `git`)
- `plugins/temperspec-tgraph/changes/0.10.0.json` (lines 43-69): the last note and the release block; the file that takes the one change note
