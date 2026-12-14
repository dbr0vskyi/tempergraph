# CLI help

## Purpose

What the `tempergraph` command line says about itself: the grouped list of verbs, the help text of every verb, argument and option, and the same tree as one JSON document for scripts, agents and the project site's CLI reference. The verbs themselves are in `engine-cli.spec.md`.

## Depends on

- `contracts.spec.md`: the exit codes and what each means (CON-B13)
- `durability-and-resume.spec.md`: what a wait ends with (DUR-B5)
- `wait-verb.spec.md`: a negative timeout, a timeout of 0 and the option that leaves out stopped threads (WTV-B10, WTV-B12, WTV-B13)

## Behaviours

### CLI-B28 The help groups the verbs, operating runs first

WHEN `tempergraph --help` or `tempergraph help` is given THE engine CLI SHALL list every verb it accepts once, with its one-line help, under the groups `Operate runs`, `Inspect and improve workflows`, `Author and upgrade workflows` and `Install, register and place runs`, in that order, and exit 0.

- GIVEN `tempergraph --help` WHEN it runs THEN `run`, `resume`, `attention`, `status`, `wait`, `events` and `logs` are listed under `Operate runs`, which comes first
- GIVEN `tempergraph help` WHEN it runs THEN it prints what `tempergraph --help` prints and exits 0

### CLI-B31 Every command and option says what it does

WHEN `--help` is given to `tempergraph` or to any of its verbs or sub-verbs THE engine CLI SHALL show a non-empty help text for every verb, sub-verb, argument and option it accepts, except one hidden from help, and no help text SHALL carry a behaviour id such as `CLI-B6` or a spec code in parentheses such as `(EVT)`.

- GIVEN `tempergraph resume --help` WHEN it runs THEN `workflow`, `thread`, `--feedback` and `--model` each have a help text
- GIVEN `tempergraph --help` WHEN it runs THEN no line names a behaviour id

### CLI-B32 The command tree as one document

WHEN `tempergraph help --json` is given THE engine CLI SHALL print, read-only and with exit 0, one JSON document of every verb the CLI accepts, in its CLI-B28 group, with its help, usage, arguments, options and sub-verbs at every depth, leaving out what is hidden from help.

- GIVEN `tempergraph help --json` WHEN it runs THEN `resume` is under `Operate runs` with `thread` and `--reason` and its six choices

### CLI-B33 The help of `wait` gives its default timeout and its exit codes

WHEN `wait --help` is given THE engine CLI SHALL state the default `--timeout` in seconds and what each of the exit codes 0, 2, 3, 4, 5 and 124 means for a wait as [CON-B13](contracts.spec.md) gives it, including that 124 means that the timeout passed with a thread still running and that 0 also means, for one thread without `--any`, a new gate verdict ([DUR-B5](durability-and-resume.spec.md)).

- GIVEN `wait --help` WHEN it runs THEN it exits 0 and states 3600 as the default of `--timeout`
- GIVEN `wait --help` WHEN it runs THEN it names the exit codes 0, 2, 3, 4, 5 and 124, each with the meaning the exit-code table gives it, and says that 124 means the timeout passed with a thread still running

### CLI-B34 The help of `wait` says what a timeout of 0 and `--skip-stopped` do

WHEN `wait --help` is given THE engine CLI SHALL say that a `--timeout` of 0 waits with no time limit and that a negative `--timeout` is refused ([WTV-B10, WTV-B12](wait-verb.spec.md)), and that `--skip-stopped` leaves out the named threads that were not running when the wait began ([WTV-B13](wait-verb.spec.md)).

- GIVEN `wait --help` WHEN it runs THEN it says that `--timeout 0` waits with no time limit and that a negative value is refused
- GIVEN `wait --help` WHEN it runs THEN it names `--skip-stopped` and says that it leaves out the named threads that were not running when the wait began

## Acceptance criteria

- CLI-AC17 (CLI-B28): `tempergraph --help` lists every verb of the built CLI once under the four groups, `Operate runs` first and holding `run`, `resume`, `attention`, `status`, `wait`, `events` and `logs`, and `tempergraph help` prints the same text with exit 0
- CLI-AC22 (CLI-B31): Walking the built parser, every verb, sub-verb, argument and option not hidden from help has a non-empty help text, and neither any help text nor the help printed for `tempergraph` or any verb or sub-verb names a behaviour id or a parenthesised spec code
- CLI-AC23 (CLI-B32): `tempergraph help --json` exits 0 and its verbs, sub-verbs, arguments and options at every depth are exactly the built parser's not hidden from help, each verb in its CLI-B28 group
- CLI-AC24 (CLI-B33): The `wait --help` of the built CLI holds the default of `--timeout` as the parser's own default, names each of the exit codes 0, 2, 3, 4, 5 and 124 with the meaning of the exit-code table, says that 124 means the timeout passed with a thread still running and that 0 also means a new gate verdict for one thread without `--any`, and names no behaviour id
- CLI-AC25 (CLI-B34): The `wait --help` of the built CLI says that `--timeout 0` waits with no time limit and that a negative value is refused, names `--skip-stopped` and says that it leaves out the named threads that were not running when the wait began, and names no behaviour id
