"""Which engine made a report: its build label and the folder it was imported from (EID-B1, EID-B2)."""

from __future__ import annotations

from pathlib import Path

import tempergraph
from tempergraph.constants import ENGINE_VERSION

INSTALLED = "installed"


def _package_dir() -> Path:
    """The folder that holds the `tempergraph` package the running engine was imported from."""
    return Path(tempergraph.__file__).resolve().parents[1]


def build_label(engine_root: Path | None = None) -> str:
    """EID-B1: the version, a hyphen and the first 12 characters of the source digest, or the version alone."""
    from tempergraph.install.environment import source_digest

    root = Path(engine_root) if engine_root is not None else _package_dir().parent
    if not (root / "pyproject.toml").is_file():
        return ENGINE_VERSION
    try:
        return f"{ENGINE_VERSION}-{source_digest(root)[:12]}"
    except OSError:
        return ENGINE_VERSION


def source_label(cwd: Path, package_dir: Path | str | None = None) -> str:
    """EID-B2: the folder that holds the package, relative to `cwd` with `/`, or `installed` outside it."""
    folder = Path(package_dir).resolve() if package_dir is not None else _package_dir()
    try:
        rel = folder.relative_to(Path(cwd).resolve())
    except ValueError:
        return INSTALLED
    return rel.as_posix().strip("/") or "."


def identity(cwd: Path) -> dict[str, str]:
    return {"engine": build_label(), "source": source_label(cwd)}
