Release notes a person can read, finished: a published body is never replaced silently, a bad content file is reported and not crashed on, and the unreleased versions on trunk carry their written content (continues thread `temperspec/rn1`)

Ready (2026-12-08), small. ENGINE and CI scripts and site, `plugins/tempergraph`, `.github/`, `site/`.

This request CONTINUES the thread `temperspec/rn1` (owner decisions D42 and D43 in `batch-queue/HANDOVER.md`): the run starts from this adjusted request on top of the branch `tg/temperspec/rn1`, head as pushed at the end of that thread. The earlier thread finished its task as written (28.3 USD) and is not landed: its landing review (`/home/dbr0vskyi/tg-runs/drafts/rn1-landing-review.md`) found one blocking defect and two points that keep it from landing. The adjustment was made outside the run by the operator, an agent acting under the owner's mandate (the owner may overrule). Nothing of `rn1` is removed. The earlier thread's cost counts toward this task.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Name the record or spec behaviour that owns the constraint, and say whether its stated reason applies.

## Measured

- `.github/rewrite-release.py` never compares the current body of a release with what it would write and has no refusal or confirmation. When the notes at the tag hold no consistent content, the body falls back to the dense form and `release edit` overwrites. Pointed at `tempergraph--v0.11.0`, `temperspec-tgraph--v0.8.0` or `tempergraph--v0.11.1` it would replace a body written by hand on 2026-12-06. The request of `rn1` said those bodies are kept.
- `site/build.py`: an upgrade step with no `text` is reported by the consistency check, but the build goes on rendering in the same pass and dies with a `KeyError` at `post_body`; a non-object upgrade item dies with an `AttributeError`. This came back from review twice.
- The branch raised the engine to 0.13.0 with a new `0.13.0.json`, although engine 0.12.0 on trunk is not released: a change landing before a release adds its note to the unreleased version's file.
- Trunk merged with the branch fails `.github/check-versions.py --base origin/main --head HEAD`: engine `0.12.0.json` has no `release` object and no `line`/`group` on E0.12.0-1 to E0.12.0-3; temperspec-tgraph `changes/0.9.0.json` has no `release` object and no `line`/`group` on E0.9.0-1. Those notes landed before the rule existed.
- `.claude/rules/site.md` still says the build fails while a release date is missing; the change made it a skip (SBD-B12).
- The skill `release-content` calls `.github/check-versions.py`, which exists only in this repository.

## Acceptance criteria

1. Everything `rn1` required still holds and its tests pass unchanged.
2. The rewrite command never replaces a published release body that it did not itself generate unless the person names that intent in the command; without it, it changes nothing, exits non-zero and says why. Proven by a test with a fake code host holding a hand-written body.
3. A content file the consistency check reports as inconsistent makes the site build print the problem and exit 1, never a traceback, for every inconsistency the check knows. Proven by tests with broken content files, including an upgrade step with no text and an upgrade item that is not an object.
4. The changes of this branch are notes of the unreleased engine 0.12.0 (no version raised), and `.github/check-versions.py --base origin/main --head HEAD` passes on trunk merged with the branch: the notes that landed before the rule (engine E0.12.0-1 to E0.12.0-3, temperspec-tgraph E0.9.0-1) get their short line and group, and both versions get their release content, written from what each note says and nothing more.
5. The rule text of the site and the release-content skill say what is true: a missing release date skips the version; where the repository has no version check script, the skill says the check cannot run there instead of claiming it passed.

Generated files: stamps and `authoring.json` are renewed by the operator at merge. No criterion depends on a step running the verification verb or a command outside `tempergraph.commands.json`.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_release_content.py tests/test_release_content_parity.py tests/test_release_content_skill.py tests/test_release_rewrite.py tests/test_version_places.py -n 0` with each test file the run creates, `python -m pytest site/tests -q` from the repository root, and `ruff check src tests` and `mypy`.

## Proposed design (not binding)

The rewrite command keeps a hidden marker or a digest of the body it generates and refuses when the current body has neither; a `--replace-hand-written` flag overrides. The site build collects problems first and renders only when there are none.

## Out of scope

Rewriting any published release (the command is not run). Package release bodies beyond what criterion 4 needs.

Likely files: `.github/rewrite-release.py`, `site/build.py`, the engine changelog files `0.12.0.json` and the branch's `0.13.0.json`, `plugins/tempergraph/engine/src/tempergraph/constants.py` and the version places, `plugins/temperspec-tgraph/changes/0.9.0.json`, `.claude/rules/site.md`, `plugins/tempergraph/skills/release-content/SKILL.md`, the release tests, `site/tests/test_release_posts.py`.
