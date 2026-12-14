"""Smoke test of posterior_checks/submit_checks.py (specs/POSTERIOR_CHECKS.md,
"The launcher"): --list-nodes, the dry run's chain and dependencies, the
refusals, and a submission through a fake qsub.

Run:  REC_FIXTURE=<dir> [PC_FIXTURE=<dir>] python3 hpc/pipeline/tests/test_smoke_pc_submit.py
"""

import contextlib
import io
import json
import os
import stat
import sys
import tempfile
import traceback

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ["SKIP_CONDA"] = "1"
import pc_fixture as PF  # noqa: E402

import pc_common as PC  # noqa: E402
import submit_checks as SC  # noqa: E402

JOBS = dict((k, {"ncpus": 2 + i, "mem": "%dgb" % (3 + i), "walltime": "00:10:00"})
            for i, k in enumerate(SC.KINDS))


def _world(**over):
    F = PF.fixture()
    c0 = PC.load(PF.checks_config(tempfile.mkdtemp(prefix="pc_sub_"), [PF.WELL(0)]))
    W = PC.windows(c0, F["ecfg_rec"])
    w, g = sorted(set(W["well"].tolist())), sorted(set(W["cls"].tolist()))
    nodes = [PF.WELL(w[0]), PF.WELL(w[5]), PF.GROUP(g[0]), PF.WINDOW(int(W["rows"][3]))]
    d = tempfile.mkdtemp(prefix="pc_sub_")
    kw = dict(jobs=JOBS)
    kw.update(over)
    ch = PF.checks_config(d, nodes, [[nodes[0], nodes[1]], [nodes[2], nodes[0]]], **kw)
    return F, d, ch, nodes


def _run(F, ch, *a):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = SC.main(["--config", F["cfg_rec"], "--eval-config", F["ecfg_rec"], "--checks", ch]
                     + list(a))
    return rc, buf.getvalue()


def test_list_nodes():
    F, d, ch, nodes = _world()
    rc, out = _run(F, ch, "--list-nodes")
    assert rc == 0 and "PC LIST OK: 39 label(s)" in out, out[-300:]      # 3 + 12 + 24
    assert "level group (by cls): 3 node(s)" in out and "level well (by well): 12 node(s)" in out
    for lab in nodes:
        assert ("  %s\t" % lab) in out, lab
    assert not os.path.exists(os.path.join(d, "out"))


def test_dry_run():
    F, d, ch, nodes = _world()
    rc, out = _run(F, ch, "--dry-run")
    assert rc == 0 and "PC DRY RUN: 12 job(s) would be submitted" in out, out[-400:]
    assert out.count("pc_nodes.py") == 4 and out.count("pc_conditional.py") == 4
    assert out.count("pc_cross.py") == 2 and "pc_marginals.py" in out and "pc_figures.py" in out
    assert "depend=afterok:<pc_n000>:<pc_n001>:<pc_n002>:<pc_n003>" in out      # marginals
    assert "depend=afterok:<pc_n002>:<pc_n000>" in out                           # the second pair
    assert ("depend=afterok:<pc_marg>:<pc_c000>:<pc_c001>:<pc_c002>:<pc_c003>:<pc_x000>:"
            "<pc_x001>") in out                                                   # figures
    assert "--pair %s %s" % (nodes[2], nodes[0]) in out
    assert "select=1:ncpus=2:mem=3gb" in out and "select=1:ncpus=6:mem=7gb" in out
    # the cost line: S (p (p-1)/2 G^2 + p G1) x used x M = 3 (45 36 + 10 12) 2 2 for a well
    assert "node %s: 2 used window(s); conditional correlations: 2.09e+04" % nodes[0] in out, out
    assert not os.path.exists(os.path.join(d, "out")), "a dry run wrote"
    rc, out = _run(F, ch, "--dry-run", "--skip-conditional", "--skip-cross")
    assert rc == 0 and "PC DRY RUN: 6 job(s)" in out and "depend=afterok:<pc_marg> " in out, out


def test_refusals():
    F, d, ch, nodes = _world()
    F2, d2, ch2, _n = _world(jobs={"nodes": JOBS["nodes"]})
    rc, out = _run(F2, ch2, "--dry-run")
    assert rc == 3 and "jobs lacks" in out, out
    cfg = PC.load(ch)
    js = PC.node_paths(cfg, nodes[1])[1]
    os.makedirs(os.path.dirname(js))
    open(js, "w").write("{}")
    rc, out = _run(F, ch, "--dry-run")
    assert rc == 3 and "already have their file" in out, out
    rc, out = _run(F, ch, "--dry-run", "--force")
    assert rc == 0, out
    # a node whose windows are all flagged
    c0 = PC.load(PF.checks_config(tempfile.mkdtemp(), [PF.WELL(0)], exclude_flagged=True,
                                  eval_sim_npz=F["gate_npz"]))
    W = PC.windows(c0, F["ecfg_rec"])
    dead = [w for w in sorted(set(W["well"].tolist()))
            if PC.node_windows(W, PF.WELL(w))[1].size == 0]
    assert dead, "the fixture's gate leaves no well without a used window"
    ch3 = PF.checks_config(tempfile.mkdtemp(), [PF.WELL(dead[0])], jobs=JOBS,
                           exclude_flagged=True, eval_sim_npz=F["gate_npz"])
    rc, out = _run(F, ch3, "--dry-run")
    assert rc == 3 and "no used window" in out, out
    assert SC.main([]) == 2


def test_fake_qsub():
    F, d, ch, nodes = _world()
    q = os.path.join(d, "qsub")
    rec = os.path.join(d, "calls.txt")
    with open(q, "w") as fh:
        fh.write("#!/bin/bash\necho \"$@\" >> %s\nn=$(wc -l < %s)\necho \"100$n.pbsserver\"\n"
                 % (rec, rec))
    os.chmod(q, os.stat(q).st_mode | stat.S_IEXEC)
    import pbs
    old, pbs.QSUB = pbs.QSUB, q
    try:
        rc, out = _run(F, ch)
    finally:
        pbs.QSUB = old
    assert rc == 0 and "PC SUBMIT OK: 12 job(s) submitted" in out, out[-400:]
    calls = open(rec).read().splitlines()
    assert len(calls) == 12
    assert "depend=afterok:1001.pbsserver:1002.pbsserver:1003.pbsserver:1004.pbsserver" in calls[4]
    assert "depend=afterok:1001.pbsserver " in calls[5] + " "          # pc_c000 after pc_n000
    assert "depend=afterok:1003.pbsserver:1001.pbsserver" in calls[10]  # pc_x001
    jd = os.path.join(d, "out", "jobs")
    a = open(os.path.join(jd, "pc_x001.argv")).read().splitlines()
    assert a[1].endswith("pc_cross.py") and a[-5:-2] == ["--pair", nodes[2], nodes[0]], a
    sub = json.load(open(os.path.join(jd, "submitted.json")))
    assert sub["n"] == 12 and sub["jobs"]["pc_fig"] == "10012.pbsserver", sub


TESTS = [test_list_nodes, test_dry_run, test_refusals, test_fake_qsub]

if __name__ == "__main__":
    bad = 0
    for t in TESTS:
        try:
            t()
            print("PASS   %s" % t.__name__)
        except Exception:
            bad += 1
            print("FAIL   %s" % t.__name__)
            traceback.print_exc()
    print("-- %d pass, %d fail" % (len(TESTS) - bad, bad))
    sys.exit(1 if bad else 0)
