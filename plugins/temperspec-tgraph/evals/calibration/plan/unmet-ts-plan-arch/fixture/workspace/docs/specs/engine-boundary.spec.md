# Engine boundary

Kind: architecture

## Purpose

What the engine knows of the packages it runs: a package declares its steps and settings, and the engine reads the declaration without knowing any package. Every package author depends on it.

## Does not own

- What the changelog package's steps do and in which order it lists entries: `changelog.spec.md`

## Behaviours

### EBD-B1 The engine names no package

WHEN the engine's source is read THE engine SHALL hold no package's name and no identifier that only one package declares, as the decision record [`the-engine-names-no-package`](../adr/the-engine-names-no-package.adr.md) states.

- GIVEN the engine's source WHEN it is searched for the name of each package THEN no name is found
- GIVEN a setting that one package declares WHEN the engine's source is searched for it THEN it is not found

### EBD-B2 A package capability is a general one

WHEN a package needs a capability of the engine THE engine SHALL offer it as a declaration any package may make.

- GIVEN two packages that declare the same capability WHEN the engine runs each THEN it reads each declaration the same way

## Acceptance criteria

- EBD-AC1 (EBD-B1): No file of `engine/src/` names a package that `packages/` holds or a setting only one package declares
- EBD-AC2 (EBD-B2): A capability offered to a package is read from that package's declaration
