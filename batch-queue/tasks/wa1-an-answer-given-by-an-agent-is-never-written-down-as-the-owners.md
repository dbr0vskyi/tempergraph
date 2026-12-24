An answer that an agent or a deadline gave to a question for the owner is never written down as the owner's: the step is told who answered and with which words, the documents say so, and a question the owner has not decided stays an open question of the owner (found on the operator's machine on 2026-12-24; issues: none filed)

Ready (2026-12-24), medium, one run, target 25 USD. PACKAGE, `plugins/temperspec-tgraph`. If the engine does not hand a step who gave each answer (search `ask-unit.spec.md` and the provenance of a decision), the smallest engine change that does is part of this task, spec first, generic, and says so in the report.

Start note (operator, 2026-12-24). A run asks the owner its questions in one pause. When an agent operates the run, the agent answers. The workflow then gives the answers to its writing step as "the owner's answers", tells it to close each question on the option named and to leave no open question for it, and fails a hand-off that says anything else (OWQ-B12). So the writing step wrote into a decision record that the owner had chosen two things the owner had not decided, although the operator's text, which the step had in its prompt, said that both were placeholders and must stay open. That is a false statement about a person in a document others rely on. Spec first. If a criterion conflicts with an accepted decision record, the run stops and asks, naming the record.

Known to bear on it, read before the plan: `plugins/temperspec-tgraph/docs/specs/owner-questions.spec.md` (OWQ-B1 to B13), `conversation.spec.md` (what the deadline and the unattended value do), `discovery` and hand-off specs, `prompts/discovery.md`, `prompts/discovery_short.md`, `judges/discovery*.md`, the plan and expand prompts where they read owner decisions, the rule files for decision records (who a decision is attributed to), the checks for OWQ-B12 and B13 in `workflow/temperspec/checks.py`, and in the engine `ask-unit.spec.md`, `caller-provenance.spec.md` (a decision's `decided_by`), `feedback` given with an answer (`reruns-and-feedback.spec.md`).

## Measured (the operator's machine, 2026-12-24)

- 64 answers were given at the owner's pause over all stored runs. All 64 were given by an agent; none by a person. Every one reached the writing step under the heading of the owner's answers.
- In the run that showed it, the agent's text said which answer followed from the owner's decision and which two were placeholders that the owner must still choose. The documents say "the owner also chose" both.

- The triage note may merge rows to stay within the reading step's limit. No rule says what a merged row keeps: an owner's question merged into a row that a reading can answer could never be put to the owner.

## Acceptance criteria

1. The step is told who answered. For each question the writing step gets the answer, who gave it (a person; an agent; a deadline's default) and the words given with it, apart from the answers of the others. An answer relayed for a person with the evidence the engine asks for counts as the person's, as the engine's provenance already decides; nothing here invents a second rule.
2. The words match the source. A hand-off, a spec, a decision record, a plan or a report says "the owner decided", "chose" or "answered" only for an answer whose source is a person or for a sentence of the owner quoted in the task. An agent's answer is written as the operator's working choice, with its reason, and a deadline's default as a default taken.
3. An open choice stays open. For a question answered by an agent or a deadline the hand-off keeps the question under the open questions with its options, what each gives up and which one the documents are written with; a decision record states it as not yet decided by the owner. Where the operator's words say that both options must stand, the documents hold both, so far as the task asks for them, and the discovery check does not fail them for it.
4. The checks hold it. OWQ-B12 fails a hand-off that contradicts a PERSON's answer, as today; for an agent's or a default answer the check fails a hand-off that attributes it to the owner, naming the line and the question. The check reads the documents the step changed and not only the hand-off, for the closed list of phrasings the spec gives; what a program cannot decide goes to the judge, whose brief says it in one sentence.
5. Later gates keep it. The outcome gate and the review read the same source of each answer, so that a document corrected later cannot bring the false attribution back unseen.
   A row that holds a question for the owner is never merged into a row a reading answers; the rule file, the prompt and the check of the triage note say so.
6. Nothing changes for a run a person answers: the same prompt text for the answers but for the source, the same checks, the same results.
7. Tests, each failing at the base: answers by a person, an agent, a deadline and a mix; a hand-off and a decision record that attribute an agent's answer to the owner (fail, named); the same with the right words (pass); a quoted sentence of the owner in the task (passes); a person's answer contradicted (fails as today); the operator's words present in the step's prompt beside the answer they belong to. No test starts a live model session or pins a fixed change note id.
8. Every changed behaviour has a spec behaviour with an acceptance criterion a test can decide; each spec stays within 30,720 bytes and 400 lines.

The fails-on-the-base proof is made at the landing review; no criterion asks a step to run a test at the base.

Version and notes: one note in `plugins/temperspec-tgraph/changes/0.10.0.json` (and one in the engine's `0.13.0.json` only if the engine changes), next free id at the run's base, for a user: documents a run writes now say who made a choice and keep a question open until its owner has decided it. The package's generated files are renewed by the declared regeneration if they change.

Verify: the repository's declared commands for the folders the change touches (`tempergraph.commands.json`), and `python .github/check-versions.py --base origin/main --head HEAD`.

## Out of scope

Correcting documents already written (done apart from this run); who may answer the pause; asking more or fewer questions; the conversation values.

Must not run beside: a run that edits the package's `checks.py` or `prompts/discovery.md`.
