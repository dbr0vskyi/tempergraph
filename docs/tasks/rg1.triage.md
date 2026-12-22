# Triage: rg1

## Task

`batch-queue/tasks/rg1-a-reading-item-passes-its-citation-check-at-the-first-attempt-far-more-often.md`: make a reading item of the temperspec discovery step pass its citation check at the first attempt more often (31 percent of 174 checks failed first), by accepting a short path that ends exactly one tracked file, briefing the step once with the form and four worked examples, and printing a first-attempt measure with no model call.

## Acceptance criteria

1. A cited path that is not a path from the repository root but is the ending of exactly one tracked file of the workspace is accepted; the check writes the full path in the finding it passes on, so later steps read full paths. A path that is the ending of no file or of more than one stays a failure, and the failure names the candidates (at most a stated number).
2. A cited line or line range that lies beyond the end of the file stays a failure, and the failure states the file's length (as today); nothing else about lines is loosened.
3. A file listed as "not read" that exists stays a failure. A file the task will create and a place searched and not found stay as the specs state today.
4. The step is told the form before its first attempt in a way a test can see: the prompt carries the rule in at most a stated number of lines and one worked example of each of the four forms above written correctly; it carries no listing of the whole repository.
5. A measure is defined and printed with no model call: for a thread, how many reading-item checks failed and passed at the first attempt; the request's figures above are reproduced by it on the same threads to within the counting rule the spec states. (If a workflow package cannot add such a reading verb, the run states the need in workflow-neutral terms and delivers the count as a documented one-line use of an existing engine verb instead.)
6. No finding that the old check failed for a file or lines nobody could open passes the new check: the test set holds each old failing form and shows it still fails, except the unique-ending case of criterion 1.
7. Every changed behaviour has a spec behaviour with an acceptance criterion a test can decide and a test that fails at the base; no test starts a live model session or pins a fixed change note id.

## Intent

- Goal: fewer repeated reading sessions and fewer stops for a person at the reading step, with the check's purpose intact: no finding rests on a file or lines nobody could open.
- In scope: the gap-reading check's resolution of a short path (`plugins/temperspec-tgraph/workflow/temperspec/checks.py`); the reading step's prompt (`prompts/read_gap.md`); the specs of the check and the brief; a first-attempt count that needs no model call; one change note in `changes/0.10.0.json`.
- Out of scope: the engine's pause for a spent item; the judge's readers; any other step's check; loosening line, id or "not read" rules; the after-landing comparison of the next ten runs (the operator's).
- Assumptions:
  - A1: "tracked file" means a file `git ls-files` lists in the workspace, as the proposed design says. If wrong: an untracked new file is accepted or refused differently and GFC-B2's wording changes.
  - A2: The unique-ending case applies only to a path with a folder part that is a suffix on whole path components, never a bare file name (GFC-B1 still reads a name with no folder as no citation). If wrong: GFC-B1 changes too.
  - A3: A short path that is not unique, or matches nothing, keeps today's failure, now with candidates. If wrong: the failing forms of criterion 6 change.
  - A4: The numbers "a stated number" (candidates, prompt lines) are for the spec to state. If wrong: the owner names other numbers.
  - A5: The measure reads the engine's event records of a thread (existing engine verbs). If wrong: the count needs a new engine mechanism and the run stops with the need stated.

## Existing documents

- `plugins/temperspec-tgraph/docs/specs/gap-finding-check.spec.md`: GFC-B1 to GFC-B14 state citation reading, existence (B2), range end (B3), ids, not-read (B6), created files (B12), the brief (GFC-B8 to GFC-B11, GFC-B14). B2 and B9 say a path starts at the workspace root and a missing file fails, so a unique-ending acceptance contradicts them as written. No behaviour states a first-attempt measure.
- `plugins/temperspec-tgraph/docs/specs/read-gap.spec.md`: earlier-layout spec holding the criterion `ts-rdg-cited` (findings name each file with ranges or ids and list no existing file as not read).
- `plugins/temperspec-tgraph/docs/specs/parallel-reading.spec.md`: the finding as one line and the one-line brief limit (PRL-B9, PRL-B13).
- `plugins/tempergraph/docs/specs/engine-workflow-boundary.spec.md`: architectural; the task must not need the engine to name a workflow.
- Code and tests: `workflow/temperspec/checks.py` (citation check near lines 4349-4470), `prompts/read_gap.md`, `tests/test_gap_finding_check.py`, `tests/test_parallel_reading.py`, `evals/checks/read_gap/`.

## Architectural behaviours

- EWB-B1: meets. Only declarations tell the engine about a package; the change lives in the package.
- EWB-B6: meets. If the measure needs an engine mechanism, criterion 5 states the need in workflow-neutral terms.
- EWB-B7: meets. The citation rule is of one workflow's check and stays in the package.

## Uncertainties

- U1 existing behaviour: can a package add a reading verb (a command or declaration the engine runs) for the first-attempt count? Shapes whether criterion 5 is a package verb or a documented use of an engine verb, and so which behaviours are written. Route: code
- U2 terms: the counting rule of "failed at the first attempt" (is an item whose first check passed counted once; does a rewound visit or a resumed retry restart the count; are 54/120 reproduced exactly or within a margin)? Shapes the measure's behaviour and criterion. Route: docs
- U3 limits: the number of candidates a failure names and the number of prompt lines for the rule. Detail, stated in the spec by the plan. Route: plan
- U4 existing behaviour: how does the check see "tracked files" when the workspace is a worktree or a command run overlay (files untracked or staged)? Shapes whether unique-ending counts tracked or present files. Route: code
- U5 failures: does the unique-ending rule apply to a path that carries `..` or to a range or id of the resolved file (they keep being checked against the full path)? Detail of the spec scenarios. Route: plan

## Gaps

- G1 spec update: accepting the unique ending of one tracked file and writing the full path in the finding; naming candidates on none or many. Owner spec `plugins/temperspec-tgraph/docs/specs/gap-finding-check.spec.md` (GFC-B2, GFC-B9 say the path is from the root and a missing file fails). Searched `docs/specs/` for "ends with", "suffix", "candidates", "ls-files": nothing. Findable
- G2 spec update: the brief carries the rule in a stated number of lines and one worked example of each of four forms, with no repository listing. Owner spec `plugins/temperspec-tgraph/docs/specs/gap-finding-check.spec.md` (GFC-B8, GFC-B9, GFC-B10 state the brief in part). Searched for "worked example", "listing": nothing. Findable
- G3 spec gap: a first-attempt pass and fail count of reading-item checks for a thread, printed with no model call, with its counting rule. No spec owns a count of check outcomes by attempt; the nearest owner is `plugins/temperspec-tgraph/docs/specs/gap-finding-check.spec.md` or the engine's run-record specs. Searched `docs/specs/` of both plugins for "first attempt", "first-attempt", "reading verb": nothing. Findable
- G4 existing behaviour: the check reads lines of the resolved file (line range, file length in the failure). `workflow/temperspec/checks.py` already does it and GFC-B3 states it; the failure naming the file's length is not stated. Owner spec `plugins/temperspec-tgraph/docs/specs/gap-finding-check.spec.md`. Searched `checks.py` for the range check. Findable

## Owner decisions

None

## Route

- Deliver: code
- Route: discovery
