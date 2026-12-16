#!/usr/bin/env python3
"""make_runs.py -- Block K of specs/GCREDITS_TIMINGS.md: the window subset,
the argv conversion and the run folders of the new measurements (G2, G3,
sigma_trial, G5, G8). D-294 (2), (3), (5).

    python3 make_runs.py --config gc_davinci.json plan [--only NAME ...]
    python3 make_runs.py --config gc_davinci.json show [--only NAME ...]

`plan` writes $GC_ROOT/subset_<n_target>/ (symlinks; once) and, per run,
$GC_ROOT/runs/<name>/{run.argv, run.json}; it submits nothing. `show`
prints what plan would write and writes nothing. Exit 2 on a refusal (a
`[to verify` value, a subset that differs, a source that is not a runner
command, a source file that is missing); every refusal is printed
(`REFUSE: ...`) and nothing is written. A run folder that holds anything
besides run.argv and run.json (a job's log, marker or output) is never
rewritten: plan reports it as kept.

What runs where (sec. 4 K): every job is hpc/joint/stage3/jobs/device_check.pbs
of the gcredits checkout (`runs.checkout`) with MODE=argv, ENV_NAME, REPO,
ARGV_FILE (<run>/run.argv) and WORKDIR (<run>), log <run>/run.log. REPO is
the gcredits checkout, except for the seed repeats, whose REPO is the
checkout of the runner their source names. The runner's --out-dir is the
run folder itself (H1 reads <run>/*_seed<k>.json). A cpu run from a source
without --device gets none (the runner's default is cpu; the search's
runner declares no --device; amendment 2). ENV_NAME: runs.env_gpu (G2, G3),
runs.env_cpu (the seed repeats), runs.g5.env (G5, required; amendment 2),
runs.env_extract (G8).

Used by `launch_runs.sh check` (read-only): check_report(cfg) (the
sources, source_checks; the checkouts' commits; the runs, planned_runs; the
flags each runner declares, runner_flag_problems; the sigma runs' source
checkout, print_sigma_checkout: information only) and print_gpu_nodes(text)
(`pbsnodes -a`, parse_pbsnodes).

Pure ASCII, LF only; stdlib + numpy only; Python 3.8 syntax.
"""

import argparse
import datetime
import glob
import importlib.util
import json
import os
import re
import shlex
import subprocess
import sys
import zipfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import gc_common as GC      # noqa: E402

RUN_NAMES = ("g2_c12", "g2_c24", "g2_c48", "g2_c12_mem", "g3_c12",
             "sigma_seed1", "sigma_seed2", "sigma_seed3", "sigma_seed4", "sigma_seed5",
             "g5", "g8_hd")

SUBSET_SCHEMA = "gc_subset/1"
RUN_SCHEMA = "gc_run/1"
TO_VERIFY = "[to verify"
RUNNER_NAME = "run_joint_arms.py"
RUNNER_REL = os.path.join("hpc", "joint", "stage3", "run_joint_arms.py")
DEVICE_CHECK_REL = os.path.join("hpc", "joint", "stage3", "jobs", "device_check.pbs")
TIMED_RUN_REL = os.path.join("hpc", "gcredits", "timed_run.py")
GC_MEASURE_REL = os.path.join("hpc", "gcredits", "gc_measure.py")
EXTRACTOR_REL = os.path.join("extractor", "run_channel_subset_extraction.py")

# convert_argv (sec. 4 K): flags dropped. Boolean flags of run_joint_arms.py
# (store_true) and flags that take one value.
DROP_BOOLEAN = ("--resume", "--dry-run", "--probe-full-loss")
DROP_VALUED = ("--stop-after-epoch", "--probe-steps", "--probe-val-rows")
# run_joint_arms.py build_parser: `p.add_argument("--seed", type=int,
# default=0)`; `--split-seed` defaults to --seed; `--buffer-shards` to 0.
RUNNER_DEFAULT_SEED = 0
RUNNER_DEFAULT_BUFFER_SHARDS = 0

# the files of a run folder that plan itself writes; anything else in the
# folder means the run was submitted or ran (a log, the submission marker,
# the GPU log, the runner's or the measure's outputs)
OWN_FILES = ("run.argv", "run.json", "run.argv.tmp", "run.json.tmp")
SUBMIT_MARKER = "run.jobid"

# launch_runs.sh check, the sigma runs' source checkout (amendment 2): the
# moves of its HEAD since this date are listed; the A1 search ended then
SIGMA_REFLOG_SINCE = "2026-11-20"
A1_SEARCH_END = "2026-12-03 03:55"

_SHARED_KEYS = ("gc_root", "runs.checkout")
_CONFIG_KEYS = {
    "G2": _SHARED_KEYS + ("runs.env_gpu", "runs.bank_glob", "runs.n_target", "runs.g2"),
    "G3": _SHARED_KEYS + ("runs.env_gpu", "runs.bank_glob", "runs.n_target", "runs.g3"),
    "SIGMA": _SHARED_KEYS + ("runs.env_cpu", "runs.sigma"),
    "G5": _SHARED_KEYS + ("runs.g5",),
    "G8": _SHARED_KEYS + ("runs.env_extract", "runs.g8"),
}


def _load_module(name, path):
    """A module of this checkout loaded from its file (never another copy
    found on sys.path)."""
    key = "_gc_" + name
    if key in sys.modules:
        return sys.modules[key]
    spec = importlib.util.spec_from_file_location(key, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    sys.modules[key] = mod
    return mod


_REPO = os.path.dirname(os.path.dirname(HERE))
DPA = _load_module("device_probe_argv",
                   os.path.join(_REPO, "hpc", "joint", "stage3", "device_probe_argv.py"))
LB = _load_module("latent_bank", os.path.join(_REPO, "hpc", "joint", "stage1", "latent_bank.py"))
read_argv, flag_value, set_flag, drop_flag = (DPA.read_argv, DPA.flag_value, DPA.set_flag,
                                              DPA.drop_flag)


class Refused(SystemExit):
    """A refusal: exit status 2, with its reasons (printed by main)."""

    def __init__(self, reasons):
        if isinstance(reasons, str):
            reasons = [reasons]
        self.reasons = list(reasons)
        super(Refused, self).__init__(2)

    def __str__(self):
        return "; ".join(self.reasons)


def _now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _atomic_write(path, text):
    tmp = path + ".tmp"
    with open(tmp, "w") as fh:
        fh.write(text)
    os.replace(tmp, path)


# ------------------------------------------------------------- the subset ---

def shard_rows(path):
    """The row count of one shard from the .npy header of its `x` member
    (latent_bank.npz_member_shape: x is not decompressed). ValueError when
    the file is not an .npz with a 2-d `x`."""
    try:
        z = np.load(path, allow_pickle=False)
    except (OSError, ValueError, zipfile.BadZipFile) as exc:
        raise ValueError("%s cannot be opened as an .npz (%s)" % (path, exc))
    try:
        if not hasattr(z, "zip"):
            raise ValueError("%s is not an .npz archive" % path)
        try:
            shape = LB.npz_member_shape(z, "x")
        except KeyError:
            raise ValueError("%s has no `x` member" % path)
    finally:
        if hasattr(z, "close"):
            z.close()
    if len(shape) != 2:
        raise ValueError("%s: x has shape %r, not (rows, W)" % (path, shape))
    return int(shape[0])


def plan_subset(bank_glob, n_target):
    """(shards, n): the bank's shards in name order, whole, until the
    cumulative row count reaches n_target (D-294 (5)); shards = [{"name",
    "source", "rows"}]. Refused when n_target < 1, when no shard matches,
    when a shard lacks its sidecar or cannot be read, when two shards share
    a name, or when the whole bank holds fewer than n_target rows. Reads
    only the headers."""
    try:
        n_target = int(n_target)
    except (TypeError, ValueError):
        raise Refused("n_target %r is not an integer" % (n_target,))
    if n_target < 1:
        raise Refused("n_target must be >= 1, got %d" % n_target)
    paths = sorted(glob.glob(bank_glob), key=lambda p: (os.path.basename(p), p))
    if not paths:
        raise Refused("no shard matches %s" % bank_glob)
    shards, n, seen = [], 0, set()
    for p in paths:
        if n >= n_target:
            break
        name = os.path.basename(p)
        if name in seen:
            raise Refused("two shards are named %s (%s); the subset folder needs unique names"
                          % (name, bank_glob))
        seen.add(name)
        side = os.path.splitext(p)[0] + ".json"
        if not os.path.isfile(side):
            raise Refused("shard %s has no sidecar %s (ShardIndex opens it)" % (p, side))
        try:
            rows = shard_rows(p)
        except ValueError as exc:
            raise Refused(str(exc))
        shards.append({"name": name, "source": os.path.abspath(p), "rows": rows})
        n += rows
    if n < n_target:
        raise Refused("the bank %s holds %d row(s) in %d shard(s), fewer than n_target %d"
                      % (bank_glob, n, len(shards), n_target))
    return shards, n


def _links_of(shards):
    """{link name: target}: one link per shard and one per sidecar."""
    out = {}
    for s in shards:
        out[s["name"]] = s["source"]
        stem = os.path.splitext(s["name"])[0]
        out[stem + ".json"] = os.path.splitext(s["source"])[0] + ".json"
    return out


def _shard_key(shards):
    try:
        return [(str(s["name"]), str(s["source"]), int(s["rows"])) for s in shards]
    except (TypeError, KeyError, ValueError):
        return None


def subset_state(bank_glob, n_target, out_dir):
    """What make_subset would do, without writing: (doc, existing) with doc
    the SUBSET.json dict (the existing one when reused) and existing True
    when out_dir already holds a SUBSET.json with these shards. Refused when
    out_dir holds another subset or an entry that is not one of its links."""
    shards, n = plan_subset(bank_glob, n_target)
    links = _links_of(shards)
    sj = os.path.join(out_dir, "SUBSET.json")
    if os.path.exists(out_dir) and not os.path.isdir(out_dir):
        raise Refused("%s exists and is not a folder" % out_dir)
    existing = None
    if os.path.isfile(sj):
        existing, why = GC.read_json(sj)
        if existing is None:
            raise Refused("%s cannot be read (%s)" % (sj, why))
        if _shard_key(existing.get("shards") or []) != _shard_key(shards):
            raise Refused("%s lists other shards than %s gives now (%d shard(s), n %s there; %d "
                          "shard(s), n %d now): a subset is never changed in place"
                          % (sj, bank_glob, len(existing.get("shards") or []), existing.get("n"),
                             len(shards), n))
    if os.path.isdir(out_dir):
        for entry in sorted(os.listdir(out_dir)):
            if entry in ("SUBSET.json", "SUBSET.json.tmp"):
                continue
            path = os.path.join(out_dir, entry)
            if entry not in links:
                raise Refused("%s holds %s, which is not one of the subset's links"
                              % (out_dir, entry))
            if not os.path.islink(path) or os.readlink(path) != links[entry]:
                raise Refused("%s is not a link to %s" % (path, links[entry]))
    if existing is not None:
        return existing, True
    doc = {"schema": SUBSET_SCHEMA, "source_glob": bank_glob, "n_target": int(n_target), "n": n,
           "shards": shards, "created_utc": _now()}
    return doc, False


def make_subset(bank_glob, n_target, out_dir):
    """The N ~ n_target subset (sec. 4 K): whole shards in name order until
    the cumulative row count reaches n_target; symlinks to each shard and its
    sidecar in out_dir; SUBSET.json written. Returns the SUBSET.json dict.
    Refuses (SystemExit 2) an out_dir whose SUBSET.json lists other shards."""
    doc, existing = subset_state(bank_glob, n_target, out_dir)
    os.makedirs(out_dir, exist_ok=True)
    for name, target in sorted(_links_of(doc["shards"]).items()):
        path = os.path.join(out_dir, name)
        if not os.path.lexists(path):
            os.symlink(target, path)
    if not existing:
        _atomic_write(os.path.join(out_dir, "SUBSET.json"),
                      json.dumps(doc, indent=1, sort_keys=True) + "\n")
    return doc


# ------------------------------------------------------ argv conversion ---

def _runner_index(argv):
    """Index of run_joint_arms.py in a command (0, or 1 after a python
    interpreter); ValueError otherwise (device_probe_argv.convert's rule)."""
    where = [i for i, a in enumerate(argv) if os.path.basename(str(a)) == RUNNER_NAME]
    if len(where) != 1 or where[0] > 1:
        raise ValueError("the source is not a run_joint_arms.py command")
    if where[0] == 1 and not os.path.basename(str(argv[0])).startswith("python"):
        raise ValueError("the source's first argument is not a python interpreter: %r" % argv[0])
    return where[0]


def _single_value(args, flag):
    """The value after `flag`, None when absent; ValueError when the flag
    appears more than once (argparse would take the last: ambiguous here)."""
    if args.count(flag) > 1:
        raise ValueError("%s appears %d times in the source" % (flag, args.count(flag)))
    return flag_value(args, flag)


def convert_argv(source, out_dir, device, threads, sim_shards=None, seed=None,
                 split_seed=None, buffer_shards=None, runner=None, python="python3",
                 wrapper=None, timing_json=None):
    """A run_joint_arms.py command (a list of arguments) turned into a full
    run as sec. 4 K states. source: list of str. Returns a new list.
    ValueError for a source that is not a runner command or an out_dir equal
    to the source's.

    Dropped: --resume, --dry-run, --probe-full-loss, --stop-after-epoch V,
    --probe-steps V, --probe-val-rows V (every occurrence). Set: --out-dir,
    --threads; --device only when device is cuda or the source already
    carries --device (a cpu run from a source without it has none: the
    runner's default is cpu, and the search's runner, SBI sci/pipeline
    b4584cf, declares no --device; amendment 2); --sim-shards,
    --buffer-shards when given; with
    `seed`, --seed and --split-seed (split_seed if given, else the source's
    effective split seed: its --split-seed, else its --seed, else the
    runner's default seed 0), so a new seed never redraws the donor split
    (G9). The interpreter becomes `python`, the runner `runner` when given;
    with `wrapper`: [python, wrapper, --timing-json, timing_json, --,
    runner, args...]. Every other argument is kept, in order."""
    if isinstance(source, str) or not isinstance(source, (list, tuple)):
        raise ValueError("the source must be a list of arguments, got %s" % type(source).__name__)
    argv = [str(a) for a in source]
    i = _runner_index(argv)
    runner_path = argv[i] if runner is None else str(runner)
    args = argv[i + 1:]
    src_out = _single_value(args, "--out-dir")
    if src_out is None:
        raise ValueError("the source has no --out-dir")
    if os.path.abspath(src_out) == os.path.abspath(str(out_dir)):
        raise ValueError("--out-dir is the source's own folder (%s)" % src_out)
    if device not in ("cpu", "cuda"):
        raise ValueError("device must be cpu or cuda, got %r" % (device,))
    if wrapper is not None and not timing_json:
        raise ValueError("a wrapper needs timing_json")
    effective_split = None
    if seed is not None and split_seed is None:
        src_split = _single_value(args, "--split-seed")
        src_seed = _single_value(args, "--seed")
        effective_split = int(src_split if src_split is not None
                              else (src_seed if src_seed is not None else RUNNER_DEFAULT_SEED))
    for flag in DROP_BOOLEAN:
        args = drop_flag(args, flag, takes_value=False)
    for flag in DROP_VALUED:
        args = drop_flag(args, flag, takes_value=True)
    args = set_flag(args, "--out-dir", str(out_dir))
    if device == "cuda" or "--device" in args:
        args = set_flag(args, "--device", device)
    args = set_flag(args, "--threads", int(threads))
    if sim_shards is not None:
        args = set_flag(args, "--sim-shards", str(sim_shards))
    if buffer_shards is not None:
        args = set_flag(args, "--buffer-shards", int(buffer_shards))
    if seed is not None:
        args = set_flag(args, "--seed", int(seed))
        args = set_flag(args, "--split-seed",
                        int(split_seed) if split_seed is not None else effective_split)
    elif split_seed is not None:
        args = set_flag(args, "--split-seed", int(split_seed))
    if wrapper is not None:
        return [str(python), str(wrapper), "--timing-json", str(timing_json), "--",
                runner_path] + args
    return [str(python), runner_path] + args


def runner_part(argv):
    """(runner path, its arguments) of a converted command, with or without
    the timed wrapper; (None, []) when the command runs no runner."""
    try:
        if "--" in argv and os.path.basename(argv[argv.index("--") + 1]) == RUNNER_NAME:
            k = argv.index("--") + 1
            return argv[k], argv[k + 1:]
        k = _runner_index(argv)
        return argv[k], argv[k + 1:]
    except (ValueError, IndexError):
        return None, []


def _effective(args):
    """The run.json fields read from the runner's arguments: seed, split
    seed and buffer shards effective (the runner's defaults when absent),
    passes, epochs, patience and b_sim as given (None when absent); the
    last occurrence of a flag, as argparse reads it."""
    def num(flag, kind):
        at = [i for i, a in enumerate(args) if a == flag and i + 1 < len(args)]
        return kind(args[at[-1] + 1]) if at else None
    seed = num("--seed", int)
    seed = RUNNER_DEFAULT_SEED if seed is None else seed
    split = num("--split-seed", int)
    buf = num("--buffer-shards", int)
    return {"seed": seed, "split_seed": seed if split is None else split,
            "buffer_shards": RUNNER_DEFAULT_BUFFER_SHARDS if buf is None else buf,
            "passes": num("--passes", float), "epochs": num("--epochs", int),
            "patience": num("--patience", int), "b_sim": num("--b-sim", int)}


# --------------------------------------------------------- configuration ---

def _get(cfg, dotted):
    v = cfg
    for k in dotted.split("."):
        if not isinstance(v, dict) or k not in v:
            raise Refused("the configuration has no %s" % dotted)
        v = v[k]
    return v


def _walk(value, prefix):
    if isinstance(value, dict):
        for k in sorted(value):
            if str(k).startswith("_"):
                continue
            for item in _walk(value[k], "%s.%s" % (prefix, k)):
                yield item
    elif isinstance(value, (list, tuple)):
        for i, v in enumerate(value):
            for item in _walk(v, "%s[%d]" % (prefix, i)):
                yield item
    else:
        yield prefix, value


def to_verify_fields(cfg, keys):
    """[(field, value)] of the configuration's values under `keys` (dotted)
    that start with `[to verify`; keys starting with `_` are comments."""
    out = []
    for key in keys:
        try:
            v = _get(cfg, key)
        except Refused:
            continue
        for field, value in _walk(v, key):
            if isinstance(value, str) and value.lstrip().startswith(TO_VERIFY):
                out.append((field, value))
    return out


def item_kind(name):
    if name.startswith("g2_"):
        return "G2", "trial"
    if name.startswith("g3_"):
        return "G3", "member"
    if name.startswith("sigma_seed"):
        return "SIGMA", "seed_repeat"
    if name == "g5":
        return "G5", "redetect"
    if name.startswith("g8_"):
        return "G8", "extract"
    raise ValueError("unknown run %r" % name)


def _glob(pattern, cfg):
    """Sorted matches of a glob; when none, the same pattern re-rooted under
    keep_root (gc_common.resolve's fallback, for globs)."""
    found = sorted(glob.glob(pattern))
    if found or not cfg:
        return found
    home, keep = cfg.get("home"), cfg.get("keep_root")
    if home and keep and os.path.isdir(keep):
        home = home.rstrip("/") + "/"
        if pattern.startswith(home):
            return sorted(glob.glob(os.path.join(keep, pattern[len(home):])))
    return found


def _need_file(path, what):
    if not path or not os.path.isfile(path):
        raise Refused("%s does not exist: %s" % (what, path))
    return path


def _checkout_files(cfg):
    co = _get(cfg, "runs.checkout")
    return {"checkout": co, "runner": os.path.join(co, RUNNER_REL),
            "timed_run": os.path.join(co, TIMED_RUN_REL),
            "gc_measure": os.path.join(co, GC_MEASURE_REL),
            "device_check": os.path.join(co, DEVICE_CHECK_REL)}


def job_name(name):
    return ("gc_" + re.sub(r"[^A-Za-z0-9_]", "_", name))[:15]


def qsub_line(name, run_dir, queue, ncpus, ngpus, mem, walltime, env, repo, device_check):
    """The qsub argv of one run: device_check.pbs with MODE=argv (sec. 4 K)."""
    argv_file = os.path.join(run_dir, "run.argv")
    for v in (env, repo, argv_file, run_dir):
        if "," in str(v):
            raise Refused("%s: a value with a comma cannot pass through qsub -v: %r" % (name, v))
    select = "select=1:ncpus=%d" % int(ncpus)
    if ngpus:
        select += ":ngpus=%d" % int(ngpus)
    select += ":mem=%s" % mem
    return ["qsub", "-N", job_name(name), "-q", str(queue), "-l", select,
            "-l", "walltime=%s" % walltime, "-j", "oe", "-o", os.path.join(run_dir, "run.log"),
            "-v", "MODE=argv,ENV_NAME=%s,REPO=%s,ARGV_FILE=%s,WORKDIR=%s"
            % (env, repo, argv_file, run_dir), device_check]


def _run_doc(name, run_dir, label, device, queue, ncpus, ngpus, mem, walltime, env, repo,
             source, timing, measure, N, subset, runner_args, qsub):
    item, kind = item_kind(name)
    eff = _effective(runner_args) if runner_args else dict.fromkeys(
        ("seed", "split_seed", "buffer_shards", "passes", "epochs", "patience", "b_sim"))
    return {"schema": RUN_SCHEMA, "name": name, "item": item, "kind": kind,
            "config_label": label, "device": device, "queue": queue, "ncpus": int(ncpus),
            "ngpus": (int(ngpus) if ngpus else None), "mem": mem, "walltime": walltime,
            "env": env, "repo": repo, "argv_file": os.path.join(run_dir, "run.argv"),
            "log": os.path.join(run_dir, "run.log"), "timing_json": timing,
            "measure_json": measure,
            "gpu_util_csv": (os.path.join(run_dir, "run.gpu_util.csv") if device == "cuda"
                             else None),
            "source": source, "N": N, "subset": subset,
            "buffer_shards": eff["buffer_shards"], "seed": eff["seed"],
            "split_seed": eff["split_seed"], "passes": eff["passes"], "epochs": eff["epochs"],
            "patience": eff["patience"], "b_sim": eff["b_sim"], "qsub": qsub,
            "created_utc": _now()}


# ------------------------------------------------------------- the runs ---

def _newest_member_argv(pattern, cfg):
    """The member argv file `member_seed<k>.<n>.argv` with the largest n
    (the newest job's) among the glob's matches."""
    best = None
    for p in _glob(pattern, cfg):
        m = re.search(r"member_seed\d+\.(\d+)\.argv$", os.path.basename(p))
        if m and (best is None or int(m.group(1)) > best[0]):
            best = (int(m.group(1)), p)
    if best is None:
        raise Refused("no member argv file matches %s" % pattern)
    return best[1]


def _ledger_argv(pattern, cfg):
    found = _glob(pattern, cfg)
    if len(found) != 1:
        raise Refused("%d ledger record(s) match %s (one expected)%s"
                      % (len(found), pattern, (": " + ", ".join(found)) if found else ""))
    rec, why = GC.read_json(found[0], cfg)
    if rec is None:
        raise Refused("the ledger record cannot be read: %s" % why)
    argv = rec.get("argv")
    if not isinstance(argv, list) or not all(isinstance(a, str) for a in argv):
        raise Refused("the ledger record %s has no `argv` list of strings" % found[0])
    return found[0], argv


def _source_checkout(argv):
    """The checkout of the runner a command names (its path minus
    hpc/joint/stage3/run_joint_arms.py)."""
    runner = os.path.normpath(argv[_runner_index(argv)])
    suffix = os.sep + RUNNER_REL
    if not runner.endswith(suffix):
        raise Refused("the runner %s is not <checkout>/%s: its checkout cannot be named"
                      % (runner, RUNNER_REL))
    return runner, runner[:-len(suffix)]


def _training_run(cfg, name, src_path, src_argv, run_dir, label, device, threads, env, queue,
                  ngpus, mem, walltime, repo, runner, wrapper, subset, seed, buffer_shards,
                  qsub_repo, device_check):
    timing = os.path.join(run_dir, "timing.json") if wrapper else None
    argv = convert_argv(src_argv, out_dir=run_dir, device=device, threads=threads,
                        sim_shards=(subset["glob"] if subset else None), seed=seed,
                        buffer_shards=buffer_shards, runner=runner, python="python3",
                        wrapper=wrapper, timing_json=timing)
    _runner, runner_args = runner_part(argv)
    qsub = qsub_line(name, run_dir, queue, threads, ngpus, mem, walltime, env, qsub_repo,
                     device_check)
    doc = _run_doc(name, run_dir, label, device, queue, threads, ngpus, mem, walltime, env, repo,
                   src_path, timing, None, (subset["n"] if subset else None),
                   (subset["dir"] if subset else None), runner_args, qsub)
    return doc, argv


def _g2(cfg, name, run_dir, subset):
    g = _get(cfg, "runs.g2")
    co = _checkout_files(cfg)
    m = re.match(r"^g2_c(\d+)(_mem)?$", name)
    cores, in_memory = int(m.group(1)), bool(m.group(2))
    allowed = [int(c) for c in (g.get("inmem_ncpus") if in_memory else g.get("ncpus")) or []]
    if cores not in allowed:
        raise Refused("%s: runs.g2.%s %r holds no %d" % (name, "inmem_ncpus" if in_memory
                                                         else "ncpus", allowed, cores))
    src = _need_file(GC.resolve(_get(cfg, "runs.g2.source_argv"), cfg),
                     "%s: the source argv" % name)
    for k in ("runner", "timed_run", "device_check"):
        _need_file(co[k], "%s: the gcredits checkout's %s" % (name, k))
    return _training_run(cfg, name, src, read_argv(src), run_dir, g.get("config_label"), "cuda",
                         cores, _get(cfg, "runs.env_gpu"), g["queue"], g.get("ngpus"), g["mem"],
                         g["walltime"], co["checkout"], co["runner"], co["timed_run"], subset,
                         None, (0 if in_memory else None), co["checkout"], co["device_check"])


def _g3(cfg, name, run_dir, subset):
    g = _get(cfg, "runs.g3")
    co = _checkout_files(cfg)
    src = _newest_member_argv(_get(cfg, "runs.g3.source_argv_glob"), cfg)
    for k in ("runner", "timed_run", "device_check"):
        _need_file(co[k], "%s: the gcredits checkout's %s" % (name, k))
    return _training_run(cfg, name, src, read_argv(src), run_dir, g.get("config_label"), "cuda",
                         int(g["ncpus"]), _get(cfg, "runs.env_gpu"), g["queue"], g.get("ngpus"),
                         g["mem"], g["walltime"], co["checkout"], co["runner"], co["timed_run"],
                         subset, None, None, co["checkout"], co["device_check"])


def _sigma(cfg, name, run_dir):
    g = _get(cfg, "runs.sigma")
    co = _checkout_files(cfg)
    k = int(name[len("sigma_seed"):])
    seeds = [int(s) for s in g.get("seeds") or []]
    if k not in seeds:
        raise Refused("%s: runs.sigma.seeds %r holds no %d" % (name, seeds, k))
    src, argv = _ledger_argv(_get(cfg, "runs.sigma.source_record_glob"), cfg)
    try:
        runner, checkout = _source_checkout(argv)
    except ValueError as exc:
        raise Refused("%s: %s (%s)" % (name, exc, src))
    _need_file(runner, "%s: the source's runner" % name)
    _need_file(co["device_check"], "%s: the gcredits checkout's device_check" % name)
    return _training_run(cfg, name, src, argv, run_dir, g.get("config_label"), "cpu",
                         int(g["ncpus"]), _get(cfg, "runs.env_cpu"), g["queue"], g.get("ngpus"),
                         g["mem"], g["walltime"], checkout, None, None, None, k, None, checkout,
                         co["device_check"])


def _first_task(pattern, cfg):
    for d in _glob(pattern, cfg):
        if os.path.isdir(d) and any(os.path.isdir(t) for t in glob.glob(os.path.join(d, "topo_*"))):
            return d
    raise Refused("no folder matching %s holds a topo_* folder" % pattern)


def _g5(cfg, name, run_dir):
    g = _get(cfg, "runs.g5")
    # the environment ANN's re-detections run in (amendment 2, D-295): required
    env = g.get("env")
    if not isinstance(env, str) or not env.strip():
        raise Refused("g5: the configuration has no runs.g5.env (the environment ANN's "
                      "re-detections run in, e.g. sbi_export; amendment 8)")
    co = _checkout_files(cfg)
    tools = g["tools"]
    script = _need_file(os.path.join(tools, "process_campaign.py"), "g5: process_campaign.py")
    # absent, process_campaign.py would generate a library there (outside $GC_ROOT)
    library = _need_file(os.path.join(tools, "eap_library.npz"), "g5: the EAP library")
    _need_file(co["gc_measure"], "g5: the gcredits checkout's gc_measure.py")
    _need_file(co["device_check"], "g5: the gcredits checkout's device_check")
    task = _first_task(g["campaign_glob"], cfg)
    steps, measures = [], []
    for k in g["n_side"]:
        k = int(k)
        js = os.path.join(run_dir, "measure_nside%d.json" % k)
        cmd = ["python3", script, "--campaign", task, "--out",
               os.path.join(run_dir, "out_nside%d" % k), "--library", library,
               "--workers", "1", "--limit_topos", str(int(g["limit_topos"])),
               "--limit_iters", str(int(g["limit_iters"])), "--n_side", str(k),
               "--pitch", repr(float(g["pitch_um"])), "--edge", repr(float(g["edge_um"])),
               "--fs", repr(float(g["fs"]))]
        measured = ["python3", co["gc_measure"], "--json", js, "--label", "nside%d" % k, "--"] + cmd
        steps.append(shlex.join(measured) + " || rc=$?")
        measures.append(js)
    # one job, the n_side values one after another; the job's status is the
    # last failing command's (each is measured whatever the others did)
    argv = ["bash", "-c", "rc=0; " + "; ".join(steps) + "; exit $rc"]
    label = ("re-detection of %d iteration(s) of 1 topology of %s, n_side %s, 1 worker"
             % (int(g["limit_iters"]), os.path.basename(task.rstrip("/")),
                ", ".join(str(int(k)) for k in g["n_side"])))
    qsub = qsub_line(name, run_dir, g["queue"], g["ncpus"], g.get("ngpus"), g["mem"],
                     g["walltime"], env, co["checkout"], co["device_check"])
    doc = _run_doc(name, run_dir, label, "cpu", g["queue"], g["ncpus"], g.get("ngpus"), g["mem"],
                   g["walltime"], env, tools, task, None, measures, None, None, None, qsub)
    return doc, argv


def read_extra_flags(path, cfg=None):
    """The flags of Sbi-extractor's extraction_flags.sh (its one
    `EXTRA_FLAGS="..."` line), word-split as run_extractor_array_mea.pbs's
    unquoted $EXTRA_FLAGS is."""
    text, why = GC.read_text(path, cfg)
    if text is None:
        raise Refused("g8: the flags file: %s" % why)
    found = []
    for line in text.splitlines():
        m = re.match(r"^\s*(?:export\s+)?EXTRA_FLAGS=(.*)$", line)
        if m:
            found.append(m.group(1))
    if len(found) != 1:
        raise Refused("g8: %s holds %d EXTRA_FLAGS line(s), one expected" % (path, len(found)))
    try:
        return " ".join(shlex.split(found[0])).split()
    except ValueError as exc:
        raise Refused("g8: the EXTRA_FLAGS line of %s does not parse (%s)" % (path, exc))


def _g8_well(cfg, g):
    """(folder, culture, source): the configured ptrain folder, else the first
    well of the cohort manifest, whose folder its fragment records
    (`<extract_root>/<out_dir>/traces_meta.json`, `source_folder`;
    Sbi-extractor run_channel_subset_extraction.extraction_metadata)."""
    if g.get("ptrain_folder"):
        folder = g["ptrain_folder"]
        if not os.path.isdir(folder):
            raise Refused("g8: runs.g8.ptrain_folder %s is not a folder" % folder)
        return folder, os.path.basename(os.path.normpath(folder)), folder
    man, why = GC.read_json(_get(cfg, "runs.g8.cohort_manifest"), cfg)
    if man is None:
        raise Refused("g8: the cohort manifest: %s; or set runs.g8.ptrain_folder" % why)
    wells = man.get("wells") or []
    if not wells or not man.get("extract_root") or not wells[0].get("out_dir"):
        raise Refused("g8: the cohort manifest has no first well with an out_dir under an "
                      "extract_root; set runs.g8.ptrain_folder")
    frag = os.path.join(man["extract_root"], wells[0]["out_dir"], "traces_meta.json")
    meta, why = GC.read_json(frag, cfg)
    if meta is None or not meta.get("source_folder"):
        raise Refused("g8: the first well's fragment gives no source_folder (%s); set "
                      "runs.g8.ptrain_folder" % (why or frag))
    folder = meta["source_folder"]
    if not os.path.isdir(folder):
        raise Refused("g8: the first well's folder %s (from %s) is not a folder" % (folder, frag))
    return folder, wells[0].get("culture") or os.path.basename(folder), frag


def _g8(cfg, name, run_dir):
    g = _get(cfg, "runs.g8")
    co = _checkout_files(cfg)
    script = _need_file(os.path.join(g["sbix"], EXTRACTOR_REL), "g8: the extractor")
    _need_file(co["gc_measure"], "g8: the gcredits checkout's gc_measure.py")
    _need_file(co["device_check"], "g8: the gcredits checkout's device_check")
    flags = read_extra_flags(g["flags_file"], cfg)
    folder, culture, source = _g8_well(cfg, g)
    js = os.path.join(run_dir, "measure_extract.json")
    # the per-well command of Sbi-extractor's run_extractor_array_mea.pbs
    cmd = ["python3", script, folder, "--out-dir", os.path.join(run_dir, "out"),
           "--mode", "per_region_single"] + flags
    argv = ["python3", co["gc_measure"], "--json", js, "--label", "extract", "--"] + cmd
    env = _get(cfg, "runs.env_extract")
    label = "extraction of one well (%s), per_region_single, flags of %s" % (
        culture, os.path.basename(g["flags_file"]))
    qsub = qsub_line(name, run_dir, g["queue"], g["ncpus"], g.get("ngpus"), g["mem"],
                     g["walltime"], env, co["checkout"], co["device_check"])
    doc = _run_doc(name, run_dir, label, "cpu", g["queue"], g["ncpus"], g.get("ngpus"), g["mem"],
                   g["walltime"], env, g["sbix"], source, None, js, None, None, None, qsub)
    return doc, argv


def _select(only):
    if not only:
        return list(RUN_NAMES)
    unknown = [n for n in only if n not in RUN_NAMES]
    if unknown:
        raise Refused("unknown run(s) %s; the runs are %s" % (", ".join(unknown),
                                                             ", ".join(RUN_NAMES)))
    return [n for n in RUN_NAMES if n in only]


def _check_names(cfg, names):
    """The configuration's cores and seeds must be those of the fixed names."""
    out = []
    if any(n.startswith("g2_") for n in names):
        g = _get(cfg, "runs.g2")
        for key, fmt in (("ncpus", "g2_c%d"), ("inmem_ncpus", "g2_c%d_mem")):
            for c in g.get(key) or []:
                if fmt % int(c) not in RUN_NAMES:
                    out.append("runs.g2.%s lists %s, which no run name carries (the names are "
                               "fixed: %s)" % (key, c, ", ".join(n for n in RUN_NAMES
                                                                if n.startswith("g2_"))))
    if any(n.startswith("sigma_seed") for n in names):
        for s in _get(cfg, "runs.sigma").get("seeds") or []:
            if "sigma_seed%d" % int(s) not in RUN_NAMES:
                out.append("runs.sigma.seeds lists %s, which no run name carries" % s)
    return out


def planned_runs(cfg, only=None):
    """[(run.json dict, argv)] for the selected runs, computed without
    writing anything. Refused (every reason collected) on a `[to verify`
    value, a missing or unreadable source, a source that is not a runner
    command, or a subset folder that differs."""
    names = _select(only)
    reasons = []
    for name in names:
        item, _kind = item_kind(name)
        for field, value in to_verify_fields(cfg, _CONFIG_KEYS[item]):
            reasons.append("%s: the configuration's %s is %r" % (name, field, value))
    if reasons:
        raise Refused(reasons)
    reasons.extend(_check_names(cfg, names))
    gc_root = _get(cfg, "gc_root")
    subset = None
    if any(item_kind(n)[0] in ("G2", "G3") for n in names):
        try:
            bank_glob = _get(cfg, "runs.bank_glob")
            n_target = int(_get(cfg, "runs.n_target"))
            sub_dir = os.path.join(gc_root, "subset_%d" % n_target)
            doc, _existing = subset_state(bank_glob, n_target, sub_dir)
            subset = {"dir": sub_dir, "n": int(doc["n"]),
                      "glob": os.path.join(sub_dir, os.path.basename(bank_glob)),
                      "bank_glob": bank_glob, "n_target": n_target}
        except Refused as exc:
            reasons.extend("subset: %s" % r for r in exc.reasons)
    out = []
    for name in names:
        item, _kind = item_kind(name)
        run_dir = os.path.join(gc_root, "runs", name)
        try:
            if item in ("G2", "G3"):
                if subset is None:
                    continue
                doc, argv = (_g2 if item == "G2" else _g3)(cfg, name, run_dir, subset)
            elif item == "SIGMA":
                doc, argv = _sigma(cfg, name, run_dir)
            elif item == "G5":
                doc, argv = _g5(cfg, name, run_dir)
            else:
                doc, argv = _g8(cfg, name, run_dir)
        except Refused as exc:
            reasons.extend("%s: %s" % (name, r) if not r.startswith(name) else r
                           for r in exc.reasons)
            continue
        except KeyError as exc:
            reasons.append("%s: the configuration lacks the key %s" % (name, exc))
            continue
        except (ValueError, OSError, TypeError) as exc:
            reasons.append("%s: %s" % (name, exc))
            continue
        bad = [a for a in argv + doc["qsub"] if "\n" in a or "\r" in a]
        if bad:
            reasons.append("%s: an argument holds a line break: %r" % (name, bad[0]))
            continue
        out.append((doc, argv))
    if reasons:
        raise Refused(reasons)
    return out


def run_touched(run_dir):
    """The entries of a run folder that plan did not write (a log, the
    submission marker, outputs); [] for a run never submitted."""
    if not os.path.isdir(run_dir):
        return []
    return sorted(e for e in os.listdir(run_dir) if e not in OWN_FILES)


def _same(a, b):
    a = dict(a or {})
    b = dict(b or {})
    a.pop("created_utc", None)
    b.pop("created_utc", None)
    return a == b


def write_run(doc, argv):
    """Write one run folder; returns "written", "unchanged" or "kept (...)".
    A folder that holds anything besides run.argv and run.json is kept as it
    is (a run is never overwritten)."""
    run_dir = os.path.dirname(doc["argv_file"])
    touched = run_touched(run_dir)
    if touched:
        return "kept (the folder holds %s)" % ", ".join(touched[:4])
    os.makedirs(run_dir, exist_ok=True)
    text = "\n".join(argv) + "\n"
    json_path = os.path.join(run_dir, "run.json")
    old, _why = GC.read_json(json_path) if os.path.isfile(json_path) else (None, None)
    old_text, _why = (GC.read_text(doc["argv_file"]) if os.path.isfile(doc["argv_file"])
                      else (None, None))
    if old is not None and _same(old, doc) and old_text == text:
        doc["created_utc"] = old.get("created_utc", doc["created_utc"])
        return "unchanged"
    _atomic_write(doc["argv_file"], text)
    _atomic_write(json_path, json.dumps(doc, indent=1, sort_keys=True) + "\n")
    return "written" if old is None else "rewritten (not submitted yet)"


def plan_runs(cfg, only=None, write=True):
    """The run folders (sec. 4 K): a list of run.json dicts, written to
    $GC_ROOT/runs/<name>/ when write is True. only: run names or None (all
    of RUN_NAMES)."""
    return [doc for doc, _argv, _state in _plan(cfg, only, write)]


def _plan(cfg, only, write):
    planned = planned_runs(cfg, only)
    if not write:
        return [(doc, argv, "not written") for doc, argv in planned]
    if any(doc["subset"] for doc, _argv in planned):
        n_target = int(_get(cfg, "runs.n_target"))
        make_subset(_get(cfg, "runs.bank_glob"), n_target,
                    os.path.join(_get(cfg, "gc_root"), "subset_%d" % n_target))
    out = []
    for doc, argv in planned:
        state = write_run(doc, argv)
        if state.startswith("kept"):
            old, _why = GC.read_json(os.path.join(os.path.dirname(doc["argv_file"]), "run.json"))
            doc = old if old is not None else doc
        out.append((doc, argv, state))
    return out


# ----------------------------------------------------- launch_runs check ---

def source_checks(cfg):
    """[(what, path, ok)] for every source file of the configuration (sec. 4
    K, launch_runs.sh check)."""
    out = []

    def add(what, path, ok=None):
        out.append((what, path, bool(os.path.exists(path)) if ok is None else bool(ok)))

    R = cfg.get("runs") or {}
    co = R.get("checkout") or ""
    for rel, what in ((RUNNER_REL, "gcredits checkout: runner"),
                      (TIMED_RUN_REL, "gcredits checkout: timed_run.py"),
                      (GC_MEASURE_REL, "gcredits checkout: gc_measure.py"),
                      (DEVICE_CHECK_REL, "gcredits checkout: device_check.pbs")):
        add(what, os.path.join(co, rel))
    bank = R.get("bank_glob") or ""
    add("bank shards", bank, bool(glob.glob(bank)))
    g2 = (R.get("g2") or {}).get("source_argv") or ""
    add("g2 source argv", g2, os.path.isfile(GC.resolve(g2, cfg) or ""))
    g3 = (R.get("g3") or {}).get("source_argv_glob") or ""
    add("g3 member argv files", g3, bool(_glob(g3, cfg)))
    sg = (R.get("sigma") or {}).get("source_record_glob") or ""
    add("sigma ledger record (one)", sg, len(_glob(sg, cfg)) == 1)
    g5 = R.get("g5") or {}
    add("g5 process_campaign.py", os.path.join(g5.get("tools") or "", "process_campaign.py"))
    add("g5 EAP library", os.path.join(g5.get("tools") or "", "eap_library.npz"))
    cg = g5.get("campaign_glob") or ""
    add("g5 campaign task with topo_*", cg,
        any(glob.glob(os.path.join(d, "topo_*")) for d in _glob(cg, cfg)))
    g8 = R.get("g8") or {}
    add("g8 extractor", os.path.join(g8.get("sbix") or "", EXTRACTOR_REL))
    add("g8 flags file", g8.get("flags_file") or "")
    if g8.get("ptrain_folder"):
        add("g8 ptrain folder", g8["ptrain_folder"], os.path.isdir(g8["ptrain_folder"]))
    else:
        cm = g8.get("cohort_manifest") or ""
        add("g8 cohort manifest", cm, os.path.isfile(GC.resolve(cm, cfg) or ""))
    return out


def _git(d, args):
    """(stdout, None) or (None, why) of `git -C d <args>`; read-only (no
    optional locks: `git status` then refreshes no index file)."""
    env = dict(os.environ)
    env["GIT_OPTIONAL_LOCKS"] = "0"
    try:
        p = subprocess.run(["git", "-C", d] + list(args), stdout=subprocess.PIPE,
                           stderr=subprocess.PIPE, universal_newlines=True, timeout=60, env=env)
    except (OSError, subprocess.SubprocessError) as exc:
        return None, "git could not run: %s" % exc
    if p.returncode != 0:
        lines = (p.stderr or p.stdout or "").strip().splitlines()
        return None, "git %s exited %d: %s" % (args[0], p.returncode,
                                               lines[0][:300] if lines else "no output")
    return p.stdout, None


def checkout_facts(d, since=SIGMA_REFLOG_SINCE):
    """What `check` prints about a checkout (amendment 2; information only):
    {"path", "head", "head_date", "subject", "n_changed_hpc", "reflog", "why"}
    -- HEAD's short sha, commit date and subject; the number of tracked files
    changed under hpc/ (`git status --porcelain --untracked-files=no --
    hpc`); the `git reflog --date=iso` entries dated on or after `since`
    (newest first, as git lists them). A git that fails leaves its fields
    None and says why."""
    out = {"path": d, "head": None, "head_date": None, "subject": None, "n_changed_hpc": None,
           "reflog": None, "why": []}
    if not d or not os.path.isdir(d):
        out["why"].append("%s is not a folder" % d)
        return out
    text, why = _git(d, ["log", "-1", "--date=iso", "--format=%h%x09%cd%x09%s"])
    if text is None:
        out["why"].append("HEAD: %s" % why)
    else:
        parts = text.rstrip("\n").split("\t", 2) + ["", "", ""]
        out["head"], out["head_date"], out["subject"] = parts[0], parts[1], parts[2]
    text, why = _git(d, ["status", "--porcelain", "--untracked-files=no", "--", "hpc"])
    if text is None:
        out["why"].append("status: %s" % why)
    else:
        out["n_changed_hpc"] = len([ln for ln in text.splitlines() if ln.strip()])
    text, why = _git(d, ["reflog", "--date=iso"])
    if text is None:
        out["why"].append("reflog: %s" % why)
    else:
        kept = []
        for line in text.splitlines():
            m = re.search(r"@\{(\d{4}-\d{2}-\d{2})[^}]*\}", line)
            if m and m.group(1) >= since:
                kept.append(line.rstrip())
        out["reflog"] = kept
    return out


def sigma_checkout(cfg):
    """(checkout, runner, ledger record) of the sigma runs' source (the
    runner its ledger record's argv names); Refused when it cannot be
    named."""
    src, argv = _ledger_argv(_get(cfg, "runs.sigma.source_record_glob"), cfg)
    try:
        runner, checkout = _source_checkout(argv)
    except ValueError as exc:
        raise Refused("%s (%s)" % (exc, src))
    return checkout, runner, src


def print_sigma_checkout(cfg):
    """Print the sigma runs' source checkout facts (information; fails
    nothing, raises nothing for a missing source or a failing git)."""
    print("sigma runs' source checkout (information; it fails nothing):")
    try:
        checkout, runner, src = sigma_checkout(cfg)
    except Refused as exc:
        print("  not known: %s" % exc)
        return None
    f = checkout_facts(checkout)
    print("  checkout   : %s" % checkout)
    print("  runner     : %s (named by %s)" % (runner, src))
    print("  HEAD       : %s" % ("%s %s %s" % (f["head"], f["head_date"], f["subject"])
                                 if f["head"] else "not known"))
    print("  changed    : %s" % ("%d tracked file(s) under hpc/ (git status --porcelain "
                                 "--untracked-files=no -- hpc)" % f["n_changed_hpc"]
                                 if f["n_changed_hpc"] is not None else "not known"))
    if f["reflog"] is None:
        print("  HEAD moves : not known")
    else:
        print("  HEAD moves since %s (git reflog --date=iso, newest first; the A1 search ended "
              "%s): %d" % (SIGMA_REFLOG_SINCE, A1_SEARCH_END, len(f["reflog"])))
        for line in f["reflog"]:
            print("    %s" % line)
    for w in f["why"]:
        print("  git        : %s" % w)
    return f


def runner_undefined_flags(runner, args):
    """The --flags of `args` that the runner's source never declares
    (`add_argument("--x"`); [] when every one is declared. None when the
    runner cannot be read."""
    text, _why = GC.read_text(runner)
    if text is None:
        return None
    declared = set(re.findall(r"add_argument\(\s*(?:['\"]-[A-Za-z]['\"]\s*,\s*)?"
                              r"['\"](--[A-Za-z0-9][A-Za-z0-9_-]*)['\"]", text))
    used = []
    for a in args:
        flag = a.split("=", 1)[0]
        if flag.startswith("--") and len(flag) > 2 and flag not in used:
            used.append(flag)
    return [a for a in used if a not in declared]


def runner_flag_problems(planned):
    """For every planned run that runs run_joint_arms.py: the flags of its
    command that its runner does not declare (it would stop at argparse)."""
    out = []
    for doc, argv in planned:
        runner, args = runner_part(argv)
        if runner is None:
            continue
        bad = runner_undefined_flags(runner, args)
        if bad is None:
            out.append("%s: the runner %s cannot be read" % (doc["name"], runner))
        elif bad:
            out.append("%s: the runner %s declares no %s" % (doc["name"], runner, " ".join(bad)))
    return out


def parse_pbsnodes(text):
    """[{"node", "state", "ncpus", "ngpus", "mem_gib", "assigned_ncpus",
    "assigned_ngpus"}] of the nodes in `pbsnodes -a` output with
    resources_available.ngpus > 0."""
    nodes, cur = [], None
    for line in (text or "").splitlines():
        if not line.strip():
            continue
        if not line[0].isspace():
            cur = {"node": line.strip()}
            nodes.append(cur)
            continue
        if cur is None or " = " not in line:
            continue
        k, v = line.strip().split(" = ", 1)
        cur[k.strip()] = v.strip()

    def num(v):
        return int(v) if v is not None and re.match(r"^\d+$", str(v)) else None
    out = []
    for n in nodes:
        ngpus = num(n.get("resources_available.ngpus"))
        if not ngpus:
            continue
        out.append({"node": n["node"], "state": n.get("state"),
                    "ncpus": num(n.get("resources_available.ncpus")), "ngpus": ngpus,
                    "mem_gib": GC.pbs_mem_to_gib(n.get("resources_available.mem")),
                    "assigned_ncpus": num(n.get("resources_assigned.ncpus")),
                    "assigned_ngpus": num(n.get("resources_assigned.ngpus"))})
    return out


def print_gpu_nodes(text):
    """Print the GPU nodes of `pbsnodes -a` output; return them."""
    rows = parse_pbsnodes(text)
    for n in rows:
        print("  %-18s %-16s ncpus %-4s ngpus %-2s mem %s GiB (assigned: %s cpus, %s gpus)"
              % (n["node"], n["state"], n["ncpus"], n["ngpus"],
                 ("%.0f" % n["mem_gib"]) if n["mem_gib"] is not None else "?",
                 n["assigned_ncpus"], n["assigned_ngpus"]))
    print("  %d GPU node(s)" % len(rows))
    return rows


def check_report(cfg):
    """Print the configuration's sources, the checkouts' commits and the runs
    (computed, nothing written); return the problems found."""
    problems = []
    print("sources:")
    for what, path, ok in source_checks(cfg):
        print("  %-36s %-8s %s" % (what, "ok" if ok else "MISSING", path))
        if not ok:
            problems.append("%s missing (%s)" % (what, path))
    planned = []
    try:
        planned = planned_runs(cfg)
    except Refused as exc:
        for r in exc.reasons:
            print("  REFUSE: %s" % r)
        problems.append("make_runs.py plan would refuse %d reason(s)" % len(exc.reasons))
    print("commits:")
    seen = set()
    R = cfg.get("runs") or {}
    dirs = [("gcredits checkout", R.get("checkout")), ("this kit", os.path.dirname(HERE))]
    dirs += [("%s repo" % doc["name"], doc["repo"]) for doc, _argv in planned]
    for what, d in dirs:
        if not d or d in seen:
            continue
        seen.add(d)
        c = GC.git_commit(d) if os.path.isdir(d) else ""
        print("  %-36s %-10s %s" % (what, c or "no git", d))
    print("runs: %d computed" % len(planned))
    for p in runner_flag_problems(planned):
        print("  FLAGS: %s" % p)
        problems.append(p)
    print_sigma_checkout(cfg)
    return problems


# ------------------------------------------------------------------- CLI ---

def main(argv=None):
    """The CLI above; returns the exit status."""
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--config", default=os.path.join(HERE, "gc_davinci.json"))
    ap.add_argument("action", choices=("plan", "show"))
    ap.add_argument("--only", nargs="+", default=None, metavar="NAME")
    a = ap.parse_args(argv)
    cfg = GC.load_config(a.config)
    try:
        done = _plan(cfg, a.only, write=(a.action == "plan"))
    except Refused as exc:
        for r in exc.reasons:
            print("REFUSE: %s" % r, flush=True)
        print("%s REFUSED: %d reason(s); nothing written" % (a.action.upper(), len(exc.reasons)),
              flush=True)
        return 2
    for doc, argv_, state in done:
        run_dir = os.path.dirname(doc["argv_file"])
        print("%-12s %-9s %s" % (doc["name"], state if a.action == "plan" else doc["item"],
                                 run_dir))
        if a.action == "show":
            print("  kind     : %s; %s; env %s; %s, %d core(s), %s GPU(s), %s, %s"
                  % (doc["kind"], doc["device"], doc["env"], doc["queue"], doc["ncpus"],
                     doc["ngpus"] or 0, doc["mem"], doc["walltime"]))
            print("  label    : %s" % doc["config_label"])
            print("  source   : %s" % doc["source"])
            print("  repo     : %s" % doc["repo"])
            if doc["subset"]:
                print("  subset   : %s (N %d)" % (doc["subset"], doc["N"]))
            print("  command  : %s" % shlex.join(argv_))
        print("  qsub     : %s" % shlex.join(doc["qsub"]))
    if a.action == "plan":
        print("PLAN OK: %d run(s)" % len(done), flush=True)
    else:
        print("SHOW OK: %d run(s); nothing written" % len(done), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
