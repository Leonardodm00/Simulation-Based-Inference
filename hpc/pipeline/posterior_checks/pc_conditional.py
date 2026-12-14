#!/usr/bin/env python3
"""Block N3 of specs/POSTERIOR_CHECKS.md (D-285): the conditional
correlations of a node's product posterior, sec. 2.5 (C1)-(C7), after
Goncalves et al. 2020 (eLife 9:e56261), "Identifying conditional
correlations".

    python3 pc_conditional.py --config <pipeline config> --eval-config <rec
        eval config> --checks <checks.json> (--node LABEL | --all)
        [--ncpus N]

For a node n (a label of the checks configuration's `nodes`, whose node
file block N1 wrote): S fixed points theta^(s) drawn from the node's product
posterior (C1); for every pair (j, k), j < k, the G x G slice of log pi_n
through theta^(s) on the cell midpoints (C2) and its Pearson correlation
(C3), averaged over s (C4); the weighted marginal correlation of the node's
pool (C5); the 1-D conditionals of every axis on G_1 midpoints (C6); and,
with conditional.member_repeat, (C1)-(C4) member by member (C7).

Writes <out_root>/conditional/cond_<slug>.npz, .csv and .json (the json
last); pass line PC CONDITIONAL OK: ... . Exit 2 on the arguments, 3 on a
refusal (REFUSE: <why>, nothing written).

The densities come from pc_model.node_logdensity ((D2), (D3)) on the bank's
x of the node's `rows`; everything here is on the unit box, log densities in
nats, sums and statistics in float64.

Pure ASCII, LF only; Python 3.8 syntax.
"""

import argparse
import csv
import io
import math
import os
import sys
import time

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import numpy as np  # noqa: E402

import pc_common as PC  # noqa: E402
import pc_model as PM  # noqa: E402  (puts the evaluation and the first look on the path)
import look_hier_terms  # noqa: E402  (the first look's _refusing: evaluation errors -> refusal)

SCHEMA = "posterior_checks_conditional/1"
EXIT_ARGS, EXIT_REFUSE = PC.EXIT_ARGS, PC.EXIT_REFUSE

# the json's keys (Block N3, ".json (last)")
JSON_KEYS = ("schema", "label", "S", "grid", "grid_1d", "seed", "member_repeat", "p", "n_used",
             "M", "evaluations", "nan_slices", "ess", "reliable", "axes", "node_file", "checks",
             "seconds", "ncpus")
CSV_COLUMNS = ("axis_j", "axis_k", "r_marginal", "rho_mean", "rho_sd", "rho_n")


def conditional_paths(cfg, label):
    """(npz, csv, json) of this block's files for node `label`."""
    base = os.path.join(PC.paths(cfg)["conditional"], "cond_" + PC.slug(label))
    return base + ".npz", base + ".csv", base + ".json"


# ---------------------------------------------------------------- pure functions

# Custom: the moments of a density tabulated on a grid (masses from log
# values, then first and second moments through the row and column sums).
# Checked: numpy.cov(aweights=) and numpy.average on the G^2 expanded points
# (they would serve, but a one-row slice then gives a variance of rounding
# size instead of exactly 0, and (C3) must be NaN there), scipy.stats.pearsonr
# (no weights), scipy.special.softmax (no handling of non-finite entries).
def _masses(logf):
    """float64 masses proportional to exp(logf), summing to 1; a non-finite
    log density counts as mass 0 ((C2)). None when none is finite."""
    lf = np.asarray(logf, dtype=np.float64)
    ok = np.isfinite(lf)
    if not np.any(ok):
        return None
    f = np.zeros(lf.shape, dtype=np.float64)
    f[ok] = np.exp(lf[ok] - lf[ok].max())
    return f / f.sum()


def pair_points(theta, j, k, g):
    """(G*G, p) float64: theta repeated, row a*G + b with u_j = g[a] and
    u_k = g[b] ((C2))."""
    theta = np.asarray(theta, dtype=np.float64)
    g = np.asarray(g, dtype=np.float64)
    G = g.size
    U = np.repeat(theta[None, :], G * G, axis=0)
    U[:, int(j)] = np.repeat(g, G)          # a = row // G
    U[:, int(k)] = np.tile(g, G)            # b = row % G
    return U


def axis_points(theta, k, g):
    """(G1, p) float64: theta repeated, row a with u_k = g[a] ((C6))."""
    theta = np.asarray(theta, dtype=np.float64)
    g = np.asarray(g, dtype=np.float64)
    U = np.repeat(theta[None, :], g.size, axis=0)
    U[:, int(k)] = g
    return U


def slice_correlation(logf, g):
    """(C2)-(C3): the Pearson correlation of (g_a, g_b) under the grid
    density f proportional to exp(logf[a, b]), logf (G, G). NaN when no
    entry is finite or a variance is 0. Clipped to [-1, 1] (rounding only:
    Cauchy-Schwarz bounds it)."""
    f = _masses(logf)
    if f is None:
        return float("nan")
    g = np.asarray(g, dtype=np.float64)
    pa, pb = f.sum(axis=1), f.sum(axis=0)
    da, db = g - pa @ g, g - pb @ g                        # centred grid values
    va, vb = float(pa @ (da * da)), float(pb @ (db * db))  # Var_s(g_a), Var_s(g_b)
    if not (va > 0.0 and vb > 0.0):
        return float("nan")
    cov = float(da @ f @ db)                               # E_s[g_a g_b] - E_s[g_a] E_s[g_b]
    return float(np.clip(cov / math.sqrt(va * vb), -1.0, 1.0))   # (C3)


def conditional_1d(logc, g):
    """(C6): (mean, sd, masses (G1,) float64) of the 1-D conditional with
    masses proportional to exp(logc[a]) on the midpoints g. (nan, nan, all
    NaN) when no entry is finite."""
    g = np.asarray(g, dtype=np.float64)
    c = _masses(logc)
    if c is None:
        return float("nan"), float("nan"), np.full(g.shape, np.nan)
    mu = float(c @ g)
    var = float(c @ ((g - mu) ** 2))
    return mu, math.sqrt(max(var, 0.0)), c


def _weighted_cov(u, w):
    """(mean (p,), cov (p, p)) float64 of the points u (N, p) under the
    weights w (N,), normalised to sum 1 here (Var_w of (M2): no N/(N-1))."""
    u = np.asarray(u, dtype=np.float64)
    w = np.asarray(w, dtype=np.float64)
    w = w / w.sum()
    cov = np.atleast_2d(np.cov(u.T, aweights=w, bias=True))   # sum_c w_c (u_c - mean)(..)^T
    return w @ u, cov


def weighted_corr(u, w):
    """(C5): (p, p) float64 Pearson correlation of the points u (N, p)
    under the weights w (N,); NaN in the row and column of an axis of
    variance 0 (constant over the points of positive weight: tested on the
    values, as the weighted variance of a constant is rounding, not 0),
    unit diagonal elsewhere; clipped to [-1, 1]."""
    u = np.asarray(u, dtype=np.float64)
    w = np.asarray(w, dtype=np.float64)
    _mean, cov = _weighted_cov(u, w)
    sd = np.sqrt(np.clip(np.diag(cov), 0.0, None))
    up = u[w > 0]
    ok = (sd > 0) & ~np.all(up == up[:1], axis=0)
    with np.errstate(invalid="ignore", divide="ignore"):
        r = cov / np.outer(sd, sd)
    r[~ok[:, None] | ~ok[None, :]] = np.nan
    r = np.clip(r, -1.0, 1.0)
    r[np.flatnonzero(ok), np.flatnonzero(ok)] = 1.0
    return r


def pairs_of(p):
    """The pairs (j, k), j < k, in the order of the CSV and of the point
    layout: j ascending, then k."""
    return [(j, k) for j in range(int(p)) for k in range(j + 1, int(p))]


def _points_of_s(theta, G, G1, with_1d):
    """All the points of one fixed point: every pair's slice (pairs_of
    order, pair_points layout), then, with_1d, every axis's G1 points."""
    p = int(np.asarray(theta).size)
    g, g1 = PC.grid(G), PC.grid(G1)
    blocks = [pair_points(theta, j, k, g) for j, k in pairs_of(p)]
    if with_1d:
        blocks += [axis_points(theta, k, g1) for k in range(p)]
    return np.concatenate(blocks, axis=0)


def n_points_per_s(p, G, G1, with_1d):
    """The number of points of one fixed point: p(p-1)/2 G^2 (+ p G1)."""
    n = len(pairs_of(p)) * int(G) * int(G)
    return n + (int(p) * int(G1) if with_1d else 0)


def evaluate(logdens, ref_u, G, G1, with_1d, max_points):
    """(S, n_points_per_s) float64: logdens (a callable U (n, p) float32 ->
    (n,) float64) at every point of every fixed point, in calls of at most
    max_points points. The points of a range of fixed points are built only
    when a call needs them."""
    ref_u = np.asarray(ref_u, dtype=np.float64)
    S, p = ref_u.shape
    P = n_points_per_s(p, G, G1, with_1d)
    out = np.empty(S * P, dtype=np.float64)
    total, step = S * P, int(max_points)
    for r0 in range(0, total, step):
        r1 = min(total, r0 + step)
        s0, s1 = r0 // P, (r1 - 1) // P + 1
        U = np.concatenate([_points_of_s(ref_u[s], G, G1, with_1d) for s in range(s0, s1)])
        U = U[r0 - s0 * P: r1 - s0 * P]
        val = np.asarray(logdens(U.astype(np.float32)), dtype=np.float64)
        if val.shape != (r1 - r0,):
            raise ValueError("the density returned %s for %d points" % (val.shape, r1 - r0))
        out[r0:r1] = val
    return out.reshape(S, P)


def stats_from_logdens(LD, p, G, G1, with_1d):
    """From evaluate()'s (S, P) log densities: rho (S, p, p) float64
    ((C2)-(C3); symmetric, unit diagonal, NaN where undefined) and, with_1d,
    cond_mean, cond_sd (S, p) float64 ((C6)); else None, None."""
    S = LD.shape[0]
    g, g1 = PC.grid(G), PC.grid(G1)
    prs = pairs_of(p)
    rho = np.full((S, p, p), np.nan, dtype=np.float64)
    idx = np.arange(p)
    rho[:, idx, idx] = 1.0
    cm = cs = None
    if with_1d:
        cm = np.full((S, p), np.nan, dtype=np.float64)
        cs = np.full((S, p), np.nan, dtype=np.float64)
    off1 = len(prs) * G * G
    for s in range(S):
        for q, (j, k) in enumerate(prs):
            r = slice_correlation(LD[s, q * G * G:(q + 1) * G * G].reshape(G, G), g)
            rho[s, j, k] = rho[s, k, j] = r
        if with_1d:
            for k in range(p):
                mu, sd, _c = conditional_1d(LD[s, off1 + k * G1: off1 + (k + 1) * G1], g1)
                cm[s, k], cs[s, k] = mu, sd
    return rho, cm, cs


def summarise_rho(rho):
    """(C4): (mean, sd (ddof 1), n) over the fixed points of rho (S, p, p):
    the mean over the s where rho is finite (NaN when none), its standard
    deviation (NaN for fewer than 2), and their number (int64)."""
    rho = np.asarray(rho, dtype=np.float64)
    ok = np.isfinite(rho)
    n = ok.sum(axis=0).astype(np.int64)
    z = np.where(ok, rho, 0.0)
    with np.errstate(invalid="ignore", divide="ignore"):
        mean = np.where(n > 0, z.sum(axis=0) / np.maximum(n, 1), np.nan)
        dev = np.where(ok, rho - mean[None], 0.0)
        sd = np.where(n > 1, np.sqrt((dev * dev).sum(axis=0) / np.maximum(n - 1, 1)), np.nan)
    return mean, sd, n


def conditional_stats(logdens, ref_u, G, G1, with_1d, max_points):
    """(C2)-(C4), (C6) for one density: dict rho (S, p, p), rho_mean,
    rho_sd (p, p) float64, rho_n (p, p) int64, cond_mean, cond_sd (S, p)
    (None without with_1d), n_points (the points evaluated)."""
    ref_u = np.asarray(ref_u, dtype=np.float64)
    p = ref_u.shape[1]
    LD = evaluate(logdens, ref_u, G, G1, with_1d, max_points)
    rho, cm, cs = stats_from_logdens(LD, p, G, G1, with_1d)
    mean, sd, n = summarise_rho(rho)
    return {"rho": rho, "rho_mean": mean, "rho_sd": sd, "rho_n": n, "cond_mean": cm,
            "cond_sd": cs, "n_points": int(LD.size)}


def density_fn(ctx, rows, member=None):
    """The callable U -> (n,) float64 log pi_n(U) ((D2); with member m,
    log pi_{n,m}, (D3)) of a node whose used windows are the bank rows
    `rows`: pc_model.node_logdensity on x of those rows."""
    x = np.ascontiguousarray(ctx["x"][np.asarray(rows, dtype=np.int64)])

    def fn(U):
        return PM.node_logdensity(ctx["models"], x, U, ctx["batch"], ctx["max_points"],
                                  member=member)
    return fn


# ---------------------------------------------------------------- output helpers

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
        wr.writerow([_cell(v) for v in r])
    return buf.getvalue()


def _strict(o):
    """A JSON-ready copy: numpy scalars to Python, non-finite floats to null."""
    if isinstance(o, dict):
        return dict((str(k), _strict(v)) for k, v in o.items())
    if isinstance(o, (list, tuple)):
        return [_strict(v) for v in o]
    if isinstance(o, np.ndarray):
        return _strict(o.tolist())
    if isinstance(o, (bool, np.bool_)):
        return bool(o)
    if isinstance(o, (int, np.integer)):
        return int(o)
    if isinstance(o, (float, np.floating)):
        v = float(o)
        return v if math.isfinite(v) else None
    return o


# ---------------------------------------------------------------- the job

def _compute(cfg, cfg_path, ecfg_path, label, ncpus, log, ctx, W):
    """Everything but the writing: (arrays, csv rows, provenance without
    `seconds`). PCRefuse on a refusal."""
    if label not in cfg["nodes"]:
        raise PC.PCRefuse("node %s is not one of the configuration's nodes (%s)"
                          % (label, ", ".join(cfg["nodes"])))
    node, njs = PC.read_node(cfg, label)
    npz_node, js_node = PC.node_paths(cfg, label)
    if W is None:
        W = PC.windows(cfg, ecfg_path)
    _pos, used = PC.node_windows(W, label)
    rows = np.asarray(node["rows"], dtype=np.int64)
    if not np.array_equal(rows, W["rows"][used]):
        raise PC.PCRefuse("node %s: the node file's rows %s are not the used windows %s of this "
                          "configuration (a stale node file? run pc_nodes.py again)"
                          % (label, rows.tolist()[:10], W["rows"][used].tolist()[:10]))
    if rows.size == 0:
        raise PC.PCRefuse("node %s has no used window" % label)
    if ctx is None:
        ctx = PM.context(cfg, cfg_path, ecfg_path, W, ncpus)
    M = int(ctx["M"])
    p = int(node["pool_u"].shape[1])
    names = list(njs.get("axes", {}).get("names") or [])
    if njs.get("M") != M or len(names) != p:
        raise PC.PCRefuse("node %s: the node file has M %r and %d axis name(s) for p %d; this "
                          "run has M %d" % (label, njs.get("M"), len(names), p, M))
    c = cfg["conditional"]
    S, G, G1, seed, rep = int(c["n_points"]), int(c["grid"]), int(c["grid_1d"]), int(c["seed"]), \
        bool(c["member_repeat"])
    mp = int(cfg["max_points"])
    dctx = dict(ctx)
    dctx["max_points"] = mp
    n_w = int(rows.size)

    # (C1) the fixed points
    try:
        ref_idx, ref_u = PC.reference_points(node, S, seed)
    except ValueError as exc:
        raise PC.PCRefuse("node %s: the fixed points: %s" % (label, exc))
    member_refs = []
    if rep:
        for m in range(M):
            try:
                member_refs.append(PC.reference_points(node, S, seed, member=m))
            except ValueError as exc:
                raise PC.PCRefuse("node %s: member %d's fixed points: %s" % (label, m, exc))

    n_mix = S * n_points_per_s(p, G, G1, True)
    n_mem = S * n_points_per_s(p, G, G1, False)
    evaluations = n_mix * n_w * M + (M * n_mem * n_w if rep else 0)   # points x windows x members
    log("node %s: %d used window(s), M %d, p %d; S %d, grid %d (%d pair(s)), grid_1d %d, member "
        "repeat %s: %d point(s), %d density evaluation(s) (points x windows x members)"
        % (label, n_w, M, p, S, G, len(pairs_of(p)), G1, "on" if rep else "off",
           n_mix + (M * n_mem if rep else 0), evaluations))
    if not njs.get("reliable", True):
        log("  WARNING: node %s is unreliable (ESS %s < ess_min %s)"
            % (label, njs.get("ess"), njs.get("ess_min")))

    # (C2)-(C4), (C6) under pi_n (D2)
    st = conditional_stats(density_fn(dctx, rows), ref_u, G, G1, True, mp)
    # (C5) and marg_sd of (C6): the pool under wbar (P3)
    try:
        wbar = PC.normalised(node["logw"])
    except ValueError as exc:
        raise PC.PCRefuse("node %s: %s" % (label, exc))
    pool_u = np.asarray(node["pool_u"], dtype=np.float64)
    r_marg = weighted_corr(pool_u, wbar)
    _mean, cov = _weighted_cov(pool_u, wbar)
    marg_sd = np.sqrt(np.clip(np.diag(cov), 0.0, None))
    with np.errstate(invalid="ignore"):
        ok = np.isfinite(st["cond_sd"])
        cnt = ok.sum(axis=0)
        cond_sd_mean = np.where(cnt > 0, np.where(ok, st["cond_sd"], 0.0).sum(axis=0)
                                / np.maximum(cnt, 1), np.nan)

    iu = np.triu_indices(p, 1)
    nan_slices = int(np.sum(~np.isfinite(st["rho"][:, iu[0], iu[1]])))
    arrays = {"ref_idx": np.asarray(ref_idx, dtype=np.int64),
              "ref_u": np.asarray(ref_u, dtype=np.float64),
              "rho": st["rho"].astype(np.float32),
              "rho_mean": st["rho_mean"].astype(np.float32),
              "rho_sd": st["rho_sd"].astype(np.float32),
              "rho_n": st["rho_n"].astype(np.int64),
              "r_marginal": r_marg.astype(np.float32),
              "cond_mean": st["cond_mean"].astype(np.float32),
              "cond_sd": st["cond_sd"].astype(np.float32),
              "cond_sd_mean": np.asarray(cond_sd_mean).astype(np.float32),
              "marg_sd": marg_sd.astype(np.float32)}

    # (C7) member by member under pi_{n,m} (D3), member m's fixed points
    if rep:
        rmm = np.empty((M, p, p), dtype=np.float32)
        rnm = np.empty((M, p, p), dtype=np.int64)
        for m in range(M):
            sm = conditional_stats(density_fn(dctx, rows, member=m), member_refs[m][1], G, G1,
                                   False, mp)
            rmm[m], rnm[m] = sm["rho_mean"], sm["rho_n"]
            log("  member %d: %d undefined slice(s)"
                % (m, int(np.sum(~np.isfinite(sm["rho"][:, iu[0], iu[1]])))))
        arrays["rho_mean_member"], arrays["rho_n_member"] = rmm, rnm

    csv_rows = [(names[j], names[k], float(arrays["r_marginal"][j, k]),
                 float(arrays["rho_mean"][j, k]), float(arrays["rho_sd"][j, k]),
                 int(arrays["rho_n"][j, k])) for j, k in pairs_of(p)]
    prov = {"schema": SCHEMA, "label": label, "S": S, "grid": G, "grid_1d": G1, "seed": seed,
            "member_repeat": rep, "p": p, "n_used": n_w, "M": M, "evaluations": int(evaluations),
            "nan_slices": nan_slices, "ess": njs.get("ess"), "reliable": njs.get("reliable"),
            "axes": njs.get("axes"),
            "node_file": {"npz": npz_node, "npz_sha256": PC.sha256(npz_node),
                          "json": js_node, "json_sha256": PC.sha256(js_node)},
            "checks": cfg["_path"], "seconds": None, "ncpus": ctx.get("ncpus")}
    return arrays, csv_rows, prov


def run(cfg_path, ecfg_path, checks_path, label, ncpus=None, log=print, ctx=None, W=None):
    """The conditional correlations of node `label` per the Block N3 entry;
    returns the provenance dict written to the json. `ctx`, `W` reuse a
    loaded context (pc_model.context) and windows (pc_common.windows).
    PCRefuse on a refusal, nothing written."""
    t0 = time.time()
    cfg = PC.load(checks_path)
    arrays, csv_rows, prov = look_hier_terms._refusing(
        _compute, cfg, cfg_path, ecfg_path, label, ncpus, log, ctx, W)
    npz, csv_path, js = conditional_paths(cfg, label)
    PC.write_npz_atomic(npz, arrays)
    PC.write_text_atomic(csv_path, _csv_text(CSV_COLUMNS, csv_rows))
    prov["seconds"] = round(time.time() - t0, 1)
    PC.write_json_atomic(js, _strict(prov))
    log("PC CONDITIONAL OK: %s: S %d, %d pair(s), grid %d, %d density evaluation(s), %d undefined "
        "slice(s), %.1f s" % (label, prov["S"], len(csv_rows), prov["grid"], prov["evaluations"],
                              prov["nan_slices"], time.time() - t0))
    return prov


def run_all(cfg_path, ecfg_path, checks_path, ncpus=None, log=print):
    """--all: every label of `nodes`, the windows and the members loaded
    once. Returns the list of provenance dicts."""
    cfg = PC.load(checks_path)

    def _load():
        W = PC.windows(cfg, ecfg_path)
        return W, PM.context(cfg, cfg_path, ecfg_path, W, ncpus)
    for label in cfg["nodes"]:                   # every node file present before the members load
        PC.read_node(cfg, label)
    W, ctx = look_hier_terms._refusing(_load)
    return [run(cfg_path, ecfg_path, checks_path, label, ncpus=ncpus, log=log, ctx=ctx, W=W)
            for label in cfg["nodes"]]


def main(argv=None):
    """The command line; returns the exit code (0, 2 or 3)."""
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", required=True, help="the pipeline's project file (<tag>.json)")
    ap.add_argument("--eval-config", required=True,
                    help="the recorded evaluation's file (<tag>_rec_eval.json)")
    ap.add_argument("--checks", required=True, help="the checks configuration (checks.json)")
    which = ap.add_mutually_exclusive_group(required=True)
    which.add_argument("--node", default=None, help="a label of the configuration's nodes")
    which.add_argument("--all", action="store_true", help="every label of nodes")
    ap.add_argument("--ncpus", type=int, default=None, help="default: the eval config's ncpus")
    try:
        args = ap.parse_args(argv)
    except SystemExit as exc:
        return EXIT_ARGS if exc.code else 0
    if args.ncpus is not None and args.ncpus < 1:
        print("--ncpus must be >= 1", flush=True)
        return EXIT_ARGS
    say = lambda t: print(t, flush=True)  # noqa: E731
    try:
        if args.all:
            run_all(args.config, args.eval_config, args.checks, ncpus=args.ncpus, log=say)
        else:
            run(args.config, args.eval_config, args.checks, args.node, ncpus=args.ncpus, log=say)
    except PC.PCRefuse as exc:
        print("REFUSE: %s" % exc, flush=True)
        return EXIT_REFUSE
    return 0


if __name__ == "__main__":
    sys.exit(main())
