#!/usr/bin/env python3
"""Block L3 of specs/LINDDUP_FIRST_LOOK.md (D-252): the figures of the first
look -- the embeddings (each member's PCA, control and DUP windows over
held-out simulations), the per-well posteriors in physical units with the
vectors J and S, and the vectors by condition.

    python3 look_figures.py --look-config <look_config.json> --control-cls C
        [--config ... --eval-config ...]   (accepted and ignored)

Writes <out_root>/figures/<name>.png and .pdf and FIGURES.md. Pass line:
LOOK FIGURES OK: <n> figure(s); exit 2 on the arguments, 3 on a refusal
(REFUSE: <why>).

Inputs (read as files): block L1's shards (samples/look_sample_s<k>.npz and
.json, k = 0..n_shards-1) and block L2's ann/posterior_wells.csv,
ann/ann_parameter_sets.csv and ann/ann_parameter_sets.json (its `axes`,
which must be the shards', and `log_axes`, the names of the axes on a log
axis: amendment 1, D-254). From block L2 only to_coord (E5) and
to_physical (E6) are imported. Every input is read and checked before
anything is written; each file goes to <name>.tmp and is renamed.

It computes nothing scientific but the PCA of the embeddings (scikit-learn):
the quantiles, J and S are block L2's, read from its CSVs. The style is the
evaluation's (ev_figures, ev_rec_figures): a condition takes the colour and
marker of ev_rec_figures._cls_style at its rank (0 control, 1 DUP), gray
for the simulated reference rows, text in the ink colours, no title inside
the image, one legend per figure below the panels.

Pure ASCII, LF only.
"""

import argparse
import csv
import json
import os
import sys
import time

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import look_common as LC  # noqa: E402

LC.eval_imports()

import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

import ev_figures as F21  # noqa: E402  (the evaluation's style, colours and panels)
import ev_rec_figures as R37  # noqa: E402  (_cls_style, _well_order, _finish)
from look_vectors import to_coord, to_physical  # noqa: E402  (block L2's (E5), (E6))

FIGURES = ("look_emb_pca", "look_posteriors_wells", "look_vectors_by_condition")
CONTROL_LABEL = "control (unreliable, D-171)"
DUP_LABEL = "DUP"
CONDITION_SHORT = ("control", "DUP")        # above a panel's groups of wells
FORMATS = ("png", "pdf")
DPI = 200
FIGURES_INDEX = "FIGURES.md"

# block L1's npz keys that L3 reads (the shard's table), and the json's
SHARD_KEYS = ("rows", "cls", "well", "batch", "contaminated", "z", "z_sim")
SHARD_AGREE = ("ensemble", "bank", "M", "p", "n_shards", "axes")
# block L2's posterior_wells.csv columns, and the fixed columns that open
# ann_parameter_sets.csv (in order; then u_<name>, then <name>_<unit>)
PW_COLUMNS = ("well", "cls", "condition", "batch", "axis", "unit", "n_windows", "n_draws",
              "q05", "q50", "q95", "u_q05", "u_q50", "u_q95", "J", "S")
SET_FIXED = ("set_id", "kind", "well", "cls", "condition", "reliability", "batch", "n_windows",
             "source_row", "source_subregion", "source_window_idx", "cand_rank",
             "logq_own_nats", "joint_nats", "joint_per_window_nats")

# the layout (inches) and the marks
EMB_W, EMB_H = 2.5, 2.4
AXIS_H = 2.0
VEC_W = 2.3
RING = 2.2                  # a contaminated window's ring, times its dot's size (as the gate's)
JITTER = 0.18               # half-width of the jitter on x, look_vectors_by_condition
J_MARKER, S_MARKER = "D", "x"


# ---------------------------------------------------------------- conditions

def condition_rank(cls, control_cls):
    """0 for the control class C, 1 for every other class (DUP); an array of
    classes gives an int64 array."""
    return np.where(np.asarray(cls, dtype=np.int64) == int(control_cls), 0, 1).astype(np.int64)


def condition_name(cls, control_cls):
    """Block L2's `condition` column: "control" if cls == C, else "DUP"."""
    return "control" if int(cls) == int(control_cls) else "DUP"


def condition_label(rank):
    """A condition in a legend."""
    return CONTROL_LABEL if int(rank) == 0 else DUP_LABEL


# ---------------------------------------------------------------- loading

def _num(s, path):
    """A CSV float; an empty field is NaN; LC.LookRefuse on anything else
    that is not a number."""
    s = s.strip()
    try:
        return float("nan") if s == "" else float(s)
    except ValueError:
        raise LC.LookRefuse("%s: %r is not a number" % (path, s))


def _int(s, path):
    """A CSV integer; LC.LookRefuse if it is not one."""
    try:
        return int(s)
    except ValueError:
        raise LC.LookRefuse("%s: %r is not an integer" % (path, s))


def load_shards(cfg):
    """Block L1's shards, every k in 0..n_shards-1, the windows put in bank
    order. Returns dict: names (p,), bounds (p, 2) float64 (the ANN
    coordinate's box), M, rows, cls, well, batch (n,) int64, contaminated
    (n,) bool, z (M, n, d_z) float64, z_sim (M, n_ref, d_z) float64 (the
    shards' reference rows in shard order), json0 (shard 0's json).
    LC.LookRefuse when a shard is absent or the shards disagree."""
    n_shards = int(cfg["n_shards"])
    jsons, arrs = [], []
    for k in range(n_shards):
        npz, jsn = LC.sample_paths(cfg, k)
        for f in (jsn, npz):
            if not os.path.isfile(f):
                raise LC.LookRefuse("shard %d: %s is absent (block L1's look_sample.py --shard %d "
                                    "first)" % (k, f, k))
        try:
            with open(jsn) as fh:
                j = json.load(fh)
        except (OSError, ValueError) as exc:
            raise LC.LookRefuse("shard %d: cannot read %s: %s" % (k, jsn, exc))
        miss = [key for key in SHARD_AGREE if key not in j]
        if miss:
            raise LC.LookRefuse("shard %d: %s has no %s" % (k, jsn, ", ".join(miss)))
        with np.load(npz, allow_pickle=False) as z:
            miss = [key for key in SHARD_KEYS if key not in z.files]
            if miss:
                raise LC.LookRefuse("shard %d: %s has no %s" % (k, npz, ", ".join(miss)))
            arrs.append(dict((key, z[key]) for key in SHARD_KEYS))
        jsons.append(j)
    j0 = jsons[0]
    for k, j in enumerate(jsons[1:], start=1):
        for key in SHARD_AGREE:
            if j[key] != j0[key]:
                raise LC.LookRefuse("shards 0 and %d disagree on %r" % (k, key))
    if int(j0["n_shards"]) != n_shards:
        raise LC.LookRefuse("the shards were written for n_shards %s, the look config has %d"
                            % (j0["n_shards"], n_shards))
    names = [str(s) for s in j0["axes"]["names"]]
    if j0["axes"].get("bounds") is None:
        raise LC.LookRefuse("the shards' axes have no bounds (the simulated bank's sidecar)")
    bounds = np.asarray(j0["axes"]["bounds"], dtype=np.float64)
    p, M = len(names), int(j0["M"])
    if bounds.shape != (p, 2) or p != int(j0["p"]):
        raise LC.LookRefuse("the shards' axes: %d names, bounds of shape %s, p %s"
                            % (p, bounds.shape, j0["p"]))
    d_z = None
    for k, a in enumerate(arrs):
        n = a["rows"].shape[0]
        for key in ("cls", "well", "batch", "contaminated"):
            if a[key].shape != (n,):
                raise LC.LookRefuse("shard %d: %s has shape %s, rows (%d,)"
                                    % (k, key, a[key].shape, n))
        for key, n_ in (("z", n), ("z_sim", None)):
            s = a[key].shape
            if len(s) != 3 or s[0] != M or (n_ is not None and s[1] != n_):
                raise LC.LookRefuse("shard %d: %s has shape %s (M %d, %s rows)"
                                    % (k, key, s, M, n_ if n_ is not None else "n_ref"))
            if d_z is None:
                d_z = s[2]
            if s[2] != d_z:
                raise LC.LookRefuse("shard %d: %s has embedding size %d, not %d"
                                    % (k, key, s[2], d_z))
    rows = np.concatenate([a["rows"] for a in arrs]).astype(np.int64)
    n_ref = sum(a["z_sim"].shape[1] for a in arrs)
    if d_z < 2 or rows.size + n_ref < 2:
        raise LC.LookRefuse("no PCA of 2 components: embedding size %d, %d window(s), %d "
                            "reference row(s)" % (d_z, rows.size, n_ref))
    order = np.argsort(rows, kind="stable")
    if np.unique(rows).size != rows.size:
        raise LC.LookRefuse("a real-bank row is in two shards")
    out = {"names": names, "bounds": bounds, "M": M, "rows": rows[order], "json0": j0}
    for key in ("cls", "well", "batch"):
        out[key] = np.concatenate([a[key] for a in arrs]).astype(np.int64)[order]
    out["contaminated"] = np.concatenate([a["contaminated"] for a in arrs]).astype(bool)[order]
    out["z"] = np.concatenate([a["z"] for a in arrs], axis=1).astype(np.float64)[:, order]
    out["z_sim"] = np.concatenate([a["z_sim"] for a in arrs], axis=1).astype(np.float64)
    return out


def load_posterior_wells(path, names, control_cls):
    """Block L2's posterior_wells.csv as dict: wells [{well, cls, batch,
    rank}] (wells ascending), units (p,) str, and q05, q50, q95, J, S
    (n_wells, p) float64 in unit_k (NaN where a field is empty).
    LC.LookRefuse when the file is absent, a column or a (well, axis) row is
    missing, or a row contradicts the control class."""
    if not os.path.isfile(path):
        raise LC.LookRefuse("%s is absent (block L2's look_vectors.py first)" % path)
    with open(path, newline="") as fh:
        rd = csv.DictReader(fh)
        miss = [c for c in PW_COLUMNS if c not in (rd.fieldnames or [])]
        if miss:
            raise LC.LookRefuse("%s: no column %s" % (path, ", ".join(miss)))
        recs = list(rd)
    col = dict((n, k) for k, n in enumerate(names))
    info, vals, units = {}, {}, [None] * len(names)
    for r in recs:
        ax = r["axis"]
        if ax not in col:
            raise LC.LookRefuse("%s: axis %r is not one of the shards' axes" % (path, ax))
        w, c, b = _int(r["well"], path), _int(r["cls"], path), _int(r["batch"], path)
        if r["condition"] != condition_name(c, control_cls):
            raise LC.LookRefuse("%s: well %d of class %d is %r, the control class is %d"
                                % (path, w, c, r["condition"], control_cls))
        if info.setdefault(w, (c, b)) != (c, b):
            raise LC.LookRefuse("%s: well %d has two classes or batches" % (path, w))
        k = col[ax]
        if units[k] is None:
            units[k] = r["unit"]
        elif units[k] != r["unit"]:
            raise LC.LookRefuse("%s: axis %s has units %r and %r" % (path, ax, units[k], r["unit"]))
        if (w, k) in vals:
            raise LC.LookRefuse("%s: well %d, axis %s twice" % (path, w, ax))
        vals[(w, k)] = [_num(r[q], path) for q in ("q05", "q50", "q95", "J", "S")]
    wells = sorted(info)
    if not wells:
        raise LC.LookRefuse("%s has no row" % path)
    out = dict((q, np.full((len(wells), len(names)), np.nan)) for q in ("q05", "q50", "q95", "J", "S"))
    for i, w in enumerate(wells):
        for k in range(len(names)):
            if (w, k) not in vals:
                raise LC.LookRefuse("%s: well %d has no row for axis %s" % (path, w, names[k]))
            for q, v in zip(("q05", "q50", "q95", "J", "S"), vals[(w, k)]):
                out[q][i, k] = v
    out["wells"] = [{"well": w, "cls": info[w][0], "batch": info[w][1],
                     "rank": int(condition_rank(info[w][0], control_cls))} for w in wells]
    out["units"] = units
    return out


def load_sets(path, names, control_cls):
    """Block L2's ann_parameter_sets.csv as dict: wells (n,) int64 ascending
    (the wells with at least one row), cls, rank (same), J and S (n, p)
    float64 -- the physical columns <name>_<unit>, found after the fixed
    columns and the p u_<name> columns (the entry's order); a row of NaN for
    a well that has no row of that kind (amendment 2, D-254: a well may lack
    J or S). LC.LookRefuse when the file is absent, its header is not the
    contract's, a kind is not J or S, or a well has two rows of a kind."""
    if not os.path.isfile(path):
        raise LC.LookRefuse("%s is absent (block L2's look_vectors.py first)" % path)
    p = len(names)
    with open(path, newline="") as fh:
        rd = csv.reader(fh)
        try:
            head = next(rd)
        except StopIteration:
            raise LC.LookRefuse("%s is empty" % path)
        recs = list(rd)
    i0 = len(SET_FIXED)
    if tuple(head[:i0]) != SET_FIXED:
        raise LC.LookRefuse("%s: the first columns are %s, not block L2's" % (path, head[:i0]))
    if head[i0:i0 + p] != ["u_" + n for n in names]:
        raise LC.LookRefuse("%s: the unit-box columns are %s, not u_<name> of the shards' axes"
                            % (path, head[i0:i0 + p]))
    phys = head[i0 + p:i0 + 2 * p]
    if len(phys) != p or any(not h.startswith(n + "_") for h, n in zip(phys, names)):
        raise LC.LookRefuse("%s: the physical columns are %s, not <name>_<unit> of the shards' "
                            "axes" % (path, phys))
    pos = dict((h, k) for k, h in enumerate(head))
    by = {}
    for r in recs:
        if len(r) != len(head):
            raise LC.LookRefuse("%s: a row of %d fields, header of %d" % (path, len(r), len(head)))
        kind, w, c = r[pos["kind"]], _int(r[pos["well"]], path), _int(r[pos["cls"]], path)
        if kind not in ("J", "S"):
            raise LC.LookRefuse("%s: kind %r" % (path, kind))
        if r[pos["condition"]] != condition_name(c, control_cls):
            raise LC.LookRefuse("%s: well %d of class %d is %r, the control class is %d"
                                % (path, w, c, r[pos["condition"]], control_cls))
        e = by.setdefault(w, {"cls": c})
        if e["cls"] != c or kind in e:
            raise LC.LookRefuse("%s: well %d: two classes or two %s rows" % (path, w, kind))
        e[kind] = np.array([_num(r[i0 + p + k], path) for k in range(p)], dtype=np.float64)
    wells = sorted(by)
    none = np.full(p, np.nan)
    cls = np.array([by[w]["cls"] for w in wells], dtype=np.int64)
    return {"wells": np.array(wells, dtype=np.int64), "cls": cls,
            "rank": condition_rank(cls, control_cls),
            "J": np.array([by[w].get("J", none) for w in wells]).reshape(len(wells), p),
            "S": np.array([by[w].get("S", none) for w in wells]).reshape(len(wells), p)}


def load_log_mask(path, names, bounds):
    """(p,) bool from block L2's ann_parameter_sets.json (amendment 1,
    D-254): axis k is on a log axis, (E6) v = exp(t), iff its name is in the
    json's `log_axes`. LC.LookRefuse when the file is absent or unreadable,
    `log_axes` is not a list of names, a name in it is not an axis, or the
    json's `axes` {names, bounds} differ from the shards' (`names`, `bounds`
    (p, 2))."""
    if not os.path.isfile(path):
        raise LC.LookRefuse("%s is absent (block L2's look_vectors.py first)" % path)
    try:
        with open(path) as fh:
            j = json.load(fh)
    except (OSError, ValueError) as exc:
        raise LC.LookRefuse("cannot read %s: %s" % (path, exc))
    ax = j.get("axes") if isinstance(j, dict) else None
    if not isinstance(ax, dict) or "names" not in ax or "bounds" not in ax:
        raise LC.LookRefuse("%s has no axes {names, bounds}" % path)
    try:
        jb = np.asarray(ax["bounds"], dtype=np.float64)
    except (TypeError, ValueError):
        raise LC.LookRefuse("%s: axes.bounds is not a (p, 2) array of numbers" % path)
    if list(ax["names"]) != list(names) or jb.shape != bounds.shape or not np.array_equal(jb, bounds):
        raise LC.LookRefuse("%s: its axes differ from the shards' (names %s, bounds %s; the "
                            "shards' names %s, bounds %s)" % (path, ax["names"], ax["bounds"],
                                                              list(names), bounds.tolist()))
    la = j.get("log_axes")
    if not isinstance(la, list) or not all(isinstance(n, str) for n in la):
        raise LC.LookRefuse("%s: log_axes is not a list of axis names: %r" % (path, la))
    alien = [n for n in la if n not in names]
    if alien:
        raise LC.LookRefuse("%s: log_axes names %s, not axes of the shards (%s)"
                            % (path, ", ".join(alien), ", ".join(names)))
    return np.array([n in la for n in names], dtype=bool)


def load_inputs(cfg, control_cls):
    """Every input of the figures, read and checked before anything is
    drawn or written. Returns dict: sh (load_shards), pw
    (load_posterior_wells), sets (load_sets), log_mask (load_log_mask, (p,)
    bool), box (p, 2) the box's ends in unit_k ((E5)-(E6) at u = 0 and
    u = 1)."""
    P = LC.paths(cfg)
    sh = load_shards(cfg)
    names = sh["names"]
    if not np.any(sh["cls"] == int(control_cls)):
        raise LC.LookRefuse("--control-cls %d matches no window of the shards (classes %s)"
                            % (int(control_cls), np.unique(sh["cls"]).tolist()))
    pw = load_posterior_wells(os.path.join(P["ann"], "posterior_wells.csv"), names, control_cls)
    sets = load_sets(os.path.join(P["ann"], "ann_parameter_sets.csv"), names, control_cls)
    log_mask = load_log_mask(os.path.join(P["ann"], "ann_parameter_sets.json"), names,
                             sh["bounds"])
    ends = np.vstack([np.zeros(len(names)), np.ones(len(names))])
    box = np.asarray(to_physical(to_coord(ends, sh["bounds"]), log_mask), dtype=np.float64).T
    return {"sh": sh, "pw": pw, "sets": sets, "log_mask": log_mask, "box": box}


# ---------------------------------------------------------------- analysis

def pca_coords(z_ref, z_win, seed):
    """scikit-learn's PCA, 2 components, random_state `seed`, fitted on one
    member's embeddings pooled as [reference rows; real windows] (float64);
    returns (coords (n_ref + n, 2) in that order, explained variance ratio
    (2,))."""
    from sklearn.decomposition import PCA
    pooled = np.concatenate([np.asarray(z_ref, dtype=np.float64),
                             np.asarray(z_win, dtype=np.float64)])
    pca = PCA(n_components=2, random_state=int(seed)).fit(pooled)
    return pca.transform(pooled), pca.explained_variance_ratio_


# ---------------------------------------------------------------- plotting helpers

def _unit_label(unit):
    return "dimensionless" if unit in ("1", "", None) else unit


def _y_axis(ax, k, box, log_mask, unit):
    """y in unit_k: log scale on a log axis, limits the box's ends."""
    if log_mask[k]:
        ax.set_yscale("log")
    ax.set_ylim(box[k, 0], box[k, 1])
    ax.set_ylabel(_unit_label(unit))


def _condition_bands(ax, groups):
    """Thin separators between batches and the condition's name above its
    run of wells (groups from ev_rec_figures._well_order, cls = the
    condition's rank)."""
    seen = {}
    for c, _b, x0, x1 in groups:
        lo, hi = seen.get(c, (x0, x1))
        seen[c] = (min(lo, x0), max(hi, x1))
    for k, (_c, _b, x0, _x1) in enumerate(groups):
        if k:
            ax.axvline(x0 - 0.5, color=F21.GRID, lw=F21.LW_THIN, zorder=0)
    for c, (x0, x1) in seen.items():
        ax.text((x0 + x1) / 2.0, 1.01, CONDITION_SHORT[c], transform=ax.get_xaxis_transform(),
                ha="center", va="bottom", fontsize=6.5, color=R37._cls_style(c)[0])


def _condition_proxies(ax, ranks):
    for c in ranks:
        col, mk = R37._cls_style(c)
        ax.scatter([], [], s=18, color=col, marker=mk, edgecolors=F21.SURFACE, linewidths=0.6,
                   label=condition_label(c))


# ---------------------------------------------------------------- the figures

def fig_emb_pca(sh, control_cls, seed):
    """look_emb_pca: one panel per member, the first two principal
    components of its embeddings of the reference rows (gray) and of every
    real window (by condition; the contaminated ones ringed)."""
    M = sh["M"]
    z, z_sim = sh["z"], sh["z_sim"]
    n_ref, n = z_sim.shape[1], z.shape[1]
    rank = condition_rank(sh["cls"], control_cls)
    cont = sh["contaminated"]
    fig, axs = F21.panels(M, min(5, M), w=EMB_W, h=EMB_H)
    for m, ax in enumerate(axs):
        xy, evr = pca_coords(z_sim[m], z[m], seed)
        ref, win = xy[:n_ref], xy[n_ref:]
        if n_ref:
            ax.scatter(ref[:, 0], ref[:, 1], s=6, color=F21.SIM_GRAY, lw=0, zorder=1,
                       label="D_sim, held-out reference rows")
        for c in (0, 1):
            sel = rank == c
            if not sel.any():
                continue
            col, mk = R37._cls_style(c)
            ax.scatter(win[sel, 0], win[sel, 1], s=12, color=col, marker=mk,
                       edgecolors=F21.SURFACE, linewidths=0.4, zorder=2 + c,
                       label=condition_label(c))
        if cont.any():
            ax.scatter(win[cont, 0], win[cont, 1], s=12 * RING ** 2, facecolors="none",
                       edgecolors=F21.INK, linewidths=0.7, zorder=4,
                       label="contaminated window")
        ax.set_title("member %d" % (m + 1))
        ax.set_xlabel("PC 1 (%.0f %%)" % (100 * evr[0]))
        ax.set_ylabel("PC 2 (%.0f %%)" % (100 * evr[1]))
    R37._finish(fig, axs[0], ncol=4)
    return fig, ("Each member's embeddings of the %d held-out simulated reference rows (gray) and "
                 "of the %d windows of the real bank by condition, the contaminated ones ringed, "
                 "on the first two principal components of the two pooled (one PCA per member); "
                 "control wells are unreliable (D-171)" % (n_ref, n))


def fig_posteriors_wells(pw, names, box, log_mask):
    """look_posteriors_wells: per axis, per well the 5 % to 95 % of its
    pooled draws (bar), their median (dot), J (diamond) and S (cross), the
    wells by condition then batch, y in unit_k on the box."""
    wells = pw["wells"]
    order, x, groups = R37._well_order([{"cls": w["rank"], "batch": w["batch"], "well": w["well"]}
                                         for w in wells])
    order = np.asarray(order, dtype=np.int64)
    rank = np.array([wells[i]["rank"] for i in order], dtype=np.int64)
    p = len(names)
    ncol = min(4, p)
    fig, axs = F21.panels(p, ncol, w=min(6.0, max(2.6, 0.06 * x.size + 1.6)), h=AXIS_H,
                          sharex=True)
    for k, ax in enumerate(axs):
        for c in (0, 1):
            sel = rank == c
            if not sel.any():
                continue
            col, mk = R37._cls_style(c)
            ii = order[sel]
            ax.vlines(x[sel], pw["q05"][ii, k], pw["q95"][ii, k], color=col, lw=F21.LW_THIN,
                      alpha=0.8, zorder=2)
            ax.scatter(x[sel], pw["q50"][ii, k], s=14, color=col, marker=mk,
                       edgecolors=F21.SURFACE, linewidths=0.4, zorder=3)
        vJ, vS = pw["J"][order, k], pw["S"][order, k]
        hJ, hS = np.isfinite(vJ), np.isfinite(vS)          # a well may lack J or S (D-254)
        ax.scatter(x[hJ], vJ[hJ], s=16, marker=J_MARKER, facecolors="none",
                   edgecolors=F21.INK, linewidths=0.7, zorder=4)
        ax.scatter(x[hS], vS[hS], s=16, marker=S_MARKER, color=F21.INK2,
                   linewidths=0.8, zorder=5)
        _condition_bands(ax, groups)
        _y_axis(ax, k, box, log_mask, pw["units"][k])
        ax.set_xlim(-1.0, (x.max() if x.size else 0.0) + 1.0)
        ax.set_xticks([])
        ax.set_title(names[k], pad=11)
    for ax in axs[-ncol:]:
        ax.set_xlabel("wells, by condition and batch")
    _condition_proxies(axs[0], sorted(set(rank.tolist())))
    axs[0].vlines([], [], [], color=F21.MUTED, lw=F21.LW_THIN,
                  label="5 % to 95 % of the pooled draws")
    nJ = int(np.isfinite(pw["J"]).all(axis=1).sum())
    nS = int(np.isfinite(pw["S"]).all(axis=1).sum())
    if np.isfinite(pw["J"]).any():
        axs[0].scatter([], [], s=16, marker=J_MARKER, facecolors="none", edgecolors=F21.INK,
                       linewidths=0.7, label="J, joint MAP among candidates")
    if np.isfinite(pw["S"]).any():
        axs[0].scatter([], [], s=16, marker=S_MARKER, color=F21.INK2, linewidths=0.8,
                       label="S, best single window's draw")
    R37._finish(fig, axs[0], ncol=5)
    return fig, ("Per axis, in physical units on the prior's box (log scale on the log axes), "
                 "every well's draws pooled over its non-contaminated windows: 5 %% to 95 %% "
                 "(bar) and median (dot) -- the mixture over the well's windows, not a posterior "
                 "of the well's parameter (D-160) -- with J, the joint MAP among the candidates "
                 "(E3, diamond), and S, the best single window's draw (E4, cross), where they "
                 "exist (%d and %d of the %d wells: a well whose densities are not finite has "
                 "no J or no S, D-254); wells by condition, then batch; control wells are "
                 "unreliable (D-171)" % (nJ, nS, len(wells)))


def fig_vectors_by_condition(sets, names, units, box, log_mask, seed):
    """look_vectors_by_condition: per axis, J (filled) and S (open) of every
    well by condition, jittered on x (the same jitter for a well's J and S
    and in every panel; numpy's default_rng(seed)), y in unit_k on the box."""
    p = len(names)
    rank = sets["rank"]
    jit = np.random.default_rng(int(seed)).uniform(-JITTER, JITTER, size=rank.size)
    xJ, xS = 3.0 * rank + jit, 3.0 * rank + 1.0 + jit
    ncol = min(4, p)
    fig, axs = F21.panels(p, ncol, w=VEC_W, h=AXIS_H, sharex=True)
    present = sorted(set(rank.tolist()))
    for k, ax in enumerate(axs):
        for c in present:
            col, mk = R37._cls_style(c)
            sJ = (rank == c) & np.isfinite(sets["J"][:, k])    # a well may lack J or S (D-254)
            sS = (rank == c) & np.isfinite(sets["S"][:, k])
            ax.scatter(xJ[sJ], sets["J"][sJ, k], s=14, color=col, marker=mk,
                       edgecolors=F21.SURFACE, linewidths=0.4, zorder=3)
            ax.scatter(xS[sS], sets["S"][sS, k], s=14, marker=mk, facecolors="none",
                       edgecolors=col, linewidths=0.8, zorder=3)
            ax.text(3.0 * c + 0.5, 1.01, CONDITION_SHORT[c], transform=ax.get_xaxis_transform(),
                    ha="center", va="bottom", fontsize=6.5, color=col)
        ax.axvline(2.0, color=F21.GRID, lw=F21.LW_THIN, zorder=0)
        ax.grid(False, axis="x")                # no grid line through the J and S columns
        _y_axis(ax, k, box, log_mask, units[k])
        ax.set_xlim(-0.6, 4.6)
        ax.set_xticks([0.0, 1.0, 3.0, 4.0])
        ax.set_xticklabels(["J", "S", "J", "S"])
        ax.set_title(names[k], pad=11)
    _condition_proxies(axs[0], present)
    nJ = int(np.isfinite(sets["J"]).all(axis=1).sum())
    nS = int(np.isfinite(sets["S"]).all(axis=1).sum())
    if nJ:
        axs[0].scatter([], [], s=14, color=F21.MUTED, marker="o", edgecolors=F21.SURFACE,
                       linewidths=0.4, label="J (filled), joint MAP among candidates")
    if nS:
        axs[0].scatter([], [], s=14, marker="o", facecolors="none", edgecolors=F21.MUTED,
                       linewidths=0.8, label="S (open), best single window's draw")
    R37._finish(fig, axs[0], ncol=4)
    return fig, ("Per axis, in physical units on the prior's box (log scale on the log axes), the "
                 "vectors sent to the ANN project: J, the joint MAP among the candidates (E3, "
                 "filled; %d wells), and S, the best single window's draw (E4, open; %d wells), "
                 "by condition, a well's J and S at the same jitter (seed %d); a well whose "
                 "densities are not finite has no J or no S (D-254); control wells are "
                 "unreliable (D-171)" % (nJ, nS, int(seed)))


def draw_all(inp, cfg, control_cls):
    """The three figures, in FIGURES' order: [(name, figure, caption)]."""
    F21.style()
    sh, pw, sets = inp["sh"], inp["pw"], inp["sets"]
    names, box, lm = sh["names"], inp["box"], inp["log_mask"]
    out = []
    f, c = fig_emb_pca(sh, control_cls, cfg["seed"])
    out.append((FIGURES[0], f, c))
    f, c = fig_posteriors_wells(pw, names, box, lm)
    out.append((FIGURES[1], f, c))
    f, c = fig_vectors_by_condition(sets, names, pw["units"], box, lm, cfg["seed"])
    out.append((FIGURES[2], f, c))
    return out


# ---------------------------------------------------------------- the files

def _save(fig, base):
    for fmt in FORMATS:
        path = "%s.%s" % (base, fmt)
        fig.savefig(path + ".tmp", format=fmt, dpi=DPI)
        os.replace(path + ".tmp", path)
    plt.close(fig)


def _index_text(cfg, control_cls, index):
    lines = ["# LindDUP first look: the figures", "",
             "Written by `hpc/pipeline/projects/linddup/first_look/look_figures.py` (block L3 of "
             "`specs/LINDDUP_FIRST_LOOK.md`, D-252) from `%s` and `%s`; ensemble %s; control "
             "class %d; formats %s at %d dpi."
             % (LC.paths(cfg)["samples"], LC.paths(cfg)["ann"], cfg["ensemble"], int(control_cls),
                ", ".join(FORMATS), DPI), ""]
    lines += ["- `%s.{%s}`: %s." % (name, ",".join(FORMATS), cap.rstrip().rstrip("."))
              for name, cap in index]
    return "\n".join(lines) + "\n"


def run(look_path, control_cls, log=print):
    """Draws the three figures and FIGURES.md; returns [(name, caption)].
    LC.LookRefuse when an input is missing or inconsistent."""
    t0 = time.time()
    cfg = LC.load(look_path)
    control_cls = int(control_cls)
    inp = load_inputs(cfg, control_cls)
    sh = inp["sh"]
    st = inp["sets"]
    log("figures: %d member(s), %d window(s) of the real bank, %d reference row(s), %d well(s) "
        "with posteriors, %d with J, %d with S" % (
            sh["M"], sh["rows"].size, sh["z_sim"].shape[1], len(inp["pw"]["wells"]),
            int(np.isfinite(st["J"]).all(axis=1).sum()), int(np.isfinite(st["S"]).all(axis=1).sum())))
    figs = draw_all(inp, cfg, control_cls)
    fdir = LC.paths(cfg)["figures"]
    os.makedirs(fdir, exist_ok=True)
    index = []
    for name, fig, cap in figs:
        _save(fig, os.path.join(fdir, name))
        index.append((name, cap))
    LC.write_text_atomic(os.path.join(fdir, FIGURES_INDEX), _index_text(cfg, control_cls, index))
    log("figures and %s written to %s (%.0f s)" % (FIGURES_INDEX, fdir, time.time() - t0))
    log("LOOK FIGURES OK: %d figure(s)" % len(index))
    return index


def main(argv=None):
    """The command line; returns the exit code (0, 2 or 3)."""
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--look-config", required=True, help="look_config.json")
    ap.add_argument("--control-cls", required=True, type=int,
                    help="the bank's class of the control wells (from submit_look.py --inspect)")
    ap.add_argument("--config", default=None, help="accepted and ignored")
    ap.add_argument("--eval-config", default=None, help="accepted and ignored")
    try:
        args = ap.parse_args(argv)
    except SystemExit as exc:
        return LC.EXIT_ARGS if exc.code else 0
    try:
        run(args.look_config, args.control_cls, log=lambda t: print(t, flush=True))
    except LC.LookRefuse as exc:
        print("REFUSE: %s" % exc, flush=True)
        return LC.EXIT_REFUSE
    return 0


if __name__ == "__main__":
    sys.exit(main())
