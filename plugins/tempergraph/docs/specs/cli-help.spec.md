# CLI help

## Purpose

What the `tempergraph` command line says about itself: the grouped list of verbs, the help text of every verb, argument and option, and the same tree as one JSON document for scripts, agents and the project site's CLI reference. The verbs themselves are in `engine-cli.spec.md`.

## Depends on

- `contracts.spec.md`: the exit codes and what each means (CON-B13)
- `durability-and-resume.spec.md`: what a wait ends with (DUR-B5)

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

WHEN `wait --help` is given THE engine CLI SHALL state the default `--timeout` in seconds and what each of the exit codes 0, 2, 3, 4 and 5 means for a wait as [CON-B13](contracts.spec.md) gives it, including that 5 also means that the timeout passed with the run still alive and that 0 also means, for one thread without `--any`, a new gate verdict ([DUR-B5](durability-and-resume.spec.md)).

- GIVEN `wait --help` WHEN it runs THEN it exits 0 and states 3600 as the default of `--timeout`
- GIVEN `wait --help` WHEN it runs THEN it names the exit codes 0, 2, 3, 4 and 5, each with the meaning the exit-code table gives it, and says that 5 also means the timeout passed with the run still alive

## Acceptance criteria

- CLI-AC17 (CLI-B28): `tempergraph --help` lists every verb of the built CLI once under the four groups, `Operate runs` first and holding `run`, `resume`, `attention`, `status`, `wait`, `events` and `logs`, and `tempergraph help` prints the same text with exit 0
- CLI-AC22 (CLI-B31): Walking the built parser, every verb, sub-verb, argument and option not hidden from help has a non-empty help text, and neither any help text nor the help printed for `tempergraph` or any verb or sub-verb names a behaviour id or a parenthesised spec code
- CLI-AC23 (CLI-B32): `tempergraph help --json` exits 0 and its verbs, sub-verbs, arguments and options at every depth are exactly the built parser's not hidden from help, each verb in its CLI-B28 group
- CLI-AC24 (CLI-B33): The `wait --help` of the built CLI holds the default of `--timeout` as the parser's own default, names each of the exit codes 0, 2, 3, 4 and 5 with the meaning of the exit-code table, says that 5 also means the timeout passed with the run still alive and that 0 also means a new gate verdict for one thread without `--any`, and names no behaviour id
