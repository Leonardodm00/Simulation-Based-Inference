#!/usr/bin/env python3
"""submit_checks.py -- the launcher of the posterior checks
(specs/POSTERIOR_CHECKS.md, "The launcher"; D-285).

    python3 submit_checks.py --config <pipeline config> --eval-config <rec
        eval config> --checks <checks.json> --list-nodes
    python3 submit_checks.py ... [--dry-run] [--force] [--skip-conditional]
        [--skip-cross]

--list-nodes reads the first look's shards only (no network) and prints, per
level, every node's label with its windows, contaminated, flagged and used
windows -- the labels to put in the configuration's `nodes` and `pairs`.
Pass line: PC LIST OK: <n> label(s).

Otherwise, through the evaluation's jobs/eval_run.pbs (as the first look's
launcher): one job per node (pc_n<k>, pc_nodes.py); pc_marg (pc_marginals.py)
after them all; one pc_c<k> (pc_conditional.py) per node after its node job;
one pc_x<k> (pc_cross.py) per pair after its two node jobs; pc_fig
(pc_figures.py) after everything. Resources: the configuration's `jobs`
(kinds nodes, marginals, conditional, cross, figures), the first look's
queue. --dry-run prints the qsub lines and the cost of the conditional
correlations, and writes nothing. Refuses when a node file already exists,
unless --force. Pass lines: PC DRY RUN: <n> job(s) would be submitted;
nothing written / PC SUBMIT OK: <n> job(s) submitted.

Run it in the training environment. Exit 2 on the arguments, 3 on a refusal,
4 on a qsub failure. Pure ASCII, LF only.
"""

import argparse
import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import numpy as np  # noqa: E402

import pc_common as PC  # noqa: E402

import submit_look as SL  # noqa: E402  (the first look's launcher: its job plumbing)

LC, PBS, E = SL.LC, SL.PBS, SL.E
EXIT_QSUB = SL.EXIT_QSUB
KINDS = ("nodes", "marginals", "conditional", "cross", "figures")
SCRIPTS = dict((k, os.path.join(_HERE, f)) for k, f in (
    ("nodes", "pc_nodes.py"), ("marginals", "pc_marginals.py"),
    ("conditional", "pc_conditional.py"), ("cross", "pc_cross.py"),
    ("figures", "pc_figures.py")))


def list_nodes(cfg, ecfg_path, out=print):
    """--list-nodes; returns 0."""
    W = PC.windows(cfg, ecfg_path)
    n = 0
    out("first look %s: %d window(s), %d contaminated, %d flagged (%s), %d used"
        % (cfg["_look"]["out_root"], W["rows"].size, int(W["contaminated"].sum()),
           int((W["flag"] & ~W["contaminated"]).sum()),
           "left out" if cfg["exclude_flagged"] else
           ("kept" if cfg["eval_sim_npz"] else "no gate file"), int(W["used"].sum())))
    for lv in reversed(W["levels"]):
        out("level %s (by %s): %d node(s)" % (lv["name"], ";".join(lv["by"]), len(lv["keys"])))
        for j, lab in enumerate(lv["labels"]):
            s = lv["node"] == j
            out("  %s:%s\tcls %d\twindows %d\tcontaminated %d\tflagged %d\tused %d"
                % (lv["name"], lab, int(lv["cls"][j]), int(s.sum()),
                   int((s & W["contaminated"]).sum()),
                   int((s & W["flag"] & ~W["contaminated"]).sum()), int((s & W["used"]).sum())))
            n += 1
    out("level window: %d node(s)" % W["rows"].size)
    for i, r in enumerate(W["rows"]):
        out("  window:row=%d\tcls %d\twell %d\t%s"
            % (int(r), int(W["cls"][i]), int(W["well"][i]),
               "contaminated" if W["contaminated"][i] else
               ("flagged" if W["flag"][i] else "ok")))
        n += 1
    out("PC LIST OK: %d label(s)" % n)
    return 0


def conditional_cost(cfg, W):
    """{label: density evaluations of block N3} = S (p (p - 1) / 2 G^2 + p G1)
    points x used windows x members (x (1 + M) with the member repeat)."""
    c = cfg["conditional"]
    p, M = int(W["js"]["p"]), int(W["js"]["M"])
    pts = c["n_points"] * (p * (p - 1) // 2 * c["grid"] ** 2 + p * c["grid_1d"])
    out = {}
    for lab in cfg["nodes"]:
        _a, used = PC.node_windows(W, lab)
        out[lab] = pts * int(used.size) * M * (2 if c["member_repeat"] else 1)
    return out


def submit(cfg_path, ecfg_path, cfg, dry_run=False, force=False, skip_conditional=False,
           skip_cross=False, out=print):
    """Submits (or prints) the checks' jobs; returns the exit code."""
    look = cfg["_look"]
    jobs = cfg.get("jobs") or {}
    miss = [k for k in KINDS if k not in jobs]
    if miss:
        raise PC.PCRefuse("the checks configuration's jobs lacks %s" % ", ".join(miss))
    view, e, bank = SL._view(cfg_path, ecfg_path, look)
    W = PC.windows(cfg, ecfg_path)
    for k in ("ensemble", "bank"):
        if W["js"].get(k) != {"ensemble": e.name, "bank": bank}[k]:
            raise PC.PCRefuse("the first look's shards were made with %s %r, the configuration "
                              "names %r" % (k, W["js"].get(k), {"ensemble": e.name,
                                                               "bank": bank}[k]))
    used = {}
    for lab in cfg["nodes"]:
        _a, u = PC.node_windows(W, lab)
        if u.size == 0:
            raise PC.PCRefuse("node %s has no used window (all contaminated or flagged)" % lab)
        used[lab] = int(u.size)
    for p in [SL.JOB_SCRIPT, SL.JOBS_DIR] + list(SCRIPTS.values()):
        if not os.path.exists(p):
            raise PC.PCRefuse("missing in this checkout: %s" % p)
    done = [lab for lab in cfg["nodes"] if os.path.exists(PC.node_paths(cfg, lab)[1])]
    if done and not force:
        raise PC.PCRefuse("node(s) %s already have their file under %s (give --force to "
                          "compute them again)" % (", ".join(done), PC.paths(cfg)["nodes"]))
    py = E.python_in_env()
    three = ["--config", os.path.abspath(cfg_path), "--eval-config", os.path.abspath(ecfg_path),
             "--checks", cfg["_path"]]
    units = []                                   # (kind, name, argv, names it waits for)
    node_job = {}
    for k, lab in enumerate(cfg["nodes"]):
        node_job[lab] = "pc_n%03d" % k
        units.append(("nodes", node_job[lab],
                      [py, SCRIPTS["nodes"]] + three
                      + ["--node", lab, "--ncpus", str(int(jobs["nodes"]["ncpus"]))], []))
    units.append(("marginals", "pc_marg", [py, SCRIPTS["marginals"], "--checks", cfg["_path"]],
                  list(node_job.values())))
    last = ["pc_marg"]
    if not skip_conditional:
        for k, lab in enumerate(cfg["nodes"]):
            units.append(("conditional", "pc_c%03d" % k,
                          [py, SCRIPTS["conditional"]] + three
                          + ["--node", lab, "--ncpus", str(int(jobs["conditional"]["ncpus"]))],
                          [node_job[lab]]))
            last.append("pc_c%03d" % k)
    if not skip_cross:
        for k, (a, b) in enumerate(cfg["pairs"]):
            units.append(("cross", "pc_x%03d" % k,
                          [py, SCRIPTS["cross"]] + three
                          + ["--pair", a, b, "--ncpus", str(int(jobs["cross"]["ncpus"]))],
                          [node_job[a], node_job[b]]))
            last.append("pc_x%03d" % k)
    units.append(("figures", "pc_fig", [py, SCRIPTS["figures"], "--checks", cfg["_path"]], last))

    out("posterior checks: ensemble %s (%d member(s)), bank %s; %d node(s), %d pair(s); flagged "
        "windows %s; out_root %s"
        % (e.name, len(e.records), bank, len(cfg["nodes"]), len(cfg["pairs"]),
           "left out" if cfg["exclude_flagged"] else "kept", cfg["out_root"]))
    cost = conditional_cost(cfg, W)
    for lab in cfg["nodes"]:
        out("  node %s: %d used window(s)%s"
            % (lab, used[lab], "" if skip_conditional else
               "; conditional correlations: %.3g density evaluation(s)" % cost[lab]))
    jd = PC.paths(cfg)["jobs"]
    ids, n = {}, 0
    for kind, name, argv, waits in units:
        argv_file = os.path.join(jd, "%s.argv" % name)
        log = os.path.join(jd, "logs", "%s.log" % name)
        if dry_run:
            line = SL._qsub_line(view, look, kind, name, log, argv_file,
                                 ["<%s>" % w for w in waits], jobs=jobs)
            out("PC SUBMIT: %s would be submitted:\n    %s\n    command: %s"
                % (name, " ".join(line), " ".join(argv)))
            n += 1
            continue
        depend = [ids[w] for w in waits]
        os.makedirs(os.path.join(jd, "logs"), exist_ok=True)
        PC.write_text_atomic(argv_file, "\n".join(argv) + "\n")
        line = SL._qsub_line(view, look, kind, name, log, argv_file, depend, jobs=jobs)
        try:
            ids[name] = PBS.submit(line)
        except PBS.SubmitError as exc:
            out("PC SUBMIT FAILED: %s: %s" % (name, exc))
            return EXIT_QSUB
        n += 1
        out("PC SUBMIT: %s submitted %s%s, log %s"
            % (name, ids[name], (" after " + ", ".join(depend)) if depend else "", log))
    if dry_run:
        out("PC DRY RUN: %d job(s) would be submitted; nothing written" % n)
    else:
        PC.write_json_atomic(os.path.join(jd, "submitted.json"), {"jobs": ids, "n": n})
        out("PC SUBMIT OK: %d job(s) submitted" % n)
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--config", required=True)
    ap.add_argument("--eval-config", required=True)
    ap.add_argument("--checks", required=True)
    ap.add_argument("--list-nodes", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--skip-conditional", action="store_true")
    ap.add_argument("--skip-cross", action="store_true")
    try:
        a = ap.parse_args(argv)
    except SystemExit as exc:
        return PC.EXIT_ARGS if exc.code not in (0, None) else 0
    try:
        cfg = PC.load(a.checks)
        if a.list_nodes:
            return list_nodes(cfg, a.eval_config)
        return submit(a.config, a.eval_config, cfg, dry_run=a.dry_run, force=a.force,
                      skip_conditional=a.skip_conditional, skip_cross=a.skip_cross)
    except PC.PCRefuse as exc:
        print("REFUSE: %s" % exc)
        return PC.EXIT_REFUSE


if __name__ == "__main__":
    sys.exit(main())
