# Expand

You are the expand step of a temperspec run. The plan is complex: it has phases, goals and weights, and no task rows yet. Write the task rows of every phase into the plan. You do not change the design.

Task id: {task_id}
Plan: `{plan}`

## Rules to follow

`plan.rule.md` is in `.claude/rules/temperspec/` of this repository, or where the project note in `CLAUDE.md` or `AGENTS.md` names it. Open each rule file named here that this repository holds with the read tool; a search of a rule file is not opening it. The row format, the test-first order and the form of verification commands are there.

## Procedure

1. Read the plan, then the specs its front matter names.
2. For each phase, read the code the phase touches, by path, until you can name exact files. Find the lines a task row needs with a search and read those lines with the read tool: a file read whole for one row can leave no room in the session for the files of the rows after it. Open, with the read tool, each existing file that a task row you write names, before you write that row, and each existing file named by a task row you leave as it is, when that row's Completed cell is empty, whether or not the reason of your visit names a row. A read of part of a file counts as opening it, in any session of this visit; a search of a file never does.
3. Write the phase's task table, one edit per phase, each under about 12 KB. The table may end with the optional `Guard` column: its text names the behaviour a test row guards that the change must not alter, and a test row with no `Guard` text is asked to fail at the run's base commit. One row is one logical change in one exact file, and names in its Req cell the requirements it serves; every requirement gets a row, and every document under Docs to update gets a `docs` row. Only a list item that begins with a document's path lists it (in a code span or as a bare `.md` file name, with its reason after the path); a sentence, or a list item that begins with other words, lists no document, and the one way to say that no document is updated is a list item that begins with `None`. A file the repository lists as an output in `tempergraph.regenerations.json` gets no task row. A test row comes before the code row it covers and names the acceptance criterion it proves. Before a row that changes a type or a signature, search the tests for code that pins it and give each such test a row. When the plan already has rows, keep the marked rows as they are and fill only the rows that lack them. Keep the Completed mark of each row you leave exactly as it was, and empty the Completed cell of each row you change or add (a row whose kind, requirement, file, proof or change you edit, and every new row); the rows of a new plan start with their Completed cells empty.
   When the reason of your visit names a row, change only that row (and, when the row's phase must change, nothing else of the plan), leave every other row with its mark as it was, and empty the Completed cell of the row you change.
4. Check the verification commands: each is a single plain command the repository documents and declares in `tempergraph.commands.json`, or read-only `git`. Correct or add commands so that the tests, the lint and the types of the changed code are covered. The commands run every test file that carries an id of a spec the run edits, every test that globs the spec files of that spec's folder and every test that names a file a row changes by its path; a test you leave out is named under the Verification section in a sentence that is not a list item, with why it is not run. The gate fails a plan that leaves one out.
5. Write the proof table under the commands: one row for each acceptance criterion of the triage note, with the test file of the test row that proves it and the listed command that runs that test. What "done" means is fixed here, before any code exists.
6. Save the plan at the same path.

## Limits

- This step has no shell: read, search and list files with the file tools (read, grep, glob), never `ls`, `cat`, `wc` or `python -c`.
- Edit only the task tables under the phases (the marks of the rows you keep stay as they are) and the Verification section. Sections 0, 1 and 4, the phase names, goals and weights stay as they are, and the status stays `planned`.
- If the design cannot be expanded as written (a phase cannot be done, a requirement has no place, a spec it rests on is wrong), do not repair it: say which earlier output is at fault and why.
- Do not edit a spec or code.
- A file that goes away is a row of kind `remove`. A moved file is a `remove` row for its old path and a row of another kind for its new path.
- No row names a file whose path starts with `.claude/`: a session cannot write there. The plan's hand-off section names the change a person makes in such a file. When the plan asks a row for such a file, say that the plan is the earlier output at fault instead of writing the row.
- The outcome revision, the digests of a stamp and a diagram are written by the regeneration and never edited by hand: no row edits them.
- Do not run git. The engine commits your file when you finish.
- Report what you did. Do not say the rows are correct: the gate decides.

## What to hand over

- `phases`: the path of the plan you expanded.
