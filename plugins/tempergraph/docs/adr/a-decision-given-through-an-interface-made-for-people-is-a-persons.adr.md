# A decision given through an interface made for people is a person's

## Context

This record replaces [the host-turn record](a-relayed-decision-counts-as-a-persons-only-with-host-turn-evidence.adr.md), which ties a person's decision to a person turn in the host's journal whenever an agent carries it. When that record was written every deciding call was a command; no interface existed for a person to answer in.

The attention page with a submit is such an interface ([issue 355](https://github.com/dbr0vskyi/tempergraph/issues/355)). A person answers on it, and the process that serves it may have been started by an agent session. Read by the caller alone, such an answer would be the agent's own. The owner decided on 2026-12-02, on issue 355: "html is for person, so in case decisions made from html it's human", and the same day that a record must say so for interfaces created for people only, whoever started them.

The replacement is whole, as the decision rule reads one: the rule for a decision an agent carries with `--relayed` is restated under Decision unchanged, and the options and reasons of the replaced record stay in it.

## Current state

- A deciding call records `decided_by` and `relay` apart from the caller: `person` and `direct` for a person, and for an agent a person's decision only with a person turn of the host session after the pause, else its own ([PRV-B14](../specs/caller-provenance.spec.md), PRV-B4, PRV-B15).
- The caller block lists five relay values (PRV-B16). A caller with a host marker is never classified `person` (PRV-B5, PRV-B13), and a mutating call from inside an engine session is refused (PRV-B19).
- A gate accepts a decision only from a person ([OVR-B8](../specs/overview.spec.md)); a widening needs `decided_by: person` and, from an agent, `turn_named` (PRV-B21).
- Supervision counts each touch by caller kind, `decided_by` and `relay`, and a `person` judge label comes only from `decided_by: person` ([SUP-B9, SUP-B12](../specs/supervision-metrics.spec.md); PRV-B22).
- The engine serves no interface with a submit: observers read files, not sockets ([the observers record](observers-read-files-not-sockets.adr.md)).

## Forces

- C1 (constraint): An answer given through an interface made for people is a person's decision, whoever started the interface. Source: the owner, issue 355, decision of 2026-12-02
- C2 (constraint): A caller with a host marker is never classified `person`. Source: PRV-B5, PRV-B13
- C3 (constraint): The replaced record is edited by a pointer line only. Source: `plugins/temperspec-tgraph/rules/decision.rule.md`
- F1: A person's decision is counted as a person's, so the supervision figures do not show a person's work as an agent's.
- F2: An agent's own answer is not counted as a person's.
- F3: The person takes no extra step for each decision.
- F4: A later reader can tell through what a decision came and who started the interface.
- F5: The session that orchestrates the run learns the answer without asking the person again.
- F6: Few new values for the readers of `decided_by` and `relay`.

## Options considered

### A. The answer follows whoever started the interface

How it works: the answer takes the decider of the serving process, the agent's own when an agent session started it.
Against: breaks C1.

### B. An interface answer needs a person turn of the host

How it works: the submit is treated like a `--relayed` call and counts only with a person turn after the pause.
Against: breaks C1 for a person who types nothing in the host.

### C. A person's decision, recorded like one typed at a terminal

How it works: `decided_by: person`, `relay: direct`, with the caller block of the serving process.
For: F1, F3, F6. Against: F4, a report cannot tell an interface answer from a typed one; F2 cannot be measured.

### D. A person's decision, with the interface named and the starter kept apart (chosen)

How it works: `decided_by: person` and a relay value that names the interface; the caller block keeps the facts of the process that started it, as classified today.
For: F1, F3, F4, F5. Against: F2 is held by conditions and not by proof; F6, one relay value for each interface.

### E. A decider value of its own

How it works: `decided_by: person_via_interface`, a third kind beside `person` and `agent`.
Against: F6, every reader of `decided_by: person` (PRV-B21, PRV-B22, supervision) must learn a second value.

## Decision

We will take option D. An interface that the engine provides for people only is a person's channel; the first is the attention page with its submit. A decision submitted through such an interface is recorded as the person's (`decided_by: person`), whoever started the interface, a person or an agent session, and no person turn of a host is asked for. The record of the decision keeps two facts apart: who decided, as `person` with a relay value that names the interface, and who started the interface, as the caller facts of the process that started it. The decision reaches the run by the same path as `resume`, with its validation and refusals, and the session that orchestrates the run reads it from the run's records and from the list of what waits on a person, so it learns the answer without asking again.

For a decision an agent carries with `--relayed`, the rule of the replaced record is restated unchanged: every deciding call records its decider apart from the caller (PRV-B14); the engine looks in the host session's supervision journal for a person turn after the pause was shown and before the call, which the plugin's hook writes with its time and, matched locally, which of the open pauses' decision words it holds, never the text. A turn that names the decision gives `person` (`turn_named`), a turn that names nothing checkable gives `person` (`turn_only`), and no turn gives the agent's own (`claimed`). Widening tools needs `turn_named`. Nothing else is refused on this basis in the first release.

An interface is for people only while the engine holds all of these:

1. It is started only by an explicit command of its own. No other verb, setting, run or schedule starts it.
2. The engine gives it to no session as a tool. No engine session, step, judge or engine tool is given the interface, its address or its secret, and a submit from inside an engine session is refused as PRV-B19 refuses a mutating call.
3. It renders for a person to read and answer. The form for programs stays the read verbs, which decide nothing.
4. The engine's skills for agents name it as the person's: an agent that starts it hands it to the person and submits nothing through it.
5. Every decision through it carries the interface's relay value and the starter's caller facts. An interface that cannot record both is not under this record.

What this record does not claim: the engine cannot prove a human hand. An agent that deliberately drives the interface is outside what the record of a decision guarantees. That record then still says `person`, and the caller facts of the starter are what an audit reads.

## Decision rationale

- C1 holds: the decider is `person` with no rule that lowers it for a starter.
- C2 holds: the starter's caller block is classified as today, and an agent stays `agent` there; the decider differs from the caller, as for a backed relay.
- C3 holds: the replaced record gains one pointer line and its body stays as accepted.
- F1 and F3 are met: the person answers once and is counted.
- F2 is kept as a measure for an interface, not a guarantee: the relay value with the caller kind shows every decision through an interface an agent started. For a relay it is met as before: no person turn, no person.
- F4 is met by the relay value and the caller block.
- F5 is met: the answer is in the records the orchestrating session already reads.
- F6 is given up in part: one relay value for each interface, no new decider value.

## Consequences

- Supervision counts such a decision as a person's touch, in the touches by decider, the level of a run and the person's wait, and shows it under its own relay value beside `direct` and the host-turn values; a judge label from it is a `person` label.
- The specs that list deciders and relay values (PRV-B14, PRV-B16) gain the interface case. PRV-B4 stays as it is, and OVR-B8 stands as written.
- This record does not decide whether tools, commands or views may be widened through an interface; PRV-B21 stands.
- A later interface that holds the five conditions comes under this record with its own relay value and needs no new record (issues 356 and 357); the spec of each states how it holds them.

## Risks

- An agent session that started the interface submits through it. Limited by: conditions 1, 2 and 4, and PRV-B19 for engine sessions. Noticed by: interface decisions whose caller kind is `agent`, in the supervision report by relay and caller kind.
- Person figures and `person` judge labels are overstated by such submits. Limited by: the relay value keeps these decisions apart. Noticed by: the share of interface decisions whose starter is an agent.

## Assumptions

- A1: An agent session that follows the engine's skills does not submit through an interface it started. Check: compare interface decisions whose starter is an agent with the person turns of that host session. If wrong: the person figures are overstated.
- A2: Whoever answers at the interface is a person entitled to decide for the run. Check: none inside the engine. If wrong: another person's decision is recorded as the person's.
- A3: The engine may serve the attention page (a separate record under issue 355). Check: that record is on the base branch. If wrong: no interface is under this record yet.
- A4: The host's prompt-submit hook carries the prompt, so the decision words are matched locally (probe P-SUP-2). Check: the probe's result (PRV-AC6). If wrong: relays are `turn_only` at best and widening by relay is unavailable.

## Revisit when

Issue #355 is closed
Issue #356 is closed
A supervision report shows interface decisions from an interface an agent started that no person turn of that host session accompanies
A delegation policy is designed, or a host offers its own record of who approved a tool call
