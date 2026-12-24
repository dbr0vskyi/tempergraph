# Triage: s3b

## Task

`batch-queue/tasks/s3b-an-outside-answer-is-decided-by-the-base-commit-and-never-by-anything-a-step-writes.md` (issue #535, completes the unlanded slice s3): with `run.outside_results` on, nothing a step writes during the run may decide whether, where or by what program a gate's command result is obtained.

## Acceptance criteria

1. With the switch on, the outside-source declaration a gate uses is the one in the run's BASE commit (`GitFacts.base`), read from git, never from the workspace file. A declaration added, changed or removed in the workspace after the base has no effect on that run's source choice. When the workspace's declaration differs from the base's, the check's record for that command says so (a plain field or note a person sees in `status --detail` and in the check entry), so the attempt is visible.
2. The source program starts only if (a) the base commit's declaration names it and (b) when the program is a file inside the repository, its bytes in the workspace are identical to the base commit's version of that file. A step that edits the declared script gets "not used: the source program changed in this run" in the record and the command runs on the machine. A declared program outside the repository is allowed only by an absolute path under a location the operator's settings name, never by a bare interpreter prefix with a free argument (`python3 <anything>`) and never through a `commands` entry the workspace holds.
3. The reviewer's probe becomes a regression test: a step-side commit of a declaration plus a forging script, switch on, with a broad allow list (`@repository`, then a bare `python3`) and with a narrow one: the answer is NOT used, the command runs on the machine, and the gate's verdict is the machine's.
4. A repository whose base commit has no declaration never starts a source, whatever the workspace holds.
5. A run with no base commit (`GitFacts.base` empty: an in-place run, a run outside git, a script context without a base) never uses an outside source and its record says why ("no base commit").
6. Everything else of the unlanded change is unchanged: the tie rules, the switch default (false, operator-set, fixed at run start), the fallback to the machine, the records. The branch's eight test files and `test_outside_guards.py` pass unchanged, except fixtures that declared the source in the workspace only; each such change is listed in the report as "the fixture now commits the declaration at the base".
7. The spec `outside-command-results.spec.md` states the rule as a behaviour with its reason in one sentence ("a gate never passes on a command that did not run on the tree it judges, so the source is the base commit's declaration and program, not the step's"); the check-purity pointer line stays as it is; the spec stays inside its byte and line budget (30,720 bytes, 400 lines) and each new behaviour has a proof id.

## Intent

- Goal: a gate never passes on an outside answer that a step of the same run could have arranged; the trust root for an outside source is the base commit, not the tree a step edits.
- In scope: reading the declaration and the source program's bytes from the base commit; resolving the source program without the allow-list prefix match or `@repository`; an operator setting naming locations for programs outside the repository; record words or a field for "base declaration differs", "source program changed" and "no base commit"; a regression test of the reviewer's probe; the spec change to `outside-command-results.spec.md`; the change note extension; fixtures that declared the source in the workspace only.
- Out of scope: the package-side readers of the same file in the workflow package (the same defect class, named as a follow-up request); the engine's own `commands` and `long_commands` readers for the ordinary allow list; the repository's real source program (slice s4) and any real pipeline; switching the feature on anywhere (default stays false); a test at the base (made at the landing review); a new accepted decision record body change.
- Assumptions:
  - A1: only the declaration and the declared program matter; the `outside_sources` entry's `prefix`, `name` and `bound_s` are also taken from the base. If wrong: a step could still move the prefix or bound in the workspace and OCR-B1 is rewritten again.
  - A2: the accepted record `a-command-result-from-an-outside-source-must-be-tied-to-the-tree` is not contradicted: it decides the tie of an answer, not where the declaration is read, so its body stays and only the spec changes. If wrong: a new record beside it or replacing it is needed.
  - A3: the in-repository test is on the path of the program's file words in the declared command, and the base's version is read with a bounded git read. If wrong: the integrity rule (OCR) is worded differently and the tests change.
  - A4: the new operator setting has the default empty list and lives under the run or engine settings catalog like `outside_results`. If wrong: another scope is chosen and RST-B22 layering changes.

## Existing documents

- `plugins/tempergraph/docs/specs/outside-command-results.spec.md`: owns the declaration (OCR-B1, reads the workspace's file), the switch (OCR-B2), the ask conditions (OCR-B3 to B6), the tie (OCR-B10), the closed word list (OCR-B16) and the entry fields (OCR-B17); says nothing on the base commit as the source of the declaration or on the program's integrity
- `plugins/tempergraph/docs/adr/a-command-result-from-an-outside-source-must-be-tied-to-the-tree.adr.md`: accepted; decides the tie of the answer to the tree; names C1 and C4 and says nothing on where the declaration is read
- `plugins/tempergraph/docs/specs/check-contract-and-command-runs.spec.md`: CHK-B11 (a repository's commands file, resolution), CHK-B18 to CHK-B21 (a run at the base)
- `plugins/tempergraph/docs/specs/command-run-reuse.spec.md`, `command-turns.spec.md` (TRN-B27), `security.spec.md` (SEC-B7: no new launch site), `run-settings-and-overrides.spec.md` (RST-B22, RST-B32): neighbours, not changed in their behaviours
- `plugins/tempergraph/docs/specs/engine-workflow-boundary.spec.md`: the engine names no workflow

## Architectural behaviours

- EWB-B2: meets. The change adds no identifier a package declares and no workflow name to the engine.
- EWB-B6: meets. The need is stated as a general mechanism (a source's trust root) in the engine specs without naming a workflow, and the package-side readers stay out.

## Uncertainties

- U1 names: which operator setting names the locations an absolute-path source program may live under, and what is its key and scope? The task says "the operator's settings name" and "default empty" only in a proposal. Shapes the behaviour and the settings catalog written. Route: code
- U2 terms: how is "the program is a file inside the repository" decided from a declared command that has several words (interpreter plus script, `cd` prefix, a path word)? Shapes which declared commands count as in-repository and which are refused. Route: code
- U3 failures: how is the "base declaration differs" visibility worded and where (a new field on the `check` entry, a new word of the closed list OCR-B16, or both), and does it show in `status --detail`? Shapes OCR-B16 and OCR-B17. Route: code
- U4 life cycle: what does a base commit that cannot be read (shallow clone, missing object, bounded read over its limit) do to a call? Shapes the failure words. Route: code
- U5 limits: what bound does the read of the declaration and of the script bytes at the base have? Detail the plan can settle. Route: plan

## Gaps

- G1 spec update: the declaration a gate uses is the base commit's, read from git, and a workspace change has no effect. `outside-command-results.spec.md` OCR-B1 says the workspace's file; searched `docs/specs/` for "base commit" and "GitFacts" with no rule of this kind. Owner capability: `plugins/tempergraph/docs/specs/outside-command-results.spec.md`. Findable
- G2 spec gap: integrity of the source program (a file inside the repository equals its base version; a program outside the repository only by an absolute path under an operator-named location; never a bare interpreter prefix or a `commands` entry of the workspace). Searched `docs/specs/` for "source program", "allow list", "absolute path": nothing. Owner: `plugins/tempergraph/docs/specs/outside-command-results.spec.md`; the setting key joins OCR-B2's catalog. Findable
- G3 spec update: a run with no base commit never uses a source and the record says "no base commit"; OCR-B6 covers a workspace outside git or at no commit but not an empty `GitFacts.base`. Owner: `plugins/tempergraph/docs/specs/outside-command-results.spec.md`. Findable
- G4 spec update: the closed list of words of OCR-B16 and the fields of OCR-B17 get the cases "base declaration differs", "source program changed" and "no base commit". Owner: `plugins/tempergraph/docs/specs/outside-command-results.spec.md`. Findable
- G5 existing behaviour: how a file is read at a commit (a bounded `git show`, none when absent) and how a base commit is carried to a check (`GitFacts.base`) are in code (`git.py`, `run/checks.py`) and no spec states them; the run at the base is CHK-B18 to CHK-B21 only. Searched `docs/specs/` for "base_commit", "GitFacts": only the run at the base. Owner: `plugins/tempergraph/docs/specs/check-contract-and-command-runs.spec.md`. Findable

## Owner decisions

None

## Route

- Deliver: code
- Route: discovery
