#!/usr/bin/env python3
"""The releases of plugin versions and the engine publish (releases spec: VRL-B1 to VRL-B14; publish spec: EPP-B1).

    python .github/release-versions.py --head <revision> --remote <name> [--tagged <file>]

For each plugin at the head, each version tag `<name>--v<MAJOR>.<MINOR>.<PATCH>` of the remote that is in the head's
history and has no release gets a release on the code host (the `gh` command, authenticated by `GH_TOKEN`): titled
`<name> <version>`, neither draft nor prerelease, with a body made from the change notes at the tagged commit (for an engine version whose written release content
`site/blog/releases/<version>.json` is at that commit and consistent with its notes, from that content), and marked
Latest if and only if its tag is the highest engine version tag of the remote. A tag that has a release (a draft counts)
is left alone, and a release is never changed or removed. A tag whose notes cannot be read, or whose release the code
host refuses, fails alone and the others still get theirs.

`--tagged <file>` holds the output of `tag-versions.py`; when a line `tagged <tag> <commit>` names the engine plugin's tag,
the script starts one run of the publish workflow (`publish-pypi.yml`) for that tag. The start comes first, does not
wait for the releases and does not depend on them: it happens even when the releases cannot be listed.

Exit status: 0 nothing failed, 1 at least one tag or the publish start failed, 2 the revision is missing, the remote
cannot be reached, the `--tagged` file cannot be read or the releases cannot be listed.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

_spec = importlib.util.spec_from_file_location("tag_versions", Path(__file__).with_name("tag-versions.py"))
assert _spec is not None and _spec.loader is not None
tags = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(tags)

KINDS = ("added", "behaviour", "changed", "tightened", "executor")
PUBLISH_WORKFLOW = "publish-pypi.yml"
WRITTEN = "site/blog/releases/{version}.json"  # the written release content of an engine version (VRL-B15)
MAX_LINE = 200  # the same rules as `written_problems` of site/build.py, repeated so this script stays self-contained


def host(*args: str, data: str | None = None) -> tuple[int, str]:
    """One call of the code host's command: its exit status and its one-line reason or output."""
    try:
        got = subprocess.run(["gh", *args], capture_output=True, check=False, input=data, text=True, encoding="utf-8",
                             errors="replace")
    except OSError as exc:
        return 127, f"gh cannot run: {exc}"
    if got.returncode == 0:
        return 0, got.stdout
    return got.returncode, tags.one_line(got.stderr or got.stdout) or f"gh exited with status {got.returncode}"


def released_tags() -> set[str]:
    code, out = host("release", "list", "--limit", "1000", "--json", "tagName")
    if code != 0:
        raise tags.GitError(f"cannot list the releases: {out}")
    try:
        listed = json.loads(out)
        return {item["tagName"] for item in listed}
    except (ValueError, TypeError, KeyError) as exc:
        raise tags.GitError(f"cannot list the releases: the output is not a list of releases ({exc})") from exc


def tagged_engine_tags(path: str, pattern: re.Pattern[str] | None) -> list[str]:
    """The engine plugin's tags that the lines `tagged <tag> <commit>` of the file name."""
    try:
        text = Path(path).read_text(encoding="utf-8", errors="replace")
    except OSError as exc:
        raise tags.GitError(f"cannot read {path}: {exc}") from exc
    found: list[str] = []
    for line in text.splitlines():
        parts = line.split()
        if len(parts) >= 2 and parts[0] == "tagged" and pattern is not None and pattern.fullmatch(parts[1]):
            if parts[1] not in found:
                found.append(parts[1])
    return found


def dense_body(commit: str, path: str, entries: list[Any]) -> str:
    lines = [f"Commit `{commit[:8]}`. Change notes from `{path}`."]
    for kind in KINDS:
        chosen = [e for e in entries if isinstance(e, dict) and e.get("kind") == kind]
        if not chosen:
            continue
        lines += ["", f"### {kind.capitalize()}", ""]
        lines += [f"- **{e.get('id', '')}** {e.get('subject', '')}: {e.get('note', '')}" for e in chosen]
    return "\n".join(lines) + "\n"


def written_problems(entries: list[Any], w: Any) -> list[str]:
    """What is wrong with the written content `w` against the change notes (the rules of site/build.py)."""
    if not isinstance(w, dict):
        return ["it is not an object"]
    out: list[str] = []
    known = {e.get("id") for e in entries if isinstance(e, dict)}
    if not str(w.get("summary", "")).strip():
        out.append("it has no summary")
    if not w.get("highlights"):
        out.append("it has no highlights")
    lines = [ln for g in w.get("groups") or [] if isinstance(g, dict) for ln in g.get("lines") or []
             if isinstance(ln, dict)]
    for ln in lines:
        if len(str(ln.get("text", ""))) > MAX_LINE:
            out.append(f"the line of {ln.get('id')} is over {MAX_LINE} characters")
        if ln.get("id") not in known:
            out.append(f"a line names the unknown note id {ln.get('id')!r}")
    seen = [ln.get("id") for ln in lines]
    out += [f"note {i} is in {seen.count(i)} lines, not one" for i in sorted(map(str, known)) if seen.count(i) != 1]
    named: set[Any] = set()
    for item in w.get("upgrade") or []:
        for i in item.get("ids", []) if isinstance(item, dict) else []:
            named.add(i)
            if i not in known:
                out.append(f"an upgrade item names the unknown note id {i!r}")
    for e in entries:
        if not isinstance(e, dict):
            continue
        migrate = e.get("migrate")
        action = migrate.get("action", "none") if isinstance(migrate, dict) else "none"
        if (e.get("breaking") or action != "none") and e.get("id") not in named:
            out.append(f"note {e.get('id')} needs action or is breaking and no upgrade item names it")
    return out


def written_body(commit: str, path: str, w: dict[str, Any], tag: str, slug: str) -> str:
    """The release body made from written content: summary, highlights, upgrade steps, all changes, the link."""
    lines = [f"Commit `{commit[:8]}`. Change notes from `{path}`.", "", str(w["summary"]).strip()]
    if w.get("terms"):
        lines += ["", str(w["terms"]).strip()]
    lines += ["", "## Highlights", ""] + [f"- {h}" for h in w["highlights"]]
    upgrade = w.get("upgrade") or []
    if upgrade:
        lines += ["", "## Things to do when you upgrade", ""]
        for number, item in enumerate(upgrade, 1):
            lines.append(f"{number}. {item['text']} ({', '.join(item.get('ids', []))})")
    else:
        lines += ["", "Nothing to do when you upgrade."]
    lines += ["", "## All changes"]
    for group in w.get("groups") or []:
        lines += ["", f"### {group['title']}", ""]
        lines += [f"- {ln['text']} ({ln['id']})" for ln in group.get("lines") or []]
    if slug:
        lines += ["", f"Full notes: https://github.com/{slug}/blob/{tag}/{path}"]
    return "\n".join(lines) + "\n"


def body(commit: str, path: str, entries: list[Any], content: str | None = None, tag: str = "") -> str:
    """The release body: from the written content of the version when `content` (its path at the commit) names a file
    that is consistent with the notes, else the dense form. An inconsistent file is warned about, never fatal."""
    if content is not None:
        try:
            if subprocess.run(["git", "cat-file", "-e", f"{commit}:{content}"], capture_output=True,
                              check=False).returncode != 0:
                return dense_body(commit, path, entries)
            written = tags.read_json(commit, content)
            problems = written_problems(entries, written)
            if not problems:
                return written_body(commit, path, written, tag, os.environ.get("GITHUB_REPOSITORY", ""))
            reason = "; ".join(problems[:3])
        except tags.Failure as exc:
            reason = str(exc)
        print(f"warning: {tag or content}: {content} is not used for the release body: {reason}", file=sys.stderr)
    return dense_body(commit, path, entries)


def notes_of(commit: str, folder: str, engine: bool, version: str) -> tuple[str, list[Any]]:
    path = f"plugins/{folder}/{(tags.ENGINE_NOTES if engine else tags.PLUGIN_NOTES).format(version=version)}"
    doc = tags.read_json(commit, path)
    entries = doc.get("entries") if isinstance(doc, dict) else None
    if not isinstance(entries, list) or not any(isinstance(e, dict) for e in entries):
        raise tags.Failure(f"{path} holds no entry (an object in `entries`)")
    return path, entries


def run(head_rev: str, remote: str, tagged: str | None) -> int:
    head = tags.resolve(head_rev)
    plugins: list[tuple[str, str, bool]] = []
    for folder in tags.folders(head):
        try:
            name, _version = tags.manifest(head, folder)
        except tags.Failure:
            continue  # the tag script reports a manifest that cannot be read
        release_file = f"plugins/{folder}/{tags.ENGINE_RELEASE}"
        engine = subprocess.run(["git", "cat-file", "-e", f"{head}:{release_file}"], capture_output=True,
                                check=False).returncode == 0
        plugins.append((name, folder, engine))
    plugins.sort()
    engine_name = next((name for name, _folder, engine in plugins if engine), None)
    engine_pattern = re.compile(rf"{re.escape(engine_name)}--v\d+\.\d+\.\d+") if engine_name else None
    started = tagged_engine_tags(tagged, engine_pattern) if tagged is not None else []
    failed = 0
    # The start comes before the listing of the releases and needs none of them: a run that cannot list the releases
    # still starts the publish of the engine tag it was told about, for no later run will see that tag as new (EPP-B1).
    for tag in started:
        code, reason = host("workflow", "run", PUBLISH_WORKFLOW, "--ref", tag)
        if code != 0:
            failed += 1
            print(f"FAIL {tag}: the publish was not started: {reason}", flush=True)
        else:
            print(f"started the publish for {tag}", flush=True)
    existing = tags.remote_tags(remote)
    released = released_tags()

    def versions(name: str) -> list[tuple[tuple[int, int, int], str]]:
        found = []
        for tag in existing:
            match = re.fullmatch(rf"{re.escape(name)}--v(\d+)\.(\d+)\.(\d+)", tag)
            if match:
                found.append(((int(match.group(1)), int(match.group(2)), int(match.group(3))), tag))
        return sorted(found)

    engine_tags = versions(engine_name) if engine_name else []
    highest = engine_tags[-1][1] if engine_tags else None
    created = 0
    for name, folder, engine in plugins:
        for number, tag in versions(name):
            if tag in released or not tags.in_history(existing[tag], head):
                continue
            version = ".".join(str(part) for part in number)
            try:
                path, entries = notes_of(existing[tag], folder, engine, version)
                text = body(existing[tag], path, entries, WRITTEN.format(version=version) if engine else None, tag)
                latest = "true" if engine and tag == highest else "false"
                code, reason = host("release", "create", tag, "--verify-tag", "--title", f"{name} {version}",
                                    "--notes-file", "-", f"--latest={latest}", data=text)
                if code != 0:
                    raise tags.Failure(f"the code host refused the release: {reason}")
                print(f"released {tag}")
                created += 1
            except (tags.Failure, tags.GitError) as exc:
                failed += 1
                print(f"FAIL {tag}: {exc}")
    if not created:
        print("no releases created")
    if failed:
        print(f"{failed} tags failed to get their release or publish", file=sys.stderr)
        return 1
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Create the release of each version tag that has none.")
    parser.add_argument("--head", required=True, help="the revision whose history holds the tags to release")
    parser.add_argument("--remote", required=True, help="the remote that holds the tags")
    parser.add_argument("--tagged", help="the output of tag-versions.py, to start the publish of a new engine tag")
    args = parser.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(errors="backslashreplace")  # type: ignore[attr-defined]
    try:
        return run(args.head, args.remote, args.tagged)
    except tags.GitError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
