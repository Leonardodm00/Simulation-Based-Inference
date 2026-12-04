#!/usr/bin/env python3
"""Block W4 (specs/LINDDUP_WINDOW_TEST.md sec. 2.3 and 6): the comparison of
the first look's outputs over the window test's variants and the baseline --
the gate per window, per well and per condition, the agreement of a well's
windows on the readable axes, and the scale test (D-257).

    python3 wt_compare.py --wt-config <wt_config.json> [--variants R,E,...]

--variants: names among "baseline" and the config's variants; default: the
baseline and every look variant whose shards exist (a missing one is named
and skipped). Writes <out_root>/compare/ (windows_<v>.csv, wells.csv,
conditions.csv, scale.csv, SUMMARY.md); last line `WT COMPARE OK`.

The gate is ev_gate's (nothing of it is recomputed here) and a window is
flagged iff p < alpha, alpha the evaluation config's gate.alpha (the rule of
ev_rec_metrics, D-164).

Pure ASCII, LF only.
"""

import argparse
import json
import os
import sys

import numpy as np
import pandas as pd
from scipy.spatial.distance import pdist

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import wt_common as WC  # noqa: E402

BASELINE = "baseline"
EXPECTED_FLAGGED, EXPECTED_WINDOWS = 760, 1620     # REC_REPORT.md (C6)
QUANTILES = (5, 50, 95)
KEYS = ("well", "subregion", "window_idx")
ID_KEYS = ("well", "cls", "subregion", "window_idx")


def _gate_mod():
    WC.use_sbi()
    import ev_gate
    return ev_gate


# ------------------------------------------------------------------ (C1)

def gate_sets(gate_role, z_idx, z):
    """(z_ref, z_rank, z_null), each (M, N, d_z): the evaluation's gate
    rows by role (ev_gate.ROLE_REF, ROLE_RANK, ROLE_NULL), role_z =
    gate_role[z_idx]; z (M, n_z, d_z)."""
    eg = _gate_mod()
    gate_role = np.asarray(gate_role)
    z_idx = np.asarray(z_idx, dtype=np.int64)
    z = np.asarray(z)
    if z.ndim != 3 or z.shape[1] != z_idx.shape[0]:
        raise ValueError("z must be (M, n_z, d_z) with n_z = len(z_idx) = %d, got %s"
                         % (z_idx.shape[0], z.shape))
    role_z = gate_role[z_idx]
    out = tuple(z[:, role_z == r] for r in (eg.ROLE_REF, eg.ROLE_RANK, eg.ROLE_NULL))
    for name, a in zip(("reference", "rank", "null"), out):
        if a.shape[1] < 1:
            raise ValueError("the gate's %s set has no embedded row" % name)
    return out


def gate_windows(sets, z_test, factors, alpha):
    """dict of (n,) arrays T, p (float64), flag (bool): (C1) by
    ev_gate.gate; flag = p < alpha. z_test (M, n, d_z)."""
    eg = _gate_mod()
    z_ref, z_rank, z_null = sets
    out = eg.gate(z_ref, z_rank, z_null, z_test, list(factors))
    p = np.asarray(out["p"], dtype=np.float64)
    return {"T": np.asarray(out["T"], dtype=np.float64), "p": p, "flag": p < float(alpha)}


# ------------------------------------------------------------- (C2), (C3)

def _axis_cols(axes):
    return ["s_" + a for a in axes]


def well_table(ids, gate, medians, axes):
    """pandas DataFrame, one row per well: (C2), (C3). ids: dict of (n,)
    arrays well, cls, subregion, window_idx; gate: gate_windows' dict;
    medians (n, |axes|) the per-window posterior medians (unit box).
    Columns: well, cls, n, n_flagged, share_flagged, mean_T, s_<axis>...,
    s_mean (s_{w,a}: standard deviation, ddof 1, of the windows' medians;
    NaN for a well of one window)."""
    medians = np.asarray(medians, dtype=np.float64)
    n = len(ids["well"])
    if medians.shape != (n, len(axes)):
        raise ValueError("medians must be (%d, %d), got %s" % (n, len(axes), medians.shape))
    df = pd.DataFrame({"well": np.asarray(ids["well"], dtype=np.int64),
                       "cls": np.asarray(ids["cls"], dtype=np.int64),
                       "T": np.asarray(gate["T"], dtype=np.float64),
                       "flag": np.asarray(gate["flag"], dtype=bool)})
    scols = _axis_cols(axes)
    for j, c in enumerate(scols):
        df[c] = medians[:, j]
    g = df.groupby("well", sort=True)
    out = pd.DataFrame({"cls": g["cls"].first(), "n": g.size(),
                        "n_flagged": g["flag"].sum().astype(np.int64),
                        "mean_T": g["T"].mean()})
    out["share_flagged"] = out["n_flagged"] / out["n"]
    # s_{w,a}: ddof 1, NaN propagates (never skipped); a well of one window gives NaN
    sd = pd.DataFrame({c: g[c].apply(lambda x: x.std(ddof=1, skipna=False)
                                     if len(x) > 1 else np.nan) for c in scols})
    for c in scols:
        out[c] = sd[c]
    out["s_mean"] = sd[scols].mean(axis=1, skipna=False) if len(scols) else np.nan
    out = out.reset_index()
    return out[["well", "cls", "n", "n_flagged", "share_flagged", "mean_T"] + scols + ["s_mean"]]


# ------------------------------------------------------------------ (C4)

def condition_of(cls, control_cls):
    return np.where(np.asarray(cls) == control_cls, "control", "DUP")


def condition_table(wells, control_cls):
    """pandas DataFrame, one row per (variant, condition): (C4). wells:
    well_table's rows, with a `variant` column when several variants are
    stacked. Columns: variant, condition, n_wells, n_windows, n_flagged,
    share_flagged (pooled over windows), median_mean_T (median over wells of
    the well's mean T), agree_<axis>... (median over wells of s_{w,a}) and
    agree_mean (median over wells of the mean over a of s_{w,a}). The agreement
    medians run over the wells with a defined s (>= 2 windows); n_wells_used
    is their number (wells of one window are left out)."""
    w = wells.copy()
    if "variant" not in w.columns:
        w["variant"] = ""
    w["condition"] = condition_of(w["cls"].to_numpy(), control_cls)
    scols = [c for c in w.columns if c.startswith("s_") and c != "s_mean"]
    rows = []
    for (v, cond), g in w.groupby(["variant", "condition"], sort=True):
        nw = int(g["n"].sum())
        r = {"variant": v, "condition": cond, "n_wells": int(len(g)), "n_windows": nw,
             "n_flagged": int(g["n_flagged"].sum()),
             "share_flagged": (g["n_flagged"].sum() / nw) if nw else np.nan,
             "median_mean_T": float(np.median(g["mean_T"])) if len(g) else np.nan}
        used = g[np.isfinite(g["s_mean"].to_numpy(dtype=np.float64))]
        r["n_wells_used"] = int(len(used))
        for c in scols:
            col = used[c].to_numpy(dtype=np.float64)
            r["agree_" + c[2:]] = float(np.median(col)) if len(col) else np.nan
        sm = used["s_mean"].to_numpy(dtype=np.float64)
        r["agree_mean"] = float(np.median(sm)) if len(sm) else np.nan
        rows.append(r)
    return pd.DataFrame(rows)


# ------------------------------------------------------------------ (C5)

def _key_frame(d):
    df = pd.DataFrame({k: np.asarray(d["ids"][k], dtype=np.int64) for k in ID_KEYS})
    df["row"] = np.arange(len(df))
    if df.duplicated(list(KEYS)).any():
        raise ValueError("duplicate (well, subregion, window_idx) rows")
    return df


def embedding_scale(z_ref_all):
    """D_m: (M,) the median Euclidean distance over all pairs of distinct
    windows of member m (scipy.spatial.distance.pdist); z_ref_all (M, n,
    d_z), n >= 2."""
    z = np.asarray(z_ref_all, dtype=np.float64)
    if z.ndim != 3 or z.shape[1] < 2:
        raise ValueError("D_m needs z (M, n >= 2, d_z), got %s" % (z.shape,))
    D = np.array([np.median(pdist(z[m])) for m in range(z.shape[0])])
    if not np.all(D > 0):
        raise ValueError("a member's median pairwise distance is 0")
    return D


def scale_rows(ref, scaled, axes):
    """pandas DataFrame, one row per matched window: well, cls, subregion,
    window_idx, d, delta (and flag_ref, flag_v when both dicts carry `flag`).
    Rows matched on (well, subregion, window_idx) whatever their order; D_m
    over all the windows of ref. ref, scaled: dicts with ids, z, medians
    (and optionally flag)."""
    a = _key_frame(ref)
    b = _key_frame(scaled)
    m = a.merge(b, on=list(KEYS), suffixes=("_r", "_v"), how="inner")
    if len(m) == 0:
        raise ValueError("no window matches on (well, subregion, window_idx)")
    ir, iv = m["row_r"].to_numpy(), m["row_v"].to_numpy()
    zr = np.asarray(ref["z"], dtype=np.float64)
    zv = np.asarray(scaled["z"], dtype=np.float64)
    if zr.shape[0] != zv.shape[0] or zr.shape[2] != zv.shape[2]:
        raise ValueError("the two variants' embeddings differ in members or dimension")
    D = embedding_scale(zr)
    dist = np.linalg.norm(zv[:, iv, :] - zr[:, ir, :], axis=2)          # (M, n_m)
    d = (dist / D[:, None]).mean(axis=0)
    mr = np.asarray(ref["medians"], dtype=np.float64)
    mv = np.asarray(scaled["medians"], dtype=np.float64)
    if mr.shape[1] != len(axes) or mv.shape[1] != len(axes):
        raise ValueError("medians must have |axes| = %d columns" % len(axes))
    delta = np.abs(mv[iv] - mr[ir]).mean(axis=1)
    out = pd.DataFrame({"well": m["well"].to_numpy(), "cls": m["cls_r"].to_numpy(),
                        "subregion": m["subregion"].to_numpy(),
                        "window_idx": m["window_idx"].to_numpy(), "d": d, "delta": delta})
    if "flag" in ref and "flag" in scaled:
        out["flag_ref"] = np.asarray(ref["flag"], dtype=bool)[ir]
        out["flag_v"] = np.asarray(scaled["flag"], dtype=bool)[iv]
    out.attrs["n_ref"], out.attrs["n_scaled"] = len(a), len(b)
    return out


def scale_table(ref, scaled, axes, control_cls=0):
    """pandas DataFrame: (C5) for one scaled variant against R. ref,
    scaled: dicts with ids (well, cls, subregion, window_idx), z (M, n,
    d_z), medians (n, |axes|) and optionally flag (n,) bool; rows matched
    on (well, subregion, window_idx). One row per condition (control, DUP,
    all): n matched windows, the 5/50/95 % quantiles of d (d_q05, d_q50,
    d_q95) and of delta, and, with flags, the shares flagged in R and in the
    variant and their difference (variant minus R)."""
    rows = scale_rows(ref, scaled, axes)
    cond = condition_of(rows["cls"].to_numpy(), control_cls)
    has_flag = "flag_ref" in rows.columns
    out = []
    for name, sel in (("control", cond == "control"), ("DUP", cond == "DUP"),
                      ("all", np.ones(len(rows), dtype=bool))):
        g = rows[sel]
        r = {"condition": name, "n_matched": int(len(g))}
        for col in ("d", "delta"):
            for q in QUANTILES:
                r["%s_q%02d" % (col, q)] = (float(np.percentile(g[col], q))
                                            if len(g) else np.nan)
        if has_flag:
            r["share_flagged_ref"] = float(g["flag_ref"].mean()) if len(g) else np.nan
            r["share_flagged_v"] = float(g["flag_v"].mean()) if len(g) else np.nan
            r["share_flagged_change"] = r["share_flagged_v"] - r["share_flagged_ref"]
        out.append(r)
    return pd.DataFrame(out)


# ---------------------------------------------------------------- loading

def _shard_files(root, n_shards):
    """(list of (npz, json), list of missing paths) of a look's shards."""
    WC.use_sbi()
    import look_common as LC
    found, missing = [], []
    for k in range(int(n_shards)):
        npz, js = LC.sample_paths({"out_root": root}, k)
        if os.path.isfile(npz) and os.path.isfile(js):
            found.append((npz, js))
        else:
            missing.append(npz)
    return found, missing


def load_look(files, axes, variant="?"):
    """dict ids (dict), z (M, n, d_z), medians (n, |axes|), names: the look's
    shards concatenated in shard order. WtRefuse on an axis the look lacks
    or shards that disagree."""
    ids = {k: [] for k in ID_KEYS}
    zs, meds, names0 = [], [], None
    for npz, js in files:
        with open(js) as fh:
            names = list(json.load(fh)["axes"]["names"])
        if names0 is None:
            names0 = names
        elif names != names0:
            raise WC.WtRefuse("%s: axes.names differ from the first shard's" % js)
        miss = [a for a in axes if a not in names]
        if miss:
            raise WC.WtRefuse("%s: readable axes %s not in axes.names %s" % (js, miss, names))
        idx = [names.index(a) for a in axes]
        with np.load(npz) as d:
            for k in ID_KEYS:
                ids[k].append(np.asarray(d[k], dtype=np.int64))
            draws = d["draws"]
            meds.append(np.median(np.asarray(draws[:, :, idx], dtype=np.float64), axis=1))
            zs.append(np.asarray(d["z"]))
    medians = np.concatenate(meds, axis=0)
    bad = int(np.sum(~np.all(np.isfinite(medians), axis=1)))
    if bad:
        raise WC.WtRefuse("%s: %d window(s) with a non-finite posterior median" % (variant, bad))
    return {"ids": {k: np.concatenate(v) for k, v in ids.items()},
            "z": np.concatenate(zs, axis=1), "medians": medians,
            "names": names0}


# ------------------------------------------------------------------- main

def _md_table(df, floatfmt="%.4g"):
    def cell(v):
        if isinstance(v, (float, np.floating)):
            return "nan" if not np.isfinite(v) else floatfmt % v
        return str(v)
    lines = ["| " + " | ".join(df.columns) + " |", "|" + "---|" * len(df.columns)]
    for _, r in df.iterrows():
        lines.append("| " + " | ".join(cell(r[c]) for c in df.columns) + " |")
    return "\n".join(lines)


def _summary(wt, cond, scale, flagged_baseline, skipped, used):
    L = ["# LindDUP window test: comparison (D-257)", "",
         "Variants compared: %s." % (", ".join(used) if used else "none"), ""]
    if skipped:
        L += ["Skipped (shards missing): " + "; ".join(skipped), ""]
    L += ["## Baseline check (C6)", ""]
    if flagged_baseline is None:
        L += ["The baseline was not compared; expected %d of %s windows flagged."
              % (EXPECTED_FLAGGED, "{:,}".format(EXPECTED_WINDOWS)), ""]
    else:
        nf, n = flagged_baseline
        L += ["Baseline flagged: %d of %s windows; expected %d of %s (REC_REPORT.md): %s."
              % (nf, "{:,}".format(n), EXPECTED_FLAGGED, "{:,}".format(EXPECTED_WINDOWS),
                 "MATCH" if (nf, n) == (EXPECTED_FLAGGED, EXPECTED_WINDOWS) else "DIFFERENT"), ""]
    L += ["## Conditions (C4)", "", _md_table(cond), ""]
    L += ["## Scale test (C5)", ""]
    L += [_md_table(scale), ""] if len(scale) else ["No scaled variant was compared.", ""]
    return "\n".join(L)


def main(argv=None):
    ap = argparse.ArgumentParser(description="LindDUP window test: the comparison (W4)")
    ap.add_argument("--wt-config", required=True)
    ap.add_argument("--variants", default=None,
                    help="comma-separated: %s and/or the config's variants" % BASELINE)
    try:
        args = ap.parse_args(argv)
    except SystemExit as e:
        return WC.EXIT_ARGS if e.code else 0
    try:
        return _run(args)
    except WC.WtRefuse as exc:
        print("REFUSED: %s" % exc)
        return WC.EXIT_REFUSE


def _run(args, log=print):
    wt = WC.load(args.wt_config)
    WC.use_sbi()
    import ev_rec_config
    try:
        ecfg = ev_rec_config.load(wt["eval_config"])
    except (OSError, ValueError) as exc:
        raise WC.WtRefuse("cannot read the evaluation config %s: %s" % (wt["eval_config"], exc))
    factors, alpha = list(ecfg.gate["factors"]), float(ecfg.gate["alpha"])
    axes = list(wt["readable_axes"])
    control = wt["control_cls"]
    try:
        with np.load(wt["eval_sim_npz"]) as d:
            sets = gate_sets(d["gate_role"], d["z_idx"], d["z"])
    except (OSError, KeyError, ValueError) as exc:
        raise WC.WtRefuse("cannot build the gate's sets from %s: %s" % (wt["eval_sim_npz"], exc))
    log("gate: factors %s, alpha %g, sets (ref, rank, null) = %s"
        % (factors, alpha, [s.shape[1] for s in sets]))

    # which variants
    if args.variants:
        wanted = [v for v in args.variants.split(",") if v]
        bad = [v for v in wanted if v != BASELINE and v not in wt["variants"]]
        if bad:
            raise WC.WtRefuse("unknown variant(s) %s" % bad)
    else:
        wanted = [BASELINE] + list(wt["look_variants"])
    scaled_v = [v for v in wanted if v != BASELINE and wt["variants"][v]["scale"] != 1.0]
    need = list(wanted)
    if scaled_v and "R" not in need:
        need.append("R")

    with open(wt["base_look_config"]) as fh:
        base_shards = int(json.load(fh)["n_shards"])
    data, skipped = {}, []
    for v in need:
        if v == BASELINE:
            root, ns = wt["baseline_look_root"], base_shards
        else:
            root, ns = WC.variant_paths(wt, v)["look_root"], wt["look_n_shards"]
        files, missing = _shard_files(root, ns)
        if missing:
            skipped.append("%s (%d of %d shard(s) missing under %s)"
                           % (v, len(missing), ns, root))
            log("SKIPPED variant %s: %d of %d shard(s) missing under %s"
                % (v, len(missing), ns, root))
            continue
        d = load_look(files, axes, v)
        g = gate_windows(sets, d["z"], factors, alpha)
        d["gate"] = g
        d["flag"] = g["flag"]
        data[v] = d
        log("variant %s: %d windows, %d flagged" % (v, len(g["p"]), int(g["flag"].sum())))

    out_dir = WC.out_paths(wt)["compare"]
    if not any(v in data for v in wanted):
        raise WC.WtRefuse("no requested variant has its look shards: %s" % "; ".join(skipped))
    os.makedirs(out_dir, exist_ok=True)
    used = [v for v in need if v in data and v in wanted]
    well_rows = []
    for v in used:
        d = data[v]
        df = pd.DataFrame({k: d["ids"][k] for k in ID_KEYS})
        df["T"], df["p"], df["flag"] = d["gate"]["T"], d["gate"]["p"], d["gate"]["flag"]
        for j, a in enumerate(axes):
            df["mu_" + a] = d["medians"][:, j]
        WC.write_text_atomic(os.path.join(out_dir, "windows_%s.csv" % v),
                             df.to_csv(index=False))
        wtab = well_table(d["ids"], d["gate"], d["medians"], axes)
        wtab.insert(0, "variant", v)
        well_rows.append(wtab)
    wells = pd.concat(well_rows, ignore_index=True) if well_rows else pd.DataFrame(
        columns=["variant", "well", "cls", "n", "n_flagged", "share_flagged", "mean_T", "s_mean"])
    cond = condition_table(wells, control) if len(wells) else pd.DataFrame()
    WC.write_text_atomic(os.path.join(out_dir, "wells.csv"), wells.to_csv(index=False))
    WC.write_text_atomic(os.path.join(out_dir, "conditions.csv"), cond.to_csv(index=False))

    scale_rows_ = []
    if "R" in data:
        for v in scaled_v:
            if v not in data:
                continue
            t = scale_table(data["R"], data[v], axes, control)
            t.insert(0, "variant", v)
            scale_rows_.append(t)
            log("scale test %s vs R: %d matched window(s) of %d (R) and %d (%s)"
                % (v, int(t.loc[t["condition"] == "all", "n_matched"].iloc[0]),
                   len(data["R"]["ids"]["well"]), len(data[v]["ids"]["well"]), v))
    elif scaled_v:
        skipped.append("scale test (R not available)")
        log("SKIPPED the scale test: R not available")
    scale = pd.concat(scale_rows_, ignore_index=True) if scale_rows_ else pd.DataFrame()
    WC.write_text_atomic(os.path.join(out_dir, "scale.csv"), scale.to_csv(index=False))

    fb = None
    if BASELINE in data and BASELINE in used:
        fl = data[BASELINE]["flag"]
        fb = (int(fl.sum()), int(fl.size))
        log("baseline flagged: %d of %d windows (expected %d of %d)"
            % (fb[0], fb[1], EXPECTED_FLAGGED, EXPECTED_WINDOWS))
    WC.write_text_atomic(os.path.join(out_dir, "SUMMARY.md"),
                         _summary(wt, cond, scale, fb, skipped, used))
    log("WT COMPARE OK")
    return WC.EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
