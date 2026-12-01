"""The engine names no workflow setting (task AC 1, AC 2, AC 3, AC 6, AC 7; EWB-B2 to EWB-B5; DUR-B11, DUR-B17,
FIN-AC6, FIN-AC7). This file holds the one scan of EWB-B2: a string literal or an option of the engine's source that
equals a setting a found package declares (`boundary_scan.scan`). No setting name is typed here: the names are read
from the packages found. Beside it, two checks of the file that the earlier removal added are kept, for every
setting a found package declares: the command line refuses `--<setting>` as an unknown argument, and no text file of
the engine plugin holds one of three spellings of it (`text_hits`). The fixture's setting is a made-up one (`tier`);
the word the files of an earlier commit held is built from two pieces so that this file never holds it whole."""

from __future__ import annotations

import contextlib
import json
import re
import subprocess
import tarfile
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

TIER = SettingDecl(kind="choice", default="a", choices=("a", "b"), meaning="A tier of the fixture")
SRC = Path(__file__).resolve().parents[1] / "src"


def reads_tier(ctx: Any) -> FinalizerResult:
    return FinalizerResult(outcome="opened", reason=f"tier={ctx.settings['tier']}", url="https://example.test/p/1")


def tier_spec(fn: Any) -> Any:
    return spec_with(fn, settings={"tier": TIER})


PLUGINS = Path(__file__).resolve().parents[3]
ENGINE = PLUGINS / "tempergraph"


def declared_names() -> list[str]:
    """Every setting name that a package found under `plugins` declares (EWB-B3)."""
    names, failures = boundary_scan.declared(PLUGINS)
    assert failures == [], failures
    return sorted(names)


def test_ewb_ac3_no_literal_or_option_of_the_engine_copies_a_setting_a_package_declares() -> None:
    # EWB-AC3: the source folder and the options of the built command line, against the packages found
    from tempergraph.cli import main as cli_main

    got = boundary_scan.scan(SRC, PLUGINS, parser=cli_main._parser(), parser_site=cli_main._parser)
    assert got == [], "\n".join(got)


OLD_SETTING = "deliv" + "ery"  # the setting that the files of commit d99962eb held; the fixture package declares it
OLD_COMMIT = "d99962eb"


def test_ac7_the_engine_source_of_the_earlier_commit_reports_its_sites(tmp_path: Path) -> None:
    # AC 7: run against the engine source of commit d99962eb, the scan reports the sites measured
    root = PLUGINS.parent
    probe = subprocess.run(["git", "-C", str(root), "cat-file", "-e", f"{OLD_COMMIT}^{{commit}}"],
                           capture_output=True, check=False)
    if probe.returncode != 0:
        pytest.skip(f"commit {OLD_COMMIT} is not in this checkout; the fixture tests prove the hit and the pass")
    archive = tmp_path / "old.tar"
    subprocess.run(["git", "-C", str(root), "archive", "-o", str(archive), OLD_COMMIT,
                    "plugins/tempergraph/engine/src"], check=True)
    out = tmp_path / "old"
    with tarfile.open(archive) as tar:
        tar.extractall(out, filter="data")
    src = out / "plugins" / "tempergraph" / "engine" / "src"
    fixture_plugins = tmp_path / "plugins"
    write_package(fixture_plugins, "alpha-flow", (OLD_SETTING,))
    got = boundary_scan.scan(src, fixture_plugins)
    kinds = {"literal": 0, "key": 0, "option": 0}
    for line in got:
        rel, number = line.split(": ")[0].rsplit(":", 1)
        text = (src / rel).read_text(encoding="utf-8").splitlines()[int(number) - 1]
        if f'"settings.{OLD_SETTING}"' in text:
            kinds["key"] += 1
        elif f'"--{OLD_SETTING}"' in text:
            kinds["option"] += 1
        else:
            kinds["literal"] += 1
    assert kinds == {"literal": 6, "key": 1, "option": 1}, got


def test_ac1_help_omits_an_option_named_for_a_declared_setting_and_the_option_is_refused(
        repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    # AC 1 of the removal (i295r), for every setting a found package declares: `run` and `resume` list no option
    # `--<setting>` and refuse one as an unknown argument, exit 2, with nothing written
    from tempergraph.cli.main import main

    names = declared_names()
    assert names
    catalog = Catalog(specs={"demo": tier_spec(skips)})
    for name in names:
        for option in {"--" + name, "--" + name.replace("_", "-")}:
            for verb in ("run", "resume"):
                capsys.readouterr()
                with contextlib.suppress(SystemExit):
                    main([verb, "--help"])
                assert option not in capsys.readouterr().out.split(), (verb, option)
            before = hash_tree(repo)
            for argv in (("run", "demo", "notes", "--task-id", "X-1"), ("run", "demo", "notes", "--check"),
                         ("resume", "demo", "X-1", "--decision", "proceed")):
                capsys.readouterr()
                code, _, err = cli(repo, happy(), *argv, option, "a", catalog=catalog)
                said = err + capsys.readouterr().err
                assert code == 2 and "unrecognized arguments" in said and option in said, (argv, option, said)
            assert hash_tree(repo) == before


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
    shown = json.dumps(row)
    for name in declared_names():
        assert name not in row and f'"{name}":' not in shown, name


def test_ac3_fin_ac6_fin_ac7_a_finalizer_reads_its_setting_from_the_context(repo: Path) -> None:
    spec = tier_spec(reads_tier)
    assert go(repo, happy(), spec, task="F-1", flags={"settings.tier": "b"}).exit_code == 0
    assert go(repo, happy(), spec, task="F-2").exit_code == 0
    reasons = {t: [r for r in records(repo, t) if r["kind"] == "finalize"][0]["reason"] for t in ("F-1", "F-2")}
    assert reasons == {"F-1": "tier=b", "F-2": "tier=a"}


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


def test_ac4_no_live_document_or_test_cites_a_removed_id() -> None:
    pattern = re.compile(REMOVED_IDS)
    found = [str(p) for p in text_files(PLUGINS, ("plans", "tasks")) if pattern.search(p.read_text(encoding="utf-8", errors="ignore"))]
    assert found == []
    for name in ("run-options.spec.md", "durability-and-resume.spec.md"):
        assert not pattern.search((ENGINE / "docs" / "specs" / name).read_text(encoding="utf-8")), name


OTHER_TOOLS_OPTIONS = "executor-*.spec.md"  # specs of the executors: they list the options of other tools' command lines


def spellings(name: str) -> tuple[re.Pattern[str], re.Pattern[str]]:
    """`(option, key or quoted)`: the three spellings in which a text names the setting `name`, `-` and `_` read
    alike: the option `--<name>`, the key `settings.<name>`, and the name alone between single or double quotes.
    The bare word is no hit, so a setting called by a common word does not fail on prose that uses the word."""
    word = "[-_]".join(re.escape(part) for part in re.split("[-_]", name))
    option = re.compile(rf"(?<![\w-])--{word}(?![\w-])")
    named = re.compile(rf"(?<![\w.])settings\.{word}(?![\w-])|\"{word}\"|'{word}'")
    return option, named


def text_hits(root: Path, names: list[str]) -> list[str]:
    """`<file>:<line>: <setting>` for each spelling of a name in a text file under `root`. Left out: the records
    under `docs/plans`, `docs/tasks` and `docs/research`, folders a build or an install writes, and, for the option
    spelling only, the specs of the executors."""
    out = []
    for path in sorted(text_files(root, ("plans", "tasks", "research"))):
        text = path.read_text(encoding="utf-8", errors="ignore")
        for name in names:
            option, named = spellings(name)
            found = list(named.finditer(text))
            if not path.match(OTHER_TOOLS_OPTIONS):
                found += option.finditer(text)
            out += [f"{path.relative_to(root).as_posix()}:{text.count(chr(10), 0, m.start()) + 1}: {name}" for m in found]
    return sorted(out)


def test_ac6_no_text_file_of_the_engine_plugin_names_a_setting_a_package_declares() -> None:
    # AC 1 and AC 6 of the removal (i295r), for every setting a found package declares: the engine plugin's source
    # with its data files, its specs, decision records, guides, skills, hooks and tests
    names = declared_names()
    assert names
    assert len(text_files(ENGINE, ("plans", "tasks", "research"))) > 100
    got = text_hits(ENGINE, names)
    assert got == [], "\n".join(got)


def test_ac6_the_text_scan_hits_the_three_spellings_and_not_the_bare_word(tmp_path: Path) -> None:
    root = tmp_path / "plugin"
    files = {
        "docs/specs/a.spec.md": "Start with `--two-words b`.\nA word: two_words, and a longer one: --two-words-more.\n",
        "docs/guides/b.guide.md": "Set `settings.two_words=b`.\n",
        "engine/src/data/c.json": '{"two_words": 1}\n',
        "skills/run/SKILL.md": "The two_words of prose are no hit, nor is mysettings.two_words2.\n",
        "docs/specs/executor-other.spec.md": "The tool takes `--two_words`.\n",
        "docs/plans/d.plan.md": "A record may say --two_words.\n",
    }
    for rel, text in files.items():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text(text, encoding="utf-8")
    assert text_hits(root, ["two_words"]) == [
        "docs/guides/b.guide.md:1: two_words", "docs/specs/a.spec.md:1: two_words", "engine/src/data/c.json:1: two_words"]


def test_ac5_the_0_6_0_change_notes_hold_no_note_for_the_option_or_the_row() -> None:
    doc = json.loads((SRC / "tempergraph" / "data" / "changelog" / "0.6.0.json").read_text(encoding="utf-8"))
    assert doc["engine_version"] == "0.6.0"
    assert [e["id"] for e in doc["entries"]] == [f"E0.6.0-{n}" for n in range(1, 7)]
    for e in doc["entries"]:
        for name in declared_names():
            text = (e["subject"] + e["note"]).lower()
            assert f"--{name}" not in text and f"settings.{name}" not in text, (e["id"], name)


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
