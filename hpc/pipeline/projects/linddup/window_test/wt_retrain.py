#!/usr/bin/env python3
"""Block W5 (specs/LINDDUP_WINDOW_TEST.md sec. 9): the retraining of A1's
network on the normalised banks, on davinci's GPUs (D-262) -- the bank
profile, the members' jobs, their status, and the best-fit folder the
evaluation and the first look read.

    python3 wt_retrain.py --wt-config <wt_config.json> profile
    python3 wt_retrain.py --wt-config <wt_config.json> submit [--dry-run] [--seeds k,...]
    python3 wt_retrain.py --wt-config <wt_config.json> status
    python3 wt_retrain.py --wt-config <wt_config.json> finish

CONTRACT (wave 2): the signatures below are fixed.

Pure ASCII, LF only.
"""

import argparse
import glob
import hashlib
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import wt_common as WC  # noqa: E402

EXIT_QSUB = 4
RUNNER_TAIL = "/hpc/joint/stage3/run_joint_arms.py"
POOLING = "normalised"
D262 = ("D-262: the retraining of A1's network on banks pooled by (W8) on both sides "
        "(specs/LINDDUP_WINDOW_TEST.md sec. 9); written by wt_retrain.py profile")
BEST_SCHEMA = "best_fit_complete/1"
SUBMIT_FILE = "retrain_submit.json"
DEVICE_PBS = ("hpc", "joint", "stage3", "jobs", "device_check.pbs")


# ---------------------------------------------------------------- helpers

def _read_json(path, what):
    if not os.path.isfile(path):
        raise WC.WtRefuse("%s not found: %s" % (what, path))
    try:
        with open(path) as fh:
            return json.load(fh)
    except ValueError as exc:
        raise WC.WtRefuse("%s is not valid json (%s): %s" % (what, exc, path))


def _rt(wt):
    rt = wt.get("retrain")
    if not isinstance(rt, dict):
        raise WC.WtRefuse("%s has no retrain block" % wt.get("_path", "the wt_config"))
    return rt


def _dataset(wt):
    base = _read_json(wt["base_pipeline_config"], "the base pipeline config")
    ds = base.get("dataset")
    if not isinstance(ds, str) or not ds:
        raise WC.WtRefuse("%s has no dataset name" % wt["base_pipeline_config"])
    return base, ds


def _best_dir(wt, ds):
    return os.path.join(_rt(wt)["runs_root"], "A1", ds + "_best")


def _flag_index(argv, flag):
    return argv.index(flag) if flag in argv else -1


def _first(pattern):
    found = sorted(glob.glob(pattern))
    return found[0] if found else None


def _member_files(folder, k):
    """(record, per-row file) of member k in a best-fit folder; None each when absent."""
    d = os.path.join(folder, "member_seed%d" % int(k))
    return (_first(os.path.join(d, "*_seed%d.json" % int(k))),
            _first(os.path.join(d, "*_seed%d_perrow.npz" % int(k))))


def _a1_complete(wt):
    rt = _rt(wt)
    p = os.path.join(rt["a1_best_root"], "BEST_FIT_COMPLETE.json")
    bf = _read_json(p, "A1's BEST_FIT_COMPLETE.json")
    seeds = bf.get("member_seeds")
    if (not isinstance(seeds, list) or not seeds
            or not all(isinstance(s, int) and not isinstance(s, bool) for s in seeds)):
        raise WC.WtRefuse("%s: member_seeds must be a non-empty list of integers" % p)
    return bf, [int(s) for s in seeds]


def _highest_argv(folder, k):
    """(path, n) of the highest-n `jobs/member_seed<k>.<n>.argv`, or (None, None)."""
    best = (None, -1)
    rx = re.compile(r"^member_seed%d\.(\d+)\.argv$" % int(k))
    jd = os.path.join(folder, "jobs")
    if os.path.isdir(jd):
        for name in os.listdir(jd):
            m = rx.match(name)
            if m and int(m.group(1)) > best[1]:
                best = (os.path.join(jd, name), int(m.group(1)))
    return best if best[0] else (None, None)


def _read_argv_file(path):
    with open(path) as fh:
        lines = fh.read().split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    return lines


def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


# ---------------------------------------------------------------- the transform

def _value_at(out, flag):
    """Index of the value after `flag` in `out`; WtRefuse when the flag is
    absent or has no value."""
    i = _flag_index(out, flag)
    if i < 0:
        raise WC.WtRefuse("the argv has no %s" % flag)
    if i + 1 >= len(out):
        raise WC.WtRefuse("the argv's %s has no value" % flag)
    return i + 1


def transform_argv(argv, seed, wt, checkout=None):
    """list of str: (T1)-(T7) of sec. 9 on A1's member argv `argv` (a list of
    str) for member seed `seed`; checkout None = WC.CHECKOUT. WtRefuse on a
    refusal of (T2), (T3), (T6) or (T7)."""
    checkout = os.path.abspath(checkout or WC.CHECKOUT)
    rt = _rt(wt)
    _base, ds = _dataset(wt)
    out = [str(a) for a in argv]
    if len(out) < 2:
        raise WC.WtRefuse("the argv has fewer than two arguments")
    # (T2): the old checkout from the runner's path
    if not out[1].endswith(RUNNER_TAIL):
        raise WC.WtRefuse("argv[1] must end with %s, got %r" % (RUNNER_TAIL, out[1]))
    r_old = out[1][:-len(RUNNER_TAIL)]
    if not r_old:
        raise WC.WtRefuse("argv[1] %r names no old checkout before /hpc/" % out[1])
    pre = r_old + "/"
    for i in range(1, len(out)):
        if out[i].startswith(pre):
            out[i] = checkout + "/" + out[i][len(pre):]
    # (T1)
    out[0] = "python"
    banks = os.path.join(rt["runs_root"], "banks")
    # (T3)
    for flag, name in (("--sim-shards", ds + "_sim"), ("--real-shards", ds + "_real")):
        j = _value_at(out, flag)
        out[j] = os.path.join(banks, name, "shard_*.npz")
    # (T4)
    out[_value_at(out, "--out-dir")] = os.path.join(_best_dir(wt, ds), "member_seed%d" % int(seed))
    # (T7)
    j = _value_at(out, "--seed")
    try:
        same = int(out[j]) == int(seed)
    except ValueError:
        same = False
    if not same:
        raise WC.WtRefuse("the argv's --seed is %r, not the member seed %d" % (out[j], int(seed)))
    # (T5)
    if _flag_index(out, "--threads") >= 0:
        out[_value_at(out, "--threads")] = str(rt["threads"])
    else:
        out += ["--threads", str(rt["threads"])]
    # (T6)
    if _flag_index(out, "--device") >= 0:
        raise WC.WtRefuse("the argv already has --device")
    out += ["--device", rt["device"]]
    return out


# ---------------------------------------------------------------- profile

def write_profile(wt, out=print):
    """The `profile` command: writes the new bank profile; returns its path."""
    rt = _rt(wt)
    base = _read_json(rt["base_profile"], "the base bank profile")
    for k in ("bank_root", "real_bank_root", "plan_out"):
        if not isinstance(base.get(k), str) or not base[k]:
            raise WC.WtRefuse("the base profile %s lacks %s" % (rt["base_profile"], k))
    if "pooling" in base:
        raise WC.WtRefuse("the base profile %s already has pooling (%r)"
                          % (rt["base_profile"], base["pooling"]))
    plan_dir, plan_name = os.path.split(base["plan_out"])
    folder, parent = os.path.split(plan_dir)
    if not parent:
        raise WC.WtRefuse("the base profile's plan_out %r has no <tag> folder" % base["plan_out"])
    new = dict(base)
    new["pooling"] = POOLING
    new["bank_root"] = os.path.join(rt["banks_root"], rt["new_tag"] + "_sim")
    new["real_bank_root"] = os.path.join(rt["banks_root"], rt["new_tag"] + "_real")
    new["plan_out"] = os.path.join(folder, rt["new_tag"], plan_name)
    new["_comment"] = D262
    path = os.path.join(os.path.dirname(os.path.abspath(rt["base_profile"])),
                        "bank_profile_%s.json" % rt["new_tag"])
    if os.path.exists(path):
        old = _read_json(path, "the existing profile")
        if old != new:
            raise WC.WtRefuse("%s exists with other content" % path)
    else:
        WC.write_json_atomic(path, new)
    out(path)
    out("RETRAIN PROFILE OK")
    return path


# ---------------------------------------------------------------- submit

def _sidecar_convention(path):
    side = os.path.splitext(path)[0] + ".json"
    return _read_json(side, "the sidecar").get("scale_convention"), side


def _check_banks(wt):
    rt = _rt(wt)
    sim_root = os.path.join(rt["banks_root"], rt["new_tag"] + "_sim")
    if not os.path.isfile(os.path.join(sim_root, "BANK_RECORD.json")):
        raise WC.WtRefuse("%s has no BANK_RECORD.json: the bank's gate has not passed"
                          % sim_root)
    want = WC.SCALE_CONVENTIONS["N"]
    shards = sorted(glob.glob(os.path.join(sim_root, "shard_*.npz")))
    if not shards:
        raise WC.WtRefuse("%s holds no shard" % sim_root)
    real_shard = WC.variant_paths(wt, rt["real_variant"])["real_shard"]
    sim_conv = [_sidecar_convention(s) for s in shards]
    real_conv = _sidecar_convention(real_shard)
    bad = [c for c in sim_conv + [real_conv] if c[0] != want]
    if bad:
        raise WC.WtRefuse(
            "scale_convention mismatch (both banks must be %r): the simulated bank %s has %s; "
            "the real %s bank %s has %s" % (
                want, sim_root, ", ".join(sorted(set(repr(c[0]) for c in sim_conv))),
                rt["real_variant"], real_shard, repr(real_conv[0])))
    return sim_root, os.path.dirname(real_shard)


def _link_plan(wt, ds, sim_root, real_dir):
    rt = _rt(wt)
    banks = os.path.join(rt["runs_root"], "banks")
    plan = []
    for name, target in ((ds + "_sim", sim_root), (ds + "_real", real_dir)):
        link = os.path.join(banks, name)
        if os.path.islink(link):
            cur = os.readlink(link)
            if os.path.abspath(os.path.join(banks, cur)) != os.path.abspath(target):
                raise WC.WtRefuse("%s is a link to %s, not to %s" % (link, cur, target))
        elif os.path.exists(link):
            raise WC.WtRefuse("%s exists and is not a link" % link)
        plan.append((link, target))
    return plan


def _qsub_line(wt, argv_file, k, log):
    rt = _rt(wt)
    j = rt["job"]
    script = os.path.join(WC.CHECKOUT, *DEVICE_PBS)
    workdir = os.path.join(WC.CHECKOUT, "hpc", "joint", "stage3")
    for v in (rt["env"], WC.CHECKOUT, argv_file, workdir):
        if "," in v:
            raise WC.WtRefuse("a value with a comma cannot be passed through qsub -v: %r" % v)
    variables = "MODE=argv,ENV_NAME=%s,REPO=%s,ARGV_FILE=%s,WORKDIR=%s" % (
        rt["env"], WC.CHECKOUT, argv_file, workdir)
    return ["qsub", "-N", "rt_s%d" % int(k), "-q", str(j["queue"]),
            "-l", "select=1:ncpus=%d:ngpus=%d:mem=%s" % (int(j["ncpus"]), int(j["ngpus"]), j["mem"]),
            "-l", "walltime=%s" % j["walltime"], "-j", "oe", "-o", log, "-v", variables, script]


def submit(wt, dry_run=False, seeds=None, out=print):
    """The `submit` command; returns the exit code."""
    rt = _rt(wt)
    _base, ds = _dataset(wt)
    sim_root, real_dir = _check_banks(wt)
    bf, member_seeds = _a1_complete(wt)
    src = {}
    for k in member_seeds:
        p, _n = _highest_argv(rt["a1_best_root"], k)
        if p is None:
            raise WC.WtRefuse("A1's member seed %d has no jobs/member_seed%d.<n>.argv in %s"
                              % (k, k, rt["a1_best_root"]))
        src[k] = p
    if seeds is None:
        chosen = list(member_seeds)
    else:
        dup = sorted(set(x for x in seeds if list(seeds).count(x) > 1))
        if dup:
            raise WC.WtRefuse("--seeds names seed %s more than once"
                              % ", ".join(str(x) for x in dup))
        extra = [s for s in seeds if s not in member_seeds]
        if extra:
            raise WC.WtRefuse("seeds %s are not among A1's member seeds %s" % (extra, member_seeds))
        chosen = list(seeds)
    links = _link_plan(wt, ds, sim_root, real_dir)
    best = _best_dir(wt, ds)
    jobs = os.path.join(best, "jobs")
    todo, done = [], []
    for k in chosen:
        rec, _pr = _member_files(best, k)
        if rec:
            done.append(k)
            continue
        new = transform_argv(_read_argv_file(src[k]), k, wt)
        argv_file = os.path.join(jobs, "member_seed%d.0.argv" % k)
        log = os.path.join(jobs, "member_seed%d.0.log" % k)
        todo.append((k, new, argv_file, _qsub_line(wt, argv_file, k, log)))
    for k in done:
        out("seed %d: done (its record exists in %s): skipped" % (k, os.path.join(best, "member_seed%d" % k)))
    if dry_run:
        for k, new, argv_file, line in todo:
            out("seed %d: source %s\n    new argv file: %s\n    %s" % (k, src[k], argv_file, " ".join(line)))
        out("RETRAIN DRY RUN: %d job(s) would be submitted" % len(todo))
        return WC.EXIT_OK
    # writes
    for link, target in links:
        if not os.path.islink(link):
            os.makedirs(os.path.dirname(link), exist_ok=True)
            os.symlink(target, link)
    sub_path = os.path.join(jobs, SUBMIT_FILE)
    rec = {"schema": "retrain_submit/1", "seeds": {}}
    if os.path.isfile(sub_path):
        try:
            with open(sub_path) as fh:
                old = json.load(fh)
            if isinstance(old.get("seeds"), dict):
                rec["seeds"].update(old["seeds"])
        except ValueError:
            pass
    if todo:
        pipe_dir = os.path.join(WC.CHECKOUT, "hpc", "pipeline")
        if pipe_dir not in sys.path:
            sys.path.insert(0, pipe_dir)
        import pbs as PBS
    for k, new, argv_file, line in todo:
        WC.write_text_atomic(argv_file, "\n".join(new) + "\n")
        try:
            job = PBS.submit(line)
        except PBS.SubmitError as exc:
            if rec["seeds"]:
                WC.write_json_atomic(sub_path, rec)
            out("RETRAIN SUBMIT FAILED: seed %d: %s" % (k, exc))
            return EXIT_QSUB
        rec["seeds"][str(k)] = {"source_argv": src[k], "argv": argv_file, "job_id": job}
        out("seed %d: job %s, log %s" % (k, job, line[line.index("-o") + 1]))
        WC.write_json_atomic(sub_path, rec)
    if not todo:
        os.makedirs(jobs, exist_ok=True)
        WC.write_json_atomic(sub_path, rec)
    out("RETRAIN SUBMIT OK: %d job(s)" % len(todo))
    return WC.EXIT_OK


# ---------------------------------------------------------------- status

def _last_line(path):
    last = ""
    with open(path, errors="replace") as fh:
        for line in fh:
            if line.strip():
                last = line.rstrip("\n")
    return last


def status(wt, out=print):
    """The `status` command; returns the exit code."""
    _base, ds = _dataset(wt)
    _bf, seeds = _a1_complete(wt)
    best = _best_dir(wt, ds)
    n_done = 0
    for k in seeds:
        rec, _pr = _member_files(best, k)
        ckpt = _first(os.path.join(best, "member_seed%d" % k, "*_train_ckpt.pt"))
        log, logn = None, -1
        rx = re.compile(r"^member_seed%d\.(\d+)\.log$" % k)
        jd = os.path.join(best, "jobs")
        if os.path.isdir(jd):
            for name in os.listdir(jd):
                m = rx.match(name)
                if m and int(m.group(1)) > logn:
                    log, logn = os.path.join(jd, name), int(m.group(1))
        last = _last_line(log) if log else "(no log)"
        n_done += 1 if rec else 0
        out("seed %d: record %s | checkpoint %s | log: %s" % (
            k, "yes" if rec else "no", "yes" if ckpt else "no", last))
    out("RETRAIN STATUS: %d of %d member(s) with a record" % (n_done, len(seeds)))
    return WC.EXIT_OK


# ---------------------------------------------------------------- finish

def _config_copies(wt, base_pipeline, runs_root, cdir):
    """Writes the three config copies; returns the pipeline copy's path."""
    paths = base_pipeline.get("paths")
    if not isinstance(paths, dict):
        raise WC.WtRefuse("%s has no paths object" % wt["base_pipeline_config"])
    pc = json.loads(json.dumps(base_pipeline))
    pc["paths"]["banks_root"] = os.path.join(runs_root, "banks")
    pc["paths"]["runs_root"] = runs_root
    p_pipe = os.path.join(cdir, "linddup.json")
    WC.write_json_atomic(p_pipe, pc)
    ev = _read_json(wt["eval_config"], "the evaluation config")
    ev["out_root"] = os.path.join(runs_root, "evaluation_rec")
    WC.write_json_atomic(os.path.join(cdir, "linddup_rec_eval.json"), ev)
    lk = _read_json(wt["base_look_config"], "the base look config")
    lk["out_root"] = os.path.join(runs_root, "first_look")
    WC.write_json_atomic(os.path.join(cdir, "look_config.json"), lk)
    return p_pipe


def finish(wt, out=print):
    """The `finish` command; returns the exit code."""
    rt = _rt(wt)
    base, ds = _dataset(wt)
    bf, seeds = _a1_complete(wt)
    best = _best_dir(wt, ds)
    complete = os.path.join(best, "BEST_FIT_COMPLETE.json")
    if os.path.exists(complete):
        raise WC.WtRefuse("%s exists: the retraining is already finished" % complete)
    for key in ("finalist", "split_seed", "split_fracs", "passes", "epochs", "patience_epochs",
                "n_posterior_draws"):
        if key not in bf:
            raise WC.WtRefuse("A1's BEST_FIT_COMPLETE.json lacks %s" % key)
    recs, perrows, missing = {}, {}, []
    for k in seeds:
        rec, pr = _member_files(best, k)
        if not rec:
            missing.append("seed %d: no record" % k)
        if not pr:
            missing.append("seed %d: no per-row file" % k)
        recs[k], perrows[k] = rec, pr
    if missing:
        raise WC.WtRefuse("the retraining is not complete: %s" % "; ".join(missing))
    # A1's records, for the split comparison
    a1_rec = {}
    by_seed = dict((int(m.get("seed")), m) for m in bf.get("members", []) if isinstance(m, dict)
                   and isinstance(m.get("seed"), int))
    for k in seeds:
        p = (by_seed.get(k) or {}).get("record")
        if not p or not os.path.isfile(p):
            p, _x = _member_files(rt["a1_best_root"], k)
        if not p:
            raise WC.WtRefuse("A1's record of member seed %d not found" % k)
        a1_rec[k] = p
    members_rec = dict((k, _read_json(recs[k], "the record of seed %d" % k)) for k in seeds)
    different = []
    for k in seeds:
        mine = members_rec[k].get("split_hash")
        theirs = _read_json(a1_rec[k], "A1's record of seed %d" % k).get("split_hash")
        if mine is None or mine != theirs:
            different.append(k)
    ens_path = os.path.join(best, "ensemble_nll.json")
    tool = os.path.join(WC.CHECKOUT, "hpc", "pipeline", "tools", "ensemble_nll.py")
    proc = subprocess.run([sys.executable, tool, "--out", ens_path, "--members"]
                          + [perrows[k] for k in seeds], stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT, universal_newlines=True)
    if proc.returncode != 0 or not os.path.isfile(ens_path):
        raise WC.WtRefuse("ensemble_nll.py failed (exit %d): %s"
                          % (proc.returncode, proc.stdout.strip()[-1500:]))
    with open(ens_path) as fh:
        ens = json.load(fh)
    p_pipe = _config_copies(wt, base, rt["runs_root"], os.path.join(rt["runs_root"], "configs"))
    members = [{"seed": k, "record": recs[k], "L": members_rec[k].get("L"),
                "dir": os.path.join(best, "member_seed%d" % k)} for k in seeds]
    rec = {"schema": BEST_SCHEMA, "dataset": ds, "finalist": bf["finalist"],
           "split_seed": bf["split_seed"], "split_fracs": bf["split_fracs"],
           "member_seeds": list(seeds), "members": members,
           "ensemble": {"M": ens["M"], "n_report": ens["n_report"], "L_bar": ens["L_bar"],
                        "L_members": ens["L_members"], "file": ens_path,
                        "formula": ens["formula"]},
           "passes": bf["passes"], "epochs": bf["epochs"],
           "patience_epochs": bf["patience_epochs"],
           "n_posterior_draws": bf["n_posterior_draws"],
           "finished_utc": _utc_now(), "config_sha256": _sha256(p_pipe),
           "retrained_from": rt["a1_best_root"], "device": rt["device"], "pooling": POOLING,
           "split_same_as_a1": not different}
    WC.write_json_atomic(complete, rec)
    out("split: same as A1" if not different
        else "split: DIFFERENT from A1 (seeds %s)" % ", ".join(str(k) for k in different))
    out("RETRAIN FINISH OK: M=%d L_bar=%.6f" % (ens["M"], ens["L_bar"]))
    return WC.EXIT_OK


def _utc_now():
    import time
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


# ---------------------------------------------------------------- main

def _seeds_arg(text):
    try:
        s = [int(x) for x in text.split(",") if x.strip() != ""]
    except ValueError:
        raise argparse.ArgumentTypeError("--seeds wants integers separated by commas")
    if not s:
        raise argparse.ArgumentTypeError("--seeds names no seed")
    dup = sorted(set(x for x in s if s.count(x) > 1))
    if dup:
        raise argparse.ArgumentTypeError("--seeds names seed %s more than once"
                                         % ", ".join(str(x) for x in dup))
    return s


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--wt-config", required=True, help="wt_config.json")
    sub = ap.add_subparsers(dest="command")
    sub.required = True
    sub.add_parser("profile", help="write the new bank profile")
    sp = sub.add_parser("submit", help="submit one GPU job per member")
    sp.add_argument("--dry-run", action="store_true", help="print the qsub lines only")
    sp.add_argument("--seeds", type=_seeds_arg, default=None, help="member seeds, comma-separated")
    sub.add_parser("status", help="the members' progress")
    sub.add_parser("finish", help="write the best-fit folder's completion and the config copies")
    try:
        a = ap.parse_args(argv)
    except SystemExit as exc:
        return WC.EXIT_ARGS if exc.code else 0
    try:
        wt = WC.load(a.wt_config)
        if a.command == "profile":
            write_profile(wt, out=lambda s: print(s, flush=True))
            return WC.EXIT_OK
        out = lambda s: print(s, flush=True)  # noqa: E731
        if a.command == "submit":
            return submit(wt, dry_run=a.dry_run, seeds=a.seeds, out=out)
        if a.command == "status":
            return status(wt, out=out)
        return finish(wt, out=out)
    except WC.WtRefuse as exc:
        print("REFUSED: %s" % exc, flush=True)
        return WC.EXIT_REFUSE
    except (OSError, ValueError) as exc:
        print("REFUSED: %s" % exc, flush=True)
        return WC.EXIT_REFUSE


if __name__ == "__main__":
    sys.exit(main())
