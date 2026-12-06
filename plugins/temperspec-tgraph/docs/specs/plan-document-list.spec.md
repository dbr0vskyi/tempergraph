# Plan document list

## Purpose

Which lines of a plan's `## 4. Docs to update` section list a document the change makes false, what the plan check and the expand check do with a listed document that no `docs` row changes, and what the plan rule and the briefs of the plan step and the expand step tell a writer about the section. A *list item* is a line that starts, after any indentation, with `-`, `*`, or a number followed by `.` or `)`, and then a space. A *path* is text that holds a `/` or ends with `.md`. A list item *begins with a path* when the first thing after its marker is a code span whose text is a path, or a file name that ends with `.md` written without a code span. A list item lists at most one document, the path it begins with; the rest of the item is its reason and is never read. A `docs` row is a task row of kind `docs` ([plan rows](plan-rows.spec.md)). The plan check reads the section only in a simple plan, which carries its own task rows; the expand check reads it in the plan it expands. The plan step, the expand step and the owner who reads a plan depend on it. Part of the [overview](overview.spec.md).

## Does not own

- What a task row is, its kinds and which rows are refused: `plan-rows.spec.md`
- The other sections of a plan, its complexity and its trace to the task's criteria: `plan.spec.md`
- The task rows of an expanded plan and the other criteria of the expand check: `expand.spec.md`
- That a file the repository declares as the output of a regeneration gets no task row: `regeneration.spec.md`

## Behaviours

### PDL-B1 A listed document that no docs row changes fails the plan

WHEN a list item of a plan's Docs to update section begins with a path that is not the file of a `docs` row THE plan check of a simple plan and the expand check SHALL fail the plan with a finding that names that path.

- GIVEN a simple plan whose section holds the item `` - `docs/guide.md`: the install steps change `` and whose rows hold no `docs` row for `docs/guide.md` WHEN the plan check runs THEN it fails with a finding that names `docs/guide.md`
- GIVEN an expanded plan whose section holds the items `- None` and `- README.md: the install steps change` and whose rows hold no `docs` row for `README.md` WHEN the expand check runs THEN it fails with a finding that names `README.md`
- GIVEN the item `` - `docs/a.md`: renamed, see also `docs/b.md` `` and a `docs` row for `docs/a.md` only WHEN either check runs THEN it makes no finding about `docs/b.md`

### PDL-B2 A line that is not a list item beginning with a path lists no document

WHEN a line of a plan's Docs to update section is not a list item that begins with a path THE plan check of a simple plan and the expand check SHALL make no finding about any path the line names.

- GIVEN the item `` - None. The generated file `out/report.md` is not updated. `` and no `docs` row for `out/report.md` WHEN either check runs THEN it makes no finding about `out/report.md`
- GIVEN the paragraph `` The file `docs/guide.md` is not updated. `` and no `docs` row for `docs/guide.md` WHEN either check runs THEN it makes no finding about `docs/guide.md`
- GIVEN the item `` - Not updated: `docs/guide.md` `` and no `docs` row for `docs/guide.md` WHEN either check runs THEN it makes no finding about `docs/guide.md`

### PDL-B3 The finding says what the plan would leave false

WHEN the plan check or the expand check fails a plan for a listed document that no `docs` row changes THE finding SHALL say that the document would be left as it was although the change makes it false.

- GIVEN a simple plan that lists `docs/guide.md` and has no `docs` row for it WHEN the plan check fails it THEN the finding for `docs/guide.md` says that the document would be left as it was although the change makes it false
- GIVEN an expanded plan that lists `README.md` and has no `docs` row for it WHEN the expand check fails it THEN the finding for `README.md` says the same

### PDL-B4 The briefs say that only a list item beginning with a path lists a document

WHEN the plan step and the expand step are briefed THE workflow SHALL tell each that only a list item that begins with a document's path lists that document under Docs to update.

- GIVEN the plan rule, the prompt of the plan step and the prompt of the expand step WHEN each is read THEN each says that a list item that begins with a document's path lists it
- GIVEN the same three texts WHEN each is read THEN each says that a sentence, and a list item that begins with other words, lists no document

### PDL-B5 The briefs name the one way to say that no document is updated

WHEN the plan step and the expand step are briefed THE workflow SHALL tell each that the one way to say that no document is updated is a list item that begins with the word `None`.

- GIVEN the plan rule, the prompt of the plan step and the prompt of the expand step WHEN each is read THEN each gives a list item that begins with `None` as the one way to say that no document is updated
- GIVEN the example plan of the plan rule WHEN the plan check reads it THEN it makes no finding about the Docs to update section

## Acceptance criteria

- PDL-AC1 (PDL-B1): The plan check on a fixture simple plan and the expand check on a fixture expanded plan each fail and name the path of a listed item that no `docs` row changes, for an item that opens with the path in a code span and carries a reason, for one that opens with the file name written without a code span and for a numbered one, each with and without a `None` item beside it, and each makes no finding about a second path inside such an item
- PDL-AC2 (PDL-B2): The plan check on a fixture simple plan and the expand check on a fixture expanded plan each make no finding about a path that no `docs` row changes when it is named in an item that opens with `None`, `none`, `NONE` or `None.` followed by a sentence, in a paragraph, or in an item that opens with other words
- PDL-AC3 (PDL-B3): The finding that the plan check and the expand check give for a listed document that no `docs` row changes says that the document would be left as it was although the change makes it false
- PDL-AC4 (PDL-B4): The plan rule, the prompt of the plan step and the prompt of the expand step each say that a list item that begins with a document's path lists it, and that a sentence or a list item that begins with other words lists no document
- PDL-AC5 (PDL-B5): The plan rule, the prompt of the plan step and the prompt of the expand step each give a list item that begins with `None` as the one way to say that no document is updated, and the plan check makes no finding about the Docs to update section of the plan rule's example
