"""Shared set-up for the tester's spec tests of specs/LINDDUP_FIRST_LOOK.md
sec. 7 (blocks L4, L5, the hier helpers of look_common and the launcher
`submit_look.py --hier`). Written by the independent integration tester
(2026-12-13); not pipeline code.

Everything runs on rec_fixture's recorded project (REC_FIXTURE=<dir>, read
only). The fixture's real bank: 24 windows, wells 0..11 of 2 windows each,
donors 0..5 of 2 wells each, cls in {0, 1, 2}, subregion 0, batch 0,
rep_group -1, axes phi0..phi9 on [0, 1]. The chain levels used here:

    region by [well, subregion] -> well by [well] -> donor by [donor]
        -> group by [cls]

(4 levels, so (H6)/(H7) are exercised at L >= 3; donor nests in cls on the
fixture). Every output goes under temporary folders.

Two inputs the fixture lacks are synthesised here, in the contract's format:
- the gate's rows (`hier.eval_sim_npz`: gate_role, z_idx, z), z taken from
  the fixture evaluation's S-A1_A1_sim.npz embeddings (2 members, d_z 8);
- an ANN campaign (sweep_*/manifest.json, topo_*/iter_*.json) whose free
  axes are phi0..phi8 and whose conn_prob is the bank's phi9 -- block L2's
  checks need an axis named conn_prob, so the L1 shards' json `axes.names`
  is renamed phi9 -> conn_prob in the copy that L5 reads (L4 reads only the
  npz and json keys n_post, M, ensemble, bank, which are untouched).

Pure ASCII, LF only.
"""

import csv
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
TESTS = os.path.abspath(os.path.join(HERE, ".."))
PIPE = os.path.abspath(os.path.join(TESTS, ".."))
EVAL = os.path.join(PIPE, "evaluation")
LOOK = os.path.join(PIPE, "projects", "linddup", "first_look")
for _p in (TESTS, EVAL, LOOK):
    if _p not in sys.path:
        sys.path.insert(0, _p)

PYTHON = sys.executable
L1_CLI = os.path.join(LOOK, "look_sample.py")
L4_CLI = os.path.join(LOOK, "look_hier_terms.py")
L5_CLI = os.path.join(LOOK, "look_hier.py")
L2_CLI = os.path.join(LOOK, "look_vectors.py")
SUBMIT_CLI = os.path.join(LOOK, "submit_look.py")

ENSEMBLE = "S-A1:A1"
N_POST, K, N_SHARDS = 20, 3, 2
LEVELS4 = [{"name": "region", "by": ["well", "subregion"]},
           {"name": "well", "by": ["well"]},
           {"name": "donor", "by": ["donor"]},
           {"name": "group", "by": ["cls"]}]
BANK_COLS = ("cls", "donor", "well", "batch", "subregion", "window_idx", "rep_group")
CONN = "conn_prob"

_TMP = []
_CACHE = {}


def tmpdir(prefix):
    d = tempfile.mkdtemp(prefix="spec_hier_%s_" % prefix)
    _TMP.append(d)
    return d


def cleanup():
    """Removes every folder made here and forgets the cached L1 run (each
    test module calls it at its end)."""
    while _TMP:
        shutil.rmtree(_TMP.pop(), ignore_errors=True)
    _CACHE.clear()


def fixture():
    """rec_fixture.fixture(); skips (pytest) without REC_FIXTURE / sbi."""
    import pytest
    if not os.environ.get("REC_FIXTURE"):
        pytest.skip("REC_FIXTURE not set (the tester runs with the built fixture)")
    import rec_fixture
    try:
        return rec_fixture.fixture()
    except Exception as exc:  # unittest.SkipTest without the training env
        if type(exc).__name__ == "SkipTest":
            pytest.skip(str(exc))
        raise


def snapshot(root):
    out = {}
    for a, _b, fs in os.walk(root):
        for f in fs:
            p = os.path.join(a, f)
            st = os.stat(p)
            out[os.path.relpath(p, root)] = (st.st_size, st.st_mtime_ns)
    return out


# ------------------------------------------------------------- the inputs

def write_gate_npz(path, roles=None):
    """The gate's rows in the evaluation samples' format: z (M, n_z, d_z)
    from the fixture's S-A1_A1_sim.npz, z_idx = 0..n_z-1 and gate_role
    (n_sim = n_z + 2 rows, the last two ROLE_NONE so that z_idx is a real
    index). Default roles: 6 reference, 5 rank, 5 null rows."""
    import ev_gate
    F = fixture()
    src = os.path.join(F["root"], "evaluation_test", "samples", "S-A1_A1_sim.npz")
    with np.load(src) as z:
        zz = np.asarray(z["z"], dtype=np.float32)
    n_z = zz.shape[1]
    if roles is None:
        roles = ([ev_gate.ROLE_REF] * 6 + [ev_gate.ROLE_RANK] * 5 + [ev_gate.ROLE_NULL] * 5)
    assert len(roles) == n_z
    gate_role = np.asarray(list(roles) + [ev_gate.ROLE_NONE] * 2, dtype=np.int8)
    np.savez(path, gate_role=gate_role, z_idx=np.arange(n_z, dtype=np.int64), z=zz)
    return path


def write_campaign(root, names, bounds, n_dims=20, n_topos=2, n_iters=2):
    """A synthetic ANN campaign whose free axes are `names` minus conn_prob:
    the free axis k sits in column 2k+1 (so free and constant columns
    interleave), the even free axes are log axes, units 'nS', 'm V', '1/s'
    rotating; constant columns equal across files; params = s_k f_k(theta)
    with s_k = 1 + 0.1 k. Returns dict(cols, log, units, s, theta_const,
    params_const) for the tester's own mapping."""
    free = [nm for nm in names if nm != CONN]
    cols = dict((nm, 2 * i + 1) for i, nm in enumerate(free))
    assert max(cols.values()) < n_dims
    pnames = ["c%02d" % i for i in range(n_dims)]
    for nm, c in cols.items():
        pnames[c] = nm
    units = ["u%d" % i for i in range(n_dims)]
    unit_cycle = ("nS", "m V", "1/s")
    for i, nm in enumerate(free):
        units[cols[nm]] = unit_cycle[i % 3]
    log_idx = sorted(cols[nm] for i, nm in enumerate(free) if i % 2 == 0)
    pbt = [[-1.0, 1.0] for _ in range(n_dims)]
    b = np.asarray(bounds, dtype=np.float64)
    for k, nm in enumerate(names):
        if nm != CONN:
            pbt[cols[nm]] = [float(b[k, 0]), float(b[k, 1])]
    manifest = {"param_names": pnames, "param_units": units, "param_bounds_theta": pbt,
                "log_param_indices": log_idx, "active_indices": sorted(cols.values()),
                "n_dims": n_dims}
    theta_const = np.arange(n_dims, dtype=np.float64) * 0.5 + 0.25
    params_const = np.arange(n_dims, dtype=np.float64) * 3.0 + 1.0
    s = dict((nm, 1.0 + 0.1 * i) for i, nm in enumerate(free))
    rng = np.random.default_rng(7)
    sweep = os.path.join(root, "sweep_000")
    os.makedirs(sweep)
    with open(os.path.join(sweep, "manifest.json"), "w") as fh:
        json.dump(manifest, fh)
    for t in range(n_topos):
        td = os.path.join(sweep, "topo_%03d" % t)
        os.makedirs(td)
        for it in range(n_iters):
            th = theta_const.copy()
            pa = params_const.copy()
            for nm, c in cols.items():
                lo, hi = pbt[c]
                th[c] = lo + (hi - lo) * rng.uniform(0.1, 0.9)
                f = np.exp(th[c]) if c in log_idx else th[c]
                pa[c] = s[nm] * f
            with open(os.path.join(td, "iter_%03d.json" % it), "w") as fh:
                json.dump({"theta": th.tolist(), "params": pa.tolist(),
                           "param_names": pnames}, fh)
    return {"cols": cols, "log": set(log_idx), "units": units, "s": s,
            "theta_const": theta_const, "params_const": params_const, "n_dims": n_dims,
            "manifest": manifest}


def look_config(d, out_root, eval_sim_npz, campaign_root, levels=None, hier=None, **over):
    h = {"levels": levels or LEVELS4, "candidates_per_window": 2, "exclude_flagged": True,
         "eval_sim_npz": eval_sim_npz, "replay_levels": ["region", "well", "group"],
         "replay_seeds": 2,
         "jobs": {"terms": {"ncpus": 2, "mem": "3gb", "walltime": "00:11:00"},
                  "finish": {"ncpus": 1, "mem": "1gb", "walltime": "00:12:00"}}}
    h.update(hier or {})
    cfg = {"ensemble": ENSEMBLE, "bank": None, "out_root": out_root, "seed": 5252,
           "n_post": N_POST, "batch_rows": 5, "candidates_per_window": K, "oracle_rows": 8,
           "oracle_tol": 2e-3, "sim_ref_max_rows": 12, "sim_ref_rows_per_network": 3,
           "n_shards": N_SHARDS, "ann": {"campaign_root": campaign_root, "n_iter_files": 3},
           "jobs": {"queue": "testq", "sample": {"ncpus": 2, "mem": "2gb", "walltime": "00:10:00"},
                    "finish": {"ncpus": 1, "mem": "1gb", "walltime": "00:10:00"}},
           "hier": h}
    for k, v in over.items():
        if v is None and k == "hier":
            cfg.pop("hier")
        else:
            cfg[k] = v
    path = os.path.join(d, "look_config_%d.json" % len(os.listdir(d)))
    with open(path, "w") as fh:
        json.dump(cfg, fh, indent=1)
    return path


def run_cli(script, *argv, timeout=900):
    r = subprocess.run([PYTHON, script] + [str(a) for a in argv], stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, universal_newlines=True, timeout=timeout)
    return r.returncode, r.stdout


def l1_samples(cfg_path=None, tag="base"):
    """L1 (look_sample.py, the real entry point, both shards) on the
    fixture; cached per tag. Returns the samples folder."""
    key = ("l1", tag, cfg_path)
    if key not in _CACHE:
        F = fixture()
        cfg_path = cfg_path or F["cfg_rec"]
        d = tmpdir("l1_" + tag)
        look = look_config(d, os.path.join(d, "out"), "/nonexistent/sim.npz",
                           "/nonexistent/campaign")
        for k in range(N_SHARDS):
            rc, out = run_cli(L1_CLI, "--config", cfg_path, "--eval-config", F["ecfg_rec"],
                              "--look-config", look, "--shard", k)
            assert rc == 0, out
            assert "LOOK SAMPLE OK: shard %d/" % k in out, out
        _CACHE[key] = os.path.join(d, "out", "samples")
    return _CACHE[key]


def copy_samples(src, out_root, rename_conn=True):
    dst = os.path.join(out_root, "samples")
    os.makedirs(dst)
    for f in sorted(os.listdir(src)):
        shutil.copy2(os.path.join(src, f), os.path.join(dst, f))
        if rename_conn and f.endswith(".json"):
            p = os.path.join(dst, f)
            with open(p) as fh:
                js = json.load(fh)
            names = js["axes"]["names"]
            js["axes"]["names"] = [CONN if nm == "phi9" else nm for nm in names]
            with open(p, "w") as fh:
                json.dump(js, fh)
    return dst


def chain(tag, hier=None, levels=None, cfg_path=None, roles=None, run_l5=True, control=0,
          **over):
    """A complete look under a fresh folder: L1's shards copied, the gate
    npz, the campaign, the look config; then L4 for every group (via its
    CLI) and, if run_l5, L5 (via its CLI). Returns a dict of paths and the
    CLI outputs."""
    F = fixture()
    cfg_path = cfg_path or F["cfg_rec"]
    d = tmpdir(tag)
    out_root = os.path.join(d, "out")
    copy_samples(l1_samples(cfg_path), out_root)
    sim = write_gate_npz(os.path.join(d, "eval_sim.npz"), roles)
    js0 = json.load(open(os.path.join(out_root, "samples", "look_sample_s0.json")))
    camp = os.path.join(d, "campaign")
    ann = write_campaign(camp, js0["axes"]["names"], js0["axes"]["bounds"])
    look = look_config(d, out_root, sim, camp, levels=levels, hier=hier, **over)
    res = {"dir": d, "out_root": out_root, "look": look, "sim": sim, "campaign": camp,
           "ann": ann, "cfg": cfg_path, "ecfg": F["ecfg_rec"], "l4": {}, "l5": None}
    rc, out = run_cli(L4_CLI, "--config", cfg_path, "--eval-config", F["ecfg_rec"],
                      "--look-config", look, "--list")
    assert rc == 0, out
    n_g = int(out.strip().splitlines()[-1].split(":")[1].split()[0])
    res["list"] = out
    res["n_groups"] = n_g
    for g in range(n_g):
        rc, out = run_cli(L4_CLI, "--config", cfg_path, "--eval-config", F["ecfg_rec"],
                          "--look-config", look, "--group", g)
        res["l4"][g] = (rc, out)
        assert rc == 0, out
    if run_l5:
        res["l5"] = run_cli(L5_CLI, "--look-config", look, "--eval-config", F["ecfg_rec"],
                            "--control-cls", control, "--config", cfg_path)
    return res


# ------------------------------------------------------------- readers

def read_csv(path):
    with open(path, newline="") as fh:
        rows = list(csv.reader(fh))
    return rows[0], rows[1:]


def fnum(s):
    return float(s) if s != "" else float("nan")


def load_shards(samples_dir):
    """L1's shards joined in bank order: dict of arrays (rows, bank cols,
    contaminated, draws, logq_draws, z, cand_*), plus json of shard 0."""
    parts = []
    for k in range(N_SHARDS):
        with np.load(os.path.join(samples_dir, "look_sample_s%d.npz" % k)) as z:
            parts.append(dict((key, z[key]) for key in z.files))
    js0 = json.load(open(os.path.join(samples_dir, "look_sample_s0.json")))
    out = {}
    for key in ("rows", "contaminated", "draws", "logq_draws") + BANK_COLS:
        out[key] = np.concatenate([p[key] for p in parts])
    out["z"] = np.concatenate([p["z"] for p in parts], axis=1)
    order = np.argsort(out["rows"])
    for key in list(out):
        out[key] = out[key][:, order] if key == "z" else out[key][order]
    out["parts"] = parts
    return out, js0


def load_terms(out_root, g):
    base = os.path.join(out_root, "hier", "terms_g%04d" % g)
    with np.load(base + ".npz") as z:
        arr = dict((k, z[k]) for k in z.files)
    js = json.load(open(base + ".json"))
    return arr, js


def gate_flags(sim_path, z_test, ecfg_path):
    """(T, p, flag) by ev_gate.gate on the role-selected sets (the tester
    selects the roles itself; (C1) of LINDDUP_WINDOW_TEST.md)."""
    import ev_gate
    ecfg = json.load(open(ecfg_path))
    with np.load(sim_path) as d:
        role_z = d["gate_role"][d["z_idx"]]
        z = d["z"]
    sets = [z[:, role_z == r] for r in (ev_gate.ROLE_REF, ev_gate.ROLE_RANK, ev_gate.ROLE_NULL)]
    out = ev_gate.gate(sets[0], sets[1], sets[2], z_test, list(ecfg["gate"]["factors"]))
    p = np.asarray(out["p"], dtype=np.float64)
    return np.asarray(out["T"], dtype=np.float64), p, p < float(ecfg["gate"]["alpha"])
