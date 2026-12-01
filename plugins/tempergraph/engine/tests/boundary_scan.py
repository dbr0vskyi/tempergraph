"""The scan of the engine-workflow boundary (EWB-B2 to EWB-B5): which sites of a source folder copy a setting name
that a package found under a plugins folder declares. No name is typed here; the names are read from the packages."""

from __future__ import annotations

import argparse
import ast
from collections.abc import Callable
from pathlib import Path

from tempergraph.package.loader import PackageNotLoaded, load_package

SKIP_DIRS = {"__pycache__", ".git", "node_modules", ".venv", ".mypy_cache", ".pytest_cache", ".ruff_cache", "build", "dist"}


def _generated(parts: tuple[str, ...]) -> bool:
    return bool(SKIP_DIRS & set(parts)) or any(part.endswith(".egg-info") for part in parts)


def declared(plugins: Path) -> tuple[dict[str, list[str]], list[str]]:
    """`(setting name -> packages that declare it, failure lines)`: each package is found by its `tempergraph.json`
    and loaded; one that cannot be loaded, or none found, is a failure that names it."""
    names: dict[str, list[str]] = {}
    failures: list[str] = []
    roots = sorted(p.parent for p in plugins.glob("*/tempergraph.json"))
    if not roots:
        return names, [f"no package found under {plugins}: the scan would check nothing"]
    for root in roots:
        try:
            spec = load_package(root).spec
        except PackageNotLoaded as exc:
            failures.append(f"{root.name}: the package could not be loaded ({exc})")
            continue
        for name in spec.settings:
            names.setdefault(str(name), []).append(root.name)
    return names, failures


def _key(text: str) -> str:
    return text.replace("-", "_")


def _match(value: str, names: dict[str, list[str]]) -> list[str]:
    """The declared names that `value` copies: the name, `settings.<name>`, or an option `--<name>`."""
    keyed = {_key(n): n for n in names}
    hits = []
    for candidate in (value, value.removeprefix("settings."), value.lstrip("-") if value.startswith("-") else None):
        if candidate is not None and _key(candidate) in keyed and keyed[_key(candidate)] not in hits:
            hits.append(keyed[_key(candidate)])
    return hits


def _lines(site: str, hits: list[str], names: dict[str, list[str]]) -> list[str]:
    return [f"{site}: {name} (declared by {package})" for name in hits for package in names[name]]


def scan(src: Path, plugins: Path, *, parser: argparse.ArgumentParser | None = None,
         parser_site: Callable[..., object] | None = None) -> list[str]:
    """One failure line `<file>:<line>: <setting> (declared by <package>)` for each site and setting."""
    names, failures = declared(plugins)
    if not names:
        return failures
    for path in sorted(src.rglob("*.py")):
        rel = path.relative_to(src)
        if _generated(rel.parts):
            continue
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"))
        except (OSError, SyntaxError, UnicodeDecodeError):
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                failures += _lines(f"{rel.as_posix()}:{node.lineno}", _match(node.value, names), names)
    if parser is not None:
        code = getattr(parser_site, "__code__", None)
        site = f"{Path(code.co_filename).name}:{code.co_firstlineno}" if code else "<parser>:0"
        for option in _options(parser):
            failures += _lines(site, _match(option, names), names)
    return failures


def _options(parser: argparse.ArgumentParser) -> list[str]:
    out: list[str] = []
    for action in parser._actions:  # noqa: SLF001 - argparse has no public listing of its actions
        out += action.option_strings
        if isinstance(action, argparse._SubParsersAction):  # noqa: SLF001
            for sub in action.choices.values():
                out += _options(sub)
    return out
