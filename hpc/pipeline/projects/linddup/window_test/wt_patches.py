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


def valid_mask(mfr, lo, hi):
    """(n,) bool: (P1), lo <= mfr and (hi is None or mfr <= hi), inclusive.
    mfr (n,) float64 [Hz]."""
    raise NotImplementedError


def candidate_patches(rows, cols, valid, side=3):
    """list of Patch: (P2), every (r, c) whose side x side block holds
    side*side electrodes, all valid. rows, cols (n,) int grid positions;
    valid (n,) bool."""
    raise NotImplementedError


def uniformity(mfr_members):
    """float: (P3), the population standard deviation (ddof 0) of the
    natural log of the members' MFRs."""
    raise NotImplementedError


def select_patches(ids, rows, cols, mfr, lo, hi, n_patches=3, side=3):
    """(list of Selected, info dict): (P1)-(P5). ids (n,) int electrode
    indices; rows, cols (n,) int; mfr (n,) float64 [Hz]; lo, hi the rate
    thresholds [Hz] (hi None = none). info: n_valid, well_median_mfr,
    n_candidates, n_eligible, n_selected."""
    raise NotImplementedError
