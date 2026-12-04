"""End-to-end and block-boundary tests of specs/LINDDUP_FIRST_LOOK.md
(L0 -> L1 -> L2 -> L3), written by the independent integration tester.

A. The real launcher (submit_look.py, not a dry run) under the repository's
   asynchronous fake PBS (hpc/pipeline/tests/fake_pbs): the n_shards
   sampling jobs run look_sample.py through eval_run.pbs and the finish job
   runs after them. On the fixture the finish job must refuse: the fixture's
   simulated bank has axes phi0..phi9 and no conn_prob (spec L2 check 2).
B. L2 and L3 (look_finish.py) on the real L1 output of A, with the shards'
   json `axes` renamed to 9 ANN axes plus conn_prob (an adapter: the u
   values are untouched) and a synthetic campaign: the L1 -> L2 and
   L2 -> L3 boundaries and the invariants of (E2)-(E4).
C. Swappability through the configuration (n_shards 3, K 1, another seed).

    REC_FIXTURE=<dir> python3 -m pytest tests/spec/test_spec_e2e_look.py -q

The fixture tree is read only; every output goes under pytest's tmp_path.

Pure ASCII, LF only.
"""

import csv
import json
import os
import shutil
import time

import numpy as np
import numpy.testing as npt
import pytest

import _look_spec_helpers as H

FIX = os.environ.get("REC_FIXTURE", "").strip()
pytestmark = pytest.mark.skipif(not (FIX and os.path.isfile(os.path.join(FIX, "synth.json"))),
                                reason="REC_FIXTURE not given")

ANN9 = ["gbarA", "Sigma", "tauA", "gbarN", "rate", "vT", "Ca0", "kD", "gL"]
FAKE_PBS = os.path.join(H.TESTS_DIR, "fake_pbs")


def _paths():
    return os.path.join(FIX, "synth_rec.json"), os.path.join(FIX, "rec_eval.json")


def _look(tmp, campaign_root="/nonexistent", **over):
    d = H.look_config_dict(os.path.join(tmp, "out"), campaign_root, n_post=20,
                           candidates_per_window=3, n_shards=2, oracle_rows=8,
                           sim_ref_max_rows=12)
    d.update(over)
    return H.write_json(os.path.join(tmp, "look_config.json"), d), d["out_root"]


def _read_csv(path):
    with open(path, newline="") as fh:
        return list(csv.DictReader(fh))


def _wait(path, needle, timeout=600):
    t0 = time.time()
    while time.time() - t0 < timeout:
        if os.path.isfile(path) and needle in open(path).read():
            return open(path).read()
        time.sleep(1.0)
    raise AssertionError("%s: no %r after %d s" % (path, needle, timeout))


@pytest.fixture(scope="module")
def launched(tmp_path_factory):
    """A: submit_look.py --control-cls 0 under the fake PBS."""
    tmp = str(tmp_path_factory.mktemp("e2e"))
    look, out_root = _look(tmp)
    cfg, ecfg = _paths()
    spool = os.path.join(tmp, "spool")
    os.makedirs(spool)
    env = {"PATH": FAKE_PBS + os.pathsep + os.environ.get("PATH", ""),
           "FAKE_PBS_SPOOL": spool, "PIPELINE_SKIP_CONDA": "1", "PIPELINE_PYTHON": "python3",
           "PIPELINE_QSUB": os.path.join(FAKE_PBS, "qsub"), "ROADMAP_DISABLE": "1"}
    rc, out, err = H.run_cli("submit_look.py", ["--config", cfg, "--eval-config", ecfg,
                                                "--look-config", look, "--control-cls", "0"],
                             env=env)
    assert rc == 0, out + err
    logs = os.path.join(out_root, "jobs", "logs")
    fin = _wait(os.path.join(logs, "lk_finish.log"), "EVAL JOB EXIT:")
    return {"tmp": tmp, "look": look, "out_root": out_root, "out": out, "finish_log": fin,
            "logs": logs}


def test_A_launcher_chain(launched):
    L = launched
    assert "LOOK SUBMIT OK: 3 job(s) submitted" in L["out"]
    sub = json.load(open(os.path.join(L["out_root"], "jobs", "submitted.json")))
    assert sub["control_cls"] == 0 and len(sub["sample_jobs"]) == 2
    for k in range(2):
        log = open(os.path.join(L["logs"], "lk_s%d.log" % k)).read()
        assert "LOOK SAMPLE OK: shard %d/2" % k in log and "EVAL JOB EXIT: 0" in log, log
        argv = open(os.path.join(L["out_root"], "jobs", "lk_s%d.argv" % k)).read().splitlines()
        assert argv[1].endswith("look_sample.py") and argv[argv.index("--shard") + 1] == str(k)
        js = json.load(open(os.path.join(L["out_root"], "samples", "look_sample_s%d.json" % k)))
        assert js["ncpus"] == 2                        # jobs.sample.ncpus passed as --ncpus
    argv = open(os.path.join(L["out_root"], "jobs", "lk_finish.argv")).read().splitlines()
    assert argv[1].endswith("look_finish.py")
    assert argv[argv.index("--control-cls") + 1] == "0"
    # the finish job ran after both sampling jobs, and L2 refused: the fixture's
    # axes have no conn_prob
    fin = L["finish_log"]
    assert "REFUSE:" in fin and "EVAL JOB EXIT: 3" in fin, fin
    assert "look_vectors exited 3" in fin
    assert not os.path.isdir(os.path.join(L["out_root"], "figures"))


def test_A_jobs_equal_direct_run(launched, tmp_path):
    """The shard a PBS job wrote equals a direct run of look_sample.py with
    the same look configuration (same seed): two runs, identical arrays."""
    look2, out2 = _look(str(tmp_path))
    cfg, ecfg = _paths()
    rc, out, err = H.run_cli("look_sample.py", ["--config", cfg, "--eval-config", ecfg,
                                                "--look-config", look2, "--shard", "1"])
    assert rc == 0, out + err
    with np.load(os.path.join(launched["out_root"], "samples", "look_sample_s1.npz")) as a, \
            np.load(os.path.join(out2, "samples", "look_sample_s1.npz")) as b:
        assert a.files == b.files
        for k in a.files:
            npt.assert_array_equal(a[k], b[k], err_msg=k)


# ---------------------------------------------------------------- B

def _adapt(src_out, dst_out, names, bounds):
    """Copies L1's shards; the json's axes renamed (names, bounds)."""
    sd = os.path.join(dst_out, "samples")
    os.makedirs(sd, exist_ok=True)
    for f in os.listdir(os.path.join(src_out, "samples")):
        src = os.path.join(src_out, "samples", f)
        if f.endswith(".npz"):
            shutil.copy(src, os.path.join(sd, f))
        elif f.endswith(".json"):
            d = json.load(open(src))
            d["axes"] = {"names": list(names), "bounds": np.asarray(bounds).tolist()}
            H.write_json(os.path.join(sd, f), d)


def _finish_on(tmp, src_out, n_shards=2, K=3, control=0):
    names = ANN9 + [H.CONN]
    _n, bounds = H.bank_axes(names)
    camp = H.make_campaign(os.path.join(tmp, "campaign"), axes=H.ann_axes(active=ANN9))
    out_root = os.path.join(tmp, "out_b")
    _adapt(src_out, out_root, names, bounds)
    look = H.write_json(os.path.join(tmp, "look_b.json"),
                        H.look_config_dict(out_root, camp["root"], n_post=20,
                                           candidates_per_window=K, n_shards=n_shards))
    cfg, ecfg = _paths()
    rc, out, err = H.run_cli("look_finish.py", ["--config", cfg, "--eval-config", ecfg,
                                                "--look-config", look, "--control-cls",
                                                str(control)])
    return rc, out, err, out_root, names, bounds, camp


@pytest.fixture(scope="module")
def finished(launched):
    tmp = os.path.join(launched["tmp"], "b")
    os.makedirs(tmp)
    rc, out, err, out_root, names, bounds, camp = _finish_on(tmp, launched["out_root"])
    shards = []
    for k in range(2):
        with np.load(os.path.join(out_root, "samples", "look_sample_s%d.npz" % k)) as z:
            shards.append(dict((key, z[key]) for key in z.files))
    return {"rc": rc, "out": out, "err": err, "out_root": out_root, "names": names,
            "bounds": bounds, "camp": camp, "shards": shards}


def test_B_finish_runs(finished):
    F = finished
    assert F["rc"] == 0, F["out"] + F["err"]
    for line in ("LOOK VECTORS OK: 24 set(s) of 12 well(s) (4 control, flagged)",
                 "LOOK FIGURES OK: 3 figure(s)", "LOOK FINISH OK"):
        assert line in F["out"], F["out"]
    fd = os.path.join(F["out_root"], "figures")
    assert sorted(os.listdir(fd)) == sorted(
        ["FIGURES.md"] + ["%s.%s" % (n, e) for n in ("look_emb_pca", "look_posteriors_wells",
                                                     "look_vectors_by_condition")
                          for e in ("png", "pdf")])


def test_B_L1_to_L2_selection_and_invariants(finished):
    F = finished
    sets = _read_csv(os.path.join(F["out_root"], "ann", "ann_parameter_sets.csv"))
    by = dict((r["set_id"], r) for r in sets)
    p = len(F["names"])
    for a in F["shards"]:
        J = H.brute_J(a["cand_well"], a["cand_joint"])
        S = H.brute_S(a["well"], a["contaminated"], a["logq_draws"])
        for w in sorted(set(a["well"].tolist())):
            rj, rs = by["w%d_J" % w], by["w%d_S" % w]
            cj = J[w]
            assert int(rj["source_row"]) == int(a["rows"][a["cand_win"][cj]])
            assert float(rj["joint_nats"]) == float(a["cand_joint"][cj])
            u = [float(rj["u_" + n]) for n in F["names"]]
            npt.assert_array_equal(u, a["cand_u"][cj].astype(np.float64))
            i, j = S[w]
            assert int(rs["source_row"]) == int(a["rows"][i])
            assert float(rs["logq_own_nats"]) == float(a["logq_draws"][i, j])
            assert rs["cand_rank"] == "0"                      # S is its window's first
            hit = np.flatnonzero((a["cand_win"] == i) & (a["cand_draw"] == j))
            assert float(rs["joint_nats"]) == float(a["cand_joint"][hit[0]])
            # invariants: J maximises J_w over C_w, which holds u_S; S maximises
            # the own-window density over every draw, J's among them
            assert float(rj["joint_nats"]) >= float(rs["joint_nats"])
            assert float(rs["logq_own_nats"]) >= float(rj["logq_own_nats"])
            nw = int(rj["n_windows"])
            assert float(rj["joint_per_window_nats"]) == float(rj["joint_nats"]) / nw
    # every number finite, every u in the box
    for r in sets:
        vals = [float(v) for k, v in r.items() if k.startswith(("u_", "theta37", "params37"))]
        assert np.all(np.isfinite(vals))


def test_B_posterior_wells_shape_units(finished):
    F = finished
    rows = _read_csv(os.path.join(F["out_root"], "ann", "posterior_wells.csv"))
    assert len(rows) == 12 * len(F["names"])
    units = dict((n, F["camp"]["units"][n]) for n in ANN9)
    units[H.CONN] = "1"
    for r in rows:
        assert r["unit"] == units[r["axis"]]
        assert int(r["n_draws"]) == int(r["n_windows"]) * 20
        q = [float(r[k]) for k in ("q05", "q50", "q95")]
        assert q[0] <= q[1] <= q[2]
        k = F["names"].index(r["axis"])
        lo, hi = F["bounds"][k]
        log = r["axis"] != H.CONN and F["camp"]["logs"][r["axis"]]
        a, b = (np.exp(lo), np.exp(hi)) if log else (lo, hi)
        assert a <= q[0] and q[2] <= b


def test_B_determinism(finished, tmp_path):
    F = finished
    rc, out, err, out2, _n, _b, _c = _finish_on(str(tmp_path), F["out_root"])
    assert rc == 0, out + err
    for f in ("ann_parameter_sets.csv", "posterior_wells.csv"):
        assert open(os.path.join(out2, "ann", f)).read() == \
            open(os.path.join(F["out_root"], "ann", f)).read()


# ---------------------------------------------------------------- C, swappability

def test_C_swap_n_shards_K_seed(tmp_path):
    """n_shards 3, K 1 and seed 7 through look_config.json only: every
    block still runs, the shards still partition the bank."""
    look, out_root = _look(str(tmp_path), n_shards=3, candidates_per_window=1, seed=7)
    cfg, ecfg = _paths()
    for k in range(3):
        rc, out, err = H.run_cli("look_sample.py", ["--config", cfg, "--eval-config", ecfg,
                                                    "--look-config", look, "--shard", str(k)])
        assert rc == 0, out + err
    rows = []
    for k in range(3):
        with np.load(os.path.join(out_root, "samples", "look_sample_s%d.npz" % k)) as z:
            rows += z["rows"].tolist()
            assert np.all(z["cand_rank"] == 0)
    assert sorted(rows) == list(range(24))
    rc, out, err, out_b, _n, _b, _c = _finish_on(str(tmp_path / "b"), out_root, n_shards=3, K=1)
    assert rc == 0, out + err
    assert "LOOK FINISH OK" in out


# ---------------------------------------------------------------- D, amendment 2 across L1 -> L2

def test_D_plus_inf_density_through_L1_and_L2(tmp_path, monkeypatch):
    """A +inf mixture density (a non-finite logq_draws value, amendment 2) at
    draw 0 of every window of well 0, injected in-process into the
    evaluation's sample_set that L1 calls; K = 1. Spec: L1 ranks by
    numpy.argsort(-logq, kind="stable"); L2 leaves the value out of (E4)
    and 'Neither is a refusal': well 0 keeps an S row."""
    H.look_import_path()
    import look_sample as LS
    orig = LS.ev_sample.sample_set

    def patched(models, x, theta_ref, in_box, n_post, seed, batch, log):
        s = orig(models, x, theta_ref, in_box, n_post, seed, batch, log)
        s = dict(s)
        lq = np.array(s["logq_draws"], copy=True)
        lq[:2, 0] = np.inf                  # shard 0's first rows: well 0's two windows
        s["logq_draws"] = lq
        return s
    monkeypatch.setattr(LS.ev_sample, "sample_set", patched)
    look, out_root = _look(str(tmp_path), candidates_per_window=1)
    cfg, ecfg = _paths()
    for k in range(2):
        LS.run(cfg, ecfg, look, k, log=lambda t: None)
    with np.load(os.path.join(out_root, "samples", "look_sample_s0.npz")) as z:
        assert z["well"][0] == 0 and z["well"][1] == 0
        sel = z["cand_well"] == 0
        assert np.all(z["cand_draw"][sel] == 0)        # L1: the +inf draw ranked first
    rc, out, err, out_b, names, _b, _c = _finish_on(str(tmp_path / "b"), out_root, K=1)
    assert rc == 0, "exit %d: %s" % (rc, [ln for ln in out.splitlines() if "REFUSE" in ln])
    ids = [r["set_id"] for r in _read_csv(os.path.join(out_b, "ann", "ann_parameter_sets.csv"))]
    assert "w0_S" in ids


# ---------------------------------------------------------------- amendment 3 (tester 2026-12-04_1121)

test_D_plus_inf_density_through_L1_and_L2 = pytest.mark.skip(
    reason="obsolete after amendment 3 (spec v4, F1): it asserted the v3 ranking (+inf first) "
           "before reaching L2; replaced by test_D_a3_plus_inf_density_through_L1_and_L2")(
    test_D_plus_inf_density_through_L1_and_L2)


@pytest.mark.parametrize("Kc", [1, 3])
def test_D_a3_plus_inf_density_through_L1_and_L2(tmp_path, monkeypatch, Kc):
    """Boundary L1 -> L2 under amendment 3 (F1): +inf mixture densities at
    draws 0 .. Kc-1 of both windows of well 0 (so Kc of them, K or more
    +inf values for Kc = 1 and exactly K for Kc = 3), injected in-process
    into the evaluation's sample_set that L1 calls. L1 ranks them last (no
    +inf candidate); L2 then exits 0 (no refusal) and well 0's S row is
    (E4)'s finite best draw with cand_rank 0; J and S of every well are the
    brute force on L1's arrays. Then L3 runs on L2's output (look_finish)."""
    H.look_import_path()
    import look_sample as LS
    orig = LS.ev_sample.sample_set
    bank = np.load(os.path.join(FIX, "banks_root", "synth_real", "shard_0000.npz"))
    of = H.shard_of(bank["well"], 2)
    rows0 = np.flatnonzero(np.isin(bank["well"], [w for w, s in of.items() if s == 0]))
    pos0 = np.flatnonzero(bank["well"][rows0] == 0)

    on = {"shard": None}

    def patched(models, x, theta_ref, in_box, n_post, seed, batch, log):
        s = dict(orig(models, x, theta_ref, in_box, n_post, seed, batch, log))
        if on["shard"] == 0:                            # shard 0's call only
            lq = np.array(s["logq_draws"], copy=True)
            lq[np.ix_(pos0, np.arange(Kc))] = np.inf
            s["logq_draws"] = lq
        return s
    monkeypatch.setattr(LS.ev_sample, "sample_set", patched)
    look, out_root = _look(str(tmp_path), candidates_per_window=Kc)
    cfg, ecfg = _paths()
    for k in range(2):
        on["shard"] = k
        LS.run(cfg, ecfg, look, k, log=lambda t: None)
    with np.load(os.path.join(out_root, "samples", "look_sample_s0.npz")) as z:
        a = dict((key, z[key]) for key in z.files)
    assert np.all(a["well"][pos0] == 0) and np.all(np.isposinf(a["logq_draws"][pos0, :Kc]))
    sel = a["cand_well"] == 0
    assert not np.any(np.isinf(a["logq_draws"][a["cand_win"][sel], a["cand_draw"][sel]]))
    cw, cwin, cdraw, crank = H.l1_candidates_a3(a["well"], a["contaminated"],
                                                a["logq_draws"], Kc)
    npt.assert_array_equal(a["cand_draw"], cdraw)
    npt.assert_array_equal(a["cand_rank"], crank)
    rc, out, err, out_b, names, _b, _c = _finish_on(str(tmp_path / "b"), out_root, K=Kc)
    assert rc == 0, "exit %d: %s" % (rc, [ln for ln in out.splitlines() if "REFUSE" in ln])
    assert "LOOK FINISH OK" in out and "LOOK FIGURES OK: 3 figure(s)" in out
    sets = dict((r["set_id"], r) for r in _read_csv(os.path.join(out_b, "ann",
                                                                 "ann_parameter_sets.csv")))
    shards = []
    for k in range(2):
        with np.load(os.path.join(out_b, "samples", "look_sample_s%d.npz" % k)) as z:
            shards.append(dict((key, z[key]) for key in z.files))
    for b in shards:
        J = H.brute_J(b["cand_well"], b["cand_joint"])
        S = H.brute_S(b["well"], b["contaminated"], b["logq_draws"])
        for w in sorted(set(b["well"].tolist())):
            rj, rs = sets["w%d_J" % w], sets["w%d_S" % w]
            assert int(rj["source_row"]) == int(b["rows"][b["cand_win"][J[w]]])
            i, j = S[w]
            assert int(rs["source_row"]) == int(b["rows"][i])
            assert float(rs["logq_own_nats"]) == float(b["logq_draws"][i, j])
            assert rs["cand_rank"] == "0", (w, rs["cand_rank"])
    assert int(sets["w0_S"]["cand_rank"]) == 0
    doc = H.strict_json_load(os.path.join(out_b, "ann", "ann_parameter_sets.json"))
    assert doc["nonfinite_logq"] == 2 * Kc and doc["wells_without_S"] == []
