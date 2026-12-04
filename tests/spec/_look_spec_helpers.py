"""Shared helpers of the spec-derived tests of specs/LINDDUP_FIRST_LOOK.md
(blocks L0-L3). Written by the independent integration tester from the spec
only: the synthetic ANN campaign, the synthetic L1 shards (per the L1 output
table) and the brute-force (E3)-(E8) references. Nothing here calls the code
under test except `run_cli`, which runs an entry point as a subprocess.

Pure ASCII, LF only.
"""

import json
import math
import os
import subprocess
import sys

import numpy as np

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
LOOK_DIR = os.path.join(REPO, "hpc", "pipeline", "projects", "linddup", "first_look")
EVAL_DIR = os.path.join(REPO, "hpc", "pipeline", "evaluation")
TESTS_DIR = os.path.join(REPO, "hpc", "pipeline", "tests")

CONN = "conn_prob"
CONTROL_FLAG = "unreliable: control wells bad (D-171)"
CONTROL_LABEL = "control (unreliable, D-171)"


def look_import_path():
    if LOOK_DIR not in sys.path:
        sys.path.insert(0, LOOK_DIR)


# ---------------------------------------------------------------- CLI

def run_cli(script, argv, env=None, timeout=900):
    """(exit code, stdout, stderr) of `python3 <LOOK_DIR>/<script> argv`."""
    e = dict(os.environ)
    if env:
        e.update(env)
    p = subprocess.run([sys.executable, os.path.join(LOOK_DIR, script)] + list(argv),
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                       universal_newlines=True, env=e, timeout=timeout)
    return p.returncode, p.stdout, p.stderr


def tree_files(root):
    """Sorted relative paths of every file under root ([] if absent)."""
    out = []
    if not os.path.isdir(root):
        return out
    for d, _ds, fs in os.walk(root):
        for f in fs:
            out.append(os.path.relpath(os.path.join(d, f), root))
    return sorted(out)


# ---------------------------------------------------------------- look config

def look_config_dict(out_root, campaign_root="/nonexistent/campaign", **over):
    """A look_config.json per spec sec. 4, small values; `over` replaces keys
    (ann_n_iter_files for ann.n_iter_files)."""
    d = {"ensemble": "S-A1:A1", "bank": None, "out_root": out_root, "seed": 5252,
         "n_post": 20, "batch_rows": 64, "candidates_per_window": 3, "oracle_rows": 8,
         "oracle_tol": 0.01, "sim_ref_max_rows": 12, "sim_ref_rows_per_network": 3,
         "n_shards": 2,
         "ann": {"campaign_root": campaign_root, "n_iter_files": 24},
         "jobs": {"queue": "test", "sample": {"ncpus": 2, "mem": "2gb", "walltime": "00:20:00"},
                  "finish": {"ncpus": 1, "mem": "1gb", "walltime": "00:10:00"}}}
    for k, v in over.items():
        if k == "ann_n_iter_files":
            d["ann"]["n_iter_files"] = v
        else:
            d[k] = v
    return d


def write_json(path, obj):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w") as fh:
        json.dump(obj, fh, indent=1)
        fh.write("\n")
    return path


# ---------------------------------------------------------------- the ANN campaign

# 13 free axes (names, units, log axis?, physical box); the boxes are the
# tester's, with gbarA's box 0.01..10 nS and Sigma's 6..12 mV as in V1.
ANN_AXES = [
    ("gbarA", "nS", True, (0.01, 10.0)),
    ("gbarN", "nS", True, (0.1, 5.0)),
    ("gbarG", "nS", True, (0.05, 2.0)),
    ("tauA", "ms", True, (1.0, 50.0)),
    ("tauN", "ms", True, (20.0, 200.0)),
    ("Iext", "pA", True, (1.0, 100.0)),
    ("rate", "1/s", True, (0.5, 20.0)),
    ("Sigma", "mV", False, (6.0, 12.0)),
    ("Ca0", "uM", True, (0.01, 1.0)),
    ("kD", "uM", True, (0.1, 3.0)),
    ("vT", "mV", False, (-60.0, -40.0)),
    ("wA", "pA", True, (0.5, 50.0)),
    ("gL", "uS/cm^2", True, (1e-3, 1e-1)),
]
# columns of the 13 in the 37, deliberately not sorted
ANN_COLS = [30, 2, 5, 7, 11, 13, 17, 19, 23, 29, 31, 3, 36]
# s_k = params / f(theta), per unit
UNIT_SCALE = {"nS": 1e-9, "ms": 1e-3, "pA": 1e-12, "1/s": 1.0, "mV": 1e-3, "uM": 1e-6,
              "uS/cm^2": 1e-2}
CONN_BOX = (0.05, 0.4)
# the bank's axis order (a permutation of the 13 and conn_prob)
BANK_AXES = ["Sigma", "gbarA", CONN, "tauA", "gbarN", "vT", "gbarG", "tauN", "Iext", "rate",
             "Ca0", "kD", "wA", "gL"]


def theta_box(log, box):
    return (math.log(box[0]), math.log(box[1])) if log else (float(box[0]), float(box[1]))


def ann_axes(active=None):
    """(names, cols, units, log flags, theta boxes, s) of the free axes
    (default all 13)."""
    rows = [(a, c) for a, c in zip(ANN_AXES, ANN_COLS) if active is None or a[0] in active]
    names = [a[0] for a, _c in rows]
    cols = [c for _a, c in rows]
    units = [a[1] for a, _c in rows]
    logs = [a[2] for a, _c in rows]
    boxes = [theta_box(a[2], a[3]) for a, _c in rows]
    s = [UNIT_SCALE[a[1]] for a, _c in rows]
    return names, cols, units, logs, boxes, s


def make_campaign(root, n_dims=37, n_sweeps=2, n_topos=2, n_iter=3, seed=11, axes=None,
                  extra_log_cols=(0,)):
    """A synthetic ANN campaign tree under root, per spec sec. 3 / L2's test
    oracles: <root>/sweep_<i>/manifest.json and
    <root>/sweep_<i>/topo_<j>/iter_<k>.json. Returns a dict describing it
    (manifest, theta_const, params_const, s by name, iter_files in the order
    the spec reads them)."""
    rng = np.random.default_rng(seed)
    names, cols, units, logs, boxes, s = axes if axes is not None else ann_axes()
    pnames = ["P%02d" % i for i in range(n_dims)]
    punits = ["1"] * n_dims
    pbt = [[0.0, 1.0] for _ in range(n_dims)]
    log_idx = list(extra_log_cols)
    for nm, c, un, lg, bx in zip(names, cols, units, logs, boxes):
        pnames[c] = nm
        punits[c] = un
        pbt[c] = [float(bx[0]), float(bx[1])]
        if lg:
            log_idx.append(c)
    manifest = {"param_names": pnames, "param_units": punits, "param_bounds_theta": pbt,
                "log_param_indices": log_idx, "active_indices": list(cols), "n_dims": n_dims,
                "other_key": "ignored"}
    theta_const = rng.normal(size=n_dims)
    params_const = rng.normal(size=n_dims) * 3.0
    iters = []
    for i in range(n_sweeps):
        sw = os.path.join(root, "sweep_%d" % i)
        write_json(os.path.join(sw, "manifest.json"), manifest)
        for j in range(n_topos):
            tp = os.path.join(sw, "topo_%d" % j)
            for k in range(n_iter):
                th = theta_const.copy()
                pa = params_const.copy()
                for c, lg, bx, sk in zip(cols, logs, boxes, s):
                    th[c] = rng.uniform(bx[0], bx[1])
                    pa[c] = sk * (math.exp(th[c]) if lg else th[c])
                p = os.path.join(tp, "iter_%04d.json" % k)
                write_json(p, {"theta": th.tolist(), "params": pa.tolist(),
                               "param_names": pnames, "loss": float(rng.normal())})
                iters.append(p)
    return {"root": root, "manifest": manifest, "theta_const": theta_const,
            "params_const": params_const, "s": dict(zip(names, s)),
            "cols": dict(zip(names, cols)), "logs": dict(zip(names, logs)),
            "units": dict(zip(names, units)), "iter_files": iters, "pnames": pnames,
            "n_dims": n_dims}


def bank_axes(names=None):
    """(names, bounds (p, 2) float64) of the shards' axes, in the bank order
    BANK_AXES (or `names`)."""
    names = list(names or BANK_AXES)
    tab = dict((a[0], theta_box(a[2], a[3])) for a in ANN_AXES)
    b = np.array([CONN_BOX if n == CONN else tab[n] for n in names], dtype=np.float64)
    return names, b


# ---------------------------------------------------------------- the shards

# (well, cls, batch, number of windows); wells deliberately not contiguous
WELLS = [(3, 0, 0, 2), (7, 1, 0, 3), (8, 2, 1, 2), (12, 2, 0, 2), (15, 0, 1, 1),
         (20, 1, 1, 3), (21, 2, 1, 2), (30, 0, 0, 4), (31, 1, 0, 2), (40, 2, 0, 3)]
CONTROL = 2


def bank_layout(wells=WELLS, seed=5):
    """The bank's rows: arrays (n,) of well, cls, batch, donor, subregion,
    window_idx, rep_group, interleaved in a fixed shuffled order."""
    rng = np.random.default_rng(seed)
    rec = []
    for w, c, b, nw in wells:
        for i in range(nw):
            rec.append((w, c, b, i))
    order = rng.permutation(len(rec))
    rec = [rec[i] for i in order]
    n = len(rec)
    out = {"well": np.array([r[0] for r in rec], dtype=np.int64),
           "cls": np.array([r[1] for r in rec], dtype=np.int64),
           "batch": np.array([r[2] for r in rec], dtype=np.int64),
           "window_idx": np.array([r[3] for r in rec], dtype=np.int64)}
    out["donor"] = out["well"] // 4
    out["subregion"] = (out["well"] + out["window_idx"]) % 3
    out["rep_group"] = np.full(n, -1, dtype=np.int64)
    return out


def shard_of(wells_all, n_shards):
    """Spec L0: wells sorted ascending, shard = rank mod n_shards."""
    u = sorted(set(int(w) for w in wells_all))
    return dict((w, r % n_shards) for r, w in enumerate(u))


def l1_candidates(well, contaminated, logq, K):
    """Spec L1 step 4 (the tester's reading): per well ascending, per clean
    window in bank order, the K draws of highest logq, ties to the lower
    draw index (Python sort on (-logq, j); NaN handled as numpy's argsort of
    -logq: NaN last)."""
    cw, cwin, cdraw, crank = [], [], [], []
    for w in sorted(set(int(v) for v in well)):
        wins = [i for i in range(len(well)) if well[i] == w and not contaminated[i]]
        for i in wins:
            row = [float(v) for v in logq[i]]
            key = [((1, 0.0) if math.isnan(v) else (0, -v), j) for j, v in enumerate(row)]
            top = [j for _k, j in sorted(key)][:K]
            for r, j in enumerate(top):
                cw.append(w)
                cwin.append(i)
                cdraw.append(j)
                crank.append(r)
    return (np.array(cw, dtype=np.int64), np.array(cwin, dtype=np.int64),
            np.array(cdraw, dtype=np.int64), np.array(crank, dtype=np.int64))


def make_shards(out_root, n_shards=2, M=2, n_post=8, K=3, d_z=4, n_ref=7, seed=3,
                contaminated=((12, None), (20, 1)), names=None, bounds=None, edit=None,
                wells=WELLS):
    """Synthetic L1 shards per the L1 output table under
    <out_root>/samples/. `contaminated`: (well, k) pairs, k None = every
    window of the well, else its k-th window in bank order. `edit(k, arrays,
    js, stage)` may change a shard: stage "arrays" before the candidates are
    computed from logq_draws, stage "candidates" after. Returns [(arrays,
    json)]."""
    rng = np.random.default_rng(seed)
    if names is None:
        names, bounds = bank_axes()
    p = len(names)
    L = bank_layout(wells)
    n_all = L["well"].size
    cont_all = np.zeros(n_all, dtype=bool)
    for w, k in contaminated:
        idx = np.flatnonzero(L["well"] == w)
        if k is None:
            cont_all[idx] = True
        else:
            cont_all[idx[k]] = True
    of = shard_of(L["well"], n_shards)
    draws_all = rng.uniform(0.0, 1.0, size=(n_all, n_post, p)).astype(np.float32)
    logq_all = rng.normal(3.0, 2.0, size=(n_all, n_post)).astype(np.float32)
    # ties: a window whose two best draws share their value, and two windows
    # of one well with the same best value
    logq_all[0, 5] = logq_all[0, 2] = np.float32(logq_all[0].max() + 1.0)
    z_all = rng.normal(size=(M, n_all, d_z)).astype(np.float32)
    out = []
    for k in range(n_shards):
        wells_k = sorted(w for w, s in of.items() if s == k)
        rows = np.flatnonzero(np.isin(L["well"], wells_k)).astype(np.int64)
        a = {"rows": rows}
        for key in ("cls", "donor", "well", "batch", "subregion", "window_idx", "rep_group"):
            a[key] = L[key][rows].astype(np.int64)
        a["contaminated"] = cont_all[rows]
        a["draws"] = draws_all[rows]
        a["draw_member"] = np.repeat(np.arange(M), n_post // M).astype(np.int64)
        a["logq_draws"] = logq_all[rows].copy()
        a["z"] = z_all[:, rows]
        if k == 0:
            a["sim_rows"] = np.arange(n_ref, dtype=np.int64) * 5
            a["sim_donor"] = np.arange(n_ref, dtype=np.int64) // 2
            a["sim_u"] = rng.uniform(size=(n_ref, p))
            a["z_sim"] = rng.normal(size=(M, n_ref, d_z)).astype(np.float32)
        else:
            a["sim_rows"] = np.zeros(0, dtype=np.int64)
            a["sim_donor"] = np.zeros(0, dtype=np.int64)
            a["sim_u"] = np.zeros((0, p), dtype=np.float64)
            a["z_sim"] = np.zeros((M, 0, d_z), dtype=np.float32)
        js = {"schema": "linddup_look_sample/1", "ensemble": "A1:A1", "bank": "real",
              "shard": k, "n_shards": n_shards, "wells": wells_k, "M": M, "n_post": n_post,
              "p": p, "K": K, "axes": {"names": list(names), "bounds": np.asarray(bounds).tolist()},
              "members": [], "oracle": {"max_abs_nats": [0.0] * M, "mean_abs_nats": [0.0] * M,
                                        "rows": [], "tol": 0.01},
              "seed": 5252, "seeds": {"shard": 1}, "config": "c", "config_sha256": "0" * 64,
              "eval_config": "e", "look_config": "l", "seconds": 1.0, "ncpus": 1}
        if edit is not None:
            edit(k, a, js, "arrays")
        cw, cwin, cdraw, crank = l1_candidates(a["well"], a["contaminated"], a["logq_draws"], K)
        a["cand_well"], a["cand_win"], a["cand_draw"], a["cand_rank"] = cw, cwin, cdraw, crank
        a["cand_u"] = a["draws"][cwin, cdraw].astype(np.float32)
        nwin = np.array([np.sum((a["well"] == w) & ~a["contaminated"]) for w in cw],
                        dtype=np.int64)
        a["cand_nwin"] = nwin
        # J_w scores: a deterministic function of (bank row, draw), so that a
        # well's scores do not depend on the sharding; a tie in well 7: its two
        # first candidates share the best value
        g = a["rows"][cwin].astype(np.float64)
        joint = -40.0 + 5.0 * np.sin(0.7 * g * n_post + 1.3 * cdraw + 0.1 * cw)
        s7 = np.flatnonzero(cw == 7)
        if s7.size >= 2:
            joint[s7[:2]] = 100.0
        a["cand_joint"] = joint.astype(np.float64)
        if edit is not None:
            edit(k, a, js, "candidates")
        js["n"] = int(rows.size)
        js["n_c"] = int(cw.size)
        js["n_ref"] = int(a["sim_rows"].size)
        js["wells_without_windows"] = [w for w in wells_k
                                       if not np.any((a["well"] == w) & ~a["contaminated"])]
        sd = os.path.join(out_root, "samples")
        os.makedirs(sd, exist_ok=True)
        np.savez(os.path.join(sd, "look_sample_s%d.npz" % k), **a)
        write_json(os.path.join(sd, "look_sample_s%d.json" % k), js)
        out.append((a, js))
    return out


# ---------------------------------------------------------------- (E3)-(E8) by brute force

def brute_J(cand_well, cand_joint):
    """(E3) with amendment 2: {well: candidate index}, plain loop, ties to
    the lowest index, non-finite left out."""
    best = {}
    for i in range(len(cand_well)):
        v = float(cand_joint[i])
        if not math.isfinite(v):
            continue
        w = int(cand_well[i])
        if w not in best or v > best[w][1]:
            best[w] = (i, v)
    return dict((w, b[0]) for w, b in best.items())


def brute_S(well, contaminated, logq):
    """(E4) with amendment 2: {well: (window, draw)}, plain loop over the
    windows in the given (bank) order then the draws, ties to the lowest,
    non-finite left out."""
    best = {}
    for i in range(len(well)):
        if contaminated[i]:
            continue
        w = int(well[i])
        for j in range(logq.shape[1]):
            v = float(logq[i, j])
            if not math.isfinite(v):
                continue
            if w not in best or v > best[w][2]:
                best[w] = (i, j, v)
    return dict((w, (b[0], b[1])) for w, b in best.items())


def coord(u, bounds):
    """(E5), the tester's: t_k = lo_k + u_k (hi_k - lo_k), float64."""
    u = np.asarray(u, dtype=np.float64)
    b = np.asarray(bounds, dtype=np.float64)
    return b[:, 0] + u * (b[:, 1] - b[:, 0])


def physical(t, log_mask):
    """(E6), the tester's."""
    t = np.asarray(t, dtype=np.float64)
    return np.where(np.asarray(log_mask, dtype=bool), np.exp(t), t)


def inverted_cdf(x, q):
    """The q-quantile by the inverted empirical CDF, by hand: the smallest
    order statistic x_(k) with k / n >= q, i.e. k = ceil(q n) (1-based)."""
    xs = np.sort(np.asarray(x, dtype=np.float64))
    n = xs.size
    k = int(math.ceil(q * n - 1e-12))      # q n is not an integer in the tests but at q = 0.5
    return xs[max(k, 1) - 1]


def unit_tag(unit):
    return "".join(ch if (ch.isascii() and ch.isalnum()) else "_" for ch in unit)


# ---------------------------------------------------------------- amendment 3 (tester 2026-12-04_1121)
#
# Spec v4 (amendment 3, F1), L1 step 4: "a non-finite value, +inf included,
# ranks as -inf, i.e. last"; ties (finite or not) to the lower draw index.
# The pre-amendment reading above (l1_candidates: +inf first, NaN last) is
# kept unchanged for the tests that were written against spec v3.

def l1_rank_a3(row, K):
    """The first K draw indices of one window by the amended rule, plain
    Python: the finite values in decreasing order, then every non-finite
    value (NaN, +inf, -inf, all tied at -inf), ties to the lower index."""
    key = []
    for j, v in enumerate(row):
        v = float(v)
        key.append(((0, -v) if math.isfinite(v) else (1, 0.0), j))
    return [j for _k, j in sorted(key)][:K]


def l1_candidates_a3(well, contaminated, logq, K):
    """Spec L1 step 4 (amendment 3): per well ascending, per clean window in
    bank order, the window's l1_rank_a3; (cand_well, cand_win, cand_draw,
    cand_rank), each (n_c,) int64."""
    cw, cwin, cdraw, crank = [], [], [], []
    for w in sorted(set(int(v) for v in well)):
        for i in range(len(well)):
            if int(well[i]) != w or bool(contaminated[i]):
                continue
            for r, j in enumerate(l1_rank_a3(logq[i], K)):
                cw.append(w)
                cwin.append(i)
                cdraw.append(j)
                crank.append(r)
    return (np.array(cw, dtype=np.int64), np.array(cwin, dtype=np.int64),
            np.array(cdraw, dtype=np.int64), np.array(crank, dtype=np.int64))


def recandidate_a3(a, K, n_post):
    """Rebuilds a synthetic shard's candidate arrays (make_shards' `a`, at
    its "candidates" stage) by the amended rule; cand_joint by make_shards'
    own deterministic formula (and its well-7 tie), so the scores do not
    depend on the rule."""
    cw, cwin, cdraw, crank = l1_candidates_a3(a["well"], a["contaminated"], a["logq_draws"], K)
    a["cand_well"], a["cand_win"], a["cand_draw"], a["cand_rank"] = cw, cwin, cdraw, crank
    a["cand_u"] = a["draws"][cwin, cdraw].astype(np.float32)
    a["cand_nwin"] = np.array([np.sum((a["well"] == w) & ~a["contaminated"]) for w in cw],
                              dtype=np.int64)
    g = a["rows"][cwin].astype(np.float64)
    joint = -40.0 + 5.0 * np.sin(0.7 * g * n_post + 1.3 * cdraw + 0.1 * cw)
    s7 = np.flatnonzero(cw == 7)
    if s7.size >= 2:
        joint[s7[:2]] = 100.0
    a["cand_joint"] = joint.astype(np.float64)


def strict_json_load(path):
    """json.loads with parse_constant raising: NaN, Infinity and -Infinity
    are refused, as a strict RFC 8259 parser would."""
    def refuse(c):
        raise ValueError("non-standard JSON constant %s" % c)
    with open(path) as fh:
        return json.loads(fh.read(), parse_constant=refuse)
