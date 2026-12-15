A workflow package states the lowest engine version it works with, and an engine older than that refuses to register or run it before any spend, naming both versions and the command that updates the engine (found at the 0.12.0 release: `temperspec` 0.9.x needs engine 0.12.0 and declared no minimum; the wheel half is `k3`)

Ready (2026-12-15), standard. ENGINE (generic), `plugins/tempergraph`: every criterion is stated for any workflow and proven with an engine fixture that names no workflow; the engine names no workflow, no suite and no command of a repository.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Name the record or spec behaviour that owns the constraint, and say whether its stated reason applies.

Start note (2026-12-15, operator): the owner decided the direction of this request on 2026-12-15 (queue documents, the decisions of that day). Where this request says a new test must be shown to fail on the base commit, that proof is made at the landing review, outside the run; inside the run the report says, by reading the base code, why each new test would fail there, and a missing base run is not a blocker for any gate.

Owner decision (2026-12-15). A package states the lowest engine version it works with; an engine older than that refuses to register or run it, before any spend, with a message naming both versions and the command that updates the engine; `update --check` and the registered-workflows listing show the mismatch; a package that states nothing behaves as today; the three workflow packages of this repository state theirs.

Known to bear on it, read before the plan:

- `workflow-package.spec.md` (30,715 bytes of 30,720): PKG-B13 (the fields of `tempergraph.json`; "warn `manifest-field-unknown` on any other field"), PKG-B6 (`workflow_api`, `workflow_api_newer`: "update the engine"), PKG-B15. `engine-update.spec.md` (26,439): UPD-B6 (`update --check` is read-only), UPD-B7, UPD-B23 (a pin), UPD-B24 (`workflows`), UPD-B26, UPD-B27. `version-metadata.spec.md` (30,705): VER-B8, VER-B9. The accepted record `registered-workflows-are-reinstalled-and-pinned-never-lost` (a pin keeps a workflow running on an older engine) is not changed.

## Measured

Base: trunk `238876cc1`, engine 0.12.1 (unreleased). Paths under `plugins/tempergraph/engine/src/tempergraph/`.

- Nothing states a minimum engine. `workflow_api` is an integer interface level, not a version (`constants.py` near line 13, `package/loader.py` `_interface` near line 107). `engine_pin` in the registry (`package/registry.py` near lines 120 and 289) is the engine a workflow keeps working on after an update broke it, not a requirement. `plugin.json` `dependencies` names the plugin `tempergraph`, no version; `stamp.json` records the engine last verified on, a record and not a requirement.
- The engine manifest is read in `package/manifest.py` (near lines 195 to 240): a field it does not know is a warning (`manifest-field-unknown`, near line 227). So an engine that does not know a new field loads the package; the engines before the one that adds it cannot refuse on it. This limit is the engine's own and must be stated in the spec; the only refusal an older engine already has is a `workflow_api` above its own.
- `load_package` (`package/loader.py` near line 152) raises `PackageNotLoaded(code, message, remedy)`; `workflows register` and `reconcile` turn it into `not_loaded` with a reason (`package/registry.py` near lines 105 to 125), and `run` refuses a `not_loaded` workflow before any session (`cli/main.py` near lines 488 and 762). `workflows list` prints state and reason (`cli/workflows.py` near line 44); `update --check` prints a line of kind `workflow` for each entry (`install/update.py` `_workflow_lines`, near line 210). `package/changelog.py` `semver` (near line 38) compares versions.
- The need is real: the change notes of the engine show the overlay of a check's `run` (E0.12.0-48) and the thread's adjustment (E0.12.0-49) first in 0.12.0; the package `temperspec-tgraph` (version 0.9.1) calls both (`workflow/temperspec/checks.py` near lines 1973 and 3288). `doc-refresh-tgraph` and `release-notes-tgraph` (version 0.1.1) call neither.

## Acceptance criteria

1. A package whose engine manifest states a lowest engine version above the running engine's is refused by `workflows register` (exit 2, nothing written), shown `not_loaded` with a reason of its own by `reconcile`, and refused by `run` and `run --check` before any session or spend. The message names both versions and the command that updates the engine. Proven with a fixture package that states a version above `ENGINE_VERSION` and one at it, driven through those verbs; the one at the running version loads. A package that states nothing loads as on the base. Must-fail: on the base the first package registers and runs.
2. `workflows list` (text and `--json`) shows the mismatch for a registered package that states a higher version than the running engine, and `update --check` (text and `--json`) shows it in the package's `workflow` line with the states "the update gives the engine this package needs" (the target engine is at or above the stated version) and "the update does not" (it is below), read-only as UPD-B6 says. A registered package that is pinned to an older engine (UPD-B23) keeps its pin and its running there.
3. The three packages of this repository state their lowest engine in `tempergraph.json`: `temperspec-tgraph` the first engine release that holds both the overlay and the adjustment, read from the engine's change notes (0.12.0 on trunk, to be confirmed by the run from `data/changelog/*.json`); `doc-refresh-tgraph` and `release-notes-tgraph` the lowest release the run can show they work with from the engine calls they make and the change notes (a version it cannot show is not guessed: it states the release their stamp names and says so in the report). A test reads each manifest through the engine's manifest reader and checks the stated version is at most the engine's.
4. The spec states the field, its refusal, its listing and the limit that an engine from before the field only warns; the spec that owns PKG-B13 gets at most a pointer, and the rule goes to a spec of its own (budgets below). Everything else is as on the base: a package without the field, the pin (UPD-B7, UPD-B23), `workflow_api` refusals, the stamp, `update --check` for packages that state nothing, proven by the existing tests unchanged.

Existing tests change by one rule: a test changes only where it counts the fields of `tempergraph.json` the engine accepts or the keys of a `workflow` line of `update --check` and a new key is the whole reason; each is named in the report, and any other changed assertion is a finding. Each new test carries its spec behaviour id and drives the verbs named above over a real fixture.

The specs stay within 30,720 bytes (`wc -c`): `workflow-package.spec.md` has 5 free, so a pointer in PKG-B13 needs the run to move an untouched clause to another spec as earlier landings did (named in the report); `version-metadata.spec.md` has 15 free. Generated files stay as the generators write them. One change note, with a human `line` of at most 25 words and a `group` already in use (`Authoring`), goes in `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.12.1.json`. Each package gets its own note in its `changes/` folder. No criterion depends on a step running the verification verb, a generator script, a command outside `tempergraph.commands.json` or the full suite.

Verify: `cd plugins/tempergraph/engine && python -m pytest tests/test_package.py tests/test_registry.py tests/test_update.py tests/test_workflow_packages.py` (add each new test file), `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`.

## Proposed design (not binding)

- One optional field of `tempergraph.json`, for example `min_engine` (a three-part version), read by `read_manifests`; a `PackageNotLoaded("engine_too_old", ..., remedy="update the engine (`tempergraph update`)")` beside `_interface`; the registry's existing `not_loaded` path shows it.

## Out of scope

- Raising `workflow_api` so engines that predate the field also refuse (an owner question: it is a breaking interface change); a version range or an upper bound; the plugin marketplace's own `dependencies` versions.
- How an engine is updated (`update`), and the PyPI distribution (`k3`).

Likely files: `package/manifest.py`, `package/loader.py`, `package/registry.py`, `cli/workflows.py`, `install/update.py`, the manifests of the three packages and their change notes, `docs/specs/workflow-package.spec.md` (pointer), a new spec, tests beside them, one change note.

Must not run beside a request that edits `package/manifest.py`, `package/loader.py`, `package/registry.py`, `install/update.py` or `workflow-package.spec.md`.
