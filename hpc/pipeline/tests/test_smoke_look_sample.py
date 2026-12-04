"""Smoke test for look_sample -- Block L1 in specs/LINDDUP_FIRST_LOOK.md (D-252):
the sampling of one shard of the real bank under the ensemble, on
rec_fixture's recorded configuration (cfg_rec, ecfg_rec), ensemble S-A1:A1
(M = 2), its bank `real` (24 windows, 12 wells of 2 windows, 3 classes,
W = 128, p = 10), with a look config written here (n_post 20, K 3,
n_shards 2, oracle_rows 8, sim_ref_max_rows 12).

Checks (the oracles R1-R7 of the Block L1 entry), strongest first
    test_known_answer         SKIP: no analytic density for a trained flow
    test_r3_reference         R3 brute force: (E2) from estimator.log_prob on
                              (candidate, window) pairs one at a time
    test_convergence          SKIP: not a discretisation
    test_r2_partition         R2 the shards partition the bank by well rank
    test_r4_candidates        R4 the K highest-density draws of each window
    test_r4b_nonfinite_last   amendment 3 (F1): non-finite densities rank last
    test_r1_contract          R1 keys, shapes, dtypes, json keys, pass line,
                              exit 0; exit 2 on bad arguments
    test_r6_determinism       R6 the same shard twice: identical arrays
    test_r5_contaminated      R5 a contaminated window: no candidate, no term
    test_r7_oracle_refuses    R7 oracle_tol 1e-12: exit 3, REFUSE, nothing
                              written
    test_edge_cases           a well with I_w empty; a shard without a well and
                              a foreign bank refuse
    test_zz_fixture_untouched the fixture tree is read only (nothing changed)

Run
    REC_FIXTURE=<dir> python3 hpc/pipeline/tests/test_smoke_look_sample.py
        Prints the environment and a PASS / FAIL / ERROR / TODO / SKIP table,
        then the full message of every failure. Exit code 1 if any check
        failed, errored or is still TODO. Without REC_FIXTURE the fixture
        is built first (a few minutes; rec_fixture.py); REC_KEEP=1 keeps it.
    REC_FIXTURE=<dir> python3 -m pytest hpc/pipeline/tests/test_smoke_look_sample.py -q
        The same checks through pytest.

Debug
    A failed check_close() saves both arrays to
        hpc/pipeline/tests/artifacts/<check name>.npz
    Every output of this file goes under temporary folders of its own
    (removed at the end), never into the fixture's tree.

Keep this file pure ASCII (no Greek letters, dashes or arrows outside ASCII)
so it survives transfer to the cluster.
"""
from __future__ import annotations

import atexit
import importlib.metadata
import json
import math
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import time
import traceback
import unittest
from pathlib import Path

import numpy as np
from numpy.testing import assert_allclose, assert_array_equal  # noqa: F401

_HERE = os.path.dirname(os.path.abspath(__file__))
_PIPE = os.path.abspath(os.path.join(_HERE, ".."))
_EVAL = os.path.join(_PIPE, "evaluation")
_LOOK = os.path.join(_PIPE, "projects", "linddup", "first_look")
for _p in (_HERE, _EVAL, _LOOK):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import rec_fixture  # noqa: E402

SEED = 5252  # the look config's base seed written by this test
REPORT_PACKAGES = ("numpy", "scipy", "torch", "sbi", "zuko")
ARTIFACT_DIR = Path(__file__).resolve().parent / "artifacts"
_SAVED_ARTIFACTS = []  # files written by check_close during this run

PYTHON = sys.executable
SAMPLER = os.path.join(_LOOK, "look_sample.py")
ENSEMBLE = "S-A1:A1"
M_FIX, P_FIX, N_BANK, N_POST, K, N_SHARDS, ORACLE_ROWS, REF_MAX = 2, 10, 24, 20, 3, 2, 8, 12

# Block L1's npz table: key -> (shape as a function of (n, n_c, n_ref, d_z), dtype)
TABLE = {
    "rows": (lambda n, c, r, d: (n,), np.int64),
    "cls": (lambda n, c, r, d: (n,), np.int64),
    "donor": (lambda n, c, r, d: (n,), np.int64),
    "well": (lambda n, c, r, d: (n,), np.int64),
    "batch": (lambda n, c, r, d: (n,), np.int64),
    "subregion": (lambda n, c, r, d: (n,), np.int64),
    "window_idx": (lambda n, c, r, d: (n,), np.int64),
    "rep_group": (lambda n, c, r, d: (n,), np.int64),
    "contaminated": (lambda n, c, r, d: (n,), np.bool_),
    "draws": (lambda n, c, r, d: (n, N_POST, P_FIX), np.float32),
    "draw_member": (lambda n, c, r, d: (N_POST,), np.int64),
    "logq_draws": (lambda n, c, r, d: (n, N_POST), np.float32),
    "z": (lambda n, c, r, d: (M_FIX, n, d), np.float32),
    "cand_well": (lambda n, c, r, d: (c,), np.int64),
    "cand_win": (lambda n, c, r, d: (c,), np.int64),
    "cand_draw": (lambda n, c, r, d: (c,), np.int64),
    "cand_rank": (lambda n, c, r, d: (c,), np.int64),
    "cand_u": (lambda n, c, r, d: (c, P_FIX), np.float32),
    "cand_joint": (lambda n, c, r, d: (c,), np.float64),
    "cand_nwin": (lambda n, c, r, d: (c,), np.int64),
    "sim_rows": (lambda n, c, r, d: (r,), np.int64),
    "sim_donor": (lambda n, c, r, d: (r,), np.int64),
    "sim_u": (lambda n, c, r, d: (r, P_FIX), np.float64),
    "z_sim": (lambda n, c, r, d: (M_FIX, r, d), np.float32),
}
# Block L1's json keys, copied from the spec (not from the module)
JSON_KEYS = ("schema", "ensemble", "bank", "shard", "n_shards", "wells", "M", "n_post", "p",
             "K", "axes", "members", "oracle", "seed", "seeds", "n", "n_c", "n_ref",
             "wells_without_windows", "config", "config_sha256", "eval_config", "look_config",
             "seconds", "ncpus")
PASS_RE = re.compile(r"^LOOK SAMPLE OK: shard (\d+)/(\d+): (\d+) window\(s\) of (\d+) well\(s\), "
                     r"(\d+) candidate\(s\), (\d+) reference row\(s\), oracle max (\S+) nats, "
                     r"(\S+) s$")

_TMP = []
_RUNS = {}
_SNAP = {}


# --------------------------------------------------------------- helpers ---

def make_rng(seed: int = SEED) -> np.random.Generator:
    """Fresh generator, to be passed explicitly to the code under test."""
    return np.random.default_rng(seed)


def check_close(name, actual, expected, rtol=1e-12, atol=0.0):
    """numpy.testing.assert_allclose that keeps the evidence on failure.

    On failure both arrays are saved to ARTIFACT_DIR/<name>.npz before the
    AssertionError propagates. Justify rtol and atol at the call site
    (float64 roundoff, discretisation-error estimate, statistical spread).
    """
    actual = np.asarray(actual)
    expected = np.asarray(expected)
    try:
        assert_allclose(actual, expected, rtol=rtol, atol=atol, err_msg=name)
    except AssertionError:
        ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
        safe_name = re.sub(r"[^A-Za-z0-9_.-]+", "_", name)
        path = ARTIFACT_DIR / f"{safe_name}.npz"
        np.savez(path, actual=actual, expected=expected)
        _SAVED_ARTIFACTS.append(path)
        raise


def _tmpdir(prefix):
    d = tempfile.mkdtemp(prefix="l1_%s_" % prefix)
    _TMP.append(d)
    return d


def _cleanup_tmp():
    while _TMP:
        shutil.rmtree(_TMP.pop(), ignore_errors=True)


atexit.register(_cleanup_tmp)


def _snapshot(root):
    """{relative path: (size, mtime_ns)} of every file under the fixture."""
    out = {}
    for a, _b, fs in os.walk(root):
        for f in fs:
            p = os.path.join(a, f)
            st = os.stat(p)
            out[os.path.relpath(p, root)] = (st.st_size, st.st_mtime_ns)
    return out


def _fixture():
    F = rec_fixture.fixture()
    if "before" not in _SNAP:
        _SNAP["before"] = _snapshot(F["root"])
    return F


def _look_config(d, **over):
    """A complete look config (sec. 4's keys) in folder `d`, out_root under
    `d`; `over` replaces keys. Returns its path."""
    cfg = {"ensemble": ENSEMBLE, "bank": None, "out_root": os.path.join(d, "out"),
           "seed": SEED, "n_post": N_POST, "batch_rows": 5, "candidates_per_window": K,
           "oracle_rows": ORACLE_ROWS, "oracle_tol": 2e-3, "sim_ref_max_rows": REF_MAX,
           "sim_ref_rows_per_network": 3, "n_shards": N_SHARDS,
           "ann": {"campaign_root": os.path.join(d, "no_campaign"), "n_iter_files": 1},
           "jobs": {"queue": "test", "sample": {"ncpus": 2, "mem": "2gb", "walltime": "00:10:00"},
                    "finish": {"ncpus": 1, "mem": "1gb", "walltime": "00:10:00"}}}
    cfg.update(over)
    path = os.path.join(d, "look_config.json")
    with open(path, "w") as fh:
        json.dump(cfg, fh, indent=1)
    return path


def _cli(*argv):
    r = subprocess.run([PYTHON, SAMPLER] + list(argv), stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, universal_newlines=True, timeout=900)
    return r.returncode, r.stdout


def _files_under(d):
    if not os.path.isdir(d):
        return []
    return sorted(os.path.relpath(os.path.join(a, f), d) for a, _b, fs in os.walk(d) for f in fs)


def _load_out(look_path, shard):
    import look_common as LC
    npz, js = LC.sample_paths(LC.load(look_path), shard)
    with np.load(npz) as z:
        arrays = dict((k, z[k]) for k in z.files)
    with open(js) as fh:
        prov = json.load(fh)
    return arrays, prov


def _shard_cli(shard, tag="main", cfg=None):
    """(rc, stdout, look path) of the sampler's command line on shard
    `shard` of the fixture's recorded project (or `cfg`), cached."""
    key = ("cli", shard, tag)
    if key not in _RUNS:
        F = _fixture()
        d = _tmpdir("%s_s%d" % (tag, shard))
        look = _look_config(d)
        rc, out = _cli("--config", cfg or F["cfg_rec"], "--eval-config", F["ecfg_rec"],
                       "--look-config", look, "--shard", str(shard))
        _RUNS[key] = (rc, out, look)
    return _RUNS[key]


def _shard_ok(shard):
    rc, out, look = _shard_cli(shard)
    assert rc == 0, out[-3000:]
    return _load_out(look, shard)


def _members():
    """(view, index, models, x of the bank) of the fixture's ensemble."""
    if "members" not in _RUNS:
        import ev_models
        import ev_rec_config
        import ev_rec_data
        import ev_rec_plan
        F = _fixture()
        view = ev_rec_plan.load_view(F["cfg_rec"], ev_rec_config.load(F["ecfg_rec"]))
        e = ev_rec_plan.find(view, ENSEMBLE)
        index, _paths = ev_rec_data.sim_index(view)
        models = [ev_models.rebuild(r, index)[0] for r in e.records]
        x = ev_rec_data.recording(view, "real")["x"]
        _RUNS["members"] = (view, index, models, x)
    return _RUNS["members"]


def _pair_logq(models, u, xi):
    """(M,) float64: each member's log q(u | x_i) by sbi's estimator.log_prob
    on the one pair (theta (1, 1, p), condition (1, W))."""
    import torch
    th = torch.as_tensor(np.asarray(u, dtype=np.float32).reshape(1, 1, -1))
    c = torch.as_tensor(np.asarray(xi, dtype=np.float32).reshape(1, -1))
    with torch.no_grad():
        return np.array([float(m.estimator.log_prob(th, condition=c).reshape(-1)[0])
                         for m in models], dtype=np.float64)


def _mix(lq):
    """(E1) in float64 for one pair: log mean_m exp(lq_m), by its definition."""
    return float(np.log(np.mean(np.exp(np.asarray(lq, dtype=np.float64)))))


# ---------------------------------------------------------------- checks ---

def test_known_answer():
    raise unittest.SkipTest("no analytic density for a trained flow; R3's brute force against "
                            "sbi's estimator.log_prob is the strongest oracle here")


def test_r3_reference():
    """R3: for one well, (E2) recomputed from each member's estimator.log_prob
    on (candidate, window) pairs one at a time, then the mixture and the sum,
    equals cand_joint within 1e-4 nats."""
    z, _prov = _shard_ok(0)
    _view, _index, models, xbank = _members()
    w = int(z["cand_well"][0])
    sel = np.flatnonzero(z["cand_well"] == w)
    wins = np.flatnonzero((z["well"] == w) & ~z["contaminated"])
    assert wins.size == 2 and sel.size == K * wins.size, (wins, sel)
    brute = np.empty(sel.size)
    own = np.empty(sel.size)
    for j, c in enumerate(sel):
        u = z["cand_u"][c]
        terms = {}
        for i in wins:
            terms[int(i)] = _mix(_pair_logq(models, u, xbank[z["rows"][i]]))
        brute[j] = sum(terms.values())
        own[j] = terms[int(z["cand_win"][c])]
    # 1e-4 nats (the spec's): float32 networks evaluated on one pair against
    # the module's (|I_w|, |C_w|) broadcast batches; values of order 10
    check_close("r3_cand_joint", z["cand_joint"][sel], brute, rtol=0.0, atol=1e-4)
    # the own-window term of (E2) is the stored mixture density of that draw
    # (float32 storage of values of order 10: 1e-4)
    check_close("r3_own_term", z["logq_draws"][z["cand_win"][sel], z["cand_draw"][sel]], own,
                rtol=0.0, atol=1e-4)
    d = float(np.max(np.abs(z["cand_joint"][sel] - brute)))
    print("[r3] well %d: %d candidate(s) x %d window(s) x %d member(s), max |cand_joint - "
          "brute| %.2g nats" % (w, sel.size, wins.size, len(models), d))


def test_convergence():
    raise unittest.SkipTest("not a discretisation: no step size to refine")


def test_r2_partition():
    """R2: the union of the shards' rows is every bank row, each once; the
    wells of shard k are the wells with rank mod 2 = k."""
    import ev_rec_data
    view = _members()[0]
    bank_well = ev_rec_data.recording(view, "real")["well"]
    uw = sorted(set(int(w) for w in bank_well))
    allrows = []
    for k in range(N_SHARDS):
        z, prov = _shard_ok(k)
        want = [w for r, w in enumerate(uw) if r % N_SHARDS == k]
        assert prov["wells"] == want, (k, prov["wells"], want)
        assert sorted(set(int(w) for w in z["well"])) == want, (k, z["well"])
        assert np.all(np.diff(z["rows"]) > 0), z["rows"]
        assert_array_equal(z["well"], bank_well[z["rows"]])
        allrows.append(z["rows"])
    cat = np.concatenate(allrows)
    assert cat.size == N_BANK and np.array_equal(np.sort(cat), np.arange(N_BANK)), cat
    print("[r2] shards %s: %s rows; every bank row once"
          % (list(range(N_SHARDS)), [int(a.size) for a in allrows]))


def _rank_finite_last(lq, K):
    """The first K draw indices of one window by a plain Python rule: the
    finite values in decreasing order (ties to the lower index), then the
    non-finite ones (NaN, +inf, -inf) by increasing index (amendment 3)."""
    fin = [j for j, v in enumerate(lq) if math.isfinite(v)]
    non = [j for j, v in enumerate(lq) if not math.isfinite(v)]
    return (sorted(fin, key=lambda j: (-lq[j], j)) + non)[:K]


def _inject_nonfinite(lq):
    """A copy of logq_draws (n, n_post) with non-finite values in windows 0
    and 1: window 0 gets +inf at draws 0..K (K + 1 of them, so K or more
    +inf values), NaN at K + 2, -inf at K + 4, and a tie at its best finite
    value between draws 10 and 12 (above every other finite value); window 1
    keeps only draws 6 and 9 finite (fewer than K)."""
    out = np.array(lq, dtype=np.float32, copy=True)
    out[0, :K + 1] = np.inf
    out[0, K + 2] = np.nan
    out[0, K + 4] = -np.inf
    best = np.max(out[0][np.isfinite(out[0])]) + np.float32(1.0)
    out[0, 10] = best
    out[0, 12] = best
    keep = out[1, [6, 9]].copy()
    out[1] = np.array([np.inf, np.nan, -np.inf] * (out.shape[1] // 3 + 1))[:out.shape[1]]
    out[1, [6, 9]] = keep
    return out


def test_r4_candidates():
    """R4: per window, the K draws with the highest logq_draws (ties to the
    lower draw index); cand_u = draws[cand_win, cand_draw]; cand_rank
    0..K-1; the order well, window, rank."""
    for k in range(N_SHARDS):
        z, _prov = _shard_ok(k)
        n = z["rows"].size
        exp_win, exp_draw = [], []
        for w in sorted(set(int(v) for v in z["well"])):
            for i in range(n):
                if z["well"][i] != w or z["contaminated"][i]:
                    continue
                lq = [float(v) for v in z["logq_draws"][i]]
                order = _rank_finite_last(lq, K)
                exp_win += [i] * K
                exp_draw += order
                # the set property: every kept draw at least as dense as every other
                fin = [v if math.isfinite(v) else -math.inf for v in lq]
                kept = np.array(order)
                rest = np.setdiff1d(np.arange(len(lq)), kept)
                assert min(fin[j] for j in kept) >= max(fin[j] for j in rest), (k, i)
        assert_array_equal(z["cand_win"], np.array(exp_win, dtype=np.int64))
        assert_array_equal(z["cand_draw"], np.array(exp_draw, dtype=np.int64))
        assert_array_equal(z["cand_rank"], np.tile(np.arange(K), len(exp_win) // K))
        assert_array_equal(z["cand_well"], z["well"][z["cand_win"]])
        assert_array_equal(z["cand_u"], z["draws"][z["cand_win"], z["cand_draw"]])
        key = np.lexsort((z["cand_rank"], z["cand_win"], z["cand_well"]))
        assert_array_equal(key, np.arange(key.size))
        for w in set(int(v) for v in z["cand_well"]):
            nw = int(np.sum((z["well"] == w) & ~z["contaminated"]))
            assert np.all(z["cand_nwin"][z["cand_well"] == w] == nw), (w, nw)
        assert np.all(np.isfinite(z["cand_joint"]))
    print("[r4] candidates of both shards = the K densest draws of each window, in order")


def test_r4b_nonfinite_last():
    """Amendment 3 (F1): a non-finite logq_draws value (+inf, NaN, -inf)
    ranks last. (a) candidates() on a window with K + 1 +inf values, a NaN,
    a -inf and a tie: its K candidates are its K highest finite values in
    order, ties to the lower draw index; a window with 2 finite values
    ranks them first, then the non-finite draws by index. (b) The same
    values injected into sample_set's output in a run: logq_draws is
    written as computed, the candidates follow (a), and cand_joint is
    computed (finite) for every candidate."""
    import ev_sample
    import look_sample
    base, _pb = _shard_ok(0)
    lq = _inject_nonfinite(base["logq_draws"])
    n = lq.shape[0]
    cw, cwin, cdraw, crank, without = look_sample.candidates(
        base["well"], np.zeros(n, dtype=bool), lq, K)
    assert without == []
    for i in range(n):
        got = cdraw[cwin == i]
        assert [int(j) for j in got] == _rank_finite_last([float(v) for v in lq[i]], K), (i, got)
    w0 = cdraw[cwin == 0]
    fin0 = np.sort(lq[0][np.isfinite(lq[0])])[::-1][:K]
    assert np.all(np.isfinite(lq[0, w0])) and np.array_equal(lq[0, w0], fin0), (lq[0, w0], fin0)
    assert [int(j) for j in w0[:2]] == [10, 12], w0         # the tie, lower index first
    w1 = cdraw[cwin == 1]
    assert [int(j) for j in w1[:2]] == sorted([6, 9], key=lambda j: (-float(lq[1, j]), j))
    assert [int(j) for j in w1[2:]] == [0, 1, 2][:K - 2], w1  # then non-finite, by index
    # (b) through run(): sample_set's logq_draws replaced by the injected copy
    orig = ev_sample.sample_set

    def patched(*args, **kwargs):
        out = dict(orig(*args, **kwargs))
        out["logq_draws"] = _inject_nonfinite(out["logq_draws"])
        return out

    F = _fixture()
    d = _tmpdir("nonfinite")
    look = _look_config(d)
    lines = []
    ev_sample.sample_set = patched
    try:
        look_sample.run(F["cfg_rec"], F["ecfg_rec"], look, 0, log=lines.append)
    finally:
        ev_sample.sample_set = orig
    z, _prov = _load_out(look, 0)
    assert lines[-1].startswith("LOOK SAMPLE OK: shard 0/2"), lines[-3:]
    assert any(l.startswith("  WARNING: ") and "non-finite logq_draws" in l for l in lines)
    assert_array_equal(z["logq_draws"], lq)                   # written as computed
    assert_array_equal(z["draws"], base["draws"])
    assert_array_equal(z["cand_draw"], cdraw)
    assert_array_equal(z["cand_rank"], crank)
    assert_array_equal(z["cand_u"], z["draws"][z["cand_win"], z["cand_draw"]])
    assert np.all(np.isfinite(z["cand_joint"])), z["cand_joint"]
    # a candidate kept in both runs has the same joint score (the draws did not change)
    same = (z["cand_win"] == base["cand_win"]) & (z["cand_draw"] == base["cand_draw"])
    assert_array_equal(z["cand_joint"][same], base["cand_joint"][same])
    print("[r4b] +inf (K + 1 of them), NaN and -inf rank last: window 0's candidates are its %d "
          "highest finite values %s; written logq_draws unchanged; cand_joint finite"
          % (K, [float("%.4g" % v) for v in lq[0, w0]]))


def test_r1_contract():
    """R1: every key, shape and dtype of the npz table; the json keys; the
    pass line; exit 0. Also: exit 2 on bad arguments, nothing written."""
    import ev_rec_data
    _view, index, _models, _x = _members()
    for k in range(N_SHARDS):
        rc, out, look = _shard_cli(k)
        assert rc == 0, out[-3000:]
        z, prov = _load_out(look, k)
        assert set(z) == set(TABLE), sorted(set(z) ^ set(TABLE))
        n, c, r = z["rows"].size, z["cand_well"].size, z["sim_rows"].size
        d_z = z["z"].shape[2]
        for key, (shape, dt) in TABLE.items():
            assert z[key].shape == shape(n, c, r, d_z), (k, key, z[key].shape)
            assert z[key].dtype == dt, (k, key, z[key].dtype)
            if z[key].dtype.kind == "f":
                assert np.all(np.isfinite(z[key])), (k, key)
        assert np.all((z["draws"] >= 0.0) & (z["draws"] <= 1.0)), "draws outside the unit box"
        assert_array_equal(z["draw_member"], np.repeat(np.arange(M_FIX), N_POST // M_FIX))
        assert set(prov) == set(JSON_KEYS), sorted(set(prov) ^ set(JSON_KEYS))
        assert prov["schema"] == "linddup_look_sample/1"
        assert (prov["ensemble"], prov["bank"], prov["shard"], prov["n_shards"]) == \
            (ENSEMBLE, "real", k, N_SHARDS), prov
        assert (prov["M"], prov["n_post"], prov["p"], prov["K"]) == (M_FIX, N_POST, P_FIX, K)
        assert (prov["n"], prov["n_c"], prov["n_ref"]) == (n, c, r), prov
        assert prov["wells_without_windows"] == [] and len(prov["members"]) == M_FIX
        assert sorted(prov["oracle"]) == ["max_abs_nats", "mean_abs_nats", "rows", "tol"]
        assert len(prov["oracle"]["max_abs_nats"]) == M_FIX and prov["oracle"]["tol"] == 2e-3
        assert prov["axes"]["names"] == ["phi%d" % i for i in range(P_FIX)], prov["axes"]
        lines = [l for l in out.splitlines() if l.startswith("LOOK SAMPLE OK: ")]
        assert len(lines) == 1 and lines[0] == out.splitlines()[-1], out[-2000:]
        m = PASS_RE.match(lines[0])
        assert m, lines[0]
        assert [int(g) for g in m.groups()[:6]] == [k, N_SHARDS, n, len(prov["wells"]), c, r]
        assert not any(f.endswith(".tmp") or ".tmp." in f
                       for f in _files_under(os.path.dirname(look))), _files_under(look)
        # the oracle's rows: the first ORACLE_ROWS report rows in the open box
        rows = np.asarray(ev_rec_data.report_rows(index, *_split()), dtype=np.int64)
        th = np.asarray(index.theta)[rows]
        inb = rows[np.all((th > 0) & (th < 1), axis=1)][:ORACLE_ROWS]
        assert prov["oracle"]["rows"] == [int(v) for v in inb], prov["oracle"]["rows"]
        if k == 0:
            # the reference rows: report rows in bank order, <= 3 per network, first 12
            seen, want = {}, []
            donor = np.asarray(index.donor)
            for row in rows:
                dn = int(donor[row])
                seen[dn] = seen.get(dn, 0) + 1
                if seen[dn] <= 3:
                    want.append(int(row))
            want = want[:REF_MAX]
            assert [int(v) for v in z["sim_rows"]] == want, (z["sim_rows"], want)
            assert_array_equal(z["sim_donor"], donor[want])
            assert_array_equal(z["sim_u"], np.asarray(index.theta, dtype=np.float64)[want])
            assert r == REF_MAX, r
            # the fixture has 2 report rows per network, so 3 per network does not
            # bind above: at most 1 per network must keep each network's first row
            import look_sample
            first = sorted(int(v) for v in rows[np.unique(donor[rows], return_index=True)[1]])
            r1 = look_sample.reference_rows(rows, donor[rows], 1, REF_MAX)
            assert r1.dtype == np.int64 and [int(v) for v in r1] == first[:REF_MAX], (r1, first)
        else:
            assert r == 0, r
    # exit 2: a shard outside 0..n_shards-1, and a missing --shard; nothing written
    F = _fixture()
    d = _tmpdir("args")
    look = _look_config(d)
    rc, out = _cli("--config", F["cfg_rec"], "--eval-config", F["ecfg_rec"], "--look-config",
                   look, "--shard", str(N_SHARDS))
    assert rc == 2 and "LOOK SAMPLE OK" not in out, (rc, out[-1000:])
    rc2, out2 = _cli("--config", F["cfg_rec"], "--eval-config", F["ecfg_rec"], "--look-config",
                     look)
    assert rc2 == 2 and "--shard" in out2, (rc2, out2[-1000:])
    assert _files_under(os.path.join(d, "out")) == [], _files_under(os.path.join(d, "out"))
    print("[r1] both shards: %d npz keys, %d json keys, pass line, exit 0; bad shard and "
          "missing --shard exit 2" % (len(TABLE), len(JSON_KEYS)))


def _split():
    """(fracs, seed, hash) of the ensemble's first member's record."""
    import ev_rec_config
    import ev_rec_plan
    F = _fixture()
    view = ev_rec_plan.load_view(F["cfg_rec"], ev_rec_config.load(F["ecfg_rec"]))
    with open(ev_rec_plan.find(view, ENSEMBLE).records[0]) as fh:
        rec = json.load(fh)
    return rec["split_fracs"], rec["split_seed"], rec["split_hash"]


def test_r6_determinism():
    """R6: the same shard twice (the command line, then run() in this
    process, to another out_root) gives identical arrays."""
    import look_sample
    a, pa = _shard_ok(0)
    d = _tmpdir("again")
    look = _look_config(d)
    F = _fixture()
    lines = []
    look_sample.run(F["cfg_rec"], F["ecfg_rec"], look, 0, log=lines.append)
    assert lines[-1].startswith("LOOK SAMPLE OK: shard 0/2"), lines[-3:]
    b, pb = _load_out(look, 0)
    assert set(a) == set(b)
    for key in a:
        assert a[key].dtype == b[key].dtype and np.array_equal(a[key], b[key]), key
    skip = ("seconds", "look_config")
    assert dict((k, v) for k, v in pa.items() if k not in skip) == \
        dict((k, v) for k, v in pb.items() if k not in skip)
    print("[r6] shard 0 twice: %d arrays identical, json identical but seconds and the look "
          "config's path" % len(a))


def _contaminated_copy(tag, bank_rows, well):
    """A copy of the fixture's banks (rec_fixture.boundary_copy, no theta
    edited) with the real bank's windows `bank_rows` (all of well `well`,
    clean in the fixture) marked contaminated; returns the copy's recorded
    configuration path."""
    d = _tmpdir(tag)
    cfg = rec_fixture.boundary_copy(d, [])
    with open(cfg) as fh:
        banks = json.load(fh)["paths"]["banks_root"]
    shards = sorted(Path(banks, "synth_real").glob("shard_*.npz"))
    assert len(shards) == 1, shards
    with np.load(shards[0]) as zz:
        arrays = dict((k, zz[k]) for k in zz.files)
    assert np.all(arrays["well"][bank_rows] == well) and not np.any(arrays["contaminated"])
    con = arrays["contaminated"].copy()
    con[bank_rows] = True
    arrays["contaminated"] = con
    np.savez(str(shards[0]), **arrays)
    return cfg


def test_r5_contaminated():
    """R5: on a copy of the bank with one window marked contaminated, that
    window contributes no candidate and no term of (E2), and cand_nwin
    drops by one in its well; the other wells are unchanged."""
    base, _pb = _shard_ok(0)
    _view, _index, models, xbank = _members()
    i_bad, w_bad = 1, 0                             # well 0, its second window
    cfg = _contaminated_copy("contam", [i_bad], w_bad)
    rc, out, look = _shard_cli(0, tag="contam", cfg=cfg)
    assert rc == 0, out[-3000:]
    z, prov = _load_out(look, 0)
    j_bad = int(np.flatnonzero(z["rows"] == i_bad)[0])
    assert z["contaminated"][j_bad] and int(z["contaminated"].sum()) == 1
    # the sampling does not depend on the flag: the same draws as the base run
    assert_array_equal(z["draws"], base["draws"])
    assert_array_equal(z["logq_draws"], base["logq_draws"])
    # no candidate from it
    assert not np.any(z["cand_win"] == j_bad), z["cand_win"]
    sel = np.flatnonzero(z["cand_well"] == w_bad)
    bsel = np.flatnonzero(base["cand_well"] == w_bad)
    assert sel.size == K and bsel.size == 2 * K, (sel, bsel)
    assert np.all(z["cand_nwin"][sel] == 1) and np.all(base["cand_nwin"][bsel] == 2)
    # its candidates are the base run's from the other window, in the same order
    keep = bsel[base["cand_win"][bsel] != j_bad]
    assert_array_equal(z["cand_u"][sel], base["cand_u"][keep])
    # no term of (E2): J is the one remaining window's term, and the base's J
    # minus this one is the contaminated window's term (brute force, 1e-4
    # nats: float32 networks on one pair against broadcast batches)
    i_ok = int(z["cand_win"][sel][0])
    term_ok = np.array([_mix(_pair_logq(models, u, xbank[z["rows"][i_ok]])) for u in z["cand_u"][sel]])
    term_bad = np.array([_mix(_pair_logq(models, u, xbank[i_bad])) for u in z["cand_u"][sel]])
    check_close("r5_joint_one_window", z["cand_joint"][sel], term_ok, rtol=0.0, atol=1e-4)
    check_close("r5_dropped_term", base["cand_joint"][keep] - z["cand_joint"][sel], term_bad,
                rtol=0.0, atol=1e-4)
    # the other wells: identical
    other = np.flatnonzero(z["cand_well"] != w_bad)
    bother = np.flatnonzero(base["cand_well"] != w_bad)
    for key in ("cand_well", "cand_win", "cand_draw", "cand_rank", "cand_u", "cand_joint",
                "cand_nwin"):
        assert_array_equal(z[key][other], base[key][bother], err_msg=key)
    assert prov["wells_without_windows"] == [] and prov["n_c"] == base["cand_well"].size - K
    print("[r5] window %d (well %d) contaminated: no candidate, cand_nwin 2 -> 1, J = the other "
          "window's term within %.2g nats" % (i_bad, w_bad,
                                              float(np.max(np.abs(z["cand_joint"][sel] - term_ok)))))


def test_r7_oracle_refuses():
    """R7: with oracle_tol 1e-12 the run exits 3 with REFUSE, nothing
    written."""
    F = _fixture()
    d = _tmpdir("refuse")
    look = _look_config(d, oracle_tol=1e-12)
    rc, out = _cli("--config", F["cfg_rec"], "--eval-config", F["ecfg_rec"], "--look-config",
                   look, "--shard", "0")
    assert rc == 3, (rc, out[-2000:])
    assert any(l.startswith("REFUSE: ") and "oracle_tol" in l for l in out.splitlines()), out
    assert "LOOK SAMPLE OK" not in out
    assert _files_under(os.path.join(d, "out")) == [], _files_under(os.path.join(d, "out"))
    print("[r7] oracle_tol 1e-12: exit 3, %s" % [l for l in out.splitlines()
                                                if l.startswith("REFUSE")][0][:110])


def test_edge_cases():
    """The edge cases of the Block L1 entry: (a) a well whose windows are all
    contaminated (I_w empty) has no candidate, is logged and listed in
    wells_without_windows; (b) a shard without a well and (c) a bank that is
    not the ensemble's are refusals: exit 3, REFUSE, nothing written."""
    base, _pb = _shard_ok(0)
    w_all = 2                                       # shard 0's second well: bank rows 4, 5
    cfg = _contaminated_copy("allcontam", [4, 5], w_all)
    rc, out, look = _shard_cli(0, tag="allcontam", cfg=cfg)
    assert rc == 0, out[-3000:]
    z, prov = _load_out(look, 0)
    assert prov["wells_without_windows"] == [w_all], prov["wells_without_windows"]
    assert w_all in prov["wells"] and not np.any(z["cand_well"] == w_all)
    assert ("well %d: every window contaminated" % w_all) in out, out[-2000:]
    assert prov["n_c"] == base["cand_well"].size - 2 * K
    keep = np.flatnonzero(base["cand_well"] != w_all)
    for key in ("cand_well", "cand_win", "cand_draw", "cand_rank", "cand_u", "cand_joint",
                "cand_nwin"):
        assert_array_equal(z[key], base[key][keep], err_msg=key)
    F = _fixture()
    for tag, over, shard, needle in (("noshard", {"n_shards": 13}, "12", "has no well"),
                                     ("nobank", {"bank": "nope"}, "0", "is not one of")):
        d = _tmpdir(tag)
        lk = _look_config(d, **over)
        rc, out = _cli("--config", F["cfg_rec"], "--eval-config", F["ecfg_rec"],
                       "--look-config", lk, "--shard", shard)
        assert rc == 3 and "REFUSE: " in out and needle in out, (tag, rc, out[-1500:])
        assert "LOOK SAMPLE OK" not in out and _files_under(os.path.join(d, "out")) == [], tag
    print("[edge] well %d all contaminated: no candidate, listed and logged; a shard without a "
          "well and a foreign bank refuse (exit 3, nothing written)" % w_all)


def test_zz_fixture_untouched():
    """The fixture tree (shared with other processes) is not written."""
    F = _fixture()
    after = _snapshot(F["root"])
    before = _SNAP["before"]
    changed = sorted(k for k in set(before) | set(after) if before.get(k) != after.get(k))
    assert not changed, changed[:20]
    print("[fixture] %d file(s) of %s unchanged" % (len(after), F["root"]))


# ---------------------------------------------------------------- runner ---

def _environment():
    parts = [f"python {platform.python_version()}"]
    for package in REPORT_PACKAGES:
        try:
            parts.append(f"{package} {importlib.metadata.version(package)}")
        except importlib.metadata.PackageNotFoundError:
            parts.append(f"{package} (not installed)")
    parts.append(platform.platform())
    parts.append(f"seed {SEED}")
    return " | ".join(parts)


def main():
    checks = [(name, obj) for name, obj in globals().items()
              if name.startswith("test_") and callable(obj)]
    print(f"== {Path(__file__).name}")
    print(_environment())

    results = []
    for name, func in checks:
        start = time.perf_counter()
        try:
            func()
            status, detail = "PASS", ""
        except unittest.SkipTest as exc:
            status, detail = "SKIP", str(exc)
        except NotImplementedError as exc:
            status, detail = "TODO", str(exc)
        except AssertionError as exc:
            status, detail = "FAIL", str(exc)
        except Exception:  # unexpected errors are reported, never hidden
            status, detail = "ERROR", traceback.format_exc()
        results.append((name, status, time.perf_counter() - start, detail))
    _cleanup_tmp()

    width = max([len(name) for name, _, _, _ in results] + [4])
    for name, status, seconds, detail in results:
        lines = detail.strip().splitlines()
        headline = lines[0] if lines else ""
        print(f"{status:<5}  {name:<{width}}  {seconds:8.3f}s  {headline}".rstrip())

    for name, status, _seconds, detail in results:
        if status in ("FAIL", "ERROR"):
            print(f"\n---- {status}: {name}\n{detail.strip()}")

    counts = {s: sum(1 for r in results if r[1] == s)
              for s in ("PASS", "FAIL", "ERROR", "TODO", "SKIP")}
    print("\n-- " + ", ".join(f"{n} {s.lower()}" for s, n in counts.items()))
    for path in _SAVED_ARTIFACTS:
        print(f"-- arrays from a failed comparison: {path}")
    failed = counts["FAIL"] + counts["ERROR"] + counts["TODO"]
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
