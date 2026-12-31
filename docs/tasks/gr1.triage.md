# Triage: gr1

## Task

`batch-queue/tasks/gr1-a-judge-of-a-run-in-place-reads-no-state-root-and-no-record-of-another-run.md` (issue #300): a judge of a run that works in the repository itself reads, searches and lists nothing inside the state root or any run's folder, so that no judge sees other runs' unscrubbed prompts and outputs.

## Acceptance criteria

1. No judge of any gate, re-ask, re-read, audit, calibration or proposal reads, searches or lists a path inside the state root of its run, or inside any run's folder, whatever the run's workspace mode; the request of such a judge names no read root inside them (GRD-B13 restated for a state root inside the working folder).
2. The run's own records that a judge is meant to read reach it only as the engine already hands them over (the evidence and read roots its request names); nothing a judge reads today for its grade is lost. A test shows the judge request of each launch site before and after.
3. On `claude` the rule is held by the launch: the argv carries the deny rule for each such folder inside the working folder, pinned by the launch-site test (ECC-AC4 extended), and a search from the working folder does not return a file inside it.
4. The live check: one row in the live checks plan for this, run once at the landing as GRD-AC9 is, with the probe of the table above; the row names the Claude Code version it was proven on. If a later version of the tool stops honouring the rule, the executor's preflight says so before any judge launches, or the spec says why that cannot be told.
5. Every other executor that can launch a judge is marked: holds the same rule, or refuses to launch a judge of a run whose state root lies inside its working folder, with a closed reason word before any spend.
6. Step sessions: the spec says whether a step session of a run in place can read the state root today and whether it must; if it must not, the same rule holds for it in this change, and if it needs to, the spec says what and why. No step loses a read it needs.
7. Tests, generic and model-free, each failing at the base: the argv of a judge whose working folder holds the state root, of one whose working folder does not (unchanged), of a re-read and of a calibration judge; a request naming another run's folder as a read root (refused at build time); the step case of criterion 6; the preflight or refusal of criterion 5. No test starts a live model session or pins a fixed change note id.
8. Every changed behaviour has a spec behaviour with an acceptance criterion a test can decide; ids are numbered on with each spec's own prefix; each spec stays within 30,720 bytes and 400 lines.

## Intent

- Goal: a judge of a run in the repository itself can no longer reach other runs' records through the state root that lies inside its working folder, on any tool (read, search, list) and any executor that can launch a judge.
- In scope: the deny rule on `claude` judge launches; a build-time refusal of a request that names a run's folder or state root as a read root; the same question for step sessions; the other executors' hold or refusal; the preflight or a stated reason; a live-check row; one change note.
- Out of scope: giving a judge more reach (#653); the friction judge's reading folder (#301); what a step may read beyond the state root.
- Assumptions:
  - A1: the engine knows the state root and each run's folder at the launch site of every judge (LOS-B7, LOS-B8). If wrong: the launch sites need that path handed to them, which widens the code change.
  - A2: "inside any run's folder" means the folders of runs under the state root of this repository; a run's folder outside the working folder needs no deny rule because GRD-B10 already refuses it. If wrong: criterion 1 needs deny rules for paths outside the working folder as well.
  - A3: the two-spec change (GRD, ECC) stays within the length limits of both specs. If wrong: a spec has to be split or compressed in the same run.

## Existing documents

- `plugins/tempergraph/docs/specs/independence-guard.spec.md`: GRD-B10 (a judge reads only its working folder, plugin folders and read roots), GRD-B13 (a request names no state root, run folder or folder above the working folder), GRD-B12, GRD-B15, GRD-AC8, GRD-AC9, GRD-AC12; says nothing of a state root that lies inside the working folder
- `plugins/tempergraph/docs/specs/executor-claude-code.spec.md`: ECC-B3, ECC-B7 (step read rules), ECC-B10 (judge launch), ECC-AC4 (judge launch holds `Read(./**)`), ECC-AC6; no deny rule for a folder inside the working folder
- `plugins/tempergraph/docs/specs/local-observability-store.spec.md`: LOS-B7, LOS-B8, where the state root and a run's folder are
- `plugins/tempergraph/docs/specs/security.spec.md`: security properties the judge isolation belongs to
- `plugins/tempergraph/docs/plans/live-checks.plan.md`: row L-45 (P-CC-14, GRD-AC9) is the model of the new row
- Code: `executors/claude.py` (`read_rule` line 137, `step_argv` line 142, `judge_argv` line 248, the launch at lines 594 to 602), `run/judging.py`

## Architectural behaviours

- EWB-B2: meets. The change names no identifier that a package declares; tests make their fixtures
- EWB-B6: meets. The need is stated as a general engine mechanism that any workflow's judge gets

## Uncertainties

- U1 existing behaviour: can a step session of a run in place read the state root today, and does any step need to (own run's records, the evidence)? Shapes whether a step rule is written or only a statement. Route: code
- U2 dependencies: which other executors can launch a judge (`agent-sdk`, `messages-api`, `antigravity`, others) and which can hold a deny rule on a folder? Shapes the behaviours of criterion 5. Route: code
- U3 failures: what is the closed reason word of a refusal before any spend, and where does it appear (exit code, event)? Shapes the refusal behaviour of criterion 5. Route: code
- U4 life cycle: how can a preflight tell that a later `claude` version stops honouring the deny rule (a probe, a version pin), or must the spec say why it cannot? Shapes criterion 4. Route: code
- U5 terms: "any run's folder" for a judge whose run is not in place, and the state root when it lies outside the working folder: is a deny rule sent or none? Shapes the argv of the unchanged case in criterion 7. Route: docs
- U6 existing behaviour: does a read root named by a request that lies inside a run's folder exist today (evidence of the run itself)? Criterion 2 says nothing a judge reads is lost; if a launch site names such a root, the deny rule and the root conflict. Shapes criterion 2. Route: code
- U7 limits: wording of the change note `line` and the next free note id at the base. Detail. Route: plan

## Gaps

- G1 spec update: a judge's folders when the state root lies inside its working folder. `independence-guard.spec.md` (GRD-B10, GRD-B13) states the reach and the request, not the deny of a folder inside the working folder. Searched `docs/specs/` for "state root", "deny", "inside its working folder": GRD-B13 only. Findable
- G2 spec update: the Claude Code judge launch holds a deny rule for each folder of engine state inside its working folder. `executor-claude-code.spec.md` ECC-B10 and ECC-AC4 state allow rules only. Findable
- G3 spec gap: step sessions of a run in place and the state root. Searched `executor-claude-code.spec.md` (ECC-B7) for "state root": nothing. Owner spec: `executor-claude-code.spec.md`. Findable
- G4 spec gap: the other judge executors hold the rule or refuse before spend with a closed reason word. Searched `independence-guard.spec.md`, `executor-interface.spec.md` for "state root": nothing. Owner spec: `independence-guard.spec.md`. Findable
- G5 spec gap: the preflight of a tool version that does not honour the deny rule. Searched `executor-claude-code.spec.md` for "preflight", ECC-B21: a flag probe only. Owner spec: `executor-claude-code.spec.md`. Findable
- G6 existing behaviour: a request that names a run's folder or the state root as a read root is refused at build time. GRD-B13 says the request names none; the code that enforces it (`executors/claude.py` line 292 and `run/judging.py`) was read for filtering, not refusal. Owner spec: `independence-guard.spec.md` (GRD-B13). Findable

## Owner decisions

None

## Route

- Deliver: code
- Route: discovery
