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
PT-NULL-01 in null_test; PT-NEED-01 in node_need; PT-VERDICT-01 in verdicts.

Pure ASCII, LF only.
"""

from dataclasses import dataclass
from typing import Tuple

import numpy as np  # noqa: F401

LEVELS = tuple(j / 20.0 for j in range(1, 20))   # 0.05, 0.10, ..., 0.95

WORSE = "worse than the bulk"
AS_BULK = "as the bulk"
TOO_FEW = "too few to tell"


@dataclass(frozen=True)
class NeedConfig:
    """Parameters of the rule of need. Contract: fields and defaults are fixed by the SPEC."""

    k: int = 8                           # nearest eligible rows per aimed window and member; 1 to 100
    levels: Tuple[float, ...] = LEVELS   # increasing, in (0, 1)
    n_null: int = 2000                   # sets drawn for the null; >= 199
    alpha: float = 0.05                  # level of the Benjamini-Hochberg rule over the nodes; in (0, 0.5]
    delta: float = 0.05                  # excess to be excluded before a node is "as the bulk"; in (0, 0.5)
    n_min: int = 30                      # fewer region rows than this: no test; >= 10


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
    # PT-REGION-01
    raise NotImplementedError


def calibration_gap(hpd, levels=LEVELS) -> float:
    """g_S = (1 / L) sum_l | c_S(a_l) - a_l |, with c_S(a) = (1 / n) #{ i : h_i <= a }.

    hpd: float array (n,), n >= 1, values in [0, 1]; levels: increasing, in (0, 1).
    Returns a float in [0, 1]. Raises ValueError naming the argument for an
    empty or non-finite array, a value outside [0, 1], or levels that are not
    increasing in (0, 1).
    """
    # PT-GAP-01
    raise NotImplementedError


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
    # PT-NULL-01
    raise NotImplementedError


def node_need(hpd_region, hpd_bulk, cfg: NeedConfig, rng) -> dict:
    """The need of one node: p, the excess and the sensitivity.

    excess e = g_R - median_j g_j; sensitivity s = quantile_0.95(g_j) - median_j g_j
    (numpy.median and numpy.quantile of the null's gaps of null_test with
    cfg.n_null and cfg.levels).

    Returns {"n_region": int, "n_bulk": int, "gap_region": float, "gap_bulk":
    float, "null_median": float, "null_q95": float, "excess": float,
    "sensitivity": float, "p": float}; when n_region < cfg.n_min the last five
    are None and no null is drawn (rng is not used).
    Raises ValueError as calibration_gap and null_test do, and naming the
    field for a cfg outside its ranges (k 1 to 100; levels increasing in
    (0, 1); n_null >= 199; alpha in (0, 0.5]; delta in (0, 0.5); n_min >= 10).
    """
    # PT-NEED-01
    raise NotImplementedError


def verdicts(needs, cfg: NeedConfig) -> list:
    """The verdict of every node of a family tested together.

    Over the J nodes whose p is not None: q = the Benjamini-Hochberg adjustment
    of their p-values (npe_local.benjamini_hochberg, plain; import _ptpath
    first). For each node, the first that applies: p is None -> TOO_FEW;
    q < alpha -> WORSE; e + s <= delta -> AS_BULK; otherwise -> TOO_FEW.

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
    # PT-VERDICT-01
    raise NotImplementedError
