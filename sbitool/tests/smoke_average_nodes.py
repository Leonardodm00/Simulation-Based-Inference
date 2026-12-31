#!/usr/bin/env python3
"""Smoke script of block E8's average over nodes (specs/SPEC.md "Blocks E8, V3d, G4c"; D-350),
without a project, a model or a sampler:

    cd <repo> && PYTHONDONTWRITEBYTECODE=1 python3 sbitool/tests/smoke_average_nodes.py

Three nodes, k = 1..3: S draws each, u ~ N(m_k, SD_k R_k SD_k) in (0, 1)^3 with known means m_k and
correlation matrices R_k. It averages, with poststruct.average_nodes, the three correlation matrices,
the pairs' densities, the one- and two-dimensional conditional densities (here Gaussians on a grid
of each node's own) and a matrix with a cell that one node lacks; prints the mean correlation matrix
beside numpy's and beside the correlation of the POOLED draws, which is another matrix because the
means m_k differ; and exits 1 on a mismatch.

Pure ASCII, LF only.
"""

import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

import numpy as np  # noqa: E402

from sbitool import conditionals as CO  # noqa: E402
from sbitool import poststruct as PS  # noqa: E402

S, G, SEED = 4000, 50, 20261231
MEANS = np.array([[0.25, 0.30, 0.50], [0.50, 0.50, 0.50], [0.75, 0.70, 0.50]])
SD = 0.04
RHO = (-0.6, 0.0, 0.3)          # corr(u_1, u_2) in node k; u_3 is independent of both
TOL_R = 0.05                    # a sampled correlation against RHO: more than 3 / sqrt(S)


def nodes():
    """[(S, 3) float64] the draws of the three nodes."""
    rng, out = np.random.default_rng(SEED), []
    for m, rho in zip(MEANS, RHO):
        C = np.eye(3)
        C[0, 1] = C[1, 0] = rho
        out.append(rng.multivariate_normal(m, SD ** 2 * C, size=S))
    return out


def gaussian(mean, sd, n):
    """(grid, curve) of a normal density over mean +- 4 sd, normalised by the sum rule (C1)."""
    g = np.linspace(mean - 4 * sd, mean + 4 * sd, n)
    f = np.exp(-0.5 * ((g - mean) / sd) ** 2)
    return g, f / (f.sum() * (g[1] - g[0]))


def main():
    bad = []

    def check(what, ok):
        print("%-72s %s" % (what, "ok" if ok else "MISMATCH"))
        if not ok:
            bad.append(what)
    draws = nodes()
    R = [PS.correlation(U)["r"] for U in draws]
    avg = PS.average_nodes(R, "number", holes=True)
    pooled = np.corrcoef(np.concatenate(draws), rowvar=False)
    for name, M in (("mean of the 3 matrices (average_nodes)", avg["mean"]),
                    ("the same by numpy.mean", np.mean(R, axis=0)),
                    ("correlation of the pooled draws (another quantity)", pooled)):
        print("%s\n%s" % (name, np.array2string(M, precision=4, suppress_small=True)))
    check("the mean matrix is numpy's, bit for bit", avg["mean"].tobytes()
          == np.mean(R, axis=0).tobytes())
    check("its sd, least and greatest are numpy's", all(np.array_equal(avg[k], v) for k, v in (
        ("sd", np.std(R, axis=0, ddof=1)), ("min", np.min(R, axis=0)), ("max", np.max(R, axis=0)))))
    check("unit diagonal, positive semi-definite", np.allclose(np.diag(avg["mean"]), 1, atol=1e-12)
          and np.linalg.eigvalsh(avg["mean"]).min() > -1e-12)
    check("r_12 is the mean of the known -0.6, 0, 0.3", abs(avg["mean"][0, 1] - np.mean(RHO)) < TOL_R)
    check("the pooled draws give another r_12 (their means differ)",
          abs(pooled[0, 1] - avg["mean"][0, 1]) > 0.5)

    lim, tables = PS.pairs_on_common_bins(draws, [PS.limits(U) for U in draws])
    side = (lim[:, 1] - lim[:, 0]) / PS.PAIR_BINS
    pairs = PS.average_nodes(tables, "density")
    a, b = np.triu_indices(3, 1)
    check("the averaged pair densities integrate to 1",
          np.allclose(pairs["mean"].sum(axis=(1, 2)) * side[a] * side[b], 1, atol=1e-12))

    grids, curves = zip(*(gaussian(m, SD, G) for m in MEANS[:, 0]))
    knots, values = CO.on_common_knots(grids, curves)
    one = PS.average_nodes(values, "density")
    want = np.mean([np.interp(knots, g, f, left=0, right=0) for g, f in zip(grids, curves)], axis=0)
    each = np.mean([np.trapezoid(f, g) for g, f in zip(grids, curves)])
    print("1D conditional: %d knots, trapezoid integral %.12f, mean of the nodes' %.12f"
          % (knots.size, np.trapezoid(one["mean"], knots), each))
    check("1D: the mean of the linear interpolants at every knot, bit for bit",
          one["mean"].tobytes() == want.tobytes())
    check("1D: its integral is the mean of the nodes' integrals",
          abs(np.trapezoid(one["mean"], knots) - each) < 1e-12)

    def common(sds, n):
        gs, fs = zip(*(gaussian(m, sd, n) for m, sd in zip(MEANS[:, 0], sds)))
        return CO.on_common_grid(gs, gs, [np.outer(f, f) for f in fs], n)
    ga, gb, values = common((SD,) * 3, G)
    two = PS.average_nodes(values, "density")["mean"]
    check("2D: on a common grid the average sums to 1",
          abs(two.sum() * (ga[1] - ga[0]) * (gb[1] - gb[0]) - 1) < 1e-12)
    check("2D: a node that covers fewer than %d cells withholds the pair" % CO.MIN_COMMON_CELLS,
          common((SD, SD, SD / 40), G) is None)

    holed = [r.copy() for r in R]
    holed[1][0, 2] = holed[1][2, 0] = np.nan
    h = PS.average_nodes(holed, "number", holes=True)
    check("a cell that one node lacks is empty and counted, the others stand",
          np.isnan(h["mean"][0, 2]) and h["n_missing"][0, 2] == 1 and h["n_missing"].sum() == 2
          and h["mean"][0, 1] == avg["mean"][0, 1])
    print("SMOKE %s" % ("OK" if not bad else "FAILED: %d mismatch(es)" % len(bad)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
