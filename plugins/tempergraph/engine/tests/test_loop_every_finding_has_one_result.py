"""OEV-AC14: every finding of a filing ends in exactly one result. Generated groups with a fixed seed: several events,
shared causes, stops, mutes, open issues, caps. Memory code host; no live session."""

from __future__ import annotations

import random
from pathlib import Path
from typing import Any

import pytest

from tempergraph.improve import filing
from tempergraph.improve.codehost import MemoryCodeHost
from tempergraph.improve.filing import Decision, Outbox

from .test_loop_event_reports import d, fp, seed_closed, seed_open

CAUSES = ["judge_blocked:c1", "judge_blocked:c2", "trip_back:a", "retries_spent", "no_change", "judge_blocked:x"]
EVENTS = [[4], [9], [4, 9], [12], None]
AUX = {"prebound", "analysis_commented", "outbox_dropped", "bound"}


def generate(rng: random.Random) -> list[Decision]:
    out = []
    for n in range(1, rng.randint(3, 9)):
        cause = rng.choice(CAUSES)
        out.append(d(cause, n, rng.choice(EVENTS), unit=rng.choice("uv"), thread=rng.choice(["demo/T-1", "demo/T-2"])))
    return out


def host_for(rng: random.Random, ds: list[Decision]) -> MemoryCodeHost:
    host = MemoryCodeHost()
    for x in ds:
        what = rng.choice(["none", "none", "open", "muted", "duplicate", "completed"])
        if what == "open":
            seed_open(host, x)
        elif what in ("muted", "completed"):
            seed_closed(host, x, "not_planned" if what == "muted" else "completed")
        elif what == "duplicate":
            seed_closed(host, x, "duplicate")
            if rng.random() < 0.5:
                host.fail_comments = 50  # its binding cannot be read: its report stops
    return host


def results_by_finding(results: list[dict[str, Any]]) -> dict[str, int]:
    seen: dict[str, int] = {}
    for r in results:
        if r.get("op") in AUX:
            continue
        for f in {str(r["fingerprint"])} | {str(x) for x in r.get("fingerprints") or ()} if r.get("fingerprint") else ():
            seen[f] = seen.get(f, 0) + 1
    return seen


@pytest.mark.parametrize("seed", range(150))
def test_every_finding_ends_in_exactly_one_result(tmp_path: Path, seed: int) -> None:
    rng = random.Random(seed)
    ds = generate(rng)
    host = host_for(rng, ds)
    cap = rng.choice([None, None, 0, 1])
    got = filing.file(ds, host, Outbox.at(tmp_path), issue_cap=cap)
    seen = results_by_finding(got)
    wanted = {str(x.candidate.finding["fingerprint"]) for x in ds}
    assert set(seen) >= wanted, (seed, sorted(wanted - set(seen)), [(r["op"], r.get("fingerprint")) for r in got])
    assert {f: n for f, n in seen.items() if n != 1} == {}, (seed, [(r["op"], r.get("fingerprint"), r.get("with")) for r in got])
    assert fp(1)
