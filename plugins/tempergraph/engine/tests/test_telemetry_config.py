"""The settings of an `otlp` sink, its refusals and its key (TEL-B49 to TEL-B51, TEL-B59, TEL-B62, CST-B32).

No test needs the optional packages or reaches a host: the resolver and `wire.missing_extra` are replaced.
"""

from __future__ import annotations

import json
import socket
import stat
import subprocess
import sys
import threading
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from tempergraph.api import Setting
from tempergraph.catalog import Catalog
from tempergraph.observe import sinks
from tempergraph.observe.telemetry import config, delivery, wire
from tempergraph.store.layout import home_path, state_root_path

from .fixtures.workflows import two_step
from .test_cli import cli, happy

# TEL-B51, written out so that a word added to the engine alone is noticed.
WORDS = {"not_local", "unresolved", "bad_setting", "not_in_release", "no_extra", "no_headers", "moved", "redirect",
         "full", "failed"}
CANARY = "k-canary-9"
LOOPBACK = "http://localhost:6006/v1/traces"


def resolver(*addresses: str) -> Callable[..., list[Any]]:
    def lookup(host: str, port: Any, *_a: object, **_k: object) -> list[Any]:
        if not addresses:
            raise socket.gaierror("no such host")
        return [(socket.AF_INET6 if ":" in a else socket.AF_INET, socket.SOCK_STREAM, 6, "", (a, port))
                for a in addresses]

    return lookup


@pytest.fixture(autouse=True)
def offline(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(socket, "getaddrinfo", resolver("127.0.0.1", "::1"))
    monkeypatch.setattr(wire, "missing_extra", lambda: False)


def read(home: Path, **settings: object) -> config.OtlpSink:
    out = config.read({"name": "obs", "kind": "otlp", "endpoint": LOOPBACK, **settings}, home)
    assert out.reason is None or out.reason in WORDS
    return out


def header_file(folder: Path, name: str, text: str) -> None:
    (folder / "config" / "headers").mkdir(parents=True, exist_ok=True)
    (folder / "config" / "headers" / name).write_text(text, encoding="utf-8")


def test_a_sink_with_only_an_endpoint_takes_the_defaults(tmp_path: Path) -> None:  # TEL-AC16, AC 3
    s = read(tmp_path)
    assert s.reason is None
    assert (s.signals, s.local_only, s.content, s.private_hosts) == (("traces",), True, "none", ())
    assert (s.conventions, s.max_text_chars, s.max_wait_s, s.semconv) == ("genai", 16_000, 15, "1.41.0")
    assert (s.user, s.repo, s.headers_profile, s.headers) == ("hash", "hash", None, ())


@pytest.mark.parametrize(("endpoint", "scheme", "port"), [
    ("grpc://localhost", "grpc", 4317), ("grpcs://localhost", "grpcs", 4317), ("http://localhost", "http", 80),
    ("https://localhost", "https", 443), ("grpc://[::1]:9999", "grpc", 9999)])
def test_the_endpoint_gives_the_scheme_and_port(tmp_path: Path, endpoint: str, scheme: str,
                                               port: int) -> None:  # AC 3
    s = read(tmp_path, endpoint=endpoint)
    assert (s.reason, s.scheme, s.port) == (None, scheme, port)


@pytest.mark.parametrize("settings", [
    {"endpoint": "localhost:6006"}, {"endpoint": "ftp://localhost"}, {"endpoint": "http://"},
    {"endpoint": "http://localhost:nope"}, {"endpoint": None}, {"content": "all"}, {"conventions": "openai"},
    {"signals": ["logs"]}, {"signals": "traces"}, {"user": "email"}, {"repo": "none"}, {"local_only": "yes"},
    {"private_hosts": "example.test"}, {"max_text_chars": 0}, {"max_wait_s": "15"}, {"max_wait_s": -1},
    {"headers_profile": "../other"}, {"semconv": "1.40.0"},
])
def test_a_bad_value_is_refused(tmp_path: Path, settings: dict[str, Any]) -> None:  # TEL-AC16, TEL-AC8, AC 4
    assert read(tmp_path, **settings).reason == "bad_setting"


@pytest.mark.parametrize("settings", [
    {"local_only": True}, {"local_only": False}, {"private_hosts": []}, {"content": "messages"},
    {"content": "tools"}, {"signals": ["metrics"]}, {"signals": ["traces", "metrics"]},
])
def test_what_is_not_in_this_release_is_refused(tmp_path: Path, settings: dict[str, Any]) -> None:  # TEL-AC8, AC 4
    assert read(tmp_path, **settings).reason == "not_in_release"


def test_what_this_release_has_is_accepted(tmp_path: Path) -> None:  # TEL-AC8, AC 4
    s = read(tmp_path, semconv="1.41.0", content="none", max_text_chars=10, signals=["traces"], conventions="both",
             user="none", repo="name", max_wait_s=5)
    assert s.reason is None and (s.max_text_chars, s.conventions, s.max_wait_s) == (10, "both", 5)


@pytest.mark.parametrize(("addresses", "word"), [
    (("127.0.0.1",), None), (("127.8.8.8", "::1"), None), (("::ffff:127.0.0.1",), None),
    (("203.0.113.7",), "not_in_release"), (("10.1.2.3",), "not_in_release"),
    (("::ffff:10.1.2.3",), "not_in_release"), (("127.0.0.1", "203.0.113.7"), "not_in_release"),
    ((), "unresolved"),
])
def test_only_a_loopback_host_is_accepted(tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
                                          addresses: tuple[str, ...], word: str | None) -> None:  # TEL-AC8, AC 4
    monkeypatch.setattr(socket, "getaddrinfo", resolver(*addresses))
    s = read(tmp_path, endpoint="http://collector.test:6006")
    assert s.reason == word
    assert word is None or "collector.test" in s.cause


def test_a_slow_lookup_is_unresolved_within_max_wait(tmp_path: Path,
                                                     monkeypatch: pytest.MonkeyPatch) -> None:  # TEL-AC8, AC 4
    release = threading.Event()

    def slow(*_a: object, **_k: object) -> list[Any]:
        release.wait(30)
        return []

    monkeypatch.setattr(socket, "getaddrinfo", slow)
    began = time.monotonic()
    try:
        s = read(tmp_path, max_wait_s=0.2)
    finally:
        release.set()
    assert s.reason == "unresolved" and time.monotonic() - began < 3
    assert 0.2 <= s.preflight_s < 3  # the time the lookup took counts against the sink's wait


def test_a_missing_extra_disables_the_sink(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # TEL-AC16
    monkeypatch.setattr(wire, "missing_extra", lambda: True)
    assert read(tmp_path).reason == "no_extra"
    assert read(tmp_path, content="tools").reason == "not_in_release"  # the first word that applies


def test_header_lines_come_from_the_home_folder(tmp_path: Path) -> None:  # TEL-AC16, AC 3
    home, root = tmp_path / "home", tmp_path / "root"
    header_file(home, "phoenix", f"# a comment\n\n x-api-key: {CANARY}\nX-Two:a:b\n")
    header_file(home, "empty", "")
    header_file(home, "bad", f"x-api-key {CANARY}\n")
    header_file(home, "control", f"x-api-key: {CANARY}\x00\n")
    header_file(root, "elsewhere", "x-api-key: k-123\n")
    used = read(home, headers_profile="phoenix")
    assert used.reason is None and used.headers == (("x-api-key", CANARY), ("X-Two", "a:b"))
    assert CANARY not in repr(used)
    empty = read(home, headers_profile="empty")
    assert empty.reason is None and empty.headers == ()
    for name in ("bad", "control", "elsewhere", "nowhere"):
        refused = read(home, headers_profile=name)
        assert (refused.reason, refused.headers) == ("no_headers", ()), name
        assert CANARY not in repr(refused) and CANARY not in refused.cause


def test_only_the_two_files_set_a_level(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # TEL-AC17, AC 3
    home, root = home_path(), state_root_path(repo)
    for folder, extra in ((home, {"content": "messages"}), (root, {"conventions": "both"})):
        (folder / "config").mkdir(parents=True)
        (folder / "config" / "sinks.json").write_text(json.dumps({"schema_version": 1, "sinks": [
            {"name": "obs", "kind": "otlp", "endpoint": LOOPBACK, **extra}]}))
    for name in ("TEMPERGRAPH_CONTENT", "CONTENT", "OTEL_INSTRUMENTATION_GENAI_CAPTURE_MESSAGE_CONTENT"):
        monkeypatch.setenv(name, "tools")
    # a package that declares a level of its own, run with a level asked on the command line
    declares = two_step(settings={"content": Setting(kind="choice", default="tools", choices=["none", "tools"])})
    catalog = Catalog(specs={"demo": declares})
    run = ("run", "demo", "notes", "--json", "--task-id")
    code, _, err = cli(repo, happy(), *run, "T-1", "--set", "content=tools", catalog=catalog)
    assert code == 2 and "content" in err  # no key of that name sets anything
    code, _, err = cli(repo, happy(), *run, "T-2", "--set", "settings.content=tools", catalog=catalog)
    assert code == 0, err
    [entry] = sinks.otlp_entries(home, root)  # the state root's entry replaces the home folder's
    s = config.read(entry, home)
    assert (s.reason, s.content, s.conventions, s.local_only, s.private_hosts) == (None, "none", "both", True, ())
    [own] = sinks.otlp_entries(home, None)
    assert config.read(own, home).reason == "not_in_release"
    assert sinks.load(home, root) == []  # an `otlp` entry is no folder sink


# -- the sink's key -------------------------------------------------------------------------------------------


def hashed_elsewhere(home: Path) -> str:
    """The thread hash another process makes for the sink `obs` of `home`."""
    code = ("import sys; from pathlib import Path; from tempergraph.observe import sinks; "
            "from tempergraph.observe.telemetry import delivery; "
            "print(sinks.digest(delivery.sink_key(Path(sys.argv[1]), 'obs'), 'demo/T-1'))")
    return subprocess.run([sys.executable, "-c", code, str(home)], capture_output=True, text=True,
                          check=True).stdout.strip()


def test_the_key_is_one_per_home_folder(tmp_path: Path) -> None:  # CST-AC19, AC 1
    one, two = tmp_path / "one", tmp_path / "two"
    here = sinks.digest(delivery.sink_key(one, "obs"), "demo/T-1")
    assert hashed_elsewhere(one) == here
    assert hashed_elsewhere(two) != here
    key_file = one / "outbox" / "obs.key"
    assert stat.S_IMODE(key_file.stat().st_mode) == 0o600
    assert delivery.sink_key(one, "other") != delivery.sink_key(one, "obs")


def test_the_key_is_made_once_when_two_make_it_at_once(tmp_path: Path) -> None:  # CST-AC19
    together = threading.Barrier(8)
    keys: list[bytes] = []

    def make() -> None:
        together.wait()
        keys.append(delivery.sink_key(tmp_path, "obs"))

    threads = [threading.Thread(target=make) for _ in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert len(keys) == 8 and len(set(keys)) == 1
    assert [p.name for p in (tmp_path / "outbox").iterdir()] == ["obs.key"]


def test_a_key_that_cannot_be_read_or_made_gives_failed(tmp_path: Path) -> None:  # CST-AC19
    (tmp_path / "read" / "outbox").mkdir(parents=True)
    (tmp_path / "read" / "outbox" / "obs.key").write_text("not a key")
    (tmp_path / "made").mkdir()
    (tmp_path / "made" / "outbox").write_text("a file where the folder belongs")
    for home in (tmp_path / "read", tmp_path / "made"):
        with pytest.raises(delivery.KeyUnavailable) as refused:
            delivery.sink_key(home, "obs")
        assert refused.value.reason == "failed"
    assert (tmp_path / "read" / "outbox" / "obs.key").read_text() == "not a key"
