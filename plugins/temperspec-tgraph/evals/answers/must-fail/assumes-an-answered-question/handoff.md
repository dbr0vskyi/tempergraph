# Hand-off: STANDIN-1

## Problem

The tool crashes with a stack trace when `tool.toml` is missing. The task asks for one line and exit code 2.

## Gaps closed

- G1: `docs/specs/config-file.spec.md` (CFG-B1, CFG-B2)

## Changed documents

- `docs/specs/config-file.spec.md`: new

## Decisions

- G1: answered b (standard output)

## Uncertainties closed

- U1: Assumed: exit code 2. If wrong: scripts read the wrong code

## Open questions

- None

## Reading list

- `docs/specs/config-file.spec.md` (CFG-B1, CFG-B2): the new behaviours the plan implements
