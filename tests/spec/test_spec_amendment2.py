"""Spec-derived tests of amendment 2 (D-261): W1 (P1) MFR>0, W2 oracle (d) h, W3 refusal of a
ValueError / sidecar text / look_n_shards 1, W4 non-finite refusal and wells used."""
import json, math, os, shutil, subprocess, sys, tempfile
import numpy as np
import pandas as pd
import pytest
from numpy.testing import assert_allclose, assert_array_equal
import conftest  # noqa
import _cohort as CO
import wt_common as WC
WC.use_extractor(); WC.use_sbi()
import wt_patches as WP
import wt_pool as WPOOL
import wt_bank as WB
import wt_compare as WCMP
import scipy.io as sio
from scipy.ndimage import gaussian_filter1d
import latent_bank as LB
from test_spec_block4_compare import write_look, synth_sets, AX

BANK = os.path.join(WC.HERE, "wt_bank.py")
CMP = os.path.join(WC.HERE, "wt_compare.py")


def run(script, args):
    p = subprocess.run([sys.executable, script] + args, capture_output=True, text=True)
    return p.returncode, p.stdout, p.stderr


# ------------------------------------------------------------------ W1 (P1)
def test_valid_mask_zero_excluded_at_lo_zero():
    m = np.array([0.0, 1e-12, 0.1, 5.0, 25.0, 30.0])
    assert_array_equal(WP.valid_mask(m, 0.0, None), [False, True, True, True, True, True])
    assert_array_equal(WP.valid_mask(m, 0.1, 25.0), [False, False, True, True, True, False])  # inclusive ends
    # lo > 0: unchanged set
    assert_array_equal(WP.valid_mask(m, 0.1, None), m >= 0.1)


def brute(ids, rows, cols, mfr, lo, hi, n_patches, side):
    pos = {(r, c): i for i, (r, c) in enumerate(zip(rows, cols))}
    valid = (mfr > 0) & (mfr >= lo) & ((mfr <= hi) if hi is not None else True)
    vmed = np.median(mfr[valid]) if valid.any() else None
    cands = []
    for r in range(rows.min(), rows.max() + 1):
        for c in range(cols.min(), cols.max() + 1):
            mem = [pos.get((r + a, c + b)) for a in range(side) for b in range(side)]
            if any(m is None for m in mem) or not all(valid[m] for m in mem):
                continue
            L = np.log(mfr[mem]); u = float(np.sqrt(np.mean((L - L.mean()) ** 2)))
            if np.median(mfr[mem]) >= vmed:
                cands.append((u, r, c, mem))
    cands.sort(key=lambda t: (t[0], t[1], t[2]))
    taken, used = [], set()
    for u, r, c, mem in cands:
        if used.isdisjoint(mem):
            taken.append((r, c)); used.update(mem)
            if len(taken) == n_patches:
                break
    return taken


@pytest.mark.parametrize("seed", range(15))
def test_select_with_zero_rates_lo_zero(seed):
    rng = np.random.default_rng(100 + seed)
    G = 7
    rows, cols = np.meshgrid(np.arange(G), np.arange(G), indexing="ij")
    rows, cols = rows.ravel(), cols.ravel()
    keep = rng.uniform(size=rows.size) > 0.05
    rows, cols = rows[keep], cols[keep]
    mfr = np.exp(rng.normal(0, 0.5, rows.size))
    mfr[rng.uniform(size=rows.size) < 0.08] = 0.0          # silent electrodes, valid under lo = 0 before D-261
    ids = np.arange(rows.size) * 3 + 1
    sel, info = WP.select_patches(ids, rows, cols, mfr, 0.0, None, n_patches=3, side=3)   # must not raise
    exp = brute(ids, rows, cols, mfr, 0.0, None, 3, 3)
    assert [(s.r, s.c) for s in sel] == exp
    for s in sel:
        assert np.all(mfr[list(s.members)] > 0)
    assert info["n_valid"] == int((mfr > 0).sum())


# ------------------------------------------------------------------ W3
def test_threshold_zero_silent_electrode_end_to_end():
    root = tempfile.mkdtemp(prefix="wtz2_")
    try:
        c = CO.make(root)
        import cohort_manifest as CM
        mp = os.path.join(c["ext"], "cohort_manifest.json")
        doc = json.load(open(mp)); doc["preprocessing"]["mfr_threshold"] = 0.0
        dig = CM.write_manifest(doc, mp)
        # silence the electrodes of the first block of well 0 so the silent ones are tempting
        for k in (0, 1, 2, 8, 9, 10, 16, 17, 18):
            sio.savemat(os.path.join(c["raw_root"], "rec", "A1", "ptrain_%d.mat" % k),
                        {"ptrain": np.zeros((CO.NS, 1), dtype=np.uint8)})
        p, o = CO.cfg_path(c, "z", manifest_sha256_prefix=dig[:16])
        rc, out, err = run(BANK, ["--wt-config", p])
        assert rc == 0 and out.strip().splitlines()[-1] == "WT BANK OK", out + err[-400:]
        pc = pd.read_csv(os.path.join(o, "patches.csv"))
        silent = {0, 1, 2, 8, 9, 10, 16, 17, 18}
        for _, r in pc[pc.well == 0].iterrows():
            ms = set(int(x) for x in str(r["member_ids"]).replace("[", "").replace("]", "").replace(";", ",").replace(" ", ",").split(",") if x)
            assert not (ms & silent), ms
        mf = [float(x) for r in pc["member_mfrs"] for x in str(r).replace("[", "").replace("]", "").replace(";", ",").replace(" ", ",").split(",") if x]
        assert min(mf) > 0
    finally:
        shutil.rmtree(root, ignore_errors=True)


@pytest.mark.parametrize("ncpus", ["1", "2"])
def test_valueerror_of_w2_is_refusal_exit3_nothing_written(ncpus, monkeypatch, capsys):
    root = tempfile.mkdtemp(prefix="wtve_")
    try:
        c = CO.make(root)
        p, o = CO.cfg_path(c, "ve")

        def boom(*a, **k):
            raise ValueError("synthetic W2 refusal")
        monkeypatch.setattr(WB.WPOOL, "patch_windows", boom)
        rc = WB.main(["--wt-config", p, "--ncpus", ncpus])
        out = capsys.readouterr().out
        last = out.strip().splitlines()[-1]
        assert rc == 3 and last.startswith("REFUSED: ") and "synthetic W2 refusal" in last, (rc, out)
        assert any(c_ in last for c_ in ("A1", "B1", "C1", "E1")), last      # culture named
        assert not os.path.exists(os.path.join(o, "banks")) or not any(
            f.startswith("shard_") for _, _, fs in os.walk(os.path.join(o, "banks")) for f in fs)
    finally:
        shutil.rmtree(root, ignore_errors=True)


def test_valueerror_of_w1_is_refusal(monkeypatch, capsys):
    root = tempfile.mkdtemp(prefix="wtve1_")
    try:
        c = CO.make(root)
        p, o = CO.cfg_path(c, "ve1")
        monkeypatch.setattr(WB.WP, "select_patches", lambda *a, **k: (_ for _ in ()).throw(ValueError("synthetic W1")))
        rc = WB.main(["--wt-config", p, "--ncpus", "1"])
        last = capsys.readouterr().out.strip().splitlines()[-1]
        assert rc == 3 and last.startswith("REFUSED: ") and "synthetic W1" in last
    finally:
        shutil.rmtree(root, ignore_errors=True)


def test_sidecar_windows_text_follows_config():
    root = tempfile.mkdtemp(prefix="wtsc_")
    try:
        c = CO.make(root)
        for n_p, side in ((3, 3), (2, 2)):
            tag = "s%d%d" % (n_p, side)
            p, o = CO.cfg_path(c, tag, n_patches=n_p, patch_side=side)
            rc, out, err = run(BANK, ["--wt-config", p])
            assert rc == 0, out + err[-400:]
            wt = WC.load(p)
            sc = LB.read_shard(WC.variant_paths(wt, "R")["real_shard"])
            js = json.load(open(WC.variant_paths(wt, "R")["real_shard"][:-4] + ".json"))
            txt = json.dumps(js)
            want = "%d uniform %dx%d patches per well (D-257)" % (n_p, side, side)
            assert want in txt, txt[:600]
            if (n_p, side) != (3, 3):
                assert "3 uniform 3x3" not in txt
            # wt_config's look_n_shards = 1 reaches the written look configs
            lc = json.load(open(os.path.join(o, "configs", "R", "look_config.json")))
            assert lc["n_shards"] == wt["look_n_shards"] == 1
    finally:
        shutil.rmtree(root, ignore_errors=True)


def test_shipped_config_look_n_shards_one():
    cfg = json.load(open(os.path.join(WC.HERE, "wt_config.json")))
    assert cfg["look_n_shards"] == 1
    WC.load(os.path.join(WC.HERE, "wt_config.json"))        # still validates (underscore keys tolerated)


# ------------------------------------------------------------------ W2 oracle (d), scipy's h
@pytest.mark.parametrize("sd", [2.0, 3.01, 2.37])        # sd = sigma/dt; ceil(4 sd) != int(4 sd + 0.5) for 3.01 and 2.37
def test_h_is_scipy_kernel_radius_and_bound_holds(sd):
    # (i) h = int(4 sd + 0.5) is the support radius scipy actually uses (impulse response)
    imp = np.zeros(201); imp[100] = 1.0
    resp = gaussian_filter1d(imp, sd, truncate=4.0, mode="constant")
    nz = np.flatnonzero(resp)
    h = int(4.0 * sd + 0.5)
    assert nz.min() == 100 - h and nz.max() == 100 + h
    # (ii) the level bound with this h on a pooled window
    DT = 0.02; SIG = sd * DT; W = 100; T = 12.0
    rng = np.random.default_rng(3)
    st = [np.sort(rng.uniform(0, T, size=rng.poisson(r * T))) for r in (0.5, 4, 6, 3, 5, 7, 8, 12, 0.3)]
    cnt, sm = WPOOL.electrode_traces(st, T, DT, SIG)
    n_e, K = cnt.shape
    for pool in "RE":
        x, info = WPOOL.pool_windows(cnt, sm, W, pool)
        mb = info["mbar"]
        for ii, j in enumerate(np.flatnonzero(info["kept"])):
            B = np.zeros(n_e)
            for edge in (j * W, (j + 1) * W):
                B += cnt[:, max(edge - h, 0):min(edge + h + 1, K)].sum(axis=1)   # |k - E| <= h
            m = cnt[:, j * W:(j + 1) * W].mean(axis=1)
            lvl = float(x[ii].astype(np.float64).mean())
            if pool == "R":
                bnd = B.sum() / 9 / W
            else:
                F = m > 0
                bnd = np.sum(mb[j] / m[F] * B[F]) / F.sum() / W
            assert abs(lvl - mb[j]) <= bnd + 1e-5 * max(lvl, 1e-3) + 1e-7, (pool, j, lvl, mb[j], bnd)


# ------------------------------------------------------------------ W4
def _cfg(root, v_shards=1):
    cfg = json.load(open(os.path.join(WC.HERE, "wt_config.json")))
    rng = np.random.default_rng(7)
    names = ["g_nmda", "Sigma", "foo", "tauA", "Omega_d", "delta_gA", "g_ampa"]
    gr, zi, z = synth_sets(rng, M=2, d=3, n_sim=700, n_z=600)
    np.savez(os.path.join(root, "sim.npz"), gate_role=gr, z_idx=zi, z=z)
    json.dump({"n_shards": 3}, open(os.path.join(root, "look.json"), "w"))
    cfg.update(base_look_config=os.path.join(root, "look.json"), eval_sim_npz=os.path.join(root, "sim.npz"),
               baseline_look_root=os.path.join(root, "base"), out_root=os.path.join(root, "out"),
               look_n_shards=v_shards)
    p = os.path.join(root, "wt.json"); json.dump(cfg, open(p, "w"))
    return p, WC.load(p), names


def test_w4_one_shard_per_variant_and_wells_used(tmp_path):
    root = str(tmp_path)
    p, wt, names = _cfg(root, 1)
    rng = np.random.default_rng(11)
    # 4 wells; well 3 has one window only
    ww = np.array([0] * 4 + [1] * 4 + [2] * 4 + [3] * 1)
    sub = np.array([0, 0, 1, 1] * 3 + [0]); win = np.array([0, 1, 0, 1] * 3 + [0])
    cl = np.where(ww % 2 == 0, 0, 1)
    for v in ("R", "E", "R_x0p5", "R_x2"):
        write_look(WC.variant_paths(wt, v)["look_root"], 0, rng, ww, 2, 3, 7, names, sub, win, cl)
    for k in range(3):
        write_look(wt["baseline_look_root"], k, rng, ww, 2, 3, 7, names, sub, win, cl)
    rc, out, err = run(CMP, ["--wt-config", p])
    assert rc == 0 and out.strip().splitlines()[-1] == "WT COMPARE OK", out + err[-500:]
    cond = pd.read_csv(os.path.join(wt["out_root"], "compare", "conditions.csv"))
    assert "n_wells_used" in cond.columns
    R = cond[cond.variant == "R"].set_index("condition")
    assert set(R.index) == {"control", "DUP"}
    # control = wells 0, 2 (both 4 windows): 2 used; DUP = wells 1 (4 windows) and 3 (1 window): 1 used
    assert R.loc["control", "n_wells"] == 2 and R.loc["control", "n_wells_used"] == 2
    assert R.loc["DUP", "n_wells"] == 2 and R.loc["DUP", "n_wells_used"] == 1
    assert R.loc["DUP", "n_windows"] == 5
    wl = pd.read_csv(os.path.join(wt["out_root"], "compare", "wells.csv"))
    w3 = wl[(wl.variant == "R") & (wl.well == 3)].iloc[0]
    assert np.isnan(w3["s_mean"])
    # DUP agreement = the single used well's s_mean (median over one well)
    w1 = wl[(wl.variant == "R") & (wl.well == 1)].iloc[0]
    assert_allclose(R.loc["DUP", "agree_mean"], w1["s_mean"], rtol=1e-12)
    # independent s for well 1 from the windows file
    wf = pd.read_csv(os.path.join(wt["out_root"], "compare", "windows_R.csv"))
    sub1 = wf[wf.well == 1][["mu_" + a for a in AX]].to_numpy()
    assert_allclose(w1["s_mean"], sub1.std(axis=0, ddof=1).mean(), rtol=1e-10)


@pytest.mark.parametrize("which", ["nan", "inf"])
def test_w4_nonfinite_posterior_median_refuses(tmp_path, which):
    root = str(tmp_path)
    p, wt, names = _cfg(root, 1)
    rng = np.random.default_rng(12)
    ww = np.repeat([0, 1], 4); sub = np.tile([0, 0, 1, 1], 2); win = np.tile([0, 1, 0, 1], 2); cl = ww % 2
    dr = rng.uniform(size=(8, 20, 7))
    # make 2 windows' medians non-finite on a readable axis (more than half of the draws)
    bad = np.nan if which == "nan" else np.inf
    dr[1, :, names.index("tauA")] = bad
    dr[5, :, names.index("Sigma")] = bad
    write_look(WC.variant_paths(wt, "R")["look_root"], 0, rng, ww, 2, 3, 7, names, sub, win, cl, draws=dr)
    rc, out, err = run(CMP, ["--wt-config", p, "--variants", "R"])
    last = out.strip().splitlines()[-1]
    assert rc == 3, (rc, out, err[-400:])
    assert last == "REFUSED: R: 2 window(s) with a non-finite posterior median", last
    # nothing written to compare/ as results
    assert not os.path.exists(os.path.join(wt["out_root"], "compare", "conditions.csv"))


def test_w4_nan_in_unread_axis_is_not_refused(tmp_path):
    root = str(tmp_path)
    p, wt, names = _cfg(root, 1)
    rng = np.random.default_rng(13)
    ww = np.repeat([0, 1], 4); sub = np.tile([0, 0, 1, 1], 2); win = np.tile([0, 1, 0, 1], 2); cl = ww % 2
    dr = rng.uniform(size=(8, 20, 7)); dr[2, :, names.index("foo")] = np.nan     # not a readable axis
    write_look(WC.variant_paths(wt, "R")["look_root"], 0, rng, ww, 2, 3, 7, names, sub, win, cl, draws=dr)
    rc, out, err = run(CMP, ["--wt-config", p, "--variants", "R"])
    assert rc == 0, out + err[-400:]


def test_w4_partial_nan_draws_with_finite_median_ok(tmp_path):
    """A NaN in < half... np.median of an array with a NaN is NaN: so ANY NaN draw on a readable axis refuses."""
    root = str(tmp_path)
    p, wt, names = _cfg(root, 1)
    rng = np.random.default_rng(14)
    ww = np.repeat([0, 1], 4); sub = np.tile([0, 0, 1, 1], 2); win = np.tile([0, 1, 0, 1], 2); cl = ww % 2
    dr = rng.uniform(size=(8, 20, 7)); dr[0, 3, names.index("Sigma")] = np.nan
    write_look(WC.variant_paths(wt, "R")["look_root"], 0, rng, ww, 2, 3, 7, names, sub, win, cl, draws=dr)
    rc, out, err = run(CMP, ["--wt-config", p, "--variants", "R"])
    assert rc == 3 and "1 window(s) with a non-finite posterior median" in out


def test_w4_well_table_nan_not_skipped():
    ids = {"well": np.repeat([0, 1, 2], 4), "cls": np.zeros(12, int), "subregion": np.tile([0, 0, 1, 1], 3),
           "window_idx": np.tile([0, 1, 0, 1], 3)}
    med = np.random.default_rng(0).uniform(size=(12, 2)); med[5, 0] = np.nan
    g = {"T": np.zeros(12), "flag": np.zeros(12, bool)}
    t = WCMP.well_table(ids, g, med, ["a", "b"]).set_index("well")
    assert np.isnan(t.loc[1, "s_a"]) and np.isnan(t.loc[1, "s_mean"])      # propagates (F3 fixed)
    assert np.isfinite(t.loc[0, "s_a"]) and np.isfinite(t.loc[2, "s_mean"])
    ct = WCMP.condition_table(t.reset_index(), 0)
    assert ct.loc[ct.condition == "control", "n_wells_used"].iloc[0] == 2
