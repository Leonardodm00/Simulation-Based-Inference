"""Smoke test for look_hier_terms -- Block L4 in specs/LINDDUP_FIRST_LOOK.md
sec. 7 (D-266): the terms T[c, i] = log q_E(u_c | x_i) of one top-level node,
on rec_fixture's recorded configuration (cfg_rec, ecfg_rec), ensemble
S-A1:A1 (M = 2), its bank `real` (24 windows, 12 wells of 2 windows, 3
classes, W = 128, p = 10), after L1 (look_sample) has run there with n_post
20, K 3, n_shards 2; the look config written here carries a `hier` block of
two levels, well by [well] and group by [cls], K_h 2.

Checks (the oracles HT1-HT7 of the Block L4 entry), strongest first
    test_known_answer          SKIP: no analytic density for a trained flow
    test_ht2_reference         HT2 brute force: T from estimator.log_prob on
                               (candidate, window) pairs one at a time
    test_convergence           SKIP: not a discretisation
    test_ht4_against_l1        HT4 K_h = K: the sum of T over a well's windows
                               is L1's cand_joint
    test_ht3_candidates        HT3 the K_h densest draws of each window, L1's
                               draws, the order row then rank
    test_ht1_contract          HT1 keys, shapes, dtypes, json keys, pass line,
                               exit 0, --list (without members or L1 files);
                               exit 2 on bad arguments
    test_ht6_determinism       HT6 the same group twice: identical arrays
    test_ht5_contaminated      HT5 a contaminated window: not in rows, no
                               candidate, the same g and labels
    test_ht7_refusals          HT7 a missing shard, a shard of another n_post,
                               g out of range, non-nested levels, the
                               own-term check (oracle_tol 1e-12; an L1
                               density moved by 0.01 nats), no hier block:
                               exit 3, REFUSE, nothing written
    test_edge_empty_group      a group whose windows are all contaminated:
                               zero-row files and the pass line
    test_zz_fixture_untouched  the fixture tree is read only (nothing changed)

Run
    REC_FIXTURE=<dir> python3 hpc/pipeline/tests/test_smoke_look_hier_terms.py
        Prints the environment and a PASS / FAIL / ERROR / TODO / SKIP table,
        then the full message of every failure. Exit code 1 if any check
        failed, errored or is still TODO. Without REC_FIXTURE the fixture
        is built first (a few minutes; rec_fixture.py); REC_KEEP=1 keeps it.
        Without the training environment (torch, sbi, zuko, skopt) every
        check that needs the fixture is a SKIP with that reason.
    REC_FIXTURE=<dir> python3 -m pytest hpc/pipeline/tests/test_smoke_look_hier_terms.py -q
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
TERMS = os.path.join(_LOOK, "look_hier_terms.py")
ENSEMBLE = "S-A1:A1"
M_FIX, P_FIX, N_BANK, N_POST, K, N_SHARDS, K_H = 2, 10, 24, 20, 3, 2, 2
LEVELS = [{"name": "well", "by": ["well"]}, {"name": "group", "by": ["cls"]}]

# Block L4's npz table: key -> (shape as a function of (n_w, n_c), dtype)
TABLE = {
    "rows": (lambda w, c: (w,), np.int64),
    "cls": (lambda w, c: (w,), np.int64),
    "donor": (lambda w, c: (w,), np.int64),
    "well": (lambda w, c: (w,), np.int64),
    "batch": (lambda w, c: (w,), np.int64),
    "subregion": (lambda w, c: (w,), np.int64),
    "window_idx": (lambda w, c: (w,), np.int64),
    "rep_group": (lambda w, c: (w,), np.int64),
    "cand_win": (lambda w, c: (c,), np.int64),
    "cand_draw": (lambda w, c: (c,), np.int64),
    "cand_rank": (lambda w, c: (c,), np.int64),
    "cand_u": (lambda w, c: (c, P_FIX), np.float32),
    "terms": (lambda w, c: (c, w), np.float32),
}
# Block L4's json keys, copied from the spec (not from the module)
JSON_KEYS = ("schema", "ensemble", "bank", "group", "n_groups", "label", "level", "cls", "K_h",
             "M", "n_post", "p", "n_w", "n_c", "n_contaminated", "own_max_abs_nats",
             "nonfinite_terms", "axes", "shards", "config", "eval_config", "look_config",
             "seconds", "ncpus")
PASS_RE = re.compile(r"^LOOK HIER TERMS OK: group (\d+)/(\d+) (\S+): (\d+) window\(s\), "
                     r"(\d+) candidate\(s\), own-term max (\S+) nats, (\S+) s$")
LIST_RE = re.compile(r"^(\d+)\t(\S+)\t(-?\d+)\t(\d+)\t(\d+)$")
RECORDING_IDS = ("cls", "donor", "well", "batch", "subregion", "window_idx", "rep_group")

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
    d = tempfile.mkdtemp(prefix="l4_%s_" % prefix)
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


def _look_config(d, out_root=None, hier=None, **over):
    """A complete look config (sec. 4's keys and sec. 7.3's hier block) in
    folder `d`, out_root `out_root` (default under `d`); `hier` replaces
    keys of the hier block, `over` keys of the top level. Returns its path."""
    h = {"levels": LEVELS, "candidates_per_window": K_H, "exclude_flagged": True,
         "eval_sim_npz": os.path.join(d, "no_eval_sim.npz"), "replay_levels": ["well", "group"],
         "replay_seeds": 1,
         "jobs": {"terms": {"ncpus": 2, "mem": "2gb", "walltime": "00:10:00"},
                  "finish": {"ncpus": 1, "mem": "1gb", "walltime": "00:10:00"}}}
    h.update(hier or {})
    cfg = {"ensemble": ENSEMBLE, "bank": None, "out_root": out_root or os.path.join(d, "out"),
           "seed": SEED, "n_post": N_POST, "batch_rows": 5, "candidates_per_window": K,
           "oracle_rows": 8, "oracle_tol": 2e-3, "sim_ref_max_rows": 12,
           "sim_ref_rows_per_network": 3, "n_shards": N_SHARDS,
           "ann": {"campaign_root": os.path.join(d, "no_campaign"), "n_iter_files": 1},
           "jobs": {"queue": "test", "sample": {"ncpus": 2, "mem": "2gb", "walltime": "00:10:00"},
                    "finish": {"ncpus": 1, "mem": "1gb", "walltime": "00:10:00"}},
           "hier": h}
    cfg.update(over)
    path = os.path.join(d, "look_config.json")
    with open(path, "w") as fh:
        json.dump(cfg, fh, indent=1)
    return path


def _cli(*argv):
    r = subprocess.run([PYTHON, TERMS] + list(argv), stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, universal_newlines=True, timeout=900)
    return r.returncode, r.stdout


def _files_under(d):
    if not os.path.isdir(d):
        return []
    return sorted(os.path.relpath(os.path.join(a, f), d) for a, _b, fs in os.walk(d) for f in fs)


def _l1(tag="base", cfg=None):
    """The out_root of L1 (look_sample.run, both shards) on the fixture's
    recorded project (or `cfg`), cached per tag: (out_root, cfg path)."""
    key = ("l1", tag)
    if key not in _RUNS:
        import look_sample
        F = _fixture()
        cfg = cfg or F["cfg_rec"]
        d = _tmpdir("l1_%s" % tag)
        look = _look_config(d)
        lines = []
        for k in range(N_SHARDS):
            look_sample.run(cfg, F["ecfg_rec"], look, k, log=lines.append)
            assert lines[-1].startswith("LOOK SAMPLE OK: shard %d/" % k), lines[-3:]
        _RUNS[key] = (os.path.join(d, "out"), cfg)
    return _RUNS[key]


def _with_samples(tag, l1_tag="base", shards=None, hier=None, **over):
    """A fresh look config whose out_root holds a copy of L1's sample files
    of `l1_tag` (the shards in `shards`, default all); returns (look path,
    out_root, cfg path)."""
    src, cfg = _l1(l1_tag)
    d = _tmpdir(tag)
    out = os.path.join(d, "out")
    os.makedirs(os.path.join(out, "samples"))
    for k in (range(N_SHARDS) if shards is None else shards):
        for ext in (".npz", ".json"):
            name = "look_sample_s%d%s" % (k, ext)
            shutil.copy2(os.path.join(src, "samples", name), os.path.join(out, "samples", name))
    return _look_config(d, out_root=out, hier=hier, **over), out, cfg


def _load_terms(look_path, g):
    import look_common as LC
    npz, js = LC.hier_terms_paths(LC.load(look_path), g)
    with np.load(npz) as z:
        arrays = dict((k, z[k]) for k in z.files)
    with open(js) as fh:
        prov = json.load(fh)
    return arrays, prov


def _l1_arrays(l1_tag="base"):
    """{bank row: (draws (n_post, p), logq_draws (n_post,))} and the
    concatenated candidate arrays of L1's shards."""
    key = ("l1arr", l1_tag)
    if key not in _RUNS:
        out, _cfg = _l1(l1_tag)
        by_row, cands = {}, []
        for k in range(N_SHARDS):
            with np.load(os.path.join(out, "samples", "look_sample_s%d.npz" % k)) as z:
                a = dict((kk, z[kk]) for kk in z.files)
            for j, r in enumerate(a["rows"]):
                by_row[int(r)] = (a["draws"][j], a["logq_draws"][j])
            cands.append(a)
        _RUNS[key] = (by_row, cands)
    return _RUNS[key]


def _groups(cfg=None):
    """(n_G, bank columns) of the fixture's bank under LEVELS."""
    import ev_rec_data
    view = _members()[0]
    rec = ev_rec_data.recording(view, "real")
    ids = dict((k, np.asarray(rec[k], dtype=np.int64)) for k in RECORDING_IDS)
    return len(np.unique(ids["cls"])), ids


def _run_group(look, cfg, g, tag):
    """(arrays, prov, lines) of look_hier_terms.run in this process, cached."""
    key = ("terms", tag, g)
    if key not in _RUNS:
        import look_hier_terms
        F = _fixture()
        lines = []
        look_hier_terms.run(cfg, F["ecfg_rec"], look, g, log=lines.append)
        a, p = _load_terms(look, g)
        _RUNS[key] = (a, p, lines)
    return _RUNS[key]


def _base_groups():
    """{g: (arrays, prov, lines)} of every group of the base run (K_h 2)."""
    if "base_groups" not in _RUNS:
        look, _out, cfg = _with_samples("base_terms")
        n_G, _ids = _groups()
        _RUNS["base_groups"] = (look, dict((g, _run_group(look, cfg, g, "base"))
                                           for g in range(n_G)))
    return _RUNS["base_groups"]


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


def _rank_finite_last(lq, k):
    """The first k draw indices of one window by a plain Python rule: the
    finite values in decreasing order (ties to the lower index), then the
    non-finite ones by increasing index (L1's order, amendment 3)."""
    fin = [j for j, v in enumerate(lq) if math.isfinite(v)]
    non = [j for j, v in enumerate(lq) if not math.isfinite(v)]
    return (sorted(fin, key=lambda j: (-lq[j], j)) + non)[:k]


def _contaminated_copy(tag, bank_rows):
    """A copy of the fixture's banks (rec_fixture.boundary_copy, no theta
    edited) with the real bank's windows `bank_rows` marked contaminated;
    returns the copy's recorded configuration path."""
    d = _tmpdir(tag)
    cfg = rec_fixture.boundary_copy(d, [])
    with open(cfg) as fh:
        banks = json.load(fh)["paths"]["banks_root"]
    shards = sorted(Path(banks, "synth_real").glob("shard_*.npz"))
    assert len(shards) == 1, shards
    with np.load(shards[0]) as zz:
        arrays = dict((k, zz[k]) for k in zz.files)
    assert not np.any(arrays["contaminated"])
    con = arrays["contaminated"].copy()
    con[bank_rows] = True
    arrays["contaminated"] = con
    np.savez(str(shards[0]), **arrays)
    return cfg


# ---------------------------------------------------------------- checks ---

def test_known_answer():
    raise unittest.SkipTest("no analytic density for a trained flow; HT2's brute force against "
                            "sbi's estimator.log_prob is the strongest oracle here")


def test_ht2_reference():
    """HT2: for one group, every T[c, i] recomputed from each member's
    estimator.log_prob on the (candidate, window) pair alone, then
    logsumexp - log M, equals `terms` within 1e-4 nats."""
    _look, groups = _base_groups()
    z, prov, _lines = groups[0]
    _view, _index, models, xbank = _members()
    n_c, n_w = z["terms"].shape
    assert n_c > 0 and n_w > 1, (n_c, n_w)
    brute = np.empty((n_c, n_w))
    for c in range(n_c):
        for i in range(n_w):
            brute[c, i] = _mix(_pair_logq(models, z["cand_u"][c], xbank[z["rows"][i]]))
    # 1e-4 nats (the spec's): float32 networks on one pair against the module's
    # broadcast (B, n_c) batches, then float32 storage of values of order 10
    check_close("ht2_terms", z["terms"].astype(np.float64), brute, rtol=0.0, atol=1e-4)
    d = float(np.max(np.abs(z["terms"] - brute)))
    print("[ht2] group 0 (%s): %d candidate(s) x %d window(s) x %d member(s), max |terms - "
          "brute| %.2g nats" % (prov["label"], n_c, n_w, len(models), d))


def test_convergence():
    raise unittest.SkipTest("not a discretisation: no step size to refine")


def test_ht4_against_l1():
    """HT4: with K_h = K, for every well of the group and every candidate of
    that well, the sum of `terms` over the well's windows equals L1's
    cand_joint within 1e-4 nats per window."""
    look, _out, cfg = _with_samples("ht4", hier={"candidates_per_window": K})
    _by_row, cands = _l1_arrays()
    n_G, _ids = _groups()
    worst, n_checked = 0.0, 0
    for g in range(n_G):
        z, prov, _l = _run_group(look, cfg, g, "ht4")
        assert prov["K_h"] == K
        for w in np.unique(z["well"]):
            wins = np.flatnonzero(z["well"] == w)
            sel = np.flatnonzero(np.isin(z["cand_win"], wins))
            a = [c for c in cands if np.any(c["cand_well"] == w)]
            assert len(a) == 1, w
            a = a[0]
            lsel = np.flatnonzero(a["cand_well"] == w)
            # the same candidates, in the same order (window in bank order, then rank)
            assert_array_equal(z["cand_u"][sel], a["cand_u"][lsel])
            assert_array_equal(z["rows"][z["cand_win"][sel]], a["rows"][a["cand_win"][lsel]])
            assert np.all(a["cand_nwin"][lsel] == wins.size)
            s = np.sum(z["terms"][np.ix_(sel, wins)].astype(np.float64), axis=1)
            # 1e-4 nats per window (the spec's): float32 storage of each term
            check_close("ht4_well_%d" % w, s, a["cand_joint"][lsel], rtol=0.0,
                        atol=1e-4 * wins.size)
            worst = max(worst, float(np.max(np.abs(s - a["cand_joint"][lsel]))))
            n_checked += sel.size
    print("[ht4] K_h = K = %d: %d candidate(s) over %d group(s), max |sum of terms - cand_joint| "
          "%.2g nats" % (K, n_checked, n_G, worst))


def test_ht3_candidates():
    """HT3: per window, the K_h draws with the highest logq_draws (L1's
    order: ties to the lower draw index, non-finite last); cand_u equals
    L1's draws[window, cand_draw]; ordered by bank row, then rank."""
    _look, groups = _base_groups()
    by_row, _c = _l1_arrays()
    n_c_all = 0
    for g, (z, _prov, _lines) in groups.items():
        exp_win, exp_draw = [], []
        for i, r in enumerate(z["rows"]):
            draws, lq = by_row[int(r)]
            order = _rank_finite_last([float(v) for v in lq], K_H)
            exp_win += [i] * K_H
            exp_draw += order
            sel = np.flatnonzero(z["cand_win"] == i)
            assert_array_equal(z["cand_u"][sel], draws[z["cand_draw"][sel]])
        assert_array_equal(z["cand_win"], np.array(exp_win, dtype=np.int64))
        assert_array_equal(z["cand_draw"], np.array(exp_draw, dtype=np.int64))
        assert_array_equal(z["cand_rank"], np.tile(np.arange(K_H), z["rows"].size))
        key = np.lexsort((z["cand_rank"], z["rows"][z["cand_win"]]))
        assert_array_equal(key, np.arange(key.size))
        n_c_all += z["cand_win"].size
    print("[ht3] %d group(s), %d candidate(s): the %d densest draws of each window, L1's draws, "
          "ordered by row then rank" % (len(groups), n_c_all, K_H))


def test_ht1_contract():
    """HT1: every key, shape and dtype; the json keys; the pass line; exit 0
    (the command line, every group); --list (no member, no L1 file needed)
    against the bank; exit 2 on bad arguments, nothing written."""
    import look_common as LC
    F = _fixture()
    look, out, cfg = _with_samples("ht1")
    n_G, ids = _groups()
    base_look, groups = _base_groups()
    seen = np.zeros(N_BANK, dtype=bool)
    for g in range(n_G):
        rc, text = _cli("--config", cfg, "--eval-config", F["ecfg_rec"], "--look-config", look,
                        "--group", str(g))
        assert rc == 0, text[-3000:]
        z, prov = _load_terms(look, g)
        assert set(z) == set(TABLE), sorted(set(z) ^ set(TABLE))
        n_w, n_c = z["rows"].size, z["cand_win"].size
        for key, (shape, dt) in TABLE.items():
            assert z[key].shape == shape(n_w, n_c), (g, key, z[key].shape)
            assert z[key].dtype == dt, (g, key, z[key].dtype)
        assert n_c == n_w * K_H
        assert np.all(np.diff(z["rows"]) > 0)
        cls_g = sorted(np.unique(ids["cls"]))[g]
        want_rows = np.flatnonzero(ids["cls"] == cls_g)
        assert_array_equal(z["rows"], want_rows)              # no window contaminated here
        for k in RECORDING_IDS:
            assert_array_equal(z[k], ids[k][z["rows"]], err_msg=k)
        assert np.all((z["cand_u"] >= 0.0) & (z["cand_u"] <= 1.0))
        assert np.all((z["cand_win"] >= 0) & (z["cand_win"] < n_w))
        seen[z["rows"]] = True
        assert set(prov) == set(JSON_KEYS), sorted(set(prov) ^ set(JSON_KEYS))
        assert prov["schema"] == "linddup_look_hier_terms/1"
        assert (prov["ensemble"], prov["bank"], prov["group"], prov["n_groups"]) == \
            (ENSEMBLE, "real", g, n_G), prov
        assert (prov["label"], prov["level"], prov["cls"]) == ("cls=%d" % cls_g, "group", cls_g)
        assert (prov["K_h"], prov["M"], prov["n_post"], prov["p"]) == (K_H, M_FIX, N_POST, P_FIX)
        assert (prov["n_w"], prov["n_c"], prov["n_contaminated"]) == (n_w, n_c, 0)
        assert prov["nonfinite_terms"] == int(np.sum(~np.isfinite(z["terms"])))
        assert prov["own_max_abs_nats"] is not None and 0.0 <= prov["own_max_abs_nats"] <= 2e-3
        assert prov["axes"]["names"] == ["phi%d" % i for i in range(P_FIX)], prov["axes"]
        assert prov["shards"] and all(set(s) >= {"npz", "npz_sha256", "json", "json_sha256"}
                                      for s in prov["shards"])
        of = LC.shard_of_wells(ids["well"], N_SHARDS)
        assert [s["shard"] for s in prov["shards"]] == sorted(set(of[int(w)] for w in z["well"]))
        lines = [l for l in text.splitlines() if l.startswith("LOOK HIER TERMS OK: ")]
        assert len(lines) == 1 and lines[0] == text.splitlines()[-1], text[-2000:]
        m = PASS_RE.match(lines[0])
        assert m, lines[0]
        assert [int(v) for v in m.groups()[:2]] == [g, n_G] and m.group(3) == prov["label"]
        assert [int(v) for v in m.groups()[3:5]] == [n_w, n_c]
        # the command line and run() in this process give the same arrays
        zb = groups[g][0]
        for key in TABLE:
            assert np.array_equal(z[key], zb[key]), (g, key)
    assert np.all(seen), "the groups do not cover the bank"
    assert not any(f.endswith(".tmp") or ".tmp." in f for f in _files_under(out)), \
        _files_under(out)
    # --list: on a look config whose out_root holds nothing (no L1 file)
    d = _tmpdir("list")
    lk = _look_config(d)
    rc, text = _cli("--config", cfg, "--eval-config", F["ecfg_rec"], "--look-config", lk, "--list")
    assert rc == 0, text[-2000:]
    rows = [LIST_RE.match(l) for l in text.splitlines() if LIST_RE.match(l)]
    assert len(rows) == n_G, text
    for g, m in enumerate(rows):
        cls_g = sorted(np.unique(ids["cls"]))[g]
        nwin = int(np.sum(ids["cls"] == cls_g))
        assert m.groups() == (str(g), "cls=%d" % cls_g, str(cls_g), str(nwin), str(nwin)), \
            m.groups()
    assert text.splitlines()[-1] == "LOOK HIER LIST OK: %d group(s)" % n_G, text[-500:]
    assert _files_under(os.path.join(d, "out")) == [], _files_under(os.path.join(d, "out"))
    # exit 2: neither --group nor --list, both, a non-integer group; nothing written
    for argv in ([], ["--list", "--group", "0"], ["--group", "x"]):
        rc, text = _cli("--config", cfg, "--eval-config", F["ecfg_rec"], "--look-config", lk,
                        *argv)
        assert rc == 2 and "LOOK HIER" not in text, (argv, rc, text[-800:])
    assert _files_under(os.path.join(d, "out")) == []
    print("[ht1] %d group(s) by the command line: %d npz keys, %d json keys, pass line, exit 0; "
          "--list %d line(s) without L1 files; bad arguments exit 2"
          % (n_G, len(TABLE), len(JSON_KEYS), n_G))


def test_ht6_determinism():
    """HT6: the same group twice (two out_roots holding the same L1 files)
    gives identical arrays and the same json but for seconds and paths."""
    _look, groups = _base_groups()
    a, pa, _la = groups[1]
    look, _out, cfg = _with_samples("again")
    b, pb, lines = _run_group(look, cfg, 1, "again")
    assert lines[-1].startswith("LOOK HIER TERMS OK: group 1/"), lines[-3:]
    assert set(a) == set(b)
    for key in a:
        assert a[key].dtype == b[key].dtype and np.array_equal(a[key], b[key]), key
    skip = ("seconds", "look_config", "shards")
    assert dict((k, v) for k, v in pa.items() if k not in skip) == \
        dict((k, v) for k, v in pb.items() if k not in skip)
    assert [s["npz_sha256"] for s in pa["shards"]] == [s["npz_sha256"] for s in pb["shards"]]
    print("[ht6] group 1 twice: %d arrays identical, json identical but seconds and paths"
          % len(a))


def test_ht5_contaminated():
    """HT5: on a copy of the bank with one window marked contaminated (L1
    rerun there), that window is not in `rows`, gives no candidate, and g
    and the labels are the same as without it; the other windows' candidates
    and their terms are the base run's."""
    F = _fixture()
    base_look, groups = _base_groups()
    z0, p0, _l = groups[0]
    i_bad = int(z0["rows"][1])
    cfg = _contaminated_copy("contam", [i_bad])
    _l1("contam", cfg)
    look, _out, _cfg = _with_samples("ht5", l1_tag="contam")
    n_G, ids = _groups()
    for g in range(n_G):
        z, prov, _lines = _run_group(look, cfg, g, "ht5")
        zb, pb, _lb = groups[g]
        assert (prov["group"], prov["label"], prov["cls"], prov["n_groups"]) == \
            (pb["group"], pb["label"], pb["cls"], pb["n_groups"]), (prov, pb)
        if g != 0:
            for key in TABLE:
                assert np.array_equal(z[key], zb[key]), (g, key)
            assert prov["n_contaminated"] == 0
            continue
        assert i_bad not in set(int(r) for r in z["rows"])
        assert_array_equal(z["rows"], zb["rows"][zb["rows"] != i_bad])
        assert prov["n_contaminated"] == 1 and prov["n_w"] == pb["n_w"] - 1
        assert prov["n_c"] == pb["n_c"] - K_H
        assert not np.any(z["rows"][z["cand_win"]] == i_bad)
        # the remaining windows: the same candidates (L1's sampling does not
        # depend on the flag) and the same terms on the kept windows
        keep_c = np.flatnonzero(zb["rows"][zb["cand_win"]] != i_bad)
        keep_w = np.flatnonzero(zb["rows"] != i_bad)
        assert_array_equal(z["cand_u"], zb["cand_u"][keep_c])
        assert_array_equal(z["cand_draw"], zb["cand_draw"][keep_c])
        # 1e-4 nats (HT2's): the windows' batches of batch_rows differ by one
        # window, so the float32 networks run on batches of another shape
        check_close("ht5_terms_kept", z["terms"], zb["terms"][np.ix_(keep_c, keep_w)],
                    rtol=0.0, atol=1e-4)
    # --list on the copy: the same g and labels, one window fewer not contaminated
    rc, text = _cli("--config", cfg, "--eval-config", F["ecfg_rec"], "--look-config", look,
                    "--list")
    rc0, text0 = _cli("--config", F["cfg_rec"], "--eval-config", F["ecfg_rec"], "--look-config",
                      look, "--list")
    assert rc == 0 and rc0 == 0, (text[-800:], text0[-800:])
    a = [LIST_RE.match(l).groups() for l in text.splitlines() if LIST_RE.match(l)]
    b = [LIST_RE.match(l).groups() for l in text0.splitlines() if LIST_RE.match(l)]
    assert [r[:4] for r in a] == [r[:4] for r in b], (a, b)
    assert int(a[0][4]) == int(b[0][4]) - 1 and [r[4] for r in a[1:]] == [r[4] for r in b[1:]]
    print("[ht5] row %d contaminated: not in rows, no candidate, the same g and labels; the "
          "other windows' candidates and terms unchanged" % i_bad)


def _refuses(tag, argv_tail, look, cfg, out, needle):
    F = _fixture()
    rc, text = _cli("--config", cfg, "--eval-config", F["ecfg_rec"], "--look-config", look,
                    *argv_tail)
    assert rc == 3, (tag, rc, text[-2000:])
    lines = [l for l in text.splitlines() if l.startswith("REFUSE: ")]
    assert lines and needle in lines[0], (tag, needle, text[-2000:])
    assert "LOOK HIER TERMS OK" not in text, tag
    assert not os.path.isdir(os.path.join(out, "hier")) or \
        _files_under(os.path.join(out, "hier")) == [], (tag, _files_under(out))
    return lines[0]


def test_ht7_refusals():
    """HT7: a missing shard; a shard of another n_post; g out of range;
    non-nested levels; the own-term check (oracle_tol 1e-12, see (e), and
    an L1 density moved by 0.01 nats); no hier block -- each exits 3 with
    REFUSE, nothing written."""
    import look_common as LC
    n_G, ids = _groups()
    of = LC.shard_of_wells(ids["well"], N_SHARDS)
    cls0 = sorted(np.unique(ids["cls"]))[0]
    need = sorted(set(of[int(w)] for w in ids["well"][ids["cls"] == cls0]))
    got = []
    # (a) a missing shard: the out_root lacks a shard group 0 needs
    look, out, cfg = _with_samples("miss", shards=[k for k in range(N_SHARDS) if k != need[-1]])
    got.append(_refuses("missing", ["--group", "0"], look, cfg, out,
                        "shard %d is missing" % need[-1]))
    # (b) a shard of another n_post (its json edited)
    look, out, cfg = _with_samples("npost")
    js = os.path.join(out, "samples", "look_sample_s%d.json" % need[0])
    with open(js) as fh:
        sj = json.load(fh)
    sj["n_post"] = N_POST * 2
    with open(js, "w") as fh:
        json.dump(sj, fh)
    got.append(_refuses("n_post", ["--group", "0"], look, cfg, out, "n_post"))
    # (c) g out of range
    look, out, cfg = _with_samples("range")
    got.append(_refuses("range", ["--group", str(n_G)], look, cfg, out, "outside 0..%d" % (n_G - 1)))
    got.append(_refuses("negative", ["--group", "-1"], look, cfg, out, "outside"))
    # (d) non-nested levels (coarse before fine), for --group and --list
    look, out, cfg = _with_samples("nest", hier={"levels": [LEVELS[1], LEVELS[0]],
                                                 "replay_levels": ["well"]})
    got.append(_refuses("nested", ["--group", "0"], look, cfg, out, "not nested"))
    got.append(_refuses("nested_list", ["--list"], look, cfg, out, "not nested"))
    # (e) oracle_tol 1e-12: the own-term check. On this fixture T[c, own window]
    # reproduces L1's logq_draws bit for bit (the same members, the same window
    # batches), so the largest difference is 0 and 1e-12 has nothing to refuse:
    # the run must then pass with own_max_abs_nats exactly 0 (a refusal is also
    # accepted, on a platform where the batches round differently). The check
    # itself is exercised by (e2): one L1 logq_draws value of a candidate moved
    # by 0.01 nats, above the default oracle_tol 2e-3, must refuse.
    F = _fixture()
    look, out, cfg = _with_samples("own", oracle_tol=1e-12)
    rc, text = _cli("--config", cfg, "--eval-config", F["ecfg_rec"], "--look-config", look,
                    "--group", "0")
    if rc == 0:
        _z, prov = _load_terms(look, 0)
        assert prov["own_max_abs_nats"] == 0.0, prov["own_max_abs_nats"]
        got.append("(oracle_tol 1e-12: no refusal, own-term max exactly 0 nats on this fixture)")
    else:
        got.append(_refuses("own", ["--group", "0"], look, cfg, out, "own-term"))
    look, out, cfg = _with_samples("own2")
    r0 = int(np.flatnonzero(ids["cls"] == cls0)[0])
    k0 = of[int(ids["well"][r0])]
    npz = os.path.join(out, "samples", "look_sample_s%d.npz" % k0)
    with np.load(npz) as zz:
        arr = dict((kk, zz[kk]) for kk in zz.files)
    j0 = int(np.flatnonzero(arr["rows"] == r0)[0])
    lq = arr["logq_draws"].copy()
    top = int(np.argmax(np.where(np.isfinite(lq[j0]), lq[j0], -np.inf)))
    lq[j0, top] += np.float32(0.01)                   # stays the window's first rank
    arr["logq_draws"] = lq
    with open(npz, "wb") as fh:
        np.savez(fh, **arr)
    got.append(_refuses("own2", ["--group", "0"], look, cfg, out, "own-term"))
    # (f) a look config without a hier block
    look, out, cfg = _with_samples("nohier")
    with open(look) as fh:
        lc = json.load(fh)
    del lc["hier"]
    with open(look, "w") as fh:
        json.dump(lc, fh)
    got.append(_refuses("nohier", ["--group", "0"], look, cfg, out, "no hier block"))
    print("[ht7] %d refusal(s), exit 3, nothing written:\n  %s"
          % (len(got), "\n  ".join(l[:120] for l in got)))


def test_edge_empty_group():
    """A group whose windows are all contaminated (A_G empty): the files are
    written with zero rows and the pass line."""
    n_G, ids = _groups()
    cls2 = sorted(np.unique(ids["cls"]))[n_G - 1]
    bad = [int(r) for r in np.flatnonzero(ids["cls"] == cls2)]
    cfg = _contaminated_copy("allcontam", bad)
    _l1("allcontam", cfg)
    look, _out, _cfg = _with_samples("empty", l1_tag="allcontam")
    z, prov, lines = _run_group(look, cfg, n_G - 1, "empty")
    m = PASS_RE.match(lines[-1])
    assert m and int(m.group(4)) == 0 and int(m.group(5)) == 0, lines[-1]
    assert (prov["n_w"], prov["n_c"], prov["n_contaminated"]) == (0, 0, len(bad))
    assert prov["own_max_abs_nats"] is None and prov["nonfinite_terms"] == 0
    for key, (shape, dt) in TABLE.items():
        assert z[key].shape == shape(0, 0) and z[key].dtype == dt, (key, z[key].shape)
    print("[edge] group %d (%d windows, all contaminated): zero-row files, %s"
          % (n_G - 1, len(bad), lines[-1]))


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
