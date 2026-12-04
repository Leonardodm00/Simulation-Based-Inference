"""Spec-derived tests of block L2 (look_vectors.py) of
specs/LINDDUP_FIRST_LOOK.md: (E3)-(E8), the ANN checks, the CSV / json
contracts, amendments 1 and 2. Written by the independent integration
tester from the spec; expected values come from the tester's brute force
(tests/spec/_look_spec_helpers.py), numpy and the synthetic inputs.

    python3 -m pytest tests/spec/test_spec_blockL2_vectors.py -q

Pure ASCII, LF only.
"""

import csv
import hashlib
import json
import math
import os
import shutil

import numpy as np
import numpy.testing as npt
import pytest

import _look_spec_helpers as H

H.look_import_path()
import look_vectors as LV  # noqa: E402  (the code under test: its pure functions)

N_POST, K, M = 8, 3, 2


# ---------------------------------------------------------------- setup

def _setup(tmp, n_shards=2, campaign_kw=None, shard_kw=None, look_kw=None):
    out_root = os.path.join(tmp, "out")
    camp = H.make_campaign(os.path.join(tmp, "campaign"), **(campaign_kw or {}))
    shards = H.make_shards(out_root, n_shards=n_shards, M=M, n_post=N_POST, K=K,
                           **(shard_kw or {}))
    lk = H.look_config_dict(out_root, camp["root"], n_shards=n_shards, n_post=N_POST,
                            candidates_per_window=K, **(look_kw or {}))
    look = H.write_json(os.path.join(tmp, "look_config.json"), lk)
    return out_root, camp, shards, look


def _run(look, control=H.CONTROL, extra=()):
    return H.run_cli("look_vectors.py", ["--look-config", look, "--control-cls", str(control)]
                     + list(extra))


def _read_csv(path):
    with open(path, newline="") as fh:
        rd = csv.reader(fh)
        head = next(rd)
        return head, [r for r in rd]


def _expected_columns(names, units, n_dims):
    base = ["set_id", "kind", "well", "cls", "condition", "reliability", "batch", "n_windows",
            "source_row", "source_subregion", "source_window_idx", "cand_rank",
            "logq_own_nats", "joint_nats", "joint_per_window_nats"]
    return (base + ["u_" + n for n in names]
            + ["%s_%s" % (n, H.unit_tag(u)) for n, u in zip(names, units)]
            + ["theta37_%d" % i for i in range(n_dims)]
            + ["params37_%d" % i for i in range(n_dims)])


def _expected(shards, camp, control=H.CONTROL):
    """The tester's sets and posterior rows from the shards, by (E3)-(E8)."""
    names, bounds = H.bank_axes()
    p = len(names)
    log_mask = np.array([n != H.CONN and camp["logs"][n] for n in names])
    units = ["1" if n == H.CONN else camp["units"][n] for n in names]
    sets, wrows = [], []
    per_well = []
    for a, _js in shards:
        J = H.brute_J(a["cand_well"], a["cand_joint"])
        S = H.brute_S(a["well"], a["contaminated"], a["logq_draws"])
        for w in sorted(set(a["well"].tolist())):
            I = np.flatnonzero((a["well"] == w) & ~a["contaminated"])
            if I.size == 0:
                continue
            per_well.append((w, a, I, J.get(w), S.get(w)))
    per_well.sort(key=lambda r: r[0])
    for w, a, I, jc, sws in per_well:
        cls = int(a["cls"][I[0]])
        batch = int(a["batch"][I[0]])
        cond = "control" if cls == control else "DUP"
        rel = H.CONTROL_FLAG if cls == control else "ok"
        phys = {}
        picks = []
        if jc is not None:
            picks.append(("J", jc))
        if sws is not None:
            hit = np.flatnonzero((a["cand_win"] == sws[0]) & (a["cand_draw"] == sws[1]))
            assert hit.size == 1, "tester: S is not a candidate (synthetic setup)"
            picks.append(("S", int(hit[0])))
        for kind, c in picks:
            win, drw = int(a["cand_win"][c]), int(a["cand_draw"][c])
            u = a["draws"][win, drw].astype(np.float64)
            t = H.coord(u, bounds)
            v = H.physical(t, log_mask)
            th = camp["theta_const"].copy()
            pa = camp["params_const"].copy()
            for k, n in enumerate(names):
                if n == H.CONN:
                    continue
                col = camp["cols"][n]
                th[col] = t[k]
                pa[col] = camp["s"][n] * (math.exp(t[k]) if camp["logs"][n] else t[k])
            joint = float(a["cand_joint"][c])
            sets.append({"set_id": "w%d_%s" % (w, kind), "kind": kind, "well": w, "cls": cls,
                         "condition": cond, "reliability": rel, "batch": batch,
                         "n_windows": int(I.size), "source_row": int(a["rows"][win]),
                         "source_subregion": int(a["subregion"][win]),
                         "source_window_idx": int(a["window_idx"][win]),
                         "cand_rank": int(a["cand_rank"][c]),
                         "logq_own_nats": float(a["logq_draws"][win, drw]),
                         "joint_nats": joint, "joint_per_window_nats": joint / I.size,
                         "u": u, "v": v, "theta37": th, "params37": pa})
            phys[kind] = v
        pooled = a["draws"][I].reshape(-1, p).astype(np.float64)
        for k, n in enumerate(names):
            uq = np.array([H.inverted_cdf(pooled[:, k], q) for q in (0.05, 0.5, 0.95)])
            tq = bounds[k, 0] + uq * (bounds[k, 1] - bounds[k, 0])
            vq = np.exp(tq) if log_mask[k] else tq
            wrows.append({"well": w, "cls": cls, "condition": cond, "batch": batch, "axis": n,
                          "unit": units[k], "n_windows": int(I.size),
                          "n_draws": int(pooled.shape[0]), "q": vq, "uq": uq,
                          "J": phys["J"][k] if "J" in phys else None,
                          "S": phys["S"][k] if "S" in phys else None})
    return names, bounds, log_mask, units, sets, wrows


# ---------------------------------------------------------------- (E5)-(E6), V1

def test_V1_coord_physical_known_values():
    names, cols, units, logs, boxes, s = H.ann_axes()
    b = np.array(boxes)
    lm = np.array(logs)
    for uval, pick in ((0.0, 0), (1.0, 1)):
        v = LV.to_physical(LV.to_coord(np.full(len(names), uval), b), lm)
        want = np.array([a[3][pick] for a in H.ANN_AXES])
        # exp(ln(x)) loses a few ulp; 1e-12 relative is far below any physical meaning
        npt.assert_allclose(v, want, rtol=1e-12, atol=0)
    v = LV.to_physical(LV.to_coord(np.full(len(names), 0.5), b), lm)
    i_g, i_s = names.index("gbarA"), names.index("Sigma")
    npt.assert_allclose(v[i_g], math.sqrt(0.01 * 10.0), rtol=1e-12)   # 0.3162 nS
    assert abs(v[i_s] - 9.0) <= 1e-12                                  # 9 mV, linear
    # shapes and dtype: (..., p) in, float64 of the same shape out
    u3 = np.random.default_rng(0).uniform(size=(4, 5, len(names))).astype(np.float32)
    t3 = LV.to_coord(u3, b)
    assert t3.shape == u3.shape and t3.dtype == np.float64
    v3 = LV.to_physical(t3, lm)
    assert v3.shape == u3.shape and v3.dtype == np.float64
    npt.assert_array_equal(v3[..., ~lm], t3[..., ~lm])          # identity on linear axes
    npt.assert_array_equal(v3[..., lm], np.exp(t3[..., lm]))
    npt.assert_array_equal(t3, H.coord(u3, b))
    # the input is not mutated
    t_in = t3.copy()
    LV.to_physical(t_in, lm)
    npt.assert_array_equal(t_in, t3)


def test_V2_round_trip_iteration_files(tmp_path):
    """V2: each iteration file's active theta -> u (to_unit_box's formula,
    the inverse of (E5)) -> back by (E5) within 1e-12; params37 of that u
    (ann_columns + the module's (E7)) equals the file's params within 1e-9
    relative."""
    camp = H.make_campaign(str(tmp_path / "campaign"))
    names, bounds = H.bank_axes()
    mans = sorted(os.path.join(camp["root"], d, "manifest.json")
                  for d in os.listdir(camp["root"]))
    ann = LV.ann_columns(mans, camp["iter_files"], names, bounds)
    for f in camp["iter_files"]:
        d = json.load(open(f))
        th, pa = np.array(d["theta"]), np.array(d["params"])
        t = np.array([0.5 if n == H.CONN else th[camp["cols"][n]] for n in names])
        u = (t - bounds[:, 0]) / (bounds[:, 1] - bounds[:, 0])
        t2 = LV.to_coord(u, bounds)
        npt.assert_allclose(t2, t, rtol=0, atol=1e-12)
        th37, pa37 = LV.vectors37(t2, names, ann)
        npt.assert_allclose(th37, th, rtol=0, atol=1e-12)
        npt.assert_allclose(pa37, pa, rtol=1e-9, atol=0)


# ---------------------------------------------------------------- (E3)-(E4), V3

def test_V3_select_J_against_brute_force():
    rng = np.random.default_rng(1)
    for trial in range(300):
        n = int(rng.integers(1, 30))
        w = np.sort(rng.integers(0, 5, size=n))
        j = rng.integers(-3, 3, size=n).astype(np.float64)        # many ties
        bad = rng.uniform(size=n) < 0.2
        j[bad] = rng.choice([np.nan, np.inf, -np.inf], size=bad.sum())
        assert LV.select_J(w, j) == H.brute_J(w, j), trial


def test_V3_select_S_against_brute_force():
    rng = np.random.default_rng(2)
    for trial in range(300):
        n, n_post = int(rng.integers(1, 12)), int(rng.integers(1, 6))
        w = rng.integers(0, 4, size=n)                              # wells interleaved
        c = rng.uniform(size=n) < 0.25
        lq = rng.integers(-2, 2, size=(n, n_post)).astype(np.float32)
        bad = rng.uniform(size=(n, n_post)) < 0.2
        lq[bad] = rng.choice(np.array([np.nan, np.inf, -np.inf], dtype=np.float32),
                             size=bad.sum())
        assert LV.select_S(w, c, lq) == H.brute_S(w, c, lq), trial


# ---------------------------------------------------------------- the ANN checks

def test_ann_columns_contract(tmp_path):
    camp = H.make_campaign(str(tmp_path / "campaign"))
    names, bounds = H.bank_axes()
    mans = sorted(os.path.join(camp["root"], d, "manifest.json")
                  for d in os.listdir(camp["root"]))
    ann = LV.ann_columns(mans, camp["iter_files"][:5], names, bounds)
    assert ann["n_dims"] == 37
    assert ann["cols"] == camp["cols"]
    npt.assert_array_equal(ann["log_mask"],
                           [n != H.CONN and camp["logs"][n] for n in names])
    assert list(ann["units"]) == ["1" if n == H.CONN else camp["units"][n] for n in names]
    s_want = np.array([np.nan if n == H.CONN else camp["s"][n] for n in names])
    # s_k is a ratio of two float64 numbers built from s_k: a few ulp
    npt.assert_allclose(ann["s"], s_want, rtol=1e-13, equal_nan=True)
    act = sorted(camp["cols"].values())
    const = np.setdiff1d(np.arange(37), act)
    npt.assert_array_equal(np.asarray(ann["theta_const"])[const], camp["theta_const"][const])
    npt.assert_array_equal(np.asarray(ann["params_const"])[const], camp["params_const"][const])


def test_iteration_files_read_in_spec_order(tmp_path):
    """Check 3: the first n_iter_files iter_*.json in sorted order over
    sorted sweep_* and topo_*, at most 4 per topology folder."""
    out_root, camp, _sh, look = _setup(str(tmp_path), campaign_kw={"n_topos": 3, "n_iter": 6},
                                       look_kw={"ann_n_iter_files": 10})
    rc, out, err = _run(look)
    assert rc == 0, out + err
    doc = json.load(open(os.path.join(out_root, "ann", "ann_parameter_sets.json")))
    want = []
    for sw in sorted(d for d in os.listdir(camp["root"]) if d.startswith("sweep_")):
        for tp in sorted(d for d in os.listdir(os.path.join(camp["root"], sw))
                         if d.startswith("topo_")):
            fs = sorted(f for f in os.listdir(os.path.join(camp["root"], sw, tp))
                        if f.startswith("iter_") and f.endswith(".json"))
            want += [os.path.join(camp["root"], sw, tp, f) for f in fs[:4]]
    want = want[:10]
    assert [os.path.abspath(p) for p in doc["iter_files"]] == want
    assert "from 10 iteration file(s)" in out


# ---------------------------------------------------------------- the outputs, V5, V6

@pytest.fixture(scope="module")
def l2_run(tmp_path_factory):
    tmp = str(tmp_path_factory.mktemp("l2"))
    out_root, camp, shards, look = _setup(tmp)
    rc, out, err = _run(look, extra=["--config", "ignored.json", "--eval-config", "x.json"])
    return {"tmp": tmp, "out_root": out_root, "camp": camp, "shards": shards, "look": look,
            "rc": rc, "out": out, "err": err}


def test_run_exit_and_pass_line(l2_run):
    r = l2_run
    assert r["rc"] == 0, r["out"] + r["err"]
    _n, _b, _lm, _u, sets, _w = _expected(r["shards"], r["camp"])
    wells = sorted(set(s["well"] for s in sets))
    n_ctrl = len(set(s["well"] for s in sets if s["cls"] == H.CONTROL))
    line = ("LOOK VECTORS OK: %d set(s) of %d well(s) (%d control, flagged), 37-D vectors from "
            "%d iteration file(s)" % (len(sets), len(wells), n_ctrl, 12))
    assert line in r["out"], r["out"]
    files = H.tree_files(os.path.join(r["out_root"], "ann"))
    assert files == ["ann_parameter_sets.csv", "ann_parameter_sets.json",
                     "posterior_wells.csv"], files


def test_V5_sets_csv_header_rows_values(l2_run):
    r = l2_run
    names, bounds, lm, units, sets, _w = _expected(r["shards"], r["camp"])
    head, rows = _read_csv(os.path.join(r["out_root"], "ann", "ann_parameter_sets.csv"))
    assert head == _expected_columns(names, units, 37)
    assert len(rows) == len(sets)
    p = len(names)
    i0 = 15
    for row, e in zip(rows, sets):
        d = dict(zip(head, row))
        for key in ("set_id", "kind", "condition", "reliability"):
            assert d[key] == e[key], (key, d[key], e[key])
        for key in ("well", "cls", "batch", "n_windows", "source_row", "source_subregion",
                    "source_window_idx", "cand_rank"):
            assert int(d[key]) == e[key], (e["set_id"], key, d[key], e[key])
        # floats written with repr(float(x)): they read back exactly
        for key in ("logq_own_nats", "joint_nats", "joint_per_window_nats"):
            assert float(d[key]) == e[key], (e["set_id"], key, d[key], e[key])
        u = np.array([float(x) for x in row[i0:i0 + p]])
        npt.assert_array_equal(u, e["u"])
        v = np.array([float(x) for x in row[i0 + p:i0 + 2 * p]])
        # the same formulas in float64: equal to the last ulp or two
        npt.assert_allclose(v, e["v"], rtol=4e-16 * 4, atol=0)
        th = np.array([float(x) for x in row[i0 + 2 * p:i0 + 2 * p + 37]])
        pa = np.array([float(x) for x in row[i0 + 2 * p + 37:]])
        npt.assert_allclose(th, e["theta37"], rtol=4e-16 * 4, atol=0)
        # s_k is read back as params / f(theta) of a file: a few ulp
        npt.assert_allclose(pa, e["params37"], rtol=1e-13, atol=0)
    # wells ascending, J before S
    order = [(int(dict(zip(head, r_))["well"]), dict(zip(head, r_))["kind"]) for r_ in rows]
    assert order == sorted(order, key=lambda t: (t[0], t[1] != "J"))


def test_V5_control_rows_flagged(l2_run):
    head, rows = _read_csv(os.path.join(l2_run["out_root"], "ann", "ann_parameter_sets.csv"))
    seen = set()
    for r in rows:
        d = dict(zip(head, r))
        ctl = int(d["cls"]) == H.CONTROL
        seen.add(ctl)
        assert d["condition"] == ("control" if ctl else "DUP")
        assert d["reliability"] == (H.CONTROL_FLAG if ctl else "ok")
    assert seen == {True, False}


def test_E8_V6_posterior_wells(l2_run):
    r = l2_run
    names, bounds, lm, units, _sets, wrows = _expected(r["shards"], r["camp"])
    head, rows = _read_csv(os.path.join(r["out_root"], "ann", "posterior_wells.csv"))
    assert head == ["well", "cls", "condition", "batch", "axis", "unit", "n_windows", "n_draws",
                    "q05", "q50", "q95", "u_q05", "u_q50", "u_q95", "J", "S"]
    assert len(rows) == len(wrows)
    for row, e in zip(rows, wrows):
        d = dict(zip(head, row))
        assert (int(d["well"]), d["axis"]) == (e["well"], e["axis"])
        assert d["unit"] == e["unit"]                        # unsanitised (amendment 1)
        assert int(d["cls"]) == e["cls"] and d["condition"] == e["condition"]
        assert int(d["batch"]) == e["batch"]
        assert int(d["n_windows"]) == e["n_windows"] and int(d["n_draws"]) == e["n_draws"]
        uq = np.array([float(d[k]) for k in ("u_q05", "u_q50", "u_q95")])
        npt.assert_array_equal(uq, e["uq"])                 # an order statistic: exact
        q = np.array([float(d[k]) for k in ("q05", "q50", "q95")])
        npt.assert_allclose(q, e["q"], rtol=4e-16 * 4, atol=0)
        for kd in ("J", "S"):
            if e[kd] is None:
                assert d[kd] == ""
            else:
                npt.assert_allclose(float(d[kd]), e[kd], rtol=4e-16 * 4, atol=0)
    # V6: the quantiles of the mapped pooled draws (numpy, inverted_cdf) equal
    # the mapped quantiles within 1e-12 relative
    for a, _js in r["shards"]:
        for w in sorted(set(a["well"].tolist())):
            I = np.flatnonzero((a["well"] == w) & ~a["contaminated"])
            if I.size == 0:
                continue
            pooled = a["draws"][I].reshape(-1, len(names)).astype(np.float64)
            vq_draws = np.quantile(H.physical(H.coord(pooled, bounds), lm), (0.05, 0.5, 0.95),
                                   axis=0, method="inverted_cdf")
            got = np.array([[float(dict(zip(head, rr))[k]) for k in ("q05", "q50", "q95")]
                            for rr in rows if int(rr[0]) == w])          # (p, 3)
            npt.assert_allclose(got.T, vq_draws, rtol=1e-12, atol=0)


def test_json_contract_amendments(l2_run):
    r = l2_run
    names, bounds, lm, units, sets, _w = _expected(r["shards"], r["camp"])
    path = os.path.join(r["out_root"], "ann", "ann_parameter_sets.json")
    raw = open(path).read()
    assert raw.isascii()
    doc = json.loads(raw)
    assert doc["schema"] == "linddup_ann_sets/1"
    assert doc["columns"] == _expected_columns(names, units, 37)
    assert len(doc["rows"]) == len(sets)
    assert doc["rows"][0]["set_id"] == sets[0]["set_id"]
    assert doc["axes"]["names"] == names
    npt.assert_array_equal(np.array(doc["axes"]["bounds"]), bounds)
    assert doc["log_axes"] == [n for n, m in zip(names, lm) if m]     # a sublist, in order
    assert list(doc["units"]) == units
    assert doc["control_cls"] == H.CONTROL
    assert doc["campaign_root"] == r["camp"]["root"]
    assert "unit box" in doc["coordinate_note"] and "uniform" in doc["coordinate_note"]
    assert doc["wells_without_J"] == [] and doc["wells_without_S"] == []
    assert doc["nonfinite_logq"] == 0 and doc["nonfinite_joint"] == 0
    assert len(doc["manifests"]) == 2 and len(doc["iter_files"]) == 12
    # the shards' provenance hashes
    shas = []
    for k in range(2):
        for ext in ("npz", "json"):
            p_ = os.path.join(r["out_root"], "samples", "look_sample_s%d.%s" % (k, ext))
            shas.append(hashlib.sha256(open(p_, "rb").read()).hexdigest())
    assert all(s in raw for s in shas)


def test_outputs_ascii_lf_no_tmp(l2_run):
    d = os.path.join(l2_run["out_root"], "ann")
    for f in os.listdir(d):
        b = open(os.path.join(d, f), "rb").read()
        assert b.isascii() and b"\r" not in b, f
        assert not f.endswith(".tmp")


def test_determinism(l2_run):
    r = l2_run
    d = os.path.join(r["out_root"], "ann")
    before = dict((f, open(os.path.join(d, f), "rb").read()) for f in os.listdir(d))
    rc, out, err = _run(r["look"])
    assert rc == 0, out + err
    for f, b in before.items():
        assert open(os.path.join(d, f), "rb").read() == b, f


def test_unit_tags_in_header(l2_run):
    head, _rows = _read_csv(os.path.join(l2_run["out_root"], "ann", "ann_parameter_sets.csv"))
    for col in ("gL_uS_cm_2", "rate_1_s", "conn_prob_1", "gbarA_nS", "Sigma_mV"):
        assert col in head, col


def test_cli_bad_arguments(l2_run):
    rc, out, err = H.run_cli("look_vectors.py", ["--look-config", l2_run["look"]])
    assert rc == 2
    rc, out, err = H.run_cli("look_vectors.py", ["--look-config", l2_run["look"],
                                                 "--control-cls", "x"])
    assert rc == 2


# ---------------------------------------------------------------- refusals, V4

def _refuses(tmp, mutate, look_kw=None, control=H.CONTROL, shard_kw=None):
    out_root, camp, shards, look = _setup(tmp, look_kw=look_kw, shard_kw=shard_kw)
    mutate(out_root, camp, look)
    rc, out, err = _run(look, control=control)
    assert rc == 3, (rc, out, err)
    assert "REFUSE:" in out
    assert H.tree_files(os.path.join(out_root, "ann")) == []
    return out


def _edit_json(path, fn):
    d = json.load(open(path))
    fn(d)
    H.write_json(path, d)


def test_V4_manifest_bound_changed_1e6(tmp_path):
    def m(out_root, camp, look):
        _edit_json(os.path.join(camp["root"], "sweep_1", "manifest.json"),
                   lambda d: d["param_bounds_theta"][camp["cols"]["gbarA"]].__setitem__(
                       1, d["param_bounds_theta"][camp["cols"]["gbarA"]][1] + 1e-6))
    _refuses(str(tmp_path), m)


def test_V4_shard_bounds_off_from_manifests_1e6(tmp_path):
    def m(out_root, camp, look):
        for k in range(2):
            p = os.path.join(out_root, "samples", "look_sample_s%d.json" % k)
            _edit_json(p, lambda d: d["axes"]["bounds"][1].__setitem__(
                0, d["axes"]["bounds"][1][0] + 1e-6))
    _refuses(str(tmp_path), m)


def test_bounds_within_1e9_accepted(tmp_path):
    out_root, camp, _sh, look = _setup(str(tmp_path))
    for k in range(2):
        p = os.path.join(out_root, "samples", "look_sample_s%d.json" % k)
        _edit_json(p, lambda d: d["axes"]["bounds"][1].__setitem__(
            0, d["axes"]["bounds"][1][0] + 1e-10))
    rc, out, err = _run(look)
    assert rc == 0, out + err


def test_V4_constant_column_differs(tmp_path):
    def m(out_root, camp, look):
        f = camp["iter_files"][4]
        _edit_json(f, lambda d: d["params"].__setitem__(1, d["params"][1] + 1e-12))
    _refuses(str(tmp_path), m)


def test_V4_axis_name_missing(tmp_path):
    def m(out_root, camp, look):
        for k in range(2):
            p = os.path.join(out_root, "samples", "look_sample_s%d.json" % k)
            _edit_json(p, lambda d: d["axes"]["names"].__setitem__(4, "gbarX"))
    _refuses(str(tmp_path), m)


def test_ratio_off_by_1e8_refused_and_1e12_accepted(tmp_path):
    def bump(rel):
        def m(out_root, camp, look):
            c = camp["cols"]["tauA"]
            _edit_json(camp["iter_files"][7],
                       lambda d: d["params"].__setitem__(c, d["params"][c] * (1.0 + rel)))
        return m
    _refuses(str(tmp_path / "a"), bump(1e-8))
    out_root, camp, _sh, look = _setup(str(tmp_path / "b"))
    bump(1e-12)(out_root, camp, look)
    rc, out, err = _run(look)
    assert rc == 0, out + err


def test_conn_prob_bounds_outside_unit_interval(tmp_path):
    def m(out_root, camp, look):
        i = H.BANK_AXES.index(H.CONN)
        for k in range(2):
            p = os.path.join(out_root, "samples", "look_sample_s%d.json" % k)
            _edit_json(p, lambda d: d["axes"]["bounds"].__setitem__(i, [0.05, 1.2]))
    _refuses(str(tmp_path), m)


def test_no_manifest(tmp_path):
    def m(out_root, camp, look):
        for d in os.listdir(camp["root"]):
            os.remove(os.path.join(camp["root"], d, "manifest.json"))
    _refuses(str(tmp_path), m)


def test_iteration_param_names_differ(tmp_path):
    def m(out_root, camp, look):
        _edit_json(camp["iter_files"][2], lambda d: d["param_names"].__setitem__(0, "Q"))
    _refuses(str(tmp_path), m)


def test_missing_shard(tmp_path):
    def m(out_root, camp, look):
        os.remove(os.path.join(out_root, "samples", "look_sample_s1.npz"))
    _refuses(str(tmp_path), m)


@pytest.mark.parametrize("key,value", [("ensemble", "B1:B1"), ("bank", "other"), ("M", 3),
                                       ("n_post", 10), ("p", 13), ("K", 4), ("n_shards", 3),
                                       ("axes", "names")])
def test_shards_disagree(tmp_path, key, value):
    def m(out_root, camp, look):
        def f(d):
            if key == "axes":
                d["axes"]["names"] = d["axes"]["names"][::-1]
            else:
                d[key] = value
        _edit_json(os.path.join(out_root, "samples", "look_sample_s1.json"), f)
    _refuses(str(tmp_path), m)


def test_control_class_absent(tmp_path):
    _refuses(str(tmp_path), lambda *a: None, control=9)


# ---------------------------------------------------------------- amendment 2

def test_amendment2_nonfinite_no_refusal(tmp_path):
    """A well whose clean windows' logq_draws are all NaN has no S; a well
    whose cand_joint are all non-finite has no J; counts in the json, a
    WARNING line, exit 0, empty J / S cells in posterior_wells.csv."""
    def edit(k, a, js, stage):
        if stage == "arrays" and 31 in a["well"]:
            a["logq_draws"][a["well"] == 31] = np.nan
        if stage == "candidates" and 30 in a["cand_well"]:
            sel = a["cand_well"] == 30
            a["cand_joint"][sel] = np.where(np.arange(sel.sum()) % 2, -np.inf, np.nan)
    out_root, camp, shards, look = _setup(str(tmp_path), shard_kw={"edit": edit})
    rc, out, err = _run(look)
    assert rc == 0, out + err
    assert "WARNING" in out
    doc = json.load(open(os.path.join(out_root, "ann", "ann_parameter_sets.json")))
    assert doc["wells_without_S"] == [31]
    assert doc["wells_without_J"] == [30]
    n_lq = sum(int(np.sum(~np.isfinite(a["logq_draws"][~a["contaminated"]]))) for a, _ in shards)
    n_j = sum(int(np.sum(~np.isfinite(a["cand_joint"]))) for a, _ in shards)
    assert doc["nonfinite_logq"] == n_lq and doc["nonfinite_joint"] == n_j
    head, rows = _read_csv(os.path.join(out_root, "ann", "ann_parameter_sets.csv"))
    ids = [dict(zip(head, r))["set_id"] for r in rows]
    assert "w31_S" not in ids and "w31_J" in ids
    assert "w30_J" not in ids and "w30_S" in ids
    _n, _b, _lm, _u, sets, wrows = _expected(shards, camp)
    assert ids == [s["set_id"] for s in sets]
    ph, prow = _read_csv(os.path.join(out_root, "ann", "posterior_wells.csv"))
    for rr in prow:
        d = dict(zip(ph, rr))
        if d["well"] == "31":
            assert d["S"] == "" and d["J"] != ""
        if d["well"] == "30":
            assert d["J"] == "" and d["S"] != ""


def test_amendment2_plus_inf_logq_at_rank0_K1(tmp_path):
    """A +inf logq_draws value of a clean window (a non-finite value, left
    out of (E4) and not a refusal, amendment 2). L1 ranks candidates by
    numpy.argsort(-logq, kind="stable") (spec L1 step 4), which puts +inf
    first; with K = 1 the finite best draw of that window, S by (E4), is not
    a candidate. Spec: 'Neither is a refusal'; the well keeps its S."""
    def edit(k, a, js, stage):
        if stage == "arrays" and 3 in a["well"]:
            i = np.flatnonzero((a["well"] == 3) & ~a["contaminated"])
            for ii in i:                          # every window of well 3: +inf at draw 0
                a["logq_draws"][ii, 0] = np.inf
    tmp = str(tmp_path)
    out_root = os.path.join(tmp, "out")
    camp = H.make_campaign(os.path.join(tmp, "campaign"))
    H.make_shards(out_root, n_shards=2, M=M, n_post=N_POST, K=1, edit=edit)
    look = H.write_json(os.path.join(tmp, "look_config.json"),
                        H.look_config_dict(out_root, camp["root"], n_post=N_POST,
                                           candidates_per_window=1))
    rc, out, err = _run(look)
    assert rc == 0, "exit %d: %s" % (rc, (out + err).strip().splitlines()[-1])
    head, rows = _read_csv(os.path.join(out_root, "ann", "ann_parameter_sets.csv"))
    assert "w3_S" in [dict(zip(head, r))["set_id"] for r in rows]


def test_amendment2_plus_inf_logq_S_rank(tmp_path):
    """With K = 3 the same +inf value: S (E4) is the window's finite best
    draw, which L1 ranked 1, not 0; the spec says u_S(w) 'is the
    first-ranked candidate of its window'. Records the rank L2 writes."""
    def edit(k, a, js, stage):
        if stage == "arrays" and 3 in a["well"]:
            for ii in np.flatnonzero((a["well"] == 3) & ~a["contaminated"]):
                a["logq_draws"][ii, 0] = np.inf
    out_root, camp, shards, look = _setup(str(tmp_path), shard_kw={"edit": edit})
    rc, out, err = _run(look)
    assert rc == 0, out + err
    head, rows = _read_csv(os.path.join(out_root, "ann", "ann_parameter_sets.csv"))
    d = [dict(zip(head, r)) for r in rows if dict(zip(head, r))["set_id"] == "w3_S"][0]
    assert d["cand_rank"] == "0", "S of well 3 has cand_rank %s" % d["cand_rank"]


# ---------------------------------------------------------------- swappability

def test_swap_n_shards_same_sets(tmp_path):
    """Directive audit (swappability): the same bank sharded 3 ways instead
    of 2 gives the same sets and summaries (selection is per well)."""
    r2 = _setup(str(tmp_path / "two"), n_shards=2)
    r3 = _setup(str(tmp_path / "three"), n_shards=3)
    for out_root, _c, _s, look in (r2, r3):
        rc, out, err = _run(look)
        assert rc == 0, out + err
    for f in ("ann_parameter_sets.csv", "posterior_wells.csv"):
        a = open(os.path.join(r2[0], "ann", f)).read()
        b = open(os.path.join(r3[0], "ann", f)).read()
        assert a == b, f


def test_nonfinite_S_joint_is_J_at_the_vector(tmp_path):
    """Amendment 2 leaves a non-finite cand_joint out of (E3) only: an S
    whose candidate has a non-finite J_w keeps its row, and joint_nats is
    J_w at the vector (here NaN)."""
    def edit(k, a, js, stage):
        if stage == "candidates" and 3 in a["cand_well"]:
            i, j = H.brute_S(a["well"], a["contaminated"], a["logq_draws"])[3]
            a["cand_joint"][(a["cand_win"] == i) & (a["cand_draw"] == j)] = np.nan
    out_root, camp, shards, look = _setup(str(tmp_path), shard_kw={"edit": edit})
    rc, out, err = _run(look)
    assert rc == 0, out + err
    head, rows = _read_csv(os.path.join(out_root, "ann", "ann_parameter_sets.csv"))
    d = [dict(zip(head, r)) for r in rows if r[0] == "w3_S"][0]
    assert math.isnan(float(d["joint_nats"]))


@pytest.mark.xfail(strict=True, reason="F3 (spec gap S3): a non-finite joint_nats is written "
                                       "to ann_parameter_sets.json as a bare NaN token")
def test_F3_sets_json_is_strict_json_with_a_nonfinite_S_joint(tmp_path):
    def edit(k, a, js, stage):
        if stage == "candidates" and 3 in a["cand_well"]:
            i, j = H.brute_S(a["well"], a["contaminated"], a["logq_draws"])[3]
            a["cand_joint"][(a["cand_win"] == i) & (a["cand_draw"] == j)] = np.nan
    out_root, camp, shards, look = _setup(str(tmp_path), shard_kw={"edit": edit})
    rc, out, err = _run(look)
    assert rc == 0, out + err
    raw = open(os.path.join(out_root, "ann", "ann_parameter_sets.json")).read()

    def strict(c):
        raise ValueError("non-standard JSON constant %s" % c)
    json.loads(raw, parse_constant=strict)


# ---------------------------------------------------------------- amendment 3 (tester 2026-12-04_1121)
#
# Spec v4: L1 ranks a non-finite logq last (F1), so (E4)'s u_S is its
# window's rank-0 candidate; L2's json is strict JSON, a non-finite number
# written as null, the CSV keeps repr(float(x)) (F3).

_OBSOLETE_F1 = ("obsolete after amendment 3 (spec v4, F1): the synthetic shards rank +inf "
                "first (the v3 reading of L1 step 4), which L1 no longer produces; replaced "
                "by test_a3_plus_inf_logq_S_rank0")
_OBSOLETE_F3 = ("obsolete after amendment 3 (spec v4, F3): the strict xfail documented the "
                "bare NaN token, which is fixed (it XPASSes); replaced by "
                "test_a3_strict_json_nonfinite")
test_amendment2_plus_inf_logq_at_rank0_K1 = pytest.mark.skip(reason=_OBSOLETE_F1)(
    test_amendment2_plus_inf_logq_at_rank0_K1)
test_amendment2_plus_inf_logq_S_rank = pytest.mark.skip(reason=_OBSOLETE_F1)(
    test_amendment2_plus_inf_logq_S_rank)
test_F3_sets_json_is_strict_json_with_a_nonfinite_S_joint = pytest.mark.skip(
    reason=_OBSOLETE_F3)(test_F3_sets_json_is_strict_json_with_a_nonfinite_S_joint)


@pytest.mark.parametrize("Kc", [1, 3])
def test_a3_plus_inf_logq_S_rank0(tmp_path, Kc):
    """+inf at draw 0 of every clean window of well 3, shards built by the
    amended L1 rule (non-finite last): exit 0, no refusal; w3_S is (E4)'s
    finite best draw (brute force) and has cand_rank 0; the whole sets CSV
    is the tester's (E3)-(E7)."""
    def edit(k, a, js, stage):
        if stage == "arrays" and 3 in a["well"]:
            for ii in np.flatnonzero((a["well"] == 3) & ~a["contaminated"]):
                a["logq_draws"][ii, 0] = np.inf
        if stage == "candidates":
            H.recandidate_a3(a, Kc, N_POST)
    tmp = str(tmp_path)
    out_root = os.path.join(tmp, "out")
    camp = H.make_campaign(os.path.join(tmp, "campaign"))
    shards = H.make_shards(out_root, n_shards=2, M=M, n_post=N_POST, K=Kc, edit=edit)
    look = H.write_json(os.path.join(tmp, "look_config.json"),
                        H.look_config_dict(out_root, camp["root"], n_post=N_POST,
                                           candidates_per_window=Kc))
    rc, out, err = _run(look)
    assert rc == 0, "exit %d: %s" % (rc, (out + err).strip().splitlines()[-1])
    head, rows = _read_csv(os.path.join(out_root, "ann", "ann_parameter_sets.csv"))
    by = dict((r[0], dict(zip(head, r))) for r in rows)
    a = [a for a, _js in shards if 3 in a["well"]][0]
    i, j = H.brute_S(a["well"], a["contaminated"], a["logq_draws"])[3]
    assert j != 0                                       # the +inf draw is not S
    d = by["w3_S"]
    assert d["cand_rank"] == "0", d["cand_rank"]
    assert int(d["source_row"]) == int(a["rows"][i])
    assert float(d["logq_own_nats"]) == float(a["logq_draws"][i, j])
    # every row of every well against the tester's expectation
    _n, _b, _lm, _u, sets, _w = _expected(shards, camp)
    assert [r[0] for r in rows] == [s["set_id"] for s in sets]
    for s in sets:
        for col in ("source_row", "cand_rank", "logq_own_nats", "joint_nats"):
            if col in s:
                assert float(by[s["set_id"]][col]) == float(s[col]), (s["set_id"], col)


def _a3_nonfinite_edit(k, a, js, stage):
    """Shards for the strict-JSON test (K = 3, the amended L1 rule):
    - well 3: S's cand_joint NaN (joint_nats and joint_per_window_nats NaN);
    - wells 21, 40, 30: the first clean window keeps one finite value
      (draw 4), every other value -inf, and draw 0 is +inf (well 21), NaN
      (well 40) or -inf (well 30); by the amended rule its candidates are
      draws 4, 0, 1 (ranks 0, 1, 2); draw 0 gets the well's highest
      cand_joint, so J's logq_own_nats is +inf, NaN or -inf."""
    if stage == "arrays":
        for w, v0 in ((21, np.inf), (40, np.nan), (30, -np.inf)):
            if w in a["well"]:
                i = np.flatnonzero((a["well"] == w) & ~a["contaminated"])[0]
                v = a["logq_draws"][i, 4]
                a["logq_draws"][i] = -np.inf
                a["logq_draws"][i, 0] = v0
                a["logq_draws"][i, 4] = v
    if stage == "candidates":
        H.recandidate_a3(a, K, N_POST)
        if 3 in a["cand_well"]:
            i, j = H.brute_S(a["well"], a["contaminated"], a["logq_draws"])[3]
            a["cand_joint"][(a["cand_win"] == i) & (a["cand_draw"] == j)] = np.nan
        for w, drw in ((21, 0), (40, 0), (30, 0)):
            if w in a["cand_well"]:
                i = np.flatnonzero((a["well"] == w) & ~a["contaminated"])[0]
                c = np.flatnonzero((a["cand_win"] == i) & (a["cand_draw"] == drw))
                assert c.size == 1, (w, drw)
                a["cand_joint"][c] = 1000.0


def test_a3_strict_json_nonfinite(tmp_path):
    """Amendment 3 (F3): ann_parameter_sets.json parses with a strict
    parser (no NaN / Infinity token); each non-finite number is null there;
    the CSV holds repr(float(x)) ('nan', 'inf', '-inf'); every other number
    of the json equals the CSV's, exactly; `s` of conn_prob is null; the
    counts of amendment 2 are the tester's."""
    out_root, camp, shards, look = _setup(str(tmp_path), shard_kw={"edit": _a3_nonfinite_edit})
    rc, out, err = _run(look)
    assert rc == 0, out + err
    pj = os.path.join(out_root, "ann", "ann_parameter_sets.json")
    raw = open(pj).read()
    assert "NaN" not in raw and "Infinity" not in raw
    doc = H.strict_json_load(pj)
    head, rows = _read_csv(os.path.join(out_root, "ann", "ann_parameter_sets.csv"))
    csv_by = dict((r[0], dict(zip(head, r))) for r in rows)
    js_by = dict((r["set_id"], r) for r in doc["rows"])
    assert sorted(csv_by) == sorted(js_by)
    want = {("w3_S", "joint_nats"): "nan", ("w3_S", "joint_per_window_nats"): "nan",
            ("w21_J", "logq_own_nats"): "inf", ("w40_J", "logq_own_nats"): "nan",
            ("w30_J", "logq_own_nats"): "-inf"}
    for (sid, col), cell in want.items():
        assert csv_by[sid][col] == cell, (sid, col, csv_by[sid][col])
        assert js_by[sid][col] is None, (sid, col, js_by[sid][col])
    n_null = 0
    for sid, r in js_by.items():
        for col in head:
            v, cell = r[col], csv_by[sid][col]
            if v is None:
                n_null += 1
                assert not math.isfinite(float(cell)), (sid, col, cell)
            elif isinstance(v, str):
                assert v == cell, (sid, col)
            else:
                assert float(cell) == float(v), (sid, col, cell, v)   # repr round trip: exact
    assert n_null == len(want)
    assert doc["s"][H.CONN] is None
    assert all(isinstance(doc["s"][n], float) and math.isfinite(doc["s"][n])
               for n in doc["s"] if n != H.CONN)
    n_lq = sum(int(np.sum(~np.isfinite(a["logq_draws"][~a["contaminated"]]))) for a, _ in shards)
    n_j = sum(int(np.sum(~np.isfinite(a["cand_joint"]))) for a, _ in shards)
    assert doc["nonfinite_logq"] == n_lq and doc["nonfinite_joint"] == n_j
    # posterior_wells.csv: unchanged by the json's nulls; finite everywhere
    ph, prow = _read_csv(os.path.join(out_root, "ann", "posterior_wells.csv"))
    for rr in prow:
        d = dict(zip(ph, rr))
        for col in ("q05", "q50", "q95", "u_q05", "u_q50", "u_q95", "J", "S"):
            assert math.isfinite(float(d[col])), (d["well"], col)


def test_a3_strict_json_finite_run_unchanged(l2_run):
    """On finite shards the strict writer changes nothing but the parser:
    the json parses strictly and has no null among the rows' numbers."""
    pj = os.path.join(l2_run["out_root"], "ann", "ann_parameter_sets.json")
    doc = H.strict_json_load(pj)
    for r in doc["rows"]:
        assert all(v is not None for v in r.values()), r["set_id"]
