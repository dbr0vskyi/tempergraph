#!/usr/bin/env python3
"""A recorded stand-in of the `claude` CLI for the launcher and conformance tests (EXI-B11).

Behaviour comes from the JSON scenario file named by STANDIN_SCENARIO. The stand-in records its argv,
the environment names it saw and the prompt it read to the scenario's ``record`` path.
"""

from __future__ import annotations

import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path


def _emit(msg: dict) -> None:
    sys.stdout.write(json.dumps(msg) + "\n")
    sys.stdout.flush()


def _folders(args: list[str]) -> list[Path]:
    """The working folder, and the folder of each `Read(/<abs>/**)` rule of `--allowedTools`."""
    out = [Path(os.getcwd()).resolve()]
    if "--allowedTools" in args:
        for rule in args[args.index("--allowedTools") + 1].split(","):
            if rule.startswith("Read(/") and rule.endswith("/**)"):
                out.append(Path(rule[len("Read("):-len("/**)")]).resolve())
    return out


def _denied(args: list[str]) -> list[Path]:
    """The path of each `Read(/<abs>/**)` or `Read(/<abs>)` rule of `--disallowedTools` (ECC-B10): a deny beats an allow."""
    out: list[Path] = []
    if "--disallowedTools" in args:
        for rule in args[args.index("--disallowedTools") + 1].split(","):
            if rule.startswith("Read(/") and rule.endswith(")"):
                body = rule[len("Read("):-1]
                body = body[:-len("/**")] if body.endswith("/**") else body
                out.append(Path("/" + body.lstrip("/")).resolve())
    return out


def _under(path: Path, folders: list[Path]) -> bool:
    return any(path == d or d in path.parents for d in folders)


def _call(call: dict, args: list[str]) -> None:
    """A scripted Read, Grep or Glob: served under a folder the CLI may read, else refused (GRD-B10).

    ECC-AC4: the `--disallowedTools` deny rules of the argv are honoured here, proved by tests/test_claude_executor.py
    and tests/test_judge_launch_sites.py.
    GRD-AC8: the refusal is the `permission_denied` line that tests/test_judge_denied_reads.py proves.
    With a deny rule in the argv, a deny wins over an allow, and a Grep or Glob over a folder is answered with the files
    under it minus the denied ones: the `files` of the tool result, also written as JSON to the call's `save` path.
    """
    path = Path(os.getcwd(), call["path"]).resolve()
    call_id = call.get("id", "c-1")
    _emit({"type": "assistant", "parent_tool_use_id": None,
           "message": {"content": [{"type": "tool_use", "id": call_id, "name": call["tool"],
                                    "input": {"path": call["path"]}}]}})
    denied = _denied(args)
    allowed = any(path == d or d in path.parents for d in _folders(args)) and not _under(path, denied)
    block: dict = {"type": "tool_result", "tool_use_id": call_id, "is_error": not allowed, "content": "x"}
    if not allowed:
        _emit({"type": "system", "subtype": "permission_denied", "tool_name": call["tool"]})
    elif denied and call["tool"] in ("Grep", "Glob") and path.is_dir():
        files = sorted(str(p) for p in path.rglob("*") if p.is_file() and not _under(p.resolve(), denied))
        block["files"] = files
        block["content"] = "\n".join(files)
        if call.get("save"):
            Path(call["save"]).write_text(json.dumps(files), encoding="utf-8")
    elif call["tool"] == "Read" and path.is_file():
        text = path.read_text(encoding="utf-8", errors="replace")  # what the session got from an allowed folder
        block["content"] = text
        if call.get("save"):
            Path(call["save"]).write_text(text, encoding="utf-8")
    _emit({"type": "user", "message": {"content": [block]}})


def main() -> int:
    args = sys.argv[1:]
    sc: dict = {}
    if os.environ.get("STANDIN_SCENARIO"):
        with open(os.environ["STANDIN_SCENARIO"]) as fh:
            sc = json.load(fh)
    if args[:1] == ["--version"]:
        print(sc.get("version", "2.1.329 (Claude Code)"))
        return 0
    if args[:1] == ["--help"]:
        print(sc.get("help", "--permission-prompts --tools --bare --setting-sources --max-budget-usd --strict-mcp-config"))
        return 0
    if args[:2] == ["auth", "status"]:
        print(json.dumps({"loggedIn": sc.get("logged_in", True)}))
        return 0
    if sc.get("close_stdin"):
        os.close(0)
        time.sleep(sc.get("close_sleep", 0.5))
        return 1
    if sc.get("no_read"):
        time.sleep(sc.get("no_read", 1))
        return 0
    prompt = sys.stdin.read()
    if sc.get("record"):
        with open(sc["record"], "w") as fh:
            json.dump({"argv": args, "prompt": prompt, "env": dict(os.environ)}, fh)
    if sc.get("ignore_term"):
        signal.signal(signal.SIGTERM, signal.SIG_IGN)
    if sc.get("graceful_exit"):
        signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    if sc.get("grandchild"):
        child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(120)"])
        with open(sc["grandchild"], "w") as fh:
            fh.write(str(child.pid))
    for item in sc.get("lines", []):
        if isinstance(item, dict) and "sleep" in item and len(item) == 1:
            time.sleep(item["sleep"])
            continue
        if isinstance(item, dict) and set(item) == {"make"}:  # a file made at this point of the session (GRD-AC15)
            made = Path(item["make"]["path"])
            made.parent.mkdir(parents=True, exist_ok=True)
            made.write_text(item["make"].get("text", ""), encoding="utf-8")
            continue
        if isinstance(item, dict) and set(item) == {"call"}:
            _call(item["call"], args)
            continue
        sys.stdout.write((item if isinstance(item, str) else json.dumps(item)) + "\n")
        sys.stdout.flush()
    if sc.get("stuck_result"):  # OBS-AC7: a reported result, then a process that ignores the stop signal
        signal.signal(signal.SIGTERM, signal.SIG_IGN)
        _emit(sc["stuck_result"])
    if sc.get("hang"):
        time.sleep(sc["hang"])
    if sc.get("kill_self"):
        os.kill(os.getpid(), signal.SIGKILL)
    return int(sc.get("exit", 0))


if __name__ == "__main__":
    sys.exit(main())
