"""A stand-in for the `agy` tool: it replays recorded streams and starts nothing else (EAG-AC24).

It is never the real tool and holds no credential. What it does is set by environment names the test gives:

- `STANDIN_AGY_STREAM`: a fixture file whose lines it prints, leaving out the `EXIT=`, `STDERR first line:`,
  `STDERR structured line:` and `NOTE:` lines (the structured line is the tool's `AGY_ERROR:` line, printed to
  standard error after the first error line; a `NOTE:` line is a meta line and is printed nowhere); its exit code is
  the file's `EXIT=` line unless `STANDIN_AGY_EXIT` says another. A fixture such as `s15` that records no `EXIT=`
  line exits 0 unless `STANDIN_AGY_EXIT` says another (the test gives the code).
- `STANDIN_AGY_LOG`: a file it writes one JSON record to, holding its argv, working folder, the prompt it read on
  standard input and the names of its environment.
- `STANDIN_AGY_TOUCH`: a path (relative to its working folder) it writes a file to before it answers.
- `STANDIN_AGY_APPEND`: a path (relative to its working folder) it appends a line to before it answers.
- `STANDIN_AGY_HANG`: seconds it sleeps after the first line of the stream, before it prints the rest.
- `STANDIN_AGY_MODELS`: a file whose text `models` prints; `STANDIN_AGY_SIGNED_OUT=1` makes `models` fail.
- `STANDIN_AGY_VERSION`: the version `--version` prints (default `1.6.0`).
"""

from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path


def stream_lines(path: Path) -> tuple[list[str], int, str | None, str | None]:
    lines: list[str] = []
    code = 0
    err: str | None = None
    structured: str | None = None
    for raw in path.read_text(encoding="utf-8").split("\n"):
        if raw.startswith("EXIT="):
            code = int(raw[5:])
        elif raw.startswith("STDERR first line:"):
            err = raw[len("STDERR first line:"):].strip()
        elif raw.startswith("STDERR structured line:"):
            structured = raw[len("STDERR structured line:"):].strip()
        elif raw.startswith("NOTE:"):
            continue
        elif raw:
            lines.append(raw)
    return lines, code, err, structured


def main(argv: list[str]) -> int:
    args = argv[1:]
    if args == ["--version"]:
        print(f"agy {os.environ.get('STANDIN_AGY_VERSION', '1.6.0')}")
        return 0
    if args and args[0] == "models":
        if os.environ.get("STANDIN_AGY_SIGNED_OUT") == "1":
            print("authentication required: not signed in", file=sys.stderr)
            return 1
        print(Path(os.environ["STANDIN_AGY_MODELS"]).read_text(encoding="utf-8"), end="")
        return 0
    prompt = sys.stdin.read()
    log = os.environ.get("STANDIN_AGY_LOG")
    if log:
        Path(log).write_text(json.dumps({"argv": args, "cwd": os.getcwd(), "stdin": prompt,
                                         "env": sorted(os.environ)}), encoding="utf-8")
    for key, mode in (("STANDIN_AGY_TOUCH", "w"), ("STANDIN_AGY_APPEND", "a")):
        target = os.environ.get(key)
        if target:
            with open(target, mode, encoding="utf-8") as f:
                f.write("changed by the session\n")
    lines, code, err, structured = stream_lines(Path(os.environ["STANDIN_AGY_STREAM"]))
    code = int(os.environ.get("STANDIN_AGY_EXIT", code))
    hang = float(os.environ.get("STANDIN_AGY_HANG", "0"))
    for i, line in enumerate(lines):
        print(line, flush=True)
        if i == 0 and hang:
            time.sleep(hang)
    if err:
        print(err, file=sys.stderr, flush=True)
    if structured:
        print(structured, file=sys.stderr, flush=True)
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv))
