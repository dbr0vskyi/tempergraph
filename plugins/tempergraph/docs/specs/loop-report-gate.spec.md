# The publish gate of the loop's reports

## Purpose

Before the loop sends a report, keeps it waiting in the outbox or keeps it as a draft, it reads the report as built: the value of each field it holds. A value that the type of its field does not admit, or that is shaped like a credential, withholds the whole report, with a record that names the field and holds no part of the value. This spec owns what counts as a credential shape and what the gate does with a refused value; which fields a report may hold and what each type admits is the list of report fields. The maintainers of the engine's tracker, the owners of the workflows that the loop reports on and the people on whose machines the loop runs depend on it as the last check, after each writer has already left out the values that its own type refuses.

## Depends on

- `loop-filing-state.spec.md`: a report that is neither sent nor kept waiting is withheld with its reason (LFS-B17)
- `loop-report-fields.spec.md`: a part that its type does not admit reads not recorded (LRF-B17); the form of a digest, a version, a time, a number and a flag (LRF-B6)

## Does not own

- The list of report fields, the types and what each type admits: `loop-report-fields.spec.md`
- The reasons a report is withheld, what a dry run keeps and how `improve reports` lists them: `loop-filing-state.spec.md`
- The pattern scrubber of persisted and published text: `security.spec.md`

## Behaviours

### LRG-B1 A credential shape is refused in every string type

WHEN the loop writes a value of type `id`, `enum`, `path`, `model name`, `tool name`, `engine text` or `package text` THE loop SHALL write no part of a value that holds a run of 20 or more letters and digits with a letter and a digit in it, or a word that starts with `sk-`, `ghp_`, `xox`, `AKIA` or `eyJ`, whatever its field, and show `not recorded` where a line of the report names the part ([LRF-B17](loop-report-fields.spec.md)).

- GIVEN a model name that an executor reported as a word of 19 letters and digits and another of 20 with a digit in it WHEN each is written THEN the first is written and the second is in no report
- GIVEN a word of 20 letters and no digit that names a tool the executor maps WHEN it is written THEN it is written
- GIVEN a word of 12 characters that starts with `eyJ` WHEN it is written in a field of type `id` THEN it is in no report

### LRG-B2 The gate reads the values of the built report

WHEN a report has been built THE loop SHALL read its values before it sends the report, keeps it waiting or keeps a draft, and when a value is one that the type of its field does not admit or is shaped like a credential (LRG-B1) withhold the report with the reason `refused_value` ([LFS-B17](loop-filing-state.spec.md)) and record one `loop_result` record with op `refused_value` that holds the field's name, its section and the report's fingerprint and no part of the value.

- GIVEN a built report that holds, in a field that the list of report fields declares, a value of two words as an `enum` or a word that no declaration of the workflow and no assignment of the engine names as an `id` WHEN the loop would send it THEN nothing is sent, nothing waits in the outbox, one `loop_result` record names the field and its section, and `improve reports` lists the report as withheld with the reason `refused_value`
- GIVEN a built report that holds a credential-shaped word in a field of type `id` WHEN a dry run ends THEN no draft is kept, no `would_file` record is written, and the `loop_result` record holds the field's name, its section and the fingerprint and no part of the word
- GIVEN a built report whose every value its type admits WHEN it is built THEN it is sent and no `refused_value` record is written

### LRG-B3 A value of a type with a form of its own is read by that form alone

WHEN the loop writes a value of type `digest`, `version`, `time`, `number` or `flag` THE loop SHALL read it by the form of its type alone ([LRF-B6](loop-report-fields.spec.md)), so that no value of such a field is refused as a credential shape.

- GIVEN a commit hash of 40 hexadecimal digits in a field of type `digest` WHEN the report is built THEN the hash is written and the report is sent
- GIVEN a value of 40 letters and digits with a letter after `f` in a field of type `digest` WHEN the report is built THEN it is in no report, as the form of its type refuses it

## Acceptance criteria

- LRG-AC1 (LRG-B1): A fixture value in a field of each of the types `id`, `enum`, `path`, `model name`, `tool name`, `engine text` and `package text` that holds a run of 20 letters and digits with a letter and a digit in it, and one that starts with each of `sk-`, `ghp_`, `xox`, `AKIA` and `eyJ`, is in no report, and a run of 19 such characters and a run of 20 letters with no digit are written where their type admits them
- LRG-AC2 (LRG-B2): A fixture writer that puts a credential-shaped value in a field of each type of LRG-B1, one that puts a value of two words in a field of type `enum`, and one that puts a word that no declaration of the workflow and no assignment of the engine names in a field of type `id`, each leave no issue, no comment, no outbox entry and no draft, one `loop_result` record with op `refused_value` that holds the field's name, its section and the fingerprint and no part of the value, and a withheld report with the reason `refused_value`, in a filing and in a dry run, and a report whose every value its type admits is filed
- LRG-AC3 (LRG-B3): A fixture report that holds a commit hash of 40 hexadecimal digits in a field of type `digest`, a version and a time is filed, and a value of 40 letters and digits with a letter after `f` in that digest field is in no report
