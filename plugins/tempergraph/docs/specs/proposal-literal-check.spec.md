# Proposal literal check

## Purpose

What the engine refuses in the text a proposal adds to a workflow package. A proposal states a general rule, so text that copies one run's ticket id, address, path, number, quotation or request words is refused: a change fitted to one request narrows the workflow for every other ([research `self-improving-agent-systems`](../research/self-improving-agent-systems.rsrch.md) F4). The check judges the words a patch adds and not the text a file already holds, and a refusal says where the check hit and keeps none of the text that hit.

## Depends on

- `improvement-proposals.spec.md`: the proposal record and its author (PRP-B13), `improve propose` (PRP-B4) and `improve show` (PRP-B22)
- `workflow-lessons.spec.md`: the literals of a text (LSN-B7) and a word (LSN-B12)
- `workflow-package.spec.md`: the files a package declares in `step_files` (PKG-B13)

## Does not own

- The literals of a lesson's text, which fail validation before a patch is classified: `workflow-lessons.spec.md`
- The literal scan of an authored workflow's prompts, briefs and criteria: `blueprint-and-scaffold.spec.md`
- The change classes of a patch and every refusal other than `literal`: `improvement-proposals.spec.md`

## Behaviours

### PLC-B1 A literal in added text is refused

WHEN a patch adds to a step's template or to a file the package declares in `step_files` ([PKG-B13](workflow-package.spec.md)) a literal of [LSN-B7](workflow-lessons.spec.md) or request words, four consecutive words ([LSN-B12](workflow-lessons.spec.md)) of the request of a member run of the proposal's cluster in any letter case, THE engine SHALL refuse the proposal with `literal`.

- GIVEN a patch that adds `ABC-12` to a template WHEN it is classified THEN the proposal is refused `literal`
- GIVEN a patch that adds request words to a declared step file WHEN it is classified THEN the proposal is refused `literal`
- GIVEN a patch that adds a sentence with no literal to a template WHEN it is classified THEN the proposal is drafted

### PLC-B2 Only the words a patch adds are judged

WHEN a patch changes a step's template or a file the package declares in `step_files` THE engine SHALL refuse it for a literal or request words only when at least one character of that text belongs to a word the patch adds (PLC-B3).

- GIVEN a template line that holds a number of three digits WHEN a patch adds a sentence with no literal to that line THEN the proposal is drafted
- GIVEN a patch that puts quotation marks around four words that the file already holds WHEN it is classified THEN the proposal is drafted
- GIVEN a quoted passage of four words in the file WHEN a patch adds one word inside it THEN the proposal is refused `literal` with the kind `quote`

### PLC-B3 Which words a patch adds

WHEN the words ([LSN-B12](workflow-lessons.spec.md)) of a file before and after a patch are compared THE engine SHALL count a word of the file after the patch as added unless it stands in a line whose exact text the file before the patch also holds or it is paired with an equal word of the file before the patch, letter case aside, the pairs keeping the order of both files and being as many as possible.

- GIVEN a paragraph that a patch re-wraps into shorter lines WHEN the files are compared THEN no word is added
- GIVEN a line that a patch moves unchanged to another place in the file WHEN the files are compared THEN no word is added
- GIVEN a patch that creates a declared step file WHEN the files are compared THEN every word of the file is added

### PLC-B4 A literal is a span within one line

WHEN literals and request words are looked for in a file THE engine SHALL take each one found, a hit, as a span within a single line, measured by its own characters: a URL or an absolute path from its first character to the next white space, a quote from its opening mark to its closing mark, request words from the first character of the first word to the last character of the fourth.

- GIVEN a quoted passage that a line break cuts in two WHEN the file is searched THEN it holds no quote
- GIVEN a line that holds `https://example.com/a` WHEN it is searched THEN the URL is 21 characters long
- GIVEN a line that holds `"the plan before work"` WHEN it is searched THEN the quote is 22 characters long

### PLC-B5 A lesson entry is judged whole

WHEN a patch adds or edits an entry of a lessons file THE engine SHALL refuse the proposal with `literal` if the whole text of the entry, and not only the words the patch changed, holds request words.

- GIVEN a lesson entry that holds request words WHEN a patch edits another word of that entry THEN the proposal is refused `literal`
- GIVEN the same entry WHEN a patch adds a different entry with no literal THEN the proposal is drafted
- GIVEN a patch that adds an entry with two possessive apostrophes and four words between them WHEN it is classified THEN the proposal is drafted

### PLC-B6 Every author meets the same rules

WHEN a proposal is recorded THE engine SHALL apply the same literal rules to the text its patch adds whatever its `author` ([PRP-B13](improvement-proposals.spec.md)) is.

- GIVEN a patch that adds `ABC-12` to a template WHEN a person records it THEN the proposal is refused `literal`
- GIVEN the same patch WHEN the proposer records it THEN the proposal is refused `literal` with the same hits

### PLC-B7 A refusal records where each literal is

WHEN a proposal is refused `literal` for the text of its patch THE engine SHALL record `literal`, the kinds found once each in alphabetical order (`email`, `number`, `path`, `quote`, `request_words`, `ticket_id` and `url`), and `literal_hits`, one entry for each hit ordered by file path, line and place on the line, naming its kind, its file as a path inside the package, its line in the file after the patch counted from 1 and its length in characters.

- GIVEN a patch that adds `https://example.com/a` on line 3 of `prompts/a.md` WHEN the proposal is refused THEN `literal` is `url` and `literal_hits` holds one entry that names `url`, `prompts/a.md`, line 3 and length 21
- GIVEN a patch that adds a URL and a ticket id WHEN the proposal is refused THEN `literal` lists `ticket_id` before `url`
- GIVEN a patch that adds two numbers of three digits on one line WHEN the proposal is refused THEN `literal` holds `number` once and `literal_hits` holds two entries

### PLC-B8 A refusal keeps no text of a literal

WHEN a proposal is refused `literal` for the text of its patch THE engine SHALL keep the text of no hit in any field of its record, the `patch` field of [PRP-B13](improvement-proposals.spec.md) included.

- GIVEN a patch that adds `ABC-12` WHEN the proposal is refused `literal` THEN no field of the saved record holds `ABC-12`
- GIVEN the same proposal WHEN `improve propose --json` prints its record THEN no field of it holds `ABC-12`

### PLC-B9 A refusal prints where each literal is

WHEN `improve propose` or `improve show` prints a proposal refused `literal` for the text of its patch THE engine SHALL print each hit's kind, file, line and length, in the JSON as the list `literal_hits` and, for `improve propose` without `--json`, on its line of output.

- GIVEN `improve propose` run with a person's patch that adds `https://example.com/a` on line 3 of `prompts/a.md` WHEN it ends THEN its line of output names `url`, `prompts/a.md`, 3 and 21
- GIVEN the same command with `--json` WHEN it ends THEN the JSON holds `literal_hits` with that entry
- GIVEN the refused proposal WHEN `improve show` prints it THEN the JSON holds the same `literal_hits`

## Acceptance criteria

- PLC-AC1 (PLC-B1): A patch that adds a quoted passage of four words to a template is refused `literal` with `quote` among its kinds, one that adds a ticket id with `ticket_id` among them, one that adds a URL with `url`, and one that adds request words to a declared step file with `request_words`
- PLC-AC2 (PLC-B2): A patch that adds a sentence with no literal to a template line that already holds a number of three digits, a URL or a ticket id is drafted, and the same patch to a line of a declared step file is drafted with the class `standard`
- PLC-AC3 (PLC-B2): A patch that puts quotation marks around four words that a template already holds is drafted, and a patch that adds one word inside a quoted passage of four words of a template is refused `literal` with the kind `quote`
- PLC-AC4 (PLC-B3): A patch that re-wraps a paragraph holding a number of three digits, or moves unchanged a line holding a number of three digits, is drafted, a patch that changes one word inside a quoted passage of four words is refused `literal` with the kind `quote`, and a patch that creates a declared step file holding a URL is refused `literal` with the kind `url`
- PLC-AC5 (PLC-B4): A hit for a URL has the length of the whole URL, a hit for a quoted passage has the length of the passage with both marks, and a quoted passage that a line break cuts in two gives no hit
- PLC-AC6 (PLC-B5): A patch that edits one word of a lesson entry that holds request words is refused `literal`, and a patch that adds another entry beside it is drafted
- PLC-AC7 (PLC-B6): Each patch of PLC-AC1, PLC-AC2, PLC-AC3 and PLC-AC11 gives the same refusal, with the same kinds, or the same draft for the author `person` and for the author `proposer`
- PLC-AC8 (PLC-B7): A refusal for a URL added on line 3 of a template file records `literal` as `url` and one `literal_hits` entry with that kind, that file, line 3 and the length of the URL, and a refusal for a ticket id and a URL lists `ticket_id` before `url`
- PLC-AC9 (PLC-B8): A string with a ticket id that a refused patch adds appears in no field of the saved record and in no field of the record `improve propose --json` prints
- PLC-AC10 (PLC-B9): `improve propose` ends a proposal refused `literal` with a line that names the kind, file, line and length of each hit, and `improve propose --json` and `improve show` print `literal_hits` with the same entries
- PLC-AC11 (PLC-B1, PLC-B2): A patch that adds a sentence with no literal at the end of a template line is drafted whatever that line holds, whether a number of three digits, a URL, a quoted passage of four or more words or two possessive apostrophes with four or more words between them
