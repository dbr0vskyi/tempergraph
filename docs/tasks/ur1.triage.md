# Triage: ur1

## Task

`batch-queue/tasks/ur1-a-thread-moved-to-the-registered-package-loads-all-of-it-including-its-rules-files.md`: a resume with `--use-registered` loads the registered package whole, files kept outside the held content included (issue #753), so a move is not refused with "the rules file is missing". The task also asks for one changelog note under `src/tempergraph/data/changelog/` (not a numbered criterion).

## Acceptance criteria

1. A resume with `--use-registered` of a thread that holds older content of a workflow whose routing reads a rules file kept outside the held content starts on the registered version: validation reads the registered package's rules file, the resume is not refused, and the thread's record and status name the registered version as the one it now holds (TPC-B3).
2. Whatever a workflow keeps beside its held content and reads at validation or at run time is found for a moved thread exactly as for a thread that started on that version; a test proves it for a rules file and for one other kind of file the package keeps outside its content, if the engine reads any.
3. A move that cannot load the registered package is still refused before any change, with a reason that names what is missing in the registered package, not in a scratch copy, and the thread keeps the content it had (TPC-B2, TPC-B4).
4. A thread that is not moved keeps its content and its engine unchanged (TPC-B2); a held folder is still recognised as held as before.
5. Every changed behaviour has a spec behaviour with an acceptance criterion a test can decide; ids are numbered on with each spec's own prefix; each spec stays within 30,720 bytes and 400 lines; no test depends on a model.

## Intent

- Goal: a long-running thread can take the fixes landed while it runs, by one `resume --use-registered`, whatever files its workflow keeps outside the held content.
- In scope: the staged copy of a move being read as the registered package for files outside the content (rules file, and any other such file the engine reads); the refusal reason naming the registered package; spec behaviours and criteria for it; an engine-fixture test that names no workflow; one changelog note.
- Out of scope: when a move is allowed (TPC-B4's conditions, MIG-B15 tests); what a moved thread does with earlier attempts; moving a live thread without a resume; which engine a thread runs on.
- Assumptions:
  - A1: the cause is as the task reads it (`is_held` needs a parent named `content`, which the scratch copy lacks, so `registered_root` does not follow the sidecar). If wrong: the fix and the spec wording change to the cause the reproducing test shows; the need stays.
  - A2: the files outside the content that a moved thread reads are read from the registered folder, as ADR `a-thread-keeps-the-package-content-it-started-on.adr.md` (Risks, A1) says for threads that started on that version. If wrong: criterion 2 would need those files held, a change to TPC-B1.
  - A3: a fix to the staging or the held test is covered by the existing record, so no new record is written. If wrong: an owner decision on the record is needed.

## Existing documents

- `plugins/tempergraph/docs/specs/thread-package-content.spec.md`: states the content a thread holds, the version display (TPC-B3), the move (TPC-B4) and its criteria; says nothing of files kept outside the content or of what a move's validation reads
- `plugins/tempergraph/docs/adr/a-thread-keeps-the-package-content-it-started-on.adr.md`: decides that files outside the content stay read from the registered folder; no criterion contradicts it
- `plugins/tempergraph/engine/src/tempergraph/package/held.py`: `stage`, `is_held`, `source_of` and `registered_root` behave as the task reads (staged copy in a folder not under `content`, sidecar followed only when the parent is named `content`)

## Architectural behaviours

- EWB-B1: meets. The fix reads only what the package declares.
- EWB-B2: meets. The fix and its test hold no workflow identifier.
- EWB-B6: meets. The need is met as a general mechanism for any workflow, tested with an engine fixture.

## Uncertainties

- U1 existing behaviour: which kinds of file beside the content does the engine read at validation or run time for a held thread (rules files, check fixtures, calibration cases, improvement target), and which of them a staged copy fails to find? Shapes criterion 2 and which behaviours are written. Route: code
- U2 failures: what does the move's refusal say today when the registered package lacks a file, and where does it name the path (scratch or registered)? Shapes the refusal behaviour of criterion 3. Route: code
- U3 existing behaviour: is the only cause the sidecar test in `is_held`, or does the staged copy fail otherwise (for example `_copy` omitting the rules file, since it copies only the inventory)? Shapes whether the spec says the staged copy is read as the registered package or holds more files. Route: code

## Gaps

- G1 existing behaviour: files a workflow keeps outside its held content are read from the registered folder for a thread, held or moved. Searched `plugins/tempergraph/docs/specs/` for "outside the content", "rules file", "registered_root", "sidecar": only the ADR states it, no spec. Owner spec `plugins/tempergraph/docs/specs/thread-package-content.spec.md`. Findable
- G2 spec update: the validation of a move reads the registered package whole, and a refusal names what is missing in the registered package. TPC-B4 states the move and MIG-B15 its tests, neither states what validation reads or the refusal's wording. Owner spec `plugins/tempergraph/docs/specs/thread-package-content.spec.md`. Findable

## Owner decisions

None

## Route

- Deliver: code
- Route: discovery
