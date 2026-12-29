# Triage: ag4

## Task

`batch-queue/tasks/ag4-a-read-only-step-can-run-on-agy-when-the-operator-chooses-it-for-that-step.md`: a read-only step can run on the `antigravity` executor (`agy`) when the operator chooses it for that step; the engine starts the tool, reads its stream, names the outcome and refuses what the tool cannot hold (Antigravity stream, slice 4).

## Acceptance criteria

1. An executor `antigravity` can be chosen for a unit with the existing executor setting, and only by an operator's setting: no workflow default, alias or package picks it, and with no such setting no path of the engine starts the tool or probes it. It stays out of the shipped executors; an operator's setting may still choose it, and the run's record and status say that the chosen executor is not a shipped one.
2. A step whose declared capabilities are all reading ones (files; web reading where the tool map names it) is started with exactly the arguments, settings and working folder the command slice gives, the prompt on standard input and never in the arguments, under the engine's own time and idle limits; its stream becomes the session events and its end the outcome the two other slices define. Usage counts one session and never the conversation (EAG-B25); a cost the tool does not report is unknown and never zero, and the run's cost total says it is incomplete.
3. Refused at preflight, before any spend, each with a closed word and what to do: a step with a writing, shell or unmapped capability; a judge, reader or re-read; a step whose declaration requires confinement to the workspace (AGC-B16); a missing tool; a signed-out tool, as far as the documented non-interactive listing shows it; a model name the tool does not list; a version outside the tested range is a warning that names the range.
4. The run says what is weaker. A read-only session is denied, by the means its launch has, every tool the executor never grants and every tool outside the step's declared reading capabilities, not only the three action names the command slice denies today: the proof of concept saw the model reach for `run_workflow`, which runs arbitrary code, straight after `run_command` was denied (#86). A tool the launch cannot deny is named in the refusal or in the weaker line, never passed silently. The never-granted list gains `invoke_subagent` (a hook denied it on 1.5.15, #86 P-AG-2; a subagent's own tools are not seen) and `manage_inbox` (#86 lists it for review), each with its reason, unless the spec says why one of them is safe to grant. Preflight, the run's record and its status name in one line that the unit runs on this executor and that reads outside the workspace are not blocked there; the workspace is compared before and after the session, and a session that changed a file it may not change is a failed session with its own word, never a success.
5. The rest of the run is untouched: the unit's check and judge run as before on their own executor, a retry goes to the same executor, and a spent allowance or an expired sign-in of the tool pauses the run with that cause (AGO-B17, AGO-B18), spends no retry and is recorded as the host's cause. A setting may name an executor to fall back to only if the existing settings already offer one; nothing new is invented for it here.
6. The engine handles nothing of the tool's credentials (AGC-B17), kept true by the existing tests extended to the launch path; no recorded line, log or error text holds more than the scrubber lets through.
7. Tests, model-free, with a stand-in binary that replays recorded streams, each failing at the base: a clean read-only step; a soft denial; an error result; a time-out by the engine; a stream that breaks off; a spent allowance; an expired sign-in; a file changed by the session; every refusal of criterion 3; a run whose unit is on this executor and whose judge is on the other; no setting, no start and no probe. No test starts the real tool.
8. The report gives the operator the exact commands for the live check (one short run with one unit on this executor, in a scratch repository) and what to compare; and lists what a writing step still needs.
9. Every changed behaviour has a spec behaviour with an acceptance criterion a test can decide; behaviours of the specs not built by this slice are named in the report.
10. The engine's own model names are bound to a Gemini model for this executor by default, one for each of the engine's size names, as the tool's own listing names them; the tool also lists models of the vendor behind the default executor, and no default, alias or fallback of this executor ever resolves to one of those (the owner, 2026-12-24: "using Gemini models, not Anthropic's one"); an explicit model name of another family given for this executor is refused at preflight too, naming the family. The effort is part of the listed model name (`-low`, `-medium`, `-high`, `-xhigh`): the binding maps the engine's effort word to it, and a pair the listing does not hold is refused at preflight naming both. The model a session really ran on, as the stream reports it, stands in the session's record, and a session that reports a model of another family than the one asked for says so in the record and in the run's status.

## Intent

- Goal: the operator can move a read-only reading step off the default executor onto `agy` for that step alone, with nothing else about the run changing and with every limit of the tool stated, so that real work can be offloaded to Antigravity streams.
- In scope: choosing the executor by operator setting only; starting `agy` for a step with only reading capabilities; preflight refusals; widening the deny list to every never-granted tool and every non-declared tool; the weaker-line in preflight, record and status; before/after workspace comparison and its failure word; Gemini-only model binding with effort mapping and family checks; a change note; a live-check runbook in the report.
- Out of scope: writing or command-running steps; judges, readers and re-reads on this executor; the gatekeeper hook and isolated session home (#340); API key or cloud project sign-in; choosing the executor by quota or load; sessions of the loop itself; any live session or credential handling.
- Assumptions:
  - A1: the existing per-unit `executor` setting already accepts any registered executor name, so no new setting is invented. If wrong: a setting must be added, which the task forbids for fallback and which widens the settings spec.
  - A2: "may not change" in criterion 4 means any file in the workspace for a read-only step. If wrong: the compare ignores more paths and the failure behaviour narrows.
  - A3: the engine's size names are `small`, `medium`, `large` (EAG-B8), and the effort words map one to one to the four listed suffixes. If wrong: the binding table has a gap that preflight refuses.
  - A4: this slice runs in user mode (EAG-B11), so `enforces_step_tools` and `restricts_judge_tools` stay false (EAG-B33). If wrong: capability declarations change and EAG-AC17 is rewritten.

## Existing documents

- `plugins/tempergraph/docs/specs/executor-antigravity.spec.md`: the executor's declarations, launch (EAG-B12), prompt framing, stream mapping, usage, cost never zero (EAG-B2), judge refusal (EAG-B3), version drift (EAG-B7), preflight refusals (EAG-B15, missing tool, signed out, missing slug only); says nothing of choosing it, read-only step admission, the weaker line, workspace compare or the Gemini binding rule.
- `plugins/tempergraph/docs/specs/executor-antigravity-command.spec.md`: arguments, deny rules (AGC-B7 denies writes and commands only), unlisted reads (AGC-B13), confinement refusal (AGC-B16), credentials (AGC-B17).
- `plugins/tempergraph/docs/specs/executor-antigravity-outcome.spec.md`: outcome classes including expired sign-in and spent allowance (AGO-B17, AGO-B18).
- `plugins/tempergraph/docs/specs/executor-antigravity-tools.spec.md`: never-granted list (AGT-B4 to AGT-B9) without `invoke_subagent` or `manage_inbox`; AGT-B8 and EAG-B9 currently map `subagent` to `invoke_subagent`.
- `plugins/tempergraph/docs/specs/executor-interface.spec.md`: registry (EXI-B16), probe report (EXI-B17), binding table (EXI-B18).
- `plugins/tempergraph/docs/specs/run-settings-and-overrides.spec.md`, `plugins/tempergraph/docs/specs/session-contract.spec.md`, `plugins/tempergraph/docs/specs/budgets-and-failures.spec.md`: executor setting per unit, events and cumulative usage, host-cause pauses.
- `plugins/tempergraph/docs/specs/engine-workflow-boundary.spec.md`: architectural; the task is engine-generic.

## Architectural behaviours

- EWB-B2: meets. No workflow identifier is copied into engine source or tests; the task is stated generically and tests use a stand-in binary.
- EWB-B6: meets. The need is built as a general executor capability, not a workflow mechanism.

## Uncertainties

- U1 limits: which version range of `agy` is "tested" (probes were on 1.6.0, the machine reads 1.6.1 and now 1.6.4)? Shapes the version-warning behaviour and its criterion. Route: code
- U2 terms: which files "may not" change in a read-only session (the whole workspace, or excluding engine state and ignored paths), and how are they compared (hash, mtime, git status)? Shapes the workspace-compare behaviour and the failure word. Route: code
- U3 names: what are the closed words of the new refusals, the weaker line, the "not a shipped executor" mark and the changed-file failure word? Detail settled by the plan. Route: plan

## Gaps

- G1 spec gap: choosing an executor only by an operator's setting, with no start or probe otherwise, and marking a non-shipped executor in record and status. Owner capability `executor-interface.spec.md` (registry, EXI-B16) with `run-settings-and-overrides.spec.md`. Searched specs for "shipped", "operator's setting", "probe" at registration: nothing. Findable
- G2 spec update: admission and launch of a read-only step on `antigravity` (all-reading capability set, engine time and idle limits, usage of one session, cost total incomplete). Owner `executor-antigravity.spec.md`; EAG-B12, EAG-B24, EAG-B2 cover launch and cost only in part. Findable
- G3 spec update: preflight refusals of a writing, shell or unmapped step, a judge, reader or re-read, a confinement requirement, a model not listed, an unlisted effort pair, a foreign-family model, and the version-range warning. Owner `executor-antigravity.spec.md` (EAG-B3, EAG-B7, EAG-B15 cover only part). Findable
- G4 spec update: deny every never-granted tool and every tool outside the declared reading capabilities, naming any tool the launch cannot deny. Owner `executor-antigravity-command.spec.md` (AGC-B7 denies three action names only). Findable
- G5 spec update: `invoke_subagent` and `manage_inbox` join the never-granted list with reasons; EAG-B9 and AGT-B8 map `subagent` to `invoke_subagent`, which this contradicts. Owner `executor-antigravity-tools.spec.md`. Findable
- G6 spec gap: the weaker line (unit runs on this executor, reads outside the workspace not blocked) in preflight, record and status. Searched `docs/specs/` for "weaker", "not blocked": only AGC-B13 lists it. Owner `executor-antigravity.spec.md`. Findable
- G7 spec gap: workspace compared before and after a read-only session; a changed file is a failed session with its own word. Searched specs for "before and after", "changed file": nothing. Owner `executor-antigravity-outcome.spec.md`. Findable
- G8 spec gap: Gemini-only default binding of the size names and efforts to listed model names, refusal of other families, and the real model from the stream recorded with a family-mismatch note in record and status. Owner `executor-interface.spec.md` (EXI-B18 binding table) with `executor-antigravity.spec.md`. Searched for "Gemini", "family": nothing. Findable
- G9 existing behaviour: a spent allowance or expired sign-in pauses the run as the host's cause with no retry spent, and a retry stays on the same executor. Owner `budgets-and-failures.spec.md`; AGO-B17 and AGO-B18 name the outcome, the pause path in the run is read in code. Findable
- G10 existing behaviour: no credential reaches the launch path, tested on the launch path (AGC-B17). Owner `executor-antigravity-command.spec.md`; the code and its tests are read. Findable

## Owner decisions

None

## Route

- Deliver: code
- Route: discovery
