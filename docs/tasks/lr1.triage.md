# Triage: lr1

## Task

`batch-queue/tasks/lr1-the-engine-says-per-loop-filed-finding-whether-a-fix-was-recorded-and-whether-it-was-seen-again.md`: one read verb says, per finding the loop filed, whether a fix was recorded, how many runs finished since and whether it was seen again; `report --loop` derives precision, effect and time to fix from that.

## Acceptance criteria

1. For each fingerprint that the loop filed an issue for (a row `issue_filed` in some `loop.jsonl` of the state root), a read verb of the engine prints, with `--json` as well as text, one record per fingerprint holding: the workflow, the fingerprint, the issue (repository and number), the time it was first seen and first filed, the number of sightings and of threads that saw it, and a state of the finding that is one of a closed list of words that includes at least "no fix recorded", "fix recorded" and "seen again after the fix". Proven with fixture state roots (findings and `loop.jsonl` rows written as the engine writes them) with no code host built, no network and no credential: the verb is run with the code host unreachable and prints the same.
2. A fix can be recorded for a fingerprint, so that the verb of criterion 1 shows it: the record holds when it was recorded and what it names (a commit hash, or a workflow version, or both), and no free text. The way it is recorded is chosen by the run (a verb that a person or an agent calls, or the engine reading the closed state of the issue at a pass it already makes, or another way) and is stated in the plan; whichever is chosen, a record is made only by a verb or pass that is named as writing (CLI-B8 stands), the same fix recorded twice is one record, a fix recorded for a fingerprint no finding of the state root holds is refused with the state root unchanged, and a value that is not a commit hash or a version string of the engine's own forms is refused with the state root unchanged and no echo of the value.
3. For a finding with a fix recorded, the verb states how many real runs of that workflow finished after the fix was recorded (counted as `improve rates` counts a real run, CRV-B1, and by the time the fix was recorded; a run that ended before it is not counted) and whether the fingerprint was seen again in them, with the count of sightings and the threads. Proven with a fixture of runs before and after the record, a fixture where none of the later runs saw it, one where one did, and one with no later run (the verb prints "no run since", not zero rates).
4. A finding seen again after a recorded fix is shown by the verb as a recurrence with the number of sightings after the fix. What the filing rules do with it stays as today (ISS-B3 to ISS-B5, SAC-B1 to SAC-B10, HLF-B1 to HLF-B13): proven by the existing tests of those rules unchanged, and by a fixture in which a finding seen after a recorded fix files, comments, is held or is muted exactly as it does with no record, with the same results in `loop.jsonl`.
5. `report --loop` derives, per workflow and over its window, from criteria 1 to 3: precision (findings with a fix recorded over findings filed, with both counts), effect (of the fixes that have at least N runs of the workflow finished since, the share after which the fingerprint was not seen again in the first N of those runs, with the count of fixes in the denominator and the count not seen again; N is a parameter of the engine's catalog printed with its provenance as the other figure parameters are, IMD-B23), and the median days from the filing to the fix (with the count of fixes it is over). A figure whose window is not full prints "not enough runs" with the counts it has and no rate: effect for a fix with fewer than N runs since, and a median over no fix. A figure is never printed as zero for what is not known. The lines that print "not derived" for precision and time to fix are replaced by the figures; what still needs a code host (held after release, estimated saving) stays printed as not derived with its reason (IMD-B22). The JSON document keeps `schema_version` and adds the fields; no existing field is removed.
6. The reading and the report are pure reads: run with a fixture state root and compared by content hash before and after, the verb of criterion 1 and `report --loop` leave every file unchanged, build no code host and start no session (CLI-B8). Only what criterion 2 names as writing writes.
7. Privacy: what criterion 2 keeps, and what the verb and the report print, hold only ids, enums, numbers, commit hashes, repository paths, tool names and versions. Proven with the canary the existing withholding tests plant (`tests/test_report_withheld.py`, `tests/test_loop_text_matrix.py`): no canary in the record, in the text or in the JSON; and nothing of this change is sent to a code host or to another repository (the verbs and the report call no host adapter, which a fixture host that raises on any call proves).
8. Every criterion is proven through the public verbs (the CLI entries `improve <verb>` and `report --loop`, and the verb or pass of criterion 2) with fixture state roots, never against a live code host, and the engine fixture names no workflow, unit or criterion of a package.

## Intent

- Goal: after a loop-filed finding gets a fix, an operator can say from one engine verb, with no code host, whether the fix was recorded, how many runs came after it and whether the finding came back, and the loop report's precision, effect and time to fix are real figures.
- In scope: a record of a fix per fingerprint and the one write path that makes it; a read verb that joins findings, `loop.jsonl` and fix records per fingerprint; runs-since and recurrence counting; the three figures in `report --loop` (text and JSON) with one catalog parameter N; spec updates for them; fixtures; one change note.
- Out of scope: any change to what is filed, held, muted or commented (ISS, SAC, HLF stand); any read of the code host or `improve/codehost.py`; publishing, closing or editing issues; new fields in filed issues or comments; held after release and estimated saving (stay not derived); any workflow package; a package version bump.
- Assumptions:
  - A1: one fix record per fingerprint is enough, and a later different fix for the same fingerprint is a new record that restarts the run count. If wrong: criteria 3 and 5 need a rule for several fixes and the spec gains behaviours.
  - A2: "findings filed" for precision counts fingerprints with an `issue_filed` row in the window. If wrong: precision's denominator changes.
  - A3: "window" of `report --loop` is the one IMD-B22 already uses. If wrong: the figures need their own window rule.
  - A4: the plan's size fallback (moving precision and median to a follow-up) applies only if the plan shows the size does not fit. If wrong: the figures of criterion 5 are cut.

## Existing documents

- `plugins/tempergraph/docs/specs/improvement-data.spec.md`: IMD-B9 names issue states `fixed`, `noise`, `stale` with no store; IMD-B22 and IMD-B3 define precision as `fixed` over `fixed` plus `noise` and time to fix as first finding of a cluster to merge, both from code-host state, and IMD-B22 prints them as not derived without it; IMD-B23 holds parameters with provenance. Criterion 5 defines them differently.
- `plugins/tempergraph/docs/specs/cause-rates-by-version.spec.md`: CRV-B1 real runs only, CRV-B2 version of a segment, CRV-B7 too few runs; counting by cluster, not fingerprint.
- `plugins/tempergraph/docs/specs/loop-held-findings.spec.md`: HLF-B8 to HLF-B13, the held list and what takes a finding off it (a read-only listing).
- `plugins/tempergraph/docs/specs/loop-issues.spec.md` and `plugins/tempergraph/docs/specs/loop-seen-again-comment.spec.md`: what a filing does with a closed or open issue; they stay as they are.
- `plugins/tempergraph/docs/specs/engine-cli.spec.md`: CLI-B8 read-only verbs write nothing.
- `plugins/tempergraph/docs/specs/engine-workflow-boundary.spec.md`: the engine names no workflow.
- Search of the specs for "fix recorded", "recorded fix", "improve fixed", "seen again after": only `tool-surface-audit.spec.md` and `session-contract.spec.md` match, on other meanings.

## Architectural behaviours

- EWB-B2: meets. The verb, the record and the fixtures hold no identifier a package declares.
- EWB-B6: meets. The need is stated as a mechanism for any workflow, with an engine fixture that names none.

## Uncertainties

- U1 names: what are the verb of criterion 1, the verb or pass that records a fix, and the closed list of state words? The task leaves them to the run. Shapes the behaviours and the help text. Route: code
- U2 data: where and in what form is a fix record kept, and does a second different fix for one fingerprint replace, append or refuse? Shapes the data behaviours and criterion 3's "after the fix was recorded". Route: code
- U3 terms: "finished after the fix was recorded" counts a run by its end time against the record time, but a record may be made long after the commit; is that the intended basis? Shapes what runs since means. Route: docs
- U4 existing behaviour: IMD-B22 and IMD-B3 define precision (fixed over fixed plus noise), time to fix (cluster first finding to merge) and keep `fixed`/`noise` states; criterion 5 defines precision as fixes over filed and time as filing to fix. Shapes which IMD behaviours are rewritten. Route: docs
- U5 limits: the default of N and of the window of the effect figure, and whether the window is the report's own. Shapes the parameter record and the effect behaviour. Route: code
- U6 data: first seen and sightings come from finding files across machines or only this machine; a finding row of a thread outside the window or a rerun (`rerun_of`) may count twice. Shapes the sighting counts of criteria 1 and 3. Route: code
- U7 failures: what the verb prints for a fingerprint with an `issue_filed` row but no finding rows on this machine, and for an unreadable record. Detail for the plan. Route: plan

## Gaps

- G1 spec gap: a fix recorded per fingerprint, with a verb that writes it, idempotence and refusals without echo. Owning spec: `plugins/tempergraph/docs/specs/improvement-data.spec.md` (IMD-B9 names the state, nothing builds it). Searched the specs for "fix recorded", "improve fixed", "fix of a fingerprint": nothing. Findable
- G2 spec gap: the per-fingerprint view of a filed finding (issue, first seen, first filed, sightings, threads, state words). Owning spec: `plugins/tempergraph/docs/specs/loop-held-findings.spec.md` is the nearest, but it covers held findings only; owner is `improvement-data.spec.md` or a new spec decided in discovery. Searched `docs/specs/` for "per fingerprint", "filed finding": nothing. Findable
- G3 spec gap: runs since a fix and recurrence after it, counted as real runs. Owning spec: `plugins/tempergraph/docs/specs/cause-rates-by-version.spec.md` (CRV-B1 defines the real run). Searched for "runs since", "no run since": nothing. Findable
- G4 spec update: precision, effect and median days to fix in `report --loop`, and the "not enough runs" print. `plugins/tempergraph/docs/specs/improvement-data.spec.md` IMD-B22 and IMD-B3 state them with other definitions and as not derived. Findable
- G5 spec update: the catalog parameter N with provenance. `improvement-data.spec.md` IMD-B23 states the rule; the parameter itself is not listed. Findable
- G6 existing behaviour: `improve rates` scan of real runs and `report --loop` as read-only, in `improve/rates.py` and `improve/loop_report.py`. Read-only is covered by CLI-B8 and the real-run rule by CRV-B1. Covered by CLI-B8 and CLI-AC1
- G7 existing behaviour: the filing rules stay unchanged when a fix is recorded (ISS-B3 to ISS-B5, SAC, HLF). Searched the specs for a rule that a record of fix state changes no filing result: nothing. Findable

## Owner decisions

None

## Route

- Deliver: code
- Route: discovery
