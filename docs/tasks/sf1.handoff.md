# Hand-off: sf1

## Problem

The setup check's criterion `ts-set-fallback` looks for the scope reason (`the request names no component folder`) as a case-sensitive substring of the whole setup note, so a capitalised sentence under `Not covered` fails and the check's own fix text leads a step to that sentence. The criterion's only owner, the unit page `setup.spec.md`, is in the earlier layout and states no behaviour, so nothing says where the statement goes or how the check reads it. Discovery writes those behaviours and takes the inventory of the package's other fixed-phrase checks that the code report needs.

## Gaps closed

- G1: `plugins/temperspec-tgraph/docs/specs/setup-scope-statement.spec.md` (SSS-B1, SSS-B2, SSS-B3, SSS-B4; SSS-AC1 to SSS-AC4): where the statement is written (under `Not covered`), the words, how the check reads them (any letter case, any white space between the words, other words around them, only under `Not covered`), the failing cases and the fix
- G2: the same spec (SSS-B2, SSS-B3, SSS-B4) closes the one check of the inventory whose fix a step can follow and still fail, `ts-set-fallback`. No other document is written: each other fixed phrase the reading found is a token, label, line format or path that a spec or the task-notes rule states in its exact form and that the check's fix gives in that form or does not ask to change (`review-findings.spec.md` RVF-B3 to RVF-B5, `gap-finding-check.spec.md` GFC-B6 and GFC-B19, `verification-list.spec.md` VFL-B3, the criteria `ts-tri-form`, `ts-tri-covered`, `ts-set-scope` and `ts-set-listed`), so none of them is stated wrongly or partly. The inventory, with place and reason for each, is under Left to the plan

## Uncertainties closed

- U1: Answered: only `ts-set-fallback` has a fix text that a step can follow word for word and still fail (`plugins/temperspec-tgraph/workflow/temperspec/checks.py`, lines 946-951: the reason is a case-sensitive substring of the whole note, the fix at lines 948-949 says to write it under Not covered, and the reason is lower case at `plugins/temperspec-tgraph/workflow/temperspec/routing.py` line 163). A search of the package's workflow folder for a note text joined after a split (line 947 is the only one that tests a phrase; the other hits normalise one line, a command or a block), of `checks.py` for a quoted phrase tested with `in`, and of the regular expressions of `checks.py`, `review.py` and `specfmt.py` and the module's phrase constants found each other fixed phrase in the form its fix quotes; the places are listed under Left to the plan. So one group of behaviours (SSS-B1 to SSS-B4) and tests for `ts-set-fallback` alone are written
- U2: Answered: the reason is a contiguous substring of the note after each run of white space is collapsed (`plugins/temperspec-tgraph/workflow/temperspec/checks.py` line 947, `str(scope["reason"]) in " ".join(note.split())`), so other words in its sentence and a wrap at white space do not hide it, while its letter case and its section are not read, and a character that is not white space between the words (a bullet marker) would hide it; the existing test pins only a lower-case bullet with other words after the reason (`plugins/temperspec-tgraph/tests/test_setup_scope.py` lines 103-113). SSS-B2 keeps the contiguous-substring rule with white space only between the words and reads it in any letter case under `Not covered`; SSS-B3 fails what stands outside that section

## Changed documents

- `plugins/temperspec-tgraph/docs/specs/setup-scope-statement.spec.md`: new
- `plugins/temperspec-tgraph/docs/specs/overview.spec.md`: edited, one entry in the paragraph `Beside the units` names the new spec, as the spec rule asks of a new component spec; the earlier layout is kept

## Decisions

- The triage note lists no owner decision, so no option was chosen for one.
- The triage note's A1 (the owning spec is `setup.spec.md`) held in the way its own `If wrong` foresaw: that page is in the earlier layout, which the spec rule says to leave as it is and which has no behaviour section, and the package keeps its earlier-layout unit pages beside current-layout specs that hold the behaviours (`plugins/temperspec-tgraph/docs/tasks/i75.handoff.md` line 36, `plugins/temperspec-tgraph/docs/tasks/i65.handoff.md` line 27). The behaviours of `ts-set-fallback` are therefore in a new spec, and G1's row moved there. `setup.spec.md` and `outcome.json` are not edited: the criterion's sentence stays true, and the engine's docs check ties the two texts together (`plugins/tempergraph/engine/src/tempergraph/package/docs_check.py` lines 95-103).
- A2 is kept: the match is case-insensitive after white space is collapsed, and the words do not change (SSS-B2). A3 is kept as the plan's detail (Left to the plan, U3).
- The prefix `SSS` is used by no other document of the repository (searched for `SSS-B` and `SSS-AC` over the repository).

## Architectural behaviours

- PNT-B1: met. The new spec and the overview entry are no prompt, brief, rule file, check or fixture of the package, and name no spec, record or folder of a repository the workflow runs on; the folders `alpha/` and `beta/` in the scenarios are invented examples.

## Inferred behaviours

- SSS-B1: read on its whole path in `plugins/temperspec-tgraph/workflow/temperspec/routing.py` (lines 198-213, 216-229 and 232-257), `plugins/temperspec-tgraph/workflow/temperspec/__init__.py` (lines 225-228) and `plugins/temperspec-tgraph/prompts/setup.md` (line 7); a test pins the words and not the section (`plugins/temperspec-tgraph/tests/test_setup_scope.py` line 108). The task asks where the reason is written, and the brief is the one place that tells the step
- SSS-B2, SSS-B3: their event (no overview spec, one or more component folders, a request that names none of them, as SSS-B1 says) is read in `plugins/temperspec-tgraph/workflow/temperspec/routing.py` (lines 198-213) and `plugins/temperspec-tgraph/workflow/temperspec/checks.py` (lines 935-951); the task speaks only of the scope reason

## Open questions

- None

## Left to the plan

- U3 (Detail): the heading of the `Not covered` section and what is read when it is missing. The setup note's checks read a section with `fmt.sections` and a lower-cased heading (`checks.py` lines 848 and 975); a note without the section already fails `ts-set-form` (`checks.py` lines 886-887, `specfmt.py` lines 162-171), and SSS-B3 makes `ts-set-fallback` fail too. The plan settles whether the lines under a `###` heading inside `Not covered` count as part of it (`fmt.sections` keeps them in the section)
- The way the words are matched: the fold of letter case (`lower` or `casefold`) and the collapse of white space (`" ".join(text.split())` does it at line 947). SSS-B2 promises white space only between the words, so a bullet or quote marker between two lines hides them; the plan keeps that or says why not
- Criterion 5 of the task, at the base: the test of the capitalised bullet (passes) and the test of the words only in another section (fails) each fail at the base, but the test of the note with no words (fails) passes there, so it needs a second assertion that differs at the base: the fix's words written as a capitalised sentence pass (SSS-AC4). No other check is fixed, so criterion 5 asks for no further test
- The fix text (`checks.py` lines 948-949) already names `Not covered` and the words, so SSS-B4 holds at the base; the plan decides whether to reword it so that a step copying it writes a sentence (the lead-in `that`), and keeps the message and the severity `warning` (`plugins/temperspec-tgraph/outcome.json` line 388)
- A repository with one component folder: the scope still carries the words when the request names none (`routing.py` lines 210-213) and no reading session starts (line 238); the event of SSS-B1 to SSS-B3 covers it, and the plan adds a case if it wants it pinned. A setup note that holds the words in lower case under `Not covered` keeps passing, and a note with them only in another section now fails
- Tests go in `plugins/temperspec-tgraph/tests/test_setup_scope.py` (`_written` and `_setup` build a note and read the check's findings, `NOTE` holds `## Not covered` with `{reason}`), each carrying its SSS criterion id in its name or a comment (`ts-traced`); the existing `test_ts_set_fallback_…` stays as it is
- One note in `plugins/temperspec-tgraph/changes/0.11.0.json` (the unreleased version: `plugin.json` says 0.11.0): the last id at this base is `E0.11.0-18` at line 362, so the next free id is read again at the run's base; the `line` is within 25 words and `proof` lists SSS-AC1 to SSS-AC4. The stamp is the operator's at landing
- The inventory of criterion 4 for the code report, each place read in the file at the lines given, each left as it is with its reason:
  - `ts-set-scope`, `ts-set-later`: `routing.py` line 162 (`UNSPECIFIED`, no `re.I`), read through `routing.unspecified` at `checks.py` lines 936, 940 and 955. The overview line `- <name> (`<folder>/`): no spec yet` is matched whole and in lower case; the fix at lines 941-942 gives the whole line to write. A format quoted whole, not a sentence a step composes
  - `ts-set-listed`: `checks.py` lines 905-907. A spec's path is a case-sensitive substring of the whole overview; a path's case is its identity and the fix asks for the path
  - `ts-tri-form`: `specfmt.py` line 119 (`UNCERTAINTY_IMPACT`, no `re.I`), read at line 589, message and fix at lines 697-699. `Blocks`, `Shapes` or `Detail` with a capital where a sentence opens; the fix quotes the three words in that case
  - `ts-tri-covered`: `specfmt.py` lines 98-99 and 569-577, `checks.py` lines 1162-1165. `Covered by` is read in any letter case, the joiner `and` and the ids as written; the fix says `a behaviour and a criterion`, the same joiner, and the format is the task-notes rule's
  - `ts-rev-form`, `ts-rev-blockers`: `review.py` lines 59-63, 102-105 and 116-150, `checks.py` lines 4684-4687. The `Findings` heading, the single word `None` and the three marks are matched in the case that the messages quote (`review.py` lines 121-147), and RVF-B3 to RVF-B5 state them
  - `ts-rdg-cited`: `checks.py` lines 4739-4740 and 4778-4789. `Not read:` and `Reach:` are markers of a reading finding in the case GFC-B6 and GFC-B19 state; the fixes do not ask for another case
  - `ts-plan-pins`, `ts-exp-pins`: `checks.py` lines 2502-2507, called at lines 2721 and 2770. `test in text` over the whole plan, a path; it only accepts more, and both ways the fix gives pass
  - `ts-dsh-settled`: `checks.py` lines 2047 and 2065-2066. `Not covered` is read with `re.I` over the `Gaps closed` section; it is not case-sensitive, and is listed for completeness
  - Not in the class: a closed word that the parsers fold to lower case or read with `re.I` before they compare it (an uncertainty row's category at `specfmt.py` line 591, its route at line 120, the state word of an architectural line at line 466, `Findable` and `Owner decision` at line 103); `BASE_PROOF` (`checks.py` line 4185), which is compared with lines the check wrote itself; and `RAN_NOTHING` and its kin (`checks.py` lines 3273-3282), which are compared with a command's output, not with a step's note

## Reach

- `plugins/temperspec-tgraph/workflow/temperspec/specfmt.py` (lines 30, 148-159 and 162-171): `SETUP_HEADINGS`, the section reader and the heading check, which `setup_check` uses for the setup note (`checks.py` lines 886-887)
- `plugins/temperspec-tgraph/workflow/temperspec/__init__.py` (lines 225-228): the unit `list_components` produces the value `component_scope` that the setup prompt carries
- `plugins/temperspec-tgraph/prompts/setup.md` (lines 7 and 31): `Scope: {component_scope}` is where the statement is asked, and line 31 says what else goes under Not covered
- `plugins/temperspec-tgraph/outcome.json` (lines 386-396): declares `ts-set-fallback` for `setup_check`, severity `warning`
- `plugins/temperspec-tgraph/docs/specs/list-components.spec.md` (line 7): names `ts-set-fallback` among the criteria of the scope it writes
- `plugins/temperspec-tgraph/docs/specs/parallel-reading.spec.md` (PRL-B4, line 43): defines the component folder that SSS-B1 links

## Reading list

- `plugins/temperspec-tgraph/docs/specs/setup-scope-statement.spec.md` (SSS-B1 to SSS-B4, SSS-AC1 to SSS-AC4): the behaviours the plan implements and the tests carry
- `plugins/temperspec-tgraph/workflow/temperspec/checks.py` (lines 877-919, 922-963 and 970-976): `setup_check`, `_setup_scope` with the substring at lines 946-951 and the fix at lines 948-949, and the section read of `_setup_evidence`
- `plugins/temperspec-tgraph/workflow/temperspec/specfmt.py` (lines 30, 148-159 and 162-171): `SETUP_HEADINGS`, `sections` and `headings_missing`, the reader of the `Not covered` section
- `plugins/temperspec-tgraph/workflow/temperspec/routing.py` (lines 163, 198-213, 216-229 and 232-257): `NAMES_NONE`, `_scope`, `scope_line` and `list_components`, which decide when the words are asked and what they are
- `plugins/temperspec-tgraph/prompts/setup.md` (lines 7 and 31): where the scope line enters the setup step's prompt
- `plugins/temperspec-tgraph/tests/test_setup_scope.py` (lines 38, 56-81 and 103-113): the note template, the helpers and the existing fallback test that the new tests extend
- `plugins/temperspec-tgraph/outcome.json` (lines 386-396): the criterion's text, severity and verifier, which stay as they are
- `plugins/temperspec-tgraph/docs/specs/setup.spec.md` (line 23): the unit page's row of the criterion, which stays as it is and must keep the text of `outcome.json`
- `plugins/temperspec-tgraph/changes/0.11.0.json` (an entry at lines 6-21 and the last id `E0.11.0-18` at line 362): the shape of an entry and the next free id for the one note
