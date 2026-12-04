"""Smoke test for wt_retrain -- Block W5 in specs/LINDDUP_WINDOW_TEST.md sec. 9
(D-262): the retraining of A1's network on the normalised banks. Everything is
built in a temporary folder: A1's best fit (BEST_FIT_COMPLETE.json, members'
records and per-row files, argv files written by npe_tune_joint.build_argv),
the simulated bank and W3's real N bank (shards with sidecars), a base bank
profile, base pipeline / evaluation / look configs and a wt_config. qsub is
never called: pbs.submit is replaced by a recorder.

Checks (the oracles (a)-(d) of the spec's Block W5 entry)
    test_known_answer   (a) the argv transform (T1)-(T7) on an argv built by
                        npe_tune_joint.build_argv, by hand; the diff names only
                        the replaced and appended positions; the refusals
    test_reference      (b) `profile`: differs from the base in exactly the
                        keys named; idempotent; refusals
    test_reference_extractor  (b) bank_plan_config loads the profile (SKIP when
                        the extractor checkout predates Block 13)
    test_contract       (c) `submit --dry-run`, the refusals, a done seed,
                        a real submit with a recorded qsub, a qsub failure
    test_invariants     (d) `finish`: ensemble_nll.json equals a direct call,
                        BEST_FIT_COMPLETE.json, the evaluation's reader
                        (ev_rec_plan._members), the config copies, the split
                        flag true and false, the refusals
    test_edge_cases     `status`, main's exit codes
    test_convergence    skipped: not a discretisation
    test_determinism    skipped: no randomness

Run (from the checkout root)
    WT_SBIX_DIR=/path/to/Sbi-extractor python3 hpc/pipeline/tests/test_smoke_wt_retrain.py
    WT_SBIX_DIR=... python3 -m pytest hpc/pipeline/tests/test_smoke_wt_retrain.py -q

Pure ASCII, LF only.
"""
from __future__ import annotations

import contextlib
import copy
import importlib.metadata
import io
import json
import os
import platform
import re
import shutil
import sys
import tempfile
import time
import traceback
import unittest
from pathlib import Path

import numpy as np
from numpy.testing import assert_allclose, assert_array_equal  # noqa: F401

HERE_T = os.path.dirname(os.path.abspath(__file__))
WT_DIR = os.path.abspath(os.path.join(HERE_T, "..", "projects", "linddup", "window_test"))
sys.path.insert(0, WT_DIR)
os.environ.setdefault("WT_SBIX_DIR", "/home/claude/sbix_rap")
import wt_common as WC  # noqa: E402
import wt_retrain as WR  # noqa: E402

SEED = 12345
REPORT_PACKAGES = ("numpy", "scipy")
ARTIFACT_DIR = Path(__file__).resolve().parent / "artifacts"
_SAVED_ARTIFACTS = []


def check_close(name, actual, expected, rtol=1e-12, atol=0.0):
    """numpy.testing.assert_allclose that keeps the evidence on failure."""
    actual = np.asarray(actual)
    expected = np.asarray(expected)
    try:
        assert_allclose(actual, expected, rtol=rtol, atol=atol, err_msg=name)
    except AssertionError:
        ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
        safe_name = re.sub(r"[^A-Za-z0-9_.-]+", "_", name)
        path = ARTIFACT_DIR / (safe_name + ".npz")
        np.savez(path, actual=actual, expected=expected)
        _SAVED_ARTIFACTS.append(path)
        raise


# ------------------------------------------------------------- fixture ---

SEEDS = [3, 7, 11]
OLD = "/old/SBI"
DATASET = "linddup"
NEW_TAG = "linddupN"
N_ROWS = 20


def _wj(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as fh:
        json.dump(obj, fh, indent=1)


def a1_argv(k, threads=48, runner=OLD + "/hpc/joint/stage3/run_joint_arms.py"):
    """A member's argv as npe_tune_joint.build_argv writes it (built by calling
    it); a literal copy of its output shape when it cannot be imported."""
    sys.path.insert(0, os.path.join(WC.CHECKOUT, "hpc", "joint", "stage4"))
    try:
        import npe_tune_joint as N
    except Exception as exc:  # noqa: BLE001
        raise unittest.SkipTest("npe_tune_joint cannot be imported: %r" % (exc,))
    JS = N.JS
    spec = JS.default_joint_space(p=6, embedding_dim=32, d_theta=6)
    c = JS.campaign("S-A1")
    cfg = {}
    for ax in JS.JOINT_KNOB_ORDER:
        v = c.pinned.get(ax)
        if v is None:
            v = spec.range_of(ax)[0]
            if ax in JS._INT_AXES:
                v = int(v)
        cfg[ax] = v
    cfg = JS.canonicalise_config(cfg, spec=spec)
    return N.build_argv(
        cfg, arm="A1", sim_shards="/old/banks/linddup_sim/shard_*.npz",
        out_dir="/old/runs/A1/linddup_best/member_seed%d" % k, seed=k,
        real_shards="/old/banks/linddup_real/shard_*.npz", epochs=40, runner=runner,
        python="/old/env/bin/python", dsn_main_dir=OLD + "/hpc/dsn", sbi_hpc_dir=OLD + "/hpc",
        spec_fixed=spec.fixed, split_fracs=[0.8, 0.1, 0.1], split_seed=7, passes=40.0,
        patience=5, threads=threads, resume=True)


def write_shard(folder, name, convention):
    os.makedirs(folder, exist_ok=True)
    np.savez(os.path.join(folder, name + ".npz"), x=np.zeros((2, 3), dtype=np.float32))
    _wj(os.path.join(folder, name + ".json"), {"scale_convention": convention, "W": 3})


def write_member(folder, k, tag, nll, split_hash="hash0", with_record=True):
    d = os.path.join(folder, "member_seed%d" % k)
    os.makedirs(d, exist_ok=True)
    if with_record:
        _wj(os.path.join(d, "%s_seed%d.json" % (tag, k)),
            {"arm": "A1", "split_seed": 7, "split_fracs": [0.8, 0.1, 0.1],
             "split_hash": split_hash, "L": float(np.mean(nll))})
    np.savez(os.path.join(d, "%s_seed%d_perrow.npz" % (tag, k)), nll=np.asarray(nll, dtype=np.float64),
             group=np.arange(len(nll)) % 4, theta=np.linspace(0, 1, 2 * len(nll)).reshape(-1, 2))


class Fixture(object):
    def __init__(self, root, sim_conv="per_electrode_normalised", real_conv="per_electrode_normalised",
                 bank_record=True):
        self.root = root
        self.rng = np.random.default_rng(SEED)
        r = lambda *p: os.path.join(root, *p)  # noqa: E731
        self.a1 = r("a1", "A1", DATASET + "_best")
        self.banks_root = r("banks")
        self.runs_root = r("runs_new")
        self.out_root = r("wt_out")
        self.base_profile = r("pipeline", "bank_profile_%s.json" % DATASET)
        self.cfg_path = r("wt_config.json")
        # base configs
        self.base_pipeline = {"dataset": DATASET, "x_keep": 1,
                              "paths": {"banks_root": "/old/banks", "runs_root": "/old/runs",
                                        "sbi_dir": OLD, "work_root": "/old/work"}}
        _wj(r("cfg", "linddup.json"), self.base_pipeline)
        self.eval_cfg = {"out_root": "/old/eval", "seed": 4242}
        _wj(r("cfg", "linddup_rec_eval.json"), self.eval_cfg)
        self.look_cfg = {"out_root": "/old/look", "seed": 5252}
        _wj(r("cfg", "look_config.json"), self.look_cfg)
        # the base profile: the extractor's own giulia profile when present
        prof = {"_comment": "base", "bank_root": "/old/banks/%s_sim" % DATASET,
                "real_bank_root": "/old/banks/%s_real" % DATASET,
                "plan_out": "export_windows/%s/bank_plan.json" % DATASET, "n_e": 1, "keep": "me"}
        gp = os.path.join(os.environ.get("WT_SBIX_DIR", ""), "export_windows", "profiles", "giulia.json")
        if os.path.isfile(gp):
            with open(gp) as fh:
                prof = json.load(fh)
            prof.update({"bank_root": "/old/banks/%s_sim" % DATASET,
                         "real_bank_root": "/old/banks/%s_real" % DATASET,
                         "plan_out": "export_windows/%s/bank_plan.json" % DATASET})
        self.profile = prof
        _wj(self.base_profile, prof)
        # wt_config
        self.cfg = {
            "base_pipeline_config": r("cfg", "linddup.json"), "base_look_config": r("cfg", "look_config.json"),
            "eval_config": r("cfg", "linddup_rec_eval.json"), "eval_sim_npz": r("x", "sim.npz"),
            "baseline_look_root": r("x", "look"), "raw_root": r("x", "raw"),
            "recordings_map": "map.csv", "manifest_sha256_prefix": "c925c5106137fe82",
            "out_root": self.out_root, "n_patches": 3, "patch_side": 3,
            "variants": {"R": {"pool": "R", "scale": 1.0}, "N": {"pool": "N", "scale": 1.0}},
            "look_variants": ["R"], "look_n_shards": 1, "control_cls": 0,
            "readable_axes": ["Sigma"],
            "jobs": {"bank": {"queue": "intel", "ncpus": 48, "mem": "96gb", "walltime": "06:00:00"}},
            "retrain": {"a1_best_root": self.a1, "base_profile": self.base_profile, "new_tag": NEW_TAG,
                        "banks_root": self.banks_root, "real_variant": "N", "runs_root": self.runs_root,
                        "env": "sbi_gpu", "device": "cuda", "threads": 8,
                        "job": {"queue": "gpu", "ncpus": 8, "ngpus": 1, "mem": "120gb",
                                "walltime": "24:00:00"}}}
        _wj(self.cfg_path, self.cfg)
        # banks
        sim = os.path.join(self.banks_root, NEW_TAG + "_sim")
        write_shard(sim, "shard_0000", sim_conv)
        write_shard(sim, "shard_0001", sim_conv)
        if bank_record:
            _wj(os.path.join(sim, "BANK_RECORD.json"), {"ok": True})
        self.sim = sim
        self.real_dir = os.path.join(self.out_root, "banks", "N", "linddup_real")
        write_shard(self.real_dir, "shard_0000", real_conv)
        # A1's best fit
        members = []
        self.nll = {}
        for k in SEEDS:
            self.nll[k] = self.rng.uniform(0.5, 2.0, N_ROWS)
            write_member(self.a1, k, "A1_A1", self.nll[k])
            members.append({"seed": k, "record": os.path.join(self.a1, "member_seed%d" % k,
                                                             "A1_A1_seed%d.json" % k), "L": 1.0})
            d = os.path.join(self.a1, "jobs")
            os.makedirs(d, exist_ok=True)
            for n, th in ((0, 99), (1, 48)):
                with open(os.path.join(d, "member_seed%d.%d.argv" % (k, n)), "w") as fh:
                    fh.write("\n".join(a1_argv(k, threads=th)) + "\n")
        self.bf = {"schema": "best_fit_complete/1", "dataset": DATASET, "finalist": {"identity": {"x": 1}},
                   "split_seed": 7, "split_fracs": [0.8, 0.1, 0.1], "member_seeds": list(SEEDS),
                   "members": members, "passes": 40.0, "epochs": 40, "patience_epochs": 5,
                   "n_posterior_draws": 24}
        _wj(os.path.join(self.a1, "BEST_FIT_COMPLETE.json"), self.bf)

    def wt(self):
        return WC.load(self.cfg_path)

    @property
    def best(self):
        return os.path.join(self.runs_root, "A1", DATASET + "_best")

    def retrained(self, split_hash=None, skip=()):
        """The retraining's members: records and per-row files."""
        self.new_nll = {}
        for k in SEEDS:
            if k in skip:
                continue
            self.new_nll[k] = self.rng.uniform(0.5, 2.0, N_ROWS)
            h = (split_hash or {}).get(k, "hash0")
            write_member(self.best, k, "linddupN_A1", self.new_nll[k], split_hash=h)


@contextlib.contextmanager
def tmpdir():
    d = tempfile.mkdtemp(prefix="wt_retrain_")
    try:
        yield d
    finally:
        shutil.rmtree(d, ignore_errors=True)


def run(fn, *a, **kw):
    """(result or exception, output lines)."""
    lines = []
    try:
        res = fn(*a, out=lines.append, **kw)
    except WC.WtRefuse as exc:
        res = exc
    return res, lines


class Recorder(object):
    """Stands in for pbs.submit."""
    def __init__(self, fail_at=None):
        self.lines, self.fail_at = [], fail_at

    def __call__(self, line):
        import pbs
        if self.fail_at is not None and len(self.lines) == self.fail_at:
            raise pbs.SubmitError("qsub exited 1 (a test)")
        self.lines.append(list(line))
        return "%d.davinci" % (1000 + len(self.lines))


@contextlib.contextmanager
def patched_pbs(rec):
    sys.path.insert(0, os.path.join(WC.CHECKOUT, "hpc", "pipeline"))
    import pbs
    old = pbs.submit
    pbs.submit = rec
    try:
        yield
    finally:
        pbs.submit = old


def must_refuse(fn, text, *a, **kw):
    try:
        fn(*a, **kw)
    except WC.WtRefuse as exc:
        assert text in str(exc), "refusal %r lacks %r" % (str(exc), text)
        return str(exc)
    raise AssertionError("no refusal (wanted %r)" % text)


# ---------------------------------------------------------------- checks ---

def test_known_answer():
    """(a) (T1)-(T7) on an argv built by npe_tune_joint.build_argv."""
    with tmpdir() as t:
        fx = Fixture(t)
        wt = fx.wt()
        old = a1_argv(3)
        co = "/new/SBI"
        new = WR.transform_argv(old, 3, wt, checkout=co)
        banks = os.path.join(fx.runs_root, "banks")
        exp = list(old)
        exp[0] = "python"
        exp[1] = co + "/hpc/joint/stage3/run_joint_arms.py"
        exp[exp.index("--sim-shards") + 1] = os.path.join(banks, "linddup_sim", "shard_*.npz")
        exp[exp.index("--real-shards") + 1] = os.path.join(banks, "linddup_real", "shard_*.npz")
        exp[exp.index("--out-dir") + 1] = os.path.join(fx.best, "member_seed3")
        exp[exp.index("--threads") + 1] = "8"
        exp[exp.index("--dsn-main-dir") + 1] = co + "/hpc/dsn"
        exp[exp.index("--sbi-hpc-dir") + 1] = co + "/hpc"
        exp += ["--device", "cuda"]
        assert new == exp, "transform differs from the by-hand list:\n%r\n%r" % (new, exp)
        # a diff of the two lists names only the replaced positions and the appended flags
        changed = sorted(old[i] for i in range(len(old)) if old[i] != new[i])
        assert len(new) == len(old) + 2 and new[-2:] == ["--device", "cuda"]
        flags_changed = sorted(new[i - 1] for i in range(len(old)) if old[i] != new[i] and i > 1)
        assert flags_changed == sorted(["--sim-shards", "--real-shards", "--out-dir", "--threads",
                                        "--dsn-main-dir", "--sbi-hpc-dir"]), flags_changed
        assert [i for i in range(len(old)) if old[i] != new[i]][:2] == [0, 1], changed
        # no argument holds the old checkout any more
        assert not [a for a in new if a.startswith(OLD)], "an old-checkout path is left"
        # the argv itself is not modified
        assert old == a1_argv(3)
        # --threads appended when absent (before --device)
        no_thr = list(old)
        i = no_thr.index("--threads")
        del no_thr[i:i + 2]
        n2 = WR.transform_argv(no_thr, 3, wt, checkout=co)
        assert n2[-4:] == ["--threads", "8", "--device", "cuda"], n2[-4:]
        # the refusals
        must_refuse(WR.transform_argv, "argv[1] must end with", ["py", "/x/other.py"] + old[2:], 3, wt)
        for flag in ("--sim-shards", "--real-shards"):
            j = old.index(flag)
            must_refuse(WR.transform_argv, flag, old[:j] + old[j + 2:], 3, wt)
        must_refuse(WR.transform_argv, "--device", old + ["--device", "cpu"], 3, wt)
        must_refuse(WR.transform_argv, "--seed", old, 4, wt)
        j = old.index("--seed")
        must_refuse(WR.transform_argv, "--seed", old[:j] + old[j + 2:], 3, wt)


def test_reference():
    """(b) `profile`: the keys that differ, idempotence, the refusals."""
    with tmpdir() as t:
        fx = Fixture(t)
        wt = fx.wt()
        path, lines = run(WR.write_profile, wt)
        want = os.path.join(os.path.dirname(fx.base_profile), "bank_profile_%s.json" % NEW_TAG)
        assert path == want and lines[0] == want and lines[-1] == "RETRAIN PROFILE OK", lines
        with open(path) as fh:
            new = json.load(fh)
        with open(fx.base_profile) as fh:
            base = json.load(fh)
        differ = sorted(k for k in set(new) | set(base) if new.get(k, "<absent>") != base.get(k, "<absent>"))
        assert differ == sorted(["_comment", "bank_root", "plan_out", "pooling", "real_bank_root"]), differ
        assert new["pooling"] == "normalised"
        assert new["bank_root"] == os.path.join(fx.banks_root, NEW_TAG + "_sim")
        assert new["real_bank_root"] == os.path.join(fx.banks_root, NEW_TAG + "_real")
        assert new["plan_out"] == "export_windows/%s/bank_plan.json" % NEW_TAG, new["plan_out"]
        assert "D-262" in new["_comment"]
        # idempotent: an equal output is accepted, other content refused
        p2, _ = run(WR.write_profile, wt)
        assert p2 == path
        with open(path, "w") as fh:
            json.dump(dict(new, n_e=999), fh)
        must_refuse(WR.write_profile, "other content", wt, out=lambda s: None)
        # the base lacks a key / has pooling
        for key in ("bank_root", "real_bank_root", "plan_out"):
            if os.path.exists(path):
                os.remove(path)
            _wj(fx.base_profile, {k: v for k, v in base.items() if k != key})
            must_refuse(WR.write_profile, key, wt, out=lambda s: None)
        _wj(fx.base_profile, dict(base, pooling="mean"))
        must_refuse(WR.write_profile, "already has pooling", wt, out=lambda s: None)
        assert not os.path.exists(path)


def test_reference_extractor():
    """(b) the extractor's bank_plan_config loads the written profile."""
    with tmpdir() as t:
        fx = Fixture(t)
        wt = fx.wt()
        if "n_e" not in fx.profile or "record_path" not in fx.profile:
            raise unittest.SkipTest("the extractor's giulia profile is absent: no full profile to load")
        path, _ = run(WR.write_profile, wt)
        WC.use_extractor()
        import bank_plan_config as BPC
        from dataclasses import fields
        names = [f.name for f in fields(BPC.BankPlanConfig)]
        if "pooling" not in names:
            # the base (without pooling) must load, so the only unknown key is pooling
            BPC.load_profile(fx.base_profile)
            try:
                BPC.load_profile(path)
            except BPC.ConfigError as exc:
                assert "pooling" in str(exc), str(exc)
            raise unittest.SkipTest("the extractor checkout %s predates Block 13 (no `pooling` field); "
                                    "the base profile loads and the new one is refused only for pooling"
                                    % os.environ.get("WT_SBIX_DIR"))
        cfg = BPC.load_profile(path)
        assert cfg.pooling == "normalised" and cfg.bank_root.endswith(NEW_TAG + "_sim")


def test_contract():
    """(c) `submit`: the dry run, the refusals, a done seed, a real submit, a qsub failure."""
    with tmpdir() as t:
        fx = Fixture(t)
        wt = fx.wt()
        # dry run: one qsub line per seed, nothing written
        code, lines = run(WR.submit, wt, dry_run=True)
        assert code == 0 and lines[-1] == "RETRAIN DRY RUN: 3 job(s) would be submitted", lines
        text = "\n".join(lines)
        qs = [ln.strip() for ln in text.split("\n") if ln.strip().startswith("qsub ")]
        assert len(qs) == 3, qs
        for k, q in zip(SEEDS, qs):
            assert ("-N rt_s%d " % k) in q and "-q gpu" in q
            assert "-l select=1:ncpus=8:ngpus=1:mem=120gb" in q and "-l walltime=24:00:00" in q
            assert "-j oe" in q and ("-o %s" % os.path.join(fx.best, "jobs", "member_seed%d.0.log" % k)) in q
            assert "MODE=argv,ENV_NAME=sbi_gpu,REPO=%s,ARGV_FILE=%s,WORKDIR=%s" % (
                WC.CHECKOUT, os.path.join(fx.best, "jobs", "member_seed%d.0.argv" % k),
                os.path.join(WC.CHECKOUT, "hpc", "joint", "stage3")) in q, q
            assert q.endswith(os.path.join(WC.CHECKOUT, "hpc", "joint", "stage3", "jobs", "device_check.pbs"))
            assert ("member_seed%d.1.argv" % k) in text   # the highest n is the source
        assert not os.path.exists(fx.runs_root), "the dry run wrote something"
        # --seeds
        code, lines = run(WR.submit, wt, dry_run=True, seeds=[7])
        assert lines[-1] == "RETRAIN DRY RUN: 1 job(s) would be submitted", lines
        must_refuse(WR.submit, "more than once", wt, dry_run=True, seeds=[3, 3], out=lambda s: None)
        must_refuse(WR.submit, "not among", wt, dry_run=True, seeds=[5], out=lambda s: None)
        # a real submit through the recorder
        rec = Recorder()
        with patched_pbs(rec):
            code, lines = run(WR.submit, wt)
        assert code == 0 and lines[-1] == "RETRAIN SUBMIT OK: 3 job(s)", lines
        assert len(rec.lines) == 3 and all(l[0] == "qsub" for l in rec.lines)
        for k in SEEDS:
            argv = WR._read_argv_file(os.path.join(fx.best, "jobs", "member_seed%d.0.argv" % k))
            assert argv == WR.transform_argv(WR._read_argv_file(os.path.join(
                fx.a1, "jobs", "member_seed%d.1.argv" % k)), k, wt)
            assert argv[0] == "python" and argv[-2:] == ["--device", "cuda"]
        for name, target in ((DATASET + "_sim", fx.sim), (DATASET + "_real", fx.real_dir)):
            link = os.path.join(fx.runs_root, "banks", name)
            assert os.path.islink(link) and os.path.realpath(link) == os.path.realpath(target), link
        with open(os.path.join(fx.best, "jobs", "retrain_submit.json")) as fh:
            sj = json.load(fh)
        assert sorted(sj["seeds"]) == sorted(str(k) for k in SEEDS)
        assert sj["seeds"]["3"]["job_id"] == "1001.davinci" and sj["seeds"]["3"]["source_argv"].endswith(
            "member_seed3.1.argv")
        # a done seed is skipped
        fx.retrained(skip=(7, 11))
        rec2 = Recorder()
        with patched_pbs(rec2):
            code, lines = run(WR.submit, wt)
        assert lines[-1] == "RETRAIN SUBMIT OK: 2 job(s)" and len(rec2.lines) == 2, lines
        assert any("seed 3: done" in ln for ln in lines), lines
        assert not any("rt_s3 " in " ".join(l) for l in rec2.lines)
        # a link that points elsewhere is refused
        link = os.path.join(fx.runs_root, "banks", DATASET + "_sim")
        os.remove(link)
        os.symlink(fx.real_dir, link)
        must_refuse(WR.submit, "is a link to", wt, dry_run=True, out=lambda s: None)
    # the refusals of the checks
    with tmpdir() as t:
        fx = Fixture(t, bank_record=False)
        must_refuse(WR.submit, "BANK_RECORD.json", fx.wt(), dry_run=True, out=lambda s: None)
    for sim_c, real_c in (("per_electrode_mean", "per_electrode_normalised"),
                          ("per_electrode_normalised", "per_electrode_equalised")):
        with tmpdir() as t:
            fx = Fixture(t, sim_conv=sim_c, real_conv=real_c)
            msg = must_refuse(WR.submit, "scale_convention mismatch", fx.wt(), dry_run=True,
                              out=lambda s: None)
            assert "simulated bank" in msg and "real N bank" in msg and "per_electrode_normalised" in msg
            assert not os.path.exists(fx.runs_root)
    with tmpdir() as t:
        fx = Fixture(t)
        os.remove(os.path.join(fx.a1, "jobs", "member_seed7.0.argv"))
        os.remove(os.path.join(fx.a1, "jobs", "member_seed7.1.argv"))
        must_refuse(WR.submit, "member seed 7 has no", fx.wt(), dry_run=True, out=lambda s: None)
    with tmpdir() as t:
        fx = Fixture(t)
        os.remove(os.path.join(fx.a1, "BEST_FIT_COMPLETE.json"))
        must_refuse(WR.submit, "BEST_FIT_COMPLETE.json", fx.wt(), dry_run=True, out=lambda s: None)
    # a qsub failure: exit 4, the seeds before it are recorded
    with tmpdir() as t:
        fx = Fixture(t)
        rec = Recorder(fail_at=1)
        with patched_pbs(rec):
            code, lines = run(WR.submit, fx.wt())
        assert code == 4 and "RETRAIN SUBMIT FAILED" in lines[-1], lines
        with open(os.path.join(fx.best, "jobs", "retrain_submit.json")) as fh:
            assert list(json.load(fh)["seeds"]) == ["3"]


def test_invariants():
    """(d) `finish`."""
    with tmpdir() as t:
        fx = Fixture(t)
        wt = fx.wt()
        must_refuse(WR.finish, "not complete", wt, out=lambda s: None)
        fx.retrained(skip=(11,))
        msg = must_refuse(WR.finish, "seed 11: no record", wt, out=lambda s: None)
        assert "no per-row file" in msg
        fx.retrained()
        code, lines = run(WR.finish, wt)
        assert code == 0 and lines[-2] == "split: same as A1", lines
        # the last line
        m = re.match(r"^RETRAIN FINISH OK: M=3 L_bar=(\S+)$", lines[-1])
        assert m, lines[-1]
        # ensemble_nll.json equals a direct call
        sys.path.insert(0, os.path.join(WC.CHECKOUT, "hpc", "pipeline", "tools"))
        import ensemble_nll as EN
        L_bar, L_m = EN.ensemble_nll(np.stack([fx.new_nll[k] for k in SEEDS]))
        with open(os.path.join(fx.best, "ensemble_nll.json")) as fh:
            ens = json.load(fh)
        check_close("L_bar", ens["L_bar"], L_bar, rtol=1e-12)     # same function, same inputs
        check_close("L_members", ens["L_members"], L_m, rtol=1e-12)
        assert ens["M"] == 3 and ens["n_report"] == N_ROWS
        assert abs(float(m.group(1)) - L_bar) < 5e-7
        # BEST_FIT_COMPLETE.json
        with open(os.path.join(fx.best, "BEST_FIT_COMPLETE.json")) as fh:
            bc = json.load(fh)
        for key in ("schema", "dataset", "finalist", "split_seed", "split_fracs", "member_seeds", "members",
                    "ensemble", "passes", "epochs", "patience_epochs", "n_posterior_draws", "finished_utc",
                    "config_sha256", "retrained_from", "device", "pooling", "split_same_as_a1"):
            assert key in bc, "BEST_FIT_COMPLETE.json lacks %s" % key
        assert bc["schema"] == "best_fit_complete/1" and bc["dataset"] == DATASET
        for key in ("finalist", "split_seed", "split_fracs", "passes", "epochs", "patience_epochs",
                    "n_posterior_draws"):
            assert bc[key] == fx.bf[key], key
        assert bc["member_seeds"] == SEEDS and [m_["seed"] for m_ in bc["members"]] == SEEDS
        for m_ in bc["members"]:
            assert os.path.isfile(m_["record"]) and m_["dir"] == os.path.join(fx.best, "member_seed%d" % m_["seed"])
            with open(m_["record"]) as fh:
                assert m_["L"] == json.load(fh)["L"]
        assert bc["ensemble"]["L_bar"] == ens["L_bar"] and bc["ensemble"]["M"] == 3
        assert bc["ensemble"]["file"] == os.path.join(fx.best, "ensemble_nll.json")
        assert bc["retrained_from"] == fx.a1 and bc["device"] == "cuda" and bc["pooling"] == "normalised"
        assert bc["split_same_as_a1"] is True
        # the evaluation's reader accepts the folder
        try:
            WC.use_sbi()
            import ev_rec_plan
            seeds, recs, arm = ev_rec_plan._members(fx.best)
            assert list(seeds) == SEEDS and arm == "A1" and len(recs) == 3
        except ImportError as exc:
            raise unittest.SkipTest("ev_rec_plan cannot be imported here (%r); everything else passed" % (exc,))
        # the config copies
        cd = os.path.join(fx.runs_root, "configs")
        with open(os.path.join(cd, "linddup.json")) as fh:
            pc = json.load(fh)
        exp = copy.deepcopy(fx.base_pipeline)
        exp["paths"]["banks_root"] = os.path.join(fx.runs_root, "banks")
        exp["paths"]["runs_root"] = fx.runs_root
        assert pc == exp, pc
        with open(os.path.join(cd, "linddup_rec_eval.json")) as fh:
            assert json.load(fh) == dict(fx.eval_cfg, out_root=os.path.join(fx.runs_root, "evaluation_rec"))
        with open(os.path.join(cd, "look_config.json")) as fh:
            assert json.load(fh) == dict(fx.look_cfg, out_root=os.path.join(fx.runs_root, "first_look"))
        # a finished folder is refused
        must_refuse(WR.finish, "already finished", wt, out=lambda s: None)
    # the split flag false
    with tmpdir() as t:
        fx = Fixture(t)
        fx.retrained(split_hash={7: "other", 11: "other2"})
        code, lines = run(WR.finish, fx.wt())
        assert lines[-2] == "split: DIFFERENT from A1 (seeds 7, 11)", lines
        with open(os.path.join(fx.best, "BEST_FIT_COMPLETE.json")) as fh:
            assert json.load(fh)["split_same_as_a1"] is False


def test_edge_cases():
    """`status` and main's exit codes."""
    with tmpdir() as t:
        fx = Fixture(t)
        wt = fx.wt()
        code, lines = run(WR.status, wt)
        assert code == 0 and lines[0].startswith("seed 3: record no | checkpoint no | log: (no log)"), lines
        assert lines[-1] == "RETRAIN STATUS: 0 of 3 member(s) with a record"
        fx.retrained(skip=(7, 11))
        d = os.path.join(fx.best, "member_seed7")
        os.makedirs(d, exist_ok=True)
        Path(d, "linddupN_A1_seed7_train_ckpt.pt").write_bytes(b"x")
        os.makedirs(os.path.join(fx.best, "jobs"), exist_ok=True)
        Path(fx.best, "jobs", "member_seed7.0.log").write_text("first\nepoch 5 done\n\n")
        code, lines = run(WR.status, wt)
        assert "seed 3: record yes | checkpoint no" in lines[0], lines
        assert lines[1] == "seed 7: record no | checkpoint yes | log: epoch 5 done", lines
        assert lines[-1] == "RETRAIN STATUS: 1 of 3 member(s) with a record"
        # main: exit codes
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            assert WR.main(["--wt-config", fx.cfg_path, "profile"]) == 0
            assert "RETRAIN PROFILE OK" in buf.getvalue()
            assert WR.main(["--wt-config", fx.cfg_path, "submit", "--dry-run", "--seeds", "7"]) == 0
            assert WR.main(["--wt-config", fx.cfg_path, "status"]) == 0
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(io.StringIO()):
            assert WR.main(["--wt-config", fx.cfg_path, "nonsense"]) == 2
            assert WR.main(["--wt-config", fx.cfg_path, "submit", "--seeds", "a,b"]) == 2
            assert WR.main([]) == 2
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                assert WR.main(["--wt-config", fx.cfg_path, "submit", "--dry-run", "--seeds", "3,3"]) == 2
            assert "seed 3 more than once" in err.getvalue(), err.getvalue()
            assert WR.main(["--wt-config", fx.cfg_path, "finish"]) == 3       # members 7 and 11 lack records
            assert "REFUSED:" in buf.getvalue()
            assert WR.main(["--wt-config", fx.cfg_path, "submit", "--dry-run", "--seeds", "5"]) == 3
        # a qsub failure through main is exit 4
        rec = Recorder(fail_at=0)
        with patched_pbs(rec), contextlib.redirect_stdout(io.StringIO()):
            assert WR.main(["--wt-config", fx.cfg_path, "submit", "--seeds", "7"]) == 4
        # a wt_config without the retrain block is refused
        bad = dict(fx.cfg)
        del bad["retrain"]
        _wj(os.path.join(t, "no_retrain.json"), bad)
        with contextlib.redirect_stdout(io.StringIO()):
            assert WR.main(["--wt-config", os.path.join(t, "no_retrain.json"), "status"]) == 3


def test_convergence():
    raise unittest.SkipTest("not a discretisation")


def test_determinism():
    raise unittest.SkipTest("no randomness in the block (the fixture's rng is seeded)")


# ---------------------------------------------------------------- runner ---

def _environment():
    parts = [f"python {platform.python_version()}"]
    for package in REPORT_PACKAGES:
        try:
            parts.append(f"{package} {importlib.metadata.version(package)}")
        except importlib.metadata.PackageNotFoundError:
            parts.append(f"{package} (not installed)")
    parts.append(platform.platform())
    parts.append(f"seed {SEED}")
    return " | ".join(parts)


def main():
    checks = [(name, obj) for name, obj in globals().items()
              if name.startswith("test_") and callable(obj)]
    print(f"== {Path(__file__).name}")
    print(_environment())

    results = []
    for name, func in checks:
        start = time.perf_counter()
        try:
            func()
            status, detail = "PASS", ""
        except unittest.SkipTest as exc:
            status, detail = "SKIP", str(exc)
        except NotImplementedError as exc:
            status, detail = "TODO", str(exc)
        except AssertionError as exc:
            status, detail = "FAIL", str(exc)
        except Exception:  # unexpected errors are reported, never hidden
            status, detail = "ERROR", traceback.format_exc()
        results.append((name, status, time.perf_counter() - start, detail))

    width = max([len(name) for name, _, _, _ in results] + [4])
    for name, status, seconds, detail in results:
        lines = detail.strip().splitlines()
        headline = lines[0] if lines else ""
        print(f"{status:<5}  {name:<{width}}  {seconds:8.3f}s  {headline}".rstrip())

    for name, status, _seconds, detail in results:
        if status in ("FAIL", "ERROR"):
            print(f"\n---- {status}: {name}\n{detail.strip()}")

    counts = {s: sum(1 for r in results if r[1] == s)
              for s in ("PASS", "FAIL", "ERROR", "TODO", "SKIP")}
    print("\n-- " + ", ".join(f"{n} {s.lower()}" for s, n in counts.items()))
    for path in _SAVED_ARTIFACTS:
        print(f"-- arrays from a failed comparison: {path}")
    failed = counts["FAIL"] + counts["ERROR"] + counts["TODO"]
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
