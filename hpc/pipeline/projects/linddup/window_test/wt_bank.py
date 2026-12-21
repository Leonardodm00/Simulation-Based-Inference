#!/usr/bin/env python3
"""Block W3 (specs/LINDDUP_WINDOW_TEST.md sec. 3 and 6): the window test's
recording banks -- the raw recordings of LindDUP's wells through W1's patches
and W2's windows into one arm-R bank per variant, with the configs the first
look runs on and the provenance tables (D-257).

    python3 wt_bank.py --wt-config <wt_config.json> [--ncpus N] [--wells i,j]
                       [--check-against <existing real shard_0000.npz>]
    python3 wt_bank.py --wt-config <wt_config.json> --submit [--dry-run]

Last line `WT BANK OK` (exit 0) or `REFUSED: <reason>` (exit 3); exit 2 on
bad arguments.

CONTRACT (wave 1): the signatures below are fixed.

Pure ASCII, LF only.
"""

import argparse
import concurrent.futures
import csv
import datetime
import io
import json
import os
import socket
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import wt_common as WC  # noqa: E402
import wt_patches as WP  # noqa: E402  (called as WP.select_patches: injectable in tests)
import wt_pool as WPOOL  # noqa: E402  (called as WPOOL.patch_windows)

REAL_VERSION = 2            # the existing real bank's (bank_real.REAL_VERSION): same ids
SPEC = "specs/LINDDUP_WINDOW_TEST.md"
BANK_NAME = "wt_bank"
X_UNIT = {"R": "spikes per bin per electrode", "E": "spikes per bin per electrode",
          "N": "dimensionless (x / mbar)"}
PATCH_COLUMNS = ("well", "culture", "cls", "rank", "r", "c", "member_ids", "member_mfrs", "u",
                 "median_mfr", "n_valid", "well_median_mfr", "n_candidates", "n_eligible")
WINDOW_COLUMNS = ("well", "rank", "window_idx", "start", "mbar", "n_fired", "kept")


# ---------------------------------------------------------------- reading

def _read_json(path, what):
    try:
        with open(path) as fh:
            d = json.load(fh)
    except (OSError, ValueError) as exc:
        raise WC.WtRefuse("cannot read %s %s: %s" % (what, path, exc))
    if not isinstance(d, dict):
        raise WC.WtRefuse("%s %s: not a JSON object" % (what, path))
    return d


def _need(d, dotted, path):
    cur = d
    for k in dotted.split("."):
        if not isinstance(cur, dict) or k not in cur:
            raise WC.WtRefuse("%s: key %s is missing" % (path, dotted))
        cur = cur[k]
    return cur


def _rule_text(wt):
    """The sidecar's rule: uniform_3x3 (v1) or near_similar_9_reach3 (D-264)."""
    if wt["region_rule"] == "square":
        return "uniform_%dx%d" % (wt["patch_side"], wt["patch_side"])
    return "near_similar_%d_reach%d" % (wt["patch_side"] ** 2, wt["region_reach"])


def _windows_text(wt):
    if wt["region_rule"] == "square":
        return ("W samples back to back from t = 0 (D-056); %d uniform %dx%d patches per well "
                "(D-257)" % (wt["n_patches"], wt["patch_side"], wt["patch_side"]))
    return ("W samples back to back from t = 0 (D-056); %d regions per well of %d electrodes "
            "within %d grid steps of a seed with rates closest to its (D-257, D-264)"
            % (wt["n_patches"], wt["patch_side"] ** 2, wt["region_reach"]))


def _extractor_dir(base):
    """The extractor folder: WT_SBIX_DIR (tests, overrides) else the base
    pipeline config's paths.sbix_dir."""
    return os.environ.get("WT_SBIX_DIR") or base["paths"].get("sbix_dir")


def read_recordings_map(path):
    """{extracted_path: (raw_path_new, n_electrode_files)} of the recordings map."""
    try:
        with io.open(path, "r", encoding="utf-8-sig", newline="") as fh:
            rows = list(csv.DictReader(fh))
    except OSError as exc:
        raise WC.WtRefuse("cannot read the recordings map %s: %s" % (path, exc))
    out = {}
    for i, r in enumerate(rows):
        for k in ("extracted_path", "raw_path_new", "n_electrode_files"):
            if k not in r:
                raise WC.WtRefuse("%s: no column %s" % (path, k))
        key = (r["extracted_path"] or "").strip().replace(os.sep, "/")
        if not key:
            continue
        try:
            n = int(float(r["n_electrode_files"]))
        except (TypeError, ValueError):
            raise WC.WtRefuse("%s row %d (%s): n_electrode_files %r is not a number"
                              % (path, i + 2, key, r["n_electrode_files"]))
        val = (r["raw_path_new"].strip(), n)
        if key in out and out[key] != val:
            raise WC.WtRefuse("%s: two different rows for %s" % (path, key))
        out[key] = val
    return out


# ---------------------------------------------------------------- one well

def _well_task(a):
    """One well (runs in a worker, or in process): the raw folder -> its
    patches and the windows of every variant. Returns a picklable dict."""
    WC.use_extractor(a["sbix_dir"])
    try:
        import channel_subset_extraction as CSE
        inv = CSE.load_ptrain_folder(a["folder"], fs_raw=a["fs_raw"], index_base=a["index_base"],
                                     name_pattern=a["name_pattern"],
                                     varname=a["varname"] or CSE.PTRAIN_VARNAME,
                                     fmt=a["fmt"] or CSE.DEFAULT_PTRAIN_FORMAT)
        if len(inv.spikes) != a["n_files"]:
            raise WC.WtRefuse("%s: %d electrode file(s), the recordings map says %d"
                              % (a["culture"], len(inv.spikes), a["n_files"]))
        if a["T_rec_manifest"] is not None and abs(inv.T_rec - a["T_rec_manifest"]) > a["dt"]:
            raise WC.WtRefuse("%s: T_rec %.6f s, the manifest's %.6f s (more than one bin of "
                              "%g s apart)" % (a["culture"], inv.T_rec, a["T_rec_manifest"],
                                               a["dt"]))
        mfr_d = CSE.mean_firing_rates(inv, inv.T_rec)
        ids = np.asarray(sorted(mfr_d), dtype=np.int64)
        mfr = np.asarray([mfr_d[int(k)] for k in ids], dtype=np.float64)
        coords = [CSE.electrode_coords(int(k), a["grid_width"], a["index_base"]) for k in ids]
        rows = np.asarray([c.row for c in coords], dtype=np.int64)
        cols = np.asarray([c.col for c in coords], dtype=np.int64)
    except WC.WtRefuse:
        raise
    except (ValueError, OSError, KeyError) as exc:      # PtrainLoadError is a ValueError
        raise WC.WtRefuse("%s: %s: %s" % (a["culture"], type(exc).__name__, exc))
    try:
        sel, info = WP.select_patches(ids, rows, cols, mfr, a["lo"], a["hi"],
                                      n_patches=a["n_patches"], side=a["side"],
                                      rule=a["rule"], reach=a["reach"])
        patches = []
        for s in sel:
            spikes = [inv.spikes[int(e)].astype(np.float64) / inv.fs_raw for e in s.member_ids]
            res = WPOOL.patch_windows(spikes, inv.T_rec, a["dt"], a["sigma"], a["W"], a["variants"])
            patches.append({"rank": int(s.rank), "r": int(s.r), "c": int(s.c),
                            "member_ids": [int(e) for e in s.member_ids],
                            "member_mfrs": [float(mfr[int(p)]) for p in s.members],
                            "u": float(s.u), "median_mfr": float(s.median_mfr), "windows": res})
    except ValueError as exc:       # W1's or W2's refusal of this well (amendment 2, D-261)
        raise WC.WtRefuse("%s: %s" % (a["culture"], exc))
    return {"well": a["well"], "info": dict(info), "patches": patches, "T_rec": float(inv.T_rec)}


# ---------------------------------------------------------------- checks

def _bank_files(wt, v):
    vp = WC.variant_paths(wt, v)
    return vp, os.path.dirname(vp["real_shard"])


def _refuse_existing_shards(wt):
    for v in wt["variants"]:
        vp, folder = _bank_files(wt, v)
        if os.path.isdir(folder):
            held = sorted(f for f in os.listdir(folder) if f.startswith("shard_"))
            if held:
                raise WC.WtRefuse("%s already holds %s: a bank is never overwritten; move it "
                                  "aside or give another out_root" % (folder, ", ".join(held)))


def check_ids(arrays, existing, label="the existing bank"):
    """--check-against: cls, donor, batch, rep_group of every well in both
    banks equal; WtRefuse otherwise (nothing written yet)."""
    for k in ("well", "cls", "donor", "batch", "rep_group"):
        if k not in existing:
            raise WC.WtRefuse("%s has no %s array: cannot check the ids" % (label, k))

    def per_well(arr):
        d = {}
        for i, w in enumerate(arr["well"].tolist()):
            d.setdefault(w, set()).add(tuple(int(arr[k][i]) for k in
                                             ("cls", "donor", "batch", "rep_group")))
        return d
    mine, old = per_well(arrays), per_well(existing)
    common = sorted(set(mine) & set(old))
    if not common:
        raise WC.WtRefuse("no well in common with %s: nothing to check against" % label)
    bad = []
    for w in common:
        if len(mine[w]) != 1 or len(old[w]) != 1 or mine[w] != old[w]:
            bad.append("well %d: new %s, existing %s (cls, donor, batch, rep_group)"
                       % (w, sorted(mine[w]), sorted(old[w])))
    if bad:
        raise WC.WtRefuse("ids differ from %s: %s%s" % (label, "; ".join(bad[:5]),
                                                       " ..." if len(bad) > 5 else ""))
    return len(common)


# ---------------------------------------------------------------- build

def build(wt, ncpus=None, wells=None, check_against=None, log=print):
    """Builds every variant's bank, the configs and the tables (sec. 6,
    Block W3, steps 1-5); returns the report dict. wt: wt_common.load's
    dict. WtRefuse on any refusal (nothing written before the checks)."""
    ncpus = max(1, int(ncpus or 1))
    # (1) the inputs
    base_path = wt["base_pipeline_config"]
    base = _read_json(base_path, "the base pipeline config")
    sbix = _extractor_dir(base)
    try:
        WC.use_extractor(sbix)
    except WC.WtRefuse:
        raise
    WC.use_sbi()
    import cohort_manifest as CM
    import cohort_map as CMAP
    import bank_export as EXP
    import latent_bank as LB
    import latent_nuisance as LN
    # [amendment 8, check M2 of 2026-12-21] a tag given in the configuration is
    # the base config's dataset: the evaluation's view reads <dataset>_real
    if wt.get("_dataset_tag_given") and base.get("dataset") != wt["dataset_tag"]:
        raise WC.WtRefuse("dataset_tag %r is not the base pipeline config's dataset %r (%s): the "
                          "view's banks are named after the dataset"
                          % (wt["dataset_tag"], base.get("dataset"), base_path))
    extract_root = _need(base, "real.extract_root", base_path)
    man_path = os.path.join(extract_root, "cohort_manifest.json")
    if not os.path.isfile(man_path + ".sha256"):
        raise WC.WtRefuse("no .sha256 beside %s" % man_path)
    try:
        man = CM.read_manifest(man_path)
    except (CM.ManifestError, OSError, ValueError) as exc:
        raise WC.WtRefuse("the cohort manifest %s: %s" % (man_path, exc))
    if wt["manifest_sha256_prefix"] != WC.MANIFEST_ANY and \
            not man["_digest"].startswith(wt["manifest_sha256_prefix"]):
        raise WC.WtRefuse("cohort manifest sha256 %s, the configuration expects %s"
                          % (man["_digest"][:16], wt["manifest_sha256_prefix"]))
    dt, sigma, _eps, _rec = CM.sim_preprocessing_from_manifest(man)
    pre = man["preprocessing"]
    t_win = float(_need(base, "bank.t_win_s", base_path))
    W = int(round(t_win / dt))
    cmap_path = _need(base, "real.cohort_map", base_path)
    try:
        cmap = None if cmap_path is None else CMAP.read_cohort_map(cmap_path, man)
    except (CMAP.CohortMapError, OSError) as exc:
        raise WC.WtRefuse("the cohort map: %s" % exc)
    rmap = read_recordings_map(wt["recordings_map"])
    classes = list(man["classes"])
    man_wells = man["wells"]
    parts_of = []
    for w in man_wells:
        parts = w["out_dir"].replace(os.sep, "/").split("/")
        if len(parts) < 3:
            raise WC.WtRefuse("%s: its folder %s has no <class>/<root>/ prefix"
                              % (w["culture"], w["out_dir"]))
        parts_of.append(parts)
    roots = sorted({p[1] for p in parts_of})
    included = list(range(len(man_wells))) if cmap is None else sorted(cmap.donor_of)
    if wells is not None:
        bad = [w for w in wells if w not in included]
        if bad:
            raise WC.WtRefuse("--wells %s: not in the included set (0..%d, excluded wells give "
                              "no row)" % (bad, len(man_wells) - 1))
        included = sorted(set(wells))
    sf = man.get("source_format") or {}
    tasks, ids_of = [], {}
    for wi in included:
        w = man_wells[wi]
        parts = parts_of[wi]
        if parts[0] not in classes:
            raise WC.WtRefuse("%s: its folder %r names no class of %r"
                              % (w["culture"], parts[0], classes))
        key = wt.get("recordings_map_root", WC.DEFAULT_MAP_ROOT) + "/" + "/".join(parts)
        if key not in rmap:
            raise WC.WtRefuse("%s: no row for %s in the recordings map %s"
                              % (w["culture"], key, wt["recordings_map"]))
        raw_rel, n_files = rmap[key]
        folder = os.path.join(wt["raw_root"], raw_rel)
        if not os.path.isdir(folder):
            raise WC.WtRefuse("%s: raw folder %s is missing" % (w["culture"], folder))
        ids_of[wi] = {"cls": classes.index(parts[0]), "batch": roots.index(parts[1]),
                      "donor": wi if cmap is None else cmap.donor_of[wi],
                      "rep_group": wi if cmap is None else cmap.rep_group_of[wi]}
        tasks.append({
            "sbix_dir": sbix, "well": wi, "culture": w["culture"], "folder": folder,
            "n_files": n_files, "T_rec_manifest": w.get("T_rec"), "dt": dt, "sigma": sigma, "W": W,
            "fs_raw": float(pre["fs_raw"]), "index_base": int(pre["index_base"]),
            "grid_width": int(pre["grid_width"]), "lo": float(pre["mfr_threshold"]),
            "hi": None if pre.get("mfr_max") is None else float(pre["mfr_max"]),
            "name_pattern": sf.get("ptrain_name_pattern"), "varname": sf.get("ptrain_varname"),
            "fmt": sf.get("ptrain_format"), "n_patches": wt["n_patches"], "side": wt["patch_side"],
            "rule": wt["region_rule"], "reach": wt["region_reach"], "variants": wt["variants"]})
    # the cheap refusals, before the long loading
    _refuse_existing_shards(wt)
    sim_target = os.path.join(_need(base, "paths.banks_root", base_path),
                              wt.get("dataset_tag", WC.DEFAULT_DATASET_TAG) + "_sim")
    if not os.path.isdir(sim_target):
        raise WC.WtRefuse("the base config's simulated bank %s is missing (the first look needs "
                          "it through the symlink)" % sim_target)
    for v in wt["variants"]:
        link = WC.variant_paths(wt, v)["sim_link"]
        if os.path.lexists(link) and not (os.path.islink(link) and
                                          os.path.realpath(link) == os.path.realpath(sim_target)):
            raise WC.WtRefuse("%s exists and is not a link to %s" % (link, sim_target))
    existing = None
    if check_against is not None:
        try:
            existing, _sc = LB.read_shard(check_against)
        except (OSError, ValueError, KeyError) as exc:
            raise WC.WtRefuse("cannot read --check-against %s: %s" % (check_against, exc))
    log("[wt] %d well(s) to build, W = %d samples, dt = %g s, ncpus %d"
        % (len(tasks), W, dt, ncpus))

    # (2) the wells
    if ncpus > 1 and len(tasks) > 1:
        with concurrent.futures.ProcessPoolExecutor(max_workers=ncpus) as ex:
            results = list(ex.map(_well_task, tasks))
    else:
        results = [_well_task(t) for t in tasks]

    # (3) the rows, in (well, patch rank, window) order
    names = list(wt["variants"])
    X = {v: [] for v in names}
    cols = {k: [] for k in ("cls", "donor", "well", "batch", "subregion", "window_idx",
                            "rep_group")}
    prow, wrow, per_well, no_patch = [], [], [], []
    dropped = 0
    for res in results:
        wi = res["well"]
        w = man_wells[wi]
        ids = ids_of[wi]
        n_before = len(cols["well"])
        info = res["info"]
        for p in res["patches"]:
            prow.append({"well": wi, "culture": w["culture"], "cls": ids["cls"], "rank": p["rank"],
                         "r": p["r"], "c": p["c"],
                         "member_ids": ";".join(str(e) for e in p["member_ids"]),
                         "member_mfrs": ";".join(repr(x) for x in p["member_mfrs"]),
                         "u": repr(p["u"]), "median_mfr": repr(p["median_mfr"]),
                         "n_valid": info["n_valid"], "well_median_mfr": repr(float(
                             info["well_median_mfr"])),
                         "n_candidates": info["n_candidates"], "n_eligible": info["n_eligible"]})
            wins = p["windows"]
            first = wins[names[0]][1]
            kept = np.asarray(first["kept"], dtype=bool)
            for v in names:
                x, inf = wins[v]
                if not np.array_equal(np.asarray(inf["kept"], dtype=bool), kept) or \
                        x.shape[0] != int(kept.sum()):
                    raise RuntimeError("W2 broke its contract: the kept windows differ between "
                                       "variants (well %d, patch %d)" % (wi, p["rank"]))
                X[v].append(np.ascontiguousarray(x, dtype=np.float32))
            start = np.asarray(first["start"], dtype=np.int64)
            for j in range(start.size):
                wrow.append({"well": wi, "rank": p["rank"], "window_idx": int(start[j]) // W,
                             "start": int(start[j]), "mbar": repr(float(first["mbar"][j])),
                             "n_fired": int(first["n_fired"][j]), "kept": int(kept[j])})
            dropped += int((~kept).sum())
            n_k = int(kept.sum())
            for k, val in (("cls", ids["cls"]), ("donor", ids["donor"]), ("well", wi),
                           ("batch", ids["batch"]), ("subregion", p["rank"]),
                           ("rep_group", ids["rep_group"])):
                cols[k].extend([val] * n_k)
            cols["window_idx"].extend((start[kept] // W).astype(np.int64).tolist())
        n_rows = len(cols["well"]) - n_before
        per_well.append({"well": wi, "culture": w["culture"], "n_patches": len(res["patches"]),
                         "n_rows": n_rows, "n_valid": int(info["n_valid"]),
                         "n_eligible": int(info["n_eligible"])})
        if n_rows == 0:
            no_patch.append("/".join(parts_of[wi]))
            log("[wt]   %s (%s): no row (%d patch(es) selected)"
                % (w["culture"], w["out_dir"], len(res["patches"])))
    n = len(cols["well"])
    if n == 0:
        raise WC.WtRefuse("no window: every well is without a patch or without a fired window")
    base_arrays = {
        "theta": np.zeros((n, 0), dtype=np.float32), "nu": np.zeros((n, 5), dtype=np.float32),
        "cls": np.asarray(cols["cls"], dtype=np.int64),
        "realisation_id": np.asarray(cols["well"], dtype=np.uint64),
        "donor": np.asarray(cols["donor"], dtype=np.int64),
        "well": np.asarray(cols["well"], dtype=np.int64),
        "batch": np.asarray(cols["batch"], dtype=np.int64),
        "subregion": np.asarray(cols["subregion"], dtype=np.int64),
        "window_idx": np.asarray(cols["window_idx"], dtype=np.int64),
        "contaminated": np.zeros(n, dtype=bool),
        "rep_group": np.asarray(cols["rep_group"], dtype=np.int64)}

    # (4) the ids against the existing bank
    n_checked = None
    if existing is not None:
        n_checked = check_ids(base_arrays, existing)
        log("[wt] ids equal the existing bank's on %d well(s)" % n_checked)
    _refuse_existing_shards(wt)             # again, right before writing

    # (5) the files
    per_class = {c: {"windows": int(np.sum(base_arrays["cls"] == i)),
                     "wells": int(len(set(base_arrays["well"][base_arrays["cls"] == i].tolist())))}
                 for i, c in enumerate(classes)}
    n_wells = len(set(base_arrays["well"].tolist()))
    cmap_spec = None if cmap is None else {
        "sha256": cmap.sha256, "donor_labels": list(cmap.donor_labels),
        "rep_group_labels": list(cmap.rep_group_labels), "excluded": list(cmap.excluded),
        "n_wells_included": len(cmap.donor_of)}
    latent_spec = {"kind": "campaign_real", "classes": classes, "class_roots": roots,
                   "theta": "absent: no labels (zero columns)",
                   "windows": _windows_text(wt),
                   "n_e": int(wt["patch_side"]) ** 2,
                   "floor_hz_of_the_sim_bank": base.get("bank", {}).get("floor_hz"),
                   "cohort_manifest_sha256": man["_digest"], "cohort_map": cmap_spec}
    built = datetime.datetime.now().astimezone().isoformat(timespec="seconds")
    written = {}
    for v in names:
        spec = wt["variants"][v]
        arrays = dict(base_arrays)
        arrays["x"] = np.ascontiguousarray(np.concatenate(X[v], axis=0), dtype=np.float32)
        side = LB.build_sidecar(
            param_names=[], bounds_theta=[], coord="unit_box", fs=1.0 / dt, w_size=dt,
            T_win=t_win, W=W, scale_convention=WC.SCALE_CONVENTIONS[spec["pool"]], latent_spec=latent_spec,
            nuisance_spec={"kind": "none", "components": list(LN.NU_COMPONENTS)},
            realisation_spec={"kind": "recording", "realisation_id": "the well's index"},
            gap_spec={"kind": "none"}, generator_sha256=man["_digest"], theta_withheld=False,
            arm="R",
            extra={"per_class": per_class, "n_wells": n_wells,
                   "wells_without_patches": no_patch, "windows_dropped": dropped,
                   "real_version": REAL_VERSION,
                   "extraction": EXP.extraction_provenance(man, sigma, EXP.RATE_APPLIED),
                   "window_test": {"variant": v, "pool": spec["pool"],
                                   "scale": float(spec["scale"]), "x_unit": X_UNIT[spec["pool"]],
                                   "n_patches": int(wt["n_patches"]),
                                   "rule": _rule_text(wt),
                                   "spec": SPEC},
                   "host": socket.gethostname(), "built": built})
        vp = WC.variant_paths(wt, v)
        LB.write_shard(vp["real_shard"], arrays, side)
        link = vp["sim_link"]
        if not os.path.lexists(link):
            os.symlink(sim_target, link)
        written[v] = {"shard": vp["real_shard"], "rows": int(n),
                      "contract_digest": side["contract_digest"]}
        log("[wt] wrote %s  rows %d" % (vp["real_shard"], n))
        if v in wt["look_variants"]:
            pc = json.loads(json.dumps(base))
            pc["paths"]["banks_root"] = vp["banks_root"]
            WC.write_json_atomic(vp["pipeline_config"], pc)
            lc = _read_json(wt["base_look_config"], "the base look config")
            lc["out_root"] = vp["look_root"]
            lc["n_shards"] = int(wt["look_n_shards"])
            WC.write_json_atomic(vp["look_config"], lc)
    op = WC.out_paths(wt)
    _write_csv(op["patches"], PATCH_COLUMNS, prow)
    _write_csv(op["windows"], WINDOW_COLUMNS, wrow)
    report = {"built": built, "n_wells": n_wells, "n_rows": int(n), "W": W, "dt": dt,
              "t_win_s": t_win, "per_class": per_class, "wells_without_patches": no_patch,
              "windows_dropped": dropped, "per_well": per_well, "variants": written,
              "manifest_sha256": man["_digest"], "cohort_map_sha256":
              None if cmap is None else cmap.sha256,
              "check_against": None if check_against is None else
              {"path": os.path.abspath(check_against), "wells_checked": n_checked},
              "wells_arg": None if wells is None else sorted(set(wells)),
              "patches_csv": op["patches"], "windows_csv": op["windows"]}
    WC.write_json_atomic(op["report"], report)
    log("[wt] wrote %s, %s, %s" % (op["patches"], op["windows"], op["report"]))
    return report


def _write_csv(path, columns, rows):
    buf = io.StringIO()
    wr = csv.writer(buf, lineterminator="\n")
    wr.writerow(columns)
    for r in rows:
        wr.writerow([r[c] for c in columns])
    WC.write_text_atomic(path, buf.getvalue())


# ---------------------------------------------------------------- submit

def submit(wt, dry_run=False, out=print, ncpus=None, wells=None, check_against=None):
    """Submits the build as one job (or prints the qsub line); returns the
    exit code."""
    base = _read_json(wt["base_pipeline_config"], "the base pipeline config")
    # a stale extractor checkout is refused here, on the login node, not by the job
    WC.use_extractor(_extractor_dir(base))
    env = _need(base, "envs.extract", wt["base_pipeline_config"])
    work_root = _need(base, "paths.work_root", wt["base_pipeline_config"])
    j = wt["jobs"]["bank"]
    pipe_dir = os.path.join(WC.CHECKOUT, "hpc", "pipeline")
    if pipe_dir not in sys.path:
        sys.path.insert(0, pipe_dir)
    import envs as E
    jd = WC.out_paths(wt)["jobs"]
    argv_file = os.path.join(jd, "%s.argv" % BANK_NAME)
    log = os.path.join(jd, "logs", "%s.log" % BANK_NAME)
    for p in (WC.JOB_SCRIPT, WC.JOBS_DIR):
        if not os.path.exists(p):
            raise WC.WtRefuse("missing in this checkout: %s" % p)
    variables = ("ARGV_FILE=%s,ENV_NAME=%s,WORKDIR=%s,SKIP_CONDA=%s,JOBS_DIR=%s,WORK_ROOT=%s,"
                 "ROADMAP_STAGE=" % (argv_file, env, WC.CHECKOUT, "1" if E.skip_conda() else "0",
                                     WC.JOBS_DIR, work_root))
    for v in (argv_file, log, WC.CHECKOUT, work_root, wt["_path"]):
        if "," in v:
            raise WC.WtRefuse("a path with a comma cannot be passed through qsub -v: %r" % v)
    argv = [E.python_in_env(), os.path.join(HERE, "wt_bank.py"), "--wt-config", wt["_path"],
            "--ncpus", str(int(ncpus or j["ncpus"]))]
    if wells:
        argv += ["--wells", ",".join(str(w) for w in wells)]
    if check_against:
        argv += ["--check-against", os.path.abspath(check_against)]
    line = ["qsub", "-N", BANK_NAME, "-q", str(j["queue"]),
            "-l", "select=1:ncpus=%d:mem=%s" % (int(j["ncpus"]), j["mem"]),
            "-l", "walltime=%s" % j["walltime"], "-j", "oe", "-o", log, "-v", variables,
            WC.JOB_SCRIPT]
    if dry_run:
        out("WT BANK SUBMIT: would be submitted:\n    %s\n    command: %s"
            % (" ".join(line), " ".join(argv)))
        out("WT BANK DRY RUN: 1 job would be submitted; nothing written")
        return WC.EXIT_OK
    import pbs as PBS
    os.makedirs(os.path.join(jd, "logs"), exist_ok=True)
    WC.write_text_atomic(argv_file, "\n".join(argv) + "\n")
    try:
        job = PBS.submit(line)
    except PBS.SubmitError as exc:
        out("WT BANK SUBMIT FAILED: %s" % exc)
        return 4
    out("WT BANK SUBMIT OK: job %s, log %s" % (job, log))
    return WC.EXIT_OK


# ---------------------------------------------------------------- main

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--wt-config", required=True, help="wt_config.json")
    ap.add_argument("--ncpus", type=int, default=1, help="worker processes (default 1: in process)")
    ap.add_argument("--wells", default=None, help="comma-separated manifest well indices")
    ap.add_argument("--check-against", default=None, help="an existing real shard_0000.npz")
    ap.add_argument("--submit", action="store_true", help="submit the build as one job")
    ap.add_argument("--dry-run", action="store_true", help="with --submit: print the qsub line only")
    try:
        a = ap.parse_args(argv)
    except SystemExit as exc:
        return WC.EXIT_ARGS if exc.code else 0
    wells = None
    if a.wells is not None:
        try:
            wells = [int(s) for s in a.wells.split(",") if s.strip() != ""]
        except ValueError:
            print("bad arguments: --wells wants integers separated by commas", flush=True)
            return WC.EXIT_ARGS
        if not wells:
            print("bad arguments: --wells is empty", flush=True)
            return WC.EXIT_ARGS
    if a.ncpus < 1 or (a.dry_run and not a.submit):
        print("bad arguments: --ncpus >= 1; --dry-run goes with --submit", flush=True)
        return WC.EXIT_ARGS
    try:
        wt = WC.load(a.wt_config)
        if a.submit:
            return submit(wt, dry_run=a.dry_run, ncpus=a.ncpus if a.ncpus > 1 else None,
                          wells=wells, check_against=a.check_against)
        build(wt, ncpus=a.ncpus, wells=wells, check_against=a.check_against)
        print("WT BANK OK", flush=True)
        return WC.EXIT_OK
    except WC.WtRefuse as exc:
        print("REFUSED: %s" % exc, flush=True)
        return WC.EXIT_REFUSE
    except OSError as exc:
        print("REFUSED: %s" % exc, flush=True)
        return WC.EXIT_REFUSE


if __name__ == "__main__":
    sys.exit(main())
