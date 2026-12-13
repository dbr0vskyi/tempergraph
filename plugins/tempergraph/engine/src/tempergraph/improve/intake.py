"""A calibration case from a judged visit: the draft of what a gate's judge was given (CCI-B1 to CCI-B5), the
rewritten case that enters a package (CCI-B6, CCI-B21, CCI-B22) and the comparison that refuses copied text
(CCI-B7 to CCI-B9, CCI-B14 to CCI-B20).

A draft is rebuilt from local evidence (the run log, the thread's checkpoint history and the commit the judge graded)
and written only under the state root. It makes no model call and writes nothing in a package. No module of the
filing or publishing path imports this module (SEC-AC3): it reads the text of a project.
"""

from __future__ import annotations

import bisect
import contextlib
import hashlib
import json
import re
import shutil
import string
import unicodedata
from pathlib import Path
from typing import Any

from tempergraph import git as gitmod
from tempergraph.contracts import WorkflowSpec
from tempergraph.improve import calibration
from tempergraph.improve.calibration import CalibrationError
from tempergraph.model.prompt_lint import TICKED
from tempergraph.store.layout import run_dir

SYMLINK, SUBMODULE = "120000", "160000"
DRAFT_ID = re.compile(r"d-[0-9a-f]{10}")


def drafts_dir(root: Path, gate: str) -> Path:
    return root / "evals" / "drafts" / gate


def draft_id(thread: str, gate: str, attempt: int) -> str:
    return "d-" + hashlib.sha256(f"{thread}\0{gate}\0{attempt}".encode()).hexdigest()[:10]


def _thread(spec: WorkflowSpec, thread: str) -> str:
    workflow, _, task = thread.partition("/")
    if workflow != spec.name or not task:
        raise CalibrationError(f"{thread!r} is not a thread of {spec.name} (<workflow>/<task id>)")
    return task


def _visit(root: Path, task: str, thread: str, gate: str, attempt: int) -> tuple[dict[str, Any], list[Path]]:
    """The one `judgement` record of the visit and the folders that may hold the commit it names."""
    from tempergraph.run.events import records

    workflow = thread.partition("/")[0]
    try:
        recs = records(run_dir(root, workflow, task) / "run.jsonl")
    except OSError:
        raise CalibrationError(f"{thread}: the run log cannot be read") from None
    found = [r for r in recs if r.get("kind") == "judgement" and r.get("unit") == gate
             and r.get("attempt") == attempt and not r.get("claim")]
    if not found:
        raise CalibrationError(f"{thread}: no judgement of {gate} at attempt {attempt}")
    if len(found) > 1:
        raise CalibrationError(f"{thread}: attempt {attempt} of {gate} is ambiguous ({len(found)} judgement records:"
                               " an item of a map or a slot of a contest)")
    rec = found[0]
    commit = str(rec.get("head_commit") or "")
    if not commit:
        raise CalibrationError(f"{thread}: the judgement of {gate} at attempt {attempt} records no head_commit")
    ws: dict[str, Any] = next((r for r in reversed(recs) if r.get("kind") == "workspace"), {})
    homes: list[Path] = []
    if ws.get("path") and Path(str(ws["path"])).is_dir():
        homes.append(Path(str(ws["path"])))
    top = gitmod.toplevel(root)
    if top is not None:
        homes.append(top)
    if not any(gitmod.readable_commit(h, commit) for h in homes):
        raise CalibrationError(f"{thread}: the repository does not hold commit {commit[:12]} of the judgement")
    return rec, homes


def snapshots(root: Path, spec: WorkflowSpec, task: str) -> list[Any]:
    """Every snapshot of the thread's checkpoint history, newest first, read-only; refuses a thread with none."""
    from tempergraph.compiler import compile_workflow
    from tempergraph.durability import engine_file
    from tempergraph.durability.checkpoint import open_readonly
    from tempergraph.run.outcome import with_outcome
    from tempergraph.run.runner import _Inert

    with open_readonly(engine_file.checkpoint_of(root, spec.name, task)) as saver:
        if saver is None:
            raise CalibrationError(f"{spec.name}/{task}: the thread's checkpoint is gone")
        cw = compile_workflow(with_outcome(spec), _Inert(), saver)
        history = list(cw.graph.get_state_history(cw.config(f"{spec.name}/{task}")))
    if not history:
        raise CalibrationError(f"{spec.name}/{task}: the thread has no checkpoint history")
    return history


def _snapshot(history: list[Any], gate: str, attempt: int) -> dict[str, Any]:
    """The newest snapshot the judge node of `gate` wrote for the attempt."""
    from tempergraph.model import flow

    gate_node = flow.node_names(gate)[2]
    for snap in history:  # the judge node has run and the gate node is next: the state the judge node wrote
        if gate_node in tuple(snap.next or ()):
            held = ((snap.values or {}).get("attempts") or {}).get(gate) or {}
            if held.get("attempt") == attempt:
                return dict(snap.values or {})
    raise CalibrationError(f"no checkpoint of the judge of {gate} at attempt {attempt}")


def _answers(spec: WorkflowSpec, state: dict[str, Any]) -> str | None:
    """The text of the answers the judge node gave a gate that lists `answers` among its references (`nodes.py`,
    `_answers_source`): the first ask unit whose artifacts hold `answers`. An answers file the judge could read and this
    rebuild cannot is no rebuild of what the judge was given, so it refuses."""
    from tempergraph.run import asking

    for owner, arts in (state.get("artifacts") or {}).items():
        held = spec.units.get(owner)
        if held is not None and held.kind == "ask" and isinstance(arts, dict) and arts.get("answers"):
            try:
                return asking.answers_text(*asking.read_answers(Path(str(arts["answers"]))))
            except asking.Undelivered as exc:
                raise CalibrationError(f"the answers of {owner} are {exc.problem}: what the judge was given cannot be"
                                       " rebuilt") from None
    return None


def _given(spec: WorkflowSpec, gate: str, state: dict[str, Any]) -> dict[str, Any]:
    """The request, account, subject, references and check result the judge node built the prompt from: the rules of
    `nodes.py` `_judge_session`, in its order (a contest slot's own keys, the references, the answers, a council's
    `decision` and `positions`)."""
    from tempergraph.compiler.state import own_keys
    from tempergraph.run.judging import council_inputs

    g, _, _ = calibration.gate_spec(spec, gate)
    assert g.judge is not None
    unit = spec.units[gate]
    att = (state.get("attempts") or {}).get(gate) or {}
    arts = (state.get("artifacts") or {}).get(gate) or {}
    vals = (state.get("values") or {}).get(gate) or {}
    if unit.contest is not None and att.get("item"):  # CTS-B3: one candidate's keys, no other slot's
        arts, vals = own_keys(arts, str(att["item"])), own_keys(vals, str(att["item"]))
    refs: dict[str, str] = {}
    for ref in g.judge.references:
        for chan in ("artifacts", "values"):
            for vs in (state.get(chan) or {}).values():
                if isinstance(vs, dict) and ref in vs:
                    refs[str(ref)] = str(vs[ref])
    if "answers" in g.judge.references and (text := _answers(spec, state)) is not None:  # ASK-B3
        refs["answers"] = text
    inputs = (state.get("request") or {}).get("inputs") or {}
    for ref in g.judge.references:
        if ref not in refs and ref != "request" and ref in inputs:
            refs[str(ref)] = str(inputs[ref])
    if "adjustment" in g.judge.references:  # VAL-B16: the lines of the thread's adjustment, when there are entries
        from tempergraph.run import continuation

        if lines := continuation.adjustment_lines(continuation.reading(state)):
            refs["adjustment"] = lines
    subject = {**{str(k): str(v) for k, v in arts.items()}, **{str(k): str(v) for k, v in vals.items()}}
    if unit.kind == "council":  # CNL-B4: the judge grades `decision`, with `positions` among its references
        subject, more = council_inputs(vals)
        for k, v in more.items():
            refs.setdefault(k, v)
    return {"request": str(inputs.get("request", "")), "account": str(att.get("text") or ""), "references": refs,
            "subject": subject, "check": att.get("check")}


def reach_of(g: Any, references: dict[str, str]) -> dict[str, str]:
    """CCI-B5: a judged blocker whose text names, in backticks, exactly one reference key the attempt held."""
    out: dict[str, str] = {}
    held = calibration.judged_blockers(g)
    for c in g.criteria:
        if c.id and str(c.id) in held:
            keys = [k for k in dict.fromkeys(TICKED.findall(str(c.text))) if k in references]
            if len(keys) == 1:
                out[str(c.id)] = keys[0]
    return out


def export_workspace(homes: list[Path], commit: str, dest: Path) -> int:
    """The regular files of `commit` under the workspace's folder, written into `dest`; links are not followed."""
    dest.mkdir(parents=True, exist_ok=True)
    for home in homes:
        if not gitmod.readable_commit(home, commit):
            continue
        prefix = gitmod.prefix(home) if home != gitmod.toplevel(home) else ""
        try:
            listing = gitmod.git(["ls-tree", "-r", "-z", "--full-tree", commit], home)
            count = 0
            for entry in listing.split("\0"):
                meta, _, name = entry.partition("\t")
                if not name:
                    continue
                mode, kind, sha = (meta.split() + ["", "", ""])[:3]
                if prefix:
                    if not name.startswith(prefix + "/"):
                        continue
                    name = name[len(prefix) + 1:]
                if kind != "blob" or mode in (SYMLINK, SUBMODULE) or ".." in Path(name).parts:
                    continue
                target = dest / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(gitmod.git_bytes(["cat-file", "blob", sha], home))
                count += 1
        except gitmod.GitError as exc:
            raise CalibrationError(f"the workspace of commit {commit[:12]} cannot be exported ({exc})") from None
        return count
    raise CalibrationError(f"the repository does not hold commit {commit[:12]}")


MIN_PLAIN = 20  # CCI-B9: a line whose plain form is shorter than this is never compared
MIN_WORDS = 6  # CCI-B16, CCI-B18: a line is looked for inside longer text, and in a name, from this many words
MAX_FUSIONS = 2  # CCI-B24: breaks read as nothing in one line of the thread; three are not tried
REFUSED_NAME = "[refused name]"  # CCI-B8: the place of a refused name in a printed path
_BREAK = re.compile(r"\r\n|[\n\r\v\f\x1c\x1d\x1e\x85  ]")  # the breaks of `str.splitlines`
_STRING = re.compile(r'"(?:[^"\\]|\\.)*"', re.S)
_NOT_COMPARED = ("The comparison is a net for copied text and no proof that a rewrite is neutral: lines under"
                 f" {MIN_PLAIN} characters of plain form and records outside the checkpoint history, `evidence/` and"
                 " `answers/` of the thread are not compared; an e-mail address or a token is refused only when it is"
                 " all that a line holds; and the person who reviews the case remains the control.")


_MARKER = re.compile(r"^\s*(?:[-*+•‣◦▪●]|\d+[.)])\s+")
_TOKEN = re.compile(r"[A-Za-z0-9_-]+")
_PREFIXES = ("sk-", "ghp_", "gho_", "ghu_", "ghs_", "ghr_", "github_pat_", "xoxa-", "xoxb-", "xoxp-", "xoxr-", "xoxs-",
             "AKIA", "AIza")  # CCI-B27, after the single-token shapes of `security/scrub.py`
_ASCII_PUNCT = string.punctuation


def _is_secret(text: str) -> bool:
    core = _MARKER.sub("", text, count=1).strip().strip(_ASCII_PUNCT + " \t").strip()
    if not core or any(c.isspace() for c in core):
        return False
    if core.count("@") == 1 and not core.startswith("@"):
        domain = core.split("@")[1]
        if "." in domain[1:-1]:
            return True
    if not _TOKEN.fullmatch(core):
        return False
    if len(core) >= 16 and any(c.isalpha() for c in core) and any(c.isdigit() for c in core):
        return True
    return any(core.startswith(p) and len(core) >= len(p) + 8 for p in _PREFIXES)


def _secret_line(rows: list[tuple[str, int]]) -> int | None:
    """CCI-B25 to CCI-B27: the first file line whose text is only an e-mail address, a long mixed token or a token of a
    known credential prefix, once its list marker, white space and punctuation at the ends are taken off."""
    lines = [n for text, n in rows if _is_secret(text)]
    return min(lines) if lines else None


def plain(text: str) -> str:
    """CCI-B15: NFKC, letters case folded, each run of characters that are neither letters nor digits one space, no
    space at either end. The thread's text and the offered text are both read through this one function."""
    return " ".join(re.findall(r"[^\W_]+", unicodedata.normalize("NFKC", text).casefold()))


class _Compared:
    """The plain forms of the thread's lines: those of `MIN_PLAIN` characters, and for a line of `MIN_WORDS` words or
    more its words, indexed by their first `MIN_WORDS` and in a trie (a node maps a word to the node below it, and `""`
    marks the end of a line), so that a file is scanned once and not once for each line."""

    def __init__(self) -> None:
        self.whole: set[str] = set()
        self.index: dict[tuple[str, ...], set[tuple[str, ...]]] = {}
        self.trie: dict[str, Any] = {}

    def add(self, text: str) -> None:
        for raw in text.splitlines():
            form = plain(raw)
            if len(form) < MIN_PLAIN:
                continue
            self.whole.add(form)
            words = tuple(form.split())
            if len(words) >= MIN_WORDS:
                self.index.setdefault(words[:MIN_WORDS], set()).add(words)
                node = self.trie
                for word in words:
                    node = node.setdefault(word, {})
                node[""] = {}

    def first_line(self, rows: list[tuple[str, int]]) -> int | None:
        """The least line number of `rows` (a text and the file line it stands on) where a line of the thread
        stands whole (CCI-B15) or, from `MIN_WORDS` words, inside longer text or across breaks (CCI-B16)."""
        best: int | None = None
        words: list[str] = []
        where: list[int] = []
        for raw, n in rows:
            form = plain(raw)
            if len(form) >= MIN_PLAIN and form in self.whole:
                best = n if best is None else min(best, n)
            found = form.split()
            words.extend(found)
            where.extend([n] * len(found))
        at = self.in_words(words)
        if at is not None and (best is None or where[at] < best):
            best = where[at]
        return best

    def in_words(self, words: list[str]) -> int | None:
        """The first position in `words` where a line of the thread of `MIN_WORDS` words or more begins."""
        if not self.index:
            return None
        for i in range(len(words) - MIN_WORDS + 1):
            for line in self.index.get(tuple(words[i:i + MIN_WORDS]), ()):
                if tuple(words[i:i + len(line)]) == line:
                    return i
        return None

    def fused_line(self, rows: list[tuple[str, int]]) -> int | None:
        """CCI-B24: the least file line, among the rows, of a line of the thread that stands once one or two breaks
        between two rows are read as nothing (the last word of a row joined to the first word of the next). Three
        fusions are not tried. The line is that of the first piece. Each word of the file starts one walk down the
        trie of the thread's lines, so the work is the words of the file times the words that match, whatever the
        length of a line or of the file."""
        words: list[str] = []
        where: list[int] = []
        starts: set[int] = set()  # the position of the first word of each row that follows a row with words
        held: list[tuple[str, int]] = []  # the plain form and file line of each row that holds words
        for raw, n in rows:
            form = plain(raw)
            found = form.split()
            if not found:
                continue
            held.append((form, n))
            if words:
                starts.add(len(words))
            words.extend(found)
            where.extend([n] * len(found))
        best: int | None = None
        # a thin line (20 plain characters or more, fewer than `MIN_WORDS` words) is not in the trie: two or three
        # consecutive rows joined with no space are a whole line of the thread
        for i in range(len(held) - 1):
            for size in range(2, MAX_FUSIONS + 2):
                if i + size <= len(held) and "".join(f for f, _ in held[i:i + size]) in self.whole:
                    if best is None or held[i][1] < best:
                        best = held[i][1]
                    break
        if not self.trie:
            return best
        for i in range(len(words)):
            if (best is None or where[i] < best) and self._walk(self.trie, words, starts, i, 0):
                best = where[i]
        return best

    def _walk(self, node: dict[str, Any], words: list[str], starts: set[int], j: int, used: int) -> bool:
        """Whether the words from `j` spell a line of the thread below `node` with `used` fusions already made and at
        most two in all, and at least one: a fusion joins the word at a position of `starts` to the word before it.
        The depth of the recursion is the number of fusions; a plain word is a step of the loop."""
        end = len(words)
        while True:
            if used and "" in node:
                return True
            if j >= end:
                return False
            if used < MAX_FUSIONS:
                joined, k = words[j], j
                for made in range(used + 1, MAX_FUSIONS + 1):
                    k += 1
                    if k not in starts:
                        break
                    joined += words[k]
                    below = node.get(joined)
                    if below is not None and self._walk(below, words, starts, k + 1, made):
                        return True
            plain_below = node.get(words[j])
            if plain_below is None:
                return False
            node = plain_below
            j += 1

    def in_name(self, name: str) -> bool:
        return self.in_words(plain(name).split()) is not None


def _strings(value: Any, out: list[str]) -> None:
    if isinstance(value, str):
        out.append(value)
    elif isinstance(value, dict):
        for k, v in value.items():
            _strings(k, out)
            _strings(v, out)
    elif isinstance(value, (list, tuple, set)):
        for v in value:
            _strings(v, out)


def _evidence_lines(run: Path) -> list[str]:
    """Every text file of the thread's local evidence; a file read as JSON also gives its strings."""
    folder = run / "evidence"
    if not folder.exists():
        return []
    if not folder.is_dir():
        raise CalibrationError("the thread's evidence cannot be read")
    texts: list[str] = []
    for p in sorted(folder.rglob("*")):
        if not p.is_file():
            continue
        try:
            text = p.read_text(encoding="utf-8", errors="replace")
        except OSError:
            raise CalibrationError("the thread's evidence cannot be read") from None
        texts.append(text)
        if p.suffix in (".json", ".jsonl"):
            for part in (text.splitlines() if p.suffix == ".jsonl" else [text]):
                try:
                    _strings(json.loads(part), texts)
                except ValueError:
                    continue
    return texts


def _answers_lines(run: Path) -> list[str]:
    """CCI-B7: every line of what a person answered to an `ask` unit, kept in `answers/<unit>.json` of the run folder
    (the checkpoint holds only the path): the file's text, its strings, and each answer as the judge was given it
    (`name: value`, ASK-B3)."""
    from tempergraph.run import asking

    folder = run / "answers"
    if not folder.exists():
        return []
    if not folder.is_dir():
        raise CalibrationError("the thread's answers cannot be read")
    texts: list[str] = []
    for p in sorted(folder.rglob("*")):
        if not p.is_file():
            continue
        try:
            text = p.read_text(encoding="utf-8", errors="replace")
        except OSError:
            raise CalibrationError("the thread's answers cannot be read") from None
        texts.append(text)
        try:
            doc = json.loads(text)
        except ValueError:
            continue
        _strings(doc, texts)
        given = doc.get("answers") if isinstance(doc, dict) else None
        if isinstance(given, dict):
            texts.append(asking.answers_text(given))
    return texts


def _thread_lines(root: Path, spec: WorkflowSpec, task: str) -> _Compared:
    """CCI-B19: the values of each checkpoint of the thread's history and the files of `evidence/` and `answers/`."""
    texts: list[str] = []
    for snap in snapshots(root, spec, task):
        _strings(dict(snap.values or {}), texts)
    run = run_dir(root, spec.name, task)
    compared = _Compared()
    for text in (*texts, *_evidence_lines(run), *_answers_lines(run)):
        compared.add(text)
    return compared


def _offered(fixture: Path) -> tuple[list[Path], list[Path], list[Path]]:
    """The files, the folders and the links of the offered fixture, each sorted; the caller refuses a link."""
    if fixture.is_symlink() or not fixture.is_dir():
        raise CalibrationError(f"{fixture}: the offered fixture is not a folder")
    files: list[Path] = []
    folders: list[Path] = []
    links: list[Path] = []
    for p in sorted(fixture.rglob("*")):
        if p.is_symlink():
            links.append(p)
        elif p.is_file():
            files.append(p)
        elif p.is_dir():
            folders.append(p)
    return files, folders, links


def _parses(text: str) -> bool:
    try:
        json.loads(text)
    except (ValueError, RecursionError):
        return False
    return True


def _json_rows(text: str, suffix: str) -> list[tuple[str, int]]:
    """CCI-B14: the strings of a JSON or JSON-lines file, member names and values at any depth in document order,
    each string starting a line; every line of a string stands on the file line the string begins on. A file (or a line
    of a JSON-lines file) that does not parse adds nothing: its text is compared as the text it is."""
    found: list[tuple[str, int]] = []
    if suffix == ".jsonl":
        for n, raw in enumerate(text.splitlines(), 1):
            if raw.strip() and _parses(raw):
                found.extend((json.loads(m.group()), n) for m in _STRING.finditer(raw))
    elif _parses(text):
        starts = [m.end() for m in _BREAK.finditer(text)]
        found.extend((json.loads(m.group()), bisect.bisect_right(starts, m.start()) + 1)
                     for m in _STRING.finditer(text))
    return [(line, n) for string, n in found for line in string.splitlines()]


def check_rewrite(root: Path, spec: WorkflowSpec, doc: dict[str, Any], fixture: Path) -> list[Path]:
    """CCI-B7 to CCI-B9 and CCI-B14 to CCI-B20: refuses a fixture that holds a line of the thread's local evidence (in
    the text of a file, in a string of a `.json` or `.jsonl` file or in a name), or a file that is not UTF-8 text.
    The files under `workspace/` are compared like any file; the commit the judge graded is no source of compared
    lines. The message names files and first line numbers, or folders, and never text. Returns the offered files."""
    files, folders, links = _offered(fixture)
    task = _thread(spec, str(doc.get("thread") or ""))
    local = _thread_lines(root, spec, task)
    named: dict[str, bool] = {}

    def refused_name(name: str) -> bool:
        if name not in named:
            named[name] = local.in_name(name)
        return named[name]

    def shown(rel: Path) -> str:
        return "/".join(REFUSED_NAME if refused_name(part) else part for part in rel.parts) or "."

    if links:
        raise CalibrationError(f"{shown(links[0].relative_to(fixture))}: a link in the offered fixture is refused")
    held: list[str] = []
    not_text: list[str] = []
    secret_files: list[str] = []
    in_folders: list[str] = []
    for p in sorted(files + folders):
        if refused_name(p.name) and shown(p.parent.relative_to(fixture)) not in in_folders:
            in_folders.append(shown(p.parent.relative_to(fixture)))
    for p in files:
        rel = p.relative_to(fixture)
        try:
            data = p.read_bytes()
        except OSError:
            raise CalibrationError(f"{shown(rel)}: the offered file cannot be read. {_NOT_COMPARED}") from None
        try:
            if b"\0" in data:
                raise ValueError("NUL byte")
            text = data.decode("utf-8-sig")
        except ValueError:
            not_text.append(shown(rel))
            continue
        rows = [(raw, n) for n, raw in enumerate(text.splitlines(), 1)]
        hits = [local.first_line(rows), local.fused_line(rows)]
        secrets = [_secret_line(rows)]
        if p.suffix.lower() in (".json", ".jsonl"):
            json_rows = _json_rows(text, p.suffix.lower())
            hits.append(local.first_line(json_rows))
            hits.append(local.fused_line(json_rows))
            secrets.append(_secret_line(json_rows))
        found = [n for n in hits if n is not None]
        if found:
            held.append(f"{shown(rel)}:{min(found)}")
        alone = [n for n in secrets if n is not None]
        if alone:
            secret_files.append(f"{shown(rel)}:{min(alone)}")
    if held or not_text or in_folders or secret_files:
        groups = [f"{what} ({', '.join(places)})" for what, places in (
            ("files that hold a line of the thread's text", held),
            ("files that hold a line that is only a secret", secret_files),
            ("files that are not UTF-8 text", not_text),
            ("folders that hold a name of the thread's text", in_folders)) if places]
        raise CalibrationError("the fixture is refused; rewrite it in your own words: " + "; ".join(groups) + ". "
                               + _NOT_COMPARED)
    return files


def add(root: Path, spec: WorkflowSpec, gate: str, case_id: str, draft_ref: str, fixture: Path) -> dict[str, Any]:
    """`evals add`: a rewritten fixture enters the package as a `harvested` `candidate` `holdout` case (CCI-B6)."""
    pkg = spec.package_root
    if pkg is None:
        raise CalibrationError("the workflow has no package folder")
    if not DRAFT_ID.fullmatch(draft_ref):  # CCI-B21: before any path is built from the value
        raise CalibrationError(f"{draft_ref!r} is no draft id (`d-` and ten lower-case hexadecimal digits)")
    calibration.gate_spec(spec, gate)
    try:
        doc = json.loads((drafts_dir(root, gate) / draft_ref / "case.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raise CalibrationError(f"gate {gate} holds no such draft: {draft_ref} (build one with `evals draft`)") from None
    dest = calibration.calibration_dir(pkg, gate) / case_id
    if dest.exists():
        raise CalibrationError(f"the package already holds case {gate}/{case_id}")
    files = check_rewrite(root, spec, doc, fixture)
    try:
        refs = json.loads((fixture / "references.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        refs = {}
    held = refs if isinstance(refs, dict) else {}
    drafted_reach = {str(c): str(k) for c, k in dict(doc.get("reach") or {}).items()}
    reach = {c: k for c, k in drafted_reach.items() if k in held}
    left_out = {c: k for c, k in drafted_reach.items() if k not in held}  # CCI-B22
    work = dest.with_name(f".{case_id}.building")
    shutil.rmtree(work, ignore_errors=True)
    try:
        (work / "fixture").mkdir(parents=True)
        for p in files:
            target = work / "fixture" / p.relative_to(fixture)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(p, target)
        origin = {k: doc.get(k) for k in ("thread", "run_id", "gate", "attempt", "judgement", "head_commit", "dirty",
                                          "criteria_digest", "draft_id")}
        case = calibration.Case(case_id=case_id, gate=gate, folder=work, labels=[], provenance="harvested",
                                state="candidate", split="holdout", reach=reach, doc={"origin": origin})
        case.save()
        work.rename(dest)
    except BaseException:
        shutil.rmtree(work, ignore_errors=True)
        raise
    return {"case_id": case_id, "gate": gate, "path": str(dest), "draft_id": draft_ref, "files": len(files),
            "reach": reach, "reach_left_out": left_out}


def draft(root: Path, spec: WorkflowSpec, thread: str, gate: str, attempt: int) -> dict[str, Any]:
    """`evals draft`: builds `evals/drafts/<gate>/<draft id>/` of the state root, and nothing else (CCI-B1 to CCI-B5)."""
    task = _thread(spec, thread)
    g, _, _ = calibration.gate_spec(spec, gate)
    rec, homes = _visit(root, task, thread, gate, attempt)
    given = _given(spec, gate, _snapshot(snapshots(root, spec, task), gate, attempt))
    did = draft_id(thread, gate, attempt)
    final = drafts_dir(root, gate) / did
    work = drafts_dir(root, gate) / f".{did}.building"
    made = [p for p in (drafts_dir(root, gate), root / "evals" / "drafts", root / "evals") if not p.exists()]
    shutil.rmtree(work, ignore_errors=True)
    try:
        fx = work / "fixture"
        fx.mkdir(parents=True)
        files = export_workspace(homes, str(rec["head_commit"]), fx / "workspace")
        (fx / "request.md").write_text(given["request"], encoding="utf-8")
        (fx / "account.md").write_text(given["account"], encoding="utf-8")
        for name, doc in (("references.json", given["references"]), ("subject.json", given["subject"])):
            (fx / name).write_text(json.dumps(doc, sort_keys=True, indent=2) + "\n", encoding="utf-8")
        if given["check"] is not None:
            (fx / "check.json").write_text(json.dumps(given["check"], sort_keys=True, indent=2, default=str) + "\n",
                                           encoding="utf-8")
        reach = reach_of(g, given["references"])
        doc = {"schema_version": 1, "draft_id": did, "gate": gate, "provenance": "harvested", "thread": thread,
               "run_id": rec.get("run_id"), "attempt": attempt, "judgement": rec.get("seq"),
               "head_commit": rec["head_commit"], "dirty": rec.get("dirty"),
               "criteria_digest": rec.get("criteria_digest"), "reach": reach}
        (work / "case.json").write_text(json.dumps(doc, sort_keys=True, indent=2) + "\n", encoding="utf-8")
        shutil.rmtree(final, ignore_errors=True)
        work.rename(final)
    except BaseException:
        shutil.rmtree(work, ignore_errors=True)
        for folder in made:  # CCI-B23: deepest first; a folder another process has begun to fill stays
            with contextlib.suppress(OSError):
                folder.rmdir()
        raise
    return {"draft_id": did, "path": str(final), "gate": gate, "thread": thread, "attempt": attempt,
            "head_commit": rec["head_commit"], "dirty": rec.get("dirty"), "workspace_files": files,
            "references": sorted(given["references"]), "reach": reach}
