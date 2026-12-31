A thread that a resume moves to the registered package (`resume --use-registered`, TPC-B4) loads that package whole, the files it keeps outside its held content included, such as a workflow's routing rules files, so that a long run can take the fixes landed while it runs instead of being refused with "the rules file is missing" (issues: #753)

Ready (2026-12-31), stream A, ENGINE (generic), `plugins/tempergraph`: every criterion is stated for any workflow and proven with an engine fixture that names none. Small, one run, target 20 USD.

Start note (operator, 2026-12-31; written by an agent, no decision of the owner is quoted except: on 2026-12-31 the owner asked that the engine issues observed in runs and confirmed be fixed; and on 2026-12-30 that what runs use is updated after every landing, which is what a move to the registered package serves). Evidence: thread ag4 (held temperspec 0.11.0+eed5d2bc4fe6, registered 0.11.0+199c0c45d1a3), engine 0.14.0, 2026-12-30: `resume --use-registered` was refused with `code_mode: rules file: the rules file is missing`, although the registered package holds the file. As read from the code (by an agent, not reproduced by a fixture yet, so the plan's first test must reproduce it): `_stage_move` (`run/runner.py`) copies the registered content into a scratch folder through `held.stage` and `_copy` (`package/held.py`) with its `.registered-from` sidecar; `registered_root` (`held.py`) follows the sidecar only when `is_held` is true, and `is_held` also needs the folder's parent to be named `content`, which the scratch folder's is not; the routing rules file lies outside the held content (TPC-B1), so `load_rules` (`run/complexity.py`), called from validation (`model/validate.py`), finds nothing in the scratch copy. If the plan's reproduction shows another cause, the plan says so and fixes that one; the need stays the same. Spec first (`thread-package-content.spec.md`). If a criterion conflicts with an accepted decision record (`a-thread-keeps-the-package-content-it-started-on` among them), the run stops and asks, naming the record. No other stop is expected.

Known to bear on it, read before the plan: issue #753; `plugins/tempergraph/docs/specs/thread-package-content.spec.md` (TPC-B1 to TPC-B6); the decision record `a-thread-keeps-the-package-content-it-started-on.adr.md`; `package/held.py` (`stage`, `_copy`, `is_held`, `registered_root`, `load_held`); `run/runner.py` (`_stage_move` and its caller on resume); `run/complexity.py` (`load_rules`); `model/validate.py` (where the rules file is read); the tests of held content and of moves (search the tests for `use_registered`, `held`, `stage`); the task notes of the earlier fix for the held folder (`plugins/tempergraph/docs/tasks/p1.report.md`).

## Acceptance criteria

1. A resume with `--use-registered` of a thread that holds older content of a workflow whose routing reads a rules file kept outside the held content starts on the registered version: validation reads the registered package's rules file, the resume is not refused, and the thread's record and status name the registered version as the one it now holds (TPC-B3).
2. Whatever a workflow keeps beside its held content and reads at validation or at run time is found for a moved thread exactly as for a thread that started on that version; a test proves it for a rules file and for one other kind of file the package keeps outside its content, if the engine reads any.
3. A move that cannot load the registered package is still refused before any change, with a reason that names what is missing in the registered package, not in a scratch copy, and the thread keeps the content it had (TPC-B2, TPC-B4).
4. A thread that is not moved keeps its content and its engine unchanged (TPC-B2); a held folder is still recognised as held as before.
5. Every changed behaviour has a spec behaviour with an acceptance criterion a test can decide; ids are numbered on with each spec's own prefix; each spec stays within 30,720 bytes and 400 lines; no test depends on a model.

Version and notes: one note in the engine's changelog file of the unreleased version (`src/tempergraph/data/changelog/`, next free id read at the run's base), written for a user: a run moved to the registered workflow version now loads all of it, so the move is no longer refused; its `line` within 25 words and 200 characters.

Verify: the repository's declared commands for the engine (`cd plugins/tempergraph/engine && python -m pytest` on the held-content, move and validation tests, with each file the run adds), `ruff check src tests` and `mypy` there; the full suite runs in CI after the landing.

## Out of scope

When a move is allowed (TPC-B4's conditions), what a moved thread does with its earlier attempts, moving a live thread without a resume, and the engine a thread runs on.

Must not run beside: a run that edits `package/held.py` or the move in `run/runner.py`.

Likely files (under `plugins/tempergraph/engine/` unless noted): `src/tempergraph/package/held.py`, `src/tempergraph/run/runner.py`, a move test, `../docs/specs/thread-package-content.spec.md`, one changelog note.
