"""Smoke test for wt_bank -- Block W3 in specs/LINDDUP_WINDOW_TEST.md (D-257):
the window test's banks, built from a synthetic cohort written to a
temporary folder (5 wells on an 8x8 grid, 12 s of 1 kHz rasters in a
non-default file pattern, a cohort manifest written by the extractor's own
write_manifest, a cohort map with one excluded well, a recordings map, a base
pipeline config and a base look config).

W1 and W2 are replaced by contract-conforming fakes defined here and
injected (wt_patches.select_patches, wt_pool.patch_windows); the build runs
in process (ncpus 1) so the fakes apply. test_integration_real runs the real
W1 and W2 and is skipped while W2 raises NotImplementedError.

Checks (the oracles (a)-(g) of the spec's Block W3 entry)
    test_known_answer   the ids of every included well, by hand
    test_reference      the ids equal bank_real.build_real's on the cohort
                        (oracle b); the x of a row equals W2 run directly on
                        the patch's spike times, read back from the raw
                        files (oracle c)
    test_convergence    skipped: not a discretisation
    test_invariants     row order, scaled variants exactly scale * R, one set
                        of ids for every variant, the symlink, the
                        configs differ from the base only in their keys
                        (oracle e)
    test_contract       the shard reads back through latent_bank.read_shard
                        and concat_shards; arm R, keys, dtypes (oracle a)
    test_determinism    a process pool (ncpus 2) gives the serial build's
                        bytes
    test_edge_cases     refusals (oracle f), --check-against (oracle d), a
                        well without patch, an excluded well, main's exit
                        codes, --submit --dry-run (oracle g), an
                        extractor older than Block 12 refused (h)
    test_integration_real   real W1 and W2 (skipped until W2 is merged)

Run (from the checkout root)
    WT_SBIX_DIR=/path/to/Sbi-extractor python3 hpc/pipeline/tests/test_smoke_wt_bank.py
    WT_SBIX_DIR=... python3 -m pytest hpc/pipeline/tests/test_smoke_wt_bank.py -q

Pure ASCII, LF only.
"""
from __future__ import annotations

import importlib.metadata
import platform
import re
import sys
import time
import traceback
import unittest
from pathlib import Path

import numpy as np
from numpy.testing import assert_allclose, assert_array_equal  # noqa: F401

import contextlib
import copy
import csv
import io
import json
import multiprocessing
import os
import shutil
import subprocess
import tempfile
import types

import scipy.io as sio

HERE_T = os.path.dirname(os.path.abspath(__file__))
WT_DIR = os.path.abspath(os.path.join(HERE_T, "..", "projects", "linddup", "window_test"))
sys.path.insert(0, WT_DIR)
os.environ.setdefault("WT_SBIX_DIR", "/home/claude/sbix_rap")
import wt_common as WC  # noqa: E402
import wt_patches as WP  # noqa: E402
import wt_pool as WPOOL  # noqa: E402
import wt_bank as WB  # noqa: E402

WC.use_extractor()
WC.use_sbi()
import cohort_manifest as CM  # noqa: E402
import bank_export as EXP  # noqa: E402
import latent_bank as LB  # noqa: E402

SEED = 12345  # EDIT if SPEC.md fixes a seed
REPORT_PACKAGES = ("numpy", "scipy")  # EDIT: packages whose versions matter
ARTIFACT_DIR = Path(__file__).resolve().parent / "artifacts"
_SAVED_ARTIFACTS = []  # files written by check_close during this run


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


def observed_order(h, err):
    """Least-squares slope p of log e(h) = log C + p * log h.

    h: step sizes (any order); err: positive errors e(h) at those steps.
    """
    h = np.asarray(h, dtype=float)
    err = np.asarray(err, dtype=float)
    if np.any(err <= 0.0):
        raise ValueError("observed_order needs strictly positive errors")
    slope, _intercept = np.polyfit(np.log(h), np.log(err), 1)
    return float(slope)


# ------------------------------------------------------------- fixture ---

GRID, FS, N_SAMPLES, DT, SIGMA, T_WIN = 8, 1000.0, 12000, 0.02, 0.04, 2.0
W_BINS = 100
PATTERN = r"^unit_(\d+)\.mat$"                 # a non-default file name, via source_format
CLASSES = ["control", "dup"]
# (culture, out_dir, donor, rep_group, include, electrodes missing, n_files)
WELLS = [("cA1", "control/RootA/ptrain_A1", "dA", "g1", "yes", (), 64),
         ("cB1", "control/RootB/ptrain_B1", "dA", "g1", "yes", (), 64),
         ("dC1", "dup/RootA/ptrain_C1", "dB", "g2", "yes", (60, 61, 62, 63), 60),
         ("dD1", "dup/RootB/ptrain_D1", "dC", "g3", "yes", (0, 3, 24), 61),   # no 3x3 block
         ("dE1", "dup/RootB/ptrain_E1", "dD", "g4", "no", (), 64)]
BLOCKS = ((0, 0), (0, 3), (3, 0))              # the fake W1's blocks (r, c)

_CTX = {}
_FAKES = {}


def _write_well(folder, rng, missing, silent_after_s=None, silent_ids=()):
    os.makedirs(folder, exist_ok=True)
    for k in range(GRID * GRID):
        if k in missing:
            continue
        n = rng.poisson(rng.uniform(2.0, 8.0) * N_SAMPLES / FS)
        s = np.sort(rng.choice(N_SAMPLES, size=n, replace=False))
        if silent_after_s is not None and k in silent_ids:
            s = s[s < int(silent_after_s * FS)]
        raster = np.zeros((N_SAMPLES, 1), dtype=np.uint8)
        raster[s, 0] = 1
        sio.savemat(os.path.join(folder, "unit_%d.mat" % k), {"ptrain": raster})


def make_cohort(root):
    """The synthetic cohort under root; returns the context dict."""
    rng = make_rng()
    raw_root = os.path.join(root, "raw")
    extract_root = os.path.join(root, "extracted_v2")
    os.makedirs(extract_root)
    rmap_rows = []
    block0 = [r * GRID + c for r in range(3) for c in range(3)]
    for wi, (cult, out_dir, _d, _g, inc, missing, nfiles) in enumerate(WELLS):
        raw_rel = "recordings/%s" % cult
        # well 1's first block goes silent after 10 s: its last window is dropped
        _write_well(os.path.join(raw_root, raw_rel), rng, missing,
                    10.0 if wi == 1 else None, block0)
        if inc == "yes":
            rmap_rows.append(("w%d" % wi, "extracted_v2/" + out_dir, raw_rel, nfiles))
    with open(os.path.join(root, "recordings_map.csv"), "w", newline="") as fh:
        wr = csv.writer(fh, lineterminator="\n")
        wr.writerow(("well_id", "extracted_path", "raw_path_new", "n_electrode_files"))
        wr.writerows(rmap_rows)
    with open(os.path.join(root, "cohort_map.csv"), "w", newline="") as fh:
        wr = csv.writer(fh, lineterminator="\n")
        wr.writerow(("out_dir", "donor", "rep_group", "include"))
        for _c, out_dir, d, g, inc, _m, _n in WELLS:
            wr.writerow((out_dir, d, g, inc))
    doc = {"manifest_version": CM.MANIFEST_VERSION, "extract_root": extract_root,
           "preprocessing": {"fs_raw": FS, "index_base": 0, "grid_width": GRID, "n_subsets": 1,
                             "electrodes_per_subset": 9, "mfr_threshold": 0.5, "w_size": DT,
                             "gaussian_window": SIGMA},
           "source_format": {"ptrain_format": "raster", "ptrain_varname": "ptrain",
                             "ptrain_name_pattern": PATTERN},
           "classes": CLASSES, "n_subsets_per_well": 1, "n_wells": len(WELLS),
           "wells": [{"culture": w[0], "out_dir": w[1], "T_rec": N_SAMPLES / FS} for w in WELLS]}
    man_path = os.path.join(extract_root, "cohort_manifest.json")
    digest = CM.write_manifest(doc, man_path)
    banks_base = os.path.join(root, "banks_base")
    os.makedirs(os.path.join(banks_base, "linddup_sim"))
    base = {"_comment": "a base pipeline config", "paths": {
        "sbix_dir": os.environ["WT_SBIX_DIR"], "banks_root": banks_base,
        "work_root": os.path.join(root, "work")}, "envs": {"extract": "sbi_export",
                                                            "train": "sbi_env"},
        "real": {"extract_root": extract_root, "cohort_map": os.path.join(root, "cohort_map.csv")},
        "bank": {"t_win_s": T_WIN, "n_e": 9, "floor_hz": 0.1}}
    base_path = os.path.join(root, "linddup.json")
    base_look = {"ensemble": "A1:A1", "out_root": "/somewhere/first_look", "n_shards": 5,
                 "jobs": {"queue": "intel"}}
    look_path = os.path.join(root, "look_config.json")
    for p, d in ((base_path, base), (look_path, base_look)):
        with open(p, "w") as fh:
            json.dump(d, fh, indent=2)
    with open(os.path.join(WT_DIR, "wt_config.json")) as fh:
        cfg = json.load(fh)
    cfg["region_rule"] = "square"  # the fakes select squares; near_similar's text checked below
    cfg.update({"base_pipeline_config": base_path, "base_look_config": look_path,
                "raw_root": raw_root, "recordings_map": os.path.join(root, "recordings_map.csv"),
                "manifest_sha256_prefix": digest[:16], "out_root": os.path.join(root, "out")})
    return {"root": root, "cfg": cfg, "digest": digest, "base": base, "base_look": base_look,
            "man_path": man_path, "base_path": base_path, "look_path": look_path,
            "raw_root": raw_root, "extract_root": extract_root, "banks_base": banks_base}


def wt_for(ctx, tag, **over):
    """A loaded wt dict writing to a fresh out_root; returns (wt, config path)."""
    cfg = dict(ctx["cfg"])
    cfg["out_root"] = os.path.join(ctx["root"], "out_" + tag)
    cfg.update(over)
    path = os.path.join(ctx["root"], "wt_%s.json" % tag)
    with open(path, "w") as fh:
        json.dump(cfg, fh)
    return WC.load(path), path


# ---- the fakes: contract-conforming stand-ins for W1 and W2 ----

def fake_select_patches(ids, rows, cols, mfr, lo, hi, n_patches=3, side=3, **kw):
    sel = []
    for (r, c) in BLOCKS[:n_patches]:
        mem = [i for i in range(len(ids))
               if r <= rows[i] < r + side and c <= cols[i] < c + side]
        if len(mem) != side * side:
            continue
        mem = sorted(mem, key=lambda i: (rows[i], cols[i]))
        m = mfr[mem]
        sel.append(WP.Selected(len(sel), r, c, mem, [int(ids[i]) for i in mem],
                               float(np.std(np.log(m))), float(np.median(m))))
    info = {"n_valid": int(len(ids)), "well_median_mfr": float(np.median(mfr)),
            "n_candidates": len(BLOCKS), "n_eligible": len(BLOCKS), "n_selected": len(sel)}
    return sel, info


def fake_patch_windows(spike_times, T_rec, w_size, gaussian_window, W, variants):
    K = int(T_rec / w_size)
    counts = np.zeros((len(spike_times), K))
    for e, t in enumerate(spike_times):
        b = np.minimum((np.asarray(t) / w_size).astype(np.int64), K - 1)
        np.add.at(counts[e], b, 1.0)
    starts = [j * W for j in range((K - W) // W + 1)] if K >= W else []
    mbar, nf = [], []
    for s in starts:
        c = counts[:, s:s + W].sum(axis=1)
        fired = c > 0
        nf.append(int(fired.sum()))
        mbar.append(float(c[fired].mean() / W) if fired.any() else 0.0)
    info = {"start": np.asarray(starts, dtype=np.int64), "mbar": np.asarray(mbar, dtype=float),
            "n_fired": np.asarray(nf, dtype=np.int64),
            "kept": np.asarray(nf, dtype=np.int64) > 0}
    xs = []
    for s, k in zip(starts, info["kept"]):
        if k:
            xs.append(counts[:, s:s + W].mean(axis=0))
    R = np.stack(xs).astype(np.float32) if xs else np.zeros((0, W), dtype=np.float32)
    mb = info["mbar"][info["kept"]][:, None]
    out = {}
    for v, spec in variants.items():
        base = R / mb.astype(np.float32) if spec["pool"] == "N" else R
        out[v] = (np.float32(spec["scale"]) * base, {k: a.copy() for k, a in info.items()})
    return out


@contextlib.contextmanager
def fakes():
    old = (WP.select_patches, WPOOL.patch_windows)
    WP.select_patches, WPOOL.patch_windows = fake_select_patches, fake_patch_windows
    try:
        yield
    finally:
        WP.select_patches, WPOOL.patch_windows = old


def ctx():
    """The cohort and one build with the fakes (made once)."""
    if "root" not in _CTX:
        root = tempfile.mkdtemp(prefix="wt_bank_smoke_")
        _CTX.update(make_cohort(root))
        wt, path = wt_for(_CTX, "main")
        _CTX["wt"], _CTX["wt_path"] = wt, path
        quiet = []
        with fakes():
            _CTX["report"] = WB.build(wt, ncpus=1, log=quiet.append)
        _CTX["log"] = quiet
    return _CTX


def read_variant(c, v):
    return LB.read_shard(WC.variant_paths(c["wt"], v)["real_shard"])


def patches_rows(c):
    with open(WC.out_paths(c["wt"])["patches"]) as fh:
        return list(csv.DictReader(fh))


def windows_rows(c):
    with open(WC.out_paths(c["wt"])["windows"]) as fh:
        return list(csv.DictReader(fh))


def refused(fn, *words):
    try:
        fn()
    except WC.WtRefuse as exc:
        for w in words:
            assert w in str(exc), "refusal %r lacks %r" % (str(exc), w)
        return str(exc)
    raise AssertionError("no refusal (wanted %r)" % (words,))


def cleanup():
    if "root" in _CTX:
        shutil.rmtree(_CTX["root"], ignore_errors=True)


# ---------------------------------------------------------------- checks ---

def test_known_answer():
    # the ids of every included well, by hand: classes control/dup; donors
    # dA,dA,dB,dC -> 0,0,1,2 (sorted labels of the included wells); groups
    # g1,g1,g2,g3 -> 0,0,1,2; roots RootA, RootB (sorted over all 5 wells)
    # -> 0,1,0,1; well 3 has no 3x3 block (electrodes 0, 3, 24 missing)
    c = ctx()
    a, _ = read_variant(c, "R")
    hand = {0: (0, 0, 0, 0), 1: (0, 0, 1, 0), 2: (1, 1, 0, 1)}
    assert sorted(set(a["well"].tolist())) == [0, 1, 2], set(a["well"].tolist())
    for w, ids in hand.items():
        s = a["well"] == w
        got = {(int(a["cls"][i]), int(a["donor"][i]), int(a["batch"][i]), int(a["rep_group"][i]))
               for i in np.nonzero(s)[0]}
        assert got == {ids}, (w, got, ids)
    # rows: well 0 and 2 give 3 patches x 6 windows; well 1 loses one window
    n = {w: int((a["well"] == w).sum()) for w in hand}
    assert n == {0: 18, 1: 17, 2: 18}, n
    rep = c["report"]
    assert rep["windows_dropped"] == 1 and rep["n_rows"] == 53, rep
    assert rep["wells_without_patches"] == [WELLS[3][1]], rep["wells_without_patches"]
    dropped = [r for r in windows_rows(c) if r["kept"] == "0"]
    assert len(dropped) == 1 and (dropped[0]["well"], dropped[0]["rank"],
                                  dropped[0]["window_idx"]) == ("1", "0", "5"), dropped
    assert len(windows_rows(c)) == 3 * 18, len(windows_rows(c))        # every start of every patch
    assert len(patches_rows(c)) == 9


def test_reference():
    c = ctx()
    # (b) the ids equal bank_real.build_real's on the same cohort
    import bank_real as REAL
    import real_source as RS
    cfg = types.SimpleNamespace(
        cohort_manifest_path=c["man_path"], cohort_manifest_sha256_prefix=c["digest"][:16], n_e=9,
        cohort_map=c["base"]["real"]["cohort_map"], t_win_s=T_WIN, floor_hz=0.1, floor_rtol=1e-6,
        pooling="mean")     # Sbi-extractor Block 15 reads the profile's pooling ("mean": the default)
    for w in WELLS:
        d = os.path.join(c["extract_root"], w[1])
        os.makedirs(d, exist_ok=True)
        open(os.path.join(d, "trace_subregion_00.npz"), "wb").close()
    old = RS.read_real_trace
    RS.read_real_trace = lambda path, expect_fs=None: (np.full(N_SAMPLES // 20, 0.5), None)
    try:
        ref, info = REAL.build_real(cfg, log=lambda *_a: None)
    finally:
        RS.read_real_trace = old
    a, _ = read_variant(c, "R")
    for w in sorted(set(a["well"].tolist())):
        for k in ("cls", "donor", "batch", "rep_group", "realisation_id"):
            mine = np.unique(a[k][a["well"] == w])
            theirs = np.unique(ref[k][ref["well"] == w])
            assert mine.shape == (1,) and np.array_equal(mine, theirs), (k, w, mine, theirs)
    assert info["W"] == W_BINS
    # (c) the x of a row equals W2 run directly on that patch's spike times
    prow = patches_rows(c)
    with fakes():
        for r in prow:
            wi, rank = int(r["well"]), int(r["rank"])
            folder = os.path.join(c["raw_root"], "recordings", WELLS[wi][0])
            spikes = []
            for e in r["member_ids"].split(";"):
                raster = sio.loadmat(os.path.join(folder, "unit_%s.mat" % e))["ptrain"]
                spikes.append(np.nonzero(raster.ravel())[0].astype(np.float64) / FS)
            direct = WPOOL.patch_windows(spikes, N_SAMPLES / FS, DT, SIGMA, W_BINS,
                                         c["wt"]["variants"])
            for v in c["wt"]["variants"]:
                arr, _ = read_variant(c, v)
                sel = (arr["well"] == wi) & (arr["subregion"] == rank)
                x_direct, inf = direct[v]
                assert np.array_equal(arr["window_idx"][sel],
                                      (inf["start"][inf["kept"]] // W_BINS)), (wi, rank, v)
                check_close("rows_%s_w%d_r%d" % (v, wi, rank), arr["x"][sel], x_direct,
                            rtol=0.0, atol=0.0)


def test_convergence():
    raise unittest.SkipTest("not a discretisation: wiring of files and ids")


def test_invariants():
    c = ctx()
    names = list(c["wt"]["variants"])
    R, _ = read_variant(c, "R")
    key = np.stack([R["well"], R["subregion"], R["window_idx"]], axis=1)
    order = np.lexsort((key[:, 2], key[:, 1], key[:, 0]))
    assert np.array_equal(order, np.arange(len(order))), "rows not in (well, rank, window) order"
    assert len({tuple(r) for r in key.tolist()}) == len(key), "a row appears twice"
    for v in names:
        a, side = read_variant(c, v)
        for k in ("cls", "donor", "batch", "rep_group", "well", "subregion", "window_idx",
                  "realisation_id"):
            assert_array_equal(a[k], R[k])
        sc = c["wt"]["variants"][v]["scale"]
        if c["wt"]["variants"][v]["pool"] == "R":
            assert_array_equal(a["x"], np.float32(sc) * R["x"])      # exact: 0.5 and 2 are powers of 2
        assert side["provenance"]["window_test"]["variant"] == v
        assert os.path.islink(WC.variant_paths(c["wt"], v)["sim_link"])
        assert os.path.realpath(WC.variant_paths(c["wt"], v)["sim_link"]) == \
            os.path.realpath(os.path.join(c["banks_base"], "linddup_sim"))
    # (e) the configs: parse, and differ from the base only in their keys
    for v in names:
        vp = WC.variant_paths(c["wt"], v)
        if v in c["wt"]["look_variants"]:
            with open(vp["pipeline_config"]) as fh:
                pc = json.load(fh)
            assert pc["paths"]["banks_root"] == vp["banks_root"]
            exp = copy.deepcopy(c["base"])
            exp["paths"]["banks_root"] = vp["banks_root"]
            assert pc == exp, "pipeline config differs from the base beyond banks_root"
            with open(vp["look_config"]) as fh:
                lc = json.load(fh)
            exp = dict(c["base_look"], out_root=vp["look_root"], n_shards=c["wt"]["look_n_shards"])
            assert lc == exp, lc
        else:
            assert not os.path.exists(vp["pipeline_config"]), v
    # the report
    with open(WC.out_paths(c["wt"])["report"]) as fh:
        rep = json.load(fh)
    assert rep["n_rows"] == R["x"].shape[0] and rep["manifest_sha256"] == c["digest"]


def test_contract():
    c = ctx()
    paths = [WC.variant_paths(c["wt"], v)["real_shard"] for v in c["wt"]["variants"]]
    for p in paths:
        assert os.path.isfile(p) and os.path.isfile(os.path.splitext(p)[0] + ".json"), p
    for v in c["wt"]["variants"]:
        a, side = read_variant(c, v)
        n = a["x"].shape[0]
        assert n == 53
        assert a["x"].shape == (n, W_BINS) and a["x"].dtype == np.float32
        assert np.all(np.isfinite(a["x"])) and np.all(a["x"] >= 0)
        assert a["theta"].shape == (n, 0) and a["theta"].dtype == np.float32
        assert a["nu"].shape == (n, 5) and a["nu"].dtype == np.float32 and not a["nu"].any()
        assert a["realisation_id"].dtype == np.uint64
        assert_array_equal(a["realisation_id"], a["well"].astype(np.uint64))
        assert a["contaminated"].dtype == bool and not a["contaminated"].any()
        for k in ("cls", "donor", "well", "batch", "subregion", "window_idx", "rep_group"):
            assert a[k].dtype == np.int64 and a[k].shape == (n,), k
        assert set(a["subregion"].tolist()) == {0, 1, 2}
        assert side["arm"] == "R" and side["coord"] == "unit_box"
        assert side["param_names"] == [] and side["bounds_theta"] == []
        assert side["W"] == W_BINS and side["T_win"] == T_WIN
        assert abs(side["fs"] - 1.0 / DT) < 1e-9 and side["w_size"] == DT
        want = {"R": "per_electrode_mean", "E": "per_electrode_equalised",
                "N": "per_electrode_normalised", "R_x0p5": "per_electrode_mean",
                "R_x2": "per_electrode_mean"}[v]
        assert side["scale_convention"] == want == WC.SCALE_CONVENTIONS[c["wt"]["variants"][v]["pool"]], \
            (v, side["scale_convention"])
        assert want != "per_electrode_mean" or want == EXP.SCALE_CONVENTION
        assert side["generator_sha256"] == c["digest"] and side["theta_withheld"] is False
        assert "D-257" in side["latent_spec"]["windows"]
        pv = side["provenance"]
        wtp = pv["window_test"]
        assert wtp["rule"] == "uniform_3x3" and wtp["n_patches"] == 3
        assert wtp["pool"] == c["wt"]["variants"][v]["pool"]
        assert wtp["scale"] == c["wt"]["variants"][v]["scale"]
        assert wtp["spec"] == "specs/LINDDUP_WINDOW_TEST.md" and wtp["x_unit"]
        assert pv["n_wells"] == 3 and pv["windows_dropped"] == 1
        assert pv["wells_without_patches"] == [WELLS[3][1]]
        assert pv["per_class"]["control"] == {"windows": 35, "wells": 2}
        assert pv["per_class"]["dup"] == {"windows": 18, "wells": 1}
    # R and R_x2 share one contract (same pooling string); R and E no longer do (amendment 3)
    merged, side0 = LB.concat_shards([WC.variant_paths(c["wt"], v)["real_shard"]
                                      for v in ("R", "R_x2")])
    try:
        LB.concat_shards(paths[:2])
        raise AssertionError("R and E share a contract digest")
    except LB.ContractError:
        pass
    assert merged["x"].shape == (106, W_BINS) and side0["arm"] == "R"
    # the evaluation's reader (ev_rec_data.recording) needs the arm-R sidecar and
    # the shard through run_joint_arms.concat_shards: the checks above are its own
    # (arm "R", the ROW_ARRAYS keys and dtypes, rep_group); torch is not needed here


def test_determinism():
    if multiprocessing.get_start_method() != "fork":
        raise unittest.SkipTest("the fakes reach pool workers only under fork")
    c = ctx()
    wt, _ = wt_for(c, "par")
    with fakes():
        WB.build(wt, ncpus=2, log=lambda *_a: None)
    for v in wt["variants"]:
        a, _ = LB.read_shard(WC.variant_paths(wt, v)["real_shard"])
        b, _ = read_variant(c, v)
        for k in b:
            assert_array_equal(a[k], b[k])


def test_edge_cases():
    c = ctx()
    quiet = lambda *_a: None  # noqa: E731
    # (f) refusals; nothing is written for a refused build
    with fakes():
        wt, _ = wt_for(c, "r1", manifest_sha256_prefix="0" * 16)
        refused(lambda: WB.build(wt, log=quiet), "cohort manifest sha256")
        assert not os.path.exists(wt["out_root"])
        # a missing raw folder
        d = os.path.join(c["raw_root"], "recordings", "cB1")
        shutil.move(d, d + "_gone")
        try:
            wt, _ = wt_for(c, "r2")
            refused(lambda: WB.build(wt, log=quiet), "raw folder", "cB1")
        finally:
            shutil.move(d + "_gone", d)
        assert not os.path.exists(wt["out_root"])
        # a file-count mismatch (the map says 59, the folder holds 60)
        with open(c["cfg"]["recordings_map"]) as fh:
            txt = fh.read()
        bad = os.path.join(c["root"], "rmap_bad.csv")
        with open(bad, "w") as fh:
            fh.write(txt.replace(",60\n", ",59\n"))
        wt, _ = wt_for(c, "r3", recordings_map=bad)
        refused(lambda: WB.build(wt, log=quiet), "electrode file", "59")
        assert not os.path.exists(os.path.join(wt["out_root"], "banks"))
        # a well of the included set without a row in the recordings map
        short = os.path.join(c["root"], "rmap_short.csv")
        with open(short, "w") as fh:
            fh.write("\n".join(l for l in txt.splitlines() if "ptrain_C1" not in l) + "\n")
        wt, _ = wt_for(c, "r4", recordings_map=short)
        refused(lambda: WB.build(wt, log=quiet), "recordings map", "ptrain_C1")
        # an existing shard: the main build's folder is refused, and kept as it was
        before = open(WC.variant_paths(c["wt"], "R")["real_shard"], "rb").read()
        refused(lambda: WB.build(c["wt"], log=quiet), "never overwritten")
        assert open(WC.variant_paths(c["wt"], "R")["real_shard"], "rb").read() == before
        # (d) --check-against: a bank whose ids differ is refused before writing
        good = WC.variant_paths(c["wt"], "R")["real_shard"]
        arrays, side = LB.read_shard(good)
        arrays["donor"] = arrays["donor"].copy()
        arrays["donor"][arrays["well"] == 1] += 7
        os.makedirs(os.path.join(c["root"], "alt"), exist_ok=True)
        altp = os.path.join(c["root"], "alt", "shard_0000.npz")
        LB.write_shard(altp, arrays, side)
        wt, _ = wt_for(c, "r5")
        refused(lambda: WB.build(wt, check_against=altp, log=quiet), "ids differ", "well 1")
        assert not os.path.exists(os.path.join(wt["out_root"], "banks"))
        wt, _ = wt_for(c, "r6")
        rep = WB.build(wt, check_against=good, log=quiet)
        assert rep["check_against"]["wells_checked"] == 3
        # --wells: only the named wells; an excluded well is refused
        wt, _ = wt_for(c, "r7")
        rep = WB.build(wt, wells=[2], log=quiet)
        a, _ = LB.read_shard(WC.variant_paths(wt, "E")["real_shard"])
        assert set(a["well"].tolist()) == {2}
        wt, _ = wt_for(c, "r8")
        refused(lambda: WB.build(wt, wells=[4], log=quiet), "not in the included set")
        # every well without a patch: no bank
        wt, _ = wt_for(c, "r9")
        refused(lambda: WB.build(wt, wells=[3], log=quiet), "no window")
    # main: exit codes and the last line
    def run_main(argv):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = WB.main(argv)
        return rc, buf.getvalue().strip().splitlines()
    with fakes():
        wt, p = wt_for(c, "m1")
        rc, lines = run_main(["--wt-config", p, "--wells", "0,1"])
        assert rc == 0 and lines[-1] == "WT BANK OK", (rc, lines[-3:])
        rc, lines = run_main(["--wt-config", p])
        assert rc == 3 and lines[-1].startswith("REFUSED: "), (rc, lines[-2:])
        wt, p = wt_for(c, "m2", manifest_sha256_prefix="f" * 16)
        rc, lines = run_main(["--wt-config", p])
        assert rc == 3 and "manifest sha256" in lines[-1], lines
    # amendment 2 (D-261): a ValueError of W1 or W2 on a well is a refusal naming the culture
    def raiser(msg):
        def f(*a, **k):
            raise ValueError(msg)
        return f
    for which, mod, name, pool in (("w1", WP, "select_patches", 1), ("w2", WPOOL, "patch_windows", 1),
                                   ("w1pool", WP, "select_patches", 2)):
        if pool > 1 and multiprocessing.get_start_method() != "fork":
            continue
        wt, p = wt_for(c, "v_" + which)
        with fakes():
            setattr(mod, name, raiser("boom from " + which))
            rc, lines = run_main(["--wt-config", p, "--ncpus", str(pool)])
        assert rc == 3 and lines[-1].startswith("REFUSED: cA1: boom from " + which), (which, rc, lines[-2:])
        assert not os.path.exists(wt["out_root"]), "something was written for a refused build"
    # the sidecar's windows text comes from the configuration (n_patches, patch_side)
    with fakes():
        wt, _ = wt_for(c, "s2", patch_side=2)
        WB.build(wt, log=quiet)
    side = LB.read_shard(WC.variant_paths(wt, "R")["real_shard"])[1]
    assert side["latent_spec"]["windows"] == ("W samples back to back from t = 0 (D-056); "
                                              "3 uniform 2x2 patches per well (D-257)"), side["latent_spec"]
    assert side["latent_spec"]["n_e"] == 4 and side["provenance"]["window_test"]["rule"] == "uniform_2x2"
    # the main build's own sidecar reads 3x3
    assert LB.read_shard(WC.variant_paths(c["wt"], "R")["real_shard"])[1]["latent_spec"]["windows"] \
        .endswith("3 uniform 3x3 patches per well (D-257)")
    # [amendment 6, D-264] near_similar: the sidecar's text and rule name it
    with fakes():
        wt, _ = wt_for(c, "s3", region_rule="near_similar", region_reach=3)
        WB.build(wt, log=quiet)
    side = LB.read_shard(WC.variant_paths(wt, "R")["real_shard"])[1]
    assert side["latent_spec"]["windows"].endswith(
        "3 regions per well of 9 electrodes within 3 grid steps of a seed with rates closest "
        "to its (D-257, D-264)"), side["latent_spec"]["windows"]
    assert side["provenance"]["window_test"]["rule"] == "near_similar_9_reach3"
    assert WB.main(["--bogus"]) == 2
    assert WB.main(["--wt-config", c["wt_path"], "--wells", "a,b"]) == 2
    assert WB.main(["--wt-config", c["wt_path"], "--dry-run"]) == 2
    # (g) --submit --dry-run: one qsub line, nothing submitted, nothing written
    wt, p = wt_for(c, "q1")
    boom = lambda *a, **k: (_ for _ in ()).throw(AssertionError("a subprocess was started"))  # noqa: E731
    old = (subprocess.run, subprocess.Popen)
    subprocess.run = subprocess.Popen = boom
    try:
        rc, lines = run_main(["--wt-config", p, "--submit", "--dry-run"])
    finally:
        subprocess.run, subprocess.Popen = old
    text = "\n".join(lines)
    qsubs = [l for l in lines if l.strip().startswith("qsub ")]
    assert rc == 0 and len(qsubs) == 1, (rc, lines)
    q = qsubs[0]
    for want in ("eval_run.pbs", "ENV_NAME=sbi_export", "select=1:ncpus=48:mem=96gb",
                 "walltime=06:00:00", "-q intel", "-N wt_bank", "ARGV_FILE="):
        assert want in q, (want, q)
    assert "wt_bank.py --wt-config %s --ncpus 48" % wt["_path"] in text, text
    assert not os.path.exists(wt["out_root"]), "a dry run wrote under out_root"
    # (h) an extractor checkout older than Block 12 is refused at once (2026-12-05)
    stale_extractor_refused()


def stale_extractor_refused():
    """A stub extractor tree that lacks bank_export.extraction_provenance and
    RATE_APPLIED is refused by WC.use_extractor, naming both; the same tree
    with them is accepted (the positive control: the refusal is the API's).
    In a fresh interpreter, so that no module of the real extractor is
    already imported."""
    stubs = {
        "cohort_manifest.py": "class ManifestError(Exception): pass\n"
                              "def read_manifest(p): pass\n"
                              "def sim_preprocessing_from_manifest(m): pass\n",
        os.path.join("export_windows", "cohort_map.py"):
            "class CohortMapError(Exception): pass\ndef read_cohort_map(p, m): pass\n",
        os.path.join("extractor", "channel_subset_extraction.py"):
            "DEFAULT_PTRAIN_FORMAT = 'v73'\nPTRAIN_VARNAME = 'x'\n"
            "def load_ptrain_folder(*a, **k): pass\ndef electrode_coords(*a): pass\n"
            "def mean_firing_rates(*a): pass\n",
        os.path.join("export_windows", "bank_export.py"): "SCALE_CONVENTION = 'x'\n",
    }
    code = ("import sys; sys.path.insert(0, %r); import wt_common as WC\n"
            "try:\n    WC.use_extractor(sys.argv[1]); print('ACCEPTED')\n"
            "except WC.WtRefuse as e:\n    print('REFUSED: %%s' %% e)\n" % WT_DIR)
    with tempfile.TemporaryDirectory() as td:
        for rel, text in stubs.items():
            os.makedirs(os.path.dirname(os.path.join(td, rel)) or td, exist_ok=True)
            with open(os.path.join(td, rel), "w") as fh:
                fh.write(text)
        env = dict(os.environ)
        env.pop("WT_SBIX_DIR", None)
        out = subprocess.run([sys.executable, "-c", code, td], env=env, cwd=td,
                             capture_output=True, text=True).stdout
        assert out.startswith("REFUSED:") and "bank_export.extraction_provenance" in out \
            and "bank_export.RATE_APPLIED" in out, out
        with open(os.path.join(td, "export_windows", "bank_export.py"), "a") as fh:
            fh.write("RATE_APPLIED = 'r'\ndef extraction_provenance(*a): pass\n")
        out = subprocess.run([sys.executable, "-c", code, td], env=env, cwd=td,
                             capture_output=True, text=True).stdout
        assert out.strip() == "ACCEPTED", out


def test_dataset_names():
    """[amendment 8, D-304] dataset_tag and recordings_map_root name another
    cohort's folders and map keys; absent, LindDUP's names; '*' pins no manifest."""
    c = ctx()
    quiet = lambda *_a: None  # noqa: E731
    # the defaults: LindDUP's names, unchanged
    wt0, _ = wt_for(c, "n0")
    vp0 = WC.variant_paths(wt0, "N")
    assert wt0["dataset_tag"] == "linddup" and wt0["recordings_map_root"] == "extracted_v2"
    assert vp0["real_shard"].endswith(os.path.join("N", "linddup_real", "shard_0000.npz"))
    assert vp0["sim_link"].endswith(os.path.join("N", "linddup_sim"))
    assert vp0["pipeline_config"].endswith(os.path.join("N", "linddup.json"))
    # another data set: its own tag, its own map root, no pinned manifest
    os.makedirs(os.path.join(c["banks_base"], "othern_sim"), exist_ok=True)
    other = os.path.join(c["root"], "map_other.csv")
    with open(c["cfg"]["recordings_map"]) as fh:
        text = fh.read()
    assert "extracted_v2/" in text
    with open(other, "w") as fh:
        fh.write(text.replace("extracted_v2/", "extracted_other/"))
    base_o = dict(c["base"], dataset="othern")       # the tag is the base's dataset
    bp = os.path.join(c["root"], "base_othern.json")
    with open(bp, "w") as fh:
        json.dump(base_o, fh)
    with fakes():
        # a given tag that is not the base's dataset is refused (the base names none here)
        wt, _ = wt_for(c, "n1x", dataset_tag="othern", manifest_sha256_prefix="*")
        refused(lambda: WB.build(wt, log=quiet), "dataset_tag", "othern")
        assert not os.path.exists(wt["out_root"])
        wt, _ = wt_for(c, "n1", dataset_tag="othern", recordings_map_root="extracted_other",
                       recordings_map=other, manifest_sha256_prefix="*", base_pipeline_config=bp)
        rep = WB.build(wt, log=quiet)
        vp = WC.variant_paths(wt, "N")
        assert os.path.isfile(os.path.join(vp["banks_root"], "othern_real", "shard_0000.npz"))
        assert os.path.realpath(os.path.join(vp["banks_root"], "othern_sim")) == \
            os.path.realpath(os.path.join(c["banks_base"], "othern_sim"))
        assert not os.path.exists(os.path.join(vp["banks_root"], "linddup_real"))
        assert os.path.isfile(os.path.join(wt["out_root"], "configs", "R", "othern.json"))
        assert rep["manifest_sha256"] == c["digest"]
        rep0 = WB.build(wt0, log=quiet)
        assert rep["n_rows"] == rep0["n_rows"] and rep["per_class"] == rep0["per_class"]
        a1, _s1 = LB.read_shard(vp["real_shard"])
        a0, _s0 = LB.read_shard(vp0["real_shard"])
        assert_array_equal(a1["x"], a0["x"])            # the names change no number
        for k in ("cls", "well", "batch", "subregion", "window_idx"):
            assert_array_equal(a1[k], a0[k])
        # refusals: LindDUP's map under the new root; a wrong pinned prefix; no <tag>_sim bank
        wt, _ = wt_for(c, "n3", dataset_tag="othern", recordings_map_root="extracted_other",
                       manifest_sha256_prefix="*", base_pipeline_config=bp)
        refused(lambda: WB.build(wt, log=quiet), "no row for", "extracted_other/")
        wt, _ = wt_for(c, "n4", manifest_sha256_prefix="0000")
        refused(lambda: WB.build(wt, log=quiet), "the configuration expects")
        bn = os.path.join(c["root"], "base_nosuch.json")
        with open(bn, "w") as fh:
            json.dump(dict(c["base"], dataset="nosuch"), fh)
        wt, _ = wt_for(c, "n6", dataset_tag="nosuch", base_pipeline_config=bn)
        refused(lambda: WB.build(wt, log=quiet), "nosuch_sim")
        assert not os.path.exists(wt["out_root"])
    for bad in ("a/b", "", "x y"):
        refused(lambda: wt_for(c, "n5", dataset_tag=bad), "dataset_tag")
        refused(lambda: wt_for(c, "n5", recordings_map_root=bad), "recordings_map_root")


def test_integration_real():
    # the real W1 and W2, a process pool; run by the orchestrator after the merge
    c = ctx()
    wt, _ = wt_for(c, "real")
    try:
        WB.build(wt, ncpus=2, log=lambda *_a: None)
    except NotImplementedError:
        raise unittest.SkipTest("W1/W2 not merged yet")
    a, side = LB.read_shard(WC.variant_paths(wt, "R")["real_shard"])
    assert a["x"].shape[1] == W_BINS and side["arm"] == "R" and a["x"].shape[0] > 0
    prow = list(csv.DictReader(open(WC.out_paths(wt)["patches"])))
    r = prow[0]
    wi, rank = int(r["well"]), int(r["rank"])
    folder = os.path.join(c["raw_root"], "recordings", WELLS[wi][0])
    spikes = [np.nonzero(sio.loadmat(os.path.join(folder, "unit_%s.mat" % e))["ptrain"].ravel())[0]
              .astype(np.float64) / FS for e in r["member_ids"].split(";")]
    direct = WPOOL.patch_windows(spikes, N_SAMPLES / FS, DT, SIGMA, W_BINS, wt["variants"])
    for v in wt["variants"]:
        arr, _ = LB.read_shard(WC.variant_paths(wt, v)["real_shard"])
        sel = (arr["well"] == wi) & (arr["subregion"] == rank)
        assert_array_equal(arr["x"][sel], direct[v][0])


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
    try:
        rc = main()
    finally:
        cleanup()
    sys.exit(rc)
