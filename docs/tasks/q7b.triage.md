# Triage: q7b

## Task

`batch-queue/tasks/q7b-unread-subject-is-named-and-checked.md` (issue #391, continues thread `temperspec/q7`): a reading item let through with `proceed` and no accepted finding is named in the run's result, accounted for by the writing step and checked; a finding the reading judge rejected no longer reaches the writing step unmarked. Package `plugins/temperspec-tgraph`; no engine change.

## Acceptance criteria

1. Everything `q7` required still holds (the pause at a spent reading item naming the item and why; the other items keep their results; `retry`, `proceed` and `stop` do what `q7` says; the specs and the tests), and the tests of the branch pass unchanged, none weakened. The component map's `retry` and `stop` answers are driven by a fixture run, as the gap map's are.
2. A run that went on past a reading item with no accepted finding SAYS so where a person reads the result: the run's hand-off and report name each such subject and say that a person's or an agent's answer let it through. A run with no such subject says nothing new. Proven by a fixture run taken to its end, one with an unread subject and one without.
3. A later gate cannot pass silently over an unread subject. The step that writes from the findings accounts for each unread subject: it read the subject itself and says where it did, or it states that the subject stays unread and why that is acceptable. A deterministic check fails when a named unread subject is not accounted for. What "accounted for" must let a reader verify is that the subject is named and that either the place read or the stated reason is given; the file and the format are not prescribed. Proven by a fixture run in which the writing step omits the subject and the check fails, and one in which it accounts for it and the check passes.
4. A finding the reading gate did not accept never reaches the writing step as an ordinary finding. After `proceed` it is either withheld (the subject counts as unread, criteria 2 and 3 apply) or passed with a plain mark that it was not accepted. One of the two, stated in the specs, proven by a test that drives a rejected finding followed by `proceed`.
5. The package's specs, README and answering skill say that a reading item can pause, what the three answers do and what `proceed` costs (the subject is named unread to the end of the run). The stale `list_components` fixture is removed or corrected, and `outcome.json` no longer names the removed unit.

## Intent

- Goal: a run cannot go past a subject nobody read and report success without saying so; what the writing step is told about a subject is true (a rejected finding is not presented as a finding).
- In scope: the unread list built by `routing.py`; its appearance in the run's hand-off, report and summary; a writing-step brief, judge criterion and deterministic check that account for each unread subject; the treatment of a rejected finding after `proceed`; the component map's `retry` and `stop` tests; the specs, README and `skills/answer/SKILL.md` for the reading pause; the stale fixture and `outcome.json`; the reading specs named in the task.
- Out of scope: engine changes; how the engine shows a proceeded pause in `why` and `status`; other maps of other packages; re-opening a stopped thread (#413); the other gates' `on_budget_spent`; the owner-question pause (it stays once, ADR `the-owner-is-asked-once-after-the-reading-sessions`, PRL-B18); version numbers, change-note ids, stamps and the diagram (assigned at merge or regenerated).
- Assumptions:
  - A1: "the run's hand-off and report" means the documents the package's steps write and its summary builds (the discovery or setup hand-off, the code report, the summary/pull-request text), not an engine document. If wrong: the engine would have to show it, which the task rules out, and the need is stated workflow-neutrally instead.
  - A2: the owner pause and PRL-B18 stay as built; criteria add no second pause. If wrong: a conflict with the accepted record opens an owner decision.
  - A3: the existing `q7` tests stay and are only added to. If wrong: criterion 1 is broken.
  - A4: a returned-to-discovery visit (PRL-B3) still reports the same unread subjects. If wrong: the unread list is kept only for the first visit.

## Existing documents

- `plugins/temperspec-tgraph/docs/specs/parallel-reading.spec.md`: reading sessions, findings, pause at a spent budget (PRL-B16), the unread line in the writing brief (PRL-B17), the second pause apart (PRL-B18). Says nothing about reporting, accounting or checking an unread subject, or about a rejected finding.
- `plugins/temperspec-tgraph/docs/specs/unread-components.spec.md`: the script that gives the setup writing step its unread lines; no rule of its own.
- `plugins/temperspec-tgraph/docs/specs/read-gap.spec.md`, `read-component.spec.md`, `judge-reading.spec.md`: the reading units and their judging.
- `plugins/temperspec-tgraph/docs/specs/owner-questions.spec.md` (OWQ-B1) and ADR `plugins/temperspec-tgraph/docs/adr/the-owner-is-asked-once-after-the-reading-sessions.adr.md`: one pause for the owner; the criteria do not touch it.
- `plugins/temperspec-tgraph/docs/specs/discovery.spec.md`, `setup.spec.md`, `pull-request-description.spec.md`, `overview.spec.md`, `package-neutrality.spec.md` (PNT-B1): the writing steps' criteria, the pull request text, the package-wide neutrality of prompts and checks.
- `plugins/temperspec-tgraph/workflow/temperspec/routing.py` lines 240-297: `_findings`, `_unread`, `unread_gaps`, `unread_components`; `_unread` counts any non-empty `<key>[<id>]` as a finding.

## Uncertainties

- U1 terms: which documents are "the run's hand-off and report" that must name each unread subject (the writing step's hand-off, the code report, the summary, the pull request description)? Shapes which behaviours are written and which spec owns the line. Route: code
- U2 existing behaviour: can a script unit tell that the reading judge rejected the last attempt's finding (verdict of the item) without an engine change? Shapes whether criterion 4 is "withhold" or "mark", and whether an engine need must be stated workflow-neutrally. Route: code
- U3 goal: criterion 4 offers withholding or marking; the task's proposed design prefers withholding but is not binding. Shapes which behaviour is written; the specs and the proposed design decide, and discovery states the choice and why. Route: docs
- U4 actors: how does the result say "a person's or an agent's answer let it through" (the pause record's caller, or a fixed sentence)? Shapes the wording and data of criterion 2. Route: code
- U5 limits: what makes a subject "named" and a place or reason "given" for a check two readers measure the same (match by id, by sanitised name, a reason of at least some words)? Shapes the check's behaviour. Route: docs
- U6 life cycle: after a return to discovery (PRL-B3) or a resume, is the unread list still carried to the writing brief, the check and the result? Shapes PRL-B3 and PRL-B17. Route: code
- U7 names: the unread line leads with the item id, which `list_components` sanitises (`my.dir` to `my-dir`), while the prompt says "named". Detail of the wording. Route: plan
- U8 existing behaviour: `prepare` declares `component_list: "file"` but returns it only when setup is due. Detail the plan can settle. Route: plan
- U9 scope: the stale `list_components` fixture and `outcome.json` line naming the removed unit: remove or correct. Detail. Route: plan

## Gaps

- G1 spec gap: reporting an unread subject in the run's result (hand-off, report, summary). Owning capability `parallel-reading.spec.md`, with the pull request text in `pull-request-description.spec.md`. Searched `docs/specs/` for "unread", "no finding", "let it through": only PRL-B17 (the writing brief) and `unread-components.spec.md`. Findable
- G2 spec gap: the writing step accounts for each unread subject and a deterministic check fails when it does not. Owner `parallel-reading.spec.md` (with the criteria of `discovery.spec.md` and `setup.spec.md`). Searched `docs/specs/` for "accounted", "unread", "stays unread": nothing. Findable
- G3 existing behaviour: a non-empty finding line that the reading judge rejected reaches the writing brief as an ordinary finding after `proceed`. `routing.py` `_unread` and `_findings` do it; no spec states it. Owner `parallel-reading.spec.md` (PRL-B11, PRL-B17). Searched the specs for "rejected", "not accept": PRL-B13 only. Findable
- G4 spec update: PRL-B16 states the pause and the answers of a reading item, but not what `proceed` costs (the subject is unread to the end of the run); the README and `skills/answer/SKILL.md` call the owner pause "the one pause". Owner `parallel-reading.spec.md` (PRL-B16, PRL-B17), with `owner-questions.spec.md` for the wording "one pause". Findable
- G5 spec gap: the component map's `retry` and `stop` answers are driven by a test; PRL-AC18 states them for the gap map and the setup step's list only in PRL-AC17. Owner `parallel-reading.spec.md` (PRL-B16, PRL-AC18). Searched `docs/specs/read-component.spec.md` and `parallel-reading.spec.md` for "retry", "stop": PRL-AC18 names the second gap only. Findable

## Owner decisions

None

## Route

- Deliver: code
- Route: discovery
