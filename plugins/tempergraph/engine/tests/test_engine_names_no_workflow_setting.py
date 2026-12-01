"""The engine names no workflow setting (task AC 1, AC 2, AC 3; DUR-B11, DUR-B17, FIN-AC6, FIN-AC7).
The fixture's setting is a made-up one (`tier`); the removed word is built from two pieces so that this file never
holds it whole."""

from __future__ import annotations

import contextlib
import json
from pathlib import Path
from typing import Any

import pytest

from tempergraph.catalog import Catalog
from tempergraph.contracts import SettingDecl
from tempergraph.durability.status import status
from tempergraph.run.finalize import FinalizerResult
from tempergraph.store.layout import state_root_path

from . import boundary_scan
from .conftest import hash_tree
from .test_cli import cli
from .test_finalizer_outcomes import happy, skips, spec_with
from .test_run import go, records

WORD = "deliv" + "ery"
TIER = SettingDecl(kind="choice", default="a", choices=("a", "b"), meaning="A tier of the fixture")
SRC = Path(__file__).resolve().parents[1] / "src"


def reads_tier(ctx: Any) -> FinalizerResult:
    return FinalizerResult(outcome="opened", reason=f"tier={ctx.settings['tier']}", url="https://example.test/p/1")


def tier_spec(fn: Any) -> Any:
    return spec_with(fn, settings={"tier": TIER})


def test_ac1_help_omits_the_option_and_the_option_is_refused(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    from tempergraph.cli.main import main

    option = "--" + WORD
    for verb in ("run", "resume"):
        capsys.readouterr()
        with contextlib.suppress(SystemExit):
            main([verb, "--help"])
        assert option not in capsys.readouterr().out, verb
    catalog = Catalog(specs={"demo": tier_spec(skips)})
    before = hash_tree(repo)
    for argv in (("run", "demo", "notes", "--task-id", "X-1"), ("run", "demo", "notes", "--check"),
                 ("resume", "demo", "X-1", "--decision", "proceed")):
        code, _, _ = cli(repo, happy(), *argv, option, "a", catalog=catalog)
        assert code == 2, argv
    assert hash_tree(repo) == before


def test_ac1_no_python_file_under_src_holds_the_word() -> None:
    found = [str(p) for p in SRC.rglob("*.py") if WORD in p.read_text(encoding="utf-8", errors="ignore").lower()]
    assert found == []


def test_ac2_status_carries_no_row_for_the_setting_and_keeps_the_finalizer_result(repo: Path) -> None:
    spec = tier_spec(skips)
    out = go(repo, happy(), spec, task="S-1", flags={"settings.tier": "b"})
    assert out.exit_code == 0, out.message
    root = state_root_path(repo)
    before = hash_tree(root)
    rows = status(root, {"demo": spec})["threads"]
    assert hash_tree(root) == before
    row = next(r for r in rows if r["thread_id"] == "demo/S-1")
    for key in ("thread_id", "workflow", "state", "alive", "pending_gates", "log_path", "exit_code"):
        assert key in row, key
    assert row["finalizer"]["manual_steps"] == ["add a remote", "push the branch"]
    assert WORD not in row and WORD not in json.dumps(row)


def test_ac3_fin_ac6_fin_ac7_a_finalizer_reads_its_setting_from_the_context(repo: Path) -> None:
    spec = tier_spec(reads_tier)
    assert go(repo, happy(), spec, task="F-1", flags={"settings.tier": "b"}).exit_code == 0
    assert go(repo, happy(), spec, task="F-2").exit_code == 0
    reasons = {t: [r for r in records(repo, t) if r["kind"] == "finalize"][0]["reason"] for t in ("F-1", "F-2")}
    assert reasons == {"F-1": "tier=b", "F-2": "tier=a"}


PLUGINS = Path(__file__).resolve().parents[3]
ENGINE = PLUGINS / "tempergraph"
SKIP_DIRS = {"__pycache__", ".git", "node_modules", ".venv", ".mypy_cache", ".pytest_cache", ".ruff_cache", "build", "dist"}


def generated(parts: tuple[str, ...]) -> bool:
    """A path inside a folder a build or an install writes (never tracked): a tool cache, `build`, `dist`, `*.egg-info`."""
    return bool(SKIP_DIRS & set(parts)) or any(part.endswith(".egg-info") for part in parts)


TEXT = {".md", ".py", ".json", ".toml", ".txt", ".yml", ".yaml", ".sh", ".cfg", ".jsonl"}
REMOVED_IDS = r"ROP-B1[6-9]|ROP-AC1[4-7]|DUR-B(?:19|20)\b|DUR-AC(?:19|20)\b"


def text_files(root: Path, skip: tuple[str, ...]) -> list[Path]:
    """Text files under `root`, leaving out dirs in SKIP_DIRS and `docs/<name>` folders in `skip`."""
    out = []
    for p in root.rglob("*"):
        rel = p.relative_to(root).parts
        if not p.is_file() or p.suffix not in TEXT or generated(rel):
            continue
        if any(rel[i] == "docs" and rel[i + 1] in skip for i in range(len(rel) - 1)):
            continue
        out.append(p)
    return out


def test_ac1_no_file_under_src_holds_the_word_data_included() -> None:
    found = []
    for p in SRC.rglob("*"):
        if p.is_file() and not generated(p.relative_to(SRC).parts) and WORD in p.read_text(encoding="utf-8", errors="ignore").lower():
            found.append(str(p))
    assert found == []


def test_ac4_no_live_document_or_test_cites_a_removed_id() -> None:
    import re

    pattern = re.compile(REMOVED_IDS)
    found = [str(p) for p in text_files(PLUGINS, ("plans", "tasks")) if pattern.search(p.read_text(encoding="utf-8", errors="ignore"))]
    assert found == []
    for name in ("run-options.spec.md", "durability-and-resume.spec.md"):
        assert not pattern.search((ENGINE / "docs" / "specs" / name).read_text(encoding="utf-8")), name


def test_ac5_the_0_6_0_change_notes_hold_no_note_for_the_option_or_the_row() -> None:
    doc = json.loads((SRC / "tempergraph" / "data" / "changelog" / "0.6.0.json").read_text(encoding="utf-8"))
    assert doc["engine_version"] == "0.6.0"
    assert [e["id"] for e in doc["entries"]] == [f"E0.6.0-{n}" for n in range(1, 7)]
    for e in doc["entries"]:
        assert WORD not in (e["subject"] + e["note"]).lower(), e["id"]


def test_ac6_no_file_of_the_engine_plugin_names_the_setting() -> None:
    import re

    pattern = re.compile(r"--" + WORD + r"|settings\." + WORD + r"|[\"']" + WORD + r"[\"']")
    found = [str(p) for p in text_files(ENGINE, ("plans", "tasks", "research")) if pattern.search(p.read_text(encoding="utf-8", errors="ignore"))]
    assert found == []


PACKAGE_CODE = '''from tempergraph.api import Gate, Setting, Step, Workflow, text


def check(ctx):
    return None


def workflow():
    return Workflow(
        order=["draft"],
        settings={%(settings)s},
        units={"draft": Step(prompt=text("prompts/draft.md"), tools=["read", "write"], produces={"notes": "file"},
                             summary="Write", timeout_s=60, model="medium", gate=Gate(check=check))},
    )
'''


def write_package(base: Path, workflow: str, settings: tuple[str, ...] = (), *, broken: bool = False) -> Path:
    """A loadable fixture package named `workflow` that declares each of `settings` (made-up names)."""
    root = base / f"{workflow}-tgraph"
    module = workflow.replace("-", "_")
    (root / ".claude-plugin").mkdir(parents=True)
    (root / ".claude-plugin" / "plugin.json").write_text(json.dumps(
        {"name": f"{workflow}-tgraph", "version": "0.1.0", "description": "fixture", "dependencies": ["tempergraph"]}),
        encoding="utf-8")
    (root / "tempergraph.json").write_text(json.dumps(
        {"schema_version": 1, "name": workflow, "entry": f"{module}:workflow", "workflow_api": 1}), encoding="utf-8")
    (root / "prompts").mkdir()
    (root / "prompts" / "draft.md").write_text("Write notes.md.\n", encoding="utf-8")
    (root / "workflow" / module).mkdir(parents=True)
    (root / "workflow" / "pyproject.toml").write_text(
        f'[project]\nname = "tgwf-{workflow}"\nrequires-python = ">=3.11"\ndependencies = []\n', encoding="utf-8")
    decls = ", ".join(f'"{s}": Setting(kind="choice", default="a", choices=["a", "b"], meaning="fixture")' for s in settings)
    code = PACKAGE_CODE % {"settings": decls}
    if broken:
        code = "raise RuntimeError('the fixture declaration is broken')\n"
    (root / "workflow" / module / "__init__.py").write_text(code, encoding="utf-8")
    return root


def write_source(base: Path, files: dict[str, str]) -> Path:
    src = base / "src"
    for rel, text in files.items():
        (src / rel).parent.mkdir(parents=True, exist_ok=True)
        (src / rel).write_text(text, encoding="utf-8")
    return src


COPIES = {
    "a.py": 'x = 1\nname = "fixtureword"\n',
    "b.py": 'y = "settings.fixtureword"\n',
    "sub/c.py": 'z = "--fixtureword"\n',
}


def test_ewb_ac4_ac7_a_literal_a_key_and_an_option_are_hits_naming_file_line_setting_and_package(tmp_path: Path) -> None:
    # EWB-AC4; AC 7: a fixture proves the hit whatever the repository's packages declare
    plugins = tmp_path / "plugins"
    write_package(plugins, "alpha-flow", ("fixtureword",))
    got = boundary_scan.scan(write_source(tmp_path, COPIES), plugins)
    assert len(got) == 3, got
    assert all("fixtureword" in line and "alpha-flow" in line for line in got), got
    joined = "\n".join(got)
    assert "a.py:2" in joined and "b.py:1" in joined and "c.py:1" in joined, got


def test_ewb_ac4_ac7_the_same_folder_without_a_copy_passes_and_comments_and_docstrings_are_no_hit(tmp_path: Path) -> None:
    # EWB-AC4; AC 7: the pass of the pair
    plugins = tmp_path / "plugins"
    write_package(plugins, "alpha-flow", ("fixtureword",))
    clean = {"a.py": '"""A docstring that says fixtureword among other words."""\n# fixtureword in a comment\nx = 1\n',
             "b.py": 'y = "fixtureword-more"\n'}
    assert boundary_scan.scan(write_source(tmp_path, clean), plugins) == []


def test_ewb_ac4_a_dash_and_an_underscore_read_alike(tmp_path: Path) -> None:
    # EWB-AC4
    plugins = tmp_path / "plugins"
    write_package(plugins, "alpha-flow", ("two_words",))
    got = boundary_scan.scan(write_source(tmp_path, {"a.py": 'o = "--two-words"\nq = "-two_words"\n'}), plugins)
    assert len(got) == 2, got


def test_ewb_ac4_the_options_of_a_parser_are_compared_and_named_by_the_function_given(tmp_path: Path) -> None:
    # EWB-AC4: an option set at run time has no source line
    import argparse

    plugins = tmp_path / "plugins"
    write_package(plugins, "alpha-flow", ("fixtureword",))
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers()
    sub.add_parser("go").add_argument("--fixtureword")

    def build() -> None:
        return None

    got = boundary_scan.scan(write_source(tmp_path, {"a.py": "x = 1\n"}), plugins, parser=parser, parser_site=build)
    line = build.__code__.co_firstlineno
    assert len(got) == 1 and "fixtureword" in got[0], got
    assert f"{Path(__file__).name}:{line}:" in got[0], got


def test_ewb_ac5_one_package_then_two_are_read_with_no_edit_and_a_shared_name_gives_one_failure_per_package(tmp_path: Path) -> None:
    # EWB-AC5
    plugins = tmp_path / "plugins"
    src = write_source(tmp_path, {"a.py": 'x = "fixtureword"\ny = "ordinary"\n'})
    write_package(plugins, "alpha-flow", ("fixtureword",))
    assert len(boundary_scan.scan(src, plugins)) == 1
    write_package(plugins, "beta-flow", ("ordinary", "fixtureword"))
    got = boundary_scan.scan(src, plugins)
    assert len(got) == 3, got
    assert sum("alpha-flow" in g for g in got) == 1 and sum("beta-flow" in g for g in got) == 2, got


def test_ewb_ac5_a_package_with_no_setting_passes_and_no_package_fails(tmp_path: Path) -> None:
    # EWB-AC5
    plugins = tmp_path / "plugins"
    write_package(plugins, "alpha-flow", ())
    assert boundary_scan.scan(write_source(tmp_path, {"a.py": 'x = "fixtureword"\n'}), plugins) == []
    empty = tmp_path / "empty"
    empty.mkdir()
    got = boundary_scan.scan(tmp_path / "src", empty)
    assert len(got) == 1 and "no package" in got[0].lower(), got


def test_ewb_ac6_a_package_that_cannot_be_loaded_fails_the_scan_and_names_it_and_repaired_it_is_read(tmp_path: Path) -> None:
    # EWB-AC6
    src = write_source(tmp_path, {"a.py": 'x = "fixtureword"\n'})
    broken = tmp_path / "broken"
    write_package(broken, "gamma-flow", ("fixtureword",), broken=True)
    got = boundary_scan.scan(src, broken)
    assert len(got) == 1 and "gamma-flow" in got[0], got
    repaired = tmp_path / "repaired"
    write_package(repaired, "gamma-flow", ("fixtureword",))
    got = boundary_scan.scan(src, repaired)
    assert len(got) == 1 and "fixtureword" in got[0] and "a.py:1" in got[0], got


def test_ac10_the_tests_of_the_removed_row_and_option_are_gone() -> None:
    tests = Path(__file__).resolve().parent
    assert not (tests / "test_delivery_option.py").exists()
    assert WORD not in (tests / "test_status_finalizer.py").read_text(encoding="utf-8").lower()
