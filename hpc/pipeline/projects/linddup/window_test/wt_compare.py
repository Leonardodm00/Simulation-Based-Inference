#!/usr/bin/env python3
"""Block W4 (specs/LINDDUP_WINDOW_TEST.md sec. 2.3 and 6): the comparison of
the first look's outputs over the window test's variants and the baseline --
the gate per window, per well and per condition, the agreement of a well's
windows on the readable axes, and the scale test (D-257).

    python3 wt_compare.py --wt-config <wt_config.json> [--variants R,E,...]

Writes <out_root>/compare/; last line `WT COMPARE OK`.

CONTRACT (wave 1): the signatures below are fixed.

Pure ASCII, LF only.
"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import wt_common as WC  # noqa: E402


def gate_sets(gate_role, z_idx, z):
    """(z_ref, z_rank, z_null), each (M, N, d_z): the evaluation's gate
    rows by role (ev_gate.ROLE_REF, ROLE_RANK, ROLE_NULL), role_z =
    gate_role[z_idx]; z (M, n_z, d_z)."""
    raise NotImplementedError


def gate_windows(sets, z_test, factors, alpha):
    """dict of (n,) arrays T, p (float64), flag (bool): (C1) by
    ev_gate.gate; flag = p < alpha. z_test (M, n, d_z)."""
    raise NotImplementedError


def well_table(ids, gate, medians, axes):
    """pandas DataFrame, one row per well: (C2), (C3). ids: dict of (n,)
    arrays well, cls, subregion, window_idx; gate: gate_windows' dict;
    medians (n, |axes|) the per-window posterior medians (unit box)."""
    raise NotImplementedError


def condition_table(wells, control_cls):
    """pandas DataFrame, one row per (variant, condition): (C4)."""
    raise NotImplementedError


def scale_table(ref, scaled, axes):
    """pandas DataFrame: (C5) for one scaled variant against R. ref,
    scaled: dicts with ids (well, cls, subregion, window_idx), z (M, n,
    d_z), medians (n, |axes|); rows matched on (well, subregion,
    window_idx)."""
    raise NotImplementedError


def main(argv=None):
    raise NotImplementedError


if __name__ == "__main__":
    sys.exit(main())
