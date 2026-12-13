"""Tester's spec tests for Block L4 (`look_hier_terms.py`) of
specs/LINDDUP_FIRST_LOOK.md sec. 7, through its real entry point on
rec_fixture, after L1's real entry point (the boundary L1 -> L4), with 4
levels (region, well, donor, group by cls). Expected values from the spec,
from sbi's estimator.log_prob, from numpy, or from L1's files; none from
look_hier_terms. Also the L4 -> L5 boundary on a contaminated bank and on an
empty group.

Run: REC_FIXTURE=<dir> python3 -m pytest -q hpc/pipeline/tests/spec/test_spec_blockL4_hier_terms.py

Pure ASCII, LF only.
"""

import json
import math
import os
import re
import shutil
import sys
from pathlib import Path

import numpy as np
import pytest
from numpy.testing import assert_allclose, assert_array_equal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _hier_chain as H  # noqa: E402
import _hier_reference as R  # noqa: E402

TABLE = {"rows": (1, np.int64), "cls": (1, np.int64), "donor": (1, np.int64),
         "well": (1, np.int64), "batch": (1, np.int64), "subregion": (1, np.int64),
         "window_idx": (1, np.int64), "rep_group": (1, np.int64), "cand_win": (1, np.int64),
         "cand_draw": (1, np.int64), "cand_rank": (1, np.int64), "cand_u": (2, np.float32),
         "terms": (2, np.float32)}
JSON_KEYS = ("schema", "ensemble", "bank", "group", "n_groups", "label", "level", "cls", "K_h",
             "M", "n_post", "p", "n_w", "n_c", "n_contaminated", "own_max_abs_nats",
             "nonfinite_terms", "axes", "shards", "config", "eval_config", "look_config",
             "seconds", "ncpus")
PASS_RE = re.compile(r"^LOOK HIER TERMS OK: group (\d+)/(\d+) (\S+): (\d+) window\(s\), "
                     r"(\d+) candidate\(s\), own-term max (\S+) nats, (\S+) s$")
K_H = 2


@pytest.fixture(scope="module", autouse=True)
def _clean():
    yield
    H.cleanup()


_CH = {}


def base():
    if "b" not in _CH:
        _CH["b"] = H.chain("l4base", run_l5=False)
    return _CH["b"]


def _bank_ids():
    import ev_rec_config
    import ev_rec_data
    import ev_rec_plan
    F = H.fixture()
    view = ev_rec_plan.load_view(F["cfg_rec"], ev_rec_config.load(F["ecfg_rec"]))
    rec = ev_rec_data.recording(view, "real")
    return view, rec


def _rank(lq, k):
    """L1's order by a plain rule: finite values decreasing (ties to the
    lower index), then the non-finite ones by index; first k."""
    fin = [j for j, v in enumerate(lq) if math.isfinite(v)]
    non = [j for j, v in enumerate(lq) if not math.isfinite(v)]
    return (sorted(fin, key=lambda j: (-lq[j], j)) + non)[:k]


def test_ht1_contract_list_and_enumeration():
    ch = base()
    view, rec = _bank_ids()
    n = rec["x"].shape[0]
    # the enumeration by hand (all windows, contaminated included)
    win = dict((k, np.asarray(rec[k])) for k in H.BANK_COLS)
    win["rows"] = np.arange(n)
    lv = R.enumerate_levels(win, H.LEVELS4)
    top = lv[-1]
    con = np.asarray(rec["contaminated"], dtype=bool)
    lines = ch["list"].strip().splitlines()
    assert lines[-1] == "LOOK HIER LIST OK: %d group(s)" % len(top["keys"])
    for g, line in enumerate(lines[:-1]):
        sel = [i for i in range(n) if top["node_of"][i] == g]
        want = "%d\t%s\t%d\t%d\t%d" % (g, top["labels"][g], top["cls"][g], len(sel),
                                       sum(1 for i in sel if not con[i]))
        assert line == want, (line, want)
    for g in range(ch["n_groups"]):
        rc, out = ch["l4"][g]
        m = PASS_RE.match(out.strip().splitlines()[-1])
        assert m, out
        arr, js = H.load_terms(ch["out_root"], g)
        assert set(arr) == set(TABLE), sorted(arr)
        n_w = len([i for i in range(n) if top["node_of"][i] == g and not con[i]])
        n_c = n_w * K_H
        for k, (nd, dt) in TABLE.items():
            assert arr[k].dtype == dt and arr[k].ndim == nd, (k, arr[k].dtype, arr[k].shape)
        assert arr["rows"].shape == (n_w,) and arr["cand_win"].shape == (n_c,)
        assert arr["cand_u"].shape == (n_c, 10) and arr["terms"].shape == (n_c, n_w)
        assert all(k in js for k in JSON_KEYS), [k for k in JSON_KEYS if k not in js]
        assert js["schema"] == "linddup_look_hier_terms/1"
        assert (js["group"], js["n_groups"], js["label"], js["level"], js["cls"]) == \
            (g, len(top["keys"]), top["labels"][g], "group", top["cls"][g])
        assert (js["K_h"], js["M"], js["n_post"], js["p"], js["n_w"], js["n_c"]) == \
            (K_H, 2, H.N_POST, 10, n_w, n_c)
        assert m.group(3) == top["labels"][g] and int(m.group(4)) == n_w and int(m.group(5)) == n_c
        # A_G: the group's non-contaminated bank rows, ascending; bank columns as the bank
        rows = [i for i in range(n) if top["node_of"][i] == g and not con[i]]
        assert arr["rows"].tolist() == rows
        for k in H.BANK_COLS:
            assert_array_equal(arr[k], np.asarray(rec[k], dtype=np.int64)[rows])
        # the json names every L1 shard read, with its sha256
        import hashlib
        for s in js["shards"]:
            assert s["npz_sha256"] == hashlib.sha256(open(s["npz"], "rb").read()).hexdigest()


def test_ht3_candidates_against_l1_draws():
    ch = base()
    win, js0 = H.load_shards(os.path.join(ch["out_root"], "samples"))
    pos = dict((int(r), i) for i, r in enumerate(win["rows"]))
    for g in range(ch["n_groups"]):
        arr, js = H.load_terms(ch["out_root"], g)
        k = 0
        for wi, r in enumerate(arr["rows"]):
            lq = [float(v) for v in win["logq_draws"][pos[int(r)]]]
            for rank, j in enumerate(_rank(lq, K_H)):
                # order: window (bank row), then rank
                assert (arr["cand_win"][k], arr["cand_draw"][k], arr["cand_rank"][k]) == (wi, j, rank)
                assert_array_equal(arr["cand_u"][k], win["draws"][pos[int(r)], j])
                k += 1
        assert k == arr["cand_win"].shape[0]


def test_ht2_brute_force_log_prob():
    """HT2: T[c, i] recomputed pair by pair with each member's
    estimator.log_prob, then logsumexp - log M (scipy), within 1e-4 nats
    (float32 networks; the spec's tolerance)."""
    import torch
    import ev_models
    import ev_rec_data
    import ev_rec_plan
    from scipy.special import logsumexp
    ch = base()
    view, rec = _bank_ids()
    e = ev_rec_plan.find(view, H.ENSEMBLE)
    index, _ = ev_rec_data.sim_index(view)
    models = [ev_models.rebuild(r, index)[0] for r in e.records]
    x = np.asarray(rec["x"])
    g = 1
    arr, js = H.load_terms(ch["out_root"], g)
    worst = 0.0
    for c in range(arr["cand_u"].shape[0]):
        th = torch.as_tensor(arr["cand_u"][c].reshape(1, 1, -1))
        for i, r in enumerate(arr["rows"]):
            cnd = torch.as_tensor(x[int(r)].astype(np.float32).reshape(1, -1))
            with torch.no_grad():
                lq = [float(m.estimator.log_prob(th, condition=cnd).reshape(-1)[0]) for m in models]
            want = logsumexp(np.asarray(lq, dtype=np.float64)) - math.log(len(models))
            worst = max(worst, abs(float(arr["terms"][c, i]) - want))
    assert worst <= 1e-4, worst


def test_ht4_kh_eq_k_sums_equal_l1_cand_joint_and_own_term():
    """HT4: with K_h = K, the sum of terms over a well's windows equals L1's
    cand_joint for the same (window, draw), within 1e-4 nats per window;
    own-term: T[c, own window] against L1's logq_draws gives the json's
    own_max_abs_nats (exactly the max |difference|)."""
    ch = H.chain("l4k3", hier={"candidates_per_window": H.K}, run_l5=False)
    win, js0 = H.load_shards(os.path.join(ch["out_root"], "samples"))
    pos = dict((int(r), i) for i, r in enumerate(win["rows"]))
    l1 = {}
    for part in win["parts"]:
        for c in range(part["cand_well"].shape[0]):
            r = int(part["rows"][part["cand_win"][c]])
            l1[(r, int(part["cand_draw"][c]))] = (float(part["cand_joint"][c]),
                                                 int(part["cand_nwin"][c]))
    n = 0
    for g in range(ch["n_groups"]):
        arr, js = H.load_terms(ch["out_root"], g)
        own = []
        for c in range(arr["cand_win"].shape[0]):
            wi = int(arr["cand_win"][c])
            r = int(arr["rows"][wi])
            w = int(arr["well"][wi])
            cols = [i for i in range(arr["rows"].shape[0]) if int(arr["well"][i]) == w]
            s = sum(float(arr["terms"][c, i]) for i in cols)
            cj, nw = l1[(r, int(arr["cand_draw"][c]))]
            assert nw == len(cols)
            assert abs(s - cj) <= 1e-4 * nw, (g, c, s, cj)
            own.append(abs(float(arr["terms"][c, wi]) - float(win["logq_draws"][pos[r],
                                                                     int(arr["cand_draw"][c])])))
            n += 1
        assert js["own_max_abs_nats"] == max(own)
        assert js["own_max_abs_nats"] <= 2e-3
    assert n == 24 * H.K


def test_ht6_determinism():
    ch = base()
    F = H.fixture()
    before = dict((k, v.copy()) for k, v in H.load_terms(ch["out_root"], 2)[0].items())
    rc, out = H.run_cli(H.L4_CLI, "--config", F["cfg_rec"], "--eval-config", F["ecfg_rec"],
                        "--look-config", ch["look"], "--group", 2, "--ncpus", 1)
    assert rc == 0, out
    after = H.load_terms(ch["out_root"], 2)[0]
    for k in before:
        assert before[k].tobytes() == after[k].tobytes(), k


def _fresh(tag, **kw):
    """Copy of the base chain's out_root without the hier folder; returns
    (look path, out_root, look dict)."""
    ch = base()
    d = H.tmpdir(tag)
    out_root = os.path.join(d, "out")
    shutil.copytree(os.path.join(ch["out_root"], "samples"), os.path.join(out_root, "samples"))
    look = json.load(open(ch["look"]))
    look["out_root"] = out_root
    look.update(kw)
    lp = os.path.join(d, "look.json")
    json.dump(look, open(lp, "w"))
    return lp, out_root, look


def _l4_refuses(lp, out_root, g, word=None, cfg=None):
    F = H.fixture()
    rc, out = H.run_cli(H.L4_CLI, "--config", cfg or F["cfg_rec"], "--eval-config", F["ecfg_rec"],
                        "--look-config", lp, "--group", g)
    assert rc == 3 and "REFUSE" in out, out
    if word:
        assert word in out, out
    assert not os.path.exists(os.path.join(out_root, "hier")) or \
        not os.listdir(os.path.join(out_root, "hier")), "a refusal wrote"
    return out


def test_ht7_refusals():
    # a missing shard
    lp, o, look = _fresh("m")
    os.remove(os.path.join(o, "samples", "look_sample_s1.npz"))
    _l4_refuses(lp, o, 0, "missing")
    # a shard of another n_post
    lp, o, look = _fresh("np")
    p = os.path.join(o, "samples", "look_sample_s0.json")
    js = json.load(open(p))
    js["n_post"] = 40
    json.dump(js, open(p, "w"))
    _l4_refuses(lp, o, 0, "n_post")
    # g out of range
    lp, o, look = _fresh("g")
    _l4_refuses(lp, o, 3, "outside")
    _l4_refuses(lp, o, -1, "outside")
    # non-nested levels
    lp, o, look = _fresh("nest")
    look["hier"]["levels"] = [H.LEVELS4[3], H.LEVELS4[1]]
    look["hier"]["replay_levels"] = ["well"]
    json.dump(look, open(lp, "w"))
    _l4_refuses(lp, o, 0, "nested")
    # amendment 1: K_h > n_post
    lp, o, look = _fresh("kh")
    look["hier"]["candidates_per_window"] = H.N_POST + 1
    json.dump(look, open(lp, "w"))
    _l4_refuses(lp, o, 0)
    # no hier block
    lp, o, look = _fresh("nohier")
    look.pop("hier")
    json.dump(look, open(lp, "w"))
    _l4_refuses(lp, o, 0, "hier")
    # HT7's own-term trigger (amendment 1): the first candidate's logq_draws
    # moved by 0.01 nats in a copy of an L1 shard, default tolerance
    lp, o, look = _fresh("own")
    p = os.path.join(o, "samples", "look_sample_s0.npz")
    with np.load(p) as z:
        arr = dict((k, z[k]) for k in z.files)
    lq = arr["logq_draws"].copy()
    j = _rank([float(v) for v in lq[0]], 1)[0]     # window row 0 (well 0, cls 2 -> group 2)
    lq[0, j] += np.float32(0.01)
    arr["logq_draws"] = lq
    np.savez(p, **arr)
    _l4_refuses(lp, o, 2, "own-term")


def _contam_chain(tag, bad_rows, run_l5=True):
    """A copy of the fixture's banks with `bad_rows` contaminated, L1 run on
    it (real entry point), then the chain."""
    import rec_fixture
    d = H.tmpdir(tag)
    cfg = rec_fixture.boundary_copy(d, [])
    banks = json.load(open(cfg))["paths"]["banks_root"]
    shards = sorted(Path(banks, "synth_real").glob("shard_*.npz"))
    assert len(shards) == 1
    with np.load(shards[0]) as zz:
        arrays = dict((k, zz[k]) for k in zz.files)
    con = arrays["contaminated"].copy()
    con[bad_rows] = True
    arrays["contaminated"] = con
    np.savez(str(shards[0]), **arrays)
    return H.chain(tag + "_c", cfg_path=cfg, run_l5=run_l5)


def test_ht5_contaminated_window_and_empty_group_through_l5():
    """HT5 and the empty group: one window contaminated (row 4, group 0) and
    a whole group (cls 1: rows 16-19, 22-23... every window of cls 1)
    contaminated. L4: the row is not in `rows`, gives no candidate, g and
    the labels unchanged; the empty group writes zero-row files, the pass
    line with nan, own_max_abs_nats null. L5 on these real files equals the
    reference, and lists the empty group's nodes as without a set."""
    view, rec = _bank_ids()
    cls = np.asarray(rec["cls"])
    bad = [4] + np.flatnonzero(cls == 1).tolist()
    ch = _contam_chain("contam", bad)
    b = base()
    assert ch["list"].splitlines()[:-1] != b["list"].splitlines()[:-1]  # counts differ
    for l0, l1 in zip(ch["list"].splitlines()[:-1], b["list"].splitlines()[:-1]):
        assert l0.split("\t")[:3] == l1.split("\t")[:3]                  # same g, label, cls
    arr0, js0 = H.load_terms(ch["out_root"], 0)
    assert 4 not in arr0["rows"].tolist() and js0["n_contaminated"] == 1
    assert js0["n_c"] == js0["n_w"] * K_H
    arr1, js1 = H.load_terms(ch["out_root"], 1)
    assert js1["n_w"] == 0 and js1["n_c"] == 0 and js1["own_max_abs_nats"] is None
    assert arr1["terms"].shape == (0, 0) and arr1["cand_u"].shape == (0, 10)
    assert "own-term max nan nats" in ch["l4"][1][1], ch["l4"][1][1]
    rc, out = ch["l5"]
    assert rc == 0, out
    look = json.load(open(ch["look"]))
    win, js = H.load_shards(os.path.join(ch["out_root"], "samples"))
    terms = dict((g, H.load_terms(ch["out_root"], g)) for g in range(ch["n_groups"]))
    gT, gp, flag = H.gate_flags(ch["sim"], win["z"], ch["ecfg"])
    ref = R.reference(win, terms, flag, look["hier"]["levels"], True, 0, js["axes"]["names"],
                      js["axes"]["bounds"], ch["ann"], look["hier"]["replay_levels"], 2)
    import test_spec_blockL5_hier as T5
    T5._check_nodes(ch, ref, js["axes"]["names"])
    hj = json.load(open(os.path.join(ch["out_root"], "hier", "hier.json")))
    assert "cls=1" in hj["nodes_without_set"]["group"]
    assert hj["n_contaminated"] == len(bad)
    assert hj["nodes_without_set"] == ref["counts"]["nodes_without_set"]
