#!/usr/bin/env python3
"""Block N4 of specs/POSTERIOR_CHECKS.md (D-285): the cross-conditionals of
a target node A at reference points drawn from a reference node B, sec. 2.6
(X1)-(X5), with the product posterior (D2) of each node.

    python3 pc_cross.py --config <pipeline config> --eval-config <rec eval
        config> --checks <checks.json> (--pair A B | --all) [--ncpus N]

(A, B) must be one of the configuration's `pairs`, in that order; --all
runs every pair, the members loaded once. Reads block N1's node files of A
and B (pc_common.read_node). Writes <out_root>/cross/cross_<slugA>__vs__
<slugB>.npz, .csv and .json (the json last); pass line PC CROSS OK: ... .
Exit 2 on the arguments, 3 on a refusal (REFUSE: <why>, nothing written).

    (X1) theta^(s) = pc_common.reference_points(node B, cross.n_ref,
         cross.seed)
    (X2) for each axis k and s, the 1-D conditionals c^A_{s,k}, c^B_{s,k} on
         the G_1 midpoints (pc_common.grid), from pi_A and pi_B
         (pc_model.node_logdensity on x of each node's `rows`)
    (X3) their means, standard deviations, delta = mu^A - mu^B, and W1 by
         scipy.stats.wasserstein_distance(g, g, c^A, c^B)
    (X4) over s: mean and sd (ddof 1) of delta, share of delta > 0, mean of
         W1, the averaged curves; an (s, k) with no finite density in A or in
         B left out (NaN in every per-(s, k) array) and counted
    (X5) a_s = log pi_A(theta^(s)) / |I_A|; e_s = sum of A's wbar over the
         pool points with J_A(c) / |I_A| <= a_s

All on the unit box; log densities in nats; sums in float64. The CSVs write
floats as repr(float(x)) ('nan' for NaN) and booleans as True / False; the
json is strict JSON (a non-finite number written as null).

Pure ASCII, LF only; Python 3.8 syntax.
"""

import argparse
import csv
import io
import json
import math
import os
import sys
import time

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import numpy as np  # noqa: E402
from scipy.stats import wasserstein_distance  # noqa: E402

import pc_common as PC  # noqa: E402
import pc_model as PM  # noqa: E402  (torch; runs the evaluation's imports)

import config as C  # noqa: E402  (the pipeline's, put on the path by eval_imports)
import ev_plan  # noqa: E402
import ev_rec_config  # noqa: E402

SCHEMA = "posterior_checks_cross/1"
EXIT_ARGS, EXIT_REFUSE = PC.EXIT_ARGS, PC.EXIT_REFUSE
SUPPORT_LOW = 0.01            # (X5): "the share of s with e_s < 0.01"

# the json's keys (Block N4, ".json (last)")
JSON_KEYS = ("schema", "a", "b", "S", "grid_1d", "seed", "p", "n_used_a", "n_used_b", "M",
             "evaluations", "left_out", "support_mean", "support_min",
             "support_share_below_0.01", "ess_a", "ess_b", "reliable", "axes", "node_files",
             "checks", "seconds", "ncpus")


# ---------------------------------------------------------------- pure functions

def conditional_1d(logc, g):
    """(C6)/(X2): the 1-D conditional on the grid g (G1,) from its
    unnormalised log density logc (G1,): masses (G1,) float64 proportional
    to exp(logc), a non-finite value counting as mass 0, summing to 1; its
    mean sum_a c[a] g_a and standard deviation sqrt(sum_a c[a] (g_a -
    mean)^2). (nan, nan, None) when no grid point has a finite density."""
    logc = np.asarray(logc, dtype=np.float64)
    g = np.asarray(g, dtype=np.float64)
    if logc.shape != g.shape or logc.ndim != 1:
        raise ValueError("logc %s and g %s must be the same (G1,)" % (logc.shape, g.shape))
    # Custom: the moments of a discrete distribution on the grid (two sums).
    # Checked: numpy.average (the same sums, no gain), scipy.stats.rv_discrete
    # (heavier; nothing gained).
    try:
        c = PC.normalised(logc)              # exp(logc - max), non-finite -> 0, / sum
    except ValueError:
        return float("nan"), float("nan"), None
    mean = float(np.sum(c * g))
    var = float(np.sum(c * (g - mean) ** 2))
    return mean, math.sqrt(max(var, 0.0)), c


def axis_points(theta, k, g):
    """(G1, p) float64: theta (p,) repeated, with u_k = g_a in row a ((X2),
    as (C6))."""
    theta = np.asarray(theta, dtype=np.float64)
    g = np.asarray(g, dtype=np.float64)
    U = np.repeat(theta[None, :], g.size, axis=0)
    U[:, int(k)] = g
    return U


# (X5), amendment 1: relative width of the tie band at the reference point
SUPPORT_TIE = 1e-5


def support(a_s, joint_over_n, w):
    """(X5): e_s = sum over pool points c with joint_over_n[c] <= a_s of
    w[c]; w (N,) the node's normalised weights wbar (sum 1), joint_over_n
    (N,) J(c) / |I|. A non-finite joint_over_n compares as itself (-inf
    counts when a_s >= -inf; NaN never counts); NaN when a_s is NaN. In
    [0, 1]."""
    a_s = float(a_s)
    if math.isnan(a_s):
        return float("nan")
    j = np.asarray(joint_over_n, dtype=np.float64)
    w = np.asarray(w, dtype=np.float64)
    if j.shape != w.shape or j.ndim != 1:
        raise ValueError("joint_over_n %s and w %s must be the same (N,)" % (j.shape, w.shape))
    # Custom: (X5) is a masked sum. Checked: no library estimator of this share.
    # amendment 1: a tie band, so that a reference point that is one of the
    # node's own pool points (B's windows containing A's) always counts itself:
    # the stored joint is float32 and batching moves a density by about 1e-6 nats
    with np.errstate(invalid="ignore"):
        sel = j <= a_s + SUPPORT_TIE * (1.0 + abs(a_s))
    return float(np.sum(w[sel]))


def summarise(mean_a, mean_b, w1, mass_a, mass_b):
    """(X4) over s, axis by axis. mean_a, mean_b, w1 (S, p) with NaN on the
    left-out (s, k); mass_a, mass_b (S, p, G1) likewise. Returns a dict of
    (p,) float64 arrays: n_s (int64, the (s, k) kept), delta_mean, delta_sd
    (ddof 1; NaN for n_s < 2), share_positive (share of the kept s with
    delta > 0), w1_mean, mean_a, mean_b (the means over the kept s of mu^A,
    mu^B), and curve_a, curve_b (p, G1) (cbar, the mean of the kept
    conditionals); NaN where n_s = 0."""
    mean_a = np.asarray(mean_a, dtype=np.float64)
    mean_b = np.asarray(mean_b, dtype=np.float64)
    w1 = np.asarray(w1, dtype=np.float64)
    mass_a = np.asarray(mass_a, dtype=np.float64)
    mass_b = np.asarray(mass_b, dtype=np.float64)
    S, p = mean_a.shape
    G1 = mass_a.shape[2]
    keep = np.isfinite(mean_a) & np.isfinite(mean_b)
    delta = mean_a - mean_b                                              # (X3)
    out = {"n_s": keep.sum(axis=0).astype(np.int64)}
    for name in ("delta_mean", "delta_sd", "share_positive", "w1_mean", "mean_a", "mean_b"):
        out[name] = np.full(p, np.nan)
    out["curve_a"] = np.full((p, G1), np.nan)
    out["curve_b"] = np.full((p, G1), np.nan)
    for k in range(p):
        s_k = keep[:, k]
        n = int(s_k.sum())
        if n == 0:
            continue
        d = delta[s_k, k]
        out["delta_mean"][k] = float(np.mean(d))                          # (X4)
        out["delta_sd"][k] = float(np.std(d, ddof=1)) if n >= 2 else np.nan
        out["share_positive"][k] = float(np.mean(d > 0))
        out["w1_mean"][k] = float(np.mean(w1[s_k, k]))
        out["mean_a"][k] = float(np.mean(mean_a[s_k, k]))
        out["mean_b"][k] = float(np.mean(mean_b[s_k, k]))
        out["curve_a"][k] = np.mean(mass_a[s_k, k, :], axis=0)            # cbar^A_k
        out["curve_b"][k] = np.mean(mass_b[s_k, k, :], axis=0)            # cbar^B_k
    return out


def cross_arrays(logc_a, logc_b, g):
    """(X2)-(X3) for every (s, k): logc_a, logc_b (S, p, G1) the
    unnormalised log densities of pi_A and pi_B on the axis points. Returns
    a dict of (S, p) float64 arrays mean_a, mean_b, sd_a, sd_b, delta, w1
    (NaN on a left-out (s, k): no finite density in A or in B) and mass_a,
    mass_b (S, p, G1) float64 (NaN there too), and left_out (int)."""
    logc_a = np.asarray(logc_a, dtype=np.float64)
    logc_b = np.asarray(logc_b, dtype=np.float64)
    S, p, G1 = logc_a.shape
    out = dict((k, np.full((S, p), np.nan))
               for k in ("mean_a", "mean_b", "sd_a", "sd_b", "delta", "w1"))
    out["mass_a"] = np.full((S, p, G1), np.nan)
    out["mass_b"] = np.full((S, p, G1), np.nan)
    left = 0
    for s in range(S):
        for k in range(p):
            ma, sa, ca = conditional_1d(logc_a[s, k], g)
            mb, sb, cb = conditional_1d(logc_b[s, k], g)
            if ca is None or cb is None:
                left += 1                                                # (X4) left out
                continue
            out["mean_a"][s, k], out["sd_a"][s, k], out["mass_a"][s, k] = ma, sa, ca
            out["mean_b"][s, k], out["sd_b"][s, k], out["mass_b"][s, k] = mb, sb, cb
            out["delta"][s, k] = ma - mb                                 # (X3)
            out["w1"][s, k] = wasserstein_distance(g, g, ca, cb)          # (X3)
    out["left_out"] = left
    return out


# ---------------------------------------------------------------- helpers

def cross_paths(cfg, a, b):
    """(npz, csv, json) of this block's files of the pair (A, B)."""
    base = os.path.join(PC.paths(cfg)["cross"],
                        "cross_%s__vs__%s" % (PC.slug(a), PC.slug(b)))
    return base + ".npz", base + ".csv", base + ".json"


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


def _strict(obj):
    """obj with numpy scalars made plain and every non-finite float None."""
    if isinstance(obj, dict):
        return dict((str(k), _strict(v)) for k, v in obj.items())
    if isinstance(obj, (list, tuple)):
        return [_strict(v) for v in obj]
    if isinstance(obj, np.ndarray):
        return _strict(obj.tolist())
    if isinstance(obj, (bool, np.bool_)):
        return bool(obj)
    if isinstance(obj, (int, np.integer)):
        return int(obj)
    if isinstance(obj, (float, np.floating)):
        v = float(obj)
        return v if math.isfinite(v) else None
    return obj


def _strict_json_text(obj):
    return json.dumps(_strict(obj), indent=1, sort_keys=True, allow_nan=False) + "\n"


def _densities(models, x, U, batch, max_points):
    """(n_pts,) float64 node_logdensity at U, in calls of at most
    max_points points."""
    out = np.empty(U.shape[0], dtype=np.float64)
    for c0 in range(0, U.shape[0], int(max_points)):
        c1 = min(U.shape[0], c0 + int(max_points))
        out[c0:c1] = PM.node_logdensity(models, x, U[c0:c1], batch, max_points)   # (D2)
    return out


def _check_node(label, arr, js, W, ctx, p):
    """The node file belongs to this configuration: its rows are the used
    windows of the label in the look, M and p match. PCRefuse otherwise."""
    _pos, used = PC.node_windows(W, label)
    rows = np.asarray(arr["rows"], dtype=np.int64)
    if rows.size == 0:
        raise PC.PCRefuse("node %s: the node file has no used window" % label)
    if not np.array_equal(rows, np.asarray(W["rows"][used], dtype=np.int64)):
        raise PC.PCRefuse("node %s: the node file's rows are not the node's used windows in "
                          "this look (a stale node file? run pc_nodes.py again)" % label)
    if js.get("M") != ctx["M"] or arr["pool_u"].shape[1] != p:
        raise PC.PCRefuse("node %s: the node file has M %r, p %d; this run M %d, p %d"
                          % (label, js.get("M"), arr["pool_u"].shape[1], ctx["M"], p))
    return rows


# ---------------------------------------------------------------- the job

def check_pair(cfg, a, b):
    """PCRefuse unless [a, b] is one of the configuration's pairs, in that
    order."""
    if [a, b] not in cfg["pairs"]:
        rev = (" (the reversed pair [%s, %s] is configured; A is the target)" % (b, a)
               if [b, a] in cfg["pairs"] else "")
        raise PC.PCRefuse("pair [%s, %s] is not one of the configuration's pairs%s"
                          % (a, b, rev))


def _compute(cfg, a, b, W, ctx, log):
    """Steps of Block N4; returns (arrays, csv text, provenance without
    `seconds`). Writes nothing."""
    check_pair(cfg, a, b)
    node_a, js_a = PC.read_node(cfg, a)
    node_b, js_b = PC.read_node(cfg, b)
    ax = PC.axes(cfg, W["js"])
    p = len(ax["names"])
    for lab, js in ((a, js_a), (b, js_b)):
        jn = (js.get("axes") or {}).get("names")
        if jn is not None and list(jn) != list(ax["names"]):
            raise PC.PCRefuse("node %s: its axes %s are not the look's %s"
                              % (lab, jn, ax["names"]))
    rows_a = _check_node(a, node_a, js_a, W, ctx, p)
    rows_b = _check_node(b, node_b, js_b, W, ctx, p)
    n_a, n_b, M = int(rows_a.size), int(rows_b.size), int(ctx["M"])
    xc = cfg["cross"]
    S, G1, seed = int(xc["n_ref"]), int(xc["grid_1d"]), int(xc["seed"])
    g = PC.grid(G1)

    # (X1) the fixed points from B's product posterior
    try:
        ref_idx, ref_u = PC.reference_points(node_b, S, seed)
    except ValueError as exc:
        raise PC.PCRefuse("node %s: no finite weight to draw reference points from (%s)"
                          % (b, exc))
    # (X2) the axis points, row (s * p + k) * G1 + a
    U = np.concatenate([axis_points(ref_u[s], k, g) for s in range(S) for k in range(p)],
                       axis=0)
    n_pts = int(U.shape[0])
    evaluations = (n_pts + S) * n_a * M + n_pts * n_b * M
    log("pair %s | %s: S %d, p %d, grid %d: %d point(s) under %d window(s) of A (and the %d "
        "reference point(s)), %d under %d of B, M %d: %d density evaluation(s)"
        % (a, b, S, p, G1, n_pts, n_a, S, n_pts, n_b, M, evaluations))
    x_a = np.ascontiguousarray(ctx["x"][rows_a])
    x_b = np.ascontiguousarray(ctx["x"][rows_b])
    UA = np.concatenate([U, ref_u], axis=0)
    dA = _densities(ctx["models"], x_a, UA, ctx["batch"], cfg["max_points"])
    dB = _densities(ctx["models"], x_b, U, ctx["batch"], cfg["max_points"])
    logc_a = dA[:n_pts].reshape(S, p, G1)
    logc_b = dB.reshape(S, p, G1)
    logdens_a = dA[n_pts:]                                              # log pi_A(theta^(s))

    # (X3), (X4)
    X = cross_arrays(logc_a, logc_b, g)
    sm = summarise(X["mean_a"], X["mean_b"], X["w1"], X["mass_a"], X["mass_b"])

    # (X5) the support of A at the reference points
    wbar_a = PC.normalised(node_a["logw"])
    jA = np.asarray(node_a["joint"], dtype=np.float64) / n_a
    a_s = logdens_a / n_a
    e = np.array([support(a_s[s], jA, wbar_a) for s in range(S)], dtype=np.float64)
    fin = np.isfinite(e)
    sup_mean = float(np.mean(e[fin])) if fin.any() else float("nan")
    sup_min = float(np.min(e[fin])) if fin.any() else float("nan")
    sup_low = float(np.mean(e[fin] < SUPPORT_LOW)) if fin.any() else float("nan")
    if X["left_out"]:
        log("  %d (s, k) slice(s) of %d left out (no finite density in A or in B)"
            % (X["left_out"], S * p))
    if np.any(~fin):
        log("  WARNING: %d reference point(s) with an undefined support (NaN density under A)"
            % int(np.sum(~fin)))

    f32 = np.float32
    arrays = {"ref_idx": np.asarray(ref_idx, dtype=np.int64),
              "ref_u": np.asarray(ref_u, dtype=np.float64),
              "mean_a": X["mean_a"].astype(f32), "mean_b": X["mean_b"].astype(f32),
              "sd_a": X["sd_a"].astype(f32), "sd_b": X["sd_b"].astype(f32),
              "delta": X["delta"].astype(f32), "w1": X["w1"].astype(f32),
              "curve_a": sm["curve_a"].astype(f32), "curve_b": sm["curve_b"].astype(f32),
              "grid": g, "support": e.astype(f32), "logdens_a": a_s.astype(f32)}     # a_s of (X5), amendment 2

    # the CSV: one row per axis
    has_t = ax["bounds"] is not None
    has_v = ax["log_mask"] is not None
    cols = ["axis", "n_s", "delta_mean_u", "delta_sd_u", "share_positive", "w1_mean_u",
            "mean_a_u", "mean_b_u"]
    if has_t:
        cols += ["delta_mean_t", "mean_a_t", "mean_b_t"]
    if has_v:
        cols += ["mean_a_v", "mean_b_v", "unit"]
    rows = []
    for k in range(p):
        r = [ax["names"][k], int(sm["n_s"][k]), sm["delta_mean"][k], sm["delta_sd"][k],
             sm["share_positive"][k], sm["w1_mean"][k], sm["mean_a"][k], sm["mean_b"][k]]
        if has_t:
            lo, hi = ax["bounds"][k]
            mat = float(PC.to_bank(sm["mean_a"][k], ax["bounds"][k]))
            mbt = float(PC.to_bank(sm["mean_b"][k], ax["bounds"][k]))
            r += [float(sm["delta_mean"][k] * (hi - lo)), mat, mbt]      # (M7): affine map
            if has_v:
                lm = bool(ax["log_mask"][k])
                r += [float(PC.to_physical(mat, lm)), float(PC.to_physical(mbt, lm)),
                      ax["units"][k]]
        rows.append(r)
    text_csv = _csv_text(cols, rows)

    names = ax["names"]
    axes_doc = {"names": names,
                "bounds": None if ax["bounds"] is None else ax["bounds"].tolist(),
                "log_axes": None if ax["log_mask"] is None
                else [nm for nm, m in zip(names, ax["log_mask"]) if m],
                "units": None if ax["units"] is None else list(ax["units"])}
    files = {}
    for role, lab in (("a", a), ("b", b)):
        npz, jsp = PC.node_paths(cfg, lab)
        files[role] = {"label": lab, "npz": npz, "npz_sha256": PC.sha256(npz), "json": jsp,
                       "json_sha256": PC.sha256(jsp)}
    prov = {"schema": SCHEMA, "a": a, "b": b, "S": S, "grid_1d": G1, "seed": seed, "p": p,
            "n_used_a": n_a, "n_used_b": n_b, "M": M, "evaluations": int(evaluations),
            "left_out": int(X["left_out"]), "support_mean": sup_mean, "support_min": sup_min,
            "support_share_below_0.01": sup_low, "ess_a": js_a.get("ess"),
            "ess_b": js_b.get("ess"),
            "reliable": bool(js_a.get("reliable") is True and js_b.get("reliable") is True),
            "axes": axes_doc, "node_files": files, "checks": cfg["_path"], "seconds": None,
            "ncpus": ctx["ncpus"]}
    return arrays, text_csv, prov


def _refusing(fn, *args):
    """fn(*args), the evaluation's refusals turned into PC.PCRefuse."""
    try:
        return fn(*args)
    except (ev_plan.RefuseError, ev_rec_config.RecEvalConfigError, C.ConfigError) as exc:
        raise PC.PCRefuse(str(exc))
    except ValueError as exc:
        if type(exc).__name__ != "ContractError":
            raise
        raise PC.PCRefuse("the bank breaks its contract: %s" % exc)


def _setup(cfg, cfg_path, ecfg_path, ncpus, ctx, W):
    """The windows and the context, unless given."""
    if W is None:
        W = _refusing(PC.windows, cfg, ecfg_path)
    if ctx is None:
        ctx = _refusing(PM.context, cfg, cfg_path, ecfg_path, W, ncpus)
    return cfg, ctx, W


def run(cfg_path, ecfg_path, checks_path, a, b, ncpus=None, log=print, ctx=None, W=None):
    """The cross-conditionals of the pair (A = a, B = b) per the Block N4
    entry; returns the provenance dict written to the json. `ctx`, `W`
    reuse a loaded context and windows. PC.PCRefuse on a refusal, nothing
    written."""
    t0 = time.time()
    cfg = PC.load(checks_path)
    check_pair(cfg, a, b)                             # before the members are loaded
    PC.read_node(cfg, a)
    PC.read_node(cfg, b)
    cfg, ctx, W = _setup(cfg, cfg_path, ecfg_path, ncpus, ctx, W)
    arrays, text_csv, prov = _refusing(_compute, cfg, a, b, W, ctx, log)
    npz, csv_path, js = cross_paths(cfg, a, b)
    prov["seconds"] = round(time.time() - t0, 3)
    text_js = _strict_json_text(prov)                 # before any file is written
    PC.write_npz_atomic(npz, arrays)
    PC.write_text_atomic(csv_path, text_csv)
    PC.write_text_atomic(js, text_js)
    smin = prov["support_min"]
    log("PC CROSS OK: %s | %s: S %d, grid %d, support min %s, %d slice(s) left out, %.1f s"
        % (a, b, prov["S"], prov["grid_1d"], "nan" if smin is None or not math.isfinite(smin)
           else "%.3g" % smin, prov["left_out"], time.time() - t0))
    return prov


def run_all(cfg_path, ecfg_path, checks_path, ncpus=None, log=print):
    """Every pair of the configuration, the members loaded once; returns the
    list of provenance dicts."""
    cfg = PC.load(checks_path)
    if not cfg["pairs"]:
        raise PC.PCRefuse("--all: the configuration has no pairs")
    for pr in cfg["pairs"]:
        PC.read_node(cfg, pr[0])
        PC.read_node(cfg, pr[1])
    cfg, ctx, W = _setup(cfg, cfg_path, ecfg_path, ncpus, None, None)
    return [run(cfg_path, ecfg_path, checks_path, pr[0], pr[1], ncpus=ncpus, log=log,
                ctx=ctx, W=W) for pr in cfg["pairs"]]


def main(argv=None):
    """The command line; returns the exit code (0, 2 or 3)."""
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", required=True, help="the pipeline's project file (<tag>.json)")
    ap.add_argument("--eval-config", required=True,
                    help="the recorded evaluation's file (<tag>_rec_eval.json)")
    ap.add_argument("--checks", required=True, help="the checks configuration (checks.json)")
    which = ap.add_mutually_exclusive_group(required=True)
    which.add_argument("--pair", nargs=2, metavar=("A", "B"), default=None,
                       help="target A and reference B, a pair of the configuration")
    which.add_argument("--all", action="store_true", help="every pair of the configuration")
    ap.add_argument("--ncpus", type=int, default=None, help="default: the eval config's ncpus")
    try:
        args = ap.parse_args(argv)
    except SystemExit as exc:
        return EXIT_ARGS if exc.code else 0
    say = lambda t: print(t, flush=True)  # noqa: E731
    try:
        if args.all:
            run_all(args.config, args.eval_config, args.checks, ncpus=args.ncpus, log=say)
        else:
            run(args.config, args.eval_config, args.checks, args.pair[0], args.pair[1],
                ncpus=args.ncpus, log=say)
    except PC.PCRefuse as exc:
        print("REFUSE: %s" % exc, flush=True)
        return EXIT_REFUSE
    return 0


if __name__ == "__main__":
    sys.exit(main())
