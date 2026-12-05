# unread_components

## 1. Overview

A script, with no model session, gives the writing session of setup one line for each component folder whose reading session left no finding, or `none`, as [parallel reading](parallel-reading.spec.md) PRL-B17 states.

Part of the [overview](overview.spec.md). It runs after [read_component](read-component.spec.md) and before [setup](setup.spec.md), and states no rule of its own.

## 6. Acceptance criteria

None: the unit has no gate criteria. `tests/test_parallel_reading.py` covers the script.
