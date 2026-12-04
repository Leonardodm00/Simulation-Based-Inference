"""Spec-derived tests of W2 (specs/LINDDUP_WINDOW_TEST.md sec. 2.2, Block W2)."""
import math
import numpy as np
import pytest
from numpy.testing import assert_allclose, assert_array_equal
import wt_common as WC
WC.use_extractor()
WC.use_sbi()
import wt_pool as WPOOL
import channel_subset_extraction as CSE
from scipy.ndimage import gaussian_filter1d

DT, SIG, W = 0.02, 0.04, 100
VARS = {"R": {"pool": "R", "scale": 1.0}, "E": {"pool": "E", "scale": 1.0},
        "N": {"pool": "N", "scale": 1.0}, "R_x0p5": {"pool": "R", "scale": 0.5},
        "R_x2": {"pool": "R", "scale": 2.0}}


def spikes_like(rng, T, rates):
    out = []
    for r in rates:
        n = rng.poisson(r * T)
        out.append(np.sort(rng.uniform(0, T, size=n)))
    return out


def ref_counts_smoothed(st, T, dt, sig):
    """independent: histogram + scipy (mode reflect, the default), per electrode, float64."""
    K = int(T / dt)
    edges = np.arange(K + 1) * dt
    c = np.array([np.histogram(s, bins=edges)[0] for s in st], dtype=np.float64)
    s = np.clip(gaussian_filter1d(c, sig / dt, axis=1), 0, None)
    return c, s


def test_counts_and_smoothed_match_independent():
    rng = np.random.default_rng(3)
    T = 10.0 + 0.007  # not a multiple of dt: tail ignored
    st = spikes_like(rng, T, [3, 5, 0, 8, 2, 4, 6, 1, 7])
    c, s = WPOOL.electrode_traces(st, T, DT, SIG)
    c0, s0 = ref_counts_smoothed(st, T, DT, SIG)
    assert c.shape == s.shape == (9, int(T / DT)) and c.dtype == s.dtype == np.float64
    assert_array_equal(c, c0)
    # primitive returns float32 per electrode: relative 6e-8 of float32
    assert_allclose(s, s0, rtol=1e-6, atol=1e-6)


def test_oracle_a_xR_equals_subregion_ifr():
    rng = np.random.default_rng(4)
    fs = 1000.0
    n_samples = 12000
    T = n_samples / fs
    spk = {k: np.sort(rng.choice(n_samples, size=rng.integers(20, 200), replace=False)).astype(np.int64)
           for k in range(9)}
    inv = CSE.PtrainInventory(spikes=spk, n_samples=n_samples, fs_raw=fs, T_rec=T, index_base=0)
    sub = CSE.Subregion(center=0, members=tuple(range(9)), mean_mfr=1.0, center_mfr=1.0)
    ifr, _ = CSE.subregion_ifr(inv, sub, DT, SIG)
    st = [spk[k].astype(np.float64) / fs for k in range(9)]
    c, s = WPOOL.electrode_traces(st, T, DT, SIG)
    x, info = WPOOL.pool_windows(c, s, W, "R")
    starts = info["start"]
    kept = info["kept"]
    for i, j0 in enumerate(starts[kept]):
        ref = ifr[j0:j0 + W]
        # float32 rounding of the two paths, as the spec: 1e-5 * max
        assert np.max(np.abs(x[i] - ref)) <= 1e-5 * ref.max()
    assert x.dtype == np.float32


def identical9(rng, T):
    s = np.sort(rng.uniform(0, T, size=400))
    return [s.copy() for _ in range(9)]


def test_oracle_b_identical_trains():
    rng = np.random.default_rng(5)
    T = 6.0
    st = identical9(rng, T)
    c, s = WPOOL.electrode_traces(st, T, DT, SIG)
    xR, i = WPOOL.pool_windows(c, s, W, "R")
    xE, _ = WPOOL.pool_windows(c, s, W, "E")
    xN, _ = WPOOL.pool_windows(c, s, W, "N")
    assert_allclose(xE, xR, rtol=2e-6)   # float32 rounding of 9 identical contributions
    mb = i["mbar"][i["kept"]][:, None]
    assert_allclose(xN, xR / mb, rtol=2e-6)


def test_oracle_c_doubling():
    rng = np.random.default_rng(6)
    T = 6.0
    st = spikes_like(rng, T, [2, 4, 6, 3, 5, 7, 8, 2.5, 3.5])
    st2 = [s.copy() for s in st]
    st2[3] = np.sort(np.concatenate([st[3], st[3]]))
    c, s = WPOOL.electrode_traces(st, T, DT, SIG)
    c2, s2 = WPOOL.electrode_traces(st2, T, DT, SIG)
    assert_array_equal(c2[3], 2 * c[3])
    out = {}
    for p in "REN":
        out[p] = (WPOOL.pool_windows(c, s, W, p), WPOOL.pool_windows(c2, s2, W, p))
    (xR, iR), (xR2, iR2) = out["R"]
    assert not np.allclose(xR, xR2)
    (xN, _), (xN2, _) = out["N"]
    assert_allclose(xN2, xN, rtol=3e-5, atol=1e-6)  # float32 rounding of ratios (about 1e-6 .. 1e-5)
    (xE, iE), (xE2, iE2) = out["E"]
    kept = iE["kept"]
    ratio = (iE2["mbar"][kept] / iE["mbar"][kept])[:, None]
    assert_allclose(xE2 / iE2["mbar"][kept][:, None], xE / iE["mbar"][kept][:, None], rtol=3e-5, atol=1e-6)
    assert_allclose(xE2, xE * ratio, rtol=3e-5, atol=1e-6)


def bound_B(c, W, h):
    n_e, K = c.shape
    nw = (K - W) // W + 1
    B = np.zeros((n_e, nw))
    for j in range(nw):
        for edge in (j * W, (j + 1) * W):
            lo, hi = max(edge - h, 0), min(edge + h, K)
            B[:, j] += c[:, lo:hi].sum(axis=1)
    return B


def test_oracle_d_levels():
    rng = np.random.default_rng(8)
    T = 12.0
    st = spikes_like(rng, T, [0.5, 4, 6, 3, 5, 7, 8, 12, 0.3])
    c, s = WPOOL.electrode_traces(st, T, DT, SIG)
    h = math.ceil(4 * SIG / DT)
    B = bound_B(c, W, h)
    nw = B.shape[1]
    m = c[:, :nw * W].reshape(9, nw, W).mean(axis=2)
    for pool in "REN":
        x, info = WPOOL.pool_windows(c, s, W, pool)
        kept = info["kept"]
        mbar = info["mbar"]
        for ii, j in enumerate(np.where(kept)[0]):
            lvl = x[ii].astype(np.float64).mean()
            f32 = 1e-6 * max(abs(lvl), 1e-3) * 10
            if pool == "R":
                bnd = B[:, j].sum() / 9 / W
                assert abs(lvl - mbar[j]) <= bnd + f32
            elif pool == "E":
                F = m[:, j] > 0
                bnd = ((mbar[j] / m[F, j]) * B[F, j]).sum() / F.sum() / W
                assert abs(lvl - mbar[j]) <= bnd + f32
            else:
                F = m[:, j] > 0
                bnd = ((mbar[j] / m[F, j]) * B[F, j]).sum() / F.sum() / W / mbar[j]
                assert abs(lvl - 1.0) <= bnd + f32


def test_oracle_e_contract_and_scale():
    rng = np.random.default_rng(9)
    T = 8.0
    st = spikes_like(rng, T, [3, 4, 6, 3, 5, 7, 8, 2, 3])
    res = WPOOL.patch_windows(st, T, DT, SIG, W, VARS)
    assert set(res) == set(VARS)
    kept0 = res["R"][1]["kept"]
    for v, (x, info) in res.items():
        assert x.dtype == np.float32 and x.ndim == 2 and x.shape == (kept0.sum(), W)
        assert np.all(np.isfinite(x)) and np.all(x >= 0)
        assert_array_equal(info["kept"], kept0)
        assert info["start"].dtype == np.int64 and info["n_fired"].dtype == np.int64
        assert len(info["start"]) == len(info["mbar"]) == len(info["n_fired"]) == len(kept0)
    assert_array_equal(res["R_x2"][0], np.float32(2.0) * res["R"][0])
    assert_array_equal(res["R_x0p5"][0], np.float32(0.5) * res["R"][0])


def test_oracle_f_edges():
    rng = np.random.default_rng(10)
    T = 8.0 + 0.013
    st = spikes_like(rng, T, [3, 4, 6, 3, 5, 7, 8, 2, 3])
    st[2] = np.array([])        # silent in every window
    res = WPOOL.patch_windows(st, T, DT, SIG, W, VARS)
    x, info = res["E"]
    assert (info["n_fired"] <= 8).all()
    # K = int(8.013/0.02)=400 -> exactly 4 windows; the tail ignored
    assert len(info["start"]) == 4
    # E for window with a silent electrode: mean over the 8 firing ones
    c, s = WPOOL.electrode_traces(st, T, DT, SIG)
    j = 1
    m = c[:, j*W:(j+1)*W].mean(axis=1)
    F = m > 0
    mb = m.mean()
    exp = ((mb / m[F])[:, None] * s[F, j*W:(j+1)*W]).sum(axis=0) / F.sum()
    assert_allclose(x[j], exp, rtol=2e-6, atol=1e-7)  # float32 cast
    assert_allclose(info["mbar"][j], mb, rtol=1e-12)
    # all silent in a window: electrodes silent in window 2
    st3 = [np.sort(s[(s < 2 * W * DT) | (s >= 3 * W * DT)]) for s in st]
    r3 = WPOOL.patch_windows(st3, T, DT, SIG, W, VARS)
    for v, (x, info) in r3.items():
        assert info["n_fired"][2] == 0 and not info["kept"][2]
        assert x.shape[0] == 3 and np.isfinite(x).all()
        assert len(info["start"]) == 4
    # K not multiple of W and T shorter than a window
    rs = WPOOL.patch_windows(st, 1.0, DT, SIG, W, VARS) if False else None
    st_short = [s[s <= 1.0] for s in st]
    rs = WPOOL.patch_windows(st_short, 1.0, DT, SIG, W, VARS)
    for v, (x, info) in rs.items():
        assert x.shape == (0, W) and x.dtype == np.float32
        for k in ("start", "mbar", "n_fired", "kept"):
            assert len(info[k]) == 0


def test_refusals():
    st = [np.array([0.1, 0.2])] * 9
    with pytest.raises(ValueError):
        WPOOL.patch_windows([], 4.0, DT, SIG, W, VARS)
    with pytest.raises(ValueError):
        WPOOL.patch_windows(st, 4.0, DT, SIG, 0, VARS)
    with pytest.raises(ValueError):
        WPOOL.patch_windows([np.array([0.1, 4.5])], 4.0, DT, SIG, W, VARS)
    with pytest.raises(ValueError):
        WPOOL.patch_windows([np.array([-0.1, 1.0])], 4.0, DT, SIG, W, VARS)
    with pytest.raises(ValueError):
        WPOOL.patch_windows(st, 4.0, DT, SIG, W, {"Q": {"pool": "Z", "scale": 1}})
    c = np.ones((9, 200)); 
    with pytest.raises(ValueError):
        WPOOL.pool_windows(c, c, W, "Z")


def test_spike_at_T_rec_boundary():
    """(W1): numpy.histogram closes the last bin; a spike exactly at K*dt is counted in bin K-1."""
    T = 4.0
    st = [np.array([T])] + [np.array([0.5])] * 8
    c, s = WPOOL.electrode_traces(st, T, DT, SIG)
    assert c[0, -1] == 1 and c[0].sum() == 1


def test_window_starts():
    assert WPOOL.window_starts(120000, 18000) == [0, 18000*1, 18000*2, 18000*3, 18000*4, 18000*5]
    assert WPOOL.window_starts(17999, 18000) == []
    assert WPOOL.window_starts(36000, 18000) == [0, 18000]
    assert WPOOL.window_starts(35999, 18000) == [0]


def test_no_mutation_and_determinism():
    rng = np.random.default_rng(11)
    T = 6.0
    st = spikes_like(rng, T, [3, 4, 6, 3, 5, 7, 8, 2, 3])
    keep = [s.copy() for s in st]
    c, s = WPOOL.electrode_traces(st, T, DT, SIG)
    c0, s0 = c.copy(), s.copy()
    WPOOL.pool_windows(c, s, W, "E")
    assert_array_equal(c, c0); assert_array_equal(s, s0)
    for a, b in zip(st, keep):
        assert_array_equal(a, b)
    r1 = WPOOL.patch_windows(st, T, DT, SIG, W, VARS)
    r2 = WPOOL.patch_windows(st, T, DT, SIG, W, VARS)
    for v in VARS:
        assert_array_equal(r1[v][0], r2[v][0])
