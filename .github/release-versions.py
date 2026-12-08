#!/usr/bin/env python3
"""The releases of plugin versions and the engine publish (releases spec: VRL-B1 to VRL-B22; publish spec: EPP-B1).

    python .github/release-versions.py --head <revision> --remote <name> [--tagged <file>]

For each plugin at the head, each version tag `<name>--v<MAJOR>.<MINOR>.<PATCH>` of the remote that is in the head's
history and has no release gets a release on the code host (the `gh` command, authenticated by `GH_TOKEN`): titled
`<name> <version>`, neither draft nor prerelease, and marked Latest if and only if its tag is the highest engine version
tag of the remote. The body is made from the release content of the change notes at the tagged commit, for every
plugin alike (VRL-B15 to VRL-B17; for an engine version whose notes hold none, from its written file
`site/blog/releases/<version>.json`); with no release content it is the dense body of the change notes and no warning
(VRL-B18); with content that is not consistent it is that body with one warning and the tag does not fail (VRL-B19).
A tag that has a release (a draft counts) is left alone: this script never edits or removes a release (VRL-B9; the
rewrite command is a script of its own, VRL-B20 to VRL-B22). A tag whose notes cannot be read, or whose release the
code host refuses, fails alone and the others still get theirs.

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
MAX_LINE = 200  # the same rules as `consistency_problems` of check-versions.py and site/build.py, kept in each script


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


def consistency_problems(entries: list[Any], release: Any) -> list[str]:
    """The consistency of release content (release-content spec, Purpose): shapes, a summary, a highlight, one line of
    at most 200 characters for every note, no step naming an unknown id, every `breaking` or action note named by a
    step that has a text. The same rules and verdict as `consistency_problems` of check-versions.py."""
    out: list[str] = []
    notes = [e for e in entries if isinstance(e, dict)]
    ids = {str(e.get("id")) for e in notes}
    if not isinstance(release, dict):
        return ["holds no `release` object"]
    summary = release.get("summary")
    if not isinstance(summary, str) or not summary.strip():
        out.append("`release` has no summary")
    highlights = release.get("highlights")
    if not isinstance(highlights, list) or not highlights or not all(isinstance(h, str) and h.strip() for h in highlights):
        out.append("`release` has no highlight (a list of texts)")
    for key in ("terms", "title", "intro"):
        if key in release and not isinstance(release[key], str):
            out.append(f"`release.{key}` is not a text")
    upgrade = release.get("upgrade", [])
    named: set[str] = set()
    if not isinstance(upgrade, list):
        out.append("`release.upgrade` is not a list of steps")
        upgrade = []
    for step in upgrade:
        step_ids = step.get("ids") if isinstance(step, dict) else None
        if not isinstance(step, dict) or not isinstance(step_ids, list) or not all(isinstance(i, str) for i in step_ids):
            out.append("a step in `release.upgrade` holds no list of `ids`")
            continue
        has_text = isinstance(step.get("text"), str) and bool(step["text"].strip())
        if not has_text:
            out.append(f"a step in `release.upgrade` has no `text` (ids: {', '.join(step_ids)})")
        for i in step_ids:
            if i not in ids:
                out.append(f"step names {i}, which no entry has")
            elif has_text:
                named.add(i)
    for e in notes:
        eid = str(e.get("id"))
        line = e.get("line")
        if not isinstance(line, str) or not line.strip():
            out.append(f"entry {eid} has no `line`")
        elif len(line) > MAX_LINE:
            out.append(f"entry {eid} has a `line` of more than {MAX_LINE} characters")
        migrate = e.get("migrate")
        action = migrate.get("action") if isinstance(migrate, dict) else None
        if (e.get("breaking") is True or action not in (None, "none")) and eid not in named:
            out.append(f"entry {eid} is breaking or has a migrate action and no step with a text names it")
    return out


def written_as_notes(entries: list[Any], w: Any) -> tuple[list[Any], dict[str, Any]]:
    """A written content file as entries that hold a `line` and a `group` and a `release` (RLC-B2). A note that the file
    puts in two lines, or in none, or a line of an unknown note makes the content not consistent."""
    if not isinstance(w, dict):
        raise tags.Failure("it is not an object")
    seen: dict[str, tuple[str, str]] = {}
    extra: list[str] = []
    for group in w.get("groups") or []:
        if not isinstance(group, dict):
            continue
        for ln in group.get("lines") or []:
            if not isinstance(ln, dict):
                continue
            ident = str(ln.get("id"))
            if ident in seen:
                extra.append(f"note {ident} is in more than one line")
            seen[ident] = (str(group.get("title", "")), str(ln.get("text", "")))
    known = {str(e.get("id")) for e in entries if isinstance(e, dict)}
    extra += [f"a line names the unknown note id {i!r}" for i in sorted(seen) if i not in known]
    pseudo: list[Any] = []
    for e in entries:
        if not isinstance(e, dict):
            continue
        item = dict(e)
        item.pop("line", None)
        item.pop("group", None)
        if str(e.get("id")) in seen:
            item["group"], item["line"] = seen[str(e.get("id"))]
        pseudo.append(item)
    release = {k: w[k] for k in ("summary", "terms", "highlights", "upgrade") if k in w}
    problems = extra + consistency_problems(pseudo, release)
    if problems:
        raise tags.Failure("; ".join(problems[:3]))
    return pseudo, release


def release_body(commit: str, path: str, entries: list[Any], release: dict[str, Any], tag: str, slug: str) -> str:
    """The body of VRL-B15 to VRL-B17: summary, terms, highlights, steps or the nothing-to-do line, every note once under
    its topic (topics in order of first appearance), and the link to the notes at the tag."""
    lines = [f"Commit `{commit[:8]}`. Change notes from `{path}`.", "", str(release["summary"]).strip()]
    if str(release.get("terms") or "").strip():
        lines += ["", str(release["terms"]).strip()]
    lines += ["", "## Highlights", ""] + [f"- {h}" for h in release["highlights"]]
    upgrade = release.get("upgrade") or []
    if upgrade:
        lines += ["", "## Things to do when you upgrade", ""]
        for number, step in enumerate(upgrade, 1):
            lines.append(f"{number}. {str(step.get('text', '')).strip()} ({', '.join(step['ids'])})")
    else:
        lines += ["", "Nothing to do when you upgrade."]
    topics: dict[str, list[dict[str, Any]]] = {}
    for e in entries:
        if isinstance(e, dict):
            topics.setdefault(str(e.get("group") or "Changes"), []).append(e)
    lines += ["", "## All changes"]
    for topic, notes in topics.items():
        lines += ["", f"### {topic}", ""] + [f"- {e['line']} ({e.get('id')})" for e in notes]
    if slug:
        lines += ["", f"Full notes: https://github.com/{slug}/blob/{tag}/{path}"]
    return "\n".join(lines) + "\n"


def body(commit: str, path: str, doc: Any, written: str | None = None, tag: str = "") -> str:
    """The release body of any plugin. Release content is the `release` of the notes document; for the engine's version
    whose notes hold none (`written` is the path of its content file) it is that file. No content gives the dense form
    and no warning; content that is not consistent, or a file that is not valid JSON, gives the dense form and one
    warning. The tag never fails for it."""
    entries = doc.get("entries") if isinstance(doc, dict) else []
    release = doc.get("release") if isinstance(doc, dict) else None
    source = path
    try:
        if release is not None:
            problems = consistency_problems(entries, release)
            if not problems:
                return release_body(commit, path, entries, release, tag, os.environ.get("GITHUB_REPOSITORY", ""))
            reason = "; ".join(problems[:3])
        elif written is not None and subprocess.run(["git", "cat-file", "-e", f"{commit}:{written}"],
                                                     capture_output=True, check=False).returncode == 0:
            source = written
            pseudo, content = written_as_notes(entries, tags.read_json(commit, written))
            return release_body(commit, path, pseudo, content, tag, os.environ.get("GITHUB_REPOSITORY", ""))
        else:
            return dense_body(commit, path, entries)
    except tags.Failure as exc:
        reason = str(exc)
    print(f"warning: {tag or source}: {source} is not used for the release body: {reason}", file=sys.stderr)
    return dense_body(commit, path, entries)


def notes_of(commit: str, folder: str, engine: bool, version: str) -> tuple[str, Any]:
    """The notes path and the whole notes document of a version; it fails when the document holds no entry."""
    path = f"plugins/{folder}/{(tags.ENGINE_NOTES if engine else tags.PLUGIN_NOTES).format(version=version)}"
    doc = tags.read_json(commit, path)
    entries = doc.get("entries") if isinstance(doc, dict) else None
    if not isinstance(entries, list) or not any(isinstance(e, dict) for e in entries):
        raise tags.Failure(f"{path} holds no entry (an object in `entries`)")
    return path, doc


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
                path, doc = notes_of(existing[tag], folder, engine, version)
                text = body(existing[tag], path, doc, WRITTEN.format(version=version) if engine else None, tag)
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
