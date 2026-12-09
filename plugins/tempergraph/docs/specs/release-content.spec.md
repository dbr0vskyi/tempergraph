# Release content

## Purpose

A release is read by people who do not read each change note in full. This spec owns the release content they read instead: one line and one topic for each change note, and for the version a summary, highlights, the steps to take when upgrading and, for the engine, a title and an intro. It owns where that content is written, when it is consistent, the check that holds it before a version is raised, the check that keeps the notes of a released version as released and the skill of the `tempergraph` plugin that writes it (the skill). The release body made from it is [VRL](version-releases.spec.md) and the site post is [SBD](site-build.spec.md). In this spec the notes of a version are its change notes as [VER-B21](version-metadata.spec.md) locates them, a note is an entry of them ([VER-B9](version-metadata.spec.md)), a raised version is one that [VER-B20](version-metadata.spec.md) asks notes for, the repository check is the one [VER-B29](version-metadata.spec.md) names, a word is a part of a text between white space and a code span is a text between backticks. Release content is consistent when its parts have the shapes of RLC-B1, it has a summary and a highlight, every note has exactly one line of at most 200 characters, no line and no step names an id that is no note's, and every note that is `breaking` or has a migrate action other than `none` is named by a step that has a text.

## Depends on

- `version-metadata.spec.md`: the entries of a version's notes (VER-B9), the raised version (VER-B20), where the notes live (VER-B21), the repository check and what makes notes empty (VER-B29)

## Does not own

- The release body made from release content, and the command that rewrites a release: `version-releases.spec.md`
- The site post of a release and the date that publishes it: `site-build.spec.md`
- The other fields of an entry, among them the `note` paragraph and the `migrate` block: `version-metadata.spec.md`

## Behaviours

### RLC-B1 Where release content is written

WHEN the version of a plugin is raised ([VER-B20](version-metadata.spec.md)) THE change notes of that version SHALL hold in each entry a `line`, one sentence for a reader, and a `group`, the topic the line is listed under, and in an object `release` a `summary`, a list `highlights` of texts, a list `upgrade` of steps (each with a `text` and the `ids` of the notes it is for), an optional `terms` text and, in the engine plugin's notes, a `title` and an `intro`.

- GIVEN notes whose entries each hold a `line` and a `group` and whose `release` holds a `summary`, one highlight and no step WHEN the repository check reads them for a raised version THEN it finds no part missing
- GIVEN the notes of a plugin other than the engine plugin whose `release` holds no `title` and no `intro` WHEN the repository check reads them for a raised version THEN it finds no part missing

### RLC-B2 A written content file

WHEN the notes of an engine version hold no `release` and the file `site/blog/releases/<version>.json` exists THE release content of that version SHALL be read from that file, whose `summary`, `terms`, `highlights` and `upgrade` are those of `release` and whose `groups` each hold a topic as `title` and its `lines`, each line an `id` and a `text`.

- GIVEN an engine version whose notes hold no `release` and a file with a summary, a highlight and one group that has a line for each note WHEN its release content is read THEN the summary, the highlight and the lines are those of the file
- GIVEN an engine version whose notes hold `release` and a file of its version WHEN its release content is read THEN the release content is `release` and the file is not read
- GIVEN a plugin other than the engine plugin whose notes hold no `release` and a file `site/blog/releases/<version>.json` of its version WHEN its release content is read THEN it has none

### RLC-B3 Notes without release content are read like any other

WHEN the notes of a version hold no `line`, no `group` or no `release` THE engine's upgrade check, the tag job and the site build SHALL read the rest of the notes as they read notes that hold these.

- GIVEN a child workflow's notes whose entries hold no `line` and no `group` WHEN a parent workflow's upgrade check reads them THEN it reads each entry's detect rules and migrate action

### RLC-B4 Only a raised version is read

WHEN the repository check reads a plugin whose version is not raised ([VER-B20](version-metadata.spec.md)) THE repository check SHALL leave the `line`, the `group` and the `release` of its notes unread.

- GIVEN a plugin whose version is the same at the head and at the base and whose notes hold no `line` and no `release` WHEN checked THEN the check finds nothing wrong with the notes
- GIVEN a plugin with no manifest at the base and notes that hold no `line` WHEN checked THEN the check reads its notes as those of a raised version

### RLC-B5 A line and a topic for every note

WHEN the repository check reads the notes of a raised version and an entry has no `line` or no `group`, or a `line` of more than 25 words or of more than 200 characters, THE repository check SHALL fail the plugin, naming the notes file and the entry's `id`.

- GIVEN a raised version with an entry that has no `line` WHEN checked THEN the check exits non-zero and names the notes file and the entry's `id`
- GIVEN a raised version with a `line` of 26 words WHEN checked THEN the check fails naming the notes file and the entry's `id`
- GIVEN a raised version whose every `line` has 25 words and fewer than 200 characters and whose entries each have a `group` WHEN checked THEN the check passes them

### RLC-B6 A summary and highlights

WHEN the repository check reads the notes of a raised version and they hold no `release`, or `release` has no `summary`, a `summary` of more than 80 words or no highlight, THE repository check SHALL fail the plugin, naming the notes file.

- GIVEN a raised version whose notes hold no `release` WHEN checked THEN the check exits non-zero and names the notes file
- GIVEN a `summary` of 81 words WHEN checked THEN the check fails naming the notes file
- GIVEN a `summary` of 80 words and one highlight WHEN checked THEN the check passes them

### RLC-B7 The title and the intro of an engine version

WHEN the repository check reads the notes of a raised engine version and `release` has no `title`, a `title` of more than 12 words, no `intro` or an `intro` of more than 60 words, THE repository check SHALL fail the plugin, naming the notes file.

- GIVEN a raised engine version whose `release` has no `title` WHEN checked THEN the check fails naming the notes file
- GIVEN a raised engine version with a `title` of 12 words and an `intro` of 60 words WHEN checked THEN the check passes them
- GIVEN a raised version of another plugin whose `release` has no `title` and no `intro` WHEN checked THEN the check passes it

### RLC-B8 What to do when upgrading

WHEN the repository check reads the notes of a raised version and an entry is `breaking` or has a migrate action other than `none` and no step that has a `text` names its `id`, or a step names an id that no entry has, THE repository check SHALL fail the plugin, naming the notes file and that id.

- GIVEN a `breaking` entry that no step names WHEN checked THEN the check fails naming the notes file and the entry's `id`
- GIVEN an entry with the migrate action `owner` that a step with a `text` names WHEN checked THEN the check passes it
- GIVEN a step whose `ids` hold an id that no entry has WHEN checked THEN the check fails naming the notes file and that id

### RLC-B9 A code span that the notes do not state

WHEN the repository check reads the notes of a raised version and a line holds a code span whose text occurs in none of the `subject`, `note` and `migrate` strings of its entry, or the summary, a highlight, a step, the terms, the title or the intro holds one that occurs in none of those strings of any entry, THE repository check SHALL fail the plugin, naming the notes file and the code span.

- GIVEN a line with a code span that its entry's `subject`, `note` and `migrate` strings do not hold WHEN checked THEN the check fails naming the notes file and the code span
- GIVEN a line whose code span occurs in its entry's `note` WHEN checked THEN the check passes it
- GIVEN a highlight whose code span occurs in the `note` of another entry WHEN checked THEN the check passes it

### RLC-B10 Writing release content

WHEN a person or an agent asks the skill to write or to improve the release content of a version THE skill SHALL write the `line` and the `group` of its entries and its object `release` in the version's change notes and SHALL change no other field of them.

- GIVEN notes whose entries hold no `line` and no `group` WHEN the skill is asked to write their release content THEN each entry holds a `line` and a `group`, `release` is present and no other field differs
- GIVEN notes that hold release content and a request to improve the summary WHEN the skill has run THEN only the `summary` differs

### RLC-B11 Names only what the notes state

WHEN the skill writes a line, the summary, a highlight, a step, the terms, the title or the intro THE skill SHALL name a verb, an option, a field or a key only in a code span that occurs in the texts of the version's notes.

- GIVEN a note whose text names an option WHEN the skill writes its line and names that option THEN the option stands in a code span
- GIVEN an option that no text of the notes names WHEN the skill writes the summary THEN the summary holds no code span with that option

### RLC-B12 The skill ends with the check

WHEN the skill has written release content in a repository that holds `.github/check-versions.py` THE skill SHALL run the repository check on the version and mend what it reports until the check passes, or tell the person each fault it could not mend.

- GIVEN a written line of 30 words WHEN the skill runs the check THEN it shortens the line and runs the check again
- GIVEN a fault that the skill cannot mend WHEN the skill ends THEN it names that fault to the person and does not call the content written

### RLC-B13 A repository without the check

WHEN the skill has written release content in a repository that holds no `.github/check-versions.py` THE skill SHALL end by telling the person that the repository check cannot run there and that the content has not been checked.

- GIVEN a repository with no `.github/check-versions.py` WHEN the skill has written the content THEN its last message says that the check cannot run there and that the content has not been checked, and does not say that the check passed
- GIVEN a repository that holds `.github/check-versions.py` WHEN the skill has written the content THEN it runs the check as RLC-B12 says

### RLC-B14 The notes of a released version stay as released

WHEN the head changed the notes of a version released at the base (the plugin has a manifest at the base and the version is not higher than its version there) since it forked from the base THE repository check SHALL fail the plugin when an entry is added, removed or repeated, naming the notes file and the entry's `id`, when the entries are put in another order (the order is what readers see, not wording), when the notes at the base cannot be read, naming the file, or when a field other than the `line` and the `group` of an entry or the `release` of the file changes, naming the notes file and the field.

- GIVEN a base at 1.1.0 and a head that adds an entry to the notes of 1.0.0 WHEN checked THEN the check fails naming the notes file and the entry's `id`, even when the head raises the version
- GIVEN the same base and a head that repeats an entry of 1.0.0, or swaps its two entries WHEN checked THEN the check fails, naming the repeated `id` or the changed order
- GIVEN the same base and a head that rewrites the `line` of an entry of 1.0.0 and its `release` WHEN checked with a raised version THEN the check passes them
- GIVEN a head that adds an entry to the notes of the version it raises, or a base that released notes after the head forked WHEN checked THEN the check reads them as before

## Acceptance criteria

- RLC-AC1 (RLC-B1, RLC-B5, RLC-B6, RLC-B7, RLC-B8, RLC-B9): A raised version whose entries each hold a `line` and a `group` within the limits, whose `release` holds a summary, a highlight and, for the engine, a title and an intro, and whose breaking and action notes are each named by a step, passes the repository check
- RLC-AC2 (RLC-B2): The body that the tag job makes for an engine version with no `release` and a consistent file `site/blog/releases/<version>.json` holds that file's summary, and the body for the version of another plugin with the same number does not
- RLC-AC3 (RLC-B3): A parent workflow's upgrade check that reads the notes of a child whose entries hold no `line`, no `group` and no `release` reads each entry's detect rules and migrate action
- RLC-AC4 (RLC-B4): A plugin whose version is unchanged and whose notes hold no `line`, no `group` and no `release` passes the repository check, and a plugin with no manifest at the base and the same notes fails it
- RLC-AC5 (RLC-B5): A raised version with an entry that has no `line`, one that has no `group`, one with a `line` of 26 words and one with a `line` of 201 characters fails the repository check, each time naming the notes file and the entry's `id`, and a `line` of 25 words and 200 characters passes
- RLC-AC6 (RLC-B6): A raised version whose notes hold no `release`, a `release` with no summary, a summary of 81 words or no highlight fails the repository check naming the notes file, and a summary of 80 words passes
- RLC-AC7 (RLC-B7): A raised engine version with no `title`, a `title` of 13 words, no `intro` or an `intro` of 61 words fails the repository check naming the notes file, and a raised version of another plugin with none of them passes
- RLC-AC8 (RLC-B8): A raised version with a `breaking` entry that no step names, an entry with the migrate action `owner` that no step names, or a step that names an id no entry has fails the repository check naming the notes file and the id
- RLC-AC9 (RLC-B9): A line with a code span that its entry's texts do not hold and a summary with a code span that no entry's texts hold each fail the repository check naming the notes file and the code span, and a highlight whose code span occurs in another entry's `note` passes
- RLC-AC10 (RLC-B10): On a fixture version whose notes hold no release content, the live check of the skill leaves each entry with a `line` and a `group`, adds `release` and changes no other field of the notes
- RLC-AC11 (RLC-B11): In that live check each code span of the written content occurs in the texts of the notes, and the skill's file tells the skill to name only such code spans
- RLC-AC12 (RLC-B12): In that live check the repository check passes the written content, and the skill's file ends its procedure with the run of that check and the naming of each fault the skill could not mend
- RLC-AC13 (RLC-B13): The skill's file tells the skill that, in a repository with no `.github/check-versions.py`, it ends by saying that the repository check cannot run there and that the content has not been checked, and never that the check passed
- RLC-AC14 (RLC-B14): In the notes of a version released at the base, an entry added, removed or repeated, the entries put in another order, a change of a field other than `line`, `group` and `release`, and notes at the base that cannot be read fail the repository check naming the notes file and the `id` or field; a new `line`, `group` and `release` there, a note added to the notes of the raised version and notes the base released after the head forked pass
