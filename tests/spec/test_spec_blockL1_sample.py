"""Spec-derived tests of block L1 (look_sample.py) of
specs/LINDDUP_FIRST_LOOK.md on the recorded fixture (rec_fixture's cfg_rec /
ecfg_rec, ensemble S-A1:A1, M = 2, its bank `real`: 24 windows, 12 wells,
p = 10, W = 128): the output table, R1-R7, (E1)-(E2) against sbi's
estimator.log_prob one pair at a time, the oracle's rows and values, the
reference rows, the contaminated windows. Written by the independent
integration tester from the spec. The fixture tree is read only.

    REC_FIXTURE=<dir> python3 -m pytest tests/spec/test_spec_blockL1_sample.py -q

Pure ASCII, LF only.
"""

import json
import math
import os
import re

import numpy as np
import numpy.testing as npt
import pytest

import _look_spec_helpers as H

FIX = os.environ.get("REC_FIXTURE", "").strip()
pytestmark = pytest.mark.skipif(not (FIX and os.path.isfile(os.path.join(FIX, "synth.json"))),
                                reason="REC_FIXTURE not given")

ENSEMBLE = "S-A1:A1"
N_POST, K, N_SHARDS = 20, 3, 2
# (E1)-(E2) from float32 networks evaluated in another batch layout: 1e-4
# nats is the spec's R3 tolerance (a few float32 ulps of values ~10 nats,
# summed over 2 windows)
TOL_NATS = 1e-4

TABLE = {"rows": (1, "i8"), "cls": (1, "i8"), "donor": (1, "i8"), "well": (1, "i8"),
         "batch": (1, "i8"), "subregion": (1, "i8"), "window_idx": (1, "i8"),
         "rep_group": (1, "i8"), "contaminated": (1, "?"), "draws": (3, "f4"),
         "draw_member": (1, "i8"), "logq_draws": (2, "f4"), "z": (3, "f4"),
         "cand_well": (1, "i8"), "cand_win": (1, "i8"), "cand_draw": (1, "i8"),
         "cand_rank": (1, "i8"), "cand_u": (2, "f4"), "cand_joint": (1, "f8"),
         "cand_nwin": (1, "i8"), "sim_rows": (1, "i8"), "sim_donor": (1, "i8"),
         "sim_u": (2, "f8"), "z_sim": (3, "f4")}
JSON_KEYS = {"schema", "ensemble", "bank", "shard", "n_shards", "wells", "M", "n_post", "p",
             "K", "axes", "members", "oracle", "seed", "seeds", "n", "n_c", "n_ref",
             "wells_without_windows", "config", "config_sha256", "eval_config", "look_config",
             "seconds", "ncpus"}


def _paths():
    return os.path.join(FIX, "synth_rec.json"), os.path.join(FIX, "rec_eval.json")


def _look(tmp, **over):
    d = H.look_config_dict(os.path.join(tmp, "out"), n_post=N_POST, candidates_per_window=K,
                           n_shards=N_SHARDS, oracle_rows=8, sim_ref_max_rows=12)
    d.update(over)
    return H.write_json(os.path.join(tmp, "look_config.json"), d), d["out_root"]


def _sample(look, k, extra=()):
    cfg, ecfg = _paths()
    return H.run_cli("look_sample.py", ["--config", cfg, "--eval-config", ecfg,
                                        "--look-config", look, "--shard", str(k)] + list(extra))


def _load(out_root, k):
    base = os.path.join(out_root, "samples", "look_sample_s%d" % k)
    with np.load(base + ".npz") as z:
        a = dict((key, z[key]) for key in z.files)
    return a, json.load(open(base + ".json"))


@pytest.fixture(scope="module")
def run(tmp_path_factory):
    tmp = str(tmp_path_factory.mktemp("l1"))
    look, out_root = _look(tmp)
    res = {}
    for k in range(N_SHARDS):
        rc, out, err = _sample(look, k)
        assert rc == 0, out + err
        a, js = _load(out_root, k)
        res[k] = {"rc": rc, "out": out, "a": a, "js": js}
    res["look"], res["out_root"], res["tmp"] = look, out_root, tmp
    return res


@pytest.fixture(scope="module")
def world():
    """The members, the simulated index, the real bank, the report rows,
    through the evaluation's modules (the spec's data contracts)."""
    H.look_import_path()
    import look_common as LC
    LC.eval_imports()
    import ev_models
    import ev_rec_config
    import ev_rec_data
    import ev_rec_plan
    cfg, ecfg = _paths()
    view = ev_rec_plan.load_view(cfg, ev_rec_config.load(ecfg))
    e = ev_rec_plan.find(view, ENSEMBLE)
    index, _p = ev_rec_data.sim_index(view)
    built = [ev_models.rebuild(r, index) for r in e.records]
    rec0 = json.load(open(e.records[0]))
    report = np.asarray(ev_rec_data.report_rows(index, rec0["split_fracs"], rec0["split_seed"],
                                                rec0["split_hash"]), dtype=np.int64)
    bank = np.load(os.path.join(FIX, "banks_root", "synth_real", "shard_0000.npz"))
    return {"view": view, "e": e, "index": index, "models": [b[0] for b in built],
            "infos": [b[1] for b in built], "report": report,
            "bank": dict((k, bank[k]) for k in bank.files), "records": list(e.records)}


def _pair_logq(models, u, xi):
    """(M,) log q_m(u | x_i) by sbi's estimator.log_prob, one pair."""
    import torch
    th = torch.as_tensor(np.asarray(u, dtype=np.float32).reshape(1, 1, -1))
    c = torch.as_tensor(np.asarray(xi, dtype=np.float32).reshape(1, -1))
    with torch.no_grad():
        return np.array([float(m.estimator.log_prob(th, condition=c).reshape(-1)[0])
                         for m in models])


def _mix(lq):
    """(E1): log of the mean of exp, in float64, by its definition."""
    lq = np.asarray(lq, dtype=np.float64)
    mx = lq.max()
    return float(mx + math.log(np.mean(np.exp(lq - mx))))


# ---------------------------------------------------------------- R1

def test_R1_table_and_json_contract(run, world):
    M = len(world["models"])
    p = np.asarray(world["index"].theta).shape[1]
    for k in range(N_SHARDS):
        a, js = run[k]["a"], run[k]["js"]
        assert set(a) == set(TABLE), sorted(set(a) ^ set(TABLE))
        n, nc, nref = a["rows"].shape[0], a["cand_well"].shape[0], a["sim_rows"].shape[0]
        d_z = a["z"].shape[2]
        shapes = {"draws": (n, N_POST, p), "draw_member": (N_POST,), "logq_draws": (n, N_POST),
                  "z": (M, n, d_z), "cand_u": (nc, p), "sim_u": (nref, p),
                  "z_sim": (M, nref, d_z)}
        for key, (nd, dt) in TABLE.items():
            assert a[key].ndim == nd and a[key].dtype == np.dtype(dt), (key, a[key].dtype)
            if key in shapes:
                assert a[key].shape == shapes[key], key
            elif key.startswith("cand_"):
                assert a[key].shape == (nc,), key
            elif key.startswith("sim_"):
                assert a[key].shape == (nref,), key
            else:
                assert a[key].shape == (n,), key
        assert set(js) == JSON_KEYS, sorted(set(js) ^ JSON_KEYS)
        assert js["schema"] == "linddup_look_sample/1"
        assert (js["shard"], js["n_shards"], js["M"], js["n_post"], js["p"], js["K"]) == \
            (k, N_SHARDS, M, N_POST, p, K)
        assert (js["n"], js["n_c"], js["n_ref"]) == (n, nc, nref)
        assert js["ensemble"] == ENSEMBLE and js["bank"] == "real"
        assert set(js["oracle"]) >= {"max_abs_nats", "mean_abs_nats", "rows", "tol"}
        m = re.search(r"^LOOK SAMPLE OK: shard (\d+)/(\d+): (\d+) window\(s\) of (\d+) well\(s\), "
                      r"(\d+) candidate\(s\), (\d+) reference row\(s\), oracle max (\S+) nats, "
                      r"(\S+) s$", run[k]["out"], re.M)
        assert m, run[k]["out"]
        assert [int(x) for x in m.groups()[:6]] == [k, N_SHARDS, n, len(js["wells"]), nc, nref]
        assert all(np.all(np.isfinite(a[key])) for key in ("draws", "logq_draws", "z",
                                                           "cand_joint", "z_sim", "sim_u"))
        assert not [f for f in os.listdir(os.path.join(run["out_root"], "samples"))
                    if "tmp" in f]


def test_R1_axes_are_the_sidecar(run):
    side = json.load(open(os.path.join(FIX, "banks_root", "synth_sim", "shard_0000.json")))
    for k in range(N_SHARDS):
        ax = run[k]["js"]["axes"]
        assert ax["names"] == side["param_names"]
        npt.assert_array_equal(np.array(ax["bounds"]), np.array(side["bounds_theta"]))


# ---------------------------------------------------------------- R2 and the ids

def test_R2_partition_and_ids(run, world):
    b = world["bank"]
    n_bank = b["well"].shape[0]
    allrows = np.concatenate([run[k]["a"]["rows"] for k in range(N_SHARDS)])
    assert sorted(allrows.tolist()) == list(range(n_bank))
    of = H.shard_of(b["well"], N_SHARDS)
    for k in range(N_SHARDS):
        a, js = run[k]["a"], run[k]["js"]
        assert np.all(np.diff(a["rows"]) > 0)
        want_wells = sorted(w for w, s in of.items() if s == k)
        assert js["wells"] == want_wells
        assert sorted(set(a["well"].tolist())) == want_wells
        for key in ("cls", "donor", "well", "batch", "subregion", "window_idx", "contaminated"):
            npt.assert_array_equal(a[key], b[key][a["rows"]])
        npt.assert_array_equal(a["rep_group"], -1)          # the bank has none


# ---------------------------------------------------------------- draws, (E1)

def test_draw_member_and_box(run, world):
    M = len(world["models"])
    for k in range(N_SHARDS):
        a = run[k]["a"]
        npt.assert_array_equal(a["draw_member"], np.repeat(np.arange(M), N_POST // M))
        assert np.all((a["draws"] >= 0.0) & (a["draws"] <= 1.0))


def test_E1_logq_draws_brute_force(run, world):
    """logq_draws[i, j] = log (1/M) sum_m q_m(draw_ij | x_i), each q_m from
    estimator.log_prob on the one pair; 4 windows x 5 draws per shard."""
    x = world["bank"]["x"]
    rng = np.random.default_rng(0)
    worst = 0.0
    for k in range(N_SHARDS):
        a = run[k]["a"]
        for i in rng.choice(a["rows"].size, size=4, replace=False):
            for j in rng.choice(N_POST, size=5, replace=False):
                ref = _mix(_pair_logq(world["models"], a["draws"][i, j], x[a["rows"][i]]))
                worst = max(worst, abs(ref - float(a["logq_draws"][i, j])))
    assert worst <= TOL_NATS, worst


# ---------------------------------------------------------------- R4

def test_R4_candidates(run):
    for k in range(N_SHARDS):
        a = run[k]["a"]
        cw, cwin, cdraw, crank = H.l1_candidates(a["well"], a["contaminated"], a["logq_draws"], K)
        npt.assert_array_equal(a["cand_well"], cw)
        npt.assert_array_equal(a["cand_win"], cwin)
        npt.assert_array_equal(a["cand_draw"], cdraw)
        npt.assert_array_equal(a["cand_rank"], crank)
        npt.assert_array_equal(a["cand_u"], a["draws"][a["cand_win"], a["cand_draw"]])
        npt.assert_array_equal(a["cand_well"], a["well"][a["cand_win"]])
        nwin = [int(np.sum((a["well"] == w) & ~a["contaminated"])) for w in a["cand_well"]]
        npt.assert_array_equal(a["cand_nwin"], nwin)


# ---------------------------------------------------------------- R3, (E2)

def test_R3_E2_every_well_brute_force(run, world):
    x = world["bank"]["x"]
    worst = 0.0
    for k in range(N_SHARDS):
        a = run[k]["a"]
        for c in range(a["cand_well"].size):
            w = a["cand_well"][c]
            wins = np.flatnonzero((a["well"] == w) & ~a["contaminated"])
            J = sum(_mix(_pair_logq(world["models"], a["cand_u"][c], x[a["rows"][i]]))
                    for i in wins)
            worst = max(worst, abs(J - a["cand_joint"][c]))
    assert worst <= TOL_NATS, worst


# ---------------------------------------------------------------- step 5

def test_reference_rows(run, world):
    index, report = world["index"], world["report"]
    donor = np.asarray(index.donor)
    theta = np.asarray(index.theta, dtype=np.float64)
    want, count = [], {}
    for r in np.sort(report):                         # the report rows in bank order
        d = int(donor[r])
        if count.get(d, 0) < 3:
            want.append(int(r))
            count[d] = count.get(d, 0) + 1
    want = want[:12]
    a = run[0]["a"]
    assert a["sim_rows"].tolist() == want
    npt.assert_array_equal(a["sim_donor"], donor[want])
    npt.assert_array_equal(a["sim_u"], theta[want])
    for k in range(1, N_SHARDS):
        b = run[k]["a"]
        assert b["sim_rows"].shape == (0,) and b["sim_u"].shape == (0, theta.shape[1])
        assert b["z_sim"].shape[1] == 0


def test_embeddings_are_the_members(run, world):
    import torch
    x = world["bank"]["x"]
    for k in range(N_SHARDS):
        a = run[k]["a"]
        with torch.no_grad():
            for m, model in enumerate(world["models"]):
                ref = model.encode(torch.as_tensor(x[a["rows"]])).numpy()
                npt.assert_allclose(a["z"][m], ref, rtol=1e-5, atol=1e-5)   # float32 nets
    import ev_rec_data  # noqa: F401
    import run_joint_arms as R
    ref_rows = run[0]["a"]["sim_rows"]
    xs = R._rows_x(world["index"], ref_rows).numpy()
    with torch.no_grad():
        for m, model in enumerate(world["models"]):
            npt.assert_allclose(run[0]["a"]["z_sim"][m], model.encode(torch.as_tensor(xs)).numpy(),
                                rtol=1e-5, atol=1e-5)


# ---------------------------------------------------------------- step 2, the oracle

def test_oracle_rows_and_values(run, world):
    index, report = world["index"], world["report"]
    theta = np.asarray(index.theta, dtype=np.float64)
    r_sorted = np.sort(report)
    inbox = [int(r) for r in r_sorted if np.all((theta[r] > 0) & (theta[r] < 1))][:8]
    js = run[0]["js"]
    assert js["oracle"]["rows"] == inbox
    assert js["oracle"]["tol"] == 0.01
    import run_joint_arms as R
    xs = R._rows_x(index, np.array(inbox)).numpy()
    rank = np.searchsorted(r_sorted, inbox)
    for m, (model, rec) in enumerate(zip(world["models"], world["records"])):
        nll = np.load(rec[:-len(".json")] + "_perrow.npz")["nll"]
        dif = [abs(nll[rank[i]] + _pair_logq([model], theta[inbox[i]], xs[i])[0])
               for i in range(len(inbox))]
        assert abs(max(dif) - js["oracle"]["max_abs_nats"][m]) <= TOL_NATS
        assert abs(np.mean(dif) - js["oracle"]["mean_abs_nats"][m]) <= TOL_NATS
        assert js["oracle"]["max_abs_nats"][m] <= js["oracle"]["tol"]


def test_seeds(run):
    H.look_import_path()
    import look_common as LC
    LC.eval_imports()
    import ev_plan
    for k in range(N_SHARDS):
        js = run[k]["js"]
        assert js["seed"] == 5252
        assert js["seeds"]["shard"] == ev_plan.seed_of(5252, "look", k)


# ---------------------------------------------------------------- R6

def test_R6_determinism_other_out_root(run, tmp_path):
    look2, out2 = _look(str(tmp_path))
    rc, out, err = _sample(look2, 0)
    assert rc == 0, out + err
    a2, js2 = _load(out2, 0)
    a1, js1 = run[0]["a"], run[0]["js"]
    for key in a1:
        npt.assert_array_equal(a2[key], a1[key], err_msg=key)
        assert a2[key].dtype == a1[key].dtype
    for key in JSON_KEYS - {"seconds", "look_config"}:
        assert js2[key] == js1[key], key


# ---------------------------------------------------------------- refusals, R7

def _refused(tmp, k=0, **over):
    look, out_root = _look(tmp, **over)
    rc, out, err = _sample(look, k)
    assert rc == 3, (rc, out, err)
    assert "REFUSE:" in out
    assert H.tree_files(out_root) == []


def test_R7_oracle_refuses(tmp_path):
    _refused(str(tmp_path), oracle_tol=1e-12)


def test_n_post_not_multiple_of_M(tmp_path):
    _refused(str(tmp_path), n_post=21)


def test_bank_not_of_ensemble(tmp_path):
    _refused(str(tmp_path), bank="nope")


def test_bad_shard_arguments(tmp_path):
    look, out_root = _look(str(tmp_path))
    rc, out, err = _sample(look, 2)
    assert rc == 2
    rc, out, err = _sample(look, -1)
    assert rc == 2
    cfg, ecfg = _paths()
    rc, out, err = H.run_cli("look_sample.py", ["--config", cfg, "--eval-config", ecfg,
                                                "--look-config", look])
    assert rc == 2
    assert H.tree_files(out_root) == []


# ---------------------------------------------------------------- R5, contaminated windows

def test_R5_contaminated_windows(tmp_path, monkeypatch, world):
    """In-process, the bank read through ev_rec_data.recording with window
    1 of well 0 and both windows of well 2 marked contaminated (shard 0's
    wells 0, 2, ...)."""
    H.look_import_path()
    import look_sample as LS
    orig = LS.ev_rec_data.recording

    def patched(view, name):
        r = orig(view, name)
        c = np.array(r["contaminated"], copy=True)
        w0 = np.flatnonzero(r["well"] == 0)
        c[w0[1]] = True
        c[r["well"] == 2] = True
        r = dict(r)
        r["contaminated"] = c
        return r
    monkeypatch.setattr(LS.ev_rec_data, "recording", patched)
    look, out_root = _look(str(tmp_path))
    cfg, ecfg = _paths()
    LS.run(cfg, ecfg, look, 0, log=lambda t: None)
    a, js = _load(out_root, 0)
    w0 = np.flatnonzero(a["well"] == 0)
    assert a["contaminated"][w0].tolist() == [False, True]
    assert np.all(a["contaminated"][a["well"] == 2])
    assert 2 in js["wells_without_windows"] and 2 not in a["cand_well"]
    assert not np.any(a["contaminated"][a["cand_win"]])
    sel = a["cand_well"] == 0
    assert np.all(a["cand_nwin"][sel] == 1) and sel.sum() == K
    # (E2) over the one clean window only
    x = world["bank"]["x"]
    for c in np.flatnonzero(sel):
        J = _mix(_pair_logq(world["models"], a["cand_u"][c], x[a["rows"][w0[0]]]))
        assert abs(J - a["cand_joint"][c]) <= TOL_NATS
    # the contaminated windows are still sampled (their rows, draws, z kept)
    assert a["rows"].size == 12 and np.all(np.isfinite(a["draws"]))


def test_several_banks_and_null_bank_refuses(tmp_path, monkeypatch):
    """Step 1: refuse if the ensemble has several real banks and `bank` is
    null (the ensemble is given a second bank in-process)."""
    H.look_import_path()
    import look_sample as LS
    orig = LS.ev_rec_plan.find
    monkeypatch.setattr(LS.ev_rec_plan, "find",
                        lambda view, name: orig(view, name)._replace(banks=["real", "other"]))
    look, out_root = _look(str(tmp_path))
    cfg, ecfg = _paths()
    with pytest.raises(LS.LC.LookRefuse):
        LS.run(cfg, ecfg, look, 0, log=lambda t: None)
    assert H.tree_files(out_root) == []


def test_ncpus_recorded(tmp_path):
    look, out_root = _look(str(tmp_path))
    rc, out, err = _sample(look, 1, extra=["--ncpus", "1"])
    assert rc == 0, out + err
    _a, js = _load(out_root, 1)
    assert js["ncpus"] == 1


# ---------------------------------------------------------------- amendment 3 (tester 2026-12-04_1121)
#
# Spec v4, L1 step 4 [amendment 3, F1]: "a non-finite value, +inf included,
# ranks as -inf, i.e. last"; ties to the lower draw index. (E4): u_S(w) "is
# the first-ranked candidate of its window ... so it is in C_w".

def _random_logq(rng, n, n_post):
    """Values on a coarse grid (so ties occur), with +inf, -inf and NaN
    sprinkled; some windows mostly or entirely non-finite."""
    lq = rng.integers(-6, 6, size=(n, n_post)).astype(np.float32) * np.float32(0.5)
    u = rng.uniform(size=(n, n_post))
    lq[u < 0.12] = np.inf
    lq[(u >= 0.12) & (u < 0.20)] = np.nan
    lq[(u >= 0.20) & (u < 0.26)] = -np.inf
    for i in range(n):
        r = rng.uniform()
        if r < 0.10:                      # every value non-finite
            lq[i] = rng.choice(np.array([np.inf, np.nan, -np.inf], dtype=np.float32), n_post)
        elif r < 0.25:                    # one finite value only
            lq[i] = rng.choice(np.array([np.inf, np.nan, -np.inf], dtype=np.float32), n_post)
            lq[i, rng.integers(n_post)] = np.float32(1.5)
    return lq


def test_a3_candidates_nonfinite_last_random():
    """L1's candidates() against the amended rule in plain Python, on 300
    random shards (seed 1121) with ties, +inf, -inf, NaN, contaminated
    windows, windows with fewer than K finite values and all-non-finite
    windows. Exact: integer indices."""
    H.look_import_path()
    import look_sample as LS
    rng = np.random.default_rng(1121)
    for trial in range(300):
        n, n_post = int(rng.integers(1, 9)), int(rng.integers(1, 13))
        K = int(rng.integers(1, n_post + 1))
        well = rng.integers(0, 4, size=n).astype(np.int64)
        cont = rng.uniform(size=n) < 0.2
        lq = _random_logq(rng, n, n_post)
        lq_before = lq.copy()
        got = LS.candidates(well, cont, lq, K)
        want = H.l1_candidates_a3(well, cont, lq, K)
        for g, w_, name in zip(got[:4], want, ("cand_well", "cand_win", "cand_draw",
                                                 "cand_rank")):
            npt.assert_array_equal(g, w_, err_msg="trial %d %s" % (trial, name))
            assert g.dtype == np.int64, name
        wo = sorted(set(int(w) for w in well) - set(int(w) for w in well[~cont]))
        assert sorted(got[4]) == wo, trial
        npt.assert_array_equal(lq, lq_before)             # input not mutated


def test_a3_S_is_rank0_candidate_random():
    """(E4) with amendment 3: for every well with a finite clean value,
    the brute-force u_S (plain loop, non-finite left out) is one candidate
    of L1's candidates(), of rank 0, in the same 300 random shards."""
    H.look_import_path()
    import look_sample as LS
    rng = np.random.default_rng(1121)
    checked = 0
    for trial in range(300):
        n, n_post = int(rng.integers(1, 9)), int(rng.integers(1, 13))
        K = int(rng.integers(1, n_post + 1))
        well = rng.integers(0, 4, size=n).astype(np.int64)
        cont = rng.uniform(size=n) < 0.2
        lq = _random_logq(rng, n, n_post)
        cw, cwin, cdraw, crank, _wo = LS.candidates(well, cont, lq, K)
        for w, (i, j) in H.brute_S(well, cont, lq).items():
            hit = np.flatnonzero((cwin == i) & (cdraw == j))
            assert hit.size == 1, (trial, w, i, j)
            assert crank[hit[0]] == 0 and cw[hit[0]] == w, (trial, w)
            checked += 1
    assert checked > 300                                   # the check is not vacuous


def test_a3_nonfinite_through_run(tmp_path, monkeypatch, world):
    """The amended rule through run() on the fixture: sample_set's
    logq_draws edited in-process (shard 0: well 0's two windows get +inf at
    draw 0 and draw 1, so K - 1 of them; well 2's first window keeps one
    finite value). The written candidates follow the amended rule on the
    written logq_draws; cand_rank 0 is (E4)'s S in every well; cand_u and
    the (E2) brute force still hold for the candidates of well 0."""
    H.look_import_path()
    import look_sample as LS
    bank = world["bank"]
    of = H.shard_of(bank["well"], N_SHARDS)
    rows0 = np.flatnonzero(np.isin(bank["well"], [w for w, s in of.items() if s == 0]))
    pos0 = np.flatnonzero(bank["well"][rows0] == 0)
    pos2 = np.flatnonzero(bank["well"][rows0] == 2)
    orig = LS.ev_sample.sample_set

    def patched(models, x, theta_ref, in_box, n_post, seed, batch, log):
        s = dict(orig(models, x, theta_ref, in_box, n_post, seed, batch, log))
        lq = np.array(s["logq_draws"], copy=True)
        lq[pos0, 0] = np.inf
        lq[pos0, 1] = np.inf
        keep = lq[pos2[0], 7]
        lq[pos2[0]] = np.nan
        lq[pos2[0], 3] = -np.inf
        lq[pos2[0], 7] = keep
        s["logq_draws"] = lq
        return s
    monkeypatch.setattr(LS.ev_sample, "sample_set", patched)
    look, out_root = _look(str(tmp_path))
    cfg, ecfg = _paths()
    LS.run(cfg, ecfg, look, 0, log=lambda t: None)
    a, _js = _load(out_root, 0)
    assert np.all(a["well"][pos0] == 0) and np.isinf(a["logq_draws"][pos0, 0]).all()
    cw, cwin, cdraw, crank = H.l1_candidates_a3(a["well"], a["contaminated"],
                                                a["logq_draws"], K)
    npt.assert_array_equal(a["cand_well"], cw)
    npt.assert_array_equal(a["cand_win"], cwin)
    npt.assert_array_equal(a["cand_draw"], cdraw)
    npt.assert_array_equal(a["cand_rank"], crank)
    npt.assert_array_equal(a["cand_u"], a["draws"][a["cand_win"], a["cand_draw"]])
    # well 2's first window: its one finite draw first, then the rest by index
    sel = a["cand_win"] == pos2[0]
    assert a["cand_draw"][sel].tolist() == [7, 0, 1], a["cand_draw"][sel]
    # +inf never ranks first
    assert not np.any(np.isposinf(a["logq_draws"][a["cand_win"], a["cand_draw"]][a["cand_rank"] == 0]))
    for w, (i, j) in H.brute_S(a["well"], a["contaminated"], a["logq_draws"]).items():
        hit = np.flatnonzero((a["cand_win"] == i) & (a["cand_draw"] == j))
        assert hit.size == 1 and a["cand_rank"][hit[0]] == 0, w
    # (E2) brute force for well 0's candidates (tolerance: TOL_NATS, R3's)
    x = bank["x"]
    I0 = a["rows"][(a["well"] == 0) & ~a["contaminated"]]
    for c in np.flatnonzero(a["cand_well"] == 0):
        J = sum(_mix(_pair_logq(world["models"], a["cand_u"][c], x[r])) for r in I0)
        assert abs(J - a["cand_joint"][c]) <= TOL_NATS, (c, J, a["cand_joint"][c])
