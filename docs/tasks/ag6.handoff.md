# Hand-off: ag6

## Problem

The prompt audit's rule `tool-name-unknown` is owned by prompt lint, which reads only the tool maps of the executors. On an `antigravity` step it reports a step name of the executor (`read_file`, `write_file`) as a tool of another executor, it reads no name of the never-granted list, and no spec says how a word that no tool map holds is treated. This run states in `prompt-audit.spec.md` the rule for an executor with two sets of names and for a never-granted tool, and states what the rule reports for other names; the code, the tests and the change note are the plan's.

## Gaps closed

- G1: `plugins/tempergraph/docs/specs/prompt-audit.spec.md` (PRA-B15, PRA-B8 and PRA-B6 reworded, PRA-AC10, PRA-AC11) and `plugins/tempergraph/docs/specs/lifecycle-and-evals.spec.md` (LIF-B12, the clause that says what `lint-tool-name-foreign` reports)
- G2: `plugins/tempergraph/docs/specs/prompt-audit.spec.md` (PRA-B16, PRA-AC11, PRA-AC12)
- G3: `plugins/tempergraph/docs/specs/prompt-audit.spec.md` (PRA-B8: which names it reports, that it names the executors that hold the name, and the scenario of a word that no tool map holds; PRA-AC10, PRA-AC13), extracted from `plugins/tempergraph/engine/src/tempergraph/model/prompt_lint.py` as listed under Inferred behaviours

## Uncertainties closed

- U1: Answered: no, a made-up name does not fire today. `names()` (`plugins/tempergraph/engine/src/tempergraph/model/prompt_lint.py`, lines 77-83) keeps a backticked word as a tool name only when some executor's tool map holds it (`_tool_names`, lines 66-74), so a word no map holds is dropped before any rule sees it; `lint()` (lines 171-185) reports only a name that another executor's map holds and the step's own does not; `plugins/tempergraph/engine/tests/test_prompt_lint.py` (lines 55-58) pins that a backticked `coder` is not read as a tool name; `plugins/tempergraph/engine/src/tempergraph/audit/host.py` (lines 219-220) skips `tool-name-unknown` as owned by the lint, so the audit renders nothing of its own. PRA-B8 now says it, in its clause, in its scenario of a word no tool map holds and in PRA-AC13. Reading every backticked word as a possible tool name was not written: it would report artifact keys and fields and change the `claude` findings, against criterion 3; the option is an open question below
- U2: Assumed: a never-granted name is flagged with the reason its executor declares for it (PRA-B16), not passed. No file chooses: criterion 2 allows either outcome, and criterion 6 asks for a test on a never-granted tool that fails at the base, which a passing outcome could not give, since the base reads no never-granted name (`prompt_lint.py`, lines 66-83). If wrong: PRA-B16, PRA-AC11 and PRA-AC12 are replaced by one statement of why such a name is passed, LIF-B12 loses its second half, and the plan builds no never-granted check. Answered for the row's second question: a declared name that ends in `*` stands for every name that begins with the text before it, because AGT-B7 (`plugins/tempergraph/docs/specs/executor-antigravity-tools.spec.md`, line 61) gives `browser_*` as every tool that drives a browser, and the test of the declaration reads each declared name as a pattern (`plugins/tempergraph/engine/tests/test_antigravity_tools.py`, lines 139-147)
- U3: Answered: the declaration holds three pairs, `view_file` with `read_file`, `write_to_file` with `write_file` and `run_command` with `run_command` (`plugins/tempergraph/engine/src/tempergraph/executors/capabilities.py`, lines 95-99; AGT-B2 and AGT-AC2, `executor-antigravity-tools.spec.md`, lines 26-31 and 80). The second set the rule can read is therefore the step names of those pairs, as assumption A3 of the triage note has it, and `edit_file`, which the Purpose of that spec (line 5) lists among the step names, is in no pair: an `antigravity` step that names it is reported as naming a tool of `messages-api` until the declaration holds it (open question below). The first set is the tool map, 11 list names (`capabilities.py`, lines 76-81), against the 60 of `init.tools` on 1.5.15 (research `antigravity-cli-headless.rsrch.md`, row A29); a listed name that no capability maps is held by no tool map, so it is not reported. The MCP spelling is read nowhere: `_tool_names` leaves out every name with `{` (`prompt_lint.py`, line 72), the word pattern (line 46) cannot match `mcp({server}/{tool})`, and PRA-B8 already skips MCP names
- U4: Answered: criterion 3 ranks first and asks for the same findings, so the finding of a `claude` step stays word for word. The finding lists the executors whose tool maps hold the name (`prompt_lint.py`, lines 66-74 and 182-185), and the second set of an executor is read for a step on that executor only. PRA-B15 (scenario 3) and PRA-AC10 pin the `claude` findings as the base gives them: `view_file` names `antigravity`, `read_file` names `messages-api`

## Changed documents

- `plugins/tempergraph/docs/specs/prompt-audit.spec.md`: Depends on (one row), Does not own (new section, one row), PRA-B6 (the clause that says what tool names are resolved against), PRA-B8 (its first clause and two scenarios), PRA-B15 and PRA-B16 (new), PRA-AC10 to PRA-AC13 (new); collateral, reported: the second and third scenarios of PRA-B3 gain backticks around `Grep`, because the name reader reads backticked words only
- `plugins/tempergraph/docs/specs/lifecycle-and-evals.spec.md`: LIF-B12, the parenthetical that says what `lint-tool-name-foreign` reports

## Decisions

- The triage note lists no owner decision, and none was asked
- The rule stays an owned rule: its logic belongs to prompt lint and the audit renders it (ARC-B1 and ARC-AC4 of `plugins/tempergraph/docs/specs/audit-rule-catalog.spec.md`; the source test `plugins/tempergraph/engine/tests/test_audit.py`, lines 113-123, fails when `audit/` adds the finding of an owned rule itself), so PRA-B15 and PRA-B16 say what the audit renders and LIF-B12 says what the lint reports
- The check preview's leads on the length of a sentence (LIF-B12, 1296 characters; PRA-B6, 643; PRA-B8, 846) are left: each sentence was over 500 characters before this run (about 1250, 615 and 790), and each edit replaced one clause; splitting them would restructure results that no gap concerns
- The preview's pair leads of decision records (among them `add-messages-api-and-agent-sdk-executors` with `two-first-class-executors`, and `plugin-content-reaches-each-executor-by-a-declared-route` with `portable-authoring-surface`) are left as they are: each pair is among accepted records that name each other by path, one record of each pair is one that an edited spec already names (`lifecycle-and-evals.spec.md` names `two-first-class-executors` and `add-messages-api-and-agent-sdk-executors`, `prompt-audit.spec.md` names `portable-authoring-surface`), and no record is created or changed here
- A never-granted name is rendered as PRA-B8 renders a foreign name, with its own reason in the statement, and LIF-B12 lists it under `lint-tool-name-foreign`; a code of its own for it would change LIF-B12 and the catalog row, and is left to the plan
- No decision record and no research note: no gap asked for one, and no accepted record conflicts with a criterion (`plugins/tempergraph/docs/adr/audit-joins-existing-checks-and-files-nothing.adr.md` has the audit join the checks other components own)

## Architectural behaviours

- EWB-B2: met. The new behaviours and their scenarios name executors, tool names and rule codes, no workflow and no identifier a package declares
- EWB-B6: met. The need is written as a mechanism for any executor that declares pairs of names or never-granted tools, read from the executor's declaration, with no workflow named

## Inferred behaviours

- PRA-B8, "naming the name and the executors whose tool maps hold it": read in `prompt_lint.py` (lines 66-74 and 182-185), where the finding's statement lists the executors that hold the name; criterion 1 asks only that the name be named, and criterion 3 asks that a `claude` finding stay as it was
- PRA-B8, the condition "a name that another executor's tool map holds" and its scenario of `notes`: tested in `plugins/tempergraph/engine/tests/test_prompt_lint.py` (lines 55-58, a backticked `coder` is not read as a tool name) and read in `prompt_lint.py` (lines 77-83 and 171-185); the task's goal says a made-up name is reported, which the code does not do (see Open questions)
- PRA-B15, scenario 3 (`read_file` on a `claude` step names `messages-api`): read in `prompt_lint.py` (lines 66-74 and 171-185), where the tool map of `messages-api` holds `read_file`; it is the case of criterion 3 that a second set could change
- PRA-B16, the clause for a declared name that ends in `*`: read in AGT-B7 (`executor-antigravity-tools.spec.md`, line 61) and in `test_antigravity_tools.py` (lines 139-147); criterion 2 names the never-granted list and not its pattern entry
- PRA-B16, scenario 3 (a `claude` step naming `run_workflow` gets nothing): criterion 3, with the list declared by the executor the step runs on (AGT-B4)

## Open questions

- Should a backticked word that no executor declares as a tool name, such as a misspelt tool name, be reported on an `antigravity` step? The task's goal says a made-up name still is, and the code reports none (U1). Options: a) no, as today: the rule reports names that a declaration holds, so artifact keys and fields are not flagged and the `claude` findings stay as criterion 3 asks; b) yes, for a word of a tool-name shape or in the position of a tool name, which no document defines, and which would change `claude` findings unless it is limited to an executor with two sets. Until answered: a
- Should `edit_file`, which the Purpose of `executor-antigravity-tools.spec.md` lists among the step names and no pair holds, be known to an `antigravity` step? Options: a) not now: the audit reads declared names, so `edit_file` is reported as a name of `messages-api` until the declaration holds it, a change of `capabilities.py` and of the executor specs that the task excludes and a task of its own; b) the declaration gains a list of step names that no pair holds, and the audit reads it. Until answered: a
- Should PRA-B8 say what the audit shows? It says `tool-name-unknown` is a host-layer error, and the audit shows the owned finding as `prompt-lint:lint-tool-name-foreign`, a definition-layer warning (`plugins/tempergraph/engine/src/tempergraph/audit/__init__.py`, lines 71-87; `audit/catalog.py`, lines 316-318; `audit/host.py`, lines 219-220). Options: a) leave it, as no criterion asks and the same wording is in PRA-B7 for `ref-missing`; b) correct the layer and the severity in PRA-B8 in a task of its own. Until answered: a

## Left to the plan

- U5 (Detail): the change note in `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.14.0.json`: its format and the next free id are read at the run's base (the notes there run `E0.14.0-1` on); the task asks for one note written for a user, with a `line` of at most 25 words and 200 characters, and the check `python .github/check-versions.py --base origin/main --head HEAD`
- What a test looks at: the audit never emits a finding with the rule id `tool-name-unknown` (`audit/__init__.py`, lines 71-87, renders the lint's finding as `prompt-lint:lint-tool-name-foreign`; `audit/host.py`, lines 219-220, skips the row with its reason), so PRA-B15, PRA-B16 and PRA-B8 are decided through the lint's finding, as `test_audit.py` (lines 241-250) does, or through that rendered rule id
- How the rule reads the pairs and the never-granted list without a change of `executors/capabilities.py`, which the task excludes: they are module constants beside `ANTIGRAVITY` and not fields of `Capabilities` (`capabilities.py`, lines 85-122), and how a test changes the declaration (PRA-AC11) so that no list of tool names stays in the lint or in `audit/`
- Whether a never-granted finding takes a lint code of its own: LIF-B12 lists the lint's codes and the catalog row of `tool-name-unknown` (`audit/catalog.py`, lines 316-318) names `lint-tool-name-foreign`; each wording changes with a new code, and an `audit.ignore` entry for the old code does not cover it
- Whether `names.found` of the prompts matrix (PRA-B11; `audit/prompts.py`, lines 86-87) counts a never-granted name; the shared reader must stay as it is for `claude` (PRA-AC3; the source test `test_audit_surface.py`, lines 170-175)
- A name that is both never granted by the step's executor and held by another executor's tool map, and a pair whose step name is also never granted: no behaviour says which finding wins; one finding for each name is the least
- The same name twice in one template: the reader returns each name once (`prompt_lint.py`, line 83), so one finding for each distinct name
- Judge briefs, skills and agents: the rule reads step templates only (`prompt_lint.py`, line 160), and no behaviour here widens it
- A sentence that forbids a never-granted tool is reported too, because the rule reads names and not meaning (the Purpose of `prompt-audit.spec.md`)
- The tool surface audit's need and the staleness rule read the tool maps only (`audit/surface.py`, lines 127-135; `audit/host.py`, lines 200-214): a step name of the second set is not counted as a need and is never in a stamp's tool set; no behaviour is written, and the plan checks that PRA-B4 (no finding twice) holds for a step name and for a never-granted name
- The tests of criterion 6: model-free, with fixtures made by the tests and no live session; the fails-on-the-base proof is made at the landing review

## Reach

- `plugins/tempergraph/engine/src/tempergraph/model/prompt_lint.py` (lines 46, 66-83, 160-185): the name reader and `lint-tool-name-foreign`, the owner of the rule; the task's likely files name `audit/`, but ARC-AC4 keeps an owned rule's logic out of it
- `plugins/tempergraph/engine/src/tempergraph/executors/capabilities.py` (lines 76-124): the declaration the rule reads; not edited by the task
- `plugins/tempergraph/engine/src/tempergraph/executors/antigravity.py` (lines 17 and 35): `TOOL_NAMES` is built from the pairs, so the pairs have one reader today
- `plugins/tempergraph/engine/src/tempergraph/audit/host.py` (lines 200-224): the skip of `tool-name-unknown` and `stale_tools`, which reads the tool maps
- `plugins/tempergraph/engine/src/tempergraph/audit/catalog.py` (lines 316-318): the row of `tool-name-unknown` and its owner text
- `plugins/tempergraph/engine/src/tempergraph/audit/prompts.py` (lines 68 and 86-87): the prompts matrix counts the tools the shared reader finds
- `plugins/tempergraph/engine/src/tempergraph/audit/surface.py` (lines 127-135): the tool surface audit keeps a name as a need only when the executor's tool map holds it
- `plugins/tempergraph/engine/src/tempergraph/contracts.py` (lines 716-720): `knows_tool`, the loop's view of a known tool name, reads the tool map only; untouched

## Reading list

- `plugins/tempergraph/docs/specs/prompt-audit.spec.md` (PRA-B3, PRA-B6, PRA-B8, PRA-B15, PRA-B16, PRA-AC2, PRA-AC3, PRA-AC10 to PRA-AC13): the behaviours and criteria the plan implements and the tests carry
- `plugins/tempergraph/docs/specs/lifecycle-and-evals.spec.md` (LIF-B12, LIF-AC6; lines 99-104): the lint's definition of `lint-tool-name-foreign`, which this run edited
- `plugins/tempergraph/docs/specs/executor-antigravity-tools.spec.md` (AGT-B1 to AGT-B4, AGT-B7, AGT-AC2, AGT-AC4): the pairs and the never-granted list the rule reads
- `plugins/tempergraph/docs/specs/audit-rule-catalog.spec.md` (ARC-B1, ARC-AC4; lines 118-123 and 141): an owned rule is rendered and its logic is not copied into the audit
- `plugins/tempergraph/engine/src/tempergraph/model/prompt_lint.py` (lines 46, 66-83, 138-185): where the names are read and `lint-tool-name-foreign` is raised
- `plugins/tempergraph/engine/src/tempergraph/executors/capabilities.py` (lines 65-136): the declaration (`ANTIGRAVITY`, the sets, the pairs, the never-granted list, `DECLARED`)
- `plugins/tempergraph/engine/src/tempergraph/audit/__init__.py` (lines 71-87): how a lint finding is rendered as `prompt-lint:<code>`
- `plugins/tempergraph/engine/src/tempergraph/audit/host.py` (lines 200-224): the skip reason of `tool-name-unknown` and `stale_tools`
- `plugins/tempergraph/engine/src/tempergraph/audit/catalog.py` (lines 316-318): the catalog row to reword if the code changes
- `plugins/tempergraph/engine/src/tempergraph/audit/prompts.py` (lines 56-89): the prompts matrix and its `names` cell
- `plugins/tempergraph/engine/tests/test_audit.py` (lines 113-123 and 241-250): the source test of owned rules and the table test of a foreign name over the executors
- `plugins/tempergraph/engine/tests/test_prompt_lint.py` (lines 16-37 and 55-58): the planted defect of `lint-tool-name-foreign` and the test of the name reader
- `plugins/tempergraph/engine/tests/test_audit_surface.py` (lines 156-175): the shared-reader test and the source test that bars the reader's names from `surface.py`
- `plugins/tempergraph/engine/tests/test_antigravity_tools.py` (lines 87-153): how the declaration is tested and how a table is changed by a test
- `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.14.0.json` (the last notes): the format and the next free id of the change note
- `batch-queue/tasks/ag6-the-prompt-audit-knows-both-of-agys-tool-name-sets.md` (lines 21-23): the change note's wording limits and the commands that verify the change
