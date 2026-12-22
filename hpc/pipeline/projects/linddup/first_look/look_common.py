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
    # [D-316] the other campaigns of a pooled simulated bank (optional)
    pooled = ann.get("pooled_roots", [])
    if (not isinstance(pooled, list) or not all(isinstance(r, str) and r for r in pooled)
            or len(set(pooled + [ann["campaign_root"]])) != len(pooled) + 1):
        raise LookRefuse("ann.pooled_roots must be a list of distinct non-empty strings, none "
                         "of them ann.campaign_root")
    jobs = d["jobs"]
    if not isinstance(jobs, dict) or not isinstance(jobs.get("queue"), str):
        raise LookRefuse("jobs must be an object with a queue")
    for what in ("sample", "finish"):
        _job(jobs.get(what), what)
    if "hier" in d and d["hier"] is not None:
        _check_hier(d["hier"])
        if d["hier"]["candidates_per_window"] > d["n_post"]:
            raise LookRefuse("hier.candidates_per_window %d exceeds n_post %d"
                             % (d["hier"]["candidates_per_window"], d["n_post"]))
    d["_path"] = path
    return d


# ------------------------------------------------- the hierarchy (sec. 7)

HIER_COLUMNS = ("well", "subregion", "rep_group", "batch", "donor", "cls")


def _check_hier(h):
    """The optional `hier` block (specs/LINDDUP_FIRST_LOOK.md sec. 7.3);
    LookRefuse on a missing key or a wrong type or value."""
    if not isinstance(h, dict):
        raise LookRefuse("hier must be an object or null")
    need = ("levels", "candidates_per_window", "exclude_flagged", "eval_sim_npz",
            "replay_levels", "replay_seeds", "jobs")
    miss = [k for k in need if k not in h]
    if miss:
        raise LookRefuse("hier: missing key(s) %s" % ", ".join(miss))
    lv = h["levels"]
    if not isinstance(lv, list) or not lv:
        raise LookRefuse("hier.levels must be a non-empty list")
    names = []
    for e in lv:
        if not isinstance(e, dict) or not isinstance(e.get("name"), str) or not e["name"] \
                or not all(c.isalnum() or c == "_" for c in e["name"]):
            raise LookRefuse("hier.levels: each entry needs a name of letters, digits and _")
        by = e.get("by")
        if not isinstance(by, list) or not by or any(b not in HIER_COLUMNS for b in by) \
                or len(set(by)) != len(by):
            raise LookRefuse("hier.levels[%s].by must be a non-empty list of distinct bank "
                             "columns among %s" % (e["name"], ", ".join(HIER_COLUMNS)))
        names.append(e["name"])
    if len(set(names)) != len(names) or "window" in names:
        raise LookRefuse("hier.levels: the names must be distinct and none may be 'window'")
    if not _is_int(h["candidates_per_window"]) or h["candidates_per_window"] < 1:
        raise LookRefuse("hier.candidates_per_window must be an integer >= 1")
    if not isinstance(h["exclude_flagged"], bool):
        raise LookRefuse("hier.exclude_flagged must be true or false")
    if not isinstance(h["eval_sim_npz"], str) or not os.path.isabs(h["eval_sim_npz"]):
        raise LookRefuse("hier.eval_sim_npz must be an absolute path")
    rl = h["replay_levels"]
    # [D-317] "window" (level 0, HIER_WINDOW_LEVEL) may be replayed too
    if (not isinstance(rl, list) or len(set(rl)) != len(rl)
            or any(r not in names and r != HIER_WINDOW_LEVEL for r in rl)):
        raise LookRefuse("hier.replay_levels must list distinct level names (or \"%s\")"
                         % HIER_WINDOW_LEVEL)
    if not _is_int(h["replay_seeds"]) or h["replay_seeds"] < 1:
        raise LookRefuse("hier.replay_seeds must be an integer >= 1")
    if not isinstance(h["jobs"], dict):
        raise LookRefuse("hier.jobs must be an object")
    for what in ("terms", "finish"):
        _job(h["jobs"].get(what), "hier.jobs." + what)


HIER_WINDOW_LEVEL = "window"      # level 0 of the hierarchy (look_hier.WINDOW_LEVEL)


def hier_of(cfg):
    """The configuration's `hier` block; LookRefuse when it has none."""
    h = cfg.get("hier")
    if not isinstance(h, dict):
        raise LookRefuse("the look configuration %s has no hier block (sec. 7.3)"
                         % cfg.get("_path", ""))
    return h


def hier_paths(cfg):
    """{"dir": <out_root>/hier, "nodes", "windows", "sets", "json"}: the
    hierarchy's files (not created here)."""
    d = os.path.join(cfg["out_root"], "hier")
    return {"dir": d, "nodes": os.path.join(d, "hier_nodes.csv"),
            "windows": os.path.join(d, "hier_windows.csv"),
            "sets": os.path.join(d, "hier_parameter_sets.csv"),
            "json": os.path.join(d, "hier.json")}


def hier_terms_paths(cfg, g):
    """(npz, json) of top-level node g under <out_root>/hier/."""
    base = os.path.join(hier_paths(cfg)["dir"], "terms_g%04d" % int(g))
    return base + ".npz", base + ".json"


def node_label(by, key):
    """'well=3;subregion=1' for by ('well', 'subregion') and key (3, 1)."""
    return ";".join("%s=%d" % (b, int(k)) for b, k in zip(by, key))


def hier_nodes(ids, levels):
    """The nodes of every level, for windows given by their bank columns.

    ids: dict of (n,) int64 arrays holding at least the columns the levels
    name and "cls"; levels: hier.levels (fine to coarse). Returns a list,
    one dict per level in that order: {"name", "by", "keys" (list of int
    tuples, sorted ascending), "labels" (list of str), "node" ((n,) int64:
    each window's node index into keys), "parent" ((n_keys,) int64: the
    node's index in the next level, -1 at the top level), "cls" ((n_keys,)
    int64)}.

    ValueError (the callers turn it into a refusal) when the levels are not
    nested (a node of one level lies in two nodes of the next) or a node
    holds windows of two classes. n = 0 gives empty levels."""
    n = None
    for c, a in ids.items():
        a = np.asarray(a)
        n = a.shape[0] if n is None else n
        if a.ndim != 1 or a.shape[0] != n:
            raise ValueError("ids[%r] must be (n,), got %s" % (c, a.shape))
    cls = np.asarray(ids["cls"], dtype=np.int64)
    out = []
    for e in levels:
        by = tuple(e["by"])
        cols = np.stack([np.asarray(ids[b], dtype=np.int64) for b in by], axis=1) \
            if n else np.zeros((0, len(by)), dtype=np.int64)
        keys, node = (np.unique(cols, axis=0, return_inverse=True) if n
                      else (np.zeros((0, len(by)), dtype=np.int64), np.zeros(0, dtype=np.int64)))
        node = np.asarray(node, dtype=np.int64).reshape(-1)
        kc = np.full(keys.shape[0], -1, dtype=np.int64)
        for j in range(keys.shape[0]):
            c = np.unique(cls[node == j])
            if c.size != 1:
                raise ValueError("level %s: node %s holds windows of %d classes"
                                 % (e["name"], node_label(by, keys[j]), c.size))
            kc[j] = int(c[0])
        tk = [tuple(int(v) for v in row) for row in keys]
        out.append({"name": e["name"], "by": by, "keys": tk,
                    "labels": [node_label(by, k) for k in tk], "node": node,
                    "parent": np.full(len(tk), -1, dtype=np.int64), "cls": kc})
    for a, b in zip(out[:-1], out[1:]):
        for j in range(len(a["keys"])):
            up = np.unique(b["node"][a["node"] == j])
            if up.size != 1:
                raise ValueError("the levels are not nested: %s %s lies in %d nodes of %s"
                                 % (a["name"], a["labels"][j], up.size, b["name"]))
            a["parent"][j] = int(up[0])
    return out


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
