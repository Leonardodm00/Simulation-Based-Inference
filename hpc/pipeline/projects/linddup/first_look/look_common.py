#!/usr/bin/env python3
"""LindDUP's first look at A1's ensemble (D-252): the configuration and the
helpers shared by blocks L1-L3 (specs/LINDDUP_FIRST_LOOK.md, block L0).

    cfg = look_common.load("look_config.json")     # dict, every key checked
    look_common.paths(cfg)        # {"samples", "ann", "figures", "jobs"}
    look_common.sample_paths(cfg, k)                # (npz, json) of shard k
    look_common.shard_of_wells(wells, n_shards)     # {well: shard}

Not pipeline code: standalone analysis on the evaluation's modules
(hpc/pipeline/evaluation/), which it puts on sys.path (eval_imports).

Pure ASCII, LF only.
"""

import json
import numbers
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
CHECKOUT = os.path.abspath(os.path.join(HERE, "..", "..", "..", "..", ".."))
EVAL_DIR = os.path.join(CHECKOUT, "hpc", "pipeline", "evaluation")
DEFAULT_CONFIG = os.path.join(HERE, "look_config.json")

EXIT_ARGS, EXIT_REFUSE = 2, 3


class LookRefuse(Exception):
    """A refusal: the caller prints "REFUSE: <message>", writes nothing and
    exits EXIT_REFUSE."""


def eval_imports():
    """Puts the evaluation's folder (and the folders it puts on its own path)
    on sys.path, so that ev_rec_plan, ev_rec_data, ev_models, ev_sample,
    ev_figures and ev_rec_figures import."""
    if EVAL_DIR not in sys.path:
        sys.path.insert(0, EVAL_DIR)
    import _evalpath  # noqa: F401  (the evaluation's own path setup)


# ---------------------------------------------------------------- the config

def _is_int(v):
    return isinstance(v, numbers.Integral) and not isinstance(v, bool)


def _is_num(v):
    return isinstance(v, numbers.Real) and not isinstance(v, bool)


def _job(d, what):
    if not isinstance(d, dict):
        raise LookRefuse("jobs.%s must be an object" % what)
    for k in ("ncpus", "mem", "walltime"):
        if k not in d:
            raise LookRefuse("jobs.%s has no %r" % (what, k))
    if not _is_int(d["ncpus"]) or d["ncpus"] < 1:
        raise LookRefuse("jobs.%s.ncpus must be an integer >= 1" % what)
    for k in ("mem", "walltime"):
        if not isinstance(d[k], str) or not d[k]:
            raise LookRefuse("jobs.%s.%s must be a non-empty string" % (what, k))


def load(path=None):
    """The look's configuration (look_config.json) as a dict, every key of
    specs/LINDDUP_FIRST_LOOK.md sec. 4 checked; keys starting with "_" are
    comments and are kept. `path` None = look_config.json beside this file.
    LookRefuse on a missing key or a wrong type or value."""
    path = os.path.abspath(path or DEFAULT_CONFIG)
    try:
        with open(path) as fh:
            d = json.load(fh)
    except (OSError, ValueError) as exc:
        raise LookRefuse("cannot read the look configuration %s: %s" % (path, exc))
    if not isinstance(d, dict):
        raise LookRefuse("%s: not a JSON object" % path)
    need = ("ensemble", "bank", "out_root", "seed", "n_post", "batch_rows",
            "candidates_per_window", "oracle_rows", "oracle_tol", "sim_ref_max_rows",
            "sim_ref_rows_per_network", "n_shards", "ann", "jobs")
    miss = [k for k in need if k not in d]
    if miss:
        raise LookRefuse("%s: missing key(s) %s" % (path, ", ".join(miss)))
    if not isinstance(d["ensemble"], str) or not d["ensemble"]:
        raise LookRefuse("ensemble must be a non-empty string")
    if d["bank"] is not None and (not isinstance(d["bank"], str) or not d["bank"]):
        raise LookRefuse("bank must be null or a non-empty string")
    if not isinstance(d["out_root"], str) or not os.path.isabs(d["out_root"]):
        raise LookRefuse("out_root must be an absolute path")
    for k in ("seed", "n_post", "batch_rows", "candidates_per_window", "oracle_rows",
              "sim_ref_max_rows", "sim_ref_rows_per_network", "n_shards"):
        if not _is_int(d[k]):
            raise LookRefuse("%s must be an integer, got %r" % (k, d[k]))
    if d["seed"] < 0:
        raise LookRefuse("seed must be >= 0")
    for k in ("n_post", "batch_rows", "candidates_per_window", "oracle_rows",
              "sim_ref_rows_per_network", "n_shards"):
        if d[k] < 1:
            raise LookRefuse("%s must be >= 1, got %d" % (k, d[k]))
    if d["sim_ref_max_rows"] < 0:
        raise LookRefuse("sim_ref_max_rows must be >= 0")
    if d["candidates_per_window"] > d["n_post"]:
        raise LookRefuse("candidates_per_window %d exceeds n_post %d"
                         % (d["candidates_per_window"], d["n_post"]))
    if not _is_num(d["oracle_tol"]) or not d["oracle_tol"] > 0:
        raise LookRefuse("oracle_tol must be a number > 0")
    ann = d["ann"]
    if not isinstance(ann, dict) or "campaign_root" not in ann or "n_iter_files" not in ann:
        raise LookRefuse("ann must be an object with campaign_root and n_iter_files")
    if not isinstance(ann["campaign_root"], str) or not ann["campaign_root"]:
        raise LookRefuse("ann.campaign_root must be a non-empty string")
    if not _is_int(ann["n_iter_files"]) or ann["n_iter_files"] < 1:
        raise LookRefuse("ann.n_iter_files must be an integer >= 1")
    jobs = d["jobs"]
    if not isinstance(jobs, dict) or not isinstance(jobs.get("queue"), str):
        raise LookRefuse("jobs must be an object with a queue")
    for what in ("sample", "finish"):
        _job(jobs.get(what), what)
    d["_path"] = path
    return d


# ---------------------------------------------------------------- the files

def paths(cfg):
    """The look's folders under out_root (not created here)."""
    root = cfg["out_root"]
    return {"samples": os.path.join(root, "samples"), "ann": os.path.join(root, "ann"),
            "figures": os.path.join(root, "figures"), "jobs": os.path.join(root, "jobs")}


def sample_paths(cfg, k):
    """(npz, json) of shard k under <out_root>/samples/."""
    base = os.path.join(paths(cfg)["samples"], "look_sample_s%d" % int(k))
    return base + ".npz", base + ".json"


def shard_of_wells(wells, n_shards):
    """{well: shard}: the distinct wells sorted ascending, shard = rank mod
    n_shards (specs/LINDDUP_FIRST_LOOK.md sec. 4)."""
    n_shards = int(n_shards)
    if n_shards < 1:
        raise ValueError("n_shards must be >= 1")
    u = np.unique(np.asarray(wells, dtype=np.int64))
    return dict((int(w), int(r % n_shards)) for r, w in enumerate(u))


def write_json_atomic(path, obj):
    """Writes obj as JSON to <path>.tmp, then renames it to path."""
    d = os.path.dirname(os.path.abspath(path))
    os.makedirs(d, exist_ok=True)
    with open(path + ".tmp", "w") as fh:
        json.dump(obj, fh, indent=1, sort_keys=True)
        fh.write("\n")
    os.replace(path + ".tmp", path)


def write_npz_atomic(path, arrays):
    """numpy.savez (uncompressed) to <path>.tmp.npz, then renamed to path."""
    d = os.path.dirname(os.path.abspath(path))
    os.makedirs(d, exist_ok=True)
    tmp = path[:-len(".npz")] + ".tmp.npz" if path.endswith(".npz") else path + ".tmp.npz"
    with open(tmp, "wb") as fh:
        np.savez(fh, **arrays)
    os.replace(tmp, path)


def write_text_atomic(path, text):
    """Writes text to <path>.tmp, then renames it to path."""
    d = os.path.dirname(os.path.abspath(path))
    os.makedirs(d, exist_ok=True)
    with open(path + ".tmp", "w") as fh:
        fh.write(text)
    os.replace(path + ".tmp", path)
