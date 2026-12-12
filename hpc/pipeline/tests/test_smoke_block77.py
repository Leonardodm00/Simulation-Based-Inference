#!/usr/bin/env python3
"""Smoke test for block 77 of specs/SPEC.md: a best fit on a given finalist
(`best_fit.finalist_from`, `searches[i].finalist_from`; D-267) and on a GPU
(`best_fit.device`, `best_fit.ngpus`, `best_fit.env`; D-270).

The sandbox: a copy of this checkout's hpc/ as `paths.sbi_dir`, in which
the bank's split tool (`tools/bank_split_hash.py`, torch) and the runner
(`joint/stage3/run_joint_arms.py`, torch) are replaced by stand-ins (the
split tool writes the identity of `stub_identity.json` beside it; the
runner writes a record `stub_seed<k>.json` holding its argv and a per-row
file `stub_seed<k>_perrow.npz`); the tuner (`npe_tune_joint.py argv`,
numpy), the ensemble tool (numpy, scipy), run_argv.pbs and
device_check.pbs are the real ones. S1-S6 are done by their artefacts of
record, as block 7's test makes them. Jobs go through the pipeline's fake
PBS (tests/fake_pbs); the sequencer is `pipeline.py run`.

Checks (specs/SPEC.md block 77, "Validation")
    test_t77a_given_finalist_config
        T77a: `best_fit.finalist_from` = a fixture finalist_config.json:
        the search stage done with no trial submitted (its status line
        `given finalist: <path>`, no folder under the tune root); the
        members' argv files carry the fixture's hyper-parameters, compared
        field by field with the tuner's own translation (build_argv) of the
        fixture's config; finalist_config.json and BEST_FIT_COMPLETE.json
        carry the path and the sha256; the identity passed to the tuner is
        this data set's (the stand-in's split hash)
    test_t77b_search_complete_shape
        T77b: the SEARCH_COMPLETE.json shape gives the same members (the
        same argv files, token by token); another shape is refused naming
        the file and the keys found; a missing file is refused before
        anything is written; a campaign the tuner does not know is refused
    test_t77c_finalist_followed
        T77c: the given file changed (another sha256): the old root moved
        aside whole, the members fitted again on the new configuration;
        the same file again: the root kept, the member records reused, no
        job
    test_t77d_gpu
        T77d: `device` "cuda", `ngpus` 1, `env` set: the qsub line names
        device_check.pbs, MODE=argv, ngpus=1, the environment; the argv
        carries `--device cuda` after the replicate flags and `--threads`
        = best_fit.ncpus; end to end under the fake PBS (device_check.pbs
        really runs the argv); a job of scheduler status 0 whose log ends
        `DEVICE_CHECK EXIT: 1` is a failed member, resubmitted within
        max_resubmits, then failed; the dry run prints the GPU line
    test_t77e_nothing_else_moved
        T77e: giulia.json, linddup.json, synth.json load unchanged (no
        default written into their data) and their dry-run output equals
        that of the code at b821b46 (git archive of that commit; skipped
        when the commit is not reachable); "cuda" with ngpus 0 and "cpu"
        with ngpus 1 are ConfigErrors (and a bad device, a relative
        finalist_from, ngpus without device); `searches[i].finalist_from`
        wins over `best_fit.finalist_from` for its search (null included)
    test_convergence    not a discretisation: skipped
    test_determinism    no randomness in the pipeline's part: skipped

Run
    python3 hpc/pipeline/tests/test_smoke_block77.py [check ...]
        About two minutes; names of checks run only those. Needs numpy
        and scipy (the tuner's `argv`, the ensemble tool) and git (T77e's
        reference); not torch. PIPELINE_SKIP_CONDA=1 is set by the test.
        Nothing touches davinci; no real GPU (device_check.pbs runs with no
        nvidia-smi and no torch: it prints so and runs the argv).

Pure ASCII, LF only.
"""

import copy
import glob
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import time
import traceback
import unittest

_HERE = os.path.dirname(os.path.abspath(__file__))
_PIPE = os.path.abspath(os.path.join(_HERE, ".."))
_REPO = os.path.abspath(os.path.join(_PIPE, "..", ".."))
_FAKE = os.path.join(_HERE, "fake_pbs")
for _p in (_PIPE, _HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)

os.environ["PIPELINE_SKIP_CONDA"] = "1"

import config as C                      # noqa: E402
import stages as S                      # noqa: E402
from stages import common as CM         # noqa: E402
from stages import runs as RU           # noqa: E402
from stages.best_fit import BestFitStage    # noqa: E402
from stages.search import SearchStage   # noqa: E402

PYTHON = sys.executable
GIULIA = os.path.join(_PIPE, "projects", "giulia", "giulia.json")
PROJECTS = (("giulia", os.path.join(_PIPE, "projects", "giulia", "giulia.json"), False),
            ("linddup", os.path.join(_PIPE, "projects", "linddup", "linddup.json"), False),
            ("synth", os.path.join(_PIPE, "projects", "synth", "synth.json"), True))
REFERENCE_COMMIT = "b821b46"

# the stand-in identity (tools/bank_split_hash.py's record); d_theta = the shape anchors'
IDENTITY = {"split_hash": "5" * 64, "contract_digest": "c" * 64, "n_train": 400, "n_sel": 50,
            "n_report": 50, "n_rows": 500, "n_shards": 2, "W": 128, "d_theta": 23,
            "latent_kind": None, "split_fracs": [0.8, 0.1, 0.1], "split_seed": 0}

STUB_SPLIT = r'''#!/usr/bin/env python3
"""Stand-in for tools/bank_split_hash.py (block 77's test): writes the
identity of stub_identity.json beside it to --out."""
import json, os, sys
a = sys.argv[1:]
out = a[a.index("--out") + 1]
rec = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "stub_identity.json")))
d = os.path.dirname(os.path.abspath(out))
if not os.path.isdir(d):
    os.makedirs(d)
json.dump(rec, open(out, "w"), indent=1, sort_keys=True)
print("SPLIT HASH OK (stand-in)")
'''

STUB_RUNNER = r'''#!/usr/bin/env python3
"""Stand-in for run_joint_arms.py (block 77's test): a member's record
stub_seed<k>.json (its argv) and per-row file stub_seed<k>_perrow.npz."""
import json, os, sys
import numpy as np
a = sys.argv[1:]
out = a[a.index("--out-dir") + 1]
seed = int(a[a.index("--seed") + 1])
if not os.path.isdir(out):
    os.makedirs(out)
n = 5
nll = 1.0 + 0.1 * seed + 0.01 * np.arange(n, dtype=np.float64)
np.savez(os.path.join(out, "stub_seed%d_perrow.npz" % seed), nll=nll,
         group=np.arange(n), theta=np.zeros((n, 2)))
rec = {"L": float(np.mean(nll)), "argv": a, "seed": seed}
tmp = os.path.join(out, "stub_seed%d.json.tmp" % seed)
json.dump(rec, open(tmp, "w"), indent=1, sort_keys=True)
os.replace(tmp, os.path.join(out, "stub_seed%d.json" % seed))
print("STUB RUNNER OK seed %d" % seed)
'''

_SHARED = {}


# --------------------------------------------------------------- helpers ---

def _tmp(tag="b77"):
    return tempfile.mkdtemp(prefix="pipeline_%s_" % tag)


def _sha(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def _tree(root):
    out = {}
    for d, _, files in os.walk(root):
        for f in files:
            p = os.path.join(d, f)
            out[os.path.relpath(p, root)] = _sha(p)
    return out


def _write(path, obj):
    d = os.path.dirname(path)
    if d and not os.path.isdir(d):
        os.makedirs(d)
    with open(path, "w") as fh:
        if isinstance(obj, str):
            fh.write(obj)
        else:
            json.dump(obj, fh, indent=1, sort_keys=True)


def _sbi():
    """One sandbox checkout for every check: hpc/ copied, the split tool and
    the runner replaced by the stand-ins."""
    if "sbi" in _SHARED:
        return _SHARED["sbi"]
    root = _tmp("b77_sbi")
    sbi = os.path.join(root, "sbi")
    shutil.copytree(os.path.join(_REPO, "hpc"), os.path.join(sbi, "hpc"),
                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "logs", "*.npz"))
    tools = os.path.join(sbi, "hpc", "pipeline", "tools")
    _write(os.path.join(tools, "bank_split_hash.py"), STUB_SPLIT)
    _write(os.path.join(tools, "stub_identity.json"), IDENTITY)
    _write(os.path.join(sbi, "hpc", "joint", "stage3", "run_joint_arms.py"), STUB_RUNNER)
    _SHARED["sbi"] = sbi
    _SHARED["sbi_root"] = root
    return sbi


def _base_data():
    with open(GIULIA, "rb") as fh:
        return C._strip_docs(json.loads(fh.read().decode("ascii")))


def _project(root, best_fit=None, searches=None):
    """A configuration of the giulia shape in `root`: S1-S6 done by their
    artefacts, the sandbox checkout, 2 members of 1 core, max_resubmits 1."""
    d = _base_data()
    d["dataset"] = "synth"
    for k in list(d["paths"]):
        d["paths"][k] = os.path.join(root, k)
    d["paths"]["sbi_dir"] = _sbi()
    d["real"]["cohort_config"] = os.path.join(root, "cohort.json")
    d["real"]["extract_root"] = os.path.join(root, "extracted")
    for k in ("sim_main", "out_root", "tools"):
        d["sim"][k] = os.path.join(root, k)
    d["search"]["shape_anchors"] = {"p": 23, "d_theta": 23, "embedding_dim": 8}
    d["search"]["space_overrides"] = {"depth_exponent": [3, 3], "width_multiplier": [1.5, 1.5],
                                      "embedding_size": [8, 8], "hidden_features": [24, 24],
                                      "num_transforms": [3, 3], "batch_size_npe": [16, 32],
                                      "head_pool_ops": [0, 1]}
    d["best_fit"].update({"split_seed": 1, "member_seeds": [1, 2], "passes": 1.0, "epochs": 2,
                          "patience_epochs": 10, "n_posterior_draws": 16, "ncpus": 1,
                          "mem": "4gb", "walltime": "00:10:00", "queue": "test",
                          "max_resubmits": 1})
    d["loader"] = {"buffer_shards": 2}
    d["driver"]["poll_seconds"] = 1
    if best_fit:
        d["best_fit"].update(best_fit)
    if searches is not None:
        d["searches"] = searches
        d["search"].pop("campaign", None)
        d["search"].pop("arm", None)
    path = os.path.join(root, "synth.json")
    _write(path, d)
    # S1-S6 done: their artefacts of record (as test_smoke_block7._synthetic_project)
    sim_dir = os.path.join(d["paths"]["banks_root"], "synth_sim")
    real_dir = os.path.join(d["paths"]["banks_root"], "synth_real")
    for p in (os.path.join(d["real"]["extract_root"], "cohort_manifest.json"),
              os.path.join(d["sim"]["out_root"], "REEXTRACTION_RECORD.json"),
              os.path.join(d["paths"]["sbix_dir"], d["freeze"]["out"]),
              os.path.join(d["paths"]["sbix_dir"], "export_windows", "synth", "bank_plan.json"),
              os.path.join(sim_dir, "BANK_RECORD.json")):
        _write(p, '{"synthetic": true}\n')
        _write(p + ".sha256", "%s  %s\n" % (_sha(p), os.path.basename(p)))
    rec = os.path.join(sim_dir, "BANK_RECORD.json")
    cert = os.path.join(sim_dir, "BANK_VERIFIED.json")
    _write(cert, {"certificate": "bank_verified", "record_sha256": _sha(rec)})
    _write(cert + ".sha256", "%s  %s\n" % (_sha(cert), os.path.basename(cert)))
    _write(os.path.join(real_dir, "shard_0000.npz"), "stand-in\n")
    _write(os.path.join(real_dir, "shard_0000.json"), {"stand_in": True})
    return path, d


def _env(spool):
    env = dict(os.environ)
    env["PATH"] = _FAKE + os.pathsep + env.get("PATH", "")
    env["FAKE_PBS_SPOOL"] = spool
    env["FAKE_PBS_DELAY"] = "0.2"
    env["PIPELINE_SKIP_CONDA"] = "1"
    env["OMP_NUM_THREADS"] = "1"
    env["PYTHONPATH"] = _PIPE + os.pathsep + env.get("PYTHONPATH", "")
    return env


def _run(root, cfg_path, extra, env, timeout=600, pipe=None):
    cmd = [PYTHON, os.path.join(pipe or _PIPE, "pipeline.py"), "run", "--config", cfg_path,
           "--poll-seconds", "0.5"] + list(extra)
    proc = subprocess.run(cmd, cwd=root, env=env, stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT, universal_newlines=True, timeout=timeout)
    return proc.returncode, proc.stdout


def _spool_jobs(spool):
    out = []
    for p in glob.glob(os.path.join(spool, "*.json")):
        if os.path.basename(p)[:-5].isdigit():
            with open(p) as fh:
                out.append(json.load(fh))
    return sorted(out, key=lambda r: r["num"])


def _tuner_module():
    stage4 = os.path.join(_sbi(), "hpc", "joint", "stage4")
    if stage4 not in sys.path:
        sys.path.insert(0, stage4)
    import joint_space as JS            # noqa: F401
    import npe_tune_joint as NT         # noqa: F401
    return JS, NT


def _fixture_config(d, which=0):
    """A canonical S-A1 configuration of the sandbox's space: the middle
    (which 0) or the low end (which 1) of each free axis."""
    JS, _NT = _tuner_module()
    s = d["search"]["shape_anchors"]
    spec = JS.default_joint_space(p=s["p"], embedding_dim=s["embedding_dim"], d_theta=s["d_theta"],
                                  n_train=IDENTITY["n_train"],
                                  overrides=d["search"]["space_overrides"])
    point = []
    for axis in JS.campaign("S-A1").free():
        r = list(spec.range_of(axis))
        if axis in JS._STR_AXES or axis in ("block_family", "head_fusion", "head_pool_ops",
                                            "batch_size_npe"):
            point.append(r[min(which, len(r) - 1)] if which else r[-1])
        elif which:
            point.append(r[0])
        elif axis in JS._INT_AXES or axis == "hidden_features":
            point.append(int((int(r[0]) + int(r[1])) // 2))
        else:
            point.append((float(r[0]) + float(r[1])) / 2.0)
    cfg = JS.config_from_point(point, "S-A1", spec)
    return dict((k, v) for k, v in cfg.items() if not k.startswith("_")), spec


def _translation(config, spec):
    """The tuner's own translation of a configuration: {flag: value} of the
    axes' flags, --arm, --lambda-dsn and --lambda-rep (first occurrence)."""
    JS, NT = _tuner_module()
    canon = JS.canonicalise_config(config, spec=spec)
    argv = NT.build_argv(canon, arm=NT.arm_for_config(canon), sim_shards="x", out_dir="y", seed=1,
                         spec_fixed=spec.fixed)
    return _axis_values(argv)


def _axis_values(argv):
    _JS, NT = _tuner_module()
    flags = list(NT.AXIS_TO_FLAG.values()) + ["--arm", "--lambda-dsn", "--lambda-rep",
                                              "--num-bins", "--strict-semihard"]
    out = {}
    for f in flags:
        if f in argv:
            out[f] = argv[argv.index(f) + 1]
    return out


def _fixture_files(root, d, which=0):
    """The two accepted shapes of one configuration: (finalist_config.json,
    SEARCH_COMPLETE.json, the config, the space)."""
    config, spec = _fixture_config(d, which)
    src = os.path.join(root, "given")
    fc = os.path.join(src, "finalist_config.json")
    _write(fc, {"trial_id": "T_given_%d" % which, "campaign": "S-A1", "nll_search": 1.25,
                "config": config, "search_complete": "/elsewhere/SEARCH_COMPLETE.json"})
    sc = os.path.join(src, "SEARCH_COMPLETE.json")
    _write(sc, {"finalist": {"trial_id": "T_given_%d" % which, "nll": 1.25, "config": config},
                "campaign": "S-A1", "identity": {"split_hash": "0" * 64}, "ended_by": "rounds"})
    return fc, sc, config, spec


class _Status(object):
    def __init__(self, finished, exit_status):
        self.finished = finished
        self.exit_status = exit_status
        self.walltime_s = 1
        self.state = "F" if finished else "R"
        self.exec_host = None


class _Rec(object):
    """A recorder for a stage driven by hand: submit records the line and
    the state's job, status answers from `done`."""

    def __init__(self, st):
        self.st = st
        self.lines = []
        self.logs = []
        self.done = {}
        self.n = 0

    def log(self, text):
        self.logs.append(str(text))

    def fits(self, ncpus):
        return True

    def submit(self, argv, role, log_path=None, **kw):
        self.n += 1
        job_id = "%d.rec" % self.n
        self.lines.append(list(argv))
        self.st["jobs"].append({"id": job_id, "role": role, "cmd": list(argv), "log": log_path,
                                "finished": False, "exit_status": None, "walltime_s": None})
        return job_id

    def status(self, job_id):
        if job_id in self.done:
            return _Status(True, self.done[job_id])
        return _Status(False, None)


def _new_st():
    return {"sub": {}, "jobs": [], "status": "running"}


def _argv_of(path):
    return CM.read_argv_file(path)


# ---------------------------------------------------------------- checks ---

def test_t77a_given_finalist_config():
    root = _tmp()
    try:
        fc, _sc, config, spec = _fixture_files(root, _fixture_data())
        path, d = _project(root, best_fit={"finalist_from": fc})
        spool = os.path.join(root, "spool")
        rc, out = _run(root, path, [], _env(spool))
        assert rc == 0 and "PIPELINE DONE" in out, out[-4000:]
        # the search: done with no trial, its line, no folder under the tune root
        assert "given finalist: %s" % fc in out, out[-3000:]
        assert not os.path.exists(d["paths"]["tune_root"]), sorted(_tree(d["paths"]["tune_root"]))
        jobs = _spool_jobs(spool)
        names = [j["name"] for j in jobs]
        assert names and all(n.startswith("bf_") for n in names), names
        assert len(names) == 2, names
        cfg = C.load_config(path)
        ok, why = SearchStage().is_done(cfg)
        assert ok and why == "given finalist: %s" % fc, (ok, why)
        rc2, out2 = _run(root, path, ["--dry-run"], _env(spool))
        assert rc2 == 0 and ("given finalist: %s" % fc) in out2, out2[-2000:]
        # the members' argv: the fixture's hyper-parameters, field by field
        best = os.path.join(d["paths"]["runs_root"], "synth_best")
        want = _translation(config, spec)
        assert len(want) >= 20, want
        for k in (1, 2):
            argv = _argv_of(os.path.join(best, "jobs", "member_seed%d.0.argv" % k))
            got = _axis_values(argv)
            diff = dict((f, (got.get(f), v)) for f, v in want.items() if got.get(f) != v)
            assert not diff, (k, diff)
            assert argv[argv.index("--seed") + 1] == str(k)
            rec = json.load(open(os.path.join(best, "member_seed%d" % k, "stub_seed%d.json" % k)))
            assert _axis_values(rec["argv"]) == got, k          # the runner got it
            assert "--device" not in argv, argv                 # cpu: no device flag
        # the tuner's identity was this data set's (the stand-in's split hash)
        log = open(os.path.join(best, "jobs", "login_node.log")).read()
        assert "--split-hash %s" % IDENTITY["split_hash"] in log or IDENTITY["split_hash"] in log
        fcj = json.load(open(os.path.join(best, "finalist_config.json")))
        h = _sha(fc)
        assert fcj["given_from"] == fc and fcj["given_sha256"] == h, fcj
        assert fcj["trial_id"] == "T_given_0" and fcj["campaign"] == "S-A1", fcj
        assert fcj["nll_search"] == 1.25 and fcj["config"] == config, fcj
        assert fcj["search_complete"] is None, fcj
        bf = json.load(open(os.path.join(best, "BEST_FIT_COMPLETE.json")))
        assert bf["finalist_given_from"] == fc and bf["finalist_given_sha256"] == h, bf
        assert bf["finalist"]["trial_id"] == "T_given_0", bf["finalist"]
        assert bf["finalist"]["identity"]["split_hash"] == IDENTITY["split_hash"]
        assert bf["ensemble"]["M"] == 2, bf["ensemble"]
        ok, why = BestFitStage().is_done(cfg)
        assert ok, why
        # the qsub line of a cpu member is run_argv.pbs's
        assert jobs[0]["script"].endswith(os.path.join("pipeline", "jobs", "run_argv.pbs")), jobs[0]
        assert not any("ngpus" in r for r in jobs[0]["resources"]), jobs[0]["resources"]
    finally:
        shutil.rmtree(root, ignore_errors=True)


def _project_overrides():
    return {"depth_exponent": [3, 3], "width_multiplier": [1.5, 1.5], "embedding_size": [8, 8],
            "hidden_features": [24, 24], "num_transforms": [3, 3], "batch_size_npe": [16, 32],
            "head_pool_ops": [0, 1]}


def _fixture_data():
    d0 = _base_data()
    d0["search"]["shape_anchors"] = {"p": 23, "d_theta": 23, "embedding_dim": 8}
    d0["search"]["space_overrides"] = _project_overrides()
    return d0


def _start_by_hand(cfg):
    """BestFitStage.start with the recorder: (stage, st, rec)."""
    stage = BestFitStage()
    st = _new_st()
    rec = _Rec(st)
    stage.start(cfg, st, rec)
    return stage, st, rec


def test_t77b_search_complete_shape():
    root = _tmp()
    try:
        fc, sc, _config, _spec = _fixture_files(root, _fixture_data())
        argvs = {}
        for name, given in (("fc", fc), ("sc", sc)):
            sub = os.path.join(root, name)
            os.makedirs(sub)
            path, d = _project(sub, best_fit={"finalist_from": given})
            cfg = C.load_config(path)
            _stage, st, rec = _start_by_hand(cfg)
            assert len(rec.lines) == 2, rec.lines
            best = os.path.join(d["paths"]["runs_root"], "synth_best")
            argvs[name] = [_argv_of(os.path.join(best, "jobs", "member_seed%d.0.argv" % k))
                           for k in (1, 2)]
            fcj = json.load(open(os.path.join(best, "finalist_config.json")))
            assert fcj["nll_search"] == 1.25 and fcj["given_sha256"] == _sha(given), fcj
        # the same members: token by token, the roots aside
        for a, b in zip(argvs["fc"], argvs["sc"]):
            a2 = [t.replace(os.path.join(root, "fc"), "<R>") for t in a]
            b2 = [t.replace(os.path.join(root, "sc"), "<R>") for t in b]
            assert a2 == b2, [(x, y) for x, y in zip(a2, b2) if x != y]

        # another shape: refused, the file and the keys named, nothing written
        bad = os.path.join(root, "given", "other.json")
        _write(bad, {"trial": "x", "settings": {}})
        missing = os.path.join(root, "given", "absent.json")
        unknown = os.path.join(root, "given", "unknown_campaign.json")
        _write(unknown, {"trial_id": "T9", "campaign": "S-A9", "config": {"lr": 0.001}})
        for label, given, words in (("shape", bad, ["has no accepted shape", bad,
                                                    "keys found: settings, trial"]),
                                    ("missing", missing, ["does not exist", missing]),
                                    ("campaign", unknown, ["S-A9", "does not know"])):
            sub = os.path.join(root, "refuse_" + label)
            os.makedirs(sub)
            path, d = _project(sub, best_fit={"finalist_from": given})
            cfg = C.load_config(path)
            before = (_tree(d["paths"]["runs_root"]) if os.path.isdir(d["paths"]["runs_root"])
                      else None)
            try:
                _start_by_hand(cfg)
                raise AssertionError("%s: the best fit started" % label)
            except RuntimeError as exc:
                text = str(exc)
            for w in words:
                assert w in text, (label, w, text)
            assert text.startswith("REFUSE"), text
            assert not os.path.exists(d["paths"]["runs_root"]) or \
                _tree(d["paths"]["runs_root"]) == before, label
            assert not os.path.exists(d["paths"]["tune_root"]), label
            if label != "campaign":
                ok, why = SearchStage().is_done(cfg)
                assert not ok and "REFUSE" in why and given in why, why
                try:
                    SearchStage().start(cfg, _new_st(), _Rec(_new_st()))
                    raise AssertionError("%s: the search started" % label)
                except RuntimeError as exc:
                    assert given in str(exc), str(exc)
                assert not os.path.exists(d["paths"]["tune_root"]), label
                # the sequencer stops on it, nothing submitted
                spool = os.path.join(sub, "spool")
                rc, out = _run(sub, path, [], _env(spool))
                assert rc != 0 and given in out and not _spool_jobs(spool), out[-2000:]
                assert not os.path.exists(d["paths"]["tune_root"]), label
                assert not os.path.exists(d["paths"]["runs_root"]), label
    finally:
        shutil.rmtree(root, ignore_errors=True)


def test_t77c_finalist_followed():
    root = _tmp()
    try:
        fc, _sc, config0, spec = _fixture_files(root, _fixture_data(), which=0)
        given = os.path.join(root, "the_given.json")
        shutil.copy2(fc, given)
        path, d = _project(root, best_fit={"finalist_from": given})
        spool = os.path.join(root, "spool")
        env = _env(spool)
        rc, out = _run(root, path, [], env)
        assert rc == 0 and "PIPELINE DONE" in out, out[-3000:]
        best = os.path.join(d["paths"]["runs_root"], "synth_best")
        tree0 = _tree(best)
        sha0 = _sha(given)
        n0 = len(_spool_jobs(spool))
        assert n0 == 2, n0

        # the same file: --retry best_fit keeps the root, no job
        rc, out = _run(root, path, ["--retry", "best_fit"], env)
        assert rc == 0 and "PIPELINE DONE" in out, out[-3000:]
        assert len(_spool_jobs(spool)) == n0, "a job was submitted for the same finalist"
        assert not glob.glob(best + ".set_aside*"), glob.glob(best + ".set_aside*")
        t1 = _tree(best)
        for rel in tree0:
            if "member_seed" in rel and not rel.startswith("jobs"):
                assert t1.get(rel) == tree0[rel], rel          # member records reused
        # by hand: the start on the same file reuses the records, submits nothing
        cfg = C.load_config(path)
        stage, st, rec = _start_by_hand(cfg)
        assert rec.lines == [], rec.lines
        assert any("already has a record" in x for x in rec.logs), rec.logs
        assert not glob.glob(best + ".set_aside*")

        # another file (another sha256): moved aside whole, fitted again
        fc1, _sc1, config1, _spec1 = _fixture_files(os.path.join(root, "second"),
                                                    _fixture_data(), which=1)
        assert config1 != config0
        shutil.copy2(fc1, given)
        sha1 = _sha(given)
        assert sha1 != sha0
        before = _tree(best)
        ok, why = BestFitStage().is_done(C.load_config(path))
        assert not ok and sha1 in why, why
        rc, out = _run(root, path, ["--retry", "best_fit"], env)
        assert rc == 0 and "PIPELINE DONE" in out, out[-3000:]
        asides = sorted(glob.glob(best + ".set_aside*"))
        assert asides == [best + ".set_aside1"], asides
        assert _tree(asides[0]) == before, "the old root changed when moved aside"
        assert "belongs to another finalist" in out, out[-3000:]
        jobs = _spool_jobs(spool)
        assert len(jobs) == n0 + 2, [j["name"] for j in jobs]
        bf = json.load(open(os.path.join(best, "BEST_FIT_COMPLETE.json")))
        assert bf["finalist_given_sha256"] == sha1, bf
        want = _translation(config1, spec)
        for k in (1, 2):
            got = _axis_values(_argv_of(os.path.join(best, "jobs", "member_seed%d.0.argv" % k)))
            assert got == dict((f, v) for f, v in want.items() if f in got) and \
                set(want) <= set(got), (k, got, want)
        ok, why = BestFitStage().is_done(C.load_config(path))
        assert ok, why
    finally:
        shutil.rmtree(root, ignore_errors=True)


def _gpu_bf(given, **extra):
    bf = {"finalist_from": given, "device": "cuda", "ngpus": 1, "env": "sbi_gpu"}
    bf.update(extra)
    return bf


def test_t77d_gpu():
    root = _tmp()
    try:
        fc, _sc, _config, _spec = _fixture_files(root, _fixture_data())
        # (1) end to end under the fake PBS: device_check.pbs runs the argv
        e2e = os.path.join(root, "e2e")
        os.makedirs(e2e)
        path, d = _project(e2e, best_fit=_gpu_bf(fc))
        spool = os.path.join(e2e, "spool")
        rc, out = _run(e2e, path, [], _env(spool))
        assert rc == 0 and "PIPELINE DONE" in out, out[-4000:]
        jobs = _spool_jobs(spool)
        assert len(jobs) == 2, [j["name"] for j in jobs]
        sbi = _sbi()
        for j in jobs:
            assert j["script"] == os.path.join(sbi, "hpc", "joint", "stage3", "jobs",
                                               "device_check.pbs"), j["script"]
            assert j["vars"]["MODE"] == "argv" and j["vars"]["ENV_NAME"] == "sbi_gpu", j["vars"]
            assert j["vars"]["REPO"] == sbi, j["vars"]
            assert j["vars"]["WORKDIR"] == os.path.join(sbi, "hpc", "joint", "stage4"), j["vars"]
            assert "select=1:ncpus=1:ngpus=1:mem=4gb" in j["resources"], j["resources"]
            assert "walltime=00:10:00" in j["resources"], j["resources"]
            assert j["queue"] == "test", j
            log = open(j["out"]).read()
            assert log.rstrip().splitlines()[-1] == "DEVICE_CHECK EXIT: 0", log[-1500:]
            assert "STUB RUNNER OK" in log, log[-1500:]
        best = os.path.join(d["paths"]["runs_root"], "synth_best")
        for k in (1, 2):
            argv = _argv_of(os.path.join(best, "jobs", "member_seed%d.0.argv" % k))
            i = argv.index("--device")
            assert argv[i + 1] == "cuda", argv
            # after the replicate flags (the tuner appends --runner-extra last)
            assert argv.index("--rep-group-key") < i and argv[-2:] == ["--device", "cuda"], argv
            assert argv[argv.index("--threads") + 1] == "1", argv
            rec = json.load(open(os.path.join(best, "member_seed%d" % k, "stub_seed%d.json" % k)))
            assert rec["argv"][-2:] == ["--device", "cuda"], rec["argv"]
            # (G4) best_fit.env sbi_gpu is not envs.train: the activated environment's python
            assert argv[0] == CM.E.python_in_env(), argv[:2]
        assert json.load(open(os.path.join(best, "BEST_FIT_COMPLETE.json")))["ensemble"]["M"] == 2

        # (2) the dry run prints the GPU line
        dry = os.path.join(root, "dry")
        os.makedirs(dry)
        path2, d2 = _project(dry, best_fit=_gpu_bf(fc, ncpus=8))
        rc, out = _run(dry, path2, ["--dry-run"], _env(os.path.join(dry, "spool")))
        assert rc == 0, out[-3000:]
        line = [x for x in out.splitlines() if "qsub -N bf_synth_s<k>" in x]
        assert len(line) == 1, out[-3000:]
        ln = line[0]
        for w in ("device_check.pbs", "MODE=argv", "ENV_NAME=sbi_gpu", "ngpus=1",
                  "select=1:ncpus=8:ngpus=1:mem=4gb", "REPO=%s" % sbi):
            assert w in ln, (w, ln)
        assert "run_argv.pbs" not in ln, ln
        assert "--device cuda" in out and "--threads 8" in out, out[-3000:]
        assert not os.path.exists(d2["paths"]["runs_root"]), "the dry run wrote"

        # (G4) the member's environment and argv[0]: envs.train (no env, or env equal to
        # it) keeps the tuner's argv file byte for byte; another env, on either device,
        # gets envs.python_in_env()
        g4 = os.path.join(root, "g4")
        os.makedirs(g4)
        argv0 = {}
        for label, bf in (("cuda_train", {"finalist_from": fc, "device": "cuda", "ngpus": 1}),
                          ("cpu_train_named", {"finalist_from": fc, "env": "sbi_env"}),
                          ("cpu_other", {"finalist_from": fc, "env": "sbi_other"})):
            sub = os.path.join(g4, label)
            os.makedirs(sub)
            pth, dd = _project(sub, best_fit=bf)
            assert dd["envs"]["train"] == "sbi_env", dd["envs"]
            _start_by_hand(C.load_config(pth))
            af = os.path.join(dd["paths"]["runs_root"], "synth_best", "jobs", "member_seed1.0.argv")
            argv0[label] = (_argv_of(af), open(af, "rb").read())
        tuner_python = subprocess.check_output(
            [CM.E.python_in_env(), "-c", "import sys; print(sys.executable)"],
            universal_newlines=True).strip()
        for label in ("cuda_train", "cpu_train_named"):
            a, raw = argv0[label]
            # the tuner's own argv file, untouched: its interpreter first, its format
            assert a[0] == tuner_python, (label, a[:2], tuner_python)
            assert raw.decode("ascii") == "\n".join(a) + "\n", label
        assert argv0["cpu_other"][0][0] == CM.E.python_in_env(), argv0["cpu_other"][0][:2]
        a_o = [t.replace(os.path.join(g4, "cpu_other"), "<R>") for t in argv0["cpu_other"][0]]
        a_t = [t.replace(os.path.join(g4, "cpu_train_named"), "<R>")
               for t in argv0["cpu_train_named"][0]]
        assert a_o[1:] == a_t[1:] and a_o[0] != a_t[0], [(x, y) for x, y in zip(a_o, a_t) if x != y]

        # (3) scheduler status 0 with `DEVICE_CHECK EXIT: 1`: a failed member, resubmitted
        # within max_resubmits (1), then failed
        unit = os.path.join(root, "unit")
        os.makedirs(unit)
        path3, d3 = _project(unit, best_fit=_gpu_bf(fc))
        cfg = C.load_config(path3)
        stage, st, rec = _start_by_hand(cfg)
        assert len(rec.lines) == 2 and all(l[-1].endswith("device_check.pbs") for l in rec.lines)

        def end_jobs(last_line, status=0):
            for job in st["jobs"]:
                if job["finished"] or job["id"] in rec.done:
                    continue
                _write(job["log"], "host             : gpu07\nDEVICE_CHECK EXIT: 0\n...\n%s\n"
                       % last_line)
                rec.done[job["id"]] = status

        # seed 2's record exists (its job did fine); seed 1's job printed exit 1
        best3 = os.path.join(d3["paths"]["runs_root"], "synth_best")
        m2 = os.path.join(best3, "member_seed2")
        os.makedirs(m2)
        subprocess.check_call([PYTHON, os.path.join(_sbi(), "hpc", "joint", "stage3",
                                                    "run_joint_arms.py"), "--out-dir", m2,
                               "--seed", "2"], stdout=subprocess.DEVNULL)
        end_jobs("DEVICE_CHECK EXIT: 1")
        r = stage.poll(cfg, st, rec)
        m = st["sub"]["members"]
        assert r == "running", r
        assert m["1"]["resubmits"] == 1 and m["1"]["status"] == "running", m["1"]
        assert m["2"]["status"] == "ok", m["2"]
        assert len(rec.lines) == 3 and rec.lines[-1][-1].endswith("device_check.pbs")
        assert "--resume" in _argv_of(m["1"]["argv_file"])
        j1 = [j for j in st["jobs"] if j["id"] == m["1"]["jobs"][0]][0]
        assert j1["exit_status"] == 1 and j1["device_check_exit"] == 1, j1
        assert any("ended without a record" in x and "exit 1" in x for x in rec.logs), rec.logs
        end_jobs("DEVICE_CHECK EXIT: 1")
        r = stage.poll(cfg, st, rec)
        assert r == "finished" and st["sub"]["phase"] == "failed", (r, st["sub"].get("phase"))
        assert m["1"]["status"] == "failed" and len(rec.lines) == 3, m["1"]
        assert "member seed 1" in st["sub"]["fail"], st["sub"]["fail"]

        # (4) the line is read only on device_check jobs with scheduler status 0
        job = {"cmd": ["qsub", "x", "/a/run_argv.pbs"], "exit_status": 0,
               "log": os.path.join(unit, "l.log")}
        _write(job["log"], "DEVICE_CHECK EXIT: 3\n")
        stage._device_check_status(job)
        assert job["exit_status"] == 0 and "device_check_exit" not in job, job
        job["cmd"][-1] = "/a/device_check.pbs"
        job["exit_status"] = 7
        stage._device_check_status(job)
        assert job["exit_status"] == 7, job
        job["exit_status"] = 0
        stage._device_check_status(job)
        assert job["exit_status"] == 3 and job["device_check_exit"] == 3, job
        assert CM.host_of_log("host             : gpu07\nx\n") == "gpu07"
        assert CM.node_fault(None, "DEVICE_CHECK EXIT: 135\n") is not None
        assert CM.device_check_exit("a\nDEVICE_CHECK EXIT: 0\n") == 0
        assert CM.device_check_exit("no line\n") is None
    finally:
        shutil.rmtree(root, ignore_errors=True)


def _archive(commit, dest):
    """`git archive <commit> hpc` into dest; False when it cannot be done."""
    try:
        p1 = subprocess.Popen(["git", "-C", _REPO, "archive", commit, "hpc/pipeline"],
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        p2 = subprocess.Popen(["tar", "-x", "-C", dest], stdin=p1.stdout,
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        p1.stdout.close()
        rc2 = p2.wait()
        rc1 = p1.wait()
    except OSError:
        return False
    return rc1 == 0 and rc2 == 0 and os.path.isfile(os.path.join(dest, "hpc", "pipeline",
                                                                  "pipeline.py"))


def _strip_times(text):
    out = []
    for line in text.splitlines():
        # `YYYY-MM-DD HH:MM:SS ` of the log lines
        if len(line) >= 20 and line[4] == "-" and line[13] == ":" and line[19] == " ":
            line = line[20:]
        out.append(line)
    return out


def test_t77e_nothing_else_moved():
    # 1. the committed configurations load unchanged: no default is written into the data
    for name, path, synth in PROJECTS:
        cfg = C.load_config(path, synthetic_ok=synth)
        with open(path, "rb") as fh:
            raw = C._strip_docs(json.loads(fh.read().decode("ascii")))
        assert cfg.data == raw, name
        assert "finalist_from" not in cfg.data["best_fit"] and "device" not in cfg.data["best_fit"]
        assert C.given_finalist(cfg) is None, name
        assert C.best_fit_device(cfg) == ("cpu", 0, cfg.data["envs"]["train"]), name

    # 2. the ConfigErrors
    base = _base_data()

    def problems(bf=None, searches=None, data=None):
        d = copy.deepcopy(data or base)
        if bf:
            d["best_fit"].update(bf)
        if searches is not None:
            d["searches"] = searches
            d["search"].pop("campaign", None)
            d["search"].pop("arm", None)
        return C.validate(d)

    assert problems() == []
    p = problems({"device": "cuda", "ngpus": 0})
    assert any(x.startswith("best_fit.ngpus:") and "cuda" in x for x in p), p
    p = problems({"device": "cpu", "ngpus": 1})
    assert any(x.startswith("best_fit.ngpus:") and "cpu" in x for x in p), p
    p = problems({"ngpus": 1})                          # the device's default is cpu
    assert any(x.startswith("best_fit.ngpus:") for x in p), p
    p = problems({"device": "gpu"})
    assert any(x.startswith("best_fit.device:") for x in p), p
    p = problems({"finalist_from": "relative/finalist_config.json"})
    assert any(x.startswith("best_fit.finalist_from:") for x in p), p
    p = problems({"env": ""})
    assert any(x.startswith("best_fit.env:") for x in p), p
    p = problems({"nonsense": 1})
    assert any(x.startswith("best_fit.nonsense: unknown key") for x in p), p
    assert problems({"device": "cuda", "ngpus": 2, "env": "sbi_gpu",
                     "finalist_from": "/x/finalist_config.json"}) == []
    assert problems({"device": "cpu", "ngpus": 0, "env": None, "finalist_from": None}) == []
    qs = [{"name": "A1", "campaign": "S-A1", "max_cores": None, "finalist_from": "/g/a.json"},
          {"name": "A2", "campaign": "S-A2-only", "max_cores": None, "finalist_from": None},
          {"name": "A5", "campaign": "S-A5-only", "max_cores": None}]
    assert problems(searches=qs) == [], problems(searches=qs)
    bad = copy.deepcopy(qs)
    bad[0]["finalist_from"] = "rel.json"
    p = problems(searches=bad)
    assert any(x.startswith("searches:") and "A1: finalist_from" in x for x in p), p
    bad = copy.deepcopy(qs)
    bad[0]["other"] = 1
    p = problems(searches=bad)
    assert any("unknown ['other']" in x for x in p), p

    # 3. searches[i].finalist_from wins over best_fit.finalist_from for its search
    root = _tmp()
    try:
        path, _d = _project(root, best_fit={"finalist_from": "/g/best_fit.json"}, searches=qs)
        cfg = C.load_config(path)
        views = dict(RU.search_views(cfg))
        assert C.given_finalist(views["A1"]) == "/g/a.json"
        assert C.given_finalist(views["A2"]) is None          # null: that search runs
        assert C.given_finalist(views["A5"]) == "/g/best_fit.json"
        kinds = dict((n, S.artefact_of("search", v)) for n, v in views.items())
        assert kinds["A1"][0] == "given:/g/a.json", kinds
        assert kinds["A2"][0] == "file", kinds
        # the path stays the search's own SEARCH_COMPLETE.json (purge_outputs reads it)
        assert kinds["A1"][1] == os.path.join(views["A1"].data["paths"]["tune_root"], "S-A1",
                                              "SEARCH_COMPLETE.json"), kinds
        graph = dict((s.name, s) for s in S.default_graph(cfg))
        ok, why = graph["search_A1"].is_done(cfg)
        assert not ok and "/g/a.json" in why and "does not exist" in why, why
        assert BestFitStage()._given(views["A5"]) == "/g/best_fit.json"
    finally:
        shutil.rmtree(root, ignore_errors=True)

    # 4. the dry runs of the committed configurations equal the code at b821b46
    ref = _tmp("b77_ref")
    try:
        if not _archive(REFERENCE_COMMIT, ref):
            raise unittest.SkipTest("git archive %s failed (no git or the commit is not "
                                    "reachable): the dry-run comparison was not made"
                                    % REFERENCE_COMMIT)
        env = dict(os.environ)
        env.pop("PIPELINE_SKIP_CONDA", None)
        for name, path, _synth in PROJECTS:
            outs = []
            for pipe in (os.path.join(ref, "hpc", "pipeline"), _PIPE):
                e = dict(env)
                e["PYTHONPATH"] = pipe
                proc = subprocess.run([PYTHON, os.path.join(pipe, "pipeline.py"), "run", "--config",
                                       path, "--dry-run"], cwd=ref, env=e, stdout=subprocess.PIPE,
                                      stderr=subprocess.STDOUT, universal_newlines=True,
                                      timeout=300)
                outs.append((proc.returncode, _strip_times(proc.stdout)))
            assert outs[0][0] == outs[1][0] == 0, (name, outs[0][0], outs[1][0])
            assert len(outs[0][1]) > 20, (name, outs[0][1][:5])
            diff = [(a, b) for a, b in zip(outs[0][1], outs[1][1]) if a != b]
            assert len(outs[0][1]) == len(outs[1][1]) and not diff, (name, diff[:3])
    finally:
        shutil.rmtree(ref, ignore_errors=True)


# -------------------------------------------------- amendment 2 (D-273) ---

def test_t77f_best_fit_waits_for_the_banks():
    """T77f (F1'): S5 not done (its test job still running): the search of a
    given finalist is `waiting: given finalist: <path>`, no best-fit member is
    submitted (the final check's test_best_fit_waits_for_the_banks, copied)."""
    root = _tmp()
    try:
        fc, _sc, _c, _s = _fixture_files(root, _fixture_data())
        path, d = _project(root, best_fit={"finalist_from": fc})
        sim_dir = os.path.join(d["paths"]["banks_root"], "synth_sim")
        shutil.rmtree(sim_dir)                     # S5 not done
        ew = os.path.join(d["paths"]["sbix_dir"], "export_windows")
        plan = os.path.join(ew, "synth", "bank_plan.json")
        _write(plan, {"tasks": [{"n_iters": 1}]})
        _write(plan + ".sha256", "%s  bank_plan.json\n" % _sha(plan))
        sleeper = os.path.join(root, "sleep.sh")
        _write(sleeper, "#!/bin/bash\nsleep 20\n")
        _write(os.path.join(ew, "launch_bank.sh"),
               'NCPUS="${NCPUS:-1}"\nGATE_NCPUS="${GATE_NCPUS:-1}"\n'
               'if [ "$1" = test ]; then id=$(qsub -N banktest -l select=1:ncpus=1 -o %s '
               '%s); echo "job : $id"; fi\n' % (os.path.join(root, "bt.log"), sleeper))
        spool = os.path.join(root, "spool")
        rc, out = _run(root, path, ["--max-ticks", "3"], _env(spool), timeout=300)
        names = [j["name"] for j in _spool_jobs(spool)]
        assert "banktest" in names, out[-3000:]
        assert not os.path.isfile(os.path.join(sim_dir, "BANK_RECORD.json"))
        bf = [n for n in names if n.startswith("bf_")]
        assert not bf, ("best-fit members submitted while sim_bank runs: %s\n%s"
                        % (bf, out[-2500:]))
        assert "search: skipped" not in out, out[-2500:]
        cfg = C.load_config(path)
        ok, why = SearchStage().is_done(cfg)
        assert not ok and why.startswith("waiting: given finalist: %s" % fc), why
        assert "sim_bank" in why and "real_bank" not in why, why
        assert not os.path.exists(d["paths"]["tune_root"])
        assert not os.path.exists(d["paths"]["runs_root"])
        # the status table shows the line
        e = _env(spool)
        proc = subprocess.run([PYTHON, os.path.join(_PIPE, "pipeline.py"), "status", "--config",
                               path], cwd=root, env=e, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, universal_newlines=True, timeout=120)
        assert "waiting: given finalist: %s" % fc in proc.stdout, proc.stdout[-2000:]
        # the bank of record again: the search is done by its file
        _project(os.path.join(root, "again"))
        if os.path.isdir(sim_dir):
            shutil.rmtree(sim_dir)
        shutil.copytree(os.path.join(root, "again", "banks_root", "synth_sim"), sim_dir)
        ok, why = SearchStage().is_done(cfg)
        # the copied record certifies itself (BANK_VERIFIED names its sha256)
        assert ok and why == "given finalist: %s" % fc, why
    finally:
        shutil.rmtree(root, ignore_errors=True)


def test_t77g_campaign_equality():
    """T77g (F2'): a source of campaign S-A1 given to a search of campaign
    S-A2-only is refused by the search and by the best fit, both campaigns
    named, nothing written; the same file given to an S-A1 search is fitted."""
    root = _tmp()
    try:
        fc, _sc, _c, _s = _fixture_files(root, _fixture_data())
        searches = [{"name": "A1", "campaign": "S-A1", "max_cores": None, "finalist_from": fc},
                    {"name": "A2", "campaign": "S-A2-only", "max_cores": None,
                     "finalist_from": fc}]
        path, d = _project(root, searches=searches)
        cfg = C.load_config(path)
        graph = dict((s_.name, s_) for s_ in S.default_graph(cfg))
        ok, why = graph["search_A2"].is_done(cfg)
        assert not ok and "S-A1" in why and "S-A2-only" in why and "REFUSE" in why, why
        ok, why = graph["search_A1"].is_done(cfg)
        assert ok and why == "given finalist: %s" % fc, why
        try:
            graph["search_A2"].start(cfg, _new_st(), _Rec(_new_st()))
            raise AssertionError("the search of another campaign started")
        except RuntimeError as exc:
            assert "S-A1" in str(exc) and "S-A2-only" in str(exc), str(exc)
        _RS, RB, _RA = RU.stage_classes()
        st = _new_st()
        rec = _Rec(st)
        try:
            RB(searches[1]).start(cfg, st, rec)
            raise AssertionError("the best fit of another campaign started")
        except RuntimeError as exc:
            text = str(exc)
        assert text.startswith("REFUSE") and "S-A1" in text and "S-A2-only" in text, text
        assert rec.lines == [] and not os.path.exists(d["paths"]["runs_root"])
        st = _new_st()
        rec = _Rec(st)
        RB(searches[0]).start(cfg, st, rec)
        assert len(rec.lines) == 2, rec.lines
        # the sequencer stops on the refusal; search_A1 and its best fit run
        spool = os.path.join(root, "spool")
        rc, out = _run(root, path, [], _env(spool))
        assert rc != 0 and "S-A2-only" in out, out[-2500:]
        assert not os.path.exists(os.path.join(d["paths"]["runs_root"], "A2"))
        assert not os.path.exists(d["paths"]["tune_root"])
    finally:
        shutil.rmtree(root, ignore_errors=True)


def test_t77h_given_file_inside_own_root():
    """T77h (F5): a given file inside the best fit's own root (its own
    finalist_config.json) is refused before anything is moved; the root
    untouched (the final check's test, copied, with the tree compared)."""
    root = _tmp()
    try:
        fc, _sc, _c, _s = _fixture_files(root, _fixture_data())
        path, d = _project(root, best_fit={"finalist_from": fc})
        env = _env(os.path.join(root, "spool"))
        rc, out = _run(root, path, [], env)
        assert rc == 0, out[-2000:]
        best = os.path.join(d["paths"]["runs_root"], "synth_best")
        own = os.path.join(best, "finalist_config.json")
        before = _tree(best)
        path2, _d2 = _project(root, best_fit={"finalist_from": own})
        rc, out = _run(root, path2, ["--accept-config-change", "--retry", "best_fit"], env)
        assert os.path.isfile(own), ("the given file was moved aside by the start: %s"
                                     % out.splitlines()[-2:])
        assert rc != 0 and "lies inside this best fit's own root" in out, out[-2000:]
        assert not glob.glob(best + ".set_aside*"), glob.glob(best + ".set_aside*")
        assert _tree(best) == before
        cfg = C.load_config(path2)
        try:
            _start_by_hand(cfg)
            raise AssertionError("started")
        except RuntimeError as exc:
            assert "own root" in str(exc), str(exc)
        assert _tree(best) == before and not glob.glob(best + ".set_aside*")
        ok, why = BestFitStage().is_done(cfg)
        assert not ok and "own root" in why, why
    finally:
        shutil.rmtree(root, ignore_errors=True)


def test_t77i_synthetic_refused():
    """T77i (F6): a synthetic configuration with best_fit.finalist_from is a
    ConfigError (so the synthetic evaluation's search summary never meets a
    search without rounds: the final check's S4); searches[i].finalist_from
    is not a key of synthetic.searches; without the key it loads."""
    root = _tmp()
    try:
        with open(PROJECTS[2][1], "rb") as fh:
            d = C._strip_docs(json.loads(fh.read().decode("ascii")))
        assert C.validate(copy.deepcopy(d)) == []
        g = os.path.join(root, "given.json")
        _write(g, {"trial_id": "T", "campaign": "S-A1", "config": {"a": 1}})
        d1 = copy.deepcopy(d)
        d1["best_fit"]["finalist_from"] = g
        p1 = os.path.join(root, "s1.json")
        _write(p1, d1)
        try:
            C.load_config(p1, synthetic_ok=True)
            raise AssertionError("a synthetic configuration with a given finalist loaded")
        except C.ConfigError as exc:
            text = str(exc)
        assert "best_fit.finalist_from" in text and "synthetic" in text, text
        d2 = copy.deepcopy(d)
        d2["synthetic"]["searches"][0]["finalist_from"] = g
        p = C.validate(d2)
        assert any(x.startswith("synthetic.searches:") and "finalist_from" in x for x in p), p
        d3 = copy.deepcopy(d)
        d3["best_fit"]["finalist_from"] = None
        assert C.validate(d3) == [], C.validate(d3)
        d4 = copy.deepcopy(d)
        d4["best_fit"].update({"device": "cuda", "ngpus": 1})
        assert C.validate(d4) == [], C.validate(d4)
    finally:
        shutil.rmtree(root, ignore_errors=True)


def test_convergence():
    raise unittest.SkipTest("not a discretisation: the block is control flow over files and jobs")


def test_determinism():
    raise unittest.SkipTest("no randomness in the pipeline's part (sec. 4)")


def main(argv=None):
    names = list(argv if argv is not None else sys.argv[1:])
    checks = [(n, o) for n, o in globals().items() if n.startswith("test_") and callable(o)]
    if names:
        checks = [(n, o) for n, o in checks if n in names]
    print("== %s" % os.path.basename(__file__))
    print("python %s | %s" % (platform.python_version(), platform.platform()))
    results = []
    try:
        for name, func in checks:
            t0 = time.time()
            try:
                func()
                status, detail = "PASS", ""
            except unittest.SkipTest as exc:
                status, detail = "SKIP", str(exc)
            except NotImplementedError as exc:
                status, detail = "TODO", str(exc)
            except AssertionError as exc:
                status, detail = "FAIL", str(exc) or traceback.format_exc()
            except Exception:
                status, detail = "ERROR", traceback.format_exc()
            results.append((name, status, time.time() - t0, detail))
    finally:
        if _SHARED.get("sbi_root"):
            shutil.rmtree(_SHARED["sbi_root"], ignore_errors=True)
    width = max([len(r[0]) for r in results] + [4])
    for name, status, sec, detail in results:
        head = (detail.strip().splitlines() or [""])[0]
        print(("%-5s  %-*s  %8.3fs  %s" % (status, width, name, sec, head[:200])).rstrip())
    for name, status, _, detail in results:
        if status in ("FAIL", "ERROR"):
            print("\n---- %s: %s\n%s" % (status, name, detail.strip()[-6000:]))
    counts = dict((s, sum(1 for r in results if r[1] == s))
                  for s in ("PASS", "FAIL", "ERROR", "TODO", "SKIP"))
    print("\n-- " + ", ".join("%d %s" % (counts[s], s.lower())
                              for s in ("PASS", "FAIL", "ERROR", "TODO", "SKIP")))
    return 1 if counts["FAIL"] + counts["ERROR"] + counts["TODO"] else 0


if __name__ == "__main__":
    sys.exit(main())
