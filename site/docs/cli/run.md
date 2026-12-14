## Check, then start

`--check` spends nothing. It prints one JSON status: `ok`, `needs` (questions to answer first), `error` (refusals and how to fix them) or `broken` (the workflow did not load). Run the same command without it to start.

```sh
tempergraph run <workflow> --check [--input key=value …] <request…>
tempergraph run <workflow> [--input key=value …] <request…>
tempergraph run <workflow> 'the request' --pause-before <step>   # stop before a step, with nothing spent on it
```

`--dry-run` is not a preview: every step still runs and spends. Only the issue filer stays quiet.

A run that ends with exit 3 (paused), exit 4 (stopped) or exit 5 (spent budget or infrastructure failure) prints the stop document, as `why` prints it, after the resume command and before the reads that explain it (`next` with `--json`; none at exit 4), and holds it as `stop` with `--json`. Every exit code is in the [CLI reference](index.md#exit-codes); answering a pause is in [Running workflows](../running-workflows#answer-a-pause).
