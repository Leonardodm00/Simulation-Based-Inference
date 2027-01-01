"""The rule of need -- Block 3 of specs/POSTTRAIN.md.

Given the HPD values of held-out simulated rows near a node (the region) and
of the other held-out rows (the bulk), say whether the flow is calibrated
worse near the node than in the bulk, by how much, and whether the region is
large enough to tell. Arrays in, numbers out: no file, no model.

A row is one simulated window; its donor is the simulated network it was cut
from. Region and bulk hold one row per donor, and no donor is in both.
Units: everything dimensionless; HPD values, coverages, gaps and p in [0, 1].

Identification codes defined here (one marker comment each, in the symbol
named): PT-REGION-01 in region_rows; PT-GAP-01 in calibration_gap;
PT-NULL-01 in null_test; PT-NEED-02 in node_need; PT-VERDICT-02 in verdicts;
PT-NEED-CFG-01 in NeedConfig (with LEVELS and the three verdict strings).

Pure ASCII, LF only.
"""

import math
from dataclasses import dataclass
from typing import Tuple

import numpy as np
from scipy.stats import permutation_test
from sklearn.neighbors import NearestNeighbors

import _ptpath  # noqa: F401  (sys.path: hpc/, for npe_local)
import npe_local

LEVELS = tuple(j / 20.0 for j in range(1, 20))   # 0.05, 0.10, ..., 0.95

WORSE = "worse than the bulk"
AS_BULK = "as the bulk"
TOO_FEW = "too few to tell"

_BATCH_VALUES = 5_000_000   # values permuted at a time in null_test: memory only, not the result


@dataclass(frozen=True)
class NeedConfig:
    """Parameters of the rule of need. Contract: fields and defaults are fixed by the SPEC."""

    # PT-NEED-CFG-01
    k: int = 8                           # nearest eligible rows per aimed window and member; 1 to 100
    levels: Tuple[float, ...] = LEVELS   # increasing, in (0, 1)
    n_null: int = 2000                   # sets drawn for the null; >= 199
    alpha: float = 0.05                  # level of the Benjamini-Hochberg rule over the nodes; in (0, 0.5]
    delta: float = 0.05                  # a node is "as the bulk" when its bound is at most delta; in (0, 0.5)
    n_min: int = 30                      # fewer region rows than this: no test; >= 10


def _checked_levels(levels):
    """The levels as float64 (L,), or ValueError."""
    a = np.asarray(levels, dtype=np.float64)
    if a.ndim != 1 or a.size == 0 or not (np.all(a > 0.0) and np.all(a < 1.0)
                                          and np.all(np.diff(a) > 0.0)):
        raise ValueError("levels must be a non-empty increasing sequence in (0, 1)")
    return a


def _checked_hpd(hpd, name):
    """The HPD values as float64 (n,), or ValueError naming the argument."""
    h = np.asarray(hpd, dtype=np.float64)
    if h.ndim != 1 or h.size == 0:
        raise ValueError("%s must be a non-empty array of shape (n,), got shape %s" % (name, h.shape))
    if not np.all(np.isfinite(h)):
        raise ValueError("%s holds non-finite values" % name)
    if h.min() < 0.0 or h.max() > 1.0:
        raise ValueError("%s holds values outside [0, 1]" % name)
    return h


def _is_int(value):
    return isinstance(value, (int, np.integer)) and not isinstance(value, bool)


def _check_config(cfg):
    """ValueError naming the first field of cfg outside its range (the comments of NeedConfig)."""
    _checked_levels(cfg.levels)
    for name, ok, wanted in (("k", _is_int(cfg.k) and 1 <= cfg.k <= 100, "an int in 1 to 100"),
                             ("n_null", _is_int(cfg.n_null) and cfg.n_null >= 199, "an int >= 199"),
                             ("alpha", 0.0 < cfg.alpha <= 0.5, "in (0, 0.5]"),
                             ("delta", 0.0 < cfg.delta < 0.5, "in (0, 0.5)"),
                             ("n_min", _is_int(cfg.n_min) and cfg.n_min >= 10, "an int >= 10")):
        if not ok:
            raise ValueError("NeedConfig.%s must be %s, got %r" % (name, wanted, getattr(cfg, name)))


# Custom: no library function gives the mean |coverage - level| of a set. Checked: scipy.stats,
# ev_metrics.coverage_curve (the same curve, but its import pulls in the pipeline's configuration).
def _gap(h, a):
    """The gap of each set held along the last axis of h, (..., n) -> (...); a: levels (L,)."""
    coverage = (h[..., None] <= a).mean(axis=-2)        # c_S(a_l), (..., L)
    return np.abs(coverage - a).mean(axis=-1)


def region_rows(z_node, z_pool, donor, k, eligible=None) -> dict:
    """The held-out rows near a node, one per donor.

    For each member m and aimed window w, N_k(m, w) = the k eligible rows r
    with the smallest Euclidean distance | z_pool[m, r] - z_node[m, w] |_2
    (sklearn.neighbors.NearestNeighbors, algorithm "brute", metric
    "euclidean", fitted on the eligible rows of each member). hits(r) = the
    number of pairs (m, w) with r in N_k(m, w). The region holds, for each
    donor with a row of hits >= 1, that donor's row with the most hits (ties:
    the smallest row index).

    z_node: float array (M, n_w, d_z), n_w >= 1; z_pool: float array
    (M, n_pool, d_z); donor: int array (n_pool,); k: int in [1, number of
    eligible rows]; eligible: bool array (n_pool,) or None (all rows).
    Returns {"rows": int64 (n_r,), ascending row indices into the pool, of
    distinct donors; "hits": int64 (n_r,), hits of those rows, >= 1; "radius":
    float64 (M, n_w), the distance from each aimed window to its k-th nearest
    eligible row; "n_candidates": int, the number of rows with hits >= 1 before
    the one-per-donor rule}.
    Raises ValueError naming the argument for mismatched shapes, a non-finite
    embedding, n_w = 0, a donor that is not an integer array, an eligible that
    is not boolean, or a k that is not an int in range. Rows at exactly equal
    distance at the k-th place are taken as scikit-learn returns them.
    """
    z_node = np.asarray(z_node, dtype=np.float64)
    z_pool = np.asarray(z_pool, dtype=np.float64)
    donor = np.asarray(donor)
    if z_node.ndim != 3 or 0 in z_node.shape:
        raise ValueError("z_node must have shape (M, n_w, d_z), none of them 0, got %s" % (z_node.shape,))
    if z_pool.ndim != 3 or (z_pool.shape[0], z_pool.shape[2]) != (z_node.shape[0], z_node.shape[2]):
        raise ValueError("z_pool must have shape (M, n_pool, d_z) with the M and d_z of z_node %s, got %s"
                         % (z_node.shape, z_pool.shape))
    for name, z in (("z_node", z_node), ("z_pool", z_pool)):
        if not np.all(np.isfinite(z)):
            raise ValueError("%s holds non-finite values" % name)
    n_members, n_w, _d_z = z_node.shape
    n_pool = z_pool.shape[1]
    if donor.shape != (n_pool,) or donor.dtype.kind not in "iu":
        raise ValueError("donor must be an integer array of shape (%d,), got %s %s"
                         % (n_pool, donor.dtype, donor.shape))
    eligible = np.ones(n_pool, dtype=bool) if eligible is None else np.asarray(eligible)
    if eligible.shape != (n_pool,) or eligible.dtype != bool:
        raise ValueError("eligible must be None or a bool array of shape (%d,), got %s %s"
                         % (n_pool, eligible.dtype, eligible.shape))
    pool_rows = np.flatnonzero(eligible)
    if not _is_int(k) or not 1 <= k <= pool_rows.size:
        raise ValueError("k must be an int in [1, %d] (the eligible rows), got %r" % (pool_rows.size, k))

    # PT-REGION-01
    hits = np.zeros(n_pool, dtype=np.int64)
    radius = np.empty((n_members, n_w), dtype=np.float64)
    for m in range(n_members):
        nearest = NearestNeighbors(n_neighbors=int(k), algorithm="brute", metric="euclidean")
        distance, index = nearest.fit(z_pool[m, pool_rows]).kneighbors(z_node[m])   # (n_w, k), ascending
        radius[m] = distance[:, -1]
        hits += np.bincount(pool_rows[index.ravel()], minlength=n_pool)
    candidates = np.flatnonzero(hits)
    # by donor, then most hits first, then smallest row: the first row of each donor is kept
    order = candidates[np.lexsort((candidates, -hits[candidates], donor[candidates]))]
    _, first = np.unique(donor[order], return_index=True)
    rows = np.sort(order[first]).astype(np.int64)
    return {"rows": rows, "hits": hits[rows], "radius": radius, "n_candidates": int(candidates.size)}


def calibration_gap(hpd, levels=LEVELS) -> float:
    """g_S = (1 / L) sum_l | c_S(a_l) - a_l |, with c_S(a) = (1 / n) #{ i : h_i <= a }.

    hpd: float array (n,), n >= 1, values in [0, 1]; levels: increasing, in (0, 1).
    Returns a float in [0, 1]. Raises ValueError naming the argument for an
    empty or non-finite array, a value outside [0, 1], or levels that are not
    increasing in (0, 1).
    """
    # PT-GAP-01
    return float(_gap(_checked_hpd(hpd, "hpd"), _checked_levels(levels)))


def null_test(hpd_region, hpd_bulk, n_null, rng, levels=LEVELS):
    """The region's gap against sets of its size drawn from region and bulk together.

    U = the n_r + n_b values together; for j = 1, ..., n_null: U_j = n_r values
    drawn from U uniformly without replacement, g_j = the gap of U_j;
        p = (1 + #{ j : g_j >= g_R }) / (1 + n_null).
    By scipy.stats.permutation_test((hpd_region, hpd_bulk), statistic,
    permutation_type="independent", alternative="greater", vectorized=True,
    n_resamples=n_null, random_state=rng), the statistic being the gap of the
    first sample; p is its pvalue and the g_j its null_distribution.

    hpd_region: float64 (n_r,); hpd_bulk: float64 (n_b,); both in [0, 1];
    n_null: int >= 1; rng: numpy.random.Generator.
    Returns (p, null): p a float in (0, 1]; null float64 (n_null,). Gaps equal
    up to roundoff count as g_j >= g_R (SciPy's comparison).
    Raises ValueError as calibration_gap does, for either array; naming n_null
    when it is not an int >= 1; and naming hpd_region and hpd_bulk when either
    holds fewer than two values or when together they admit no more than
    n_null distinct partitions (SciPy would enumerate them: a shorter null and
    a p without its "+ 1"). The sets are drawn, never enumerated.
    """
    region = _checked_hpd(hpd_region, "hpd_region")
    bulk = _checked_hpd(hpd_bulk, "hpd_bulk")
    a = _checked_levels(levels)
    if not _is_int(n_null) or n_null < 1:
        raise ValueError("n_null must be an int >= 1, got %r" % (n_null,))
    if min(region.size, bulk.size) < 2:
        raise ValueError("hpd_region and hpd_bulk must hold two or more values each, got %d and %d"
                         % (region.size, bulk.size))
    n_partitions = math.comb(region.size + bulk.size, region.size)
    if n_partitions <= n_null:      # SciPy would enumerate the partitions instead of drawing
        raise ValueError("hpd_region and hpd_bulk (%d and %d values) admit only %d distinct partitions, "
                         "not more than n_null = %d" % (region.size, bulk.size, n_partitions, n_null))

    def statistic(region, bulk, axis):
        return _gap(np.moveaxis(region, axis, -1), a)

    # PT-NULL-01
    result = permutation_test((region, bulk), statistic, permutation_type="independent",
                              alternative="greater", vectorized=True, n_resamples=int(n_null),
                              batch=max(1, _BATCH_VALUES // (region.size + bulk.size)), random_state=rng)
    return float(result.pvalue), np.asarray(result.null_distribution, dtype=np.float64)


def node_need(hpd_region, hpd_bulk, cfg: NeedConfig, rng) -> dict:
    """The need of one node: p, the excess, the sensitivity and the bound.

    excess e = g_R - median_j g_j; sensitivity s = quantile_0.95(g_j) - median_j g_j
    (numpy.median and numpy.quantile of the null's gaps of null_test with
    cfg.n_null and cfg.levels); bound b = g_R + s - g_B, g_B the bulk's gap.

    Returns {"n_region": int, "n_bulk": int, "gap_region": float, "gap_bulk":
    float, "null_median": float, "null_q95": float, "excess": float,
    "sensitivity": float, "bound": float, "p": float}; when n_region <
    cfg.n_min the last six are None and no null is drawn (rng is not used).
    Raises ValueError as calibration_gap and null_test do, and naming the
    field for a cfg outside its ranges (k 1 to 100; levels increasing in
    (0, 1); n_null >= 199; alpha in (0, 0.5]; delta in (0, 0.5); n_min >= 10).
    """
    _check_config(cfg)
    region = _checked_hpd(hpd_region, "hpd_region")
    bulk = _checked_hpd(hpd_bulk, "hpd_bulk")
    need = {"n_region": int(region.size), "n_bulk": int(bulk.size),
            "gap_region": calibration_gap(region, cfg.levels), "gap_bulk": calibration_gap(bulk, cfg.levels),
            "null_median": None, "null_q95": None, "excess": None, "sensitivity": None,
            "bound": None, "p": None}
    if region.size < cfg.n_min:
        return need
    p, null = null_test(region, bulk, cfg.n_null, rng, cfg.levels)
    # PT-NEED-02
    median, q95 = float(np.median(null)), float(np.quantile(null, 0.95))
    need.update(null_median=median, null_q95=q95, excess=need["gap_region"] - median,
                sensitivity=q95 - median, p=p)
    need["bound"] = need["gap_region"] + need["sensitivity"] - need["gap_bulk"]
    return need


def verdicts(needs, cfg: NeedConfig) -> list:
    """The verdict of every node of a family tested together.

    Over the J nodes whose p is not None: q = the Benjamini-Hochberg adjustment
    of their p-values (npe_local.benjamini_hochberg, plain; import _ptpath
    first). For each node, the first that applies: p is None -> TOO_FEW;
    q < alpha -> WORSE; bound <= delta -> AS_BULK; otherwise -> TOO_FEW.

    needs: a sequence of node_need outputs, one per node (not modified).
    Returns a list of dicts in the same order: each a copy of the node's dict
    with "q" (float, or None where p is None) and "verdict" (WORSE, AS_BULK or
    TOO_FEW).
    Raises ValueError naming n_null when J >= 1 and J >= cfg.alpha *
    (1 + cfg.n_null), equality included (tested as J >= alpha (1 + n_null)
    (1 - 1e-12)): with one bad node at the smallest p, 1 / (1 + n_null), and
    the others large, q = J / (1 + n_null), which is below alpha only when
    J < alpha (1 + n_null). Raises ValueError naming the field for a cfg
    outside its ranges, as node_need does.
    """
    _check_config(cfg)
    tested = [i for i, need in enumerate(needs) if need["p"] is not None]
    if tested and len(tested) >= cfg.alpha * (1 + cfg.n_null) * (1 - 1e-12):    # 1e-12: equality up to roundoff
        raise ValueError("n_null = %d is too small for J = %d nodes at alpha = %g: a single bad node needs "
                         "J < alpha (1 + n_null)" % (cfg.n_null, len(tested), cfg.alpha))
    q = [None] * len(needs)
    if tested:
        family = npe_local.benjamini_hochberg([needs[i]["p"] for i in tested], alpha=cfg.alpha)
        for i, adjusted in zip(tested, family.adjusted):
            q[i] = float(adjusted)
    # PT-VERDICT-02
    out = []
    for need, q_node in zip(needs, q):
        if q_node is None:
            verdict = TOO_FEW
        elif q_node < cfg.alpha:
            verdict = WORSE
        elif need["bound"] <= cfg.delta:
            verdict = AS_BULK
        else:
            verdict = TOO_FEW
        out.append(dict(need, q=q_node, verdict=verdict))
    return out
