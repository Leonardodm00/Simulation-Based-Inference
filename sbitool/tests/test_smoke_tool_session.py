#!/usr/bin/env python3
"""Smoke test of block 49: the session engine (specs/SPEC.md block 49, "Test
oracles", checks T49*).

A check that cannot run here is not deleted: it raises
unittest.SkipTest("<reason>"), so the summary shows why.

Checks
    test_t49a_describe       T49a: the electrodes and their spikes equal the folder's; spans
    test_t49b_statistics     T49b: counts, rates and the CV against numpy on planted trains
    test_t49c_exclusion      T49c: excluded electrodes as silent ones for the partition
    test_t49d_windows        T49d: the windows of a span; infer equals block 45's on them
    test_t49e_record         T49e: refusals; the result's keys; JSON-serialisable
    test_t49f_progress       T49f (block 75, F1): the progress records of windows and infer
                             (operation, stages, order); jobs through block 50's app end done
                             with the direct call's result
    test_t76a_windows        T76a (block 76): window_posteriors and window_posterior against the
                             session's posterior.npz; inferred(); stale after set_excluded;
                             the refusals
    test_t76b_model          T76b: model() equal to the bundle's own reads; check [] on the
                             fixture, non-empty on a damaged copy
    test_t76c_reproduce      T76c: reproduce()'s line run by a shell as given, at 1 and at 2 torch
                             threads and from a worker thread, writes the session's posterior;
                             what is not expressed (a span, excluded electrodes)
    test_t76d_batch          T76d: a stated fact, not a setting: a batch below n changes the
                             draws; every batch >= n gives the default's arrays bit for bit

Run
    SBIX_CLONE=<the Sbi-extractor's checkout> PYTHONDONTWRITEBYTECODE=1 \
        python3 sbitool/tests/test_smoke_tool_session.py [check ...]
        Prints a PASS / FAIL / ERROR / TODO / SKIP table, then the full
        message of every failure. Exit 1 if any check failed, errored or
        is still TODO. REC_FIXTURE=<a kept fixture> reuses it.

Pure ASCII, LF only.
"""

import functools
import json
import os
import shutil
import sys
import tempfile
import time
import traceback
import unittest

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.abspath(os.path.join(_HERE, "..", ".."))
if _REPO not in sys.path:
    sys.path.insert(0, _REPO)

import numpy as np  # noqa: E402

SEED = 20261128  # every random number of this file derives from it
_TMP = []
_CASE = {}       # the folder, the bundle and the session, made once per process


def _tmpdir(tag):
    d = tempfile.mkdtemp(prefix="sbitool_%s_" % tag)
    _TMP.append(d)
    return d


def _cleanup():
    for d in _TMP:
        shutil.rmtree(d, ignore_errors=True)
    if _T45:                 # block 45's test cleans block 41's project
        _T45[0]._cleanup()


# ------------------------------------------------------------ the case

GW, BASE, PITCH, FS = 4, 1, 60.0, 1000.0     # a 4 x 4 grid, ids 1..16
MFR_THR = 0.5      # Hz: > 0, so that a silent electrode is under the threshold (T49c's oracle)
EQUAL_ID, EQUAL_STEP, EQUAL_FIRST = 1, 250, 100   # a train of equal intervals (samples)
FEW_ID, SILENT_ID, FOUR_ID = 2, 3, 4              # 3 spikes; none; exactly 4
_T45 = []


def _t45():
    """Block 45's test module: its fixture's sidecar, extraction and export
    helpers (T45d), reused by import."""
    if not _T45:
        from sbitool.tests import test_smoke_tool_infer as T45
        _T45.append(T45)
    return _T45[0]


def _need_extractor():
    from sbitool import _sources
    try:
        _sources.extractor_dir()
    except _sources.SourceError as exc:
        raise unittest.SkipTest("the Sbi-extractor's checkout is absent (set SBIX_DIR or "
                                "SBIX_CLONE): %s" % exc)


def _quiet(*_a, **_k):
    return None


def _plant(rng, n_samples):
    """{electrode id: sorted sample indices}: a train of equal intervals, one
    of 3 spikes, a silent one, one of exactly 4, and twelve random trains of
    distinct counts (no tie in the ranking by rate)."""
    trains = {EQUAL_ID: np.arange(EQUAL_FIRST, n_samples, EQUAL_STEP, dtype=np.int64),
              FEW_ID: np.array([10, 2000, 15000], dtype=np.int64),
              SILENT_ID: np.zeros(0, dtype=np.int64),
              FOUR_ID: np.array([500, 1500, 4000, 20000], dtype=np.int64)}
    others = [e for e in range(BASE, BASE + GW * GW) if e not in trains]
    counts = 40 + 9 * rng.permutation(len(others))
    for e, k in zip(others, counts):
        trains[e] = np.sort(rng.choice(n_samples, size=int(k), replace=False)).astype(np.int64)
    return trains


def _write_folder(folder, trains, n_samples):
    """The extractor's raster format: ptrain_<id>.mat, an (n_samples, 1)
    array named ptrain, 1 at each spike."""
    import scipy.io as sio
    os.makedirs(folder, exist_ok=True)
    for e, t in trains.items():
        r = np.zeros((n_samples, 1), dtype=np.uint8)
        r[t, 0] = 1
        sio.savemat(os.path.join(folder, "ptrain_%d.mat" % e), {"ptrain": r}, format="5",
                    do_compression=True)
    return folder


def _options(**over):
    o = {"fs_raw_hz": FS, "grid_width": GW, "index_base": BASE, "pitch_um": PITCH}
    o.update(over)
    return o


def _case():
    """The planted folder, the bundle exported with an extraction at the
    bank's bin width (as T45d's, on a 4 x 4 grid with a positive rate
    threshold), the Recording read back by block 43, and one Session."""
    if _CASE:
        return _CASE
    _need_extractor()
    from sbitool import bundle, session
    from sbitool.recordings import ptrain
    T45 = _t45()
    rng = np.random.default_rng(SEED)
    side = T45._sim_sidecar()
    n_samples = T45._n_samples(side)
    trains = _plant(rng, n_samples)
    folder = _write_folder(os.path.join(_tmpdir("s49"), "rec"), trains, n_samples)
    ext = dict(T45._extraction(side), grid_width=GW, index_base=BASE, pitch_um=PITCH,
               fs_raw_hz=FS, mfr_threshold_hz=MFR_THR)
    bpath = T45._bundle_with_extraction(ext)
    b = bundle.read(bpath)
    assert b.manifest["extraction"] == ext, b.manifest["extraction"]
    rec = ptrain.read(folder, **_options())
    S = session.Session(bpath, folder, "ptrain", _options())
    _CASE.update(side=side, n_samples=n_samples, trains=trains, folder=folder, ext=ext,
                 bpath=bpath, bundle=b, rec=rec, S=S, W=int(b.manifest["W"]))
    return _CASE


def _session():
    from sbitool import session
    c = _case()
    return session.Session(c["bpath"], c["folder"], "ptrain", _options())


def _refused(fn, words=()):
    """fn() raises SessionError whose message holds every one of `words`."""
    from sbitool import session
    try:
        fn()
    except session.SessionError as exc:
        msg = str(exc)
        missing = [w for w in words if w not in msg]
        assert not missing, "refused, but the message %r does not name %s" % (msg, missing)
        return msg
    raise AssertionError("not refused (expected a SessionError naming %s)" % (list(words),))


def _times(c):
    """The planted spike times [s], computed by the test: sample / fs."""
    return {e: np.asarray(t, dtype=np.float64) / FS for e, t in c["trains"].items()}


def _bits_equal(a, b):
    a, b = np.asarray(a), np.asarray(b)
    return a.dtype == b.dtype and a.shape == b.shape and a.tobytes() == b.tobytes()


# ------------------------------------------------------------ T49a

def test_t49a_describe():
    """T49a: the electrodes and their spikes equal the folder's; spans (SPEC block 49)."""
    c = _case()
    S = c["S"]
    d = S.describe()
    json.dumps(d, allow_nan=False)
    T = c["n_samples"] / FS
    r = d["recording"]
    ids = sorted(c["trains"])
    assert r["duration_s"] == T and r["fs_raw_hz"] == FS, (r["duration_s"], r["fs_raw_hz"])
    assert r["n_electrodes"] == len(ids) == GW * GW and r["position_unit"] == "um", r
    assert [e["id"] for e in r["electrodes"]] == ids, [e["id"] for e in r["electrodes"]]
    for e in r["electrodes"]:
        i0 = e["id"] - BASE
        assert (e["x"], e["y"]) == ((i0 % GW) * PITCH, (i0 // GW) * PITCH), e
        assert e["n_spikes"] == c["trains"][e["id"]].size, e
    man = c["bundle"].manifest
    b = d["bundle"]
    assert b["name"] == man["name"] and b["sha256"] == c["bundle"].sha256, b["name"]
    assert b["card_complete"] == man["card_complete"]
    for k in ("parameters", "extraction", "sample", "gate"):
        assert b[k] == json.loads(json.dumps(man[k])), k
    assert isinstance(b["card"], dict) and "title" in b["card"], b["card"]
    assert d["W"] == c["W"] and abs(d["window_s"] - c["W"] * c["ext"]["w_size_s"]) < 1e-12, d
    times = _times(c)
    sp = S.spikes()
    assert sorted(sp) == ids
    for e in ids:
        assert np.array_equal(np.asarray(sp[e], dtype=np.float64), times[e]), e
    # a span whose ends are spike times: t0 included, t1 excluded
    eq = times[EQUAL_ID]
    t0, t1 = float(eq[3]), float(eq[40])
    sp = S.spikes(t0, t1)
    n_span = 0
    for e in ids:
        want = times[e][(times[e] >= t0) & (times[e] < t1)]
        assert np.array_equal(np.asarray(sp[e], dtype=np.float64), want), e
        n_span += want.size
    assert sp[EQUAL_ID][0] == t0 and sp[EQUAL_ID][-1] == float(eq[39]), sp[EQUAL_ID][-1]
    sub = S.spikes(t0, t1, electrodes=[7, 5])
    assert sorted(sub) == [5, 7] and sub[5] == sp[5] and sub[7] == sp[7]
    _refused(lambda: S.spikes(electrodes=[99]), ["99"])
    _refused(lambda: S.spikes(1.0, 0.5))
    print("[T49a] %d electrodes, %d spikes, T_rec %g s; span [%g, %g) s: %d spikes, t0 kept, t1 "
          "left out" % (len(ids), sum(t.size for t in c["trains"].values()), T, t0, t1, n_span))


# ------------------------------------------------------------ T49b

def test_t49b_statistics():
    """T49b: counts, rates and the CV against numpy on planted trains (SPEC block 49)."""
    from sbitool import session
    c = _case()
    S = c["S"]
    T = c["n_samples"] / FS
    times = _times(c)
    worst, n_cv = 0.0, 0
    spans = [(None, None, 0.0, T), (2.5, 17.25, 2.5, 17.25), (0.0, 1.6, 0.0, 1.6)]
    for a, b, t0, t1 in spans:
        st = S.statistics(a, b)
        assert sorted(st) == sorted(times)
        for e, t in times.items():
            v = st[e]
            assert tuple(v)[:3] == session.STAT_KEYS, tuple(v)
            tt = t[(t >= t0) & (t < t1)]
            assert v["n"] == tt.size and isinstance(v["n"], int), (e, v, tt.size)
            assert v["rate_hz"] == tt.size / (t1 - t0), (e, v["rate_hz"])
            if tt.size < 4:
                assert v["isi_cv"] is None, (e, v)
            else:
                isi = np.diff(tt)
                ref = float(np.std(isi) / np.mean(isi))
                err = abs(v["isi_cv"] - ref)
                assert err <= 1e-12, (e, v["isi_cv"], ref)
                worst, n_cv = max(worst, err), n_cv + 1
    st = S.statistics()
    assert st[FEW_ID]["isi_cv"] is None and st[SILENT_ID]["isi_cv"] is None
    assert st[SILENT_ID]["n"] == 0 and st[SILENT_ID]["rate_hz"] == 0.0
    assert st[FOUR_ID]["n"] == 4 and st[FOUR_ID]["isi_cv"] is not None
    cv_eq = st[EQUAL_ID]["isi_cv"]
    assert abs(cv_eq) <= 1e-9, cv_eq
    # exactly 3 of electrode FOUR_ID's spikes in a span: None
    assert {k: S.statistics(0.0, 10.0)[FOUR_ID][k] for k in session.STAT_KEYS} == \
        {"n": 3, "rate_hz": 0.3, "isi_cv": None}
    for a, b in ((-0.1, 1.0), (1.0, 1.0), (2.0, 1.0), (0.0, T + 0.5), (float("nan"), 1.0),
                 (0.0, float("inf")), ("0", 1.0)):
        _refused(lambda: S.statistics(a, b))
    print("[T49b] %d CVs against numpy, largest difference %.3g; equal intervals: CV %.3g; "
          "3 spikes and 0 spikes: None; 7 bad spans refused" % (n_cv, worst, cv_eq))


# ------------------------------------------------------------ T49c

def _silenced(rec, ids):
    """A copy of the Recording in which the electrodes `ids` have no spike."""
    import dataclasses
    sp = dict(rec.spikes)
    for e in ids:
        sp[e] = np.zeros(0, dtype=np.int64)
    return dataclasses.replace(rec, spikes=sp)


def _as_dicts(subs):
    return [{"index": j, "center": int(s.center), "members": [int(m) for m in s.members],
             "mean_mfr": float(s.mean_mfr), "center_mfr": float(s.center_mfr)}
            for j, s in enumerate(subs)]


def _extractor_message(rec, ext, silent):
    """The extractor's own InsufficientElectrodesError message for the
    recording with `silent` electrodes without spikes, by the test: the
    coordinates and rates built from the planted trains, partition_subregions
    called directly."""
    from sbitool import windows
    cse = windows._cse()
    T = rec.n_samples / rec.fs_raw_hz
    coords, mfrs = {}, {}
    for e in sorted(rec.spikes):
        i0 = e - BASE
        coords[e] = (i0 // GW, i0 % GW)
        mfrs[e] = 0.0 if e in silent else rec.spikes[e].size / T
    try:
        cse.partition_subregions(coords, mfrs, n_subsets=ext["n_subsets"],
                                 electrodes_per_subset=ext["electrodes_per_subset"],
                                 mfr_threshold=ext["mfr_threshold_hz"])
    except cse.InsufficientElectrodesError as exc:
        return str(exc)
    raise AssertionError("the extractor formed the partition with %s silent" % sorted(silent))


def test_t49c_exclusion():
    """T49c: excluded electrodes as silent ones for the partition (SPEC block 49)."""
    from sbitool import windows
    c = _case()
    S = _session()
    rec, ext = c["rec"], c["ext"]
    base = _as_dicts(windows.subregions(rec, ext))
    assert S.excluded == [] and S.subregions() == base
    S.set_excluded([])
    assert S.excluded == [] and S.subregions() == base, "excluding nothing changed the partition"
    base_x = S.traces()["x"]
    # the centres of the base partition, then an electrode of the second subregion
    cases = [[base[0]["center"]], [base[0]["center"], base[1]["members"][1]],
             [base[1]["center"], base[0]["members"][2], 16]]
    changed = 0
    for ex in cases:
        S.set_excluded(ex)
        assert S.excluded == sorted(ex), S.excluded
        got = S.subregions()
        want = _as_dicts(windows.subregions(_silenced(rec, ex), ext))
        assert got == want, (ex, got, want)
        members = set(m for s in got for m in s["members"]) | set(s["center"] for s in got)
        assert not members & set(ex), (ex, got)
        x = S.traces()["x"]
        x_want, _fs = windows.traces(_silenced(rec, ex), windows.subregions(_silenced(rec, ex),
                                                                           ext), ext)
        assert _bits_equal(x, x_want), ex
        changed += got != base
    assert changed == len(cases), "an exclusion left the partition as it was"
    # back to nothing: the base again
    S.set_excluded(())
    assert S.subregions() == base and _bits_equal(S.traces()["x"], base_x)
    # unknown ids: refused, by the session and by block 44
    _refused(lambda: S.set_excluded([99]), ["99"])
    _refused(lambda: S.set_excluded([True]))
    assert S.excluded == []
    try:
        windows.subregions(rec, ext, exclude=[0])
    except windows.WindowsError as exc:
        assert "0" in str(exc)
    else:
        raise AssertionError("windows.subregions took an unknown id")
    # too many excluded: the extractor's own refusal
    valid = sorted((e for e in rec.spikes if rec.spikes[e].size / (rec.n_samples / FS)
                    >= MFR_THR), key=lambda e: -rec.spikes[e].size)
    need = ext["n_subsets"] * ext["electrodes_per_subset"]
    ex = valid[:len(valid) - need + 1]
    S.set_excluded(ex)
    msg = _refused(lambda: S.subregions())
    want = _extractor_message(rec, ext, set(ex))
    assert want in msg, (msg, want)
    _refused(lambda: S.windows())
    # at a threshold of 0 (where a silent electrode is valid) an excluded one is still in no
    # subregion: the rule, not only the oracle
    ext0 = dict(ext, mfr_threshold_hz=0.0)
    ex0 = [base[0]["center"]]
    subs0 = windows.subregions(rec, ext0, exclude=ex0)
    assert not set(ex0) & set(m for s in subs0 for m in s.members)
    print("[T49c] %d valid electrodes, %d needed; %d exclusions equal the silenced copies' "
          "partition and traces; unknown ids refused; %d excluded: %r"
          % (len(valid), need, len(cases), len(ex), msg[:90]))


def test_te1_dropped():
    """TE1 (SPEC block E1): the discarded subregions of a session, by their centres."""
    from sbitool import windows
    c = _case()
    S = _session()
    base, base_x = S.subregions(), S.traces()["x"]
    win, ids, fs, C = _block44(c)
    assert S.dropped == [] and S.drop_absent == [] and C == len(base) >= 2
    none = next(e for e in c["rec"].spikes if e not in [s["center"] for s in base])
    S.set_dropped([base[0]["center"], none])
    assert S.dropped == sorted([base[0]["center"], none]) and S.drop_absent == [none]
    got = S.subregions()
    assert got == [dict(s, index=j) for j, s in enumerate(base[1:])], got
    assert _bits_equal(S.traces()["x"], base_x[1:])
    keep = ids["subregion"] != 0
    assert _bits_equal(S._cut()[0], win[keep]) and S.windows()["n"] == int(keep.sum())
    # with an exclusion: the partition is the exclusion's, the discarding acts on it
    ex = [base[1]["center"]]
    S.set_excluded(ex)
    part = _as_dicts(windows.subregions(c["rec"], c["ext"], exclude=ex))
    S.set_dropped([part[-1]["center"]])
    assert S.subregions() == part[:-1] and S.drop_absent == []
    # an inference kept names what was discarded, and a change drops it
    M = int(S._bundle.manifest["M"])
    S.infer(n_post=M)
    ne = S.reproduce()["not_expressed"]
    assert len(ne) == 2 and ne[1].startswith("discarded subregions, by centre %s"
                                             % [part[-1]["center"]]), ne
    S.set_dropped([part[-1]["center"]])
    assert S.inferred() is not None
    S.set_dropped(None)
    assert S.inferred() is None and S.subregions() == part
    S.set_excluded(())
    assert S.subregions() == base and _bits_equal(S.traces()["x"], base_x)
    S.set_dropped([s["center"] for s in base])
    _refused(lambda: S.subregions(), ["No subregion is left"])
    for bad in (5, "12", [True], [1.0]):
        _refused(lambda: S.set_dropped(bad), ["discarded subregion"])
    print("[TE1] %d subregions, one discarded: the others and their windows bit for bit; with an "
          "exclusion; named by reproduce(); all: refused" % C)


# ------------------------------------------------------------ T49d

def _block44(c, exclude=()):
    """Block 44's windows of the whole recording, by the test: subregions,
    traces and cut called one by one."""
    from sbitool import windows
    subs = windows.subregions(c["rec"], c["ext"], exclude=exclude)
    x, fs = windows.traces(c["rec"], subs, c["ext"])
    w, ids = windows.cut(x, c["W"], fs)
    return w, ids, fs, len(subs)


def _filtered(ids, W, fs, t0, t1):
    ts = ids["t_start_s"]
    return (ts >= t0) & (ts + W / fs <= t1)


def _phys(u, bounds, j):
    u = np.asarray(u, dtype=np.float64)
    if bounds is None:
        return u
    lo, hi = float(bounds[j][0]), float(bounds[j][1])
    return lo + u * (hi - lo)


def _compare_infer(S, c, t0, t1, n_post=None, seed=None, tag="a"):
    """S.infer on [t0, t1] against infer.run on block 44's windows of the
    span, computed by the test: the files bit for bit, the summary's numbers
    as the result's arrays (mapped where bounds are declared)."""
    from sbitool import infer
    w, ids, fs, _ns = _block44(c, S.excluded)
    sel = _filtered(ids, c["W"], fs, t0, t1)
    out = _tmpdir("s49d_" + tag)
    got = S.infer(t0, t1, n_post=n_post, seed=seed, out_dir=out)
    ref = infer.run(S._bundle, w[sel], ids={k: v[sel] for k, v in ids.items()}, n_post=n_post,
                    seed=seed, log=_quiet)
    A = ref["arrays"]
    with np.load(os.path.join(out, "posterior.npz")) as z:
        assert sorted(z.files) == sorted(A), (sorted(z.files), sorted(A))
        for k in A:
            assert _bits_equal(z[k], A[k]), "the session's %s is not infer.run's" % k
    assert got["files"] == [os.path.join(out, "posterior.npz"),
                            os.path.join(out, "posterior.json")], got["files"]
    par = S._bundle.manifest["parameters"]
    bounds = par["bounds"]
    assert got["coordinate"] == ("unit_box" if bounds is None else "physical")
    assert got["n"] == int(sel.sum()) and got["n_post"] == ref["json"]["n_post"]
    assert got["seed"] == ref["json"]["seed"] and got["batch_rows"] == ref["json"]["batch_rows"]
    for j, pj in enumerate(got["parameters"]):
        assert pj["name"] == par["names"][j] and pj["unit"] == par["units"][j]
        assert pj["bounds"] == (None if bounds is None else list(bounds[j]))
        for q in ("q05", "q50", "q95"):
            assert pj["pooled"][q] == float(_phys(A["mix_" + q][j], bounds, j)), (j, q)
        assert pj["windows_q50"] == _phys(A["q50"][:, j], bounds, j).tolist(), j
    g = got["gate"]
    assert g["flag"] == A["gate_flag"].tolist() and g["p"] == A["gate_p"].tolist()
    assert g["n_flagged"] == int(A["gate_flag"].sum()) == ref["json"]["gate"]["n_flagged"]
    assert g["alpha"] == S._bundle.manifest["gate"]["alpha"]
    assert g["share_flagged"] == ref["json"]["gate"]["share_flagged"]
    for k in ("subregion", "window_idx", "t_start_s"):
        assert got["windows"][k] == ids[k][sel].tolist(), k
    return got, ref


def test_t49d_windows():
    """T49d: the windows of a span; infer equals block 45's on them (SPEC block 49)."""
    c = _case()
    S = _session()
    T = c["n_samples"] / FS
    w, ids, fs, n_sub = _block44(c)
    ws = c["W"] / fs
    spans = [(0.0, T), (0.0, ws), (0.0, ws - 1e-9), (ws, T), (ws - 1e-9, T), (0.5, T),
             (0.1, 0.2), (0.0, 2 * ws)]
    counts = []
    for t0, t1 in spans:
        got = S.windows(t0, t1)
        sel = _filtered(ids, c["W"], fs, t0, t1)
        assert got["n"] == int(sel.sum()), (t0, t1, got["n"])
        for k in ("subregion", "window_idx", "t_start_s"):
            assert got[k] == ids[k][sel].tolist(), (t0, t1, k)
        assert got["per_subregion"] == [int(np.sum(ids["subregion"][sel] == s))
                                        for s in range(n_sub)], got["per_subregion"]
        counts.append(got["n"])
    assert S.windows() == S.windows(0.0, T)
    n_win = int(ids["subregion"].size)
    assert counts[0] == n_win and counts[1] == n_sub and counts[2] == 0, counts
    assert counts[3] == n_win - n_sub and counts[6] == 0, counts
    # the grid is the recording's: a window starts at i window_s whatever the span
    got = S.windows(0.5, T)
    assert all(abs(t - i * ws) < 1e-12 for t, i in zip(got["t_start_s"], got["window_idx"]))
    # under an exclusion the windows are those of the new subregions
    ex = [S.subregions()[0]["center"]]
    S.set_excluded(ex)
    w2, ids2, fs2, _n = _block44(c, ex)
    assert S.windows()["subregion"] == ids2["subregion"].tolist()
    S.set_excluded([])
    # the inference on a span
    M = int(S._bundle.manifest["M"])
    r1, _ = _compare_infer(S, c, ws, T, tag="a")
    r2, _ = _compare_infer(S, c, 0.0, T, n_post=2 * M, seed=7, tag="b")
    # the map to physical coordinates, on sessions whose manifest is set by the test: bounds
    # with lo != 0 on every axis (the bundle's may start at 0), and no bounds
    S2 = _session()
    par = S2._bundle.manifest["parameters"]
    p = len(par["names"])
    par["bounds"] = [[-1.0 - j, 2.0 + 3.0 * j] for j in range(p)]
    r3, _ = _compare_infer(S2, c, 0.0, T, tag="c")
    S3 = _session()
    S3._bundle.manifest["parameters"]["bounds"] = None
    r4, _ = _compare_infer(S3, c, 0.0, T, tag="d")
    assert (r3["coordinate"], r4["coordinate"]) == ("physical", "unit_box")
    assert r3["parameters"][0]["pooled"] != r4["parameters"][0]["pooled"]
    print("[T49d] %d windows of %d subregions, window_s %g s; spans gave %s windows; infer on "
          "[%g, %g]: %d windows, files bit for bit, %d flagged; with n_post %d seed 7: %d; "
          "coordinates: the bundle's %s (bounds %s), set by the test %s and %s"
          % (n_win, n_sub, ws, counts, ws, T, r1["n"], r1["gate"]["n_flagged"], 2 * M, r2["n"],
             r1["coordinate"], c["bundle"].manifest["parameters"]["bounds"], r3["coordinate"],
             r4["coordinate"]))


# ------------------------------------------------------------ T49e

def test_t49e_record():
    """T49e: refusals; the result's keys; JSON-serialisable (SPEC block 49)."""
    from sbitool import session
    c = _case()
    folder, bpath = c["folder"], c["bpath"]
    Sess = session.Session
    # a device that does not fit the bundle: the rate, the pitch
    _refused(lambda: Sess(bpath, folder, "ptrain", _options(fs_raw_hz=2000.0)),
             ["2000.0", "1000.0"])
    _refused(lambda: Sess(bpath, folder, "ptrain", _options(pitch_um=50.0)), ["50.0", "60.0"])
    # an unreadable recording: no such folder, a folder of something else, an unknown adapter,
    # a missing rate, an option the adapter does not take
    _refused(lambda: Sess(bpath, os.path.join(folder, "nope"), "ptrain", _options()))
    junk = _tmpdir("s49e_junk")
    with open(os.path.join(junk, "ptrain_1.mat"), "w") as fh:
        fh.write("not a mat file\n")
    _refused(lambda: Sess(bpath, junk, "ptrain", _options()))
    _refused(lambda: Sess(bpath, folder, "nope", _options()), ["nope"])
    _refused(lambda: Sess(bpath, folder, "ptrain", {"grid_width": GW}), ["fs_raw_hz"])
    _refused(lambda: Sess(bpath, folder, "ptrain", _options(colour="red")))
    _refused(lambda: Sess(bpath, folder, "ptrain", _options(detection={})), ["detection"])
    # a bundle that is not one; a bundle without extraction
    _refused(lambda: Sess(os.path.join(junk, "ptrain_1.mat"), folder, "ptrain", _options()))
    _refused(lambda: Sess(os.path.join(junk, "absent.sbibundle"), folder, "ptrain",
                          _options()))
    T41 = _t45()._t41()
    plain = T41._ctx()["bundles"][T41.ENSEMBLES[0]][0]
    from sbitool import bundle
    if bundle.read(plain).manifest["extraction"] is None:
        _refused(lambda: Sess(plain, folder, "ptrain", _options()), ["extraction"])
        no_ext = "refused"
    else:
        no_ext = "not tested (the fixture's bundle has an extraction)"
    # infer with no window
    S = _session()
    T = c["n_samples"] / FS
    _refused(lambda: S.infer(0.1, 0.2), ["no window"])
    _refused(lambda: S.infer(0.0, T + 1.0))
    M = int(S._bundle.manifest["M"])
    _refused(lambda: S.infer(n_post=M + 1), ["multiple"])
    # the record
    ex = [S.subregions()[0]["center"], 16]
    S.set_excluded(ex)
    ws = S.describe()["window_s"]
    res = S.infer(0.0, T, n_post=M)
    assert tuple(res) == session.RESULT_KEYS, tuple(res)
    text = json.dumps(res, allow_nan=False)
    assert json.loads(text) == res, "the result does not survive JSON"
    assert res["excluded"] == sorted(ex) and res["span"] == [0.0, T], (res["excluded"],
                                                                      res["span"])
    assert res["files"] is None
    for pj in res["parameters"]:
        assert tuple(pj) == session.PARAMETER_KEYS and tuple(pj["pooled"]) == session.POOLED_KEYS
        assert len(pj["windows_q50"]) == res["n"]
    assert tuple(res["gate"]) == session.GATE_KEYS
    assert tuple(res["windows"]) == session.WINDOW_KEYS
    assert len(res["gate"]["flag"]) == len(res["gate"]["p"]) == res["n"]
    assert res["n"] == S.windows()["n"] and res["n_post"] == M
    print("[T49e] the rate, the pitch, 5 unreadable recordings, the user's detection, 2 bad "
          "bundles refused; no extraction: %s; no window and a bad span refused; the record: "
          "%d keys, JSON round trip, excluded %s, span [0, %g], window_s %g"
          % (no_ext, len(res), res["excluded"], T, ws))


# ------------------------------------------------------------ T49f

def _poll_job(cl, h, jid, limit_s=600.0):
    t_end = time.time() + limit_s
    while True:
        st = cl.get("/api/jobs/" + jid, headers=h).get_json()
        if st["state"] in ("done", "failed", "cancelled") or time.time() > t_end:
            return st
        time.sleep(0.1)


def _at_evaluation_threads(fn):
    """Block 45's test's at_evaluation_threads, imported when the check runs. The number set is
    also the one torch gives to threads started later, as the server's worker."""
    @functools.wraps(fn)
    def check():
        _t45().at_evaluation_threads(fn)()
    return check


@_at_evaluation_threads
def test_t49f_progress():
    """T49f: block 49's amendment 2 (block 75, F1): windows and infer report
    block 71's record (operation, stages, order); their values do not depend
    on it; as jobs through block 50's app on the real session they end done
    with the result a direct call gives."""
    from sbitool import progress as PG
    from sbitool import server as SV
    from sbitool import session
    c = _case()
    S = _session()
    T = c["n_samples"] / FS
    M = int(S._bundle.manifest["M"])
    members = ["member %d of %d" % (k, M) for k in range(1, M + 1)]

    def stages_of(recs):
        seen = []
        for r in recs:
            if not seen or seen[-1] != r["stage"]:
                seen.append(r["stage"])
        return seen

    def check(recs, op, stages):
        assert recs, "no record given to progress"
        for r in recs:
            assert tuple(r) == PG.RECORD_KEYS, tuple(r)
            assert r["operation"] == op and r["n_stages"] == len(stages), r
            assert r["stage"] == stages[r["stage_index"] - 1], r
            assert r["total"] == 1 and r["done"] in (0, 1), r
            json.dumps(r, allow_nan=False)
        idx = [r["stage_index"] for r in recs]
        assert idx == sorted(idx), idx
        assert stages_of(recs) == list(stages), (stages_of(recs), stages)
        assert recs[-1]["done"] == 1 and recs[-1]["remaining_s"] == 0.0, recs[-1]

    # windows: three stages, the first call computes them, the second finds them kept
    recs = []
    w = S.windows(0.0, T, progress=recs.append)
    check(recs, "windows", ("regions", "trace", "cut"))
    assert w == S.windows(0.0, T) == _session().windows(0.0, T)
    recs2 = []
    S.windows(0.0, T, progress=recs2.append)
    check(recs2, "windows", ("regions", "trace", "cut"))
    # a refused span: refused before any record
    recs3 = []
    _refused(lambda: S.windows(0.0, T + 1.0, progress=recs3.append))
    assert recs3 == [], recs3
    _refused(lambda: S.windows(progress=5), ["progress"])
    # infer: one stage per member, the values unchanged
    recs = []
    got = S.infer(0.0, T, n_post=M, progress=recs.append)
    check(recs, "infer", members)
    assert got == S.infer(0.0, T, n_post=M)
    # as jobs through block 50's app (the worker passes progress=)
    app = SV.create_app({"session": S}, "tok")
    cl = app.test_client()
    h = {SV.TOKEN_HEADER: "tok"}
    for method, args, direct in (("windows", {"t0": 0.0, "t1": T}, w),
                                 ("infer", {"t0": 0.0, "t1": T, "n_post": M}, got)):
        r = cl.post("/api/jobs", data=json.dumps({"engine": "session", "method": method,
                                                  "args": args}),
                    headers=h, content_type="application/json")
        assert r.status_code == 202, (r.status_code, r.get_data(as_text=True))
        st = _poll_job(cl, h, r.get_json()["job"])
        assert st["state"] == "done", st
        assert st["result"] == json.loads(json.dumps(SV.encode(direct))), method
        last = st["progress"]
        assert last["operation"] == method and last["stage_index"] == last["n_stages"], last
        assert last["done"] == 1, last
    assert session.RESULT_KEYS == tuple(got)
    print("[T49f] windows: stages %s (twice; a bad span refused with no record); infer: %s, "
          "each of total 1 (infer.run has no hook per member, window or batch); values "
          "unchanged; both as jobs through block 50's app: done, results equal to direct calls"
          % (stages_of(recs2), members))


# ------------------------------------------------------------ T76 (block 76)

def _kept_case(S, c, t0, t1, n_post=None, seed=None, tag="76"):
    """S.infer on [t0, t1] written to a folder; (summary, the npz's arrays)."""
    out = _tmpdir("s76_" + tag)
    got = S.infer(t0, t1, n_post=n_post, seed=seed, out_dir=out)
    with np.load(os.path.join(out, "posterior.npz")) as z:
        A = {k: z[k] for k in z.files}
    return got, A, out


def test_t76a_windows():
    """T76a: window_posteriors and window_posterior against the session's
    posterior.npz (mapped to the result's coordinate); inferred(); the
    inference kept is gone after set_excluded; the refusals (SPEC block 76)."""
    from sbitool import session
    c = _case()
    T = c["n_samples"] / FS
    S = _session()
    M = int(S._bundle.manifest["M"])
    # nothing kept yet: every method that needs an inference refuses
    assert S.inferred() is None
    for fn in (S.window_posteriors, lambda: S.window_posterior(0), S.reproduce):
        _refused(fn, ["no inference: run infer first"])
    # bounds with lo != 0 on every axis set by the test (the fixture's all start at 0), and none
    cases = []
    S2 = _session()
    par = S2._bundle.manifest["parameters"]
    par["bounds"] = [[-1.0 - j, 2.0 + 3.0 * j] for j in range(len(par["names"]))]
    S3 = _session()
    S3._bundle.manifest["parameters"]["bounds"] = None
    n_rows, n_draw_cmp = 0, 0
    for SS, t0, t1, n_post, seed in ((S, 0.0, T, None, None), (S2, 0.0, T, 4 * M, 11),
                                     (S3, c["W"] / S.traces()["fs_ifr_hz"], T, None, 3)):
        got, A, _out = _kept_case(SS, c, t0, t1, n_post=n_post, seed=seed)
        bounds = SS._bundle.manifest["parameters"]["bounds"]
        p = A["draws"].shape[2]
        n, NP = A["draws"].shape[0], A["draws"].shape[1]
        inf = SS.inferred()
        assert inf == {"span": [t0, t1], "n_post": NP, "seed": got["seed"],
                       "batch": int(SS._bundle.manifest["sample"]["batch_rows"]),
                       "excluded": [], "n": n}, inf
        wp = SS.window_posteriors()
        assert wp["windows"] == got["windows"]
        assert wp["parameters"] == [{"name": a["name"], "unit": a["unit"]}
                                    for a in got["parameters"]]
        for q in ("q05", "q50", "q95"):
            want = np.stack([_phys(A[q][:, j], bounds, j) for j in range(p)], axis=1)
            assert _bits_equal(wp[q], want), q
        for j in range(p):
            assert wp["q50"][:, j].tolist() == got["parameters"][j]["windows_q50"], j
        assert _bits_equal(wp["contraction"], A["contraction"])
        assert _bits_equal(wp["gate_T"], A["gate_T"]) and _bits_equal(wp["gate_p"], A["gate_p"])
        assert _bits_equal(wp["flag"], A["gate_flag"])
        assert int(wp["flag"].sum()) == got["gate"]["n_flagged"]
        for row in range(n):
            for md in (1, 3, NP, 10 * NP):
                one = SS.window_posterior(row, max_draws=md)
                m = min(NP, md)
                want = np.stack([_phys(A["draws"][row, :m, j], bounds, j) for j in range(p)],
                                axis=1).astype(np.float32)
                assert _bits_equal(one["draws"], want) and one["draws"].shape == (m, p), (row, md)
                n_draw_cmp += 1
            one = SS.window_posterior(row)
            assert one["n_draws_total"] == NP and one["row"] == row
            assert one["window"] == {k: got["windows"][k][row] for k in WINDOW_KEYS76}
            for q in ("q05", "q50", "q95", "contraction"):
                assert _bits_equal(one[q], wp[q][row]), q
            assert one["gate_T"] == A["gate_T"][row] and one["gate_p"] == A["gate_p"][row]
            assert one["flag"] == bool(A["gate_flag"][row])
            assert [mm["member"] for mm in one["members"]] == list(range(M))
            total = 0
            for mm in one["members"]:
                k = mm["member"]
                assert mm["gate_t"] == A["gate_t"][k, row] and mm["gate_r"] == A["gate_r"][k, row]
                assert mm["gate_p"] == A["gate_p_member"][k, row]
                mine = [i for i in range(NP) if int(A["draw_member"][i]) == k]
                assert mm["n_draws"] == len(mine)
                total += mm["n_draws"]
                if mine:
                    by_hand = sum(float(A["logq_draws_own"][row, i]) for i in mine) / len(mine)
                    assert abs(mm["mean_logq_own"] - by_hand) <= 1e-9 * max(1.0, abs(by_hand)), \
                        (mm["mean_logq_own"], by_hand)
                else:
                    assert mm["mean_logq_own"] is None
            assert total == NP, (total, NP)
            n_rows += 1
        cases.append((got["coordinate"], n, NP))
        # refusals
        for bad in (-1, n, True, 0.5, "0"):
            _refused(lambda: SS.window_posterior(bad))
        for bad in (0, -3, 2.0, False):
            _refused(lambda: SS.window_posterior(0, max_draws=bad))
    # the same arrays through the codec of block 50 (JSON-serialisable after encoding)
    from sbitool import server as SV
    json.dumps(SV.encode(S.window_posteriors()), allow_nan=False)
    json.dumps(SV.encode(S.window_posterior(0)), allow_nan=False)
    # stale: set_excluded with a change drops the inference kept; without a change it stays
    before = S.inferred()
    S.set_excluded([])
    assert S.inferred() == before
    # a refused inference leaves the one kept as it was
    _refused(lambda: S.infer(0.1, 0.2), ["no window"])
    assert S.inferred() == before
    S.set_excluded([S.subregions()[0]["center"]])
    assert S.inferred() is None
    _refused(S.window_posteriors, ["no inference: run infer first"])
    _refused(S.reproduce, ["no inference: run infer first"])
    print("[T76a] %s: the quantiles mapped as windows_q50 (q50 bit for bit), contraction, gate "
          "and flags equal the npz; %d windows' members (n_draws sum to n_post, mean_logq_own by "
          "hand), %d draw slices bit for bit; refusals; stale after set_excluded, kept after a "
          "refused infer" % (cases, n_rows, n_draw_cmp))


WINDOW_KEYS76 = ("subregion", "window_idx", "t_start_s")


def test_t76b_model():
    """T76b: model() equal to the bundle's own reads; check [] on the
    fixture and non-empty on a damaged copy (SPEC block 76)."""
    from sbitool import bundle, card, infer, schema
    c = _case()
    S = _session()
    b = bundle.read(c["bpath"])
    mo = S.model()
    text = json.dumps(mo, allow_nan=False)
    assert json.loads(text) == mo
    from sbitool import session as SM     # block 88: the same answer without a session
    assert SM.model_of(b) == mo, "model_of(bundle) differs from Session.model()"
    assert set(mo) == {"bundle", "manifest", "card", "evaluation", "training", "check",
                       "software"}, sorted(mo)
    assert mo["bundle"] == {"path": b.path, "name": b.manifest["name"], "sha256": b.sha256,
                            "schema": b.manifest["schema"],
                            "size_bytes": os.path.getsize(c["bpath"])}, mo["bundle"]
    assert mo["bundle"]["schema"] == schema.BUNDLE_SCHEMA

    def js(v):
        return json.loads(json.dumps(v))
    assert mo["manifest"] == js(b.manifest)
    h, body = card.parse(b.card)
    assert mo["card"] == {"header": js(h), "body": body}
    assert mo["evaluation"] == js(b.sim_metrics())
    tr = b.training()
    assert tr is not None and mo["training"] == js(tr)
    assert mo["check"] == [] == bundle.check(c["bpath"])
    sw = mo["software"]
    assert sw["manifest"] == js(b.manifest["software"])
    assert set(sw["running"]) == set(sw["manifest"]) == set(schema.SOFTWARE_KEYS)
    assert sw["running"] == infer._software()
    # a damaged copy: opened intact, then rewritten with evaluation/sim.json one byte longer
    d = _tmpdir("s76b")
    cp = os.path.join(d, "copy.sbibundle")
    shutil.copyfile(c["bpath"], cp)
    from sbitool import session
    Sc = session.Session(cp, c["folder"], "ptrain", _options())
    import zipfile
    with zipfile.ZipFile(cp) as zf:
        members = [(i, zf.read(i.filename)) for i in zf.infolist()]
    with zipfile.ZipFile(cp, "w") as zf:      # the same members, sim.json one byte longer
        for i, data in members:
            zf.writestr(i, data + b" " if i.filename == "evaluation/sim.json" else data)
    md = Sc.model()
    json.dumps(md, allow_nan=False)
    assert md["check"] == bundle.check(cp) and md["check"], md["check"]
    assert md["evaluation"] is None, "a damaged member was read"
    assert md["manifest"] == mo["manifest"] and md["bundle"]["sha256"] == mo["bundle"]["sha256"]
    print("[T76b] model() equals the bundle's reads (manifest, card header and body, sim.json, "
          "training of %d members, software %s); check [] on the fixture; on a damaged copy: %r"
          % (len(tr["members"]), sorted(sw["running"]), md["check"][0][:100]))


def _run_line(line, out):
    """`line` run by a shell as given, in an environment that says nothing of threads ("python3"
    is this test's interpreter); the arrays of <out>/posterior.npz."""
    import subprocess
    bin_ = os.path.join(_tmpdir("s76c_bin"), "bin")
    os.makedirs(bin_)
    os.symlink(sys.executable, os.path.join(bin_, "python3"))
    env = {k: v for k, v in os.environ.items() if not k.endswith("_NUM_THREADS")}
    env["PATH"] = bin_ + os.pathsep + env["PATH"]
    p = subprocess.run(["sh", "-c", line], cwd=_REPO, capture_output=True, text=True, env=env,
                       timeout=600)
    assert p.returncode == 0, (p.returncode, p.stdout[-2000:], p.stderr[-2000:])
    assert "INFER OK" in p.stdout, p.stdout
    with np.load(os.path.join(out, "posterior.npz")) as z:
        return {k: z[k] for k in z.files}


@_at_evaluation_threads
def test_t76c_reproduce():
    """T76c: reproduce()'s line, run by a shell as given into a temporary
    folder when nothing is not_expressed, writes the session's posterior bit
    for bit, whatever number of torch threads the session sampled with and in
    whichever thread; with a span and an exclusion it says so (SPEC block 76)."""
    import shlex
    import threading
    import torch
    c = _case()
    T = c["n_samples"] / FS
    S = _session()
    M = int(S._bundle.manifest["M"])
    got, A, _out = _kept_case(S, c, None, None, n_post=2 * M, seed=5, tag="76c")
    out = os.path.join(_tmpdir("s76c_cmd"), "OUT")
    r = S.reproduce(out_dir=out)
    assert set(r) == {"argv", "line", "covers", "not_expressed", "threads"}, sorted(r)
    assert r["not_expressed"] == [], r["not_expressed"]
    n_thr = torch.get_num_threads()
    assert r["threads"] == n_thr and "torch threads" in r["covers"], (r["threads"], n_thr)
    assert r["line"] == "OMP_NUM_THREADS=%d %s" % (n_thr, shlex.join(r["argv"])), r["line"]
    argv = r["argv"]
    assert argv[:4] == ["python3", "-m", "sbitool", "infer"], argv
    assert argv[argv.index("--bundle") + 1] == S._bundle.path
    assert argv[argv.index("--recording") + 1] == os.path.abspath(c["folder"])
    assert argv[argv.index("--adapter") + 1] == "ptrain"
    assert argv[argv.index("--n-post") + 1] == str(2 * M) and argv[argv.index("--seed") + 1] == "5"
    assert argv[argv.index("--out") + 1] == out
    opts = [argv[i + 1] for i, a in enumerate(argv) if a == "--option"]
    assert sorted(opts) == sorted("%s=%s" % (k, json.dumps(v)) for k, v in _options().items())

    def equal(A, B, what):
        assert sorted(B) == sorted(A), (what, sorted(B), sorted(A))
        for k in A:
            assert _bits_equal(A[k], B[k]), "%s: the command's %s is not the session's" % (what, k)
    equal(A, _run_line(r["line"], out), "%d threads" % n_thr)
    # the session at another number: the line names that one, and still gives the session's arrays
    other = 1 if n_thr != 1 else 2
    torch.set_num_threads(other)
    try:
        _got, A2, _out = _kept_case(S, c, None, None, n_post=2 * M, seed=5, tag="76c_other")
    finally:
        torch.set_num_threads(n_thr)
    out2 = os.path.join(_tmpdir("s76c_cmd"), "OUT")
    r2 = S.reproduce(out_dir=out2)              # asked for at n_thr: the number is the inference's
    assert r2["threads"] == other and r2["line"].startswith("OMP_NUM_THREADS=%d python3 " % other)
    equal(A2, _run_line(r2["line"], out2), "%d threads" % other)
    differ = [k for k in A if not _bits_equal(A[k], A2[k])]    # a fact of the CPU: not asserted
    # sampled in a worker thread whose number is not this thread's: the line names the worker's
    got_w = {}

    def work():
        torch.set_num_threads(other)
        got_w["threads"] = torch.get_num_threads()
        got_w["case"] = _kept_case(S, c, None, None, n_post=2 * M, seed=5, tag="76c_worker")
    w = threading.Thread(target=work)
    w.start()
    w.join()
    here = torch.get_num_threads()
    torch.set_num_threads(n_thr)
    assert got_w["threads"] == other and "case" in got_w, got_w
    assert here == n_thr, "the worker's number is this thread's too: nothing is tested"
    out3 = os.path.join(_tmpdir("s76c_cmd"), "OUT")
    r3 = S.reproduce(out_dir=out3)
    assert r3["threads"] == other and r3["line"].startswith("OMP_NUM_THREADS=%d python3 " % other)
    equal(got_w["case"][1], _run_line(r3["line"], out3), "a worker thread")
    # an inference kept without the number: the line as it was, no number invented
    del S._kept["threads"]
    r4 = S.reproduce(out_dir=out3)
    assert r4["threads"] is None and r4["line"] == shlex.join(r3["argv"]), r4
    assert r4["argv"] == r3["argv"] and "torch threads" not in r4["covers"], r4
    # a span and an exclusion: named, nothing invented
    S.infer(1.0, T, n_post=M)
    ne = S.reproduce()["not_expressed"]
    assert len(ne) == 1 and ne[0].startswith("span [1.0, "), ne
    ex = [S.subregions()[0]["center"]]
    S.set_excluded(ex)
    S.infer(n_post=M)
    ne = S.reproduce()["not_expressed"]
    assert len(ne) == 1 and ne[0].startswith("excluded electrodes %s" % ex), ne
    assert S.reproduce()["argv"][-1] == "OUT"
    print("[T76c] %r: run as given, posterior.npz equals the session's (%d arrays bit for bit), at "
          "%d and %d threads and from a worker thread; between the two numbers %d arrays differ "
          "here; a span and an exclusion are named in not_expressed"
          % (r["line"][:120], len(A), n_thr, other, len(differ)))


def test_t76d_batch():
    """T76d: a stated fact, not a setting (SPEC block 76, issue 1): infer.run
    with a batch below n gives other draws; every batch >= n gives the
    default's arrays bit for bit. The session always uses the bundle's batch."""
    import inspect
    from sbitool import infer, session
    c = _case()
    S = c["S"]
    assert "batch" not in inspect.signature(session.Session.infer).parameters
    w, ids, _fs, _n = _block44(c)
    n = int(w.shape[0])
    default = int(S._bundle.manifest["sample"]["batch_rows"])
    A0 = infer.run(S._bundle, w, log=_quiet)["arrays"]
    Ab = infer.run(S._bundle, w, batch=default, log=_quiet)["arrays"]
    assert all(_bits_equal(Ab[k], A0[k]) for k in infer.ARRAYS)
    if n < 2:
        raise unittest.SkipTest("the fixture has %d window: no batch below n" % n)
    below = infer.run(S._bundle, w, batch=max(1, n // 2), log=_quiet)["arrays"]
    assert not _bits_equal(below["draws"], A0["draws"]), \
        "a batch below n left the draws as they were"
    big = [n, n + 1, 4 * n]
    if default >= n:
        for b in big:
            Ax = infer.run(S._bundle, w, batch=b, log=_quiet)["arrays"]
            same = [k for k in infer.ARRAYS if _bits_equal(Ax[k], A0[k])]
            assert same == list(infer.ARRAYS), ("batch %d" % b,
                                                sorted(set(infer.ARRAYS) - set(same)))
        note = "batches %s >= n: every array bit for bit the default's" % big
    else:
        note = "the bundle's batch %d < n %d: the batches >= n not compared with it" % (default, n)
    print("[T76d] n %d, the bundle's batch %d; batch %d: draws differ (largest %.3g); %s"
          % (n, default, max(1, n // 2), float(np.abs(below["draws"] - A0["draws"]).max()), note))


CHECKS = [("test_t49a_describe", test_t49a_describe),
          ("test_t49b_statistics", test_t49b_statistics),
          ("test_t49c_exclusion", test_t49c_exclusion),
          ("test_te1_dropped", test_te1_dropped),
          ("test_t49d_windows", test_t49d_windows),
          ("test_t49e_record", test_t49e_record),
          ("test_t49f_progress", test_t49f_progress),
          ("test_t76a_windows", test_t76a_windows),
          ("test_t76b_model", test_t76b_model),
          ("test_t76c_reproduce", test_t76c_reproduce),
          ("test_t76d_batch", test_t76d_batch)]


def main():
    rows, bad = [], 0
    t0 = time.time()
    only = set(sys.argv[1:])
    try:
        for name, fn in CHECKS:
            if only and name not in only:
                continue
            t1 = time.time()
            try:
                fn()
                rows.append((name, "PASS", "", time.time() - t1))
            except NotImplementedError as exc:
                bad += 1
                rows.append((name, "TODO", str(exc), time.time() - t1))
            except unittest.SkipTest as exc:
                rows.append((name, "SKIP", str(exc), time.time() - t1))
            except AssertionError as exc:
                bad += 1
                rows.append((name, "FAIL", str(exc)[:3000], time.time() - t1))
            except Exception:
                bad += 1
                rows.append((name, "ERROR", traceback.format_exc()[-3000:], time.time() - t1))
    finally:
        _cleanup()
    print("| check | result | seconds |")
    print("|---|---|---|")
    for name, res, msg, dt in rows:
        print("| %s | %s | %.1f |" % (name, res, dt))
    for name, res, msg, dt in rows:
        if msg:
            print("\n== %s: %s\n%s" % (name, res, msg))
    print("\n%d of %d checks pass in %.0f s" % (sum(1 for r in rows if r[1] == "PASS"), len(rows),
                                               time.time() - t0))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
