"""Block W1 (specs/LINDDUP_WINDOW_TEST.md sec. 2.1 and 6): the patches of a
well -- among its contiguous side x side blocks of valid electrodes, the most
uniform ones above the well's median rate, disjoint (D-257).

CONTRACT (wave 1): the signatures below are fixed. Pure functions of their
arguments: numpy only; no file, no print.

Pure ASCII, LF only.
"""

from collections import namedtuple

import numpy as np

# r, c: the block's top-left grid position; members: positions (indices into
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


def uniformity(mfr_members):
    """float: (P3), the population standard deviation (ddof 0) of the
    natural log of the members' MFRs. Refuses a non-positive rate (the log
    is undefined)."""
    x = np.asarray(mfr_members, dtype=np.float64)
    if x.size == 0 or not np.all(np.isfinite(x)) or np.any(x <= 0.0):
        raise ValueError("uniformity needs finite, strictly positive rates")
    return float(np.std(np.log(x), ddof=0))


def select_patches(ids, rows, cols, mfr, lo, hi, n_patches=3, side=3):
    """(list of Selected, info dict): (P1)-(P5). ids (n,) int electrode
    indices; rows, cols (n,) int; mfr (n,) float64 [Hz]; lo, hi the rate
    thresholds [Hz] (hi None = none). info: n_valid, well_median_mfr,
    n_candidates, n_eligible, n_selected."""
    if side < 1:
        raise ValueError("side must be >= 1, got %r" % (side,))
    if n_patches < 1:
        raise ValueError("n_patches must be >= 1, got %r" % (n_patches,))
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

    cands = candidate_patches(rows, cols, valid, side=side)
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
