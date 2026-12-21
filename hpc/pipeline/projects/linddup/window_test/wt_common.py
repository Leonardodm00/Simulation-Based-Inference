"""LindDUP window test (D-257): the shared helpers -- the configuration, the
paths, the imports of the extractor and of SBI, atomic writes
(specs/LINDDUP_WINDOW_TEST.md sec. 4 and 5; written by the orchestrator).

    import wt_common as WC
    wt = WC.load("wt_config.json")        # every key checked; WtRefuse otherwise
    WC.use_extractor(sbix_dir)            # the extractor's folders on sys.path
    ifr = WC.ifr_primitive()              # SBI's compute_ifr_trace, wrapped

Pure ASCII, LF only.
"""

import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
# <checkout>/hpc/pipeline/projects/linddup/window_test -> <checkout>
CHECKOUT = os.path.abspath(os.path.join(HERE, "..", "..", "..", "..", ".."))
FIRST_LOOK = os.path.join(CHECKOUT, "hpc", "pipeline", "projects", "linddup", "first_look")
EVALUATION = os.path.join(CHECKOUT, "hpc", "pipeline", "evaluation")
STAGE1 = os.path.join(CHECKOUT, "hpc", "joint", "stage1")
DSN = os.path.join(CHECKOUT, "hpc", "dsn")
JOBS_DIR = os.path.join(CHECKOUT, "hpc", "pipeline", "jobs")
JOB_SCRIPT = os.path.join(EVALUATION, "jobs", "eval_run.pbs")

EXIT_OK, EXIT_ARGS, EXIT_REFUSE = 0, 2, 3


class WtRefuse(RuntimeError):
    """The window test refuses: the message names what is wrong."""


def _put_first(path):
    if path not in sys.path:
        sys.path.insert(0, path)


# ---------------------------------------------------------------- imports

def use_extractor(sbix_dir=None):
    """Put the extractor checkout's folders on sys.path (its root, extractor/,
    export_windows/) and SBI_HPC_DIR, if unset, to this checkout's hpc/.
    sbix_dir None: the environment variable WT_SBIX_DIR.
    WtRefuse when neither names a folder holding
    extractor/channel_subset_extraction.py and export_windows/cohort_map.py."""
    d = sbix_dir or os.environ.get("WT_SBIX_DIR")
    if not d:
        raise WtRefuse("no extractor checkout: pass sbix_dir or set WT_SBIX_DIR")
    d = os.path.abspath(d)
    need = (os.path.join(d, "extractor", "channel_subset_extraction.py"),
            os.path.join(d, "export_windows", "cohort_map.py"),
            os.path.join(d, "cohort_manifest.py"))
    missing = [p for p in need if not os.path.isfile(p)]
    if missing:
        raise WtRefuse("the extractor checkout %s lacks %s (the cohort map, Block 9, is "
                       "needed)" % (d, ", ".join(os.path.relpath(p, d) for p in missing)))
    # the extractor finds SBI's DSN tree through SBI_HPC_DIR (its dsn_tree.py;
    # on davinci env.sh defaults it to the artifacts/sbi_hpc link): unset, it
    # is this checkout's hpc/, the tree ifr_primitive() uses too
    os.environ.setdefault("SBI_HPC_DIR", os.path.join(CHECKOUT, "hpc"))
    for p in (os.path.join(d, "export_windows"), os.path.join(d, "extractor"), d):
        _put_first(p)
    check_extractor_api(d)
    return d


# Every name of the extractor the window test calls (W3), by module. A checkout
# that lacks one fails here, before any recording is read, not at the end of a
# job (2026-12-05: davinci's checkout predated Block 12's extraction_provenance
# and the bank job failed after loading every well).
EXTRACTOR_API = {
    "cohort_manifest": ("read_manifest", "sim_preprocessing_from_manifest", "ManifestError"),
    "cohort_map": ("read_cohort_map", "CohortMapError"),
    "channel_subset_extraction": ("load_ptrain_folder", "electrode_coords", "mean_firing_rates",
                                  "DEFAULT_PTRAIN_FORMAT", "PTRAIN_VARNAME"),
    "bank_export": ("extraction_provenance", "RATE_APPLIED"),
}


def check_extractor_api(sbix_dir):
    """Import the extractor's modules the window test uses and check that
    every name of EXTRACTOR_API is there. WtRefuse naming the missing ones
    and the checkout otherwise (Block 12 of Sbi-extractor, 2026-12-01, added
    extraction_provenance and RATE_APPLIED)."""
    import importlib
    missing = []
    for mod, names in EXTRACTOR_API.items():
        try:
            m = importlib.import_module(mod)
        except Exception as e:  # an import that fails is reported with its reason
            missing.append("%s (import failed: %s: %s)" % (mod, type(e).__name__, e))
            continue
        missing += ["%s.%s" % (mod, n) for n in names if not hasattr(m, n)]
    if missing:
        raise WtRefuse("the extractor checkout %s lacks %s; it must be at Sbi-extractor's "
                       "feat/real-arm-parity 0b75089 (Block 12) or later -- sci/pooling has it"
                       % (sbix_dir, ", ".join(missing)))


def use_sbi():
    """Put SBI's stage-1 (latent_bank), dsn (generate_burst_data), evaluation
    and first-look folders on sys.path."""
    for p in (DSN, STAGE1, EVALUATION, FIRST_LOOK):
        _put_first(p)


def ifr_primitive():
    """f(spike_times, T_rec, w_size, gaussian_window) -> (ifr (K,) float32,
    fs_ifr): SBI's compute_ifr_trace (hpc/dsn/generate_burst_data.py) with
    the BurstParams the extractor builds (its _ifr_params: CONTROL_PARAMS
    with duration_s, w_size and gaussian_window replaced). spike_times: a
    list of float64 arrays in s; K = int(T_rec / w_size)."""
    use_sbi()
    from dataclasses import replace
    import generate_burst_data as gbd

    def f(spike_times, T_rec, w_size, gaussian_window):
        params = replace(gbd.CONTROL_PARAMS, duration_s=float(T_rec), w_size=float(w_size),
                         gaussian_window=float(gaussian_window))
        return gbd.compute_ifr_trace(list(spike_times), params)
    return f


# ---------------------------------------------------------------- config

_STR = ("base_pipeline_config", "base_look_config", "eval_config", "eval_sim_npz",
        "baseline_look_root", "raw_root", "recordings_map", "manifest_sha256_prefix", "out_root")
_INT = ("n_patches", "patch_side", "look_n_shards", "control_cls")
POOLS = ("R", "E", "N")
# [amendment 8, D-304] LindDUP's names, the defaults of dataset_tag and
# recordings_map_root; MANIFEST_ANY as manifest_sha256_prefix pins no manifest
# (a cohort extracted for the first time: its digest is recorded in the report)
DEFAULT_DATASET_TAG = "linddup"
DEFAULT_MAP_ROOT = "extracted_v2"
MANIFEST_ANY = "*"
# [amendment 3, D-262] the sidecar's scale_convention of each pooling; N's is
# Sbi-extractor's Block 13 string, so the retraining's two banks name one pooling
SCALE_CONVENTIONS = {"R": "per_electrode_mean", "E": "per_electrode_equalised",
                     "N": "per_electrode_normalised"}


def _resolve(v):
    return v.replace("<checkout>", CHECKOUT) if isinstance(v, str) else v


def load(path):
    """The window test's configuration as a dict, every key checked
    (sec. 4); "<checkout>" replaced by CHECKOUT and recordings_map made
    absolute (relative to this folder). WtRefuse on a missing key or a
    wrong type."""
    with open(path) as fh:
        d = json.load(fh)
    for k in _STR:
        if not isinstance(d.get(k), str) or not d[k]:
            raise WtRefuse("%s: %s must be a non-empty string" % (path, k))
        d[k] = _resolve(d[k])
    for k in _INT:
        if not isinstance(d.get(k), int) or isinstance(d.get(k), bool):
            raise WtRefuse("%s: %s must be an integer" % (path, k))
    if d["n_patches"] < 1 or d["patch_side"] < 1 or d["look_n_shards"] < 1:
        raise WtRefuse("%s: n_patches, patch_side and look_n_shards must be >= 1" % path)
    # [amendment 6, D-264] the region rule; absent: the square patches of v1
    d.setdefault("region_rule", "square")
    d.setdefault("region_reach", 3)
    if d["region_rule"] not in ("square", "near_similar"):
        raise WtRefuse("%s: region_rule must be 'square' or 'near_similar'" % path)
    if isinstance(d["region_reach"], bool) or not isinstance(d["region_reach"], int) \
            or d["region_reach"] < 1:
        raise WtRefuse("%s: region_reach must be an integer >= 1" % path)
    # [amendment 8, D-304] the data set's names, so that another cohort can be
    # built with this tool: the tag of the bank folders and of the project file
    # the looks run on (<tag>_real, <tag>_sim, <tag>.json), and the first path
    # component of the recordings map's extracted_path keys. Absent: LindDUP's.
    d["_dataset_tag_given"] = "dataset_tag" in d     # build() checks a given tag (M2)
    d.setdefault("dataset_tag", DEFAULT_DATASET_TAG)
    d.setdefault("recordings_map_root", DEFAULT_MAP_ROOT)
    for k in ("dataset_tag", "recordings_map_root"):
        if not isinstance(d[k], str) or not d[k] or not d[k].replace("_", "").isalnum():
            raise WtRefuse("%s: %s must be a name of letters, digits and _ only" % (path, k))
    if not os.path.isabs(d["recordings_map"]):
        d["recordings_map"] = os.path.join(HERE, d["recordings_map"])
    v = d.get("variants")
    if not isinstance(v, dict) or not v:
        raise WtRefuse("%s: variants must be a non-empty object" % path)
    for name, spec in v.items():
        if not name.replace("_", "").isalnum():
            raise WtRefuse("%s: variant name %r: letters, digits and _ only" % (path, name))
        if not isinstance(spec, dict) or spec.get("pool") not in POOLS:
            raise WtRefuse("%s: variant %s: pool must be one of %s" % (path, name, POOLS))
        s = spec.get("scale")
        if isinstance(s, bool) or not isinstance(s, (int, float)) or not s > 0:
            raise WtRefuse("%s: variant %s: scale must be a positive number" % (path, name))
    lv = d.get("look_variants")
    if not isinstance(lv, list) or not lv or any(x not in v for x in lv):
        raise WtRefuse("%s: look_variants must be a non-empty list of variants" % path)
    ax = d.get("readable_axes")
    if not isinstance(ax, list) or not ax or not all(isinstance(a, str) for a in ax):
        raise WtRefuse("%s: readable_axes must be a non-empty list of names" % path)
    jb = (d.get("jobs") or {}).get("bank")
    if not isinstance(jb, dict) or not all(k in jb for k in ("queue", "ncpus", "mem", "walltime")):
        raise WtRefuse("%s: jobs.bank needs queue, ncpus, mem and walltime" % path)
    rt = d.get("retrain")
    if rt is not None:
        _check_retrain(path, rt, v)
    d["_path"] = os.path.abspath(path)
    return d


_RT_STR = ("a1_best_root", "base_profile", "new_tag", "banks_root", "real_variant", "runs_root",
           "env", "device")


def _check_retrain(path, rt, variants):
    """The `retrain` block (sec. 9): every key present and typed; WtRefuse
    otherwise."""
    if not isinstance(rt, dict):
        raise WtRefuse("%s: retrain must be an object" % path)
    for k in _RT_STR:
        if not isinstance(rt.get(k), str) or not rt[k]:
            raise WtRefuse("%s: retrain.%s must be a non-empty string" % (path, k))
    if not rt["new_tag"].replace("_", "").isalnum():
        # [amendment 4] a tag names a folder and a file: letters, digits and _ only
        raise WtRefuse("%s: retrain.new_tag %r: letters, digits and _ only" % (path, rt["new_tag"]))
    if rt["real_variant"] not in variants:
        raise WtRefuse("%s: retrain.real_variant %r is not a variant" % (path, rt["real_variant"]))
    if rt["device"] not in ("cpu", "cuda"):
        raise WtRefuse("%s: retrain.device must be cpu or cuda" % path)
    t = rt.get("threads")
    if isinstance(t, bool) or not isinstance(t, int) or t < 1:
        raise WtRefuse("%s: retrain.threads must be a positive integer" % path)
    jb = rt.get("job")
    if not isinstance(jb, dict) or not all(k in jb for k in ("queue", "ncpus", "ngpus", "mem",
                                                                 "walltime")):
        raise WtRefuse("%s: retrain.job needs queue, ncpus, ngpus, mem and walltime" % path)


def out_paths(wt):
    """The folders and files under out_root (not created here)."""
    r = wt["out_root"]
    return {"banks": os.path.join(r, "banks"), "configs": os.path.join(r, "configs"),
            "looks": os.path.join(r, "looks"), "compare": os.path.join(r, "compare"),
            "jobs": os.path.join(r, "jobs"), "patches": os.path.join(r, "patches.csv"),
            "windows": os.path.join(r, "windows.csv"),
            "report": os.path.join(r, "bank_report.json")}


def variant_paths(wt, v):
    """For variant v: its banks_root, its real shard, its sim link, its two
    configs and its look's out_root."""
    p = out_paths(wt)
    root = os.path.join(p["banks"], v)
    tag = wt.get("dataset_tag", DEFAULT_DATASET_TAG)
    return {"banks_root": root,
            "real_shard": os.path.join(root, tag + "_real", "shard_0000.npz"),
            "sim_link": os.path.join(root, tag + "_sim"),
            "pipeline_config": os.path.join(p["configs"], v, tag + ".json"),
            "look_config": os.path.join(p["configs"], v, "look_config.json"),
            "look_root": os.path.join(p["looks"], v)}


# ---------------------------------------------------------------- writes

def _atomic(path, write):
    d = os.path.dirname(os.path.abspath(path))
    os.makedirs(d, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".wt_", dir=d)
    try:
        with os.fdopen(fd, "w") as fh:
            write(fh)
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def write_text_atomic(path, text):
    _atomic(path, lambda fh: fh.write(text))


def write_json_atomic(path, obj):
    _atomic(path, lambda fh: fh.write(json.dumps(obj, indent=2, sort_keys=True) + "\n"))
