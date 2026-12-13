# Hand-off: n3b

## Problem

The cause-analysis session of the improvement loop works in the live package folder, so it can open the package's `evals/` (calibration cases and labels), and a case text could reach the analysis record and, through it, the cause file the proposer reads. `improve propose --patch` reads no caller and hard-codes the person's path, so a patch from an agent can change `evals/` or weaken a gate. The documents now state that a session of the analysis is given no file of `evals/` and no case text and leaves `evals/` untouched, and that a patch from a caller the engine does not classify `person` is recorded under the proposer's author and meets its refusals.

## Gaps closed

- G1: `plugins/tempergraph/docs/specs/proposal-case-isolation.spec.md` (PCI-B5, PCI-B6, PCI-AC5, PCI-AC6); a pointer scenario under CAN-B5 in `plugins/tempergraph/docs/specs/cause-analysis.spec.md` (CAN-B5 says only that the tools work in the package folder)
- G2: `plugins/tempergraph/docs/specs/proposal-case-isolation.spec.md` (PCI-B7, PCI-B8, PCI-AC7, PCI-AC8, PCI-AC9); `plugins/tempergraph/docs/specs/improvement-proposals.spec.md` is not edited (see Decisions)

## Uncertainties closed

- U1: Assumed: a patch from a caller that is no person is recorded under the author `proposer`, so PCI-B1 and PRP-B2 refuse it as a proposer's patch is refused, and it is `drafted` when it breaks none; it is not refused with exit 2 before any record (PCI-B7). The criterion makes the run choose, and no file and no owner answer settles it. Why this reading: (1) the criterion lists "the rules of the proposer", `evals_touched` and weakening, and says a weakening patch from an agent "is refused as for a proposer", which only a recorded proposal under the proposer's rules carries; (2) it changes least of what exists: `record` already keys `evals_touched` on the authors `proposer` and `loop` (`plugins/tempergraph/engine/src/tempergraph/improve/proposals.py`, lines 599-601) and `weakening` on any author but `person` (lines 631-632), so no author value and no rule of `record` is added, and an agent's patch that touches no case and weakens nothing stays `drafted` as today; (3) it has the shape of a label from a caller that is no person, which is recorded as a proposal and not refused (`plugins/tempergraph/engine/src/tempergraph/cli/improve.py`, lines 440-460; LPC-B1). Cost of the reading: the record's author names the rule set and not the writer, and a `tools`-class patch from a non-person is `review_only` as a proposer's is (`proposals.py`, lines 641-642). If wrong: PCI-B7 is replaced by a rule that refuses the call with exit 2 before any record, PCI-AC7 and PCI-AC8 change to an exit code and no record
- U2: Answered: the session's folder is the live package folder and the cause file reads only the record. `analyse` takes `spec.package_root` (`plugins/tempergraph/engine/src/tempergraph/improve/analysis.py`, lines 465-468) and passes it to `ask`, which sets it as `workdir` with the tools `read`, `search` and `list` and the read roots of the engine source (engine-side clusters) and the judgement-file folders, none of them under `evals/` (lines 401-421, 478-489); no copy is made, so the session opens `evals/`. `_covered` skips `evals`, `.git` and `__pycache__` (lines 342-349) and `_guarded` keeps, compares and restores only the covered files (lines 352-388), so a change under `evals/` is neither seen nor put back. The prompt holds the cluster's facts, findings, runs, kept observations and judgement files and no case text of its own (lines 321-339). `cause_offer` writes one `cause.md` of scrubbed, `^`-marked lines from the newest `recorded` record's cause, place, class, confidence, sub-causes and candidates (`plugins/tempergraph/engine/src/tempergraph/improve/proposer_brief.py`, lines 40-97); anything of a case in it would come from the session's reply fields. PCI-B5 states what the session is given; PCI-B6 states that `evals/` is left as it is

## Changed documents

- `plugins/tempergraph/docs/specs/proposal-case-isolation.spec.md`: PCI-B5 to PCI-B8 and PCI-AC5 to PCI-AC9 added; Purpose, `Depends on` and `Does not own` extended
- `plugins/tempergraph/docs/specs/cause-analysis.spec.md`: one scenario under CAN-B5 that points to PCI-B5, and the `Depends on` row it needs
- `plugins/tempergraph/docs/specs/README.md`: the one index line of the PCI spec says what the spec owns now (the file asks that each spec's line is kept there)
- `docs/tasks/n3b.handoff.md`: this note

## Decisions

- None of the triage note: its `Owner decisions` section holds `None`, and the run has no owner answer
- The triage note's A1 to A3 are taken as written. For A2 the spec states the folder the session is given and that the live `evals/` stays in place; it names no copy, so any mechanism that leaves the live `evals/` readable and unchanged meets it
- A non-person's patch is recorded under the author `proposer` (U1); PRP-B13 is unchanged and holds no new author value
- `--relayed` on `improve propose --patch` is accepted and changes no kind (PCI-B7), and is not refused with `relay_not_applicable` (PRV-B14). The criterion says it is "not a way to the person's path" because no phrase of PRV-B24 names this verb, which is a relay that is read and names nothing; PRV-B14's refusal is stated for calls that decide nothing, and `improve outbox send` and `clear` already take the option and ignore it (`plugins/tempergraph/engine/src/tempergraph/cli/improve.py`, lines 224, 228, 850-857). If wrong: the third scenario of PCI-B7 and the last case of PCI-AC7 become exit 2 `relay_not_applicable` with nothing written
- No decision record is written: no gap row is `decision needed`, and the reasons of U1 are above; the Purpose of the PCI spec states the outcome
- The two accepted records `plugins/tempergraph/docs/adr/classify-callers-by-the-strongest-signal.adr.md` and `plugins/tempergraph/docs/adr/calibration-cases-split-tune-and-holdout.adr.md` were read and gain no pointer line and no replacement: B7 and B8 keep the first (a declaration lowers trust only, a refusal fails toward refusal, `--caller person` from a marked agent is refused), and B5 keeps the second (a case is consumed when shown to someone editing a gate; the analysis edits none and is shown none)
- `plugins/tempergraph/docs/specs/caller-provenance.spec.md` is not edited: PRV-B12, PRV-B13 and PRV-B18 hold for any verb that reads the caller and PCI-B7 and PCI-B8 link them, and a pointer back would list a user of that spec (`documents.rule.md`, rule 2); PRV-B24 names two verbs and is unchanged
- `plugins/tempergraph/docs/specs/improvement-proposals.spec.md` is not edited, as in n3: it has 199 bytes free, PRP-B4 says what `--patch` records for a person's patch and claims no other caller's, PRP-B13 lists the authors and holds with PCI-B7, and an edit to the file puts the six decision-record pairs of its Purpose and PRP-B15 into the check's leads (`ts-dis-adrpair`), none of which this task touches; one pointer scenario would have cost the whole free space

## Architectural behaviours

- EWB-B2: met. The new behaviours and criteria name no package, workflow, setting or unit of any package, and the fixtures they ask for take a package name of their own (the fixture builder takes a name, `plugins/tempergraph/engine/tests/fixtures/packages.py`, line 125)
- EWB-B6: met. The need is stated as two mechanisms every package gets by having an `evals/` folder, what a session of the loop is given of it and what a caller that is no person may patch, with no declaration of one workflow

## Inferred behaviours

- PCI-B8, second scenario (`--caller scheduler` exits 2 with `caller_reserved`): the criterion names only the conflict case (d); read in `plugins/tempergraph/engine/src/tempergraph/provenance.py` (lines 78-79) and stated by the scenario of PRV-B18
- PCI-AC8, a person's weakening patch is `drafted`: the criterion asks only that an agent's is refused; the boundary is PRP-B2 (second scenario), read in `proposals.py` (lines 631-632, 639-640)
- PCI-B7, a patch that breaks no rule stays `drafted` under the author `proposer` (the Purpose says it is kept): read in `proposals.py` (lines 595-644: `record` ends `drafted` when no refusal fires)
- PCI-B6, "whatever state its record holds": criterion 1 asks for a failed session and one that changes the package; a `recorded` or `no_cause_found` analysis is the same rule, read in `analysis.py` (lines 450-503: no step of `analyse` writes under `evals/`)

## Open questions

- None

## Left to the plan

- U3 (Detail): "no case is shown to it" and "the record holds no marker" are read by a marker string in the cases and a stand-in session that lists and opens every file of its folder and repeats what it opened in its reply; a case text that reaches the record another way is not measured. PCI-B5 states what the engine adds (no file under `evals/` in the folder, no text of one in the prompt)
- The existing tests that change, each listed in the code report with its reason (criterion 3). One is found: `plugins/tempergraph/engine/tests/test_cause_analysis.py` line 370 (`assert req.workdir == pkg`), which pins the live package folder, with its `evals/` (lines 338-340), as the session's folder. No existing `--patch` test changes: both drive the command through `cli(...)`, whose default signals are a person at a terminal (`plugins/tempergraph/engine/tests/test_cli.py`, lines 33-49; `plugins/tempergraph/engine/tests/test_proposal_case_isolation.py`, lines 351-368; `plugins/tempergraph/engine/tests/test_proposal_literal_check.py`, lines 204-225)
- Lines 374-386 of the same test: a stand-in rewrites the live package and the live `evals/` through its own path, and the test expects `changed_package`, the put-back of the live package files and the live `evals/` as the stand-in left it; these existing assertions hold only while the live package stays guarded (CAN-B6, CAN-B30), so the plan keeps that guard or says why not
- Whether a change a session makes to a file of the folder it was given is also refused `changed_package`: CAN-B6 reads the package's digest and no criterion asks; the live package is out of its reach either way
- A folder for the session that cannot be made (no space, no right to write): the session must not fall back to the live folder; whether the verb refuses before any session, as a zero cap does, or records `session_failed` is the plan's
- The place and life of that folder: CAN-B22 lets the verb write under `improve/analyses/` only, the existing `before` copy is removed after each session (test lines 395-396), and a re-ask is a second session; one folder for each session or one for the verb
- What that folder leaves out: `.git` and caches (the copy `apply_patch` makes for a patch leaves them out, `proposals.py` lines 524-535), and a link inside the package that points into `evals/` or outside the package, through which case text would reach the session; PCI-B5 says only "every file of the package except those under `evals/`"
- "Under `evals/`" is the package's top-level `evals/` folder as PCI-B1 and PCI-B2 read it, not a deeper folder of that name
- A `file:` citation under `evals/` (CAN-B8): `judge_reply` checks ids against the live package (`analysis.py` lines 217-235, 255-297), so an id for a file the session was not given still holds; a place or candidate file under `evals/` (CAN-B12) likewise; no criterion asks, so the plan decides whether they fail
- Two analyses of one package at once, and an analysis while a trial or a run reads `evals/`: each session has a folder of its own and the live `evals/` is only read; the second scenario of PCI-B6 is the case
- The caller options on a call without `--patch`: the proposer's drafting is as on the base (criterion 3), so whether the options are read or ignored there is the plan's; PCI-B7 and PCI-B8 state `--patch` only
- The text a refused call shows: whether the line of a non-person's `evals_touched` or `weakening` refusal says that the caller's kind is the reason, and that the `caller_conflict` message names `--relayed` (PRV-B5; `provenance.py` lines 95-97) though `--relayed` carries no patch of this verb
- Whether the proposal record keeps the caller block (PRV-B16) of a non-person's patch so a reader can tell it from a proposer session's, as the record `classify-callers-by-the-strongest-signal` says of every mutating call; PRV-B17 lists no proposal record and no criterion asks, so no behaviour is written
- A `tools`-class patch from a non-person is `review_only` as a proposer's is (`proposals.py` lines 641-642); no criterion states it
- How fixture (e) gets a terminal in a subprocess (a pseudo terminal) and a person in an IDE terminal (`CLAUDECODE=1` without the child marker, PRV-B3), which stays a person; the nearest fixture of a child process that calls the real command is in `plugins/tempergraph/engine/tests/test_label_proposals.py` (lines 442-535)
- Proposals an agent recorded through `--patch` before this change stay as recorded under the author `person`; no migration
- The guide `plugins/tempergraph/docs/guides/improving-workflows.guide.md` (lines 127-136) describes `improve propose` and `improve analyse` and stays true; whether to say there that the analysis session is given no file of `evals/` and that `--patch` from a caller that is no person is held to the proposer's rules is the plan's (the guides stay true to the CLI)
- The one change note in `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.12.0.json` (group `Improvement loop`, a `line` of at most 25 words, `proof` PCI-AC5 to PCI-AC9), in the shape of the PCI note at lines 1020-1041
- MUST-FAIL proof: criteria 1 and 2 ask the report to say how each new test fails on the base, which the run may show by running that one test file on the base commit
- EWB-B2: the new fixtures take a package name of their own (`minimal_package(parent, name=...)`); the neighbouring tests type the name of a shipped package (`plugins/tempergraph/engine/tests/test_proposals.py` line 29, `test_cause_analysis_cli.py` line 24)

## Reach

- `plugins/tempergraph/engine/src/tempergraph/improve/proposer_brief.py` (lines 35-97): `cause_offer` builds the cause file from the record's fields only and reads nothing of `evals/`; it is the path by which a case text in a record reaches the proposer
- `plugins/tempergraph/engine/src/tempergraph/improve/proposals.py` (lines 524-547, 569-644): `apply_patch` is an existing package copy that leaves out `.git` and `__pycache__`; `package_digest` leaves out `evals/`; `record` keys the three author rules and is shared with `propose` (line 759 onward)
- `plugins/tempergraph/engine/src/tempergraph/cli/main.py` (lines 365-373, 456-470): `_caller_options` adds the four options and `Env.caller` classifies once per call and raises a `UsageError` (exit 2) for a refused classification; `improve outbox` and `evals label` already use them (`cli/improve.py` lines 224, 228, 440-442, 850-857)
- `plugins/tempergraph/engine/src/tempergraph/provenance.py` (lines 65-115, 161-190): `classify` gives the kind and raises `caller_reserved` and `caller_conflict`; `decide` gives `decided_by` and the relay and is not called for this verb
- `plugins/tempergraph/engine/tests/test_cause_analysis_cli.py` (lines 40-64) and `plugins/tempergraph/engine/tests/test_gate_judgement_files.py` (lines 110-120, 267-290): other tests that drive `improve analyse` with a package folder; neither asserts the session's folder (searched for `workdir`)

## Reading list

- `plugins/tempergraph/docs/specs/proposal-case-isolation.spec.md` (PCI-B1 to PCI-B8, PCI-AC1 to PCI-AC9): the behaviours the plan implements and tests
- `plugins/tempergraph/docs/specs/cause-analysis.spec.md` (CAN-B5, CAN-B6, CAN-B16, CAN-B22, CAN-B30, CAN-AC3): the session, its put-back, the re-ask and the folder the verb may write
- `plugins/tempergraph/docs/specs/caller-provenance.spec.md` (PRV-B5, PRV-B12, PRV-B13, PRV-B14, PRV-B18, PRV-B24, PRV-B27): the classification the call reads and the phrases of a relay
- `plugins/tempergraph/docs/specs/improvement-proposals.spec.md` (PRP-B2, PRP-B4, PRP-B13, PRP-B16): the author, weakening and the refusals; 199 bytes free, so it is not edited
- `plugins/tempergraph/docs/specs/proposer-brief.spec.md` (PBR-B2, PBR-B3): the cause file the proposer is offered
- `plugins/tempergraph/docs/specs/judge-calibration.spec.md` (JCL-B4, JCL-B9, JCL-B11): the cases of a gate, `tune` and `holdout`
- `plugins/tempergraph/docs/specs/engine-workflow-boundary.spec.md` (EWB-B2, EWB-B6): the fixtures and the engine name no workflow
- `plugins/tempergraph/docs/adr/classify-callers-by-the-strongest-signal.adr.md` (Decision, Consequences): a declaration lowers trust only and a refusal fails toward refusal
- `plugins/tempergraph/docs/adr/calibration-cases-split-tune-and-holdout.adr.md` (Decision, Consequences): why a case shown to an editor is consumed, and that reading outside the tools cannot be enforced
- `plugins/tempergraph/engine/src/tempergraph/improve/analysis.py` (lines 205-235, 255-297, 321-339, 342-388, 401-442, 450-503): the citation check, the prompt, the guard and the folder the session is given
- `plugins/tempergraph/engine/src/tempergraph/improve/proposer_brief.py` (lines 35-97): what the cause file holds
- `plugins/tempergraph/engine/src/tempergraph/improve/proposals.py` (lines 524-547, 569-644, 759-875): the copy, the digest, `record` and the proposer
- `plugins/tempergraph/engine/src/tempergraph/cli/improve.py` (lines 16-20, 171-178, 224-228, 437-460, 716-735, 850-857): the `propose` parser and handler, and the verbs that read the caller
- `plugins/tempergraph/engine/src/tempergraph/cli/main.py` (lines 365-373, 456-470): the caller options and `Env.caller`
- `plugins/tempergraph/engine/src/tempergraph/provenance.py` (lines 65-115, 144-190): `classify`, the relay window and `decide`
- `plugins/tempergraph/engine/tests/test_cause_analysis.py` (lines 318-396): the world fixture and the test that pins the session's folder
- `plugins/tempergraph/engine/tests/test_cause_analysis_cli.py` (lines 40-90): the command-level fixture of `improve analyse`
- `plugins/tempergraph/engine/tests/test_proposal_case_isolation.py` (lines 20-35, 152-181, 351-368): helpers for reviewed `holdout` cases and the command-level `--patch` test that must pass unchanged
- `plugins/tempergraph/engine/tests/test_label_proposals.py` (lines 442-535): the fixture that runs the real command in a child process with a host marker
- `plugins/tempergraph/engine/tests/test_cli.py` (lines 33-49): the `cli` helper and its default person signals
- `plugins/tempergraph/engine/tests/test_proposals.py` (lines 29-56, 243-255): the cluster, the package fixture and the patch builder
- `plugins/tempergraph/engine/tests/fixtures/packages.py` (lines 125-135): `minimal_package` and its name argument
- `plugins/tempergraph/engine/tests/test_proposal_literal_check.py` (lines 204-225): the other test that drives `--patch` through the command
- `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.12.0.json` (lines 1020-1041): the shape of the one change note
- `plugins/tempergraph/docs/guides/improving-workflows.guide.md` (lines 120-140): the guide text that describes the two verbs
- `plugins/tempergraph/docs/specs/README.md` (line 42): the index line of the PCI spec
