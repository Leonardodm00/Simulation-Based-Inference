#!/usr/bin/env python3
"""Spec-derived tests for block 78 of specs/SPEC.md (`bank.profile_extra`:
extractor profile keys the pipeline does not own), written by the
independent integration tester of 2026-12-12 20:30 from the SPEC text and
the Sbi-extractor's SPEC (Blocks 13-16), not from the code.

Fixtures: block 2's stand-in (tests/test_smoke_block2.Standin: the
Sbi-extractor copy of SBIX_CLONE, its bank fixture, the fake conda); they
build inputs, never expected values. Expected values come from the SPEC or
are written by hand.

Run:  SBIX_CLONE=/home/claude/sbi-extractor python3 -m pytest -q tests/spec/test_spec_block78.py
Needs numpy (the fixture); no torch. Everything under a fresh temporary
folder ($B78_TMP or the system's). Pure ASCII, LF only.
"""

import copy
import csv
import fnmatch
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(_HERE, "..", ".."))
PIPE = os.path.join(REPO, "hpc", "pipeline")
TESTS = os.path.join(PIPE, "tests")
for _p in (PIPE, TESTS):
    if _p not in sys.path:
        sys.path.insert(0, _p)
os.environ["PIPELINE_SKIP_CONDA"] = "1"

import config as C                          # noqa: E402

SBIX = os.environ.get("SBIX_CLONE")
TMP_PARENT = os.environ.get("B78_TMP") or None
LDC = os.path.join(PIPE, "projects", "linddupcoarse")
COHORT_CFG = os.path.join(REPO, "hpc", "dsn", "hpc", "Config",
                          "config_linddupcoarse_cohort.davinci.json")

# the keys the pipeline writes itself (SPEC block 2's profile: BankPlanConfig's
# fields that the bank block and S1-S3 give; read from the extractor's SPEC 6.1
# and the dataclass's field list, written out by hand)
OWN_KEYS = ["record_path", "record_sha256_prefix", "freeze_path", "freeze_sha256_prefix",
            "cohort_manifest_path", "cohort_manifest_sha256_prefix", "sim_dir", "on_axis",
            "on_declared_box", "topology_axes", "expected_p", "t_win_s", "n_e", "floor_hz",
            "floor_rtol", "sample_seed", "bootstrap_resamples", "bootstrap_seed",
            "bytes_sample_rows", "rows_per_shard", "cohort_map", "drop_partial_topologies",
            "bank_root", "real_bank_root", "plan_out"]


def _tmp(tag):
    return tempfile.mkdtemp(prefix="spec78_%s_" % tag, dir=TMP_PARENT)


def _raw(path):
    with open(path, "rb") as fh:
        return json.loads(fh.read().decode("ascii"))


def _write(path, obj):
    d = os.path.dirname(path)
    if d and not os.path.isdir(d):
        os.makedirs(d)
    with open(path, "w") as fh:
        if isinstance(obj, str):
            fh.write(obj)
        else:
            json.dump(obj, fh, indent=1, sort_keys=True)


def _giulia():
    return C._strip_docs(_raw(os.path.join(PIPE, "projects", "giulia", "giulia.json")))


def _load(d, root):
    p = os.path.join(root, "cfg_%d.json" % len(os.listdir(root)))
    _write(p, d)
    return C.load_config(p)


def _refused(d, root, *words):
    p = os.path.join(root, "bad_%d.json" % len(os.listdir(root)))
    _write(p, d)
    with pytest.raises(C.ConfigError) as ei:
        C.load_config(p)
    for w in words:
        assert w in str(ei.value), (w, str(ei.value))
    return str(ei.value)


def _extractor():
    if not SBIX or not os.path.isdir(os.path.join(SBIX, "export_windows")):
        pytest.skip("SBIX_CLONE not set")
    ew = os.path.join(SBIX, "export_windows")
    for p in (SBIX, ew):
        if p not in sys.path:
            sys.path.insert(0, p)
    import bank_plan_config as BPC
    return BPC


def _standin():
    if not SBIX:
        pytest.skip("SBIX_CLONE not set")
    import test_smoke_block2 as B2
    return B2.Standin(pre_make_search=True)


def _write_profile(s, extra, present=True, tag="x"):
    """(cfg, profile dict) of the stand-in's configuration with
    bank.profile_extra = extra; the profile at the stage's own path."""
    import stages.bank as B
    data = copy.deepcopy(s.cfg)
    if present:
        data["bank"]["profile_extra"] = extra
    path = os.path.join(s.root, "cfg78_%s.json" % tag)
    _write(path, data)
    cfg = C.load_config(path)
    st = B.BankPlanStage()
    st.write_profile(cfg)
    return cfg, _raw(st._profile_path(cfg)), st._profile_path(cfg)


# ----------------------------------------------------------- the key ---

def test_config_accepts_object_or_null_and_refuses_the_rest():
    root = _tmp("cfg")
    try:
        d = _giulia()
        cfg = _load(copy.deepcopy(d), root)
        assert C.bank_profile_extra(cfg) == {}
        d1 = copy.deepcopy(d)
        d1["bank"]["profile_extra"] = None
        assert C.bank_profile_extra(_load(d1, root)) == {}
        d2 = copy.deepcopy(d)
        d2["bank"]["profile_extra"] = {"pooling": "normalised",
                                       "declared_boxes": {"Sigma": [1.0, 15.0]},
                                       "anything.with.dots": {"deep": [1, 2]}}
        cfg2 = _load(d2, root)
        assert C.bank_profile_extra(cfg2) == d2["bank"]["profile_extra"]
        # a copy: the caller cannot change the configuration through it
        C.bank_profile_extra(cfg2)["pooling"] = "x"
        assert cfg2.data["bank"]["profile_extra"]["pooling"] == "normalised"
        for bad in ({}, [], ["pooling"], "pooling", 1, True):
            d3 = copy.deepcopy(d)
            d3["bank"]["profile_extra"] = bad
            _refused(d3, root, "bank.profile_extra")
        # an unknown key beside it is still unknown
        d4 = copy.deepcopy(d)
        d4["bank"]["profile_extra"] = {"pooling": "mean"}
        d4["bank"]["profile_extra_typo"] = {"pooling": "mean"}
        _refused(d4, root, "bank.profile_extra_typo", "unknown key")
        # documentation keys inside it are dropped (the configuration's rule)
        d5 = copy.deepcopy(d)
        d5["bank"]["profile_extra"] = {"_why": "a note", "pooling": "mean"}
        assert C.bank_profile_extra(_load(d5, root)) == {"pooling": "mean"}
    finally:
        shutil.rmtree(root, ignore_errors=True)


def test_shipped_configs_without_the_key_are_unchanged():
    for tag in ("giulia", "linddup"):
        cfg = C.load_config(os.path.join(PIPE, "projects", tag, tag + ".json"))
        assert "profile_extra" not in cfg.data["bank"]
        assert C.bank_profile_extra(cfg) == {}


# ------------------------------------------------------ write_profile ---

def test_merge_and_the_profile_of_before():
    s = _standin()
    try:
        _c0, p0, _ = _write_profile(s, None, present=False, tag="absent")
        _cn, pn, _ = _write_profile(s, None, present=True, tag="null")
        nc = lambda p: dict((k, v) for k, v in p.items() if k != "_comment")
        assert nc(p0) == nc(pn)                               # T78b, null
        assert sorted(k for k in p0 if not k.startswith("_")) == sorted(OWN_KEYS)
        extra = {"pooling": "normalised", "contract_scope": "active",
                 "declared_boxes": {"Sigma": [1.0, 15.0]},
                 "campaign_batches": {"camp_a": 1, "camp_b": 2}}
        _c1, p1, _ = _write_profile(s, extra, tag="extra")
        want = dict(p0)
        want.update(extra)
        assert nc(p1) == nc(want)                            # T78a, by hand
    finally:
        s.close()


@pytest.mark.parametrize("keys", [["on_axis"], ["n_e", "bank_root"], ["cohort_map"],
                                  ["plan_out", "pooling"]])
def test_a_key_the_pipeline_writes_is_refused(keys):
    s = _standin()
    try:
        extra = dict((k, "x") for k in keys)
        clash = sorted(k for k in keys if k in OWN_KEYS)
        with pytest.raises(RuntimeError) as ei:
            _write_profile(s, extra, tag="clash")
        assert str(ei.value) == ("bank_plan: bank.profile_extra names key(s) the pipeline "
                                 "writes itself: %s" % ", ".join(clash)), str(ei.value)
    finally:
        s.close()


# ------------------------------------- the boundary: the extractor ---

def test_extractor_load_profile_accepts_the_written_profile_and_rejects_bad_values():
    BPC = _extractor()
    s = _standin()
    try:
        _c, _p, path = _write_profile(s, {"pooling": "normalised"}, tag="ok")
        got = BPC.load_profile(path)
        assert got.pooling == "normalised"
        ldc = C._strip_docs(_raw(os.path.join(LDC, "linddupcoarse.json")))["bank"]["profile_extra"]
        _c, _p, path = _write_profile(s, ldc, tag="ldc")
        got = BPC.load_profile(path)
        assert got.pooling == "normalised" and got.contract_scope == "active"
        assert got.declared_boxes == dict((k, (float(v[0]), float(v[1])))
                                          for k, v in ldc["declared_boxes"].items())
        assert got.campaign_batches == ldc["campaign_batches"]
        rejected = {}
        for label, extra in (("unknown", {"poolin": "normalised"}),
                             ("pooling_sum", {"pooling": "sum"}),
                             ("scope", {"contract_scope": "partial"}),
                             ("box_on_axis", {"declared_boxes": {s.cfg["bank"]["on_axis"]:
                                                                 [0.1, 1.0]}}),
                             ("box_order", {"declared_boxes": {"Sigma": [2.0, 1.0]}}),
                             ("batches_dup", {"campaign_batches": {"a": 1, "b": 1}}),
                             ("batches_neg", {"campaign_batches": {"a": -1}})):
            _c, _p, path = _write_profile(s, extra, tag=label)
            with pytest.raises(BPC.ConfigError) as ei:
                BPC.load_profile(path)
            rejected[label] = str(ei.value)
        assert "poolin" in rejected["unknown"]
        print(json.dumps(rejected, indent=1))
    finally:
        s.close()


def test_linddupcoarse_bank_block_profile_loads_in_the_extractor():
    """The profile the pipeline writes for linddupcoarse.json's bank block
    (every path under a temporary folder; S1-S3's artefacts stub files whose
    digests the profile pins) is accepted by bank_plan_config.load_profile;
    its values are the project file's."""
    BPC = _extractor()
    import stages.bank as B
    root = _tmp("ldcprof")
    try:
        d = C._strip_docs(_raw(os.path.join(LDC, "linddupcoarse.json")))
        for k in list(d["paths"]):
            d["paths"][k] = os.path.join(root, "p_" + k)
        d["real"]["cohort_config"] = os.path.join(root, "cohort.json")
        d["real"]["extract_root"] = os.path.join(root, "extracted")
        d["real"]["cohort_map"] = os.path.join(root, "map.csv")
        for k in ("sim_main", "out_root", "tools"):
            d["sim"][k] = os.path.join(root, "sim_" + k)
        d["best_fit"]["finalist_from"] = os.path.join(root, "given.json")
        p = os.path.join(root, "ldc.json")
        _write(p, d)
        cfg = C.load_config(p)
        import stages as S
        for name in ("sim_redetection", "label_freeze", "real_extraction"):
            _write(S.artefact_of(name, cfg)[1], '{"stub": "%s"}\n' % name)
        st = B.BankPlanStage()
        prof = st.write_profile(cfg)
        got = BPC.load_profile(st._profile_path(cfg))
        b = d["bank"]
        assert got.n_e == 1 and got.on_axis == "gbarA" and got.expected_p == 14
        assert got.on_declared_box == (0.01, 10.0)
        assert got.pooling == "normalised" and got.contract_scope == "active"
        assert set(got.declared_boxes) == {"Sigma", "tauA", "U_0_sr", "Omega_d", "g_nmda",
                                           "delta_gA"}
        assert got.campaign_batches == {"campaign_lcdup15_rho1300_neur_n01": 1,
                                        "campaign_lcdup15_rho1300_neur_n02": 2}
        assert got.cohort_map == d["real"]["cohort_map"]
        assert prof["topology_axes"] == b["topology_axes"]
    finally:
        shutil.rmtree(root, ignore_errors=True)


def test_linddupcoarse_values_against_extractor_blocks_14_to_16():
    """What can be checked without the campaigns: (B1) lo < hi and lo > 0 (an
    ln axis needs it; all are positive); the on_axis not among the declared
    axes; Block 16 amendment 2: campaign_batches names match the campaign glob
    of sim and freeze, numbers distinct integers >= 0; Block 15 (R3):
    pooling normalised needs electrodes_per_subset 1 in the cohort, and
    Block 8's n_e equals it; Block 14: centre_rule median in the cohort
    block."""
    d = C._strip_docs(_raw(os.path.join(LDC, "linddupcoarse.json")))
    b = d["bank"]
    extra = b["profile_extra"]
    for axis, (lo, hi) in extra["declared_boxes"].items():
        assert 0 < lo < hi, (axis, lo, hi)
    assert b["on_axis"] not in extra["declared_boxes"]
    names = list(extra["campaign_batches"])
    for n in names:
        assert fnmatch.fnmatch(n, d["sim"]["campaign_glob"]), n
        assert fnmatch.fnmatch(n, d["freeze"]["campaigns"]), n
    nums = list(extra["campaign_batches"].values())
    assert all(isinstance(v, int) and v >= 0 for v in nums) and len(set(nums)) == len(nums)
    coh = _raw(COHORT_CFG)["cohort"]
    assert coh["electrodes_per_subset"] == 1 and coh["n_subsets"] == 1
    assert b["n_e"] == coh["electrodes_per_subset"]
    assert coh["centre_rule"] == "median"
    assert extra["pooling"] == "normalised" and extra["contract_scope"] == "active"


def test_linddupcoarse_cohort_map_against_the_cohort_config():
    """The map's out_dir values against the cohort config's extract_layout
    `{class_name}/{root_name}/{well}`: one row per class root, its class name
    the root's class, its root_name the root's folder name, its well a
    `ptrain_*` name (the well_glob); donor = the class, rep_group =
    class_Batch<k> with Batch<k> in the root's path; include yes; required
    columns present; ASCII, LF."""
    raw = open(os.path.join(LDC, "linddupcoarse_cohort_map.csv"), "rb").read()
    raw.decode("ascii")
    assert b"\r" not in raw
    rows = list(csv.DictReader(raw.decode("ascii").splitlines()))
    coh = _raw(COHORT_CFG)["cohort"]
    assert coh["extract_layout"] == "{class_name}/{root_name}/{well}"
    roots = []
    for k, lst in coh["class_roots"].items():
        for r in lst:
            roots.append((coh["class_names"][int(k)], r))
    assert len(rows) == len(roots)
    seen = set()
    for cls, r in roots:
        rn = os.path.basename(r)
        hit = [row for row in rows if row["out_dir"].split("/")[:2] == [cls, rn]]
        assert len(hit) == 1, (cls, rn)
        row = hit[0]
        parts = row["out_dir"].split("/")
        assert len(parts) == 3 and fnmatch.fnmatch(parts[2], coh["well_glob"]), row
        wn = re.search(r"Well_(\d+)", r).group(1)
        assert parts[2].endswith("_Well%s" % wn), (parts[2], wn)
        batch = re.search(r"/(Batch\d+)/", r).group(1)
        assert row["donor"] == cls and row["rep_group"] == "%s_%s" % (cls, batch), row
        assert row["include"] == "yes"
        assert row["note"] in r, (row["note"], r)
        seen.add(row["out_dir"])
    assert len(seen) == len(rows)


# --------------------------------------------- through the sequencer ---

def _cfg_with(s, extra, tag):
    data = copy.deepcopy(s.cfg)
    data["bank"]["profile_extra"] = extra
    _write(s.path, data)


def test_through_the_sequencer_pooling_reaches_the_plan_and_bad_values_stop():
    _extractor()
    s = _standin()
    try:
        _cfg_with(s, {"pooling": "normalised"}, "norm")
        rc, out = s.run(["--max-ticks", "1"], timeout=600)
        assert "bank_plan: BANK PLAN OK" in out, out[-3000:]
        plan = _raw(s.plan)
        assert plan["window"].get("pooling") == "normalised", plan["window"]
    finally:
        s.close()
    s = _standin()
    try:
        _cfg_with(s, {"pooling": "sum"}, "sum")
        rc, out = s.run([], timeout=600)
        assert rc == 3 and "STOP" in out and "pooling" in out, out[-3000:]
        assert not os.path.isfile(s.plan)
        assert s.n_submitted() == 0
    finally:
        s.close()
    s = _standin()
    try:
        _cfg_with(s, {"n_e": 3}, "clash")
        rc, out = s.run([], timeout=600)
        stop = [l for l in out.splitlines() if "STOP" in l]
        assert rc == 3 and stop, out[-3000:]
        assert ("bank_plan: bank.profile_extra names key(s) the pipeline writes itself: n_e"
                in stop[0]), stop
        assert s.n_submitted() == 0 and not os.path.isfile(s.plan)
    finally:
        s.close()


def test_dry_run_with_a_clash():
    """Recorded: whether the dry run shows a refusal the start would make."""
    s = _standin()
    try:
        _cfg_with(s, {"n_e": 3}, "clash")
        rc, out = s.run(["--dry-run"], timeout=300)
        print("dry-run rc %d; lines naming profile_extra: %r"
              % (rc, [l for l in out.splitlines() if "profile_extra" in l]))
    finally:
        s.close()


def test_extra_reaches_the_profile_when_the_plan_is_of_record():
    """The plan of record (S4 skipped) and a fresh work root: S5/S6 write the
    profile themselves (block 2); the extra must be in it (not dropped)."""
    s = _standin()
    try:
        rc, out = s.run([], timeout=900)
        assert rc == 0 and "PIPELINE DONE" in out, out[-3000:]
        shutil.rmtree(s.cfg["paths"]["work_root"])
        shutil.rmtree(s.bank)
        _cfg_with(s, {"pooling": "mean"}, "mean")
        rc, out = s.run([], timeout=900)
        assert rc == 0 and "PIPELINE DONE" in out, out[-3000:]
        assert "bank_plan: skipped" in out
        prof = _raw(os.path.join(s.cfg["paths"]["work_root"], "bank_profile_synth.json"))
        assert prof.get("pooling") == "mean", sorted(prof)
    finally:
        s.close()


def _find(obj, key):
    if isinstance(obj, dict):
        if key in obj:
            return obj[key]
        for v in obj.values():
            r = _find(v, key)
            if r is not None:
                return r
    if isinstance(obj, list):
        for v in obj:
            r = _find(v, key)
            if r is not None:
                return r
    return None


def test_pooling_changed_after_the_plan_of_record():
    """Silent-failure probe: the plan of record was made with the mean
    pooling; profile_extra then sets pooling normalised and the banks are
    rebuilt (plan skipped). Block 13: the simulated bank's pooling is the
    PLAN's; Block 15: the real bank reads the PROFILE's. Recorded: the two
    sidecars' scale_convention."""
    s = _standin()
    try:
        rc, out = s.run([], timeout=900)
        assert rc == 0 and "PIPELINE DONE" in out, out[-3000:]
        real = os.path.join(s.cfg["paths"]["banks_root"], "synth_real")
        shutil.rmtree(s.bank)
        shutil.rmtree(real)
        os.remove(os.path.join(s.cfg["paths"]["work_root"], "state.json"))
        _cfg_with(s, {"pooling": "normalised"}, "norm")
        rc, out = s.run([], timeout=900)
        conv = {}
        for name, root in (("sim", s.bank), ("real", real)):
            js = sorted(glob.glob(os.path.join(root, "shard_*.json")))
            conv[name] = _find(_raw(js[0]), "scale_convention") if js else None
        print("rc %d; scale_convention %r; profile changed lines %r; last %r"
              % (rc, conv, [l[20:] for l in out.splitlines() if "rewritten" in l],
                 out.strip().splitlines()[-1][20:]))
        if rc == 0:
            assert conv["sim"] == conv["real"], conv
    finally:
        s.close()


def test_changed_files_ascii_lf_py36():
    import ast
    for rel in ("hpc/pipeline/config.py", "hpc/pipeline/stages/bank.py",
                "hpc/pipeline/projects/linddupcoarse/linddupcoarse.json",
                "hpc/pipeline/projects/linddupcoarse/linddupcoarse_cohort_map.csv",
                "hpc/dsn/hpc/Config/config_linddupcoarse_cohort.davinci.json",
                "hpc/pipeline/tests/test_smoke_block78.py"):
        raw = open(os.path.join(REPO, rel), "rb").read()
        assert b"\r" not in raw, rel
        raw.decode("ascii")
        assert raw.endswith(b"\n"), rel
        if rel.endswith(".py"):
            tree = ast.parse(raw.decode("ascii"))
            for node in ast.walk(tree):
                assert not isinstance(node, ast.JoinedStr), (rel, node.lineno)
                assert not isinstance(node, ast.NamedExpr), (rel, node.lineno)


def test_profile_bytes_do_not_depend_on_key_order():
    """Order dependence: the same profile_extra written in two key orders
    (its own keys and declared_boxes' axes) gives the same profile bytes."""
    s = _standin()
    try:
        a = {"pooling": "normalised", "declared_boxes": {"Sigma": [1.0, 15.0], "tauA": [3.0, 9.0]},
             "contract_scope": "active"}
        b = {"contract_scope": "active", "declared_boxes": {"tauA": [3.0, 9.0], "Sigma": [1.0, 15.0]},
             "pooling": "normalised"}
        _c, _p, pa = _write_profile(s, a, tag="same")
        blob_a = open(pa, "rb").read()
        _c, _p, pb = _write_profile(s, b, tag="same")
        assert open(pb, "rb").read() == blob_a
    finally:
        s.close()
