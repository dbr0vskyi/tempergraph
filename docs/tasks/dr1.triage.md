# Triage: dr1

## Task

`batch-queue/tasks/dr1-a-discovery-session-writes-each-gap-once-it-is-read-and-a-mend-reads-only-what-its-findings-name.md` (issue #767): the discovery step reads everything before its first write, and a retry replays the whole procedure. The task bounds both and states the gate's limits in the prompt.

## Acceptance criteria

1. A discovery attempt after the first, or a session after a later gate sent the run back, reads the failing findings or the send-back reason, starts from the hand-off and documents already written and the places named, and mends them in place. It reads beyond them only what a named finding needs, and does not read again the gaps no finding names.
2. A first discovery session can write a gap's documents once that gap is read, without first reading every other gap. A gap that depends on another is read with it. A supplied finding is confirmed by reading the place it cites.
3. A discovery session can learn every limit and literal form the discovery gate's checks apply (sizes, counts, fixed words and forms of the hand-off and documents) without opening the checks' or parsers' source. A test compares each stated number with the value the check uses, so a change to either fails the test.
4. A discovery session can find a capability in the capability list, and the hand-off's form, without opening the whole list or another task's hand-off.
5. Every sentence the package's tests pin in `prompts/discovery.md` and `prompts/discovery_short.md` stays word for word; the pin tests pass unchanged. `discovery_short.md` changes only where the same rule applies to it.
6. Each added rule is a behaviour of the spec that owns discovery, with an acceptance criterion. It is proven by a prompt-content test that cites the criterion's id and fails when the rule's sentence is removed. Ids are numbered on with the spec's own prefix; each spec stays within 30,720 bytes and 400 lines.
7. The workflow's free check suite (`tempergraph evals run temperspec --kind check`) passes, and `tempergraph author verify plugins/temperspec-tgraph` passes on the branch.

## Intent

- Goal: a discovery run stops burning context on reading it does not need, so its first write comes early and a retry costs only the mend.
- In scope: the discovery prompt (and the short prompt where the same rule applies), new behaviours and criteria in the discovery spec, prompt-content tests, a test that ties each stated limit to the value the check uses, one changes-file note of at most 25 words.
- Out of scope: splitting the discovery gate (#134), routing to the short visit (#316), the step's effort or model (#523), child workers (#429); the engine; changing the discovery checks' values; a live trial run.
- Assumptions:
  - A1: the owner spec is `plugins/temperspec-tgraph/docs/specs/discovery.spec.md` (prefix DIS, 113 lines, ids up to DIS-B6 and DIS-AC9). If wrong: new ids land in another spec and the prompt tests cite other ids.
  - A2: "a session after a later gate sent the run back" is a return to discovery, which starts no reading session (PRL-B3). If wrong: the parallel-reading spec also changes.
  - A3: the three candidate changes named in the task's analysis are not a design to follow. If wrong: the spec shape differs.

## Existing documents

- `plugins/temperspec-tgraph/docs/specs/discovery.spec.md`: DIS-B1 to DIS-B6 are prompt-content rules and DIS-B5 reports sizes; the package facts `ts-dis-narrow` and `ts-dis-calls` state narrow reading and preview use. Nothing says a gap's documents are written as it is read, that a retry mends only its findings, that the gate's limits are stated in the prompt, or how the capability list and hand-off form are found.
- `plugins/temperspec-tgraph/docs/specs/discovery-short.spec.md`: package facts only, including `ts-dsh-limit` (at most 10 files); no behaviours.
- `.claude/rules/temperspec/task-notes.rule.md`: the hand-off form and the reading-step limits the prompt must state.
- `plugins/temperspec-tgraph/docs/specs/parallel-reading.spec.md`: PRL-B3 (a return to discovery starts no reading session), PRL-B11 and PRL-B12 (the writing session is given findings and confirms them).

## Architectural behaviours

- PNT-B1: meets. The added prompt text and tests name no repository's documents.
- EWB-B7: meets. Everything added lives in the package; the engine is not touched.

## Uncertainties

- U1 scope: which limits and literal forms count as "every" one the gate's checks apply, and where the prompt states them. Shapes which behaviours are written and which values the test compares. Route: code
- U2 existing behaviour: how a session finds one capability or the hand-off form without opening a whole file (an instruction to search by heading, an index, a template). Shapes the behaviours for criterion 4. Route: code
- U3 terms: what "depends on another" means for a gap, and how the session tells. Detail of the prompt wording. Route: plan
- U4 names: the next free id in the package's changes file at the run's base. Detail. Route: plan

## Gaps

- G1 spec gap: a first discovery session writes each gap's documents once that gap is read, and confirms a supplied finding by reading the place it cites. Owner: `discovery.spec.md`. Searched `docs/specs/` and the capability list for "once that gap", "each gap", "confirm", "finding": only PRL-B12 in `parallel-reading.spec.md`, which covers findings and not the writing order. Findable
- G2 spec gap: an attempt after the first mends in place only what the failing findings or the send-back reason name. Owner: `discovery.spec.md`. Searched for "mend", "retry", "send-back", "in place": only `ts-dis-mended` and PRL-B3, which state no reading limit. Findable
- G3 spec gap: the prompt states each limit and literal form the gate checks, and a test ties each number to the check's value. Owner: `discovery.spec.md`. Searched for "limit", "literal form", "budget": DIS-B5 reports sizes after the fact and states none in the prompt. Findable
- G4 spec gap: the prompt says how to find a capability in the capability list and the hand-off form without opening whole files. Owner: `discovery.spec.md`. Searched for "capability list", "hand-off form": only `ts-dis-narrow`, which names line ranges. Findable

## Owner decisions

None

## Route

- Deliver: code
- Route: discovery
