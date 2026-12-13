"""Tester's spec tests for Block L5 (`look_hier.py`) of
specs/LINDDUP_FIRST_LOOK.md sec. 7, on REAL inputs: L1's shards and L4's
terms files produced by the real entry points on rec_fixture (the boundary
L4 -> L5 and L1 -> L5), plus the gate's rows and an ANN campaign written in
the contract's format (_hier_chain). Every expected value comes from the
spec through _hier_reference (a loop rewrite), from ev_gate (the gate the
spec names) or from numpy; none from look_hier.

Run: REC_FIXTURE=<dir> python3 -m pytest -q hpc/pipeline/tests/spec/test_spec_blockL5_hier.py

Pure ASCII, LF only.
"""

import json
import math
import os
import shutil
import sys

import numpy as np
import pytest
from numpy.testing import assert_allclose, assert_array_equal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _hier_chain as H  # noqa: E402
import _hier_reference as R  # noqa: E402

# 1e-9 nats: the CSV floats are repr (round-trip); the code sums float32
# terms in float64 by numpy's pairwise sum, the reference left to right: a
# few ulp of |J| ~ 1e2, far below 1e-9.
TOL_NATS = 1e-9
WINDOW_COLUMNS = ["row", "cls", "well", "subregion", "rep_group", "window_idx", "contaminated",
                  "gate_T", "gate_p", "flag", "used"]
NODE_COLUMNS = ["level", "node", "parent", "group", "cls", "control", "n_windows",
                "n_contaminated", "n_flagged", "n_used", "n_candidates", "has_set", "cand_row",
                "cand_draw", "cand_rank", "joint", "joint_per_window", "loss_under_parent"]
SET_COLUMNS = ["set_id", "level", "node", "group", "cls", "control", "n_used", "n_seeds",
               "joint", "joint_per_window"]
JSON_KEYS = ("schema", "ensemble", "bank", "levels", "K_h", "exclude_flagged", "alpha",
             "factors", "n_windows", "n_contaminated", "n_flagged", "n_used", "nodes_per_level",
             "nodes_without_set", "nonfinite_joint", "replay_sets", "replay_simulations",
             "control_cls", "axes", "log_axes", "units", "terms", "eval_sim_npz", "look_config",
             "seconds")
JSON_EXTRA = ("shards", "manifests", "iter_files", "outside_unit_box", "files")


@pytest.fixture(scope="module", autouse=True)
def _clean():
    yield
    H.cleanup()


_CH = {}


def base_chain():
    if "base" not in _CH:
        _CH["base"] = H.chain("l5base", control=0)
    return _CH["base"]


def _inputs(ch, exclude=None):
    look = json.load(open(ch["look"]))
    h = look["hier"]
    win, js0 = H.load_shards(os.path.join(ch["out_root"], "samples"))
    terms = dict((g, H.load_terms(ch["out_root"], g)) for g in range(ch["n_groups"]))
    gT, gp, flag = H.gate_flags(ch["sim"], win["z"], ch["ecfg"])
    names = js0["axes"]["names"]
    bounds = js0["axes"]["bounds"]
    ref = R.reference(win, terms, flag, h["levels"], h["exclude_flagged"] if exclude is None
                      else exclude, 0, names, bounds, ch["ann"], h["replay_levels"],
                      h["replay_seeds"])
    return look, win, js0, terms, (gT, gp, flag), names, bounds, ref


def _b(s):
    assert s in ("True", "False"), s
    return s == "True"


def _close(a, b, tol, what):
    a, b = float(a), float(b)
    if math.isnan(b):
        assert math.isnan(a), "%s: %r, expected NaN" % (what, a)
    else:
        assert abs(a - b) <= tol, "%s: %r, expected %r" % (what, a, b)


def _check_nodes(ch, ref, names, tol=TOL_NATS):
    p = len(names)
    hdr, rows = H.read_csv(os.path.join(ch["out_root"], "hier", "hier_nodes.csv"))
    assert hdr == NODE_COLUMNS + ["u_" + n for n in names] + ["v_" + n for n in names] \
        + ["s_" + n for n in names] + ["d_" + n for n in names]
    assert len(rows) == len(ref["nodes"])
    col = dict((c, i) for i, c in enumerate(hdr))
    for row, d in zip(rows, ref["nodes"]):
        tag = "%s %s" % (d["level"], d["node"])
        assert row[col["level"]] == d["level"] and row[col["node"]] == d["node"], tag
        assert row[col["parent"]] == d["parent"], tag
        for k in ("group", "cls", "n_windows", "n_contaminated", "n_flagged", "n_used",
                  "n_candidates"):
            assert int(row[col[k]]) == d[k], (tag, k, row[col[k]], d[k])
        assert _b(row[col["control"]]) == d["control"], tag
        assert _b(row[col["has_set"]]) == d["has_set"], tag
        for k in ("cand_row", "cand_draw", "cand_rank"):
            want = "" if d[k] is None else str(d[k])
            assert row[col[k]] == want, (tag, k, row[col[k]], want)
        _close(row[col["joint"]], d["joint"], tol, tag + " joint")
        _close(row[col["joint_per_window"]], d["jpw"], tol, tag + " jpw")
        _close(row[col["loss_under_parent"]], d["loss"], tol, tag + " loss")
        u = d["u"] if d["u"] is not None else [float("nan")] * p
        v = d["v"] if d["v"] is not None else [float("nan")] * p
        for k, nm in enumerate(names):
            # u: float32 cand_u written as float64 repr -> exact
            _close(row[col["u_" + nm]], u[k], 0.0, tag + " u_" + nm)
            # v: exp of the same float64 t -> 1e-12 relative
            _close(row[col["v_" + nm]], v[k], 1e-12 * max(1.0, abs(v[k])) if not math.isnan(v[k])
                   else 0, tag + " v_" + nm)
            # s, d: standard deviations of numbers in [0, 1]; 1e-12
            _close(row[col["s_" + nm]], d["s"][k], 1e-12, tag + " s_" + nm)
            _close(row[col["d_" + nm]], d["d"][k], 1e-12, tag + " d_" + nm)
    return hdr, rows


# ------------------------------------------------------------------ tests

def test_hh1_contract_and_pass_line():
    ch = base_chain()
    rc, out = ch["l5"]
    assert rc == 0, out
    look, win, js0, terms, gate, names, bounds, ref = _inputs(ch)
    c = ref["counts"]
    L = len(look["hier"]["levels"])
    n_level_nodes = sum(c["nodes_per_level"][lv["name"]] for lv in look["hier"]["levels"])
    n_without = sum(len(c["nodes_without_set"][lv["name"]]) for lv in look["hier"]["levels"])
    want = ("LOOK HIER OK: %d node(s) over %d level(s), %d replay set(s), %d of %d window(s) "
            "flagged (excluded), %d node(s) without a set"
            % (n_level_nodes, L, c["replay_sets"], c["n_flagged"], c["n_windows"] - c["n_contaminated"],
               n_without))
    assert out.strip().splitlines()[-1] == want, (out, want)
    hd = os.path.join(ch["out_root"], "hier")
    hw, rw = H.read_csv(os.path.join(hd, "hier_windows.csv"))
    assert hw == WINDOW_COLUMNS + ["m_" + n for n in names]
    assert len(rw) == 24
    hn, rn = H.read_csv(os.path.join(hd, "hier_nodes.csv"))
    assert len(rn) == 24 + n_level_nodes
    hs, rs = H.read_csv(os.path.join(hd, "hier_parameter_sets.csv"))
    assert hs[:len(SET_COLUMNS)] == SET_COLUMNS
    assert len(rs) == c["replay_sets"]
    js = json.load(open(os.path.join(hd, "hier.json")))
    miss = [k for k in JSON_KEYS + JSON_EXTRA if k not in js]
    assert not miss, miss
    assert js["schema"] == "linddup_look_hier/1"
    for k in ("n_windows", "n_contaminated", "n_flagged", "n_used", "nonfinite_joint",
              "replay_sets", "replay_simulations", "nodes_per_level", "nodes_without_set"):
        assert js[k] == c[k], (k, js[k], c[k])
    ecfg = json.load(open(ch["ecfg"]))
    assert js["alpha"] == ecfg["gate"]["alpha"] and js["factors"] == ecfg["gate"]["factors"]
    assert js["control_cls"] == 0 and js["K_h"] == 2 and js["exclude_flagged"] is True
    assert js["axes"]["names"] == names
    import hashlib
    assert js["eval_sim_npz"]["sha256"] == hashlib.sha256(open(ch["sim"], "rb").read()).hexdigest()
    assert [t["group"] for t in js["terms"]] == list(range(ch["n_groups"]))
    for t in js["terms"]:
        assert t["npz_sha256"] == hashlib.sha256(open(t["npz"], "rb").read()).hexdigest()
    # strict JSON: no NaN token
    assert "NaN" not in open(os.path.join(hd, "hier.json")).read()


def test_hh4_reference_every_node_on_real_terms():
    """HH4 on the real L4 output: (H1)-(H4), (H6), (H7) and amendment 1's
    window rows, node by node, against the loop rewrite."""
    ch = base_chain()
    look, win, js0, terms, gate, names, bounds, ref = _inputs(ch)
    _check_nodes(ch, ref, names)
    # some node has no set and some has a set: the fixture exercises both
    assert any(not d["has_set"] for d in ref["nodes"]) and any(d["has_set"] for d in ref["nodes"])


def test_windows_csv_gate_and_medians():
    """hier_windows.csv: (C1) flags by ev_gate on L1's z; m_i the
    inverted_cdf median of L1's draws; used = not contaminated and not
    flagged (e true)."""
    ch = base_chain()
    look, win, js0, terms, (gT, gp, flag), names, bounds, ref = _inputs(ch)
    hw, rw = H.read_csv(os.path.join(ch["out_root"], "hier", "hier_windows.csv"))
    col = dict((c, i) for i, c in enumerate(hw))
    assert [int(r[col["row"]]) for r in rw] == win["rows"].tolist()   # bank order
    for i, r in enumerate(rw):
        for k in ("cls", "well", "subregion", "rep_group", "window_idx"):
            assert int(r[col[k]]) == int(win[k][i])
        assert _b(r[col["contaminated"]]) == bool(win["contaminated"][i])
        # gate_T, gate_p from the same ev_gate call: exact
        assert float(r[col["gate_T"]]) == gT[i] and float(r[col["gate_p"]]) == gp[i]
        assert _b(r[col["flag"]]) == bool(flag[i])
        assert _b(r[col["used"]]) == ref["windows"][i]["used"]
        for k, nm in enumerate(names):
            assert float(r[col["m_" + nm]]) == ref["windows"][i]["m"][k]
    assert 0 < int(np.sum(flag)) < len(flag), "the fixture gate flags some but not all windows"


def test_hh3_additivity_through_the_loss_column():
    """(H5) seen through the CSV: J_c(u_P) = joint_c - loss_c n_used_c, so
    for a parent P whose children all have a set, sum over children of
    (joint_c - loss_c n_used_c) = J_P(u_P) = joint_P."""
    ch = base_chain()
    look, win, js0, terms, gate, names, bounds, ref = _inputs(ch)
    hn, rn = H.read_csv(os.path.join(ch["out_root"], "hier", "hier_nodes.csv"))
    col = dict((c, i) for i, c in enumerate(hn))
    by = {}
    for r in rn:
        by.setdefault((r[col["level"]], r[col["parent"]]), []).append(r)
    levels = ["window"] + [lv["name"] for lv in look["hier"]["levels"]]
    checked = 0
    for a, b in zip(levels[1:-1], levels[2:]):
        for P in [r for r in rn if r[col["level"]] == b and _b(r[col["has_set"]])]:
            kids = by.get((a, P[col["node"]]), [])
            used_kids = [k for k in kids if int(k[col["n_used"]]) > 0]
            if not used_kids or not all(_b(k[col["has_set"]]) for k in used_kids):
                continue
            s = sum(float(k[col["joint"]]) - float(k[col["loss_under_parent"]])
                    * int(k[col["n_used"]]) for k in used_kids)
            # 1e-6 nats: sums of ~ 10 float32 terms re-added in float64 from
            # repr'd per-window losses (division by n_used then product)
            assert abs(s - float(P[col["joint"]])) <= 1e-6, (b, P[col["node"]], s,
                                                              P[col["joint"]])
            checked += 1
    assert checked >= 5, checked


def test_hh8_sets_csv_vectors_by_hand_and_against_l2_columns():
    """HH8 / (H9): the set rows' vector columns equal (E5)-(E7) computed by
    hand from the campaign; the vector column names are L2's (the header of
    ann_parameter_sets.csv written by the real look_vectors.py on the same
    shards and campaign)."""
    ch = base_chain()
    look, win, js0, terms, gate, names, bounds, ref = _inputs(ch)
    hs, rs = H.read_csv(os.path.join(ch["out_root"], "hier", "hier_parameter_sets.csv"))
    col = dict((c, i) for i, c in enumerate(hs))
    n_dims = ch["ann"]["n_dims"]
    vec_cols = (["u_" + n for n in names] + ["%s_%s" % (n, R.unit_tag(n, ch["ann"])) for n in names]
                + ["theta37_%d" % k for k in range(n_dims)]
                + ["params37_%d" % k for k in range(n_dims)])
    assert hs == SET_COLUMNS + vec_cols, hs
    assert len(rs) == len(ref["sets"])
    for r, d in zip(rs, ref["sets"]):
        assert r[col["set_id"]] == d["set_id"] and r[col["level"]] == d["level"]
        assert int(r[col["n_seeds"]]) == 2 and int(r[col["n_used"]]) == d["n_used"]
        assert d["level"] in ("region", "well", "group")        # replay_levels, not donor
        for k, nm in enumerate(names):
            assert float(r[col["u_" + nm]]) == d["u"][k]
            assert_allclose(float(r[col["%s_%s" % (nm, R.unit_tag(nm, ch["ann"]))]]), d["v"][k],
                            rtol=1e-12)                         # exp of one float64
        assert_allclose([float(r[col["theta37_%d" % k]]) for k in range(n_dims)], d["theta37"],
                        rtol=1e-12, atol=0)
        assert_allclose([float(r[col["params37_%d" % k]]) for k in range(n_dims)], d["params37"],
                        rtol=1e-12, atol=0)
    # L2 on the same shards and campaign (its real CLI): the vector columns' names
    rc, out = H.run_cli(H.L2_CLI, "--look-config", ch["look"], "--control-cls", 0)
    assert rc == 0, out
    l2h, _l2r = H.read_csv(os.path.join(ch["out_root"], "ann", "ann_parameter_sets.csv"))
    i0 = l2h.index("u_" + names[0])
    assert l2h[i0:] == vec_cols, (l2h[i0:], vec_cols)


def test_hh6_h8_well_level_equals_l1_and_l2_with_kh_eq_k():
    """(H8): K_h = K, e false: C_n = C_w, J_n = J_w, u_n = u_J(w) of (E3) --
    against L1's cand_joint (argmax by numpy, ties to the lower candidate
    index) and against L2's J rows byte for byte (vector cells)."""
    ch = H.chain("l5h8", hier={"candidates_per_window": H.K, "exclude_flagged": False,
                               "replay_levels": ["well"]})
    assert ch["l5"][0] == 0, ch["l5"][1]
    win, js0 = H.load_shards(os.path.join(ch["out_root"], "samples"))
    hn, rn = H.read_csv(os.path.join(ch["out_root"], "hier", "hier_nodes.csv"))
    col = dict((c, i) for i, c in enumerate(hn))
    wells = dict((r[col["node"]], r) for r in rn if r[col["level"]] == "well")
    n_checked = 0
    for part in win["parts"]:
        for w in np.unique(part["cand_well"]):
            sel = np.flatnonzero(part["cand_well"] == w)
            cj = part["cand_joint"][sel]
            j = sel[int(np.argmax(cj))]                       # first max = lowest index
            r = wells["well=%d" % int(w)]
            assert _b(r[col["has_set"]])
            assert int(r[col["cand_row"]]) == int(part["rows"][part["cand_win"][j]])
            assert int(r[col["cand_draw"]]) == int(part["cand_draw"][j])
            assert int(r[col["cand_rank"]]) == int(part["cand_rank"][j])
            # 1e-4 nats per window: float32 networks, two code paths (R3's tolerance)
            assert abs(float(r[col["joint"]]) - float(cj.max())) <= 1e-4 * int(r[col["n_used"]])
            n_checked += 1
    assert n_checked == 12
    rc, out = H.run_cli(H.L2_CLI, "--look-config", ch["look"], "--control-cls", 0)
    assert rc == 0, out
    l2h, l2r = H.read_csv(os.path.join(ch["out_root"], "ann", "ann_parameter_sets.csv"))
    hs, rs = H.read_csv(os.path.join(ch["out_root"], "hier", "hier_parameter_sets.csv"))
    i2 = l2h.index("u_" + js0["axes"]["names"][0])
    i5 = hs.index("u_" + js0["axes"]["names"][0])
    l2J = dict((r[l2h.index("well")], r) for r in l2r if r[l2h.index("kind")] == "J")
    assert len(rs) == 12
    for r in rs:
        w = r[hs.index("node")].split("=")[1]
        assert r[i5:] == l2J[w][i2:], "well %s: the vector cells differ from L2's J row" % w


def test_hh5_flags_kept_equals_no_flag_and_excluded_drops():
    """HH5: e false gives every non-contaminated window used, the result
    equal to the reference with no flag at all; with e true the flagged
    windows give no candidate and no term (checked node by node above)."""
    ch = H.chain("l5keep", hier={"exclude_flagged": False})
    assert ch["l5"][0] == 0, ch["l5"][1]
    assert "flagged (kept)" in ch["l5"][1]
    look, win, js0, terms, (gT, gp, flag), names, bounds, ref = _inputs(ch)
    noflag = R.reference(win, terms, np.zeros_like(flag), look["hier"]["levels"], False, 0,
                         names, bounds, ch["ann"], look["hier"]["replay_levels"], 2)
    # the window rows report the flag whatever e is; the other columns equal no-flag's
    for dn, dr in zip(noflag["nodes"], ref["nodes"]):
        assert (dn["level"], dn["node"]) == (dr["level"], dr["node"])
        dn["n_flagged"] = dr["n_flagged"]
    _check_nodes(ch, noflag, names)
    hw, rw = H.read_csv(os.path.join(ch["out_root"], "hier", "hier_windows.csv"))
    assert all(_b(r[hw.index("used")]) for r in rw)
    # e true (base chain): a flagged window: used False, n_used drops; a node all flagged: no set, no replay row
    base = base_chain()
    hb, rb = H.read_csv(os.path.join(base["out_root"], "hier", "hier_nodes.csv"))
    hs, rs = H.read_csv(os.path.join(base["out_root"], "hier", "hier_parameter_sets.csv"))
    allflag = [r for r in rb if r[hb.index("level")] == "well"
               and int(r[hb.index("n_flagged")]) == int(r[hb.index("n_windows")])]
    assert allflag, "the base chain has a well with every window flagged"
    for r in allflag:
        assert not _b(r[hb.index("has_set")]) and int(r[hb.index("n_used")]) == 0
        assert ("well:" + r[hb.index("node")]) not in [x[0] for x in rs]


def test_hh7_nonfinite_terms():
    """HH7 on a copy of the real terms: one candidate's terms set to -inf
    and NaN in one window each, and one well whose every candidate is
    non-finite: left out of (H3); no set; the count in the json."""
    ch = base_chain()
    d = H.tmpdir("l5nf")
    out_root = os.path.join(d, "out")
    shutil.copytree(ch["out_root"], out_root)
    for f in ("hier_nodes.csv", "hier_windows.csv", "hier_parameter_sets.csv", "hier.json"):
        os.remove(os.path.join(out_root, "hier", f))
    look = json.load(open(ch["look"]))
    look["out_root"] = out_root
    lp = os.path.join(d, "look.json")
    json.dump(look, open(lp, "w"))
    npz = os.path.join(out_root, "hier", "terms_g0001.npz")
    with np.load(npz) as z:
        arr = dict((k, z[k]) for k in z.files)
    T = arr["terms"].copy()
    T[0, 1] = -np.inf          # candidate 0 under window 1
    T[3, 0] = np.nan           # candidate 3 under window 0
    # every candidate of the well of window 4 non-finite under window 4
    T[:, 4] = np.nan
    arr["terms"] = T
    np.savez(npz, **arr)
    rc, out = H.run_cli(H.L5_CLI, "--look-config", lp, "--eval-config", ch["ecfg"],
                        "--control-cls", 0)
    assert rc == 0, out
    ch2 = dict(ch, out_root=out_root, look=lp)
    look, win, js0, terms, gate, names, bounds, ref = _inputs(ch2)
    assert ref["counts"]["nonfinite_joint"] > 0
    _check_nodes(ch2, ref, names)
    js = json.load(open(os.path.join(out_root, "hier", "hier.json")))
    assert js["nonfinite_joint"] == ref["counts"]["nonfinite_joint"]
    assert js["nodes_without_set"] == ref["counts"]["nodes_without_set"]


def test_hh9_determinism_and_reading_order(monkeypatch):
    """HH9: L5 twice gives identical CSVs; with the terms files read in
    reverse order (look_hier._terms_order, its documented hook) too."""
    ch = base_chain()
    hd = os.path.join(ch["out_root"], "hier")
    files = ("hier_nodes.csv", "hier_windows.csv", "hier_parameter_sets.csv")
    first = dict((f, open(os.path.join(hd, f), "rb").read()) for f in files)
    rc, out = H.run_cli(H.L5_CLI, "--look-config", ch["look"], "--eval-config", ch["ecfg"],
                        "--control-cls", 0)
    assert rc == 0, out
    for f in files:
        assert open(os.path.join(hd, f), "rb").read() == first[f], f
    import look_hier
    monkeypatch.setattr(look_hier, "_terms_order", lambda n: list(range(n))[::-1])
    look_hier.run(ch["look"], ch["ecfg"], 0, log=lambda s: None)
    for f in files:
        assert open(os.path.join(hd, f), "rb").read() == first[f], f


def _copy_out(ch, tag):
    d = H.tmpdir(tag)
    out_root = os.path.join(d, "out")
    shutil.copytree(ch["out_root"], out_root)
    for f in ("hier_nodes.csv", "hier_windows.csv", "hier_parameter_sets.csv", "hier.json"):
        p = os.path.join(out_root, "hier", f)
        if os.path.exists(p):
            os.remove(p)
    look = json.load(open(ch["look"]))
    look["out_root"] = out_root
    lp = os.path.join(d, "look.json")
    json.dump(look, open(lp, "w"))
    return d, out_root, lp, look


def _refuses(lp, ecfg, out_root, control=0, word=None):
    rc, out = H.run_cli(H.L5_CLI, "--look-config", lp, "--eval-config", ecfg,
                        "--control-cls", control)
    assert rc == 3 and "REFUSE" in out, out
    if word:
        assert word in out, out
    for f in ("hier_nodes.csv", "hier_windows.csv", "hier_parameter_sets.csv", "hier.json"):
        assert not os.path.exists(os.path.join(out_root, "hier", f)), f
    return out


def test_hh10_refusals():
    ch = base_chain()
    ecfg = ch["ecfg"]
    # a missing terms file
    d, o, lp, look = _copy_out(ch, "r1")
    os.remove(os.path.join(o, "hier", "terms_g0002.npz"))
    _refuses(lp, ecfg, o, word="missing")
    # a terms file of another K_h (the configuration now says 3)
    d, o, lp, look = _copy_out(ch, "r2")
    look["hier"]["candidates_per_window"] = 3
    json.dump(look, open(lp, "w"))
    _refuses(lp, ecfg, o, word="K_h")
    # hier absent
    d, o, lp, look = _copy_out(ch, "r3")
    look.pop("hier")
    json.dump(look, open(lp, "w"))
    _refuses(lp, ecfg, o, word="hier")
    # an unreadable eval_sim_npz
    d, o, lp, look = _copy_out(ch, "r4")
    bad = os.path.join(d, "garbage.npz")
    open(bad, "w").write("not a zip")
    look["hier"]["eval_sim_npz"] = bad
    json.dump(look, open(lp, "w"))
    _refuses(lp, ecfg, o, word="eval_sim_npz")
    # amendment 1: an unknown control class
    d, o, lp, look = _copy_out(ch, "r5")
    _refuses(lp, ecfg, o, control=7)
    # amendment 1: rows not A_G; cand_u not L1's draw; a bank column differs
    for tag, edit in (("rows", lambda a: a.__setitem__("rows", a["rows"][::-1].copy())),
                      ("cand_u", lambda a: a.__setitem__("cand_u", a["cand_u"] * np.float32(0.5))),
                      ("well", lambda a: a.__setitem__("well", a["well"] + 100))):
        d, o, lp, look = _copy_out(ch, "r_" + tag)
        npz = os.path.join(o, "hier", "terms_g0000.npz")
        with np.load(npz) as z:
            arr = dict((k, z[k]) for k in z.files)
        edit(arr)
        np.savez(npz, **arr)
        _refuses(lp, ecfg, o)
    # n_c not n_w K_h: drop the last candidate
    d, o, lp, look = _copy_out(ch, "r_nc")
    npz = os.path.join(o, "hier", "terms_g0000.npz")
    with np.load(npz) as z:
        arr = dict((k, z[k]) for k in z.files)
    for k in ("cand_win", "cand_draw", "cand_rank", "cand_u", "terms"):
        arr[k] = arr[k][:-1]
    np.savez(npz, **arr)
    _refuses(lp, ecfg, o)


def test_h3_ties_lower_bank_row_then_lower_rank():
    """(H3)'s tie rule on a copy of real terms where every candidate of
    group 0 has the same terms (row 0's): at every node of group 0 with a
    set, u_n is the rank-0 candidate of the node's lowest used bank row."""
    ch = base_chain()
    d, o, lp, look = _copy_out(ch, "ties")
    npz = os.path.join(o, "hier", "terms_g0000.npz")
    with np.load(npz) as z:
        arr = dict((k, z[k]) for k in z.files)
    arr["terms"] = np.repeat(arr["terms"][:1], arr["terms"].shape[0], axis=0)
    np.savez(npz, **arr)
    rc, out = H.run_cli(H.L5_CLI, "--look-config", lp, "--eval-config", ch["ecfg"],
                        "--control-cls", 0)
    assert rc == 0, out
    hw, rw = H.read_csv(os.path.join(o, "hier", "hier_windows.csv"))
    used_rows = set(int(r[0]) for r in rw if _b(r[hw.index("used")]))
    hn, rn = H.read_csv(os.path.join(o, "hier", "hier_nodes.csv"))
    win, js0 = H.load_shards(os.path.join(o, "samples"))
    look_d = json.load(open(lp))
    lv = R.enumerate_levels(win, look_d["hier"]["levels"])
    col = dict((c, i) for i, c in enumerate(hn))
    n_checked = 0
    for l, level in enumerate(lv):
        for j, lab in enumerate(level["labels"]):
            wins = [int(win["rows"][i]) for i in range(len(win["rows"]))
                    if level["node_of"][i] == j]
            r = [x for x in rn if x[col["level"]] == level["name"] and x[col["node"]] == lab][0]
            if int(r[col["group"]]) != 0 or not _b(r[col["has_set"]]):
                continue
            want = min(w for w in wins if w in used_rows)
            assert (int(r[col["cand_row"]]), int(r[col["cand_rank"]])) == (want, 0), (lab, r[:16])
            n_checked += 1
    assert n_checked >= 4


def test_swap_levels_single_level_l_eq_1():
    """Swappability through the configuration: one level (well by [well]),
    so every well is a top-level node (12 L4 jobs); L5 equals the
    reference ((H6) undefined everywhere, d NaN)."""
    ch = H.chain("l5one", levels=[{"name": "well", "by": ["well"]}],
                 hier={"replay_levels": ["well"], "replay_seeds": 1})
    assert ch["n_groups"] == 12
    assert ch["l5"][0] == 0, ch["l5"][1]
    look, win, js0, terms, gate, names, bounds, ref = _inputs(ch)
    _check_nodes(ch, ref, names)
    hn, rn = H.read_csv(os.path.join(ch["out_root"], "hier", "hier_nodes.csv"))
    lvl = [r for r in rn if r[0] == "well"]
    assert all(r[hn.index("loss_under_parent")] == "nan" for r in lvl)


def test_shipped_levels_on_a_bank_with_regions_and_rep_groups():
    """The shipped levels (region by [well, subregion], well, group by
    [rep_group]) on a copy of the fixture's bank where each well has two
    regions (subregion = window_idx) and rep_group = 10 cls + 3 (a
    condition x batch code, nested in cls). The whole chain through the
    real entry points; L5 equals the reference."""
    import rec_fixture
    from pathlib import Path
    d = H.tmpdir("regions")
    cfg = rec_fixture.boundary_copy(d, [])
    banks = json.load(open(cfg))["paths"]["banks_root"]
    shard = sorted(Path(banks, "synth_real").glob("shard_*.npz"))[0]
    with np.load(shard) as zz:
        arrays = dict((k, zz[k]) for k in zz.files)
    arrays["subregion"] = arrays["window_idx"].copy()
    arrays["rep_group"] = arrays["cls"] * 10 + 3
    np.savez(str(shard), **arrays)
    levels = [{"name": "region", "by": ["well", "subregion"]}, {"name": "well", "by": ["well"]},
              {"name": "group", "by": ["rep_group"]}]
    ch = H.chain("regions_c", cfg_path=cfg, levels=levels,
                 hier={"replay_levels": ["region", "well", "group"]})
    assert ch["l5"][0] == 0, ch["l5"][1]
    assert "region (24)" not in ch["l5"][1]
    look, win, js0, terms, gate, names, bounds, ref = _inputs(ch)
    assert ref["counts"]["nodes_per_level"] == {"window": 24, "region": 24, "well": 12, "group": 3}
    _check_nodes(ch, ref, names)
    hs, rs = H.read_csv(os.path.join(ch["out_root"], "hier", "hier_parameter_sets.csv"))
    assert [r[0] for r in rs] == [s["set_id"] for s in ref["sets"]]
    assert any(r[0] == "group:rep_group=3" for r in rs)
