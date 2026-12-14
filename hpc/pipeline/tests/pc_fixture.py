"""pc_fixture.py -- the shared fixture of the posterior checks' smoke tests
(specs/POSTERIOR_CHECKS.md sec. 6). Orchestrator's file.

Built on rec_fixture's recorded project (ensemble S-A1:A1, M = 2; bank
`real`: 24 windows, 12 wells of 2 windows, 3 classes; p = 10): the first
look's sampling (look_sample, both shards, n_post N_POST) run once, a gate
samples file made from the look's own embeddings, and helpers that write a
checks configuration.

    F = pc_fixture.fixture()
        cfg_rec, ecfg_rec     the pipeline and evaluation configurations
        look                  the look configuration (its samples exist)
        gate_npz              a gate samples file that flags SOME windows
        dir                   a folder of this fixture (do not write in it)
    pc_fixture.checks_config(dirpath, nodes, pairs, **over) -> path
        a checks configuration in `dirpath` (out_root `dirpath`/out), levels
        well by [well] and group by [cls], exclude_flagged False, small grids
    pc_fixture.WELL(k), GROUP(c), WINDOW(r)   node labels

REC_FIXTURE=<dir> reuses a built rec_fixture; PC_FIXTURE=<dir> keeps this
fixture's own folder between processes (it is built there when absent).
Needs torch and sbi (as rec_fixture). Pure ASCII.
"""

import json
import os
import shutil
import sys
import tempfile

import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
_PIPE = os.path.dirname(_HERE)
for _p in (_HERE, os.path.join(_PIPE, "posterior_checks"),
           os.path.join(_PIPE, "projects", "linddup", "first_look")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

ENSEMBLE = "S-A1:A1"
N_POST, K, N_SHARDS, SEED = 40, 3, 2, 11
LEVELS = [{"name": "well", "by": ["well"]}, {"name": "group", "by": ["cls"]}]
_FIX = {}


def WELL(k):
    return "well:well=%d" % int(k)


def GROUP(c):
    return "group:cls=%d" % int(c)


def WINDOW(r):
    return "window:row=%d" % int(r)


def _look_config(d, out_root):
    cfg = {"ensemble": ENSEMBLE, "bank": None, "out_root": out_root, "seed": SEED,
           "n_post": N_POST, "batch_rows": 5, "candidates_per_window": K, "oracle_rows": 8,
           "oracle_tol": 2e-3, "sim_ref_max_rows": 12, "sim_ref_rows_per_network": 3,
           "n_shards": N_SHARDS,
           "ann": {"campaign_root": os.path.join(d, "no_campaign"), "n_iter_files": 1},
           "jobs": {"queue": "test",
                    "sample": {"ncpus": 2, "mem": "2gb", "walltime": "00:10:00"},
                    "finish": {"ncpus": 1, "mem": "1gb", "walltime": "00:10:00"}}}
    path = os.path.join(d, "look_config.json")
    with open(path, "w") as fh:
        json.dump(cfg, fh, indent=1)
    return path


def _gate_npz(path, z):
    """A gate samples file (gate_role, z_idx, z) whose reference, rank and
    null sets are noisy copies of the embeddings of the FIRST HALF of the
    look's windows: the gate then tends to flag windows of the second half."""
    import ev_gate
    rng = np.random.default_rng(5)
    M, n, d = z.shape
    half = z[:, : n // 2]
    sets, roles = [], []
    for role, reps in ((ev_gate.ROLE_REF, 6), (ev_gate.ROLE_RANK, 6), (ev_gate.ROLE_NULL, 6)):
        a = np.concatenate([half + 0.02 * rng.standard_normal(half.shape) for _ in range(reps)],
                           axis=1)
        sets.append(a)
        roles += [role] * a.shape[1]
    zz = np.concatenate(sets, axis=1).astype(np.float32)
    np.savez(path, gate_role=np.asarray(roles, dtype=np.int64),
             z_idx=np.arange(zz.shape[1], dtype=np.int64), z=zz)


def fixture():
    """The fixture dict (module docstring), built once per process."""
    if _FIX:
        return _FIX
    import rec_fixture
    R = rec_fixture.fixture()
    given = os.environ.get("PC_FIXTURE", "").strip()
    d = os.path.abspath(given) if given else tempfile.mkdtemp(prefix="pc_fixture_")
    os.makedirs(d, exist_ok=True)
    out = os.path.join(d, "look_out")
    look = _look_config(d, out)
    done = os.path.join(d, "BUILT")
    if not os.path.isfile(done):
        import look_sample
        for k in range(N_SHARDS):
            lines = []
            look_sample.run(R["cfg_rec"], R["ecfg_rec"], look, k, log=lines.append)
            assert lines[-1].startswith("LOOK SAMPLE OK: shard %d/" % k), lines[-3:]
        import look_common as LC
        import look_hier
        win, _js, _sh = look_hier._look_windows(LC.load(look))
        _gate_npz(os.path.join(d, "gate_sim.npz"), win["z"])
        open(done, "w").write("ok\n")
    _FIX.update(cfg_rec=R["cfg_rec"], ecfg_rec=R["ecfg_rec"], look=look,
                gate_npz=os.path.join(d, "gate_sim.npz"), dir=d, rec=R)
    return _FIX


def checks_config(dirpath, nodes, pairs=(), **over):
    """Writes a checks configuration in `dirpath` and returns its path.
    Defaults: levels LEVELS, exclude_flagged False (no gate file), out_root
    `dirpath`/out, small grids and point counts (fast); `over` replaces
    top-level keys (a dict value replaces the whole block)."""
    F = fixture()
    os.makedirs(dirpath, exist_ok=True)
    cfg = {"look_config": F["look"], "out_root": os.path.join(dirpath, "out"),
           "levels": LEVELS, "nodes": list(nodes), "pairs": [list(p) for p in pairs],
           "exclude_flagged": False, "eval_sim_npz": None, "physical": None,
           "ess_min": 5.0, "max_pool": 20000, "max_points": 4096,
           "marginals": {"bins": 10, "quantiles": [0.05, 0.5, 0.95], "member_repeat": True},
           "conditional": {"grid": 6, "n_points": 3, "grid_1d": 12, "member_repeat": False,
                           "seed": 0},
           "cross": {"grid_1d": 12, "n_ref": 4, "seed": 0}}
    cfg.update(over)
    path = os.path.join(dirpath, "checks.json")
    with open(path, "w") as fh:
        json.dump(cfg, fh, indent=1)
    return path


def copy_tree(src, dst):
    """shutil.copytree for tests that need a private copy of an out_root."""
    shutil.copytree(src, dst)
    return dst
