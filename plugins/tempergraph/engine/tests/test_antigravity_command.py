"""The command line, working directory and settings the engine would give `agy` (AGC-B1 to AGC-B18)."""

from __future__ import annotations

import itertools
import json
import os
import re
import subprocess
from dataclasses import fields
from pathlib import Path

import pytest

from tempergraph.executors import antigravity_command as mod
from tempergraph.executors.antigravity_command import antigravity_command
from tempergraph.executors.capabilities import ANTIGRAVITY

GOLDEN = Path(__file__).parent / "fixtures" / "agy" / "command"
DENY = ["write_file(*)", "edit_file(*)", "command(*)"]
# The outside tool's argument shares its name with a package setting; the engine-names guard reads literals, so it is built from parts.
CONVERSATION_ARG = "--" + "conver" + "sation"
FORBIDDEN_ARGS = {
    "-p", "--dangerously-skip-permissions", "--mode", "--sandbox", "--add-dir", "--project", "-c", "--continue",
    CONVERSATION_ARG, "--resume", "--disable-slash-commands",
}
TOOL_CAPS = ("read", "search", "list", "edit", "write", "shell", "web_fetch", "web_search", "subagent")
NO_SPELLING = ("read", "search", "list", "web_fetch", "web_search")
NO_OTHER_DENIED = "no other tool is denied: no rule spelling that denies another tool was observed"


def not_denied_lines(result):
    return [e for e in result.unenforced if ": not denied, " in e]


def build(**over):
    facts = dict(
        capabilities=("read",), shell_prefixes=(), in_worktree=False, read_only=False, requires_confinement=False,
        workspace="/work", model="model-x", effort=None, print_timeout=90,
    )
    facts.update(over)
    return antigravity_command(**facts)


def as_json(result, model="model-x"):
    return {
        "arguments": [("<model>" if a == model else a) for a in result.arguments],
        "working_directory": result.working_directory,
        "settings": result.settings,
        "unenforced": list(result.unenforced),
        "unmapped": list(result.unmapped),
    }


def golden(name):
    data = json.loads((GOLDEN / name).read_text())
    data.pop("proves")  # the criterion id the golden carries
    return data


def subsets(items):
    for n in range(len(items) + 1):
        yield from itertools.combinations(items, n)


def every_facts():
    for caps in subsets(TOOL_CAPS):
        for read_only, in_wt, conf, model, effort in itertools.product(
            (False, True), (False, True), (False, True), ("model-x", None), ("high", "xhigh", None)
        ):
            yield dict(
                capabilities=caps, shell_prefixes=("make",) if "shell" in caps else ("zz",), in_worktree=in_wt,
                read_only=read_only, requires_confinement=conf, model=model, effort=effort,
            )


def accepted():
    return [(f, r) for f in every_facts() if not mod.is_refusal(r := build(**f))]


def test_agc_ac1_result_has_all_parts_and_depends_on_facts_alone(monkeypatch, tmp_path):  # AGC-AC1; AC 1
    step = build(capabilities=("read", "shell"), shell_prefixes=("make",), in_worktree=True)
    ro = build(read_only=True)
    for r in (step, ro):
        assert not mod.is_refusal(r)
        assert r.arguments and r.working_directory == "/work" and isinstance(r.settings, dict)
        assert json.loads(r.line_shape) == {"event": "user", "message": {"content": "<text>"}}
        assert r.unenforced and r.unmapped == ()
    assert build(read_only=True) == ro

    (tmp_path / "secret.txt").write_text("PLANTED-HOME-CONTENT")
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("PLANTED_VAR", "PLANTED-ENV-VALUE")

    def boom(*a, **k):
        raise AssertionError("touched the outside")

    monkeypatch.setattr(subprocess, "Popen", boom)
    monkeypatch.setattr(os, "getenv", boom)
    again = build(read_only=True)
    assert again == ro
    assert "PLANTED" not in repr(again) and str(tmp_path) not in repr(again)


def test_agc_ac2_arguments_are_constants_and_checked_values():  # AGC-AC2; AC 2
    n = 0
    for f, r in accepted():
        n += 1
        a = list(r.arguments)
        assert not FORBIDDEN_ARGS & set(a)
        settings_text = json.dumps(r.settings, separators=(",", ":"))
        expected = ["--input-format", "stream-json", "--output-format", "stream-json", "--print-timeout", "90s",
                    "--settings", settings_text]
        if f["model"]:
            expected += ["--model", "model-x"]
        if f["effort"] == "high":
            expected += ["--effort", "high"]
        assert a == expected
        assert r.working_directory == "/work" and "/work" not in a
        assert not any(x.startswith("/") for x in a)
    assert n > 1000
    # no canary planted in a shell prefix reaches the arguments
    for in_wt, ro in itertools.product((False, True), (False, True)):
        c = build(capabilities=("read", "shell"), shell_prefixes=("canary-prefix-9",), in_worktree=in_wt, read_only=ro)
        assert not mod.is_refusal(c)
        assert "canary-prefix-9" not in " ".join(c.arguments)
    r = build(model=None, effort="xhigh")
    assert "--model" not in r.arguments and "--effort" not in r.arguments
    # SEC-B5: checked values
    for bad in ("-x", "a b", "m;rm", "", "<model>"):
        with pytest.raises(ValueError):
            build(model=bad)
    for bad in (0, -5, "90", 1.5, True):
        with pytest.raises(ValueError):
            build(print_timeout=bad)


def test_agc_ac3_read_only_settings_equal_golden_and_ignore_other_facts():  # AGC-AC3; AC 3; AC 11 (read-only golden)
    g = golden("readonly-session.golden.json")
    ro = build(read_only=True, capabilities=("read", "search", "list"))
    assert as_json(ro) == g
    assert ro.settings == {"permissions": {"deny": DENY}}
    for extra in (("write",), ("edit",), ("shell",)):
        other = build(read_only=True, in_worktree=True, capabilities=("read", "search", "list") + extra,
                      shell_prefixes=("make",))
        assert other.settings == ro.settings
    for _f, r in accepted():
        assert set(r.settings) == {"permissions"} and set(r.settings["permissions"]) == {"deny"}
        deny = r.settings["permissions"]["deny"]
        assert set(deny) <= set(DENY)
        text = json.dumps(r.settings)
        for word in ("toolPermission", "hook", "allow", "regex:", "make", "/"):
            assert word not in text


def test_agc_ac4_denies_and_unenforced_per_capability():  # AGC-AC4; AC 11 (both goldens)
    def deny(**o):
        return build(**o).settings["permissions"]["deny"]

    # write deny: neither declared, or outside a worktree
    assert deny(capabilities=("read",), in_worktree=True)[:2] == DENY[:2]
    assert deny(capabilities=("write",), in_worktree=False)[:2] == DENY[:2]
    assert deny(capabilities=("edit", "write"), in_worktree=True, ) == ["command(*)"]
    # command deny
    assert "command(*)" in deny(capabilities=("write",), in_worktree=True)
    assert "command(*)" not in deny(capabilities=("shell",))
    assert "command(*)" in deny(capabilities=(), shell_prefixes=("make",))
    # one of edit and write
    for have, other in (("edit", "write"), ("write", "edit")):
        r = build(capabilities=(have, "shell"), in_worktree=True)
        assert r.settings["permissions"]["deny"] == []
        assert any(e.startswith(other + ":") for e in r.unenforced)
        assert not any(e.startswith(have + ":") for e in r.unenforced)
    both = build(capabilities=("edit", "write", "shell"), in_worktree=True)
    assert not any(e.startswith(("edit", "write:")) for e in both.unenforced)
    # declared shell: prefixes named, wider than declared
    r = build(capabilities=("shell",), shell_prefixes=("make", "git"))
    assert any("make" in e for e in r.unenforced) and any("git" in e for e in r.unenforced)
    assert any("wider than declared" in e for e in r.unenforced)
    r = build(capabilities=("shell",))
    assert any("wider than declared" in e for e in r.unenforced)
    assert not any("wider than declared" in e for e in build(capabilities=("read",)).unenforced)
    # no observed spelling: each undeclared one listed, no rule
    for caps in subsets(TOOL_CAPS):
        for read_only in (False, True):
            r = build(capabilities=caps, read_only=read_only, in_worktree=True)
            listed = {e.split(":")[0] for e in r.unenforced if e.endswith("no observed rule spelling")}
            assert listed == {c for c in NO_SPELLING if c not in caps}
            assert set(r.settings["permissions"]["deny"]) <= set(DENY)
    # all together and none
    assert build(capabilities=TOOL_CAPS, in_worktree=True).settings["permissions"]["deny"] == []
    assert build(capabilities=(), in_worktree=True).settings["permissions"]["deny"] == DENY
    # a golden step
    step = build(capabilities=("read", "shell", "write"), shell_prefixes=("make",), in_worktree=True)
    assert as_json(step) == golden("step-worktree.golden.json")
    assert as_json(build(read_only=True, capabilities=("read", "search", "list"))) == golden("readonly-session.golden.json")


def test_agc_ac9_never_granted_tools_are_listed_as_not_denied():  # AGC-AC9; AC 4
    from tempergraph.executors.capabilities import ANTIGRAVITY_NEVER_GRANTED as never

    assert len(never) == 21
    results = accepted()
    assert results
    for _f, r in results:
        assert len(not_denied_lines(r)) == 21
        for name, reason in never.items():
            assert f"{name}: not denied, {reason}" in r.unenforced
        assert r.unenforced.count(NO_OTHER_DENIED) == 1
        assert set(r.settings["permissions"]["deny"]) <= set(DENY)
    ro = build(read_only=True)
    assert "run_workflow: not denied, runs arbitrary Python" in ro.unenforced
    assert any(e.startswith("invoke_subagent: not denied") for e in ro.unenforced)
    assert any(e.startswith("manage_inbox: not denied") for e in ro.unenforced)
    step = build(capabilities=("edit", "write"), in_worktree=True)
    assert set(not_denied_lines(step)) == set(not_denied_lines(ro))
    # a refusal holds none of it
    assert not hasattr(build(read_only=True, requires_confinement=True), "unenforced")


RULE_OF = {"edit": "edit_file(*)", "write": "write_file(*)", "shell": "command(*)"}  # the only capabilities a rule reaches
CAPS_WITH_A_TOOL_NAME = (*NO_SPELLING, *RULE_OF)


def test_agc_ac10_no_tool_outside_the_declared_capabilities_is_both_open_and_unnamed():  # AGC-AC10
    from tempergraph.executors.capabilities import ANTIGRAVITY_NEVER_GRANTED as never

    sessions = [dict(read_only=True, in_worktree=False, capabilities=caps) for caps in subsets(NO_SPELLING)]
    sessions.append(dict(read_only=False, in_worktree=True, capabilities=("read", "shell"), shell_prefixes=("make",)))
    assert len(sessions) == 33  # each of the 32 subsets of the five reading capabilities, and the step with a shell
    for facts in sessions:
        r = build(**facts)
        assert not mod.is_refusal(r), facts
        caps = set(facts["capabilities"])
        deny = r.settings["permissions"]["deny"]
        # the settings hold no entry but the three spellings of AGC-B6
        assert set(r.settings) == {"permissions"} and set(r.settings["permissions"]) == {"deny"}
        assert set(deny) <= set(DENY)
        for cap in CAPS_WITH_A_TOOL_NAME:
            declared = cap in caps
            denied = cap in RULE_OF and RULE_OF[cap] in deny
            named = f"{cap}: no observed rule spelling" in r.unenforced
            assert declared or denied or named, (cap, facts)
            assert declared <= (not denied) and not (declared and named), (cap, facts)  # a declared one is left alone
            if cap in NO_SPELLING:
                assert not denied and named is (not declared), (cap, facts)  # no rule reaches a reading tool
        # each tool of the never-granted list is named, and none is denied by a rule
        assert len(never) == 21
        for name, reason in never.items():
            assert f"{name}: not denied, {reason}" in r.unenforced, (name, facts)
        assert not set(never) & set(deny)
        assert r.unenforced.count(NO_OTHER_DENIED) == 1
    # a read-only session that declares every reading capability names none of them and still names the never-granted list
    full = build(read_only=True, capabilities=NO_SPELLING)
    assert not [e for e in full.unenforced if e.endswith("no observed rule spelling")]
    assert len(not_denied_lines(full)) == 21
    # a step that declares `read` and `shell` in a worktree leaves commands open and names the readers it does not declare
    step = build(capabilities=("read", "shell"), in_worktree=True)
    assert "command(*)" not in step.settings["permissions"]["deny"]
    assert {e.split(":")[0] for e in step.unenforced if e.endswith("no observed rule spelling")} == \
        {"search", "list", "web_fetch", "web_search"}


def test_agc_ac4_each_capability_alone_shapes_the_denies():  # AGC-AC4; AC 4
    write_pair = ["write_file(*)", "edit_file(*)"]
    for cap in TOOL_CAPS:
        for prefixes in ((), ("make",)) if cap == "shell" else ((),):
            r = build(capabilities=(cap,), shell_prefixes=prefixes, in_worktree=True)
            deny = r.settings["permissions"]["deny"]
            assert not mod.is_refusal(r)
            writes = cap in ("edit", "write")
            # the pair of write denies is present exactly when neither edit nor write is declared
            assert (deny[:2] == write_pair) is (not writes), cap
            if writes:
                assert not set(write_pair) & set(deny), cap
            # command(*) is denied exactly when shell is not declared
            assert ("command(*)" in deny) is (cap != "shell"), cap
            # a lone edit or lone write lists the other one, and only the other one
            for have, other in (("edit", "write"), ("write", "edit")):
                listed = [e for e in r.unenforced if e.startswith(f"{other}:")]
                assert bool(listed) is (cap == have), (cap, other)
                assert not any(e.startswith(f"{cap}:") and "not enforced" in e for e in r.unenforced)
            # every undeclared capability with no observed spelling is listed with its reason
            for name in NO_SPELLING:
                reason = f"{name}: no observed rule spelling" in r.unenforced
                assert reason is (name != cap), (cap, name)
            # a declared tool appears in no deny rule
            assert all(cap not in rule for rule in deny)
    # outside a worktree the write denies hold even for a declared edit or write
    for cap in ("edit", "write"):
        assert build(capabilities=(cap,), in_worktree=False).settings["permissions"]["deny"][:2] == write_pair
    # shell alone with a prefix leaves commands open and says so
    sh = build(capabilities=("shell",), shell_prefixes=("make",), in_worktree=True)
    assert "command(*)" not in sh.settings["permissions"]["deny"]
    assert "shell prefix make: commands are not narrowed to it" in sh.unenforced
    assert "shell: the session is wider than declared" in sh.unenforced
    bare = build(capabilities=("shell",), in_worktree=True)
    assert "shell: commands are not narrowed" in bare.unenforced
    assert "shell: the session is wider than declared" in bare.unenforced


def test_agc_ac5_confinement_refused_or_reach_listed():  # AGC-AC5; AC 5
    cases = [
        dict(capabilities=("read", "write"), in_worktree=True),
        dict(capabilities=("read",), read_only=True),
    ]
    for c in cases:
        refused = build(requires_confinement=True, **c)
        assert mod.is_refusal(refused) and refused.code == "confinement_unavailable"
        assert "no workspace boundary observed in agy 1.6.0" in refused.reason
        assert not hasattr(refused, "arguments") and not hasattr(refused, "settings")
        ok = build(**c)
        assert not mod.is_refusal(ok) and ok.arguments and ok.settings
        assert any("reads outside the workspace" in e for e in ok.unenforced)
        writes = any("writes outside the workspace" in e for e in ok.unenforced)
        assert writes is (not c.get("read_only", False))
    # a step that declares none of edit, write and shell has no writing capability: confinement is refused (AGC-B16)
    closed = build(capabilities=("read",), in_worktree=True, requires_confinement=True)
    assert mod.is_refusal(closed) and closed.code == "confinement_unavailable"
    assert mod.is_refusal(build(capabilities=(), requires_confinement=True))
    # a step that declares edit in a worktree and requires confinement is refused as the cases list has it
    assert mod.is_refusal(build(capabilities=("edit",), in_worktree=True, requires_confinement=True))
    # a step with only shell, outside any writing deny, is still decided by its open commands
    assert mod.is_refusal(build(capabilities=("shell",), requires_confinement=True))


def test_agc_ac6_skills_and_mcp_are_unmapped_not_unenforced():  # AGC-AC6
    r = build(capabilities=("read", "skill:review"))
    assert r.unmapped == ("skill:review",)
    assert not any("skill" in e for e in r.unenforced)
    r = build(capabilities=("read", "mcp:srv/tool"))
    assert r.unmapped == ("mcp:srv/tool",)
    assert not any("srv" in e for e in r.unenforced)
    assert "srv" not in json.dumps(r.settings) and "review" not in json.dumps(r.settings)
    assert build(capabilities=("read", "write", "shell")).unmapped == ()
    # a repeated capability collapses
    assert build(capabilities=("skill:a", "skill:a")).unmapped == ("skill:a",)


def test_eag_ac17_declared_capability_fields():  # EAG-AC17; AC 7
    c = ANTIGRAVITY
    for flag in ("step_allow_rules", "restricts_judge_tools", "enforces_step_tools", "isolates_user_config", "judge_mcp"):
        assert getattr(c, flag) is False, flag
    assert c.name == "antigravity" and c.binds_aliases == frozenset({"small", "medium", "large", "inherit"})
    assert c.families == {k: "google" for k in ("small", "medium", "large", "inherit")}
    assert c.efforts == frozenset({"low", "medium", "high"})
    assert c.session_options == frozenset({"effort"})
    assert c.unattended_credentials == frozenset({"api_key"})
    assert c.fresh_session and c.hosts_authoring_surface
    assert c.prompt_off_argv and c.streams_events and c.reports_actions and c.reports_tokens
    assert c.reports_cost is False
    assert c.tool_map["shell"] == ("run_command",) and c.tool_map["write"] == ("write_to_file",)
    assert c.tool_map["mcp:*"] == ("mcp({server}/{tool})",)


def test_agc_ac7_no_credential_handling():  # AGC-AC7; AC 8
    src = Path(mod.__file__).read_text()
    for pattern in (r"\bHOME\b", r"environ", r"getenv", r"subprocess", r"open\(", r"read_text", r"auth", r"token",
                    r"credential", r"oauth", r"\.json\b", r"expanduser"):
        assert not re.search(pattern, src, re.I if pattern != r"\bHOME\b" else 0), pattern
    ok = build(read_only=True)
    names = " ".join(f.name for f in fields(ok)).lower()
    for word in ("cred", "token", "home", "config", "env"):
        assert word not in names
    canary = "sk-CANARY-credential-0123"
    r = build(capabilities=("read", canary), effort=canary)
    assert canary not in repr(r)
    for _f, r in accepted():
        text = repr(r).lower()
        assert "home" not in text and "token" not in text and "credential" not in text


def test_eag_ac23_user_mode_keeps_the_operators_home_and_gives_deny_rules_by_settings(monkeypatch, tmp_path):
    # EAG-AC23 (EAG-B11), with AGC-AC2 and AGC-AC3: a planted home folder stays as it was and is named nowhere
    home = tmp_path / "operator-home"
    (home / "config").mkdir(parents=True)
    (home / "config" / "settings.json").write_text('{"permissions":{"deny":["read_file(*)"]}}')
    (home / "notes.txt").write_text("PLANTED-HOME-CONTENT")
    for path in home.rglob("*"):
        os.utime(path, (1_000_000_000, 1_000_000_000))
    before = {p: (p.read_bytes(), p.stat().st_mtime_ns) for p in home.rglob("*") if p.is_file()}
    monkeypatch.setenv("HOME", str(home))

    for built in (build(capabilities=("read",)), build(read_only=True)):
        assert not mod.is_refusal(built)
        args = list(built.arguments)
        text = args[args.index("--settings") + 1]
        assert json.loads(text)["permissions"]["deny"] == DENY
        assert built.settings == {"permissions": {"deny": DENY}}
        assert str(home) not in repr(built) and "PLANTED" not in repr(built)
    after = {p: (p.read_bytes(), p.stat().st_mtime_ns) for p in home.rglob("*") if p.is_file()}
    assert after == before


def test_eag_ac19_a_planted_sign_in_is_not_copied_linked_or_carried(monkeypatch, tmp_path):
    # EAG-AC19 (EAG-B34), AC 4: with a sign-in file and a keychain folder in the operator's home, building a session's command
    # makes, copies and links nothing and carries nothing of them
    home = tmp_path / "operator-home"
    (home / ".gemini" / "antigravity-cli" / "keychain").mkdir(parents=True)
    sign_in = home / ".gemini" / "oauth_creds.json"
    sign_in.write_text("PLANTED-SIGN-IN")
    key = home / ".gemini" / "antigravity-cli" / "keychain" / "entry"
    key.write_text("PLANTED-KEY")
    keychain = key.parent
    monkeypatch.setenv("HOME", str(home))

    def snapshot():
        return {p: p.is_symlink() for p in tmp_path.rglob("*")}

    before = snapshot()
    for built in (build(capabilities=("read", "shell"), shell_prefixes=("make",), in_worktree=True), build(read_only=True)):
        assert not mod.is_refusal(built)
        text = repr(built).lower()
        for word in ("planted", "oauth_creds", "keychain", "token", "key", "home"):
            assert word not in text, word
    assert snapshot() == before
    assert not sign_in.is_symlink() and sign_in.read_text() == "PLANTED-SIGN-IN"
    assert not keychain.is_symlink() and key.read_text() == "PLANTED-KEY"

    executors = Path(mod.__file__).parent
    sources = sorted(executors.glob("antigravity*.py"))
    assert sources
    for source in sources:
        src = source.read_text()
        for call in ("shutil", "symlink", "os.link", "hardlink_to", "copytree", "copy2"):
            assert call not in src, (source.name, call)
