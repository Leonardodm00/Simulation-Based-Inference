"""spec_pc_world.py -- a real run of the posterior checks for the spec tests
(specs/POSTERIOR_CHECKS.md). Written by the integration tester, 2026-12-14.

world() runs, through the real entry points (subprocesses), the chain
pc_nodes --all -> pc_marginals -> pc_conditional --all -> pc_cross --all ->
pc_figures on the shared fixture (pc_fixture, REC_FIXTURE / PC_FIXTURE set,
both read-only), into a fresh folder, once per process (or reuses
SPEC_PC_WORLD=<dir> if it holds a finished run). Nodes: two windows, a well
whose windows are both used, a group containing that well (5 used windows
after the gate); pairs (well, group) where B contains A, and (window, well).
The gate file of the fixture is used with exclude_flagged true.

Also: read_shards() reads the first look's shards directly (numpy only), to
give expected values that do not go through the code under test.
Pure ASCII.
"""

import glob
import json
import os
import subprocess
import sys
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
TESTS = os.path.dirname(HERE)
PIPE = os.path.dirname(TESTS)
PCDIR = os.path.join(PIPE, "posterior_checks")
for _p in (TESTS, PCDIR, os.path.join(PIPE, "projects", "linddup", "first_look")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import pc_fixture as PF  # noqa: E402

NODES = [PF.WINDOW(2), PF.WINDOW(4), PF.WELL(1), PF.GROUP(2)]
PAIRS = [(PF.WELL(1), PF.GROUP(2)), (PF.WINDOW(4), PF.WELL(1))]
JOBS = dict((k, {"ncpus": 1, "mem": "1gb", "walltime": "00:10:00"})
            for k in ("nodes", "marginals", "conditional", "cross", "figures"))
_W = {}


def make_checks(d, **over):
    F = PF.fixture()
    kw = dict(exclude_flagged=True, eval_sim_npz=F["gate_npz"], jobs=JOBS)
    kw.update(over)
    return PF.checks_config(d, NODES, PAIRS, **kw)


def run_chain(checks, extra_env=None):
    """Runs the five entry points; returns the concatenated stdout. Raises
    on a non-zero exit."""
    F = PF.fixture()
    A = ["--config", F["cfg_rec"], "--eval-config", F["ecfg_rec"], "--checks", checks]
    cmds = [["pc_nodes.py"] + A + ["--all", "--ncpus", "1"],
            ["pc_marginals.py", "--checks", checks],
            ["pc_conditional.py"] + A + ["--all", "--ncpus", "1"],
            ["pc_cross.py"] + A + ["--all", "--ncpus", "1"],
            ["pc_figures.py", "--checks", checks]]
    env = dict(os.environ, MPLBACKEND="Agg")
    env.update(extra_env or {})
    out = []
    for c in cmds:
        r = subprocess.run([sys.executable, os.path.join(PCDIR, c[0])] + c[1:], env=env,
                           capture_output=True, text=True)
        out.append(r.stdout)
        if r.returncode != 0:
            raise RuntimeError("%s exit %d\n%s\n%s" % (c[0], r.returncode, r.stdout[-3000:],
                                                       r.stderr[-3000:]))
    return "\n".join(out)


def world():
    if _W:
        return _W
    F = PF.fixture()
    d = os.environ.get("SPEC_PC_WORLD", "").strip()
    if d and os.path.isfile(os.path.join(d, "DONE")):
        checks = os.path.join(d, "checks.json")
        log = open(os.path.join(d, "DONE")).read()
    else:
        d = d or tempfile.mkdtemp(prefix="spec_pc_world_")
        checks = make_checks(d)
        log = run_chain(checks)
        open(os.path.join(d, "DONE"), "w").write(log)
    cfg = json.load(open(checks))
    _W.update(dir=d, checks=checks, cfg=cfg, out=cfg["out_root"], log=log, F=F)
    return _W


def read_shards():
    """dict bank row -> (draws (n_post, p) float32, logq (n_post,) float32,
    well, cls, contaminated) and draw_member, read from the look's shards
    with numpy."""
    F = PF.fixture()
    look = json.load(open(F["look"]))
    by_row, dm = {}, None
    for f in sorted(glob.glob(os.path.join(look["out_root"], "samples", "look_sample_s*.npz"))):
        z = np.load(f)
        dm = z["draw_member"] if dm is None else dm
        assert np.array_equal(dm, z["draw_member"])
        for i, r in enumerate(z["rows"]):
            by_row[int(r)] = dict(draws=z["draws"][i], logq=z["logq_draws"][i],
                                  well=int(z["well"][i]), cls=int(z["cls"][i]),
                                  contaminated=bool(z["contaminated"][i]))
    return by_row, np.asarray(dm)


def node_files(label):
    W = world()
    import pc_common as PC
    s = PC.slug(label)
    a = dict(np.load(os.path.join(W["out"], "nodes", "node_%s.npz" % s)))
    js = json.load(open(os.path.join(W["out"], "nodes", "node_%s.json" % s)))
    return a, js


def wbar(logw):
    """Normalised weights from log weights (P3), numpy only: exp(logw -
    max) over the finite entries, 0 elsewhere."""
    lw = np.asarray(logw, dtype=np.float64)
    ok = np.isfinite(lw)
    w = np.zeros_like(lw)
    w[ok] = np.exp(lw[ok] - lw[ok].max())
    return w / w.sum()


def read_csv(path):
    import csv
    with open(path) as fh:
        return list(csv.DictReader(fh))
