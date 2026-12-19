# plan

## 1. Overview

The plan traces every acceptance criterion to requirements and phases, states its complexity, and agrees with the specs

Part of the [overview](overview.spec.md).

## 6. Acceptance criteria

- [ ] ts-plan-form The plan has each section the plan rule requires, with the status `planned` and a completed mark only on a row that kept its mark through a trip back (KMK-B1 to KMK-B4), and every task row of a simple plan passes the row rules of PRW-B1 to PRW-B5
- [ ] ts-plan-trace Every acceptance criterion in the triage note that the thread's adjustment does not leave out (CTD-B10) is named by at least one plan requirement, and in a simple plan by a proof row with its test file and command
- [ ] ts-plan-links In a simple plan every task row names a requirement of the plan, every requirement is named by a row, and every document that an item under Docs to update begins with is the file of a docs row, so that a document made false by the work is not left as it was (PDL-B1 to PDL-B3)
- [ ] ts-plan-size The complexity value matches the plan's measured signs
- [ ] ts-plan-scope No requirement or task row says it does less than asked (a stub, a placeholder, for now, a later task)
- [ ] ts-plan-ruleread Each rule file the plan prompt names (plan.rule.md, documents.rule.md) that the repository holds under .claude/rules/temperspec/ is opened with the read tool in the session
- [ ] ts-plan-commit Every file the plan step changed is committed
- [ ] ts-plan-spec No plan requirement contradicts a behaviour of a spec the plan references
- [ ] ts-plan-pins The verification list of a simple plan runs every test file that pins what the plan edits, being a test that carries an id of a spec the plan edits, tests the form of such a spec or names an edited file by its path, where a test of the last kind may instead be named in the plan with why it is not run (VFL-B1 to VFL-B4, VFL-B7)
- [ ] ts-plan-budget No spec the plan edits is over 400 lines or 30,720 bytes when the plan check runs (VFL-B5)
- [ ] ts-plan-arch No plan row contradicts an architectural behaviour, a `Does not own` row or an accepted decision record of a spec that owns the file the row changes, as the plan check gives them from the file-to-spec index (ABH-B23 to ABH-B25)

## 7. Package facts

- [ ] ts-plan-reading The plan prompt tells the session to start from the hand-off's reading list and to open another file only for what the list does not answer
