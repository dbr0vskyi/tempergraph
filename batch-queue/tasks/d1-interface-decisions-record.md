A decision record says that a decision given through an interface made for people is a person's, whoever started the interface (issue: #363)

Ready. Owner read the draft on 2026-12-02: the draft stands. Engine documents only (`plugins/tempergraph/docs`); no source file changes; the engine names no workflow. #355 (the served attention page) waits on this record; #356 and #357 use the same rule.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner.

One point the owner has not ruled on: the decision rule (`plugins/temperspec-tgraph/rules/decision.rule.md`) knows only whole replacement of a record, and the draft replaces the host-turn-evidence record for the interface case only. If the rule or its check reads that partial replacement as un-accepting the whole older record, stop and ask the owner, offering two options. Recommended by the orchestrator: the new record restates the host-turn rule in full with the interface case added and replaces the old record whole (no rule change). The other: a rule change that allows partial replacement. Do not choose between them without the owner.

Owner decision of 2026-12-02, verbatim: "For adr - we need to have new, which will clarify cases such as interfaces created for humans only, despite interface startup could be initiated by agent, human is using interface and providing decision, which propagates back to run and agent who orchestrate it". Earlier the same day, on #355: "html is for person, so in case decisions made from html it's human".

## Read on the trunk (2026-12-02, `origin/dbr0vskyi/trunk`)

- `plugins/temperspec-tgraph/rules/decision.rule.md`: the ten-section form (Context, Current state, Forces, Options considered, Decision, Decision rationale, Consequences, Risks, Assumptions, Revisit when), no status table. "A record counts as accepted when the run's base branch holds it and no other record there says in its `Context` that it replaces it. A record's own status text is not read". So the record is accepted when this run's merge puts it on the base branch: the merge is the owner's acceptance, and the index row carries the status word. The rule knows only a whole replacement; the draft's `Context` says it replaces one part of the earlier record for one case and that the rest stands.
- `plugins/tempergraph/docs/adr/a-relayed-decision-counts-as-a-persons-only-with-host-turn-evidence.adr.md` (status text `proposed`, on the base branch, so accepted by the rule): a decision that comes through an agent is a person's only with a person turn of the host; "With no turn, it is the agent's own (`claimed`)"; it set aside "Trust `--relayed` as given" because "An agent's own answer passes as the person's under a new flag".
- `caller-provenance.spec.md` (21,213 bytes): PRV-B14 gives `person` and `direct` for a person and PRV-B4 for an agent; PRV-B16 lists the relay values `direct`, `turn_named`, `turn_only`, `claimed`, `none`. Read by the caller alone, an answer from a page an agent started falls under PRV-B4 as the agent's own: these two behaviours are where a spec would say the opposite of the record. PRV-B5 and PRV-B13 (a caller with a host marker is never `person`) are about the caller's kind and are not touched; PRV-B19 refuses a mutating call from an engine session; PRV-B21 (widening) is not decided by the record.
- `overview.spec.md` OVR-B8: "accept a decision on it only from a person". A page answer is a person's under the record, so OVR-B8 says the same thing and its wording does not have to change. The file is at its size budget (30,710 of 30,720 bytes): this request does not edit it.
- `gate-and-human.spec.md` (26,437 bytes), Purpose: "a relayed decision counts as a person's only with a person turn in the host". It stands for decisions an agent relays; the run decides whether it also cites the new record.
- `supervision-metrics.spec.md` (SUP-B9, SUP-B12): touches by `decided_by`, relay quality by `relay` value. The words "human-in-the-loop rate" and "assisted-orchestration rate" are in no spec; the record speaks of touches by decider, a run's level and the person's wait.
- Index: `plugins/tempergraph/docs/adr/README.md` (one row per record: link, decision, status).
- Tests that read records or these specs (engine, `plugins/tempergraph/engine/tests/`): `test_contract_tables.py` (suffix and slug of every file in `docs/adr`, at most 80 characters: the name below has 73), `test_decision_revisit.py` (the `Revisit when` forms), `test_spec_form.py`, `test_spec_budget.py`, `test_docs.py`, `test_provenance.py`.

## Acceptance criteria

1. The record `plugins/tempergraph/docs/adr/a-decision-given-through-an-interface-made-for-people-is-a-persons.adr.md` exists in the form the decision rule asks for, with the status the rules allow, and states the owner's decision as drafted below: a decision through an interface for people only is the person's whoever started the interface; who decided and who started the interface are recorded apart; the decision reaches the run as `resume` does and the orchestrating session can read it; the conditions that make an interface "for people only"; and what the record does not guarantee. The owner's wording in the draft is kept; a change to its sense is a question for the owner.
2. The record `a-relayed-decision-counts-as-a-persons-only-with-host-turn-evidence` carries one pointer line to the new record directly under its title, and every other byte of it is as on the base branch. No other decision record changes.
3. No spec contradicts the new record: OVR-B8 and the provenance behaviours that say who decided and through what (PRV-B4, PRV-B14, PRV-B16) say the same thing as the record, and whatever of it no code does yet is marked as not built with #355, so no acceptance criterion of a spec claims a test that does not exist.
4. The index `plugins/tempergraph/docs/adr/README.md` lists the record with its decision and status.
5. The tests that read decision records and specs pass with their assertions unchanged, and the engine suite, `ruff check src tests` and `mypy` pass.

Generated files: stamps, `authoring.json`, the diagram and the outcome revision are renewed by the regeneration step or by the operator at merge; version numbers and change-note ids are assigned at merge. No criterion depends on a step running the verification verb, a generator script or a command outside `tempergraph.commands.json`.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_contract_tables.py tests/test_decision_revisit.py tests/test_spec_form.py tests/test_spec_budget.py tests/test_docs.py tests/test_provenance.py` (the full suite runs at the code gate), `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`; and for criterion 2, from the repository root, `git diff --numstat <base> -- plugins/tempergraph/docs/adr/a-relayed-decision-counts-as-a-persons-only-with-host-turn-evidence.adr.md` shows lines added and none removed, all directly under the title.

## Proposed design (not binding)

Checked: the records and specs under "Read on the trunk"; records `classify-callers-by-the-strongest-signal`, `observers-read-files-not-sockets`, `attention-batched-waking-of-the-orchestrating-session`, `pauses-stay-with-the-person-failures-follow-node-policy`; `security.spec.md` (SEC-B8, SEC-B9); issues #355, #356, #357, #251, #38. Discovery may choose otherwise and says why.

- The record is the draft below, as a new file. The pointer line in the earlier record follows the precedent of `the-engine-names-no-workflow.adr.md` (one line under the title, the table and body untouched).
- A relay value that names the interface (for the attention page #355 proposes `page`) with `decided_by: person`: the owner decided "it's human", and a relay value does not lower that; it keeps page answers apart from typed ones and from host-turn relays in the supervision figures. The record states the value's existence, the spec of #355 its word.
- Spec, smallest change that keeps record and spec in step: `caller-provenance.spec.md` gains the interface case in PRV-B14 (decider) and PRV-B16 (relay values), each a clause, and its "Not built yet" line names #355; PRV-B4 and PRV-AC1 stay. The behaviours of the page itself (the command, the secret, the submit) are #355's spec, not this request.
- `overview.spec.md` is not edited: OVR-B8 already says "only from a person". Its scenario ("an agent with no relayed person answers THEN the pause stays open") reads differently from PRV-B22 ("record, never refuse"); that difference is older than this request and is left as found, to be named in the hand-off.
- Not in this request: the record that lets the engine serve the page (loopback only, an explicit command; `observers-read-files-not-sockets`), which stays with #355; any source file; widening through an interface (PRV-B21 stands).
- An accepted record is never rewritten: pointer or superseding record only, or ask the owner.

## Out of scope

- The served page, its command, secret and submit (#355); remote use (#356); the question store (#357).
- Any change to `decision.rule.md`, to OVR-B8 or to the size budget of a spec.
- Bringing the earlier record or any other record to the ten-section form (#233: accepted records are not edited).

Likely files: `plugins/tempergraph/docs/adr/a-decision-given-through-an-interface-made-for-people-is-a-persons.adr.md` (new), `plugins/tempergraph/docs/adr/a-relayed-decision-counts-as-a-persons-only-with-host-turn-evidence.adr.md` (one line), `plugins/tempergraph/docs/adr/README.md` (one row), `plugins/tempergraph/docs/specs/caller-provenance.spec.md`, perhaps `gate-and-human.spec.md` (a citation), the version files and one change note. No file under `engine/src/`.

Must not run beside: `i255b` (`caller-provenance.spec.md`); any request that adds an engine decision record or edits `docs/adr/README.md` while it runs; a request that edits `gate-and-human.spec.md` if this run cites the record there. It does not edit `overview.spec.md`, so it may go before `s1-overview-index.md` and beside it; if discovery finds that OVR-B8's wording must change after all, the run stops and this request goes after `s1-overview-index.md` (the file has 10 bytes free). May run beside `i134`, `i134j`, `i307b` (package only), `o3-detach`, `o1b`, `o2`, `o4`, `o2b`, `o1c`, `a1`, `a2`, `a3`, `a3b`, `s1-overview-index`, `i303` and `r3-suite-reuse` (no shared file). Expected lane: standard. The sizes fit the quick lane (5 criteria, no code file, fewer than 60 spec lines in at most 2 spec files, at most 3 behaviour ids), but a quick run takes no added or changed decision record (`r2-quick-limits.md` criterion 4: decision records changed stay at 0), and this request is one.

Order: after `i134` ∥ `o3-detach` and before `o1b-stop-document-2`; a free second slot may take it earlier beside `i134` or `o3-detach`. It does not need `s1-overview-index` first. Rule 14 holds for its landing. #355 is drafted as a request only after this has merged.

## Draft of the record (owner's wording to be kept)

File: `plugins/tempergraph/docs/adr/a-decision-given-through-an-interface-made-for-people-is-a-persons.adr.md` (10,237 bytes; the rule's lead is at 10,240). Index row: status `proposed` until the merge; the rule counts it as accepted from then. Pointer line for the earlier record, proposed: "For a decision given through an interface the engine provides for people only, this record is replaced by [`a-decision-given-through-an-interface-made-for-people-is-a-persons`](a-decision-given-through-an-interface-made-for-people-is-a-persons.adr.md); for a decision an agent relays it stands as accepted."

Everything from the next line to the end of this file is the record.

# A decision given through an interface made for people is a person's

## Context

A decision reaches a run through several channels: a person types the call at a terminal, an agent carries a person's words with `--relayed`, or an agent answers on its own. The record [`a-relayed-decision-counts-as-a-persons-only-with-host-turn-evidence`](a-relayed-decision-counts-as-a-persons-only-with-host-turn-evidence.adr.md) ties "a person decided" to a person turn in the host's journal whenever the call comes from an agent. When it was written every deciding call was a command: no interface existed that a person reads and answers in.

The attention page with a submit is such an interface ([issue 355](https://github.com/dbr0vskyi/tempergraph/issues/355)). A person answers on it, and the process that serves it may have been started by an agent session. Read by the caller alone, such an answer would be the agent's own. The owner decided on 2026-12-02, on issue 355: "html is for person, so in case decisions made from html it's human", and the same day that a record must say so for interfaces created for people only, whoever started them.

This record replaces one part of the record named above, for this one case: a decision given through an interface for people only needs no person turn of the host to count as a person's. For every decision an agent carries with `--relayed`, that record stands as it was accepted.

## Current state

- A deciding call records `decided_by` and `relay` apart from the caller: `person` and `direct` for a person, and for an agent the cases of PRV-B4 ([PRV-B14](../specs/caller-provenance.spec.md)).
- An agent's call counts as a person's decision only with a person turn of the same host session between the pause and the call (`turn_named`, `turn_only`); with none it is the agent's own (PRV-B4, PRV-B15).
- The caller block lists five relay values, `direct`, `turn_named`, `turn_only`, `claimed` and `none` (PRV-B16).
- A caller with a host marker is never classified `person` (PRV-B5, PRV-B13; record [`classify-callers-by-the-strongest-signal`](classify-callers-by-the-strongest-signal.adr.md)), and a mutating call from inside an engine session is refused (PRV-B19).
- A gate accepts a decision only from a person ([OVR-B8](../specs/overview.spec.md)).
- Supervision counts every touch by caller kind, `decided_by` and `relay`, and a `person` judge label is made only from `decided_by: person` ([SUP-B9, SUP-B12](../specs/supervision-metrics.spec.md); PRV-B22).
- An orchestrating session is woken when what waits on a person changes (record [`attention-batched-waking-of-the-orchestrating-session`](attention-batched-waking-of-the-orchestrating-session.adr.md)).
- No interface with a submit exists: the engine opens no listening socket (record [`observers-read-files-not-sockets`](observers-read-files-not-sockets.adr.md)). Whether the engine may serve the page is a separate record under issue 355.

## Forces

- C1 (constraint): An answer given on the page is a person's decision, whoever started the page. Source: the owner, issue 355, decision of 2026-12-02
- C2 (constraint): A caller with a host marker is never classified `person`. Source: PRV-B5, PRV-B13
- C3 (constraint): The body of an accepted record is not edited. Source: `plugins/temperspec-tgraph/rules/decision.rule.md`
- F1: A person's decision is counted as a person's, so the supervision figures do not show a person's work as an agent's.
- F2: An agent's own answer is not counted as a person's.
- F3: The person takes no extra step for each decision.
- F4: A later reader can tell through what a decision came and who started the interface.
- F5: The session that orchestrates the run learns the answer without asking the person again.
- F6: Few new values for the readers of `decided_by` and `relay`.

## Options considered

### A. The answer follows whoever started the interface

How it works: a page answer takes the decider of the process that serves the page: the agent's own when an agent session started it.
Against: breaks C1.

### B. A page answer needs a person turn of the host

How it works: the submit is treated like a `--relayed` call, and counts as a person's only when the host's journal holds a person turn after the pause.
Against: breaks C1 for a person who answers on the page and types nothing in the host.

### C. A person's decision, recorded like one typed at a terminal

How it works: `decided_by: person`, `relay: direct`, with the caller block of the serving process.
For: F1, F3, F6. Against: F4, a report cannot tell a page answer from a typed one, and F2 cannot be measured.

### D. A person's decision, with the interface named and the starter kept apart (chosen)

How it works: `decided_by: person` and a relay value that names the interface; the caller block keeps the facts of the process that started the interface, as classified today.
For: F1, F3, F4, F5. Against: F2 is held by conditions and not by proof; F6, one relay value for each interface.

### E. A decider value of its own

How it works: `decided_by: person_via_interface`, a third kind beside `person` and `agent`.
Against: F6, every reader of `decided_by: person` (PRV-B21, PRV-B22, supervision) must learn a second value; where one of them treats it as less than `person`, C1 is broken.

## Decision

We will take option D. An interface that the engine provides for people only is a person's channel; the first is the attention page with its submit. A decision submitted through such an interface is recorded as the person's (`decided_by: person`), whoever started the interface, a person or an agent session, and no person turn of a host is asked for. The record of the decision keeps two facts apart: who decided, as `person` with a relay value that names the interface, and who started the interface, as the caller facts of the process that started it. The decision reaches the run by the same path as `resume`, with its validation and refusals, and the session that orchestrates the run reads it from the run's records and from the list of what waits on a person, so it learns the answer without asking again.

An interface is for people only while the engine holds all of these:

1. It is started only by an explicit command of its own. No other verb, setting, run or schedule starts it.
2. The engine gives it to no session as a tool. No engine session, step, judge or engine tool is given the interface, its address or its secret, and a submit from inside an engine session is refused as PRV-B19 refuses a mutating call.
3. It renders for a person to read and answer. The form for programs stays the read verbs, which decide nothing.
4. The engine's skills for agents name it as the person's: an agent that starts it hands it to the person and submits nothing through it.
5. Every decision through it carries the interface's relay value and the starter's caller facts. An interface that cannot record both is not under this record.

What this record does not claim: the engine cannot prove a human hand. An agent that deliberately drives the interface is outside what the record of a decision guarantees. That record then still says `person`, and the caller facts of the starter are what an audit reads.

## Decision rationale

- C1 holds: the decider is `person` with no rule that lowers it for a starter.
- C2 holds: the starter's caller block is classified as today, and an agent stays `agent` there. The decider differs from the caller, as it does for a backed relay.
- C3 holds: the earlier record gains one pointer line and its body stays as accepted.
- F1 and F3 are met: the person answers once and is counted.
- F2 is given up as a guarantee and kept as a measure: the relay value with the caller kind shows every decision that came through an interface an agent started.
- F4 is met by the relay value and the caller block.
- F5 is met: the answer is in the records the orchestrating session already reads.
- F6 is given up in part: one relay value for each interface, no new decider value.

## Consequences

- Supervision counts a decision through such an interface as a person's touch: in the touches by decider, the level of a run and the person's wait. It is not an agent's own rescue. Relay quality shows it under its own value, apart from `direct` and from the host-turn values.
- A judge label from such a decision is a `person` label.
- The specs that enumerate deciders and relay values (PRV-B14, PRV-B16) gain the interface case. PRV-B4 and the host-turn rule for `--relayed` do not change, and OVR-B8 stands as written: a page answer is a person's.
- This record does not decide whether tools, commands or views may be widened through an interface; PRV-B21 stands.
- A later interface that holds the five conditions comes under this record with its own relay value and needs no new record (issues 356 and 357).
- The spec of each such interface states how it holds the five conditions.

## Risks

- An agent session that started the interface submits through it. Limited by: conditions 1, 2 and 4, and PRV-B19 for engine sessions. Noticed by: decisions with an interface relay value whose caller kind is `agent`, in the supervision report by relay and caller kind.
- Person figures and `person` judge labels are overstated by such submits. Limited by: the relay value keeps these decisions apart. Noticed by: the share of interface decisions whose starter is an agent.

## Assumptions

- A1: An agent session that follows the engine's skills does not submit through an interface it started. Check: compare interface decisions whose starter is an agent with the person turns of that host session. If wrong: the person figures are overstated.
- A2: Whoever answers at the interface is a person entitled to decide for the run. Check: none inside the engine. If wrong: another person's decision is recorded as the person's.
- A3: The engine may serve the attention page (the separate record under issue 355). Check: that record is on the base branch. If wrong: no interface is under this record yet.

## Revisit when

Issue #355 is closed
Issue #356 is closed
A supervision report shows interface decisions from an interface an agent started that no person turn of that host session accompanies
