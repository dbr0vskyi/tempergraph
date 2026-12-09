# A step's check counts a rule file opened by any session of the visit

## Context

A retry runs a fresh session, and the rule-file criterion of a step read only that session's calls, so a retry that fixed another finding failed for rule files an earlier session of the visit had opened: three threads lost an operator's answer to it, one after three failures in one unit with its retry budget spent (`batch-queue/tasks/k1-process-checks-read-the-whole-unit.md`, Evidence). The owner decided that a rule file opened by any session of the same visit counts.

This record replaces [`a-step-check-confirms-that-each-rule-file-its-prompt-names-was-opened`](a-step-check-confirms-that-each-rule-file-its-prompt-names-was-opened.adr.md) whole. It changes one point of that decision, the record the check reads, from the attempt's own session to every session of the visit, and restates the rest.

## Current state

- `_ruleread` in `plugins/temperspec-tgraph/workflow/temperspec/checks.py` (lines 205-238) serves the rule-file criterion of seven steps and reads the calls of the attempt's own session (`_record`, lines 129-138; SRC-B1, SRC-B8).
- The engine gives a check `visit_session`, the calls of the attempt and of each earlier attempt of the same visit in order, as one list that marks no session end (`plugins/tempergraph/engine/src/tempergraph/run/checks.py` lines 103-108; VSR-B1, VSR-B2).
- The expand check of the files a task row names already reads `visit_session` (`_visit_record`, `checks.py` lines 141-150 and 288; SRC-B5).
- The CLI attaches a rule to the session that reads a file the rule governs, and the check infers it from that session's calls (`_arrived`, `checks.py` lines 189-202; SRC-B13).
- The replaced record decides that the record is the attempt's own session and that a retry opens the files again, because a retry is a fresh session that is not resumed (its Context and Decision; PRM-B5).

## Forces

- C1 (constraint): The check reads only what the engine gives it, `session` and `visit_session`, and none after a stand-in executor, in a preview or under hidden tool inputs. Source: CHK-B24, CHK-B25, VSR-B1, VSR-B2
- C2 (constraint): A rule file counts through a read call that ended without an error or an attachment by the CLI, never through a search, and a finding quotes no call. Source: SRC-B1, SRC-B9, SRC-B13
- C3 (constraint): A rule file opened by any session of the same visit counts. Source: the owner's decision on criterion 1 of `batch-queue/tasks/k1-process-checks-read-the-whole-unit.md`
- F1: A retry that fixes another finding is not failed for a rule file an earlier session of the visit opened.
- F2: A rule file that no session of the visit opened still fails the step.
- F3: A retry's session is fresh and holds none of the text an earlier session read (PRM-B5).
- F4: A retry whose own session had a rule attached still passes, whatever an earlier session wrote first.
- F5: The check needs nothing from the engine that it does not give.

## Options considered

### A. Count an opening by any session of the visit and judge an attachment on the attempt's own session

How it works: the check looks for the read-tool opening in `visit_session` and for the attachment in the attempt's own calls, as SRC-B13 says; the prompts, the files asked for and the not-applicable cases stay as they are.
For: C3, F1, F2, F4, F5. Against: F3.

### B. Count only the attempt's own session

How it works: the retry opens the files again, as the replaced record decided.
For: F3. Against: breaks C3, and fails F1.

### C. Count any session for opening and attachment alike, over the whole list of the visit

How it works: the check reads `visit_session` for both and decides on the first call that touches a file the rule governs.
For: C3, F1, F2, F5. Against: F4, since a write in an earlier session before the rule arrived fails a retry whose own session read a governed file first.

### D. Count an earlier opening only while the rule file is unchanged since

How it works: the check compares the rule file with its text at the opening.
Against: breaks C1, since a call carries no instant and the check holds no earlier text.

### E. Another way to hold a step to its rule files

How it works: carry the part of the rule a step must follow in each prompt, or ask only the rule files of the types the session wrote through a map from each rule's `paths`, or leave it to the format checks and the judges, which are the replaced record's other options.
For: F5. Against: F2, since a step that never read a rule is found only by a wrong format, after a session's cost; the first copies rule text into seven prompts and the second adds a map that can be wrong.

## Decision

We will take option A: keep the rule text in the rule files and have each step's check confirm from the session record that the visit opened every rule file its prompt names, as [the spec](../specs/session-record-checks.spec.md) says:

- A rule file is named when its file name appears in the step's prompt file, so no second list can drift from it.
- A rule file is opened by a call of the read tool that ended without an error and whose target ends in the file's name, in any folder; a search or a listing never counts, and a partial read counts because the record keeps no range.
- The record is the visit's: a rule file opened by any session of the unit's current visit counts, the attempt's own session included; a trip back starts a new visit, and an opening in an earlier visit counts for nothing.
- A rule the CLI attached counts as opened, judged on the attempt's own session alone (SRC-B13); an attachment in an earlier session counts for nothing.
- Only a rule file the repository holds under `.claude/rules/temperspec/` is asked for; with none held the criterion does not apply and says so; a rule file that only the machine holds is no case of its own ([ECC-B16](../../../tempergraph/docs/specs/executor-claude-code.spec.md), [PNR-B7](../specs/project-note.spec.md)).
- With no record the criterion does not apply (SRC-B8), and a finding names the rule file and quotes no call (SRC-B9).
- Each prompt that names a rule file tells the session to open it with the read tool and that a search is not opening it, the short discovery prompt says the rule files do not count in its 10 files, and no prompt carries rule text.

## Decision rationale

C1 is met: the check reads `visit_session` and `session` as the engine gives them and judges nothing they do not show. C2 is met: openings and attachments count as before and a finding names the rule file only. C3 is met by the third point of the decision. F1 is met: an opening by an earlier attempt of the visit is in the list at the retry's check (VSR-B1). F2 is met: a rule file that no session of the visit opened fails with the same finding. F3 is given up: a retry that opened nothing passes on an opening it never saw, because the owner chose F1 over F3 and the format checks and the judges still grade what the retry wrote. F4 is met by judging an attachment on the attempt's own session, which option C gives up. F5 is met: no instant, mark or file text is needed.

## Consequences

- A retry that fixes another finding passes the rule-file criterion when an earlier session of its visit opened the files, and a rule file that no session of the visit opened fails as before, at the cost of a retry session.
- A rule that only an earlier session had attached counts for nothing in a retry that reads no file the rule governs and opens no rule file; that retry fails and its finding says to open the file.
- The rule-file criterion and the expand check read the same record, and every other criterion of the spec reads the attempt's record alone.

## Risks

- A retry writes against a rule it never read, because its fresh session holds none of the text an earlier session read. Limited by: the format checks and the judges grade what the retry wrote, and a rule file that no session of the visit opened still fails. Noticed by: a reviewed retry that breaks a rule whose file only an earlier session of its visit opened.
- A rule file is edited between two sessions of a visit and a retry passes on an opening of the old text. Limited by: a rule file changes by a person's edit between runs, not inside one visit. Noticed by: a format finding on a retry after an edit of a rule file the visit had opened.
- A retry whose first session had a rule attached, and which reads no governed file and opens no rule file, fails and costs one read. Limited by: its finding names the rule file and its fix says to open it with the read tool. Noticed by: a `check` record of a retry that fails the rule-file criterion for a rule attached in an earlier session.

## Assumptions

- A1: `visit_session` holds the calls of each earlier attempt of the same visit, in order, with the attempt's own calls last. Check: `plugins/tempergraph/engine/tests/test_session_record.py` lines 326-335. If wrong: the check sees only the retry's calls and fails the retry as before.
- A2: A rule file does not change between the sessions of one visit. Check: compare the rule folder at the start of each session of a visit. If wrong: a retry passes on an opening of text that is gone.
- A3: The same step in the same attempt chain of a unit is one visit, and a trip back starts a new chain (VSR-B1). Check: the second scenario of VSR-B1. If wrong: an opening in an earlier visit would count and the check would read another record.
- A4: An attachment is a fact of one session, and an earlier session's attachment need not count. Check: ask the owner, who has not been asked. If wrong: a retry whose first session had a rule attached fails for a rule the visit held, and the check reads attachments over the earlier calls as one list.

## Revisit when

- A reviewed retry session breaks a rule whose file only an earlier session of its visit opened.
- A retry fails the rule-file criterion for a rule that an earlier session of its visit had attached.
- The engine marks where a session ends in `visit_session`.
- The engine can say what part of a file a read covered.
