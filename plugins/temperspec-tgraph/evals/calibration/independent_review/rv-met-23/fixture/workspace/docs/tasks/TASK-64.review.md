# Review: TASK-64

## Findings

1. `docs/specs/caller-records.spec.md:12` not blocking: "recorded by its caller" in this scenario is ambiguous: the caller could be the interface or the person pressing the button. In addition, the behaviour right above packs two outcomes into a single sentence, which criterion 3 disallows.
2. `docs/specs/caller-records.spec.md:18` not blocking: behaviour 14 remains in the brackets of the first criterion, whose text has been narrowed to the relay cases of behaviour 4. As the interface scenarios of behaviour 14 are flagged as unbuilt, no criterion currently promises a test that does not exist.
