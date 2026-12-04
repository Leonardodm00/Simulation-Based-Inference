#!/usr/bin/env python3
"""Block L2 of specs/LINDDUP_FIRST_LOOK.md (D-252): per well, the parameter
vectors J (joint MAP among candidates, (E3)) and S (best single window,
(E4)), mapped to the ANN's coordinates and physical units ((E5)-(E7)) and
checked against the ANN campaign's manifests and iteration files; the
per-well posterior summaries (E8).

    python3 look_vectors.py --look-config <look_config.json> --control-cls C
        [--config ... --eval-config ...]   (accepted and ignored)

Writes <out_root>/ann/ann_parameter_sets.csv and .json, and
posterior_wells.csv. Pass line: LOOK VECTORS OK: ...; exit 2 on the
arguments, 3 on a refusal (REFUSE: <why>, nothing written).

Pure ASCII, LF only.
"""

import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import look_common as LC  # noqa: E402

SCHEMA = "linddup_ann_sets/1"


def to_coord(u, bounds):
    """(E5): t = lo + u (hi - lo), axis by axis. u (..., p) array in the unit
    box; bounds (p, 2) [lo_k, hi_k]; returns float64 of u's shape."""
    raise NotImplementedError("block L2")


def to_physical(t, log_mask):
    """(E6): v = exp(t) on the axes where log_mask (p,) bool is True, v = t
    elsewhere; t (..., p); returns float64 of t's shape, in unit_k."""
    raise NotImplementedError("block L2")


def select_J(cand_well, cand_joint):
    """(E3): {well: index into the candidate arrays of the highest
    cand_joint among that well's candidates}, ties to the lowest index."""
    raise NotImplementedError("block L2")


def select_S(well, contaminated, logq_draws):
    """(E4): {well: (window index, draw index)} of the highest logq_draws over
    the well's non-contaminated windows; ties to the lowest window index in
    the given (bank) order, then the lowest draw index. Wells with no
    non-contaminated window are absent."""
    raise NotImplementedError("block L2")


def ann_columns(manifests, iter_files, names, bounds):
    """The ANN checks 1-3 of the Block L2 entry. manifests, iter_files: lists
    of paths; names (p,) the bank's axis names; bounds (p, 2). Returns dict
    cols (name -> column in the n_dims vectors, the 13 free axes), log_mask
    (p,) bool, units (p,) str ('1' for conn_prob), s (p,) float (NaN for
    conn_prob), theta_const (n_dims,), params_const (n_dims,), n_dims,
    files_read. LC.LookRefuse on any failed check."""
    raise NotImplementedError("block L2")


def run(look_path, control_cls, log=print):
    """Reads the shards, checks the ANN files, selects, writes the outputs;
    returns the json dict. LC.LookRefuse on a refusal, nothing written."""
    raise NotImplementedError("block L2")


def main(argv=None):
    """The command line; returns the exit code (0, 2 or 3)."""
    raise NotImplementedError("block L2")


if __name__ == "__main__":
    sys.exit(main())
