"""A synthetic cohort for the W3 spec tests (independent of the smoke test's)."""
import csv, json, os
import numpy as np
import scipy.io as sio
import conftest  # noqa
import wt_common as WC
WC.use_extractor(); WC.use_sbi()
import cohort_manifest as CM

GRID, FS, NS, DT, SIG, TWIN = 8, 1000.0, 12000, 0.02, 0.04, 2.0
W = int(round(TWIN / DT))
CLASSES = ["control", "pathological"]
# culture, out_dir, donor, group, include, missing electrodes, hot electrode (rate>mfr_max)
WELLS = [
    ("A1", "control/RootB/ptrain_A1", "d1", "g1", "yes", (), None),
    ("B1", "control/RootA/ptrain_B1", "d2", "g2", "yes", (5, 17), None),
    ("C1", "pathological/RootA/ptrain_C1", "d3", "g3", "yes", (), 27),
    ("D1", "pathological/RootB/ptrain_D1", "d4", "g4", "no", (), None),
    ("E1", "pathological/RootC/ptrain_E1", "d3", "g5", "yes", (0, 1, 2, 8, 9, 10), None),
]
MFR_LO, MFR_HI = 0.5, 25.0


def write_well(folder, rng, missing, hot):
    os.makedirs(folder, exist_ok=True)
    rates = {}
    for k in range(GRID * GRID):
        if k in missing:
            continue
        r = float(np.exp(rng.normal(np.log(4.0), 0.35)))
        if k % 11 == 0:
            r = 0.2           # below threshold
        if hot is not None and k == hot:
            r = 60.0          # above mfr_max
        n = rng.poisson(r * NS / FS)
        n = min(n, NS)
        s = np.sort(rng.choice(NS, size=n, replace=False))
        ras = np.zeros((NS, 1), dtype=np.uint8)
        ras[s, 0] = 1
        sio.savemat(os.path.join(folder, "ptrain_%d.mat" % k), {"ptrain": ras})


def make(root, seed=20):
    rng = np.random.default_rng(seed)
    raw_root = os.path.join(root, "raw"); ext = os.path.join(root, "extracted_v2")
    os.makedirs(ext, exist_ok=True)
    rows = []
    for wi, (cult, od, d, g, inc, miss, hot) in enumerate(WELLS):
        rel = "rec/%s" % cult
        write_well(os.path.join(raw_root, rel), rng, miss, hot)
        n = GRID * GRID - len(miss)
        rows.append((cult, "extracted_v2/" + od, rel, n))
    with open(os.path.join(root, "rmap.csv"), "w", newline="") as fh:
        wr = csv.writer(fh, lineterminator="\n")
        wr.writerow(("well_id", "extracted_path", "raw_path_new", "n_electrode_files"))
        wr.writerows(rows)
    with open(os.path.join(root, "cmap.csv"), "w", newline="") as fh:
        wr = csv.writer(fh, lineterminator="\n")
        wr.writerow(("out_dir", "donor", "rep_group", "include"))
        for w in WELLS:
            wr.writerow((w[1], w[2], w[3], w[4]))
    doc = {"manifest_version": CM.MANIFEST_VERSION, "extract_root": ext,
           "preprocessing": {"fs_raw": FS, "index_base": 0, "grid_width": GRID, "n_subsets": 1,
                             "electrodes_per_subset": 9, "mfr_threshold": MFR_LO, "mfr_max": MFR_HI,
                             "w_size": DT, "gaussian_window": SIG},
           "classes": CLASSES, "n_subsets_per_well": 1, "n_wells": len(WELLS),
           "wells": [{"culture": w[0], "out_dir": w[1], "T_rec": NS / FS} for w in WELLS]}
    digest = CM.write_manifest(doc, os.path.join(ext, "cohort_manifest.json"))
    banks = os.path.join(root, "banks_base"); os.makedirs(os.path.join(banks, "linddup_sim"))
    base = {"paths": {"sbix_dir": os.environ["WT_SBIX_DIR"], "banks_root": banks,
                      "work_root": os.path.join(root, "work")},
            "envs": {"extract": "sbi_export", "train": "sbi_env"},
            "real": {"extract_root": ext, "cohort_map": os.path.join(root, "cmap.csv")},
            "bank": {"t_win_s": TWIN, "n_e": 9, "floor_hz": 0.1}}
    bp = os.path.join(root, "linddup.json"); lp = os.path.join(root, "look.json")
    json.dump(base, open(bp, "w")); json.dump({"ensemble": "A1:A1", "out_root": "/x", "n_shards": 5}, open(lp, "w"))
    with open(os.path.join(WC.HERE, "wt_config.json")) as fh:
        cfg = json.load(fh)
    cfg.update({"base_pipeline_config": bp, "base_look_config": lp, "raw_root": raw_root,
                "recordings_map": os.path.join(root, "rmap.csv"), "manifest_sha256_prefix": digest[:16],
                "region_rule": "square"})   # amendment 6: shipped config is near_similar; earlier tests are v1 (square)
    return {"root": root, "cfg": cfg, "digest": digest, "base": base, "bp": bp, "lp": lp,
            "raw_root": raw_root, "ext": ext, "banks": banks}


def cfg_path(c, tag, **over):
    cfg = dict(c["cfg"]); cfg["out_root"] = os.path.join(c["root"], "out_" + tag); cfg.update(over)
    p = os.path.join(c["root"], "wt_%s.json" % tag); json.dump(cfg, open(p, "w")); return p, cfg["out_root"]
