# expand

## 1. Overview

Every phase of a complex plan has task rows with tests first and verification commands that run

Part of the [overview](overview.spec.md).

## 6. Acceptance criteria

- [ ] ts-exp-rows Every phase of the plan has at least one task row, a completed mark only on a row that kept its mark through a trip back (KMK-B1 to KMK-B4), and the plan's status is still `planned`
- [ ] ts-exp-tests Every code row is preceded by a test row that names an acceptance criterion id, every acceptance criterion of the task that the thread's adjustment does not leave out (CTD-B10) has a proof row with its test file and command, with every task row passing the row rules of PRW-B1 to PRW-B5
- [ ] ts-exp-links Every task row names a requirement of the plan, every requirement is named by a row, and every document that an item under Docs to update begins with is the file of a docs row, so that a document made false by the work is not left as it was (PDL-B1 to PDL-B3)
- [ ] ts-exp-commands Every verification command in the plan resolves against the repository's allowed commands
- [ ] ts-exp-scope No task row says it does less than asked (a stub, a placeholder, for now, a later task)
- [ ] ts-exp-ruleread Each rule file the expand prompt names (plan.rule.md) that the repository holds under .claude/rules/temperspec/ is opened with the read tool in the session
- [ ] ts-exp-opened A task row that names a file that exists in the repository, unless its completed mark is kept (KMK-B1), has that file opened with the read tool in a session of the expand step's visit (SRC-B5, SRC-B12)
- [ ] ts-exp-commit Every file the expand step changed is committed
- [ ] ts-exp-design Every task row implements a requirement of the plan with no change to the plan's design
- [ ] ts-exp-pins The verification list of the expanded plan runs every test file that pins what the plan edits, being a test that carries an id of a spec the plan edits, tests the form of such a spec or names an edited file by its path, where a test of the last kind may instead be named in the plan with why it is not run (VFL-B6)
