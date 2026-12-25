"""The files a package installs into the repository a run works on (PKG-B13 `installed_files`), as the workspace of a
calibration case, a seed or a step case holds them (CWS-B1 to CWS-B4) and as a score binds them (JCL-B32)."""

from __future__ import annotations

import hashlib
import shutil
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


def targets(package_path: Path | None) -> dict[str, Path]:
    """Repository path -> package file. A glob is relative to the package folder; a file lies in its entry's `into`
    under its own name, and of two giving one path the first wins."""
    out: dict[str, Path] = {}
    for entry in _declared(package_path):
        assert package_path is not None
        for p in sorted(Path(package_path).glob(entry.files)):
            rel = PurePosixPath(entry.into, p.name)
            if p.is_file() and not RESERVED & set(rel.parts):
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
    for rel, src in sorted(targets(package_path).items()):
        body = src.read_bytes()
        h.update(f"{rel}\0{len(body)}\0".encode() + body)
    return h.hexdigest()[:16]
