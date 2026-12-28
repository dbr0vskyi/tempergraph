A judge of a run that works in the repository itself can read, search and list neither the state root nor the records of any run, by any of its tools, so that no judge sees other runs' unscrubbed prompts and outputs (issues: #300)

Ready (2026-12-28), small, one run, target 20 USD. ENGINE (generic), `plugins/tempergraph`: no workflow, unit or criterion of a package is named in source or tests; fixtures are made by the tests.

Start note (operator, 2026-12-28; written by an agent, no decision of the owner is quoted except that #300 is to be worked on now). #300's four lines are built (GRD-B10 to GRD-B13, released in 0.8.0): a judge's launch holds only path rules, its working folder plus the folders its request names. The landing of that work named a gap that nothing tracks: when a run works in the repository itself (no worktree), the judge's working folder holds the state root, so `Read(./**)` reaches every run's folder under it. Spec first (`independence-guard.spec.md`, `executor-claude-code.spec.md` ECC-B10), then code. If a criterion conflicts with an accepted decision record, the run stops and asks, naming the record. No other stop is expected.

Known to bear on it, read before the plan: issue #300 whole with its comments (the landing comment of 2026-12-02 names this gap and a second one: an executor leaves out only read roots that are or hold the session's own folder); `independence-guard.spec.md` (GRD-B10 to GRD-B13, GRD-AC8, GRD-AC9 the live check), `executor-claude-code.spec.md` (ECC-B3, ECC-B10, ECC-AC4), `local-observability-store.spec.md` (LOS-B7, LOS-B8: where the state root and a run's folder are), `security.spec.md`, the live checks plan (`docs/plans/live-checks.plan.md`, row L-45), and the code `executors/claude.py` (`judge_argv`, `read_rule`, `step_argv` for comparison), `run/judging.py` (where a judge's request names its folders).

## Measured (live probe on the operator's machine, 2026-12-28, Claude Code 2.1.358, small model, cost under 0.01 USD; a scratch repository whose working folder held `.tempergraph/runs/demo/x/raw.jsonl` with a marker, and a folder beside it with a second marker)

| Launch | Read the run record | Glob `.tempergraph/**` | Grep with path `.tempergraph` | Grep from `.` (no ignore file) | Read beside, by `../` and by a link |
|---|---|---|---|---|---|
| today's judge rules (`--allowedTools Read(./**)`, mode `dontAsk`) | allowed, marker read | allowed | allowed, marker read | allowed, marker read | refused |
| the same plus `--disallowedTools Read(./.tempergraph/**)` | refused | refused | refused | allowed, marker not in the result | refused |

- With an ignore file that lists `.tempergraph/`, a search from `.` skips it today; a repository need not have that file, and Read and Glob reach the records either way.
- The probe shows that one deny rule on the folder covers the three tools on this version; it does not show other versions or other executors.

## Acceptance criteria

1. No judge of any gate, re-ask, re-read, audit, calibration or proposal reads, searches or lists a path inside the state root of its run, or inside any run's folder, whatever the run's workspace mode; the request of such a judge names no read root inside them (GRD-B13 restated for a state root inside the working folder).
2. The run's own records that a judge is meant to read reach it only as the engine already hands them over (the evidence and read roots its request names); nothing a judge reads today for its grade is lost. A test shows the judge request of each launch site before and after.
3. On `claude` the rule is held by the launch: the argv carries the deny rule for each such folder inside the working folder, pinned by the launch-site test (ECC-AC4 extended), and a search from the working folder does not return a file inside it.
4. The live check: one row in the live checks plan for this, run once at the landing as GRD-AC9 is, with the probe of the table above; the row names the Claude Code version it was proven on. If a later version of the tool stops honouring the rule, the executor's preflight says so before any judge launches, or the spec says why that cannot be told.
5. Every other executor that can launch a judge is marked: holds the same rule, or refuses to launch a judge of a run whose state root lies inside its working folder, with a closed reason word before any spend.
6. Step sessions: the spec says whether a step session of a run in place can read the state root today and whether it must; if it must not, the same rule holds for it in this change, and if it needs to, the spec says what and why. No step loses a read it needs.
7. Tests, generic and model-free, each failing at the base: the argv of a judge whose working folder holds the state root, of one whose working folder does not (unchanged), of a re-read and of a calibration judge; a request naming another run's folder as a read root (refused at build time); the step case of criterion 6; the preflight or refusal of criterion 5. No test starts a live model session or pins a fixed change note id.
8. Every changed behaviour has a spec behaviour with an acceptance criterion a test can decide; ids are numbered on with each spec's own prefix; each spec stays within 30,720 bytes and 400 lines.

The fails-on-the-base proof is made at the landing review; no criterion asks a step to run a test at the base.

Version and notes: the integration branch holds the unreleased engine 0.14.0; one note in `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.14.0.json`, next free id read at the run's base, written for a user: a judge of a run in your repository can no longer read other runs' records; its `line` within 25 words and 200 characters.

Verify: the repository's declared commands for the engine (`tempergraph.commands.json`), and `python .github/check-versions.py --base origin/main --head HEAD`.

## Out of scope

Giving a judge more reach (#653); the friction judge's reading folder (#301); what a step may read beyond the state root.

Likely files: `executors/claude.py`, `run/judging.py`, `independence-guard.spec.md`, `executor-claude-code.spec.md`, `live-checks.plan.md`, tests, one change note.

Must not run beside: a run that edits `executors/claude.py` or `run/judging.py` (`ag4`, `i197c`).
