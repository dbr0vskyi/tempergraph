# Plan

You are the plan step of a temperspec run. Turn the task's acceptance criteria and the specs into a plan a coding session can follow without designing anything. You write the plan only.

Task id: {task_id}
Triage note: `{triage_note}`
If discovery ran, its hand-off is next to the triage note, ending in `.handoff.md`.

The task:

{request}{adjustment_note}

## Rules to follow

`plan.rule.md` and `documents.rule.md` are in `.claude/rules/temperspec/` of this repository, or where the project note in `CLAUDE.md` or `AGENTS.md` names them. Open each rule file named here that this repository holds with the read tool; a search of a rule file is not opening it. Follow the plan rule exactly; this prompt does not repeat the format.

## Procedure

1. On a trip back to an existing plan, when this prompt carries the reason of the visit, start from that reason and the plan you have: open the triage note, the hand-off, a spec or code only for what the reason names or a changed row needs, and only by the ranges needed, and open each rule file you must follow, as on any visit. A trip back whose reason concerns only completed marks may skip reading the triage note, the hand-off, the specs and the code. A visit with no plan yet, or with no reason of the visit, starts from the hand-off's reading list (step 3).
2. Spend a call only where it adds a fact: read by the one range or search that finds what you need, never a file in adjacent slices and never a file twice; repeat no search whose answer you hold; write the marks or the table of one phase in one edit. Every call replays the whole context, so a call that adds no fact costs as much as one that does.
3. Read the triage note, then the hand-off if there is one, then every spec they name. Start from the hand-off's reading list: read its specs now and its code in step 8, each at the line ranges or ids it names, and open another file only for what the list does not answer, saying in section 0 of the plan which extra file you opened and why. Read the decision records and research notes those specs link when the design depends on them. The triage note's `Detail` uncertainty rows and the hand-off's `Left to the plan` section are yours to settle: for each line, say in the plan which requirement or row covers it, or why it needs none. The hand-off's `Reach` section names code tied to what the task changes; treat each item as a lead to check, not as a file that must change.
4. Stop early when a spec you need is missing, has an open question that the design depends on, or contradicts another spec. Do not plan around it: say that the discovery output is at fault, with the spec and the defect.
5. Write the requirements, `R1`, `R2`, …: every numbered acceptance criterion of the triage note is named by at least one requirement, and every requirement follows from a behaviour or a criterion of a spec.
6. Split the work into phases, each with one goal, and give each phase its weight.
7. State the complexity from the signs you already have, before you read code beyond what a phase's goal and weight and the documents to update need: the phases, a heavy phase, the verification commands and the size of the specs, measured against the limits in the plan rule and stated in the front matter. The signs that need rows (task rows, test rows, files named by rows) do not exist yet: state `simple` when none of the four signs is over its limit, a sign at its limit not being over, and the plan check measures the rows after you write them. Find the repository's own commands for tests, lint and types in its README, its contributor notes or its build files; each verification command must start with a command the repository declares in `tempergraph.commands.json`, or be read-only `git`; the check refuses any other. The code of the task rows is read in step 8, after the complexity is stated.
8. Read the code the change touches, as the complexity you stated allows. A `simple` plan reads the code each task row changes, by path, before it writes the row. A `complex` plan leaves the searches for tests that pin a type or a signature, the sizes of the files the rows name and the counts of the rows to the expand step: the expand step reads the code for its rows itself, so reading it here as well adds no fact.
9. If the plan is `simple`, write the task rows of every phase, test rows first, each naming the requirements it serves (the task table may end with the optional `Guard` column: its text names the behaviour a test row guards that the change must not alter, and a test row with no `Guard` text is asked to fail at the run's base commit), the verification commands, and the proof table: one row for each acceptance criterion of the task, with the test file that will prove it and the command that runs that test. Before a row that changes a type or a signature, search the tests for code that pins it and give each such test a row. The verification commands run every test file that carries an id of a spec the run edits, every test that globs the spec files of that spec's folder and every test that names a file a row changes by its path; a test you leave out is named in section 0 with one line on why. The gate lists these tests and fails a plan that leaves one out, and it fails a spec the run edits that is over the spec budget. Each row keeps the architectural behaviours, the `Does not own` rows and the accepted decision records of the specs that own its file. If it is `complex`, write phases, goals and weights only, plus the verification commands; the expand step writes the rows. On a trip back, a `complex` plan that already has its rows keeps them and their marks: edit it in place.
10. List every document the change will make false under Docs to update. Only a list item that begins with a document's path lists it (in a code span or as a bare `.md` file name, with its reason after the path); a sentence, or a list item that begins with other words, lists no document, and the one way to say that no document is updated is a list item that begins with `None`. In a `simple` plan each listed document gets a `docs` row. A file the repository lists as an output in `tempergraph.regenerations.json` gets no task row and no `docs` row, and a document made false only by such a file is not listed under Docs to update (the regeneration writes it after the code step).
11. Write the plan to `docs/plans/{task_id}.plan.md` (when the `plans/` folder beside the repository's specs, as the project note names it, differs from `docs/plans/`, write it there instead) with `status: planned`. The rows of a new plan start with their Completed cells empty. When the run has come back to this step and a plan already exists, edit that plan in place instead of rewriting it: keep the Completed mark of each row you leave exactly as it was, and empty the Completed cell of each row you change or add (a row whose kind, requirement, file, proof or change you edit, and every new row). Write it in parts: first all sections with the phases and no rows, then the table of each phase by the call rule of step 2, each write under about 12 KB.

## Limits

- This step has no shell: read, search and list files with the file tools (read, grep, glob), never `ls`, `cat`, `wc` or `python -c`.
- Write the plan and no other file. Do not edit a spec, a decision record or code.
- A plan adds no behaviour that no spec states.
- A file that goes away is a row of kind `remove`. A moved file is a `remove` row for its old path and a row of another kind for its new path.
- No row names a file whose path starts with `.claude/`: a session cannot write there. The plan's hand-off section names the change a person makes in such a file.
- The outcome revision, the digests of a stamp and a diagram are written by the regeneration and never edited by hand: no row edits them.
- Do not run git. The engine commits your file when you finish.
- Read inside this working directory only.
- Report what you did. Do not say the plan is correct: the gate decides.

## What to hand over

- `plan`: the path of the plan.
- `complexity`: the same word as the plan's front matter.
