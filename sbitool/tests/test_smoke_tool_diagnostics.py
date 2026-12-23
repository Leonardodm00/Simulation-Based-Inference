#!/usr/bin/env python3
"""Smoke test of block 88: the Network diagnostics engine
(sbitool/diagnostics.py; specs/SPEC.md block 88, checks T88*).

The held-out arrays are SYNTHETIC, with a posterior whose calibration is known
(the frame's construction, docs/tool/prototype/frames/diagnostics/
diag_data.py): in the probit coordinate y = Phi^-1(theta) the uniform prior is
N(0, 1); x = y* + s_k eps per parameter k, so that the exact posterior is
N(x / (1 + s_k^2), sd_k^2), sd_k^2 = s_k^2 / (1 + s_k^2). A member's posterior
is N(mean + (delta_m + b_k) sd_k, (f sd_k)^2 (1 - delta^2)), delta_m ~ N(0,
delta^2): exact for f = 1, b = 0, delta = 0; over-confident for f < 1; shifted
for b != 0. They are written as an evaluation's samples folder (block 35's
SIM_ARRAYS and its JSON) and read by load_evaluation; the bundle is duck-typed.
The checks T88e* use block 41's fixture: a real bundle and a real evaluation of
two small networks.

SEED was fixed before the first run. Tolerances, fixed before the first run:
    T88a    exact (0) where both sides call one function on the same arrays;
            1e-12 where the test recomputes in plain numpy
    T88b    the engine's own bands: a 95 % band fails an exact posterior for at
            most one seed in twenty, so one seed is fixed
    T88g    share of 400 exact posteriors outside the 95 % band: <= 0.08 with one
            row per network (0.05 + 3 standard errors 0.011), >= 0.15 with the two
            rows used as independent (expected about 0.3)

Checks: see CHECKS; each function's docstring says what it holds.

Run
    PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 python3 \\
        sbitool/tests/test_smoke_tool_diagnostics.py [check ...]
        Prints a PASS / FAIL / ERROR / SKIP table, then the full message of
        every failure. Exit 1 if any check failed or errored.
        REC_FIXTURE=<a kept fixture> reuses it (T88e*).

Pure ASCII, LF only.
"""

import glob
import json
import os
import shutil
import sys
import tempfile
import time
import traceback
import types
import unittest

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.abspath(os.path.join(_HERE, "..", ".."))
if _REPO not in sys.path:
    sys.path.insert(0, _REPO)

import numpy as np  # noqa: E402
from scipy import special, stats  # noqa: E402

from sbitool import diagnostics as D  # noqa: E402
from sbitool import problems as PB  # noqa: E402
from sbitool import project as PR  # noqa: E402
from sbitool import results as RE  # noqa: E402
from sbitool import stepping as ST  # noqa: E402
from sbitool import toolconfig as TC  # noqa: E402

SEED = 20261222          # every random number of this file derives from it
TOL = 1e-12
P_, M_, PER, NT = 12, 5, 40, 400      # parameters, members, draws per member, networks
D_Z = 16
SHIFTED = {2: 0.9, 5: 0.9}            # parameter -> shift in posterior sds
STEM = "S-A1_A1"
_TMP, _CASES, _T41 = [], {}, []
_REAL_BUNDLE = D._bundle


def _tmpdir(tag):
    d = tempfile.mkdtemp(prefix="sbitool_%s_" % tag)
    _TMP.append(d)
    return d


def _cleanup():
    D._bundle = _REAL_BUNDLE
    for d in _TMP:
        shutil.rmtree(d, ignore_errors=True)
    if _T41:
        _T41[0]._cleanup()


# ------------------------------------------------------------ the synthetic evaluation
def _log_phi(y):
    return np.sum(-0.5 * y ** 2 - 0.5 * np.log(2 * np.pi), axis=-1)


def _sim(seed, rows=1, f=1.0, shift=None, delta=0.0, f_class0=None, n_nets=NT, classes=True,
         out_of_box=2):
    """SIM_ARRAYS of n_nets networks of 3 rows each, the first `rows` of each
    drawn; `out_of_box` networks more have theta* = 1 on parameter 0. The class
    is the third of the best-informed parameter's true value, 0 everywhere when
    `classes` is False. f_class0: the width factor of class 0 only."""
    rng = np.random.default_rng(seed)
    s_k = np.exp(np.linspace(np.log(0.12), np.log(3.0), P_))
    G, R, S = n_nets + out_of_box, 3, M_ * PER
    n = G * R
    donor = np.repeat(np.arange(G) + 100, R)
    ystar = np.repeat(rng.standard_normal((G, P_)), R, axis=0)
    x = ystar + s_k * rng.standard_normal((n, P_))
    theta = special.ndtr(ystar)
    third = np.minimum(2, np.floor(theta[:, 0] * 3)).astype(np.int64)
    sd = np.sqrt(s_k ** 2 / (1 + s_k ** 2))
    b = np.zeros(P_)
    for k, v in (shift or {}).items():
        b[k] = v
    width = np.full(n, float(f))
    if f_class0 is not None:
        width[third == 0] = f_class0
    dm = delta * rng.standard_normal((n, M_, P_))
    mu = (x / (1 + s_k ** 2))[:, None, :] + (dm + b) * sd                     # (n, M, p)
    sdm = width[:, None] * sd * np.sqrt(1 - delta ** 2)                       # (n, p)

    def lq(y):              # y (n', T, p) at rows r: log q_m on the unit box, (n', T, M)
        r = np.arange(n) if y.shape[0] == n else draw_idx
        out = [np.sum(-0.5 * ((y - mu[r, m][:, None]) / sdm[r][:, None]) ** 2
                      - np.log(sdm[r][:, None]) - 0.5 * np.log(2 * np.pi), axis=-1)
               - _log_phi(y) for m in range(M_)]
        return np.stack(out, axis=-1)

    in_box = np.ones(n, dtype=bool)
    in_box[donor >= 100 + n_nets] = False
    theta[~in_box, 0] = 1.0
    occ = np.tile(np.arange(R), G)
    draw = occ < rows
    draw_idx = np.flatnonzero(draw)
    lm = lq(ystar[:, None])[:, 0]
    lm[~in_box] = -np.inf
    member = np.repeat(np.arange(M_), PER)
    y = mu[draw_idx][:, member] + sdm[draw_idx][:, None] \
        * rng.standard_normal((draw_idx.size, S, P_))
    lqd = lq(y)
    A = rng.standard_normal((M_, D_Z, P_)) / np.sqrt(P_)
    g = np.ones(P_)
    g[0] = 3.0
    z = np.stack([(g * x / np.sqrt(1 + s_k ** 2)) @ a.T + 0.25 * rng.standard_normal((n, D_Z))
                  for a in A])
    z /= np.linalg.norm(z, axis=2, keepdims=True)
    role = np.zeros(n, dtype=np.int8)
    role[rng.choice(n, size=30, replace=False)] = np.repeat([1, 2, 3], 10)
    z_idx = np.flatnonzero(draw | (role > 0))
    mix = special.logsumexp(lm, axis=1) - np.log(M_)
    out = {"rows": np.arange(n) * 2, "donor": donor, "well": donor, "cls": third * classes,
           "theta_ref": theta, "in_box": in_box, "logq_ref_members": lm, "logq_ref": mix,
           "calib": occ == 0, "draw": draw, "gate_role": role, "draw_idx": draw_idx,
           "draws": special.ndtr(y), "draw_member": member,
           "logq_draws": special.logsumexp(lqd, axis=2) - np.log(M_),
           "logq_draws_own": lqd[:, np.arange(S), member],
           "stats": x[draw_idx][:, :8], "z_idx": z_idx, "z": z[:, z_idx]}
    kinds = D._pipeline().ev_rec_sample.SIM_ARRAYS
    return dict((k, np.ascontiguousarray(out[k]).astype(kinds[k][1])) for k in kinds)


def _write_eval(folder, A, **over):
    """<stem>_sim.npz and <stem>_sample.json; returns the JSON's path."""
    os.makedirs(folder, exist_ok=True)
    np.savez(os.path.join(folder, STEM + "_sim.npz"), **A)
    js = {"n": A["rows"].size, "M": M_, "n_post": A["draws"].shape[1], "p": P_, "stem": STEM}
    js.update(over)
    path = os.path.join(folder, STEM + "_sample.json")
    with open(path, "w") as fh:
        json.dump(js, fh)
    return path


def _fake_bundle(sample_json):
    man = {"provenance": {"sample_json_sha256": RE.digest_file(sample_json)}, "M": M_, "p": P_,
           "parameters": {"names": ["par_%d" % k for k in range(P_)], "units": ["1"] * P_,
                          "bounds": None}}
    return types.SimpleNamespace(manifest=man, card="", training=lambda: None)


def _project(tag, A=None, model=b"a model"):
    """(project, samples folder): a project with a (duck-typed) model; A None:
    nothing loaded."""
    top = _tmpdir(tag)
    prj = PR.create(top, "prj")
    path = os.path.join(top, "m.sbibundle")
    with open(path, "wb") as fh:
        fh.write(model)
    prj.set_model(path)
    folder = os.path.join(top, "samples")
    if A is not None:
        b = _fake_bundle(_write_eval(folder, A))
        prj.fake = b
        D._bundle = lambda project: project.fake
        D.load_evaluation(prj, folder)
    return prj, folder


def _case(name):
    """The shared cases, each made once: exact, narrow, shifted, mixed (two rows
    per network, members that differ)."""
    if name not in _CASES:
        kw = {"exact": {}, "narrow": {"f": 0.75}, "shifted": {"shift": SHIFTED},
              "mixed": {"rows": 2, "delta": 0.15, "n_nets": 120}}[name]
        A = _sim(SEED, **kw)
        _CASES[name] = _project("d88_" + name, A) + (A,)
    return _CASES[name]


def _run(prj, step, **params):
    """(arrays, summary) of a step run with `params` {short key: value}."""
    p = dict(("diagnostics." + k.replace("__", "."), v) for k, v in params.items())
    D.run(prj, None, step, params=p)
    r = D.read(prj, None, step)
    json.dumps(r["summary"], allow_nan=False)
    return r["arrays"], r["summary"]


def _refused(fn, name, line, cls=D.DiagnosticsRefused):
    try:
        fn()
    except cls as exc:
        assert type(exc) is cls, type(exc)
        assert (exc.name, exc.line) == (name, line), (exc.name, exc.line)
        return exc
    raise AssertionError("not refused: %s, %s" % (name, line))


def _close(a, b, tol=TOL):
    a, b = np.asarray(a, dtype=np.float64), np.asarray(b, dtype=np.float64)
    assert a.shape == b.shape, (a.shape, b.shape)
    d = float(np.max(np.abs(a - b))) if a.size else 0.0
    assert d <= tol, "largest difference %.3g > %.3g" % (d, tol)


# ------------------------------------------------------------ T88a, T88f
def test_t88a_equals_pipeline():
    """T88a: each step equals the pipeline function called directly on arrays selected here from
    the evaluation (or plain numpy for what the engine composes)."""
    prj, _folder, A = _case("mixed")
    P = D._pipeline()
    S = 100
    first = np.array([np.flatnonzero(A["donor"][A["draw_idx"]] == g)[0]
                      for g in np.unique(A["donor"])])
    sel = first[A["in_box"][A["draw_idx"]][first]]
    cols = np.concatenate([np.arange(m * PER, m * PER + S // M_) for m in range(M_)])
    N = sel.size
    row = A["draw_idx"][sel]
    th, dr = A["theta_ref"][row], A["draws"][sel][:, cols].astype(np.float64)
    z0 = A["z"][0][np.searchsorted(A["z_idx"], row)].astype(np.float64)
    assert N == 120
    a, s = _run(prj, "coverage", draws__per_observation=S)
    h = np.mean(A["logq_draws"][sel][:, cols] >= A["logq_ref"][row][:, None], axis=1)
    _close(a["hpd"], h, 0)
    _close(a["curve"], [(h <= g).mean() for g in D.GRID], 0)
    for m in range(M_):
        c = np.arange(m * PER, m * PER + S // M_)
        hm = P.NL.hpd_values(A["logq_ref_members"][row, m], A["logq_draws_own"][sel][:, c])
        _close(a["curve_members"][m], [(hm <= g).mean() for g in D.GRID], 0)
    assert (s["N"], s["S"]) == (N, S)
    _close(s["eps"], np.sqrt(np.log(2 / 0.05) / (2 * N)))
    _close([s["dev"], s["signed"]], [np.abs(a["curve"] - D.GRID).max(),
                                     (a["curve"] - D.GRID).mean()])
    a, s = _run(prj, "sbc")
    r = (dr < th[:, None]).sum(axis=1)
    assert np.array_equal(a["ranks"], r)
    res = P.ND.simulation_based_calibration(th, dr)
    assert [q["verdict"] for q in s["per"]] == [q.verdict for q in res]
    for k in range(P_):
        u = np.sort((r[:, k] + 0.5) / (S + 1))
        i = np.arange(N)
        _close(s["per"][k]["D"], np.max([(i + 1) / N - u, u - i / N]))
        _close(a["diff"][k], [(u <= g).mean() - g for g in D.DIFF_GRID])
        want = np.bincount([v * 10 // (S + 1) for v in r[:, k]], minlength=10)
        assert np.array_equal(a["counts"][k], want)
    _close(s["eps_family"], np.sqrt(np.log(2 * P_ / 0.05) / (2 * N)))
    prob = np.r_[11, np.full(9, 10)] / 101.0
    # bin_prob against counting the ranks one by one (block 96b, P100-3), S + 1 no multiple of B
    counted = [sum(1 for v in range(S + 1) if v * 10 // (S + 1) == b) / (S + 1) for b in range(10)]
    assert s["bin_prob"] == counted == prob.tolist() and s["bins"] == 10, s["bin_prob"]
    _close(a["lo"], stats.binom.ppf(0.005, N, prob), 0)
    _close(a["hi"], stats.binom.ppf(0.995, N, prob), 0)
    a, s = _run(prj, "tarp")
    t = P.ND.tarp(th, dr, Z=A["stats"][sel], reference_mode="x", seed=0)
    _close(a["curve_x"], [(t.ecdf_x <= g).mean() for g in D.GRID], 0)
    assert s["x"]["ks_p"] == t.ks_pvalue and s["x"]["reference_mode"] == "x-dependent"
    refs = np.random.default_rng(D.SEED).uniform(size=th.shape)
    f = np.mean(np.linalg.norm(dr - refs[:, None], axis=2)
                < np.linalg.norm(th - refs, axis=1)[:, None], axis=1)
    _close(a["curve_random"], [(f <= g).mean() for g in D.GRID], 0)
    a, s = _run(prj, "recovery")
    q = np.quantile(dr, [0.1, 0.5, 0.9], axis=1)
    _close(np.stack([a["q10"], a["q50"], a["q90"]]), q, 0)
    _close(s["bias"], (q[1] - th).mean(axis=0) * np.sqrt(12))
    _close(s["rmse"], np.sqrt(((q[1] - th) ** 2).mean(axis=0) * 12))
    _close(s["inside"], ((q[0] <= th) & (th <= q[2])).mean(axis=0))
    a, s = _run(prj, "contraction")
    _close(a["c"], P.ND.posterior_contraction(th, dr).contraction, 0)
    each = 1 - dr.var(axis=1) / th.var(axis=0)
    _close(a["p10"], np.quantile(each, 0.1, axis=0))
    _close(a["p90"], np.quantile(each, 0.9, axis=0))
    assert s["n_informed"] == int((a["c"] >= 0.05).sum())
    a, s = _run(prj, "logprob")
    box = A["in_box"]
    assert s["n_out_of_box"] == 6 and s["n_in"] == box.sum() == 360 and s["n_nonfinite"] == 0
    _close(a["ens"], A["logq_ref"][box], 0)
    _close(a["members"], A["logq_ref_members"][box], 0)
    _close(s["mean_ens"], A["logq_ref"][box].mean())
    _close(s["mean_members"], A["logq_ref_members"][box].mean(axis=0))
    a, s = _run(prj, "spectrum")
    ev = np.sort(np.linalg.svd(z0 - z0.mean(axis=0), compute_uv=False) ** 2)[::-1]
    _close(a["share"], ev / ev.sum())
    assert s["r_eff"] == P.JD.effective_rank(z0)
    assert s["n"] == int(np.searchsorted(np.cumsum(ev / ev.sum()), 0.9)) + 1
    a, s = _run(prj, "embedding")
    U, sv, Vt = np.linalg.svd(z0 - z0.mean(axis=0), full_matrices=False)
    sg = np.sign(Vt[np.arange(3), np.abs(Vt[:3]).argmax(axis=1)])
    _close(a["scores"], U[:, :3] * sv[:3] * sg, 1e-10)
    cs = P.JD.cluster_scores(z0, A["cls"][row], seed=0)
    assert (s["ari"], s["silhouette"]) == (cs["ari"], cs["silhouette"])
    assert s["class_parameter"] is None
    assert s["class_from"] == "the bank's classes" and np.array_equal(a["cls"], A["cls"][row])
    a, s = _run(prj, "info")
    i = P.ND.information_spectrum(th, dr)
    _close(a["eig"], i.eigenvalues, 0)
    assert s["n_above"] == i.effective_rank
    a, s = _run(prj, "local")
    assert s["experimental"] is True and s["k"] == 50 and s["N"] == N and len(s["inside"]) == 3
    ref = P.NL.local_coverage_test(h, z0, z0[a["picks"]], n_neighbors=50)
    _close(a["curves"], ref.coverage_curves, 0)
    _close(a["p_value"], ref.pvalues, 0)
    for c, pick in enumerate(a["picks"]):
        near = np.argsort(np.linalg.norm(z0 - z0[pick], axis=1), kind="stable")[:50]
        _close(a["curves"][c], [(h[near] < g).mean() for g in a["alpha_grid"]])
        in_c = np.flatnonzero(A["cls"][row] == c)
        dist = np.linalg.norm(z0[in_c] - z0[in_c].mean(axis=0), axis=1)
        assert pick == in_c[dist.argmin()]
    _close(a["hi"], stats.binom.ppf(1 - 0.025 / 11, 50, a["alpha_grid"]) / 50)
    print("[T88a] N %d calibration rows, S %d, M %d: the ten steps equal the direct calls"
          % (N, S, M_))


def test_t88f_draws():
    """T88f: S = 50 with M = 5 takes the first 10 stored draws of each member; S = 52 and S above
    n_post are refused; the wider range of the held-out arrays is accepted."""
    prj, _folder, A = _case("mixed")
    cols = D._draw_columns(A["draw_member"], M_, 50)
    assert np.array_equal(cols, np.concatenate([np.arange(m * PER, m * PER + 10)
                                                for m in range(M_)]))
    a, s = _run(prj, "recovery", draws__per_observation=50)
    sel = np.flatnonzero((A["calib"] & A["in_box"])[A["draw_idx"]])
    _close(a["q50"], np.median(A["draws"][sel][:, cols].astype(np.float64), axis=1))
    a, s = _run(prj, "coverage", draws__per_observation=200)      # above the static range
    assert s["S"] == 200
    key = D.K_DRAWS
    _refused(lambda: D.run(prj, None, "coverage", {key: 52}), "Draws per observation",
             "52 is not a multiple of the 5 networks")
    _refused(lambda: D.run(prj, None, "coverage", {key: 250}), "Draws per observation",
             "250 is above the 200 draws the arrays hold")
    _refused(lambda: D.run(prj, None, "coverage", {key: 75}), "Configuration",
             "%s: 75 is not 50 plus a multiple of 50" % key, cls=TC.ConfigRefused)
    print("[T88f] S 50 takes 10 of each member's %d draws; 52, 250 and 75 refused" % PER)


# ------------------------------------------------------------ T88b
def _verdicts(prj):
    cov, sbc = _run(prj, "coverage")[1], _run(prj, "sbc")[1]
    return cov, sbc, _run(prj, "tarp")[1]


def test_t88b_exact():
    """T88b: an exact posterior, 400 networks: coverage, both TARP curves and the SBC family inside
    their bands; about 80 % of the truths in the 80 % intervals."""
    prj, _folder, _A = _case("exact")
    cov, sbc, tarp = _verdicts(prj)
    print("[T88b] exact, SEED %d: coverage dev %.4f, TARP random %.4f, x %.4f, band %.4f; SBC "
          "n_out %d, n_family %d" % (SEED, cov["dev"], tarp["random"]["dev"], tarp["x"]["dev"],
                                    cov["eps"], sbc["n_out"], sbc["n_family"]))
    assert cov["N"] == NT and cov["inside"], cov
    assert tarp["random"]["inside"] and tarp["x"]["inside"], tarp
    assert sbc["n_family"] == 0, sbc
    inside = np.array(_run(prj, "recovery")[1]["inside"])
    # q10, q90 of S = 100 draws: the truth lies between them with probability 0.79 (linear
    # quantiles); 4 standard errors of a share of 400 are 0.08
    assert np.all(np.abs(inside - 0.79) < 0.08), inside


def test_t88b_overconfident():
    """T88b: every member's width times 0.75: coverage below the diagonal and outside its band, SBC
    names the parameters too narrow."""
    prj, _folder, _A = _case("narrow")
    cov, sbc, _tarp = _verdicts(prj)
    shapes = [q["shape"] for q in sbc["per"] if q["out"]]
    print("[T88b] width x 0.75: signed %.4f, dev %.4f (band %.4f); SBC out: %s"
          % (cov["signed"], cov["dev"], cov["eps"], shapes))
    assert cov["signed"] < 0 and not cov["inside"]
    assert set(shapes) <= {"too narrow", "not uniform"}, shapes


def test_t88b_shifted():
    """T88b: a posterior shifted by +0.9 sd on two parameters: exactly those are flagged, as biased
    high, in the pipeline's words too."""
    prj, _folder, _A = _case("shifted")
    _cov, sbc, _tarp = _verdicts(prj)
    fam = [k for k, q in enumerate(sbc["per"]) if q["fam"]]
    assert fam == sorted(SHIFTED), fam
    for k in fam:
        q = sbc["per"][k]
        assert q["out"] and q["shape"] == "biased high" and "biased HIGH" in q["verdict"], q
    bias = np.array(_run(prj, "recovery")[1]["bias"])
    assert all(bias[k] > 0 for k in fam)
    print("[T88b] +0.9 sd on %s: flagged %s, biased high" % (sorted(SHIFTED), fam))


def test_t88b_local():
    """T88b: only class 0 is over-confident (width x 0.4): the local curve at class 0 leaves its
    band below the diagonal; with one value of `cls` the classes are the thirds of the best
    contracted parameter."""
    prj, _folder = _project("d88_local", _sim(SEED + 1, f_class0=0.4, classes=False))
    D.run(prj, None, "coverage")
    a, s = _run(prj, "local")
    d = (a["curves"] - a["alpha_grid"]).mean(axis=1)
    print("[T88b] local: inside %s, mean deviation %s, p %s" % (s["inside"], np.round(d, 3),
                                                               np.round(a["p_value"], 3)))
    assert s["class_from"] == "thirds of par_0" and s["classes"] == [0, 1, 2]
    e = _run(prj, "embedding")[1]
    assert s["class_parameter"] == 0 == e["class_parameter"], (s, e)
    assert not s["inside"][0] and d[0] < 0 and a["p_value"][0] < 0.05
    assert d[0] < d[1] and d[0] < d[2]


# ------------------------------------------------------------ T88g
def test_t88g_one_row_per_network():
    """T88g: an exact posterior that the data hardly inform, 100 networks of two rows, 400
    repetitions: the band of independent rows holds with one row per network and is too narrow for
    the two rows used as independent; the engine uses one."""
    rng = np.random.default_rng(SEED + 2)
    s, n, reps, S = 4.5, 100, 400, 100
    out1 = out2 = 0
    for _ in range(reps):
        y = np.repeat(rng.standard_normal(n), 2)
        x = y + s * rng.standard_normal(2 * n)
        draws = (x / (1 + s ** 2))[:, None] \
            + s / np.sqrt(1 + s ** 2) * rng.standard_normal((2 * n, S))
        u = ((draws < y[:, None]).sum(axis=1) + 0.5) / (S + 1)
        out1 += stats.kstest(u[::2], "uniform").statistic > D.dkw_halfwidth(n, 0.95)
        out2 += stats.kstest(u, "uniform").statistic > D.dkw_halfwidth(2 * n, 0.95)
    print("[T88g] an exact posterior outside its 95 %% band: %.3f with one row per network, %.3f "
          "with two rows used as independent" % (out1 / reps, out2 / reps))
    assert out1 / reps <= 0.08 and out2 / reps >= 0.15, (out1 / reps, out2 / reps)
    prj, _folder, A = _case("mixed")               # two draw rows per network
    info = D.read(prj, None, "heldout")["summary"]
    assert (info["n_d"], info["rows_per_network"], info["N"]) == (244, 2, 120), info
    for step in ("coverage", "sbc", "tarp"):
        s_ = _run(prj, step)[1]
        assert s_["N"] == 120, (step, s_["N"])
        _close(s_["eps"], D.dkw_halfwidth(120, s_["level"]), 0)


# ------------------------------------------------------------ T88c
def test_t88c_exact_values():
    """T88c: curve(1) = 1; the bins' probabilities sum to 1; T corrected = T - p / S; identical
    replicate draws give T = -p / S; a rank-one embedding gives r_eff = 1; the replicate numbers in
    plain numpy."""
    prj, _folder, A = _case("mixed")
    assert _run(prj, "coverage")[0]["curve"][-1] == 1.0
    for S, B in ((100, 10), (100, 20), (50, 40), (1000, 7)):
        b, prob = D.rank_bins(S, B)
        assert abs(prob.sum() - 1) <= TOL and b[0] == 0 and b[-1] == B - 1
        r = np.arange(S + 1)
        assert np.array_equal(b, [int(v) * B // (S + 1) for v in r])
    assert np.array_equal(np.round(D.rank_bins(100, 10)[1] * 101).astype(int), [11] + [10] * 9)
    on, s_on = _run(prj, "replicate", replicate__correct_mc=True)
    off, s_off = _run(prj, "replicate", replicate__correct_mc=False)
    S = 100
    _close(on["T"], off["T"] - P_ / S)
    assert s_on["n_pairs"] == 122 and on["counts"].sum() == 122 and on["edges"].size == 25
    cols = D._draw_columns(A["draw_member"], M_, S)
    for g in (0, 57, 121):
        d1, d2 = (A["draws"][2 * g + j][cols].astype(np.float64) for j in (0, 1))
        C = 0.5 * (np.cov(d1.T) + np.cov(d2.T))
        dl = d1.mean(axis=0) - d2.mean(axis=0)
        _close(off["T"][g] / (dl @ np.linalg.inv(2 * C) @ dl), 1.0, 1e-9)
        _close(off["p_eff"][g], P_ - 12 * np.trace(C), 1e-9)
    # an exact posterior's replicates: T near its target
    assert abs(s_on["median"]) < 0.2, s_on
    B = dict(A)
    B["draws"] = A["draws"].copy()
    B["draws"][1::2] = B["draws"][::2]
    B["z"] = (A["z"][:, :, :1] * np.linspace(1, 2, D_Z)).astype(np.float32)
    prj2, _f = _project("d88_c", B)
    a, s = _run(prj2, "replicate")
    _close(a["T"], np.full(122, -P_ / S))
    assert s["n_nonpositive"] == 122 and a["counts"][0] == 122
    sp = _run(prj2, "spectrum")[1]
    _close(sp["r_eff"], 1.0, 1e-9)
    assert sp["n"] == 1
    print("[T88c] median log10(T / p_eff) %.3f over %d pairs; exact values hold"
          % (s_on["median"], s_on["n_pairs"]))


# ------------------------------------------------------------ local_calibration
def test_local_calibration():
    """local_calibration from outside: the step at the step's own rows; at other embeddings, the
    neighbours by a plain sort, member 1's embedding only; the refusals."""
    prj, _folder, A = _case("mixed")
    cov, _s = _run(prj, "coverage")
    a, s = _run(prj, "local")
    H = D.read(prj, None, "heldout")["arrays"]
    sel = np.flatnonzero(H["calib"] & H["in_box"])
    r = D.local_calibration(prj, H["z"][:, sel][:, a["picks"]], 50, 0.95)
    for k in ("alpha_grid", "curves", "lo", "hi", "p_value"):
        _close(r[k], a[k], 0)
    assert list(r["inside"]) == s["inside"] and r["experimental"] is True
    z = np.random.default_rng(SEED + 3).standard_normal((M_, 7, D_Z))
    z /= np.linalg.norm(z, axis=2, keepdims=True)
    r = D.local_calibration(prj, z, 30, 0.9)
    assert (r["k"], r["N"], r["member"], r["level"]) == (30, 120, 1, 0.9)
    assert r["curves"].shape == (7, 11) and r["p_value"].shape == (7,)
    zc = H["z"][0, sel].astype(np.float64)
    for j in range(7):
        near = np.argsort(np.linalg.norm(zc - z[0, j], axis=1), kind="stable")[:30]
        _close(r["curves"][j], [(cov["hpd"][near] < g).mean() for g in r["alpha_grid"]])
    z2 = z.copy()
    z2[1:] = 0.0
    _close(D.local_calibration(prj, z2, 30, 0.9)["curves"], r["curves"], 0)
    one = D.local_calibration(prj, z[:, 3:4], 30, 0.9)       # a window's answer is its own
    _close(one["p_value"][0], r["p_value"][3], 0)
    _refused(lambda: D.local_calibration(prj, z[0], 30, 0.9), "Embeddings",
             "shape (7, 16), expected (5, n, 16) finite numbers")
    _refused(lambda: D.local_calibration(prj, z, 3, 0.9), "Too few neighbours",
             "3 held-out simulations around a point")
    _refused(lambda: D.local_calibration(prj, z, 30, 95), "Local band level",
             "95.0 is not a fraction in (0, 1)")
    bare, _f = _project("d88_bare")
    _refused(lambda: D.local_calibration(bare, z, 30, 0.9), "No held-out arrays",
             "load the evaluation or give a held-out bank")
    fresh, _f = _project("d88_fresh", A)
    _refused(lambda: D.local_calibration(fresh, z, 30, 0.9), "Expected coverage",
             "Network diagnostics, Expected coverage: not run")
    print("[local_calibration] equals the step; 7 other embeddings against a plain sort")


def _said_before(info, step, run):
    """The summary of `heldout` holds the refusal that the run of `step` gives."""
    try:
        run()
    except D.DiagnosticsRefused as exc:
        q = exc.as_problem()
        assert info["refused_steps"][step] == dict((k, q[k]) for k in ("name", "line", "what"))
    else:
        raise AssertionError("%s ran" % step)


def test_refused_steps():
    """refused_steps: the refusals that depend on the held-out arrays alone, at the bounds of each
    check; no parameter changes them, and one that a parameter can lift is not listed."""
    ok = {"N": 60, "p": 12, "M": 5, "n_post": 200, "n_pairs": 60}
    assert D.refused_steps(ok) == {}
    JD = D._pipeline().JD
    least = next(n for n in range(1, 60) if JD.spectrum_is_estimable(n, 12))
    for change, steps in (({"N": least}, []), ({"N": least - 1}, ["info"]),
                          ({"N": D.LOCAL_K_MIN}, ["info"]),
                          ({"N": D.LOCAL_K_MIN - 1}, ["local", "info"]),
                          ({"n_pairs": 0}, ["replicate"]),
                          ({"n_post": 14}, ["replicate"]), ({"n_post": 15}, [])):
        got = D.refused_steps(dict(ok, **change))
        assert list(got) == steps, (change, got)
        assert all(set(q) == {"name", "line", "what"} and all(q.values()) for q in got.values()), got
    print("[refused_steps] the information spectrum needs %d networks for 12 parameters" % least)


# ------------------------------------------------------------ T88d, the sequence
def test_t88d_load():
    """T88d: load_evaluation accepts the folder whose JSON the manifest names and refuses another
    one, damaged arrays and an absent file; the gate's parameters in row order; one row per
    network: replicate refused, the other ten run."""
    A = _sim(SEED + 4, n_nets=60)
    prj, folder = _project("d88_load", A)
    H = D.read(prj, None, "heldout")
    info = H["summary"]
    assert set(H["arrays"]) == set(D.HELDOUT_ARRAYS) | set(k for k, _r in D.GATE_ARRAYS)
    dims = {"n": 186, "n_d": 62, "n_post": 200, "M": M_, "p": P_, "d_z": D_Z, "8": 8}
    for k, (shape, dtype) in D.HELDOUT_ARRAYS.items():
        want = tuple(dims[t.strip()] for t in shape.strip("()").split(",") if t.strip())
        assert H["arrays"][k].shape == want and str(H["arrays"][k].dtype) == dtype, k
    assert (info["source"], info["heldout_by"], info["stem"]) == ("evaluation", "report split",
                                                                  STEM)
    assert (info["n"], info["n_d"], info["N"], info["rows_per_network"], info["n_pairs"]) \
        == (186, 62, 60, 1, 0), info
    assert list(info["refused_steps"]) == ["replicate"], info["refused_steps"]
    assert H["route"] == "hpc" and set(H["inputs"]) == {"model", "evaluation"}
    for r, (k, _role) in enumerate(D.GATE_ARRAYS, 1):
        assert np.array_equal(H["arrays"][k], A["theta_ref"][A["gate_role"] == r]), k
    d = A["draw_idx"]
    assert np.array_equal(H["arrays"]["z"], A["z"][:, np.searchsorted(A["z_idx"], d)])
    before = H["digest"]
    _refused(lambda: D.run(prj, None, "replicate"), "No replicate pairs",
             "one row per simulated network")
    _said_before(info, "replicate", lambda: D.run(prj, None, "replicate"))
    for s in D.STEPS[1:-1]:
        _run(prj, s.id)
    st = D.states(prj)
    assert [st[s.id]["state"] for s in D.STEPS] == ["done"] * 11 + ["not_run"], st
    other = os.path.join(_tmpdir("d88_other"), "samples")
    _write_eval(other, A, note="another evaluation")
    _refused(lambda: D.load_evaluation(prj, other), "Another model's evaluation",
             "no <stem>_sample.json in %s is the one this model was exported from" % other)
    for change, line in (
            (dict(A, draws=A["draws"][:, :100]), "%s_sim.npz has n_post = 100, its JSON 200" % STEM),
            (dict(A, stats=A["stats"][:, :7]),
             "%s_sim.npz: stats is float32 (62, 7), not float32 (62, 8)" % STEM),
            (dict((k, v) for k, v in A.items() if k != "z"), "%s_sim.npz has no z" % STEM)):
        np.savez(os.path.join(folder, STEM + "_sim.npz"), **change)
        _refused(lambda: D.load_evaluation(prj, folder), "Damaged evaluation", line)
    with open(os.path.join(folder, STEM + "_sim.npz"), "r+b") as fh:
        fh.truncate(5000)
    _refused(lambda: D.load_evaluation(prj, folder), "Damaged evaluation",
             "%s_sim.npz cannot be read" % STEM)
    shutil.rmtree(folder)
    assert D.read(prj, None, "heldout")["digest"] == before, "a refusal changed the record"
    assert D.states(prj)["coverage"]["state"] == "done", "the folder need not stay"
    print("[T88d] accepted, ten steps run on one row per network, replicate refused; another "
          "evaluation and four kinds of damage refused")


def test_sequence():
    """The layout on stepping: refusals without a model or held-out arrays, the calibration split,
    too few draws, cancel, staleness by the model file and by a key, progress."""
    D._bundle = _REAL_BUNDLE
    prj = PR.create(_tmpdir("d88_none"), "prj")
    no_model = ("No model", "the project has no model file")
    _refused(lambda: D.run(prj, None, "coverage"), *no_model)
    _refused(lambda: D.load_evaluation(prj, "/nowhere"), *no_model)
    assert [p["name"] for p in D.problems(prj)] == ["No model"]
    prj, _f = _project("d88_empty")
    none = ("No held-out arrays", "load the evaluation or give a held-out bank")
    for step in ("coverage", "heldout"):
        _refused(lambda: D.run(prj, None, step), *none)
    assert [p["line"] for p in D.problems(prj)] == [none[1]]
    assert set(v["state"] for v in D.states(prj).values()) == {"not_run"}
    _refused(lambda: D.run(prj, None, "nope"), "Unknown step",
             "nope is not a step of Network diagnostics", cls=ST.StepRefused)
    A = _sim(SEED + 5, rows=2, n_nets=60)
    prj, folder = _project("d88_seq", A)
    for step in ("coverage", "spectrum", "logprob"):
        _refused(lambda: D.run(prj, None, step, {D.K_SET: "calibration"}), "Held-out set",
                 "the evaluation holds the report split only")
    _refused(lambda: D.run(prj, None, "local"), "Local calibration",
             "Network diagnostics, Expected coverage: not run", cls=ST.StepRefused)
    many = {"n_pairs": 3, "p": 12, "M": 5, "n_post": 40}
    _refused(lambda: D._check_replicate(10, many), "Too few draws", "10 draws for 12 parameters")
    try:
        D._check_replicate(10, many)
    except D.DiagnosticsRefused as exc:
        assert exc.values == {"draws": 10, "p": 12, "M": 5, "n_post": 40}, exc.values
    _refused(lambda: D.run(prj, None, "coverage", cancel=lambda: True), "Cancelled",
             "Expected coverage: cancelled", cls=PB.Cancelled)
    calls = []

    def later():
        calls.append(1)
        return len(calls) > 5
    _refused(lambda: D.run(prj, None, "replicate", cancel=later), "Cancelled",
             "Replicate consistency: cancelled", cls=PB.Cancelled)
    assert D.read(prj, None, "coverage") is None and D.read(prj, None, "replicate") is None
    seen = []
    rec = D.run(prj, None, "coverage", progress=seen.append)
    assert "arrays" not in rec and seen[-1]["done"] == 1, seen[-1]
    D.run(prj, None, "local")
    TC.set_value(prj, D.K_COVERAGE, 0.9)
    st = D.states(prj)
    assert (st["coverage"]["state"], st["local"]["state"]) == ("stale", "stale"), st
    TC.set_value(prj, D.K_COVERAGE, 0.95)
    assert D.states(prj)["local"]["state"] == "done"
    probs = D.problems(prj, params={D.K_SBC_BINS: 5, D.K_LOCAL_K: 16})
    assert [(p["name"], p["line"], p["severity"]) for p in probs] == [
        ("Few observations per bin", "about 12 per rank bin", "advise"),
        ("A wide neighbourhood", "16 of 60 observations per local estimate", "advise")], probs
    assert [p["values"] for p in probs] == [
        {"bins": 5, "N": 60, "rows_per_bin": D.ROWS_PER_BIN},
        {"k": 16, "N": 60, "share": D.LOCAL_SHARE}], probs
    assert D.problems(prj, params={D.K_SBC_BINS: 5, D.K_LOCAL_K: 15})[1:] == []
    probs = D.problems(prj, params={D.K_SET: "calibration", D.K_DRAWS: 250})
    assert [p["name"] for p in probs[:2]] == ["Held-out set", "Draws per observation"], probs
    assert probs[1]["values"]["draws"] == 250 and {"M", "n_post"} < set(probs[1]["values"]), probs
    with open(prj.describe(list_sources=False)["model"]["path"], "ab") as fh:
        fh.write(b"!")
    st = D.states(prj)
    assert st["heldout"] == {"state": "stale", "reasons": ["model: the model file changed"]}
    assert st["local"]["state"] == "stale"
    _refused(lambda: D.run(prj, None, "coverage"), "Expected coverage",
             "Network diagnostics, Held-out simulations: stale (model: the model file changed)",
             cls=ST.StepRefused)
    D.load_evaluation(prj, folder)
    assert D.states(prj)["heldout"]["state"] == "done"
    assert D.states(prj)["coverage"]["state"] == "stale"
    print("[sequence] refusals, cancel, staleness and advices as the entry says")


# ------------------------------------------------------------ T88e: a real bundle
def _t41():
    if not _T41:
        from sbitool.tests import test_smoke_tool_bundle as T41
        _T41.append(T41)
    return _T41[0]


def _fixture_project(tag, bundle_path, sim):
    prj = PR.create(_tmpdir(tag), "prj")
    prj.set_model(bundle_path)
    prj.add_source("simulations", sim, label="sims")
    return prj


def test_t88e_fixture():
    """T88e: on block 41's fixture bundle: load_evaluation accepts its evaluation; the steps on
    every stored draw equal block 36's metrics; compute_heldout gives the evaluation's arrays bit
    for bit, with one row per network and with every row; another bank is named; the refusals."""
    T41 = _t41()
    D._bundle = _REAL_BUNDLE
    c = T41._ctx()
    name = T41.ENSEMBLES[0]
    e, prov = T41._ensemble(name)
    sim = os.path.dirname(c["view"].sim_glob)
    bpath = c["bundles"][name][0]
    samples = os.path.join(c["out_root"], "samples")
    prj = _fixture_project("d88_fix", bpath, sim)
    rec = D.load_evaluation(prj, samples)
    assert rec["summary"]["stem"] == e.stem
    ev = D.read(prj, None, "heldout")["arrays"]
    n_post = rec["summary"]["n_post"]
    # the file's value, not `params`: stepping.config judges the file with the context first,
    # and the default (100) is above the fixture's n_post
    TC.set_value(prj, D.K_DRAWS, n_post, context={"heldout_arrays": {"n_post": n_post}})
    with np.load(os.path.join(c["out_root"], "metrics", "%s_sim.npz" % e.stem)) as m:
        sbc = _run(prj, "sbc")[0]
        assert np.array_equal(sbc["ranks"], m["sbc_ranks"])
        notes = _run(prj, "tarp")[1]["x"]["notes"]     # 8 networks, 10 parameters
        assert "fell back to random references" in notes[0], notes
        _close(-_run(prj, "logprob")[0]["ens"], m["nll_rows"], 0)
        cov = _run(prj, "coverage")[0]
        _close(cov["hpd"], m["gamma"][m["calib"] & m["in_box"]], 0)
    for s in ("recovery", "contraction"):
        _run(prj, s)
    for s in ("local", "spectrum", "embedding"):
        _run(prj, s)
    N = rec["summary"]["N"]
    _refused(lambda: _run(prj, "info"), "Too few held-out networks",
             "%d simulated networks for 10 parameters" % N)
    _said_before(rec["summary"], "info", lambda: _run(prj, "info"))
    assert set(rec["summary"]["refused_steps"]) == {"info", "replicate"}, rec["summary"]

    # computed here, one row per network: the evaluation's own choice. With the evaluation's
    # number of torch threads (its provenance holds it; verify.py does the same): on some CPUs one
    # convolution of the encoder gives other last bits with 1 thread than with 2 (found 2026-12-23
    # on the rebuilt machine: `ev_rec_metrics.compute` with one worker leaves this process at 1
    # thread, the evaluation sampled with 2), and the comparison below is of bits.
    import torch
    torch.set_num_threads(max(1, int(prov["torch_threads"])))
    r1 = D.compute_heldout(prj, "sims", rows_per_network=1)
    assert r1["summary"]["heldout_by"] == "report split", r1["summary"]
    assert "rows_per_network_asked" not in rec["summary"], "an evaluation is not asked for rows"
    assert (r1["summary"]["rows_per_network_asked"], r1["summary"]["rows_per_network"]) == (1, 1)
    assert set(r1["inputs"]) == {"model", "sim:sims"} and r1["route"] == "local"
    got = D.read(prj, None, "heldout")["arrays"]
    assert set(got) == set(D.HELDOUT_ARRAYS)
    for k in D.HELDOUT_ARRAYS:
        assert T41._bits_equal(got[k], ev[k]) or (
            k.startswith("all_logq") and np.abs(got[k] - ev[k]).max() == 0), k
    # every row a draw row, against an evaluation that drew every row
    import ev_rec_sample
    out = os.path.join(_tmpdir("d88_all"), "out")
    ecfg = T41._write_ecfg(c["F"]["ecfg_rec"], out, "all.json", sim_draw_rows_per_donor=None)
    ev_rec_sample.run(c["cfg"], ecfg, name, log=lambda t: None)
    r2 = D.compute_heldout(prj, "sims", rows_per_network=None)
    got = D.read(prj, None, "heldout")["arrays"]
    with np.load(glob.glob(os.path.join(out, "samples", "%s_sim.npz" % e.stem))[0]) as f:
        assert f["draws"].shape[0] == f["rows"].size == r2["summary"]["n_d"]
        for k in ("draws", "logq_draws", "logq_draws_own", "draw_member", "stats", "logq_ref"):
            assert T41._bits_equal(got[k], f[k]), k
    most = r2["summary"]["rows_per_network"]
    assert r2["summary"]["rows_per_network_asked"] is None and most >= 2, r2["summary"]
    assert r2["summary"]["n_pairs"] == N and D.states(prj)["heldout"]["state"] == "done"
    assert list(r2["summary"]["refused_steps"]) == ["info"], r2["summary"]["refused_steps"]
    a, s = _run(prj, "replicate")
    assert s["n_pairs"] == N

    # another bank: some of the shards, so another split; every row used
    part = os.path.join(_tmpdir("d88_part"), "part")
    os.makedirs(part)
    for f in sorted(glob.glob(c["view"].sim_glob))[:2]:
        for g in (f, f[:-4] + ".json"):
            shutil.copy(g, part)
    prj.add_source("simulations", part, label="part")
    r3 = D.compute_heldout(prj, "part")
    assert r3["summary"]["heldout_by"] == "another bank"
    assert r3["summary"]["rows_per_network_asked"] == 2, "the default, as asked"
    assert "Another bank" in [p["name"] for p in D.problems(prj)]
    os.remove(sorted(glob.glob(os.path.join(part, "*.npz")))[1])
    st = D.states(prj)["heldout"]
    assert st["reasons"] == ["sim:part: the simulations changed"], st
    shutil.rmtree(part)
    assert D.states(prj)["heldout"]["state"] == "done", "a bank that is gone is not compared"
    b = D._bundle(prj)
    b.card = b.card.replace("split_fracs:", "split_fracs: TODO\n  was:")
    _refused(lambda: D._split_of(b), "The split is unknown",
             "the model's card does not give its split_fracs")
    _refused(lambda: D.compute_heldout(prj, "nope"), "The simulations",
             "nope is not a simulations folder of this project")
    assert len(D.training(prj)["members"]) == 2
    from sbitool import bundle, session
    assert D.model(prj) == session.model_of(bundle.read(bpath))
    print("[T88e] %s: N %d, n_post %d; ranks, coverage and NLL equal block 36's; compute_heldout "
          "bit for bit with 1 row and with every row (%d); another bank named"
          % (name, N, n_post, r2["summary"]["n_d"]))


CHECKS = [(f.__name__, f) for f in (
    test_t88a_equals_pipeline, test_t88b_exact, test_t88b_overconfident, test_t88b_shifted,
    test_t88b_local, test_t88c_exact_values, test_t88d_load, test_t88e_fixture, test_t88f_draws,
    test_t88g_one_row_per_network, test_local_calibration, test_refused_steps, test_sequence)]


def main():
    rows, bad, t0 = [], 0, time.time()
    only = set(sys.argv[1:])
    try:
        for name, fn in CHECKS:
            if only and name not in only:
                continue
            t1 = time.time()
            try:
                fn()
                rows.append((name, "PASS", "", time.time() - t1))
            except unittest.SkipTest as exc:
                rows.append((name, "SKIP", str(exc), time.time() - t1))
            except AssertionError:
                bad += 1
                rows.append((name, "FAIL", traceback.format_exc()[-3000:], time.time() - t1))
            except Exception:
                bad += 1
                rows.append((name, "ERROR", traceback.format_exc()[-3000:], time.time() - t1))
    finally:
        _cleanup()
    print("| check | result | seconds |")
    print("|---|---|---|")
    for name, res, msg, dt in rows:
        print("| %s | %s | %.1f |" % (name, res, dt))
    for name, res, msg, dt in rows:
        if msg:
            print("\n== %s: %s\n%s" % (name, res, msg))
    print("\n%d of %d checks pass in %.0f s" % (sum(1 for r in rows if r[1] == "PASS"), len(rows),
                                               time.time() - t0))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
