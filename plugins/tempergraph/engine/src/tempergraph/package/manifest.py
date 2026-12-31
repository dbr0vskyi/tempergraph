"""The two manifests and the Python half's `pyproject.toml` (PKG-B11, PKG-B12, PKG-B13); read without import or model."""

from __future__ import annotations

import json
import re
import tomllib
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Any

from tempergraph.contracts import InstalledFiles, PackageManifest
from tempergraph.model.validate import Finding

# A workflow package's plugin name is its workflow name plus PLUGIN_SUFFIX (PKG-B13, ADR `a-workflow-plugin-name-is-the-workflow-name-plus-tgraph`), so a
# tempergraph workflow is recognisable by name wherever Claude Code lists plugins. The workflow name stays short:
# it is what `run` takes, the registry key, the run folder and the `tgwf-<name>` distribution.
PLUGIN_SUFFIX = "-tgraph"
PLUGIN_NAME_MAX = 64  # the plugin name is part of namespaced tool and skill names; kept well inside their caps
NAME_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")  # a workflow name, kebab-case
RESERVED_PREFIXES = ("claude-", "anthropic-", "anthropics-", "cc-plugin-")  # Claude Code reserves these
ENTRY_RE = re.compile(r"^([A-Za-z_][A-Za-z0-9_]*):([A-Za-z_][A-Za-z0-9_]*)$")
DOCS_RE = re.compile(r"^(provisional|[a-z0-9][a-z0-9._-]{0,63})$")
MIN_ENGINE_RE = re.compile(r"[0-9]+\.[0-9]+\.[0-9]+")  # PEM-B1: exactly three whole numbers
PLUGIN_JSON = Path(".claude-plugin") / "plugin.json"
ENGINE_JSON = Path("tempergraph.json")
PYPROJECT = Path("workflow") / "pyproject.toml"

# The dependency gate (PKG-B18): a PEP 508 name, optional extras, optional version specifiers and an
# optional environment marker. Direct references (`@ url`), paths and installer options are refused.
_REQ_NAME = r"[A-Za-z0-9](?:[A-Za-z0-9._-]*[A-Za-z0-9])?"
_REQ_SPEC = r"(?:===|==|!=|~=|>=|<=|<|>)\s*[A-Za-z0-9.*+!_-]+"
REQUIREMENT_RE = re.compile(
    rf"^\s*(?P<name>{_REQ_NAME})\s*(?:\[\s*{_REQ_NAME}(?:\s*,\s*{_REQ_NAME})*\s*\])?\s*"
    rf"(?:\(?\s*{_REQ_SPEC}(?:\s*,\s*{_REQ_SPEC})*\s*\)?)?\s*"
    r"(?:;\s*[A-Za-z0-9_.\s'\"<>=!~()-]+)?$"
)
ENGINE_DISTRIBUTIONS = frozenset({"tempergraph"})


@dataclass(frozen=True, kw_only=True)
class Manifests:
    plugin: dict[str, Any]
    engine: PackageManifest

    @property
    def module(self) -> str:
        return self.engine.entry.partition(":")[0]

    @property
    def function(self) -> str:
        return self.engine.entry.partition(":")[2]

    @property
    def version(self) -> str:
        return str(self.plugin.get("version") or "0.0.0")


@dataclass(frozen=True, kw_only=True)
class Pyproject:
    name: str
    requires_python: str
    dependencies: tuple[str, ...]


def plugin_name(workflow: str) -> str:
    """The plugin name of the workflow package for `workflow` (ADR `a-workflow-plugin-name-is-the-workflow-name-plus-tgraph`)."""
    return workflow + PLUGIN_SUFFIX


def workflow_name(name: str) -> str:
    """The workflow name a person may also type as its plugin name: `notes-tgraph` -> `notes`."""
    return name[: -len(PLUGIN_SUFFIX)] if name.endswith(PLUGIN_SUFFIX) and len(name) > len(PLUGIN_SUFFIX) else name


def name_problem(name: str) -> str | None:
    """Why `name` cannot be a workflow name, or None (PKG-B13)."""
    if not NAME_RE.match(name):
        return f"workflow name {name!r} is not kebab-case (lower-case letters, digits and hyphens)"
    if name.endswith(PLUGIN_SUFFIX):
        return (f"workflow name {name!r} ends in {PLUGIN_SUFFIX!r}; the suffix belongs to the plugin name only, "
                f"so name the workflow {workflow_name(name)!r}")
    if len(plugin_name(name)) > PLUGIN_NAME_MAX:
        return (f"workflow name {name!r} is too long: its plugin name {plugin_name(name)!r} must be at most "
                f"{PLUGIN_NAME_MAX} characters")
    if name.startswith(RESERVED_PREFIXES):
        return f"workflow name {name!r} starts with a prefix Claude Code reserves ({', '.join(RESERVED_PREFIXES)})"
    return None


def _err(code: str, message: str, severity: str = "error") -> Finding:
    return Finding(code, None, message, severity)  # type: ignore[arg-type]


def _object(path: Path) -> dict[str, Any] | Finding:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return _err("manifest", f"{path.name} is missing")
    except (OSError, ValueError) as exc:
        return _err("manifest", f"{path.name}: {type(exc).__name__}")
    if not isinstance(data, dict):
        return _err("manifest", f"{path.name} is not a JSON object")
    return data


def _step_pattern(p: Any) -> bool:
    return isinstance(p, str) and bool(p.strip()) and not p.startswith(("/", "\\")) and ".." not in p.split("/")


def _installed_entry(e: Any) -> bool:
    """CWS-B2: two strings, neither absolute nor with a `..`, and no `into` in `.git` or `.tempergraph`."""
    if not isinstance(e, dict) or not all(_step_pattern(e.get(k)) and ".." not in str(e.get(k)).split("\\")
                                          for k in ("files", "into")):
        return False
    return not {".git", ".tempergraph"} & set(PurePosixPath(e["into"]).parts)


def step_files(package_path: Path, patterns: Iterable[str]) -> dict[str, bytes]:
    """PKG-B13: the files a package declares that its steps read at run time, by package-relative path."""
    out: dict[str, bytes] = {}
    root = Path(package_path)
    for pattern in patterns:
        if not _step_pattern(pattern):
            continue
        for p in sorted(root.glob(pattern)):
            if p.is_file():
                out[p.relative_to(root).as_posix()] = p.read_bytes()
    return out


def declared_step_files(package_path: Path | None) -> tuple[str, ...]:
    """The `step_files` patterns of a package's `tempergraph.json`, or none when it cannot be read."""
    if package_path is None:
        return ()
    got = read_manifest(Path(package_path))
    return () if isinstance(got, list) else tuple(got.step_files)


def over_budget(package_path: Path | None, budgets: Mapping[str, int] | None = None) -> list[tuple[str, int, int]]:
    """PKG-B26: (file, characters, budget) for each package file above the smallest budget whose glob matches it."""
    if package_path is None:
        return []
    if budgets is None:
        got = read_manifest(Path(package_path))
        budgets = {} if isinstance(got, list) else got.text_budgets
    limits: dict[str, int] = {}
    for pattern, most in budgets.items():
        for p in Path(package_path).glob(pattern):
            if p.is_file():
                rel = p.relative_to(package_path).as_posix()
                limits[rel] = min(most, limits.get(rel, most))
    out = []
    for rel, most in sorted(limits.items()):
        try:
            n = len((Path(package_path) / rel).read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError):
            continue
        if n > most:
            out.append((rel, n, most))
    return out


def improvement_findings(engine: Mapping[str, Any]) -> list[Finding]:
    """ICAP-B20: a warning for an `improvement` block that is not an object and for an `improvement.issue_cap` that
    is not a whole number from 0 to 50; either declares no cap."""
    improvement = engine.get("improvement")
    if improvement is not None and not isinstance(improvement, dict):
        return [_err("manifest-field-invalid", "tempergraph.json improvement must be an object, such as "
                     "{\"issue_cap\": 2}; the package declares no cap", "warning")]
    found: list[Finding] = []
    if isinstance(improvement, dict) and "aims" in improvement:  # AIM-B2: refused, each problem by its full path
        from tempergraph.improve.aims import problems

        found = [_err("manifest-field-invalid", f"tempergraph.json {p}") for p in problems(improvement["aims"])]
    if isinstance(improvement, dict) and "issue_cap" in improvement:
        cap = improvement["issue_cap"]
        if not (isinstance(cap, int) and not isinstance(cap, bool) and 0 <= cap <= 50):
            found.append(_err("manifest-field-invalid", f"tempergraph.json improvement.issue_cap {cap!r} must be a "
                              "whole number from 0 to 50; the package declares no cap", "warning"))
    if isinstance(improvement, dict):  # LLIM-B3: each of the eight other keys out of range declares no cap
        from tempergraph.settings import LIMIT_KEYS, SettingError, package_limit

        for key in LIMIT_KEYS:
            if key in improvement:
                try:
                    package_limit(key, improvement[key])
                except SettingError as exc:
                    found.append(_err("manifest-field-invalid", f"tempergraph.json improvement.{key} "
                                      f"{improvement[key]!r} is not valid ({exc}); the package declares no cap",
                                      "warning"))
    return found


def improvement_findings_of(package_path: Path) -> list[Finding]:
    """`improvement_findings` of the package's `tempergraph.json`; none when it cannot be read (the manifest read says so)."""
    doc = _object(package_path / ENGINE_JSON)
    return [] if isinstance(doc, Finding) else improvement_findings(doc)


def read_manifests(package_path: Path) -> Manifests | list[Finding]:
    """Step 1 of PKG-B15, PKG-B16, PKG-B17: both manifests, the plugin name is the workflow name plus `-tgraph`,
    `schema_version` known; no import, no model."""
    plugin = _object(package_path / PLUGIN_JSON)
    engine = _object(package_path / ENGINE_JSON)
    found = [f for f in (plugin, engine) if isinstance(f, Finding)]
    if found:
        return found
    assert isinstance(plugin, dict) and isinstance(engine, dict)
    out: list[Finding] = []
    if engine.get("schema_version") != 1:
        out.append(_err("manifest", f"tempergraph.json schema_version {engine.get('schema_version')!r} is unknown"))
    name = engine.get("name")
    problem = name_problem(name) if isinstance(name, str) else f"tempergraph.json name {name!r} is not a string"
    if problem:
        out.append(_err("manifest", f"tempergraph.json: {problem}"))
    elif plugin.get("name") != plugin_name(str(name)):
        out.append(_err("plugin-name-suffix", f"plugin.json name is {plugin.get('name')!r}; a workflow package's "
                        f"plugin name is its workflow name plus {PLUGIN_SUFFIX!r}: {plugin_name(str(name))!r} "
                        f"(tempergraph.json name {name!r})"))
    entry = engine.get("entry")
    if not isinstance(entry, str) or not ENTRY_RE.match(entry):
        out.append(_err("manifest", f"entry {entry!r} must be <module>:<function>"))
    api = engine.get("workflow_api")
    if not isinstance(api, int) or isinstance(api, bool) or api < 1:
        out.append(_err("manifest", f"workflow_api {api!r} must be a positive integer"))
    docs = engine.get("docs", "provisional")
    if not isinstance(docs, str) or not DOCS_RE.match(docs):
        out.append(_err("manifest", f"docs {docs!r} must be 'provisional' or a rule set id"))
    surfaces = engine.get("surfaces", {})
    if not isinstance(surfaces, dict):
        out.append(_err("manifest", "surfaces must map an executor to a surface form"))
    audit = engine.get("audit", {})
    if not isinstance(audit, dict):
        out.append(_err("manifest", "audit must be an object, such as {\"ignore\": [...]} (AUD-B14)"))
    step_files = engine.get("step_files", [])
    if not isinstance(step_files, list) or not all(_step_pattern(p) for p in step_files):
        out.append(_err("manifest", "step_files must be a list of package-relative glob patterns, such as "
                        "[\"rules/*.rule.md\"], with no absolute path and no `..`"))
    installed = engine.get("installed_files", [])
    if not isinstance(installed, list):
        out.append(_err("manifest", "installed_files must be a list of entries such as "
                        "{\"files\": \"rules/*.md\", \"into\": \"docs/rules\"}"))
    else:
        out += [_err("manifest", f"installed_files entry {json.dumps(e)} must give `files`, a package-relative glob, "
                     "and `into`, a repository folder outside `.git` and `.tempergraph`, with no absolute path and "
                     "no `..`") for e in installed if not _installed_entry(e)]
        from tempergraph.package import installed as placed

        good = [InstalledFiles(files=e["files"], into=e["into"]) for e in installed if _installed_entry(e)]
        out += [_err("manifest", f"installed_files matches {name}, which is a link or leads out of the package "
                     "folder: a package installs its own files only") for name in placed.refused_by(package_path, good)]
    budgets = engine.get("text_budgets", {})
    if not isinstance(budgets, dict) or not all(
            isinstance(k, str) and _step_pattern(k) and isinstance(v, int) and not isinstance(v, bool) and v > 0
            for k, v in budgets.items()):
        out.append(_err("manifest", "text_budgets must map a package-relative glob to a positive number of "
                        "characters, such as {\"prompts/*.md\": 12000}"))
    min_engine = engine.get("min_engine")
    if "min_engine" in engine and not (isinstance(min_engine, str) and MIN_ENGINE_RE.fullmatch(min_engine)):
        out.append(_err("manifest", f"min_engine {min_engine!r} must be three whole numbers separated by dots, "
                        "such as \"0.12.0\""))
    unknown = set(engine) - {"schema_version", "name", "entry", "workflow_api", "docs", "surfaces", "audit",
                             "step_files", "text_budgets", "improvement", "min_engine", "installed_files"}
    if unknown:
        out.append(_err("manifest-field-unknown", f"tempergraph.json fields {sorted(unknown)} are unknown "
                        "(the version comes from plugin.json)", "warning"))
    out += improvement_findings(engine)
    if any(f.severity == "error" for f in out):
        return out
    return Manifests(plugin=plugin, engine=PackageManifest(
        schema_version=1, name=str(name), entry=str(entry), workflow_api=int(api or 0), docs=str(docs),
        surfaces=dict(surfaces), audit=dict(audit), step_files=tuple(step_files), text_budgets=dict(budgets),
        min_engine=min_engine if isinstance(min_engine, str) else None,
        installed_files=tuple(InstalledFiles(files=e["files"], into=e["into"]) for e in installed)))


def read_manifest(package_path: Path) -> PackageManifest | list[Finding]:
    """The PKG-B13, PKG-B15 contract: the engine manifest, or the findings that stop it loading."""
    got = read_manifests(package_path)
    return got if isinstance(got, list) else got.engine


def read_pyproject(package_path: Path) -> Pyproject | Finding:
    path = package_path / PYPROJECT
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return _err("pyproject-missing", "workflow/pyproject.toml is missing")
    except (OSError, ValueError) as exc:
        return _err("pyproject-invalid", f"workflow/pyproject.toml: {type(exc).__name__}")
    project = data.get("project")
    if not isinstance(project, dict):
        return _err("pyproject-invalid", "workflow/pyproject.toml has no [project] table")
    deps = project.get("dependencies", [])
    if not isinstance(deps, list) or not all(isinstance(d, str) for d in deps):
        return _err("pyproject-invalid", "[project].dependencies must be a list of strings")
    return Pyproject(name=str(project.get("name") or ""), requires_python=str(project.get("requires-python") or ""),
                     dependencies=tuple(deps))


def requirement_name(line: str) -> str | None:
    m = REQUIREMENT_RE.match(line)
    return None if m is None else m.group("name")


def normalized(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def gate_dependencies(deps: tuple[str, ...]) -> list[Finding]:
    """The dependency gate (PKG-B18): a refusal makes the package `not_loaded: dependency_refused`."""
    out = []
    for line in deps:
        name = requirement_name(line)
        if name is None:
            out.append(_err("dependency_refused", f"{line!r} is not a plain requirement (name, extras, "
                            "version specifiers, marker); direct references and options are refused"))
        elif normalized(name) in ENGINE_DISTRIBUTIONS:
            out.append(_err("dependency_refused", f"{line!r}: the engine is not a workflow dependency"))
    return out
