#!/usr/bin/env python3
"""Block L0 of specs/LINDDUP_FIRST_LOOK.md (D-252): the launcher of the first
look at A1's ensemble on LindDUP's recordings.

    python3 submit_look.py --config <pipeline config> --eval-config <rec eval
        config> --look-config <look_config.json> --inspect
    python3 submit_look.py ... --control-cls C [--dry-run] [--force]
    python3 submit_look.py ... --samples-only [--dry-run] [--force]
    python3 submit_look.py ... --no-control --hier [--dry-run] [--force]

--inspect reads the recorded view and the real bank only (no model) and
prints, per class: wells, windows, batches, donors, contaminated windows;
the bank sidecar's top-level keys and its entries that name classes,
cohorts, donors or conditions; the ensemble's members; the shards' wells.
Pass line: LOOK INSPECT OK.

Otherwise: n_shards sampling jobs (lk_s<k>, look_sample.py) and the finish
job (lk_finish, look_finish.py: look_vectors.py then look_figures.py),
`afterok` on them all, through the evaluation's jobs/eval_run.pbs, WORKDIR
this checkout. The command lines go to <out_root>/jobs/<name>.argv, the logs
to <out_root>/jobs/logs/<name>.log (written by PBS when a job ends).
--dry-run prints the qsub lines and writes nothing. Refuses when a shard's
sample json already exists, unless --force. Pass lines: LOOK DRY RUN: <n>
job(s) would be submitted / LOOK SUBMIT OK: <n> job(s) submitted.

--samples-only [amendment, D-304]: the sampling jobs alone, no finish job --
for a bank without a control class (the finish names one class "control" and
the others "DUP"), whose samples are read by the posterior checks. It names
no class and submits no lk_finish. Pass lines as above.

Run it in the training environment (sbi_env): the view and the bank are read
with the evaluation's modules. Exit 2 on the arguments, 3 on a refusal,
4 on a qsub failure.

Pure ASCII, LF only.
"""

import argparse
import json
import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import numpy as np  # noqa: E402

import look_common as LC  # noqa: E402

LC.eval_imports()

import config as C  # noqa: E402  (the pipeline's, put first by _evalpath)
import envs as E  # noqa: E402
import ev_plan  # noqa: E402
import ev_rec_config  # noqa: E402
import ev_rec_data  # noqa: E402
import ev_rec_plan  # noqa: E402
import pbs as PBS  # noqa: E402

EXIT_QSUB = 4
JOB_SCRIPT = os.path.join(LC.CHECKOUT, "hpc", "pipeline", "evaluation", "jobs", "eval_run.pbs")
JOBS_DIR = os.path.join(LC.CHECKOUT, "hpc", "pipeline", "jobs")
SAMPLER = os.path.join(_HERE, "look_sample.py")
FINISHER = os.path.join(_HERE, "look_finish.py")
HIER_TERMS = os.path.join(_HERE, "look_hier_terms.py")
HIER_FINISH = os.path.join(_HERE, "look_hier.py")
SIDECAR_WORDS = ("class", "cohort", "donor", "cond", "label", "group")
# the refusals of the evaluation's readers (final check 2026-12-04, F4): any
# other exception is a programming error and keeps its traceback
REFUSALS = (ev_plan.RefuseError, ev_rec_config.RecEvalConfigError, C.ConfigError)


def _view(cfg_path, ecfg_path, look):
    """(view, ensemble, bank name) of the look's ensemble."""
    try:
        ecfg = ev_rec_config.load(ecfg_path)
        view = ev_rec_plan.load_view(cfg_path, ecfg)
        e = ev_rec_plan.find(view, look["ensemble"])
    except REFUSALS as exc:           # the evaluation's refusals and config errors only
        raise LC.LookRefuse("the recorded view: %s" % exc)
    bank = look["bank"]
    if bank is None:
        if len(e.banks) != 1:
            raise LC.LookRefuse("ensemble %s has %d real banks (%s): name one in the look's "
                                "`bank`" % (e.name, len(e.banks), ", ".join(e.banks)))
        bank = e.banks[0]
    elif bank not in e.banks:
        raise LC.LookRefuse("bank %r is not one of ensemble %s's (%s)"
                            % (bank, e.name, ", ".join(e.banks)))
    return view, e, bank


def _bank_ids(view, bank):
    try:
        rec = ev_rec_data.recording(view, bank)
    except REFUSALS as exc:
        raise LC.LookRefuse("the real bank %s: %s" % (bank, exc))
    except ValueError as exc:
        # a bank that breaks its contract (latent_bank.ContractError, a ValueError)
        if type(exc).__name__ != "ContractError":
            raise
        raise LC.LookRefuse("the real bank %s breaks its contract: %s" % (bank, exc))
    return rec


def _short(v, limit=300):
    s = json.dumps(v, sort_keys=True, default=str)
    return s if len(s) <= limit else s[:limit] + " ... (%d characters)" % len(s)


def inspect(cfg_path, ecfg_path, look, out=print):
    """The --inspect report; returns 0."""
    view, e, bank = _view(cfg_path, ecfg_path, look)
    rec = _bank_ids(view, bank)
    out("ensemble %s: %d member(s) in %s; real bank %s (%d window(s))"
        % (e.name, len(e.records), e.folder, bank, rec["x"].shape[0]))
    for r in e.records:
        out("  member %s" % os.path.relpath(r, e.folder))
    for c in np.unique(rec["cls"]).tolist():
        s = rec["cls"] == c
        out("  cls %d: %d well(s), %d window(s), batches %s, donors %s, %d contaminated"
            % (c, np.unique(rec["well"][s]).size, int(s.sum()),
               np.unique(rec["batch"][s]).tolist(), np.unique(rec["donor"][s]).tolist(),
               int(rec["contaminated"][s].sum())))
    side = rec["sidecar"]
    out("  sidecar keys: %s" % ", ".join(sorted(side)))
    for k in sorted(side):
        if any(w in k.lower() for w in SIDECAR_WORDS):
            out("  sidecar[%s] = %s" % (k, _short(side[k])))
        elif isinstance(side[k], dict):            # one level down (e.g. provenance)
            for k2 in sorted(side[k]):
                if any(w in str(k2).lower() for w in SIDECAR_WORDS):
                    out("  sidecar[%s][%s] = %s" % (k, k2, _short(side[k][k2])))
    shard = LC.shard_of_wells(rec["well"], look["n_shards"])
    for k in range(int(look["n_shards"])):
        wells = sorted(w for w, s in shard.items() if s == k)
        n = int(np.isin(rec["well"], wells).sum())
        out("  shard %d: %d well(s), %d window(s): %s" % (k, len(wells), n, wells))
    out("LOOK INSPECT OK")
    return 0


def _qsub_line(view, look, kind, name, log, argv_file, depend, jobs=None):
    cfg = view.cfg
    j = (look["jobs"] if jobs is None else jobs)[kind]
    variables = ("ARGV_FILE=%s,ENV_NAME=%s,WORKDIR=%s,SKIP_CONDA=%s,JOBS_DIR=%s,WORK_ROOT=%s,"
                 "ROADMAP_STAGE=" % (argv_file, cfg.data["envs"]["train"], LC.CHECKOUT,
                                     "1" if E.skip_conda() else "0", JOBS_DIR,
                                     cfg.data["paths"]["work_root"]))
    for v in (argv_file, log, LC.CHECKOUT, cfg.data["paths"]["work_root"]):
        if "," in v:
            raise LC.LookRefuse("a path with a comma cannot be passed through qsub -v: %r" % v)
    line = ["qsub", "-N", name, "-q", str(look["jobs"]["queue"]),
            "-l", "select=1:ncpus=%d:mem=%s" % (int(j["ncpus"]), j["mem"]),
            "-l", "walltime=%s" % j["walltime"], "-j", "oe", "-o", log]
    if depend:
        line += ["-W", "depend=afterok:" + ":".join(depend)]
    return line + ["-v", variables, JOB_SCRIPT]


def submit(cfg_path, ecfg_path, look, control_cls, dry_run=False, force=False, out=print):
    """Submits (or prints) the jobs; returns the exit code."""
    view, e, bank = _view(cfg_path, ecfg_path, look)
    rec = _bank_ids(view, bank)
    classes = np.unique(rec["cls"]).tolist()
    samples_only = control_cls is None      # [D-304] no finish job, no control class
    if not samples_only and int(control_cls) not in classes:
        raise LC.LookRefuse("--control-cls %d is not a class of bank %s (classes %s)"
                            % (control_cls, bank, classes))
    shard = LC.shard_of_wells(rec["well"], look["n_shards"])
    n_shards = int(look["n_shards"])
    empty = [k for k in range(n_shards) if k not in set(shard.values())]
    if empty:
        raise LC.LookRefuse("shard(s) %s would have no well (%d well(s), n_shards %d)"
                            % (empty, len(shard), n_shards))
    for p in (JOB_SCRIPT, JOBS_DIR, SAMPLER) + (() if samples_only else (FINISHER,)):
        if not os.path.exists(p):
            raise LC.LookRefuse("missing in this checkout: %s" % p)
    done = [k for k in range(n_shards) if os.path.exists(LC.sample_paths(look, k)[1])]
    if done and not force:
        raise LC.LookRefuse("shard(s) %s already sampled under %s (give --force to sample "
                            "again)" % (done, LC.paths(look)["samples"]))
    jd = LC.paths(look)["jobs"]
    py = E.python_in_env()
    common = ["--config", os.path.abspath(cfg_path), "--eval-config",
              os.path.abspath(ecfg_path), "--look-config", look["_path"]]
    units = []
    for k in range(n_shards):
        units.append(("sample", "lk_s%d" % k,
                      [py, SAMPLER] + common + ["--shard", str(k), "--ncpus",
                                                str(int(look["jobs"]["sample"]["ncpus"]))]))
    if not samples_only:
        units.append(("finish", "lk_finish", [py, FINISHER] + common + ["--control-cls",
                                                                         str(int(control_cls))]))
    out("first look: ensemble %s (%d member(s)), bank %s, %d shard(s), %s, out_root %s"
        % (e.name, len(e.records), bank, n_shards,
           "the samples only (no finish job)" if samples_only else "control cls %d" % control_cls,
           look["out_root"]))
    ids, n = [], 0
    for kind, name, argv in units:
        argv_file = os.path.join(jd, "%s.argv" % name)
        log = os.path.join(jd, "logs", "%s.log" % name)
        depend = ids if kind == "finish" else []
        if dry_run:
            line = _qsub_line(view, look, kind, name, log, argv_file,
                              ["<lk_s%d>" % k for k in range(n_shards)]
                              if kind == "finish" else [])
            out("LOOK SUBMIT: %s would be submitted:\n    %s\n    command: %s"
                % (name, " ".join(line), " ".join(argv)))
            n += 1
            continue
        os.makedirs(os.path.join(jd, "logs"), exist_ok=True)
        LC.write_text_atomic(argv_file, "\n".join(argv) + "\n")
        line = _qsub_line(view, look, kind, name, log, argv_file, depend)
        try:
            job = PBS.submit(line)
        except PBS.SubmitError as exc:
            out("LOOK SUBMIT FAILED: %s: %s" % (name, exc))
            return EXIT_QSUB
        if kind == "sample":
            ids.append(job)
        n += 1
        out("LOOK SUBMIT: %s submitted %s%s, log %s"
            % (name, job, (" after " + ", ".join(depend)) if depend else "", log))
    if dry_run:
        out("LOOK DRY RUN: %d job(s) would be submitted; nothing written" % n)
    else:
        LC.write_json_atomic(os.path.join(jd, "submitted.json"),
                             {"sample_jobs": ids, "n": n, "samples_only": samples_only,
                              "control_cls": None if samples_only else int(control_cls)})
        out("LOOK SUBMIT OK: %d job(s) submitted" % n)
    return 0


def hier_groups(rec, look):
    """The hierarchy's levels on the bank (look_common.hier_nodes; sec. 7.2 of
    specs/LINDDUP_FIRST_LOOK.md); LookRefuse when the bank does not nest."""
    hier = LC.hier_of(look)
    ids = dict((c, rec[c]) for c in LC.HIER_COLUMNS)
    try:
        return LC.hier_nodes(ids, hier["levels"])
    except ValueError as exc:
        raise LC.LookRefuse("the hierarchy on bank columns %s: %s"
                            % ([e["by"] for e in hier["levels"]], exc))


def submit_hier(cfg_path, ecfg_path, look, control_cls, dry_run=False, force=False, out=print):
    """Submits (or prints) the hierarchy's jobs (sec. 7): one terms job per
    top-level node (L4), then the finish (L5) afterok on them all; returns
    the exit code. Needs the look's shards (L1) on disk."""
    hier = LC.hier_of(look)
    view, e, bank = _view(cfg_path, ecfg_path, look)
    rec = _bank_ids(view, bank)
    classes = np.unique(rec["cls"]).tolist()
    no_control = control_cls is None        # [D-316] --no-control: a bank without a control
    if not no_control and int(control_cls) not in classes:
        raise LC.LookRefuse("--control-cls %d is not a class of bank %s (classes %s)"
                            % (control_cls, bank, classes))
    levels = hier_groups(rec, look)
    top = levels[-1]
    n_g = len(top["keys"])
    if n_g < 1:
        raise LC.LookRefuse("bank %s has no window" % bank)
    for p in (JOB_SCRIPT, JOBS_DIR, HIER_TERMS, HIER_FINISH):
        if not os.path.exists(p):
            raise LC.LookRefuse("missing in this checkout: %s" % p)
    n_shards = int(look["n_shards"])
    miss = [k for k in range(n_shards) if not os.path.exists(LC.sample_paths(look, k)[1])]
    if miss:
        raise LC.LookRefuse("the look's shard(s) %s are not sampled under %s: run the first "
                            "look (submit_look.py without --hier) first"
                            % (miss, LC.paths(look)["samples"]))
    if not os.path.isfile(hier["eval_sim_npz"]):
        raise LC.LookRefuse("hier.eval_sim_npz is not a file: %s" % hier["eval_sim_npz"])
    done = [g for g in range(n_g) if os.path.exists(LC.hier_terms_paths(look, g)[1])]
    if done and not force:
        raise LC.LookRefuse("group(s) %s already have their terms under %s (give --force to "
                            "compute them again)" % (done, LC.hier_paths(look)["dir"]))
    jd = LC.paths(look)["jobs"]
    py = E.python_in_env()
    common = ["--config", os.path.abspath(cfg_path), "--eval-config",
              os.path.abspath(ecfg_path), "--look-config", look["_path"]]
    units = []
    for g in range(n_g):
        units.append(("terms", "lk_hg%04d" % g,
                      [py, HIER_TERMS] + common + ["--group", str(g), "--ncpus",
                                                   str(int(hier["jobs"]["terms"]["ncpus"]))]))
    units.append(("finish", "lk_hier", [py, HIER_FINISH] + common
                  + ([] if no_control else ["--control-cls", str(int(control_cls))])))
    out("hierarchy: ensemble %s (%d member(s)), bank %s, levels %s, K_h %d, flagged windows "
        "%s, %s, out_root %s"
        % (e.name, len(e.records), bank,
           " -> ".join("%s (%d)" % (lv["name"], len(lv["keys"])) for lv in levels),
           int(hier["candidates_per_window"]),
           "left out" if hier["exclude_flagged"] else "kept",
           "no control class" if no_control else "control cls %d" % control_cls,
           look["out_root"]))
    for g in range(n_g):
        s = top["node"] == g
        out("  group %d %s: cls %d, %d window(s), %d not contaminated"
            % (g, top["labels"][g], int(top["cls"][g]), int(s.sum()),
               int((s & ~rec["contaminated"]).sum())))
    ids, n = [], 0
    for kind, name, argv in units:
        argv_file = os.path.join(jd, "%s.argv" % name)
        log = os.path.join(jd, "logs", "%s.log" % name)
        if dry_run:
            line = _qsub_line(view, look, kind, name, log, argv_file,
                              ["<lk_hg%04d>" % g for g in range(n_g)]
                              if kind == "finish" else [], jobs=hier["jobs"])
            out("LOOK SUBMIT: %s would be submitted:\n    %s\n    command: %s"
                % (name, " ".join(line), " ".join(argv)))
            n += 1
            continue
        depend = list(ids) if kind == "finish" else []
        os.makedirs(os.path.join(jd, "logs"), exist_ok=True)
        LC.write_text_atomic(argv_file, "\n".join(argv) + "\n")
        line = _qsub_line(view, look, kind, name, log, argv_file, depend, jobs=hier["jobs"])
        try:
            job = PBS.submit(line)
        except PBS.SubmitError as exc:
            out("LOOK SUBMIT FAILED: %s: %s" % (name, exc))
            return EXIT_QSUB
        if kind == "terms":
            ids.append(job)
        n += 1
        out("LOOK SUBMIT: %s submitted %s%s, log %s"
            % (name, job, (" after " + ", ".join(depend)) if depend else "", log))
    if dry_run:
        out("LOOK HIER DRY RUN: %d job(s) would be submitted; nothing written" % n)
    else:
        LC.write_json_atomic(os.path.join(jd, "submitted_hier.json"),
                             {"terms_jobs": ids, "n": n,
                              "control_cls": None if no_control else int(control_cls)})
        out("LOOK HIER SUBMIT OK: %d job(s) submitted" % n)
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--config", required=True, help="the pipeline's project file (a copy)")
    ap.add_argument("--eval-config", required=True, help="the evaluation's file (_rec_eval.json)")
    ap.add_argument("--look-config", required=True, help="look_config.json")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--inspect", action="store_true", help="report the bank, submit nothing")
    g.add_argument("--control-cls", type=int, help="the real bank's control class")
    g.add_argument("--samples-only", action="store_true",
                   help="the sampling jobs alone: no finish job, no control class")
    g.add_argument("--no-control", action="store_true",
                   help="with --hier: the hierarchy of a bank without a control class")
    ap.add_argument("--dry-run", action="store_true", help="print the qsub lines only")
    ap.add_argument("--force", action="store_true", help="sample again over existing shards")
    ap.add_argument("--hier", action="store_true",
                    help="submit the hierarchy's jobs (sec. 7) instead of the first look's")
    try:
        a = ap.parse_args(argv)
    except SystemExit as exc:
        return LC.EXIT_ARGS if exc.code else 0
    try:
        look = LC.load(a.look_config)
        if a.inspect:
            return inspect(a.config, a.eval_config, look)
        if a.samples_only and a.hier:
            print("bad arguments: --hier needs --control-cls or --no-control, not "
                  "--samples-only", flush=True)
            return LC.EXIT_ARGS
        if a.no_control and not a.hier:
            print("bad arguments: --no-control is for --hier; without --hier use "
                  "--samples-only", flush=True)
            return LC.EXIT_ARGS
        if a.hier:
            return submit_hier(a.config, a.eval_config, look, a.control_cls,
                               dry_run=a.dry_run, force=a.force)
        return submit(a.config, a.eval_config, look, a.control_cls, dry_run=a.dry_run,
                      force=a.force)
    except LC.LookRefuse as exc:
        print("REFUSE: %s" % exc, flush=True)
        return LC.EXIT_REFUSE


if __name__ == "__main__":
    sys.exit(main())
