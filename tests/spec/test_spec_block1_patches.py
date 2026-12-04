"""Spec-derived tests of W1 (specs/LINDDUP_WINDOW_TEST.md sec. 2.1, Block W1).
Expected values come from a naive reading of (P1)-(P5), not from the code."""
import math
import numpy as np
import pytest
from numpy.testing import assert_allclose
import wt_patches as WP


def naive(ids, rows, cols, mfr, lo, hi, n_patches=3, side=3):
    """Brute-force (P1)-(P5) with plain Python."""
    n = len(ids)
    valid = [mfr[i] >= lo and (hi is None or mfr[i] <= hi) for i in range(n)]
    pos = {(rows[i], cols[i]): i for i in range(n)}
    vm = sorted(mfr[i] for i in range(n) if valid[i])
    if not vm:
        return [], 0, float("nan"), 0, 0
    k = len(vm)
    med = vm[k // 2] if k % 2 else 0.5 * (vm[k // 2 - 1] + vm[k // 2])
    cands = []
    for r in range(0, max(rows) + 1):
        for c in range(0, max(cols) + 1):
            mem = []
            ok = True
            for dr in range(side):
                for dc in range(side):
                    i = pos.get((r + dr, c + dc))
                    if i is None or not valid[i]:
                        ok = False
                    else:
                        mem.append(i)
            if ok:
                cands.append((r, c, mem))
    elig = []
    for r, c, mem in cands:
        m = sorted(mfr[i] for i in mem)
        pm = m[4]  # 9 members: the middle value
        if side != 3:
            raise NotImplementedError
        if pm >= med:
            L = sum(math.log(mfr[i]) for i in mem) / 9
            u = math.sqrt(sum((math.log(mfr[i]) - L) ** 2 for i in mem) / 9)
            elig.append((u, r, c, mem))
    elig.sort(key=lambda t: (t[0], t[1], t[2]))
    taken, used = [], set()
    for u, r, c, mem in elig:
        if len(taken) == n_patches:
            break
        if used & set(mem):
            continue
        used |= set(mem)
        taken.append((r, c, mem, u))
    return taken, sum(valid), med, len(cands), len(elig)


def make_grid(rng, h, w, p_missing=0.1):
    ids, rows, cols = [], [], []
    k = 0
    for r in range(h):
        for c in range(w):
            k += 1
            if rng.random() > p_missing:
                ids.append(100 + r * w + c)
                rows.append(r)
                cols.append(c)
    return np.array(ids), np.array(rows), np.array(cols)


@pytest.mark.parametrize("seed", range(40))
def test_brute_force(seed):
    rng = np.random.default_rng(seed)
    h, w = rng.integers(5, 9, size=2)
    ids, rows, cols = make_grid(rng, h, w, 0.05)
    # lognormal rates with a narrow spread so that many patches are eligible
    mfr = np.exp(rng.normal(0.5, 0.3, size=len(ids)))
    # a few invalid (below threshold) and one above hi
    lo, hi = 1.0, (4.0 if seed % 2 else None)
    sel, info = WP.select_patches(ids, rows, cols, mfr, lo, hi)
    taken, nv, med, nc, ne = naive(ids.tolist(), rows.tolist(), cols.tolist(), mfr.tolist(), lo, hi)
    assert info["n_valid"] == nv
    assert info["n_candidates"] == nc and info["n_eligible"] == ne
    assert info["n_selected"] == len(sel) == len(taken)
    if nv:
        assert_allclose(info["well_median_mfr"], med, rtol=1e-12)  # float64 roundoff
    for s, (r, c, mem, u) in zip(sel, taken):
        assert (s.r, s.c) == (r, c)
        assert list(s.members) == mem
        assert list(s.member_ids) == [int(ids[i]) for i in mem]
        assert_allclose(s.u, u, rtol=1e-12)
    assert [s.rank for s in sel] == list(range(len(sel)))


def test_known_uniform_block_first():
    # 6x6 grid, all rates 1..; one block of equal rates above the median
    h = w = 6
    rows, cols = np.meshgrid(np.arange(h), np.arange(w), indexing="ij")
    rows, cols = rows.ravel(), cols.ravel()
    ids = np.arange(rows.size)
    rng = np.random.default_rng(1)
    mfr = np.exp(rng.normal(0, 0.5, size=rows.size))
    block = (rows >= 2) & (rows <= 4) & (cols >= 1) & (cols <= 3)
    mfr[block] = 50.0  # well above any other (median of valid is much lower)
    sel, info = WP.select_patches(ids, rows, cols, mfr, 0.0 + 1e-9, None)
    assert (sel[0].r, sel[0].c) == (2, 1)
    assert sel[0].u == 0.0 or sel[0].u < 1e-15
    assert sorted(sel[0].member_ids) == sorted(ids[block].tolist())
    assert list(sel[0].members) == sorted(sel[0].members, key=lambda i: (rows[i], cols[i]))


def test_scale_and_permutation_invariance():
    rng = np.random.default_rng(7)
    ids, rows, cols = make_grid(rng, 7, 7, 0.05)
    mfr = np.exp(rng.normal(0.5, 0.3, size=len(ids)))
    s0, i0 = WP.select_patches(ids, rows, cols, mfr, 0.0, None)
    # common factor: lo scaled too. 2.0 is a power of two so the log shift is exact
    s1, i1 = WP.select_patches(ids, rows, cols, mfr * 2.0, 0.0, None)
    assert [(s.r, s.c) for s in s0] == [(s.r, s.c) for s in s1]
    for a, b in zip(s0, s1):
        assert_allclose(a.u, b.u, rtol=1e-9, atol=1e-12)  # log shift cancels, roundoff only
    perm = rng.permutation(len(ids))
    s2, i2 = WP.select_patches(ids[perm], rows[perm], cols[perm], mfr[perm], 0.0, None)
    assert [(s.r, s.c) for s in s0] == [(s.r, s.c) for s in s2]
    for a, b in zip(s0, s2):
        assert a.member_ids == b.member_ids
        assert_allclose(a.u, b.u, rtol=1e-12)
    assert i0 == i2


def test_disjoint_floor_everywhere():
    for seed in range(30):
        rng = np.random.default_rng(seed + 500)
        ids, rows, cols = make_grid(rng, 8, 8, 0.0)
        mfr = np.exp(rng.normal(0.0, 0.2, size=len(ids)))
        sel, info = WP.select_patches(ids, rows, cols, mfr, 0.0, None, n_patches=4)
        used = set()
        for s in sel:
            assert not used & set(s.members)
            used |= set(s.members)
            assert s.median_mfr >= info["well_median_mfr"]
            assert len(s.members) == 9


def test_edge_none_few_and_hi():
    rows, cols = np.meshgrid(np.arange(3), np.arange(3), indexing="ij")
    rows, cols = rows.ravel(), cols.ravel()
    ids = np.arange(9)
    mfr = np.full(9, 2.0)
    # one candidate only: median == well median -> inclusive -> eligible
    sel, info = WP.select_patches(ids, rows, cols, mfr, 1.0, None)
    assert len(sel) == 1 and info["n_eligible"] == 1
    # one electrode below threshold -> no candidate
    mfr2 = mfr.copy(); mfr2[4] = 0.5
    sel, info = WP.select_patches(ids, rows, cols, mfr2, 1.0, None)
    assert sel == [] and info["n_candidates"] == 0 and info["n_valid"] == 8
    # mfr_max excludes a hot electrode; inclusive at the ends
    mfr3 = mfr.copy(); mfr3[0] = 9.0
    sel, info = WP.select_patches(ids, rows, cols, mfr3, 1.0, 8.0)
    assert sel == []
    sel, info = WP.select_patches(ids, rows, cols, mfr3, 1.0, 9.0)
    assert len(sel) == 1
    # lo inclusive
    sel, info = WP.select_patches(ids, rows, cols, mfr, 2.0, None)
    assert len(sel) == 1
    # nothing valid at all
    sel, info = WP.select_patches(ids, rows, cols, mfr, 5.0, None)
    assert sel == [] and info["n_valid"] == 0


def test_ties_broken_by_rc():
    # 3x4 grid of identical rates: candidates at (0,0) and (0,1) tie (u = 0)
    rows, cols = np.meshgrid(np.arange(3), np.arange(4), indexing="ij")
    rows, cols = rows.ravel(), cols.ravel()
    ids = np.arange(12)
    sel, info = WP.select_patches(ids, rows, cols, np.full(12, 3.0), 1.0, None)
    assert (sel[0].r, sel[0].c) == (0, 0) and len(sel) == 1
    # shuffled input order must not change that
    p = np.random.default_rng(0).permutation(12)
    sel, _ = WP.select_patches(ids[p], rows[p], cols[p], np.full(12, 3.0), 1.0, None)
    assert (sel[0].r, sel[0].c) == (0, 0)


def test_refusals():
    rows, cols = np.meshgrid(np.arange(3), np.arange(3), indexing="ij")
    rows, cols = rows.ravel(), cols.ravel()
    ids = np.arange(9); mfr = np.full(9, 2.0)
    with pytest.raises(ValueError):
        WP.select_patches(ids[:8], rows, cols, mfr, 1.0, None)
    with pytest.raises(ValueError):
        WP.select_patches(ids, np.r_[rows[:8], rows[0]], np.r_[cols[:8], cols[0]], mfr, 1.0, None)
    for bad in (np.nan, -1.0, np.inf):
        m = mfr.copy(); m[3] = bad
        with pytest.raises(ValueError):
            WP.select_patches(ids, rows, cols, m, 1.0, None)
    with pytest.raises(ValueError):
        WP.select_patches(ids, rows, cols, mfr, 1.0, None, side=0)
    with pytest.raises(ValueError):
        WP.select_patches(ids, rows, cols, mfr, 1.0, None, n_patches=0)


def test_zero_rate_valid_when_lo_zero():
    """P1 says valid iff lo <= MFR: lo = 0 makes a silent electrode valid; P3's log is then undefined.
    The spec is silent; record what the code does (must not crash silently with a wrong number)."""
    rows, cols = np.meshgrid(np.arange(3), np.arange(3), indexing="ij")
    rows, cols = rows.ravel(), cols.ravel()
    mfr = np.full(9, 2.0); mfr[0] = 0.0
    try:
        sel, info = WP.select_patches(np.arange(9), rows, cols, mfr, 0.0, None)
        print("returned", sel, info)
    except ValueError as e:
        print("ValueError:", e)
