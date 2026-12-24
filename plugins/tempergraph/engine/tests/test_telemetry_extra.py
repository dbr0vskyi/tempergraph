"""The optional packages of the trace export stay optional, and what CI, the guide and the change notes say of it
(TEL-B38, TEL-B61).

No optional package is needed: the extra is taken away by the seam `wire.missing_extra` and by blocking the imports.
"""

from __future__ import annotations

import json
import re
import sys
import tomllib
from pathlib import Path
from typing import Any

import pytest

from tempergraph.constants import ExitCode
from tempergraph.observe.telemetry import config, wire
from tempergraph.store.layout import home_path

from .test_cli import cli
from .test_run import go
from .test_telemetry_delivery import recording, refusing
from .test_telemetry_live import configure, exports, happy, outbox_spans

ENGINE = Path(__file__).resolve().parents[1]
PLUGIN = ENGINE.parent
ROOT = PLUGIN.parents[1]
PACKAGES = ("opentelemetry-sdk", "opentelemetry-exporter-otlp-proto-http", "opentelemetry-exporter-otlp-proto-grpc")


def block_imports(monkeypatch: pytest.MonkeyPatch) -> None:
    """Every import of `opentelemetry` and `grpc` fails, as on a machine without the extra."""
    loaded = [m for m in sys.modules if m.split(".")[0] in ("opentelemetry", "grpc")]
    for module in {"opentelemetry", "grpc", *loaded}:
        monkeypatch.setitem(sys.modules, module, None)


@pytest.mark.parametrize("how", ["seam", "import"])
def test_every_verb_behaves_without_the_extra_apart_from_sending(monkeypatch: pytest.MonkeyPatch, repo: Path,
                                                                 how: str) -> None:  # TEL-AC22, AC 8
    real = wire.missing_extra
    refusing(monkeypatch)
    configure({})
    assert go(repo, happy(), task="T-0").exit_code is ExitCode.FINISHED
    waiting = outbox_spans()
    assert waiting > 0
    verbs = (("list",), ("stats",), ("stats", "flush"))
    with_it = [cli(repo, None, *verb)[0] for verb in verbs]
    with_run = go(repo, happy(), task="T-1").exit_code
    waiting = outbox_spans()

    fake = recording(monkeypatch)  # a receiver that would accept: only the missing extra keeps the spans here
    if how == "seam":
        monkeypatch.setattr(wire, "missing_extra", lambda: True)
    else:
        monkeypatch.setattr(wire, "missing_extra", real)
        block_imports(monkeypatch)
    assert [cli(repo, None, *verb)[0] for verb in verbs] == with_it
    out = go(repo, happy(), task="T-2")
    assert out.exit_code is with_run
    assert out.warnings[0].startswith("no_extra: sink 'obs':"), out.warnings
    assert [r["reason"] for r in exports(repo, "T-2")] == ["no_extra"]
    assert fake.sent == [] and outbox_spans() == waiting and (home_path() / "outbox").is_dir()


def test_the_extra_holds_the_three_packages_and_the_core_none() -> None:  # TEL-AC22, AC 8
    project = tomllib.loads((ENGINE / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    assert sorted(project["optional-dependencies"].get("otel", [])) == sorted(f"{p}>=1.46.2,<2" for p in PACKAGES)
    assert not [d for d in project["dependencies"] if d.startswith(("opentelemetry", "grpcio"))]


def test_the_suite_job_of_ci_installs_the_extra() -> None:  # AC 10
    text = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    job = text.split("\n  suite:\n", 1)[1]
    job = re.split(r"\n  [a-z][\w-]*:\n", job, maxsplit=1)[0]
    assert "pip install -e '.[dev,otel]'" in job


def test_the_guide_section_gives_sinks_this_release_takes(monkeypatch: pytest.MonkeyPatch) -> None:  # AC 9
    text = (PLUGIN / "docs" / "guides" / "running-workflows.guide.md").read_text(encoding="utf-8")
    section = text.split("\n## Read a run as a trace\n", 1)[1].split("\n## ", 1)[0]
    assert "Not built yet" not in section
    for said in ("grpc://localhost:4317", "config/headers/", "stats export", "stats --drops", "not_in_release",
                 "-m pip install 'tempergraph[otel]'"):
        assert said in section, said
    monkeypatch.setattr(wire, "missing_extra", lambda: False)
    examples: list[dict[str, Any]] = [
        entry for block in re.findall(r"```json\n(.*?)```", section, re.S) for entry in json.loads(block)["sinks"]]
    assert examples
    for entry in examples:
        sink = config.read({k: v for k, v in entry.items() if k != "headers_profile"}, home_path())
        assert sink.reason is None, (entry, sink.reason, sink.cause)  # loopback, and nothing of a later slice


def test_one_added_note_says_what_a_user_can_do_and_not_yet() -> None:  # AC 11
    path = ENGINE / "src" / "tempergraph" / "data" / "changelog" / "0.14.0.json"
    entries = json.loads(path.read_text(encoding="utf-8"))["entries"]
    [entry] = [e for e in entries if e["kind"] == "added" and "otlp" in json.dumps(e)]
    assert len(entry["line"].split()) <= 25 and len(entry["line"]) <= 200
    assert "not yet" in entry["line"]


@pytest.mark.parametrize("name, says", [("telemetry-export", "metrics"), ("telemetry-content-levels", "messages"),
                                        ("telemetry-trace-mapping", "`request`")])
def test_the_trace_export_specs_mark_what_is_not_built(name: str, says: str) -> None:  # AC 11
    text = (PLUGIN / "docs" / "specs" / f"{name}.spec.md").read_text(encoding="utf-8")
    marked = [line for line in text.split("\n## Open questions\n")[-1].splitlines() if "Not built yet:" in line]
    assert any(says in line for line in marked), marked
