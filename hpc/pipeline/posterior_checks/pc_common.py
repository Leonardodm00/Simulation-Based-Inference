"""pc_common.py -- the shared, network-free part of the posterior checks
(specs/POSTERIOR_CHECKS.md; D-285). Orchestrator's file: the blocks import
it and do not change it.

What it gives every block
    load(path)                 the checks configuration, validated
    windows(cfg, ecfg_path)    the first look's windows in bank order, with
                               the levels' nodes, the gate's flags and the
                               `used` mask
    node_windows(W, label)     the positions (into W's arrays) of a node's
                               windows and of its USED windows
    axes(cfg, js)              names, bounds, log mask, units of the p axes
    to_bank / to_physical      unit box -> bank coordinate -> physical value
    paths / node_paths / slug  where each block's files go
    read_node(cfg, label)      block N1's node file, checked
    reference_points(...)      S points drawn from a node's product
                               posterior (the same rule for N3 and N4)
    grid(G)                    the G cell midpoints of (0, 1)

Nothing here names a data set: the levels are bank columns named in the
configuration, the axes come from the bank's sidecar through the first
look's json, the physical scale from the configuration's `physical` block.

Pure ASCII, LF only; numpy only (plus the first look's and the evaluation's
modules); Python 3.8 syntax.
"""

import hashlib
import json
import numbers
import os
import re
import sys
import zipfile

import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
PIPELINE_DIR = os.path.dirname(_HERE)
LOOK_DIR = os.path.join(PIPELINE_DIR, "projects", "linddup", "first_look")
if LOOK_DIR not in sys.path:
    sys.path.insert(0, LOOK_DIR)

import look_common as LC  # noqa: E402

EXIT_ARGS, EXIT_REFUSE = LC.EXIT_ARGS, LC.EXIT_REFUSE
PCRefuse = LC.LookRefuse          # one refusal type across the look and the checks
write_json_atomic = LC.write_json_atomic
write_npz_atomic = LC.write_npz_atomic
write_text_atomic = LC.write_text_atomic

WINDOW_LEVEL = "window"
NODE_SCHEMA = "posterior_checks_node/1"
# block N1's npz table: (key, ndim, kind) with kind i(nt), f(loat), b(ool)
NODE_KEYS = (("rows", 1, "i"), ("pool_win", 1, "i"), ("pool_draw", 1, "i"),
             ("pool_member", 1, "i"), ("pool_u", 2, "f"), ("joint", 1, "f"),
             ("log_g", 1, "f"), ("logw", 1, "f"), ("joint_member", 1, "f"),
             ("logw_member", 1, "f"), ("ess_member", 1, "f"))

_DEFAULTS = {
    "bank_levels": None,
    "exclude_flagged": True,
    "eval_sim_npz": None,
    "physical": None,
    "ess_min": 50.0,
    "max_pool": 20000,
    "marginals": {"bins": 50, "quantiles": [0.05, 0.5, 0.95], "member_repeat": True},
    "conditional": {"grid": 30, "n_points": 100, "grid_1d": 200, "member_repeat": False,
                    "seed": 0},
    "cross": {"grid_1d": 200, "n_ref": 100, "seed": 0},
    "max_points": 65536,
}


def _is_int(v):
    return isinstance(v, numbers.Integral) and not isinstance(v, bool)


def _is_num(v):
    return isinstance(v, numbers.Real) and not isinstance(v, bool)


def _pos_int(d, k, what, lo=1):
    if not _is_int(d[k]) or d[k] < lo:
        raise PCRefuse("%s.%s must be an integer >= %d" % (what, k, lo))


# ---------------------------------------------------------------- the config

def load(path):
    """The checks configuration (specs/POSTERIOR_CHECKS.md sec. 3) as a dict,
    defaults filled, with `_path` and `_look` (the first look's configuration,
    look_common.load). PCRefuse on a missing or wrong key."""
    path = os.path.abspath(path)
    try:
        with open(path, "r") as fh:
            d = json.load(fh)
    except (OSError, ValueError) as exc:
        raise PCRefuse("cannot read the checks configuration %s: %s" % (path, exc))
    if not isinstance(d, dict):
        raise PCRefuse("%s must hold an object" % path)
    d = dict((k, v) for k, v in d.items() if not k.startswith("_"))
    known = set(_DEFAULTS) | {"look_config", "out_root", "levels", "nodes", "pairs", "jobs"}
    unknown = sorted(set(d) - known)
    if unknown:
        raise PCRefuse("unknown key(s) in %s: %s" % (path, ", ".join(unknown)))
    for k in ("look_config", "out_root", "levels", "nodes", "pairs"):
        if k not in d:
            raise PCRefuse("%s: missing key %s" % (path, k))
    for k, v in _DEFAULTS.items():
        if isinstance(v, dict):
            got = d.get(k) or {}
            if not isinstance(got, dict):
                raise PCRefuse("%s must be an object" % k)
            bad = sorted(set(got) - set(v))
            if bad:
                raise PCRefuse("unknown key(s) in %s: %s" % (k, ", ".join(bad)))
            m = dict(v)
            m.update(got)
            d[k] = m
        else:
            d.setdefault(k, v)
    for k in ("look_config", "out_root"):
        if not isinstance(d[k], str) or not os.path.isabs(d[k]):
            raise PCRefuse("%s must be an absolute path" % k)
    d["_look"] = LC.load(d["look_config"])
    # the levels: the hierarchy's own check (names, bank columns)
    LC._check_hier({"levels": d["levels"], "candidates_per_window": 1, "exclude_flagged": True,
                    "eval_sim_npz": "/", "replay_levels": [], "replay_seeds": 1,
                    "jobs": {"terms": {"ncpus": 1, "mem": "1gb", "walltime": "00:01:00"},
                             "finish": {"ncpus": 1, "mem": "1gb", "walltime": "00:01:00"}}})
    if not isinstance(d["exclude_flagged"], bool):
        raise PCRefuse("exclude_flagged must be true or false")
    if d["eval_sim_npz"] is not None and (not isinstance(d["eval_sim_npz"], str)
                                          or not os.path.isabs(d["eval_sim_npz"])):
        raise PCRefuse("eval_sim_npz must be an absolute path or null")
    if d["exclude_flagged"] and d["eval_sim_npz"] is None:
        raise PCRefuse("exclude_flagged is true: eval_sim_npz (the gate's rows) is needed")
    names = [e["name"] for e in d["levels"]] + [WINDOW_LEVEL]
    if not isinstance(d["nodes"], list) or not d["nodes"]:
        raise PCRefuse("nodes must be a non-empty list of node labels")
    for lab in d["nodes"]:
        parse_label(lab, names)
    if len(set(d["nodes"])) != len(d["nodes"]):
        raise PCRefuse("nodes lists a label twice")
    if not isinstance(d["pairs"], list):
        raise PCRefuse("pairs must be a list of [A, B] labels")
    for pr in d["pairs"]:
        if (not isinstance(pr, list) or len(pr) != 2 or pr[0] == pr[1]
                or any(x not in d["nodes"] for x in pr)):
            raise PCRefuse("pairs: each entry is [A, B], two different labels of `nodes`; "
                           "got %r" % (pr,))
    if not _is_num(d["ess_min"]) or not np.isfinite(d["ess_min"]) or d["ess_min"] < 1:
        raise PCRefuse("ess_min must be a finite number >= 1")
    _pos_int(d, "max_pool", "checks", lo=2)
    _pos_int(d, "max_points", "checks", lo=1)
    m = d["marginals"]
    _pos_int(m, "bins", "marginals", lo=2)
    q = m["quantiles"]
    if (not isinstance(q, list) or 0.5 not in q or any(not _is_num(x) or not 0 < x < 1 for x in q)
            or sorted(q) != q or len(set(q)) != len(q)):
        raise PCRefuse("marginals.quantiles must be increasing numbers in (0, 1) holding 0.5")
    c = d["conditional"]
    _pos_int(c, "grid", "conditional", lo=3)
    _pos_int(c, "grid_1d", "conditional", lo=3)
    _pos_int(c, "n_points", "conditional")
    x = d["cross"]
    _pos_int(x, "grid_1d", "cross", lo=3)
    _pos_int(x, "n_ref", "cross")
    for blk, what in ((c, "conditional"), (x, "cross")):
        if not _is_int(blk["seed"]) or blk["seed"] < 0:
            raise PCRefuse("%s.seed must be an integer >= 0" % what)
    for blk, what in ((m, "marginals"), (c, "conditional")):
        if not isinstance(blk["member_repeat"], bool):
            raise PCRefuse("%s.member_repeat must be true or false" % what)
    ph = d["physical"]
    if ph is not None:
        if (not isinstance(ph, dict) or set(ph) - {"log_axes", "units"}
                or not isinstance(ph.get("log_axes", []), list)
                or not isinstance(ph.get("units", {}), dict)):
            raise PCRefuse("physical must be null or {log_axes: [axis names], units: "
                           "{axis name: unit}}")
        d["physical"] = {"log_axes": [str(a) for a in ph.get("log_axes", [])],
                         "units": dict((str(k), str(v)) for k, v in ph.get("units", {}).items())}
    if "jobs" in d:
        if not isinstance(d["jobs"], dict):
            raise PCRefuse("jobs must be an object")
        for what in d["jobs"]:
            LC._job(d["jobs"][what], what)
    d["_path"] = path
    return d


# ---------------------------------------------------------------- labels

_LABEL = re.compile(r"^([A-Za-z0-9_]+):((?:[a-z_]+=-?\d+)(?:;[a-z_]+=-?\d+)*)$")


def parse_label(label, level_names):
    """('well', (('well', 3),)) for 'well:well=3'; the window level is
    'window:row=<bank row>'. PCRefuse on a malformed label or an unknown
    level."""
    m = _LABEL.match(label) if isinstance(label, str) else None
    if not m:
        raise PCRefuse("node label %r is not <level>:<col>=<int>[;<col>=<int>...]" % (label,))
    level = m.group(1)
    if level not in level_names:
        raise PCRefuse("node label %r: level %r is not one of %s"
                       % (label, level, ", ".join(level_names)))
    key = tuple((kv.split("=")[0], int(kv.split("=")[1])) for kv in m.group(2).split(";"))
    if level == WINDOW_LEVEL and [k for k, _v in key] != ["row"]:
        raise PCRefuse("node label %r: a window is window:row=<bank row>" % (label,))
    return level, key


def slug(label):
    """A file-name form of a label: 'well:well=3' -> 'well__well-3'."""
    return label.replace(":", "__").replace(";", "_").replace("=", "-")


# ---------------------------------------------------------------- paths

def paths(cfg):
    """The tool's folders and files under out_root (not created here)."""
    o = cfg["out_root"]
    return {"root": o, "nodes": os.path.join(o, "nodes"),
            "marginals": os.path.join(o, "marginals"),
            "conditional": os.path.join(o, "conditional"),
            "cross": os.path.join(o, "cross"), "figures": os.path.join(o, "figures"),
            "jobs": os.path.join(o, "jobs")}


def node_paths(cfg, label):
    """(npz, json) of block N1's file of one node."""
    base = os.path.join(paths(cfg)["nodes"], "node_" + slug(label))
    return base + ".npz", base + ".json"


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for blk in iter(lambda: fh.read(1 << 20), b""):
            h.update(blk)
    return h.hexdigest()


# ---------------------------------------------------------------- the windows

def _flags(cfg, ecfg_path, z):
    """(flag (n,) bool, gate_p (n,) float64): the gate (C1) on the first
    look's embeddings; all False / NaN when eval_sim_npz is null."""
    n = z.shape[1]
    if cfg["eval_sim_npz"] is None:
        return np.zeros(n, dtype=bool), np.full(n, np.nan)
    import look_hier
    factors, alpha = look_hier._eval_gate_params(ecfg_path)
    gate_sets, gate_windows = look_hier._gate_functions()
    try:
        with np.load(cfg["eval_sim_npz"], allow_pickle=False) as d:
            sets = gate_sets(d["gate_role"], d["z_idx"], d["z"])
        gw = gate_windows(sets, z, factors, alpha)
    except (OSError, KeyError, ValueError, zipfile.BadZipFile) as exc:
        raise PCRefuse("the gate from eval_sim_npz %s: %s" % (cfg["eval_sim_npz"], exc))
    return np.asarray(gw["flag"], dtype=bool), np.asarray(gw["p"], dtype=np.float64)


def windows(cfg, ecfg_path):
    """The first look's windows, in bank order, as a dict:

    rows (n,) int64 bank rows; cls, donor, well, batch, subregion,
    window_idx, rep_group (n,) int64; contaminated, flag, used (n,) bool;
    gate_p (n,) float64; draws (n, n_post, p) float32 (unit box);
    draw_member (n_post,) int64 (the member each draw came from, the same
    for every window); z (M, n, d_z); levels (look_common.hier_nodes on the
    configuration's levels: a list of dicts, fine to coarse); js (the first
    shard's json: M, n_post, p, ensemble, bank, axes); shards (provenance).

    used = not contaminated and (not exclude_flagged or not flag).
    PCRefuse when a shard is missing or inconsistent, the levels do not nest
    or a node holds two classes."""
    import look_hier
    lc = cfg["_look"]
    win, js, shards = look_hier._look_windows(lc)
    dm = None
    for prov in shards:
        with np.load(prov["npz"], allow_pickle=False) as f:
            if "draw_member" not in f.files:
                raise PCRefuse("%s has no draw_member" % prov["npz"])
            a = np.asarray(f["draw_member"], dtype=np.int64)
        if dm is None:
            dm = a
        elif a.shape != dm.shape or np.any(a != dm):
            raise PCRefuse("the shards' draw_member differ")
    n_post, M = int(js["n_post"]), int(js["M"])
    if dm.shape != (n_post,) or dm.min() < 0 or dm.max() >= M:
        raise PCRefuse("draw_member is not (n_post,) with values in 0..M-1")
    win["draw_member"] = dm
    win["flag"], win["gate_p"] = _flags(cfg, ecfg_path, win["z"])
    win["used"] = look_hier.used_mask(win["contaminated"], win["flag"], cfg["exclude_flagged"])
    try:
        win["levels"] = LC.hier_nodes(dict((k, win[k]) for k in look_hier.BANK_COLS),
                                      cfg["levels"])
    except ValueError as exc:
        raise PCRefuse("the levels on the bank's columns: %s" % exc)
    win["js"], win["shards"] = js, shards
    return win


def node_windows(W, label):
    """(all, used): the positions into W's arrays (ascending) of the windows
    of node `label`, and of those that are used (I_n). PCRefuse when the
    label names no node of this bank."""
    names = [lv["name"] for lv in W["levels"]] + [WINDOW_LEVEL]
    level, key = parse_label(label, names)
    if level == WINDOW_LEVEL:
        pos = np.flatnonzero(W["rows"] == key[0][1])
        if pos.size != 1:
            raise PCRefuse("node %s: the first look has no window of bank row %d"
                           % (label, key[0][1]))
    else:
        lv = [x for x in W["levels"] if x["name"] == level][0]
        if tuple(k for k, _v in key) != tuple(lv["by"]):
            raise PCRefuse("node %s: level %s is by %s" % (label, level, ";".join(lv["by"])))
        want = tuple(v for _k, v in key)
        if want not in lv["keys"]:
            raise PCRefuse("node %s: no such node (level %s has %d node(s), e.g. %s)"
                           % (label, level, len(lv["keys"]),
                              ", ".join("%s:%s" % (level, s) for s in lv["labels"][:3])))
        pos = np.flatnonzero(lv["node"] == lv["keys"].index(want))
    pos = pos.astype(np.int64)
    return pos, pos[W["used"][pos]]


# ---------------------------------------------------------------- the axes

def axes(cfg, js):
    """dict: names (p strings), bounds ((p, 2) float64 in the bank's
    coordinate, or None), log_mask ((p,) bool or None), units (p strings or
    None). log_mask and units are None when the configuration's `physical`
    is null or the bounds are None (then no physical columns are written).
    PCRefuse when `physical` names an axis the bank does not have."""
    names = [str(s) for s in js["axes"]["names"]]
    b = js["axes"].get("bounds")
    bounds = None if b is None else np.asarray(b, dtype=np.float64)
    if bounds is not None and bounds.shape != (len(names), 2):
        raise PCRefuse("the first look's bounds are %s for %d axes" % (bounds.shape, len(names)))
    ph = cfg["physical"]
    if ph is None or bounds is None:
        return {"names": names, "bounds": bounds, "log_mask": None, "units": None}
    bad = sorted((set(ph["log_axes"]) | set(ph["units"])) - set(names))
    if bad:
        raise PCRefuse("physical names axes the bank does not have: %s" % ", ".join(bad))
    return {"names": names, "bounds": bounds,
            "log_mask": np.array([n in ph["log_axes"] for n in names], dtype=bool),
            "units": [ph["units"].get(n, "") for n in names]}


def to_bank(u, bounds):
    """t = lo + u (hi - lo), axis by axis (the first look's (E5)). u (..., p)
    or, with `bounds` one row (2,), any shape."""
    u = np.asarray(u, dtype=np.float64)
    b = np.asarray(bounds, dtype=np.float64)
    if b.ndim == 1:
        return b[0] + u * (b[1] - b[0])
    return b[:, 0] + u * (b[:, 1] - b[:, 0])


def to_physical(t, log_mask):
    """v = exp(t) where log_mask, t elsewhere (the first look's (E6)); with a
    scalar bool log_mask, t of any shape."""
    t = np.asarray(t, dtype=np.float64)
    m = np.asarray(log_mask, dtype=bool)
    if m.ndim == 0:
        return np.exp(t) if bool(m) else t.copy()
    v = t.copy()
    v[..., m] = np.exp(t[..., m])
    return v


# ---------------------------------------------------------------- shared rules

def grid(G):
    """(G,) float64: the midpoints (g + 1/2) / G of the G equal cells of
    (0, 1). The midpoints keep clear of the box's edges, where the flows'
    support ends."""
    return (np.arange(int(G), dtype=np.float64) + 0.5) / int(G)


def normalised(logw):
    """(N,) float64 weights summing to 1 from log weights; a non-finite log
    weight gives weight 0. ValueError when none is finite."""
    lw = np.asarray(logw, dtype=np.float64)
    ok = np.isfinite(lw)
    if not np.any(ok):
        raise ValueError("no finite log weight")
    w = np.zeros(lw.shape, dtype=np.float64)
    w[ok] = np.exp(lw[ok] - lw[ok].max())
    return w / w.sum()


def ess(w):
    """Kish's effective sample size 1 / sum(w^2) of normalised weights."""
    w = np.asarray(w, dtype=np.float64)
    return float(1.0 / np.sum(w * w))


def reference_points(node, S, seed, member=None):
    """(idx (S,) int64 into the node's pool, u (S, p) float64): S points drawn
    with replacement from the node's product posterior (P4): pool index c with
    probability its normalised weight (`logw`; with `member` m, `logw_member`
    over the draws of member m only), numpy.random.default_rng(seed).choice.
    The one rule blocks N3 and N4 use for their fixed points."""
    if member is None:
        w = normalised(node["logw"])
    else:
        lw = np.where(node["pool_member"] == int(member), node["logw_member"], -np.inf)
        w = normalised(lw)
    idx = np.random.default_rng(int(seed)).choice(w.size, size=int(S), replace=True, p=w)
    idx = np.sort(idx).astype(np.int64)
    return idx, np.asarray(node["pool_u"][idx], dtype=np.float64)


def read_node(cfg, label):
    """(arrays dict, json dict) of block N1's node file, checked against
    NODE_KEYS and the json's schema and label. PCRefuse when missing or
    malformed."""
    npz, js_path = node_paths(cfg, label)
    for p in (npz, js_path):
        if not os.path.isfile(p):
            raise PCRefuse("node %s: %s is missing (run pc_nodes.py first)" % (label, p))
    try:
        with open(js_path) as fh:
            js = json.load(fh)
        with np.load(npz, allow_pickle=False) as f:
            miss = [k for k, _n, _k in NODE_KEYS if k not in f.files]
            if miss:
                raise PCRefuse("%s has no %s" % (npz, ", ".join(miss)))
            a = dict((k, f[k]) for k, _n, _k in NODE_KEYS)
    except (OSError, ValueError, zipfile.BadZipFile) as exc:
        raise PCRefuse("cannot read node %s: %s" % (label, exc))
    if js.get("schema") != NODE_SCHEMA or js.get("label") != label:
        raise PCRefuse("%s: schema %r, label %r" % (js_path, js.get("schema"), js.get("label")))
    N = a["pool_u"].shape[0]
    for k, nd, kind in NODE_KEYS:
        ok = a[k].ndim == nd and (np.issubdtype(a[k].dtype, np.integer) if kind == "i"
                                  else np.issubdtype(a[k].dtype, np.floating))
        if not ok or (k.startswith(("pool_", "joint", "log")) and a[k].shape[0] != N):
            raise PCRefuse("%s: %s has shape %s, dtype %s" % (npz, k, a[k].shape, a[k].dtype))
    return a, js
