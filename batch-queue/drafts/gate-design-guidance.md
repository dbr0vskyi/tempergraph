# Gate design: deterministic checks, judges, and how they complete each other

Draft of 2026-12-04 for the owner's review. It is written to become rule files that an author of any workflow follows (a person, the `author` skill, the improvement loop's proposer) and that the audit can check. The evidence behind it is in `gate-design-evidence.md` beside this file ("evidence 2.3" means that file's section 2.3).

## How to read it

- A rule is one row: an id, the rule, why, and how to test it (by the audit with no model, by a fixture, or by a person's review).
- **Source** is `repository` with the spec, record or guide that already states it, or `proposed` when this draft adds it. `repository+` means the repository states part and this draft extends it.
- A number is **measured** (from this machine's 69 temperspec threads, 2026-11-25 to 2026-12-04, as the evidence file says how) or **estimated**.
- The rules name no workflow. Examples come from the temperspec workflow and are marked as examples.
- Words: a **gate** is a unit's check, its judge and the route taken on their result. A **fire** is one criterion failing once. A **consumer** is whatever uses the thing a criterion protects: a later step's parser, the gate's route, the merge, a reader. An **escape** is a defect that passed every gate and was fixed by hand later.
- Classes of criterion: **FORM** (layout, wording, a mark, a section, a size), **TRACE** (an id or link resolves, two places agree), **FACT** (a command's result, a git fact, what a session did), **VALUE** (the artifact achieves the step's goal), **META** (a statement about the workflow package itself, which no run can meet or miss).

## 1. What a gate is for, and what it costs

A gate exists to stop a defect at the step that made it, when stopping it there is cheaper than finding it later. It is judged by two numbers, and strictness is neither of them.

| | Measured here | What it costs |
| --- | --- | --- |
| **Noise**: a fire that changed nothing of value | 112 of 223 check fires (50 %) were form-only (evidence 2.3). 68 of 269 judge blocks (25 %) were about the judge's own reading, not the artifact (estimated, evidence 3). | One retry session: median 0.195 USD and 41 s over 336 retries (measured), from 0.10 USD at a small step to 3.27 USD at the largest. Then the judge grades again (median 0.03 to 0.25 USD by unit). 86 of 150 pauses followed a gate fire or a gap flag (measured), each waiting for a person or an operator. |
| **Escapes**: a defect every gate passed | 46 of 59 landing fixes in four days (evidence 4). 35 needed a judgement of value; 11 a program could have decided. | A hand fix at landing, outside any run, by a reviewer who had to find it first. |

Retries were 202 USD of 1,395 USD of session cost (14 %), judges 196 USD (14 %) (measured).

| Id | Rule | Why | Test | Source |
| --- | --- | --- | --- | --- |
| `gate-two-numbers` | A criterion is kept, demoted or removed on its fire rate, its form-only fire rate and the escapes attributed to it, per workflow version. Its strictness is not a reason to keep it. | The strictest criteria here fired most and stopped least: the gate with the most criteria is the gate most escapes passed (evidence 4.4). | The audit reports the three figures per criterion (section 6). | proposed; the per-version denominator is #395 |
| `gate-cost-follows-the-step` | A criterion's level is set knowing what a retry of its step costs. The dearer the retry, the fewer criteria may force it. | The same missing prefix word cost 0.2 USD at a small step and 2.7 to 6.3 USD at the largest (evidence 2.3). | The audit multiplies a criterion's fires by its unit's median retry cost and ranks. | proposed |
| `gate-retry-must-be-able-to-fix` | A criterion may send the step back only for something the step can change. | 33 fires were about how the session had worked (a file not opened, the order of two writes): the retry wrote nothing, or a sentence in a report (evidence 2.3). | Audit rule `repeated-check-evidence` (ARC-B9) catches the repeats; a new rule flags a blocker whose `fix` names no artifact of the step. | repository+ (ARC-B9, `no-change-blocker-retries`) |
| `gate-no-meta-in-a-run` | A statement about the workflow package (what a prompt says, how the gate's check behaves) is a test of the package. It is never a criterion of a run's gate. | 27 of 139 criteria are of this kind; a judge answered N/A to 11 of 27 per judgement and blocked a step on five of them at once (evidence 1.1, 3). | The audit flags a criterion whose text names the workflow's own prompt, gate, check or preview. | proposed |

## 2. Deterministic checks

**Goal.** A check asserts a fact that something downstream depends on and that a program can decide. It is cheap, it is the same every time, and it never has an opinion.

General background, named without sources: linters separate errors, warnings and auto-fixable findings; parsers of human-written formats are written to accept what they can understand and report what they cannot; a contract test is derived from what the consumer reads, not from what the producer happens to write.

### 2.1 Rules

| Id | Rule | Why | Test | Source |
| --- | --- | --- | --- | --- |
| `chk-names-its-consumer` | Every check criterion names its consumer and the harm when the fact is false ("the next step's parser reads this table: a missing column stops it"). A criterion with no consumer is removed. | It is the only question that separates a needed fact from a taste. A literal label demanded with no reader failed 7 runs (example below). | The criterion record carries `consumer` and `harm`; the audit flags a check criterion without them. A person's review reads them. | proposed |
| `chk-fact-not-proxy` | A check asserts the fact the consumer needs, not a sign that usually comes with it. Where only a sign can be computed, the criterion says so and is not a blocker. | "The criterion id appears in the file" stood for "a test proves the criterion": 16 fires fixed by typing an id, 3 passed with the id in a comment of a file that is not a test, and 16 escapes passed it (evidence 2.3, 4.3). | Each must-fail fixture breaks the fact; at least one must-pass fixture shows the sign missing with the fact true, and one must-fail fixture shows the sign present with the fact false. | proposed |
| `chk-read-fields-not-prose` | A check reads a structured field: a declared value, a table cell under a named header, a record. It never infers a mark, a list item or a state from words in free prose. | Four of this week's nine misreads are a pattern matched in prose (evidence 5.1, 5.3, 5.4 and the label of 2.3). Only 6 of 113 check criteria read a structured field; 38 match prose (evidence 1.1). | The audit lists, per check criterion, its declared source; `prose pattern` on a blocker is a finding. | proposed |
| `chk-parse-tolerantly` | A check normalises before it decides: whitespace, letter case, punctuation, equivalent spellings of a path, an escaped or stray separator, words in brackets after a label, a table's header and alignment rows. What it cannot parse it reports as not decided (`chk-not-decided`), never as the artifact's failure. | A `|` inside a code span moved a cell and failed a run three times; `Out of scope (…):` failed where `Out of scope:` passed (evidence 5.3, 2.3). | Fixtures: each must-pass artifact is also run with these variations applied by a mutation helper, and must still pass. | proposed; `eval-suites.spec.md` already requires both line-ending conventions |
| `chk-every-list-has-an-empty-state` | A section or field that may hold nothing has one declared way to say so, and the check reads it before it reads items. | A sentence beginning "None." was read for list items (evidence 5.4). | A must-pass fixture per list with the empty state. | proposed |
| `chk-jointly-satisfiable` | The criteria of one gate have at least one artifact that passes all of them, for every result a step may legitimately reach. | A row whose result is "no difference from the base" failed marked and failed unmarked (evidence 5.5). | One must-pass fixture per legitimate result, run through the whole check. | proposed |
| `chk-three-levels` | A finding has one of three levels. **Blocker**: the consumer breaks. **Repair**: the fix is mechanical; it is made in place and recorded (`chk-repair-before-retry`). **Advisory**: recorded, shown to the next step and the judge as a note, never retried. | Today a finding fails or passes; severity belongs to the criterion and has two values (CHK-B14, JDG). Half of the check fires needed no model session. | The check's findings carry `level`; the audit reports the split per criterion. | repository+ (criterion severity `blocker` or `warning`; the levels on a finding and `repair` are proposed) |
| `chk-repair-before-retry` | When the check can state the exact text of the fix, the fix is made by a program before the gate decides, and recorded. A model session is not started to type what a program printed. | "`X` links `<spec>`, which `## Depends on` does not name" carries the line to add and cost a retry of 2.6 to 4.1 USD; a declared value the check had computed cost 7 retries (evidence 2.3). | A fixture per repair: the broken artifact goes in, the repaired one comes out, the record names the change. A repair is idempotent. | proposed; needs the owner's answer (open question 1), because a check "writes no state" today (CON) |
| `chk-message-is-a-work-order` | A failing finding names the place (file and line or row), the fact expected, the fact found, and the fix. It never asks for something the step may not do or cannot do. | The finding is the retry's whole brief. "Changed before its test file" cannot be undone; the retries wrote nothing (evidence 2.3). | Findings carry `place` and `fix` (CHK-B14). The audit flags a blocker whose recorded fires have an empty `fix`, and (`gate-retry-must-be-able-to-fix`) one whose retries change nothing. | repository+ (CHK-B14) |
| `chk-proven-on-history` | Before a check criterion may block, it is run over real artifacts from recorded runs: it passes at least 10 artifacts that a person or a later gate accepted, and fails the recorded bad ones. Hand-written fixtures are not enough. | A pointer-line check passed its own hand-written fixtures and failed the lines two real runs had written (evidence 5.2). A form check failed every older accepted record (evidence 5.6). | A replay command runs the check over the artifacts of the last N threads and prints passes and fails; the count is in the change's evidence. With fewer than 10 real artifacts the criterion starts as advisory. | proposed; builds on must-pass and must-fail check suites (`eval-suites.spec.md`) and on the draft rule `move-up-needs-fixtures`. The figure 10 is proposed. |
| `chk-old-artifacts-keep-their-rules` | A rule added today binds what is written from today. An artifact accepted under an earlier form is read only for what a later consumer needs of it. | A run rewrote an accepted decision record to satisfy a newer form (evidence 5.6). | A must-pass fixture holds an artifact in each older accepted form with a small edit. | proposed |
| `chk-not-decided` | A check that could not start, could not parse, or ran a command that proved nothing answers "not decided". That is not a pass and it is not the step's failure: it goes to whoever can decide (the engine's environment route, the judge with the reason, or a person). Two equal exit codes are not two equal results. | A command that failed at collection, at the head and at the base, was read as "fails the same at the base" and offered `proceed` (evidence 5.7). | The check result `MAYBE` and the finding status `maybe` exist (CHK-B14). Fixtures: a command that cannot start; one that collects nothing; one that fails identically at head and base before running anything. | repository+ (CHK-B14 `MAYBE`, CHK-B18 to CHK-B22 `environmental`; what `MAYBE` means at the gate is not stated anywhere and is proposed) |
| `chk-previewable` | The step can run every blocking check of its own gate before it ends, and gets the same findings the gate would give. | A preview turns a retry session into a mend inside the attempt. It is declared on two of the temperspec gates. | The audit flags a unit whose gate has a blocking check and no preview declared. | repository+ (CHK-B17, decision record `a-step-previews-its-own-check-in-the-attempt`; "every gate" is proposed) |
| `chk-one-computation` | A fact is computed once. The judge is given the check's result and does not compute it again; two checks do not compute it two ways. | Research F1.6: a check and a judge that compute one figure differently fail every attempt. | The audit flags a judge criterion whose text matches a check criterion of the same gate (`criterion-overlap`). | repository (JDG-B11, JDG-B12; lint `criterion-overlap`; draft rule `move-one-computation`) |

### 2.2 Things to avoid, each with what happened

| Anti-pattern | The real case (temperspec, evidence 5 and 2.3) | Rule it breaks |
| --- | --- | --- |
| A mark inferred from free prose | "are covered by none" in a sentence was read as the `Covered by` mark with no ids: 3 attempts and a pause (#379). | `chk-read-fields-not-prose` |
| Exact position in a string | A pointer line passed only when the line ended with the path; real pointer lines are sentences. | `chk-parse-tolerantly`, `chk-proven-on-history` |
| A naive split of a table row | A `|` in a code span made 9 cells of 7, and the word `back` became a completion mark: retries spent, a pause. | `chk-parse-tolerantly`, `chk-not-decided` |
| A list read from sentences, with no empty state | "None. The specs … (`path`)" listed `path` as a document to update. | `chk-every-list-has-an-empty-state` |
| A literal label | `Out of scope (each to be named in the report):` failed 7 runs; the retry removed the bracket. | `chk-parse-tolerantly`, `chk-names-its-consumer` |
| Two criteria no artifact can satisfy together | A row with no difference from the base fails marked and fails unmarked (#203): 3 attempts, 2 pauses. | `chk-jointly-satisfiable` |
| A sign taken for the fact | The criterion id typed into a comment passes "a test proves this criterion". | `chk-fact-not-proxy` |
| A new form demanded of old artifacts | An accepted record in an older form failed after a one-line edit; a run rewrote it (#325). | `chk-old-artifacts-keep-their-rules` |
| Equal exit codes read as equal meaning | A command that never ran a test "fails the same at the base" (#416). | `chk-not-decided` |
| A retry for what a program had already computed | The declared complexity differed from the measured one: 7 retries to flip a word. | `chk-repair-before-retry` |
| A retry for what cannot be changed | "A source file changed before its test file": 12 fires, 2 pauses, nothing a retry could do. | `gate-retry-must-be-able-to-fix` |
| A locator fault that reopens the whole artifact | A finding's line number past the end of its file sent the reviewer back 14 times; each time the review itself came back different. | `chk-three-levels` (repair or advisory), `gate-cost-follows-the-step` |

## 3. Judges

**Goal.** A judge decides what a program cannot: whether the step achieved its goal, what the artifact means, whether the reasoning or design is sound. Its attention is the scarce thing in a gate; every rule here spends it on value.

General background, named without sources: rubrics for model graders work better with few, single-claim criteria, a described scale with examples, an explicit "cannot tell", and one grader per dimension.

| Id | Rule | Why | Test | Source |
| --- | --- | --- | --- | --- |
| `jdg-value-only` | Every criterion a judge grades is about value. A criterion a program could decide moves to a check, or its result is computed and handed to the judge as evidence. | 5 of the 26 judge criteria here are a trace or a form read; one of them (a set difference of changed files against plan rows) drew 4 of the 19 operator answers "judge error" (evidence 1.1, 2.4). | The audit's `single-criterion-gate-judge-only` (`prefer_check`) extended to every gate: a judge criterion that names a file, a mark, a count, a link or a list is a finding. | repository+ (ARC-B8 `prefer_check`; guide: "a deterministic check beats a judge"; draft rule `unit-prefers-a-check`) |
| `jdg-few-criteria` | A judge is shown at most 5 criteria, all its own. More than 5 means the step is doing more than one thing, or the judge is: split one of them. | The code judge is shown 27 to decide 5 (measured). The audit's only limit today is 8 blockers, and it counts the check's criteria in (evidence 7). No measurement here ties accuracy to count; 5 is a proposal (open question 4). | The audit counts criteria with `verified_by: judge` per gate: warning above 5, the existing `oversized-step` error above 8. | repository+ (ARC-B8 `oversized-step`, 8 blockers; the figure 5 and counting the judge's own criteria are proposed) |
| `jdg-not-shown-the-checks-criteria` | The judge is not asked to grade what the check decided. It receives the check's findings as evidence and grades only its own criteria. | Today the judge answers every criterion of the gate, quoting the check's finding for each. That is where the 11 N/A per code judgement come from (evidence 3). | The judgement's status list holds only judge-verified ids. | proposed; changes how JDG-B12 is used (a `mechanical` criterion "shown with the check's finding") |
| `jdg-selected-before-judging` | Criteria that do not apply on this route, lane or kind of change are removed by a program before the judge starts. A judge that answers N/A is a sign the selection is missing. | N/A answers cost reading and invite a wrong grade: a judge blocked a step on five criteria that could not apply (evidence 3). | Each judge criterion declares `applies_when` over recorded facts; the audit reports the N/A rate per criterion and flags one above 20 %. | proposed; JDG-B13 already turns an N/A without a reason into UNMET. The figure 20 % is proposed. |
| `jdg-given-computed-evidence` | The judge is handed what a program can compute: the diff's statistics, command results, resolved links, the list of requirements to check, where each test is, the check's findings. It does not derive them. | Every file a judge opens to find a fact is attention not spent on the judgement. 25 % of blocks were about what the judge had not read (evidence 3). | The evidence pack is a generated file with a declared shape; a fixture shows the judge's brief renders it. | repository+ (JDG-B11: check evidence "to be taken as given") |
| `jdg-cites-what-it-read` | Every grade cites the lines it rests on. | Already the contract: MET without evidence becomes PARTIAL. | JDG-B13. | repository (JDG-B13) |
| `jdg-cannot-tell-is-not-a-block` | "I could not tell" and "I did not read it" are answers about the judge. They never send the step back. They cause a re-read, a narrower question, or a note to a person, in that order. | 68 of 269 blocks (25 %) say the judge did not read or open something; the step retried with nothing named as wrong (estimated, evidence 3). | A blocker record whose evidence names no place in the step's artifact is not a block: the engine derives a re-read. Fixture: a judgement with "did not open" evidence on a blocker gives no RETRY. | repository+ (`unread` and one re-read exist, JDG-B15 to JDG-B25; today PARTIAL on a blocker without the mark is a failure, and UNVERIFIABLE on a blocker escalates) |
| `jdg-a-block-names-the-defect` | A block states where the defect is (file and line or row), what is wrong, and whose it is: this step's artifact, an earlier artifact, or the criterion itself. | The gate can only route what is located. 10 of 46 blocks of one criterion ended "or amend the row": the judge could not say whether the code or the plan was wrong, and the step retried (evidence 2.4). | The blocker record carries `place` and `defect_in` (JDG-B13). Proposed: a third value, "the criterion", which goes to a person and to the improvement loop and not to a retry. | repository+ (`place`, `fix`, `defect_in` exist; "the criterion" as an owner is proposed) |
| `jdg-optional-is-advisory` | A remark the judge would call optional, a suggestion, or a choice between two acceptable things is an advisory note. It never makes a grade fail. | A phase judge blocked three times in a row with a different open point each time; two of the three fixes begin "Optionally". Retries spent, a pause, an operator `proceed` (evidence 5.9). 15 fixes offered "or amend / or accept" (evidence 3). | The answer has a `remarks` list beside the criteria. A blocker whose `fix` is conditional or optional by wording is derived as met with a remark. Fixture: the recorded `m4b` judgements. | proposed; builds on severity `warning` (an unmet warning passes on as a note) |
| `jdg-same-target-on-a-retry` | On a retry the judge is given its own earlier block and grades whether that was answered. A new block on the same criterion needs a defect it could not have seen before. | The moving target of the same case: three attempts, three different points. | The retry's judge brief renders the earlier blocker; the audit counts attempts where the blocking criterion repeats and the place differs. | proposed |
| `jdg-intent-with-examples` | A criterion states the intent and gives examples of acceptable variation and of a real miss. It is robust, not narrow. | A narrow criterion makes the judge a second linter. One value criterion blocked 15 times, mostly because a scenario reused a figure from the task; each block cost a retry of the dearest step (evidence 2.4). | Criteria carry `scale` and `references` (the author skill's search order requires them); the criteria lint has `criterion-vague`, `-unanchored`, `-no-seed`. | repository (decision record `judged-criteria-carry-a-scale-and-authoring-guides-to-clarity`; criteria lint) |
| `jdg-a-flag-is-not-a-verdict` | A free flag in a judge's answer (a "gap", a confidence figure) never decides the route by itself. It must be tied to a criterion that is not met, or it is a note. | A `gap` flag paused runs with every criterion met: 3 of 8 gap pauses in one count, all answered `proceed` (#412, evidence 5.8). | Fixture: a judgement with all criteria met and the flag set gives PROCEED with a note. | proposed (request `m7-gap-flag-escalation` is queued); "never letting confidence decide" is already JDG-B13 |
| `jdg-relay-is-a-program` | A judge is never used to copy or count what another session wrote. | One judge's only criterion is "no finding marked blocking remains", with the instruction not to judge the findings: 94 judge sessions for a count (evidence 1.1). | The audit flags a judge whose brief says not to judge. | proposed |

## 3A. Cross-check judges, derived from the workflow's goal

The owner's addition (2026-12-04): a judge of code "should check alignment of code with specs (not only edited) and plan/task"; the place for such cross-checks should follow from the workflow's goal.

### The method

1. **Write the workflow's goal as a chain of artifacts in which each must satisfy the one before.** Example (temperspec): the task's acceptance criteria → the spec behaviours and their acceptance criteria → the plan's rows → the code and its tests → the whole system still meeting what it met before.
2. **For each link, name the two sides**: the source (what was required) and the claim (what says it is satisfied).
3. **For each link, split the question.** A program answers "is every requirement accounted for?" (coverage, by ids). A judge answers "does the claim really satisfy the requirement?" (meaning).
4. **Place a cross-check after the artifact that claims to satisfy, and before the next link builds on it.**

| Link (example) | Decided by a program: a traceability matrix by ids | Decided by a judge |
| --- | --- | --- |
| task criteria → spec behaviours | Every task criterion maps to at least one behaviour or is marked "no spec change". Every new behaviour maps to a criterion or a declared gap. | Does behaviour B say what criterion C asks, as a general rule? |
| spec behaviours → plan rows | Every changed behaviour is named by a row; every row names a requirement. | Does the row's change implement the behaviour without changing the design? |
| plan rows → code | Every row's file is in the change; every changed file is named by a row. | Does the code do what behaviour B says, in each of its scenarios? |
| behaviours → tests | Every acceptance criterion maps to a collected test that is not skipped and that enters through a public entry point. | Does the test fail if the behaviour's result were absent? Is its input built the way production builds it? |
| the system as before | The suite passes. Each touched component's owning specs are listed. Each of their behaviours has a test in the suite, or is listed as untested. | Only for a touched behaviour with no test: does the change make it false? |

A gap in the matrix is a fact, reported by the check. It is not something the judge has to notice.

### Rules

| Id | Rule | Why | Test | Source |
| --- | --- | --- | --- | --- |
| `x-chain-from-the-goal` | A workflow states its chain of artifacts, and each link has a cross-check or a written reason for having none. | 27 of 46 escapes (59 %) were a mismatch between two artifacts that were both in the repository (inferred, evidence 4.3). | The workflow's outcome declares the chain; the audit lists links with no criterion. | proposed |
| `x-source-verbatim` | The cross-check judge is given the source side verbatim: each requirement by id and statement. It is not given the step's summary of the requirements. | A summary is the step's claim. Today the code judge gets file paths and finds the behaviours itself; the reviewer gets the task criteria and no behaviour (evidence 6). | The evidence pack holds the requirement text extracted by a program from the source file, with its id and line. | repository+ (independence guard; request `i307b` does this for one kind of behaviour) |
| `x-nothing-of-the-reasoning` | The judge is given nothing of how the step reasoned about a requirement: not its "meets" word, not its explanation. | Independence: what a step said is a claim to verify. | The pack's builder reads source files only; a fixture shows a step's note is not in it. | repository (GRD; `i307b` criterion 1) |
| `x-requirements-selected-by-a-program` | The set of requirements to check is selected by a program: the requirements the run edited, plus those of the specs that own the components the change touches. Ownership comes from declared data: a component-to-spec map, the overview's index, or each spec's own "owns" and "does not own" rows. | Today the related set follows links between specs and the plan, not the files the diff touched; a spec that owns a touched file can be on no list (evidence 6). Two escapes were behaviours of specs the run did not edit. | The matrix lists, per changed file, its owning specs; a changed file with no owner is a finding of the check. | proposed |
| `x-bounded` | The selection has a stated bound (a number of specs or behaviours). What falls outside is left to the suite and is listed as not judged. | An unbounded cross-check is the oversized judge again. | The pack states selected and left-out counts. | proposed (open question 5) |
| `x-one-requirement-one-judgement` | A cross-check is one judgement per requirement, or per small group that shares code. The answers are joined by a program. | So attention is not diluted: the judge of 27 criteria and a whole diff blocked on its own unread files in 39 of 59 value blocks (evidence 4.4). | The judgement record holds one status per requirement id. **Mechanism: see the sub-agent research** (whether steps and judges can fan out through sub-agents or a map is being researched separately; this rule states the need only). | proposed |
| `x-block-names-three-things` | A cross-check block names the requirement id, the place in the code or test, and the mismatch in one sentence. | It is the work order of the retry and the record for the loop. | The blocker record's fields. | repository+ (`place`, `fix`) |
| `x-regression-is-the-suites-job-first` | Whether the system still meets what it met before is first a fact: the suite's result. The judge samples only where a touched behaviour has no test, and says which those were. | A judge cannot read the whole system; a suite can run it. 3 escapes were a verification that verified nothing (evidence 4.2, family G). | The check asserts the suite ran tests (a count above zero, the named tests among them), at the head and on the tree merged with the current base. | proposed |
| `x-test-proves-through-a-real-entry` | For the link from behaviour to test, the matrix records the test's entry point, and the judge is asked whether the test's input is what production writes. | 12 escapes were tests that bypass the real path and 4 were tests that prove the wrong thing: the largest family (evidence 4.2). | The matrix column `enters_through`; a test that calls a private helper directly is listed for the judge. | proposed |

### What it costs against what it saves

- A cross-check of one requirement is one small judge session. The small judges here cost a median of 0.10 to 0.14 USD (measured, evidence 2.1). A change that touches 20 behaviours costs about 2 to 3 USD of cross-checks (estimated).
- Against it: 27 escapes in four days that were a mismatch of this kind, each a hand fix found by a reviewer (inferred). And the present code judge: 0.25 USD per judgement, 118 judgements, 23 of them blocks, most of them about its own reading (measured).
- The saving is not only the escapes. A judge given one requirement and the code place cannot answer "I did not read the related specs".

## 4. How the two complete each other

**The order of a gate:**

1. **Normalise.** A program brings the artifact to its canonical form and makes mechanical repairs, recorded (`chk-repair-before-retry`).
2. **Check facts.** Blockers stop here, with a work order. A check failure starts no judge (CHK-B1, JDG-B1, in the repository).
3. **Build the evidence pack.** A program writes what the judge needs: the check's findings, the diff's facts, the selected requirements verbatim, where each claim is.
4. **Judge value.** Few criteria, each on what only a reader can decide.

| Id | Rule | Why | Test | Source |
| --- | --- | --- | --- | --- |
| `pair-ownership` | FORM, TRACE and FACT criteria belong to the check. VALUE criteria belong to the judge. | Each side does what it is reliable at. | The audit reports, per gate, criteria by class and owner; a FORM, TRACE or FACT criterion with `verified_by: judge` is a finding. | repository+ (JDG-B6 expects files, headings, git facts and test results in the check) |
| `pair-split-a-mixed-criterion` | A criterion that is both is split in two with two ids: the check decides the part that is a fact, and the judge is asked only the rest, with the check's answer as given. | "Each row has its change in the file the row names" is a trace (the file changed) plus a value (the change does what the row says). Judged whole, it blocked 46 times. | The criteria lint's `criterion-compound`. | repository+ (lint `criterion-compound`; "one claim per criterion" in the author skill) |
| `pair-check-first-and-cheap` | The check runs first and the judge is not started on an artifact the check failed. | Already so. | CHK-B1, JDG-B1. | repository |
| `pair-no-double-jeopardy` | One fact is graded once. What the check passed, the judge may not fail; if the judge thinks the check is wrong, that is a note for the workflow's owner. | Research F1.6. | `chk-one-computation`. | repository+ |
| `pair-the-judge-is-the-last-resort-for-form` | When a form matters and no program can decide it, the judge is asked about it as an advisory remark, never as a blocker. | Form is where judges are least consistent and retries least useful. | The audit flags a judge blocker of class FORM. | proposed |
| `pair-gate-size-is-the-steps-size` | When a gate needs more than the limits allow, the step is split, not the limits raised. | Research F1.2: splitting an oversized step is the strongest lever. | `oversized-step`. | repository (ARC-B8) |

## 5. Shaping artifacts so that checks can carry more

The owner allows changing intermediate artifacts and adding artifacts, so that more is decided by programs and the judge is left with less work that matters more.

### 5.1 Patterns, with the cost of each

| Pattern | What it is | What it buys | What it costs |
| --- | --- | --- | --- |
| **A structured sidecar beside a prose artifact** | The step writes, or the engine extracts once, a data file with the artifact's facts: rows, lists, states. Checks read the data; people read the prose. | No mark is read out of prose. Lists have an empty state. | Two files that can disagree: a check must assert they agree, or the prose table is generated from the data. A step must learn the shape (a schema it can preview against). |
| **Declared fields instead of marks in prose** | A state is a field with a fixed set of values, not a word or a tick in a sentence. | A legitimate state that the marks could not express gets a value (for example "no difference from the base"). | A migration of the artifact's form; older artifacts keep their form (`chk-old-artifacts-keep-their-rules`). |
| **A generated evidence file for the judge** | A program writes the pack: selected requirements verbatim, the matrix, the diff's facts, the check's findings. | The judge derives nothing and cannot skip its reading. | A builder to write and test; the pack's size has to be bounded. |
| **An id for every claim a later step cites** | Each requirement, row, gap, question and finding has an id that later artifacts name. | Trace becomes a join on ids, done by a program. | Ids must be stable across a rewrite; a check for dangling ids. |
| **A traceability matrix** | A generated table: requirement → behaviour → acceptance criterion → test (collected name, skipped or not, entry point) → plan row → changed file → owning spec. | Coverage gaps become facts. It is the selection for the cross-check judges of section 3A. | It needs the test runner's collection output and a component-to-spec map. |
| **Findings as data** | A reviewing step writes its findings as records (place, level, text), not as a numbered prose list. | The gate counts and routes with a program; a locator that does not resolve is repaired or flagged without running the reviewer again. | The reader's draft has a schema. |

Rules:

| Id | Rule | Why | Test | Source |
| --- | --- | --- | --- | --- |
| `art-one-source` | A fact lives in one place. Where prose and data both show it, one is generated from the other. | Two sources drift, and then a check fails on their difference. | A check regenerates and compares. | proposed |
| `art-shape-serves-a-consumer` | A field or an added artifact is justified by the criterion it lets a program decide, and by the judge criterion it removes or narrows. | Otherwise the artifact grows and the step's work with it. | The change names the criteria that move. | proposed; the draft's section 5 ("change an artifact's size or kind") governs the change itself |
| `art-the-step-can-preview-the-shape` | A step that must write data can validate it in the attempt. | A schema error must not cost a retry. | `chk-previewable`. | repository+ |

### 5.2 The three reshapes for temperspec that move the most judge criteria to checks

**1. The plan's rows as data.** Each row a record: id, kind, requirement ids, file, criterion ids it proves, state (`open`, `done`, `done: no difference from the base`, `kept`), the date and the commit of the state. The prose table is generated.

- Moves from the judge to the check: `ts-phs-scope` and `ts-code-scope` (a changed file that no row names is a set difference; 18 blocks, 4 "judge error" answers).
- Narrows: `ts-phs-change` and `ts-code-change` to "does the change do what the row says" (the "file changed" half is already `ts-phs-changed`); `ts-exp-design`.
- Removes misreads and form-only fires on the check side: `ts-plan-form`, `ts-exp-rows`, `ts-phs-rows`, `ts-code-rows`, `ts-exp-links`, `ts-plan-links` (29 form-only fires counted in the evidence; #203; the `m2` pipe and "None" misreads).
- Room it leaves the judge for: whether the row's change is complete (family B of the escapes: untried cases named by the row).

**2. The traceability matrix as a generated evidence file** (section 3A), built from the specs' ids, the plan's rows, the test runner's collection and a component-to-spec map.

- Moves to the check: the trace half of `ts-code-tests` ("a test carries the criterion" becomes "a collected, not skipped test maps to it"); `ts-tri-criteria` and `ts-dis-gaps` as coverage (every task criterion and every gap maps to something); `ts-rdg-cited` and `ts-rdc-cited` (the cited file and lines exist); the selection for `ts-code-related`.
- Replaces the sign with the fact in `ts-phs-proof`, `ts-code-proof`, `ts-traced`.
- Narrows: `ts-code-aligned`, `ts-code-related` and `ts-code-tests` to one requirement at a time with the code place given.
- Escapes it leaves room to catch: families A and D (16 rows: a test that does not prove what it cites), the 11 mismatches with a written requirement, and through the suite-ran-something fact, family G.

**3. Hand-over notes and review findings as data.** The triage note's gaps and open questions, the hand-off's changed documents, reading list and closed questions, and the reviewer's findings, each as records with declared fields (`covered_by: [ids]`, `closed_as: answered | owner | assumed`, `level: blocking | not blocking`, `place`).

- Moves from the judge to the check: `ts-rev-blockers` (a count of records at level blocking: 94 judge sessions).
- Removes misreads and form-only fires: `ts-tri-covered` (#379), `ts-dis-uncertain` (a missing prefix word at 2.7 to 6.3 USD a time), `ts-tri-form`'s label, `ts-rev-form` (a locator that does not resolve is flagged on that record, and the review is not run again), `ts-dis-reading`.
- Room it leaves the judge for: grading the review itself. Today nothing asks whether the reader checked each criterion and each selected behaviour; 11 escapes are things a reader could have found.

Not a reshape, and first in order (open question 3): take the 27 META criteria out of the run's gates. The code judge then sees 5 criteria and the check's findings, instead of 27.

## 6. Measures and upkeep

Per criterion, per workflow version (#395), from the run records:

| Measure | From | Meaning |
| --- | --- | --- |
| Fire rate | `check.failed`, `judgement.blockers` over the unit's evaluations | How often it stops a step |
| Form-only fire rate | The retry's change to the artifact: none, a mark or spelling, or content. Needs the gate record to hold what the retry changed (the newer records have `changed`). | The noise |
| Clear, repeat and pause rates | The next evaluation; `pause` records | Whether a retry can answer it |
| Cost of fires | Fires × the retry and re-judge sessions' cost | What the noise costs |
| "Judge error" answers | The intervention's operator reason | Blocks a person overruled |
| Not-applicable rate | N/A statuses over judgements | Missing selection |
| Blocks about the judge's own reading | The blocker's evidence names no place in the artifact | Attention spent wrongly |
| Escapes attributed | A landing fix or a later defect tied to the criterion that should have caught it (#402 and the hand-changes ledger are the source today) | What it misses |

| Id | Rule | Why | Test | Source |
| --- | --- | --- | --- | --- |
| `msr-demote-on-noise` | A blocker whose form-only fire rate is above one half over at least 10 fires of one version, with no escape attributed, is demoted to repair or advisory. | Half of the check fires here would have been demoted by this rule (evidence 2.3). | The audit computes it and names the criterion. | proposed; the figures are proposed. `loop-driver-criterion` (ARC-B9) is the nearest existing rule and has `min_n` 5. |
| `msr-remove-on-silence` | A criterion that neither fired nor was tied to an escape over 30 runs of one version is reviewed: it is a META criterion, a fact that cannot be false on this route, or dead. | 84 of 139 criteria never fired in 69 threads. | The audit lists them. | proposed |
| `msr-promote-on-escapes` | An escape that a stated requirement would have caught becomes a criterion on the gate nearest the artifact, a check when a program can decide it. | The loop's purpose (#277: quality). | `outcome-escapes` (ARC-B14) is the existing signal. | repository+ |
| `msr-polish-or-avoidable-for-checks-too` | A judge block that one retry clears by improving the artifact is the gate working (#396). A check fire that one retry clears by changing a mark is not: it is avoidable, and is filed. | #396 classes repeats; it does not yet separate a form-only clear from a content clear. | The repeat classifier reads what the retry changed. | repository+ (#396) |
| `msr-the-loop-proposes-it` | The improvement loop reads these measures and proposes the demotion, the repair, the move to a check, or the split, under the structure-change rules. A demotion backed by these figures is not a weakening. | So that gate upkeep is not a person's reading of logs. | The proposal carries the figures. | proposed; meets the draft's `any-no-weakening` and `criterion-removal-is-weakening`, which need a stated exception (open question 6) |

## 7. Open questions for the owner

**1. May a check repair an artifact in place instead of failing?**

- (a) No: a check writes no state, as now. Every mechanical fix costs a model session, or the step must preview and mend.
- (b) A separate normalising program runs before the check, as a declared part of the gate; it changes the artifact, commits, and writes a record of what it changed. The check stays pure.
- (c) The check returns a patch and the engine applies it.
- Trade-off: (b) and (c) save the retry (about 10 fires here where the check had the exact fix, up to 4 USD each at the dearest step) and add something that edits a step's work without a model: it must be idempotent, recorded, and limited to what a formatter does. (c) mixes deciding and changing.
- **Recommended: (b)**, limited to canonical form and to lines whose exact text the program can state; anything else stays a finding.

**2. Where do the rule files live?**

- (a) In the engine: data beside the audit catalog, a spec, and rendered into the author skill's references and the proposer's brief, so every workflow gets them. A package may add stricter rules and never looser ones.
- (b) In each package.
- (c) As a guide only, with no data.
- **Recommended: (a)**, in the same home the structure-change draft recommends, as a second rule set. Rules the audit can decide with no model become catalog rules; the rest are author guidance and proposal-judge criteria.

**3. The first three changes in temperspec, and their order.**

- First: take the 27 META criteria out of the run's gates (the package's tests already prove them), show a judge only its own criteria, and make "did not read" and optional remarks unable to block. No artifact changes. It removes the 11 N/A per code judgement, the five-blocker false block, and about a quarter of judge blocks.
- Second: tolerant parsing and declared empty states for the five open misreads (#379, the pipe in a cell, the "None" sentence, the literal label, #203's missing state), and demote to advisory the criteria no retry can fix (`ts-code-order`, `ts-phs-order`, `ts-exp-opened`, the rule-read criteria). It addresses the open misreads and the 33 fires that no retry could fix.
- Third: the traceability matrix and one cross-check per requirement at the code gate (reshape 2), with plan rows as data (reshape 1) as its base. This is the change aimed at the escapes.
- Alternative order: the matrix first, because escapes cost more than noise. Not recommended: the cross-check judges would inherit today's noisy gate and their value could not be measured.

**4. How many criteria may one judge have?**

- Options: 3, 5 or 8 (today's limit, on blockers of check and judge together).
- No measurement here ties a judge's accuracy to the count.
- **Recommended: 5 of its own, all about value, none answered N/A**; a warning from the audit above 5, the existing finding above 8. Revisit when judges are calibrated.

**5. How far beyond the edited specs should the code judge look by default?**

- (a) Edited specs only (near today's practice in effect).
- (b) Plus the specs that own the components the change touches, bounded by a count, the rest left to the suite and listed as not judged.
- (c) Every spec linked from any of those.
- **Recommended: (b)**, with a bound such as 5 specs or 40 behaviours, one judgement per behaviour. It needs a declared component-to-spec map, which does not exist as data yet.

**6. Is a demotion backed by measures a "weakening"?**

- The structure-change draft treats lowering or removing a criterion as weakening that needs labelled evidence.
- **Recommended:** state one exception there: a demotion that meets `msr-demote-on-noise` (the figures in the proposal, no escape attributed) is allowed on a person's review.

**7. What does "not decided" do at a gate?**

- `MAYBE` exists and today goes on to the judge. UNVERIFIABLE on a blocker stops the run.
- **Recommended:** a not-decided fact goes to the judge with its reason when the judge can read the answer, to the environment route when a command could not run, and to a person only when it guards the merge. A judge's "cannot tell" on its own reading is a re-read, never a retry of the step.

**8. Where do a judge's remarks go?**

- (a) Use severity `warning` per criterion, as now. (b) Add a `remarks` list to the judge's answer that never affects the verdict and is passed on as notes.
- **Recommended: (b)**: a remark is not a criterion, and today it can only be expressed by failing one.

## What this draft does not decide

- The mechanism by which one gate runs many small judgements (sub-agents, a map over requirements): researched separately; `x-one-requirement-one-judgement` states the need only.
- The figures 5, 10, 20 %, one half and 30 runs are proposals with no measurement behind the exact value.
- Whether a judge with fewer criteria is more accurate: not measurable until judgements are labelled.
