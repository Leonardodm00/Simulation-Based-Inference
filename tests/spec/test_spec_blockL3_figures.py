"""Spec-derived tests of block L3 (look_figures.py) of
specs/LINDDUP_FIRST_LOOK.md: G1-G5, the log mask of amendment 1, the L2 -> L3
boundary (the values drawn are L2's), amendment 2 (a well without J).
Written by the independent integration tester from the spec. Inputs: the
tester's synthetic L1 shards, then block L2 run on them (its real entry
point) as the producer.

    python3 -m pytest tests/spec/test_spec_blockL3_figures.py -q

Pure ASCII, LF only.
"""

import csv
import json
import math
import os
import shutil

import numpy as np
import numpy.testing as npt
import pytest

import _look_spec_helpers as H

H.look_import_path()

N_POST, K, M = 8, 3, 2


def _setup(tmp, shard_kw=None):
    out_root = os.path.join(tmp, "out")
    camp = H.make_campaign(os.path.join(tmp, "campaign"))
    shards = H.make_shards(out_root, n_shards=2, M=M, n_post=N_POST, K=K, **(shard_kw or {}))
    look = H.write_json(os.path.join(tmp, "look_config.json"),
                        H.look_config_dict(out_root, camp["root"], n_post=N_POST,
                                           candidates_per_window=K))
    rc, out, err = H.run_cli("look_vectors.py", ["--look-config", look, "--control-cls",
                                                 str(H.CONTROL)])
    assert rc == 0, out + err
    return out_root, camp, shards, look


def _figs(look, control=H.CONTROL):
    return H.run_cli("look_figures.py", ["--look-config", look, "--control-cls", str(control),
                                         "--config", "ignored", "--eval-config", "ignored"])


@pytest.fixture(scope="module")
def l3(tmp_path_factory):
    tmp = str(tmp_path_factory.mktemp("l3"))
    out_root, camp, shards, look = _setup(tmp)
    rc, out, err = _figs(look)
    return {"out_root": out_root, "camp": camp, "shards": shards, "look": look, "rc": rc,
            "out": out, "err": err}


def _in_process(look, control=H.CONTROL):
    """The figures as objects (look_figures' own functions), for reading
    what was drawn."""
    import look_common as LC
    import look_figures as LF
    cfg = LC.load(look)
    inp = LF.load_inputs(cfg, control)
    return LF, cfg, inp, LF.draw_all(inp, cfg, control)


def _read_csv(path):
    with open(path, newline="") as fh:
        return list(csv.DictReader(fh))


# ---------------------------------------------------------------- G1

def test_G1_files_index_pass_line(l3):
    assert l3["rc"] == 0, l3["out"] + l3["err"]
    assert "LOOK FIGURES OK: 3 figure(s)" in l3["out"]
    fd = os.path.join(l3["out_root"], "figures")
    names = ("look_emb_pca", "look_posteriors_wells", "look_vectors_by_condition")
    for n in names:
        for ext in ("png", "pdf"):
            p = os.path.join(fd, "%s.%s" % (n, ext))
            assert os.path.isfile(p) and os.path.getsize(p) > 0, p
    idx = open(os.path.join(fd, "FIGURES.md")).read()
    lines = [ln for ln in idx.splitlines() if ln.startswith("- ")]
    assert len(lines) == 3, idx
    for n, ln in zip(names, lines):
        assert n in ln
    assert sorted(f for f in os.listdir(fd) if f.endswith(".tmp")) == []


def test_G1_png_dpi_200(l3):
    from PIL import Image
    fd = os.path.join(l3["out_root"], "figures")
    for n in ("look_emb_pca", "look_posteriors_wells", "look_vectors_by_condition"):
        im = Image.open(os.path.join(fd, n + ".png"))
        dpi = im.info.get("dpi")
        # PNG stores pixels per metre (7874 for 200 dpi): 0.01 dpi of rounding
        assert dpi is not None and abs(dpi[0] - 200) < 0.01 and abs(dpi[1] - 200) < 0.01, dpi


# ---------------------------------------------------------------- G2

def test_G2_pca_coordinates(l3):
    from sklearn.decomposition import PCA
    LF, cfg, inp, figs = _in_process(l3["look"])
    fig = figs[0][1]
    shards = l3["shards"]
    # the tester's pooled array: reference rows (shard 0 only), then every
    # real window in bank order
    rows = np.concatenate([a["rows"] for a, _ in shards])
    order = np.argsort(rows)
    z = np.concatenate([a["z"] for a, _ in shards], axis=1)[:, order].astype(np.float64)
    z_sim = np.concatenate([a["z_sim"] for a, _ in shards], axis=1).astype(np.float64)
    cls = np.concatenate([a["cls"] for a, _ in shards])[order]
    n_ref = z_sim.shape[1]
    axes = [ax for ax in fig.axes if ax.get_visible()]
    assert len(axes) == M
    for m, ax in enumerate(axes):
        pooled = np.concatenate([z_sim[m], z[m]])
        ref = PCA(n_components=2, random_state=cfg["seed"]).fit(pooled).transform(pooled)
        # an independent check of sklearn: numpy's SVD of the centred array
        c = pooled - pooled.mean(axis=0)
        _u, _s, vt = np.linalg.svd(c, full_matrices=False)
        svd = c @ vt[:2].T
        npt.assert_allclose(np.abs(ref), np.abs(svd), rtol=1e-9, atol=1e-9)
        cols = ax.collections
        got_ref = np.asarray(cols[0].get_offsets(), dtype=np.float64)
        assert got_ref.shape == (n_ref, 2)
        labels = dict((cc.get_label(), np.asarray(cc.get_offsets(), dtype=np.float64))
                      for cc in cols[1:])
        got_ctl = labels[H.CONTROL_LABEL]
        got_dup = labels["DUP"]
        got = np.full((pooled.shape[0], 2), np.nan)
        got[:n_ref] = got_ref
        win = np.full((z.shape[1], 2), np.nan)
        win[cls == H.CONTROL] = got_ctl
        win[cls != H.CONTROL] = got_dup
        got[n_ref:] = win
        for j in range(2):          # up to the sign of each component
            sgn = np.sign(np.dot(got[:, j], ref[:, j]))
            npt.assert_allclose(sgn * got[:, j], ref[:, j], rtol=1e-6, atol=1e-6)
        # the explained variance in the axis labels; the reference rows grey
        evr = 100.0 * (_s ** 2) / np.sum(_s ** 2)
        assert ("%.0f" % evr[0]) in ax.get_xlabel() and ("%.0f" % evr[1]) in ax.get_ylabel()
        import matplotlib.colors as mc
        fc = cols[0].get_facecolor()[0]
        r_, g_, b_ = fc[:3]
        assert abs(r_ - g_) < 0.1 and abs(g_ - b_) < 0.1, fc       # a grey


# ---------------------------------------------------------------- G3

def test_G3_y_scale_and_limits(l3):
    LF, cfg, inp, figs = _in_process(l3["look"])
    names, bounds = H.bank_axes()
    camp = l3["camp"]
    for name, fig, _cap in figs[1:]:
        axes = [ax for ax in fig.axes if ax.get_visible()]
        assert len(axes) == len(names), name
        for k, ax in enumerate(axes):
            assert ax.get_title() == names[k]
            log = names[k] != H.CONN and camp["logs"][names[k]]
            lo, hi = bounds[k]
            want = (math.exp(lo), math.exp(hi)) if log else (lo, hi)
            assert ax.get_yscale() == ("log" if log else "linear"), (name, names[k])
            npt.assert_allclose(ax.get_ylim(), want, rtol=1e-9, atol=0)


# ---------------------------------------------------------------- G4

def test_G4_one_legend_naming_control(l3):
    LF, cfg, inp, figs = _in_process(l3["look"])
    for name, fig, _cap in figs:
        assert len(fig.legends) == 1, name
        assert all(ax.get_legend() is None for ax in fig.axes), name
        texts = [t.get_text() for t in fig.legends[0].get_texts()]
        assert H.CONTROL_LABEL in texts, (name, texts)


# ---------------------------------------------------------------- G5 and refusals

def _refuse(look, out_root, control=H.CONTROL):
    before = H.tree_files(os.path.join(out_root, "figures"))
    rc, out, err = _figs(look, control)
    assert rc == 3, (rc, out, err)
    assert "REFUSE:" in out
    assert H.tree_files(os.path.join(out_root, "figures")) == before


def test_G5_missing_posterior_wells(tmp_path):
    out_root, _c, _s, look = _setup(str(tmp_path))
    os.remove(os.path.join(out_root, "ann", "posterior_wells.csv"))
    _refuse(look, out_root)


def test_log_axes_name_not_an_axis(tmp_path):
    out_root, _c, _s, look = _setup(str(tmp_path))
    p = os.path.join(out_root, "ann", "ann_parameter_sets.json")
    d = json.load(open(p))
    d["log_axes"].append("not_an_axis")
    H.write_json(p, d)
    _refuse(look, out_root)


def test_json_axes_differ_from_shards(tmp_path):
    out_root, _c, _s, look = _setup(str(tmp_path))
    p = os.path.join(out_root, "ann", "ann_parameter_sets.json")
    d = json.load(open(p))
    d["axes"]["bounds"][0][1] += 1e-3
    H.write_json(p, d)
    _refuse(look, out_root)


def test_log_mask_comes_from_json(tmp_path):
    """Amendment 1: axis k is drawn on a log scale iff its name is in the
    json's log_axes (here Sigma, a linear axis, is added to it)."""
    out_root, _c, _s, look = _setup(str(tmp_path))
    p = os.path.join(out_root, "ann", "ann_parameter_sets.json")
    d = json.load(open(p))
    d["log_axes"].append("Sigma")
    H.write_json(p, d)
    LF, cfg, inp, figs = _in_process(look)
    k = H.BANK_AXES.index("Sigma")
    assert bool(inp["log_mask"][k])
    ax = [a for a in figs[1][1].axes if a.get_visible()][k]
    assert ax.get_yscale() == "log"


def test_control_class_absent(tmp_path):
    out_root, _c, _s, look = _setup(str(tmp_path))
    _refuse(look, out_root, control=9)


# ---------------------------------------------------------------- the L2 -> L3 boundary

def test_drawn_values_are_L2s(l3):
    """look_posteriors_wells: the medians, J and S drawn on each panel are
    posterior_wells.csv's; look_vectors_by_condition: J and S are
    ann_parameter_sets.csv's physical columns."""
    LF, cfg, inp, figs = _in_process(l3["look"])
    names, _b = H.bank_axes()
    pw = _read_csv(os.path.join(l3["out_root"], "ann", "posterior_wells.csv"))
    sets = _read_csv(os.path.join(l3["out_root"], "ann", "ann_parameter_sets.csv"))
    head = list(sets[0].keys())
    phys_cols = head[15 + len(names):15 + 2 * len(names)]
    ax_post = [a for a in figs[1][1].axes if a.get_visible()]
    ax_vec = [a for a in figs[2][1].axes if a.get_visible()]
    for k, nm in enumerate(names):
        rows = [r for r in pw if r["axis"] == nm]
        want_q50 = sorted(float(r["q50"]) for r in rows)
        want_J = sorted(float(r["J"]) for r in rows if r["J"] != "")
        want_S = sorted(float(r["S"]) for r in rows if r["S"] != "")
        ys = [np.asarray(c.get_offsets())[:, 1].tolist() for c in ax_post[k].collections
              if np.asarray(c.get_offsets()).size and c.get_offsets().shape[1] == 2]
        flat = sorted(v for y in ys for v in y)
        # every q50, J and S value is drawn (float64 values, exact)
        for v in want_q50 + want_J + want_S:
            assert v in flat, (nm, v)
        vJ = sorted(float(r[phys_cols[k]]) for r in sets if r["kind"] == "J")
        vS = sorted(float(r[phys_cols[k]]) for r in sets if r["kind"] == "S")
        ysv = sorted(v for c in ax_vec[k].collections
                     for v in np.asarray(c.get_offsets()).reshape(-1, 2)[:, 1].tolist())
        assert sorted(vJ + vS) == ysv, nm


def test_amendment2_well_without_J(tmp_path):
    """A well with no J (all its cand_joint non-finite) is drawn with S
    only; L3 does not refuse."""
    def edit(k, a, js, stage):
        if stage == "candidates" and 30 in a["cand_well"]:
            a["cand_joint"][a["cand_well"] == 30] = np.nan
    out_root, _c, _s, look = _setup(str(tmp_path), shard_kw={"edit": edit})
    rc, out, err = _figs(look)
    assert rc == 0, out + err
    LF, cfg, inp, figs = _in_process(look)
    wells = inp["sets"]["wells"].tolist()
    i = wells.index(30)
    assert np.all(np.isnan(inp["sets"]["J"][i])) and np.all(np.isfinite(inp["sets"]["S"][i]))


def test_determinism_png(l3):
    fd = os.path.join(l3["out_root"], "figures")
    before = dict((f, open(os.path.join(fd, f), "rb").read()) for f in os.listdir(fd)
                  if f.endswith(".png") or f == "FIGURES.md")
    rc, out, err = _figs(l3["look"])
    assert rc == 0
    for f, b in before.items():
        assert open(os.path.join(fd, f), "rb").read() == b, f


def test_bad_arguments(l3):
    rc, _o, _e = H.run_cli("look_figures.py", ["--look-config", l3["look"]])
    assert rc == 2


# ---------------------------------------------------------------- amendment 3 (tester 2026-12-04_1121)

def test_a3_L2_strict_json_with_nulls_feeds_L3(tmp_path):
    """Boundary L2 -> L3 under amendment 3 (F3): L2's json is strict JSON
    with non-finite numbers as null (here S's joint_nats of well 3) and the
    sets CSV holds 'nan'. L3 reads the json (axes, log_axes) and the CSVs
    and draws the 3 figures, exit 0; the S values it draws for well 3 are
    the CSV's physical values (finite)."""
    def edit(k, a, js, stage):
        if stage == "candidates":
            H.recandidate_a3(a, K, N_POST)
            if 3 in a["cand_well"]:
                i, j = H.brute_S(a["well"], a["contaminated"], a["logq_draws"])[3]
                a["cand_joint"][(a["cand_win"] == i) & (a["cand_draw"] == j)] = np.nan
    out_root, _c, _s, look = _setup(str(tmp_path), shard_kw={"edit": edit})
    doc = H.strict_json_load(os.path.join(out_root, "ann", "ann_parameter_sets.json"))
    s3 = [r for r in doc["rows"] if r["set_id"] == "w3_S"][0]
    assert s3["joint_nats"] is None
    rc, out, err = _figs(look)
    assert rc == 0, out + err
    assert "LOOK FIGURES OK: 3 figure(s)" in out
    LF, cfg, inp, figs = _in_process(look)
    wells = inp["sets"]["wells"].tolist()
    i = wells.index(3)
    rows = [r for r in _read_csv(os.path.join(out_root, "ann", "ann_parameter_sets.csv"))
            if r["set_id"] == "w3_S"]
    assert len(rows) == 1 and rows[0]["joint_nats"] == "nan"
    assert np.all(np.isfinite(inp["sets"]["S"][i]))
