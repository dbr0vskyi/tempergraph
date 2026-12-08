"""Private import names for workflow packages (PKG-B15, PKG-B16, PKG-B17 step 3, PKG-B3).

A package's entry module, the folder ``workflow/<module>/``, is imported as ``tgwf_<name>`` (the workflow name
with ``-`` as ``_``), so two packages that both hold a ``checks`` module never collide. The package's own
modules import each other relatively; their callables are recorded as ``tgwf_<name>.<sub>:<qualname>``.

A meta-path finder maps each private name to its folder. The engine process registers a package when it
loads it; a child process (the check worker) gets the same map in its context document and calls
:func:`install` before it imports a callable by reference (CHK-B16).
"""

from __future__ import annotations

import importlib.abc
import importlib.machinery
import importlib.util
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path
from types import ModuleType
from typing import Any

PREFIX = "tgwf_"


def private_name(workflow: str) -> str:
    return PREFIX + workflow.replace("-", "_")


class _SourceLoader(importlib.machinery.SourceFileLoader):
    """Compiles a module from its source file as it is, on every import: it reads no compiled copy and writes none, so
    a rewrite of the same size in the same second as the last modification is never answered by an older text (PKG-B16)."""

    def get_code(self, fullname: str) -> Any:
        return self.source_to_code(self.get_data(self.get_filename(fullname)), self.get_filename(fullname))


class _Finder(importlib.abc.MetaPathFinder):
    def __init__(self) -> None:
        self.roots: dict[str, Path] = {}

    def find_spec(self, fullname: str, path: Sequence[str] | None = None,
                  target: ModuleType | None = None) -> importlib.machinery.ModuleSpec | None:
        top = fullname.partition(".")[0]
        root = self.roots.get(top)
        if root is None:
            return None
        if fullname != top:  # a submodule of a registered package: the path finder finds its file
            found = importlib.machinery.PathFinder.find_spec(fullname, path)
            loader = None if found is None else found.loader
            if found is None or not isinstance(loader, importlib.machinery.SourceFileLoader):
                return found
            return importlib.util.spec_from_file_location(fullname, loader.path, loader=_SourceLoader(fullname, loader.path),
                                                          submodule_search_locations=found.submodule_search_locations)
        init = root / "__init__.py"
        if not init.is_file():
            return None
        return importlib.util.spec_from_file_location(fullname, init, loader=_SourceLoader(fullname, str(init)),
                                                      submodule_search_locations=[str(root)])


_FINDER = _Finder()


def _ensure_finder() -> None:
    if _FINDER not in sys.meta_path:
        sys.meta_path.insert(0, _FINDER)


def _purge(name: str) -> None:
    for mod in [m for m in sys.modules if m == name or m.startswith(name + ".")]:
        del sys.modules[mod]


def register(name: str, folder: Path) -> None:
    """Map a private name to a package's entry folder; a different folder (a new version) drops the old modules."""
    _ensure_finder()
    folder = folder.resolve()
    if _FINDER.roots.get(name) != folder:
        _purge(name)
        importlib.invalidate_caches()
    _FINDER.roots[name] = folder


def import_entry(workflow: str, folder: Path) -> ModuleType:
    """Import afresh: a load compiles every module of the package from its source as it is (PKG-B15, PKG-B16, PKG-B17).
    The finder's loader reads no compiled copy and writes none, so loading (and `audit`, AUD-B6) leaves the package
    byte-for-byte unchanged."""
    name = private_name(workflow)
    register(name, folder)
    _purge(name)
    importlib.invalidate_caches()
    return importlib.import_module(name)


def mapping() -> dict[str, str]:
    """The registered private names, for a child process's context document."""
    return {k: str(v) for k, v in _FINDER.roots.items()}


def install(roots: Mapping[str, str] | None) -> None:
    for name, folder in (roots or {}).items():
        if name.startswith(PREFIX):
            register(name, Path(folder))
