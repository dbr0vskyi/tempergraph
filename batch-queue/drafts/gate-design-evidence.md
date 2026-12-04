# Gate design: evidence from the temperspec runs on this machine

Draft of 2026-12-04, for the owner's direction of the same day on how deterministic checks and judges should be designed. This file holds the evidence; the rules drawn from it are in `gate-design-guidance.md` beside it.

Example (one workflow). Everything in this file is evidence from one workflow package and its runs: its unit names, criterion ids and artifact names are that package's own, and none of them is an engine rule or belongs in engine text. The workflow-neutral statements drawn from it are the rule tables of the guidance (its section 0, "Generic first"); the package-side changes are the requests `q5-temperspec-gate-noise`, `q6-requirement-reading-before-code-gate` and `q7-reading-gate-asks`. The owner accepted the guidance on 2026-12-04 (G1 to G8).

Every number is marked **measured** (with how) or **estimated**. Section 8 lists what could not be measured.

## 0. Sources and method

- Run records: `.tempergraph/runs/temperspec/*/run.jsonl` of this repository's state root. 69 threads, first started 2026-11-25, last 2026-12-04, workflow versions 0.1.0 to 0.8.0 pooled. 2,474 `check` records, 1,631 `judgement` records, 2,643 `gate` records, 150 `pause` records, 149 `human` records (measured: counted by kind).
- Session cost: the `agent_run` records' reported cost. All sessions: 1,395.52 USD. Step sessions 989.94 (1,490), retry sessions 202.01 (447), judge sessions 195.68 (1,632), judge re-reads 7.68 (44), re-asks 0.21 (5) (measured).
- Operator reasons: the `intervention` records of `.tempergraph/ledger.jsonl` (158 for this workflow; the run log's `human` record holds no reason).
- Package source: `plugins/temperspec-tgraph/outcome.json` (revision 35, 139 criteria), `workflow/temperspec/checks.py`, `specfmt.py`, `review.py`, `judges/*.md`, `prompts/*.md`, at `dbr0vskyi/trunk` `efd86cc5`.
- Escapes: `batch-queue/HAND-CHANGES.md` (89 rows, 59 of kind `landing fix`).
- A **fire** is one criterion id in a check record's `failed` list, or one id in a judgement record's `blockers` list. 492 fires: 223 from checks, 269 from judges (measured).
- A gate **evaluation** is one check record with the judgement that follows it for the same unit and map item. The **next evaluation** is the following one for the same unit and item in the same thread. A fire **cleared** when the id is not failing at the next evaluation, **repeated** when it is, and has **no later evaluation** when the run paused, stopped or went elsewhere.
- **Retry cost of a fire**: the cost of the step and retry sessions of that unit and item between the fire and the next evaluation, divided equally among the criteria that failed together. It leaves out the judge session that grades the retry, the check's own commands, and a person's time.
- **Form-only**: whether the retry changed what the artifact says, or only a mark, a spelling, a line position, a declared value the check had already computed, or nothing. Read from the retry session's `Edit` and `Write` tool calls (changed characters, and the changed text itself), and for three criteria from a line diff of the whole artifact before and after. Edits made through a shell are not seen.

## 1. Inventory of the gates

Classes: **FORM** (layout, wording, a mark, a section present, a size), **TRACE** (a link or id resolves, a row names a file that changed, two places agree), **FACT** (a command passed, a file is committed, the session opened a file, a git fact), **VALUE** (the artifact achieves the step's goal: correctness, completeness, quality of reasoning or design). A fifth class was needed: **META**, a criterion about the workflow package itself (what a prompt says, how the gate's check behaves) that no run's artifact can meet or miss. A run cannot fail it; the package's own tests prove it.

Classification is by hand from each criterion's text and `check_method` (139 of 139 classified).

### 1.1 Totals per unit

| Unit | Criteria | Check FORM | Check TRACE | Check FACT | Check META | Check blockers | Judge FORM | Judge TRACE | Judge VALUE | Judge blockers |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `outcome` | 12 | 2 | 4 | 4 | 0 | 9 | 0 | 0 | 2 | 2 |
| `read_component` | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 1 | 2 |
| `setup` | 11 | 4 | 3 | 2 | 0 | 7 | 0 | 0 | 2 | 1 |
| `triage` | 11 | 4 | 2 | 2 | 0 | 8 | 0 | 0 | 3 | 2 |
| `discovery_short` | 9 | 1 | 3 | 3 | 1 | 7 | 0 | 0 | 1 | 1 |
| `read_gap` | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 1 | 2 |
| `discovery` | 30 | 9 | 6 | 3 | 8 | 16 | 0 | 0 | 4 | 3 |
| `plan` | 9 | 2 | 2 | 3 | 1 | 6 | 0 | 0 | 1 | 1 |
| `expand` | 9 | 2 | 2 | 4 | 0 | 7 | 0 | 0 | 1 | 1 |
| `phase` | 7 | 1 | 2 | 2 | 0 | 5 | 0 | 1 | 1 | 2 |
| `code` | 29 | 1 | 2 | 5 | 16 | 13 | 0 | 1 | 4 | 4 |
| `independent_review` | 5 | 0 | 1 | 2 | 1 | 4 | 1 | 0 | 0 | 1 |
| `regeneration` | 3 | 0 | 0 | 3 | 0 | 3 | 0 | 0 | 0 | 0 |
| **all** | 139 | 26 | 27 | 33 | 27 | 85 | 1 | 4 | 21 | 22 |

Read across:

- 113 of 139 criteria are the check's, 26 are the judge's. Of the judge's 26, 21 are about value, 4 are traces a program could decide (`ts-phs-scope`, `ts-code-scope`, `ts-rdg-cited`, `ts-rdc-cited`) and 1 is a form read (`ts-rev-blockers`: "no finding marked blocking remains", with a brief that says "Do not judge whether a blocking finding is right").
- 27 criteria (19 %) are META. 16 of them sit on the code gate and 8 on the discovery gate. Five of the code gate's are blockers (`ts-code-base`, `-touch`, `-passes`, `-nobase`, `-mixed`).
- What the 113 check criteria read (by hand): free prose matched by pattern 38, the package itself 27, git facts 16, a table cell 11, the session's tool-call log 11, a structured field 6, a command's exit 4. A structured field is the rarest source.
- The judge is shown every criterion of its gate, not only its own. The judgement records hold a status for each (measured: section 3).

### 1.2 Every criterion

#### `outcome` (12 criteria)

| Criterion | By | Sev | Class | Reads | Asserts |
| --- | --- | --- | --- | --- | --- |
| `ts-committed` | check | bloc | FACT | git facts | Every file the run changed is committed on the run's own branch |
| `ts-spec-form` | check | bloc | FORM | prose by pattern | Every spec the run edited passes the spec rule's structure check |
| `ts-spec-cap` | check | bloc | FORM | structured field | No spec the run edited is over 400 lines |
| `ts-spec-links` | check | bloc | TRACE | prose by pattern | Every id that a spec the run edited links to resolves to exactly one definition |
| `ts-spec-moved` | check | bloc | TRACE | prose by pattern | An acceptance criterion that a split left in a spec may name a behaviour the split moved to another spec, where it ke… |
| `ts-spec-parent` | check | bloc | TRACE | prose by pattern | An acceptance criterion of a spec split from another may name an id of the spec it was split from: the spec rule's st… |
| `ts-spec-fresh` | check | bloc | FACT | git facts | No spec the run edited has changed on the base branch since the run started |
| `ts-traced` | check | bloc | TRACE | prose by pattern | Every acceptance criterion the run added or reworded in a spec, and every criterion that proves a behaviour the run a… |
| `ts-verify` | check | bloc | FACT | command exit | Every verification command the plan lists exits 0 on the branch head |
| `ts-collateral` | check | warn | FACT | git facts | No spec file is edited without a change to a behaviour or an acceptance criterion |
| `ts-spec-sync` | judge | bloc | VALUE | judge reads | No behaviour in a spec the run edited contradicts a behaviour in a spec it links to |
| `ts-accepted` | judge | bloc | VALUE | judge reads | Each acceptance criterion of the task is achieved by the run's commits |

#### `read_component` (2 criteria)

| Criterion | By | Sev | Class | Reads | Asserts |
| --- | --- | --- | --- | --- | --- |
| `ts-rdc-answers` | judge | bloc | VALUE | judge reads | The findings (`component_finding`) of a component folder's reading say what the folder holds and what someone outside… |
| `ts-rdc-cited` | judge | bloc | TRACE | judge reads | The findings (`component_finding`) name each file they rest on with its line ranges or ids |

#### `setup` (11 criteria)

| Criterion | By | Sev | Class | Reads | Asserts |
| --- | --- | --- | --- | --- | --- |
| `ts-set-form` | check | bloc | FORM | prose by pattern | The overview spec and every spec the setup note lists pass the spec rule's structure check |
| `ts-set-listed` | check | bloc | TRACE | prose by pattern | Every spec the setup note lists exists and is named by its path in the overview spec |
| `ts-set-links` | check | bloc | TRACE | prose by pattern | Every id that a spec of the setup step mentions resolves to exactly one definition |
| `ts-set-named` | check | bloc | FORM | prose by pattern | No line of a spec the setup step wrote outside a workflow package names that package or its workflow |
| `ts-set-literal` | check | warn | FORM | prose by pattern | Every line of a spec the setup step wrote is reported to the judge as a lead when its words tie it to a task or a change |
| `ts-set-wording` | check | warn | FORM | prose by pattern | A behaviour sentence over 500 characters, a word two readers could measure differently or a placeholder in a spec wri… |
| `ts-set-evidence` | check | bloc | TRACE | table cell | Every behaviour in a spec written at setup has a row under Evidence giving the basis `tested` or `read`, code with li… |
| `ts-set-ruleread` | check | bloc | FACT | session tool-call log | Each rule file the setup prompt names (spec.rule.md, extraction.rule.md, task-notes.rule.md, documents.rule.md) that … |
| `ts-set-commit` | check | bloc | FACT | git facts | Every file the setup step changed is committed |
| `ts-set-true` | judge | bloc | VALUE | judge reads | Every behaviour the setup step wrote describes what the code does now |
| `ts-set-cover` | judge | warn | VALUE | judge reads | Every top-level part of the code base belongs to a component with a spec or is listed as not covered |

#### `triage` (11 criteria)

| Criterion | By | Sev | Class | Reads | Asserts |
| --- | --- | --- | --- | --- | --- |
| `ts-tri-form` | check | bloc | FORM | prose by pattern | The triage note has each section the triage rule requires, states the task's intent (goal, in scope, out of scope, as… |
| `ts-tri-route` | check | bloc | TRACE | prose by pattern | The route follows the gap list and the open questions: discovery with a gap or with a question that blocks or shapes … |
| `ts-tri-ruleread` | check | bloc | FACT | session tool-call log | Each rule file the triage prompt names (task-notes.rule.md, documents.rule.md) that the repository holds under .claud… |
| `ts-tri-commit` | check | bloc | FACT | git facts | Every file the triage step changed is committed |
| `ts-tri-criteria` | judge | bloc | VALUE | judge reads | Every acceptance criterion in the triage note is stated by the task |
| `ts-tri-gaps` | judge | bloc | VALUE | judge reads | Every concept the task needs that no ready spec covers is listed as a gap |
| `ts-tri-uncertain` | judge | warn | VALUE | judge reads | Every question the task leaves open about its own intent that would change which behaviours are written is an uncerta… |
| `ts-tri-covered` | check | bloc | TRACE | prose by pattern | Every gap row that says `Covered by` names a behaviour id and the id of a criterion that names that behaviour, both o… |
| `ts-tri-owner` | check | bloc | FORM | prose by pattern | With the conversation setting `never`, `blocking` or `always`, the triage note says for every gap row whether the gap… |
| `ts-tri-architectural` | check | bloc | FORM | prose by pattern | On a repository with an architectural spec the triage note lists the architectural behaviours the task touches in a s… |
| `ts-tri-conflict` | check | bloc | FORM | prose by pattern | A row that says `conflicts` names its criterion, leaves that criterion as the task states it and has an owner decisio… |

#### `discovery_short` (9 criteria)

| Criterion | By | Sev | Class | Reads | Asserts |
| --- | --- | --- | --- | --- | --- |
| `ts-dsh-form` | check | bloc | FORM | prose by pattern | The short visit's hand-off has each section the task-notes rule requires |
| `ts-dsh-cited` | check | bloc | TRACE | prose by pattern | The hand-off's `Gaps closed` names every behaviour id a gap row of the triage note cites |
| `ts-dsh-only` | check | bloc | FACT | prose by pattern | The short visit's hand-off lists no changed document |
| `ts-dsh-settled` | check | bloc | TRACE | structured field | The `settled` value is `no` exactly when a line of `Gaps closed` says `Not covered` |
| `ts-dsh-reading` | check | bloc | TRACE | prose by pattern | The hand-off of a settled short visit has a reading list of at most 10 items, each naming an existing file, the line … |
| `ts-dsh-limit` | check | warn | META | the package itself | The short visit's prompt tells the session to read at most 10 files |
| `ts-dsh-ruleread` | check | bloc | FACT | session tool-call log | Each rule file the short discovery prompt names (task-notes.rule.md, documents.rule.md) that the repository holds und… |
| `ts-dsh-commit` | check | bloc | FACT | git facts | Every file the short discovery step changed is committed |
| `ts-dsh-answers` | judge | bloc | VALUE | judge reads | Every behaviour a gap row cites answers that gap's question as the task's acceptance criteria need it, or the hand-of… |

#### `read_gap` (2 criteria)

| Criterion | By | Sev | Class | Reads | Asserts |
| --- | --- | --- | --- | --- | --- |
| `ts-rdg-answers` | judge | bloc | VALUE | judge reads | The findings of a gap's reading answer the gap, or state what was searched |
| `ts-rdg-cited` | judge | bloc | TRACE | judge reads | The findings name each file they rest on with its line ranges or ids |

#### `discovery` (30 criteria)

| Criterion | By | Sev | Class | Reads | Asserts |
| --- | --- | --- | --- | --- | --- |
| `ts-dis-form` | check | bloc | FORM | prose by pattern | Every spec the discovery step wrote passes the spec rule's structure check |
| `ts-dis-budget` | check | bloc | FORM | structured field | Every spec the discovery step wrote is within the repository's spec budget: at most 400 lines and at most 30 KB (30,7… |
| `ts-dis-over` | check | bloc | META | the package itself | A spec over the budget in lines or in bytes fails the discovery check with a finding, carried to the next discovery a… |
| `ts-dis-names` | check | bloc | FORM | git facts | Every document the discovery step created carries its type suffix in its file name |
| `ts-dis-links` | check | bloc | TRACE | prose by pattern | Every id that a document of the discovery step links to resolves to exactly one definition |
| `ts-dis-ruleread` | check | bloc | FACT | session tool-call log | Each rule file the discovery prompt names (spec.rule.md, extraction.rule.md, decision.rule.md, research.rule.md, task… |
| `ts-dis-commit` | check | bloc | FACT | git facts | Every file the discovery step changed is committed |
| `ts-dis-gaps` | judge | bloc | VALUE | judge reads | Every gap in the triage note is closed by a document the hand-off names |
| `ts-dis-behaviour` | judge | bloc | VALUE | judge reads | Every behaviour the discovery step wrote states an observable result with no internal name |
| `ts-dis-named` | check | bloc | FORM | prose by pattern | No line the discovery step added to a spec outside a workflow package names that package or its workflow |
| `ts-dis-literal` | check | warn | FORM | prose by pattern | Every line the discovery step added to a spec in words that tie it to the task is reported to the judge as a lead |
| `ts-dis-wording` | check | warn | FORM | prose by pattern | A behaviour sentence over 500 characters, a word two readers could measure differently or a placeholder that discover… |
| `ts-dis-specname` | check | bloc | FORM | git facts | A spec created in discovery is named for its capability: no task id, issue number or leading work verb in its file na… |
| `ts-dis-depends` | check | warn | TRACE | prose by pattern | A spec that discovery edited and lists under `Depends on` a spec that none of its behaviours or criteria links reache… |
| `ts-dis-adrform` | check | bloc | FORM | prose by pattern | Every decision record the discovery step created, or changed when the base branch does not hold it as accepted (ABH-B… |
| `ts-dis-adrbody` | check | bloc | FACT | git facts | The discovery check fails a change to a decision record that the base branch holds as accepted (ABH-B9) other than th… |
| `ts-dis-adrpointer` | check | bloc | META | the package itself | The discovery check passes a decision record that the base branch holds as accepted (ABH-B9) when the step changed it… |
| `ts-dis-adrlead` | check | warn | FORM | prose by pattern | A decision record the discovery step created, or changed when the base branch does not hold it as accepted (ABH-B9), … |
| `ts-dis-general` | judge | bloc | VALUE | judge reads | Every behaviour written or edited in discovery states a general rule of its capability that reads true to someone who… |
| `ts-dis-scope` | judge | warn | VALUE | judge reads | No document the discovery step wrote covers a concept outside the task's gaps |
| `ts-dis-reading` | check | bloc | TRACE | prose by pattern | The hand-off of a task that goes on to a plan has a reading list with one item for each file the plan will need, nami… |
| `ts-dis-uncertain` | check | bloc | TRACE | prose by pattern | Every open question of the triage note that blocks or shapes the change has one line under the hand-off's Uncertainti… |
| `ts-dis-architectural` | check | bloc | TRACE | prose by pattern | The hand-off of a task whose triage note lists architectural behaviours has a section `Architectural behaviours` with… |
| `ts-dis-conflict` | check | bloc | TRACE | prose by pattern | Each owner decision about a conflict is closed in the hand-off as the architectural behaviours spec states (ABH-B11, … |
| `ts-dis-narrow` | check | warn | META | the package itself | Every discovery prompt tells the session to search for ids and names, to read the line ranges it needs instead of who… |
| `ts-dis-preview` | check | warn | META | the package itself | The engine's check preview is declared on the discovery step, and the discovery prompt tells the session to call it a… |
| `ts-dis-previewed` | check | warn | META | the package itself | A preview of the discovery gate's check lists each failing finding with the criterion, place and fix that the gate's … |
| `ts-dis-pending` | check | warn | META | the package itself | A preview of the discovery gate's check lists no failure for what only the end of the session settles: the commit tha… |
| `ts-dis-gate` | check | warn | META | the package itself | The discovery gate's check grades each criterion of the gate with the severity and the verifier the package declares … |
| `ts-dis-mended` | check | warn | META | the package itself | A discovery attempt whose session mended each failing finding its preview listed passes the discovery gate's check, s… |

#### `plan` (9 criteria)

| Criterion | By | Sev | Class | Reads | Asserts |
| --- | --- | --- | --- | --- | --- |
| `ts-plan-form` | check | bloc | FORM | table cell | The plan has each section the plan rule requires, with the status `planned` and a completed mark only on a row that k… |
| `ts-plan-trace` | check | bloc | TRACE | table cell | Every acceptance criterion in the triage note is named by at least one plan requirement, and in a simple plan by a pr… |
| `ts-plan-links` | check | bloc | TRACE | table cell | In a simple plan every task row names a requirement of the plan, every requirement is named by a row, and every docum… |
| `ts-plan-size` | check | bloc | FACT | structured field | The complexity value matches the plan's measured signs |
| `ts-plan-scope` | check | warn | FORM | prose by pattern | No requirement or task row says it does less than asked (a stub, a placeholder, for now, a later task) |
| `ts-plan-ruleread` | check | bloc | FACT | session tool-call log | Each rule file the plan prompt names (plan.rule.md, documents.rule.md) that the repository holds under .claude/rules/… |
| `ts-plan-commit` | check | bloc | FACT | git facts | Every file the plan step changed is committed |
| `ts-plan-spec` | judge | bloc | VALUE | judge reads | No plan requirement contradicts a behaviour of a spec the plan references |
| `ts-plan-reading` | check | warn | META | the package itself | The plan prompt tells the session to start from the hand-off's reading list and to open another file only for what th… |

#### `expand` (9 criteria)

| Criterion | By | Sev | Class | Reads | Asserts |
| --- | --- | --- | --- | --- | --- |
| `ts-exp-rows` | check | bloc | FORM | table cell | Every phase of the plan has at least one task row, a completed mark only on a row that kept its mark through a trip b… |
| `ts-exp-tests` | check | bloc | TRACE | table cell | Every code row is preceded by a test row that names an acceptance criterion id, every acceptance criterion of the tas… |
| `ts-exp-links` | check | bloc | TRACE | table cell | Every task row names a requirement of the plan, every requirement is named by a row, and every document under Docs to… |
| `ts-exp-commands` | check | bloc | FACT | structured field | Every verification command in the plan resolves against the repository's allowed commands |
| `ts-exp-scope` | check | warn | FORM | prose by pattern | No task row says it does less than asked (a stub, a placeholder, for now, a later task) |
| `ts-exp-ruleread` | check | bloc | FACT | session tool-call log | Each rule file the expand prompt names (plan.rule.md) that the repository holds under .claude/rules/temperspec/ is op… |
| `ts-exp-opened` | check | bloc | FACT | session tool-call log | A task row that names a file that exists in the repository, unless its completed mark is kept (KMK-B1), has that file… |
| `ts-exp-commit` | check | bloc | FACT | git facts | Every file the expand step changed is committed |
| `ts-exp-design` | judge | bloc | VALUE | judge reads | Every task row implements a requirement of the plan with no change to the plan's design |

#### `phase` (7 criteria)

| Criterion | By | Sev | Class | Reads | Asserts |
| --- | --- | --- | --- | --- | --- |
| `ts-phs-rows` | check | bloc | FORM | table cell | Every row of the phase is marked completed with its date |
| `ts-phs-changed` | check | bloc | TRACE | table cell | The file of every row of the phase marked completed changed in the run, whichever attempt or visit changed it (KMK-B8) |
| `ts-phs-proof` | check | bloc | TRACE | prose by pattern | Each criterion a test row of the phase proves is carried by a test in the row's file, and that test is not skipped |
| `ts-phs-order` | check | bloc | FACT | session tool-call log | A source file of the phase is not changed before the phase's test files are first written (SRC-B6) |
| `ts-phs-commit` | check | bloc | FACT | git facts | Every file the phase changed is committed |
| `ts-phs-change` | judge | bloc | VALUE | judge reads | Each row of the phase has its change in the file the row names |
| `ts-phs-scope` | judge | bloc | TRACE | judge reads | No file changed since the phase step was entered is a file that no row of the phase or of an earlier phase names, apa… |

#### `code` (29 criteria)

| Criterion | By | Sev | Class | Reads | Asserts |
| --- | --- | --- | --- | --- | --- |
| `ts-code-rows` | check | bloc | FORM | table cell | Every task row of the plan is marked completed with its date in a plan whose status is `completed`, checked before an… |
| `ts-code-changed` | check | bloc | TRACE | table cell | The file of every task row marked completed changed in the run, whichever visit of the code step changed it (KMK-B8) |
| `ts-code-verify` | check | bloc | FACT | command exit | Every verification command the plan lists exits 0 when the gate runs it, whatever the step reported about its own run |
| `ts-code-proof` | check | bloc | TRACE | prose by pattern | Each criterion a test row proves is carried by a test in the row's file, and that test is not skipped |
| `ts-code-lane` | check | bloc | FACT | git facts | A change in the quick lane edits only the files its triage note names, with at most 2 code files, a bookkeeping path … |
| `ts-code-ruleread` | check | bloc | FACT | session tool-call log | Each rule file the code prompt names (task-notes.rule.md, plan.rule.md) that the repository holds under .claude/rules… |
| `ts-code-order` | check | bloc | FACT | session tool-call log | A phase's source files are not changed before the phase's test files are first written |
| `ts-code-commit` | check | bloc | FACT | git facts | Every file the code step changed is committed |
| `ts-code-aligned` | judge | bloc | VALUE | judge reads | The code change agrees by meaning with every behaviour of each spec the run edited |
| `ts-code-related` | judge | bloc | VALUE | judge reads | The code change breaks no behaviour of a related spec that the run did not edit |
| `ts-code-change` | judge | bloc | VALUE | judge reads | Each task row's change is in the file the row names |
| `ts-code-tests` | judge | bloc | VALUE | judge reads | Each test that carries an acceptance criterion id asserts what that criterion states |
| `ts-code-scope` | judge | warn | TRACE | judge reads | No file is changed that no task row names |
| `ts-code-once` | check | warn | META | the package itself | The code prompt tells the session to run only the test files a phase's rows name after that phase, and each verificat… |
| `ts-code-reuse` | check | warn | META | the package itself | The code gate runs a verification command only when no result of that command is recorded for the same tree, so a ret… |
| `ts-code-base` | check | bloc | META | the package itself | A verification command that fails at the gate and fails with the same non-zero exit code at the run's base commit mak… |
| `ts-code-touch` | check | bloc | META | the package itself | A verification command that fails at the gate and fails with a different non-zero exit code at the run's base commit … |
| `ts-code-passes` | check | bloc | META | the package itself | A verification command that exits 0 at the run's base commit and fails at the gate fails the check, so the code step … |
| `ts-code-nobase` | check | bloc | META | the package itself | A verification command that fails at the gate and was not compared with the run's base commit (the run has no base co… |
| `ts-code-mixed` | check | bloc | META | the package itself | When a verification command is judged environmental and another finding of the code check also fails, the check fails… |
| `ts-code-evidence` | check | warn | META | the package itself | The code check's evidence names each verification command that failed at the gate with its exit code at the gate and … |
| `ts-code-preview` | check | warn | META | the package itself | The engine's check preview is declared on the code step, and the code prompt tells the session to make its one run of… |
| `ts-code-spend` | check | warn | META | the package itself | A verification command that exits 0 at the gate is never run at the run's base commit, and one that fails is run ther… |
| `ts-code-previewed` | check | warn | META | the package itself | A preview of the code gate's check, run after the last phase with the plan marked completed, runs each verification c… |
| `ts-code-session` | check | warn | META | the package itself | The code gate does not run a verification command again when the session ran it through the check preview on the same… |
| `ts-code-rerun` | check | warn | META | the package itself | The code gate runs a verification command again when any file of the tree changed after the session's run of it (CHK-… |
| `ts-code-ran` | check | warn | META | the package itself | The code gate's evidence names each verification command of the plan that the gate ran or reused, with the word `reus… |
| `ts-code-left` | check | warn | META | the package itself | The code prompt tells the session that a verification command the preview reports as left to the gate is run by the g… |
| `ts-code-leftrun` | check | warn | META | the package itself | A verification command that the preview left to the gate is started by the code gate, once on an unchanged tree, and … |

#### `independent_review` (5 criteria)

| Criterion | By | Sev | Class | Reads | Asserts |
| --- | --- | --- | --- | --- | --- |
| `ts-rev-form` | check | bloc | TRACE | prose by pattern | Each finding names an existing file, a line inside it and a mark, in numbered order, or the section says None |
| `ts-rev-session` | check | bloc | FACT | session tool-call log | The reader opened no hand-over document of the run and wrote no file but its draft |
| `ts-rev-commit` | check | bloc | FACT | git facts | Every file the step left is committed, with nothing uncommitted in the workspace |
| `ts-rev-step` | check | bloc | META | the package itself | In the quick lane every blocking finding sends the run to the code step, in any other lane a blocking finding on a fi… |
| `ts-rev-blockers` | judge | bloc | FORM | judge reads | No finding the reader marked blocking remains |

#### `regeneration` (3 criteria)

| Criterion | By | Sev | Class | Reads | Asserts |
| --- | --- | --- | --- | --- | --- |
| `ts-rgn-declaration` | check | bloc | FACT | structured field | The repository's declaration of regenerations is absent or usable |
| `ts-rgn-ran` | check | bloc | FACT | command exit | Every regeneration whose input the run changed ran to an end |
| `ts-rgn-passed` | check | bloc | FACT | command exit | No regeneration failed |

## 2. What the criteria did in the runs

### 2.1 The cost of one fire

- 336 retry sessions followed a fire. Median cost 0.195 USD, mean 0.515, total 173.15, median duration 41 s (measured). 158 followed a check fire (median 0.205, total 78.79) and 178 a judge block (median 0.182, total 94.36).
- The median depends on the unit (measured, retry sessions after a fire): discovery 3.27 USD (28 sessions, 90.94 total), independent review 0.57 (47), code 0.31 (53), plan 0.22 (33), expand 0.20 (24), triage 0.17 (22), phase 0.12 (86), gap reading 0.10 (41).
- Each retry is graded again. Median judge session: code 0.25, discovery 0.18, plan 0.14, outcome 0.14, phase 0.11, read_gap 0.11, expand 0.10, triage 0.09, review 0.03 (measured).
- So a false failure costs about 0.3 to 0.5 USD outside discovery and about 3.5 USD in discovery (estimated: retry median plus judge median).
- A fire can end in a pause. 86 of the 150 pauses followed a gate evaluation that had a failing check, a judge block or a gap flag (measured by attaching each pause to the last evaluation of its unit: 36 after a check fail, 45 after a judge block, 5 after a gap flag alone). The person's or operator's time for a pause is not in this count.

### 2.2 Per criterion

"Evaluated" is the unit's check records for a check criterion and the unit's judgements for a judge criterion. A check that ends early does not reach its later criteria, so the true count can be lower.

| Unit | Criterion | Class | Evaluated | Check fails | Judge blocks | Cleared next | Repeated | No later evaluation | Pause followed | Retry cost, split (USD) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `phase` | `ts-phs-change` | VALUE | 405 | 0 | 46 | 35 | 7 | 4 | 8 | 5.92 |
| `independent_review` | `ts-rev-blockers` | FORM | 94 | 0 | 39 | 22 | 11 | 6 | 14 | 19.02 |
| `read_gap` | `ts-rdg-answers` | VALUE | 627 | 0 | 39 | 35 | 1 | 3 | 1 | 3.52 |
| `code` | `ts-code-verify` | FACT | 180 | 35 | 0 | 12 | 15 | 8 | 16 | 8.31 |
| `code` | `ts-code-related` | VALUE | 118 | 0 | 18 | 7 | 9 | 2 | 5 | 3.11 |
| `phase` | `ts-phs-scope` | TRACE | 405 | 0 | 18 | 6 | 5 | 7 | 9 | 0.99 |
| `code` | `ts-code-tests` | VALUE | 118 | 0 | 17 | 4 | 10 | 3 | 5 | 3.03 |
| `phase` | `ts-phs-proof` | TRACE | 469 | 16 | 0 | 16 | 0 | 0 | 0 | 1.70 |
| `discovery` | `ts-dis-general` | VALUE | 86 | 0 | 15 | 14 | 1 | 0 | 2 | 40.33 |
| `independent_review` | `ts-rev-form` | TRACE | 113 | 14 | 0 | 14 | 0 | 0 | 0 | 7.05 |
| `code` | `ts-code-aligned` | VALUE | 118 | 0 | 14 | 4 | 8 | 2 | 4 | 1.83 |
| `phase` | `ts-phs-rows` | FORM | 469 | 13 | 0 | 10 | 3 | 0 | 6 | 3.10 |
| `triage` | `ts-tri-form` | FORM | 100 | 13 | 0 | 13 | 0 | 0 | 0 | 2.08 |
| `plan` | `ts-plan-form` | FORM | 130 | 11 | 0 | 9 | 2 | 0 | 0 | 2.61 |
| `expand` | `ts-exp-opened` | FACT | 121 | 11 | 0 | 11 | 0 | 0 | 0 | 1.80 |
| `code` | `ts-code-ruleread` | FACT | 180 | 10 | 0 | 7 | 2 | 1 | 3 | 1.30 |
| `code` | `ts-code-change` | VALUE | 118 | 0 | 10 | 3 | 5 | 2 | 3 | 1.01 |
| `plan` | `ts-plan-spec` | VALUE | 102 | 0 | 9 | 8 | 1 | 0 | 1 | 2.51 |
| `outcome` | `ts-verify` | FACT | 72 | 9 | 0 | 1 | 2 | 6 | 7 | 0.00 |
| `discovery` | `ts-dis-uncertain` | TRACE | 106 | 6 | 2 | 7 | 1 | 0 | 1 | 21.48 |
| `expand` | `ts-exp-links` | TRACE | 121 | 8 | 0 | 7 | 1 | 0 | 1 | 0.86 |
| `discovery` | `ts-dis-form` | FORM | 106 | 7 | 0 | 7 | 0 | 0 | 0 | 16.73 |
| `plan` | `ts-plan-size` | FACT | 130 | 7 | 0 | 6 | 1 | 0 | 0 | 2.41 |
| `expand` | `ts-exp-design` | VALUE | 80 | 0 | 7 | 3 | 1 | 3 | 2 | 1.25 |
| `code` | `ts-code-order` | FACT | 180 | 7 | 0 | 5 | 2 | 0 | 2 | 1.02 |
| `read_gap` | `ts-rdg-cited` | TRACE | 627 | 0 | 7 | 7 | 0 | 0 | 0 | 0.68 |
| `expand` | `ts-exp-rows` | FORM | 121 | 6 | 0 | 4 | 2 | 0 | 1 | 0.81 |
| `triage` | `ts-tri-covered` | TRACE | 100 | 5 | 0 | 4 | 1 | 0 | 1 | 0.95 |
| `phase` | `ts-phs-order` | FACT | 469 | 5 | 0 | 5 | 0 | 0 | 0 | 0.44 |
| `regeneration` | `ts-rgn-passed` | FACT | 91 | 5 | 0 | 2 | 2 | 1 | 2 | 0.00 |
| `outcome` | `ts-spec-fresh` | FACT | 72 | 5 | 0 | 0 | 2 | 3 | 5 | 0.00 |
| `discovery` | `ts-dis-reading` | TRACE | 106 | 4 | 0 | 4 | 0 | 0 | 0 | 6.13 |
| `plan` | `ts-plan-links` | TRACE | 130 | 4 | 0 | 3 | 1 | 0 | 0 | 0.56 |
| `outcome` | `ts-traced` | TRACE | 72 | 4 | 0 | 1 | 1 | 2 | 2 | 0.00 |
| `outcome` | `ts-spec-sync` | VALUE | 46 | 0 | 4 | 2 | 0 | 2 | 1 | 0.00 |
| `outcome` | `ts-accepted` | VALUE | 46 | 0 | 4 | 2 | 0 | 2 | 3 | 0.00 |
| `code` | `ts-code-changed` | TRACE | 180 | 3 | 0 | 1 | 2 | 0 | 3 | 0.64 |
| `triage` | `ts-tri-route` | TRACE | 100 | 3 | 0 | 3 | 0 | 0 | 0 | 0.56 |
| `code` | `ts-code-touch` | META | 118 | 0 | 3 | 3 | 0 | 0 | 2 | 0.16 |
| `code` | `ts-code-passes` | META | 118 | 0 | 3 | 3 | 0 | 0 | 2 | 0.16 |
| `code` | `ts-code-nobase` | META | 118 | 0 | 3 | 3 | 0 | 0 | 2 | 0.16 |
| `code` | `ts-code-mixed` | META | 118 | 0 | 3 | 3 | 0 | 0 | 2 | 0.16 |
| `code` | `ts-code-base` | META | 118 | 0 | 3 | 3 | 0 | 0 | 2 | 0.16 |
| `discovery` | `ts-dis-links` | TRACE | 106 | 2 | 0 | 2 | 0 | 0 | 0 | 3.79 |
| `discovery_short` | `ts-dsh-form` | FORM | 4 | 2 | 0 | 2 | 0 | 0 | 0 | 0.42 |
| `expand` | `ts-exp-tests` | TRACE | 121 | 2 | 0 | 2 | 0 | 0 | 0 | 0.32 |
| `phase` | `ts-phs-changed` | TRACE | 469 | 2 | 0 | 2 | 0 | 0 | 1 | 0.32 |
| `discovery` | `ts-dis-adrform` | FORM | 106 | 2 | 0 | 0 | 0 | 2 | 2 | 0.00 |
| `discovery` | `ts-dis-behaviour` | VALUE | 86 | 0 | 1 | 1 | 0 | 0 | 0 | 2.48 |
| `expand` | `ts-exp-ruleread` | FACT | 121 | 1 | 0 | 1 | 0 | 0 | 0 | 0.22 |
| `triage` | `ts-tri-gaps` | VALUE | 72 | 0 | 1 | 1 | 0 | 0 | 0 | 0.16 |
| `triage` | `ts-tri-owner` | FORM | 100 | 1 | 0 | 1 | 0 | 0 | 0 | 0.08 |
| `discovery` | `ts-dis-gaps` | VALUE | 86 | 0 | 1 | 0 | 0 | 1 | 1 | 0.00 |

Not in the table: 84 criteria never fired in these runs.

### 2.3 Form-only fires of the checks

112 of the 223 check fires (50 %) changed nothing of what the artifact says; their split retry cost is 35.59 USD of the 78.79 USD that all check fires cost (45 %) (measured for the criteria below by the rule in the last column; the other check criteria are counted as content fires without a sample, so the share is a floor).

| Rank | Criterion | Class | Fires | Form-only | Cost of the form-only fires (USD) | Pauses after one | What the retry did (how it was read) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | `ts-dis-uncertain` | TRACE | 6 as check (8 with the judge's) | 4 | 9.36 | 0 | The line of an open question lacked one of the words `Answered:`, `Owner:`, `Assumed:`. Each retry was a whole discovery session (2.70 to 6.27 USD). Counted form-only when that was the only message. |
| 2 | `ts-rev-form` | TRACE | 14 | 14 | 7.05 | 0 | 12 times a finding named a line past the end of its file, twice a finding had no mark. The fault was a locator. The retry ran the reader again and the review itself changed: in the 14 whole-file diffs the findings were reworded, renumbered, dropped or re-marked (one review went from 5 findings to 1; one finding went from blocking to not blocking). |
| 3 | `ts-dis-form` | FORM | 7 | 2 | 4.03 | 0 | "`X` links `<spec>`, which `## Depends on` does not name": the check's message holds the exact line to add. Counted where that was the only kind of message. The other 5 (a listed spec that does not exist, an id not defined) are content. |
| 4 | `ts-plan-form` | FORM | 11 | 11 | 2.61 | 0 | "row is marked ✓ but the row's file changed after its marking commit". Every retry removed marks from the plan (all 11 read). |
| 5 | `ts-plan-size` | FACT | 7 | 7 | 2.41 | 0 | The declared complexity differed from the value the check had measured. Every retry flipped the word (and 3 added a weight note). |
| 6 | `ts-exp-opened` | FACT | 11 | 11 | 1.80 | 0 | "no session of the visit opened with the read tool: `<file>`". 6 retries wrote nothing; the others made unrelated plan edits. The plan was not at fault. |
| 7 | `ts-code-ruleread` | FACT | 10 | 10 | 1.30 | 3 | A rule file was not opened in the session. 7 retries wrote nothing, 3 added a line to the report. |
| 8 | `ts-phs-proof` | TRACE | 16 | 12 | 1.24 | 0 | "no test in the file carries `<id>`". The retry added the id as a comment or to a test name (9 to 154 changed characters). In 3 of the 16 the id was written into a comment of a file that is not a test (`turn_checks.py`, `packages.py`, `standin_cli.py`), and the check passed. |
| 9 | `ts-tri-form` | FORM | 13 | 7 | 1.24 | 0 | 7 times the note said `Out of scope (each to be named in the report):` and the check wanted the literal `Out of scope:`. The whole-file diff shows one changed line: the words in brackets removed. |
| 10 | `ts-code-order` | FACT | 7 | 7 | 1.02 | 2 | A source file was changed before the phase's test file. The order cannot be undone: each retry added a sentence to the report, or nothing. |
| 11 | `ts-phs-rows` | FORM | 13 | 7 | 0.93 | 3 | A row was not marked completed. 5 retries wrote only `✓ <date>` (12 to 58 characters), 2 wrote nothing. The other 6 did real work. |
| 12 | `ts-exp-rows` | FORM | 6 | 6 | 0.81 | 1 | Marks kept through a trip back (2), the table's header row read as a task row (1), and the `m2` misread of section 5.3 (3). |
| 13 | `ts-tri-covered` | TRACE | 5 | 3 | 0.61 | 1 | The `f8` misread of section 5.1 (2) and a declared `covered` value that differed from the rows (1). |
| 14 | `ts-exp-links` | TRACE | 8 | 5 | 0.52 | 1 | The `m2` misread of section 5.4 (2), a folder named under Docs to update (2), the header row (1). |
| 15 | `ts-phs-order` | FACT | 5 | 5 | 0.44 | 0 | As `ts-code-order`. |

Three patterns account for most of it:

- **A mark or a word in prose.** A completion mark, a prefix word, a literal label (`ts-plan-form`, `ts-phs-rows`, `ts-exp-rows`, `ts-tri-form`, `ts-dis-uncertain`, `ts-phs-proof`): 47 form-only fires.
- **A fact about how the session worked that no retry can change or that needs no change of the artifact** (`ts-exp-opened`, `ts-code-ruleread`, `ts-code-order`, `ts-phs-order`): 33 fires, 5 pauses.
- **A value the check had already computed** (`ts-plan-size`, the `Depends on` line of `ts-dis-form`, the `covered` value): 10 fires.

The place matters more than the criterion. A missing prefix word cost 0.2 USD at the plan gate and 2.7 to 6.3 USD at the discovery gate, because the discovery retry is a whole session and the judge then reads the whole result again.

### 2.4 What the judges' most frequent blocks were about

Read from the blocker records under `evidence/judgements/` (269 records in 57 threads; six sampled per criterion plus pattern counts over all).

| Criterion | Blocks / judgements | Cleared next | What the block said |
| --- | --- | --- | --- |
| `ts-phs-change` | 46 / 405 | 35 | A row's wording against the code or test. 10 of 46 fixes end "or amend the row", i.e. the judge could not say whether the code or the plan row was wrong. 10 of 46 say the judge had not read the files. |
| `ts-rdg-answers` | 39 / 627 | 35 | A claim of the reading that the judge found imprecise ("drop `765` from the use list"). 36 of 39 cleared in one retry of about 0.10 USD: the polish class of #396. |
| `ts-rev-blockers` | 39 / 94 | 22 | By design: a blocking finding of the reader sends the run back. Not a judgement of value. |
| `ts-code-related` | 18 / 118 | 7 | 11 of 18 say "I did not read the related specs": the block is about the judge's reading, not the code. |
| `ts-phs-scope` | 18 / 405 | 6 | A changed file that no row names. A set difference. 4 of the 19 operator answers with reason `judge_error` are this criterion. |
| `ts-code-tests` | 17 / 118 | 4 | 9 of 17 say the judge did not open the test files. |
| `ts-dis-general` | 15 / 86 | 14 | 4 of 6 sampled: "a scenario copies a figure from the task; use an illustrative one". Each such block cost a discovery retry (40.33 USD in all for this criterion, the most of any). |
| `ts-code-aligned` | 14 / 118 | 4 | 10 of 14 say the judge did not read the spec or the remaining sources. |

## 3. The judges

| Unit | Judgements | Criteria shown (median; range) | Of them the judge's own | N/A per judgement (median; mean) | Judgements that blocked | `gap` set |
| --- | --- | --- | --- | --- | --- | --- |
| `code` | 118 | 27; 1 to 29 | 5 | 11; 10.0 | 23 | 1 |
| `discovery` | 86 | 21; 17 to 30 | 4 | 2; 3.2 | 17 | 3 |
| `outcome` | 46 | 12; 0 to 12 | 2 | 2; 2.0 | 7 | 4 |
| `triage` | 72 | 9; 8 to 11 | 3 | 0; 0.5 | 1 | 1 |
| `plan` | 102 | 9; 1 to 9 | 1 | 1; 0.7 | 11 | 0 |
| `expand` | 80 | 9; 1 to 9 | 1 | 0; 0.0 | 7 | 0 |
| `phase` | 405 | 7; 0 to 7 | 2 | 0; 0.0 | 61 | 6 |
| `independent_review` | 94 | 5 | 1 | 0; 0 | 39 | 0 |
| `read_gap` | 627 | 2 | 2 | 0; 0 | 44 | 3 |

(measured from the `statuses` list of each judgement record; the range covers eight workflow versions)

- **Criteria shown against criteria owned.** The code judge answers 27 criteria to decide 5, and answers N/A on 11 of them in the median run (measured). The current code gate has 29: 16 META, 8 the check's facts, 5 the judge's.
- **A judge blocking on a META criterion.** In 3 code judgements the judge graded the five META blockers `ts-code-base`, `-touch`, `-passes`, `-nobase` and `-mixed` UNMET or UNVERIFIABLE and blocked the step on all five at once (threads `i206`, `i208`). Two of those ended in an operator `proceed` with reason `judge_error` (measured).
- **`unread`.** The run log's judgement record does not hold the mark. Its effect is countable: 44 `judge_reread` sessions in 1,632 judgements (2.7 %; phase 14, read_gap 13, code 11, outcome 4, expand 1, triage 1; 7.68 USD) (measured).
- **A block for the judge's own reading.** In 68 of 269 blocker records (25 %) the evidence says the judge did not read or open something, or grades from search lines, or the fix begins "Read", "Open" or "Confirm" (estimated: pattern match over the evidence and fix text). By criterion: `ts-code-related` 11, `ts-code-aligned` 10, `ts-phs-change` 10, `ts-code-tests` 9, `ts-code-change` 9, `ts-phs-scope` 8, `ts-rdg-answers` 6, `ts-spec-sync` 3, `ts-accepted` 2. The step retries although nothing in its artifact was named as wrong.
- **A block on a remark the judge called optional.** The fix text holds the word "optional" or "optionally" in 4 of 269 blocker records (`m4b` phase `p6` twice, `d1` plan, `i170b` code) (measured). Wider, 15 fixes offer the step a way out that is not a fix ("or amend row 4.1", "or accept them as by-products"): `ts-phs-change` 10, `ts-phs-scope` 3, and one each for `ts-dis-general`, `ts-plan-spec`, `ts-code-aligned` (measured by pattern, read one by one).
- **Blocks later contradicted.**
  - Operator answers with reason `judge_error`: 19 of 158 interventions (measured). 15 of them followed a judge's block or gap flag: phase 5 (`ts-phs-scope` 4, `ts-phs-change` 1), code 2 (the META blockers above), discovery 2 (`gap` with nothing unmet), outcome 3 (`ts-accepted` with `gap` twice, an unparsed answer once), independent review 1, triage 1 (`gap` with nothing unmet), reading 1. The other 4 followed a check: `ts-dis-adrform` twice, `ts-tri-covered`, and `ts-exp-rows` with `ts-exp-links`. 43 interventions carry no reason.
  - A judge block that cleared at the next judgement although the retry session made no `Edit` or `Write`: 14 fires (`ts-phs-change` 6 of 46, `ts-phs-scope` 3 of 18, one each for five other criteria) (estimated: shell edits are not seen).
  - Pauses after a judge block that were answered `proceed`: 24 (after `retry_budget` 7, `no_change` 7, `unresolved_gap` 8, `loop_budget` 2); 3 more pauses were a `gap` flag with no blocker, all answered `proceed` (measured).
- **Calibration.** `tempergraph audit plugins/temperspec-tgraph` reports `outcome-unverified-blocker` 22 times: every judge is uncalibrated, so no false-pass or false-block rate exists for any criterion (measured: the audit's output).

## 4. The escapes

Source: `batch-queue/HAND-CHANGES.md`, the 59 rows of kind `landing fix` (2026-12-01 to 2026-12-04). Every class below is inferred from the ledger's one-line "What" and "What the workflow lacked" cells; the landing comments on the issues were not read. Ids are the ledger's file lines (`L38` is line 38).

### 4.1 Counts

| Class | Rows | Note |
| --- | --- | --- |
| Not an escape: the run was stopped at its review and landed by hand (`m4b`, `f1b`) | 11 | The gates did block. |
| Outside any gate of the run (base moved; a run cannot open an issue) | 2 | L46, L118 |
| **Escaped every gate** | **46** | |
| of them: a program could have decided it (DET) | 11 | L50, L61, L73, L75, L78, L83, L97, L100, L101, L105, L117 |
| of them: only a judgement of value could (JUDGE-VALUE) | 35 | 14 of the 35 have a weaker deterministic second line |

By the gate that would have been the place: code 29, independent review 11, discovery 4, plan 1, outcome 1. The ledger never names the phase gate, so code and phase cannot be told apart.

### 4.2 Families

| Family | Rows | Covered by a gate today? |
| --- | --- | --- |
| A. A test bypasses the real path (a hand-built record, a direct call, a stand-in) | 12 | Partly, and escaped. `ts-code-proof`, `ts-phs-proof` and `ts-traced` decide only that the criterion id appears in a test that is not skipped. `ts-code-tests` asks that the test "asserts what the criterion states". Nothing asks how the test's input was built or where it enters. |
| B. An untried case: a failure path, an edge or hostile input, state written earlier, a related behaviour | 14 | Mostly not asked. The question is in the reader's prompt of the independent review, and the review's gate grades only the form and relay of the findings. `ts-code-related` nominally covers L39 and L114, which escaped. |
| C. Text that must agree with other text or code (a spec's file list, a cited id, a quoted string, declared metadata, a revision number, a document left incomplete) | 6 | Not asked. Near misses: `ts-spec-links` resolves ids in specs, not in code comments. |
| D. A test proves the wrong thing, cites the wrong criterion, or was removed | 4 | `ts-code-tests` is exactly this for 3, and they escaped. Removed tests are not asked. |
| E. A live check not run, or asserting nothing | 3 | Not asked. The judge "cannot run git or tests". |
| F. A restated or replacing record drops rules | 3 | Not asked. |
| G. A verification command that verifies nothing, fails at the base, or is not the full suite on the merged tree | 3 | Covered and escaped: the gate runs exactly the commands the plan lists. |
| Other (a default taken instead of the owner's answer) | 1 | L75 |

(46 rows. The 11 stopped-run rows and the 2 outside rows are not in this table.)

### 4.3 What each escaped defect was a mismatch with

The owner's addition of 2026-12-04 asks how many escapes a cross-check of code against stated requirements would have caught.

| The escaped defect was | Rows | Ids |
| --- | --- | --- |
| Code or a document that disagrees with a requirement that was written down (a spec behaviour, a task criterion, an owner's answer, a rule of the record it replaces, an id or string it cites) | 11 | L39, L45, L73, L75, L76, L83, L95, L97, L105, L114, L119 |
| A test that does not prove the requirement it cites (wrong entry point, hand-built input, wrong criterion, asserts nothing) | 16 | L44, L47, L49, L74, L77, L81, L91, L92, L94, L98, L99, L102, L104, L106, L115, L116 |
| A fact nobody established (a command or live check not run, or run where it proves nothing; tests removed) | 6 | L50, L61, L78, L100, L101, L117 |
| A defect that no requirement stated (a failure path, a hostile or unusual input, state from before the change, a limit the session could not learn, a document nobody listed) | 13 | L38, L48, L62, L70, L71, L72, L79, L80, L82, L93, L96, L103, L113 |

So 27 of the 46 escapes (59 %) were a mismatch between two artifacts that were both in the repository, which a cross-check of one against the other could have found; 6 (13 %) were facts for a program; 13 (28 %) were stated nowhere and need a reviewer who looks for what is missing (inferred).

Two of the 11 in the first row were behaviours of a spec the run did not edit (L39 `SEC-B8`, L114 `KIL-B9`).

### 4.4 Strict about form, blind to value

- The check criterion with the most form-only fires at the code and phase gates is the one nearest to family A and D: `ts-phs-proof` fired 16 times because an id was missing from a test file, 12 times fixed by typing the id, and passes a comment in a non-test file. The 16 escapes of the second row above all passed it.
- The gate with the most criteria (code, 29) is the gate most escapes passed (29 of 46). 16 of its 29 criteria are META, 1 of its 5 judge criteria is a trace, and its judge's blocks were about its own reading in 39 of the 59 blocker records of its four value criteria.
- The independent review's gate has 5 criteria and none grades the review: 11 escapes are things a reader could have found.

## 5. This week's misreads

| # | What happened | Where | Why it misread | Anti-pattern | Cost in the records | State |
| --- | --- | --- | --- | --- | --- | --- |
| 5.1 | The words "are covered by none" in a gap row's prose counted as the `Covered by` mark without ids (`f8`, 2026-12-03). | `specfmt.py:94` `COVERED_WORDS`, counted at `specfmt.py:565-566`; failure in `checks.py:910-911` `_covered()` | `re.compile(r"\bCovered by\b", re.I)` searched anywhere in the row. The same pattern also decides the row is "findable" (`specfmt.py:573`). | A mark inferred from free prose | 3 triage attempts, 1 pause (`check_repeat`) | Open, #379 |
| 5.2 | A pointer line was accepted only when the line ended with the path. The lines real runs had written (`d1`, `d2`) are sentences that go on after the link. | Now `checks.py:1076` `POINTER_LINE`, used in `_body_edit()` `checks.py:1130`; first version in run commit `67089170` | First version `^[^\s].*[\w./-]+\.(?:spec|adr)\.md\S*$`: the `$`. The run's tests used hand-written lines. | Exact position in a string; a check never tried on real artifacts | None in a run: the landing review caught it | Fixed by hand, `707400ef` |
| 5.3 | A `|` inside a code span in a plan cell split the row into 9 cells against a 7-column header, and the fragment `back` landed in the Completed column (`m2`, 2026-12-04). | `specfmt.py:813-819` `_cells()`; row built at `specfmt.py:854-859`; message from `checks.py:1657` | `re.split(r"(?<!\\)\|", …)` honours a backslash escape and not a code span; `dict(zip(header, cells, strict=False))` accepts a row with the wrong number of cells. | A naive table split; a malformed row accepted silently and then judged | With 5.4: 3 failed expand checks, retries 2 of 2 spent, 1 pause (`retry_budget`), operator `retry` with reason `judge_error` | Open, no issue found |
| 5.4 | Under "Docs to update" the plan said "None. The specs … were written in discovery (`docs/tasks/m2.handoff.md`, …)" and the path was read as a listed document with no docs row. | `specfmt.py:771-780` `listed_paths()`, called at `specfmt.py:868-869`; finding at `specfmt.py:890` | "The first code span of each line" that holds `/` or ends `.md` is a listed path. The section has no `None` state, though the triage sections have one. | A list item inferred from prose; no empty state | See 5.3 | Open, no issue found |
| 5.5 | A row whose result is "no difference from the base" (restore a file) fails unmarked ("not marked completed") and fails marked ("its file is not in the run's own change") (`i307a`, 2026-12-02). | `checks.py:2293-2295` (`ts-phs-rows`), `checks.py:2305-2308` (`ts-phs-changed`), `checks.py:2239-2242` (`ts-code-changed`) | Two checks with no state that satisfies both; presence in the diff stands in for "done". | Two criteria that cannot both hold; a proxy read as the fact | 3 phase attempts, 2 pauses; 5 fires of `ts-phs-changed` and `ts-code-changed` in the records | Open, #203 |
| 5.6 | The decision-record form check read every record a run touched, so an accepted record in the older form failed when a run added one pointer line; one run rewrote an accepted record. | Now `checks.py:1144-1185` `_decisions()` | "Created or changed means the full current form", with no regard for accepted status or the size of the edit. The check contradicted the rule that an accepted record's body is not edited. | A new rule applied to old artifacts | One accepted record rewritten and restored by hand; 2 `judge_error` answers (`d1`, `d2`) | Fixed in code by run `i325` and three landing fixes; a replaced record that gains a pointer line is still read whole |
| 5.7 | A verification command that exits 2 at collection (32 errors) at the head and at the base was called environmental; the gate paused with `proceed` on offer though no test had run (`i325`, 2026-12-04). | `checks.py:2076-2101` `_compared()`, lines 2091-2092; criterion `ts-code-base` | `elif base.exit_code == run.exit_code: … "environmental"`. Only not-started, timed-out and exit 0 are told apart. | Equal exit codes read as equal meaning; no "verified nothing" result | 1 pause, 1 landing fix (`9b0d0655`) | Open, #416 |
| 5.8 | The judge's `gap` flag paused the run with every criterion MET or N/A (3 of 8 gap pauses in 579 judgements per #412; in the whole history here 17 `unresolved_gap` pauses, 3 with no blocker). | Engine, `run/judging.py:319` `derive()`, lines 326 and 343-345 | The flag alone forces ESCALATE before the "nothing failing" branch. | A free flag, tied to no criterion, acts as a blocker | 8 pauses in #412's window; the 3 clean ones all answered `proceed` | Open, #412 |
| 5.9 | A phase judge graded `ts-phs-change` PARTIAL three times on phase `p6` with a different open point each time; two of the three fixes begin "Optionally" (`m4b`, 2026-12-04). | Criterion `ts-phs-change`; blocker records `evidence/judgements/phase.p6/1.{1,2,3}.json` | PARTIAL on a blocker is failing in `derive()`. A fix worded as optional has no route but a retry, and the target moved between attempts. | An optional remark as a block; a moving target | 3 judgements, retries 2 of 2 spent, 1 pause, operator `proceed` | Open; no issue of its own |

Further misreads found while counting, not in the list above:

- `ts-tri-form` demands the literal `Out of scope:`; `Out of scope (each to be named in the report):` failed 7 times in 7 threads (section 2.3, rank 9).
- `ts-exp-rows` and `ts-exp-links` read a table's header row as a task row named `Row` (`i134`).
- `ts-phs-proof` and `ts-code-proof` pass on an id in a comment of a file that is not a test (3 of 16 fires were cleared that way).

## 6. What the code judge and the independent review are given about alignment

- **The code judge** (`judges/code.md`, criteria `ts-code-aligned`, `ts-code-related`, `ts-code-change`, `ts-code-tests`, `ts-code-scope`) is given, in the check's evidence, the changed paths, the edited specs, the related specs, the changed source files with a reading budget of one file per 50 changed lines, and which test file carries each criterion. It reads the files itself.
  - Edited specs: every behaviour and its scenarios (`ts-code-aligned`).
  - Related specs: "the specs the run did not edit that an edited spec links by id, plus the specs the plan references", at most 40 (`checks.py:508` `_related`, rendered at `checks.py:660-663`). The selection follows links between specs. It does not follow the files the diff touched.
  - The brief also says to read "the specs that cover the changed files"; no program selects them and no list of them is given.
  - Requirements are handed over as file paths, not as a list of behaviours by id and statement.
- **No gate selects, by the files the change touched, the behaviours of specs the run did not edit.** A spec that owns a touched file and is linked by no edited spec and named by no plan is on no list. `ts-code-related` fired 18 times in 118 judgements, and 11 of the 18 blocks say the judge had not read the related specs.
- **The independent review's reader** is given the diff, the file list and the task's numbered acceptance criteria (`review.py:245` `write_inputs` writes `criteria.md` and nothing else of the task), and the repository to read. It is given no spec behaviour. The queued request `i307b` (#307, slice 2) adds the architectural behaviours the triage note lists, by id and statement, and nothing of the run's reasoning about them.
- **The review's judge** (`ts-rev-blockers`) relays: "Do not judge whether a blocking finding is right." The four check criteria read the findings' form, the reader's tool calls, the commit and the route. Nothing grades whether the reader checked each criterion or each behaviour.
- **`ts-traced`** (outcome check) decides that each added or changed criterion id is named by a test that is not skipped. **`ts-accepted`** (outcome judge) asks whether each task criterion is achieved by the commits; it blocked 4 times in 46 judgements.
- Against the escapes (section 4.3): 11 were code or text against a written requirement, 16 a test against the requirement it cites, 13 stated nowhere.

## 7. What exists already

| Thing | Where | What it gives | For the guidance |
| --- | --- | --- | --- |
| Audit rule catalog | `plugins/tempergraph/docs/specs/audit-rule-catalog.spec.md` (ARC-B8 to ARC-B14) | `oversized-step` (more than 8 blocker criteria; the only limit on a count, and it counts blockers only), `unverified-blocker`, `single-criterion-gate-judge-only` (`prefer_check`), `no-change-blocker-retries`; from history `loop-driver-criterion`, `low-first-pass`, `repeated-check-evidence`, `no-change-retried`; `check-program-missing`, `check-ran-nothing`; `outcome-unverified-blocker`, `outcome-escapes`. The catalog is engine data; a workflow can ignore a rule with a reason and cannot add one. | Build on. Gap: no rule on what a check is for, on a check's false-fail rate, on a judge shown criteria that are not its own, or on a check and a judge computing one fact twice. |
| Criteria lint | `workflow-authoring.spec.md` | `criterion-overlap` (60 % shared content words), `criterion-vague`, `-compound`, `-unobservable`, `-self-graded`, `-unanchored`, `-no-seed`, `criterion-without-method` | Build on. |
| The audit on temperspec today | `tempergraph audit plugins/temperspec-tgraph` | 96 findings: `criterion-overlap` 46, `outcome-unverified-blocker` 22, `readiness:needs-work` 5, `oversized-step` 3 (triage 10 blockers, discovery 19, code 17), `low-first-pass` 1 (phase), `repeated-check-evidence` 1 (expand) | The audit already says three gates are too large. |
| Judge contract | `judge-and-verdict.spec.md` (JDG), `session-contract.spec.md` SSN-B8 | Statuses MET, PARTIAL, UNMET, N/A, UNVERIFIABLE. MET without evidence becomes PARTIAL; N/A without a reason becomes UNMET. A failing blocker with `defect_in` an allowed target gives BACK. Severity `blocker` or `warning`; an unmet warning passes on as a note. `unread` gives one re-read. The check's evidence is "to be taken as given" (JDG-B11); a `mechanical` criterion is shown with the check's finding (JDG-B12). `gap` or a blocker UNVERIFIABLE gives ESCALATE. | Build on: "cannot tell" exists (UNVERIFIABLE), an advisory level exists (`warning`), a defect can be attributed (`defect_in`). Would change: PARTIAL on a blocker is a failure, so a remark has no place to go; UNVERIFIABLE on a blocker stops the run. |
| Independence guard | `independence-guard.spec.md` (GRD) | A judgement is discarded on an outside call, the same session or a changed workspace; an artifact out of reach is never MET. | Build on for cross-check judges: the source side verbatim, nothing of the step's reasoning. |
| Check contract | `check-contract-and-command-runs.spec.md` (CHK-B1 to CHK-B26) | Result PASS, MAYBE or FAIL; findings with `criterion`, `status` (`pass`, `maybe`, `fail`, `n_a` with a message), `place`, `fix`, `message`, `kind`; `facts`; `evidence` for the judge; `environmental`; `run(at_base=True)`. A check is "a model-free callable that writes no state". A FAIL on a `mechanical` criterion starts no judge. The same failure twice although files changed escalates as `check_repeat`. | Build on: MAYBE is the existing "not decided". Would change: repair in place contradicts "writes no state"; a finding has no severity of its own; nothing says what MAYBE means at the gate. |
| Check evals | `eval-suites.spec.md`; `plugins/temperspec-tgraph/evals/checks/*/must-pass`, `must-fail` | Hand-made fixtures per check | Build on. Gap: the fixtures are hand-written, which is how 5.2 passed its own tests. |
| Step preview | CHK-B17, CHK-B7, `commands-left-to-the-gate.spec.md`, decision record `a-step-previews-its-own-check-in-the-attempt` | `tempergraph self-check <ticket>` runs the gate's check on the workspace in the attempt, at most 3 times; writes nothing | Build on: this is the existing way to mend before the gate. It is declared on discovery and code only. |
| Authoring guide and skills | `docs/guides/authoring-workflows.guide.md`; `skills/author/SKILL.md` and `references/`; `skills/evals/SKILL.md` | "A deterministic check beats a judge, and a judge beats nothing"; a six-step search order for a verification; "one claim per criterion"; "a blocker, unless the person would say 'proceed, but fix it as you go'; then a warning" | Build on. Gap: nothing on tolerance, on who consumes a criterion, on how many criteria a judge grades, on writing a `fix`, on reshaping an artifact so a check can carry more. |
| Research | `docs/research/why-runs-fail-stall-repeat-or-overspend.rsrch.md` | F1.1 the largest repeat cost is a judge sending work back; F1.2 splitting an oversized step is the strongest lever; F1.6 a check and a judge that compute one figure differently fail every attempt; F6.2 a judge can cost as much as its step. Nearly all marked inferred, without numbers. | This file gives the numbers. |
| | `does-the-improvement-loop-find-what-a-reviewer-finds.rsrch.md` | Of six hand-found defects the loop found 2. Specs written as task accounts passed every gate because "no criterion of its judge graded it". | Same finding as section 4. |
| | `evaluating-llm-judges-public-practice.rsrch.md`, `eval-and-judge-gap-analysis.rsrch.md` | Public figures on judges that pass buggy code; "code graders are brittle to valid variations"; one isolated judge per dimension; an explicit unknown exit; E12 "deterministic checks are never evaluated… a false fail burns retries" | Build on. |
| Structure-change rules (draft) | `batch-queue/drafts/structure-change-rules.md` | 87 rules for what a loop proposal may change: `unit-prefers-a-check`, `move-up-needs-fixtures`, `move-one-computation`, `criterion-gate-within-size`, `criterion-merge-same-fact`, `criterion-removal-is-weakening`, `any-no-weakening` | Sits beside: that draft governs a change to a gate, this guidance says what a good gate is. Collision: demoting a blocker and merging criteria are "weakening" there; the guidance needs a stated route for them. |
| Polish or avoidable | #396 (open) | A judge block that one retry clears is the gate working. `ts-phs-change` 38 of 364, 27 cleared; `ts-rdg-answers` 34 of 559, 32 cleared. | Build on, and extend to checks: a form-only check fire that one retry clears is not "polish", because nothing of value changed. |
| Rate per version | #395 (open) | A cause's rate is over a denominator of one workflow version. | The measures of the guidance are per version. The counts in this file are pooled over eight versions. |
| Goals | #277 (open) | Quality, cost, run time, automation | The measures of the guidance map onto these four. |
| Home of author rules | none | The engine has no rule files for authors; the proposer's brief and criteria are constants in `engine/src/tempergraph/improve/proposals.py`. | Decided G2: the engine (`q1-gate-rules-and-audit`). |
| Decision records | `docs/adr/` | `the-engine-names-no-workflow` is accepted. The gate-shaping records (`independent-judge-engine-verdict`, `a-step-previews-its-own-check-in-the-attempt`, `judges-accepted-on-labelled-error-rates`, and others) are proposed or carry no status. | The rules must name no workflow. No accepted record is contradicted. |

## 8. What could not be measured

- **False passes of a judge.** No judgement is labelled and every judge is uncalibrated, so the escapes of section 4 are the only measure of what the gates miss, and they are tied to a gate by inference.
- **Judge accuracy against the number of criteria shown.** The records hold no labelled outcome per criterion; the 11 N/A answers per code judgement are a cost, not a measured loss of accuracy.
- **The `unread` mark per criterion.** Not in the run log's judgement record; counted through re-read sessions.
- **The reason for a person's answer** for 43 of 158 interventions (no reason given).
- **Form-only by a full diff of every artifact.** Read from `Edit` and `Write` calls for all fires of 15 criteria and from whole-file diffs for 3; shell edits are not seen; the other check criteria were not sampled.
- **A person's time per pause** and the cost of a hand fix in money. The ledger has waits; they were not summed.
- **Rates per workflow version** (#395). All counts are pooled over 0.1.0 to 0.8.0; 117 of 240 run segments are at 0.1.0. Several of the fires counted here are of criteria that later versions changed.
- **Which gate an escape passed.** Inferred from one-line ledger cells.
- **Issue numbers** for misreads 5.3 and 5.4: none found.

The scripts that produced the counts read the run folders only and are not part of this commit.
