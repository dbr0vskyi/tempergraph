# Hand-off: l1c

## Problem

The loop must record what it recorded before the typed report fields and restrict every value at the one place where a report is built. A finding keeps every id of the id form, whether or not the workflow declares it (FFD-B20). A report shows an id only when the workflow declares it or the engine assigns it (LRF-B3). A closed list holds every word the engine writes for its field (LRF-B23). The gate refuses an id that nothing names and a credential-shaped value whatever its field (LRG-B2, LRF-B8), and two withheld reasons are listed apart (LFS-B19). The owner ruled for the criteria over the record-side cut (G1, G2, U1: a).

## Gaps closed

- G1: `plugins/tempergraph/docs/specs/friction-filing-decisions.spec.md` (FFD-B20, FFD-AC21) and `plugins/tempergraph/docs/specs/loop-report-fields.spec.md` (LRF-B3, LRF-AC10); the owner answered a: a finding records an id by its form whether or not the workflow declares it, and a report shows it only when LRF-B3 admits it
- G2: `plugins/tempergraph/docs/specs/friction-filing-decisions.spec.md` (FFD-B17, FFD-AC17) and `plugins/tempergraph/docs/specs/loop-report-fields.spec.md` (LRF-B13); the owner answered a: a finding whose failed ids no declaration names holds them, files, and its report reads `not recorded` for the requirement
- G3: `plugins/tempergraph/docs/specs/loop-report-fields.spec.md` (LRF-B23, LRF-AC11; LRF-B4 and LRF-AC9 stand, LRF-AC9 now says the report is still filed)
- G4: `plugins/tempergraph/docs/specs/loop-report-fields.spec.md` (LRF-B8, LRF-AC4: a credential-shaped value in a field the list does not declare) and `plugins/tempergraph/docs/specs/loop-report-gate.spec.md` (LRG-B2, LRG-AC2: an id that no declaration or assignment names); the clause on the `os` value is covered by LRF-B1 and LRF-AC1 (U5)
- G5: `plugins/tempergraph/docs/specs/loop-report-fields.spec.md` (LRF-B23, LRF-AC11): the closed list of a field holds every word the engine writes for it, and a check of the engine's own definitions fails for a word the list lacks
- G6: `plugins/tempergraph/docs/specs/loop-filing-state.spec.md` (LFS-B19, LFS-AC19): a report withheld for an undeclared field and one withheld for a refused value are listed apart; the premise of the row (separate keys already exist) is not the current code, see U4
- G7: `plugins/tempergraph/docs/specs/loop-report-fields.spec.md` (LRF-B3, LRF-B21, LRF-AC10): LRF-B21 and LRF-AC10 already cover the thread alias and the record-only names; LRF-B3 now says the restriction is applied where a report is built and that a finding keeps the id
- G8: no document: the change note is an engine data file (`plugins/tempergraph/engine/src/tempergraph/data/changelog/0.12.0.json`) that the code step writes; `plugins/tempergraph/docs/specs/version-metadata.spec.md` states its format (VER-B9) and its presence (VER-B28), and no spec states its text

## Uncertainties closed

- U1: Owner: a. FFD-B20 states in its own sentence that a finding holds each failed id that is an id by its form (ISS-B10) whether or not the workflow declares it, and its third scenario and FFD-AC21 show the undeclared word kept in the finding and out of every draft, issue and comment (LRF-B3)
- U2: Answered: the closed list admits a prefix form. `based` takes the part before the first `:` and checks it against `ENTERED_FROM` (`plugins/tempergraph/engine/src/tempergraph/improve/report_sets.py`, lines 52-53 and 114-121), and `_based` checks the rest as an id (`plugins/tempergraph/engine/src/tempergraph/improve/issue_context.py`, lines 86-92). The engine writes `entered_from` as `start`, `proceed`, `join`, `rerun`, `back:<unit>`, `rewind:<unit>` and `rearm:<unit>` (`run/nodes.py` lines 1457 and 2458-2466, `run/gate.py` lines 44, 386, 490 and 756, `run/rerun.py` line 290, `run/subrun.py` lines 272-278), and `join` is not in the list. A decision word is a `Decision.word` (`plugins/tempergraph/engine/src/tempergraph/contracts.py`, lines 870-899) and the ledger row adds `deadline` (`plugins/tempergraph/engine/src/tempergraph/run/runner.py`, lines 1215 and 1537), so `event` and `deadline` are missing from `DECISIONS` (`report_sets.py`, lines 39-40). No test reads these sets: `plugins/tempergraph/engine/tests/test_loop_report_closed_sets.py` (lines 200-222) holds subset checks only. LRF-B23 states the rule and LRF-AC11 the check
- U3: Answered: "the table" is the list of report fields of `loop-report-fields.spec.md` (LRF-B1, LRF-B2), in code `FIELDS` (`plugins/tempergraph/engine/src/tempergraph/improve/report_fields.py`, lines 105-147); "the table spec of the branch" (LRF-B3, LRF-B18) is that spec. Model name fields: `models` of `environment`, `model` of `run log` and `model` of the six answers (lines 99, 120 and 132). Tool name field: `tool` of `run log` (line 132). Every other field typed `enum` in lines 112-143 is one of the fields LRF-AC9 names (cause code, class, side, lens, review category, verdict, executor, effort, decision, operator reason, the `fact_*` words, exit reason, record kind, status, repeat class, signal, error class, pattern, reason, `os`, `arch`). The plan builds the canaries of criterion 2 from `FIELDS`
- U4: Answered: `plugins/tempergraph/engine/src/tempergraph/improve/report_gate.py` (lines 45-59) looks the field up first, so a value in a field the list does not declare, a credential-shaped one included, is withheld as `undeclared_field` before its value is read; a declared field whose value its type refuses, or that is credential-shaped, is `refused_value`. LRF-B8 and LRF-AC4 now say whatever its value. The ledger shares one guard: `plugins/tempergraph/engine/src/tempergraph/improve/reports.py` (lines 285-288) keys both ops by repository and cause, so the second report is not listed; LFS-B19 states one withheld report for each of the two reasons
- U5: Answered: `os` is one `enum` word, the system's name, and `os_release` a `version` (`report_fields.py` line 121; `issue_context.py` lines 404-405 and 413-414); LRF-B1 (second scenario) and LRF-AC1 state it, and the closed list of the machine's words is `machine_words()` (`report_sets.py`, lines 124-131; LRF-B4). The criterion's clause needs no spec change

## Changed documents

- `plugins/tempergraph/docs/specs/friction-filing-decisions.spec.md`: FFD-B17 (first scenario), FFD-B20 (sentence, third scenario), FFD-AC17 and FFD-AC21 (one clause each); `Depends on` gains `loop-issues.spec.md` (ISS-B10) and its row for `loop-report-fields.spec.md` names LRF-B3 as the ids a report shows
- `plugins/tempergraph/docs/specs/loop-report-fields.spec.md`: LRF-B3 (sentence, second scenario), LRF-B8 (first scenario), LRF-B13 (third scenario), LRF-B23 new, LRF-AC4, LRF-AC9 and LRF-AC10 edited, LRF-AC11 new; one row each under `Depends on` (CON-B12) and `Does not own`
- `plugins/tempergraph/docs/specs/loop-report-gate.spec.md`: LRG-B2 (first scenario) and LRG-AC2
- `plugins/tempergraph/docs/specs/loop-filing-state.spec.md`: LFS-B19 and LFS-AC19 new
- `docs/tasks/l1c.handoff.md`: new

## Decisions

- G1: answered a
- G2: answered a
- U1: answered a
- No new spec and no decision record (A5 of the triage note holds): every rule fits the four specs above; `plugins/tempergraph/docs/specs/friction-filing-decisions.spec.md` is at about 30.6 KB of its 30,720 bytes, so its edits replace words and add none beyond what the rule needs
- `plugins/tempergraph/docs/specs/security.spec.md` (SEC-B9, SEC-AC11), `plugins/tempergraph/docs/specs/loop-issues.spec.md` (ISS-B8, ISS-B10) and `plugins/tempergraph/docs/specs/loop-issue-text.spec.md` (LIT-B3) are read and not edited: SEC-B9 already states the boundary at the built report, ISS-B10 already types its values by LRF-B2 and LIT-B3 already shows the fixed word for a detail LRF-B9 refuses, so no behaviour of them changes
- The ledger rule is limited to the two reasons the gate gives (LFS-B19), because the guard of the other withheld reasons is not shared (`reports.py`, lines 238, 267, 283 and 290) and a withheld outbox entry has none (lines 293-304)

## Inferred behaviours

- LRF-B23 and LRF-AC11, the words `deadline`, `answer` and `rerun`: read in `plugins/tempergraph/engine/src/tempergraph/run/runner.py` (lines 1215, 1232 and 1537) and `plugins/tempergraph/engine/src/tempergraph/run/rerun.py` (line 290); the criterion names only `join` and `event`, and the rule covers every word the engine writes
- LFS-B19, second scenario (two reports of one cause and repository withheld for the same reason are one withheld report): read in `plugins/tempergraph/engine/src/tempergraph/improve/reports.py` (lines 227-231 and 285-288); the task asks only for separate keys
- LRG-B2, an id that no declaration or assignment names is refused: criterion 4 (the gate reads the values the writers emit) with finding 4 of `plugins/tempergraph/docs/tasks/l1b2.review.md`; read in `plugins/tempergraph/engine/src/tempergraph/improve/filing.py` (lines 349-357, where the writer's own value stands as the name)
- FFD-B17, first scenario: G2 asks for the restored behaviour; read in `plugins/tempergraph/engine/src/tempergraph/improve/filing.py` (lines 278-286, `_names_failing_thing` counts any non-empty `failed`), so removing the cut restores it with no change to that function

## Open questions

- None

## Left to the plan

- U6 (Detail): which proof of criterion 1 counts (a test that records a fixture run with trunk's code and with this branch and compares findings and cause records, or the existing recording tests kept byte-identical to trunk's), and whether an `l1` edit that only adds may stay. No behaviour is written for it; the plan decides file by file against trunk's version (`dbr0vskyi/trunk` at `d84d2654`, A2). Tests that call the cut or assert it: `plugins/tempergraph/engine/tests/test_loop_report_ids.py` (lines 127-145) and `plugins/tempergraph/engine/tests/test_filing_rule_from_runs.py` (line 126, a check that fails a declared and an undeclared id); tests that expect `no_failing_thing` and may change: `tests/test_filing.py` (304-343), `tests/test_friction_replay.py` (214-261), `tests/test_dry_run_matches_filing.py` (209-217), `tests/test_environment_causes.py` (103-106), `tests/test_loop_summary.py` and `tests/test_repeat_classes_live_issues.py`; most look keyed to missing ids and not to undeclared ones (a reading session read them in part)
- U7 (Detail): the order of work at the 25 USD ceiling; the plan orders its rows and says what is left at the ceiling
- U8 (Detail): where the one place is: the build of a report (LRF-B3) and the gate (LRG-B2). `_emit` gives an id its own value as its names (`plugins/tempergraph/engine/src/tempergraph/improve/filing.py`, lines 349-357), `record_names` takes the unit, child, thread and session key of a record that holds no item (`plugins/tempergraph/engine/src/tempergraph/improve/issue_context.py`, lines 95-108) and `_ds_names` builds the names a report is checked against (`filing.py`, lines 360-372); the plan decides which of them gives way
- The gate reads the built report (criterion 4, "the built body"): LRF-B8 and LRG-B2 already say the gate reads the fields and values the built report holds, whichever code wrote them. Finding 5 of `plugins/tempergraph/docs/tasks/l1b2.review.md` says it reads only what a writer hands over and scans the six lines for a credential shape without reading them against their types; the plan chooses how the gate reads the text or how the writers hand it over
- `plugins/tempergraph/docs/specs/friction-filing-decisions.spec.md` is at its size limit (30,600 to 30,650 bytes of 30,720, measured with the search tool): the plan adds nothing to it, and an edit that needs room splits it by capability first (the spec rule)
- The words of a decision include `deadline` (an applied deadline) beside those of `Decision.word`, and the words of `entered_from` are written in four files; the plan builds each word set from where the engine writes it, so that the check of LRF-AC11 fails when a word is added
- `plugins/tempergraph/docs/specs/run-events.spec.md` (EVT-B12) lists `entered_from` as one of `start`, `proceed`, `retry`, `back:<unit>`, `rewind:<unit>`, `rerun`, `resume`, and the engine also writes `join` and `rearm:<unit>`; it is outside the gaps and not edited, and the plan may open an issue for it
- The change note: the schema of this branch (`plugins/tempergraph/engine/src/tempergraph/package/changelog.py`, lines 45-60) has `note` and no `line` or `group`, which the task asks for; the engine version is still 0.11.0 (`plugins/tempergraph/engine/pyproject.toml` line 7, `plugins/tempergraph/engine/src/tempergraph/constants.py` line 11, `plugins/tempergraph/.claude-plugin/plugin.json` line 3), so the plan checks whether a `0.12.0.json` may stand beside it (VER-B28; `tests/test_version_places.py` and `tests/test_package.py` mention the changelog); `site/blog/releases.json` (line 51 holds 0.10.0 and no 0.11.0) needs a date for a new change-note file (`.claude/rules/site.md`) or `python site/build.py` fails; VER-B32 asks for at least the patch part for a `changed` entry and the minor part for an `added` one
- An old thread: a ticket of an earlier engine holds no declared names (`improve/issue_context.py`, lines 54-59), so its report reads `not recorded` for each declared id, and a `check_fail` finding of such a thread still files (FFD-B17) with the requirement `not recorded`; findings that the unlanded `l1b2` branch cut are not restored
- A filing makes one gate result for each repository and cause (`improve/filing.py`, lines 1460-1488 and 1629-1639), so the two reasons of LFS-B19 meet only in results fed to `record_filing`, as `tests/test_report_withheld.py` (lines 43-55) feeds them; the plan proves the two guards that way
- `loop_summary` counts `undeclared_field` and has no member for `refused_value` (`improve/loop_summary.py`, lines 85-89; LRF-B20); the task does not ask for one
- LFF-B4 and LFF-B7 say that a finding's line under `## Evidence` shows "its ids"; the code shows those that LRF-B3 admits and `not recorded` when none is admitted (`improve/filing.py`, lines 646-694), which LRF-B3 states for every `id`; no spec is edited for it

## Reach

- `plugins/tempergraph/engine/src/tempergraph/improve/child.py` (lines 229-257 and 658): builds the declared names of the ticket that a report is checked against, and calls `record_filing` with the results
- `plugins/tempergraph/engine/src/tempergraph/improve/causes.py` (lines 192-207, 392-400 and 490-499): the id form that stays at the record (`ID_SHAPE`, `_id`) and where `failed` is filled from checks, blockers and answered facts
- `plugins/tempergraph/engine/src/tempergraph/improve/pause_facts.py` (lines 94-113): reads the ledger's `decision` and `operator_reason` words into the facts a report shows
- `plugins/tempergraph/engine/src/tempergraph/improve/loop_summary.py` (lines 85-89): counts the withheld reports by reason
- `plugins/tempergraph/engine/src/tempergraph/cli/improve.py` (line 595): a second caller of `record_filing`
- `plugins/tempergraph/engine/src/tempergraph/run/runner.py` (lines 1215-1233 and 1532-1540): writes the ledger `decision` word
- `plugins/tempergraph/engine/src/tempergraph/contracts.py` (lines 870-899): the decision words (`Decision.word`)
- `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` (lines 1457 and 2458-2466), `plugins/tempergraph/engine/src/tempergraph/run/gate.py` (lines 44, 386, 490 and 756), `plugins/tempergraph/engine/src/tempergraph/run/rerun.py` (line 290) and `plugins/tempergraph/engine/src/tempergraph/run/subrun.py` (lines 272-278): write the words of `entered_from`
- `plugins/tempergraph/engine/src/tempergraph/observe/rows.py` (line 189): splits `entered_from` on the first `:` and reads the part before it

## Reading list

- `plugins/tempergraph/docs/specs/friction-filing-decisions.spec.md` (FFD-B17, FFD-B20, FFD-AC17, FFD-AC21): what a finding records and when it files; the file is at its size limit
- `plugins/tempergraph/docs/specs/loop-report-fields.spec.md` (LRF-B3, LRF-B8, LRF-B13, LRF-B23, LRF-AC4, LRF-AC9, LRF-AC10, LRF-AC11): ids at the build, the closed lists and the requirement line
- `plugins/tempergraph/docs/specs/loop-report-gate.spec.md` (LRG-B1 to LRG-B3, LRG-AC2): what the gate refuses
- `plugins/tempergraph/docs/specs/loop-filing-state.spec.md` (LFS-B16, LFS-B17, LFS-B19, LFS-AC17, LFS-AC19): the withheld reasons and how they are listed
- `plugins/tempergraph/docs/specs/contracts.spec.md` (CON-B12): the decisions a person gives
- `plugins/tempergraph/docs/specs/run-events.spec.md` (EVT-B12): the `entered_from` words it lists, fewer than the engine writes
- `plugins/tempergraph/docs/specs/version-metadata.spec.md` (VER-B9, VER-B28, VER-B32, VER-AC2, VER-AC18): the format and the checks of the change note
- `plugins/tempergraph/docs/tasks/l1b2.review.md` (findings 1 to 6): the defects of the earlier branch that this change undoes
- `plugins/tempergraph/engine/src/tempergraph/improve/record.py` (lines 250-288): `_declared_ids`, `cut_to_declared` and its call, the record-side cut to remove
- `plugins/tempergraph/engine/src/tempergraph/improve/causes.py` (lines 192-207, 392-400 and 490-499): the id form the record keeps and where `failed` is filled
- `plugins/tempergraph/engine/src/tempergraph/improve/filing.py` (lines 278-286, 334-372, 466-476, 646-694, 1460-1488 and 1629-1639): the failing-thing test, id admission, `_emit`, the environment rows, the facts line, the gate calls and the groups of a filing
- `plugins/tempergraph/engine/src/tempergraph/improve/report_sets.py` (lines 39-54, 85-131): the closed lists, `based` and the machine words
- `plugins/tempergraph/engine/src/tempergraph/improve/report_gate.py` (lines 45-68): which problem a field or a value gets
- `plugins/tempergraph/engine/src/tempergraph/improve/report_fields.py` (lines 65-147): `admit`, the credential shape and the table of fields
- `plugins/tempergraph/engine/src/tempergraph/improve/issue_context.py` (lines 29-36, 54-127, 396-415 and 455-477): the typed keys, the names an id may take, the environment and the facts
- `plugins/tempergraph/engine/src/tempergraph/improve/reports.py` (lines 224-231 and 285-288): the guard that two withheld reasons share
- `plugins/tempergraph/engine/src/tempergraph/improve/pause_facts.py` (lines 94-113): where the decision word of a report comes from
- `plugins/tempergraph/engine/src/tempergraph/contracts.py` (lines 870-899): the decision words
- `plugins/tempergraph/engine/src/tempergraph/run/runner.py` (lines 1215-1233 and 1532-1540): the ledger row that holds the decision word, `deadline` included
- `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` (lines 1457 and 2458-2466): where `join` and the other entry words are written
- `plugins/tempergraph/engine/src/tempergraph/run/gate.py` (lines 44, 386, 490 and 756): the entry words a gate writes
- `plugins/tempergraph/engine/src/tempergraph/run/rerun.py` (line 290): the `rerun` entry word
- `plugins/tempergraph/engine/src/tempergraph/run/subrun.py` (lines 272-278): the entry words of a sub-workflow
- `plugins/tempergraph/engine/tests/test_loop_report_closed_sets.py` (lines 200-222): the subset checks that do not fail when the engine adds a word
- `plugins/tempergraph/engine/tests/test_loop_report_ids.py` (lines 120-147): the tests of the cut
- `plugins/tempergraph/engine/tests/test_filing_rule_from_runs.py` (lines 92-160 and 275-297): the failed ids of a real run through the loop
- `plugins/tempergraph/engine/tests/test_friction_replay.py` (lines 214-261): the replay that compares findings with and without ids
- `plugins/tempergraph/engine/tests/test_report_withheld.py` (lines 43-55 and 144-165): the way a test feeds results to `record_filing`
- `plugins/tempergraph/engine/tests/test_filing.py` (lines 304-343): the failing-thing rule
- `plugins/tempergraph/engine/src/tempergraph/package/changelog.py` (lines 45-60): the entry schema of this branch
- `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.11.0.json` (lines 1-66): the form of a change note
- `site/blog/releases.json` (line 51): the dates the site build asks for
