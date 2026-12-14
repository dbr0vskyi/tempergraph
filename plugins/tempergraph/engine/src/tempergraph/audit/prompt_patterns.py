"""Dated prompt patterns (PRA-B14): five advisory readings of a model-facing text, each a fixed pattern list under a
pattern-set version. What helps one model generation can hobble the next, so the version is data: the catalog's
`prompt_pattern_version` parameter, which a package may pin in `tempergraph.json` `audit.prompt_pattern_version`
(0 turns the patterns off). Model-free; no pattern names a workflow or a model."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from tempergraph.audit.catalog import PARAMS
from tempergraph.audit.text_health import REASON

PRESSURE = re.compile(r"\b(MUST|NEVER|CRITICAL|IMPORTANT)\b")  # capitals only: "must" in prose is not pressure
RITUAL = re.compile(r"\b(double[- ]?check|re-?check|re-?verify|triple[- ]check)\s+(your|the|all|everything)\b|"
                    r"\b(verify|review|check)\s+(your|the)\s+(work|answer|output|result)s?\s+(carefully|thoroughly|again|"
                    r"before)\b|\bmake (very )?sure (everything|it|that everything)\s+is\s+(correct|right|good)\b", re.I)
NAMES_A_CHECK = re.compile(r"`|\b(run|runs|running|test|tests|lint|linter|diff|grep|command|exit code|schema|"
                           r"compile|build|against)\b", re.I)
SCRIPTED = re.compile(r"\bthink\s+(step[- ]by[- ]step|out loud|aloud)\b|\bstep[- ]by[- ]step\s+(reasoning|thinking)\b|"
                      r"\blet'?s\s+think\b|</?(scratchpad|thinking|reasoning)>", re.I)
DELEGATE = re.compile(r"\b(always|must|should)\s+(delegate|spawn\s+(a\s+|an\s+)?(sub-?agents?|workers?)|use\s+"
                      r"(a\s+|the\s+)?sub-?agents?)\b|\bdelegate\s+(all|every|each|everything)\b|"
                      r"\bfor\s+(every|each)\s+(task|step|file),?\s+(delegate|spawn)\b", re.I)
CAP = re.compile(r"\b(at most|no more than|maximum of|max(?:imum)?|fewer than|not exceed(?:ing)?|limit(?:ed)? to|"
                 r"under)\s+(\d[\d,]*)\s+(words|characters|chars|tokens|lines|sentences|bullets|paragraphs)\b|"
                 r"\b(\d[\d,]*)\s+(words|characters|chars|tokens|lines|sentences)\s+(or\s+(fewer|less)|max(?:imum)?)\b",
                 re.I)
FENCE = re.compile(r"```.*?```", re.S)
SENTENCE = re.compile(r"[^.!?\n]+[.!?]?")

RULES = {"pressure": "prompt-pressure-words", "ritual": "prompt-verification-ritual",
         "scripted": "prompt-scripted-reasoning", "delegation": "prompt-standing-delegation",
         "cap": "prompt-unenforced-output-cap"}
SETS: dict[int, tuple[str, ...]] = {1: tuple(RULES)}  # version -> the kinds it reads; a new version adds a row


@dataclass(frozen=True)
class Hit:
    kind: str
    line: int
    text: str


def version_of(root: Path | None) -> int:
    """The pattern-set version: the package's pin, else the catalog's parameter; at most the newest set."""
    pinned: Any = None
    if root is not None:
        from tempergraph.package.manifest import read_manifest

        got = read_manifest(root)
        if not isinstance(got, list):
            pinned = dict(got.audit or {}).get("prompt_pattern_version")
    v = pinned if isinstance(pinned, int) and not isinstance(pinned, bool) and pinned >= 0 \
        else int(PARAMS["prompt_pattern_version"].default)
    return min(v, max(SETS))


def _strip(text: str) -> str:
    """Fenced code blocks and a skill's front matter are not instructions; blank them, keeping the line count."""
    if text.startswith("---") and (end := text.find("\n---", 3)) > 0:
        text = "\n" * text.count("\n", 0, end + 4) + text[end + 4:]
    return FENCE.sub(lambda m: "\n" * m.group(0).count("\n"), text)


def find(text: str, version: int, kinds: tuple[str, ...] | None = None) -> list[Hit]:
    """Every dated pattern of the version's set found in the text, with its line (PRA-B14)."""
    use = [k for k in SETS.get(version, ()) if kinds is None or k in kinds]
    body = _strip(text)
    hits: list[Hit] = []
    for m in SENTENCE.finditer(body):
        s, line = m.group(0), body.count("\n", 0, m.start()) + 1
        flat = " ".join(s.split())
        if not flat:
            continue
        if "pressure" in use and (p := PRESSURE.search(flat)):
            # a label ("IMPORTANT:") takes its reason from the sentence that follows it
            tail = body[m.end(): m.end() + 200].split("\n", 1)[0] if flat.rstrip().endswith(":") else ""
            if not REASON.search(flat) and not REASON.search(tail):
                hits.append(Hit("pressure", line, p.group(0)))
        if ("ritual" in use and (r := RITUAL.search(flat)) and not NAMES_A_CHECK.search(flat)
                and not flat[:r.start()].endswith(("\"", "\u201c", "'"))):  # a quoted title is a name, not an order
            hits.append(Hit("ritual", line, r.group(0)))
        if "scripted" in use and (r := SCRIPTED.search(flat)):
            hits.append(Hit("scripted", line, r.group(0)))
        if "delegation" in use and (r := DELEGATE.search(flat)):
            hits.append(Hit("delegation", line, r.group(0)))
        if "cap" in use and (r := CAP.search(flat)):
            hits.append(Hit("cap", line, r.group(0)))
    return hits
