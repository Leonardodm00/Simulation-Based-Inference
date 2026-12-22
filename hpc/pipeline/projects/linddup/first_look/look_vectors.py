#!/usr/bin/env python3
"""Block L2 of specs/LINDDUP_FIRST_LOOK.md (D-252): per well, the parameter
vectors J (joint MAP among candidates, (E3)) and S (best single window,
(E4)), mapped to the ANN's coordinates and physical units ((E5)-(E7)) and
checked against the ANN campaign's manifests and iteration files; the
per-well posterior summaries (E8).

    python3 look_vectors.py --look-config <look_config.json> --control-cls C
        [--config ... --eval-config ...]   (accepted and ignored)

Reads <out_root>/samples/look_sample_s<k>.npz and .json, k = 0..n_shards-1
(block L1), and the ANN campaign under ann.campaign_root. Writes
<out_root>/ann/ann_parameter_sets.csv, posterior_wells.csv and, last,
ann_parameter_sets.json. Pass line: LOOK VECTORS OK: ...; exit 2 on the
arguments, 3 on a refusal (REFUSE: <why>, nothing written). The CSVs write
floats as repr(float(x)) ('nan', 'inf', '-inf' included); the json is strict
JSON, a non-finite number written as null (amendment 3).

Coordinates: u in the unit box (the members'), t_k = lo_k + u_k (hi_k - lo_k)
in the ANN's coordinate (E5), v_k = exp(t_k) on a log axis and t_k on a linear
one, in the manifest's unit_k (E6); the 37-D vectors theta37 / params37 of the
ANN's iteration files (E7). Log densities in nats.

Pure ASCII, LF only.
"""

import argparse
import csv
import glob
import hashlib
import io
import json
import os
import re
import sys

import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import look_common as LC  # noqa: E402

SCHEMA = "linddup_ann_sets/1"
SAMPLE_SCHEMA = "linddup_look_sample/1"
CONN = "conn_prob"
QUANTILES = (0.05, 0.5, 0.95)
QUANTILE_METHOD = "inverted_cdf"    # (E8), amendment 1 (D-254): an order statistic, so the
                                    # quantiles commute with the increasing maps (E5)-(E6)
BOUND_ATOL = 1e-9                   # ANN check 2: shard bounds vs manifest, absolute
RATIO_RTOL = 1e-9                   # ANN check 3: s_k across the files, relative
ITER_PER_TOPO = 4                   # ANN check 3: at most this many files per topo_*
CONTROL_FLAG = "unreliable: control wells bad (D-171)"
COORD_NOTE = "J is the MAP among candidates in the unit box, uniform in the ANN coordinate t"
SETS_CSV, SETS_JSON, WELLS_CSV = ("ann_parameter_sets.csv", "ann_parameter_sets.json",
                                  "posterior_wells.csv")
AGREE = ("ensemble", "bank", "M", "n_post", "p", "K", "axes", "n_shards")
MANIFEST_KEYS = ("param_names", "param_units", "param_bounds_theta", "log_param_indices",
                 "active_indices", "n_dims")
BASE_COLUMNS = ("set_id", "kind", "well", "cls", "condition", "reliability", "batch",
                "n_windows", "source_row", "source_subregion", "source_window_idx",
                "cand_rank", "logq_own_nats", "joint_nats", "joint_per_window_nats")
WELL_COLUMNS = ("well", "cls", "condition", "batch", "axis", "unit", "n_windows", "n_draws",
                "q05", "q50", "q95", "u_q05", "u_q50", "u_q95", "J", "S")
# the L1 npz keys this block reads: (key, ndim, kind) with kind i(nt), b(ool), f(loat)
SHARD_KEYS = (("rows", 1, "i"), ("cls", 1, "i"), ("well", 1, "i"), ("batch", 1, "i"),
              ("subregion", 1, "i"), ("window_idx", 1, "i"), ("contaminated", 1, "b"),
              ("draws", 3, "f"), ("logq_draws", 2, "f"), ("cand_well", 1, "i"),
              ("cand_win", 1, "i"), ("cand_draw", 1, "i"), ("cand_rank", 1, "i"),
              ("cand_u", 2, "f"), ("cand_joint", 1, "f"), ("cand_nwin", 1, "i"))


# ---------------------------------------------------------------- (E3)-(E6)

def to_coord(u, bounds):
    """(E5): t = lo + u (hi - lo), axis by axis. u (..., p) array in the unit
    box; bounds (p, 2) [lo_k, hi_k]; returns float64 of u's shape."""
    u = np.asarray(u, dtype=np.float64)
    b = np.asarray(bounds, dtype=np.float64)
    if b.ndim != 2 or b.shape[1] != 2 or u.ndim < 1 or u.shape[-1] != b.shape[0]:
        raise ValueError("to_coord: u %s and bounds %s do not match" % (u.shape, b.shape))
    lo, hi = b[:, 0], b[:, 1]
    return lo + u * (hi - lo)


def to_physical(t, log_mask):
    """(E6): v = exp(t) on the axes where log_mask (p,) bool is True, v = t
    elsewhere; t (..., p); returns float64 of t's shape, in unit_k."""
    t = np.asarray(t, dtype=np.float64)
    m = np.asarray(log_mask, dtype=bool)
    if m.ndim != 1 or t.ndim < 1 or t.shape[-1] != m.shape[0]:
        raise ValueError("to_physical: t %s and log_mask %s do not match" % (t.shape, m.shape))
    v = t.copy()
    v[..., m] = np.exp(t[..., m])
    return v


def select_J(cand_well, cand_joint):
    """(E3): {well: index into the candidate arrays of the highest
    cand_joint among that well's candidates}, ties to the lowest index. A
    non-finite cand_joint is left out (amendment 2, D-254); a well with no
    finite cand_joint is absent."""
    w = np.asarray(cand_well)
    j = np.asarray(cand_joint, dtype=np.float64)
    if w.ndim != 1 or w.shape != j.shape:
        raise ValueError("select_J: cand_well %s and cand_joint %s" % (w.shape, j.shape))
    fin = np.isfinite(j)
    out = {}
    for well in np.unique(w):
        idx = np.flatnonzero((w == well) & fin)       # ascending
        if idx.size:
            out[int(well)] = int(idx[np.argmax(j[idx])])   # argmax: the first maximum
    return out


def select_S(well, contaminated, logq_draws):
    """(E4): {well: (window index, draw index)} of the highest logq_draws over
    the well's non-contaminated windows; ties to the lowest window index in
    the given (bank) order, then the lowest draw index. A non-finite
    logq_draws value is left out (amendment 2, D-254). Wells with no
    non-contaminated window, or no finite value in them, are absent."""
    w = np.asarray(well)
    c = np.asarray(contaminated, dtype=bool)
    lq = np.asarray(logq_draws)
    if w.ndim != 1 or c.shape != w.shape or lq.ndim != 2 or lq.shape[0] != w.shape[0]:
        raise ValueError("select_S: well %s, contaminated %s, logq_draws %s"
                         % (w.shape, c.shape, lq.shape))
    ok = ~c
    n_post = lq.shape[1]
    out = {}
    for wl in np.unique(w[ok]):
        rows = np.flatnonzero((w == wl) & ok)          # bank order
        sub = lq[rows]
        fin = np.isfinite(sub)
        if not fin.any():
            continue
        # non-finite -> -inf: a finite maximum exists, so it is never one of them
        flat = int(np.argmax(np.where(fin, sub, -np.inf)))   # C order: window, then draw
        i, d = divmod(flat, n_post)
        out[int(wl)] = (int(rows[i]), int(d))
    return out


# ---------------------------------------------------------------- the ANN files

def _is_int(v):
    return isinstance(v, int) and not isinstance(v, bool)


def _read_json(path, what):
    try:
        with open(path) as fh:
            return json.load(fh)
    except (OSError, ValueError) as exc:
        raise LC.LookRefuse("cannot read the %s %s: %s" % (what, path, exc))


def ann_files(campaign_root, n_iter_files):
    """(manifests, iter_files): every sweep_*/manifest.json that exists, and
    the first n_iter_files iter_*.json in sorted order over the sorted
    sweep_* and topo_* folders, at most ITER_PER_TOPO per topology folder.
    LC.LookRefuse when campaign_root or every manifest is missing."""
    if not os.path.isdir(campaign_root):
        raise LC.LookRefuse("the ANN campaign folder %s does not exist" % campaign_root)
    sweeps = sorted(d for d in glob.glob(os.path.join(campaign_root, "sweep_*"))
                    if os.path.isdir(d))
    manifests = [os.path.join(s, "manifest.json") for s in sweeps
                 if os.path.isfile(os.path.join(s, "manifest.json"))]
    if not manifests:
        raise LC.LookRefuse("no sweep_*/manifest.json under %s" % campaign_root)
    iters = []
    for s in sweeps:
        for t in sorted(d for d in glob.glob(os.path.join(s, "topo_*")) if os.path.isdir(d)):
            files = sorted(f for f in glob.glob(os.path.join(t, "iter_*.json"))
                           if os.path.isfile(f))
            iters.extend(files[:ITER_PER_TOPO])
            if len(iters) >= n_iter_files:
                return manifests, iters[:n_iter_files]
    return manifests, iters


def _check_manifests(manifests):
    """Check 1: every manifest readable, the six keys present and equal
    across the manifests, and well-formed. Returns (the six keys of the
    first, its param_bounds_theta as an (n_dims, 2) array)."""
    first = first_path = None
    for path in manifests:
        d = _read_json(path, "manifest")
        if not isinstance(d, dict):
            raise LC.LookRefuse("manifest %s is not a JSON object" % path)
        miss = [k for k in MANIFEST_KEYS if k not in d]
        if miss:
            raise LC.LookRefuse("manifest %s has no %s" % (path, ", ".join(miss)))
        if first is None:
            first, first_path = dict((k, d[k]) for k in MANIFEST_KEYS), path
            continue
        for k in MANIFEST_KEYS:
            if d[k] != first[k]:
                raise LC.LookRefuse("manifest %s: %s = %r differs from %s's %r"
                                    % (path, k, d[k], first_path, first[k]))
    n = first["n_dims"]
    if not _is_int(n) or n < 1:
        raise LC.LookRefuse("manifest %s: n_dims %r" % (first_path, n))
    for k in ("param_names", "param_units"):
        v = first[k]
        if not isinstance(v, list) or len(v) != n or not all(isinstance(s, str) for s in v):
            raise LC.LookRefuse("manifest %s: %s is not a list of %d strings" % (first_path, k, n))
    try:
        b = np.asarray(first["param_bounds_theta"], dtype=np.float64)
    except (TypeError, ValueError):
        b = None
    if b is None or b.shape != (n, 2) or not np.all(np.isfinite(b)):
        raise LC.LookRefuse("manifest %s: param_bounds_theta is not a finite (%d, 2) array"
                            % (first_path, n))
    for k in ("log_param_indices", "active_indices"):
        v = first[k]
        if (not isinstance(v, list) or not all(_is_int(i) and 0 <= i < n for i in v)
                or len(set(v)) != len(v)):
            raise LC.LookRefuse("manifest %s: %s = %r is not a list of distinct columns in "
                                "[0, %d)" % (first_path, k, v, n))
    if len(set(first["param_names"])) != n:
        raise LC.LookRefuse("manifest %s: param_names are not distinct" % first_path)
    return first, b


def _first_iter(path, pnames, n_dims):
    """(theta, params) of one iteration file of a pooled campaign, each
    (n_dims,) float64 and finite, its param_names the manifest's."""
    d = _read_json(path, "iteration file")
    if not isinstance(d, dict) or not all(k in d for k in ("theta", "params", "param_names")):
        raise LC.LookRefuse("iteration file %s has no theta, params or param_names" % path)
    if d["param_names"] != pnames:
        raise LC.LookRefuse("iteration file %s: param_names differ from the manifest's" % path)
    try:
        th = np.asarray(d["theta"], dtype=np.float64)
        pa = np.asarray(d["params"], dtype=np.float64)
    except (TypeError, ValueError):
        raise LC.LookRefuse("iteration file %s: theta or params is not numeric" % path)
    if th.shape != (n_dims,) or pa.shape != (n_dims,) or not (
            np.all(np.isfinite(th)) and np.all(np.isfinite(pa))):
        raise LC.LookRefuse("iteration file %s: theta or params is not a finite (%d,) vector"
                            % (path, n_dims))
    return th, pa


def pooled_campaigns(cfg):
    """[D-316] [(root, manifests, iter_files)] of ann.pooled_roots: every
    manifest and the first ann.n_iter_files iteration files of each (as the
    reference's; check M1 of 2026-12-22). [] when the key is absent."""
    out = []
    for root in cfg["ann"].get("pooled_roots", []):
        manifests, iters = ann_files(root, int(cfg["ann"]["n_iter_files"]))
        out.append((root, manifests, iters))
    return out


def _pooled_check(pooled, ref_manifest_path, pnames, punits, active, logset, pbt):
    """[D-316] Checks every pooled campaign against the reference and returns
    (lo, hi, info): per free column of the reference the smallest lower and
    the largest upper bound over the reference and the pooled campaigns, and
    info (roots, files read, the reference's parameters no pooled campaign
    has). A pooled campaign must have the reference's free parameters, each
    with the reference's log status and units, and no parameter the reference lacks."""
    lo = dict((c, float(pbt[c, 0])) for c in active)
    hi = dict((c, float(pbt[c, 1])) for c in active)
    ref_col = dict((nm, i) for i, nm in enumerate(pnames))
    act_names = [pnames[c] for c in active]
    info = {"roots": [], "manifests": [], "iter_files": [], "reference_only": [],
            "columns": []}
    for root, manifests, iters in pooled:
        if not manifests:
            raise LC.LookRefuse("no ANN manifest under the pooled campaign %s" % root)
        man, b = _check_manifests(manifests)
        pn = man["param_names"]
        col = dict((nm, i) for i, nm in enumerate(pn))
        extra = [nm for nm in pn if nm not in ref_col]
        if extra:
            raise LC.LookRefuse("pooled campaign %s has parameter(s) %s that the reference "
                                "%s lacks: make it the reference (ann.campaign_root)"
                                % (root, extra, ref_manifest_path))
        p_act = sorted(pn[int(i)] for i in man["active_indices"])
        if p_act != sorted(act_names):
            raise LC.LookRefuse("pooled campaign %s: free parameters %s, the reference's %s"
                                % (root, p_act, sorted(act_names)))
        p_log = set(pn[int(i)] for i in man["log_param_indices"])
        r_log = set(pnames[i] for i in logset)
        diff = sorted(nm for nm in pn if (nm in p_log) != (nm in r_log))
        if diff:
            raise LC.LookRefuse("pooled campaign %s: the log status of %s differs from the "
                                "reference's" % (root, diff))
        bad_u = sorted(nm for nm in pn if man["param_units"][col[nm]] != punits[ref_col[nm]])
        if bad_u:
            raise LC.LookRefuse("pooled campaign %s: the units of %s differ from the "
                                "reference's" % (root, bad_u))
        for c in active:
            k = col[pnames[c]]
            lo[c] = min(lo[c], float(b[k, 0]))
            hi[c] = max(hi[c], float(b[k, 1]))
        if not iters:
            raise LC.LookRefuse("no ANN iteration file (iter_*.json) under the pooled "
                                "campaign %s" % root)
        info["roots"].append(root)
        info["manifests"].extend(manifests)
        info["iter_files"].extend(iters)
        info["columns"].append((root, pn, int(man["n_dims"]), col, list(iters)))
    seen = set()
    for _root, pn, _n, _col, _it in info["columns"]:
        seen.update(pn)
    info["reference_only"] = [nm for nm in pnames if nm not in seen]
    return lo, hi, info


def ann_columns(manifests, iter_files, names, bounds, pooled=None):
    """The ANN checks 1-3 of the Block L2 entry. [D-316] pooled: None or
    [(root, manifests, iter_files)], the other campaigns of a pooled
    simulated bank (pooled_campaigns): check 2 then compares the shards'
    bounds with the widest range of each axis over the reference
    (manifests) and the pooled campaigns, the pooled campaigns' fixed
    parameters and scale ratios must equal the reference's, and the dict
    gains ref_bounds (p, 2; NaN for conn_prob), the reference's own bounds,
    and pooled (roots, files, reference_only). manifests, iter_files: lists
    of paths; names (p,) the bank's axis names; bounds (p, 2). Returns dict
    cols (name -> column in the n_dims vectors, the 13 free axes), log_mask
    (p,) bool, units (p,) str ('1' for conn_prob), s (p,) float (NaN for
    conn_prob), theta_const (n_dims,), params_const (n_dims,), n_dims,
    files_read. LC.LookRefuse on any failed check. theta_const and
    params_const hold NaN at the free columns; s_k is the first file's
    ratio (the others agree within RATIO_RTOL)."""
    if not manifests:
        raise LC.LookRefuse("no ANN manifest to check")
    man, pbt = _check_manifests(manifests)
    n_dims = int(man["n_dims"])
    pnames, punits = man["param_names"], man["param_units"]
    logset = set(int(i) for i in man["log_param_indices"])
    active = sorted(int(i) for i in man["active_indices"])
    act_names = [pnames[i] for i in active]
    cols = dict(zip(act_names, active))
    pool_lo = pool_hi = pool_info = None
    if pooled:
        pool_lo, pool_hi, pool_info = _pooled_check(pooled, manifests[0], pnames, punits,
                                                    active, logset, pbt)

    # check 2: the axes
    names = [str(s) for s in names]
    b = np.asarray(bounds, dtype=np.float64)
    p = len(names)
    if b.shape != (p, 2) or not np.all(np.isfinite(b)) or not np.all(b[:, 0] < b[:, 1]):
        raise LC.LookRefuse("the shards' axis bounds are not a finite (%d, 2) box with lo < hi"
                            % p)
    want = act_names + [CONN]
    if len(set(names)) != p or len(set(want)) != len(want) or set(names) != set(want):
        miss = sorted(set(want) - set(names))
        extra = sorted(set(names) - set(want))
        raise LC.LookRefuse("the shards' axes %s are not the free axes of %s plus %s, each "
                            "once (missing: %s; not in the manifest: %s)"
                            % (names, manifests[0], CONN, miss, extra))
    log_mask = np.zeros(p, dtype=bool)
    units = []
    ref_bounds = np.full((p, 2), np.nan)
    for k, name in enumerate(names):
        if name == CONN:
            if not (0.0 <= b[k, 0] and b[k, 1] <= 1.0):
                raise LC.LookRefuse("%s's bounds %r do not lie in [0, 1]" % (CONN, b[k].tolist()))
            units.append("1")
            continue
        c = cols[name]
        ref_bounds[k] = pbt[c]
        if pool_info is None:
            dev = np.abs(b[k] - pbt[c])
            if not np.all(dev <= BOUND_ATOL):
                raise LC.LookRefuse("axis %s: the shards' bounds %r differ from %s's "
                                    "param_bounds_theta[%d] %r by %.3g (> %g)"
                                    % (name, b[k].tolist(), manifests[0], c, pbt[c].tolist(),
                                       float(dev.max()), BOUND_ATOL))
        else:
            wide = np.asarray([pool_lo[c], pool_hi[c]])
            dev = np.abs(b[k] - wide)
            if not np.all(dev <= BOUND_ATOL):
                raise LC.LookRefuse("axis %s: the shards' bounds %r differ from the widest "
                                    "range %r over %s and the pooled campaign(s) %s by %.3g "
                                    "(> %g)" % (name, b[k].tolist(), wide.tolist(),
                                                manifests[0], pool_info["roots"],
                                                float(dev.max()), BOUND_ATOL))
        log_mask[k] = c in logset
        units.append(punits[c])

    # check 3: the iteration files
    if not iter_files:
        raise LC.LookRefuse("no ANN iteration file (iter_*.json) beside the manifests %s"
                            % manifests)
    act_arr = np.asarray(active, dtype=np.int64)
    const = np.ones(n_dims, dtype=bool)
    const[act_arr] = False
    flog = np.asarray([int(c) in logset for c in act_arr], dtype=bool)
    th0 = pa0 = r0 = path0 = None
    for path in iter_files:
        d = _read_json(path, "iteration file")
        if not isinstance(d, dict) or not all(k in d for k in ("theta", "params", "param_names")):
            raise LC.LookRefuse("iteration file %s has no theta, params or param_names" % path)
        if d["param_names"] != pnames:
            raise LC.LookRefuse("iteration file %s: param_names differ from the manifest's" % path)
        try:
            th = np.asarray(d["theta"], dtype=np.float64)
            pa = np.asarray(d["params"], dtype=np.float64)
        except (TypeError, ValueError):
            raise LC.LookRefuse("iteration file %s: theta or params is not numeric" % path)
        if th.shape != (n_dims,) or pa.shape != (n_dims,):
            raise LC.LookRefuse("iteration file %s: theta %s, params %s, not (%d,)"
                                % (path, th.shape, pa.shape, n_dims))
        if not (np.all(np.isfinite(th)) and np.all(np.isfinite(pa))):
            raise LC.LookRefuse("iteration file %s: theta or params is not finite" % path)
        ta = th[act_arr]
        f = np.where(flog, np.exp(np.where(flog, ta, 0.0)), ta)       # f_k(theta[k])
        with np.errstate(divide="ignore", invalid="ignore"):
            r = pa[act_arr] / f
        if not np.all(np.isfinite(r)):
            i = int(np.flatnonzero(~np.isfinite(r))[0])
            raise LC.LookRefuse("iteration file %s: column %d (%s): params / f(theta) = %r"
                                % (path, int(act_arr[i]), pnames[int(act_arr[i])], float(r[i])))
        if th0 is None:
            th0, pa0, r0, path0 = th, pa, r, path
            continue
        for what, a, a0 in (("theta", th, th0), ("params", pa, pa0)):
            diff = np.flatnonzero(const & (a != a0))
            if diff.size:
                i = int(diff[0])
                raise LC.LookRefuse("iteration file %s: constant column %d (%s) of %s is %r, "
                                    "%r in %s" % (path, i, pnames[i], what, float(a[i]),
                                                  float(a0[i]), path0))
        bad = np.abs(r - r0) > RATIO_RTOL * np.abs(r0)
        if np.any(bad):
            i = int(np.flatnonzero(bad)[0])
            c = int(act_arr[i])
            raise LC.LookRefuse("iteration file %s: column %d (%s): params / f(theta) = %r, "
                                "%r in %s (> %g relative)" % (path, c, pnames[c], float(r[i]),
                                                              float(r0[i]), path0, RATIO_RTOL))
    s_col = dict(zip(act_arr.tolist(), r0.tolist()))
    s = np.asarray([np.nan if nm == CONN else s_col[cols[nm]] for nm in names], dtype=np.float64)
    theta_const = th0.copy()
    params_const = pa0.copy()
    theta_const[act_arr] = np.nan
    params_const[act_arr] = np.nan
    out = {"cols": cols, "log_mask": log_mask, "units": units, "s": s,
           "theta_const": theta_const, "params_const": params_const, "n_dims": n_dims,
           "files_read": {"manifests": list(manifests), "iter_files": list(iter_files)},
           "param_names": list(pnames), "ref_bounds": ref_bounds, "pooled": None}
    if pool_info is not None:
        # [D-316] the pooled campaigns' fixed parameters and scale ratios are the reference's
        for root, pn, pn_dims, col, it_path in [
                (r_, pn_, n_, col_, it_) for r_, pn_, n_, col_, its_ in pool_info["columns"]
                for it_ in its_]:
            th, pa = _first_iter(it_path, pn, pn_dims)
            for nm in pn:
                i, j = cols.get(nm), col[nm]
                c = [k for k, x in enumerate(pnames) if x == nm][0]
                if i is None:                    # a fixed parameter of both
                    for what, a_, r_ in (("theta", th[j], th0[c]), ("params", pa[j], pa0[c])):
                        if abs(a_ - r_) > RATIO_RTOL * max(abs(r_), 1e-300) and a_ != r_:
                            raise LC.LookRefuse(
                                "pooled campaign %s: the fixed parameter %s has %s %r in %s, "
                                "%r in the reference %s: the campaigns are not one model"
                                % (root, nm, what, float(a_), it_path, float(r_), path0))
                else:                            # a free parameter: the same scale ratio
                    f = float(np.exp(th[j])) if c in logset else float(th[j])
                    r = pa[j] / f if f != 0.0 else np.nan
                    r_ref = s_col[c]
                    if not np.isfinite(r) or abs(r - r_ref) > RATIO_RTOL * abs(r_ref):
                        raise LC.LookRefuse(
                            "pooled campaign %s: column %s: params / f(theta) = %r in %s, %r "
                            "in the reference (> %g relative)"
                            % (root, nm, float(r), it_path, float(r_ref), RATIO_RTOL))
        out["pooled"] = {"roots": pool_info["roots"], "manifests": pool_info["manifests"],
                         "iter_files": pool_info["iter_files"],
                         "reference_only": pool_info["reference_only"]}
    return out


def vectors37(t, names, ann):
    """(E7): (theta37, params37), each (n_dims,) float64, of one parameter
    set with ANN coordinates t (p,): the free columns from t and from
    s_k * f_k(t_k), the others the iteration files' constants; ann is
    ann_columns' dict."""
    t = np.asarray(t, dtype=np.float64)
    v = to_physical(t, ann["log_mask"])                 # f_k(t_k)
    th = ann["theta_const"].copy()
    pa = ann["params_const"].copy()
    for k, name in enumerate(names):
        if name == CONN:
            continue
        c = ann["cols"][name]
        th[c] = t[k]
        pa[c] = ann["s"][k] * v[k]
    if not (np.all(np.isfinite(th)) and np.all(np.isfinite(pa))):
        raise LC.LookRefuse("a %d-D vector is not finite" % th.size)
    return th, pa


# ---------------------------------------------------------------- the shards

def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _kind_ok(a, kind):
    if kind == "i":
        return np.issubdtype(a.dtype, np.integer)
    if kind == "b":
        return a.dtype == np.bool_
    return np.issubdtype(a.dtype, np.floating)


def _load_shard(npz_path, js_path, k):
    for pth in (npz_path, js_path):
        if not os.path.isfile(pth):
            raise LC.LookRefuse("shard %d: %s is missing" % (k, pth))
    js = _read_json(js_path, "shard file")
    if not isinstance(js, dict) or js.get("schema") != SAMPLE_SCHEMA:
        raise LC.LookRefuse("%s: not a %r file" % (js_path, SAMPLE_SCHEMA))
    miss = [key for key in AGREE + ("shard", "wells") if key not in js]
    if miss:
        raise LC.LookRefuse("%s has no %s" % (js_path, ", ".join(miss)))
    if js["shard"] != k:
        raise LC.LookRefuse("%s: shard %r, expected %d" % (js_path, js["shard"], k))
    try:
        with np.load(npz_path, allow_pickle=False) as f:
            miss = [key for key, _, _ in SHARD_KEYS if key not in f.files]
            if miss:
                raise LC.LookRefuse("%s has no %s" % (npz_path, ", ".join(miss)))
            z = dict((key, f[key]) for key, _, _ in SHARD_KEYS)
    except (OSError, ValueError) as exc:
        raise LC.LookRefuse("cannot read %s: %s" % (npz_path, exc))
    for key, nd, kind in SHARD_KEYS:
        if z[key].ndim != nd or not _kind_ok(z[key], kind):
            raise LC.LookRefuse("%s: %s has shape %s, dtype %s" % (npz_path, key, z[key].shape,
                                                                  z[key].dtype))
    return z, js


def _check_shard(z, js, path):
    """The L1 table's shapes and the identities this block relies on;
    returns {well: (cls, batch, rows of I_w)} of the shard."""
    n, n_post, p = z["rows"].shape[0], int(js["n_post"]), int(js["p"])
    for key in ("cls", "well", "batch", "subregion", "window_idx", "contaminated"):
        if z[key].shape != (n,):
            raise LC.LookRefuse("%s: %s has shape %s, not (%d,)" % (path, key, z[key].shape, n))
    if z["draws"].shape != (n, n_post, p) or z["logq_draws"].shape != (n, n_post):
        raise LC.LookRefuse("%s: draws %s, logq_draws %s, not (%d, %d, %d), (%d, %d)"
                            % (path, z["draws"].shape, z["logq_draws"].shape, n, n_post, p,
                               n, n_post))
    nc = z["cand_well"].shape[0]
    for key in ("cand_win", "cand_draw", "cand_rank", "cand_joint", "cand_nwin"):
        if z[key].shape != (nc,):
            raise LC.LookRefuse("%s: %s has shape %s, not (%d,)" % (path, key, z[key].shape, nc))
    if z["cand_u"].shape != (nc, p):
        raise LC.LookRefuse("%s: cand_u has shape %s, not (%d, %d)" % (path, z["cand_u"].shape,
                                                                       nc, p))
    if n > 1 and not np.all(np.diff(z["rows"]) > 0):
        raise LC.LookRefuse("%s: rows are not ascending" % path)
    win, drw = z["cand_win"], z["cand_draw"]
    if nc and (win.min() < 0 or win.max() >= n or drw.min() < 0 or drw.max() >= n_post):
        raise LC.LookRefuse("%s: cand_win or cand_draw out of range" % path)
    ok = ~z["contaminated"]
    # non-finite logq_draws and cand_joint are left out of (E3)-(E4) (amendment 2);
    # a non-finite draw stays a refusal
    if not np.all(np.isfinite(z["draws"][ok])):
        raise LC.LookRefuse("%s: a draw of a clean window is not finite" % path)
    if nc:
        if not np.array_equal(z["cand_well"], z["well"][win]):
            raise LC.LookRefuse("%s: cand_well is not the well of cand_win" % path)
        if np.any(z["contaminated"][win]):
            raise LC.LookRefuse("%s: a candidate comes from a contaminated window" % path)
        if not np.array_equal(z["cand_u"], z["draws"][win, drw]):
            raise LC.LookRefuse("%s: cand_u is not draws[cand_win, cand_draw]" % path)
    wells = {}
    for w in np.unique(z["well"]):
        sel = z["well"] == w
        for key in ("cls", "batch"):
            if np.unique(z[key][sel]).size != 1:
                raise LC.LookRefuse("%s: well %d has more than one %s" % (path, int(w), key))
        rows = np.flatnonzero(sel & ok)
        cw = z["cand_well"] == w
        if rows.size and not np.any(cw):
            raise LC.LookRefuse("%s: well %d has clean windows but no candidate" % (path, int(w)))
        if np.any(cw) and not np.all(z["cand_nwin"][cw] == rows.size):
            raise LC.LookRefuse("%s: well %d: cand_nwin %s, but %d clean window(s)"
                                % (path, int(w), np.unique(z["cand_nwin"][cw]).tolist(),
                                   rows.size))
        wells[int(w)] = (int(z["cls"][sel][0]), int(z["batch"][sel][0]), rows)
    return wells


def load_shards(cfg):
    """[(npz arrays, json, {well: (cls, batch, I_w rows)}, provenance)] of
    shards 0..n_shards-1; LC.LookRefuse on a missing shard, a disagreement
    on AGREE, or a well in two shards."""
    out = []
    for k in range(int(cfg["n_shards"])):
        npz_path, js_path = LC.sample_paths(cfg, k)
        z, js = _load_shard(npz_path, js_path, k)
        if js["n_shards"] != cfg["n_shards"]:
            raise LC.LookRefuse("%s: n_shards %r, the look config's %r"
                                % (js_path, js["n_shards"], cfg["n_shards"]))
        if out:
            js0, path0 = out[0][1], out[0][3]["json"]
            for key in AGREE:
                if js[key] != js0[key]:
                    raise LC.LookRefuse("%s and %s disagree on %s (%r, %r)"
                                        % (js_path, path0, key, js[key], js0[key]))
        wells = _check_shard(z, js, npz_path)
        prov = {"shard": k, "npz": npz_path, "npz_sha256": _sha256(npz_path),
                "json": js_path, "json_sha256": _sha256(js_path),
                "config_sha256": js.get("config_sha256")}
        out.append((z, js, wells, prov))
    seen = {}
    for _z, _js, wells, prov in out:
        for w in wells:
            if w in seen:
                raise LC.LookRefuse("well %d is in shards %d and %d" % (w, seen[w], prov["shard"]))
            seen[w] = prov["shard"]
    return out


# ---------------------------------------------------------------- the tables

def _unit_tag(unit):
    return re.sub(r"[^A-Za-z0-9]", "_", unit)


def _cell(x):
    if isinstance(x, (bool, np.bool_)):
        return str(bool(x))
    if isinstance(x, (int, np.integer)):
        return str(int(x))
    if isinstance(x, (float, np.floating)):
        return repr(float(x))
    return str(x)


def _csv_text(columns, rows):
    buf = io.StringIO()
    wr = csv.writer(buf, lineterminator="\n")
    wr.writerow(columns)
    for r in rows:
        wr.writerow([_cell(x) for x in r])
    return buf.getvalue()


def _jsonable(x):
    if isinstance(x, (bool, np.bool_)):
        return bool(x)
    if isinstance(x, (int, np.integer)):
        return int(x)
    if isinstance(x, (float, np.floating)):
        return float(x)
    return x


def _strict(obj):
    """obj with every non-finite float replaced by None (amendment 3, F3:
    the json is strict JSON, a non-finite number written as null)."""
    if isinstance(obj, dict):
        return dict((k, _strict(v)) for k, v in obj.items())
    if isinstance(obj, (list, tuple)):
        return [_strict(v) for v in obj]
    if isinstance(obj, (float, np.floating)):
        v = float(obj)
        return v if np.isfinite(v) else None
    return obj


def _strict_json_text(obj):
    """obj as strict JSON text in look_common's layout (indent 1, sorted
    keys, final newline); allow_nan=False, so a non-finite number left over
    raises ValueError instead of being written as NaN / Infinity."""
    return json.dumps(obj, indent=1, sort_keys=True, allow_nan=False) + "\n"


def run(look_path, control_cls, log=print):
    """Reads the shards, checks the ANN files, selects, writes the outputs;
    returns the json dict. LC.LookRefuse on a refusal, nothing written."""
    cfg = LC.load(look_path)
    control_cls = int(control_cls)
    shards = load_shards(cfg)
    classes = sorted(set(int(c) for z, _js, _w, _p in shards for c in np.unique(z["cls"])))
    if control_cls not in classes:
        raise LC.LookRefuse("--control-cls %d is the class of no window of the shards "
                            "(classes %s)" % (control_cls, classes))
    js0 = shards[0][1]
    axes = js0["axes"]
    if not isinstance(axes, dict) or axes.get("bounds") is None or not axes.get("names"):
        raise LC.LookRefuse("the shards carry no axis names and bounds (axes = %r)" % (axes,))
    names = [str(s) for s in axes["names"]]
    bounds = np.asarray(axes["bounds"], dtype=np.float64)
    p = int(js0["p"])
    if len(names) != p:
        raise LC.LookRefuse("the shards' axes name %d axes, p = %d" % (len(names), p))
    manifests, iters = ann_files(cfg["ann"]["campaign_root"], int(cfg["ann"]["n_iter_files"]))
    ann = ann_columns(manifests, iters, names, bounds, pooled=pooled_campaigns(cfg))
    if len(iters) < int(cfg["ann"]["n_iter_files"]):
        log("  %d iteration file(s) found, fewer than ann.n_iter_files %d"
            % (len(iters), cfg["ann"]["n_iter_files"]))
    log_mask, units, n_dims = ann["log_mask"], ann["units"], ann["n_dims"]
    columns = (list(BASE_COLUMNS) + ["u_" + nm for nm in names]
               + ["%s_%s" % (nm, _unit_tag(un)) for nm, un in zip(names, units)]
               + ["theta37_%d" % i for i in range(n_dims)]
               + ["params37_%d" % i for i in range(n_dims)])
    if len(set(columns)) != len(columns):
        raise LC.LookRefuse("the CSV's column names are not distinct: %s" % columns)

    # selection, per shard (a well is in one shard only); non-finite log
    # densities are left out of (E3)-(E4) and counted (amendment 2, D-254)
    per_well, empty, no_J, no_S = [], [], [], []
    nonfinite_logq = nonfinite_joint = 0
    for z, _js, wells, _prov in shards:
        nonfinite_logq += int(np.count_nonzero(~np.isfinite(z["logq_draws"][~z["contaminated"]])))
        nonfinite_joint += int(np.count_nonzero(~np.isfinite(z["cand_joint"])))
        sel_J = select_J(z["cand_well"], z["cand_joint"])
        sel_S = select_S(z["well"], z["contaminated"], z["logq_draws"])
        for w in sorted(wells):
            cls, batch, rows = wells[w]
            if rows.size == 0:
                empty.append(w)
                continue
            picks = []
            if w in sel_J:
                jc = sel_J[w]
                picks.append(("J", jc, int(z["cand_win"][jc]), int(z["cand_draw"][jc])))
            else:
                no_J.append(w)
            if w in sel_S:
                iS, dS = sel_S[w]
                hit = np.flatnonzero((z["cand_win"] == iS) & (z["cand_draw"] == dS))
                if hit.size != 1:
                    raise LC.LookRefuse("well %d: S (window %d, draw %d) is not one candidate of "
                                        "its shard (%d match)" % (w, iS, dS, hit.size))
                picks.append(("S", int(hit[0]), iS, dS))
            else:
                no_S.append(w)
            per_well.append((w, cls, batch, rows, z, picks))
    per_well.sort(key=lambda r: r[0])
    no_J, no_S = sorted(no_J), sorted(no_S)

    # the rows of the two tables
    sets, wrows, outside = [], [], []
    for w, cls, batch, rows, z, picks in per_well:
        cond = "control" if cls == control_cls else "DUP"
        rel = CONTROL_FLAG if cls == control_cls else "ok"
        nwin = int(rows.size)
        phys = {}
        for kind, c, win, drw in picks:
            u = z["draws"][win, drw].astype(np.float64)
            t = to_coord(u, bounds)                                   # (E5)
            v = to_physical(t, log_mask)                              # (E6)
            th37, pa37 = vectors37(t, names, ann)                     # (E7)
            joint = float(z["cand_joint"][c])
            sets.append(["w%d_%s" % (w, kind), kind, w, cls, cond, rel, batch, nwin,
                         int(z["rows"][win]), int(z["subregion"][win]),
                         int(z["window_idx"][win]), int(z["cand_rank"][c]),
                         float(z["logq_draws"][win, drw]), joint, joint / nwin]
                        + u.tolist() + v.tolist() + th37.tolist() + pa37.tolist())
            phys[kind] = v
            if not np.all((u > 0.0) & (u < 1.0)):
                outside.append("w%d_%s" % (w, kind))
        pooled = z["draws"][rows].reshape(-1, p).astype(np.float64)              # (E8)
        uq = np.quantile(pooled, QUANTILES, axis=0, method=QUANTILE_METHOD)      # (3, p)
        vq = to_physical(to_coord(uq, bounds), log_mask)
        for k, nm in enumerate(names):
            # an empty cell for a missing vector (amendment 2)
            wrows.append([w, cls, cond, batch, nm, units[k], nwin, int(pooled.shape[0]),
                          float(vq[0, k]), float(vq[1, k]), float(vq[2, k]),
                          float(uq[0, k]), float(uq[1, k]), float(uq[2, k])]
                         + [float(phys[kd][k]) if kd in phys else "" for kd in ("J", "S")])

    if empty:
        log("  well(s) without a clean window (no set, no summary): %s" % sorted(empty))
    if nonfinite_logq or nonfinite_joint or no_J or no_S:
        log("  WARNING: %d non-finite logq_draws value(s) of clean windows and %d non-finite "
            "cand_joint value(s) left out of (E3)-(E4); well(s) without J: %s; without S: %s"
            % (nonfinite_logq, nonfinite_joint, no_J, no_S))
    with_sets = [r for r in per_well if r[5]]
    n_wells = len(with_sets)
    n_control = sum(1 for r in with_sets if r[1] == control_cls)
    if n_control == 0:
        log("  WARNING: no set of class %d (--control-cls): its windows are contaminated or "
            "its densities not finite" % control_cls)
    if outside:
        log("  WARNING: %d set(s) outside the open unit box, mapped as they are: %s"
            % (len(outside), outside))

    out_dir = LC.paths(cfg)["ann"]
    # strict JSON, a non-finite number as null (amendment 3, F3); the CSVs keep
    # repr(float(x)) ('nan', 'inf', '-inf')
    doc = _strict({"schema": SCHEMA, "columns": columns,
           "rows": [dict(zip(columns, [_jsonable(x) for x in r])) for r in sets],
           "axes": {"names": names, "bounds": bounds.tolist()},
           "units": list(units), "log_axes": [nm for nm, m in zip(names, log_mask) if m],
           "cols": dict(ann["cols"]),
           "s": dict((nm, None if nm == CONN else float(ann["s"][k]))
                     for k, nm in enumerate(names)),
           "n_dims": n_dims, "campaign_root": cfg["ann"]["campaign_root"],
           "manifests": ann["files_read"]["manifests"],
           "iter_files": ann["files_read"]["iter_files"],
           "control_cls": control_cls, "coordinate_note": COORD_NOTE,
           "shards": [prov for _z, _js, _w, prov in shards],
           "ensemble": js0["ensemble"], "bank": js0["bank"],
           "look_config": cfg["_path"], "quantiles": list(QUANTILES),
           "quantile_method": QUANTILE_METHOD, "wells_without_windows": sorted(empty),
           "wells_without_J": no_J, "wells_without_S": no_S,
           "nonfinite_logq": nonfinite_logq, "nonfinite_joint": nonfinite_joint,
           "outside_unit_box": outside,
           "files": {"sets_csv": os.path.join(out_dir, SETS_CSV),
                     "wells_csv": os.path.join(out_dir, WELLS_CSV)}})
    text = _strict_json_text(doc)          # before any file is written
    LC.write_text_atomic(os.path.join(out_dir, SETS_CSV), _csv_text(columns, sets))
    LC.write_text_atomic(os.path.join(out_dir, WELLS_CSV), _csv_text(WELL_COLUMNS, wrows))
    LC.write_text_atomic(os.path.join(out_dir, SETS_JSON), text)
    log("LOOK VECTORS OK: %d set(s) of %d well(s) (%d control, flagged), %d-D vectors from %d "
        "iteration file(s)" % (len(sets), n_wells, n_control, n_dims, len(iters)))
    return doc


def main(argv=None):
    """The command line; returns the exit code (0, 2 or 3)."""
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--look-config", required=True, help="look_config.json")
    ap.add_argument("--control-cls", required=True, type=int,
                    help="the bank's cls of the control wells")
    ap.add_argument("--config", default=None, help="accepted and ignored")
    ap.add_argument("--eval-config", default=None, help="accepted and ignored")
    try:
        args = ap.parse_args(argv)
    except SystemExit as exc:
        return LC.EXIT_ARGS if exc.code else 0
    try:
        run(args.look_config, args.control_cls, log=lambda t: print(t, flush=True))
    except LC.LookRefuse as exc:
        print("REFUSE: %s" % exc, flush=True)
        return LC.EXIT_REFUSE
    return 0


if __name__ == "__main__":
    sys.exit(main())
