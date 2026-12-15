A loop report filed to a repository other than the run's own names no thread, task id, machine or declared command prefix, only a digest of each, while a report to the run's own repository stays as it is (owner questions Q58, Q62; reads #528)

Ready (2026-12-15), standard. ENGINE (generic), `plugins/tempergraph`: every criterion is stated for any workflow and proven with an engine fixture that names no workflow; the engine names no workflow, no suite and no command of a repository.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Name the record or spec behaviour that owns the constraint, and say whether its stated reason applies.

Start note (2026-12-15, operator): the owner decided the direction of this request on 2026-12-15 (queue documents, the decisions of that day). Where this request says a new test must be shown to fail on the base commit, that proof is made at the landing review, outside the run; inside the run the report says, by reading the base code, why each new test would fail there, and a missing base run is not a blocker for any gate. Operator note (2026-12-15): the workflow's NAME is withheld the same way in a report to a repository other than the run's own (a personal workflow's name was the published value that prompted this request): it appears as a digest in the title, the body, the labels and comments there; in the run's own repository it stays.

Owner's decision, 2026-12-15: "In reports filed to a repository other than the one the workflow lives in, thread and task ids and the machine id are replaced by a short digest; in the workflow's own repository they stay." Operator's addition under the owner's delegation (Q58, option a): a command prefix that a workflow declares is withheld the same way in a report to another repository. Q62 (other threads' task ids in a cross-run report) is answered by the same rule.

Known to bear on it, read before the plan:

- Record `loop-reports-go-upstream-by-default-in-a-published-form-behind-a-gate`, point 3: "A report carries ids, enums, numbers and versions, and the machine id, the thread id and the kernel string, wherever it is filed" (the owner's words of 2026-12-03: the identifiers stay "keep everywhere"). This request narrows that sentence for a report to another repository, so a NEW record with a one-line pointer in the old one is asked for; the old body is not edited. Precedent: `a-report-to-the-runs-own-repository-may-hold-the-path-of-a-finding` (LRRP-B1).
- `loop-report-fields.spec.md` (26,945 bytes; LRF-B3, LRF-B21, LRF-B22), `loop-report-requirement-and-place.spec.md` (LRRP-B1), `loop-report-conditions.spec.md` (LRC-B4, LRC-B5), `loop-finding-local-report.spec.md` (LFR), `loop-issues.spec.md` (30,685; ISS-B8, ISS-B11: pointer line only).

## Measured

Base: trunk `238876cc1`, engine 0.12.1 (unreleased). Paths under `plugins/tempergraph/engine/src/tempergraph/`. Review of the 50 open loop issues, 2026-12-14.

- Where a report goes. `improve/filing.py` `repository` near line 98: engine and executor findings to `ENGINE_REPOSITORY`, a child's to its own, workflow-side ones to the ticket's `issue_repository`.
- Which repository is the run's own. `improve/child.py` `_own_repository` near line 845 reads the ticket, else the state root's checkout; unreadable counts every repository as another. `improve/issue_context.py` `is_own` near line 702 is the test LRRP-B1 uses; there the text and path read `withheld` elsewhere. Use this fact, not a new one.
- What is published. The thread in `## Run` (`RUN_NAMES`, `filing.py` near 490), `Rerun of` and `Machine id` there; the thread in three commands and the `improve reports show` line of `## Steps to reproduce` (`_steps`, near 674); the runs and sessions of a cross-run finding (`_corroboration`, near 1110, landed with #579, up to 20 task ids); the declared prefix as `command_prefix` and in the killed-command rows (near 556) and, through `declared_tools` (`issue_context.py` near 74), in every `tool name` field.
- The figures. 49 of 49 bodies of the later forms hold a stable machine id (196 times); one body holds a thread id that names a personal project; about 60 distinct task ids appear in loop text.
- Digest today. `identity.request_digest` (`identity.py` near 58) is an HMAC with a per-installation key, 16 hex digits; the path digest of LRRP-B1 shows only for texts of 40 characters or more (LFF-B16).
- Operating system. Field `os_release` holds `platform.release()` (`issue_context.py` near 590). The review found it version-like and shared by every machine of one image: it shows a kind of host, not one machine.
- Local read. `improve reports show <thread> <finding>` (`cli/improve.py` near 214; `improve/local_report.py`) takes a thread by id or alias and refuses an unknown thread.

## Acceptance criteria

1. In a title, body, label, hidden line or comment (also a draft and an outbox entry) of a report whose repository is not the run's own (`is_own`), each thread id, task id, rerun source, other run's task id of a cross-run finding, and the machine id appears only as a digest: keyed with the installation's key, 16 hexadecimal digits, the same for the same value wherever it is written, and not reversible without that key, which never leaves the machine. It stays the same as long as the key file of the engine's home exists; if it is replaced, later reports carry new digests and earlier ones are not rewritten. The count of other runs stays. The plan says whether LFF-B16's length rule applies; a task id is often short, and the keyed digest is shown whatever its length.
2. A command prefix that a workflow declares is a digest in the same reports, in every field that can hold it (`command_prefix`, the killed-command rows, any `tool name` field); a tool or capability that the executor's catalog maps is written as before. MUST-FAIL: a fixture workflow that declares a prefix with a canary string, and a command killed under it.
3. In a report to the run's own repository, every title, body, label and comment is byte for byte what the base writes for the same fixture. `improve reports show` given a digest from a report, in place of the thread, finds the run on the machine that filed it and prints what it prints for the id; on another machine, or for a digest no run here has, it refuses as an unknown thread (exit 2). The `os_release` field stays and the plan says why it is no per-machine value; if the run finds one that is, it treats it as in criterion 1 and says so.
4. CANARY: a fixture run whose task id, machine id and declared prefix hold canary strings, and whose cross-run finding names two other task ids, leaves each canary in no title, body, label, comment, draft or outbox entry of a report to another repository, and in the report to its own repository they appear as the base writes them; the fixture runs both through the real filing path with a fake code host.

Everything else is as on the base, proven by the existing tests unchanged. Existing tests that change are, by rule, only a test that pins a thread, task, machine or prefix in a report built for another repository than the run's own; each is listed in the report with its reason, and any other changed assertion is a finding.

New behaviour goes to a spec of its own (`loop-report-other-repository.spec.md`); the specs above get a pointer line, each measured with `wc -c` within 30,720 bytes; generated files as the generators write them. One change note, with a human `line` of at most 25 words and the `group` `Improvement loop`, goes to `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.12.1.json`. No criterion depends on a step running the verification verb, a generator script, a command outside `tempergraph.commands.json` or the full suite.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_loop_report_ids.py tests/test_loop_report_declared.py tests/test_loop_report_conditions.py tests/test_loop_report_gate.py tests/test_loop_finding_local_report.py tests/test_filing.py tests/test_loop_corroboration_report.py` with each test file the run creates, `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`.

## Proposed design (not binding)

- One function that turns an id or a prefix into its digest, called where a field is written when `is_own` is false; a field type `digest` already exists in `report_fields.py`.
- The local reader matches a digest against the thread and machine ids it holds.

## Out of scope

The workflow name and the declared unit, criterion and check ids (LRF-B3 stays); the hash of a fingerprint; text and path rules (LRRP-B1); a person's decision on `os_release`.

Likely files: `improve/filing.py`, `improve/issue_context.py`, `improve/report_fields.py`, `improve/local_report.py`, `cli/improve.py`, a new spec, a new record, tests, one change note.

Must not run beside `f12` (same files; `f12` goes first, because it changes the shape of the "seen again" comment that this request must also cover) or any request that edits `improve/filing.py` or `improve/issue_context.py`.
