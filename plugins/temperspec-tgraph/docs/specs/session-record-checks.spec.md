# Session record checks

## Purpose

What the gates of the temperspec steps confirm from the record of the step's session, so that what a prompt asks for is held by what the session did and not by what it reported: the sessions of a visit open the rule files the step's prompt names, the expand step opens the files its task rows name, and the code step writes each phase's tests before its source. The record is the tool calls of the attempt's session that the engine gives a check ([CHK-B24](../../../tempergraph/docs/specs/check-contract-and-command-runs.spec.md)); where the engine gives none ([CHK-B25](../../../tempergraph/docs/specs/check-contract-and-command-runs.spec.md)), the criterion does not apply. The check that a rule file was opened and the expand step's check of the files its task rows name read the record of the whole visit, the calls of every session of the visit up to the attempt checked ([VSR-B1](../../../tempergraph/docs/specs/visit-session-record.spec.md)); every other criterion, and the CLI's attachment of a rule ([SRC-B13](#src-b13-a-rule-the-cli-attached-counts-as-opened)), read the attempt's record alone. "Opening" a file means a call of the read tool that ended without an error; lines printed by a search of a file never count. The seven steps are setup, triage, the short discovery, the full discovery, plan, expand and code, and a rule file is one of the `*.rule.md` files in the repository's `.claude/rules/temperspec/` folder. The reasons are in [the decision on rule files](../adr/a-step-check-counts-a-rule-file-opened-by-any-session-of-the-visit.adr.md) and [the decision on phases](../adr/a-phases-tests-and-source-are-the-files-of-its-test-and-code-rows.adr.md). The owner who reads a retry's findings and the maintainers of the step prompts depend on it. Part of the [overview](overview.spec.md).

## Depends on

- `kept-marks.spec.md`: a kept mark is accepted (KMK-B1)
- `../../../tempergraph/docs/specs/visit-session-record.spec.md`: the calls of every session of the visit (VSR-B1)

## Behaviours

### SRC-B1 A rule file the prompt names must be opened

WHEN the check of a step runs and the record of the visit ([VSR-B1](../../../tempergraph/docs/specs/visit-session-record.spec.md)) shows no opening of a rule file that the step's prompt names and the repository holds, and the CLI did not attach it ([SRC-B13](#src-b13-a-rule-the-cli-attached-counts-as-opened)) THE step's check SHALL fail, naming the rule file.

- GIVEN a triage prompt that names `task-notes.rule.md` and `documents.rule.md`, a repository that holds both, and a session that opened `documents.rule.md` and only searched `task-notes.rule.md` WHEN the triage check runs THEN it fails naming `task-notes.rule.md` and does not name `documents.rule.md`
- GIVEN a session that opened every rule file its prompt names WHEN the step's check runs THEN it does not fail for a rule file
- GIVEN a session whose only call on `plan.rule.md` ended with an error WHEN the plan check runs THEN it fails naming `plan.rule.md`
- GIVEN a session that opened `plugins/x/rules/spec.rule.md` and a repository that holds `.claude/rules/temperspec/spec.rule.md` WHEN the discovery check runs THEN it does not fail for `spec.rule.md`
- GIVEN a prompt that names `task-notes.rule.md` and `documents.rule.md` and a repository that holds only `task-notes.rule.md`, and a session that opened neither and read no task note WHEN the check runs THEN it fails naming `task-notes.rule.md` and does not name `documents.rule.md`
- GIVEN attempt 1 that opened every rule file its prompt names and a retry attempt whose session opened none WHEN the check runs after the retry THEN it does not fail for a rule file
- GIVEN a prompt that names two rule files that carry `paths`, attempt 1 that opened one of them and a retry attempt whose session opened neither and made no call on a file either rule governs WHEN the check runs after the retry THEN it fails naming the rule file attempt 1 did not open and does not name the one it opened

### SRC-B2 The prompt tells the session to open the files it names

WHEN a step's prompt names a rule file THE workflow SHALL have the prompt tell the session to open that file with the read tool, not by a search of it, when the repository holds it.

- GIVEN the prompt of each of the seven steps WHEN it is read THEN it tells the session to open each rule file it names that the repository holds with the read tool and says that a search of a rule file is not opening it
- GIVEN the short discovery prompt, which limits the visit to 10 files WHEN it is read THEN it says that the rule files it names do not count in that limit

### SRC-B10 The prompt places the rule files in the repository

WHEN a step's prompt names a rule file THE workflow SHALL have the prompt place that file in the repository, in its `.claude/rules/temperspec/` folder or where the project note names it, and nowhere else.

- GIVEN the prompt of each of the seven steps WHEN it is read THEN it says the rule files it names are in `.claude/rules/temperspec/` of the repository or where the project note names them
- GIVEN the prompt of each of the seven steps WHEN it is read THEN it says nothing of a rule file installed for the whole machine

### SRC-B3 A repository with none of the rule files asks for none

WHEN the check of a step runs in a repository whose `.claude/rules/temperspec/` folder holds none of the rule files the step's prompt names, THE step's check SHALL record the rule-file criterion not applicable, with a message that says the rule files are not in the repository.

- GIVEN a repository with no `.claude/rules/temperspec/` folder WHEN the check of any of the seven steps runs THEN the rule-file criterion is not applicable and its message says the rule files are not in the repository

### SRC-B4 The expand prompt tells the session which rows' files to open

WHEN the expand step is prompted THE workflow SHALL have the prompt tell the session to open, with the read tool, the file of each task row it writes before it writes the row, and the file of each task row it leaves as it is whose Completed cell is empty.

- GIVEN the expand prompt WHEN it is read THEN it tells the session to open, with the read tool, the file of each task row it writes before it writes the row
- GIVEN the expand prompt WHEN it is read THEN it tells the session to open the file of each task row it leaves as it is whose Completed cell is empty
- GIVEN the expand prompt WHEN it is read THEN it does not tell the session to open the file of a task row it leaves as it is with a completed mark

### SRC-B14 The expand prompt says what counts as opening a file

WHEN the expand step is prompted THE workflow SHALL have the prompt tell the session that a read of part of a file with the read tool counts as opening it in any session of the visit ([VSR-B1](../../../tempergraph/docs/specs/visit-session-record.spec.md)), and that a search of a file never does.

- GIVEN the expand prompt WHEN it is read THEN it tells the session that a read of part of a file with the read tool counts as opening it, in any session of the visit
- GIVEN the expand prompt WHEN it is read THEN it tells the session that a search of a file is not opening it

### SRC-B15 The expand prompt tells the session to read the lines a row needs

WHEN the expand step is prompted THE workflow SHALL have the prompt tell the session to find the lines a task row needs with a search and to read those lines with the read tool, giving as the reason that a file read whole for one row can leave no room in the session for the files of the rows after it.

- GIVEN the expand prompt WHEN it is read THEN it tells the session to find the lines a task row needs with a search and to read those lines with the read tool
- GIVEN the expand prompt WHEN it is read THEN it says that a file read whole for one row can leave no room in the session for the files of the rows after it

### SRC-B5 A row's existing file that no session of the visit opened fails the expand check

WHEN the expand check runs on a plan with a task row that names a file that exists in the repository and the record of the visit shows no opening of that file THE expand check SHALL fail.

- GIVEN a row `2.1` that names `src/auth/session.py`, which exists, and sessions of the visit that only searched it WHEN the expand check runs THEN it fails
- GIVEN a row that names `tests/test_new.py`, which does not exist WHEN the expand check runs THEN it does not fail for that row
- GIVEN a first session that opened `src/a.py` and not `src/b.py`, a retry in the same visit that opened only `src/b.py`, and rows that name both files WHEN the expand check runs after the retry THEN it does not fail for either file

### SRC-B11 One finding names every row and path the visit left unopened

WHEN the expand check fails because task rows name existing files that no session of the visit opened THE expand check SHALL make one finding that names each of those rows and its path.

- GIVEN rows `1.1` and `3.2` that name two different unread files WHEN the expand check runs THEN one finding names both rows and both paths
- GIVEN rows `1.2` and `2.3` that name the same unread file WHEN the expand check runs THEN the finding names both rows and the path

### SRC-B12 A row that kept its mark asks for no opening

WHEN the expand check runs on a task row whose completed mark is kept ([KMK-B1](kept-marks.spec.md)) THE expand check SHALL make no finding about the opening of that row's file.

- GIVEN row `1.1` marked `✓ 2026-11-22` by a commit of the run, left as it was by the expand step, and naming `src/a.py`, which no session of the visit opened WHEN the expand check runs THEN it makes no finding about the opening of `src/a.py`
- GIVEN the same row after the expand step rewrote its change and emptied its mark, and `src/a.py` opened only in an earlier visit WHEN the expand check runs THEN it fails naming row `1.1` and `src/a.py`

### SRC-B13 A rule the CLI attached counts as opened

WHEN the check of a step looks for the opening of a rule file and the rule has no `paths` in its front matter, or the attempt's session record shows a read that ended without an error of a file its `paths` match before any write of such a file THE step's check SHALL count the rule as opened, and SHALL fail naming the rule and the file when the attempt's first matching call is a write and no session of the visit opened the rule.

- GIVEN `documents.rule.md`, which has no `paths`, and a session that never opened it WHEN the check runs THEN it does not fail for `documents.rule.md`
- GIVEN `plan.rule.md` with `paths: **/*.plan.md` and a session that read `docs/plans/old.plan.md` and then wrote `docs/plans/new.plan.md` WHEN the plan check runs THEN it does not fail for `plan.rule.md` and its pass names it as attached by path
- GIVEN the same rule and a session whose first call on a plan file wrote `docs/plans/new.plan.md` WHEN the plan check runs THEN it fails naming `plan.rule.md` and `docs/plans/new.plan.md`
- GIVEN a first attempt whose first call on a plan file wrote `docs/plans/new.plan.md`, and a retry attempt whose session read `docs/plans/old.plan.md` and opened no rule file WHEN the plan check runs after the retry THEN it does not fail for `plan.rule.md` and its pass names it as attached by path

### SRC-B6 A phase's source changed before its tests fails the code check

WHEN the code check runs on a plan whose phase has `test` rows and `code` rows and the session record shows the file of a `code` row of the phase changed before the file of any `test` row of the phase was first written (a change or a write being a call of the edit or the write tool that ended without an error, and a file named by rows of several phases counting for the first phase that names it) THE code check SHALL fail, naming the phase and the first source file changed.

- GIVEN phase 2 with the test row file `tests/test_b.py` and the code row file `src/b.py`, and a record that writes `tests/test_b.py` and then edits `src/b.py` WHEN the code check runs THEN it does not fail for phase 2
- GIVEN the same plan and a record that edits `src/b.py` and then writes `tests/test_b.py` WHEN the code check runs THEN it fails naming phase 2 and `src/b.py`
- GIVEN a phase whose `code` rows name `src/b.py` and `src/c.py` and a record that edits `src/c.py`, edits `src/b.py` and then writes `tests/test_b.py` WHEN the code check runs THEN it fails naming phase 2 and `src/c.py`
- GIVEN phases 1 and 3 whose code rows name `src/a.py`, and a record that writes the test of phase 1, edits `src/a.py`, writes the test of phase 3 and edits `src/a.py` again WHEN the code check runs THEN it does not fail for phase 3
- GIVEN a record that edits `src/b.py` and never writes `tests/test_b.py`, as a retry that only repairs the source does WHEN the code check runs THEN it does not fail for the order of phase 2
- GIVEN a `docs` row or a `chore` row whose file the record changes before the phase's test file is written WHEN the code check runs THEN it does not fail for that file
- GIVEN a call that edited `src/b.py` and ended with an error, followed by the write of `tests/test_b.py` and a good edit of `src/b.py` WHEN the code check runs THEN it does not fail for phase 2
- GIVEN a record that reads and searches `src/b.py`, then writes `tests/test_b.py` and then edits `src/b.py` WHEN the code check runs THEN it does not fail for phase 2
- GIVEN a record that edits `src/b.py`, edits it again to restore its first text, and then writes `tests/test_b.py` WHEN the code check runs THEN it fails naming phase 2

### SRC-B7 The quick lane has no phases

WHEN the code check runs on a run in the quick lane THE code check SHALL record the test-first criterion not applicable, with a message that says the quick lane has no phases.

- GIVEN a quick-lane run whose record edits the source file before it writes the test file WHEN the code check runs THEN the test-first criterion is not applicable and its message says the quick lane has no phases

### SRC-B8 Without a session record the criterion does not apply

WHEN a check of this spec runs and the engine gives it no session record, or a record in which a call of the read, edit or write tool has no path, THE check SHALL record each criterion of this spec that needs the record not applicable, with a message that says there is no session record to read.

- GIVEN a run with a stand-in executor that reports tool names only WHEN the rule-file check, the expand check and the code check run THEN each of their session-record criteria is not applicable and its message says there is no session record
- GIVEN the check preview of the code gate WHEN it runs THEN the rule-file and test-first criteria are not applicable
- GIVEN `observe.tool_inputs = off` WHEN the checks run THEN each of their session-record criteria is not applicable

### SRC-B9 A finding quotes no call

WHEN a check of this spec fails a criterion THE check SHALL name in its finding only the rule file, the row, the path and the phase it took from the step's prompt and the plan, and quote no call of the session.

- GIVEN a record with a shell call whose command holds a distinctive word WHEN a check of this spec fails a criterion THEN no finding and no evidence of the check holds the word

### SRC-B16 The order of a phase's files is read from the calls of the checked attempt alone

WHEN the code check judges the order in which a phase's test files and source files were changed, after an attempt that follows an earlier attempt of the same visit, THE code check SHALL read only the calls of the checked attempt's session, and none of the calls of the earlier attempts ([VSR-B1](../../../tempergraph/docs/specs/visit-session-record.spec.md)).

- GIVEN phase 3 with the test row file `tests/test_parse.py` and the code row file `src/parse.py`, a first attempt that wrote `tests/test_parse.py` and edited `src/parse.py`, and a retry attempt that edits `src/parse.py` and then `tests/test_parse.py` WHEN the code check runs after the retry THEN it fails naming phase 3 and `src/parse.py`
- GIVEN the same plan and first attempt, and a retry attempt that edits `tests/test_parse.py` and then `src/parse.py`, as a session that repairs a failed gate does WHEN the code check runs after the retry THEN it does not fail for phase 3

## Acceptance criteria

- SRC-AC1 (SRC-B1): The check of each of the seven steps fails, naming a rule file that its prompt names and the repository holds, for a record that holds no opening of it, and does not fail for a record that holds one
- SRC-AC2 (SRC-B1): A search of a rule file and a call on it that ended with an error do not count as opening it, an opening by another folder's path with the same file name does, and a rule file the repository does not hold is not asked for
- SRC-AC3 (SRC-B1): The rule-file check after a retry attempt does not fail for a rule file that an earlier session of the visit opened, and fails naming a rule file that no session of the visit opened
- SRC-AC4 (SRC-B2): The prompt of each of the seven steps tells the session to open each rule file it names that the repository holds with the read tool and says that a search of a rule file is not opening it, and the short discovery prompt says that the rule files do not count in its limit of 10 files
- SRC-AC13 (SRC-B10): The prompt of each of the seven steps places the rule files it names in `.claude/rules/temperspec/` of the repository or where the project note names them, and says nothing of a rule file installed for the whole machine
- SRC-AC5 (SRC-B3): With none of the rule files of its prompt in the repository's `.claude/rules/temperspec/` folder, the check of each of the seven steps marks the rule-file criterion not applicable and its message says the rule files are not in the repository
- SRC-AC6 (SRC-B4): The expand prompt tells the session to open, with the read tool, the file of each task row it writes before it writes the row and the file of each task row it leaves as it is whose Completed cell is empty, and does not tell it to open the file of a task row it leaves as it is with a completed mark
- SRC-AC19 (SRC-B14): The expand prompt tells the session that a read of part of a file with the read tool counts as opening it in any session of the visit, and that a search of a file does not
- SRC-AC20 (SRC-B15): The expand prompt tells the session to find the lines a task row needs with a search and to read those lines with the read tool, and says that a file read whole for one row can leave no room in the session for the files of the rows after it
- SRC-AC7 (SRC-B5): The expand check fails for an existing file that the record of the visit shows only searched, and does not fail for a file that does not exist or a file that a session of the visit opened
- SRC-AC8 (SRC-B6): The code check fails naming phase 2 and the first source file changed for a record that edits the phase's source files and then writes its test file, also when a later edit of a source file restores it, and does not fail for the reverse order, in which a first edit of an existing test file counts as its write
- SRC-AC9 (SRC-B6): The code check does not fail a phase for a source file that an earlier phase names, for a phase whose test file the record never writes, for a `docs` or `chore` row's file, for a call that ended with an error, or for a read or a search of the source file
- SRC-AC10 (SRC-B7): The code check of a quick-lane run marks the test-first criterion not applicable and says the quick lane has no phases
- SRC-AC11 (SRC-B8): The rule-file, expand and test-first criteria are not applicable, with a message that says there is no session record, for a stand-in executor that reports tool names only, in the check preview and under `observe.tool_inputs = off`
- SRC-AC12 (SRC-B9): The findings and the evidence of a failing check of this spec hold no word of a shell call's command in the record
- SRC-AC14 (SRC-B5): In a fixture in which a first session of the visit misses one existing file and a retry opens only that file, the expand check does not fail for any row's file
- SRC-AC15 (SRC-B11): For two rows that name two different unread files the expand check makes one finding that names both rows and both paths, and for two rows that name one unread file the finding names both rows
- SRC-AC16 (SRC-B12): The expand check makes no finding about the opening of the file of a row whose mark is kept, and fails naming the row and the path for a row whose change was rewritten and whose mark was emptied when no session of the visit opened its file
- SRC-AC17 (SRC-B13): The rule-file check does not fail for a rule with no `paths` that the session never opened, nor for a path-scoped rule whose matching file the session read before it wrote one; it fails naming the rule and the file for a session whose first matching call is a write, and a read that ended with an error attaches nothing
- SRC-AC18 (SRC-B13): After a retry attempt, the rule-file check does not fail for a rule that the retry's own session attached although an earlier session wrote a file the rule governs first, and fails naming a rule that only an earlier session attached
- SRC-AC21 (SRC-B16): The code check after a retry attempt whose own record edits a phase's source file and then its test file fails naming the phase and the source file although the first attempt wrote the test file, and does not fail after a retry attempt whose own record edits the test file and then the source file

## Open questions

- Should a failed test-first criterion send the code step back? It costs a retry session that cannot undo the order: the retry can only write the phase's tests before it touches the source again, or leave the source alone. Until answered: it fails the check, as the task asks. Owner: owner.
- Should the quick lane be checked as one phase made of its note's `Tests` and `Files`? Until answered: not applicable (SRC-B7). Owner: owner.
