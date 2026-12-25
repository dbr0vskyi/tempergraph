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

### RVL-B2 No package for an answer that the thread's files give

WHEN a read verb reads no checkpoint of the thread it is given and prints nothing built from that thread's workflow definition THE engine CLI SHALL load no workflow package for it.

- GIVEN four registered workflows and a thread WHEN `events <thread>` runs THEN no package is loaded
- GIVEN the same workflows and thread WHEN `logs <thread> --kind check` runs THEN no package is loaded
- GIVEN the same thread WHEN `status <thread> --detail` runs THEN the package of its workflow is the only one loaded

### RVL-B3 The graph library only for a checkpoint

WHEN a read verb ends without having read a thread's checkpoint THE engine CLI SHALL have imported no module of the graph library.

- GIVEN a thread WHEN `events <thread>` ends THEN no module of the graph library has been imported
- GIVEN the same thread WHEN `logs <thread> --kind run` ends THEN no module of the graph library has been imported

### RVL-B4 What the catalog knows is complete for any reader

WHEN any code reads the packages known to the catalog (its `broken`, `broken_detail`, `packages` or `compat`) or iterates, counts or lists its workflows THE engine SHALL first load every registered package not yet loaded, so that it sees what it saw before packages loaded on first access; and WHEN two threads ask for one package at once THE engine SHALL load it once.

- GIVEN a registered package that does not load and one that does WHEN a reader asks for the catalog's `broken` before any other access THEN it holds the package that does not load with its reason
- GIVEN the same catalog WHEN `packages` or `compat` is read before any other access THEN each lists the package that loaded
- GIVEN a name that is registered and does not load WHEN the catalog is asked for that name's reason THEN only that package is loaded
- GIVEN a registered package that does not load WHEN its name is asked for and then the registered names are listed THEN the list holds it as it did before
- GIVEN two threads that ask for the same unloaded package WHEN both return THEN the loader ran once and both got the workflow

## Acceptance criteria

- RVL-AC1 (RVL-B1, RVL-B2): On a fixture home folder that registers four fixture workflows, each read verb that takes one thread, run on a thread of one workflow, loads at most that workflow's package, counted by the packages the loader imports, and `events` and `logs` load none, with no measure of seconds
- RVL-AC2 (RVL-B3): A table of the test names, for each read verb that reads no checkpoint, the modules of the graph library it must not have imported when it ends; `events` and `logs` on a fixture thread end with none of them imported
- RVL-AC3 (RVL-B4): On a fixture home folder with one package that loads and one that does not, the first read of `broken`, `packages` and `compat` sees both, asking for one name's reason loads one package, and two threads asking for one package make one load
