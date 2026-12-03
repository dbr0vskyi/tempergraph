# The text of the loop's issues and comments

## Purpose

A person who reads an issue or a comment the loop wrote did not ask for it, and a mention in it notifies someone. This spec states what the first line of such a text says about who wrote it and whether anyone confirmed the write, that no text the loop writes mentions anyone, and how a cause whose detail is not an id is shown. Maintainers who triage the loop's issues and everyone who watches a repository the loop files to depend on it.

## Depends on

- `cause-bindings.spec.md`: the comment on a target of a closed duplicate (BND-B4)
- `cause-prebinding.spec.md`: the comment on a pre-bound issue (PBD-B4)
- `loop-issues.spec.md`: the body of an issue (ISS-B2), the comment on an open loop issue (ISS-B7), the id of the run-log excerpt (ISS-B10)
- `self-improvement.spec.md`: the hidden line of a finding (SIL-B18) and its fingerprint (SIL-B2)

## Does not own

- The labels of a new issue and the sections of its body: `loop-issues.spec.md`
- Which issues the loop reads and matches by their hidden lines: `loop-issues.spec.md`
- Which comment of an issue is a person's: `cause-bindings.spec.md`
- The sentence that opens a comment on a target of a closed duplicate: `cause-bindings.spec.md`
- The sentence that opens a comment on a pre-bound issue: `cause-prebinding.spec.md`
- What a dry run keeps of a write: `loop-filing-state.spec.md`
- The comment a trial leaves on the issues of a proposal: `improvement-proposals.spec.md`

## Behaviours

### LIT-B1 A text of the loop names its writer

WHEN the loop opens an issue or adds a comment for a finding THE loop SHALL make the first line of its text one visible line of fixed words: `Filed by tempergraph's improvement loop, sent with no confirmation.`, or `Filed by tempergraph's improvement loop, sent after a confirmation.` when a person or an agent decided, after the loop built the write, that it be sent.

- GIVEN a new issue, a comment on an open loop issue ([ISS-B7](loop-issues.spec.md)), a comment on a pre-bound issue ([PBD-B4](cause-prebinding.spec.md)) and a comment on a target ([BND-B4](cause-bindings.spec.md)), each sent with no confirmation WHEN each is read THEN its first line is `Filed by tempergraph's improvement loop, sent with no confirmation.`
- GIVEN a write that a person or an agent decided to send after the loop built it WHEN its text is read THEN its first line is `Filed by tempergraph's improvement loop, sent after a confirmation.`
- GIVEN a new issue WHEN its body is read ([ISS-B2](loop-issues.spec.md)) THEN the hidden line of its fingerprint ([SIL-B18](self-improvement.spec.md)) and its cause line follow the first line, each on a line of its own, and the first line holds no value of the run

### LIT-B2 A text of the loop mentions no one

WHEN the loop writes the title of an issue or the text of an issue or a comment for a finding THE loop SHALL write no `@` in it, leaving out each value that holds one.

- GIVEN a run whose model id holds `@` WHEN its finding files THEN no title, issue body or comment holds `@` and that model id is in none of them
- GIVEN a unit whose name holds `@` and, for its finding, a comment on an open loop issue, a comment on a pre-bound issue and a comment on a target WHEN each is read THEN none holds `@`
- GIVEN a model id and a unit name that hold no `@` WHEN their finding files THEN `## Environment` shows the model id and `## Summary` the unit name

### LIT-B3 A cause's detail that is not an id is not shown

WHEN the detail of a cause, what follows its first `:`, holds `@` or is not an id as [ISS-B10](loop-issues.spec.md) describes one THE loop SHALL show in its place a fixed word, the same whatever the detail, wherever the title or the text of an issue or a comment shows the cause.

- GIVEN a cause `unknown_tool_name` whose detail, a tool name, holds `@` WHEN its finding files THEN the title and `## Summary` show the cause's code and a fixed word where the detail stood, and no comment of that cause shows the tool name
- GIVEN two causes of one code whose tool names hold `@` and differ WHEN both file THEN two issues open with the same title, and the hidden lines of each hold the fingerprint ([SIL-B2](self-improvement.spec.md)) and the cause key ([ISS-B7](loop-issues.spec.md)) of its own cause as it is
- GIVEN a cause whose detail is an id WHEN its finding files THEN the title and `## Summary` show the detail

## Acceptance criteria

- LIT-AC1 (LIT-B1): Against a fake code host, the body of a new issue, and the text of a comment on an open loop issue, of a comment on a pre-bound issue and of a comment on a target, each begin with the line for a write sent with no confirmation and keep each of their hidden lines on a line of its own after it; the line for a write sent after a confirmation ends with `sent after a confirmation.`; and a canary placed in the run's free text is in no first line
- LIT-AC2 (LIT-B2): Against a fake code host, a fixture run whose model id, unit name and unknown tool name each hold `@` files an issue and each kind of comment, no title, body or comment holds `@`, and a model id and a unit name that hold none are shown
- LIT-AC3 (LIT-B3): Against a fake code host, a cause whose detail holds `@` and one whose detail holds a space show a fixed word for the detail in the title, in `## Summary` and in each kind of comment, two such causes that differ only in their details open two issues with the same title and with the hidden lines of their own causes, and a cause whose detail is an id shows it
