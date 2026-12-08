#!/usr/bin/env python3
"""The explicit rewrite of one release (releases spec: VRL-B20 to VRL-B22).

    python .github/rewrite-release.py <tag> [--remote <name>] [--replace-hand-written]

Changes the body of the existing release of the version tag `<tag>` to the body the tag job (`release-versions.py`)
would make from the change notes at the tagged commit, with the same generator, followed by a mark, and nothing else:
it runs `release edit <tag> --notes-file -` and passes no option, so the title, the draft and prerelease kinds and the
Latest mark of that release, and every other release, stay as they are (VRL-B20).

The mark is the last line of the body, `<!-- rewrite-release sha256:<digest> -->`, the digest of the lines before it
(VRL-B24). The command refuses, with exit status 1 and nothing changed, a body that is not a marked body: one a person
wrote, one the tag job made, or one changed after this command made it, unless `--replace-hand-written` is given
(VRL-B23). Run twice, it leaves the release as the first run left it, because the body it wrote is a marked body.

With no name, or with a tag that has no release (or that the remote does not hold), it changes nothing, prints the text it
was given and exits 1 (VRL-B21). Exit status 2: the revision or the remote cannot be read, or the code host cannot be
asked.

No workflow of the repository's CI runs this script, and none sends a request that edits or deletes a release; the tag
job never edits a release (VRL-B22, VRL-B9).
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path


def _load(name: str, file: str):  # type: ignore[no-untyped-def]
    spec = importlib.util.spec_from_file_location(name, Path(__file__).with_name(file))
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


releases = _load("release_versions", "release-versions.py")
tags = releases.tags


def plugin_of(commit: str, tag: str) -> tuple[str, str, bool, str]:
    """The name, folder, engine mark and version of the plugin that the tag names, read at the tagged commit."""
    match = re.fullmatch(r"(.+)--v(\d+\.\d+\.\d+)", tag)
    if not match:
        raise tags.Failure(f"{tag} is not a version tag")
    name, version = match.group(1), match.group(2)
    for folder in tags.folders(commit):
        try:
            found, _ = tags.manifest(commit, folder)
        except tags.Failure:
            continue
        if found != name:
            continue
        engine = subprocess.run(["git", "cat-file", "-e", f"{commit}:plugins/{folder}/{tags.ENGINE_RELEASE}"],
                                capture_output=True, check=False).returncode == 0
        return name, folder, engine, version
    raise tags.Failure(f"no plugin {name} at the commit of {tag}")


MARK = re.compile(r"<!-- rewrite-release sha256:([0-9a-f]{64}) -->")


def _digest(lines: list[str]) -> str:
    return hashlib.sha256("".join(f"{line}\n" for line in lines).encode("utf-8")).hexdigest()


def marked(text: str) -> str:
    """The body followed by the line that holds the digest of the body's lines (VRL-B24)."""
    lines = text.replace("\r\n", "\n").rstrip("\n").split("\n") if text.strip() else []
    return "".join(f"{line}\n" for line in lines) + f"<!-- rewrite-release sha256:{_digest(lines)} -->\n"


def is_marked(text: str) -> bool:
    """Whether the last non-blank line of the body is a mark that matches the lines before it."""
    lines = text.replace("\r\n", "\n").rstrip().split("\n")
    found = MARK.fullmatch(lines[-1].strip())
    return found is not None and found.group(1) == _digest(lines[:-1])


def run(tag: str | None, remote: str, replace_hand_written: bool = False) -> int:
    if not tag:
        print("error: no tag was given; name the version tag of the release to rewrite", file=sys.stderr)
        return 1
    existing = tags.remote_tags(remote)
    if tag not in existing:
        print(f"error: {tag} is not a tag of {remote}; nothing was changed", file=sys.stderr)
        return 1
    code, out = releases.host("release", "view", tag, "--json", "tagName,name,body,isDraft,isPrerelease")
    if code != 0:
        print(f"error: {tag} has no release ({out}); nothing was changed", file=sys.stderr)
        return 1
    try:
        current = json.loads(out).get("body") or ""
    except (ValueError, AttributeError):
        current = ""
    if not replace_hand_written and not is_marked(str(current)):
        print(f"error: {tag}: the body of the release was not made by this command or was changed after it made it; "
              f"nothing was changed. To replace it, run again with --replace-hand-written", file=sys.stderr)
        return 1
    commit = existing[tag]
    try:
        _name, folder, engine, version = plugin_of(commit, tag)
        path, doc = releases.notes_of(commit, folder, engine, version)
    except tags.Failure as exc:
        print(f"error: {tag}: {exc}", file=sys.stderr)
        return 2
    text = releases.body(commit, path, doc, releases.WRITTEN.format(version=version) if engine else None, tag)
    code, reason = releases.host("release", "edit", tag, "--notes-file", "-", data=marked(text))
    if code != 0:
        print(f"error: {tag}: the code host refused the edit: {reason}", file=sys.stderr)
        return 2
    print(f"rewrote the body of {tag}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Rewrite the body of one existing release from its change notes.")
    parser.add_argument("tag", nargs="?", help="the version tag of the release to rewrite")
    parser.add_argument("--remote", default="origin", help="the remote that holds the tag (default origin)")
    parser.add_argument("--replace-hand-written", action="store_true",
                        help="replace a body this command did not make or that was changed after it made it")
    args = parser.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(errors="backslashreplace")  # type: ignore[attr-defined]
    try:
        return run(args.tag, args.remote, args.replace_hand_written)
    except tags.GitError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
