# Read verb loading

## Purpose

What a read verb loads before it answers: the workflow packages and the graph library. A read answers from the files of the thread it reads, so what it costs is what its answer needs, and not what is registered on the machine or installed beside it. This spec owns which packages a read loads and when it imports the graph library; which verbs are read-only is [CLI-B8](engine-cli.spec.md).

## Depends on

- `engine-cli.spec.md`: the read-only verbs (CLI-B8)
- `workflow-package.spec.md`: loading a package (PKG-B15)
- Outside: LangGraph, the graph library the engine runs workflows on

## Does not own

- How a package is loaded, and when it is refused: `workflow-package.spec.md`
- What a read of every thread opens for a finished thread: `local-observability-store.spec.md`

## Behaviours

### RVL-B1 One thread, at most its own package

WHEN a read verb ([CLI-B8](engine-cli.spec.md)) is given a selector that names one thread THE engine CLI SHALL load no workflow package ([PKG-B15](workflow-package.spec.md)) other than the package of that thread's workflow.

- GIVEN four registered workflows and a thread of one of them WHEN `status <thread>` runs THEN the package of that workflow is the only one loaded
- GIVEN the same workflows and a thread named by its alias WHEN `why <thread>` runs THEN the package of that thread's workflow is the only one loaded

### RVL-B2 A package only where the answer needs it

WHEN a read verb answers for a thread from that thread's run log and files, reads no checkpoint and builds nothing from the thread's workflow definition, THE engine CLI SHALL load no workflow package for it.

- GIVEN four registered workflows and a thread WHEN `events <thread>` or `logs <thread> --kind run` runs THEN no package is loaded
- GIVEN the same thread WHEN `status <thread> --detail` runs THEN the package of its workflow is loaded, because the detail document is built from the workflow's definition

### RVL-B3 The graph library only for a checkpoint

WHEN a read verb ends without having read a thread's checkpoint THE engine CLI SHALL have imported no module of the graph library.

- GIVEN a thread WHEN `events <thread>` or `logs <thread>` ends THEN no module of the graph library has been imported
- GIVEN the same thread WHEN `status <thread>` ends THEN the graph library has been imported, because the verb read the thread's checkpoint

## Acceptance criteria

- RVL-AC1 (RVL-B1, RVL-B2): On a fixture home folder that registers four fixture workflows, each read verb that takes one thread, run on a thread of one workflow, loads at most that workflow's package, counted by the packages the loader imports, and `events` and `logs` load none, with no measure of seconds
- RVL-AC2 (RVL-B3): A table of the test names, for each read verb, the modules of the graph library it must not have imported when it ends without reading a checkpoint; `events` and `logs` on a fixture thread end with none of them imported, and `status` and `why` on it end with the library imported
