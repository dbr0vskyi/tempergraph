# The engine names no package

## Context

The engine runs packages that others write. A name of one package in the engine couples every release of the engine to that package.

## Current state

The engine reads each package's declaration.

## Forces

- F1: a package author must not wait for an engine release
- F2: the engine's tests must not break when a package is renamed

## Options considered

### Option 1: the engine names no package

A need of one package becomes a declaration any package may make.

### Option 2: the engine special-cases a package

Faster for one package, and every rename breaks the engine.

## Decision

Option 1. The engine's source holds no package's name and no identifier only one package declares; a need of one package is met by a general declaration.

## Decision rationale

F1 and F2 both hold only with option 1.

## Consequences

- A package's need is written in the package's docs first.

## Revisit when

- A second engine is written that serves one package only
