"""Spec-derived tests of W4 (sec. 2.3, Block W4): pure functions and the real entry point."""
import json, os, subprocess, sys, tempfile, shutil
import numpy as np
import pandas as pd
import pytest
from numpy.testing import assert_allclose, assert_array_equal
import conftest  # noqa
import wt_common as WC
WC.use_sbi()
import ev_gate as EG
import wt_compare as WCMP
from scipy.spatial.distance import pdist

FACT = (0.25, 0.5, 1, 2, 4)
AX = ["Sigma", "tauA", "Omega_d", "g_ampa", "g_nmda", "delta_gA"]


def synth_sets(rng, M=2, d=3, n_sim=240, n_z=200):
    gate_role = rng.choice([0, EG.ROLE_REF, EG.ROLE_RANK, EG.ROLE_NULL, EG.ROLE_CHECK], size=n_sim)
    z_idx = np.sort(rng.choice(n_sim, size=n_z, replace=False))
    z = rng.normal(size=(M, n_z, d))
    return gate_role, z_idx, z


def test_gate_sets_roles():
    rng = np.random.default_rng(0)
    gr, zi, z = synth_sets(rng)
    ref, rank, null = WCMP.gate_sets(gr, zi, z)
    role_z = gr[zi]
    assert_array_equal(ref, z[:, role_z == EG.ROLE_REF])
    assert_array_equal(rank, z[:, role_z == EG.ROLE_RANK])
    assert_array_equal(null, z[:, role_z == EG.ROLE_NULL])
    # role_z must be gate_role[z_idx] (not gate_role[:n_z]): shuffle check
    assert ref.shape[1] == int((role_z == EG.ROLE_REF).sum())


def test_oracle_a_gate_windows_equals_direct():
    rng = np.random.default_rng(1)
    gr, zi, z = synth_sets(rng)
    sets = WCMP.gate_sets(gr, zi, z)
    zt = rng.normal(size=(2, 30, 3)) + rng.normal(size=(30, 1)) * 0.5
    out = WCMP.gate_windows(sets, zt, FACT, 0.05)
    direct = EG.gate(sets[0], sets[1], sets[2], zt, list(FACT))
    assert_array_equal(out["T"], direct["T"]); assert_array_equal(out["p"], direct["p"])
    assert_array_equal(out["flag"], direct["p"] < 0.05)
    assert out["flag"].dtype == bool
    # alpha strictly less: p == alpha is not flagged
    p0 = out["p"][0]
    o2 = WCMP.gate_windows(sets, zt, FACT, float(p0))
    assert not o2["flag"][0]


def test_oracle_b_known_answers():
    rng = np.random.default_rng(2)
    gr, zi, z = synth_sets(rng, n_sim=600, n_z=500)
    sets = WCMP.gate_sets(gr, zi, z)
    null = sets[2]
    g = EG.gate(sets[0], sets[1], sets[2], null, list(FACT))     # test = the null rows
    Tn = g["T_null"]; Nn = Tn.size
    expect = np.array([(1 + np.sum(Tn >= t)) / (1 + Nn) for t in g["T"]])
    assert_allclose(g["p"], expect, rtol=0, atol=1e-12)
    out = WCMP.gate_windows(sets, null, FACT, 0.05)
    assert_allclose(out["p"], expect, atol=1e-12)
    far = sets[0][:, :5, :] + 25.0
    o = WCMP.gate_windows(sets, far, FACT, 0.05)
    assert o["flag"].all()
    assert_allclose(o["p"], 1.0 / (1 + Nn))


def mk(rng, n=24, M=3, d=4, wells=4):
    well = np.repeat(np.arange(wells), n // wells)
    sub = np.tile(np.repeat(np.arange(2), n // wells // 2), wells)
    win = np.tile(np.arange(n // wells // 2), 2 * wells)
    ids = {"well": well, "cls": (well % 2).astype(np.int64), "subregion": sub, "window_idx": win}
    return {"ids": ids, "z": rng.normal(size=(M, n, d)), "medians": rng.uniform(size=(n, 6))}


def test_oracle_c_scale():
    rng = np.random.default_rng(3)
    ref = mk(rng)
    same = {"ids": {k: v.copy() for k, v in ref["ids"].items()}, "z": ref["z"].copy(), "medians": ref["medians"].copy()}
    t = WCMP.scale_rows(ref, same, AX)
    assert_allclose(t["d"], 0, atol=1e-15); assert_allclose(t["delta"], 0, atol=1e-15)
    D = np.array([np.median(pdist(ref["z"][m])) for m in range(ref["z"].shape[0])])
    # shift by a vector of norm D_m, a different direction per member
    sh = np.zeros_like(ref["z"])
    for m in range(sh.shape[0]):
        v = rng.normal(size=sh.shape[2]); sh[m, :, :] = v / np.linalg.norm(v) * D[m]
    shifted = {"ids": ref["ids"], "z": ref["z"] + sh, "medians": ref["medians"] + 0.1}
    t = WCMP.scale_rows(ref, shifted, AX)
    assert_allclose(t["d"], 1.0, rtol=1e-12); assert_allclose(t["delta"], 0.1, rtol=1e-12)
    # axes: |A| = 6 columns of medians; delta is the mean over axes of |diff|
    sh2 = ref["medians"].copy(); sh2[:, 0] += 0.6
    t = WCMP.scale_rows(ref, {"ids": ref["ids"], "z": ref["z"], "medians": sh2}, AX)
    assert_allclose(t["delta"], 0.1, rtol=1e-12)


def test_oracle_e_matching_whatever_order():
    rng = np.random.default_rng(4)
    ref = mk(rng); n = len(ref["ids"]["well"])
    perm = rng.permutation(n)
    shifted_z = ref["z"] + 0.3
    sc = {"ids": {k: v[perm] for k, v in ref["ids"].items()}, "z": shifted_z[:, perm], "medians": (ref["medians"] + 0.05)[perm]}
    a = WCMP.scale_rows(ref, sc, AX)
    sc2 = {"ids": ref["ids"], "z": shifted_z, "medians": ref["medians"] + 0.05}
    b = WCMP.scale_rows(ref, sc2, AX).sort_values(["well", "subregion", "window_idx"]).reset_index(drop=True)
    a = a.sort_values(["well", "subregion", "window_idx"]).reset_index(drop=True)
    assert_allclose(a["d"], b["d"], rtol=1e-12); assert_allclose(a["delta"], b["delta"], rtol=1e-12)
    # partial overlap: D_m from all R windows, rows only matched
    part = {"ids": {k: v[:10] for k, v in ref["ids"].items()}, "z": shifted_z[:, :10], "medians": (ref["medians"] + 0.05)[:10]}
    c = WCMP.scale_rows(ref, part, AX)
    assert len(c) == 10
    D = np.array([np.median(pdist(ref["z"][m])) for m in range(3)])
    exp = (np.linalg.norm(shifted_z[:, :10] - ref["z"][:, :10], axis=2) / D[:, None]).mean(axis=0)
    assert_allclose(c["d"], exp, rtol=1e-12)


def test_scale_table_quantiles():
    rng = np.random.default_rng(5)
    ref = mk(rng, n=48, wells=6)
    sc = {"ids": ref["ids"], "z": ref["z"] + rng.normal(size=ref["z"].shape) * 0.2, "medians": ref["medians"] + rng.normal(size=ref["medians"].shape) * 0.05}
    ref["flag"] = rng.random(48) < 0.5; sc["flag"] = rng.random(48) < 0.6
    tab = WCMP.scale_table(ref, sc, AX, control_cls=0)
    rows = WCMP.scale_rows(ref, sc, AX)
    ctrl = rows[rows["cls"] == 0]
    assert tab.loc[tab.condition == "control", "n_matched"].iloc[0] == len(ctrl)
    for q in (5, 50, 95):
        assert_allclose(tab.loc[tab.condition == "control", "d_q%02d" % q].iloc[0], np.percentile(ctrl["d"], q))
        assert_allclose(tab.loc[tab.condition == "all", "delta_q%02d" % q].iloc[0], np.percentile(rows["delta"], q))
    r = tab.loc[tab.condition == "DUP"].iloc[0]
    dup = rows[rows["cls"] != 0]
    assert_allclose(r["share_flagged_ref"], dup["flag_ref"].mean()); assert_allclose(r["share_flagged_change"], dup["flag_v"].mean() - dup["flag_ref"].mean())


def test_oracle_d_agreement_and_tables():
    rng = np.random.default_rng(6)
    n = 12
    ids = {"well": np.repeat([0, 1, 2], 4), "cls": np.repeat([0, 0, 1], 4), "subregion": np.tile([0, 0, 1, 1], 3), "window_idx": np.tile([0, 1, 0, 1], 3)}
    med = np.zeros((n, 6)); med[4:8] = rng.uniform(size=(4, 6)); med[8:] = rng.uniform(size=(4, 6))
    gate = {"T": rng.normal(size=n), "flag": rng.random(n) < 0.4}
    wt = WCMP.well_table(ids, gate, med, AX)
    assert_allclose(wt.loc[wt.well == 0, [c for c in wt.columns if c.startswith("s_")]].to_numpy(), 0, atol=1e-15)  # identical draws
    for w, g in ((1, slice(4, 8)), (2, slice(8, 12))):
        exp = med[g].std(axis=0, ddof=1)
        row = wt.loc[wt.well == w].iloc[0]
        assert_allclose([row["s_" + a] for a in AX], exp, rtol=1e-12)
        assert_allclose(row["s_mean"], exp.mean(), rtol=1e-12)
        assert row["n"] == 4 and row["n_flagged"] == gate["flag"][g].sum()
        assert_allclose(row["mean_T"], gate["T"][g].mean())
    ct = WCMP.condition_table(wt, 0)
    c0 = ct[ct.condition == "control"].iloc[0]
    assert c0["n_wells"] == 2 and c0["n_windows"] == 8
    assert_allclose(c0["agree_mean"], np.median([0.0, wt.loc[wt.well == 1, "s_mean"].iloc[0]]))
    assert_allclose(c0["share_flagged"], gate["flag"][:8].mean())
    assert_allclose(c0["median_mean_T"], np.median([gate["T"][:4].mean(), gate["T"][4:8].mean()]))
    # a one-window well: NaN s, not an error
    ids1 = {k: v[:1] for k, v in ids.items()}
    w1 = WCMP.well_table(ids1, {"T": gate["T"][:1], "flag": gate["flag"][:1]}, med[:1], AX)
    assert np.isnan(w1["s_mean"].iloc[0])


# ------------------------------------------------------------------ entry
def write_look(root, shard, rng, wells, M, d, p_dim, names, sub, win, cls, shift=0.0, draws=None):
    os.makedirs(os.path.join(root, "samples"), exist_ok=True)
    n = len(wells)
    dr = rng.uniform(size=(n, 20, p_dim)) if draws is None else draws
    z = rng.normal(size=(M, n, d)) + shift
    base = os.path.join(root, "samples", "look_sample_s%d" % shard)
    np.savez(base + ".npz", well=np.asarray(wells), cls=np.asarray(cls), subregion=np.asarray(sub),
             window_idx=np.asarray(win), draws=dr, z=z)
    json.dump({"axes": {"names": names}}, open(base + ".json", "w"))
    return dr, z


def test_end_to_end(tmp_path):
    rng = np.random.default_rng(7)
    root = str(tmp_path)
    cfg = json.load(open(os.path.join(WC.HERE, "wt_config.json")))
    names = ["g_nmda", "Sigma", "foo", "tauA", "Omega_d", "delta_gA", "g_ampa"]   # order differs from AX
    gr, zi, z = synth_sets(rng, M=2, d=3, n_sim=700, n_z=600)
    np.savez(os.path.join(root, "sim.npz"), gate_role=gr, z_idx=zi, z=z)
    json.dump({"n_shards": 3}, open(os.path.join(root, "look.json"), "w"))
    cfg.update(base_look_config=os.path.join(root, "look.json"), eval_sim_npz=os.path.join(root, "sim.npz"),
               baseline_look_root=os.path.join(root, "base"), out_root=os.path.join(root, "out"), look_n_shards=2)
    p = os.path.join(root, "wt.json"); json.dump(cfg, open(p, "w"))
    wt = WC.load(p)
    # R, E, R_x2 present; R_x0p5 missing -> named and skipped
    wells = [0, 1, 2, 3]; per = 4
    data = {}
    for v, ns in (("R", 2), ("E", 2), ("R_x2", 2), ("baseline", 3)):
        rt = WC.variant_paths(wt, v)["look_root"] if v != "baseline" else cfg["baseline_look_root"]
        for k in range(ns):
            w = [wells[(k + 2 * i) % 4] for i in range(2)] if ns == 2 else [k]
            ww = np.repeat(w, per); n = len(ww)
            sub = np.tile([0, 0, 1, 1], len(w)); win = np.tile([0, 1, 0, 1], len(w))
            cl = np.where(ww % 2 == 0, 0, 1)
            sh = 0.0 if v != "R_x2" else 0.0
            dr, zz = write_look(rt, k, rng, ww, 2, 3, 7, names, sub, win, cl)
            data[(v, k)] = (ww, sub, win, cl, dr, zz)
    r = subprocess.run([sys.executable, os.path.join(WC.HERE, "wt_compare.py"), "--wt-config", p], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    assert r.stdout.strip().splitlines()[-1] == "WT COMPARE OK"
    assert "R_x0p5" in r.stdout and "SKIPPED" in r.stdout
    out = wt["out_root"] + "/compare"
    for f in ("windows_R.csv", "windows_E.csv", "windows_R_x2.csv", "windows_baseline.csv", "wells.csv", "conditions.csv", "scale.csv", "SUMMARY.md"):
        assert os.path.isfile(os.path.join(out, f)), f
    assert not os.path.exists(os.path.join(out, "windows_R_x0p5.csv"))
    # independent expectations for variant R
    sets = WCMP.gate_sets(gr, zi, z)
    ww = np.concatenate([data[("R", k)][0] for k in range(2)])
    zR = np.concatenate([data[("R", k)][5] for k in range(2)], axis=1)
    dR = np.concatenate([data[("R", k)][4] for k in range(2)], axis=0)
    g = EG.gate(sets[0], sets[1], sets[2], zR, list(FACT))
    df = pd.read_csv(os.path.join(out, "windows_R.csv"))
    assert_allclose(df["T"], g["T"]); assert_allclose(df["p"], g["p"]); assert_array_equal(df["flag"].astype(bool), g["p"] < 0.05)
    for a in AX:
        j = names.index(a)
        assert_allclose(df["mu_" + a], np.median(dR[:, :, j], axis=1))
    wl = pd.read_csv(os.path.join(out, "wells.csv"))
    sub = wl[wl.variant == "R"].set_index("well")
    for w in range(4):
        m = ww == w
        mu = np.stack([np.median(dR[m][:, :, names.index(a)], axis=1) for a in AX], axis=1)
        assert_allclose(sub.loc[w, "s_mean"], mu.std(axis=0, ddof=1).mean(), rtol=1e-10)
    summ = open(os.path.join(out, "SUMMARY.md")).read()
    assert "760" in summ and "1,620" in summ and "baseline" in summ.lower()
    sc = pd.read_csv(os.path.join(out, "scale.csv"))
    assert set(sc.variant) == {"R_x2"} and set(sc.condition) == {"control", "DUP", "all"}
    print(summ)
    # a second run is identical
    before = {f: open(os.path.join(out, f)).read() for f in os.listdir(out)}
    r2 = subprocess.run([sys.executable, os.path.join(WC.HERE, "wt_compare.py"), "--wt-config", p], capture_output=True, text=True)
    assert r2.returncode == 0
    assert before == {f: open(os.path.join(out, f)).read() for f in os.listdir(out)}
    # unknown variant / none present
    r3 = subprocess.run([sys.executable, os.path.join(WC.HERE, "wt_compare.py"), "--wt-config", p, "--variants", "R_x0p5"], capture_output=True, text=True)
    assert r3.returncode == 3 and "REFUSED" in r3.stdout
    r4 = subprocess.run([sys.executable, os.path.join(WC.HERE, "wt_compare.py"), "--wt-config", p, "--variants", "zzz"], capture_output=True, text=True)
    assert r4.returncode == 3
    r5 = subprocess.run([sys.executable, os.path.join(WC.HERE, "wt_compare.py")], capture_output=True, text=True)
    assert r5.returncode == 2
