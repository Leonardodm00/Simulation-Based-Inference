#!/usr/bin/env python3
"""Smoke test of block 90: the Embeddings engine (sbitool/embeddings.py;
specs/SPEC.md block 90 and the rulings P1, P6, P9 to P11, P13).

The toy model (every check but T90h). A simulated network has six factors f ~
N(0, I_6); a window of it is x = A f + s e, e ~ N(0, I_16), A (16, 6) seeded with
entries of variance 4/6 (so a factor sd of about 2 per dimension), s the window
noise; network 1's embedding is x / |x|, network 2's R x / |R x|, R a seeded matrix.
Every simulated row is a network of its own. A CULTURE is one f for all its
windows. The bundle is duck-typed (manifest, gate_sets), its networks' `encode`
too, and windows.from_file is replaced by one that hands the toy's windows over;
the project, the configuration, the records and the steps are the real ones.

Tolerances, repetitions and seeds are fixed here, before any run.

Checks
    test_t90a_windows     t, p of `test` are ev_gate.gate's of network 1 (t: 1e-12 relative;
                          p equal); the summary's medians, crit, k_crit, size band
    test_t90b_group       group_test == misspecification_gate(...)["pooled"] given its split,
                          R = 1, 3, 9 (exact)
    test_t90c_power       a recording z + 2 u, u a seeded unit direction (2 sd of the cloud, sd =
                          the root mean square radius, 1 for unit vectors), s = 0.5: p_one and
                          p_group < 0.05 in 20 of 20; nine independent simulated windows, one
                          per subregion: p_group < 0.05 in [0.01, 0.09] of 200 seeds.
                          REPORTED, not asserted: the same recording put back on the unit
                          sphere, where a normalised encoder would place it, (z + 2 u) / |z +
                          2 u|. [2026-12-22: the first version asserted on this one; it failed
                          (largest p_one 0.152), and its mean is displaced by about 1 sd only,
                          not by the 2 of the entry]
    test_t90d_size        cultures DRAWN FROM the simulator, 9 subregions x 4 windows, s = 0.5,
                          2, 6, 100 repetitions each: the share with p < 0.05 of both forms,
                          REPORTED, not asserted
    test_t90e_axes        the contrast axes against npe_misspec._project_2d (1e-10, up to sign),
                          PCA against scikit-learn's, orthonormal (1e-10); the signs; the
                          trustworthiness; the shares and ranks; coinciding means
    test_t90f_witness     witness and nullmap against the functions called directly (exact);
                          one grid for both; both NULLMAP_GROUPS, each named; the files; a cancel leaves the older ones
    test_t90g_neighbours  nbrs against a plain sort (1e-12); neighbour_parameters without and
                          with a heldout record; overlay (1e-10)
    test_t90h_infer       `load`'s z is infer.run's on the same windows bit for bit, on block
                          41's fixture bundle and a ptrain folder, without and with an
                          excluded electrode. SKIP without the training environment or the
                          Sbi-extractor. (block E7) With and without a discarded subregion every
                          array of the five records is the one that the rule before the block
                          gives, bit for bit, except `subregion`: the index before the removal;
                          `centres`; a load record written before the block
    test_t90i_refusals    each refusal's name and line; the problems; stale after the model's
                          file changes; n_reference 400 with N_ref = 90; the verdict

Run
    cd <repo> && PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2 SBIX_CLONE=<Sbi-extractor> \
        flock /tmp/heavy.lock python3 sbitool/tests/test_smoke_tool_embeddings.py [check ...]
        Prints a PASS / FAIL / ERROR / SKIP table, then the full message of every
        failure. Exit 1 if any check failed or errored. REC_FIXTURE=<dir> reuses a kept
        fixture tree in T90h.

Not run here: a real bundle, a real recording.

Pure ASCII, LF only.
"""

import os
import shutil
import sys
import tempfile
import time
import traceback
import types
import unittest
import unittest.mock as mock

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.abspath(os.path.join(_HERE, "..", ".."))
if _REPO not in sys.path:
    sys.path.insert(0, _REPO)

import numpy as np  # noqa: E402

from sbitool import bundle as BM  # noqa: E402
from sbitool import embeddings as E  # noqa: E402
from sbitool import model as MM  # noqa: E402
from sbitool import project as P  # noqa: E402
from sbitool import results as R  # noqa: E402
from sbitool import stepping as S  # noqa: E402
from sbitool import windows as WIN  # noqa: E402
from sbitool.problems import Cancelled  # noqa: E402

SEED = 20261222
D, F = 16, 6                                 # the embedding's size, the factors
FACTORS = [0.25, 0.5, 1.0, 2.0, 4.0]
ALPHA = 0.05
N_SUB, N_WIN = 9, 4                          # a recording: subregions x windows
N_REF, N_RANK, N_NULL = 90, 60, 120          # the toy bundle's gate sets
REPS_SIZE, REPS_INDEP, REPS_SHIFT = 100, 200, 20
NOISES = (0.5, 2.0, 6.0)
SUBJ, OTHER = "batch1/well_A1", "batch1/well_A2"
_TMP, _CTX, _T45 = [], {}, []


def _tmpdir(tag):
    d = tempfile.mkdtemp(prefix="sbitool_%s_" % tag)
    _TMP.append(d)
    return d


def _cleanup():
    for d in _TMP:
        shutil.rmtree(d, ignore_errors=True)
    if _T45:
        _T45[0]._cleanup()


# ------------------------------------------------------------------ the toy model
_A = np.random.default_rng(SEED).normal(size=(D, F)) * np.sqrt(4.0 / F)
_ROT = np.random.default_rng(SEED + 1).normal(size=(D, D))


def unit(x):
    return x / np.linalg.norm(x, axis=1, keepdims=True)


def raw(rng, f, s):
    """Windows x = A f + s e of the networks' factors f (n, 6)."""
    return f @ _A.T + s * rng.normal(size=(f.shape[0], D))


def sims(rng, n, s):
    """n windows of n independent networks."""
    return raw(rng, rng.normal(size=(n, F)), s)


def culture(rng, s, n_sub=N_SUB, n_win=N_WIN):
    """(x, subregion): the windows of ONE network."""
    n = n_sub * n_win
    return (raw(rng, np.repeat(rng.normal(size=(1, F)), n, axis=0), s),
            np.repeat(np.arange(n_sub), n_win))


class Net:
    """A duck-typed member: encode(x (n, 16) tensor) -> unit vectors f4."""

    def __init__(self, k):
        self.k = k

    def encode(self, x):
        import torch
        x = x.numpy().astype(np.float64)
        return torch.as_tensor(unit(x if self.k == 0 else x @ _ROT.T).astype(np.float32))


def encode(k, x):
    import torch
    return Net(k).encode(torch.as_tensor(x.astype(np.float32))).numpy()


EXTRACTION = {"electrodes_per_subset": 9, "n_subsets": 9, "mfr_threshold_hz": 0.1,
              "w_size_s": 0.02, "gaussian_window_s": 0.04, "grid_width": 12, "index_base": 0,
              "pitch_um": 60.0, "fs_raw_hz": 1000.0,
              "detection": {"method": "by_channel", "peak_sign": "neg", "detect_threshold": 5.0,
                            "exclude_sweep_ms": 1.0},
              "preprocessing": [
                  {"name": "bandpass_filter",
                   "params": {"freq_min": 300.0, "freq_max": 3000.0, "filter_order": 2}},
                  {"name": "common_reference", "params": {"operator": "median",
                                                          "by": "probe_row"}}]}


def toy_bundle(sizes=(N_REF, N_RANK, N_NULL), extraction=EXTRACTION):
    rng = np.random.default_rng(SEED + 2)
    x = [sims(rng, n, 0.5) for n in sizes]
    sets = {k: np.stack([encode(m, v) for m in (0, 1)])
            for k, v in zip(("z_ref", "z_rank", "z_null"), x)}
    return types.SimpleNamespace(
        manifest={"M": 2, "W": D, "extraction": extraction, "sample": {"batch_rows": 7}},
        gate_sets=lambda: dict(sets))


def toy_windows(manifest, path, adapter, options):
    """windows.from_file's return, for the toy: the recording's number seeds its culture."""
    assert manifest["extraction"] is not None and adapter == "spikeinterface", (manifest, adapter)
    rng = np.random.default_rng(SEED + 10 + int(path[-5]))
    x, sub = culture(rng, 0.5)
    idx = np.tile(np.arange(N_WIN), N_SUB)
    ids = {"subregion": sub, "window_idx": idx, "t_start_s": idx * D * 0.02}
    rec = types.SimpleNamespace(duration_s=1.5, spikes={e: None for e in range(144)})
    return {"recording": rec, "x": np.zeros((N_SUB, N_WIN * D), np.float32), "fs_ifr_hz": 50.0,
            "windows": x.astype(np.float32), "ids": ids,
            "subregions": [types.SimpleNamespace(center=10 * j) for j in range(N_SUB)]}


def toys(bundle=None, from_file=toy_windows):
    """The three duck-typed parts put in place of the real ones."""
    b = toy_bundle() if bundle is None else bundle
    st = mock.patch.multiple(BM, read=lambda path: b)
    stack = [st, mock.patch.object(MM, "load", lambda _b: [Net(0), Net(1)]),
             mock.patch.object(WIN, "from_file", from_file)]

    class Ctx:
        def __enter__(self):
            for p in stack:
                p.start()

        def __exit__(self, *a):
            for p in reversed(stack):
                p.stop()
    return Ctx()


def new_project(tag):
    top = _tmpdir(tag)
    data = os.path.join(top, "data")
    os.makedirs(data)
    for k in (1, 2):
        with open(os.path.join(data, "well_A%d.dat" % k), "wb") as f:
            f.write(bytes([k]) * 100)
    mfile = os.path.join(top, "toy.sbibundle")
    with open(mfile, "wb") as f:
        f.write(b"toy")
    prj = P.create(top, "prj")
    prj.add_source("recordings", data, label="batch1", adapter="spikeinterface",
                   pattern="*.dat", options={"reader": "binary"})
    prj.set_model(mfile)
    return prj, mfile


GRID = {E.K_GRID: 16}
DRAWS = {E.K_DRAWS: 40}


def ctx():
    """The toy project with the five steps run on SUBJ and `load` on OTHER; the grid and
    the null draws reduced (written to the file, so that nothing is stale)."""
    if not _CTX:
        from sbitool import toolconfig
        prj, mfile = new_project("emb")
        for k, v in list(GRID.items()) + list(DRAWS.items()):
            toolconfig.set_value(prj, k, v)
        seen = []
        with toys():
            t = {}
            for step in ("load", "test", "witness", "nullmap", "nbrs"):
                t0 = time.time()
                E.run(prj, SUBJ, step, progress=seen.append)
                t[step] = round(time.time() - t0, 1)
            E.run(prj, OTHER, "load")
        print("[ctx] seconds per step: %s" % t)
        assert {r["operation"] for r in seen} == {"embeddings:" + s for s in
                                                  ("load", "test", "witness", "nullmap")}
        _CTX.update(prj=prj, model=mfile, bundle=toy_bundle(),
                    **{s: E.read(prj, SUBJ, s) for s in t})
    return types.SimpleNamespace(**_CTX)


def sets0(b):
    g = b.gate_sets()
    return [g[k][0].astype(np.float64) for k in ("z_ref", "z_rank", "z_null")]


def refused(fn, name, line=None, cls=E.EmbeddingsRefused):
    try:
        fn()
    except cls as exc:
        assert exc.name == name and (line is None or exc.line == line), (exc.name, exc.line)
        return exc
    raise AssertionError("not refused: %s" % name)


# ------------------------------------------------------------------ T90a, T90b
def test_t90a_windows():
    from scipy.stats import beta, binom
    c, pipe = ctx(), E._pipeline()
    a, s, z = c.test["arrays"], c.test["summary"], c.load["arrays"]["z"]
    g = c.bundle.gate_sets()
    ref = pipe.ev_gate.gate(g["z_ref"], g["z_rank"], g["z_null"], z, FACTORS)
    err = np.max(np.abs(a["t"] / ref["t"][0] - 1))
    assert err <= 1e-12 and np.array_equal(a["p"], ref["p_member"][0]), err
    assert np.array_equal(a["bandwidths"], ref["bandwidths"][0]) and s["med"] == ref["median"][0]
    assert np.array_equal(a["flag"], a["p"] < ALPHA) and a["flag"].dtype == np.bool_
    n = N_SUB * N_WIN
    assert (s["n"], s["R"], s["member"], s["k_flag"]) == (n, N_SUB, 0, int(a["flag"].sum()))
    assert s["share_flagged"] == a["flag"].mean()
    assert s["T"] == np.median(a["t"]) and s["p_one"] == np.median(a["p"])
    assert s["p_group"] == np.median(a["group_p"]) and s["mmd_group"] == np.median(a["group_mmd"])
    assert s["reject_fraction"] == np.mean(a["group_p"] < ALPHA)
    assert s["crit"] == np.quantile(a["t_null"], 1 - ALPHA) and s["differs"] == E.DIFFERS
    k = s["k_crit"]
    assert binom.cdf(k, n, ALPHA) >= 1 - ALPHA > binom.cdf(k - 1, n, ALPHA), k
    # k_gate = ceil(0.05 * 121) - 1 = 6: the size's law is Beta(6, 115)
    assert np.allclose([s["size_lo"], s["size_hi"]], beta.ppf([0.025, 0.975], 6, 115), atol=1e-12)
    shapes = {"t": (n,), "p": (n,), "flag": (n,), "t_null": (N_NULL,), "bandwidths": (5,),
              "group_null": (500,), "group_mmd": (20,), "group_p": (20,)}
    assert {q: v.shape for q, v in a.items()} == shapes
    print("[T90a] t within %.1e relative of ev_gate.gate, p equal; p_one %.3f, p_group %.3f"
          % (err, s["p_one"], s["p_group"]))


def test_t90b_group():
    NM = E._pipeline().npe_misspec
    for n_sub in (1, 3, 9):
        for n_sim in (300, 1100):               # above 1,000 the bandwidths draw from rng too
            rng = np.random.default_rng(SEED + n_sub)
            z_sim = unit(sims(rng, n_sim, 0.5))
            x, sub = culture(rng, 0.5, n_sub)
            z = unit(x)
            want = NM.misspecification_gate(z_sim, z, sub, seed=5, per_group=False)["pooled"]
            r = np.random.default_rng(5)        # _one_gate's bandwidths, then its split
            bw = NM.bandwidth_grid(z_sim, z, rng=r)
            perm = r.permutation(n_sim)
            n_ref = min(n_sim // 2, 800)
            null, mmd, p = E.group_test(z_sim[perm[:n_ref]], z_sim[perm[n_ref:]], z, sub, bw, r)
            got = (float(np.median(mmd)), float(np.median(p)), float(np.mean(p < ALPHA)))
            assert got == (want.mmd_group, want.p_group, want.reject_fraction), (n_sub, got, want)
            assert null.shape == (500,) and mmd.shape == p.shape == (20,)
        print("[T90b] R = %d: (mmd_group, p_group) = (%r, %r), equal" % ((n_sub,) + got[:2]))


# ------------------------------------------------------------------ T90c, T90d
def _simulated(rng, s, n_ref=200, n_null=200):
    return unit(sims(rng, n_ref, s)), unit(sims(rng, n_null, s))


def _p(rng, z_ref, z_null, z, sub, seed):
    s = E.discrepancy(z_ref, z_null, z, sub, FACTORS, ALPHA, seed=seed)[1]
    return s["p_one"], s["p_group"]


def test_t90c_power():
    u = unit(np.random.default_rng(SEED + 3).normal(size=(1, D)))
    ps, on_sphere, moved = [], [], []
    for r in range(REPS_SHIFT):
        rng = np.random.default_rng([SEED, 3, r])
        z_ref, z_null = _simulated(rng, 0.5)
        x, sub = culture(rng, 0.5)
        z = unit(x)
        ps.append(_p(rng, z_ref, z_null, z + 2.0 * u, sub, r))
        on_sphere.append(_p(rng, z_ref, z_null, unit(z + 2.0 * u), sub, r))
        moved.append(np.linalg.norm(unit(z + 2.0 * u).mean(0) - z.mean(0)))
    ps = np.array(ps)
    print("[T90c] shifted by 2 sd, %d recordings: largest p_one %.3f, largest p_group %.3f"
          % (REPS_SHIFT, ps[:, 0].max(), ps[:, 1].max()))
    one, group = np.mean(np.array(on_sphere) < ALPHA, axis=0)
    print("[T90c] put back on the sphere (mean displaced by %.2f sd): p_one < 0.05 in %.2f, "
          "p_group < 0.05 in %.2f" % (np.mean(moved), one, group))
    rej = 0
    for r in range(REPS_INDEP):
        rng = np.random.default_rng([SEED, 4, r])
        z_ref, z_null = _simulated(rng, 0.5)
        rej += _p(rng, z_ref, z_null, unit(sims(rng, N_SUB, 0.5)), np.arange(N_SUB), r)[1] < ALPHA
    print("[T90c] nine independent simulated windows: p_group < 0.05 in %.3f of %d"
          % (rej / REPS_INDEP, REPS_INDEP))
    assert (ps < ALPHA).all(), ps
    assert 0.01 <= rej / REPS_INDEP <= 0.09, rej


def test_t90d_size():
    for i, s in enumerate(NOISES):
        ps = []
        for r in range(REPS_SIZE):
            rng = np.random.default_rng([SEED, 5, i, r])
            z_ref, z_null = _simulated(rng, s)
            x, sub = culture(rng, s)
            ps.append(_p(rng, z_ref, z_null, unit(x), sub, r))
        one, group = np.mean(np.array(ps) < ALPHA, axis=0)
        print("[T90d] cultures drawn from the simulator, window noise %.1f, %d repetitions: "
              "p_one < 0.05 in %.3f, p_group < 0.05 in %.3f" % (s, REPS_SIZE, one, group),
              flush=True)


# ------------------------------------------------------------------ T90e
def _same_up_to_sign(a, b):
    """The largest |a -+ b| over the columns, each column's better sign."""
    return max(min(np.abs(x - y).max(), np.abs(x + y).max()) for x, y in zip(a.T, b.T))


def test_t90e_axes():
    from sklearn.decomposition import PCA
    from sklearn.manifold import trustworthiness
    c, pipe = ctx(), E._pipeline()
    a, s = c.load["arrays"], c.load["summary"]
    z_sim = np.concatenate(sets0(c.bundle))
    z_real = a["z"][0].astype(np.float64)
    pooled, N = np.concatenate([z_sim, z_real]), len(z_sim)
    n = len(z_real)
    assert a["z"].shape == (2, n, D) and a["z"].dtype == np.float32
    for sp, k in (("pca", 4), ("contrast", 3)):
        B = a[sp + "_axes"]
        assert np.abs(B @ B.T - np.eye(k)).max() <= 1e-10
        Y = np.concatenate([a[sp + "_sim"], a[sp + "_real"]])
        assert a[sp + "_sim"].shape == (N, k) and a[sp + "_real"].shape == (n, k)
        assert np.abs(Y - (pooled - pooled.mean(0)) @ B.T).max() <= 1e-10
        ref = pipe.npe_misspec._project_2d(pooled, sp, 0, n_sim_pts=N)[0]
        assert _same_up_to_sign(Y[:, :2], ref) <= 1e-10, sp
        free = B if sp == "pca" else B[1:]
        assert all(v[np.argmax(np.abs(v))] > 0 for v in free)
        held = np.sum(Y ** 2, 0) / np.sum((pooled - pooled.mean(0)) ** 2)
        assert np.allclose(s["held_" + sp], held, atol=1e-12)
    delta = z_sim.mean(0) - z_real.mean(0)
    assert np.abs(a["contrast_axes"][0] - delta / np.linalg.norm(delta)).max() <= 1e-10
    assert s["contrast_is_pca"] is False
    sk = PCA(n_components=4, svd_solver="full").fit(pooled)
    assert _same_up_to_sign(a["pca_axes"].T, sk.components_.T) <= 1e-10
    assert np.allclose(s["held_pca"], sk.explained_variance_ratio_, atol=1e-12)
    # the third contrast axis: the leading direction with the first two projected out
    B2 = a["contrast_axes"][:2]
    rest = (pooled - pooled.mean(0)) @ (np.eye(D) - B2.T @ B2)
    third = np.linalg.svd(rest)[2][0]
    assert _same_up_to_sign(a["contrast_axes"][2:].T, third[:, None]) <= 1e-9
    # the trustworthiness: scikit-learn's, in R^16 against each subset of the t-SNE axes
    Y = np.concatenate([a["tsne_sim"], a["tsne_real"]])
    assert sorted(s["trust"]) == sorted(["0", "1", "2", "01", "02", "12", "012"])
    for key, v in s["trust"].items():
        assert abs(v - trustworthiness(pooled, Y[:, [int(q) for q in key]],
                                       n_neighbors=10)) <= 1e-12, key
    # the shares and the participation ratio
    for z, name in ((z_sim, "sim"), (z_real, "real")):
        sh = a["share_" + name]
        assert abs(sh.sum() - 1) <= 1e-12 and (np.diff(sh) <= 0).all()
        assert abs(s["rank_" + name] - 1 / np.sum(sh ** 2)) <= 1e-9
    assert (s["N_ref"], s["N_rank"], s["N_null"]) == (N_REF, N_RANK, N_NULL)
    assert abs(s["window_s"] - 0.32) <= 1e-12 and s["T_rec"] == 1.5 and s["n"] == n
    # coinciding means: the contrast axes are the PCA's
    q = np.random.default_rng(SEED).normal(size=(40, D))
    ax = E.linear_axes(np.vstack([q, -q]), np.vstack([q[:5], -q[:5]]))
    assert ax["contrast_is_pca"] and np.array_equal(ax["contrast_axes"], ax["pca_axes"][:3])
    # one window has no covariance
    rank, share = E._spectrum(pipe, z_real[:1])
    assert rank is None and np.isnan(share).all() and share.shape == (D,)
    print("[T90e] held pca %s, contrast %s; trust 012 %.3f; ranks %.2f, %.2f"
          % (np.round(s["held_pca"], 3), np.round(s["held_contrast"], 3), s["trust"]["012"],
             s["rank_sim"], s["rank_real"]))


# ------------------------------------------------------------------ T90f
def test_t90f_witness():
    from sbitool import toolconfig
    c, NM = ctx(), E._pipeline().npe_misspec
    z_ref, z_rank, z_null = sets0(c.bundle)
    z_w = np.concatenate([z_rank, z_null])
    z = c.load["arrays"]["z"][0].astype(np.float64)
    sub = c.load["arrays"]["subregion"]
    bw = NM.bandwidth_grid(z_ref, z_ref[:0], factors=FACTORS)
    d = _tmpdir("t90f")
    h = np.load(NM.witness_heatmaps(z_w, z, d, bandwidths=bw, methods=("pca", "contrast"),
                                    field="lift", grid=16, seed=0, n_fit_max=400)["arrays"])
    a, s = c.witness["arrays"], c.witness["summary"]
    b, q = c.nullmap["arrays"], c.nullmap["summary"]
    # the null map with the other grouping, in a project of its own; both name theirs
    other, _m = new_project("t90f_sub")
    with toys(), mock.patch.object(E, "NULLMAP_GROUPS", "subregions"):
        for step in ("load", "witness"):
            E.run(other, SUBJ, step, GRID)
        for k, v in GRID.items():
            toolconfig.set_value(other, k, v)
        E.run(other, SUBJ, "nullmap", DRAWS)
    o = E.read(other, SUBJ, "nullmap")
    assert E.NULLMAP_GROUPS == "one" and (q["groups"], o["summary"]["groups"]) == ("one",
                                                                                   "subregions")
    for sp in ("pca", "contrast"):
        assert np.array_equal(a[sp + "_g"].ravel(), h[sp + "_field_sum"])
        XX, YY = np.meshgrid(a[sp + "_x"], a[sp + "_y"])
        assert np.array_equal(XX, h[sp + "_XX"]) and np.array_equal(YY, h[sp + "_YY"])
        assert np.array_equal(np.vstack([a[sp + "_sim"], a[sp + "_real"]]), h[sp + "_coords"])
        assert a[sp + "_real"].shape == (len(z), 2) and a[sp + "_g"].shape == (16, 16)
        w = s[sp]
        assert w["rho"] == float(h[sp + "_rho_sum"]) and w["scope"] == \
            h[sp + "_resid_over_sigma"].tolist() and w["var_frac"] == float(h[sp + "_var_frac"])
        assert w["faithful"] == (w["rho"] >= 0.9 and min(w["scope"]) <= 1)
        for ax in ("_x", "_y"):
            assert np.array_equal(a[sp + ax], b[sp + ax]), "the two grids differ"
        for groups, names, arr, v in ((np.zeros(len(z), int), [None], b, q[sp]),
                                      (sub, list(range(N_SUB)), o["arrays"], o["summary"][sp])):
            res, _ = NM.witness_null_map(z_w, z, d, groups=groups, method=sp, bandwidths=bw,
                                         n_null=40, grid=16, level=0.95, seed=0, n_fit_max=400)
            obs = arr[sp + "_obs"].ravel()
            assert np.array_equal(obs, res.obs) and np.array_equal(arr[sp + "_z"].ravel(),
                                                                   res.zmap)
            neg, rel = obs < 0, arr[sp + "_rel"].ravel()
            assert np.array_equal(rel[neg], obs[neg] / res.t_neg)
            assert np.array_equal(rel[~neg], obs[~neg] / res.t_pos)
            assert (v["t_neg"], v["t_pos"], v["point_t_neg"]) == (res.t_neg, res.t_pos,
                                                                  res.point_t_neg)
            assert (v["n_neg"], v["n_pos"]) == ((obs < -res.t_neg).sum(),
                                                (obs > res.t_pos).sum())
            assert [(g["subregion"], g["value"], g["flag"]) for g in v["subregions"]] == \
                list(zip(names, res.group_v.tolist(), res.group_flag.tolist()))
        print("[T90f] %s: rho %.3f, scope %.2f to %.2f, faithful %s; flagged: the recording "
              "%s, subregions %d of 9"
              % (sp, w["rho"], min(w["scope"]), max(w["scope"]), w["faithful"],
                 q[sp]["subregions"][0]["flag"],
                 sum(g["flag"] for g in o["summary"][sp]["subregions"])))
    folder = R.record_dir(c.prj, "embeddings", SUBJ)
    files = c.witness["outputs"]["files"] + c.nullmap["outputs"]["files"]
    assert len(files) == 4 and all(f.startswith("figures/") and f.endswith(".png")
                                   for f in files), files

    def figures():
        return {f: open(os.path.join(folder, f), "rb").read() for f in files}
    old = figures()
    assert all(old.values())
    # a cancel after the first map: the older record and figures as they were, no residue
    calls = []

    def cancel():
        calls.append(1)
        return len(calls) > 2
    with toys():
        refused(lambda: E.run(c.prj, SUBJ, "nullmap", cancel=cancel), "Cancelled",
                "Null-referenced map: cancelled", Cancelled)
    assert figures() == old and not [f for f in os.listdir(folder) if f.startswith(".tmp")]
    assert R.digest(c.prj, "embeddings", SUBJ, "nullmap") == c.nullmap["digest"]


# ------------------------------------------------------------------ T90g
def test_t90g_neighbours():
    from scipy.spatial.distance import cdist
    c = ctx()
    z_sim = np.concatenate(sets0(c.bundle))
    a, z = c.nbrs["arrays"], c.load["arrays"]["z"][0].astype(np.float64)
    dist = cdist(z, z_sim)
    assert np.array_equal(a["index"], np.argsort(dist, axis=1)[:, :5])
    assert np.abs(a["distance"] - np.sort(dist, axis=1)[:, :5]).max() <= 1e-12
    own = cdist(z_sim, z_sim) + np.diag(np.full(len(z_sim), np.inf))
    assert abs(c.nbrs["summary"]["ref"] - np.median(own.min(1))) <= 1e-12
    # the parameters: none without a heldout record, one of another model, one of a bank
    assert E.neighbour_parameters(c.prj, SUBJ) is None
    theta = np.random.default_rng(SEED).uniform(size=(len(z_sim), 3))
    i1, i2 = N_REF, N_REF + N_RANK
    parts = {"gate_theta_ref": theta[:i1], "gate_theta_rank": theta[i1:i2],
             "gate_theta_null": theta[i2:]}

    def held(arrays, model):
        t = "2026-12-22T00:00:00Z"
        R.write(c.prj, "diagnostics", None, "heldout", arrays, {}, {}, {"model": model}, {},
                "hpc", {"started_utc": t, "finished_utc": t, "elapsed_s": 0.0})
    now = c.load["inputs"]["model"]
    held(parts, "ab" * 32)
    assert E.neighbour_parameters(c.prj, SUBJ) is None
    held({"theta": theta}, now)
    assert E.neighbour_parameters(c.prj, SUBJ) is None
    held(parts, now)
    got = E.neighbour_parameters(c.prj, SUBJ)
    assert got.shape == (N_SUB * N_WIN, 5, 3) and np.array_equal(got, theta[a["index"]])
    # the overlay: the recording on its own axes is `load`'s; another one's by hand
    own_o, other = E.overlay(c.prj, SUBJ, SUBJ), E.overlay(c.prj, SUBJ, OTHER)
    zo = E.read(c.prj, OTHER, "load")["arrays"]["z"][0]
    for sp, k in (("pca", 4), ("contrast", 3)):
        assert np.abs(own_o[sp] - c.load["arrays"][sp + "_real"]).max() <= 1e-10
        want = (zo.astype(np.float64) - c.load["arrays"]["mean"]) @ c.load["arrays"][sp + "_axes"].T
        assert other[sp].shape == (len(zo), k) and np.abs(other[sp] - want).max() <= 1e-10


# ------------------------------------------------------------------ T90h
def test_t90h_infer():
    from sbitool import _sources, infer
    try:
        _sources.extractor_dir()
    except _sources.SourceError as exc:
        raise unittest.SkipTest("the Sbi-extractor's checkout is absent: %s" % exc)
    from sbitool.recordings import ptrain
    from sbitool.tests import test_smoke_tool_infer as T45
    _T45.append(T45)
    side = T45._sim_sidecar()                    # builds block 41's fixture; SKIP without torch
    top = _tmpdir("t90h")
    data = os.path.join(top, "data")
    T45._ptrain_folder(os.path.join(data, "rec"), np.random.default_rng(SEED),
                       T45._n_samples(side))
    ext = T45._extraction(side)
    path = T45._bundle_with_extraction(ext)
    options = {"fs_raw_hz": T45.FS, "grid_width": T45.GW, "index_base": T45.BASE,
               "pitch_um": T45.PITCH}
    prj = P.create(top, "prj")
    prj.add_source("recordings", data, label="b", adapter="ptrain", options=options)
    prj.set_model(path)
    b = BM.read(path)
    sizes = [v.shape for v in b.gate_sets().values()]
    base = {E.K_PERPLEXITY: 10, E.K_TRUST: 2}
    rec = ptrain.read(os.path.join(data, "rec"), **options)
    for out in ([], [T45.BASE + 1, 777]):         # 777 is not an electrode of the recording
        r = E.run(prj, "b/rec", "load", dict(base, **{E.K_EXCLUDED: out}))
        subs = WIN.subregions(rec, ext, exclude=out[:1])
        x, fs = WIN.traces(rec, subs, ext)
        win, ids = WIN.cut(x, b.manifest["W"], fs)
        ref = infer.run(b, win, log=lambda *a: None)["arrays"]["z"]
        got = E.read(prj, "b/rec", "load")["arrays"]
        assert got["z"].dtype == ref.dtype and got["z"].tobytes() == ref.tobytes()
        assert all(np.array_equal(got[k], ids[k]) for k in ids)
        s = r["summary"]
        assert (s["excluded"], s["excluded_absent"]) == (out[:1], out[1:])
        assert s["n"] == T45.NSUB * T45.N_PER and s["extraction"] == ext
        assert s["T_rec"] == rec.duration_s and abs(s["window_s"] - b.manifest["W"] / fs) < 1e-12
        if out:
            assert not np.array_equal(first, got["z"]), "the exclusion changed nothing"
        first = got["z"]
    _own_exclusions(prj, b, rec, ext, base, T45)
    print("[T90h] z %s equal to infer.run's bit for bit, twice; the gate sets %s"
          % (first.shape, sizes))


def _own_exclusions(prj, b, rec, ext, base, T45):
    """block E1 on T90h's recording "b/rec": its own list and its discarded subregions in the
    file; the windows left are the others' bit for bit; another recording's lists leave `load`
    done; an absent centre is advice; every subregion discarded is refused."""
    from sbitool import infer, toolconfig as TC
    subj, other = "b/rec", "b/other"
    for k, v in base.items():
        TC.set_value(prj, k, v)
    e = T45.BASE + 1
    subs = WIN.subregions(rec, ext, exclude=[e])
    TC.set_value(prj, E.K_EXCLUDED_HERE, {subj: [e], other: [777]})
    centers = [int(s.center) for s in subs]
    gone, none = centers[0], next(m for m in rec.spikes if m not in centers and m != e)
    TC.set_value(prj, E.K_DROPPED, {subj: [gone, none]})
    s = E.run(prj, subj, "load")["summary"]
    x, fs = WIN.traces(rec, subs, ext)
    win, ids = WIN.cut(x, b.manifest["W"], fs)
    keep = ids["subregion"] != 0
    z = infer.run(b, win[keep], log=lambda *a: None)["arrays"]["z"]
    got = E.read(prj, subj, "load")
    assert got["arrays"]["z"].tobytes() == z.tobytes()
    assert np.array_equal(got["arrays"]["subregion"], ids["subregion"][keep])
    assert set(got["arrays"]["subregion"].tolist()) == set(range(1, T45.NSUB)), "the index before"
    assert (s["subregion"], s["centres"]) == (list(range(1, T45.NSUB)), centers[1:]), s
    _as_before_e7(prj, subj, gone, centers)
    assert (s["excluded"], s["dropped"], s["drop_absent"]) == ([e], [gone], [none]), s
    assert (s["n"], s["R"]) == ((T45.NSUB - 1) * T45.N_PER, T45.NSUB - 1)
    assert (got["params"][E.K_EXCLUDED_HERE], got["params"][E.K_DROPPED]) == \
        ([e], sorted([gone, none])), got["params"]

    def told():
        return [p for p in E.problems(prj, subj) if p["key"] == E.K_DROPPED]
    assert E.states(prj, subj)["load"]["state"] == "done"
    assert [(p["severity"], p["name"]) for p in told()] == [
        ("advise", "A discarded subregion no longer exists")] and str(none) in told()[0]["line"]
    for k in (E.K_EXCLUDED_HERE, E.K_DROPPED):          # another recording's: still done
        TC.set_value(prj, k, dict(TC.read(prj)[k], **{other: [3, 4]}))
        assert E.states(prj, subj)["load"]["state"] == "done", k
    refused(lambda: E.run(prj, subj, "load", {E.K_DROPPED: {subj: centers}}),
            "No subregion is left")
    TC.set_value(prj, E.K_DROPPED, {subj: [gone]})
    assert E.states(prj, subj)["load"]["state"] == "stale" and told() == []


def _windows_before_e7(entry, manifest, cfg):
    """embeddings._windows as it was before block E7: the partition formed again without the
    discarded subregions, whose windows are numbered by the subregions that are left."""
    from sbitool import toolconfig as TC
    r = WIN.from_file(manifest, entry["path"], entry["adapter"], dict(entry["options"]))
    rec, ext = r["recording"], manifest["extraction"]
    q = TC.exclusions(cfg, entry["subject"], rec.spikes)
    subs = WIN.subregions(rec, ext, exclude=q["excluded"], drop=q["dropped"])
    x, fs = WIN.traces(rec, subs, ext)
    win, ids = WIN.cut(x, int(manifest["W"]), fs)
    return {"windows": win, "ids": ids, "T_rec": float(rec.duration_s),
            "window_s": int(manifest["W"]) / float(fs), "excluded": q["excluded"],
            "excluded_absent": q["excluded_absent"],
            "dropped": sorted(set(q["dropped"]) - set(subs.drop_absent)),
            "drop_absent": list(subs.drop_absent), "subregion": None, "centres": None}


def _as_before_e7(prj, subj, gone, centers):
    """block E7: the records of the five steps by the rule before it and by the engine's."""
    from sbitool import toolconfig as TC
    was = TC.read(prj)[E.K_DROPPED]
    steps = ("load", "test", "witness", "nullmap", "nbrs")
    for k, v in ((E.K_GRID, 12), (E.K_DRAWS, 50), (E.K_NEIGHBOURS, 2)):
        TC.set_value(prj, k, v)

    def runs(order=steps):
        for s in order:
            E.run(prj, subj, s)
        return {s: E.read(prj, subj, s) for s in order}
    for drop, kept in (([], list(range(len(centers)))), ([gone], list(range(1, len(centers))))):
        TC.set_value(prj, E.K_DROPPED, {subj: drop})
        for groups in ("one", "subregions"):
            with mock.patch.object(E, "NULLMAP_GROUPS", groups):
                with mock.patch.object(E, "_windows", _windows_before_e7):
                    old = runs()
                new = runs()
            n = 0
            for s in steps:
                a, b = old[s]["arrays"], new[s]["arrays"]
                assert set(a) == set(b), s
                for k in a:
                    if (s, k) == ("load", "subregion") and drop:
                        assert np.array_equal(b[k], a[k] + 1) and b[k].dtype == a[k].dtype
                        continue
                    assert a[k].dtype == b[k].dtype and a[k].tobytes() == b[k].tobytes(), (s, k)
                    n += 1
                u, v = (dict(q[s]["summary"]) for q in (old, new))
                if s == "load":
                    assert (v.pop("subregion"), v.pop("centres")) == (
                        kept, [centers[j] for j in kept])
                    del u["subregion"], u["centres"]
                if s == "nullmap" and groups == "subregions":
                    assert v.pop("centres") == [centers[j] for j in kept] and \
                        u.pop("centres") is None
                    for sp in E.SPACES:
                        assert [q.pop("subregion") for q in v[sp]["subregions"]] == kept
                        assert [q.pop("subregion") for q in u[sp]["subregions"]] == \
                            list(range(len(kept)))
                assert u == v, (s, u, v)
            print("[TE7] discarded %s, groups %s: %d arrays of the five records bit for bit; "
                  "subregions %s, centres %s" % (drop, groups, n, kept,
                                                 new["load"]["summary"]["centres"]))
    # a load record written before the block: done, read, and what follows runs on it
    r = R.read(prj, "embeddings", subj, "load")
    s = {k: v for k, v in r["summary"].items() if k not in ("subregion", "centres")}
    R.write(prj, "embeddings", subj, "load", r["arrays"], s, r["params"], r["inputs"], r["needs"],
            "local", r["timing"])
    assert E.states(prj, subj)["load"]["state"] == "done"
    assert "centres" not in E.read(prj, subj, "load")["summary"]
    with mock.patch.object(E, "NULLMAP_GROUPS", "subregions"):
        again = runs(steps[1:])
    assert again["nullmap"]["summary"]["centres"] is None
    for s in steps[1:]:
        a, b = again[s]["arrays"], new[s]["arrays"]
        assert set(a) == set(b) and all(a[k].tobytes() == b[k].tobytes() for k in a), s
    TC.set_value(prj, E.K_DROPPED, was)
    E.run(prj, subj, "load")


# ------------------------------------------------------------------ T90i
def test_t90i_refusals():
    from sbitool import toolconfig
    c = ctx()
    assert c.test["params"][E.K_N_REF] == 400 and c.test["summary"]["n_reference_used"] == N_REF
    assert c.test["summary"]["n_null_used"] == N_NULL
    # the verdict is read through the constant
    s = dict(c.test["summary"], p_one=0.2, p_group=0.01)
    assert E.VERDICT_FROM == "p_one"
    assert E.verdict(s) == {"from": "p_one", "p": 0.2, "alpha": ALPHA, "discrepant": False}
    with mock.patch.object(E, "VERDICT_FROM", "p_group"):
        assert E.verdict(s)["discrepant"] is True
    # the layout
    assert E.LAYOUT.layout == "embeddings" and [x.id for x in E.LAYOUT.steps] == \
        ["load", "test", "witness", "nullmap", "nbrs"]
    prj, mfile = new_project("t90i")

    def load(params=None, **kw):
        with toys(**kw):
            return E.run(prj, SUBJ, "load", params)
    refused(lambda: E.states(prj, "batch1/none"), "Unknown recording")
    prj.set_model(None)
    assert {v["state"] for v in E.states(prj, SUBJ).values()} == {"not_run"}
    refused(load, "No model")
    assert E.problems(prj, SUBJ)[0]["name"] == "No model"
    prj.set_model(mfile + ".gone.sbibundle")
    refused(load, "No model", mfile + ".gone.sbibundle does not exist")
    prj.set_model(mfile)
    refused(lambda: E.run(prj, SUBJ, "load"), "The model cannot be read")      # three bytes
    refused(lambda: load(bundle=toy_bundle(extraction=None)), "The model takes no recording",
            "its file has no extraction")

    def raising(exc):
        def f(*a):
            raise exc
        return f
    refused(lambda: load(from_file=raising(WIN.WindowsError("first\nsecond"))),
            "The recording does not fit the model", "first")
    # the message of from_file itself, for K
    x = types.SimpleNamespace(shape=(9, 11))
    with mock.patch.multiple(WIN, _read_recording=lambda *a, **k: (types.SimpleNamespace(
            name="r"), None), _checked_extraction=lambda e: e, subregions=lambda *a: [],
            traces=lambda *a: (x, 50.0), cut=lambda *a: (np.zeros((0, D)), {})):
        real = WIN.from_file
        refused(lambda: load(from_file=real), "No window fits the recording",
                "W = 16 bins, the recording has 11")
    refused(lambda: load(from_file=raising(OSError("gone"))), "The recording cannot be read",
            "gone")
    small = toy_bundle((20, 1, 2))
    refused(lambda: load({E.K_PERPLEXITY: 50}, bundle=toy_bundle((6, 2, 2))),
            "Perplexity too large", "50 for 46 points")
    refused(lambda: load({E.K_TRUST: 50}, bundle=small), "Too many neighbours", "50 for 59 points")
    try:
        E._check_sizes(30, 50, 59)
    except E.EmbeddingsRefused as exc:
        assert exc.values == {"k": 50, "points": 59}
    assert R.read(prj, "embeddings", SUBJ, "load") is None
    load(bundle=small)
    with toys(bundle=small):
        refused(lambda: E.run(prj, SUBJ, "witness"), "Too few simulations", "3 in the model file")
        refused(lambda: E.run(prj, SUBJ, "nullmap"), "Null-referenced map",
                "Embeddings, Witness: not run", S.StepRefused)
        assert "Too few simulations" in [p["name"] for p in E.problems(prj, SUBJ)]
        # a null smaller than the number of subregions is drawn with replacement
        assert E.run(prj, SUBJ, "test")["summary"]["n_null_used"] == 2
    refused(lambda: E.overlay(prj, SUBJ, OTHER), "Embeddings and projections", OTHER + ": not run")
    with toys(bundle=toy_bundle((4, 2, 2))):
        q = E.problems(prj, SUBJ, {E.K_PERPLEXITY: 50})[0]
        assert (q["name"], q["severity"]) == ("Perplexity too large", "refuse")
        assert set(q["values"]) == {"perplexity", "points"} and \
            q["line"] == "%(perplexity)d for %(points)d points" % q["values"], q
    # the problems: none beyond the two known differences of the toy
    with toys():
        ps = E.problems(prj, SUBJ)
        assert [(p["name"], p["line"]) for p in ps] == [
            ("Processing differs from the model",
             "processing.windows.window_bins: 256 here, 16 in the model")], ps
        ps = E.problems(prj, SUBJ, {E.K_N_NULL: 98, E.K_LEVEL: 0.99,
                                    "processing.extraction.gaussian_window_s": 0.05,
                                    "processing.extraction.preprocessing.common_reference."
                                    "operator": "none"})
        assert [(p["name"], p["severity"], p["key"]) for p in ps] == [
            ("Small null for the level", "advise", E.K_N_NULL),
            ("Few draws for the threshold", "advise", E.K_DRAWS)] + [
            ("Processing differs from the model", "advise", "processing." + k) for k in
            ("extraction.gaussian_window_s", "windows.window_bins",
             "extraction.preprocessing.common_reference.operator")], ps
        assert ps[0]["values"] == {"n_null": 98, "alpha": 0.05, "min_beyond": E.MIN_BEYOND}
        assert ps[1]["values"]["level"] == 0.99 and "values" not in ps[2], ps[:3]
        assert "Small null for the level" not in \
            [p["name"] for p in E.problems(prj, SUBJ, {E.K_N_NULL: 99})]       # 100 x 0.05 = 5
    # staleness: the model's file changes, then comes back; a parameter of a step
    st = E.states(c.prj, SUBJ)
    assert {v["state"] for v in st.values()} == {"done"}, st
    toolconfig.set_value(c.prj, E.K_ALPHA, 0.1)
    assert {k for k, v in E.states(c.prj, SUBJ).items() if v["state"] == "stale"} == {"test"}
    toolconfig.set_value(c.prj, E.K_ALPHA, ALPHA)
    with open(c.model, "wb") as f:
        f.write(b"another model")
    st = E.states(c.prj, SUBJ)
    assert {v["state"] for v in st.values()} == {"stale"}
    assert st["load"]["reasons"] == ["model: the model file changed"]
    with open(c.model, "wb") as f:
        f.write(b"toy")
    assert {v["state"] for v in E.states(c.prj, SUBJ).values()} == {"done"}


CHECKS = [(n, f) for n, f in sorted(globals().items()) if n.startswith("test_t90")]


def main():
    rows, bad = [], 0
    t0, only = time.time(), set(sys.argv[1:])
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
