A cause analysis that cannot be read says why, is not paid for twice when the second session cannot differ, and a proposer without a cause drafts only for the cluster's cause, so that the 7 of 16 analyses refused `unparsed` become countable by reason and then fall (issues: #750; related #278, #468, #381)

Ready (2026-12-31), queued in stream A behind nl1, ENGINE (generic), `plugins/tempergraph`: every criterion is stated for any workflow and proven with an engine fixture that names none. Standard size, one run, target 25 USD; split at plan if the proposer's part (criteria 6 and 7) is too big.

Start note (operator, written by an agent; no decision of the owner is quoted). Evidence, engine 0.14.0, the last 16 analyses of the loop on one machine:

| Cluster cause kind | recorded | refused `unparsed` |
|---|---|---|
| `check_fail` | 4 of 4 | 0 |
| `review_repeat` | 2 of 2 | 0 |
| `judge_blocked` | 2 of 8 recorded | 5 unparsed, 1 `literal` |
| `defect:built_defect`, `retry_passed_unchanged:check_repeat` | 0 of 2 | 2 |

Refused `unparsed` ids: 9c2e1dc12ec3, b1f7fdd95426, 62d0b8757c5a, a8d0dd4fa840, 992c20239d3f, 9fbe17c4d6f1, 4035784d19d8; `literal` (cause kept): 1f17a36f56fb; recorded: 3ee1842fe617, eb1838c5456e, 39e9262bd8d7, abf1eb6c07e2, ed5035da0cfc, 1aa649bd9ea0, bf23016ffebe, 407af1298eb1. Each unparsed record: 2 sessions, 3.4 to 4.7 USD, cause, place, evidence and candidates empty, no reason. Recorded ones mostly under 2.9 USD and one session. Cluster size in runs does not separate the groups. The code reads one strict block (`improve/analysis.py` `read_reply`: exact key set, place and remedy class paired as CAN-B18), and the re-ask is a new full session with the same prompt and one added sentence, told nothing of what failed (`ask`); the record keeps only the class `unparsed`. Hypothesis, not established (about 40 percent): `judge_blocked` and defect clusters often name a cause outside the package (request or environment) and the session writes a place and remedy class pair that CAN-B18 reads as no analysis (for example place `request` with class `prompt`), twice. What would settle it: the raw answers of the refused sessions, which no verb shows. The plan must not assume the hypothesis; criterion 1 exists to settle it. Also seen: when the analysis is refused, the proposer still drafts, twice for an unrelated symptom from the session-review notes; every analysis record says `author` `person` although an agent started it.

Known to bear on it, read before the plan: issues #278, #468, #283, #381 (the judge's re-ask, the same kind of gap), #282, #689 (read to rule out as the same cause); `plugins/tempergraph/docs/specs/cause-analysis.spec.md` (CAN-B7, CAN-B14 to CAN-B18, CAN-B25, CAN-B27, CAN-B32); `proposer-brief.spec.md` (PBR-B2, PBR-B4); `session-review.spec.md` SRV-B20 and SRV-B29 (the re-ask and error classes it names) and JDG-B2 in `judge-and-verdict.spec.md` (the judge's re-ask, which is fed the end of the first answer); `improve/analysis.py` (`read_reply`, `ask`, `analyse`), `improve/proposer_brief.py` (`cause_offer`), `improve/judgement_files.py`, `cli/improve.py` (`analyse`); the analysis tests; the ADR `loop-sessions-read-a-scrubbed-reading-folder-with-confined-read-tools`; the ADR `the-loop-proposes-for-each-cause-it-finds-in-every-mode`.

## Acceptance criteria

1. An analysis refused `unparsed` carries, in its record and in `improve show`, a reason from a closed list that tells why the last reply could not be read (no fenced block, block not JSON, wrong or missing keys, place and remedy class not paired, a field of the wrong type, no reply text); the text of the reply is not in the record. The reason is the same for any workflow.
2. The reason is scrubbed and fit for a public issue: a word from the list and the name of the field, never an excerpt of the reply.
3. A person can see, with the verbs that exist or one read verb, how many analyses of a workflow were refused `unparsed` for each reason and for each cause kind of the cluster, beside how many of that kind were recorded; the backlog shows a cluster's newest analysis state and reason.
4. A first reply whose reason is one a second session of the same prompt would give again (the list names which) ends the verb without a second session, and the record states that no second session was started and why; a first reply the re-ask can mend (no block, cut off) still gets one re-ask, whose prompt names the reason of the first failure. The spend of a refused record counts the sessions started.
5. The existing behaviours stay: one re-ask at most (CAN-B16), the fixed order of refusals (CAN-B14), `no_cause_found` is no refusal (CAN-B15), `spend` holds the re-ask (CAN-B25).
6. When the newest analysis is `refused`, the proposer's prompt says no cause is recorded (PBR-B4, unchanged) and a spec states what the proposer drafts then: a change for the cluster's own cause code or none, never for another symptom; a test with a fixture cluster and a review note of another unit proves it.
7. The record's `author` is `agent` when the verb is started by an agent, as `improve propose --patch` reads the caller, and `person` otherwise; the rest of the record is unchanged.
8. Every changed behaviour has a spec behaviour with an acceptance criterion a test can decide; ids are numbered on with each spec's own prefix; each spec stays within 30,720 bytes and 400 lines; no test depends on a model.

Version and notes: one note in the engine's changelog file of the unreleased version (`src/tempergraph/data/changelog/`, next free id read at the run's base), written for a user: a cause analysis that cannot be read now says why; its `line` within 25 words and 200 characters.

Verify: the repository's declared commands for the engine (`cd plugins/tempergraph/engine && python -m pytest` on the analysis, proposer-brief, docs, spec-form and spec-budget tests, with each file the run adds), `ruff check src tests` and `mypy` there; the full suite runs in CI after the landing.

## Out of scope

Changing which reply shape the engine reads as an analysis (CAN-B18, CAN-B29, CAN-B32), the prompt text of the analysis, relaxing the citation checks, the cap `analysis.cap_usd`, a repeat of the analyses already refused (the operator's, after the landing), the judge's re-ask of #381, and the same-root-cause reading of #689. If criteria 1 and 3 show that the cause is the shape the engine accepts, the change of that shape is a next request and not this one.

Must not run beside: nl1 (it changes the cause-analysis tests).

Likely files (under `plugins/tempergraph/engine/` unless noted): `src/tempergraph/improve/analysis.py`, `src/tempergraph/improve/proposer_brief.py`, `src/tempergraph/cli/improve.py`, the analysis and proposer-brief tests, `../docs/specs/cause-analysis.spec.md`, `../docs/specs/proposer-brief.spec.md`, one changelog note.
