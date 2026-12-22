"""Where an outside source comes from (OSO-B1 to OSO-B6): the run's base commit, never what a step wrote.

This module starts no process and reads git only. It decides the source a call may ask, the word of a call that may
ask none, whether the workspace's declaration differs, and how the source's command resolves, with no allow list.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

from tempergraph import git as gitmod
from tempergraph.run.commands import (
    REPO_FILE,
    CommandRefusal,
    OutsideSource,
    ResolvedCommand,
    outside_source,
    outside_source_from_text,
)

Resolver = Callable[[str], ResolvedCommand | CommandRefusal]


@dataclass
class Origin:
    """`source`: the base commit's entry the call may ask, None when none may be asked. `word`: `no base commit` or
    `source program changed` when the call asks none for that reason, else empty. `declared`: the entry an entry of the
    `check` record names (the base's, or the workspace's when there is no base commit). `declaration_differs`: OSO-B3."""
    source: OutsideSource | None
    word: str
    declared: OutsideSource | None
    declaration_differs: bool
    resolve: Resolver


def _refuse(_text: str) -> CommandRefusal:
    return CommandRefusal(reason="no source")


def _in_base(workdir: Path, base: str, word: str) -> bytes | None:
    """The bytes of the regular file of the base commit that `word` names; raises GitError when it cannot be read."""
    if not word or word.startswith(("/", "-")) or ".." in word.split("/"):
        return None
    return gitmod.file_at_commit(workdir, base, word)


def _made_in_workspace(workdir: Path, base: str, word: str) -> bool:
    """OSO-B4: whether `word` names a path of the workspace that the base commit does not hold at all (a file, link or
    folder a step made); an option, an absolute path and a word that names nothing in the workspace are not."""
    if not word or word.startswith(("/", "-")) or ".." in word.split("/") or "\0" in word or "\n" in word:
        return False
    if not (workdir / word).exists() and not (workdir / word).is_symlink():
        return False
    try:
        listed = gitmod.git_bytes(["--no-replace-objects", "ls-tree", "-z", base, "--", word], workdir)
    except gitmod.GitError:
        return True
    return not listed


def _same_in_workspace(workdir: Path, word: str, data: bytes) -> bool:
    path = workdir / word
    try:
        if path.is_symlink() or not path.is_file():
            return False
        if path.stat().st_size != len(data):
            return False
        return path.read_bytes() == data
    except OSError:
        return False


def _folder_resolver(entry: OutsideSource, files: bool, folders: Sequence[str], workdir: Path,
                     main_checkout: Path | None) -> Resolver:
    """OSO-B5, OSO-B6: the source's command by the declaration alone."""
    named = [Path(f).resolve() for f in folders if f]
    banned = [workdir.resolve(), *([main_checkout.resolve()] if main_checkout is not None else [])]

    def resolve(text: str) -> ResolvedCommand | CommandRefusal:
        words = text.split()
        if not words:
            return CommandRefusal(reason="empty")
        first = words[0]
        if files and not first.startswith("/"):  # OSO-B4: a program of the repository, checked unchanged
            return ResolvedCommand(argv=tuple(words), prefix=entry.prefix, resolver="outside_source")
        if not first.startswith("/"):
            return CommandRefusal(reason="no program outside the repository")
        try:
            target = Path(first).resolve()
        except (OSError, RuntimeError):
            return CommandRefusal(reason="unreadable path")
        if any(target == b or target.is_relative_to(b) for b in banned):
            return CommandRefusal(reason="inside the workspace")
        if not any(target.is_relative_to(f) for f in named):
            return CommandRefusal(reason="not in a named folder")
        return ResolvedCommand(argv=tuple(words), prefix=entry.prefix, resolver="outside_source")

    return resolve


def origin(workdir: Path, base: str, argv: Sequence[str], folders: Sequence[str], main_checkout: Path | None) -> Origin:
    """The origin of a call for the command `argv` in `workdir`, with the run's base commit `base` (empty for none)."""
    workspace = outside_source(workdir, argv)
    if not gitmod.readable_commit(workdir, base):  # OSO-B2
        return Origin(None, "no base commit" if workspace is not None else "", workspace, False, _refuse)
    try:
        text = gitmod.file_at_commit(workdir, base, REPO_FILE)
    except gitmod.GitError:
        text = None
    entry = None
    if text is not None:
        try:
            entry = outside_source_from_text(text.decode("utf-8"), argv)
        except UnicodeDecodeError:
            entry = None
    differs = workspace != entry  # OSO-B3
    if entry is None:
        return Origin(None, "", None, differs, _refuse)
    files = False
    for word in entry.command.split():  # OSO-B4
        try:
            data = _in_base(workdir, base, word)
        except gitmod.GitError:
            return Origin(None, "source program changed", entry, differs, _refuse)
        if data is None:
            if _made_in_workspace(workdir, base, word):  # a word that names a path the base lacks and the workspace holds
                return Origin(None, "source program changed", entry, differs, _refuse)
            continue
        files = True
        if not _same_in_workspace(workdir, word, data):
            return Origin(None, "source program changed", entry, differs, _refuse)
    return Origin(entry, "", entry, differs, _folder_resolver(entry, files, folders, workdir, main_checkout))
