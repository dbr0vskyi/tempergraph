# Triage: rel1

## Task

`batch-queue/tasks/rel1-releases-follow-tags.md` (issue #276): a plugin version that CI tags on `main` gets its GitHub Release with the version's change notes, and an engine tag starts the PyPI publish behind one approval, without a person doing the rest.

## Acceptance criteria

1. When CI tags a plugin version on `main`, a GitHub Release for that tag exists when the job ends, with no step by a person: its title and body have the form of the existing releases, built from that version's change notes as the tagged commit holds them; it is neither a draft nor a prerelease.
2. After the job, the release the repository shows as "Latest" is the release of the newest engine version; a release of another plugin, or of an older engine version, never takes that mark.
3. A re-run of the job, and a run for a tag that already has a release, creates no second release and changes no title, body or mark of an existing release; a tag on `main`'s history that has no release yet gets one on the next run.
4. A tag whose change notes are missing, unreadable or without an entry gets no release, the job fails and names the tag and the file, and the other plugins' releases are still created; a refusal by the code host fails the job the same way and is never passed over silently.
5. When an engine tag is created, the publish of that engine version to PyPI starts by itself through the repository's trusted-publishing workflow, and waits for one approval by the owner before anything is uploaded: the publish job runs in a protected environment (`pypi`) and uploads nothing before the approval. A tag of another plugin starts no publish; a version PyPI already holds is not a failure of the job; the manual start stays possible.

## Intent

- Goal: every released plugin version on `main` is findable as a GitHub Release, and every engine version reaches PyPI, without someone remembering to do it by hand.
- In scope: creating the release for each tag without one (title, body, no draft or prerelease, "Latest" only on the newest engine release); idempotent re-runs; failure reporting; starting the engine publish from the tag job with the `pypi` environment as the approval point; the spec text for the release form; `CONTRIBUTING.md` "Version tags"; tests of the script and of the workflow files.
- Out of scope: editing the 20 existing releases; `released_at` (#15); the site's release list; the other "Wanted" points of #276; publishing the engine versions PyPI skipped (0.8.0, 0.8.1, 0.9.0); setting the protection rule of `pypi` (repository settings, owner); creating, moving or deleting tags.
- Assumptions:
  - A1: the release body form is the one the task describes (commit line, notes path, `### <Kind>` sections in the fixed order, entry lines `- **<id>** <subject>: <note>`). If wrong: the generator and its spec behaviour are rewritten.
  - A2: the code host's own token with `contents: write` on the tag job suffices to create releases. If wrong: a new secret is needed, which VTG-B22 forbids, and a decision follows.
  - A3: a tag of an older history commit with no release gets its release from the notes at that tag's commit, not at the head. If wrong: bodies differ from the task's "at the tagged commit".
  - A4: the publish start is a `workflow_call` or dispatch from the tag job, since a tag pushed with the built-in token starts no push workflow. If wrong: the trigger choice changes, with the same criteria.

## Existing documents

- `plugins/tempergraph/docs/specs/version-tags.spec.md`: owns the tag, the script and the tag job (VTG-B1 to VTG-B25, VTG-AC1 to VTG-AC18); says nothing about releases or the publish. VTG-B20 and VTG-B21 (write access on the tag job only), VTG-B22 (built-in token only) and VTG-B25 (tag jobs one at a time) bear on the change.
- `plugins/tempergraph/docs/specs/version-metadata.spec.md` (VER-B21, VER-B29): where change notes live and what makes them empty; the release body reads the same files.
- `.github/workflows/publish-pypi.yml`: manual trigger only; no spec or decision record covers it (searched for "publish-pypi", "trusted publishing").
- `CONTRIBUTING.md` "Version tags", "Where change notes live".

No marked architectural spec is listed in the capability list, so there is no `Architectural behaviours` section. No accepted decision record on tags, releases or PyPI publishing was found that a criterion contradicts.

## Uncertainties

- U1 side effects: criterion 3's "changes no mark of an existing release" against criterion 2's "Latest": when a newer engine release is created, the previous Latest loses the mark by the host's own rule. Shapes whether the job sets the mark only when it creates the newest engine release, or also repairs it. Route: docs
- U2 failures: when a later engine tag has no release because its notes fail, does the "Latest" mark stay on the older engine release, and does an older missing engine tag created later ever take the mark? Shapes the rule for the mark (criteria 2, 3). Route: code
- U3 actors: which event starts the publish (a call from the tag job, a dispatch, a release event), and how the version to upload is passed in. Shapes the behaviours and the permission split (`id-token: write` on the publish job only). Route: code
- U4 failures: how "a version PyPI already holds is not a failure of the job" is detected (pre-check against PyPI, or the upload's skip-existing). Shapes the behaviour in the publish workflow. Route: source
- U5 life cycle: whether the publish starts for an engine tag that already exists and was never published (0.8.0, 0.8.1, 0.9.0) on a re-run. The task says "when an engine tag is created" and puts publishing the skipped ones out of scope. Shapes whether re-runs trigger publishes. Route: code
- U6 existing behaviour: the tag script's exit code and ordering when a release fails after the tag was pushed (VTG-B10 and VTG-B11 speak of failed plugins). Shapes whether the release failure is a plugin failure of the script or a separate step. Route: code
- U7 data: how the release body's "Kind" sections handle a kind outside the five listed, and an entry with no note. Detail the plan can settle with the 20 existing bodies. Route: plan
- U8 limits: the number of releases created in one run and the order (oldest first so that Latest ends right). Detail. Route: plan

## Gaps

- G1 spec gap: creating the GitHub Release of a version tag (existence, title, body form, not draft, not prerelease, built from the notes at the tagged commit), and the failure rule for unreadable notes and refusals. Owner: `version-tags.spec.md` (the tag script and tag job are its capability). Searched `plugins/tempergraph/docs/specs/` for "release", "gh release", "Latest": no behaviour on GitHub Releases. Findable
- G2 spec gap: the "Latest" mark belongs to the newest engine release only. Owner: `version-tags.spec.md`. Searched for "Latest", "latest": nothing. Findable
- G3 spec gap: idempotence of releases (no second release, no edit of an existing one, a missing one is created on the next run). Owner: `version-tags.spec.md`. Searched for "release" and "idempot": only tag idempotence (VTG-B3, VTG-B12). Findable
- G4 spec gap: starting the engine PyPI publish from the tag job behind the approval of the protected environment, no start for other plugins, tolerance of a version PyPI holds, manual start kept. Owner: `version-tags.spec.md` (the tag job is the starter); no spec covers the publish workflow. Searched for "publish-pypi", "trusted publishing", "pypi": none. Findable
- G5 spec update: VTG-B20 to VTG-B22 and VTG-AC15, VTG-AC16 state the tag job's access and token; the release creation and the publish call may add permissions to the same job or the publish job (`id-token: write` only on the publish job). `version-tags.spec.md` states the tag job only. Findable
- G6 spec gap: the `pypi` approval is a repository setting that no file or test proves. Owner: `version-tags.spec.md`. The criterion depends on a setting; whether the spec states it or only the workflow file's environment name is open. Owner decision

## Owner decisions

- G6: Should the spec state the approval (required reviewers on `pypi`) as a behaviour, given that only the workflow file's use of the environment can be tested?
  - Options: a) State only that the publish job runs in the environment `pypi` and uploads in no step before it (testable from the file); the reviewers rule is named in `CONTRIBUTING.md` and the code report; b) State the reviewers rule as a behaviour with no test that proves it
  - Default: a
  - If wrong: the spec either lacks the rule the owner wants written, or holds a behaviour no check can prove

## Route

- Deliver: code
- Route: discovery
