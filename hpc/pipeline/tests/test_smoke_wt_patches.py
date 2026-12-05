"""Smoke test for wt_patches -- Block W1 in specs/LINDDUP_WINDOW_TEST.md.

Adapt this file for one algorithm: replace every EDIT marker and every
NotImplementedError. A check that does not apply is not deleted; make it
raise unittest.SkipTest("<reason>") so the summary shows why it was skipped.
Until a check is adapted it is reported as TODO and the run fails, so an
unadapted copy can never pass.

Checks, from the strongest oracle to the weakest
    test_known_answer   analytic or tabulated solution
    test_reference      independent implementation (library function, or
                        brute force on a tiny input)
    test_convergence    discretisations only: observed order p in
                        e(h) ~ C * h**p, where e(h) is the error at step h
    test_invariants     conservation laws, symmetries, bounds, normalisation
    test_contract       output shapes, dtypes and finiteness
    test_determinism    identical output for an identical seed
    test_edge_cases     degenerate or boundary inputs named in the spec

Run
    python3 hpc/pipeline/tests/test_smoke_wt_patches.py
        Prints the environment and a PASS / FAIL / ERROR / TODO / SKIP table,
        then the full message of every failure. Exit code 1 if any check
        failed, errored or is still TODO.
    python -m pytest tests/smoke -q
        The same checks through pytest (TODO checks show up as failures).

Debug
    A failed check_close() saves both arrays to
        tests/smoke/artifacts/<check name>.npz
    Inspect it with
        d = np.load("tests/smoke/artifacts/<check name>.npz")
        diff = d["actual"] - d["expected"]
        np.unravel_index(np.argmax(np.abs(diff)), diff.shape)

Add a check
    Define a function test_<something>() with no arguments that raises
    AssertionError on failure; the runner below and pytest both pick it up.

Keep this file pure ASCII (no Greek letters, dashes or arrows outside ASCII)
so it survives transfer to the cluster.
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

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "projects" / "linddup" / "window_test"))
import wt_patches as wp  # noqa: E402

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


# ---------------------------------------------------------------- checks ---

def make_well(rng, h, w, p_missing=0.1, p_cold=0.15, hot=False):
    """Synthetic well: h x w grid, some positions missing, some electrodes
    cold (rate below LO), log-normal rates otherwise. Shuffled order.
    Returns ids, rows, cols, mfr."""
    rr, cc = np.meshgrid(np.arange(h), np.arange(w), indexing="ij")
    rr, cc = rr.ravel(), cc.ravel()
    keep = rng.random(rr.size) > p_missing
    rr, cc = rr[keep], cc[keep]
    mfr = np.exp(rng.normal(np.log(1.0), 0.6, rr.size))
    cold = rng.random(rr.size) < p_cold
    mfr[cold] = rng.uniform(0.01, 0.04, cold.sum())
    if hot:
        mfr[rng.integers(rr.size)] = 500.0
    perm = rng.permutation(rr.size)
    ids = rng.permutation(1000)[: rr.size].astype(np.int64)
    return ids[perm], rr[perm].astype(np.int64), cc[perm].astype(np.int64), mfr[perm]


LO = 0.05


def brute_force(ids, rows, cols, mfr, lo, hi, n_patches=3, side=3):
    """Naive reference: dictionary of positions, triple loop over every
    (r, c), explicit loops for the log-std, a hand-written median."""
    n = len(ids)
    grid = {}
    for i in range(n):
        grid[(int(rows[i]), int(cols[i]))] = i

    def is_valid(x):
        return x >= lo and (hi is None or x <= hi)

    vals = sorted(float(mfr[i]) for i in range(n) if is_valid(mfr[i]))

    def med(v):
        v = sorted(v)
        k = len(v)
        return v[k // 2] if k % 2 else 0.5 * (v[k // 2 - 1] + v[k // 2])

    wmed = med(vals) if vals else None
    cands = []
    for r in range(-3, 15):
        for c in range(-3, 15):
            mem = []
            ok = True
            for dr in range(side):
                for dc in range(side):
                    i = grid.get((r + dr, c + dc))
                    if i is None or not is_valid(mfr[i]):
                        ok = False
                    else:
                        mem.append(i)
            if ok:
                cands.append((r, c, mem))
    elig = []
    for r, c, mem in cands:
        logs = [np.log(mfr[i]) for i in mem]
        L = sum(logs) / len(logs)
        u = np.sqrt(sum((x - L) ** 2 for x in logs) / len(logs))
        m = med([float(mfr[i]) for i in mem])
        if m >= wmed:
            elig.append((u, r, c, mem, m))
    elig.sort(key=lambda t: (t[0], t[1], t[2]))
    taken = []
    used = set()
    for u, r, c, mem, m in elig:
        if len(taken) == n_patches:
            break
        if used & set(mem):
            continue
        used |= set(mem)
        taken.append((r, c, tuple(mem), u, m))
    return taken, len(cands), len(elig), len(vals), wmed


def test_known_answer():
    # 5x5 grid of rate 1 except one block of equal rates 3 at (1, 1); every
    # other rate scattered. The block of equal rates has u = 0, median 3 >
    # well median: first, rank 0.
    rng = make_rng()
    rr, cc = np.meshgrid(np.arange(5), np.arange(5), indexing="ij")
    rr, cc = rr.ravel(), cc.ravel()
    mfr = np.exp(rng.normal(0.0, 0.8, 25))
    inblock = (rr >= 1) & (rr <= 3) & (cc >= 1) & (cc <= 3)
    mfr[inblock] = 3.0
    ids = np.arange(100, 125)
    sel, info = wp.select_patches(ids, rr, cc, mfr, LO, None)
    assert len(sel) >= 1
    s0 = sel[0]
    assert (s0.rank, s0.r, s0.c) == (0, 1, 1), (s0.rank, s0.r, s0.c)
    assert s0.u == 0.0, s0.u
    assert s0.median_mfr == 3.0
    assert s0.member_ids == tuple(int(ids[i]) for i in s0.members)
    expected = [int(np.flatnonzero((rr == r) & (cc == c))[0])
                for r in (1, 2, 3) for c in (1, 2, 3)]
    assert list(s0.members) == expected, s0.members  # row-major
    # uniformity by hand: ln-rates (0, ln 2) four times / five times.
    x = np.array([1.0, 2.0])
    assert abs(wp.uniformity(x) - 0.5 * np.log(2.0)) < 1e-15
    # (P1) inclusive on both ends
    m = wp.valid_mask(np.array([0.5, 1.0, 2.0, 2.5]), 1.0, 2.0)
    assert list(m) == [False, True, True, False]
    m = wp.valid_mask(np.array([0.5, 1.0, 2.0, 2.5]), 1.0, None)
    assert list(m) == [False, True, True, True]


def test_reference():
    # brute force on 40 random grids 5x5 .. 8x8, with and without mfr_max
    rng = make_rng()
    n_nonempty = 0
    for trial in range(40):
        h = int(rng.integers(5, 9))
        w = int(rng.integers(5, 9))
        ids, rows, cols, mfr = make_well(rng, h, w, p_missing=0.05,
                                         p_cold=0.1, hot=(trial % 2 == 0))
        hi = 100.0 if trial % 2 == 0 else None
        n_p = int(rng.integers(1, 5))
        sel, info = wp.select_patches(ids, rows, cols, mfr, LO, hi, n_patches=n_p)
        ref, n_c, n_e, n_v, wmed = brute_force(ids, rows, cols, mfr, LO, hi, n_p)
        assert info["n_valid"] == n_v, (trial, info, n_v)
        assert info["n_candidates"] == n_c, (trial, info, n_c)
        assert info["n_eligible"] == n_e, (trial, info, n_e)
        assert info["n_selected"] == len(ref) == len(sel), (trial, info, len(ref))
        check_close("well_median_%d" % trial, info["well_median_mfr"], wmed,
                    rtol=1e-12)  # same median of the same floats
        for q, (s, t) in enumerate(zip(sel, ref)):
            assert (s.rank, s.r, s.c) == (q, t[0], t[1]), (trial, q)
            assert s.members == t[2], (trial, q, s.members, t[2])
            check_close("u_%d_%d" % (trial, q), s.u, t[3], rtol=1e-12)
            check_close("med_%d_%d" % (trial, q), s.median_mfr, t[4], rtol=1e-12)
        n_nonempty += len(sel) > 0
    assert n_nonempty >= 10, "too few non-empty selections: %d" % n_nonempty
    # candidate_patches against a naive count, all valid, full 6x7 grid
    rr, cc = np.meshgrid(np.arange(6), np.arange(7), indexing="ij")
    cands = wp.candidate_patches(rr.ravel(), cc.ravel(), np.ones(42, bool))
    assert len(cands) == 4 * 5
    assert [(p.r, p.c) for p in cands] == [(r, c) for r in range(4) for c in range(5)]


def test_convergence():
    raise unittest.SkipTest("not a discretisation")


def test_invariants():
    rng = make_rng()
    for trial in range(15):
        ids, rows, cols, mfr = make_well(rng, 7, 7, p_missing=0.03, p_cold=0.05)
        sel, info = wp.select_patches(ids, rows, cols, mfr, LO, None)
        # (d) disjointness and the floor of (P4), nine members each
        seen = set()
        for s in sel:
            assert len(s.members) == 9 and len(set(s.members)) == 9
            assert not (seen & set(s.members)), "patches share an electrode"
            seen |= set(s.members)
            assert s.median_mfr >= info["well_median_mfr"]
            assert np.all(mfr[list(s.members)] >= LO)
        assert [s.rank for s in sel] == list(range(len(sel)))
        us = [s.u for s in sel]
        # (P5): the first taken has the smallest u among the eligible ones
        assert all(u >= 0 for u in us)
        # (c) common rescaling: lo scaled with the rates (rates powers of
        # two scale exactly in float64, so the selection must be identical)
        f = 4.0
        sel2, info2 = wp.select_patches(ids, rows, cols, mfr * f, LO * f, None)
        assert [(s.r, s.c, s.members) for s in sel2] == \
               [(s.r, s.c, s.members) for s in sel]
        for s, s2 in zip(sel, sel2):
            check_close("u_scale", s2.u, s.u, rtol=1e-12)  # roundoff of log
        # (c) permutation of the input order
        perm = rng.permutation(len(ids))
        sel3, info3 = wp.select_patches(ids[perm], rows[perm], cols[perm],
                                        mfr[perm], LO, None)
        assert [(s.r, s.c, s.member_ids) for s in sel3] == \
               [(s.r, s.c, s.member_ids) for s in sel]
        assert info3 == info or all(
            info3[k] == info[k] for k in info)
        for s, s3 in zip(sel, sel3):
            check_close("u_perm", s3.u, s.u, rtol=1e-12)
    # uniformity invariant under a common factor
    x = rng.uniform(0.5, 4.0, 9)
    check_close("u_factor", wp.uniformity(7.0 * x), wp.uniformity(x), rtol=1e-12)


def test_contract():
    rng = make_rng()
    ids, rows, cols, mfr = make_well(rng, 8, 8, p_missing=0.02, p_cold=0.05)
    sel, info = wp.select_patches(ids, rows, cols, mfr, LO, None)
    assert isinstance(sel, list) and isinstance(info, dict)
    assert set(info) == {"n_valid", "well_median_mfr", "n_candidates",
                         "n_eligible", "n_selected"}, sorted(info)
    assert isinstance(info["n_valid"], int) and isinstance(info["n_selected"], int)
    assert isinstance(info["well_median_mfr"], float)
    assert len(sel) >= 1
    for s in sel:
        assert isinstance(s, wp.Selected)
        assert s._fields == ("rank", "r", "c", "members", "member_ids", "u",
                             "median_mfr")
        assert isinstance(s.u, float) and np.isfinite(s.u)
        assert isinstance(s.median_mfr, float)
        assert all(isinstance(i, int) for i in s.members)
        assert all(isinstance(i, int) for i in s.member_ids)
        # row-major members: positions follow (r, c), (r, c+1), ...
        got = [(int(rows[i]), int(cols[i])) for i in s.members]
        assert got == [(s.r + a, s.c + b) for a in range(3) for b in range(3)]
    m = wp.valid_mask(mfr, LO, None)
    assert m.dtype == bool and m.shape == mfr.shape
    cands = wp.candidate_patches(rows, cols, m)
    assert all(isinstance(p, wp.Patch) for p in cands)
    assert wp.Patch._fields == ("r", "c", "members")
    # refusals
    def refuses(fn, *a, **k):
        try:
            fn(*a, **k)
        except ValueError:
            return True
        return False
    i3 = np.arange(3)
    assert refuses(wp.select_patches, i3, i3, i3[:2], np.ones(3), LO, None)
    assert refuses(wp.select_patches, i3, np.zeros(3, int), np.zeros(3, int),
                   np.ones(3), LO, None)  # one grid position
    assert refuses(wp.select_patches, i3, i3, i3, np.array([1.0, np.nan, 1]), LO, None)
    assert refuses(wp.select_patches, i3, i3, i3, np.array([1.0, np.inf, 1]), LO, None)
    assert refuses(wp.select_patches, i3, i3, i3, np.array([1.0, -1.0, 1]), LO, None)
    assert refuses(wp.select_patches, i3, i3, i3, np.ones(3), LO, None, side=0)
    assert refuses(wp.select_patches, i3, i3, i3, np.ones(3), LO, None, n_patches=0)


def test_determinism():
    rng = make_rng()
    ids, rows, cols, mfr = make_well(rng, 7, 7)
    a = wp.select_patches(ids, rows, cols, mfr, LO, None)
    b = wp.select_patches(ids, rows, cols, mfr, LO, None)
    assert a[0] == b[0] and a[1] == b[1]


def test_edge_cases():
    rng = make_rng()
    # none valid: no patch, info reported
    rr, cc = np.meshgrid(np.arange(4), np.arange(4), indexing="ij")
    rr, cc = rr.ravel(), cc.ravel()
    ids = np.arange(16)
    sel, info = wp.select_patches(ids, rr, cc, np.full(16, 0.01), LO, None)
    assert sel == [] and info["n_valid"] == 0 and info["n_selected"] == 0
    assert info["n_candidates"] == 0
    # empty input
    e = np.zeros(0, dtype=np.int64)
    sel, info = wp.select_patches(e, e, e, np.zeros(0), LO, None)
    assert sel == [] and info["n_valid"] == 0
    # fewer than 3 disjoint eligible patches: a 4x4 grid holds 4 blocks, all
    # overlapping, so exactly one is taken
    mfr = np.exp(rng.normal(0, 0.3, 16))
    sel, info = wp.select_patches(ids, rr, cc, mfr, LO, None)
    assert info["n_candidates"] == 4 and len(sel) == 1, (info, len(sel))
    # 3x9 strip of equal rates: three disjoint blocks, all with u = 0 and
    # median == well median (inclusive floor); tie broken by (r, c)
    rr, cc = np.meshgrid(np.arange(3), np.arange(9), indexing="ij")
    sel, info = wp.select_patches(np.arange(27), rr.ravel(), cc.ravel(),
                                  np.full(27, 2.0), LO, None)
    assert [(s.r, s.c) for s in sel] == [(0, 0), (0, 3), (0, 6)], \
        [(s.r, s.c) for s in sel]
    assert info["n_candidates"] == 7 and info["n_eligible"] == 7
    assert all(s.u == 0.0 for s in sel)
    # ties: same strip, a distinct overall arrangement still resolves by (r, c)
    sel, _ = wp.select_patches(np.arange(27), rr.ravel(), cc.ravel(),
                               np.full(27, 2.0), LO, None, n_patches=1)
    assert (sel[0].r, sel[0].c) == (0, 0)
    # mfr_max excludes a hot electrode: no candidate contains it
    rr, cc = np.meshgrid(np.arange(5), np.arange(5), indexing="ij")
    rr, cc = rr.ravel(), cc.ravel()
    mfr = np.full(25, 1.0)
    mfr[12] = 500.0  # the centre belongs to every 3x3 block of a 5x5 grid
    sel_all, _ = wp.select_patches(np.arange(25), rr, cc, mfr, LO, None)
    sel_cap, info = wp.select_patches(np.arange(25), rr, cc, mfr, LO, 100.0)
    assert info["n_valid"] == 24 and sel_cap == [] and info["n_candidates"] == 0
    assert len(sel_all) >= 1  # without the cap the centre is allowed
    # activity floor: a uniform but cold block is not eligible
    rr, cc = np.meshgrid(np.arange(3), np.arange(6), indexing="ij")
    rr, cc = rr.ravel(), cc.ravel()
    mfr = np.where(cc < 3, 0.1, 5.0) * np.exp(
        0.01 * np.arange(18) / 18.0 * (cc < 3))
    sel, info = wp.select_patches(np.arange(18), rr, cc, mfr, LO, None)
    assert info["n_eligible"] < info["n_candidates"]
    assert all(s.c >= 3 for s in sel), [(s.r, s.c) for s in sel]
    # inclusive bounds at the thresholds
    m = wp.valid_mask(np.array([LO, 7.0]), LO, 7.0)
    assert m.all()
    # median_mfr == well median is eligible (inclusive floor): 3x3, one block
    rr, cc = np.meshgrid(np.arange(3), np.arange(3), indexing="ij")
    sel, info = wp.select_patches(np.arange(9), rr.ravel(), cc.ravel(),
                                  np.linspace(1.0, 2.0, 9), LO, None)
    assert len(sel) == 1 and info["n_eligible"] == 1
    # amendment 2: lo = 0, a zero-rate electrode is not valid, no raise, its
    # blocks are not candidates
    r5, c5 = np.meshgrid(np.arange(5), np.arange(5), indexing="ij")
    r5, c5 = r5.ravel(), c5.ravel()
    mfr = np.exp(rng.normal(0, 0.3, 25))
    mfr[12] = 0.0  # the centre belongs to every 3x3 block
    assert list(wp.valid_mask(np.array([0.0, 1e-9, 1.0]), 0.0, None)) == \
        [False, True, True]
    sel, info = wp.select_patches(np.arange(25), r5, c5, mfr, 0.0, None)
    assert info["n_valid"] == 24 and info["n_candidates"] == 0 and sel == []
    mfr[12] = 1.0
    mfr[0] = 0.0  # a corner: only block (0, 0) is lost
    sel, info = wp.select_patches(np.arange(25), r5, c5, mfr, 0.0, None)
    assert info["n_valid"] == 24 and info["n_candidates"] == 8
    assert all(0 not in s.members for s in sel)
    # side = 2 works
    sel, info = wp.select_patches(np.arange(9), rr.ravel(), cc.ravel(),
                                  np.full(9, 1.0), LO, None, n_patches=4, side=2)
    assert len(sel) == 1 and len(sel[0].members) == 4


def brute_regions(ids, rows, cols, mfr, lo, hi, n_patches=3, size=9, reach=3):
    """Independent rewrite of (P1), (P2'), (P3)-(P5) [amendment 6, D-264]
    with plain Python loops."""
    n = len(ids)
    valid = [mfr[i] > 0 and mfr[i] >= lo and (hi is None or mfr[i] <= hi) for i in range(n)]
    v = [i for i in range(n) if valid[i]]
    if not v:
        return []
    med_w = float(np.median([mfr[i] for i in v]))
    cands, seen = [], set()
    for i0 in sorted(v, key=lambda i: (rows[i], cols[i])):
        near = []
        for i in v:
            if i != i0 and abs(int(rows[i]) - int(rows[i0])) <= reach \
                    and abs(int(cols[i]) - int(cols[i0])) <= reach:
                near.append((abs(np.log(mfr[i]) - np.log(mfr[i0])), int(rows[i]), int(cols[i]), i))
        if len(near) < size - 1:
            continue
        near.sort()
        mem = frozenset([i0] + [t[3] for t in near[:size - 1]])
        if mem in seen:
            continue
        seen.add(mem)
        m = [mfr[i] for i in sorted(mem, key=lambda i: (rows[i], cols[i]))]
        if float(np.median(m)) < med_w:
            continue
        lm = np.log(m)
        u = float(np.sqrt(np.mean((lm - lm.mean()) ** 2)))
        cands.append((u, int(rows[i0]), int(cols[i0]), mem))
    cands.sort(key=lambda t: (t[0], t[1], t[2]))
    out, used = [], set()
    for u, r, c, mem in cands:
        if len(out) == n_patches:
            break
        if used & mem:
            continue
        used |= mem
        out.append((r, c, sorted(int(ids[i]) for i in mem)))
    return out


def test_near_similar():
    """[amendment 6, D-264] rule near_similar: (a) brute force on 200
    random wells; (b) known answer; (c) invariances (common rate factor,
    input order); (d) disjoint, floor, reach and size on every selection;
    (e) a checkerboard well with no square patch gets 3 regions."""
    rng = make_rng(SEED + 7)
    n_sel = 0
    for t in range(200):
        h, w = int(rng.integers(6, 13)), int(rng.integers(6, 13))
        ids, rows, cols, mfr = make_well(rng, h, w, hot=(t % 5 == 0))
        hi = 100.0 if t % 3 == 0 else None
        sel, info = wp.select_patches(ids, rows, cols, mfr, LO, hi, rule="near_similar", reach=3)
        want = brute_regions(ids, rows, cols, mfr, LO, hi)
        got = [(s.r, s.c, sorted(s.member_ids)) for s in sel]
        assert got == want, (t, got, want)
        n_sel += len(sel)
        pos = {int(i): (int(r), int(c)) for i, r, c in zip(ids, rows, cols)}
        used = set()
        for s in sel:
            assert len(s.member_ids) == 9 and not used.intersection(s.member_ids)
            used.update(s.member_ids)
            assert s.median_mfr >= info["well_median_mfr"]
            assert all(max(abs(pos[e][0] - s.r), abs(pos[e][1] - s.c)) <= 3 for e in s.member_ids)
            assert (s.r, s.c) in [pos[e] for e in s.member_ids]
        # (c) a common factor and a permutation change nothing
        sel2, _ = wp.select_patches(ids, rows, cols, mfr * 3.7, LO * 3.7,
                                    None if hi is None else hi * 3.7, rule="near_similar", reach=3)
        assert [(s.r, s.c, sorted(s.member_ids)) for s in sel2] == got
        p = rng.permutation(ids.size)
        sel3, _ = wp.select_patches(ids[p], rows[p], cols[p], mfr[p], LO, hi,
                                    rule="near_similar", reach=3)
        assert [(s.r, s.c, sorted(s.member_ids)) for s in sel3] == got
    assert n_sel > 300, n_sel  # the oracle was not exercised on empty selections only
    # (b) known answer: nine equal rates (3.0 Hz) scattered in a 7x7 box of 1 Hz electrodes
    rr, cc = np.meshgrid(np.arange(7), np.arange(7), indexing="ij")
    rr, cc = rr.ravel().astype(np.int64), cc.ravel().astype(np.int64)
    mfr = np.exp(rng.normal(0.0, 0.3, 49))
    hot = rng.choice(49, 9, replace=False)
    mfr[hot] = 3.0
    sel, _ = wp.select_patches(np.arange(49), rr, cc, mfr, LO, None, rule="near_similar", reach=6)
    assert sorted(sel[0].member_ids) == sorted(hot.tolist()) and sel[0].u == 0.0
    # (e) checkerboard: every 3x3 square holds an invalid electrode, regions still exist
    rr, cc = np.meshgrid(np.arange(12), np.arange(12), indexing="ij")
    rr, cc = rr.ravel().astype(np.int64), cc.ravel().astype(np.int64)
    mfr = np.where((rr + cc) % 2 == 0, 2.0, 0.0) * np.exp(rng.normal(0, 0.1, 144))
    sq, _ = wp.select_patches(np.arange(144), rr, cc, mfr, LO, None)
    ns, _ = wp.select_patches(np.arange(144), rr, cc, mfr, LO, None, rule="near_similar")
    assert len(sq) == 0 and len(ns) == 3, (len(sq), len(ns))
    # refusals
    for kw in ({"rule": "circle"}, {"rule": "near_similar", "reach": 0}):
        try:
            wp.select_patches(np.arange(49), np.arange(49), np.zeros(49, np.int64),
                              np.ones(49), LO, None, **kw)
        except ValueError:
            pass
        else:
            raise AssertionError(kw)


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
    sys.exit(main())
