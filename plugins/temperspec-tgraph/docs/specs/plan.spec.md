# plan

## 1. Overview

The plan traces every acceptance criterion to requirements and phases, states its complexity, and agrees with the specs

Part of the [overview](overview.spec.md).

## 6. Acceptance criteria

- [ ] ts-plan-form The plan has each section the plan rule requires, with the status `planned` and a completed mark only on a row that kept its mark through a trip back (KMK-B1 to KMK-B4), and every task row of a simple plan passes the row rules of PRW-B1 to PRW-B5
- [ ] ts-plan-trace Every acceptance criterion in the triage note is named by at least one plan requirement, and in a simple plan by a proof row with its test file and command
- [ ] ts-plan-links In a simple plan every task row names a requirement of the plan, every requirement is named by a row, and every document that an item under Docs to update begins with is the file of a docs row, so that a document made false by the work is not left as it was (PDL-B1 to PDL-B3)
- [ ] ts-plan-size The complexity value matches the plan's measured signs
- [ ] ts-plan-scope No requirement or task row says it does less than asked (a stub, a placeholder, for now, a later task)
- [ ] ts-plan-ruleread Each rule file the plan prompt names (plan.rule.md, documents.rule.md) that the repository holds under .claude/rules/temperspec/ is opened with the read tool in the session
- [ ] ts-plan-commit Every file the plan step changed is committed
- [ ] ts-plan-spec No plan requirement contradicts a behaviour of a spec the plan references

## 7. Package facts

- [ ] ts-plan-reading The plan prompt tells the session to start from the hand-off's reading list and to open another file only for what the list does not answer
