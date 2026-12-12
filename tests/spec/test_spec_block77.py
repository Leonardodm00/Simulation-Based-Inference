#!/usr/bin/env python3
"""Spec-derived tests for block 77 of specs/SPEC.md (a best fit on a given
finalist, and on a GPU; amendment 1, (G4)), written by the independent
integration tester of 2026-12-12 from the SPEC text, not from the code.

Fixtures (the sandbox checkout with the stand-in split tool and runner, the
giulia-shaped project with S1-S6 done by their artefacts, the fixture
finalist files) are taken from hpc/pipeline/tests/test_smoke_block77.py:
they build inputs, never expected values. Expected values are written here
from the SPEC (or computed with hashlib / by hand).

Run:  python3 -m pytest -q tests/spec/test_spec_block77.py
Needs numpy and scipy (the tuner's `argv`, the ensemble tool); no torch,
no sbi, no GPU, no qsub (the pipeline's fake PBS). Everything is written
under a fresh temporary folder ($B77_TMP or the system's).

Pure ASCII, LF only.
"""

import ast
import copy
import glob
import hashlib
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
from stages import common as CM             # noqa: E402
from stages import runs as RU               # noqa: E402
from stages.search import SearchStage       # noqa: E402
from stages.best_fit import BestFitStage    # noqa: E402
import test_smoke_block77 as F              # noqa: E402  (fixtures only)

BASE = "b821b46"
# envs.python_in_env() under PIPELINE_SKIP_CONDA=1 (the tests): "python3"; on davinci "python"
PY_IN_ENV = os.environ.get("PIPELINE_PYTHON", "python3")
TMP_PARENT = os.environ.get("B77_TMP") or None


def _tmp(tag):
    return tempfile.mkdtemp(prefix="spec77_%s_" % tag, dir=TMP_PARENT)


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


def _raw(path):
    with open(path, "rb") as fh:
        return json.loads(fh.read().decode("ascii"))


def _load_cfg(d, root):
    p = os.path.join(root, "cfg_%d.json" % len(os.listdir(root)))
    F._write(p, d)
    return C.load_config(p, synthetic_ok=C.is_synthetic(d))


def _giulia():
    return C._strip_docs(_raw(os.path.join(PIPE, "projects", "giulia", "giulia.json")))


def _linddup():
    return C._strip_docs(_raw(os.path.join(PIPE, "projects", "linddup", "linddup.json")))


def _synth():
    return C._strip_docs(_raw(os.path.join(PIPE, "projects", "synth", "synth.json")))


def _expect_error(d, root, *words):
    p = os.path.join(root, "bad_%d.json" % len(os.listdir(root)))
    F._write(p, d)
    with pytest.raises(C.ConfigError) as ei:
        C.load_config(p, synthetic_ok=C.is_synthetic(d))
    text = str(ei.value)
    for w in words:
        assert w in text, (w, text)
    return text


# ----------------------------------------------------------- the keys ---

def test_shipped_configs_load_and_carry_no_default():
    """'Without the new keys nothing changes': the three shipped configurations
    load; no optional key is written into their data."""
    for tag, syn in (("giulia", False), ("linddup", False), ("synth", True)):
        path = os.path.join(PIPE, "projects", tag, tag + ".json")
        cfg = C.load_config(path, synthetic_ok=syn)
        raw = C._strip_docs(_raw(path))
        assert cfg.data == raw, tag
        for k in ("finalist_from", "device", "ngpus", "env"):
            assert k not in cfg.data["best_fit"], (tag, k)
        assert C.given_finalist(cfg) is None
        assert C.best_fit_device(cfg) == ("cpu", 0, raw["envs"]["train"])


@pytest.mark.parametrize("label,patch,words", [
    ("cuda_ngpus0", {"device": "cuda", "ngpus": 0}, ["best_fit.ngpus"]),
    ("cuda_no_ngpus", {"device": "cuda"}, ["best_fit.ngpus"]),
    ("cpu_ngpus1", {"device": "cpu", "ngpus": 1}, ["best_fit.ngpus"]),
    ("default_device_ngpus1", {"ngpus": 1}, ["best_fit.ngpus"]),
    ("bad_device", {"device": "gpu", "ngpus": 1}, ["best_fit.device"]),
    ("ngpus_negative", {"device": "cpu", "ngpus": -1}, ["best_fit.ngpus"]),
    ("ngpus_string", {"device": "cuda", "ngpus": "1"}, ["best_fit.ngpus"]),
    ("ngpus_float", {"device": "cuda", "ngpus": 1.5}, ["best_fit.ngpus"]),
    ("ngpus_bool", {"device": "cuda", "ngpus": True}, ["best_fit.ngpus"]),
    ("env_empty", {"env": ""}, ["best_fit.env"]),
    ("env_number", {"env": 3}, ["best_fit.env"]),
    ("finalist_relative", {"finalist_from": "given/finalist_config.json"},
     ["best_fit.finalist_from"]),
    ("finalist_number", {"finalist_from": 7}, ["best_fit.finalist_from"]),
])
def test_refusals_of_the_keys(label, patch, words):
    root = _tmp("cfg")
    try:
        d = _giulia()
        d["best_fit"].update(patch)
        _expect_error(d, root, *words)
    finally:
        shutil.rmtree(root, ignore_errors=True)


@pytest.mark.parametrize("patch,want", [
    ({"device": "cuda", "ngpus": 1}, ("cuda", 1, "sbi_env")),
    ({"device": "cuda", "ngpus": 4, "env": "sbi_gpu"}, ("cuda", 4, "sbi_gpu")),
    ({"device": "cpu", "ngpus": 0, "env": None}, ("cpu", 0, "sbi_env")),
    ({"env": "sbi_other"}, ("cpu", 0, "sbi_other")),
    ({"finalist_from": None}, ("cpu", 0, "sbi_env")),
])
def test_accepted_values(patch, want):
    root = _tmp("cfg")
    try:
        d = _giulia()
        assert d["envs"]["train"] == "sbi_env"
        d["best_fit"].update(patch)
        cfg = _load_cfg(d, root)
        assert C.best_fit_device(cfg) == want
        assert C.given_finalist(cfg) is None
    finally:
        shutil.rmtree(root, ignore_errors=True)


def test_searches_entry_key_wins_and_is_checked():
    """searches[i].finalist_from wins over best_fit.finalist_from for that
    search (null included); a relative one and an unknown key are refused."""
    root = _tmp("cfg")
    try:
        d = _linddup()
        assert isinstance(d["searches"], list) and len(d["searches"]) >= 3
        d["best_fit"]["finalist_from"] = "/x/global.json"
        d["searches"][0]["finalist_from"] = "/x/a1.json"
        d["searches"][1]["finalist_from"] = None
        cfg = _load_cfg(d, root)
        views = dict(RU.search_views(cfg))
        names = [q["name"] for q in d["searches"]]
        assert C.given_finalist(views[names[0]]) == "/x/a1.json"
        assert C.given_finalist(views[names[1]]) is None
        assert C.given_finalist(views[names[2]]) == "/x/global.json"
        bad = copy.deepcopy(d)
        bad["searches"][0]["finalist_from"] = "rel.json"
        _expect_error(bad, root, names[0])
        bad = copy.deepcopy(d)
        bad["searches"][0]["finalist_frm"] = "/x/y.json"
        _expect_error(bad, root, "finalist_frm")
    finally:
        shutil.rmtree(root, ignore_errors=True)


def test_synthetic_alt_best_fit_with_given_refused():
    """As built (SPEC status line): a synthetic configuration with a given
    finalist and an alt_best_fit search is a ConfigError."""
    root = _tmp("cfg")
    try:
        d = _synth()
        qs = d["synthetic"]["searches"]
        qs[1]["campaign"] = sorted(C.ALT_ARMS)[0]      # a campaign with an other arm
        qs[1]["alt_best_fit"] = True
        _load_cfg(copy.deepcopy(d), root)          # loads without the given finalist
        d["best_fit"]["finalist_from"] = "/x/given.json"
        _expect_error(d, root, "alt_best_fit")
    finally:
        shutil.rmtree(root, ignore_errors=True)


# ---------------------------------------------------- the given file ---

def test_read_given_shapes_by_hand():
    root = _tmp("shape")
    try:
        cfgobj = {"lr": 0.001, "depth_exponent": 3}
        fc = os.path.join(root, "finalist_config.json")
        F._write(fc, {"trial_id": "T1", "campaign": "S-A1", "nll_search": 2.5,
                      "config": cfgobj, "search_complete": "/elsewhere"})
        sc = os.path.join(root, "SEARCH_COMPLETE.json")
        F._write(sc, {"finalist": {"trial_id": "T2", "nll": 3.5, "config": cfgobj},
                      "campaign": "S-A2-only", "identity": {}, "ended_by": "rounds"})
        a = CM.read_given_finalist(fc)
        assert (a["trial_id"], a["campaign"], a["nll_search"], a["config"]) == \
            ("T1", "S-A1", 2.5, cfgobj)
        assert a["sha256"] == hashlib.sha256(open(fc, "rb").read()).hexdigest()
        b = CM.read_given_finalist(sc)
        assert (b["trial_id"], b["campaign"], b["nll_search"], b["config"]) == \
            ("T2", "S-A2-only", 3.5, cfgobj)
        assert b["sha256"] == _sha(sc)
        # a finalist_config.json without nll_search: null
        fc2 = os.path.join(root, "fc2.json")
        F._write(fc2, {"trial_id": "T1", "campaign": "S-A1", "config": cfgobj})
        assert CM.read_given_finalist(fc2)["nll_search"] is None
        # another shape: refused, the file and the keys found named
        other = os.path.join(root, "other.json")
        F._write(other, {"best": {"x": 1}, "zeta": 2})
        with pytest.raises(CM.GivenFinalistError) as ei:
            CM.read_given_finalist(other)
        assert other in str(ei.value) and "best" in str(ei.value) and "zeta" in str(ei.value)
        missing = os.path.join(root, "absent.json")
        with pytest.raises(CM.GivenFinalistError) as ei:
            CM.read_given_finalist(missing)
        assert missing in str(ei.value)
        notjson = os.path.join(root, "x.json")
        F._write(notjson, "not json\n")
        with pytest.raises(CM.GivenFinalistError):
            CM.read_given_finalist(notjson)
        alist = os.path.join(root, "l.json")
        F._write(alist, "[1, 2]\n")
        with pytest.raises(CM.GivenFinalistError):
            CM.read_given_finalist(alist)
    finally:
        shutil.rmtree(root, ignore_errors=True)


# ------------------------------------------------------- end to end ---

def _status(root, path, env):
    proc = subprocess.run([sys.executable, os.path.join(PIPE, "pipeline.py"), "status",
                           "--config", path], cwd=root, env=env, stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT, universal_newlines=True, timeout=300)
    return proc.returncode, proc.stdout


@pytest.mark.parametrize("shape", ["finalist_config", "search_complete"])
def test_e2e_gpu_given(shape):
    """Section 6 of the brief: finalist_from (each shape), device cuda, ngpus 1,
    env != envs.train, from the search stage to BEST_FIT_COMPLETE.json."""
    root = _tmp("e2e")
    try:
        fc, sc, config, spec = F._fixture_files(root, F._fixture_data())
        given = fc if shape == "finalist_config" else sc
        given_sha = _sha(given)
        path, d = F._project(root, best_fit={"finalist_from": given, "device": "cuda",
                                             "ngpus": 1, "env": "sbi_gpu"})
        assert d["envs"]["train"] != "sbi_gpu"
        spool = os.path.join(root, "spool")
        env = F._env(spool)
        rc, out = F._run(root, path, [], env)
        assert rc == 0 and "PIPELINE DONE" in out, out[-4000:]
        # (F1) the search: no trial, no folder under the tune root
        assert not os.path.exists(d["paths"]["tune_root"])
        assert "given finalist: %s" % given in out
        rc_s, out_s = _status(root, path, env)
        assert "given finalist: %s" % given in out_s, out_s[-3000:]
        # (F2) finalist_config.json
        best = os.path.join(d["paths"]["runs_root"], "synth_best")
        fcj = _raw(os.path.join(best, "finalist_config.json"))
        assert fcj["given_from"] == given and fcj["given_sha256"] == given_sha, fcj
        assert fcj["trial_id"] == "T_given_0" and fcj["campaign"] == "S-A1", fcj
        assert fcj["config"] == config and fcj["nll_search"] == 1.25, fcj
        for k in ("trial_id", "campaign", "nll_search", "config", "search_complete"):
            assert k in fcj, k
        # (F4)
        bfc = _raw(os.path.join(best, "BEST_FIT_COMPLETE.json"))
        assert bfc["finalist_given_from"] == given, bfc
        assert bfc["finalist_given_sha256"] == given_sha, bfc
        # the identity passed to the tuner: this data set's (the stand-in split tool's)
        jobs = F._spool_jobs(spool)
        assert len(jobs) == 2, [j["name"] for j in jobs]
        script = os.path.join(d["paths"]["sbi_dir"], "hpc", "joint", "stage3", "jobs",
                              "device_check.pbs")
        for j in jobs:
            # (G2)
            assert j["script"] == script, j["script"]
            assert j["vars"]["MODE"] == "argv" and j["vars"]["ENV_NAME"] == "sbi_gpu", j["vars"]
            assert "select=1:ncpus=1:ngpus=1:mem=4gb" in j["resources"], j["resources"]
            assert j["queue"] == "test"
            log = open(j["out"]).read()
            assert log.rstrip().splitlines()[-1] == "DEVICE_CHECK EXIT: 0", log[-800:]
        for k in (1, 2):
            argv = CM.read_argv_file(os.path.join(best, "jobs", "member_seed%d.0.argv" % k))
            assert argv[0] == PY_IN_ENV, argv[:2]                       # (G4)
            assert argv[-2:] == ["--device", "cuda"], argv[-6:]          # (G1)
            assert argv.index("--n-posterior-draws") < argv.index("--device")
            thr = [argv[i + 1] for i, t in enumerate(argv) if t == "--threads"]
            assert thr and thr[-1] == "1", thr
            assert argv[argv.index("--split-hash") + 1] == "5" * 64 if "--split-hash" in argv \
                else True
            assert argv[argv.index("--seed") + 1] == str(k), argv
        # a second identical run changes nothing
        before = _tree(d["paths"]["runs_root"])
        n_before = len(jobs)
        rc2, out2 = F._run(root, path, [], env)
        assert rc2 == 0 and "PIPELINE DONE" in out2, out2[-3000:]
        assert len(F._spool_jobs(spool)) == n_before
        assert _tree(d["paths"]["runs_root"]) == before
        assert not os.path.exists(d["paths"]["tune_root"])
        # --retry search: nothing runs again
        rc3, out3 = F._run(root, path, ["--retry", "search"], env)
        assert rc3 == 0 and "PIPELINE DONE" in out3, out3[-3000:]
        assert len(F._spool_jobs(spool)) == n_before
        assert _tree(d["paths"]["runs_root"]) == before
    finally:
        shutil.rmtree(root, ignore_errors=True)


def _by_hand(cfg, stage=None):
    stage = stage or BestFitStage()
    st = F._new_st()
    rec = F._Rec(st)
    stage.start(cfg, st, rec)
    return stage, st, rec


def test_g4_cpu_env_equal_train_is_todays_bytes():
    """(G4)/(G3): env absent and env == envs.train give the same argv file
    bytes and the same qsub line; another env rewrites argv[0] to 'python'
    and names the env, nothing else changes."""
    root = _tmp("g4")
    try:
        fc, _sc, _c, _s = F._fixture_files(root, F._fixture_data())
        out = {}
        for label, extra in (("none", {}), ("train", {"env": "sbi_env"}),
                             ("other", {"env": "sbi_other"})):
            sub = os.path.join(root, label)
            os.makedirs(sub)
            bf = {"finalist_from": fc}
            bf.update(extra)
            path, d = F._project(sub, best_fit=bf)
            _st, _x, rec = _by_hand(C.load_config(path))
            af = os.path.join(d["paths"]["runs_root"], "synth_best", "jobs", "member_seed1.0.argv")
            with open(af, "rb") as fh:
                raw = fh.read().replace(sub.encode(), b"<R>")
            out[label] = (raw, [[t.replace(sub, "<R>") for t in l] for l in rec.lines])
        assert out["none"] == out["train"]
        a_none = out["none"][0].decode().split("\n")
        a_oth = out["other"][0].decode().split("\n")
        assert a_oth[0] == PY_IN_ENV and a_none[0] != PY_IN_ENV
        assert a_oth[1:] == a_none[1:]
        q_none, q_oth = out["none"][1][0], out["other"][1][0]
        assert q_none[-1].endswith("run_argv.pbs") and q_oth[-1].endswith("run_argv.pbs")
        vi = q_none.index("-v")
        assert "ENV_NAME=sbi_env," in q_none[vi + 1] and "ENV_NAME=sbi_other," in q_oth[vi + 1]
        assert q_none[:vi + 1] == q_oth[:vi + 1]
    finally:
        shutil.rmtree(root, ignore_errors=True)


def test_resubmitted_member_keeps_rewritten_argv0():
    root = _tmp("resub")
    try:
        fc, _sc, _c, _s = F._fixture_files(root, F._fixture_data())
        path, d = F._project(root, best_fit={"finalist_from": fc, "device": "cuda", "ngpus": 1,
                                             "env": "sbi_gpu"})
        cfg = C.load_config(path)
        stage, st, rec = _by_hand(cfg)
        for job in list(st["jobs"]):
            F._write(job["log"], "host             : g1\nDEVICE_CHECK EXIT: 1\n")
            rec.done[job["id"]] = 0
        stage.poll(cfg, st, rec)
        m = st["sub"]["members"]
        for k in ("1", "2"):
            assert m[k]["resubmits"] == 1, m[k]
            a = CM.read_argv_file(m[k]["argv_file"])
            assert m[k]["argv_file"].endswith(".1.argv"), m[k]["argv_file"]
            assert a[0] == PY_IN_ENV and "--resume" in a and a[-2:] == ["--device", "cuda"], a[:2]
        assert all(l[-1].endswith("device_check.pbs") for l in rec.lines) and len(rec.lines) == 4
    finally:
        shutil.rmtree(root, ignore_errors=True)


def test_two_searches_two_given_finalists():
    """Each search's best fit takes its own given file (searches[i].finalist_from).
    [rewritten 2026-12-12 20:30 for amendment 2 (F2'): the 19:40 version gave an
    S-A1 source to the S-A2-only search, which (F2') now refuses; B1's source is
    now of campaign S-A2-only]"""
    root = _tmp("two")
    try:
        dd = F._fixture_data()
        fc0, _sc0, cfg0, _ = F._fixture_files(os.path.join(root, "g0"), dd, which=0)
        fc1, cfg1 = _given_of_campaign(os.path.join(root, "g1"), dd, "S-A2-only")
        assert _sha(fc0) != _sha(fc1)
        searches = [{"name": "A1", "campaign": "S-A1", "max_cores": None, "finalist_from": fc0},
                    {"name": "B1", "campaign": "S-A2-only", "max_cores": None, "finalist_from": fc1}]
        path, d = F._project(root, searches=searches)
        spool = os.path.join(root, "spool")
        rc, out = F._run(root, path, [], F._env(spool))
        assert rc == 0 and "PIPELINE DONE" in out, out[-4000:]
        for name, fc, c in (("A1", fc0, cfg0), ("B1", fc1, cfg1)):
            best = os.path.join(d["paths"]["runs_root"], name, "synth_best")
            fcj = _raw(os.path.join(best, "finalist_config.json"))
            assert fcj["given_from"] == fc and fcj["given_sha256"] == _sha(fc), (name, fcj)
            assert fcj["config"] == c
            assert _raw(os.path.join(best, "BEST_FIT_COMPLETE.json"))[
                "finalist_given_sha256"] == _sha(fc)
        assert not os.path.exists(d["paths"]["tune_root"]) or not os.listdir(d["paths"]["tune_root"])
        assert len(F._spool_jobs(spool)) == 4
    finally:
        shutil.rmtree(root, ignore_errors=True)


def test_campaign_of_identity_is_this_data_sets():
    """(F2') [rewritten 2026-12-12 20:30 for amendment 2: the 19:40 version recorded
    the arm a member got when an S-A1 source was given to an S-A2-only search
    (S2); (F2') now refuses that source, naming both campaigns, before anything
    is written]"""
    root = _tmp("camp")
    try:
        fc, _sc, _c, _s = F._fixture_files(root, F._fixture_data())
        searches = [{"name": "A2", "campaign": "S-A2-only", "max_cores": None,
                     "finalist_from": fc}]
        path, d = F._project(root, searches=searches)
        cfg = C.load_config(path)
        _RS, RB, _RA = RU.stage_classes()
        stage = RB({"name": "A2", "campaign": "S-A2-only", "max_cores": None,
                    "finalist_from": fc})
        st = F._new_st()
        rec = F._Rec(st)
        with pytest.raises(RuntimeError) as ei:
            stage.start(cfg, st, rec)
        text = str(ei.value)
        assert "S-A1" in text and "S-A2-only" in text and fc in text, text
        assert not rec.lines
        assert not os.path.exists(os.path.join(d["paths"]["runs_root"], "A2"))
    finally:
        shutil.rmtree(root, ignore_errors=True)


# --------------------------------------------------- silent failures ---

def test_best_fit_waits_for_the_banks():
    """(F1) says the search of a given finalist is done; block 1's graph says
    the best fit follows S7, which follows S5 and S6. The best fit reads the
    simulated bank (its identity, its members' --sim-shards): it must not
    start while S5 is not done."""
    root = _tmp("bank")
    try:
        fc, _sc, _c, _s = F._fixture_files(root, F._fixture_data())
        path, d = F._project(root, best_fit={"finalist_from": fc})
        sim_dir = os.path.join(d["paths"]["banks_root"], "synth_sim")
        shutil.rmtree(sim_dir)                     # S5 not done
        ew = os.path.join(d["paths"]["sbix_dir"], "export_windows")
        plan = os.path.join(ew, "synth", "bank_plan.json")
        F._write(plan, {"tasks": [{"n_iters": 1}]})
        F._write(plan + ".sha256", "%s  bank_plan.json\n" % _sha(plan))
        sleeper = os.path.join(root, "sleep.sh")
        F._write(sleeper, "#!/bin/bash\nsleep 20\n")
        F._write(os.path.join(ew, "launch_bank.sh"),
                 'NCPUS="${NCPUS:-1}"\nGATE_NCPUS="${GATE_NCPUS:-1}"\n'
                 'if [ "$1" = test ]; then id=$(qsub -N banktest -l select=1:ncpus=1 -o %s '
                 '%s); echo "job : $id"; fi\n' % (os.path.join(root, "bt.log"), sleeper))
        spool = os.path.join(root, "spool")
        rc, out = F._run(root, path, ["--max-ticks", "3"], F._env(spool), timeout=300)
        names = [j["name"] for j in F._spool_jobs(spool)]
        assert "banktest" in names, out[-3000:]
        assert not os.path.isfile(os.path.join(sim_dir, "BANK_RECORD.json"))
        bf = [n for n in names if n.startswith("bf_")]
        assert not bf, ("best-fit members submitted while sim_bank runs: %s\n%s"
                        % (bf, out[-2500:]))
    finally:
        shutil.rmtree(root, ignore_errors=True)


def test_given_file_changed_while_members_run():
    """The given file is rewritten after the members were submitted: the
    artefact names the sha256 the members were trained on (the old one); the
    stage must not report done for the new file (F3)."""
    root = _tmp("chg")
    try:
        dd = F._fixture_data()
        fc, _sc, _c, _s = F._fixture_files(root, dd, which=0)
        path, d = F._project(root, best_fit={"finalist_from": fc})
        cfg = C.load_config(path)
        stage, st, rec = _by_hand(cfg)
        sha_old = _sha(fc)
        # the file changes now (another configuration)
        _fc1, _sc1, _c1, _s1 = F._fixture_files(os.path.join(root, "other"), dd, which=1)
        shutil.copyfile(_fc1, fc)
        sha_new = _sha(fc)
        assert sha_new != sha_old
        best = os.path.join(d["paths"]["runs_root"], "synth_best")
        for k in (1, 2):
            m = os.path.join(best, "member_seed%d" % k)
            os.makedirs(m, exist_ok=True)
            subprocess.check_call([sys.executable, os.path.join(
                d["paths"]["sbi_dir"], "hpc", "joint", "stage3", "run_joint_arms.py"),
                "--out-dir", m, "--seed", str(k)], stdout=subprocess.DEVNULL)
        for job in st["jobs"]:
            F._write(job["log"], "ok\n")
            rec.done[job["id"]] = 0
        r = stage.poll(cfg, st, rec)
        art = os.path.join(best, "BEST_FIT_COMPLETE.json")
        if os.path.isfile(art):
            assert _raw(art)["finalist_given_sha256"] == sha_old
        ok, why = stage.is_done(cfg)
        assert not ok, why
        print("poll -> %r; verify -> %r" % (r, stage.verify(cfg, st)))
    finally:
        shutil.rmtree(root, ignore_errors=True)


def test_stop_search_on_given_search_writes_nothing():
    root = _tmp("stop")
    try:
        fc, _sc, _c, _s = F._fixture_files(root, F._fixture_data())
        path, d = F._project(root, best_fit={"finalist_from": fc})
        env = F._env(os.path.join(root, "spool"))
        proc = subprocess.run([sys.executable, os.path.join(PIPE, "pipeline.py"), "stop-search",
                               "--config", path], cwd=root, env=env, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, universal_newlines=True, timeout=120)
        assert proc.returncode == 2 and "REFUSED" in proc.stdout, proc.stdout
        assert not os.path.exists(d["paths"]["tune_root"]), proc.stdout
    finally:
        shutil.rmtree(root, ignore_errors=True)


def test_dry_run_of_a_given_search_writes_nothing_and_names_the_file():
    root = _tmp("dry")
    try:
        fc, _sc, _c, _s = F._fixture_files(root, F._fixture_data())
        path, d = F._project(root, best_fit={"finalist_from": fc, "device": "cuda", "ngpus": 2})
        spool = os.path.join(root, "spool")
        rc, out = F._run(root, path, ["--dry-run"], F._env(spool))
        assert rc == 0, out[-3000:]
        assert "given finalist: %s" % fc in out
        assert "ngpus=2" in out and "MODE=argv" in out
        assert not os.path.exists(d["paths"]["runs_root"])
        assert not os.path.exists(d["paths"]["tune_root"])
        assert not F._spool_jobs(spool)
    finally:
        shutil.rmtree(root, ignore_errors=True)


# ----------------------------------------------------- device_check ---

def test_device_check_argv_mode_runs_the_file_verbatim():
    """block 39 MODE=argv, run for real with SKIP_CONDA=1: every token reaches
    the command unexpanded (a glob, a space), argv[0] python_in_env (G4) resolves,
    the last line is `DEVICE_CHECK EXIT: <rc>` with the command's rc."""
    root = _tmp("dc")
    try:
        work = os.path.join(root, "w")
        os.makedirs(work)
        for n in ("shard_0000.npz", "shard_0001.npz"):
            open(os.path.join(work, n), "w").close()
        prog = os.path.join(root, "show.py")
        F._write(prog, "import json, sys\nprint('ARGS ' + json.dumps(sys.argv[1:]))\n"
                       "sys.exit(int(sys.argv[-1]))\n")
        script = os.path.join(REPO, "hpc", "joint", "stage3", "jobs", "device_check.pbs")
        for rc_want in (0, 5):
            argv_file = os.path.join(root, "m%d.argv" % rc_want)
            toks = [PY_IN_ENV, prog, os.path.join(work, "shard_*.npz"), "a b", "$HOME", "--x",
                    str(rc_want)]
            CM.write_argv_file(argv_file, toks)
            env = dict(os.environ)
            env.update({"MODE": "argv", "ENV_NAME": "sbi_gpu", "REPO": REPO,
                        "ARGV_FILE": argv_file, "WORKDIR": work, "SKIP_CONDA": "1",
                        "WORK_ROOT": os.path.join(root, "wr")})
            p = subprocess.run(["bash", script], env=env, stdout=subprocess.PIPE,
                               stderr=subprocess.STDOUT, universal_newlines=True, timeout=120)
            lines = p.stdout.rstrip().splitlines()
            assert lines[-1] == "DEVICE_CHECK EXIT: %d" % rc_want, p.stdout[-1500:]
            assert p.returncode == rc_want
            got = [l for l in lines if l.startswith("ARGS ")]
            assert got and json.loads(got[0][5:]) == toks[2:], got
            assert CM.device_check_exit(p.stdout) == rc_want
            assert CM.host_of_log(p.stdout) is not None
    finally:
        shutil.rmtree(root, ignore_errors=True)


# ---------------------------------------------------- the directives ---

CHANGED = ["hpc/pipeline/config.py", "hpc/pipeline/stages/best_fit.py",
           "hpc/pipeline/stages/search.py", "hpc/pipeline/stages/common.py",
           "hpc/pipeline/stages/__init__.py"]


def test_py36_syntax_stdlib_ascii_lf():
    stdlib_ok = set(sys.stdlib_module_names) if hasattr(sys, "stdlib_module_names") else None
    for rel in CHANGED:
        p = os.path.join(REPO, rel)
        raw = open(p, "rb").read()
        assert b"\r" not in raw, rel
        raw.decode("ascii")
        tree = ast.parse(raw.decode("ascii"))
        for node in ast.walk(tree):
            assert not isinstance(node, ast.JoinedStr), (rel, node.lineno, "f-string")
            assert not isinstance(node, ast.NamedExpr), (rel, node.lineno, "walrus")
            if isinstance(node, ast.arguments):
                assert not node.posonlyargs, (rel, "positional-only")
            if isinstance(node, ast.ImportFrom) and node.module == "__future__":
                assert all(a.name != "annotations" for a in node.names), rel
            if isinstance(node, ast.Call):
                for kw in node.keywords:
                    assert kw.arg not in ("capture_output", "text"), (rel, node.lineno, kw.arg)
            mods = []
            if isinstance(node, ast.Import):
                mods = [a.name.split(".")[0] for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                mods = [node.module.split(".")[0]]
            for m in mods:
                assert m != "dataclasses", rel
                if stdlib_ok is not None and m not in ("config", "envs", "pbs", "stages"):
                    assert m in stdlib_ok, (rel, m)
    readme = open(os.path.join(PIPE, "README.md"), "rb").read()
    assert b"\r" not in readme
    readme.decode("ascii")


# ------------------------------------- dry-run and status against b821b46 ---

def _base_tree():
    p = os.environ.get("B77_BASE_TREE")
    if p and os.path.isdir(os.path.join(p, "hpc", "pipeline")):
        return p
    dest = _tmp("base")
    proc = subprocess.run("git -C %s archive %s | tar -x -C %s" % (REPO, BASE, dest), shell=True)
    if proc.returncode != 0:
        pytest.skip("git archive %s failed" % BASE)
    return dest


_TS = re.compile(r"^\d{4}-\d\d-\d\d \d\d:\d\d:\d\d ")


def _norm(text, root):
    out = []
    for line in text.splitlines():
        line = _TS.sub("", line)
        line = re.sub(r"pid \d+ on \S+", "pid <pid>", line)
        out.append(line.replace(root, "<ROOT>"))
    return out


def _cmd(pipe, cfg_path, args, cwd):
    env = dict(os.environ)
    env["PIPELINE_SKIP_CONDA"] = "1"
    env["PYTHONPATH"] = pipe
    p = subprocess.run([sys.executable, os.path.join(pipe, "pipeline.py")] + args[:1]
                       + ["--config", cfg_path] + args[1:], cwd=cwd, env=env,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                       universal_newlines=True, timeout=300)
    return p.returncode, p.stdout


@pytest.mark.parametrize("tag", ["giulia", "linddup", "synth"])
def test_dry_run_and_status_equal_base(tag):
    """'Without the new keys nothing changes' and (G3) 'with cpu the qsub line
    is today's, byte for byte': dry-run and status of each shipped project
    (paths moved under a temporary folder) equal b821b46's; the same
    configuration with the new keys at their defaults written out equals
    b821b46's output for the configuration without them."""
    base = _base_tree()
    root = _tmp("eq_" + tag)
    try:
        d = C._strip_docs(_raw(os.path.join(PIPE, "projects", tag, tag + ".json")))
        for k in list(d["paths"]):
            if k != "sbi_dir":
                d["paths"][k] = os.path.join(root, "p_" + k)
        d["paths"]["sbi_dir"] = REPO
        plain = os.path.join(root, tag + ".json")
        F._write(plain, d)
        d2 = copy.deepcopy(d)
        d2["best_fit"].update({"device": "cpu", "ngpus": 0, "env": d["envs"]["train"],
                               "finalist_from": None})
        if isinstance(d2.get("searches"), list):
            for q in d2["searches"]:
                q["finalist_from"] = None
        explicit = os.path.join(root, tag + "_defaults.json")
        F._write(explicit, d2)
        results = {}
        for label, pipe, cfgp in (("base", os.path.join(base, "hpc", "pipeline"), plain),
                                  ("head", PIPE, plain), ("head_defaults", PIPE, explicit)):
            for cmd in (["run", "--dry-run"], ["status"]):
                cwd = os.path.join(root, "cwd_" + label + "_" + cmd[0])
                os.makedirs(cwd)
                wr = d["paths"]["work_root"]
                if os.path.isdir(wr):
                    shutil.rmtree(wr)
                rc, out = _cmd(pipe, cfgp, cmd, cwd)
                txt = _norm(out, root)
                txt = [l.replace(tag + "_defaults.json", tag + ".json") for l in txt]
                results[(label, cmd[0])] = (rc, txt)
        for cmd in ("run", "status"):
            b = results[("base", cmd)]
            assert len(b[1]) > 3, (cmd, b)
            for label in ("head", "head_defaults"):
                h = results[(label, cmd)]
                diff = [(i, x, y) for i, (x, y) in enumerate(zip(b[1], h[1])) if x != y]
                assert b[0] == h[0] and len(b[1]) == len(h[1]) and not diff, \
                    (tag, cmd, label, b[0], h[0], diff[:4],
                     b[1][len(h[1]):][:3], h[1][len(b[1]):][:3])
    finally:
        shutil.rmtree(root, ignore_errors=True)


def test_changed_given_file_followed_after_retry():
    """(F3) with block 7 (i)'s retry rule: the given file changed (another
    sha256), `--retry search` (or best_fit): the old root moved aside whole
    (.set_aside1, every file's sha256 unchanged), the members fitted again,
    the artefact names the new sha256. Without a retry the run reports
    PIPELINE DONE on the old finalist (recorded, see the report)."""
    root = _tmp("follow")
    try:
        dd = F._fixture_data()
        fc, _sc, _c, _s = F._fixture_files(root, dd, which=0)
        path, d = F._project(root, best_fit={"finalist_from": fc})
        spool = os.path.join(root, "spool")
        env = F._env(spool)
        rc, out = F._run(root, path, [], env)
        assert rc == 0 and "PIPELINE DONE" in out, out[-3000:]
        best = os.path.join(d["paths"]["runs_root"], "synth_best")
        old = _tree(best)
        fc1, _sc1, cfg1, _ = F._fixture_files(os.path.join(root, "o"), dd, which=1)
        shutil.copyfile(fc1, fc)
        rc, out = F._run(root, path, [], env)
        no_retry_jobs = len(F._spool_jobs(spool))
        rc, out = F._run(root, path, ["--retry", "search"], env)
        assert rc == 0 and "PIPELINE DONE" in out, out[-3000:]
        assert _tree(best + ".set_aside1") == old
        bfc = _raw(os.path.join(best, "BEST_FIT_COMPLETE.json"))
        assert bfc["finalist_given_sha256"] == _sha(fc)
        assert _raw(os.path.join(best, "finalist_config.json"))["config"] == cfg1
        assert len(F._spool_jobs(spool)) == no_retry_jobs + 2
        assert no_retry_jobs == 2
    finally:
        shutil.rmtree(root, ignore_errors=True)


def test_given_file_inside_own_root_refused_before_moving():
    """'a missing file is refused before anything is written': a given file
    that lives inside the best fit's own root (here the root's own
    finalist_config.json of an earlier given fit) must not be moved aside by
    the start that then refuses it as missing."""
    root = _tmp("self")
    try:
        fc, _sc, _c, _s = F._fixture_files(root, F._fixture_data())
        path, d = F._project(root, best_fit={"finalist_from": fc})
        env = F._env(os.path.join(root, "spool"))
        rc, out = F._run(root, path, [], env)
        assert rc == 0, out[-2000:]
        own = os.path.join(d["paths"]["runs_root"], "synth_best", "finalist_config.json")
        path2, _d2 = F._project(root, best_fit={"finalist_from": own})
        rc, out = F._run(root, path2, ["--accept-config-change", "--retry", "best_fit"], env)
        assert os.path.isfile(own), ("the given file was moved aside by the start: %s"
                                     % out.splitlines()[-2:])
    finally:
        shutil.rmtree(root, ignore_errors=True)


def test_synthetic_evaluation_summary_with_given_finalist():
    """(F6) [rewritten 2026-12-12 20:30 for amendment 2: the 19:40 version found
    the synthetic evaluation's summary of a given search (S4); (F6) now refuses
    the configuration itself]"""
    root = _tmp("ev")
    try:
        d = _synth()
        for k in list(d["paths"]):
            if k != "sbi_dir":
                d["paths"][k] = os.path.join(root, k)
        g = os.path.join(root, "given.json")
        F._write(g, {"trial_id": "T", "campaign": "S-A1", "config": {"a": 1}})
        d["best_fit"]["finalist_from"] = g
        _expect_error(d, root, "best_fit.finalist_from")
    finally:
        shutil.rmtree(root, ignore_errors=True)


# =====================================================================
# Amendment 2 (2026-12-12, D-273): (F1') (F2') (F5) (F6); the tester of
# 2026-12-12 20:30. The end-to-end checks drive block 2's real bank stages
# on its stand-in (tests/test_smoke_block2.Standin: the Sbi-extractor copy
# of SBIX_CLONE, the fake conda) from an EMPTY bank, with the block 77
# sandbox (stand-in split tool and runner) as paths.sbi_dir.
# =====================================================================

def _given_of_campaign(root, d, campaign, which=0, trial="T_given_c"):
    """A finalist_config.json of `campaign` (a canonical point of that
    campaign's free axes in the sandbox's space); (path, config)."""
    JS, _NT = F._tuner_module()
    s = d["search"]["shape_anchors"]
    spec = JS.default_joint_space(p=s["p"], embedding_dim=s["embedding_dim"], d_theta=s["d_theta"],
                                  n_train=F.IDENTITY["n_train"],
                                  overrides=d["search"]["space_overrides"])
    point = []
    for axis in JS.campaign(campaign).free():
        r = list(spec.range_of(axis))
        if axis in JS._STR_AXES or axis in ("block_family", "head_fusion", "head_pool_ops",
                                            "batch_size_npe"):
            point.append(r[-1])
        elif axis in JS._INT_AXES or axis == "hidden_features":
            point.append(int((int(r[0]) + int(r[1])) // 2))
        else:
            point.append((float(r[0]) + float(r[1])) / 2.0)
    config = JS.config_from_point(point, campaign, spec)
    config = dict((k, v) for k, v in config.items() if not k.startswith("_"))
    p = os.path.join(root, "finalist_config.json")
    F._write(p, {"trial_id": trial, "campaign": campaign, "nll_search": 2.5, "config": config})
    return p, config


def _standin(best_fit=None, searches=None):
    """Block 2's stand-in with NO bank and no search artefact, the block 77
    sandbox as sbi_dir, 2 members of 1 core. Returns (s, d)."""
    clone = os.environ.get("SBIX_CLONE")
    if not clone:
        pytest.skip("SBIX_CLONE not set (block 2's stand-in needs the Sbi-extractor)")
    import test_smoke_block2 as B2
    s = B2.Standin(pre_make_search=False)
    d = s.cfg
    d["paths"]["sbi_dir"] = F._sbi()
    d["search"]["shape_anchors"] = {"p": 23, "d_theta": 23, "embedding_dim": 8}
    d["search"]["space_overrides"] = F._project_overrides()
    d["best_fit"].update({"split_seed": 1, "member_seeds": [1, 2], "passes": 1.0, "epochs": 2,
                          "patience_epochs": 10, "n_posterior_draws": 16, "ncpus": 1,
                          "mem": "4gb", "walltime": "00:10:00", "queue": "test",
                          "max_resubmits": 1})
    d["loader"] = {"buffer_shards": 2}
    if best_fit:
        d["best_fit"].update(best_fit)
    if searches is not None:
        d["searches"] = searches
        d["search"].pop("campaign", None)
        d["search"].pop("arm", None)
    F._write(s.path, d)
    return s, d


def _events(work_root):
    """The pipeline.log lines in order (timestamps cut)."""
    with open(os.path.join(work_root, "pipeline.log")) as fh:
        return [_TS.sub("", l.rstrip("\n")) for l in fh]


def _check_order(lines, bank_done=("sim_bank: done", "real_bank: done"),
                 dependants=("best_fit",), searches=("search",)):
    """(F1') at every tick: no line of a dependant's submission and no
    search's 'skipped' / 'done' before both banks' done lines of THE SAME
    run (the last occurrence before it). Returns the index of the last bank
    line."""
    last = {}
    for i, l in enumerate(lines):
        for b in bank_done:
            if l.startswith(b) or (b.replace(": done", ": skipped") in l and l.startswith(b.split(":")[0])):
                last[b] = i
        for dep in dependants:
            if l.startswith(dep) and (": submitted" in l or ": running" == l[len(dep):len(dep) + 9]):
                missing = [b for b in bank_done if b not in last]
                assert not missing, ("%s submitted before %s (line %d: %s)" % (dep, missing, i, l))
        for q in searches:
            if l.startswith(q + ": skipped") or l.startswith(q + ": done"):
                missing = [b for b in bank_done if b not in last]
                assert not missing, ("%s done before %s (line %d: %s)" % (q, missing, i, l))
    return last


def _sequencer_status(s):
    p = subprocess.run([sys.executable, os.path.join(PIPE, "pipeline.py"), "status", "--config",
                        s.path], cwd=s.root, env=s.env(), stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, universal_newlines=True, timeout=300)
    return p.stdout


def test_a2_f1p_e2e_from_empty_bank_gpu_given():
    """(F1'), (F2), (F4), (G1)-(G4) end to end from an empty bank: the search
    waits (status `waiting: given finalist: <path>`) while S5 runs; after a
    sequencer restart, the best fit's members are submitted only after
    sim_bank and real_bank are done; the job order matches the graph; a second
    identical run changes nothing."""
    root = _tmp("a2e2e")
    s = None
    try:
        fc, _sc, config, _spec = F._fixture_files(root, F._fixture_data())
        s, d = _standin(best_fit={"finalist_from": fc, "device": "cuda", "ngpus": 1,
                                  "env": "sbi_gpu"})
        rc, out = s.run(["--max-ticks", "4"], timeout=900)
        assert rc == 0 and "tick limit 4 reached" in out, out[-3000:]
        names = [j["name"] for j in s.jobs()]
        assert not [n for n in names if n.startswith("bf_")], names
        stat = _sequencer_status(s)
        srow = [l for l in stat.splitlines() if "| search " in l]
        assert srow and "pending" in srow[0] and ("waiting: given finalist: %s" % fc) in srow[0], stat
        # restart: to the end
        rc, out = s.run([], timeout=900)
        assert rc == 0 and "PIPELINE DONE" in out, out[-4000:]
        lines = _events(d["paths"]["work_root"])
        _check_order(lines)
        jobs = s.jobs()
        order = [j["name"] for j in jobs]
        # the graph: S5's jobs (test, array, gate, verify) then S8's members
        assert order[:4] == ["bank_test", "bank_task", "bank_gate", "bank_verify"], order
        assert sorted(order[4:]) == ["bf_synth_s1", "bf_synth_s2"], order
        for j in jobs[4:]:
            assert j["script"].endswith("device_check.pbs") and j["vars"]["MODE"] == "argv"
            assert "ngpus=1" in " ".join(j["resources"]) and j["vars"]["ENV_NAME"] == "sbi_gpu"
        best = os.path.join(d["paths"]["runs_root"], "synth_best")
        bfc = _raw(os.path.join(best, "BEST_FIT_COMPLETE.json"))
        assert bfc["finalist_given_from"] == fc and bfc["finalist_given_sha256"] == _sha(fc)
        fcj = _raw(os.path.join(best, "finalist_config.json"))
        assert fcj["config"] == config and fcj["given_sha256"] == _sha(fc)
        assert not os.path.exists(os.path.join(d["paths"]["tune_root"], "S-A1"))
        # a second identical run changes nothing
        before = (_tree(d["paths"]["runs_root"]), _tree(d["paths"]["banks_root"]), len(jobs))
        rc, out2 = s.run([], timeout=600)
        assert rc == 0 and "PIPELINE DONE" in out2, out2[-2000:]
        assert (_tree(d["paths"]["runs_root"]), _tree(d["paths"]["banks_root"]),
                len(s.jobs())) == before
    finally:
        if s is not None:
            s.close()
        shutil.rmtree(root, ignore_errors=True)


def _complete(s):
    rc, out = s.run([], timeout=900)
    assert rc == 0 and "PIPELINE DONE" in out, out[-4000:]


def test_a2_f1p_retry_sim_bank_rebuilt_waits():
    """(F1') with `--retry sim_bank` on a bank whose certificate was removed
    (its artefact invalidated) and a new given file: the bank is verified again
    before the search is done and before any member is submitted."""
    root = _tmp("a2retry")
    s = None
    try:
        dd = F._fixture_data()
        fc, _sc, _c, _s = F._fixture_files(root, dd)
        s, d = _standin(best_fit={"finalist_from": fc})
        _complete(s)
        n0 = len(s.jobs())
        bank = os.path.join(d["paths"]["banks_root"], "synth_sim")
        os.remove(os.path.join(bank, "BANK_VERIFIED.json"))
        fc1, _sc1, _c1, _s1 = F._fixture_files(os.path.join(root, "o"), dd, which=1)
        shutil.copyfile(fc1, fc)
        mark = len(_events(d["paths"]["work_root"]))
        rc, out = s.run(["--retry", "sim_bank"], timeout=900)
        assert rc == 0 and "PIPELINE DONE" in out, out[-4000:]
        lines = _events(d["paths"]["work_root"])[mark:]
        last = _check_order(lines, bank_done=("sim_bank: done",))
        new = [j["name"] for j in s.jobs()[n0:]]
        assert "bank_verify" in new and new.index("bank_verify") < min(
            new.index(n) for n in new if n.startswith("bf_")), new
        assert os.path.isfile(os.path.join(bank, "BANK_VERIFIED.json"))
    finally:
        if s is not None:
            s.close()
        shutil.rmtree(root, ignore_errors=True)


def test_a2_f1p_fresh_state_bank_invalidated_waits():
    """(F1') after a restart from a fresh state file with the bank's
    certificate removed and no best fit yet: nothing of S8 before S5's done."""
    root = _tmp("a2fresh")
    s = None
    try:
        fc, _sc, _c, _s = F._fixture_files(root, F._fixture_data())
        s, d = _standin(best_fit={"finalist_from": fc})
        _complete(s)
        n0 = len(s.jobs())
        bank = os.path.join(d["paths"]["banks_root"], "synth_sim")
        os.remove(os.path.join(bank, "BANK_VERIFIED.json"))
        shutil.rmtree(d["paths"]["runs_root"])
        shutil.rmtree(d["paths"]["work_root"])
        rc, out = s.run([], timeout=900)
        assert rc == 0 and "PIPELINE DONE" in out, out[-4000:]
        _check_order(_events(d["paths"]["work_root"]), bank_done=("sim_bank: done",))
        new = [j["name"] for j in s.jobs()[n0:]]
        assert new.index("bank_verify") < min(new.index(n) for n in new if n.startswith("bf_")), new
    finally:
        if s is not None:
            s.close()
        shutil.rmtree(root, ignore_errors=True)


def test_a2_f1p_two_searches_from_empty_bank():
    """(F1') with two searches, each given its finalist: no member of either
    best fit before both banks are done."""
    root = _tmp("a2two")
    s = None
    try:
        dd = F._fixture_data()
        fc0, _sc0, _c0, _ = F._fixture_files(os.path.join(root, "g0"), dd)
        fc1, _c1 = _given_of_campaign(os.path.join(root, "g1"), dd, "S-A2-only")
        searches = [{"name": "A1", "campaign": "S-A1", "max_cores": None, "finalist_from": fc0},
                    {"name": "B1", "campaign": "S-A2-only", "max_cores": None,
                     "finalist_from": fc1}]
        s, d = _standin(searches=searches)
        rc, out = s.run([], timeout=900)
        assert rc == 0 and "PIPELINE DONE" in out, out[-4000:]
        _check_order(_events(d["paths"]["work_root"]),
                     dependants=("best_fit_A1", "best_fit_B1"),
                     searches=("search_A1", "search_B1"))
        order = [j["name"] for j in s.jobs()]
        assert order[:4] == ["bank_test", "bank_task", "bank_gate", "bank_verify"], order
        assert len(order) == 8, order
    finally:
        if s is not None:
            s.close()
        shutil.rmtree(root, ignore_errors=True)


def test_a2_f1p_state_done_but_bank_artefact_gone():
    """Sec. 2.2 rule 1 against (F1'): S5 `done` in the state (not re-checked),
    its certificate removed afterwards; `--retry search` of the given search.
    Spec reading: the search's dependencies are done (the state), so the given
    search is done and the run completes (the bank's discrepancy is for
    `status` to report); at the least the stage must not fail as `killed`."""
    root = _tmp("a2disc")
    s = None
    try:
        fc, _sc, _c, _s = F._fixture_files(root, F._fixture_data())
        s, d = _standin(best_fit={"finalist_from": fc})
        _complete(s)
        os.remove(os.path.join(d["paths"]["banks_root"], "synth_sim", "BANK_VERIFIED.json"))
        rc, out = s.run(["--retry", "search"], timeout=600)
        print(out[-1500:])
        assert "killed: waiting" not in out, out[-1500:]
        assert rc == 0 and "PIPELINE DONE" in out, out[-1500:]
    finally:
        if s is not None:
            s.close()
        shutil.rmtree(root, ignore_errors=True)


# ---------------------------------------------------------------- (F2') ---

def test_a2_f2p_campaign_equality_through_the_sequencer():
    """(F2'): an S-A1 source given to a recorded search of campaign S-A2-only:
    the run stops with a refusal naming both campaigns; nothing under the
    runs root; no job."""
    root = _tmp("a2camp")
    try:
        fc, _sc, _c, _s = F._fixture_files(root, F._fixture_data())
        path, d = F._project(root, best_fit={"finalist_from": fc})
        raw = _raw(path)
        raw["search"]["campaign"] = "S-A2-only"
        raw["search"]["arm"] = "A2"
        F._write(path, raw)
        spool = os.path.join(root, "spool")
        rc, out = F._run(root, path, [], F._env(spool))
        assert rc == 3, out[-2000:]
        stop = [l for l in out.splitlines() if "STOP" in l]
        assert stop and "S-A1" in stop[0] and "S-A2-only" in stop[0] and fc in stop[0], out[-2000:]
        assert not os.path.exists(d["paths"]["runs_root"])
        assert not F._spool_jobs(spool)
        # the same campaign: accepted (the by-hand reading of the helper)
        src = CM.read_given_finalist(fc)
        assert CM.given_campaign_problem(src, "S-A1") is None
        t = CM.given_campaign_problem(src, "S-A2-only")
        assert "S-A1" in t and "S-A2-only" in t
    finally:
        shutil.rmtree(root, ignore_errors=True)


# ----------------------------------------------------------------- (F5) ---

def _fitted(root):
    """A project whose given best fit is complete; (path, d, fc, best root)."""
    fc, _sc, _c, _s = F._fixture_files(root, F._fixture_data())
    path, d = F._project(root, best_fit={"finalist_from": fc})
    rc, out = F._run(root, path, [], F._env(os.path.join(root, "spool")))
    assert rc == 0 and "PIPELINE DONE" in out, out[-2000:]
    return path, d, fc, os.path.join(d["paths"]["runs_root"], "synth_best")


@pytest.mark.parametrize("case", ["missing", "shape", "campaign", "inside", "inside_symlink"])
def test_a2_f5_refused_before_anything_is_moved(case):
    """(F5): the given file is read and checked before anything is moved or
    written: missing, of no accepted shape, of another campaign, inside the
    best fit's own root -- refused, the root untouched (every file's sha256)."""
    root = _tmp("a2f5_" + case)
    try:
        path, d, fc, best = _fitted(root)
        before = _tree(best)
        if case == "missing":
            given = os.path.join(root, "nowhere", "finalist_config.json")
        elif case == "shape":
            given = os.path.join(root, "bad", "x.json")
            F._write(given, {"trial": "x", "settings": {}})
        elif case == "campaign":
            given = os.path.join(root, "bad", "a2.json")
            src = _raw(fc)
            src["campaign"] = "S-A2-only"
            F._write(given, src)
        elif case == "inside":
            # another finalist's file placed in the root: its sha256 differs from the root's
            given = os.path.join(best, "next_finalist.json")
            src = _raw(fc)
            src["trial_id"] = "T_other"
            F._write(given, src)
        else:
            # a symbolic link inside the root, to a file outside it (another finalist):
            # the link lies inside the root, which a change of finalist moves aside
            target = os.path.join(root, "outside", "next_finalist.json")
            src = _raw(fc)
            src["trial_id"] = "T_other"
            F._write(target, src)
            given = os.path.join(best, "next_finalist.json")
            os.symlink(target, given)
        before = _tree(best)
        raw = _raw(path)
        raw["best_fit"]["finalist_from"] = given
        F._write(path, raw)
        spool = os.path.join(root, "spool")
        n0 = len(F._spool_jobs(spool))
        rc, out = F._run(root, path, ["--accept-config-change", "--retry", "best_fit"],
                         F._env(spool))
        assert rc == 3 and "REFUSE" in out, (case, out[-2000:])
        assert os.path.isdir(best) and _tree(best) == before, (case, out[-2000:])
        assert not glob.glob(best + ".set_aside*"), (case, out[-2000:])
        assert len(F._spool_jobs(spool)) == n0
    finally:
        shutil.rmtree(root, ignore_errors=True)


# ----------------------------------------------------------------- (F6) ---

def test_a2_f6_synthetic_with_given_finalist_refused():
    """(F6): best_fit.finalist_from and synthetic.searches[i].finalist_from on
    a synthetic configuration are ConfigErrors (null included for the latter:
    not a key of synthetic.searches); without them the configuration loads."""
    root = _tmp("a2f6")
    try:
        d = _synth()
        _load_cfg(copy.deepcopy(d), root)
        g = os.path.join(root, "given.json")
        F._write(g, {"trial_id": "T", "campaign": d["synthetic"]["searches"][0]["campaign"],
                     "config": {"a": 1}})
        d1 = copy.deepcopy(d)
        d1["best_fit"]["finalist_from"] = g
        _expect_error(d1, root, "best_fit.finalist_from")
        d2 = copy.deepcopy(d)
        d2["synthetic"]["searches"][0]["finalist_from"] = g
        _expect_error(d2, root, "finalist_from")
        d3 = copy.deepcopy(d)
        d3["best_fit"]["finalist_from"] = None
        _load_cfg(d3, root)
    finally:
        shutil.rmtree(root, ignore_errors=True)


# ------------------------------------------------- the project file ---

LDC = os.path.join(PIPE, "projects", "linddupcoarse")


def _linddupcoarse_in(root):
    """linddupcoarse.json with every path under `root` (sbi_dir: this
    checkout); its given file a copy of an S-A1 finalist under `root`."""
    d = C._strip_docs(_raw(os.path.join(LDC, "linddupcoarse.json")))
    for k in list(d["paths"]):
        if k != "sbi_dir":
            d["paths"][k] = os.path.join(root, "p_" + k)
    d["paths"]["sbi_dir"] = REPO
    d["real"]["cohort_config"] = os.path.join(root, "cohort.json")
    d["real"]["extract_root"] = os.path.join(root, "extracted")
    d["real"]["cohort_map"] = os.path.join(root, "cohort_map.csv")
    shutil.copyfile(os.path.join(LDC, "linddupcoarse_cohort_map.csv"), d["real"]["cohort_map"])
    for k in ("sim_main", "out_root", "tools"):
        d["sim"][k] = os.path.join(root, "sim_" + k)
    g = os.path.join(root, "given", "finalist_config.json")
    F._write(g, {"trial_id": "T_A1", "campaign": "S-A1", "nll_search": 1.0,
                 "config": {"lr": 0.001}})
    d["best_fit"]["finalist_from"] = g
    return d


def test_a2_linddupcoarse_loads_and_dry_run_plans_every_stage():
    root = _tmp("ldc")
    try:
        cfg0 = C.load_config(os.path.join(LDC, "linddupcoarse.json"))
        assert C.given_finalist(RU.search_views(cfg0)[0][1]) == \
            "/davinci-1/home/ldellamea/runs/linddup/A1/linddup_best/finalist_config.json"
        assert C.best_fit_device(cfg0) == ("cuda", 1, "sbi_gpu")
        assert C.bank_profile_extra(cfg0)["pooling"] == "normalised"
        d = _linddupcoarse_in(root)
        p = os.path.join(root, "ldc.json")
        F._write(p, d)
        cfg = C.load_config(p)
        names = [st.name for st in S_graph(cfg)]
        assert names == ["real_extraction", "sim_redetection", "label_freeze", "bank_plan",
                         "sim_bank", "real_bank", "search_A1", "best_fit_A1"], names
        env = dict(os.environ)
        env["PIPELINE_SKIP_CONDA"] = "1"
        env["PATH"] = os.path.join(TESTS, "fake_pbs") + os.pathsep + env["PATH"]
        env["FAKE_PBS_SPOOL"] = os.path.join(root, "spool")
        proc = subprocess.run([sys.executable, os.path.join(PIPE, "pipeline.py"), "run",
                               "--config", p, "--dry-run"], cwd=root, env=env,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                              universal_newlines=True, timeout=300)
        out = proc.stdout
        print(out[-6000:])
        assert proc.returncode == 0, out[-3000:]
        for n in names:
            assert ("%s:" % n) in out, (n, out[-3000:])
        assert "given finalist: %s" % d["best_fit"]["finalist_from"] in out
        assert "REFUSE" not in out, out[-3000:]
        gpu = [l for l in out.splitlines() if "device_check.pbs" in l]
        assert gpu and "ngpus=1" in gpu[0] and "MODE=argv" in gpu[0] and "sbi_gpu" in gpu[0], gpu
        assert "ncpus=8" in gpu[0] and "mem=120gb" in gpu[0] and " gpu " in (" %s " % " ".join(
            gpu[0].replace(",", " ").split())) or "-q gpu" in gpu[0], gpu
        assert not os.path.exists(d["paths"]["work_root"]) or not os.path.exists(
            os.path.join(d["paths"]["work_root"], "state.json"))
    finally:
        shutil.rmtree(root, ignore_errors=True)


def S_graph(cfg):
    import stages as S
    return S.default_graph(cfg)
