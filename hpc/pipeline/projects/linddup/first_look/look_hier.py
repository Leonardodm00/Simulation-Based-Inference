#!/usr/bin/env python3
"""Block L5 of specs/LINDDUP_FIRST_LOOK.md (sec. 7, D-266): the nodes'
parameter sets of the hierarchy window -> level 1 -> ... -> level L
(hier.levels), from the terms of block L4 and the windows of block L1. No
torch, no member: sums and argmax on arrays.

    python3 look_hier.py --look-config <look_config.json> --eval-config
        <rec eval config> --control-cls C [--config ...]  (the last ignored)

Reads <out_root>/samples/look_sample_s<k>.npz and .json (L1), every
<out_root>/hier/terms_g<gggg>.npz and .json (L4), hier.eval_sim_npz (the
gate's rows) and the ANN campaign under ann.campaign_root. Writes
<out_root>/hier/hier_windows.csv, hier_nodes.csv, hier_parameter_sets.csv
and, last, hier.json. Pass line: LOOK HIER OK: ...; exit 2 on the
arguments, 3 on a refusal (REFUSE: <why>, nothing written).

Mathematics (sec. 7.1): I_n the used windows of node n (not contaminated,
and not flagged when hier.exclude_flagged); C_n the candidates of the
windows of I_n (H1); J_n(u) = sum over I_n of log q_E(u | x_i) in float64
(H2), nats; u_n = argmax over C_n of the finite J_n (H3; ties: the lower
bank row, then the lower rank); level 0 (H4); loss under the parent (H6),
nats per window; spreads s and d (H7), unit box; (H9) by block L2's
functions. The gate's flag f_i = p_i < alpha ((C1), ev_gate through
window_test/wt_compare).

The CSVs write floats as repr(float(x)) ('nan', 'inf', '-inf' included) as
block L2 does; the json is strict JSON, a non-finite number written as null.

Pure ASCII, LF only.
"""

import argparse
import os
import sys
import time
import zipfile

import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
_WT_DIR = os.path.abspath(os.path.join(_HERE, "..", "window_test"))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import look_common as LC  # noqa: E402
import look_vectors as LV  # noqa: E402

SCHEMA = "linddup_look_hier/1"
TERMS_SCHEMA = "linddup_look_hier_terms/1"
WINDOW_LEVEL = "window"
MEDIAN_METHOD = "inverted_cdf"          # m_i, sec. 7.1
BANK_COLS = ("cls", "donor", "well", "batch", "subregion", "window_idx", "rep_group")
# the L1 npz keys this block reads beyond look_vectors.SHARD_KEYS
EXTRA_SHARD_KEYS = (("z", 3), ("donor", 1), ("rep_group", 1))
# block L4's npz table: (key, ndim, kind) with kind i(nt), f(loat)
TERMS_KEYS = (("rows", 1, "i"), ("cls", 1, "i"), ("donor", 1, "i"), ("well", 1, "i"),
              ("batch", 1, "i"), ("subregion", 1, "i"), ("window_idx", 1, "i"),
              ("rep_group", 1, "i"), ("cand_win", 1, "i"), ("cand_draw", 1, "i"),
              ("cand_rank", 1, "i"), ("cand_u", 2, "f"), ("terms", 2, "f"))
TERMS_JSON_KEYS = ("schema", "ensemble", "bank", "group", "n_groups", "label", "K_h", "n_post")
WINDOW_COLUMNS = ("row", "cls", "well", "subregion", "rep_group", "window_idx", "contaminated",
                  "gate_T", "gate_p", "flag", "used")
NODE_COLUMNS = ("level", "node", "parent", "group", "cls", "control", "n_windows",
                "n_contaminated", "n_flagged", "n_used", "n_candidates", "has_set", "cand_row",
                "cand_draw", "cand_rank", "joint", "joint_per_window", "loss_under_parent")
SET_COLUMNS = ("set_id", "level", "node", "group", "cls", "control", "n_used", "n_seeds",
               "joint", "joint_per_window")


# ---------------------------------------------------------------- (H1)-(H7)

def used_mask(contaminated, flag, exclude):
    """(n,) bool: window i is used (in I_n of its nodes) iff it is not
    contaminated and, when exclude (hier.exclude_flagged), not flagged."""
    c = np.asarray(contaminated, dtype=bool)
    f = np.asarray(flag, dtype=bool)
    if c.ndim != 1 or f.shape != c.shape:
        raise ValueError("used_mask: contaminated %s, flag %s" % (c.shape, f.shape))
    return ~c & ~f if exclude else ~c


def node_sums(terms, used_cols, node_of_window, j):
    """(H2)'s sum for EVERY candidate of the terms file, whether or not it is
    in C_j (the J_c(u) of (H5) and the J_n(u_P) of (H6)): (S (n_c,) float64,
    |I_j|). terms (n_c, n_w); used_cols (n_w,) bool; node_of_window (n_w,)
    int, the node of each column at the level; j the node."""
    t = np.asarray(terms)
    used_cols = np.asarray(used_cols, dtype=bool)
    now = np.asarray(node_of_window)
    if t.ndim != 2 or used_cols.shape != (t.shape[1],) or now.shape != (t.shape[1],):
        raise ValueError("node_sums: terms %s, used_cols %s, node_of_window %s"
                         % (t.shape, used_cols.shape, now.shape))
    cols = used_cols & (now == j)
    s = np.sum(t[:, cols].astype(np.float64), axis=1, dtype=np.float64)
    return s, int(np.count_nonzero(cols))


def node_scores(terms, cand_win, used_cols, node_of_window, j):
    """(H1)-(H2) for node j of one level: (J (n_c,) float64, |I_j|), J the
    sum over the node's used windows in float64, NaN for the candidates
    outside C_j (drawn for a window not in I_j). For the selection only:
    (H5) and (H6) take node_sums' raw sums."""
    s, n_i = node_sums(terms, used_cols, node_of_window, j)
    cw = np.asarray(cand_win, dtype=np.int64)
    if cw.shape != s.shape:
        raise ValueError("node_scores: cand_win %s, terms rows %d" % (cw.shape, s.shape[0]))
    return np.where(_in_c(cw, used_cols, node_of_window, j), s, np.nan), n_i


def select(J, cand_win, cand_rank):
    """(H3): the index of the candidate with the highest finite J, or -1
    when none is finite; ties: the lower cand_win (the windows are in bank
    order, so the lower bank row), then the lower cand_rank."""
    J = np.asarray(J, dtype=np.float64)
    cw = np.asarray(cand_win, dtype=np.int64)
    cr = np.asarray(cand_rank, dtype=np.int64)
    if J.ndim != 1 or cw.shape != J.shape or cr.shape != J.shape:
        raise ValueError("select: J %s, cand_win %s, cand_rank %s" % (J.shape, cw.shape, cr.shape))
    fin = np.isfinite(J)
    if not fin.any():
        return -1
    best = J[fin].max()
    tied = np.flatnonzero(fin & (J == best))
    order = np.lexsort((cr[tied], cw[tied]))       # primary cand_win, then cand_rank
    return int(tied[order[0]])


def spread(medians, used, node_of_window, n_nodes):
    """(H7), first line: (n_nodes, p) float64, per node and axis the standard
    deviation (ddof 1) of the used windows' medians; NaN for fewer than two
    used windows."""
    m = np.asarray(medians, dtype=np.float64)
    u = np.asarray(used, dtype=bool)
    now = np.asarray(node_of_window)
    if m.ndim != 2 or u.shape != (m.shape[0],) or now.shape != (m.shape[0],):
        raise ValueError("spread: medians %s, used %s, node_of_window %s"
                         % (m.shape, u.shape, now.shape))
    out = np.full((int(n_nodes), m.shape[1]), np.nan)
    for j in range(int(n_nodes)):
        sel = u & (now == j)
        if np.count_nonzero(sel) >= 2:
            out[j] = np.std(m[sel], axis=0, ddof=1)
    return out


def child_spread(u_children, parent, n_parents):
    """(H7), second line: (n_parents, p) float64, per parent and axis the
    standard deviation (ddof 1) of u_c over its children that have a set (a
    child without a set is a row with a non-finite value); NaN for fewer
    than two."""
    uc = np.asarray(u_children, dtype=np.float64)
    par = np.asarray(parent)
    if uc.ndim != 2 or par.shape != (uc.shape[0],):
        raise ValueError("child_spread: u_children %s, parent %s" % (uc.shape, par.shape))
    has = np.all(np.isfinite(uc), axis=1)
    out = np.full((int(n_parents), uc.shape[1]), np.nan)
    for j in range(int(n_parents)):
        sel = has & (par == j)
        if np.count_nonzero(sel) >= 2:
            out[j] = np.std(uc[sel], axis=0, ddof=1)
    return out


def medians_of(draws):
    """m_i (sec. 7.1): (n, p) float64, each window's 0.5-quantile of its
    n_post draws per axis, method "inverted_cdf"; NaN on an axis where a
    draw of the window is not finite (contaminated windows only: L2's
    checks refuse a non-finite draw of a clean window)."""
    d = np.asarray(draws, dtype=np.float64)
    n, _n_post, p = d.shape
    if n == 0:
        return np.zeros((0, p))
    m = np.quantile(d, 0.5, axis=1, method=MEDIAN_METHOD)
    m = np.asarray(m, dtype=np.float64).reshape(n, p)
    m[~np.all(np.isfinite(d), axis=1)] = np.nan
    return m


# ---------------------------------------------------------------- the inputs

def _gate_functions():
    """(gate_sets, gate_windows) of window_test/wt_compare (ev_gate behind
    them; no torch)."""
    if _WT_DIR not in sys.path:
        sys.path.insert(0, _WT_DIR)
    import wt_compare
    return wt_compare.gate_sets, wt_compare.gate_windows


def _eval_gate_params(ecfg_path):
    """(factors list, alpha float): the evaluation config's gate, read by
    ev_rec_config as wt_compare reads it."""
    LC.eval_imports()
    import ev_rec_config
    try:
        ecfg = ev_rec_config.load(ecfg_path)
    except (OSError, ValueError) as exc:
        raise LC.LookRefuse("cannot read the evaluation config %s: %s" % (ecfg_path, exc))
    return list(ecfg.gate["factors"]), float(ecfg.gate["alpha"])


def _look_windows(cfg):
    """L1's shards (L2's load_shards and its checks) joined in bank order:
    (dict of arrays over the look's n windows, the shards' first json, the
    shards' provenance)."""
    shards = LV.load_shards(cfg)
    parts = []
    for z, js, _wells, prov in shards:
        d = dict((k, z[k]) for k in ("rows", "cls", "well", "batch", "subregion", "window_idx",
                                     "contaminated", "draws"))
        n = d["rows"].shape[0]
        try:
            with np.load(prov["npz"], allow_pickle=False) as f:
                miss = [k for k, _nd in EXTRA_SHARD_KEYS if k not in f.files]
                if miss:
                    raise LC.LookRefuse("%s has no %s" % (prov["npz"], ", ".join(miss)))
                for k, _nd in EXTRA_SHARD_KEYS:
                    d[k] = f[k]
        except (OSError, ValueError, zipfile.BadZipFile) as exc:
            raise LC.LookRefuse("cannot read %s: %s" % (prov["npz"], exc))
        for k, nd in EXTRA_SHARD_KEYS:
            a = d[k]
            ok = a.ndim == nd and (np.issubdtype(a.dtype, np.floating) if k == "z"
                                   else np.issubdtype(a.dtype, np.integer))
            if not ok or (k != "z" and a.shape != (n,)) or (k == "z" and a.shape[1] != n):
                raise LC.LookRefuse("%s: %s has shape %s, dtype %s" % (prov["npz"], k, a.shape,
                                                                      a.dtype))
        if d["z"].shape[0] != int(js["M"]):
            raise LC.LookRefuse("%s: z holds %d members, M = %r" % (prov["npz"], d["z"].shape[0],
                                                                   js["M"]))
        parts.append(d)
    if len(set(p["z"].shape[2] for p in parts)) > 1:
        raise LC.LookRefuse("the shards' embeddings differ in size: %s"
                            % [p["z"].shape for p in parts])
    win = {}
    for k in ("rows", "contaminated", "draws") + BANK_COLS:
        win[k] = np.concatenate([p[k] for p in parts], axis=0)
    win["z"] = np.concatenate([p["z"] for p in parts], axis=1)
    order = np.argsort(win["rows"], kind="stable")
    for k in list(win):
        win[k] = win[k][:, order] if k == "z" else win[k][order]
    if win["rows"].size > 1 and not np.all(np.diff(win["rows"]) > 0):
        raise LC.LookRefuse("a bank row is in two shards")
    for k in ("rows",) + BANK_COLS:
        win[k] = win[k].astype(np.int64)
    win["contaminated"] = win["contaminated"].astype(bool)
    return win, shards[0][1], [prov for _z, _js, _w, prov in shards]


def _kind_ok(a, kind):
    if kind == "i":
        return np.issubdtype(a.dtype, np.integer)
    return np.issubdtype(a.dtype, np.floating)


def _load_terms(cfg, h, g, n_groups, label, js0, win, pos_rows, a_rows):
    """Top-level node g's terms (block L4), checked against the configuration,
    L1's json and the look's windows. Returns (dict of arrays, provenance)."""
    npz_path, js_path = LC.hier_terms_paths(cfg, g)
    for pth in (npz_path, js_path):
        if not os.path.isfile(pth):
            raise LC.LookRefuse("group %d (%s): the terms file %s is missing" % (g, label, pth))
    js = LV._read_json(js_path, "terms file")
    if not isinstance(js, dict):
        raise LC.LookRefuse("%s is not a JSON object" % js_path)
    miss = [k for k in TERMS_JSON_KEYS if k not in js]
    if miss:
        raise LC.LookRefuse("%s has no %s" % (js_path, ", ".join(miss)))
    if js["schema"] != TERMS_SCHEMA:
        raise LC.LookRefuse("%s: schema %r, not %r" % (js_path, js["schema"], TERMS_SCHEMA))
    k_h = int(h["candidates_per_window"])
    checks = [("K_h", js["K_h"], k_h, "hier.candidates_per_window"),
              ("ensemble", js["ensemble"], cfg["ensemble"], "the look configuration's"),
              ("ensemble", js["ensemble"], js0["ensemble"], "L1's"),
              ("bank", js["bank"], js0["bank"], "L1's"),
              ("n_post", js["n_post"], cfg["n_post"], "the look configuration's"),
              ("n_post", js["n_post"], js0["n_post"], "L1's"),
              ("group", js["group"], g, "its file name's"),
              ("n_groups", js["n_groups"], n_groups, "the enumeration's"),
              ("label", js["label"], label, "the enumeration's")]
    if cfg["bank"] is not None:
        checks.append(("bank", js["bank"], cfg["bank"], "the look configuration's"))
    for key, got, want, whose in checks:
        if got != want:
            raise LC.LookRefuse("%s: %s %r differs from %s %r" % (js_path, key, got, whose, want))
    try:
        with np.load(npz_path, allow_pickle=False) as f:
            miss = [k for k, _nd, _kd in TERMS_KEYS if k not in f.files]
            if miss:
                raise LC.LookRefuse("%s has no %s" % (npz_path, ", ".join(miss)))
            t = dict((k, f[k]) for k, _nd, _kd in TERMS_KEYS)
    except (OSError, ValueError, zipfile.BadZipFile) as exc:
        raise LC.LookRefuse("cannot read %s: %s" % (npz_path, exc))
    for k, nd, kind in TERMS_KEYS:
        if t[k].ndim != nd or not _kind_ok(t[k], kind):
            raise LC.LookRefuse("%s: %s has shape %s, dtype %s" % (npz_path, k, t[k].shape,
                                                                  t[k].dtype))
    n_w, n_c, p = t["rows"].shape[0], t["cand_win"].shape[0], int(js0["p"])
    for k in BANK_COLS:
        if t[k].shape != (n_w,):
            raise LC.LookRefuse("%s: %s has shape %s, not (%d,)" % (npz_path, k, t[k].shape, n_w))
    for k in ("cand_draw", "cand_rank"):
        if t[k].shape != (n_c,):
            raise LC.LookRefuse("%s: %s has shape %s, not (%d,)" % (npz_path, k, t[k].shape, n_c))
    if t["cand_u"].shape != (n_c, p) or t["terms"].shape != (n_c, n_w):
        raise LC.LookRefuse("%s: cand_u %s, terms %s, not (%d, %d), (%d, %d)"
                            % (npz_path, t["cand_u"].shape, t["terms"].shape, n_c, p, n_c, n_w))
    if not np.array_equal(t["rows"], a_rows):
        raise LC.LookRefuse("%s: rows %s are not A_G, the bank rows of group %d that are not "
                            "contaminated %s" % (npz_path, t["rows"].tolist()[:8], g,
                                                 a_rows.tolist()[:8]))
    pos = pos_rows[np.searchsorted(win["rows"], a_rows)] if n_w else np.zeros(0, np.int64)
    for k in BANK_COLS:
        if not np.array_equal(t[k], win[k][pos]):
            raise LC.LookRefuse("%s: %s differs from the bank's at the same rows" % (npz_path, k))
    if n_c != n_w * k_h:
        raise LC.LookRefuse("%s: %d candidate(s), not n_w K_h = %d x %d" % (npz_path, n_c, n_w,
                                                                           k_h))
    cw, cd, cr = t["cand_win"], t["cand_draw"], t["cand_rank"]
    if n_c and (cw.min() < 0 or cw.max() >= n_w or cd.min() < 0
                or cd.max() >= int(js0["n_post"]) or cr.min() < 0 or cr.max() >= k_h):
        raise LC.LookRefuse("%s: cand_win, cand_draw or cand_rank out of range" % npz_path)
    if n_c and not np.array_equal(t["cand_u"], win["draws"][pos[cw], cd]):
        raise LC.LookRefuse("%s: cand_u is not L1's draws[cand_win, cand_draw]" % npz_path)
    for i in range(n_w):
        if sorted(cr[cw == i].tolist()) != list(range(k_h)):
            raise LC.LookRefuse("%s: window %d does not have the ranks 0..%d once each"
                                % (npz_path, i, k_h - 1))
    prov = {"group": g, "label": label, "npz": npz_path, "npz_sha256": LV._sha256(npz_path),
            "json": js_path, "json_sha256": LV._sha256(js_path)}
    return t, pos, prov


def _terms_order(n_groups):
    """The order the terms files are read in (the result does not depend on
    it; oracle HH9 permutes it)."""
    return list(range(n_groups))


# ---------------------------------------------------------------- the run

OUTSIDE_REF_COLUMN = "outside_reference_box"     # [D-316] the sets file, a pooled box only


def run(look_path, ecfg_path, control_cls, log=print):
    """Reads L1's shards, L4's terms, the gate's rows and the ANN files,
    computes (H1)-(H9), writes the four files; returns the json dict.
    LC.LookRefuse on a refusal, nothing written."""
    t0 = time.time()
    cfg = LC.load(look_path)
    h = LC.hier_of(cfg)
    control_cls = None if control_cls is None else int(control_cls)   # [D-316] None: no control
    e = bool(h["exclude_flagged"])

    def _is_control(c):
        return control_cls is not None and int(c) == control_cls

    k_h = int(h["candidates_per_window"])
    level_names = [lv["name"] for lv in h["levels"]]
    L = len(level_names)

    # 1. L1's windows (L2's checks), the axes, the ANN columns
    win, js0, shard_prov = _look_windows(cfg)
    n = win["rows"].shape[0]
    if k_h > int(js0["n_post"]):
        raise LC.LookRefuse("hier.candidates_per_window %d exceeds L1's n_post %r"
                            % (k_h, js0["n_post"]))
    axes = js0["axes"]
    if not isinstance(axes, dict) or axes.get("bounds") is None or not axes.get("names"):
        raise LC.LookRefuse("the shards carry no axis names and bounds (axes = %r)" % (axes,))
    names = [str(s) for s in axes["names"]]
    bounds = np.asarray(axes["bounds"], dtype=np.float64)
    p = int(js0["p"])
    if len(names) != p:
        raise LC.LookRefuse("the shards' axes name %d axes, p = %d" % (len(names), p))
    manifests, iters = LV.ann_files(cfg["ann"]["campaign_root"], int(cfg["ann"]["n_iter_files"]))
    ann = LV.ann_columns(manifests, iters, names, bounds, pooled=LV.pooled_campaigns(cfg))
    log_mask, units, n_dims = ann["log_mask"], ann["units"], ann["n_dims"]
    classes = sorted(set(win["cls"].tolist()))
    if control_cls is not None and control_cls not in classes:
        raise LC.LookRefuse("--control-cls %d is the class of no window of the shards "
                            "(classes %s)" % (control_cls, classes))

    # 2. the flags, (C1), for every window
    factors, alpha = _eval_gate_params(ecfg_path)
    gate_sets, gate_windows = _gate_functions()
    sim_path = h["eval_sim_npz"]
    try:
        with np.load(sim_path, allow_pickle=False) as d:
            sets = gate_sets(d["gate_role"], d["z_idx"], d["z"])
    except (OSError, KeyError, ValueError, zipfile.BadZipFile) as exc:
        raise LC.LookRefuse("cannot build the gate's sets from hier.eval_sim_npz %s: %s"
                            % (sim_path, exc))
    try:
        gw = gate_windows(sets, win["z"], factors, alpha)
    except ValueError as exc:
        raise LC.LookRefuse("the gate on L1's embeddings: %s" % exc)
    gate_T, gate_p = gw["T"], gw["p"]
    flag = np.asarray(gw["flag"], dtype=bool)
    used = used_mask(win["contaminated"], flag, e)

    # 3. the windows' medians
    med = medians_of(win["draws"])

    # 4. the enumeration (all the look's windows, contaminated included)
    try:
        lv = LC.hier_nodes(dict((k, win[k]) for k in BANK_COLS), h["levels"])
    except ValueError as exc:
        raise LC.LookRefuse("hier.levels: %s" % exc)
    n_nodes = [len(x["keys"]) for x in lv]
    n_groups = n_nodes[-1]
    # each node's top-level ancestor g
    top = [None] * L
    top[L - 1] = np.arange(n_groups, dtype=np.int64)
    for l in range(L - 2, -1, -1):
        top[l] = top[l + 1][lv[l]["parent"]]
    win_group = top[0][lv[0]["node"]] if n else np.zeros(0, dtype=np.int64)

    # per-level node results
    res = []
    for l in range(L):
        res.append({"has": np.zeros(n_nodes[l], dtype=bool),
                    "cand_row": np.full(n_nodes[l], -1, dtype=np.int64),
                    "cand_draw": np.full(n_nodes[l], -1, dtype=np.int64),
                    "cand_rank": np.full(n_nodes[l], -1, dtype=np.int64),
                    "joint": np.full(n_nodes[l], np.nan),
                    "n_used": np.zeros(n_nodes[l], dtype=np.int64),
                    "n_cand": np.zeros(n_nodes[l], dtype=np.int64),
                    "loss": np.full(n_nodes[l], np.nan),
                    "u": np.full((n_nodes[l], p), np.nan)})
    wres = {"has": np.zeros(n, dtype=bool), "cand_row": np.full(n, -1, dtype=np.int64),
            "cand_draw": np.full(n, -1, dtype=np.int64),
            "cand_rank": np.full(n, -1, dtype=np.int64), "joint": np.full(n, np.nan),
            "n_cand": np.zeros(n, dtype=np.int64), "loss": np.full(n, np.nan),
            "u": np.full((n, p), np.nan)}
    nonfinite_joint = 0
    pos_rows = np.arange(n, dtype=np.int64)
    terms_prov = {}
    order = _terms_order(n_groups)
    if sorted(order) != list(range(n_groups)):
        raise LC.LookRefuse("internal: the terms' reading order is not a permutation")
    loaded = {}
    for g in order:
        a_sel = (win_group == g) & ~win["contaminated"]
        a_rows = win["rows"][a_sel]
        t, pos, prov = _load_terms(cfg, h, g, n_groups, lv[-1]["labels"][g], js0, win,
                                   pos_rows, a_rows)
        loaded[g] = (t, pos)
        terms_prov[g] = prov

    # 5. per top-level node: (H1)-(H3), (H4), (H6)
    for g in range(n_groups):
        t, pos = loaded[g]
        T = t["terms"].astype(np.float64)
        cw, cd, cr = (t["cand_win"].astype(np.int64), t["cand_draw"].astype(np.int64),
                      t["cand_rank"].astype(np.int64))
        cu = t["cand_u"].astype(np.float64)
        used_cols = used[pos]
        raw = [dict() for _ in range(L)]          # node -> raw sums (H5)-(H6)
        pick = [dict() for _ in range(L)]         # node -> candidate index
        for l in range(L):
            node_cols = lv[l]["node"][pos]
            for j in np.flatnonzero(top[l] == g):
                j = int(j)
                s, n_i = node_sums(T, used_cols, node_cols, j)
                J, _ = node_scores(T, cw, used_cols, node_cols, j)
                in_c = _in_c(cw, used_cols, node_cols, j)
                nonfinite_joint += int(np.count_nonzero(in_c & ~np.isfinite(s)))
                c = select(J, cw, cr)
                r = res[l]
                r["n_used"][j] = n_i
                r["n_cand"][j] = int(np.count_nonzero(in_c))
                raw[l][j] = s
                if c >= 0:
                    pick[l][j] = c
                    r["has"][j] = True
                    r["cand_row"][j] = int(t["rows"][cw[c]])
                    r["cand_draw"][j] = int(cd[c])
                    r["cand_rank"][j] = int(cr[c])
                    r["joint"][j] = float(J[c])
                    r["u"][j] = cu[c]
        # (H6) below the top level
        for l in range(L - 1):
            for j, s in raw[l].items():
                par = int(lv[l]["parent"][j])
                if j in pick[l] and par in pick[l + 1] and res[l]["n_used"][j] > 0:
                    v = (s[pick[l][j]] - s[pick[l + 1][par]]) / float(res[l]["n_used"][j])
                    res[l]["loss"][j] = v if np.isfinite(v) else np.nan
        # (H4) level 0: the windows of A_G
        node0 = lv[0]["node"][pos]
        for i in range(pos.shape[0]):
            wi = int(pos[i])
            first = np.flatnonzero((cw == i) & (cr == 0))
            wres["n_cand"][wi] = int(np.count_nonzero(cw == i))
            if first.size != 1:
                continue
            c = int(first[0])
            wres["has"][wi] = True
            wres["cand_row"][wi] = int(t["rows"][i])
            wres["cand_draw"][wi] = int(cd[c])
            wres["cand_rank"][wi] = 0
            wres["joint"][wi] = float(T[c, i])
            wres["u"][wi] = cu[c]
            par = int(node0[i])
            if used_cols[i] and par in pick[0]:
                v = T[c, i] - T[pick[0][par], i]          # |I_i| = 1
                wres["loss"][wi] = v if np.isfinite(v) else np.nan

    # (H7)
    for l in range(L):
        res[l]["s"] = spread(med, used, lv[l]["node"], n_nodes[l])
        res[l]["d"] = (child_spread(res[l - 1]["u"], lv[l - 1]["parent"], n_nodes[l]) if l >= 1
                       else np.full((n_nodes[l], p), np.nan))

    # 6. (H9) and the tables
    def phys(u):
        return LV.to_physical(LV.to_coord(u, bounds), log_mask)

    def pcols(r_u, r_v, r_s, r_d, has):
        if not has:
            return [np.nan] * (4 * p)
        return r_u.tolist() + r_v.tolist() + r_s.tolist() + r_d.tolist()

    def ival(x):
        return int(x) if x >= 0 else ""

    win_rows = []
    for i in range(n):
        win_rows.append([int(win["rows"][i]), int(win["cls"][i]), int(win["well"][i]),
                         int(win["subregion"][i]), int(win["rep_group"][i]),
                         int(win["window_idx"][i]), bool(win["contaminated"][i]),
                         float(gate_T[i]), float(gate_p[i]), bool(flag[i]), bool(used[i])]
                        + med[i].tolist())
    win_columns = list(WINDOW_COLUMNS) + ["m_" + nm for nm in names]

    node_columns = (list(NODE_COLUMNS) + ["u_" + nm for nm in names]
                    + ["v_" + nm for nm in names] + ["s_" + nm for nm in names]
                    + ["d_" + nm for nm in names])
    node_rows = []
    nan_p = np.full(p, np.nan)
    for i in range(n):
        has = bool(wres["has"][i])
        u = wres["u"][i]
        nflag = int(bool(flag[i]) and not bool(win["contaminated"][i]))
        node_rows.append([WINDOW_LEVEL, "row=%d" % int(win["rows"][i]),
                          lv[0]["labels"][int(lv[0]["node"][i])], int(win_group[i]),
                          int(win["cls"][i]), _is_control(int(win["cls"][i])), 1,
                          int(bool(win["contaminated"][i])), nflag, int(bool(used[i])),
                          int(wres["n_cand"][i]), has, ival(wres["cand_row"][i]),
                          ival(wres["cand_draw"][i]), ival(wres["cand_rank"][i]),
                          float(wres["joint"][i]), float(wres["joint"][i]),
                          float(wres["loss"][i])]
                         + pcols(u, phys(u) if has else nan_p, nan_p, nan_p, has))
    without = {WINDOW_LEVEL: ["row=%d" % int(win["rows"][i]) for i in range(n)
                              if not wres["has"][i]]}
    nonclean = ~win["contaminated"]
    set_rows = []
    set_columns = (list(SET_COLUMNS) + ["u_" + nm for nm in names]
                   + ["%s_%s" % (nm, LV._unit_tag(un)) for nm, un in zip(names, units)]
                   + ["theta37_%d" % k for k in range(n_dims)]
                   + ["params37_%d" % k for k in range(n_dims)])
    replay = set(h["replay_levels"])
    outside = []
    # [D-316] a pooled box: the sets file names, per set, the axes whose value lies
    # outside the reference campaign's own range (a column added only then)
    pooled_box = ann["pooled"] is not None
    ref_b = ann["ref_bounds"]
    outside_ref = []
    if pooled_box:
        set_columns = set_columns + [OUTSIDE_REF_COLUMN]

    def _add_set(level, label, group, cls, n_used, joint, jpw, u, v):
        """One row of the sets file (and its two lists of sets outside a box)."""
        tt = LV.to_coord(u, bounds)
        th37, pa37 = LV.vectors37(tt, names, ann)
        sid = "%s:%s" % (level, label)
        set_rows.append([sid, level, label, group, cls, _is_control(cls), n_used,
                         int(h["replay_seeds"]), joint, jpw]
                        + u.tolist() + v.tolist() + th37.tolist() + pa37.tolist())
        if pooled_box:
            out_ax = [nm for k, nm in enumerate(names)
                      if np.isfinite(ref_b[k, 0])
                      and not (ref_b[k, 0] - LV.BOUND_ATOL <= tt[k]
                               <= ref_b[k, 1] + LV.BOUND_ATOL)]
            set_rows[-1].append(";".join(out_ax))
            if out_ax:
                outside_ref.append(sid)
        if not np.all((u > 0.0) & (u < 1.0)):
            outside.append(sid)

    if WINDOW_LEVEL in replay:                  # [D-317] (H4)'s vector of every window
        for i in range(n):
            if not wres["has"][i]:
                continue
            u = wres["u"][i]
            ji = float(wres["joint"][i])
            _add_set(WINDOW_LEVEL, "row=%d" % int(win["rows"][i]), int(win_group[i]),
                     int(win["cls"][i]), int(bool(used[i])), ji, ji, u, phys(u))
    for l in range(L):
        r = res[l]
        node_of = lv[l]["node"]
        without[level_names[l]] = []
        for j in range(n_nodes[l]):
            sel = node_of == j
            has = bool(r["has"][j])
            n_used = int(r["n_used"][j])
            joint = float(r["joint"][j])
            jpw = joint / n_used if (has and n_used) else np.nan
            parent = lv[l + 1]["labels"][int(lv[l]["parent"][j])] if l < L - 1 else ""
            cls = int(lv[l]["cls"][j])
            label = lv[l]["labels"][j]
            u = r["u"][j]
            v = phys(u) if has else nan_p
            node_rows.append([level_names[l], label, parent, int(top[l][j]), cls,
                              _is_control(cls), int(np.count_nonzero(sel)),
                              int(np.count_nonzero(sel & win["contaminated"])),
                              int(np.count_nonzero(sel & nonclean & flag)), n_used,
                              int(r["n_cand"][j]), has, ival(r["cand_row"][j]),
                              ival(r["cand_draw"][j]), ival(r["cand_rank"][j]), joint, jpw,
                              float(r["loss"][j])]
                             + pcols(u, v, r["s"][j], r["d"][j], has))
            if not has:
                without[level_names[l]].append(label)
                continue
            if level_names[l] in replay:
                _add_set(level_names[l], label, int(top[l][j]), cls, n_used, joint, jpw, u, v)

    n_contam = int(np.count_nonzero(win["contaminated"]))
    n_clean = n - n_contam
    n_flagged = int(np.count_nonzero(flag & nonclean))
    n_used_all = int(np.count_nonzero(used))
    n_level_nodes = int(sum(n_nodes))
    n_without = int(sum(len(without[nm]) for nm in level_names))
    if nonfinite_joint:
        log("  WARNING: %d non-finite J_n value(s) of candidates in C_n left out of (H3)"
            % nonfinite_joint)
    if n_without:
        log("  node(s) without a set: %s" % dict((nm, without[nm]) for nm in level_names
                                                if without[nm]))
    if outside:
        log("  WARNING: %d set(s) outside the open unit box, mapped as they are: %s"
            % (len(outside), outside))
    if pooled_box:
        log("  pooled box: reference %s, pooled with %s; %d of %d set(s) outside the "
            "reference's own range on some axis (column %s); parameters only the reference "
            "has: %s" % (cfg["ann"]["campaign_root"], ann["pooled"]["roots"],
                         len(outside_ref), len(set_rows), OUTSIDE_REF_COLUMN,
                         ann["pooled"]["reference_only"]))

    paths = LC.hier_paths(cfg)
    doc = LV._strict({
        "schema": SCHEMA, "ensemble": js0["ensemble"], "bank": js0["bank"],
        "levels": h["levels"], "K_h": k_h, "exclude_flagged": e, "alpha": alpha,
        "factors": list(factors), "n_windows": n, "n_contaminated": n_contam,
        "n_flagged": n_flagged, "n_used": n_used_all,
        "nodes_per_level": dict([(WINDOW_LEVEL, n)]
                                + [(nm, n_nodes[l]) for l, nm in enumerate(level_names)]),
        "nodes_without_set": without, "nonfinite_joint": nonfinite_joint,
        "replay_sets": len(set_rows),
        "replay_simulations": len(set_rows) * int(h["replay_seeds"]),
        "control_cls": control_cls,
        "axes": {"names": names, "bounds": bounds.tolist()},
        "log_axes": [nm for nm, m in zip(names, log_mask) if m], "units": list(units),
        "terms": [terms_prov[g] for g in range(n_groups)],
        "eval_sim_npz": {"path": sim_path, "sha256": LV._sha256(sim_path)},
        "look_config": cfg["_path"], "shards": shard_prov,
        "manifests": ann["files_read"]["manifests"],
        "iter_files": ann["files_read"]["iter_files"],
        "outside_unit_box": outside,
        "ann_pooled": (None if not pooled_box else dict(
            ann["pooled"], reference=cfg["ann"]["campaign_root"],
            outside_reference_box=outside_ref)),
        "files": {"windows": paths["windows"], "nodes": paths["nodes"], "sets": paths["sets"]},
        "seconds": time.time() - t0})
    text = LV._strict_json_text(doc)              # before any file is written
    LC.write_text_atomic(paths["windows"], LV._csv_text(win_columns, win_rows))
    LC.write_text_atomic(paths["nodes"], LV._csv_text(node_columns, node_rows))
    LC.write_text_atomic(paths["sets"], LV._csv_text(set_columns, set_rows))
    LC.write_text_atomic(paths["json"], text)
    log("LOOK HIER OK: %d node(s) over %d level(s), %d replay set(s), %d of %d window(s) "
        "flagged (%s), %d node(s) without a set"
        % (n_level_nodes, L, len(set_rows), n_flagged, n_clean,
           "excluded" if e else "kept", n_without))
    return doc


def _in_c(cand_win, used_cols, node_cols, j):
    """(n_c,) bool: the candidate is in C_j (H1)."""
    cw = np.asarray(cand_win, dtype=np.int64)
    if cw.size == 0:
        return np.zeros(0, dtype=bool)
    return np.asarray(used_cols, dtype=bool)[cw] & (np.asarray(node_cols)[cw] == j)


def main(argv=None):
    """The command line; returns the exit code (0, 2 or 3)."""
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--look-config", required=True, help="look_config.json")
    ap.add_argument("--eval-config", required=True,
                    help="the recorded evaluation's config (the gate's factors and alpha)")
    ap.add_argument("--control-cls", default=None, type=int,
                    help="the bank's cls of the control wells; absent: no control class "
                         "(the control column is False everywhere) [D-316]")
    ap.add_argument("--config", default=None, help="accepted and ignored")
    try:
        args = ap.parse_args(argv)
    except SystemExit as exc:
        return LC.EXIT_ARGS if exc.code else 0
    try:
        run(args.look_config, args.eval_config, args.control_cls,
            log=lambda t: print(t, flush=True))
    except LC.LookRefuse as exc:
        print("REFUSE: %s" % exc, flush=True)
        return LC.EXIT_REFUSE
    return 0


if __name__ == "__main__":
    sys.exit(main())
