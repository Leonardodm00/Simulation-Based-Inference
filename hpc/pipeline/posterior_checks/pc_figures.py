#!/usr/bin/env python3
"""Block N5 of specs/POSTERIOR_CHECKS.md (D-285): the figures of the posterior
checks, drawn from the files of blocks N2 (marginals/), N3 (conditional/) and
N4 (cross/).

    python3 pc_figures.py --checks <checks.json>

Writes under <out_root>/figures/ (PNG, dpi 150):
    marginals_<slugA>__vs__<slugB>.png   one per pair (N2's files, required)
    contraction.png [, contraction_2.png, ...]   at most 12 nodes per file
    conditional_<slug>.png               one per node with N3's files
    cross_<slugA>__vs__<slugB>.png       one per pair with N4's files
and figures/figures.json last. A check whose files are absent is skipped and
named in the log and in the json; without the marginals' files, a refusal.
Pass line: PC FIGURES OK: <n> figure(s), <k> skipped. Exit 0 pass, 2 bad
arguments, 3 a refusal (REFUSE: <why> on stdout, nothing written).

It computes nothing scientific: every number drawn (a histogram's masses, a
median, W1, P(A > B), a contraction, a correlation, a standard deviation, a
curve, a delta and its sd, the support) is read from the input files. Each
figure kind is one function that takes arrays and returns the matplotlib
Figure (the test reads the drawn data back through the artists' gids);
`load_inputs` reads and checks every file before anything is drawn or
written; `draw_all` builds the figures; `run` saves them.

matplotlib (Agg) and numpy; no torch. Pure ASCII, LF only; Python 3.8.
"""

import argparse
import copy
import csv
import json
import math
import os
import sys
import textwrap
import time
import zipfile

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import pc_common as PC  # noqa: E402

import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

SCHEMA = "posterior_checks_figures/1"
MARGINALS_SCHEMA = "posterior_checks_marginals/1"
CONDITIONAL_SCHEMA = "posterior_checks_conditional/1"
CROSS_SCHEMA = "posterior_checks_cross/1"
DPI = 150
PER_FILE = 12                       # contraction panels per file

# The two nodes of a pair: a dark and a light colour (they differ in
# lightness, not only in hue) and two line styles, so that they stay apart in
# grey scale and for colour-blind readers (Okabe-Ito orange for the light one).
COL_A, COL_B = "#1b3a6b", "#e69f00"
LS_A, LS_B = "-", "--"
COL_BAR, COL_DOT = "#4a6fa5", "#111111"
COL_NAN = "0.65"                    # NaN cells of the heat maps
CMAP = "RdBu_r"                     # diverging, -1 blue .. +1 red
NOTE_COLOUR = "#b00000"
STYLE = {"font.size": 8, "axes.titlesize": 8, "axes.labelsize": 8, "xtick.labelsize": 7,
         "ytick.labelsize": 7, "legend.fontsize": 7, "figure.titlesize": 9}

# the input files' columns that this block reads (N2, N4 entries of sec. 5)
NODES_COLS = ("node", "member", "axis", "ess", "reliable", "contraction")
PAIRS_COLS = ("a", "b", "member", "axis", "w1_u", "p_a_gt_b")
CROSS_COLS = ("axis", "delta_mean_u", "delta_sd_u")


# ---------------------------------------------------------------- reading

def _float(s, where):
    try:
        return float(s)
    except (TypeError, ValueError):
        raise PC.PCRefuse("%s: %r is not a number" % (where, s))


def _int(s, where):
    try:
        return int(s)
    except (TypeError, ValueError):
        raise PC.PCRefuse("%s: %r is not an integer" % (where, s))


def _bool(s, where):
    if s in ("True", "False"):
        return s == "True"
    raise PC.PCRefuse("%s: %r is not True or False" % (where, s))


def _read_csv(path, need):
    try:
        with open(path, "r", newline="") as fh:
            rd = csv.DictReader(fh)
            cols = rd.fieldnames or []
            rows = list(rd)
    except OSError as exc:
        raise PC.PCRefuse("cannot read %s: %s" % (path, exc))
    miss = [c for c in need if c not in cols]
    if miss:
        raise PC.PCRefuse("%s has no column(s) %s" % (path, ", ".join(miss)))
    return rows


def _read_json(path, schema):
    try:
        with open(path, "r") as fh:
            js = json.load(fh)
    except (OSError, ValueError) as exc:
        raise PC.PCRefuse("cannot read %s: %s" % (path, exc))
    if not isinstance(js, dict) or js.get("schema") != schema:
        raise PC.PCRefuse("%s: schema %r, expected %r"
                          % (path, js.get("schema") if isinstance(js, dict) else None, schema))
    return js


def _read_npz(path, shapes):
    """dict of float64 arrays; `shapes` maps a key to its expected shape."""
    try:
        with np.load(path, allow_pickle=False) as f:
            miss = [k for k in shapes if k not in f.files]
            if miss:
                raise PC.PCRefuse("%s has no %s" % (path, ", ".join(miss)))
            a = dict((k, np.asarray(f[k], dtype=np.float64)) for k in shapes)
    except (OSError, ValueError, zipfile.BadZipFile) as exc:
        raise PC.PCRefuse("cannot read %s: %s" % (path, exc))
    for k, shp in shapes.items():
        if a[k].shape != tuple(shp):
            raise PC.PCRefuse("%s: %s has shape %s, expected %s" % (path, k, a[k].shape, shp))
    return a


def marginals_paths(cfg):
    d = PC.paths(cfg)["marginals"]
    return dict((k, os.path.join(d, f)) for k, f in (
        ("json", "marginals.json"), ("hist", "marginals_hist.npz"),
        ("nodes", "marginals_nodes.csv"), ("pairs", "marginals_pairs.csv")))


def conditional_paths(cfg, label):
    base = os.path.join(PC.paths(cfg)["conditional"], "cond_" + PC.slug(label))
    return {"npz": base + ".npz", "json": base + ".json"}


def pair_name(a, b):
    return "%s__vs__%s" % (PC.slug(a), PC.slug(b))


def cross_paths(cfg, a, b):
    base = os.path.join(PC.paths(cfg)["cross"], "cross_" + pair_name(a, b))
    return {"npz": base + ".npz", "json": base + ".json", "csv": base + ".csv"}


def load_marginals(cfg):
    """Block N2's four files, checked: dict with names (p), nodes (labels in
    the arrays' order), M, member_repeat, edges (bins + 1,), hist (n_nodes,
    M + 1, p, bins), median (n_nodes, M + 1, p), and per configured node
    `node[label]` = {ess, reliable, contraction (M + 1, p)} (row 0 the
    mixture, 1 + m member m; NaN where the CSV has no row) and per pair
    `pair[(a, b)]` = {w1 (p,), p_gt (p,)} (the mixture's rows). PCRefuse when
    a file is missing or malformed, or a configured node or pair is not in
    them."""
    P = marginals_paths(cfg)
    for k in ("json", "hist", "nodes", "pairs"):
        if not os.path.isfile(P[k]):
            raise PC.PCRefuse("the marginals' file %s is missing (run pc_marginals.py first)"
                              % P[k])
    js = _read_json(P["json"], MARGINALS_SCHEMA)
    try:
        names = [str(s) for s in js["axes"]["names"]]
        nodes = [str(s) for s in js["nodes"]]
        M = int(js["M"])
        bins = int(js["bins"])
        repeat = bool(js["member_repeat"])
        jpairs = [tuple(pr) for pr in js["pairs"]]
    except (KeyError, TypeError, ValueError) as exc:
        raise PC.PCRefuse("%s: missing or malformed key: %s" % (P["json"], exc))
    p, n = len(names), len(nodes)
    miss = [lab for lab in cfg["nodes"] if lab not in nodes]
    if miss:
        raise PC.PCRefuse("%s has no node(s) %s (run pc_marginals.py again)"
                          % (P["json"], ", ".join(miss)))
    missp = ["%s | %s" % tuple(pr) for pr in cfg["pairs"] if tuple(pr) not in jpairs]
    if missp:
        raise PC.PCRefuse("%s has no pair(s) %s (run pc_marginals.py again)"
                          % (P["json"], ", ".join(missp)))
    arr = _read_npz(P["hist"], {"hist": (n, M + 1, p, bins), "edges": (bins + 1,),
                                "median_u": (n, M + 1, p)})
    ax_of = dict((s, k) for k, s in enumerate(names))
    node = {}
    for r in _read_csv(P["nodes"], NODES_COLS):
        lab = r["node"]
        if lab not in cfg["nodes"]:
            continue
        where = "%s (node %s, axis %s)" % (P["nodes"], lab, r["axis"])
        if r["axis"] not in ax_of:
            raise PC.PCRefuse("%s: axis %r is not one of the json's axes" % (where, r["axis"]))
        m = _int(r["member"], where)
        if m < -1 or m >= M:
            raise PC.PCRefuse("%s: member %d outside -1..%d" % (where, m, M - 1))
        e = node.setdefault(lab, {"contraction": np.full((M + 1, p), np.nan)})
        e["contraction"][m + 1, ax_of[r["axis"]]] = _float(r["contraction"], where)
        if m == -1:
            e["ess"] = _float(r["ess"], where)
            e["reliable"] = _bool(r["reliable"], where)
    for lab in cfg["nodes"]:
        if lab not in node or "ess" not in node[lab]:
            raise PC.PCRefuse("%s has no mixture row of node %s" % (P["nodes"], lab))
    pair = {}
    for r in _read_csv(P["pairs"], PAIRS_COLS):
        key = (r["a"], r["b"])
        where = "%s (pair %s | %s, axis %s)" % (P["pairs"], key[0], key[1], r["axis"])
        if list(key) not in cfg["pairs"] or _int(r["member"], where) != -1:
            continue
        if r["axis"] not in ax_of:
            raise PC.PCRefuse("%s: axis %r is not one of the json's axes" % (where, r["axis"]))
        e = pair.setdefault(key, {"w1": np.full(p, np.nan), "p_gt": np.full(p, np.nan)})
        e["w1"][ax_of[r["axis"]]] = _float(r["w1_u"], where)
        e["p_gt"][ax_of[r["axis"]]] = _float(r["p_a_gt_b"], where)
    for a, b in cfg["pairs"]:
        if (a, b) not in pair:
            raise PC.PCRefuse("%s has no mixture rows of pair %s | %s" % (P["pairs"], a, b))
    return {"names": names, "nodes": nodes, "M": M, "member_repeat": repeat,
            "edges": arr["edges"], "hist": arr["hist"], "median": arr["median_u"],
            "node": node, "pair": pair, "files": P}


def load_conditional(cfg, label, p):
    """Block N3's npz and json of node `label`: (dict, None) with r_marginal,
    rho_mean (p, p), marg_sd, cond_sd_mean (p,), S, files; or (None, why)
    when a file is absent. PCRefuse when present but malformed."""
    P = conditional_paths(cfg, label)
    for k in ("json", "npz"):
        if not os.path.isfile(P[k]):
            return None, "no file %s" % P[k]
    js = _read_json(P["json"], CONDITIONAL_SCHEMA)
    if js.get("label") != label:
        raise PC.PCRefuse("%s: label %r, expected %r" % (P["json"], js.get("label"), label))
    a = _read_npz(P["npz"], {"r_marginal": (p, p), "rho_mean": (p, p), "marg_sd": (p,),
                             "cond_sd_mean": (p,)})
    a["S"] = js.get("S")
    a["files"] = P
    return a, None


def load_cross(cfg, a, b, names):
    """Block N4's npz, csv and json of pair (a, b): (dict, None) with grid
    (G1,), curve_a, curve_b (p, G1), delta_mean, delta_sd (p,) from the CSV,
    support_mean, support_min (float or None) from the json, files; or (None,
    why) when a file is absent. PCRefuse when present but malformed."""
    P = cross_paths(cfg, a, b)
    for k in ("json", "npz", "csv"):
        if not os.path.isfile(P[k]):
            return None, "no file %s" % P[k]
    js = _read_json(P["json"], CROSS_SCHEMA)
    if js.get("a") != a or js.get("b") != b:
        raise PC.PCRefuse("%s: pair %r | %r, expected %s | %s"
                          % (P["json"], js.get("a"), js.get("b"), a, b))
    G1 = js.get("grid_1d")
    if not isinstance(G1, int) or isinstance(G1, bool) or G1 < 1:
        raise PC.PCRefuse("%s: grid_1d %r" % (P["json"], G1))
    p = len(names)
    out = _read_npz(P["npz"], {"grid": (G1,), "curve_a": (p, G1), "curve_b": (p, G1)})
    dm, ds = np.full(p, np.nan), np.full(p, np.nan)
    seen = set()
    for r in _read_csv(P["csv"], CROSS_COLS):
        where = "%s (axis %s)" % (P["csv"], r["axis"])
        if r["axis"] not in names:
            raise PC.PCRefuse("%s: axis %r is not one of the marginals' axes"
                              % (where, r["axis"]))
        k = names.index(r["axis"])
        dm[k] = _float(r["delta_mean_u"], where)
        ds[k] = _float(r["delta_sd_u"], where)
        seen.add(r["axis"])
    if len(seen) != p:
        raise PC.PCRefuse("%s has rows for %d of the %d axes" % (P["csv"], len(seen), p))
    for k in ("support_mean", "support_min"):
        v = js.get(k)
        if v is not None and (isinstance(v, bool) or not isinstance(v, (int, float))):
            raise PC.PCRefuse("%s: %s %r" % (P["json"], k, v))
        out[k] = None if v is None else float(v)
    out["delta_mean"], out["delta_sd"] = dm, ds
    out["files"] = P
    return out, None


def load_inputs(cfg):
    """Every input, read and checked before anything is drawn: dict with
    `marg` (load_marginals), `cond` {label: dict}, `cross` {(a, b): dict},
    `skipped` [{what, why}] (absent N3 / N4 files)."""
    marg = load_marginals(cfg)
    names = marg["names"]
    cond, cross, skipped = {}, {}, []
    for lab in cfg["nodes"]:
        c, why = load_conditional(cfg, lab, len(names))
        if c is None:
            skipped.append({"what": "conditional_%s.png" % PC.slug(lab), "why": why})
        else:
            cond[lab] = c
    for a, b in cfg["pairs"]:
        x, why = load_cross(cfg, a, b, names)
        if x is None:
            skipped.append({"what": "cross_%s.png" % pair_name(a, b), "why": why})
        else:
            cross[(a, b)] = x
    return {"marg": marg, "cond": cond, "cross": cross, "skipped": skipped}


# ---------------------------------------------------------------- drawing

def _fmt(x):
    if x is None:
        return "n/a"
    x = float(x)
    return "nan" if not math.isfinite(x) else "%.3g" % x


def _grid_axes(fig, n, ncols):
    nrows = int(math.ceil(n / float(ncols)))
    axs = fig.subplots(nrows, ncols, squeeze=False).ravel()
    for ax in axs[n:]:
        ax.set_visible(False)
    return axs[:n]


def _suptitle(fig, lines, colour=None):
    """The figure's title, each line wrapped to the figure's width (about 13
    characters per inch at the title's 9 pt) so that no text leaves the
    image."""
    width = max(20, int(fig.get_figwidth() * 13))
    text = "\n".join(textwrap.fill(t, width) for t in lines)
    if colour is None:
        return fig.suptitle(text)
    return fig.suptitle(text, color=colour)


def unreliable_note(label, ess):
    return "%s: unreliable (ESS %s)" % (label, _fmt(ess))


def fig_marginals(names, label_a, label_b, edges, hist_a, hist_b, med_a, med_b, w1, p_gt,
                  notes=(), member_repeat=False):
    """One pair's marginals: p panels; hist_* (M + 1, p, bins) masses per bin
    (row 0 the mixture), med_* (M + 1, p) medians, w1, p_gt (p,) from N2.
    The mixtures as step lines (gids hist_a, hist_b; ydata[:-1] the masses),
    their medians as vertical lines (median_a, median_b), each member's
    histogram behind as a thin light line (member_a_<m>, member_b_<m>) when
    `member_repeat`. `notes`: the unreliable notes, shown in the figure's
    title in red."""
    p = len(names)
    ncols = min(p, 4)
    nrows = int(math.ceil(p / float(ncols)))
    with plt.rc_context(STYLE):
        fig = plt.figure(figsize=(2.7 * ncols, 2.3 * nrows + 0.5 + 0.18 * len(notes)),
                         constrained_layout=True)
        axs = _grid_axes(fig, p, ncols)
        e = np.asarray(edges, dtype=np.float64)
        for k, ax in enumerate(axs):
            for lab, h, med, col, ls, tag in ((label_a, hist_a, med_a, COL_A, LS_A, "a"),
                                              (label_b, hist_b, med_b, COL_B, LS_B, "b")):
                if member_repeat:
                    for m in range(1, h.shape[0]):
                        if np.any(np.isfinite(h[m, k])):
                            ln, = ax.step(e, np.append(h[m, k], h[m, k][-1]), where="post",
                                          color=col, lw=0.5, alpha=0.35, ls="-")
                            ln.set_gid("member_%s_%d" % (tag, m - 1))
                ln, = ax.step(e, np.append(h[0, k], h[0, k][-1]), where="post", color=col,
                              lw=1.4, ls=ls, label=lab)
                ln.set_gid("hist_" + tag)
                vl = ax.axvline(med[0, k], color=col, lw=1.0, ls=ls)
                vl.set_gid("median_" + tag)
            ax.set_xlim(0.0, 1.0)
            ax.set_title("%s: W1 %s, P(A>B) %s" % (names[k], _fmt(w1[k]), _fmt(p_gt[k])))
            ax.set_xlabel("u (unit box)")
            ax.set_ylabel("weighted mass per bin")
            ax.legend(loc="best", frameon=True, framealpha=0.85, handlelength=2.2)
        title = "A = %s (dark, solid) vs B = %s (light, dashed); vertical lines: medians" % (
            label_a, label_b)
        _suptitle(fig, [title] + list(notes), NOTE_COLOUR if notes else None)
    return fig


def fig_contraction(names, labels, contraction, unreliable=None):
    """Contraction per axis, one panel per node (at most PER_FILE): bars of
    the mixture's value (contraction[i, 0], gid contr_bar_<i>) and the
    members' values as dots (contraction[i, 1 + m], gid contr_member_<i>_<m>);
    y from min(0, the least value) to 1. contraction (n, M + 1, p)."""
    c = np.asarray(contraction, dtype=np.float64)
    n, p = len(labels), len(names)
    if n > PER_FILE:
        raise ValueError("at most %d panels per file" % PER_FILE)
    fin = c[np.isfinite(c)]
    ylo = min(0.0, float(fin.min())) if fin.size else 0.0
    ncols = min(n, 3)
    nrows = int(math.ceil(n / float(ncols)))
    pw = max(2.8, 0.28 * p + 0.8)
    x = np.arange(p, dtype=np.float64)
    with plt.rc_context(STYLE):
        fig = plt.figure(figsize=(pw * ncols, 2.9 * nrows + 0.4), constrained_layout=True)
        axs = _grid_axes(fig, n, ncols)
        for i, ax in enumerate(axs):
            bc = ax.bar(x, c[i, 0], width=0.7, color=COL_BAR, alpha=0.85, label="mixture")
            for r in bc.patches:
                r.set_gid("contr_bar_%d" % i)
            for m in range(1, c.shape[1]):
                if np.any(np.isfinite(c[i, m])):
                    ln, = ax.plot(x, c[i, m], ls="none", marker="o", ms=3.5, mfc="white",
                                  mec=COL_DOT, mew=0.9, clip_on=False,
                                  label="members" if m == 1 else None)
                    ln.set_gid("contr_member_%d_%d" % (i, m - 1))   # not clipped: the least
                    # value is the axis' lower limit
            ax.axhline(0.0, color="0.3", lw=0.6)
            ax.set_ylim(ylo, 1.0)
            ax.set_xticks(x)
            ax.set_xticklabels(names, rotation=90)
            ax.set_ylabel("contraction 1 - Var/(1/12)")
            ax.set_xlabel("axis")
            t = labels[i]
            if unreliable is not None and unreliable[i]:
                t += " (UNRELIABLE)"
            ax.set_title(t)
            if c.shape[1] > 1 and np.any(np.isfinite(c[i, 1:])):
                ax.legend(loc="best", frameon=True, framealpha=0.85)
        _suptitle(fig, ["Contraction per axis (bars: mixture; dots: ensemble members)"])
    return fig


def fig_conditional(names, label, r_marginal, rho_mean, marg_sd, cond_sd_mean, S=None,
                    note=None):
    """A node's conditional correlations: heat maps of r_marginal (gid
    rho_marginal) and rho_mean (gid rho_conditional) on one diverging scale
    -1..1 with a colour bar, NaN grey; and the paired bars of marg_sd (gid
    bar_marg_sd) and cond_sd_mean (gid bar_cond_sd)."""
    p = len(names)
    side = max(2.6, 0.26 * p + 1.0)
    cmap = copy.copy(plt.get_cmap(CMAP))
    cmap.set_bad(COL_NAN)
    x = np.arange(p, dtype=np.float64)
    with plt.rc_context(STYLE):
        fig = plt.figure(figsize=(3 * side + 1.6, side + 1.2), constrained_layout=True)
        axs = fig.subplots(1, 3, gridspec_kw={"width_ratios": [1, 1, 1.15]})
        s_txt = "" if S is None else " (mean over S = %s points)" % S
        im = None
        for ax, arr, gid, t in ((axs[0], r_marginal, "rho_marginal", "marginal correlation r"),
                                (axs[1], rho_mean, "rho_conditional",
                                 "conditional correlation" + s_txt)):
            im = ax.imshow(np.ma.masked_invalid(np.asarray(arr, dtype=np.float64)), cmap=cmap,
                           vmin=-1.0, vmax=1.0, interpolation="nearest", aspect="equal")
            im.set_gid(gid)
            ax.set_xticks(x)
            ax.set_xticklabels(names, rotation=90)
            ax.set_yticks(x)
            ax.set_yticklabels(names)
            ax.set_xlabel("axis")
            ax.set_ylabel("axis")
            ax.set_title(t)
        cb = fig.colorbar(im, ax=list(axs[:2]), shrink=0.8)
        cb.set_label("correlation (grey: undefined)")
        ax = axs[2]
        b1 = ax.bar(x - 0.2, marg_sd, width=0.4, color=COL_A, label="marginal sd")
        b2 = ax.bar(x + 0.2, cond_sd_mean, width=0.4, color=COL_B, hatch="///",
                    edgecolor="0.25", lw=0.4, label="conditional sd (mean)")
        for r in b1.patches:
            r.set_gid("bar_marg_sd")
        for r in b2.patches:
            r.set_gid("bar_cond_sd")
        ax.set_xticks(x)
        ax.set_xticklabels(names, rotation=90)
        ax.set_xlabel("axis")
        ax.set_ylabel("sd (unit box)")
        ax.set_title("marginal vs 1-D conditional sd")
        both = np.concatenate([np.ravel(marg_sd), np.ravel(cond_sd_mean)]).astype(np.float64)
        both = both[np.isfinite(both)]
        if both.size and both.max() > 0:
            ax.set_ylim(0.0, 1.3 * float(both.max()))    # headroom: the legend above the bars
        ax.legend(loc="upper center", ncol=2, frameon=True, framealpha=0.85)
        t = "Conditional correlations: %s" % label
        _suptitle(fig, [t] + ([note] if note else []), NOTE_COLOUR if note else None)
    return fig


def fig_cross(names, label_a, label_b, grid, curve_a, curve_b, delta_mean, delta_sd,
              support_mean, support_min):
    """A's cross-conditionals at B's points: p panels with curve_a (gid
    curve_a) and curve_b (gid curve_b) against grid; panel title `<axis>:
    delta <mean> +- <sd>`; the figure title with the support's mean and
    minimum."""
    p = len(names)
    ncols = min(p, 4)
    nrows = int(math.ceil(p / float(ncols)))
    g = np.asarray(grid, dtype=np.float64)
    with plt.rc_context(STYLE):
        fig = plt.figure(figsize=(2.7 * ncols, 2.3 * nrows + 0.6), constrained_layout=True)
        axs = _grid_axes(fig, p, ncols)
        for k, ax in enumerate(axs):
            ln, = ax.plot(g, curve_a[k], color=COL_A, ls=LS_A, lw=1.4,
                          label="A %s (target)" % label_a)
            ln.set_gid("curve_a")
            ln, = ax.plot(g, curve_b[k], color=COL_B, ls=LS_B, lw=1.4,
                          label="B %s (reference)" % label_b)
            ln.set_gid("curve_b")
            ax.set_xlim(0.0, 1.0)
            ax.set_title("%s: delta %s +- %s" % (names[k], _fmt(delta_mean[k]),
                                                 _fmt(delta_sd[k])))
            ax.set_xlabel("u (unit box)")
            ax.set_ylabel("mean conditional mass")
            ax.legend(loc="best", frameon=True, framealpha=0.85)
        _suptitle(fig, ["1-D conditionals of A at B's posterior points (averaged over the "
                        "points); support of A at them: mean %s, min %s"
                        % (_fmt(support_mean), _fmt(support_min))])
    return fig


def draw_all(inp, cfg):
    """[(file name, Figure)] in a fixed order: the marginals per pair, the
    contraction files, the conditional per node, the cross per pair."""
    mg = inp["marg"]
    names = mg["names"]
    idx = dict((lab, i) for i, lab in enumerate(mg["nodes"]))
    out = []
    for a, b in cfg["pairs"]:
        notes = [unreliable_note(lab, mg["node"][lab]["ess"]) for lab in (a, b)
                 if not mg["node"][lab]["reliable"]]
        pr = mg["pair"][(a, b)]
        f = fig_marginals(names, a, b, mg["edges"], mg["hist"][idx[a]], mg["hist"][idx[b]],
                          mg["median"][idx[a]], mg["median"][idx[b]], pr["w1"], pr["p_gt"],
                          notes=notes, member_repeat=mg["member_repeat"])
        out.append(("marginals_%s.png" % pair_name(a, b), f))
    labs = list(cfg["nodes"])
    for j in range(0, len(labs), PER_FILE):
        chunk = labs[j:j + PER_FILE]
        c = np.stack([mg["node"][lab]["contraction"] for lab in chunk])
        f = fig_contraction(names, chunk, c, [not mg["node"][lab]["reliable"] for lab in chunk])
        k = j // PER_FILE + 1
        out.append(("contraction.png" if k == 1 else "contraction_%d.png" % k, f))
    for lab in labs:
        if lab in inp["cond"]:
            c = inp["cond"][lab]
            nd = mg["node"][lab]
            note = None if nd["reliable"] else unreliable_note(lab, nd["ess"])
            f = fig_conditional(names, lab, c["r_marginal"], c["rho_mean"], c["marg_sd"],
                                c["cond_sd_mean"], S=c["S"], note=note)
            out.append(("conditional_%s.png" % PC.slug(lab), f))
    for a, b in cfg["pairs"]:
        if (a, b) in inp["cross"]:
            x = inp["cross"][(a, b)]
            f = fig_cross(names, a, b, x["grid"], x["curve_a"], x["curve_b"], x["delta_mean"],
                          x["delta_sd"], x["support_mean"], x["support_min"])
            out.append(("cross_%s.png" % pair_name(a, b), f))
    return out


# ---------------------------------------------------------------- the files

def _save_png(fig, path):
    tmp = path[:-len(".png")] + ".tmp.png"
    fig.savefig(tmp, format="png", dpi=DPI)
    plt.close(fig)
    os.replace(tmp, path)


def run(checks_path, log=print):
    """Reads N2-N4's files, draws and saves the figures and figures.json;
    returns the json's dict. PC.PCRefuse when the marginals' files are
    missing or an input is malformed (nothing written)."""
    t0 = time.time()
    cfg = PC.load(checks_path)
    inp = load_inputs(cfg)
    for s in inp["skipped"]:
        log("skipped %s: %s" % (s["what"], s["why"]))
    figs = draw_all(inp, cfg)
    fdir = PC.paths(cfg)["figures"]
    os.makedirs(fdir, exist_ok=True)
    done = []
    for name, fig in figs:
        path = os.path.join(fdir, name)
        _save_png(fig, path)
        done.append({"name": name, "sha256": PC.sha256(path)})
    js = {"schema": SCHEMA, "figures": done, "skipped": inp["skipped"],
          "checks": {"path": cfg["_path"], "sha256": PC.sha256(cfg["_path"])}}
    PC.write_json_atomic(os.path.join(fdir, "figures.json"), js)
    log("figures written to %s (%.0f s)" % (fdir, time.time() - t0))
    log("PC FIGURES OK: %d figure(s), %d skipped" % (len(done), len(inp["skipped"])))
    return js


def main(argv=None):
    """The command line; returns the exit code (0, 2 or 3)."""
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--checks", required=True, help="the checks configuration (json)")
    try:
        args = ap.parse_args(argv)
    except SystemExit as exc:
        return PC.EXIT_ARGS if exc.code else 0
    try:
        run(args.checks, log=lambda t: print(t, flush=True))
    except PC.PCRefuse as exc:
        print("REFUSE: %s" % exc, flush=True)
        return PC.EXIT_REFUSE
    return 0


if __name__ == "__main__":
    sys.exit(main())
