"""Standalone check (not pipeline code): on which side of the diagonal does the TARP
curve of a too-narrow or too-broad posterior lie, as a function of the number of
parameters D and of the posterior's width s?

Model, chosen before running:
  mu_n      ~ U(0.2, 0.8)^D                       centre of the posterior of simulation n
  theta*_n  ~ N(mu_n, s^2 I_D)                    true parameter (analytic level: the exact posterior)
  theta_ns  ~ N(mu_n, (k s)^2 I_D), s = 1..S      draws of the estimated posterior; k = 0.5 too narrow,
                                                  k = 1 exact, k = 2 too broad
  r_n       ~ U(0, 1)^D                           reference point, independent of the data
  f_n       = (1/S) sum_s 1[ ||theta_ns - r_n|| < ||theta*_n - r_n|| ]
  curve(c)  = (1/N) sum_n 1[ f_n <= c ]           compared with the diagonal c

Result of the run recorded in the decision log (numpy 2.5.5, seeds below): see the two
printed tables.  Reading: at s = 0.05 the crossing of the diagonal near c = 0.5 that
D = 1, 2 show moves toward c = 0 as D grows; at D = 23 it comes back when s = 0.005
and the curve is one-sided when s = 0.10.  What sets the side is therefore the
posterior's width relative to its distance from the reference points, growing with
sqrt(D), not D alone.

Run:  python3 docs/tool/briefs/tarp_dimension_check.py
"""
import numpy as np

CFG = dict(
    N=4000,                               # simulations per curve
    S=200,                                # posterior draws per simulation
    levels=(0.1, 0.3, 0.5, 0.7, 0.9),     # credibility levels c at which the curve is read
    # experiment 1: the number of parameters, at one width
    seed_1=0, s_1=0.05, dims_1=(1, 2, 5, 23), widths_1=(0.5, 1.0, 2.0),
    # experiment 2: the width, at 23 parameters
    seed_2=1, D_2=23, s_values_2=(0.005, 0.05, 0.10), widths_2=(0.5, 2.0),
)


def curve_minus_diagonal(rng, D, k, s, cfg):
    """curve(c) - c at cfg['levels'] for one configuration (D parameters, width factor k, width s)."""
    N, S = cfg["N"], cfg["S"]
    mu = rng.uniform(0.2, 0.8, (N, D))
    truth = mu + s * rng.standard_normal((N, D))
    draws = mu[:, None, :] + k * s * rng.standard_normal((N, S, D))
    r = rng.uniform(0, 1, (N, D))
    closer = np.linalg.norm(draws - r[:, None, :], axis=2) < np.linalg.norm(truth - r, axis=1)[:, None]
    f = closer.mean(1)
    return [float((f <= c).mean() - c) for c in cfg["levels"]]


def main(cfg=CFG):
    fmt = lambda v: "  ".join("%+.3f" % x for x in v)
    print("curve minus diagonal at credibility levels", cfg["levels"],
          "; N =", cfg["N"], "simulations, S =", cfg["S"], "draws")
    print("experiment 1: s = %.3f" % cfg["s_1"])
    rng = np.random.default_rng(cfg["seed_1"])
    for k in cfg["widths_1"]:
        for D in cfg["dims_1"]:
            print("width x%.1f  D=%2d  " % (k, D) + fmt(curve_minus_diagonal(rng, D, k, cfg["s_1"], cfg)))
    print("experiment 2: D = %d" % cfg["D_2"])
    rng = np.random.default_rng(cfg["seed_2"])
    for k in cfg["widths_2"]:
        for s in cfg["s_values_2"]:
            print("width x%.1f  s=%.3f  " % (k, s) + fmt(curve_minus_diagonal(rng, cfg["D_2"], k, s, cfg)))
    print("binomial sd of one point: at most %.3f" % (0.5 / np.sqrt(cfg["N"])))


if __name__ == "__main__":
    main()
