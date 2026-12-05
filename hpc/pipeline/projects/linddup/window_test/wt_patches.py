"""Block W1 (specs/LINDDUP_WINDOW_TEST.md sec. 2.1 and 6): the regions of a
well, the most uniform ones above the well's median rate, disjoint (D-257).
rule "square": contiguous side x side blocks of valid electrodes (P2);
rule "near_similar" [amendment 6, D-264]: a seed electrode and the
side*side - 1 valid electrodes within `reach` grid steps (Chebyshev) whose
rates are closest to the seed's (P2').

CONTRACT (wave 1): the signatures below are fixed. Pure functions of their
arguments: numpy only; no file, no print.

Pure ASCII, LF only.
"""

from collections import namedtuple

import numpy as np

# r, c: the block's top-left grid position (rule "square") or the seed's
# position (rule "near_similar"); members: positions (indices into
# the input arrays) in row-major order
Patch = namedtuple("Patch", "r c members")
# rank: 0, 1, ... in the order taken (P5); member_ids: the electrode indices;
# u: (P3); median_mfr: the median MFR of the members [Hz]
Selected = namedtuple("Selected", "rank r c members member_ids u median_mfr")


def _int_array(name, a):
    a = np.asarray(a)
    if a.ndim != 1:
        raise ValueError("%s must be 1-D, got shape %s" % (name, a.shape))
    if not np.issubdtype(a.dtype, np.integer):
        raise ValueError("%s must be an integer array, got %s" % (name, a.dtype))
    return a.astype(np.int64)


def _check_grid(rows, cols):
    """rows, cols as int64 arrays; refuse unequal lengths and duplicated
    grid positions."""
    rows = _int_array("rows", rows)
    cols = _int_array("cols", cols)
    if rows.shape != cols.shape:
        raise ValueError("rows and cols differ in length: %d, %d"
                         % (rows.size, cols.size))
    pos = set(zip(rows.tolist(), cols.tolist()))
    if len(pos) != rows.size:
        raise ValueError("two electrodes on one grid position")
    return rows, cols


def valid_mask(mfr, lo, hi):
    """(n,) bool: (P1), mfr > 0 and lo <= mfr and (hi is None or mfr <= hi),
    the band inclusive (amendment 2, D-261: a silent electrode is never
    valid, whatever lo). mfr (n,) float64 [Hz]."""
    mfr = np.asarray(mfr, dtype=np.float64)
    if mfr.ndim != 1:
        raise ValueError("mfr must be 1-D, got shape %s" % (mfr.shape,))
    ok = (mfr > 0.0) & (mfr >= lo)
    if hi is not None:
        ok &= mfr <= hi
    return ok


def candidate_patches(rows, cols, valid, side=3):
    """list of Patch: (P2), every (r, c) whose side x side block holds
    side*side electrodes, all valid. rows, cols (n,) int grid positions;
    valid (n,) bool. Ordered by (r, c) ascending; members are positions
    (indices into the input arrays) in row-major order."""
    if side < 1:
        raise ValueError("side must be >= 1, got %r" % (side,))
    rows, cols = _check_grid(rows, cols)
    valid = np.asarray(valid)
    if valid.shape != rows.shape:
        raise ValueError("valid differs in length from rows")
    valid = valid.astype(bool)
    if rows.size == 0:
        return []
    at = {(int(r), int(c)): i for i, (r, c) in enumerate(zip(rows, cols))}
    r0, r1 = int(rows.min()), int(rows.max())
    c0, c1 = int(cols.min()), int(cols.max())
    out = []
    for r in range(r0, r1 - side + 2):
        for c in range(c0, c1 - side + 2):
            members = []
            for dr in range(side):
                for dc in range(side):
                    i = at.get((r + dr, c + dc))
                    if i is None or not valid[i]:
                        break
                    members.append(i)
                else:
                    continue
                break
            else:
                out.append(Patch(r, c, tuple(members)))
    return out


def candidate_regions(rows, cols, valid, mfr, size=9, reach=3):
    """list of Patch: (P2') [amendment 6, D-264], one per valid seed e0
    with at least size - 1 valid electrodes e != e0 at Chebyshev distance
    max(|r_e - r_e0|, |c_e - c_e0|) <= reach: the seed and the size - 1 of
    them with the smallest |ln MFR_e - ln MFR_e0|, ties by (r_e, c_e).
    r, c = the seed's position; members in row-major order. Ordered by the
    seed's (r, c); a member set reached from two seeds is kept once, with
    the first seed. mfr (n,) float64 [Hz], positive where valid."""
    if size < 1 or reach < 1:
        raise ValueError("size and reach must be >= 1, got %r, %r" % (size, reach))
    rows, cols = _check_grid(rows, cols)
    valid = np.asarray(valid).astype(bool)
    mfr = np.asarray(mfr, dtype=np.float64)
    if valid.shape != rows.shape or mfr.shape != rows.shape:
        raise ValueError("valid and mfr must have the length of rows")
    vi = np.flatnonzero(valid)
    out, seen = [], set()
    for i0 in sorted(vi.tolist(), key=lambda i: (rows[i], cols[i])):
        near = [i for i in vi.tolist() if i != i0 and
                max(abs(rows[i] - rows[i0]), abs(cols[i] - cols[i0])) <= reach]
        if len(near) < size - 1:
            continue
        l0 = np.log(mfr[i0])
        near.sort(key=lambda i: (abs(np.log(mfr[i]) - l0), rows[i], cols[i]))
        members = tuple(sorted([i0] + near[:size - 1], key=lambda i: (rows[i], cols[i])))
        if members in seen:  # one region per member set: the first seed in (r, c) keeps it
            continue
        seen.add(members)
        out.append(Patch(int(rows[i0]), int(cols[i0]), members))
    return out


def uniformity(mfr_members):
    """float: (P3), the population standard deviation (ddof 0) of the
    natural log of the members' MFRs. Refuses a non-positive rate (the log
    is undefined)."""
    x = np.asarray(mfr_members, dtype=np.float64)
    if x.size == 0 or not np.all(np.isfinite(x)) or np.any(x <= 0.0):
        raise ValueError("uniformity needs finite, strictly positive rates")
    return float(np.std(np.log(x), ddof=0))


def select_patches(ids, rows, cols, mfr, lo, hi, n_patches=3, side=3, rule="square", reach=3):
    """(list of Selected, info dict): (P1)-(P5); rule "square" (P2) or
    "near_similar" (P2', size side*side within reach). ids (n,) int electrode
    indices; rows, cols (n,) int; mfr (n,) float64 [Hz]; lo, hi the rate
    thresholds [Hz] (hi None = none). info: n_valid, well_median_mfr,
    n_candidates, n_eligible, n_selected."""
    if side < 1:
        raise ValueError("side must be >= 1, got %r" % (side,))
    if n_patches < 1:
        raise ValueError("n_patches must be >= 1, got %r" % (n_patches,))
    if rule not in ("square", "near_similar"):
        raise ValueError("rule must be 'square' or 'near_similar', got %r" % (rule,))
    ids = _int_array("ids", ids)
    rows, cols = _check_grid(rows, cols)
    mfr = np.asarray(mfr, dtype=np.float64)
    if mfr.ndim != 1:
        raise ValueError("mfr must be 1-D, got shape %s" % (mfr.shape,))
    if not (ids.shape == rows.shape == mfr.shape):
        raise ValueError("ids, rows, cols, mfr differ in length")
    if not np.all(np.isfinite(mfr)) or np.any(mfr < 0.0):
        raise ValueError("mfr must be finite and non-negative")

    valid = valid_mask(mfr, lo, hi)
    n_valid = int(valid.sum())
    info = {"n_valid": n_valid,
            "well_median_mfr": float("nan"),
            "n_candidates": 0, "n_eligible": 0, "n_selected": 0}
    if n_valid == 0:
        return [], info
    well_median = float(np.median(mfr[valid]))
    info["well_median_mfr"] = well_median

    if rule == "square":
        cands = candidate_patches(rows, cols, valid, side=side)
    else:
        cands = candidate_regions(rows, cols, valid, mfr, size=side * side, reach=reach)
    info["n_candidates"] = len(cands)
    scored = []
    for p in cands:
        m = mfr[list(p.members)]
        med = float(np.median(m))
        if med >= well_median:  # (P4), inclusive
            scored.append((uniformity(m), p.r, p.c, p.members, med))
    info["n_eligible"] = len(scored)
    scored.sort(key=lambda t: (t[0], t[1], t[2]))  # (P5)

    taken = []
    used = set()
    for u, r, c, members, med in scored:
        if len(taken) >= n_patches:
            break
        if used.intersection(members):
            continue
        used.update(members)
        taken.append(Selected(
            rank=len(taken), r=int(r), c=int(c), members=tuple(members),
            member_ids=tuple(int(ids[i]) for i in members),
            u=float(u), median_mfr=med))
    info["n_selected"] = len(taken)
    return taken, info
