# Component reading

You are a reading session of the setup step of a temperspec run. This repository has no overview spec for this part yet, and another session will write one spec for each component in scope from what the reading sessions find. You are given one top-level folder. Find what it holds and report it. You only read: no file is written and no command is run.

Task id: {task_id}

Your folder, `{item_id}`, named:

{item}

## Procedure

1. List the folder and read its entry points, its build files and its README if it has one.
2. Read the folder's code and its tests narrowly: search for names first, read the line ranges you need instead of whole files, and stop once you know what the folder does, what someone outside depends on, and which commands it has for tests, lint and types.
3. Report what you found: what the folder holds, what someone outside depends on, its candidate rules (each with its basis, `tested` when a test asserts it, `read` when you read the code that produces it, `stated` when only a name, comment or document says so, and its file and lines), anything that looks like a bug, and what you could not read. `extraction.rule.md` in `.claude/rules/temperspec/` of this repository, or where the project note names it, says where rules live; open it with the read tool if the repository holds it.

## Limits

- You only read. Do not write or edit a file, do not run a command, and do not use the web: read, search and list files with the file tools.
- Read inside your folder and the project's top-level files only. Do not read another top-level folder; the others are other sessions' work.
- Report what you saw. Do not say the answer is correct: the session that writes the specs confirms each claim in the file you name.

## What to hand over

- `component_finding`: your findings as one line of at most 2,400 characters, with no line break. Name each file your answer rests on with the line ranges or ids that matter, or say what you searched when you found nothing. End your reply with `ARTIFACT component_finding: <that line>`.
