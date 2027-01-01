# Triage: sf1

## Task

`batch-queue/tasks/sf1-the-setup-fallback-check-reads-the-reason-under-not-covered-however-the-sentence-is-capitalised.md` (issue #761): the setup step's `ts-set-fallback` check tests a case-sensitive substring of the whole note, so a correctly capitalised sentence under Not covered fails.

## Acceptance criteria

1. `ts-set-fallback` passes a setup note whose Not covered section states the scope reason, whatever the letter case of the sentence and however it is broken over lines; other words in the same sentence do not hide it.
2. `ts-set-fallback` fails a note that states the reason only outside Not covered, and a note that does not state it, with a fix text that a step following it word for word passes.
3. The spec behaviour that owns `ts-set-fallback` says where the reason is written and how the check reads it, with an acceptance criterion a test can decide.
4. Every other check of the package that compares a fixed sentence or phrase of a step's note with a case-sensitive or whole-document substring is listed in the code report with its place; each one whose fix text a step could follow and still fail is fixed the same way in this run, with a test; each one left as it is gets a reason in the report.
5. Tests, model-free, each failing at the base: a note with the reason capitalised at the start of a Not covered bullet (passes); the reason only in another section (fails); no reason (fails); one case for each check fixed under criterion 4.
6. Every changed behaviour has a spec behaviour with an acceptance criterion a test can decide; ids are numbered on with each spec's own prefix; each spec stays within 30,720 bytes and 400 lines; no test only searches a document's text.

## Intent

- Goal: a setup step that follows the check's own fix text passes the check, and the package has no other check whose fix text leads a step to a sentence the check rejects.
- In scope: `ts-set-fallback` reading the reason under Not covered, case-insensitively and across line breaks; a fix text that passes when followed; the behaviour and criterion in the owning spec; an inventory of the package's other fixed-phrase checks and fixes for those a step could follow and still fail; tests; one changes-file note.
- Out of scope: what setup specifies; the scope modes; the wording of `routing.NAMES_NONE`; the engine.
- Assumptions:
  - A1: the owning spec is `plugins/temperspec-tgraph/docs/specs/setup.spec.md`, whose ts-set-fallback criterion has no `B` behaviour (earlier layout). If wrong: the behaviour is written in another spec and the row moves.
  - A2: "however the sentence is capitalised" means a case-insensitive match after whitespace is collapsed; the reason text itself is not changed. If wrong: the match rule in the spec changes.
  - A3: the Not covered section is found by the same section reader the other setup checks use (`fmt.sections`, case-insensitive heading). If wrong: the check needs its own reader.

## Existing documents

- `plugins/temperspec-tgraph/docs/specs/setup.spec.md`: read; in the earlier layout, it defines criterion `ts-set-fallback` ("the setup note says that the request named none") with no behaviour id and no statement of where the reason is written or how it is read.
- `plugins/temperspec-tgraph/docs/specs/list-components.spec.md`: read via search only for the scope reason; it covers the scope `list_components` writes.
- `.claude/rules/temperspec/task-notes.rule.md`: read; the setup note has a `Not covered` section.
- `plugins/temperspec-tgraph/workflow/temperspec/checks.py` lines 922-963: read; `_setup_scope` tests `str(scope["reason"]) in " ".join(note.split())` over the whole note, and the fix says "write under Not covered that {reason}".

## Architectural behaviours

- PNT-B1: meets. The change names no repository's documents in the package's prompts, checks or fixtures.

## Uncertainties

- U1 existing behaviour: which other checks of the package compare a fixed phrase of a step's note with a case-sensitive or whole-document substring, and which of them have a fix text a step could follow and still fail? Shapes how many behaviours and tests are written (criteria 4 and 5). Route: code
- U2 failures: what counts as "states the reason" when other words surround it in the bullet, or when the reason is split over lines by a wrap? Shapes the match rule written in the spec. Route: code
- U3 data: which heading text is the Not covered section (case, trailing words), and what is read when the section is missing? Detail, settled by the section reader. Route: plan

## Gaps

- G1 spec update: where the fallback reason is written and how the check reads it (section, case, line breaks). `setup.spec.md` states only that the note says the request named none, with no behaviour id. Searched `plugins/temperspec-tgraph/docs/specs/` for "ts-set-fallback", "named none", "Not covered": only `setup.spec.md` and `list-components.spec.md`. Findable
- G2 existing behaviour: a step's note phrase is matched by case-sensitive or whole-document substring in other checks of the package, in no spec. Owner spec: `setup.spec.md` for the setup checks, and the spec of each other check found. Searched `checks.py` for `in " ".join(...split())` and `in note`/`in text` comparisons: only line 947 found by that search, so the wider reading belongs to discovery. Findable

## Owner decisions

None

## Route

- Deliver: code
- Route: discovery
