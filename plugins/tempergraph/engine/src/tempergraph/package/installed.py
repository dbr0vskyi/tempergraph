"""The files a package installs into the repository a run works on (PKG-B13 `installed_files`), as the workspace of a
calibration case, a seed or a step case holds them (CWS-B1 to CWS-B4) and as a score binds them (JCL-B32)."""

from __future__ import annotations

import hashlib
import shutil
from collections.abc import Iterable
from pathlib import Path, PurePosixPath

from tempergraph.contracts import InstalledFiles
from tempergraph.package.manifest import read_manifest

# a repository's own records: no installed file is ever placed there (CWS-B2)
RESERVED = frozenset({".git", ".tempergraph"})


def _declared(package_path: Path | None) -> tuple[InstalledFiles, ...]:
    """The `installed_files` entries of a package, or none when its manifest cannot be read."""
    if package_path is None:
        return ()
    got = read_manifest(Path(package_path))
    return () if isinstance(got, list) else got.installed_files


def _matches(package_path: Path, files: str) -> list[Path]:
    return sorted(Path(package_path).glob(files))


def leads_out(package_path: Path, p: Path) -> bool:
    """Whether a matched path is, or lies under, a link, or resolves outside the package folder (CWS-B2)."""
    top = Path(package_path)
    try:
        rel = p.relative_to(top)
    except ValueError:
        return True
    return any((top / Path(*rel.parts[: i + 1])).is_symlink() for i in range(len(rel.parts))) \
        or not p.resolve().is_relative_to(top.resolve())


def refused_by(package_path: Path, entries: Iterable[InstalledFiles]) -> list[str]:
    """The package paths that `entries` match and that lead out of the package (links, paths resolving elsewhere, a
    broken link included): never placed, never read."""
    out = []
    for entry in entries:
        out += [p.relative_to(package_path).as_posix() for p in _matches(package_path, entry.files)
                if leads_out(package_path, p)]
    return sorted(set(out))


def refused(package_path: Path | None) -> list[str]:
    return [] if package_path is None else refused_by(Path(package_path), _declared(package_path))


def targets(package_path: Path | None) -> dict[str, Path]:
    """Repository path -> package file. A glob is relative to the package folder; a file lies in its entry's `into`
    under its own name, and of two giving one path the first wins. A match that leads out of the package is left out
    (CWS-B2)."""
    out: dict[str, Path] = {}
    for entry in _declared(package_path):
        assert package_path is not None
        for p in _matches(package_path, entry.files):
            rel = PurePosixPath(entry.into, p.name)
            if p.is_file() and not leads_out(package_path, p) and not RESERVED & set(rel.parts):
                out.setdefault(rel.as_posix(), p)
    return out


def place(package_path: Path | None, into: Path) -> None:
    """Copy the installed files into `into`. A file already there is kept (CWS-B3), and a path one of whose folders
    is a file is left unplaced."""
    for rel, src in targets(package_path).items():
        dest = into / rel
        if dest.exists() or any(p.exists() and not p.is_dir() for p in dest.parents):
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dest)


def digest(package_path: Path | None) -> str | None:
    """A digest of the installed files, by the path each takes; None for a package that declares none."""
    if not _declared(package_path):
        return None
    h = hashlib.sha256()
    for name in refused(package_path):  # a refused path changes the digest, so a score reads stale for it
        h.update(f"refused\0{name}\0".encode())
    for rel, src in sorted(targets(package_path).items()):
        body = src.read_bytes()
        h.update(f"{rel}\0{len(body)}\0".encode() + body)
    return h.hexdigest()[:16]
