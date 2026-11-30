#!/usr/bin/env python3
"""The tags of plugin versions (version-tags spec: VTG-B1 to VTG-B15).

    python .github/tag-versions.py --head <revision> --remote <name> [--dry-run]

For each folder under `plugins/` that has a `.claude-plugin/plugin.json` at the head, the script reads the manifest's
`name` and `version`. When the remote holds no tag `<name>--v<version>`, it creates that annotated tag on the head
commit, with a message made from the version's change notes (the first line `<name> <version>`, then one
`<id> <subject>` line for each entry), and pushes that one tag. A tag the remote holds that points to the head or into
its history is left as it is; a tag that points anywhere else fails the plugin, and the script never moves, replaces
or removes a tag. The remote's tags are read with `git ls-remote`, so a clone that fetched no tag sees them too.

`--dry-run` prints each tag it would create and writes nothing. One plugin's failure leaves the others.
Exit status: 0 no plugin failed, 1 at least one plugin failed, 2 the revision is missing or git cannot reach the remote.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from typing import Any

MANIFEST = ".claude-plugin/plugin.json"
ENGINE_RELEASE = "engine/src/tempergraph/data/release.json"
ENGINE_NOTES = "engine/src/tempergraph/data/changelog/{version}.json"
PLUGIN_NOTES = "changes/{version}.json"
MANIFEST_PATH = re.compile(r"plugins/([^/]+)/\.claude-plugin/plugin\.json")


class GitError(Exception):
    """A revision is missing or git cannot answer."""


def one_line(text: str) -> str:
    return " ".join(text.split())


def git(*args: str, data: bytes | None = None) -> bytes:
    try:
        got = subprocess.run(["git", *args], capture_output=True, check=False, input=data)
    except OSError as exc:
        raise GitError(f"git cannot run: {exc}") from exc
    if got.returncode != 0:
        raise GitError(f"git {args[0]} failed: {one_line(got.stderr.decode('utf-8', 'replace'))}")
    return got.stdout


def resolve(rev: str) -> str:
    if rev.startswith("-"):
        raise GitError(f"revision not found: {rev}")
    try:
        got = subprocess.run(["git", "rev-parse", "--verify", "--quiet", rev + "^{commit}"], capture_output=True,
                             check=False)
    except OSError as exc:
        raise GitError(f"git cannot run: {exc}") from exc
    sha = got.stdout.decode("utf-8", "replace").strip()
    if got.returncode != 0 or not sha:
        raise GitError(f"revision not found: {rev}")
    return sha


def remote_tags(remote: str) -> dict[str, str]:
    """The tags of the remote, by name, each with the commit it points to (an annotated tag's peeled commit)."""
    if remote.startswith("-"):
        raise GitError(f"cannot reach remote {remote}")
    try:
        out = git("ls-remote", "--tags", remote)
    except GitError as exc:
        raise GitError(f"cannot reach remote {remote}: {exc}") from exc
    direct: dict[str, str] = {}
    peeled: dict[str, str] = {}
    for line in out.decode("utf-8", "replace").splitlines():
        sha, _, ref = line.partition("\t")
        if not ref.startswith("refs/tags/"):
            continue
        name = ref[len("refs/tags/"):]
        if name.endswith("^{}"):
            peeled[name[:-3]] = sha
        else:
            direct[name] = sha
    return {name: peeled.get(name, sha) for name, sha in direct.items()}


def in_history(commit: str, head: str) -> bool:
    """Whether `commit` is the head or reachable from it; a commit the repository does not hold is not."""
    try:
        got = subprocess.run(["git", "merge-base", "--is-ancestor", commit, head], capture_output=True, check=False)
    except OSError as exc:
        raise GitError(f"git cannot run: {exc}") from exc
    return got.returncode == 0


class Failure(Exception):
    """One plugin fails; the text is the line that says why."""


def read_json(head: str, path: str) -> Any:
    try:
        text = git("show", f"{head}:{path}").decode("utf-8", "replace")
    except GitError as exc:
        raise Failure(f"{path} is missing or unreadable") from exc
    if not text.strip():
        raise Failure(f"{path} is empty")
    try:
        return json.loads(text)
    except ValueError as exc:
        raise Failure(f"{path} is not valid JSON") from exc


def message(head: str, folder: str, name: str, version: str) -> str:
    """The tag message: the name and version, then one `<id> <subject>` line for each entry of the notes."""
    root = f"plugins/{folder}"
    engine = subprocess.run(["git", "cat-file", "-e", f"{head}:{root}/{ENGINE_RELEASE}"], capture_output=True,
                            check=False).returncode == 0
    path = f"{root}/{(ENGINE_NOTES if engine else PLUGIN_NOTES).format(version=version)}"
    doc = read_json(head, path)
    entries = doc.get("entries") if isinstance(doc, dict) else None
    lines = [f"{name} {version}"]
    for entry in entries if isinstance(entries, list) else []:
        if not isinstance(entry, dict):
            continue
        ident, subject = entry.get("id"), entry.get("subject")
        if not isinstance(ident, str) or not isinstance(subject, str) or not ident.strip() or not subject.strip():
            raise Failure(f"{path} has an entry with no `id` or `subject` text")
        lines.append(f"{one_line(ident)} {one_line(subject)}")
    if len(lines) == 1:
        raise Failure(f"{path} holds no entry (an object in `entries`)")
    return "\n".join(lines) + "\n"


def manifest(head: str, folder: str) -> tuple[str, str]:
    path = f"plugins/{folder}/{MANIFEST}"
    doc = read_json(head, path)
    name = doc.get("name") if isinstance(doc, dict) else None
    version = doc.get("version") if isinstance(doc, dict) else None
    if not isinstance(name, str) or not name:
        raise Failure(f"{path} has no `name`")
    if not isinstance(version, str) or not version:
        raise Failure(f"{path} has no `version`")
    return name, version


def folders(head: str) -> list[str]:
    out = git("ls-tree", "-r", "--full-tree", "--name-only", "-z", head, "--", "plugins")
    paths = [p for p in out.decode("utf-8", "replace").split("\0") if p]
    return sorted({m.group(1) for p in paths if (m := MANIFEST_PATH.fullmatch(p))})


def run(head_rev: str, remote: str, dry_run: bool) -> int:
    head = resolve(head_rev)
    existing = remote_tags(remote)
    failed = created = 0
    for folder in folders(head):
        label = f"plugins/{folder}"
        try:
            name, version = manifest(head, folder)
            tag = label = f"{name}--v{version}"
            if tag in existing:
                if not in_history(existing[tag], head):
                    raise Failure(f"points to {existing[tag]}, not in the history of the head {head}")
                continue
            text = message(head, folder, name, version)
            if dry_run:
                print(f"would tag {tag} {head}")
                continue
            git("tag", "-a", "--cleanup=verbatim", "-F", "-", "--", tag, head, data=text.encode("utf-8"))
            git("push", remote, f"refs/tags/{tag}:refs/tags/{tag}")
            print(f"tagged {tag} {head}")
            created += 1
        except Failure as exc:
            failed += 1
            print(f"FAIL {label}: {exc}")
        except GitError as exc:
            failed += 1
            print(f"FAIL {label}: {exc}")
    if not dry_run and not created:
        print("no tags created")
    if failed:
        print(f"{failed} plugins failed to get their tag", file=sys.stderr)
        return 1
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Create the annotated tag of each plugin version.")
    parser.add_argument("--head", required=True, help="the revision whose plugins are tagged")
    parser.add_argument("--remote", required=True, help="the remote that holds the tags and takes the new ones")
    parser.add_argument("--dry-run", action="store_true", help="print the tags that would be created and write none")
    args = parser.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(errors="backslashreplace")  # type: ignore[attr-defined]
    try:
        return run(args.head, args.remote, args.dry_run)
    except GitError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
