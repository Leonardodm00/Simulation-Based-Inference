"""Spec tests of block N5 (pc_figures.py), the launcher (submit_checks.py)
and the end-to-end chain, specs/POSTERIOR_CHECKS.md "Block N5", "The
launcher", sec. 3 (configuration) and sec. 4 (conventions). Integration
tester, 2026-12-14.

- determinism: two runs of the real chain into two folders give identical
  arrays and CSV values;
- the launcher -> every block's command line: the `command:` lines of
  `submit_checks.py --dry-run` are executed in order and reproduce the run;
- swappability: physical (a log axis), ess_min and the conditional member
  repeat changed through the configuration only; the (M7) coordinates
  recomputed here.

Run: REC_FIXTURE=<dir> PC_FIXTURE=<dir> python3 -m pytest -q tests/spec/test_spec_blockN5_launcher_e2e.py
"""

import glob
import json
import os
import shlex
import subprocess
import sys
import tempfile

import numpy as np
from numpy.testing import assert_allclose, assert_array_equal
from scipy.stats import wasserstein_distance

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import spec_pc_world as SW  # noqa: E402
import pc_common as PC  # noqa: E402


def _arrays(out):
    res = {}
    for f in sorted(glob.glob(os.path.join(out, "*", "*.npz"))):
        z = np.load(f)
        for k in z.files:
            res[(os.path.relpath(f, out), k)] = z[k]
    for f in sorted(glob.glob(os.path.join(out, "*", "*.csv"))):
        res[(os.path.relpath(f, out), "text")] = open(f).read()
    return res


def test_figures_contract():
    W = SW.world()
    fd = os.path.join(W["out"], "figures")
    js = json.load(open(os.path.join(fd, "figures.json")))
    assert js["schema"] == "posterior_checks_figures/1"
    names = sorted(f["name"] if isinstance(f, dict) else f[0] for f in js["figures"])
    slug = PC.slug
    exp = (["contraction.png"]
           + ["conditional_%s.png" % slug(n) for n in SW.NODES]
           + ["marginals_%s__vs__%s.png" % (slug(a), slug(b)) for a, b in SW.PAIRS]
           + ["cross_%s__vs__%s.png" % (slug(a), slug(b)) for a, b in SW.PAIRS])
    assert names == sorted(exp)
    from PIL import Image
    for n in names:
        im = Image.open(os.path.join(fd, n))
        im.verify()
    assert "PC FIGURES OK: %d figure(s), 0 skipped" % len(exp) in W["log"] or W["log"] == "x\n"


def test_determinism_two_runs():
    W = SW.world()
    d2 = tempfile.mkdtemp(prefix="spec_pc_det_")
    c2 = SW.make_checks(d2)
    SW.run_chain(c2)
    A, B = _arrays(W["out"]), _arrays(json.load(open(c2))["out_root"])
    assert sorted(A) == sorted(B)
    for k in A:
        if k[1] == "text":
            assert A[k] == B[k], k
        else:
            assert_array_equal(A[k], B[k], err_msg=str(k))


def test_launcher_command_lines_run_the_chain():
    W = SW.world()
    F = W["F"]
    d = tempfile.mkdtemp(prefix="spec_pc_launch_")
    checks = SW.make_checks(d)
    r = subprocess.run([sys.executable, os.path.join(SW.PCDIR, "submit_checks.py"), "--config",
                        F["cfg_rec"], "--eval-config", F["ecfg_rec"], "--checks", checks,
                        "--dry-run"], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    assert not os.path.exists(json.load(open(checks))["out_root"])     # writes nothing
    cmds = [shlex.split(l.split("command:", 1)[1]) for l in r.stdout.splitlines()
            if l.strip().startswith("command:")]
    assert len(cmds) == len(SW.NODES) * 2 + len(SW.PAIRS) + 2
    for c in cmds:                     # the qsub order respects the afterok chain
        rr = subprocess.run([sys.executable] + c[1:], capture_output=True, text=True,
                            env=dict(os.environ, MPLBACKEND="Agg"))
        assert rr.returncode == 0, (c, rr.stdout[-2000:], rr.stderr[-2000:])
    A, B = _arrays(W["out"]), _arrays(json.load(open(checks))["out_root"])
    assert sorted(A) == sorted(B)
    for k in A:
        if k[1] != "text":
            assert_array_equal(A[k], B[k], err_msg=str(k))


def test_swap_physical_ess_min_member_repeat():
    W = SW.world()
    d = tempfile.mkdtemp(prefix="spec_pc_swap_")
    cc = dict(W["cfg"]["conditional"], member_repeat=True)
    phys = {"log_axes": ["phi0"], "units": dict(("phi%d" % k, "u%d" % k) for k in range(10))}
    checks = SW.make_checks(d, physical=phys, ess_min=30.0, conditional=cc)
    log = SW.run_chain(checks)
    out = json.load(open(checks))["out_root"]
    mj = json.load(open(os.path.join(out, "marginals", "marginals.json")))
    # ESS: windows 40, well ~24.8, group ~5.7 (spec_pc_world) -> well and group unreliable at 30
    assert sorted(mj["unreliable_nodes"]) == sorted([SW.NODES[2], SW.NODES[3]])
    rows = SW.read_csv(os.path.join(out, "marginals", "marginals_nodes.csv"))
    for r in rows:
        if r["axis"] == "phi0":
            # (E6)/(M7): v = exp(t) on a log axis; the median maps
            assert_allclose(float(r["q50_v"]), np.exp(float(r["q50_t"])), rtol=1e-12)
            assert r["unit"] == "u0"
        if r["axis"] == "phi1":
            assert_allclose(float(r["q50_v"]), float(r["q50_t"]), rtol=1e-12)
    prs = SW.read_csv(os.path.join(out, "marginals", "marginals_pairs.csv"))
    a, _ = SW.node_files(SW.PAIRS[0][0])
    b, _ = SW.node_files(SW.PAIRS[0][1])
    r = [x for x in prs if x["a"] == SW.PAIRS[0][0] and x["member"] == "-1" and x["axis"] == "phi0"][0]
    ua, ub = np.exp(a["pool_u"][:, 0].astype(np.float64)), np.exp(b["pool_u"][:, 0].astype(np.float64))
    assert_allclose(float(r["w1_v"]), wasserstein_distance(ua, ub, SW.wbar(a["logw"]),
                                                           SW.wbar(b["logw"])), rtol=1e-9)
    assert r["reliable"] == "False"
    # the conditional member repeat: arrays present with the spec's shapes
    z = np.load(os.path.join(out, "conditional", "cond_%s.npz" % PC.slug(SW.NODES[2])))
    assert z["rho_mean_member"].shape == (2, 10, 10) and z["rho_n_member"].shape == (2, 10, 10)
    # cross CSV: _v = to_physical of the _t value
    cs = SW.read_csv(os.path.join(out, "cross", "cross_%s__vs__%s.csv" % tuple(PC.slug(x) for x in SW.PAIRS[0])))
    assert_allclose(float(cs[0]["mean_a_v"]), np.exp(float(cs[0]["mean_a_t"])), rtol=1e-12)
    assert "PC FIGURES OK" in log
