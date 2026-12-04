"""Spec-derived tests of Block W5 (wt_retrain.py, specs/LINDDUP_WINDOW_TEST.md sec. 9) and of
amendment 3 (W3's scale_convention per variant).  Oracles are computed by hand from the spec; the
fixture (A1 folder, argv files, banks, configs) is built here and is independent of the smoke test's.
qsub is a fake script (PIPELINE_QSUB) that records its arguments."""
import copy, glob, json, os, shutil, stat, subprocess, sys, tempfile
import numpy as np
import pytest
from numpy.testing import assert_allclose
import conftest  # noqa
import wt_common as WC
import wt_retrain as WR

SCRIPT = os.path.join(WC.HERE, "wt_retrain.py")
CHK = WC.CHECKOUT
OLD = "/old/SBI"
DS = "ds"
TAG = "dsN"
SEEDS = [3, 11]
NROWS = 40


def wj(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as fh:
        json.dump(obj, fh, indent=1)


def a1_argv(k, runner=OLD + "/hpc/joint/stage3/run_joint_arms.py", threads="48"):
    # literal copy of the shape npe_tune_joint.build_argv writes (inspected in the source)
    return ["/old/env/bin/python", runner, "--arm", "A1", "--sim-shards", "/old/banks/%s_sim/shard_*.npz" % DS,
            "--out-dir", "/old/runs/A1/%s_best/member_seed%d" % (DS, k), "--seed", str(k), "--epochs", "40",
            "--steps-per-epoch", "25", "--real-shards", "/old/banks/%s_real/shard_*.npz" % DS,
            "--lr", "0.001", "--split-fracs", "0.8", "0.1", "0.1", "--split-seed", "7", "--passes", "40.0",
            "--patience", "5", "--buffer-shards", "2", "--threads", threads, "--resume",
            "--lambda-dsn", "0.0", "--lambda-rep", "0.0", "--dsn-main-dir", OLD + "/hpc/dsn",
            "--sbi-hpc-dir", OLD + "/hpc"]


def write_shard(folder, name, conv):
    os.makedirs(folder, exist_ok=True)
    np.savez(os.path.join(folder, name + ".npz"), x=np.zeros((2, 3), dtype=np.float32))
    wj(os.path.join(folder, name + ".json"), {"scale_convention": conv, "W": 3})


def write_member(folder, k, stem, nll, split_hash="h0", group=None, theta=None, L=1.5):
    d = os.path.join(folder, "member_seed%d" % k)
    os.makedirs(d, exist_ok=True)
    wj(os.path.join(d, "%s_seed%d.json" % (stem, k)),
       {"arm": "A1", "split_seed": 7, "split_fracs": [0.8, 0.1, 0.1], "split_hash": split_hash, "L": L})
    np.savez(os.path.join(d, "%s_seed%d_perrow.npz" % (stem, k)), nll=nll,
             group=np.arange(len(nll)) // 4 if group is None else group,
             theta=np.zeros((len(nll), 2)) if theta is None else theta)


class Fx:
    def __init__(self, root, sim_conv="per_electrode_normalised", real_conv="per_electrode_normalised",
                 bank_record=True, ninths=None):
        self.root = root
        r = lambda *a: os.path.join(root, *a)
        self.a1 = r("a1", DS + "_best")
        self.banks_root = r("banks")
        self.runs_root = r("runs_new")
        self.out_root = r("wt_out")
        self.rng = np.random.default_rng(5)
        self.base_pipeline = {"dataset": DS, "paths": {"banks_root": "/old/banks", "runs_root": "/old/runs",
                                                      "keep": "me"}, "other": [1, 2]}
        wj(r("cfg", "p.json"), self.base_pipeline)
        self.eval_cfg = {"out_root": "/old/eval", "gate": {"alpha": 0.05}}
        wj(r("cfg", "e.json"), self.eval_cfg)
        self.look_cfg = {"out_root": "/old/look", "n_shards": 1, "x": 3}
        wj(r("cfg", "l.json"), self.look_cfg)
        self.profile = {"_comment": "base", "n_e": 9, "bank_root": "/old/banks/%s_sim" % DS,
                        "real_bank_root": "/old/banks/%s_real" % DS,
                        "plan_out": "export_windows/%s/bank_plan.json" % DS, "keep": {"a": 1}}
        self.base_profile = r("pipe", "bank_profile_%s.json" % DS)
        wj(self.base_profile, self.profile)
        base = json.load(open(os.path.join(WC.HERE, "wt_config.json")))
        base.update({"base_pipeline_config": r("cfg", "p.json"), "base_look_config": r("cfg", "l.json"),
                     "eval_config": r("cfg", "e.json"), "out_root": self.out_root,
                     "eval_sim_npz": r("x", "s.npz"), "baseline_look_root": r("x", "b"), "raw_root": r("x", "raw")})
        base["retrain"] = {"a1_best_root": self.a1, "base_profile": self.base_profile, "new_tag": TAG,
                           "banks_root": self.banks_root, "real_variant": "N", "runs_root": self.runs_root,
                           "env": "myenv", "device": "cuda", "threads": 6,
                           "job": {"queue": "gpuq", "ncpus": 5, "ngpus": 1, "mem": "33gb", "walltime": "02:03:04"}}
        self.cfg_path = r("wt.json")
        wj(self.cfg_path, base)
        self.cfg = base
        sim = os.path.join(self.banks_root, TAG + "_sim")
        write_shard(sim, "shard_0000", sim_conv)
        write_shard(sim, "shard_0001", sim_conv)
        if bank_record:
            wj(os.path.join(sim, "BANK_RECORD.json"), {"ok": 1})
        self.sim = sim
        self.real_dir = os.path.join(self.out_root, "banks", "N", "linddup_real")
        write_shard(self.real_dir, "shard_0000", real_conv)
        members = []
        for k in SEEDS:
            write_member(self.a1, k, "A1", self.rng.uniform(0.5, 2, NROWS))
            members.append({"seed": k, "record": os.path.join(self.a1, "member_seed%d" % k, "A1_seed%d.json" % k), "L": 1.5})
            os.makedirs(os.path.join(self.a1, "jobs"), exist_ok=True)
            for n, th in (((2, "22"), (10, "1010"), (9, "99")) if k == SEEDS[0] else ((0, "0"),)):
                with open(os.path.join(self.a1, "jobs", "member_seed%d.%d.argv" % (k, n)), "w") as fh:
                    fh.write("\n".join(a1_argv(k, threads=th)) + "\n")
        self.bf = {"schema": "best_fit_complete/1", "dataset": DS, "finalist": {"identity": {"x": 1}},
                   "split_seed": 7, "split_fracs": [0.8, 0.1, 0.1], "member_seeds": SEEDS, "members": members,
                   "passes": 40.0, "epochs": 40, "patience_epochs": 5, "n_posterior_draws": 24}
        wj(os.path.join(self.a1, "BEST_FIT_COMPLETE.json"), self.bf)

    @property
    def best(self):
        return os.path.join(self.runs_root, "A1", DS + "_best")

    def retrained(self, hashes=None):
        self.new = {}
        for k in SEEDS:
            self.new[k] = self.rng.uniform(0.5, 2, NROWS)
            write_member(self.best, k, "dsN_A1", self.new[k], split_hash=(hashes or {}).get(k, "h0"), L=2.5 + k)

    def fake_qsub(self, fail_on=None):
        p = os.path.join(self.root, "fakeqsub.sh")
        log = os.path.join(self.root, "qsub.log")
        with open(p, "w") as fh:
            fh.write('#!/bin/bash\nprintf "%%s\\n" "$*" >> "%s"\n' % log)
            if fail_on:
                fh.write('case "$*" in *"-N %s "*) echo boom >&2; exit 7;; esac\n' % fail_on)
            fh.write('echo "$RANDOM.fake"\n')
        os.chmod(p, 0o755)
        return p, log


def run(fx, *args, env=None):
    e = dict(os.environ)
    e.update(env or {})
    p = subprocess.run([sys.executable, SCRIPT, "--wt-config", fx.cfg_path] + list(args),
                       capture_output=True, text=True, env=e)
    return p.returncode, p.stdout, p.stderr


def tree(root):
    out = set()
    for d, ds, fs in os.walk(root):
        for n in ds + fs:
            out.add(os.path.join(d, n))
    return out


@pytest.fixture
def fx():
    d = tempfile.mkdtemp(prefix="w5t_")
    yield Fx(d)
    shutil.rmtree(d, ignore_errors=True)


# =================================================================== (a) the transform
def expected_transform(argv, k, rt_runs, threads, device="cuda", ds=DS):
    out = list(argv)
    pre = OLD + "/"
    for i in range(1, len(out)):
        if out[i].startswith(pre):
            out[i] = CHK + "/" + out[i][len(pre):]
    out[0] = "python"
    out[out.index("--sim-shards") + 1] = rt_runs + "/banks/%s_sim/shard_*.npz" % ds
    out[out.index("--real-shards") + 1] = rt_runs + "/banks/%s_real/shard_*.npz" % ds
    out[out.index("--out-dir") + 1] = rt_runs + "/A1/%s_best/member_seed%d" % (ds, k)
    if "--threads" in out:
        out[out.index("--threads") + 1] = str(threads)
    else:
        out += ["--threads", str(threads)]
    return out + ["--device", device]


def test_transform_matches_hand_oracle(fx):
    wt = WC.load(fx.cfg_path)
    src = a1_argv(3)
    keep = list(src)
    new = WR.transform_argv(src, 3, wt)
    assert src == keep, "input mutated"
    exp = expected_transform(src, 3, fx.runs_root, 6)
    assert new == exp
    # only replaced positions or appended flags differ
    changed = [i for i in range(len(src)) if src[i] != new[i]]
    names = {src[i - 1] if i > 1 else src[i] for i in changed}
    assert len(new) == len(src) + 2
    assert new[1] == CHK + "/hpc/joint/stage3/run_joint_arms.py"
    assert new[new.index("--dsn-main-dir") + 1] == CHK + "/hpc/dsn"
    assert new[new.index("--sbi-hpc-dir") + 1] == CHK + "/hpc"
    # every other flag verbatim
    for flag in ("--arm", "--epochs", "--lr", "--split-seed", "--passes", "--patience", "--lambda-dsn", "--resume"):
        assert flag in new
    assert new[new.index("--split-fracs") + 1:new.index("--split-fracs") + 4] == ["0.8", "0.1", "0.1"]


def test_transform_threads_absent_appended_before_device(fx):
    wt = WC.load(fx.cfg_path)
    src = [a for a in a1_argv(3)]
    i = src.index("--threads")
    del src[i:i + 2]
    new = WR.transform_argv(src, 3, wt)
    assert new[-4:] == ["--threads", "6", "--device", "cuda"]


def test_transform_prefix_is_path_component_not_substring(fx):
    wt = WC.load(fx.cfg_path)
    src = a1_argv(3) + ["--extra", OLD + "2/hpc/x", "--e2", OLD]  # /old/SBI2/..., and the bare prefix
    new = WR.transform_argv(src, 3, wt)
    assert new[new.index("--extra") + 1] == OLD + "2/hpc/x"
    assert new[new.index("--e2") + 1] == OLD


def test_transform_refusals(fx):
    wt = WC.load(fx.cfg_path)
    R = WC.WtRefuse
    with pytest.raises(R):
        WR.transform_argv(a1_argv(3, runner=OLD + "/hpc/joint/stage3/other.py"), 3, wt)       # T2
    with pytest.raises(R):
        WR.transform_argv(a1_argv(3, runner="hpc/joint/stage3/run_joint_arms.py"), 3, wt)    # T2 relative
    with pytest.raises(R):
        WR.transform_argv(a1_argv(3), 4, wt)                                                  # T7
    s = a1_argv(3)
    i = s.index("--sim-shards"); del s[i:i + 2]
    with pytest.raises(R):
        WR.transform_argv(s, 3, wt)                                                           # T3
    s = a1_argv(3)
    i = s.index("--real-shards"); del s[i:i + 2]
    with pytest.raises(R):
        WR.transform_argv(s, 3, wt)
    with pytest.raises(R):
        WR.transform_argv(a1_argv(3) + ["--device", "cpu"], 3, wt)                            # T6
    s = a1_argv(3)
    i = s.index("--seed"); del s[i:i + 2]
    with pytest.raises(R):
        WR.transform_argv(s, 3, wt)                                                           # T7 absent
    s = a1_argv(3)
    i = s.index("--seed"); del s[i:i + 2]
    s = s + ["--seed"]                                                                        # flag without value
    with pytest.raises(R):
        WR.transform_argv(s, 3, wt)


def test_transform_seed_value_forms(fx):
    wt = WC.load(fx.cfg_path)
    s = a1_argv(3); s[s.index("--seed") + 1] = "3.0"   # not an integer string: must refuse (not equal "3")
    with pytest.raises(WC.WtRefuse):
        WR.transform_argv(s, 3, wt)


# =================================================================== (b) profile
def test_profile_exact_diff_idempotent_and_loads(fx):
    rc, out, err = run(fx, "profile")
    assert rc == 0, out + err
    lines = out.strip().splitlines()
    assert lines[-1] == "RETRAIN PROFILE OK"
    path = os.path.join(os.path.dirname(fx.base_profile), "bank_profile_%s.json" % TAG)
    assert lines[-2] == path
    new = json.load(open(path))
    base = fx.profile
    diff = {k for k in set(new) | set(base) if new.get(k, "<absent>") != base.get(k, "<absent>")}
    assert diff == {"pooling", "bank_root", "real_bank_root", "plan_out", "_comment"}
    assert new["pooling"] == "normalised"
    assert new["bank_root"] == fx.banks_root + "/" + TAG + "_sim"
    assert new["real_bank_root"] == fx.banks_root + "/" + TAG + "_real"
    assert new["plan_out"] == "export_windows/%s/bank_plan.json" % TAG
    assert "D-262" in new["_comment"]
    mt = os.stat(path).st_mtime_ns
    rc, out, err = run(fx, "profile")          # idempotent
    assert rc == 0 and json.load(open(path)) == new
    # different content -> refused
    new2 = dict(new); new2["n_e"] = 10; wj(path, new2)
    rc, out, err = run(fx, "profile")
    assert rc == 3 and out.strip().splitlines()[-1].startswith("REFUSED:")
    assert json.load(open(path)) == new2, "refused profile was overwritten"


def test_profile_refusals(fx):
    for key in ("bank_root", "real_bank_root", "plan_out"):
        p = dict(fx.profile); del p[key]; wj(fx.base_profile, p)
        rc, out, err = run(fx, "profile")
        assert rc == 3 and "REFUSED" in out and key in out, (key, out)
    p = dict(fx.profile); p["pooling"] = "mean"; wj(fx.base_profile, p)
    rc, out, err = run(fx, "profile")
    assert rc == 3 and "pooling" in out
    p = dict(fx.profile); p["plan_out"] = "bank_plan.json"; wj(fx.base_profile, p)
    rc, out, err = run(fx, "profile")
    assert rc == 3
    assert not os.path.exists(os.path.join(os.path.dirname(fx.base_profile), "bank_profile_%s.json" % TAG))


def test_profile_loads_with_extractor_bank_plan_config():
    sbix = os.environ["WT_SBIX_DIR"]
    if not os.path.isfile(os.path.join(sbix, "export_windows", "bank_plan_config.py")):
        pytest.skip("no bank_plan_config")
    gp = os.path.join(sbix, "export_windows", "profiles", "giulia.json")
    if not os.path.isfile(gp):
        pytest.skip("no giulia profile")
    d = tempfile.mkdtemp(prefix="w5p_")
    try:
        f = Fx(d)
        base = json.load(open(gp))
        base.update({"bank_root": "/old/banks/%s_sim" % DS, "real_bank_root": "/old/banks/%s_real" % DS,
                     "plan_out": "export_windows/%s/bank_plan.json" % DS})
        base.pop("pooling", None)
        wj(f.base_profile, base)
        rc, out, err = run(f, "profile")
        assert rc == 0, out + err
        path = out.strip().splitlines()[-2]
        code = ("import sys; sys.path[:0]=[%r, %r]; import bank_plan_config as B; "
                "print([n for n in dir(B) if 'oad' in n or 'Config' in n])" % (sbix, os.path.join(sbix, "export_windows")))
        p = subprocess.run([sys.executable, "-I", "-c", code], capture_output=True, text=True)
        print(p.stdout, p.stderr[-300:])
        sys.path[:0] = [sbix, os.path.join(sbix, "export_windows")]
        import bank_plan_config as B
        cfgobj = B.load_profile(path)
        assert cfgobj.pooling == "normalised"
        assert cfgobj.bank_root.endswith(TAG + "_sim") and cfgobj.plan_out.endswith(TAG + "/bank_plan.json")
    finally:
        shutil.rmtree(d, ignore_errors=True)


# =================================================================== (c) submit
def qsub_lines(out):
    return [l.strip() for l in out.splitlines() if l.strip().startswith("qsub ")]


def test_dry_run_lines_and_nothing_written(fx):
    before = tree(fx.root)
    rc, out, err = run(fx, "submit", "--dry-run")
    assert rc == 0, out + err
    assert tree(fx.root) == before, "dry run wrote files"
    assert out.strip().splitlines()[-1] == "RETRAIN DRY RUN: 2 job(s) would be submitted"
    q = qsub_lines(out)
    assert len(q) == 2
    jobs = fx.best + "/jobs"
    for k, line in zip(SEEDS, q):
        argv_file = "%s/member_seed%d.0.argv" % (jobs, k)
        want = ("qsub -N rt_s%d -q gpuq -l select=1:ncpus=5:ngpus=1:mem=33gb -l walltime=02:03:04 -j oe -o "
                "%s/member_seed%d.0.log -v MODE=argv,ENV_NAME=myenv,REPO=%s,ARGV_FILE=%s,WORKDIR=%s/hpc/joint/stage3 "
                "%s/hpc/joint/stage3/jobs/device_check.pbs") % (k, jobs, k, CHK, argv_file, CHK, CHK)
        assert line == want
    assert os.path.isfile(CHK + "/hpc/joint/stage3/jobs/device_check.pbs")


def test_highest_n_numeric_not_lexical(fx):
    """seed 3 has .argv files n=2, 9 and 10 (threads 22, 99, 1010): n = 10 must be the source."""
    sys.path  # noqa
    wt = WC.load(fx.cfg_path)
    p, n = WR._highest_argv(fx.a1, 3)
    assert n == 10 and p.endswith("member_seed3.10.argv")
    rc, out, err = run(fx, "submit", "--seeds", "3", "--dry-run")
    assert rc == 0 and "member_seed3.10.argv" in out


def test_real_submit_with_fake_qsub(fx):
    q, log = fx.fake_qsub()
    env = {"PIPELINE_QSUB": q}
    rc, out, err = run(fx, "submit", env=env)
    assert rc == 0, out + err
    assert out.strip().splitlines()[-1] == "RETRAIN SUBMIT OK: 2 job(s)"
    # symlinks
    banks = fx.runs_root + "/banks"
    assert os.path.realpath(banks + "/%s_sim" % DS) == os.path.realpath(fx.sim)
    assert os.path.realpath(banks + "/%s_real" % DS) == os.path.realpath(fx.real_dir)
    # argv files
    for k in SEEDS:
        f = "%s/jobs/member_seed%d.0.argv" % (fx.best, k)
        txt = open(f).read()
        assert txt.endswith("\n") and not txt.endswith("\n\n")
        got = txt.split("\n")[:-1]
        src = a1_argv(k, threads={3: "1010", 11: "0"}[k]) if k == 3 else a1_argv(k, threads="0")
        assert got == expected_transform(src, k, fx.runs_root, 6)
    rec = json.load(open(fx.best + "/jobs/retrain_submit.json"))
    for k in SEEDS:
        e = rec["seeds"][str(k)]
        assert set(e) >= {"source_argv", "argv", "job_id"} and e["job_id"].endswith(".fake")
    assert len(open(log).read().strip().splitlines()) == 2
    # existing link to the right target: second run ok; link pointing elsewhere refused
    rc, out, err = run(fx, "submit", env=env)
    assert rc == 0, out + err
    os.remove(banks + "/%s_sim" % DS); os.symlink("/tmp", banks + "/%s_sim" % DS)
    rc, out, err = run(fx, "submit", env=env)
    assert rc == 3 and "REFUSED" in out


def test_done_seed_skipped(fx):
    fx.retrained()
    # remove seed 11's record so only 3 is done
    os.remove(glob.glob(fx.best + "/member_seed11/*_seed11.json")[0])
    rc, out, err = run(fx, "submit", "--dry-run")
    assert rc == 0, out + err
    assert "seed 3: done" in out and len(qsub_lines(out)) == 1 and "rt_s11" in out
    assert out.strip().splitlines()[-1] == "RETRAIN DRY RUN: 1 job(s) would be submitted"


def test_submit_check_refusals(fx):
    os.remove(fx.sim + "/BANK_RECORD.json")
    rc, out, err = run(fx, "submit", "--dry-run")
    assert rc == 3 and "BANK_RECORD" in out
    wj(fx.sim + "/BANK_RECORD.json", {})
    # mismatch: names both
    wj(fx.real_dir + "/shard_0000.json", {"scale_convention": "per_electrode_equalised"})
    rc, out, err = run(fx, "submit", "--dry-run")
    assert rc == 3 and "per_electrode_equalised" in out and fx.sim in out and fx.real_dir in out
    wj(fx.real_dir + "/shard_0000.json", {"scale_convention": "per_electrode_normalised"})
    # sim mismatch in the second shard only
    wj(fx.sim + "/shard_0001.json", {"scale_convention": "per_electrode_mean"})
    rc, out, err = run(fx, "submit", "--dry-run")
    assert rc == 3 and "per_electrode_mean" in out
    wj(fx.sim + "/shard_0001.json", {"scale_convention": "per_electrode_normalised"})
    # a missing argv file for a member
    for f in glob.glob(fx.a1 + "/jobs/member_seed11.*.argv"):
        os.remove(f)
    rc, out, err = run(fx, "submit", "--dry-run")
    assert rc == 3 and "11" in out
    # --seeds not among members
    wj(fx.a1 + "/jobs/member_seed11.0.argv", {})  # recreate any file (content irrelevant for this refusal)
    rc, out, err = run(fx, "submit", "--seeds", "99", "--dry-run")
    assert rc == 3


def test_submit_refuses_before_writing_when_second_argv_bad(fx):
    """A transform refusal on member 11 must not leave seed 3's files or links (nothing half-submitted)."""
    bad = a1_argv(11); bad[bad.index("--seed") + 1] = "5"
    with open(fx.a1 + "/jobs/member_seed11.0.argv", "w") as fh:
        fh.write("\n".join(bad) + "\n")
    q, log = fx.fake_qsub()
    before = tree(fx.root)
    rc, out, err = run(fx, "submit", env={"PIPELINE_QSUB": q})
    assert rc == 3 and "REFUSED" in out
    assert tree(fx.root) - before == {fx.root + "/fakeqsub.sh"} - before or tree(fx.root) == before
    assert not os.path.exists(log), "qsub was called despite a refusal"


def test_qsub_failure_exit4_and_partial_record(fx):
    q, log = fx.fake_qsub(fail_on="rt_s11")
    rc, out, err = run(fx, "submit", env={"PIPELINE_QSUB": q})
    assert rc == 4, out + err
    rec = json.load(open(fx.best + "/jobs/retrain_submit.json"))
    assert list(rec["seeds"]) == ["3"]


# =================================================================== status
def test_status(fx):
    fx.retrained()
    os.remove(glob.glob(fx.best + "/member_seed11/*_seed11.json")[0])
    open(fx.best + "/member_seed11/dsN_A1_seed11_train_ckpt.pt", "w").write("x")
    os.makedirs(fx.best + "/jobs", exist_ok=True)
    open(fx.best + "/jobs/member_seed11.0.log", "w").write("a\nepoch 5 of 40\n\n")
    rc, out, err = run(fx, "status")
    assert rc == 0, out + err
    l = {int(x.split()[1].rstrip(":")): x for x in out.splitlines() if x.startswith("seed ")}
    assert "record yes" in l[3] and "checkpoint no" in l[3] and "(no log)" in l[3]
    assert "record no" in l[11] and "checkpoint yes" in l[11] and "epoch 5 of 40" in l[11]


# =================================================================== (d) finish
def test_finish_full(fx):
    fx.retrained()
    rc, out, err = run(fx, "finish")
    assert rc == 0, out + err
    assert "split: same as A1" in out
    sys.path.insert(0, os.path.join(CHK, "hpc", "pipeline", "tools"))
    import ensemble_nll as EN
    Lbar, Lm = EN.ensemble_nll(np.stack([fx.new[k] for k in SEEDS]))
    ens = json.load(open(fx.best + "/ensemble_nll.json"))
    assert_allclose(ens["L_bar"], Lbar, rtol=1e-12)
    assert_allclose(ens["L_members"], Lm, rtol=1e-12)
    last = out.strip().splitlines()[-1]
    assert last == "RETRAIN FINISH OK: M=2 L_bar=%.6f" % Lbar
    bc = json.load(open(fx.best + "/BEST_FIT_COMPLETE.json"))
    for k in ("schema", "dataset", "finalist", "split_seed", "split_fracs", "member_seeds", "members", "ensemble",
              "passes", "epochs", "patience_epochs", "n_posterior_draws", "finished_utc", "retrained_from",
              "device", "pooling", "split_same_as_a1"):
        assert k in bc, k
    assert bc["schema"] == "best_fit_complete/1" and bc["pooling"] == "normalised" and bc["device"] == "cuda"
    assert bc["retrained_from"] == fx.a1 and bc["split_same_as_a1"] is True
    for k in ("finalist", "split_seed", "split_fracs", "passes", "epochs", "patience_epochs", "n_posterior_draws"):
        assert bc[k] == fx.bf[k], k
    assert bc["member_seeds"] == SEEDS
    assert [m["seed"] for m in bc["members"]] == SEEDS
    for m, k in zip(bc["members"], SEEDS):
        assert m["L"] == 2.5 + k and m["dir"] == fx.best + "/member_seed%d" % k
        assert os.path.isfile(m["record"])
    assert bc["ensemble"]["M"] == 2 and and_close(bc["ensemble"]["L_bar"], Lbar)
    # the evaluation's reader
    sys.path.insert(0, os.path.join(CHK, "hpc", "pipeline", "evaluation"))
    sys.path.insert(0, os.path.join(CHK, "hpc", "pipeline"))
    try:
        import ev_rec_plan as EP
    except Exception as exc:  # torch?
        pytest.skip("ev_rec_plan not importable: %r" % (exc,))
    seeds, recs, arm = EP._members(fx.best)
    assert tuple(seeds) == tuple(SEEDS) and arm == "A1" and all(os.path.isfile(r) for r in recs)
    # config copies
    c = fx.runs_root + "/configs/"
    p = json.load(open(c + "linddup.json"))
    exp = copy.deepcopy(fx.base_pipeline); exp["paths"]["banks_root"] = fx.runs_root + "/banks"; exp["paths"]["runs_root"] = fx.runs_root
    assert p == exp
    e = json.load(open(c + "linddup_rec_eval.json"))
    assert e == dict(fx.eval_cfg, out_root=fx.runs_root + "/evaluation_rec")
    l = json.load(open(c + "look_config.json"))
    assert l == dict(fx.look_cfg, out_root=fx.runs_root + "/first_look")
    # refused when finished twice
    rc, out, err = run(fx, "finish")
    assert rc == 3 and "REFUSED" in out


def and_close(a, b):
    assert_allclose(a, b, rtol=1e-12)
    return True


def test_finish_split_different_and_refusals(fx):
    fx.retrained(hashes={11: "other"})
    rc, out, err = run(fx, "finish")
    assert rc == 0, out + err
    assert "split: DIFFERENT from A1 (seeds 11)" in out
    assert json.load(open(fx.best + "/BEST_FIT_COMPLETE.json"))["split_same_as_a1"] is False


def test_finish_refuses_incomplete(fx):
    fx.retrained()
    os.remove(glob.glob(fx.best + "/member_seed3/*_perrow.npz")[0])
    rc, out, err = run(fx, "finish")
    assert rc == 3 and "seed 3" in out
    assert not os.path.exists(fx.best + "/BEST_FIT_COMPLETE.json")
    assert not os.path.exists(fx.best + "/ensemble_nll.json")


def test_finish_inconsistent_rows_refused_and_nothing_written(fx):
    fx.retrained()
    # member 11 scores different donors -> ensemble_nll refuses
    write_member(fx.best, 11, "dsN_A1", fx.new[11], group=np.arange(NROWS)[::-1])
    rc, out, err = run(fx, "finish")
    assert rc == 3 and "REFUSED" in out
    assert not os.path.exists(fx.best + "/BEST_FIT_COMPLETE.json")


def test_finish_split_hash_missing_counts_as_different(fx):
    """A record without split_hash cannot be shown equal to A1's: must not report 'same'."""
    fx.retrained()
    f = glob.glob(fx.best + "/member_seed3/*_seed3.json")[0]
    d = json.load(open(f)); del d["split_hash"]; wj(f, d)
    f1 = glob.glob(fx.a1 + "/member_seed3/*_seed3.json")[0]
    d = json.load(open(f1)); del d["split_hash"]; wj(f1, d)
    rc, out, err = run(fx, "finish")
    assert rc == 0, out + err
    assert "split: same as A1" not in out


# =================================================================== exit codes / config
def test_exit_codes(fx):
    assert run(fx, "bogus")[0] == 2
    p = subprocess.run([sys.executable, SCRIPT], capture_output=True, text=True)
    assert p.returncode == 2
    p = subprocess.run([sys.executable, SCRIPT, "--wt-config", "/nonexistent.json", "profile"], capture_output=True, text=True)
    assert p.returncode == 3 and "REFUSED" in p.stdout
    rc, out, err = run(fx, "submit", "--seeds", "a,b")
    assert rc == 2
    rc, out, err = run(fx, "--help")
    assert rc in (0, 2)


def test_config_retrain_validation(fx):
    base = json.load(open(fx.cfg_path))
    def tryload(mut):
        c = copy.deepcopy(base); mut(c); wj(fx.cfg_path, c)
        return run(fx, "status")
    cases = [lambda c: c["retrain"].pop("env"), lambda c: c["retrain"].__setitem__("threads", 0),
             lambda c: c["retrain"].__setitem__("threads", True), lambda c: c["retrain"].__setitem__("device", "gpu"),
             lambda c: c["retrain"]["job"].pop("ngpus"), lambda c: c["retrain"].__setitem__("real_variant", "Q"),
             lambda c: c["retrain"].__setitem__("new_tag", "")]
    for m in cases:
        rc, out, err = tryload(m)
        assert rc == 3 and "REFUSED" in out, out
    # no retrain block: other commands of WC.load still fine, W5 refuses
    c = copy.deepcopy(base); del c["retrain"]; wj(fx.cfg_path, c)
    rc, out, err = run(fx, "profile")
    assert rc == 3 and "retrain" in out


def test_new_tag_with_path_chars(fx):
    """new_tag is joined into paths unchecked; '../x' must not be silently accepted as a tag (design probe)."""
    c = json.load(open(fx.cfg_path)); c["retrain"]["new_tag"] = "../evil"; wj(fx.cfg_path, c)
    rc, out, err = run(fx, "profile")
    print(rc, out)
    # record what happened (not asserted as pass/fail of the spec: the spec is silent)


# =================================================================== boundary W5 -> device_check.pbs (MODE=argv)
def test_device_check_pbs_reads_w5_argv_literally(fx):
    """Run the real device_check.pbs MODE=argv on an argv file written by `submit`, with a stub repo (activate_env.sh
    stub) and a fake `python`: the glob 'shard_*.npz' must reach the command literally and one argument per line."""
    q, log = fx.fake_qsub()
    rc, out, err = run(fx, "submit", "--seeds", "11", env={"PIPELINE_QSUB": q})
    assert rc == 0, out + err
    argv_file = fx.best + "/jobs/member_seed11.0.argv"
    repo = os.path.join(fx.root, "stubrepo")
    os.makedirs(repo + "/hpc/joint/stage3", exist_ok=True)
    os.makedirs(repo + "/hpc/pipeline/jobs", exist_ok=True)
    open(repo + "/hpc/joint/stage3/run_joint_arms.py", "w").write("")
    open(repo + "/hpc/pipeline/jobs/activate_env.sh", "w").write("pipeline_activate() { return 0; }\n")
    binp = os.path.join(fx.root, "bin"); os.makedirs(binp)
    with open(binp + "/python", "w") as fh:
        fh.write('#!/bin/bash\nprintf "ARG<%s>\\n" "$@"\n')
    os.chmod(binp + "/python", 0o755)
    # a directory with files matching the glob in the cwd must not expand it
    wd = fx.root + "/wd"; os.makedirs(wd); open(wd + "/shard_zz.npz", "w").write("")
    env = dict(os.environ, MODE="argv", ENV_NAME="myenv", REPO=repo, ARGV_FILE=argv_file, WORKDIR=wd,
               PATH=binp + ":" + os.environ["PATH"])
    p = subprocess.run(["bash", CHK + "/hpc/joint/stage3/jobs/device_check.pbs"], capture_output=True, text=True, env=env)
    assert p.returncode == 0, p.stdout + p.stderr
    args = [l[4:-1] for l in p.stdout.splitlines() if l.startswith("ARG<")]
    want = [l for l in open(argv_file).read().split("\n")[:-1]][1:]
    assert args == want
    assert p.stdout.strip().splitlines()[-1] == "DEVICE_CHECK EXIT: 0"
    assert any("shard_*.npz" in a for a in args)
    assert args[-2:] == ["--device", "cuda"]
