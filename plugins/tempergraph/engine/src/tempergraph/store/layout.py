"""State-root and home layouts with their manifests (LOS-B7, LOS-B8, LOS-B9, LOS-B10, LOS-B11; WSP-B8, WSP-B9, WSP-B11 OVR-B12).

Read-only callers use the ``*_path`` helpers, which create nothing (OVR-B15). Only
:func:`ensure_state_root` and :func:`ensure_home` create folders, owner-only.
"""

from __future__ import annotations

import os
import socket
import uuid
from datetime import UTC, datetime
from pathlib import Path

from tempergraph import git
from tempergraph.constants import ENGINE_VERSION, STORE_LAYOUT
from tempergraph.docs import read_json, write_json

STATE_DIR = ".tempergraph"


class NotInRepository(Exception):
    pass


class LayoutNewer(Exception):
    pass


def now_iso() -> str:
    return datetime.now(UTC).isoformat(timespec="milliseconds").replace("+00:00", "Z")


ROOT_VAR = "TEMPERGRAPH_STATE_ROOT"


def state_root_path(start_dir: Path) -> Path:
    """`<main checkout>/.tempergraph/`, from git's common directory, whatever the start dir (WSP-AC1).

    Outside git (WSP-B15 to WSP-B18): the declared root, else the nearest folder upward that holds a state root with a
    manifest, else `<start dir>/.tempergraph/`. The home folder is never a state root.
    """
    main = git.main_checkout(start_dir)
    if main is not None:
        return main / STATE_DIR
    home = home_path().resolve()
    declared = os.environ.get(ROOT_VAR)
    if declared:
        root = Path(declared).expanduser()
        root = (root if root.is_absolute() else start_dir / root).resolve()
    else:
        here = start_dir.resolve()
        found = next((d / STATE_DIR for d in (here, *here.parents)
                      if (d / STATE_DIR / "manifest.json").is_file() and (d / STATE_DIR).resolve() != home), None)
        root = found or here / STATE_DIR
    if root.resolve() == home:
        raise NotInRepository(f"{root} is the engine's home folder; start in another folder or name a state root "
                              f"with --state-root or {ROOT_VAR}")
    return root


def outside_git(start_dir: Path) -> bool:
    return git.main_checkout(start_dir) is None


def home_path() -> Path:
    return Path(os.environ.get("TEMPERGRAPH_HOME") or Path.home() / STATE_DIR)


def _manifest(kind: str) -> dict[str, object]:
    return {
        "schema_version": 1,
        "kind": kind,
        "layout": STORE_LAYOUT,
        "engine_version": ENGINE_VERSION,
        "created_at": now_iso(),
    }


def _check_layout(manifest_path: Path) -> None:
    if manifest_path.exists():
        data = read_json(manifest_path, "store_manifest")
        layout = data.get("layout")
        if isinstance(layout, int) and layout > STORE_LAYOUT:
            raise LayoutNewer(f"{manifest_path.parent} has layout {layout}; this engine writes {STORE_LAYOUT}")


def ensure_state_root(root: Path) -> Path:
    """Create the state root (owner-only) with its manifest and its own .gitignore (LOS-B4)."""
    root.mkdir(parents=True, exist_ok=True, mode=0o700)
    os.chmod(root, 0o700)
    manifest = root / "manifest.json"
    _check_layout(manifest)
    if not manifest.exists():
        write_json(manifest, _manifest("state_root"))
    else:  # MIG-B9, MIG-B10, MIG-B5: the first writing verb of a newer engine moves the store forward
        from tempergraph.store import migrate

        migrate.migrate(root, target=STORE_LAYOUT, engine=ENGINE_VERSION, older_live=migrate.older_live)
    ignore = root / ".gitignore"
    if not ignore.exists():
        ignore.write_text("*\n", encoding="utf-8")
        os.chmod(ignore, 0o600)
    for sub in ("config", "checkpoints", "locks", "runs", "engine", "scratch"):
        (root / sub).mkdir(exist_ok=True, mode=0o700)
    return root


def ensure_home(home: Path | None = None) -> Path:
    home = home or home_path()
    home.mkdir(parents=True, exist_ok=True, mode=0o700)
    manifest = home / "manifest.json"
    _check_layout(manifest)
    if not manifest.exists():
        write_json(manifest, _manifest("home"))
    machine = home / "machine.json"
    if not machine.exists():
        write_json(machine, {"schema_version": 1, "machine_id": str(uuid.uuid4()),
                             "label": socket.gethostname(), "created_at": now_iso()})
    return home


def run_dir(root: Path, workflow: str, task_id: str) -> Path:
    return root / "runs" / workflow / task_id


def session_dir(root: Path, workflow: str, task_id: str, session_key: str) -> Path:
    return run_dir(root, workflow, task_id) / "sessions" / session_key


def checkpoint_path(root: Path, workflow: str, fmt: int | None = None) -> Path:
    """The checkpoint database of one checkpoint format (MIG-B12, MIG-B13, MIG-B14): this engine's own unless `fmt` names
    another. Format 1 keeps the plain name, so engines of two formats never share a file."""
    if fmt is None:
        from tempergraph.release import release

        fmt = int(release().get("checkpoint_format") or 1)
    return root / "checkpoints" / (f"{workflow}.sqlite" if fmt == 1 else f"{workflow}.f{fmt}.sqlite")


def lock_path(root: Path, workflow: str, task_id: str) -> Path:
    return root / "locks" / workflow / f"{task_id}.lock"


SHARED_STATE_ROOT_FILES = (
    "ledger.jsonl", "filing-outbox.jsonl", "reports.jsonl", "filing-bindings.json", "runs/aliases.json", "checkpoints/",
    "locks/repository.lock", "locks/pull-request-read/", "tickets/", "engine/", "scratch/", "improve/",
    "outside/",
)
"""What every thread's runs write in the state root outside the thread's run folder and lock files (LOS-B19), as paths
relative to the state root: an entry ending in `/` names a folder and everything under it."""

SHARED_HOME_FILES = (
    "manifest.json", "machine.json", "request_key", "index.json", "stats/", "supervision/", "improve/tickets/",
    "hooks/tickets/", "outbox/", "fleet/",
    "locks/command-turn/",
)
"""What every thread's runs write in the home folder (LOS-B20), as paths relative to the home folder."""


def _shared(rel: str, entries: tuple[str, ...]) -> bool:
    rel = rel.replace("\\", "/")
    parent, _, name = rel.rpartition("/")
    for entry in entries:
        if entry.endswith("/"):
            if rel.startswith(entry):
                return True
            continue
        if rel == entry:
            return True
        # the lock (`<stem>.lock`, as `with_suffix` names it) and the hidden temporary file (`.<name>.<random>`)
        # that the atomic writes leave beside a listed file
        e_parent, _, e_name = entry.rpartition("/")
        stem, dot, _ = e_name.rpartition(".")  # an entry with no suffix (`request_key`) has no lock name
        if parent == e_parent and ((bool(dot) and name == stem + ".lock") or name.startswith(f".{e_name}.")):
            return True
        # the holder record that the run lock writes beside a listed lock (`<stem>.holder.json`) and its hidden
        # temporary file
        if parent == e_parent and e_name.endswith(".lock"):
            holder = stem + ".holder.json"
            if name == holder or name.startswith(f".{holder}."):
                return True
    return False


def shared_file_in_state_root(rel: str) -> bool:
    """Whether `rel`, a path relative to the state root, is a file every thread's runs share (LOS-B19): a listed
    entry, a path under a listed folder, or the lock or temporary file beside a listed file."""
    return _shared(rel, SHARED_STATE_ROOT_FILES)


def shared_file_in_home(rel: str) -> bool:
    """Whether `rel`, a path relative to the home folder, is a file every thread's runs share (LOS-B20)."""
    return _shared(rel, SHARED_HOME_FILES)


def session_key(unit: str, attempt: int, kind: str, item: str | None = None, n: int | None = None) -> str:
    """`<unit>[.<item>].<attempt>.<kind>[.<n>]` (EVT-B8, EVT-B9)."""
    parts = [unit] + ([item] if item else []) + [str(attempt), kind] + ([str(n)] if n is not None else [])
    return ".".join(parts)
