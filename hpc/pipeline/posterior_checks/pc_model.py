"""pc_model.py -- the posterior checks' access to the networks
(specs/POSTERIOR_CHECKS.md sec. 2.2, 4; D-285). Orchestrator's file: blocks
N1, N3 and N4 import it and do not change it.

    context(cfg, cfg_path, ecfg_path, W, ncpus)   the members and the bank's x
    log_q_members(models, x, U, batch, max_points)
        (M, n_pts, n_w) float64: log q_m(U[c] | x[i])
    node_logdensity(models, x, U, batch, max_points, member=None)
        (n_pts,) float64: sum over the windows i of log q_E(U[c] | x[i])
        (member None, (D2)) or of log q_m(U[c] | x[i]) (member m, (D3))

Library calls: the evaluation's ev_sample.logq_draws_of (the flow's density
with the window embedded once), ev_models.rebuild, scipy's logsumexp.
Custom: none beyond chunking.

Pure ASCII, LF only; Python 3.8 syntax.
"""

import math

import numpy as np
from scipy.special import logsumexp

import pc_common as PC

PC.LC.eval_imports()

import torch  # noqa: E402

import ev_models  # noqa: E402
import ev_rec_data  # noqa: E402
import ev_sample  # noqa: E402
import look_hier_terms  # noqa: E402  (the first look's loader of the bank)


def context(cfg, cfg_path, ecfg_path, W, ncpus=None):
    """dict: models (the M members, ensemble order), x ((n_bank, ...) the
    bank's windows as the evaluation reads them; index it with W["rows"]),
    M, batch (the look's batch_rows), ensemble, bank, config, eval_config,
    ncpus. PCRefuse when the ensemble, the bank or M differ from the first
    look's shards (W["js"])."""
    lc = cfg["_look"]
    ecfg, view, e, bank, rec = look_hier_terms._bank(lc, cfg_path, ecfg_path)
    ncpus = int(ncpus or ecfg.ncpus)
    torch.set_num_threads(max(1, ncpus))
    index, _paths = ev_rec_data.sim_index(view)
    models = [ev_models.rebuild(r, index)[0] for r in e.records]
    js = W["js"]
    got = {"ensemble": e.name, "bank": bank, "M": len(models)}
    for k, v in got.items():
        if js.get(k) != v:
            raise PC.PCRefuse("the first look's shards were made with %s %r, this run has %r"
                              % (k, js.get(k), v))
    return {"models": models, "x": np.asarray(rec["x"]), "M": len(models),
            "batch": int(lc["batch_rows"]), "ensemble": e.name, "bank": bank,
            "config": view.cfg.path, "eval_config": ecfg.path, "ncpus": ncpus}


def log_q_members(models, x, U, batch, max_points):
    """(M, n_pts, n_w) float64: log q_m(U[c] | x[i]) for every member m,
    point c and window i. x (n_w, ...) the windows' traces, U (n_pts, p) in
    the unit box. The windows are taken `batch` at a time and the points
    `max_points` at a time, so that at most (batch, max_points, p) float32
    is evaluated per call. Non-finite values are returned as they are."""
    U = np.ascontiguousarray(np.asarray(U, dtype=np.float32))
    if U.ndim != 2:
        raise ValueError("U must be (n_pts, p), got %s" % (U.shape,))
    n_w, n_pts, M = int(x.shape[0]), int(U.shape[0]), len(models)
    out = np.empty((M, n_pts, n_w), dtype=np.float64)
    for a in range(0, n_w, int(batch)):
        b = min(n_w, a + int(batch))
        xb = np.ascontiguousarray(x[a:b])
        for c0 in range(0, n_pts, int(max_points)):
            c1 = min(n_pts, c0 + int(max_points))
            rep = np.broadcast_to(U[None, c0:c1, :], (b - a, c1 - c0, U.shape[1]))
            for m, model in enumerate(models):
                out[m, c0:c1, a:b] = ev_sample.logq_draws_of(model, rep, xb, batch).T
    return out


def node_logdensity(models, x, U, batch, max_points, member=None):
    """(n_pts,) float64, the unnormalised log density of a node's product
    posterior at U: sum over the node's windows i of log q_E(U[c] | x[i]),
    q_E the uniform mixture of the members ((D2)); with `member` m, the sum
    of log q_m(U[c] | x[i]) ((D3)). x holds the node's USED windows only.
    Accumulated window chunk by window chunk: no (M, n_pts, n_w) array."""
    U = np.ascontiguousarray(np.asarray(U, dtype=np.float32))
    n_w, n_pts, M = int(x.shape[0]), int(U.shape[0]), len(models)
    tot = np.zeros(n_pts, dtype=np.float64)
    use = models if member is None else [models[int(member)]]
    for a in range(0, n_w, int(batch)):
        b = min(n_w, a + int(batch))
        L = log_q_members(use, x[a:b], U, batch, max_points)          # (m, n_pts, B)
        with np.errstate(invalid="ignore"):
            T = logsumexp(L, axis=0) - math.log(M) if member is None else L[0]
            tot += T.sum(axis=1)
    return tot
