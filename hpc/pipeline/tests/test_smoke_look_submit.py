#!/usr/bin/env python3
"""Smoke test for block L0 of specs/LINDDUP_FIRST_LOOK.md (D-252): the look's
configuration (look_common.load), the shards (shard_of_wells) and the
launcher (submit_look.py: --inspect, --dry-run, a submission under a fake
qsub, the refusals).

    REC_FIXTURE=<dir> python3 hpc/pipeline/tests/test_smoke_look_submit.py

Needs the training environment (the recorded fixture, rec_fixture.py);
without it the launcher checks are skipped. Prints a PASS / FAIL / SKIP
table; exit 1 on a failure.

Pure ASCII, LF only.
"""

import contextlib
import io
import json
import os
import shutil
import stat
import sys
import tempfile
import traceback
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
LOOK = os.path.abspath(os.path.join(HERE, "..", "projects", "linddup", "first_look"))
for _p in (HERE, LOOK):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import look_common as LC  # noqa: E402

_TMP = []


def _tmp():
    d = tempfile.mkdtemp(prefix="look_l0_")
    _TMP.append(d)
    return d


def _look_cfg(root, **over):
    d = json.load(open(LC.DEFAULT_CONFIG))
    d.update(ensemble="S-A1:A1", out_root=root, n_shards=2)
    d.update(over)
    p = os.path.join(_tmp(), "look.json")
    json.dump(d, open(p, "w"), indent=1)
    return p


def _fixture():
    import rec_fixture
    return rec_fixture.fixture()


def _run(argv):
    import submit_look
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = submit_look.main(argv)
    return rc, buf.getvalue()


def _args(F, look):
    return ["--config", F["cfg_rec"], "--eval-config", F["ecfg_rec"], "--look-config", look]


# ---------------------------------------------------------------- no fixture

def test_config_loads_and_refuses():
    c = LC.load()
    assert c["ensemble"] == "A1:A1" and c["n_shards"] == 5 and c["oracle_tol"] == 0.1
    assert c["jobs"]["sample"]["ncpus"] * c["n_shards"] + c["jobs"]["finish"]["ncpus"] <= 250
    for over, word in ((dict(candidates_per_window=2000), "exceeds n_post"),
                       (dict(n_shards=0), "n_shards"), (dict(oracle_tol=0), "oracle_tol"),
                       (dict(out_root="relative/path"), "absolute")):
        p = _look_cfg("/tmp/x", **over)
        try:
            LC.load(p)
        except LC.LookRefuse as exc:
            assert word in str(exc), (word, str(exc))
        else:
            raise AssertionError("no refusal for %s" % over)
    d = json.load(open(LC.DEFAULT_CONFIG))
    del d["ann"]
    p = os.path.join(_tmp(), "bad.json")
    json.dump(d, open(p, "w"))
    try:
        LC.load(p)
    except LC.LookRefuse as exc:
        assert "ann" in str(exc)
    else:
        raise AssertionError("no refusal for a missing key")


def test_shard_of_wells():
    s = LC.shard_of_wells([9, 3, 3, 1, 7, 5, 9], 2)
    assert s == {1: 0, 3: 1, 5: 0, 7: 1, 9: 0}, s
    assert set(LC.shard_of_wells(range(30), 5).values()) == set(range(5))
    assert LC.shard_of_wells([4], 1) == {4: 0}


# ---------------------------------------------------------------- the launcher

def test_inspect():
    F = _fixture()
    rc, out = _run(_args(F, _look_cfg(os.path.join(_tmp(), "o"))) + ["--inspect"])
    assert rc == 0, out
    assert "LOOK INSPECT OK" in out
    assert out.count("  cls ") == 3 and "shard 0: 6 well(s)" in out and "shard 1: 6 well(s)" in out, out


def test_dry_run():
    F = _fixture()
    root = os.path.join(_tmp(), "o")
    rc, out = _run(_args(F, _look_cfg(root)) + ["--control-cls", "0", "--dry-run"])
    assert rc == 0, out
    assert "LOOK DRY RUN: 3 job(s) would be submitted" in out, out
    assert "depend=afterok:<lk_s0>:<lk_s1>" in out, out
    assert out.count("look_sample.py") == 2 and out.count("look_finish.py") == 1
    assert "--shard 0" in out and "--shard 1" in out and "--control-cls 0" in out
    assert "select=1:ncpus=48:mem=96gb" in out and "select=1:ncpus=4:mem=32gb" in out
    assert not os.path.exists(root), "a dry run wrote %s" % root


def test_refusals():
    F = _fixture()
    root = os.path.join(_tmp(), "o")
    rc, out = _run(_args(F, _look_cfg(root)) + ["--control-cls", "7", "--dry-run"])
    assert rc == 3 and "REFUSE" in out and "not a class" in out, out
    rc, out = _run(_args(F, _look_cfg(root, ensemble="NOPE:A1")) + ["--inspect"])
    assert rc == 3 and "REFUSE" in out, out
    rc, out = _run(_args(F, _look_cfg(root, n_shards=13)) + ["--control-cls", "0", "--dry-run"])
    assert rc == 3 and "no well" in out, out
    rc, out = _run(_args(F, _look_cfg(root)))
    assert rc == 2, out
    look = _look_cfg(root)
    npz, js = LC.sample_paths(LC.load(look), 1)
    os.makedirs(os.path.dirname(js))
    open(js, "w").write("{}")
    rc, out = _run(_args(F, look) + ["--control-cls", "0", "--dry-run"])
    assert rc == 3 and "already sampled" in out, out
    rc, out = _run(_args(F, look) + ["--control-cls", "0", "--dry-run", "--force"])
    assert rc == 0, out


def test_submit_fake_qsub():
    F = _fixture()
    d = _tmp()
    root = os.path.join(d, "o")
    qsub = os.path.join(d, "qsub")
    record = os.path.join(d, "qsub_calls.txt")
    with open(qsub, "w") as fh:
        fh.write("#!/bin/bash\necho \"$@\" >> %s\nn=$(wc -l < %s)\necho \"100$n.pbsserver\"\n"
                 % (record, record))
    os.chmod(qsub, os.stat(qsub).st_mode | stat.S_IEXEC)
    import pbs
    old = pbs.QSUB
    pbs.QSUB = qsub
    try:
        rc, out = _run(_args(F, _look_cfg(root)) + ["--control-cls", "1"])
    finally:
        pbs.QSUB = old
    assert rc == 0, out
    assert "LOOK SUBMIT OK: 3 job(s) submitted" in out, out
    calls = open(record).read().splitlines()
    assert len(calls) == 3, calls
    assert "depend=afterok:1001.pbsserver:1002.pbsserver" in calls[2], calls[2]
    jd = os.path.join(root, "jobs")
    argv0 = open(os.path.join(jd, "lk_s0.argv")).read().splitlines()
    assert argv0[1].endswith("look_sample.py") and argv0[-3:] == ["0", "--ncpus", "48"], argv0
    argvf = open(os.path.join(jd, "lk_finish.argv")).read().splitlines()
    assert argvf[1].endswith("look_finish.py") and argvf[-2:] == ["--control-cls", "1"], argvf
    sub = json.load(open(os.path.join(jd, "submitted.json")))
    assert sub["sample_jobs"] == ["1001.pbsserver", "1002.pbsserver"], sub


def test_samples_only():
    """[D-304] --samples-only: the sampling jobs alone, no finish, no control class."""
    F = _fixture()
    d = _tmp()
    root = os.path.join(d, "o")
    rc, out = _run(_args(F, _look_cfg(root)) + ["--samples-only", "--dry-run"])
    assert rc == 0, out
    assert "LOOK DRY RUN: 2 job(s) would be submitted" in out, out
    assert out.count("look_sample.py") == 2 and "look_finish.py" not in out, out
    assert "--control-cls" not in out and "depend=afterok" not in out, out
    assert "the samples only (no finish job)" in out, out
    assert not os.path.exists(root), "a dry run wrote %s" % root
    # with --control-cls or --hier: the arguments are refused
    rc, out = _run(_args(F, _look_cfg(root)) + ["--samples-only", "--control-cls", "0"])
    assert rc == 2, (rc, out)
    rc, out = _run(_args(F, _look_cfg(root)) + ["--samples-only", "--hier", "--dry-run"])
    assert rc == 2 and "--hier needs --control-cls" in out, (rc, out)
    qsub = os.path.join(d, "qsub")
    record = os.path.join(d, "qsub_calls.txt")
    with open(qsub, "w") as fh:
        fh.write("#!/bin/bash\necho \"$@\" >> %s\nn=$(wc -l < %s)\necho \"100$n.pbsserver\"\n"
                 % (record, record))
    os.chmod(qsub, os.stat(qsub).st_mode | stat.S_IEXEC)
    import pbs
    old = pbs.QSUB
    pbs.QSUB = qsub
    try:
        rc, out = _run(_args(F, _look_cfg(root)) + ["--samples-only"])
    finally:
        pbs.QSUB = old
    assert rc == 0 and "LOOK SUBMIT OK: 2 job(s) submitted" in out, out
    calls = open(record).read().splitlines()
    assert len(calls) == 2 and not any("depend" in c for c in calls), calls
    jd = os.path.join(root, "jobs")
    assert not os.path.exists(os.path.join(jd, "lk_finish.argv"))
    argv1 = open(os.path.join(jd, "lk_s1.argv")).read().splitlines()
    assert argv1[1].endswith("look_sample.py") and "--control-cls" not in argv1, argv1
    sub = json.load(open(os.path.join(jd, "submitted.json")))
    assert sub["samples_only"] is True and sub["control_cls"] is None and sub["n"] == 2, sub


# ---------------------------------------------------------------- --hier

HIER_LEVELS = [{"name": "well", "by": ["well"]}, {"name": "group", "by": ["cls"]}]


def _hier_cfg(root, levels=None, sampled=True, sim=True, **over):
    """A look config with a hier block (levels well -> cls, which nest on
    the fixture), its shards' json present when `sampled`, the gate's
    samples file present when `sim`."""
    d = _tmp()
    simp = os.path.join(d, "sim.npz")
    if sim:
        open(simp, "wb").write(b"x")
    h = {"levels": levels or HIER_LEVELS, "candidates_per_window": 2, "exclude_flagged": True,
         "eval_sim_npz": simp, "replay_levels": ["well", "group"], "replay_seeds": 1,
         "jobs": {"terms": {"ncpus": 6, "mem": "7gb", "walltime": "00:10:00"},
                  "finish": {"ncpus": 3, "mem": "5gb", "walltime": "00:10:00"}}}
    look = _look_cfg(root, hier=h, **over)
    if sampled:
        L = LC.load(look)
        for k in range(2):
            js = LC.sample_paths(L, k)[1]
            os.makedirs(os.path.dirname(js), exist_ok=True)
            open(js, "w").write("{}")
    return look


def test_hier_dry_run():
    F = _fixture()
    root = os.path.join(_tmp(), "o")
    look = _hier_cfg(root)
    rc, out = _run(_args(F, look) + ["--control-cls", "0", "--hier", "--dry-run"])
    assert rc == 0, out
    assert "LOOK HIER DRY RUN: 4 job(s) would be submitted" in out, out
    assert "levels well (12) -> group (3)" in out, out
    assert out.count("look_hier_terms.py") == 3 and out.count("look_hier.py") == 1, out
    assert "depend=afterok:<lk_hg0000>:<lk_hg0001>:<lk_hg0002>" in out, out
    assert "--group 2 --ncpus 6" in out and "--control-cls 0" in out, out
    assert "select=1:ncpus=6:mem=7gb" in out and "select=1:ncpus=3:mem=5gb" in out, out
    assert out.count("  group ") == 3, out
    assert not os.path.exists(LC.hier_paths(LC.load(look))["dir"]), "a dry run wrote"
    assert not os.path.exists(os.path.join(root, "jobs")), "a dry run wrote jobs/"


def test_hier_no_control():
    """[D-316] --no-control --hier: the same jobs, the finish without --control-cls."""
    F = _fixture()
    root = os.path.join(_tmp(), "o")
    look = _hier_cfg(root)
    rc, out = _run(_args(F, look) + ["--no-control", "--hier", "--dry-run"])
    assert rc == 0, out
    assert "LOOK HIER DRY RUN: 4 job(s) would be submitted" in out, out
    assert "no control class" in out and "--control-cls" not in out, out
    assert out.count("look_hier_terms.py") == 3 and out.count("look_hier.py") == 1, out
    assert "depend=afterok:<lk_hg0000>:<lk_hg0001>:<lk_hg0002>" in out, out
    assert not os.path.exists(os.path.join(root, "jobs")), "a dry run wrote jobs/"
    # --no-control without --hier, or with another choice, is refused as arguments
    rc, out = _run(_args(F, look) + ["--no-control", "--dry-run"])
    assert rc == 2 and "--no-control is for --hier" in out, (rc, out)
    rc, out = _run(_args(F, look) + ["--no-control", "--control-cls", "0", "--hier"])
    assert rc == 2, (rc, out)
    rc, out = _run(_args(F, look) + ["--samples-only", "--hier", "--dry-run"])
    assert rc == 2 and "--no-control" in out, (rc, out)


def test_hier_refusals():
    F = _fixture()
    hier = ["--control-cls", "0", "--hier", "--dry-run"]
    rc, out = _run(_args(F, _look_cfg(os.path.join(_tmp(), "o"), hier=None)) + hier)
    assert rc == 3 and "no hier block" in out, out
    rc, out = _run(_args(F, _hier_cfg(os.path.join(_tmp(), "o"), sampled=False)) + hier)
    assert rc == 3 and "not sampled" in out, out
    rc, out = _run(_args(F, _hier_cfg(os.path.join(_tmp(), "o"), sim=False)) + hier)
    assert rc == 3 and "eval_sim_npz" in out, out
    rc, out = _run(_args(F, _hier_cfg(os.path.join(_tmp(), "o"),
                                      levels=[HIER_LEVELS[1], HIER_LEVELS[0]])) + hier)
    assert rc == 3 and "not nested" in out, out
    rc, out = _run(_args(F, _hier_cfg(os.path.join(_tmp(), "o")))
                   + ["--control-cls", "7", "--hier", "--dry-run"])
    assert rc == 3 and "not a class" in out, out
    look = _hier_cfg(os.path.join(_tmp(), "o"))
    js = LC.hier_terms_paths(LC.load(look), 1)[1]
    os.makedirs(os.path.dirname(js))
    open(js, "w").write("{}")
    rc, out = _run(_args(F, look) + hier)
    assert rc == 3 and "already have their terms" in out, out
    rc, out = _run(_args(F, look) + hier + ["--force"])
    assert rc == 0, out


def test_hier_fake_qsub():
    F = _fixture()
    d = _tmp()
    root = os.path.join(d, "o")
    qsub = os.path.join(d, "qsub")
    record = os.path.join(d, "qsub_calls.txt")
    with open(qsub, "w") as fh:
        fh.write("#!/bin/bash\necho \"$@\" >> %s\nn=$(wc -l < %s)\necho \"100$n.pbsserver\"\n"
                 % (record, record))
    os.chmod(qsub, os.stat(qsub).st_mode | stat.S_IEXEC)
    look = _hier_cfg(root)
    import pbs
    old = pbs.QSUB
    pbs.QSUB = qsub
    try:
        rc, out = _run(_args(F, look) + ["--control-cls", "1", "--hier"])
    finally:
        pbs.QSUB = old
    assert rc == 0, out
    assert "LOOK HIER SUBMIT OK: 4 job(s) submitted" in out, out
    calls = open(record).read().splitlines()
    assert len(calls) == 4, calls
    assert "depend=afterok:1001.pbsserver:1002.pbsserver:1003.pbsserver" in calls[3], calls[3]
    assert all("depend" not in c for c in calls[:3]), calls
    jd = os.path.join(root, "jobs")
    a1 = open(os.path.join(jd, "lk_hg0001.argv")).read().splitlines()
    assert a1[1].endswith("look_hier_terms.py") and a1[-4:] == ["--group", "1", "--ncpus", "6"], a1
    af = open(os.path.join(jd, "lk_hier.argv")).read().splitlines()
    assert af[1].endswith("look_hier.py") and af[-2:] == ["--control-cls", "1"], af
    sub = json.load(open(os.path.join(jd, "submitted_hier.json")))
    assert sub["terms_jobs"] == ["1001.pbsserver", "1002.pbsserver", "1003.pbsserver"], sub


# ---------------------------------------------------------------- the runner

TESTS = [test_config_loads_and_refuses, test_shard_of_wells, test_inspect, test_dry_run,
         test_refusals, test_submit_fake_qsub, test_samples_only, test_hier_dry_run,
         test_hier_no_control, test_hier_refusals,
         test_hier_fake_qsub]
NEEDS_FIXTURE = {"test_inspect", "test_dry_run", "test_refusals", "test_submit_fake_qsub",
                 "test_hier_dry_run", "test_hier_refusals", "test_hier_fake_qsub",
                 "test_samples_only", "test_hier_no_control"}


def main():
    rows, fails = [], []
    for t in TESTS:
        try:
            if t.__name__ in NEEDS_FIXTURE:
                import rec_fixture
                rec_fixture.need_training_env()
            t()
            rows.append((t.__name__, "PASS"))
        except unittest.SkipTest as exc:
            rows.append((t.__name__, "SKIP (%s)" % exc))
        except Exception:
            rows.append((t.__name__, "FAIL"))
            fails.append((t.__name__, traceback.format_exc()))
    for d in _TMP:
        shutil.rmtree(d, ignore_errors=True)
    for name, res in rows:
        print("%-32s %s" % (name, res))
    for name, tb in fails:
        print("\n--- %s\n%s" % (name, tb))
    n_pass = sum(1 for _n, r in rows if r == "PASS")
    print("%s: -- %d pass, %d fail, %d skip" % (os.path.basename(__file__), n_pass, len(fails),
                                               len(rows) - n_pass - len(fails)))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
