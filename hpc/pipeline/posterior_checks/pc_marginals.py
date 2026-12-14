#!/usr/bin/env python3
"""Block N2 of specs/POSTERIOR_CHECKS.md (sec. 2.4, sec. 5; D-285): the
marginals of the configured nodes' product posteriors, their contraction
per axis, the comparison of the configured pairs, and both repeated member
by member. No torch, no network: weighted quantiles, moments, histograms,
Wasserstein distances on block N1's weighted draws.

    python3 pc_marginals.py --checks <checks.json>

Reads <out_root>/nodes/node_<slug>.npz and .json of every label of `nodes`
(block N1, pc_common.read_node). Writes <out_root>/marginals/
marginals_nodes.csv, marginals_pairs.csv, marginals_hist.npz and, last,
marginals.json. Pass line: PC MARGINALS OK: ...; exit 2 on the arguments,
3 on a refusal (REFUSE: <why>, nothing written).

Mathematics (sec. 2.4): a node's weighted sample {(u_c, wbar_c)} is its
pool under the normalised weights of `logw` (P3) for the mixture, or, for
member m, the pool points with pool_member == m under the weights of
`logw_member` normalised over those points (P5). Per axis k: the weighted
quantile (M1), the contraction (M2); per pair (A, B): the shift of the
medians (M3), the 1-D Wasserstein distance (M4), the overlap (M5), the
probability of superiority (M6), in the unit box and, (M7), in the bank's
coordinate and in physical values; the member repeat (M8). All sums and
statistics in float64.

Conventions taken where sec. 2.4 / sec. 5 leave a detail open (reported
with the block):
  - `ess` of a set is block N1's stored value (the json's `ess` for the
    mixture, `ess_member[m]` for member m); `reliable` on a row is the
    node's mixture ESS >= ess_min (P4: an unreliable node is unreliable
    everywhere it appears) and, on a member row, also that member's ESS >=
    ess_min; on a pair row, both sides' row reliability.
  - pair columns `dmed_t`, `w1_t` are nan when the bounds are null; `dmed_v`,
    `w1_v` nan and `unit` empty without `physical`.
  - (M8) a member agrees with the mixture when dmed_m * dmed_mix >= 0 (a
    zero on either side counts as agreeing).
  - a set without any finite log weight is refused (no weighted sample).

The CSVs write floats as repr(float(x)) ('nan' for NaN) and booleans as
True / False; the json is strict JSON (a non-finite number written as null).

Pure ASCII, LF only; Python 3.8.
"""

import argparse
import os
import sys
import time

import numpy as np
from scipy.stats import wasserstein_distance

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import pc_common as PC  # noqa: E402  (puts the first look's folder on sys.path)
import look_vectors as LV  # noqa: E402  (the CSV cells and the strict JSON of the look)

SCHEMA = "posterior_checks_marginals/1"
MIXTURE = -1
NODE_BASE_COLUMNS = ("node", "level", "member", "axis", "n_used", "N", "ess", "reliable",
                     "mean_u", "var_u", "contraction")
PAIR_COLUMNS = ("a", "b", "member", "axis", "ess_a", "ess_b", "reliable", "dmed_u", "w1_u",
                "overlap", "p_a_gt_b", "dmed_t", "w1_t", "dmed_v", "w1_v", "unit",
                "sign_agree", "w1_u_member_min", "w1_u_member_max")
UNIFORM_VAR = 1.0 / 12.0          # the variance of the uniform prior on (0, 1), (M2)


# ---------------------------------------------------------------- (M1)-(M6)

def _w(w):
    """float64 weights divided by their sum (they are normalised already;
    this only removes the rounding of a float32 source)."""
    w = np.asarray(w, dtype=np.float64)
    return w / w.sum()


# (M1), amendment 2: absolute tolerance on the running sum of weights (sum 1);
# far above float64 rounding of a cumulative sum of <= 1e6 terms, far below
# any weight that matters (1 / max_pool is 5e-5 at the default)
QUANTILE_TOL = 1e-10


def wquantile(u, w, q):
    """(M1) The weighted quantile(s) Q(q) of the 1-D sample u under weights
    w: with the points sorted by u and W the running sum of their weights,
    the first u with W >= q. q a scalar (returns float) or a sequence
    (returns (len(q),) float64)."""
    u = np.asarray(u, dtype=np.float64)
    w = _w(w)
    order = np.argsort(u, kind="mergesort")
    us = u[order]
    W = np.cumsum(w[order])                                   # running sum, (M1)
    qq = np.atleast_1d(np.asarray(q, dtype=np.float64))
    # amendment 2 (S1): "W >= q" up to the rounding of the running sum, so
    # that equal weights 1/N give the order statistic ceil(q N) exactly
    idx = np.searchsorted(W, qq - QUANTILE_TOL, side="left")  # first W >= q, (M1)
    idx = np.minimum(idx, us.size - 1)                        # W[-1] = 1 up to rounding
    out = us[idx]
    return float(out[0]) if np.ndim(q) == 0 else out


def wmoments(u, w):
    """(mean, Var_w) of the 1-D sample u under weights w ((M2)), float64."""
    u = np.asarray(u, dtype=np.float64)
    w = _w(w)
    mean = float(np.sum(w * u))
    var = float(np.sum(w * (u - mean) ** 2))
    return mean, var


def contraction(u, w):
    """(M2) kappa = 1 - Var_w(u) / (1/12)."""
    return 1.0 - wmoments(u, w)[1] / UNIFORM_VAR


def hist(u, w, bins):
    """(bins,) float64: the weighted mass of u in each of `bins` equal bins
    of [0, 1] (sums to 1 when u lies in the unit box), (M5)."""
    h, _e = np.histogram(np.asarray(u, dtype=np.float64), bins=int(bins), range=(0.0, 1.0),
                         weights=_w(w))
    return h.astype(np.float64)


def w1(ua, wa, ub, wb):
    """(M4) The 1-D Wasserstein distance between the weighted empirical
    distributions (scipy.stats.wasserstein_distance)."""
    return float(wasserstein_distance(np.asarray(ua, dtype=np.float64),
                                      np.asarray(ub, dtype=np.float64), _w(wa), _w(wb)))


def overlap(ha, hb):
    """(M5) sum over bins of min(h^A[b], h^B[b])."""
    return float(np.sum(np.minimum(np.asarray(ha, dtype=np.float64),
                                   np.asarray(hb, dtype=np.float64))))


def p_superior(ua, wa, ub, wb):
    """(M6) P(A > B) = sum_a sum_b wa_a wb_b (1[u_a > u_b] + 1/2 1[u_a = u_b]),
    in O((Na + Nb) log Nb): B sorted once, its cumulative weights read at
    each u_a by binary search."""
    # Custom: the double sum is O(Na Nb); no library function gives the
    # weighted Mann-Whitney statistic. Checked: scipy.stats.mannwhitneyu
    # (unweighted), scipy.stats.wasserstein_distance (a different quantity).
    ua = np.asarray(ua, dtype=np.float64)
    ub = np.asarray(ub, dtype=np.float64)
    wa = _w(wa)
    wb = _w(wb)
    order = np.argsort(ub, kind="mergesort")
    ubs = ub[order]
    C = np.concatenate([[0.0], np.cumsum(wb[order])])         # C[j] = mass of the first j
    lo = np.searchsorted(ubs, ua, side="left")                # b with u_b < u_a: the first lo
    hi = np.searchsorted(ubs, ua, side="right")               # b with u_b <= u_a: the first hi
    less = C[lo]
    equal = C[hi] - C[lo]
    return float(np.sum(wa * (less + 0.5 * equal)))           # (M6)


# ---------------------------------------------------------------- per node, per pair

def _maps(bounds, log_mask):
    """(to_t, to_v): per-axis maps of the unit box to the bank's coordinate
    and to physical values; None where not available."""
    if bounds is None:
        return None, None
    b = np.asarray(bounds, dtype=np.float64)

    def to_t(x, k):
        return PC.to_bank(x, b[k])

    if log_mask is None:
        return to_t, None
    lm = np.asarray(log_mask, dtype=bool)

    def to_v(x, k):
        return PC.to_physical(PC.to_bank(x, b[k]), bool(lm[k]))

    return to_t, to_v


def node_stats(u, w, quantiles, bins, bounds=None, log_mask=None):
    """The marginal statistics of one weighted sample, per axis.

    u (N, p), w (N,) normalised weights. Returns a dict of float64 arrays:
    mean, var, contraction, median_u (p,); q_u (n_q, p) the quantiles (M1);
    q_t (n_q, p) in the bank's coordinate (None without bounds); q_v
    (n_q, p) physical values (None without log_mask), the quantiles mapped
    ((M7): the maps are increasing); hist (p, bins) (M5)."""
    u = np.asarray(u, dtype=np.float64)
    p = u.shape[1]
    qs = np.asarray(quantiles, dtype=np.float64)
    to_t, to_v = _maps(bounds, log_mask)
    out = {"mean": np.empty(p), "var": np.empty(p), "contraction": np.empty(p),
           "median_u": np.empty(p), "q_u": np.empty((qs.size, p)),
           "q_t": None if to_t is None else np.empty((qs.size, p)),
           "q_v": None if to_v is None else np.empty((qs.size, p)),
           "hist": np.empty((p, int(bins)))}
    for k in range(p):
        m, v = wmoments(u[:, k], w)
        out["mean"][k], out["var"][k] = m, v
        out["contraction"][k] = 1.0 - v / UNIFORM_VAR                 # (M2)
        out["q_u"][:, k] = wquantile(u[:, k], w, qs)                  # (M1)
        out["median_u"][k] = wquantile(u[:, k], w, 0.5)
        if to_t is not None:
            out["q_t"][:, k] = to_t(out["q_u"][:, k], k)              # (M7)
        if to_v is not None:
            out["q_v"][:, k] = to_v(out["q_u"][:, k], k)              # (M7)
        out["hist"][k] = hist(u[:, k], w, bins)
    return out


def pair_stats(ua, wa, ub, wb, bins, bounds=None, log_mask=None):
    """The comparison of two weighted samples, per axis: a dict of (p,)
    float64 arrays dmed_u (M3), w1_u (M4), overlap (M5), p_a_gt_b (M6),
    dmed_t, w1_t (M7; NaN without bounds), dmed_v, w1_v (M7; NaN without
    log_mask)."""
    ua = np.asarray(ua, dtype=np.float64)
    ub = np.asarray(ub, dtype=np.float64)
    p = ua.shape[1]
    to_t, to_v = _maps(bounds, log_mask)
    out = dict((k, np.full(p, np.nan)) for k in ("dmed_u", "w1_u", "overlap", "p_a_gt_b",
                                                  "dmed_t", "w1_t", "dmed_v", "w1_v"))
    for k in range(p):
        ma = wquantile(ua[:, k], wa, 0.5)
        mb = wquantile(ub[:, k], wb, 0.5)
        out["dmed_u"][k] = ma - mb                                              # (M3)
        out["w1_u"][k] = w1(ua[:, k], wa, ub[:, k], wb)                         # (M4)
        out["overlap"][k] = overlap(hist(ua[:, k], wa, bins), hist(ub[:, k], wb, bins))  # (M5)
        out["p_a_gt_b"][k] = p_superior(ua[:, k], wa, ub[:, k], wb)             # (M6)
        if to_t is not None:
            span = float(bounds[k][1]) - float(bounds[k][0])
            out["dmed_t"][k] = out["dmed_u"][k] * span                          # (M7), exact
            out["w1_t"][k] = out["w1_u"][k] * span                              # (M7), exact
        if to_v is not None:
            out["dmed_v"][k] = float(to_v(ma, k)) - float(to_v(mb, k))          # (M7)
            out["w1_v"][k] = w1(to_v(ua[:, k], k), wa, to_v(ub[:, k], k), wb)   # (M7)
    return out


def member_summary(dmed_mix, dmed_members, w1_members):
    """(M8) per axis: (sign_agree (p,) int64, w1 min (p,), w1 max (p,)) from
    the mixture's dmed (p,) and the members' dmed, W1 (M, p). A member agrees
    when dmed_m * dmed_mix >= 0 (a zero counts as agreeing)."""
    dm = np.asarray(dmed_members, dtype=np.float64)
    agree = (dm * np.asarray(dmed_mix, dtype=np.float64)[None, :]) >= 0
    w = np.asarray(w1_members, dtype=np.float64)
    return agree.sum(axis=0).astype(np.int64), w.min(axis=0), w.max(axis=0)


def weighted_sets(a, M, member_repeat):
    """[(member, u (N_s, p) float64, wbar (N_s,) float64)]: the mixture
    (member -1; all pool points, logw normalised, (P3)), then, with the
    repeat, member m's points (pool_member == m) under logw_member
    normalised over them ((P5)). ValueError when a set has no point or no
    finite log weight."""
    u = np.asarray(a["pool_u"], dtype=np.float64)
    out = [(MIXTURE, u, PC.normalised(a["logw"]))]
    if member_repeat:
        pm = np.asarray(a["pool_member"], dtype=np.int64)
        for m in range(int(M)):
            sel = np.flatnonzero(pm == m)
            if sel.size == 0:
                raise ValueError("member %d has no pool point" % m)
            out.append((m, u[sel], PC.normalised(np.asarray(a["logw_member"])[sel])))
    return out


# ---------------------------------------------------------------- the run

def _axes_of(js, label):
    ax = js.get("axes")
    if not isinstance(ax, dict) or not isinstance(ax.get("names"), list):
        raise PC.PCRefuse("node %s: the json has no axes {names, bounds, log_axes, units}" % label)
    return {"names": [str(s) for s in ax["names"]], "bounds": ax.get("bounds"),
            "log_axes": ax.get("log_axes"), "units": ax.get("units")}


def _qname(q):
    return "q%s" % ("%g" % (100.0 * float(q)))


def run(checks_path, log=print):
    """Reads the node files, computes, writes the outputs; returns the json
    dict. PC.PCRefuse on a refusal, nothing written."""
    t0 = time.time()
    cfg = PC.load(checks_path)
    mc = cfg["marginals"]
    bins, qs, rep = int(mc["bins"]), [float(q) for q in mc["quantiles"]], bool(mc["member_repeat"])
    ess_min = float(cfg["ess_min"])
    labels = list(cfg["nodes"])
    pairs = [list(pr) for pr in cfg["pairs"]]

    # the node files and their axes
    nodes, files, axes = {}, {}, None
    for lab in labels:
        a, js = PC.read_node(cfg, lab)
        ax = _axes_of(js, lab)
        if axes is None:
            axes = ax
        elif ax != axes:
            raise PC.PCRefuse("the axes of node %s differ from those of node %s: %r vs %r"
                              % (lab, labels[0], ax, axes))
        npz, jsp = PC.node_paths(cfg, lab)
        files[lab] = {"npz": npz, "sha256": PC.sha256(npz), "json": jsp,
                      "json_sha256": PC.sha256(jsp)}
        nodes[lab] = (a, js)
    names = axes["names"]
    p = len(names)
    Ms = set(int(js["M"]) for _a, js in nodes.values())
    if len(Ms) != 1:
        raise PC.PCRefuse("the nodes' M differ: %s" % sorted(Ms))
    M = Ms.pop()
    for lab, (a, js) in nodes.items():
        if a["pool_u"].shape[1] != p:
            raise PC.PCRefuse("node %s: pool_u has %d axes, the axes name %d"
                              % (lab, a["pool_u"].shape[1], p))
        if a["ess_member"].shape != (M,):
            raise PC.PCRefuse("node %s: ess_member has shape %s for M = %d"
                              % (lab, a["ess_member"].shape, M))
        pm = np.asarray(a["pool_member"])
        if pm.size and (pm.min() < 0 or pm.max() >= M):
            raise PC.PCRefuse("node %s: pool_member outside 0..%d" % (lab, M - 1))
        if not isinstance(js.get("ess"), (int, float)) or isinstance(js.get("ess"), bool):
            raise PC.PCRefuse("node %s: the json has no numeric ess" % lab)
    bounds = None if axes["bounds"] is None else np.asarray(axes["bounds"], dtype=np.float64)
    if bounds is not None and bounds.shape != (p, 2):
        raise PC.PCRefuse("the axes' bounds have shape %s for %d axes" % (bounds.shape, p))
    phys = bounds is not None and axes["log_axes"] is not None
    log_mask = np.array([n in axes["log_axes"] for n in names], dtype=bool) if phys else None
    units = (list(axes["units"]) if axes["units"] is not None else [""] * p) if phys else None
    if units is not None and len(units) != p:
        raise PC.PCRefuse("the axes' units name %d axes for %d" % (len(units), p))

    # the weighted sets and their statistics
    sets, stats, ess, rel = {}, {}, {}, {}
    for lab in labels:
        a, js = nodes[lab]
        try:
            sets[lab] = weighted_sets(a, M, rep)
        except ValueError as exc:
            raise PC.PCRefuse("node %s: %s" % (lab, exc))
        node_ok = float(js["ess"]) >= ess_min                        # (P4)
        for m, u, w in sets[lab]:
            e = float(js["ess"]) if m == MIXTURE else float(a["ess_member"][m])
            ess[(lab, m)] = e
            rel[(lab, m)] = node_ok and e >= ess_min
            stats[(lab, m)] = node_stats(u, w, qs, bins, bounds, log_mask)
    set_ids = [MIXTURE] + (list(range(M)) if rep else [])
    unreliable = [lab for lab in labels if not rel[(lab, MIXTURE)]]

    # marginals_nodes.csv
    qn = [_qname(q) for q in qs]
    cols = list(NODE_BASE_COLUMNS) + [s + "_u" for s in qn]
    if bounds is not None:
        cols += [s + "_t" for s in qn]
    if phys:
        cols += [s + "_v" for s in qn] + ["unit"]
    node_rows = []
    for lab in labels:
        a, js = nodes[lab]
        for m in set_ids:
            st = stats[(lab, m)]
            n_pts = sets[lab][set_ids.index(m)][1].shape[0]
            for k in range(p):
                r = [lab, js.get("level", ""), m, names[k], int(js.get("n_used", len(a["rows"]))),
                     int(n_pts), ess[(lab, m)], rel[(lab, m)], st["mean"][k], st["var"][k],
                     st["contraction"][k]] + list(st["q_u"][:, k])
                if bounds is not None:
                    r += list(st["q_t"][:, k])
                if phys:
                    r += list(st["q_v"][:, k]) + [units[k]]
                node_rows.append(r)

    # marginals_pairs.csv
    pair_rows = []
    for A, B in pairs:
        sa = dict((m, (u, w)) for m, u, w in sets[A])
        sb = dict((m, (u, w)) for m, u, w in sets[B])
        res = {}
        for m in set_ids:
            res[m] = pair_stats(sa[m][0], sa[m][1], sb[m][0], sb[m][1], bins, bounds, log_mask)
        if rep:
            agree, wmin, wmax = member_summary(
                res[MIXTURE]["dmed_u"], np.stack([res[m]["dmed_u"] for m in range(M)]),
                np.stack([res[m]["w1_u"] for m in range(M)]))                  # (M8)
        for m in set_ids:
            r_ = res[m]
            for k in range(p):
                row = [A, B, m, names[k], ess[(A, m)], ess[(B, m)], rel[(A, m)] and rel[(B, m)],
                       r_["dmed_u"][k], r_["w1_u"][k], r_["overlap"][k], r_["p_a_gt_b"][k],
                       r_["dmed_t"][k], r_["w1_t"][k], r_["dmed_v"][k], r_["w1_v"][k],
                       units[k] if phys else ""]
                if rep and m == MIXTURE:
                    row += [int(agree[k]), float(wmin[k]), float(wmax[k])]
                else:
                    row += ["", "", ""]
                pair_rows.append(row)

    # marginals_hist.npz
    H = np.full((len(labels), M + 1, p, bins), np.nan, dtype=np.float32)
    med = np.full((len(labels), M + 1, p), np.nan, dtype=np.float64)
    for i, lab in enumerate(labels):
        for m in set_ids:
            H[i, m + 1] = stats[(lab, m)]["hist"]
            med[i, m + 1] = stats[(lab, m)]["median_u"]
    edges = np.linspace(0.0, 1.0, bins + 1)

    P = PC.paths(cfg)
    out = {"nodes": os.path.join(P["marginals"], "marginals_nodes.csv"),
           "pairs": os.path.join(P["marginals"], "marginals_pairs.csv"),
           "hist": os.path.join(P["marginals"], "marginals_hist.npz"),
           "json": os.path.join(P["marginals"], "marginals.json")}
    doc = LV._strict({
        "schema": SCHEMA, "nodes": labels, "pairs": pairs,
        "axes": {"names": names, "bounds": None if bounds is None else bounds.tolist(),
                 "log_axes": axes["log_axes"], "units": axes["units"]},
        "M": M, "bins": bins, "quantiles": qs, "member_repeat": rep, "ess_min": ess_min,
        "unreliable_nodes": unreliable, "node_files": files, "checks": cfg["_path"],
        "seconds": time.time() - t0})
    text = LV._strict_json_text(doc)                 # before any file is written
    nodes_text = LV._csv_text(cols, node_rows)
    pairs_text = LV._csv_text(PAIR_COLUMNS, pair_rows)
    PC.write_text_atomic(out["nodes"], nodes_text)
    PC.write_text_atomic(out["pairs"], pairs_text)
    PC.write_npz_atomic(out["hist"], {"hist": H, "edges": edges, "median_u": med})
    PC.write_text_atomic(out["json"], text)
    log("PC MARGINALS OK: %d node(s), %d pair(s), %d unreliable node(s), member repeat %s"
        % (len(labels), len(pairs), len(unreliable), "on" if rep else "off"))
    return doc


def main(argv=None):
    """The command line; returns the exit code (0, 2 or 3)."""
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--checks", required=True, help="the checks configuration (checks.json)")
    try:
        args = ap.parse_args(argv)
    except SystemExit as exc:
        return PC.EXIT_ARGS if exc.code else 0
    try:
        run(args.checks, log=lambda t: print(t, flush=True))
    except PC.PCRefuse as exc:
        print("REFUSE: %s" % exc, flush=True)
        return PC.EXIT_REFUSE
    return 0


if __name__ == "__main__":
    sys.exit(main())
