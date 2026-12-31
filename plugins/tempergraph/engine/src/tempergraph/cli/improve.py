"""`evals score|bar|label` (JCL-B14, JCL-B18; `label` by a caller that is no person records a proposal, LPC-B1), `labels queue|grades` (FBK-B11, FBK-B12, FBK-B13) and the `improve` verbs (PRP-B4, PRP-B12, PRP-B18, PRP-B21, PRP-B8, PRP-B22).

Only `evals score`, `improve propose` (without `--patch`), `improve analyse` (one read-only session, CAN-B1),
`improve trial` and `improve aa` start sessions;
`improve analyses` counts a workflow's cause analyses by cause kind and reason (CAD-B9), read-only;
every other verb here is model-free.
"""

from __future__ import annotations

import argparse
import contextlib
import os
from typing import Any


def _caller(p: argparse.ArgumentParser) -> None:
    from tempergraph.cli.main import _caller_options

    _caller_options(p)


def add_parsers(sub: Any, parser_class: type[argparse.ArgumentParser]) -> None:
    pc = sub.add_parser("promote-check", help="measure a workflow version against a stage's criteria")
    pc.add_argument("workflow", help="the workflow to measure")
    pc.add_argument("--to", required=True, choices=("local-stable", "pipeline"),
                    help="the stage to promote to")
    pc.add_argument("--executor", help="measure the runs on this executor only")
    pc.add_argument("--window", type=int, default=None, metavar="N",
                    help="the number of most recent finished runs to read (default 10 for local-stable, 20 "
                         "for pipeline)")
    pc.add_argument("--stamp", action="store_true", help="write the promotion stamp when every criterion is met")
    pc.add_argument("--caller", choices=("person", "agent", "pipeline", "orchestrator", "scheduler", "engine"),
                    help="who is calling: person, agent or pipeline; a declaration can only lower trust")
    pc.add_argument("--relayed", action="store_true",
                    help="the decision is a person's, carried by an agent; checked against the person's turns after what was shown, in the agent's session")
    pc.add_argument("--json", action="store_true", help="print the criteria and figures as JSON")
    ev = sub.add_parser("evals", help="judge calibration and eval suites: score, reasons, bar, run, report, suite, bench, "
                                     "harvest, draft, add, reach, label, sheet, confirm")
    esub = ev.add_subparsers(dest="action", parser_class=parser_class)
    sc = esub.add_parser("score", help="score the gate's judge on its reviewed cases (spends)")
    sc.add_argument("workflow", help="the workflow")
    sc.add_argument("gate", help="the gate whose judge is scored")
    sc.add_argument("--executor", help="the executor of the judge sessions")
    sc.add_argument("--repeat", type=int, default=3, help="how many times each case is judged (default 3)")
    sc.add_argument("--variants", default="persuasive_account,out_of_reach",
                    help="comma-separated kinds, or none")
    sc.add_argument("--cap", type=float, default=None, metavar="USD",
                    help="the most the scoring may spend, in USD")
    sc.add_argument("--level", help="score the judge of this risk level")
    sc.add_argument("--json", action="store_true", help="print the score as JSON")
    rs_ = esub.add_parser("reasons", help="the pairs a gate's judge graded otherwise than expected, with its "
                                          "reasons, from the latest gradings (no model call)")
    rs_.add_argument("workflow", help="the workflow")
    rs_.add_argument("gate", help="the gate whose judge's reasons are printed")
    rs_.add_argument("--json", action="store_true", help="print the pairs as JSON")
    ba = esub.add_parser("bar", help="each gate's acceptance state, figures and failing rules")
    ba.add_argument("workflow", nargs="?", help="one workflow; with none, every registered workflow")
    ba.add_argument("--json", action="store_true", help="print the bar as JSON")
    ru = esub.add_parser("run", help="run the eval suites of one kind and record the results")
    ru.add_argument("workflow", help="the workflow")
    ru.add_argument("--kind", choices=("check", "judge", "step", "workflow"),
                    help="which suites to run: check, judge, step or workflow")
    ru.add_argument("--continue", dest="continue_run", metavar="RUN",
                    help="run the trials an interrupted run left, under its id; --cap may be given with it")
    ru.add_argument("--role", choices=("regression", "capability"),
                    help="only the regression or the capability suites")
    ru.add_argument("--trials", type=int, help="how many times each case runs")
    ru.add_argument("--unit", help="only the step cases of this unit (with --kind step)")
    ru.add_argument("--executor", help="the executor of live suites")
    ru.add_argument("--cap", type=float, default=None, metavar="USD",
                    help="the most the run may spend, in USD")
    ru.add_argument("--json", action="store_true", help="print the results as JSON")
    rep = esub.add_parser("report", help="figures per suite and case, graduation, stale and waiting results")
    rep.add_argument("workflow", help="the workflow")
    rep.add_argument("--json", action="store_true", help="print the report as JSON")
    gr_ = esub.add_parser("grade", help="a person's grade for a trial no grader could decide")
    gr_.add_argument("result", help="the result id, as `evals report` lists it")
    verdict = gr_.add_mutually_exclusive_group(required=True)
    verdict.add_argument("--pass", dest="passed", action="store_true", help="the trial passed")
    verdict.add_argument("--fail", dest="failed", action="store_true", help="the trial failed")
    gr_.add_argument("--reason", required=True, help="why, in a sentence")
    gr_.add_argument("--json", action="store_true", help="print the recorded grade as JSON")
    su = esub.add_parser("suite", help="check a bench suite: its cases and setups, with no model call")
    susub = su.add_subparsers(dest="suite_action", parser_class=parser_class)
    suc = susub.add_parser("check", help="name every fault of a suite file and list its cells (no model call)")
    suc.add_argument("workflow", help="the workflow whose package holds the suite")
    suc.add_argument("suite", help="the suite name, the file evals/suites/<suite>.json of the package")
    suc.add_argument("--json", action="store_true", help="print the cells and faults as JSON")
    be = esub.add_parser("bench", help="run a bench suite's cases under each of its setups and compare them")
    besub = be.add_subparsers(dest="bench_action", parser_class=parser_class)
    ber = besub.add_parser("run", help="run every cell of a suite, each in its own worktree, within a cap (spends)")
    ber.add_argument("workflow", help="the workflow whose package holds the suite")
    ber.add_argument("suite", help="the suite name, the file evals/suites/<suite>.json of the package")
    ber.add_argument("--cap", type=float, default=None, metavar="USD",
                     help="the most the whole run may spend, in USD (default 20)")
    ber.add_argument("--check", action="store_true",
                     help="list the cells and an estimate from recorded runs; start nothing")
    ber.add_argument("--again", action="store_true", help="run cells that already have a row again")
    ber.add_argument("--json", action="store_true", help="print the cells and rows as JSON")
    bep = besub.add_parser("report", help="each setup's pass rates, time and cost, and a paired result of two "
                                          "setups (no model call)")
    bep.add_argument("workflow", help="the workflow whose package holds the suite")
    bep.add_argument("suite", help="the suite name")
    bep.add_argument("--pair", nargs=2, metavar=("A", "B"), help="decide setup B against setup A on the cases both "
                                                                 "completed")
    bep.add_argument("--json", action="store_true", help="print the figures as JSON")
    hv = esub.add_parser("harvest", help="turn recorded judge misses into local calibration case candidates")
    hv.add_argument("workflow", help="the workflow")
    hv.add_argument("gate", help="the gate whose judge misses are harvested")
    hv.add_argument("--json", action="store_true", help="print the candidates as JSON")
    dr = esub.add_parser("draft", help="rebuild what a gate's judge was given at one judged attempt, as a draft "
                                       "under the state root (no model call)")
    dr.add_argument("thread", help="the thread, <workflow>/<task id> or its alias")
    dr.add_argument("gate", help="the gate whose judged attempt is drafted")
    dr.add_argument("--attempt", required=True, type=int, help="the attempt number of the judged visit")
    dr.add_argument("--json", action="store_true", help="print the draft as JSON")
    ad = esub.add_parser("add", help="add a rewritten draft fixture to the package as a candidate holdout case")
    ad.add_argument("case", metavar="WORKFLOW/GATE/CASE", help="the new case, as <workflow>/<gate>/<case>")
    ad.add_argument("--draft", required=True, help="the draft id, as `evals draft` prints it")
    ad.add_argument("--fixture", required=True, metavar="FOLDER", help="the rewritten fixture folder")
    ad.add_argument("--json", action="store_true", help="print the added case as JSON")
    rc = esub.add_parser("reach", help="record the reference a judged blocker depends on, for one case")
    rc.add_argument("case", metavar="WORKFLOW/GATE/CASE", help="the calibration case")
    rc.add_argument("--criterion", required=True, help="the judged blocker's criterion id")
    rc.add_argument("--reference", required=True, help="the key of one of the case's references")
    rc.add_argument("--json", action="store_true", help="print the recorded reach as JSON")
    rpl = esub.add_parser("replay", help="rerun the judges on kept cases and compare with the recorded score")
    rpl.add_argument("workflow", help="the workflow")
    rpl.add_argument("--executor", help="the executor of the judge sessions")
    rpl.add_argument("--cap", type=float, default=None, metavar="USD",
                     help="the most the replay may spend, in USD")
    rpl.add_argument("--json", action="store_true", help="print the comparison as JSON")
    la = esub.add_parser("label", help="write or confirm one gold label as a reviewer; a caller that is no person "
                              "records a proposed label apart from the labels")
    la.add_argument("case", metavar="WORKFLOW/GATE/CASE",
                    help="the calibration case, as <workflow>/<gate>/<case>")
    la.add_argument("--criterion", required=True, help="the criterion id")
    la.add_argument("--expected", required=True, choices=("MET", "PARTIAL", "UNMET", "N/A", "UNVERIFIABLE"),
                    help="the status the judge should give")
    la.add_argument("--reason", required=True, help="why, in a sentence")
    la.add_argument("--reviewer", help="the reviewer's handle (default the caller)")
    la.add_argument("--json", action="store_true", help="print the label as JSON")
    _caller(la)
    sh_ = esub.add_parser("sheet", help="print a gate's proposed labels that wait for a person, under one digest "
                                        "(no model call, nothing written into the package)")
    sh_.add_argument("workflow", help="the workflow")
    sh_.add_argument("gate", help="the gate whose proposed labels are printed")
    sh_.add_argument("--json", action="store_true", help="print the sheet as JSON")
    cf = esub.add_parser("confirm", help="a person writes the proposed labels of a printed sheet as their own "
                                         "labels, in bulk (no model call)")
    cf.add_argument("workflow", help="the workflow")
    cf.add_argument("gate", help="the gate whose sheet is confirmed")
    cf.add_argument("--digest", required=True, help="the digest `evals sheet` printed; only that sheet is confirmed")
    cf.add_argument("--case", action="append", default=[], metavar="C[:ID]",
                    help="confirm only this case, or this criterion of it (repeatable)")
    cf.add_argument("--except", dest="excepts", action="append", default=[], metavar="C:ID",
                    help="leave this entry waiting (repeatable)")
    cf.add_argument("--reviewer", help="the reviewer's handle (default the caller)")
    cf.add_argument("--json", action="store_true", help="print the confirmation as JSON")
    _caller(cf)
    lq = sub.add_parser("labels", help="the labelling queue and judge reliability grades")
    lsub = lq.add_subparsers(dest="action", parser_class=parser_class)
    qu = lsub.add_parser("queue", help="the gate judgements a person should label next, most useful first")
    qu.add_argument("workflow", help="the workflow")
    qu.add_argument("--json", action="store_true", help="print the queue as JSON")
    gr = lsub.add_parser("grades",
                         help="each judge's reliability figures and grade, per gate and executor binding")
    gr.add_argument("workflow", help="the workflow")
    gr.add_argument("--json", action="store_true", help="print the grades as JSON")
    im = sub.add_parser("improve", help="clusters, proposals, paired trials and cause analyses")
    isub = im.add_subparsers(dest="action", parser_class=parser_class)
    bl = isub.add_parser("backlog", help="clusters of repeated failures, ranked; read-only")
    bl.add_argument("workflow", nargs="?", help="one workflow; with none, every workflow")
    bl.add_argument("--json", action="store_true", help="print the backlog as JSON")
    rt = isub.add_parser("rates", help="the rate of one cluster's cause on each workflow version; read-only")
    rt.add_argument("workflow", help="the workflow")
    rt.add_argument("cluster", help="the cluster id, as `improve backlog` lists it")
    rt.add_argument("--json", action="store_true", help="print the rows as JSON")
    pr = isub.add_parser("propose",
                         help="draft a change for one cluster, from a patch (a person's, or another caller's "
                              "under the proposer's rules) or a proposer session")
    pr.add_argument("workflow", help="the workflow")
    pr.add_argument("cluster", help="the cluster id, as `improve backlog` lists it")
    pr.add_argument("--patch", metavar="FILE",
                    help="a unified diff over the package; only a caller classified person gets the "
                         "person's path, any other is recorded as the proposer's")
    pr.add_argument("--rule", help="the general rule the change states (needed with --patch)")
    pr.add_argument("--executor", help="the executor of the proposer session")
    pr.add_argument("--json", action="store_true", help="print the proposal as JSON")
    _caller(pr)
    tr = isub.add_parser("trial",
                         help="run a proposal against the current version on the same cases, in pairs")
    tr.add_argument("proposal", help="the proposal id")
    tr.add_argument("--target", help="first_pass_yield(unit), run_cost, outcome_met, ...")
    tr.add_argument("--cap", type=float, default=None, metavar="USD",
                    help="the most the trial may spend, in USD")
    tr.add_argument("--executor", help="the executor of the trial runs")
    tr.add_argument("--json", action="store_true", help="print the trial record as JSON")
    aa = isub.add_parser("aa",
                         help="run the case set twice on the current version to measure the noise between "
                              "runs")
    aa.add_argument("workflow", help="the workflow")
    aa.add_argument("--cap", type=float, default=None, metavar="USD",
                    help="the most the runs may spend, in USD")
    aa.add_argument("--json", action="store_true", help="print the trial record as JSON")
    op = isub.add_parser("open",
                         help="open a draft pull request for a proposal, with its trial report; never "
                              "merges")
    op.add_argument("proposal", help="the proposal id")
    op.add_argument("--json", action="store_true", help="print the pull request as JSON")
    sh = isub.add_parser("show", help="print a proposal, trial or analysis record as JSON")
    sh.add_argument("record", metavar="PROPOSAL|TRIAL|ANALYSIS", help="the record id")
    an = isub.add_parser("analyse", help="one read-only session on one cluster and a checked cause record under "
                                         "improve/analyses/")
    an.add_argument("workflow", help="the workflow")
    an.add_argument("cluster", help="the cluster id, as `improve backlog` lists it")
    an.add_argument("--executor", help="the executor of the analysis session")
    an.add_argument("--json", action="store_true", help="print the cause record as JSON")
    _caller(an)
    ns = isub.add_parser("analyses", help="a workflow's cause analyses counted by cause kind: recorded, and refused "
                                          "unparsed per reason; read-only")
    ns.add_argument("workflow", help="the workflow")
    ns.add_argument("--json", action="store_true", help="print the counts as JSON")
    from tempergraph.cli.improve_review import add_review_parser

    add_review_parser(isub)  # SRV-B23
    from tempergraph.cli.improve_filed import add_filed_parsers

    add_filed_parsers(isub)  # FFR-B1, FFR-B7
    from tempergraph.cli.improve_defects import add_defect_parsers

    add_defect_parsers(isub)  # PPD-B1, PPD-B6
    rp =isub.add_parser("reports", help="the reports the loop sent, kept waiting or withheld, newest first; "
                                         "read-only")
    rp.add_argument("--json", action="store_true", help="print the reports as JSON")
    rp.add_argument("--all-roots", action="store_true", help="every state root of the machine index")
    rsub = rp.add_subparsers(dest="reports_action", parser_class=parser_class)
    rs = rsub.add_parser("show", help="print the facts and the local text of one finding, read-only")
    rs.add_argument("thread", help="the thread, as <workflow>/<task id> or by its alias")
    rs.add_argument("finding", help="the fingerprint the report shows under `## Fingerprint`")
    rs.add_argument("--json", action="store_true", help="print the local report as JSON")
    hd = isub.add_parser("held", help="the findings the loop holds back, count first; read-only")
    hd.add_argument("--json", action="store_true", help="print the held findings as JSON")
    mu = isub.add_parser("mutes", help="each running mute with the sightings it held back and their workflow "
                                       "versions; read-only")
    mu.add_argument("--json", action="store_true", help="print the mutes as JSON")
    pv = isub.add_parser("preview", help="what the filing rules would do with the findings this machine stores: the "
                                         "issues they would open and the issue each cause meets; reads the code "
                                         "host, writes nothing")
    pv.add_argument("--json", action="store_true", help="print the preview as JSON")
    ob = isub.add_parser("outbox", help="the filing outbox: `list` its waiting entries, `clear` them, `send` them "
                                        "under the daily issue cap")
    osub = ob.add_subparsers(dest="outbox_action", parser_class=parser_class)
    osub.add_parser("list", help="print the waiting entries, oldest first, without their text")
    sd = osub.add_parser("send", help="deliver the waiting entries under the daily issue cap")
    _caller(sd)
    cl = osub.add_parser("clear", help="remove every entry (--all) or those of one fingerprint (--fingerprint)")
    cl.add_argument("--all", action="store_true", help="remove every entry")
    cl.add_argument("--fingerprint", metavar="FINGERPRINT", help="remove the entries of this fingerprint")
    _caller(cl)


def _usage(msg: str) -> Exception:
    from tempergraph.cli.main import UsageError

    return UsageError(msg)


def _needs_the_person(verb: str) -> str:
    """The refusal of a relayed `evals confirm` or `evals label` that no person's message backs (LPC-B13, LPC-B16)."""
    after = "after the sheet was printed, " if verb == "evals confirm" else "written in the last 10 minutes, "
    return (f"{verb}: no label was written; a message of the person that names `{verb}`, {after}with no negation "
            f"word before it in its sentence, is needed. Ask the person to say \"run {verb}\", or to run "
            f"`tempergraph {verb}` in their own terminal")


def _label_counts(figures: Any) -> str:
    """JCL-B24: how many labels a score read and how many of them a person confirmed in bulk."""
    if not isinstance(figures, dict) or "labels_read" not in figures:
        return ""
    return f"; labels read {figures['labels_read']}, {figures.get('labels_bulk_confirmed', 0)} bulk-confirmed"


def _progress(env: Any) -> Any:
    """One line on the error output for each finished trial or session of a measurement (LVM-B13)."""
    def line(text: str) -> None:
        env.err.write(text + "\n")
        env.err.flush()

    return line


def _suite_line(s: dict[str, Any]) -> str:
    """One suite of `evals report`; an unfinished one says how far it got and shows its rates as partial."""
    head = f"{s['kind']} {s['subject']} ({s['role']}): {s['status']}"
    rate = ""
    if "planned" in s:
        head += (", partial" if s["kind"] == "judge" else "") + (", stale" if s.get("stale") else "")
        head += f", {s['finished']} of {s['planned']}, ${s['cost_usd']:.2f}, run {s['run_id']}"
        rate = "partial "
    fig = s["figures"]
    return (head + (f", {rate}pass@1 {fig['pass_at_1']:.2f}" if fig["pass_at_1"] is not None else "")
            + (f", {rate}pass^k {fig['pass_hat_k']:.2f}" if fig["pass_hat_k"] is not None else ""))


def _suites(env: Any, a: argparse.Namespace) -> int:
    """`evals run|report|grade` (EVS-B17, EVS-B18). Only `run` on a live kind makes a model call."""
    from tempergraph.cli.main import _emit, _root, _spec
    from tempergraph.improve import calibration as cal
    from tempergraph.improve import suites

    root = _root(env)
    try:
        if a.action == "grade":
            by = os.environ.get("USER") or "unknown"
            doc: dict[str, Any] = suites.person_grade(root, a.result, bool(a.passed), a.reason, by)
            text = (f"result {a.result} graded {'passed' if a.passed else 'failed'}; "
                    f"its material: {doc['material']}\n")
        elif a.action == "report":
            doc = suites.report(_spec(env, a.workflow), root)
            lines = [_suite_line(s) for s in doc["suites"]]
            lines += [f"{s['kind']} {s['subject']}: its judge is stale, {'; '.join(s['figures']['judge_graded']['why'])}"
                      for s in doc["suites"] if (s["figures"].get("judge_graded") or {}).get("why")]  # JCL-B26
            lines += [f"graduate: {g['kind']} {g['subject']} {g['case']}" for g in doc["graduation"]]
            lines += [f"needs a person: {w['command']}; read {w['material']}" if "material" in w else
                      f"needs a person: {w['result_id']} {w['kind']} {w['subject']} {w['case']}: its material is gone"
                      for w in doc["needs_person"]]
            lines += [f"never passed, check the case first: {n['kind']} {n['subject']} {n['case']}"
                      for n in doc["never_passed"]]
            text = "\n".join(lines or [f"{a.workflow}: no eval result recorded"]) + "\n"
        else:
            progress = None if a.json else _progress(env)
            if a.continue_run is not None:
                beside = [f"--{n}" for n in ("kind", "role", "unit", "trials", "executor")
                          if getattr(a, n) is not None]
                if beside:
                    raise _usage(f"evals run --continue takes the run's own {', '.join(beside)}; give --cap only")
                spec = _spec(env, a.workflow)
                name = suites.run_executor(spec, root, a.continue_run)
                doc = suites.continue_run(spec, root, a.continue_run, registry=env.registry, repo=env.cwd,
                                          executor=env.registry.get(name) if name else None, cap_usd=a.cap,
                                          progress=progress)
            else:
                if a.kind is None:
                    raise _usage("evals run needs --kind, or --continue <run id>")
                spec = _spec(env, a.workflow)
                ex = None
                if a.kind != "check":
                    name = a.executor or spec.default_executor
                    if a.kind == "judge" and not a.executor:
                        name = env.registry.judge_executor(spec.default_executor, None, None)
                    ex = env.registry.get(name)
                doc = suites.run(spec, a.kind, root, registry=env.registry, repo=env.cwd, executor=ex, role=a.role,
                                 trials=a.trials, cap_usd=a.cap, unit=a.unit, progress=progress)
            done = sum(1 for r in doc["results"] if r["status"] == "passed")
            text = (f"{a.workflow} {doc['kind']}: {done} of {len(doc['results'])} trials passed"
                    + (" (partial: the cap was reached)" if doc["partial"] else "") + f"; run {doc['run_id']}\n")
    except (suites.SuiteRefused, cal.CalibrationError) as exc:
        raise _usage(str(exc)) from exc
    if a.json:
        _emit(env, doc)
    else:
        env.out.write(text)
    failed = a.action == "run" and any(r["status"] in ("failed", "invalid") and r["role"] == "regression"
                                       for r in doc["results"])
    return 1 if failed else 0


def _bench(env: Any, a: argparse.Namespace) -> int:
    """`evals suite check` (EVS-B20, no model call), `evals bench run` (EVS-B21 to EVS-B26) and
    `evals bench report` (EVS-B27 to EVS-B29, no model call)."""
    from tempergraph import settings as rst
    from tempergraph.cli.main import _emit, _root_or_none, _spec
    from tempergraph.improve import bench
    from tempergraph.store.layout import home_path

    if a.action == "bench":
        return _bench_verbs(env, a)
    if getattr(a, "suite_action", None) != "check":
        raise _usage("evals suite needs check")
    spec = _spec(env, a.workflow)
    try:
        doc = bench.check(spec, a.suite, env.cwd, files=rst.load_files(_root_or_none(env), home_path()),
                          executors=env.registry.available())
    except bench.BenchRefused as exc:
        raise _usage(str(exc)) from exc
    if a.json:
        _emit(env, doc)
    elif doc["problems"]:
        env.out.write("".join(f"{p['where']}: {p['message']} ({p['code']})\n" for p in doc["problems"]))
    else:
        env.out.write(f"suite {a.suite}: {len(doc['cases'])} cases under {len(doc['setups'])} setups "
                      f"({', '.join(doc['setups'])}), k {doc['k']}: {len(doc['cells'])} cells\n")
    return 2 if doc["problems"] else 0


def _bench_verbs(env: Any, a: argparse.Namespace) -> int:
    from tempergraph import settings as rst
    from tempergraph.cli.main import _emit, _root, _spec
    from tempergraph.improve import bench, suites
    from tempergraph.store.layout import home_path

    action = getattr(a, "bench_action", None)
    if action not in ("run", "report"):
        raise _usage("evals bench needs run or report")
    spec = _spec(env, a.workflow)
    root = _root(env)
    if action == "report":
        try:
            rep = bench.report(root, spec.name, a.suite, pair_with=tuple(a.pair) if a.pair else None)
        except bench.BenchRefused as exc:
            raise _usage(str(exc)) from exc
        if a.json:
            _emit(env, rep)
        else:
            env.out.write(bench.report_text(rep))
        return 0
    try:
        doc = bench.run(spec, a.suite, root, env.cwd, env.registry, cap_usd=a.cap, again=bool(a.again),
                        check_only=bool(a.check), files=rst.load_files(root, home_path()))
    except (bench.BenchRefused, suites.SuiteRefused) as exc:
        raise _usage(str(exc)) from exc
    est = doc["estimate"]
    if a.json:
        _emit(env, doc)
    elif a.check:
        lines = [f"{c['case']} #{c['repetition']} {c['setup']}: {c['state'].replace('_', ' ')}" for c in doc["cells"]]
        lines.append(f"{est['cells']} cells would run; estimate "
                     + (f"${est['total']:.2f} (${est['per_cell']:.2f} a cell, median of {est['from_runs']} "
                        "recorded runs)" if est["total"] is not None else "unknown: the workflow has no ended run")
                     + f"; cap ${doc['cap_usd']:.2f}")
        env.out.write("\n".join(lines) + "\n")
    else:
        counts: dict[str, int] = {}
        for r in doc["results"]:
            counts[r["status"]] = counts.get(r["status"], 0) + 1
        env.out.write(f"{a.workflow} bench {a.suite}: {len(doc['results'])} cells, "
                      + ", ".join(f"{n} {k.replace('_', ' ')}" for k, n in sorted(counts.items()))
                      + f"; ${doc['cost_usd']:.2f} of ${doc['cap_usd']:.2f}"
                      + (" (the cap stopped the run; rerun with a higher --cap to run the cells left)"
                         if doc["partial"] else "") + "\n")
    return 5 if doc.get("partial") else 0


def cmd_evals(env: Any, a: argparse.Namespace) -> int:
    from tempergraph.cli.main import _emit, _root_or_none, _spec
    from tempergraph.improve import calibration as cal

    if a.action in ("run", "report", "grade"):
        return _suites(env, a)
    if a.action in ("suite", "bench"):
        return _bench(env, a)
    if a.action in ("harvest", "replay"):
        from tempergraph.cli.main import _root
        from tempergraph.improve import harvest as hv
        from tempergraph.improve import suites

        spec = _spec(env, a.workflow)
        try:
            if a.action == "harvest":
                rows = hv.harvest(_root(env), spec, a.gate)
                out: dict[str, Any] = {"schema_version": 1, "workflow": spec.name, "gate": a.gate, "candidates": rows}
                text = "".join(f"{'new' if r['new'] else 'kept'} {r['case_id']}: {r['path']}\n" for r in rows) or \
                    f"{a.gate}: no recorded judge miss to harvest\n"
                text += "A candidate is no label and not in the package. Rebuild what the judge was given with " \
                        "`tempergraph evals draft <thread> <gate> --attempt <n>`, rewrite it in your own words, " \
                        "add it with `tempergraph evals add`, then a person labels it with " \
                        "`tempergraph evals label`.\n" if rows else ""
            else:
                name = a.executor or env.registry.judge_executor(spec.default_executor, None, None)
                out = hv.replay(spec, _root(env), env.registry.get(name), cap_usd=a.cap)
                text = "".join(f"{g['gate']}: {g['cases']} cases, agreement "
                               f"{g['agreement'] if g['agreement'] is not None else '-'}, {len(g['flips'])} changed\n"
                               for g in out["gates"]) or f"{spec.name}: no scored case to replay\n"
        except (cal.CalibrationError, suites.SuiteRefused) as exc:
            raise _usage(str(exc)) from exc
        if a.json:
            _emit(env, out)
        else:
            env.out.write(text)
        return 0
    if a.action == "bar":
        specs = [_spec(env, a.workflow)] if a.workflow else list(env.catalog.specs.values())
        root = _root_or_none(env)
        doc: dict[str, Any] = {"schema_version": 1, "workflows": []}
        for spec in specs:
            rows = []
            for st in cal.states(spec, root, every_level=True):
                rows.append({**st.to_json(), "needed": cal.needed(st, spec)})
            doc["workflows"].append({"workflow": spec.name, "gates": rows})
        if a.json:
            _emit(env, doc)
        else:
            for w in doc["workflows"]:
                for g in w["gates"]:
                    env.out.write(f"{w['workflow']} {g['gate']}" + (f" level {g['level']}" if g.get("level") else "")
                                  + f": {g['state']}"
                                  + (f" ({'; '.join(g['failing'])})" if g["failing"] else "")
                                  + (f"; needs {', '.join(g['needed'])}" if g["needed"] else "")
                                  + _label_counts(g.get("figures")) + "\n")
        return 0
    if a.action == "label":
        parts = a.case.split("/")
        if len(parts) != 3:
            raise _usage("evals label: the case is WORKFLOW/GATE/CASE")
        spec = _spec(env, parts[0])
        from tempergraph.provenance import decide, window_start
        from tempergraph.store.layout import home_path

        caller = env.caller(a)
        decided = decide(caller, relayed=bool(a.relayed), words=("evals label",), since=window_start(),  # PRV-B27
                         home=home_path())
        if a.relayed and decided.get("relay") == "turn_only":  # LPC-B16: the level of a confirmation
            raise _usage(_needs_the_person("evals label"))
        by_person = decided.get("decided_by") == "person"
        reviewer = a.reviewer or os.environ.get("USER") or "unknown"
        try:
            case = cal.write_label(spec, parts[1], parts[2], a.criterion, a.expected, a.reason, reviewer,
                                   person=by_person, caller=decided)
        except cal.CalibrationError as exc:
            raise _usage(str(exc)) from exc
        doc = {"case": case.case_id, "gate": case.gate, "state": case.state, "split": case.split,
               "criterion": a.criterion, "expected": a.expected, "by_person": by_person, "proposed": not by_person}
        if a.json:
            _emit(env, doc)
        elif by_person:
            env.out.write(f"label {a.expected} on {a.case} {a.criterion} written; case is {case.state}\n")
        else:
            env.out.write(f"proposed label {a.expected} on {a.case} {a.criterion} recorded; case is {case.state}\n")
        return 0
    if a.action == "sheet":
        from tempergraph.improve import label_proposals as lp

        spec = _spec(env, a.workflow)
        try:
            doc = lp.sheet(spec, a.gate)
        except cal.CalibrationError as exc:
            raise _usage(str(exc)) from exc
        lp.record_sheet(_root_or_none(env), doc)
        if a.json:
            _emit(env, doc)
            return 0
        lines = [f"{e['case']} {e['criterion']} {e['expected']}: {e['reason']} (proposed by "
                 f"{e['proposer'].get('kind') or 'unknown'}, host {e['proposer'].get('host') or 'unknown'}, "
                 f"app {e['proposer'].get('caller_app') or 'none'})"
                 for e in doc["entries"]] or [f"{a.workflow} {a.gate}: no proposed label waits for a person"]
        if doc["stale"]:
            lines.append("stale, not on the sheet:")
            lines += [f"  {e['case']} {e['criterion']}" for e in doc["stale"]]
        lines += [f"digest {doc['digest']}", doc["line"]]
        env.out.write("\n".join(lines) + "\n")
        return 0
    if a.action == "confirm":
        from tempergraph.improve import label_proposals as lp
        from tempergraph.provenance import decide
        from tempergraph.store.layout import home_path

        spec = _spec(env, a.workflow)
        caller = env.caller(a)
        since = lp.printed_at(_root_or_none(env), spec.name, a.gate, a.digest)  # LPC-B17
        decided = decide(caller, relayed=bool(a.relayed), words=("evals confirm",), since=since, home=home_path())
        if decided.get("decided_by") != "person":
            if a.relayed and decided.get("relay") == "claimed":
                raise _usage(_needs_the_person("evals confirm"))
            raise _usage("evals confirm: only a person confirms proposed labels; nothing was written")
        if decided.get("relay") == "turn_only":
            raise _usage(_needs_the_person("evals confirm"))
        reviewer = a.reviewer or os.environ.get("USER") or "unknown"
        try:
            doc = lp.confirm(spec, a.gate, a.digest, a.case, a.excepts, reviewer,
                             {k: v for k, v in decided.items()
                              if k not in ("host_session", "trace_id", "call_id")},
                             _root_or_none(env))
        except cal.CalibrationError as exc:
            raise _usage(str(exc)) from exc
        if a.json:
            _emit(env, doc)
            return 0
        lines = [f"{c['case']}: {len(c['written'])} labels written; case is {c['state']}"
                 + (f"; still lacks {', '.join(c['lacking'])}" if c["lacking"] else "") for c in doc["cases"]]
        env.out.write("\n".join(lines) + "\n")
        return 0
    if a.action == "score":
        spec = _spec(env, a.workflow)
        kinds = [] if a.variants in ("none", "") else [k.strip() for k in a.variants.split(",") if k.strip()]
        try:
            g, _, step_ex = cal.gate_spec(spec, a.gate)
            name = a.executor or (g.judge.executor if g.judge else None) or env.registry.judge_executor(
                step_ex, None, None)
            ex = env.registry.get(name)
            from tempergraph.improve import measurements

            root = _root_or_none(env)
            keeper = None
            if root is None:
                env.err.write("evals score: this folder has no state root, so the judge's reasons are not kept\n")
            else:
                keeper = measurements.JudgeKeeper(root, "score", spec.name)
            rec = cal.score(spec, a.gate, ex, repeats=a.repeat, variants=kinds, cap_usd=a.cap,
                            run_by="person", level=a.level, keeper=keeper,
                            progress=None if a.json else _progress(env))
            st = cal.state(spec, a.gate, level=a.level)
        except cal.CalibrationError as exc:
            raise _usage(str(exc)) from exc
        doc = {"score_id": rec["score_id"], "gate": a.gate, **({"level": a.level} if a.level else {}), "partial": rec["partial"], "usage": rec["usage"],
               "figures": rec["figures"], "state": st.state, "failing": st.failing}
        if a.json:
            _emit(env, doc)
        else:
            env.out.write(f"scored {a.workflow} {a.gate}: {st.state}, {rec['usage']['sessions']} sessions, "
                          f"${rec['usage']['cost_usd']:.2f}" + (" (partial: cap reached)" if rec["partial"] else "")
                          + _label_counts(rec["figures"]) + "\n")
        return 0
    if a.action in ("draft", "add", "reach"):
        return _case_verbs(env, a)
    if a.action == "reasons":
        return _reasons(env, a)
    raise _usage("evals needs score, reasons, bar,run, report, grade, suite, bench, harvest, draft, add, reach, replay, label, sheet or confirm")


def _reasons(env: Any, a: argparse.Namespace) -> int:
    """`evals reasons` (LVM-B4): read from the state root, with no model call."""
    from tempergraph.cli.main import _emit, _root_or_none, _spec
    from tempergraph.improve import calibration as cal
    from tempergraph.improve import measurements

    spec = _spec(env, a.workflow)
    try:
        cal.gate_spec(spec, a.gate)
    except cal.CalibrationError as exc:
        raise _usage(str(exc)) from exc
    root = _root_or_none(env)
    kept, pairs = measurements.graded_otherwise(root, spec.name, a.gate) if root is not None else (False, [])
    if a.json:
        _emit(env, {"schema_version": 1, "workflow": spec.name, "gate": a.gate, "kept": kept, "pairs": pairs})
        return 0
    if not kept:
        env.out.write(f"{a.gate}: nothing is kept (never graded, or pruned)\n")
        return 0
    lines = []
    for p in pairs:
        lines.append(f"{p['case']} {p['criterion']}: expected {p['expected']}, given {p['given']} (split "
                     f"{p['split']}, round {p['round']}, {p['variant']}, {p['source']}"
                     + (f", level {p['level']}" if p["level"] else "") + ")")
        if p["unread"]:
            lines.append(f"  the answer was {p['unread']}")
        lines += [f"  {k}: {p[k]}" for k in ("evidence", "place", "fix", "confidence") if p[k] not in (None, "")]
        lines += [f"  remark: {r}" for r in p["remarks"]]
    env.out.write("\n".join(lines or [f"{a.gate}: no pair was graded otherwise than expected"]) + "\n")
    return 0


def _case_verbs(env: Any, a: argparse.Namespace) -> int:
    """`evals draft|add|reach` (ROP-B20): ids, paths and counts are printed, never text."""
    from pathlib import Path

    from tempergraph.cli.main import _emit, _one, _root, _spec
    from tempergraph.improve import calibration as cal
    from tempergraph.improve import intake

    try:
        if a.action == "draft":
            spec, thread = _one(env, str(a.thread))  # a thread id or its alias, as every thread verb takes it
            doc = intake.draft(_root(env), spec, thread, a.gate, a.attempt)
            text = (f"draft {doc['draft_id']}: {doc['path']}; commit {doc['head_commit']}"
                    f"{' (dirty)' if doc.get('dirty') else ''}, {doc['workspace_files']} workspace files\n")
        else:
            parts = a.case.split("/")
            if len(parts) != 3:
                raise _usage(f"evals {a.action}: the case is WORKFLOW/GATE/CASE")
            spec = _spec(env, parts[0])
            if a.action == "add":
                doc = intake.add(_root(env), spec, parts[1], parts[2], a.draft, Path(a.fixture))
                left = ", ".join(f"{c} ({k})" for c, k in sorted(doc["reach_left_out"].items()))  # CCI-B22
                text = (f"case {parts[1]}/{parts[2]} added as a candidate holdout case: {doc['path']}"
                        f"{f'; reach left out: {left}' if left else ''}\n")
            else:
                case = cal.set_reach(spec, parts[1], parts[2], a.criterion, a.reference)
                doc = {"case": case.case_id, "gate": case.gate, "criterion": a.criterion, "reference": a.reference}
                text = f"reach of {a.criterion} on {a.case} is {a.reference}\n"
    except cal.CalibrationError as exc:
        raise _usage(str(exc)) from exc
    if a.json:
        _emit(env, doc)
    else:
        env.out.write(text)
    return 0


def _live(spec: Any) -> Any:
    from tempergraph.improve import calibration as cal

    return lambda gate, binding: cal.passing(spec, gate)


def cmd_labels(env: Any, a: argparse.Namespace) -> int:
    from tempergraph.cli.main import _emit, _root, _spec
    from tempergraph.improve import calibration as cal
    from tempergraph.improve import reliability as rel

    spec = _spec(env, a.workflow)
    root = _root(env)
    grades = rel.report(root, spec.name, cal.judged_gates(spec), _live(spec))
    if a.action == "grades":
        if a.json:
            _emit(env, {"schema_version": 1, "workflow": spec.name, "gates": grades})
        else:
            for g in grades:
                env.out.write(f"{g['gate']}: {g['grade']}" + (f" ({'; '.join(g['why'])})" if g["why"] else "") + "\n")
        return 0
    if a.action == "queue":
        rows = rel.queue(root, spec.name, {g["gate"]: g["grade"] for g in grades})
        if a.json:
            _emit(env, {"schema_version": 1, "workflow": spec.name, "queue": rows})
        else:
            for r in rows:
                env.out.write(f"{r['why']}: {r['command']}\n")
        return 0
    raise _usage("labels needs queue or grades")


def _host() -> Any:
    from tempergraph.improve.codehost import GhCodeHost

    return GhCodeHost()


def _arm_runner(env: Any) -> Any:
    from tempergraph.improve.trials import ChildRuns

    return ChildRuns(repo=env.cwd, registry=env.registry, settings=env.run_settings)


def cmd_improve(env: Any, a: argparse.Namespace) -> int:
    if a.action == "review":
        from tempergraph.cli.improve_review import cmd_review

        return cmd_review(env, a)
    if a.action in ("filed", "fix"):  # FFR-B1, FFR-B7: `filed` reads, `fix` writes one record; no code host
        from tempergraph.cli.improve_filed import cmd_filed, cmd_fix

        return (cmd_filed if a.action == "filed" else cmd_fix)(env, a)
    if a.action in ("defect", "defect-withdraw", "defects"):  # PPD-B1, PPD-B6, PPD-B10: no code host, no model
        from tempergraph.cli.improve_defects import cmd_defect, cmd_defect_withdraw, cmd_defects

        return {"defect": cmd_defect, "defect-withdraw": cmd_defect_withdraw, "defects": cmd_defects}[a.action](env, a)
    from tempergraph.cli.main import _emit, _root, _spec
    from tempergraph.improve import analysis as ana
    from tempergraph.improve import proposals as prp
    from tempergraph.improve import trials as trl

    if a.action == "reports" and getattr(a, "reports_action", None) == "show":  # LFR-B1, LFR-B7, LFR-B8: read-only
        from tempergraph.cli.main import UsageError, _one
        from tempergraph.improve import local_report

        try:
            spec, thread = _one(env, str(a.thread))
        except UsageError as exc:
            raise _usage(f"unknown thread: {exc}") from exc
        try:
            shown = local_report.build(_root(env), spec, thread, str(a.finding))
        except local_report.Refused as exc:
            raise _usage(str(exc)) from exc
        if a.json:
            _emit(env, shown)
        else:
            env.out.write(local_report.text(shown))
        return 0
    if a.action == "reports":  # SIL-B60, SIL-B61: read-only, no code host
        from tempergraph.cli.observe_cli import roots
        from tempergraph.improve import reports

        rows = reports.listing(roots(env, bool(a.all_roots)))
        if a.json:
            _emit(env, {"schema_version": 1, "reports": rows, "counts": reports.counts(rows)})
        else:
            env.out.write(reports.listing_text(rows))
        return 0
    if a.action == "held":  # HLF-B8 to HLF-B10: read-only, no code host
        from tempergraph.improve import held

        rows = held.listing([_root(env)])
        if a.json:
            _emit(env, held.document(rows))
        else:
            env.out.write(held.text(rows))
        return 0
    if a.action == "mutes":  # MUT-B2: read-only, no code host
        from tempergraph.improve import mutes

        rows = mutes.listing(_root(env))
        if a.json:
            _emit(env, mutes.document(rows))
        else:
            env.out.write(mutes.text(rows))
        return 0
    if a.action == "preview":  # PVW-B1 to PVW-B5: reads the code host, writes nothing
        from tempergraph.improve import preview

        proot = _root(env)
        known: dict[str, Any] = {}
        for wf in sorted(p.name for p in (proot / "runs").iterdir()) if (proot / "runs").is_dir() else ():
            try:
                known[wf] = _spec(env, wf)
            except Exception:  # noqa: BLE001 - a workflow this machine does not know is decided with no spec
                continue
        shown = preview.run(proot, _host(), known)
        if a.json:
            _emit(env, shown)
        else:
            env.out.write(preview.text(shown))
        return 0
    root = _root(env)
    if a.action == "outbox":
        return _outbox(env, a, root)
    try:
        if a.action == "analyse":  # CAN-B1 to CAN-B4, CAN-B21: no code host is asked for
            kind = env.caller(a).get("kind")  # CAD-B8: read first, before any session or write
            if a.relayed:  # PRV-B14: the verb decides nothing, so a relayed claim has nothing to back
                raise _usage("relay_not_applicable: improve analyse decides nothing, so --relayed does not apply")
            spec = _spec(env, a.workflow)
            name = a.executor or spec.default_executor
            if name not in env.registry.available():
                raise _usage(f"executor {name!r} is not registered in this release (not_in_release)")
            from tempergraph import settings as rst

            # LLIM-B2: the package's declared cap is the lowest rank; a settings file's value wins over it
            cap = {**rst.package_limits(spec), **_file_limits(root)}.get("analysis_cap_usd")
            rec = ana.analyse(root, spec, a.cluster, env.registry.get(name), cap_usd=cap,
                              author="agent" if kind == "agent" else "person")  # CAD-B7
            _out(env, a, rec, f"analysis {rec['analysis_id']}: {rec['state']}"
                 + (f" ({rec['refusal']})" if rec.get("refusal") else ""))
            return 0
        if a.action == "analyses":  # CAD-B9, CAD-B10: read-only, no model, no code host
            from tempergraph.improve import analysis_counts

            spec = _spec(env, a.workflow)
            counted = analysis_counts.count(root, spec.name, prp.clusters(root, spec.name))
            if a.json:
                _emit(env, {"schema_version": 1, "workflow": spec.name, "kinds": counted})
            else:
                env.out.write(analysis_counts.text(counted))
            return 0
        if a.action == "rates":  # CRV-B11 to CRV-B14, CRV-B17: read-only, no model
            from tempergraph.improve import rates

            spec = _spec(env, a.workflow)
            cl = prp.cluster(root, spec.name, a.cluster)  # CAN-B3: an unknown cluster is refused before a log is read
            if not cl.get("unit"):
                raise _usage(f"improve rates: cluster {a.cluster!r} names no unit, so no rate is stated")
            if rates.current_version(spec) is None:
                raise _usage(f"improve rates: workflow {spec.name!r} has no current version, so no rate is stated")
            versions = rates.rows(root, spec, cl)
            rdoc = {"schema_version": 1, "workflow": spec.name, "cluster_id": cl["cluster_id"], "unit": cl["unit"],
                    "cause": cl["cause"], "versions": versions, "params": [rates.param()]}
            if a.json:
                _emit(env, rdoc)
            else:
                for r in versions:
                    env.out.write(rates.verb_text(r) + "\n")
                env.out.write(rates.param_line() + "\n")
            return 0
        if a.action == "backlog":
            from tempergraph.improve import rates

            specs = [_spec(env, a.workflow)] if a.workflow else list(env.catalog.specs.values())
            machine = os.environ.get("TEMPERGRAPH_AUTONOMY")
            from tempergraph.improve.loop_reads import Reads

            listed: list[dict[str, Any]] = []
            reads = Reads(root)  # IMD-B35: one holder for the call, each record file opened once
            for s in specs:  # CRV-B15: one read of a workflow's logs gives every cluster's current row
                cs = prp.clusters(root, s.name, reads=reads)
                now = rates.current_rates(root, s.name, s, cs, reads)
                listed += [{**c, "analysis": ana.summary(ana.newest(root, c["workflow"], c["cluster_id"])),
                            "current_rate": now[str(c["cluster_id"])]} for c in cs]
            doc: dict[str, Any] = {"schema_version": 1,
                                   "autonomy": {s.name: prp.autonomy(s, machine) for s in specs},
                                   "clusters": listed, "params": [rates.param()]}
            if a.json:
                _emit(env, doc)
            else:
                for c in doc["clusters"]:
                    now_row = c["current_rate"]
                    by = c.get("writer")
                    env.out.write(f"{c['cluster_id']} {c['workflow']} {c['side']} {c['unit'] or '-'} {c['cause']}: "
                                  f"score {c['score']:.2f}, {c['runs']} runs"
                                  + (f", person {by['person']}, agent {by['agent']}" if by else "")
                                  + (" (twin folded)" if c["twin_of"] else "")
                                  + (f", analysis {c['analysis']['state']}"
                                     + (f" {c['analysis']['refusal']}" if c["analysis"].get("refusal") else "")
                                     + (f" {c['analysis']['reason']}" if c["analysis"].get("reason") else "")
                                     if c.get("analysis") else "")
                                  + ", " + (f"current {rates.row_text(now_row)}" if now_row else "no current rate")
                                  + "\n")
                if doc["clusters"]:
                    env.out.write(rates.param_line() + "\n")
            return 0
        if a.action == "propose":
            spec = _spec(env, a.workflow)
            cl = prp.cluster(root, spec.name, a.cluster)
            if a.patch:
                if not a.rule:
                    raise _usage("improve propose --patch needs --rule <the general rule the change states>")
                from pathlib import Path

                kind = env.caller(a).get("kind")  # PCI-B8: read once, before the patch file is read or anything written
                text = Path(a.patch).read_text(encoding="utf-8")
                rec = prp.record(root, spec, cl, text, author="person" if kind == "person" else "proposer",
                                 rule=a.rule)
            else:
                name = a.executor or spec.default_executor
                rec = prp.propose(root, spec, cl, env.registry.get(name))
            line = (f"proposal {rec['proposal_id']}: {rec['state']}"
                    + (f" ({rec['refusal']})" if rec.get("refusal") else "") + f", classes {rec.get('classes')}")
            if rec.get("refusal") == "literal" and rec.get("literal_hits"):  # PLC-B9: where each hit is, no text
                line += "\n" + "; ".join(f"{h['kind']} {h['file']} line {h['line']} length {h['length']}"
                                         for h in rec["literal_hits"])
            for left in rec.get("leftover_evals") or ():  # PCI-B18: a copy an earlier session left, never touched
                line += (f"\nleftover evals copy {left['path']} of worktree {left['worktree']}: it can be deleted, "
                         "or moved back into that worktree as its `evals`")
            _out(env, a, rec, line)
            return 0 if rec["state"] != "refused" else 2
        if a.action == "trial":
            from tempergraph.store.layout import outside_git

            if outside_git(env.cwd):  # a trial runs its arms in worktrees (WSP-B15 to WSP-B18)
                raise _usage("needs_git: a trial needs a git repository")
            rec = prp.load_proposal(root, a.proposal)
            spec = _spec(env, str(rec["workflow"]))
            judge = env.registry.get(a.executor or spec.default_executor) if rec.get("side") == "grader" else None
            out = trl.trial(root, spec, a.proposal, _arm_runner(env), target=a.target, cap_usd=a.cap,
                            judge_executor=judge, limits=_file_limits(root))
            from tempergraph.improve.codehost import CodeHostError

            made: list[dict[str, Any]] = []
            with contextlib.suppress(CodeHostError):  # PRP-B25: a host that is down leaves the comment in the outbox
                trl.comment_result(root, out, _host(), autonomy=prp.autonomy(spec, os.environ.get("TEMPERGRAPH_AUTONOMY")),
                                   rows=made)
            told = _notice(env, root, made)  # SIL-B57: a result comment on another repository's issue is a report
            if told:
                out = {**out, "notice": told}
            lost = out.get("unscorable")
            _out(env, a, out, f"trial {out['trial_id']}: {out['decision']}"
                 + (f" ({out['reason']})" if out.get("reason") else "")
                 + f", {out['counts']['wins']} wins {out['counts']['losses']} losses {out['counts']['ties']} ties"
                 + (f", {lost['count']} unscorable: "
                    + ", ".join(f"{c['case']} ({c['why']})" for c in lost["cases"]) if lost else ""))
            return 0
        if a.action == "aa":
            spec = _spec(env, a.workflow)
            out = trl.aa(root, spec, _arm_runner(env), cap_usd=a.cap, limits=_file_limits(root))
            _out(env, a, out, f"A/A {out['trial_id']}: noise floor {out['noise_floor']}")
            return 0
        if a.action == "open":
            rec = prp.load_proposal(root, a.proposal)
            spec = _spec(env, str(rec["workflow"]))
            out = prp.open_pr(root, spec, a.proposal, _host())
            _out(env, a, out, f"proposal {a.proposal}: " + (f"draft pull request {out['pull_request']}"
                                                            if out.get("pull_request") else
                                                            f"not opened ({out.get('open_error')})"))
            return 0 if out.get("pull_request") else 1
        if a.action == "show":
            try:
                doc = prp.load_proposal(root, a.record)
            except prp.ProposalError:
                try:
                    doc = trl.load_trial(root, a.record)
                except trl.TrialRefused:
                    doc = ana.load_analysis(root, a.record)  # CAN-B23
            _emit(env, doc)
            return 0
    except (prp.ProposalError, trl.TrialRefused, ana.AnalysisRefused) as exc:
        raise _usage(str(exc)) from exc
    raise _usage("improve needs backlog, rates, propose, analyse, analyses, trial, aa, open, show, outbox or reports")


def _notice(env: Any, root: Any, rows: list[dict[str, Any]]) -> str | None:
    """SIL-B57, SIL-B58, ICAP-B14: the notice for the rows a command sent to a repository other than the state root's
    own, printed on standard error and returned; None when none is due. It never changes what was sent: a notice
    that cannot be made or printed is left out."""
    try:
        from pathlib import Path

        from tempergraph.git import main_checkout
        from tempergraph.identity import repo_slug
        from tempergraph.improve import reports

        other = reports.other_repositories(rows, repo_slug(main_checkout(Path(root).parent)))
        if not other:
            return None
        text = reports.notice(other)
        with contextlib.suppress(Exception):
            env.err.write(text + "\n")
        return text
    except Exception:  # noqa: BLE001 - best effort
        return None


def _age_days(entry: dict[str, Any], now: Any) -> float | None:
    from datetime import UTC, datetime

    try:
        at = datetime.fromisoformat(str(entry.get("queued_at") or "").replace("Z", "+00:00"))
    except ValueError:
        return None
    at = at if at.tzinfo else at.replace(tzinfo=UTC)
    return round((now - at).total_seconds() / 86400, 1)


def _outbox(env: Any, a: argparse.Namespace, root: Any) -> int:
    """CLI-B21 to CLI-B23: list the filing outbox without a body, or clear it whole or by fingerprint."""
    from datetime import UTC, datetime

    from tempergraph.cli.main import _emit
    from tempergraph.improve.filing import Outbox

    box = Outbox.at(root)
    if a.outbox_action == "list":
        now = datetime.now(UTC)
        rows = []
        for e in box.entries():
            row: dict[str, Any] = {"op": e.get("op"), "repo": e.get("repo")}
            if e.get("op") == "create":
                row["title"] = e.get("title")
            else:
                row["number"] = e.get("number")
            row["fingerprint"] = e.get("fingerprint")
            row["age_days"] = _age_days(e, now)
            if e.get("capped") is True:  # ICAP-B10: kept for the cap, not put back by a refused send
                row["capped"] = True
            if e.get("list_unreadable") is True:  # LFS-B18: kept because an issue list could not be read
                row["list_unreadable"] = True
            rows.append(row)
        rows.sort(key=lambda r: (r["age_days"] is None, -(r["age_days"] or 0.0)))  # oldest first, none last
        _emit(env, {"schema_version": 1, "entries": rows})
        return 0
    if a.outbox_action == "clear":
        if bool(a.all) == bool(a.fingerprint):
            raise _usage("improve outbox clear needs exactly one of --all and --fingerprint <fingerprint>")
        caller = env.caller(a)
        removed = box.remove(None if a.all else a.fingerprint)
        _emit(env, {"schema_version": 1, "removed": removed, "caller": caller})
        return 0
    if a.outbox_action == "send":
        from tempergraph.improve import filing

        caller = env.caller(a)
        cap = _file_issue_cap(root)
        before = [dict(e) for e in box.entries()]
        results = (filing.file([], _host(), box, issue_cap=cap, now=datetime.now(UTC), confirmation="by hand")
                   if before else [])  # LIT-B1: a person or an agent sends it after the loop built it
        sent = sum(1 for r in results if r.get("op") in ("redelivered", "commented", "analysis_commented"))
        dropped = sum(1 for r in results if r.get("op") == "outbox_dropped")
        doc: dict[str, Any] = {"schema_version": 1, "sent": sent, "stayed": len(box.entries()), "dropped": dropped,
                               "caller": caller}
        from tempergraph.improve import reports

        made: list[dict[str, Any]] = []
        try:  # LFS-B16: the ledger, in a guard of its own; a ledger that cannot be written changes no output
            made = reports.record_filing(root, [], results, before, datetime.now(UTC)) if results else []
        except Exception:  # noqa: BLE001 - best effort
            made = []
        text = _notice(env, root, made)
        if text:
            doc["notice"] = text
        _emit(env, doc)
        return 0
    raise _usage("improve outbox needs list, clear or send")


def _file_issue_cap(root: Any) -> int | None:
    """ICAP-B13: `run.loop_issue_cap` from the settings files (see `_file_limit`)."""
    got = _file_limit(root, "loop_issue_cap")
    return None if got is None else int(got)


def _file_limits(root: Any) -> dict[str, float]:
    """LLIM-B6: the nine limits that the settings files with no workflow give; a key that is not given is left out."""
    from tempergraph import settings as rst

    return {k: v for k in rst.LOOP_LIMIT_KEYS if (v := _file_limit(root, k)) is not None}


def _file_limit(root: Any, name: str) -> float | None:
    """`run.<name>` from the settings files with no workflow: the `defaults` and the `overrides`
    entries for workflow `*`, ranked as RST-B22 ranks them; a value the catalog refuses, a files error, or no value
    gives no value (None)."""
    from collections.abc import Mapping

    from tempergraph import settings as rst
    from tempergraph.store.layout import home_path

    try:
        files = rst.load_files(root, home_path())
    except Exception:
        return None
    key = f"run.{name}"
    for doc_name, section in (("project", "overrides"), ("user", "overrides"), ("project", "defaults"),
                              ("user", "defaults")):
        doc = getattr(files, doc_name)
        if not isinstance(doc, Mapping):
            continue
        values: list[Any] = []
        if section == "overrides":
            for entry in doc.get("overrides") or []:
                if isinstance(entry, Mapping) and entry.get("workflow") == "*" and isinstance(entry.get("set"), Mapping) \
                        and key in entry["set"]:
                    values.append(entry["set"][key])
        elif isinstance(doc.get("defaults"), Mapping) and key in doc["defaults"]:
            values.append(doc["defaults"][key])
        if values:
            try:
                return rst.CATALOG[name].check(values[-1])
            except (rst.SettingError, KeyError, TypeError, ValueError, AttributeError):
                return None
    return None


def _out(env: Any, a: argparse.Namespace, doc: Any, line: str) -> None:
    from tempergraph.cli.main import _emit

    if getattr(a, "json", False):
        _emit(env, doc)
    else:
        env.out.write(line + "\n")


COMMANDS = {"evals": cmd_evals, "labels": cmd_labels, "improve": cmd_improve}


def cmd_promote_check(env: Any, a: argparse.Namespace) -> int:
    """PRO-B6: read-only without `--stamp`; exit 0 when every criterion is met, 6 when any is not."""
    from tempergraph.cli.main import _emit, _root, _spec
    from tempergraph.improve import promotion as pro
    from tempergraph.provenance import decide, window_start
    from tempergraph.store.layout import home_path

    spec = _spec(env, a.workflow)
    if a.executor and a.executor not in env.registry.available():
        raise _usage(f"executor {a.executor!r} is not registered in this release (not_in_release)")
    since = window_start()  # PRV-B27: taken before the check, which may run long
    try:
        rep = pro.check(spec, _root(env), to=a.to, executor=a.executor, size=a.window)
        if a.stamp:
            caller = decide(env.caller(a), relayed=bool(a.relayed), words=("stamp", "promote"), since=since,
                            home=home_path())
            rep = pro.stamp(spec, rep, caller)
    except pro.PromotionRefused as exc:
        raise _usage(str(exc)) from exc
    if a.json:
        _emit(env, rep.to_json())
    else:
        env.out.write(pro.text(rep))
    return rep.exit_code
