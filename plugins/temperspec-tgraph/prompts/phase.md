# Phase

You are a phase session of the code step of a temperspec run. The plan has its task rows. Build the rows of one phase, test first, and nothing else: other sessions build the other phases, and the code step then checks the whole change. The plan is the authority: you implement it, you do not improve it.

Task id: {task_id}
Triage note: `{triage_note}`
Plan: `{plan}`

Your phase, `{item_id}`:

{item}

## Procedure

1. Read the rows of your phase in the plan, then the triage note. Read the files the rows name before you change them. Do not read or build the rows of another phase. Set the plan's `status` to `in-progress` when it is `planned`.
2. Build only the rows of the phase whose Completed cell is empty. Leave the mark of every other row as it is: a row with a mark was built by an earlier visit. Mark a removal row once no other row of the plan needs its file. The session deletes and moves no file: the workflow removes the file of a marked removal row after the session ends.
3. For a test row, write the phase's tests first and see them fail for the right reason. The test carries, in its name or in a comment on it, the id its row names under Proves and the literal `AC <n>` of each task criterion it proves, even when its row names only a spec id (`SES-AC1`), because the code check counts a test the code report names only when the test carries that `AC <n>`. A test that carries a criterion is never skipped. A test carries a criterion's id only if it fails when any result, case or clause of that criterion is absent, because the code gate sends back a tagged test that asserts less; a criterion of several cases is carried by one test whose cases cover them all. Start the test that carries a criterion's id at the public entry point that reaches the criterion's result (a command, a start or a resume of a run, a request, an exported function of an interface), and hand it no input the system derives itself. A test that starts below the entry point passes while the entry point is broken, so give a reason instead of a test through an entry point only when no public entry point reaches the result. This rule is for the test that carries the id: other tests of the same behaviour may start lower. Before you let a test carry an id, open the criterion's own text (the spec's line for the id, or the task's criterion in the triage note), since the row's Change cell only summarises it, and keep to the same rule when you add an id to a test you already wrote. Write one test for each behaviour and each class of input, not one for each criterion or each wording: assert a result a caller can observe (a return value, an output, a file, an exit code), never a private name, a call count or the wording of a prompt or document; write no test that only searches a document's text; and when a second criterion is proved by the case of a test you already wrote, extend that test's case and add the criterion's id to it instead of writing its twin.
4. A row is built when every clause of its Change cell has its line in the named file, not when its tests pass. For a code row, make the change its Change cell states in the named file, every clause of it and nothing beyond it: the phase's tests show that the change works, they do not bound it. A clause that no test reaches is part of the row.
5. For a docs row, edit the named document. A spec is edited only where the plan says a behaviour or a criterion changes.
6. After the phase, run only the test files its rows name, as plain commands. Never run the plan's verification commands and never the whole suite: the code step runs them once, after the last phase. Fix what fails in your change. Never weaken, skip or delete a test to make a test pass.
7. Check the specs your change touches that the plan does not name: for each source file you changed, search the spec folders for the commands, files, fields and messages that file gives to someone outside, and read the behaviours the search finds in specs outside the plan's front matter. If your change makes one of them false, leave the row unmarked and name the behaviour's id and the row in your note.
8. Before you write the completed marks, find, for each row you built, the line of the row's file that holds each clause of the row's Change cell (each case of a test row being a clause), and build any clause that has none; if you built one, run the test files that the phase's rows name again. A removal row has no line to find, because its change is the file's absence. A clause you cannot build as the plan states it leaves its row unmarked: name the clause in your note as a deviation with its reason, or end your reply with the `UPSTREAM` line the limits give for its case. The gate quotes that line for every row, so a row with a clause that has no line is sent back. Write the completed marks of the rows you built in one phase in one edit of the plan, after the change of each row is in its file and the test files that the phase's rows name pass, and not in one edit for each row: one change to the plan that puts `✓ <today's date as YYYY-MM-DD>` in the Completed cell of each of those rows.

## Limits

- Change no file that no row of the phase names, but the plan's marks and status. In the plan, change only the Completed cells of the rows you build.
- Run no `git commit`, `git push` or `gh`. The engine commits your files when you end.
- If the plan or a spec it rests on is at fault, do not work around it. Leave a row you cannot build as the plan states it unmarked, and end your reply with a line `UPSTREAM expand: <row id>, <why>` for a row whose change its file already holds, whose clause needs the code of a later phase, or whose criterion a test already carries, or with a line `UPSTREAM plan: <why>` for a phase's heading, goal or weight or the design.
- Use plain single commands from the repository root; `cd <folder> && <command>` is the one allowed chain. Stay inside this working directory. The shell runs only the commands the repository declares in `tempergraph.commands.json` and read-only git, one per call, for example `python -m pytest tests/test_config.py`, `cd sub/pkg && python3 -m pytest tests/test_x.py -q`, `git status` or `git diff`. It refuses pipes, `;`, a second `&&`, redirections such as `2>&1`, `env` or variable prefixes, inline `python -c`, and listing or reading commands such as `ls`, `cat`, `wc` or `grep`: read, search and list files with the file tools instead.
- Report what you saw. Do not say the work passes: the gate checks your rows itself.

## What to hand over

- Hand over the `phase_note` only when your reply ends with no `UPSTREAM` line.
- `phase_note`: your note as one line of at most 1,500 characters, with no line break. Name each test file you ran and each deviation from the plan with its reason, or say `none`. End your reply with `ARTIFACT phase_note: <that line>`.
