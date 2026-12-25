"""The workflow catalog and request resolution (CLI-B7, CLI-B8, CLI-B14, CON-B9, UPD-B20 to UPD-B24).

The catalog reads the home registry (`registry.json`, UPD-B20 to UPD-B24) and loads each entry's package by PKG-B15, PKG-B16, PKG-B17
(`tempergraph.package.loader`): both manifests, the interface level, the dependency gate and the source
scan, the import under the package's private name, the build and the outcome.
"""

from __future__ import annotations

import dataclasses
import hashlib
import json
import re
import threading
from collections.abc import Callable, Iterator, Mapping, MutableMapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from tempergraph.constants import SCHEMA
from tempergraph.contracts import Question, ResolveResult, WorkflowSpec
from tempergraph.package.loader import LoadedPackage, PackageNotLoaded
from tempergraph.package.loader import load_package as _load
from tempergraph.store.layout import home_path

TASK_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
TRACKER_KEY = re.compile(r"^[A-Z][A-Z0-9]{0,9}-[0-9]{1,9}$")


class _Known(dict):
    """What the catalog knows of the packages, as a plain dict that every reader sees complete (RVL-B4): a read of it
    first loads each package not yet loaded, so a package that does not load is in `broken` for any reader, as
    before packages loaded on first access. The loader writes to it with the dict's own methods, which read nothing."""

    ensure: Callable[[], None] = staticmethod(lambda: None)

    __hash__ = None

    def __bool__(self) -> bool:
        self.ensure()
        return dict.__len__(self) > 0

    def __repr__(self) -> str:
        self.ensure()
        return dict.__repr__(self)

    def __eq__(self, o: object) -> bool:
        self.ensure()
        return dict.__eq__(self, o)

    def copy(self) -> dict[Any, Any]:
        self.ensure()
        return dict(dict.items(self))

    def put(self, k: Any, v: Any) -> None:
        dict.__setitem__(self, k, v)

    def peek(self, k: Any, default: Any = None) -> Any:
        return dict.get(self, k, default)


def _reading(method: str) -> Callable[..., Any]:
    base = getattr(dict, method)

    def read(self: _Known, *a: Any) -> Any:
        self.ensure()
        return base(self, *a)

    read.__name__ = method
    return read


for _m in ("__getitem__", "get", "__contains__", "__iter__", "__len__", "keys", "values", "items", "pop", "popitem"):
    setattr(_Known, _m, _reading(_m))


class LazySpecs(MutableMapping[str, WorkflowSpec]):
    """The workflows by name. A registered package loads on the first access by its name (RVL-B1, RVL-B2); `names`
    and `registered` list and test names without loading. Iteration, `len`, `items` and `values` load every package
    they list, so a verb that uses the whole mapping sees what it saw before."""

    def __init__(self, initial: Mapping[str, WorkflowSpec] | None = None) -> None:
        self._loaded: dict[str, WorkflowSpec] = dict(initial or {})
        self._pending: dict[str, Path] = {}
        self._registered: set[str] = set()  # every registered name, loaded, broken or not yet loaded
        self._rank: dict[str, int] = {}
        self._load_one: Callable[[str, Path], WorkflowSpec | None] | None = None
        self._lock = threading.RLock()  # two threads asking for one package load it once and both see the result

    def register(self, name: str, path: Path) -> None:
        self._rank.setdefault(name, len(self._rank))
        self._registered.add(name)
        self._pending[name] = path

    def names(self) -> list[str]:
        """Every name registered or loaded, in registry order, loading nothing."""
        return sorted({*self._loaded, *self._registered}, key=lambda n: self._rank.get(n, len(self._rank)))

    def registered(self, name: str) -> bool:
        return name in self._loaded or name in self._registered

    def _fetch(self, name: str) -> None:
        with self._lock:
            path = self._pending.get(name)
            if path is None:
                return
            if self._load_one is not None:
                spec = self._load_one(name, path)  # a package that does not load is recorded as broken by the loader
                if spec is not None:
                    self._loaded[name] = spec
            self._pending.pop(name, None)  # after the load, so a second thread waits at the lock and then sees it

    def load_all(self) -> None:
        for name in list(self._pending):
            self._fetch(name)

    def __getitem__(self, name: str) -> WorkflowSpec:
        if name in self._pending:
            self._fetch(name)
        return self._loaded[name]

    def __setitem__(self, name: str, spec: WorkflowSpec) -> None:
        self._pending.pop(name, None)
        self._registered.discard(name)  # a workflow set by hand shadows the registered one of that name
        self._loaded[name] = spec

    def __delitem__(self, name: str) -> None:
        self._registered.discard(name)
        if name in self._pending:
            self._pending.pop(name)
            if name not in self._loaded:
                return
        del self._loaded[name]

    def __contains__(self, name: object) -> bool:
        if isinstance(name, str) and name in self._pending:
            self._fetch(name)
        return name in self._loaded

    def __iter__(self) -> Iterator[str]:
        self.load_all()
        return iter(sorted(self._loaded, key=lambda n: self._rank.get(n, len(self._rank))))

    def __len__(self) -> int:
        return len(list(iter(self)))


@dataclass(kw_only=True)
class Catalog:
    specs: MutableMapping[str, WorkflowSpec] = field(default_factory=LazySpecs)
    broken: dict[str, str] = field(default_factory=dict)  # name -> not_loaded reason
    broken_detail: dict[str, tuple[str, str]] = field(default_factory=dict)  # name -> (detail, remedy) of an engine_too_old refusal
    packages: dict[str, LoadedPackage] = field(default_factory=dict)  # name -> digests and load findings
    compat: dict[str, str] = field(default_factory=dict)  # name -> VER-B2, VER-B5 state

    def __post_init__(self) -> None:
        if not isinstance(self.specs, LazySpecs):
            self.specs = LazySpecs(self.specs)
        for f in ("broken", "broken_detail", "packages", "compat"):
            known = _Known(getattr(self, f))
            known.ensure = self._load_every_package
            setattr(self, f, known)

    def _load_every_package(self) -> None:
        if isinstance(self.specs, LazySpecs):
            self.specs.load_all()

    def broken_reason(self, name: str) -> tuple[str, str, str] | None:
        """The reason, detail and remedy of a package that did not load, loading only that package (RVL-B1, RVL-B4)."""
        specs = self.specs
        if isinstance(specs, LazySpecs):
            specs._fetch(name)
        reason = self.broken.peek(name)  # type: ignore[attr-defined]
        if reason is None:
            return None
        detail, remedy = self.broken_detail.peek(name, ("", ""))  # type: ignore[attr-defined]
        return reason, detail, remedy

    def names(self) -> list[str]:
        """The workflow names this catalog knows, loading no package."""
        specs = self.specs
        return specs.names() if isinstance(specs, LazySpecs) else list(specs)

    def to_json(self) -> dict[str, Any]:
        list(self.specs)  # a catalog document lists every package, so every one loads
        rows = [{"name": n, "version": s.version, "state": "ok", "description": s.routing.description,
                 "when_to_use": s.routing.when_to_use, "task_kind": s.routing.task_kind, "input": s.input.kind,
                 "units": list(s.order),
                 "workflow_version": self.packages[n].workflow_version if n in self.packages else None,
                 "compatibility": self.compat.get(n)}
                for n, s in sorted(self.specs.items()) if not s.builtin]  # a built-in is no routing target
        rows += [{"name": n, "state": "not_loaded", "reason": r} for n, r in sorted(self.broken.items())]
        return {"schema_version": SCHEMA.get("catalog", 1), "workflows": rows}


def load_package(path: Path) -> WorkflowSpec:
    """PKG-B15, PKG-B16, PKG-B17; read-only, calls no model."""
    return _load(path).spec


def _compat(loaded: LoadedPackage) -> str:
    """VER-B2, VER-B5, read-only and model-free; the state is a catalog column and never refuses on its own."""
    from tempergraph.package.changelog import compatibility
    from tempergraph.package.stamp import read_stamp

    try:
        return str(compatibility(loaded.spec, loaded.root, read_stamp(loaded.root))["state"])
    except (OSError, ValueError):
        return "unknown"


def builtins(cat: Catalog) -> Catalog:
    """The engine's own workflows, added after every package so none can shadow them (UWF-B6, UWF-B5, UWF-B7)."""
    from tempergraph.builtin import upgrade

    dict.pop(cat.broken, upgrade.NAME, None)  # a registered package of that name is never loaded: the built-in takes it
    dict.pop(cat.packages, upgrade.NAME, None)
    cat.specs[upgrade.NAME] = upgrade.workflow()
    return cat


def from_registry(home: Path | None = None) -> Catalog:
    cat = Catalog()
    reg = (home or home_path()) / "registry.json"
    if not reg.exists():
        return builtins(cat)
    try:
        entries = json.loads(reg.read_text(encoding="utf-8")).get("workflows") or []
    except (OSError, ValueError, AttributeError):
        return builtins(cat)
    def load_one(name: str, path: Path) -> WorkflowSpec | None:
        try:
            loaded = _load(path)  # looked up when called, so a package is loaded when first asked for (RVL-B1)
            cat.packages.put(name, loaded)  # type: ignore[attr-defined]
            cat.compat.put(name, _compat(loaded))  # type: ignore[attr-defined]
            return loaded.spec
        except PackageNotLoaded as exc:
            cat.broken.put(name, exc.reason)  # type: ignore[attr-defined]
            if exc.reason == "engine_too_old":
                cat.broken_detail.put(name, (exc.detail, exc.remedy))  # type: ignore[attr-defined]
            return None

    lazy = cat.specs
    assert isinstance(lazy, LazySpecs)
    lazy._load_one = load_one
    for e in entries:
        name = str(e.get("name") or "")
        if name:
            lazy.register(name, Path(str(e.get("path") or "")))
    return builtins(cat)


def _digest(text: str, n: int = 10) -> str:
    return hashlib.sha256(" ".join(text.split()).encode()).hexdigest()[:n]


def resolve_request(spec: WorkflowSpec, words: list[str], inputs: Mapping[str, str], cwd: Path,
                    task_id: str | None = None) -> ResolveResult:
    """Turn a start request into a task source with a stable id; read-only, model-free.

    Without a resolver the id is the request's own: a tracker key as given, else `t-<hash>` of the
    whitespace-normalised text, so the same request finds the same thread (ROP-B1 to ROP-B13)."""
    text = " ".join(words).strip()
    if task_id is not None and not TASK_ID.match(task_id):
        return ResolveResult(status="error", message=f"task id {task_id!r}: 1 to 64 letters, digits, '.', '_' or '-'")
    decl = spec.input
    if decl.kind == "resolver" and decl.resolver is not None:
        try:
            res = decl.resolver.resolve()(text)
        except Exception as exc:  # noqa: BLE001 - a resolver's failure is the workflow's, shown as broken
            raise PackageNotLoaded("resolver", type(exc).__name__) from exc
        if not isinstance(res, ResolveResult):
            raise PackageNotLoaded("resolver", "the resolver did not return a ResolveResult")
        if res.status == "ok":
            res = dataclasses.replace(res, task_id=task_id or res.task_id,
                                      inputs={"request": text, **dict(res.inputs), **dict(inputs)})
        return res
    if not text:
        return ResolveResult(status="needs", questions=(Question(name="request", question="What should the run do?"),))
    merged = {"request": text, **dict(inputs)}
    if decl.kind == "tracker_key":
        if not TRACKER_KEY.match(text):
            return ResolveResult(status="error", message=f"{text!r} is not a tracker key such as ABC-123")
        return ResolveResult(status="ok", task_id=task_id or text, inputs=merged)
    if decl.kind == "file":
        p = (cwd / text).resolve()
        if not p.is_file():
            return ResolveResult(status="error", message=f"{text}: no such file")
        stem = re.sub(r"[^A-Za-z0-9._-]+", "-", p.stem)[:40].strip("-") or "file"
        return ResolveResult(status="ok", task_id=task_id or f"f-{stem}-{_digest(str(p), 6)}",
                             inputs={**merged, "file": str(p)})
    return ResolveResult(status="ok", task_id=task_id or f"t-{_digest(text)}", inputs=merged)
