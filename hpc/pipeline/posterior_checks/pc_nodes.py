#!/usr/bin/env python3
"""Block N1 of specs/POSTERIOR_CHECKS.md (D-285): a node's product posterior
as weighted draws.

    python3 pc_nodes.py --config <pipeline config> --eval-config <rec eval
        config> --checks <checks.json> (--node LABEL | --all) [--ncpus N]

For a node n (a window, or a node of a configured level), the pool is the
first look's draws of its USED windows I_n (P1), a sample of the
equal-weight mixture g_n of their ensemble posteriors; each pool point gets
the importance weight of the product posterior pi_n against g_n (P2), and,
member by member, of pi_{n,m} against g_{n,m} (P5). The weights' Kish ESS
(P4) says whether the node is reliable.

Writes <out_root>/nodes/node_<slug>.npz and .json (the json last); pass line
PC NODE OK: ... . Exit 2 on the arguments, 3 on a refusal (REFUSE: <why>,
nothing written for that node).

Library calls: pc_model.log_q_members (the flows' densities), scipy's
logsumexp, pc_common's normalised / ess and writers. Sums and log-sum-exps
in float64. Custom numerical code: none.

Pure ASCII, LF only; Python 3.8 syntax.
"""

import argparse
import json
import math
import os
import sys
import time
import zipfile

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import numpy as np  # noqa: E402
from scipy.special import logsumexp  # noqa: E402

import pc_common as PC  # noqa: E402
import pc_model as PM  # noqa: E402  (calls look_common.eval_imports: torch, the evaluation)

import config as C  # noqa: E402  (the pipeline's; on the path after eval_imports)
import ev_plan  # noqa: E402
import ev_rec_config  # noqa: E402

EXIT_ARGS, EXIT_REFUSE = PC.EXIT_ARGS, PC.EXIT_REFUSE

# Memory guard (orchestrator's brief for N1): the (M, chunk, n_w) float64
# array of log q_m is kept below about this many bytes by chunking the pool
# points. Not a scientific parameter: the results do not depend on it.
L_BYTES_MAX = 1 << 30
# elements of the (M, B, n_w) slices `weights` hands to logsumexp at a time
# (bounds its temporaries to a few times 32 MB); results do not depend on it.
WEIGHTS_BLOCK_ELEMS = 1 << 22

# the json's keys (Block N1, "Output ... .json")
JSON_KEYS = (
    "schema", "label", "level", "ensemble", "bank", "M", "n_post", "p", "n_windows",
    "n_contaminated", "n_flagged", "n_used", "exclude_flagged", "N", "draws_per_window_member",
    "ess", "ess_min", "reliable", "ess_member", "own_max_abs_nats", "nonfinite_joint", "axes",
    "shards", "checks", "config", "eval_config", "seconds", "ncpus")


# ---------------------------------------------------------------- pure functions

def pool_index(used_pos, draw_member, M, max_pool):
    """The pool of a node (P1): (pool_win, pool_draw, pool_member, r).

    used_pos (n_used,) the node's used windows (only its size is used);
    draw_member (n_post,) the member of each stored draw (the same for every
    window); M members; max_pool the cap on N.

    r = n_post / M (every draw) when n_used n_post <= max_pool, else
    floor(max_pool / (n_used M)), the first r draws of each member in stored
    order. pool_win (N,) int64 indexes used_pos, pool_draw (N,) int64 the
    stored draw, pool_member (N,) int64 = draw_member[pool_draw]; ordered by
    window ascending, then draw index ascending; N = n_used r M.

    ValueError when r < 1, when there is no used window, or when the members
    do not hold n_post / M draws each (then "r draws per window and member"
    is undefined)."""
    n_used = int(np.asarray(used_pos).size)
    dm = np.asarray(draw_member, dtype=np.int64)
    M, max_pool = int(M), int(max_pool)
    n_post = int(dm.size)
    if n_used < 1:
        raise ValueError("pool_index: the node has no used window")
    if M < 1 or n_post % M:
        raise ValueError("pool_index: n_post %d is not a multiple of M %d" % (n_post, M))
    per = n_post // M
    counts = np.bincount(dm, minlength=M) if dm.size and dm.min() >= 0 else None
    if counts is None or counts.size != M or np.any(counts != per):
        raise ValueError("pool_index: draw_member does not hold %d draws of each of the %d "
                         "members (counts %s)" % (per, M, None if counts is None
                                                  else counts.tolist()))
    if n_used * n_post <= max_pool:
        r = per
    else:
        r = max_pool // (n_used * M)
    if r < 1:
        raise ValueError("pool_index: max_pool %d gives r = %d < 1 draw per window and member "
                         "(%d used window(s), M %d)" % (max_pool, r, n_used, M))
    sel = np.sort(np.concatenate([np.flatnonzero(dm == m)[:r] for m in range(M)]))
    sel = sel.astype(np.int64)
    pool_win = np.repeat(np.arange(n_used, dtype=np.int64), sel.size)
    pool_draw = np.tile(sel, n_used)
    pool_member = dm[pool_draw].astype(np.int64)
    return pool_win, pool_draw, pool_member, int(r)


def weights(L, pool_member):
    """The log weights of (P2) and (P5) from L (M, N, n_w) float64,
    L[m, c, i] = log q_m(u_c | x_i), and pool_member (N,) the member of each
    pool point. Returns a dict of (N,) float64: joint (J_n(c) = log pi_n),
    log_g (log g_n), logw, joint_member (log pi_{n,m(c)}), logw_member; a
    log weight is -inf where its joint is not finite."""
    L = np.asarray(L, dtype=np.float64)
    if L.ndim != 3:
        raise ValueError("weights: L must be (M, N, n_w), got %s" % (L.shape,))
    M, N, n_w = L.shape
    pm = np.asarray(pool_member, dtype=np.int64)
    if pm.shape != (N,) or (N and (pm.min() < 0 or pm.max() >= M)):
        raise ValueError("weights: pool_member must be (N,) in 0..M-1")
    log_nw = math.log(n_w)
    out = dict((k, np.empty(N, dtype=np.float64))
               for k in ("joint", "log_g", "logw", "joint_member", "logw_member"))
    # point blocks: scipy's logsumexp makes several temporaries of its input's
    # size, so it is called on (M, B, n_w) slices of about WEIGHTS_BLOCK_ELEMS
    B = max(1, WEIGHTS_BLOCK_ELEMS // max(1, M * n_w))
    for c0 in range(0, N, B):
        c1 = min(N, c0 + B)
        Lb = L[:, c0:c1, :]
        with np.errstate(invalid="ignore", over="ignore"):
            T = logsumexp(Lb, axis=0) - math.log(M)                     # (D1): log q_E, (B, n_w)
            joint = T.sum(axis=1)                                       # (P2): J_n(c)
            log_g = logsumexp(T, axis=1) - log_nw                       # (P2): log g_n(c)
            Lm = Lb[pm[c0:c1], np.arange(c1 - c0), :]                   # (B, n_w): L[m(c), c, :]
            joint_member = Lm.sum(axis=1)                               # (D3) at u_c
            log_gm = logsumexp(Lm, axis=1) - log_nw                     # (P5): log g_{n,m}(c)
            logw = np.where(np.isfinite(joint), joint - log_g, -np.inf)            # (P2): log w_c
            logw_member = np.where(np.isfinite(joint_member), joint_member - log_gm,
                                   -np.inf)                                        # (P5): log w^m_c
        # a finite joint means every term is finite, hence a finite proposal;
        # the second np.where only makes "finite or -inf" explicit
        out["joint"][c0:c1] = joint
        out["log_g"][c0:c1] = log_g
        out["logw"][c0:c1] = np.where(np.isfinite(logw), logw, -np.inf)
        out["joint_member"][c0:c1] = joint_member
        out["logw_member"][c0:c1] = np.where(np.isfinite(logw_member), logw_member, -np.inf)
    return out


def own_terms(L, pool_win):
    """(N,) float64: T[c, o(c)] = log q_E(u_c | x_{o(c)}) ((D1) at the pool
    point's own window), from L (M, N, n_w)."""
    L = np.asarray(L, dtype=np.float64)
    M, N = L.shape[0], L.shape[1]
    with np.errstate(invalid="ignore"):
        return logsumexp(L[:, np.arange(N), np.asarray(pool_win, dtype=np.int64)],
                         axis=0) - math.log(M)


def own_check(own, look_logq, tol):
    """The own-term check: max |own - look_logq| over the pairs finite on
    both sides (None when there is none). PCRefuse when a pair is finite on
    one side only or the maximum is above tol (NaN included)."""
    a = np.asarray(own, dtype=np.float64)
    b = np.asarray(look_logq, dtype=np.float64)
    if a.size == 0:
        return None
    one = np.isfinite(a) != np.isfinite(b)
    if np.any(one):
        j = int(np.flatnonzero(one)[0])
        raise PC.PCRefuse(
            "own-term check: pool point %d is finite on one side only (T %r, the first look's "
            "logq_draws %r; %d such point(s)): the members are not the ones the look sampled from?"
            % (j, float(a[j]), float(b[j]), int(np.count_nonzero(one))))
    fin = np.isfinite(a) & np.isfinite(b)
    if not np.any(fin):
        return None
    d = np.abs(a[fin] - b[fin])
    mx = float(np.max(d))
    if not mx <= tol:
        j = int(np.flatnonzero(fin)[int(np.argmax(d))])
        raise PC.PCRefuse(
            "own-term check: T of pool point %d under its own window differs from the first look's "
            "logq_draws by %.3g nats, above oracle_tol %.3g (the members are not the ones the look "
            "sampled from?)" % (j, mx, tol))
    return mx


def chunk_points(M, n_w, nbytes=None):
    """Pool points per chunk so that (M, chunk, n_w) float64 stays below
    nbytes (default: the module's L_BYTES_MAX, read at the call; at least 1)."""
    nbytes = L_BYTES_MAX if nbytes is None else nbytes
    return max(1, int(nbytes) // (8 * int(M) * max(1, int(n_w))))


# ---------------------------------------------------------------- helpers

def _strict(obj):
    """obj with every non-finite float replaced by None (strict JSON)."""
    if isinstance(obj, dict):
        return dict((k, _strict(v)) for k, v in obj.items())
    if isinstance(obj, (list, tuple)):
        return [_strict(v) for v in obj]
    if isinstance(obj, (bool, np.bool_)):
        return bool(obj)
    if isinstance(obj, (int, np.integer)):
        return int(obj)
    if isinstance(obj, (float, np.floating)):
        v = float(obj)
        return v if math.isfinite(v) else None
    return obj


def _look_logq(W, rows):
    """(n_rows, n_post) float32: the first look's logq_draws of the bank rows
    `rows`, read from the shards W["shards"] lists. PCRefuse when a row is in
    none of them or a file cannot be read."""
    rows = np.asarray(rows, dtype=np.int64)
    out, done = None, np.zeros(rows.size, dtype=bool)
    for prov in W["shards"]:
        try:
            with np.load(prov["npz"], allow_pickle=False) as f:
                srows = np.asarray(f["rows"], dtype=np.int64)
                order = np.argsort(srows, kind="stable")
                ss = srows[order]
                pos = np.searchsorted(ss, rows)
                mine = pos < ss.size
                mine[mine] = ss[pos[mine]] == rows[mine]
                mine &= ~done
                if np.any(mine):
                    lq = f["logq_draws"]
                    if out is None:
                        out = np.empty((rows.size, lq.shape[1]), dtype=np.float32)
                    out[mine] = lq[order[pos[mine]]]
                    done |= mine
        except (OSError, KeyError, ValueError, zipfile.BadZipFile) as exc:
            raise PC.PCRefuse("cannot read logq_draws from %s: %s" % (prov["npz"], exc))
    if not np.all(done):
        raise PC.PCRefuse("bank row(s) %s are in none of the first look's shards"
                          % [int(r) for r in rows[~done]][:10])
    return out


def _refusing(fn, *args, **kw):
    """fn(...), the evaluation's refusals turned into PC.PCRefuse."""
    try:
        return fn(*args, **kw)
    except (ev_plan.RefuseError, ev_rec_config.RecEvalConfigError, C.ConfigError) as exc:
        raise PC.PCRefuse(str(exc))
    except ValueError as exc:
        if type(exc).__name__ != "ContractError":
            raise
        raise PC.PCRefuse("the bank breaks its contract: %s" % exc)


def _context(cfg, cfg_path, ecfg_path, ncpus, W=None, ctx=None):
    """(W, ctx), loaded when not given."""
    if W is None:
        W = PC.windows(cfg, ecfg_path)
    if ctx is None:
        ctx = _refusing(PM.context, cfg, cfg_path, ecfg_path, W, ncpus)
    return W, ctx


# ---------------------------------------------------------------- the node

def _compute(cfg, label, W, ctx, log):
    """Steps of Block N1 for one node; returns (arrays, provenance without
    seconds). Writes nothing."""
    names = [lv["name"] for lv in W["levels"]] + [PC.WINDOW_LEVEL]
    level, _key = PC.parse_label(label, names)
    pos, used_pos = PC.node_windows(W, label)
    js = W["js"]
    M, n_post, p = int(js["M"]), int(js["n_post"]), int(js["p"])
    if ctx["M"] != M:
        raise PC.PCRefuse("the context has %d members, the first look %d" % (ctx["M"], M))
    con = W["contaminated"][pos]
    n_con = int(np.sum(con))
    n_flag = int(np.sum(W["flag"][pos] & ~con))
    n_used = int(used_pos.size)
    if n_used == 0:
        raise PC.PCRefuse("node %s: no used window (%d window(s), %d contaminated, %d flagged, "
                          "exclude_flagged %s)" % (label, pos.size, n_con, n_flag,
                                                   cfg["exclude_flagged"]))
    try:
        pool_win, pool_draw, pool_member, r = pool_index(used_pos, W["draw_member"], M,
                                                         cfg["max_pool"])
    except ValueError as exc:
        raise PC.PCRefuse("node %s: %s" % (label, exc))
    N = int(pool_win.size)
    rows = W["rows"][used_pos].astype(np.int64)
    pool_u = np.asarray(W["draws"][used_pos[pool_win], pool_draw], dtype=np.float32)   # (P1)
    if pool_u.shape != (N, p):
        raise PC.PCRefuse("the first look's draws give a pool of %s, expected (%d, %d)"
                          % (pool_u.shape, N, p))
    x = np.ascontiguousarray(ctx["x"][rows])
    chunk = chunk_points(M, n_used)
    log("node %s (level %s): %d window(s), %d contaminated, %d flagged, %d used; M %d, n_post %d, "
        "r %d, N %d; %d point chunk(s) of <= %d"
        % (label, level, pos.size, n_con, n_flag, n_used, M, n_post, r, N,
           -(-N // chunk), chunk))

    keys = ("joint", "log_g", "logw", "joint_member", "logw_member")
    acc = dict((k, np.empty(N, dtype=np.float64)) for k in keys)
    own = np.empty(N, dtype=np.float64)
    for c0 in range(0, N, chunk):
        c1 = min(N, c0 + chunk)
        L = PM.log_q_members(ctx["models"], x, pool_u[c0:c1], ctx["batch"],
                             cfg["max_points"])                              # (M, c, n_used)
        wt = weights(L, pool_member[c0:c1])
        for k in keys:
            acc[k][c0:c1] = wt[k]
        own[c0:c1] = own_terms(L, pool_win[c0:c1])
        del L

    look_lq = _look_logq(W, rows)                                    # (n_used, n_post)
    own_max = own_check(own, look_lq[pool_win, pool_draw], float(cfg["_look"]["oracle_tol"]))

    nonfinite = int(np.sum(~np.isfinite(acc["joint"])))
    if nonfinite:
        log("  WARNING: %d of %d pool point(s) have a non-finite product density" % (nonfinite, N))
    try:
        ess = PC.ess(PC.normalised(acc["logw"]))                     # (P3), (P4)
    except ValueError:
        raise PC.PCRefuse("node %s: no pool point has a finite product density" % label)
    ess_member = np.full(M, np.nan, dtype=np.float64)
    for m in range(M):
        lw = np.where(pool_member == m, acc["logw_member"], -np.inf)    # (P5): member m's points
        if np.any(np.isfinite(lw)):
            ess_member[m] = PC.ess(PC.normalised(lw))
    A = PC.axes(cfg, js)
    axes = {"names": A["names"],
            "bounds": None if A["bounds"] is None else A["bounds"].tolist(),
            "log_axes": (None if A["log_mask"] is None
                         else [n for n, f in zip(A["names"], A["log_mask"]) if f]),
            "units": A["units"]}
    arrays = {"rows": rows, "pool_win": pool_win, "pool_draw": pool_draw,
              "pool_member": pool_member, "pool_u": pool_u}
    for k in keys:
        arrays[k] = acc[k].astype(np.float32)
    arrays["ess_member"] = ess_member.astype(np.float32)
    prov = {"schema": PC.NODE_SCHEMA, "label": label, "level": level,
            "ensemble": ctx["ensemble"], "bank": ctx["bank"], "M": M, "n_post": n_post, "p": p,
            "n_windows": int(pos.size), "n_contaminated": n_con, "n_flagged": n_flag,
            "n_used": n_used, "exclude_flagged": bool(cfg["exclude_flagged"]), "N": N,
            "draws_per_window_member": int(r), "ess": float(ess),
            "ess_min": float(cfg["ess_min"]), "reliable": bool(ess >= cfg["ess_min"]),
            "ess_member": [float(v) for v in ess_member], "own_max_abs_nats": own_max,
            "nonfinite_joint": nonfinite, "axes": axes, "shards": list(W["shards"]),
            "checks": cfg["_path"], "config": ctx["config"], "eval_config": ctx["eval_config"],
            "seconds": None, "ncpus": int(ctx["ncpus"])}
    return arrays, prov


def run(cfg_path, ecfg_path, checks_path, label, ncpus=None, log=print, ctx=None, W=None):
    """Block N1 for one node; returns the provenance dict written to the
    json. PC.PCRefuse on a refusal (nothing written). `ctx`, `W` reuse a
    loaded context (pc_model.context) and windows (pc_common.windows)."""
    t0 = time.time()
    cfg = PC.load(checks_path)
    if label not in cfg["nodes"]:
        raise PC.PCRefuse("node %r is not one of the configuration's nodes (%s)"
                          % (label, ", ".join(cfg["nodes"])))
    W, ctx = _context(cfg, cfg_path, ecfg_path, ncpus, W=W, ctx=ctx)
    arrays, prov = _refusing(_compute, cfg, label, W, ctx, log)
    npz, js_path = PC.node_paths(cfg, label)
    PC.write_npz_atomic(npz, arrays)
    prov["seconds"] = round(time.time() - t0, 1)
    doc = _strict(prov)
    json.dumps(doc, allow_nan=False)                 # strict JSON, or a ValueError here
    PC.write_json_atomic(js_path, doc)
    own = prov["own_max_abs_nats"]
    log("PC NODE OK: %s: %d window(s), N %d, ESS %.1f (%s), own-term max %s nats, %.1f s"
        % (label, prov["n_used"], prov["N"], prov["ess"],
           "reliable" if prov["reliable"] else "UNRELIABLE",
           "n/a" if own is None else "%.3g" % own, time.time() - t0))
    return doc


def run_all(cfg_path, ecfg_path, checks_path, ncpus=None, log=print):
    """--all: every label of `nodes`, the members and windows loaded once.
    Stops at the first refusal (the nodes before it are written)."""
    cfg = PC.load(checks_path)
    W, ctx = _context(cfg, cfg_path, ecfg_path, ncpus)
    return [run(cfg_path, ecfg_path, checks_path, lab, ncpus=ncpus, log=log, ctx=ctx, W=W)
            for lab in cfg["nodes"]]


def main(argv=None):
    """The command line; returns the exit code (0, 2 or 3)."""
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", required=True, help="the pipeline's project file")
    ap.add_argument("--eval-config", required=True, help="the recorded evaluation's file")
    ap.add_argument("--checks", required=True, help="the checks configuration (checks.json)")
    which = ap.add_mutually_exclusive_group(required=True)
    which.add_argument("--node", default=None, help="a label of the configuration's nodes")
    which.add_argument("--all", action="store_true", help="every label of nodes")
    ap.add_argument("--ncpus", type=int, default=None, help="default: the eval config's ncpus")
    try:
        args = ap.parse_args(argv)
    except SystemExit as exc:
        return EXIT_ARGS if exc.code else 0
    if args.ncpus is not None and args.ncpus < 1:
        print("--ncpus must be >= 1", flush=True)
        return EXIT_ARGS
    say = lambda t: print(t, flush=True)  # noqa: E731
    try:
        if args.all:
            run_all(args.config, args.eval_config, args.checks, ncpus=args.ncpus, log=say)
        else:
            run(args.config, args.eval_config, args.checks, args.node, ncpus=args.ncpus, log=say)
    except PC.PCRefuse as exc:
        print("REFUSE: %s" % exc, flush=True)
        return EXIT_REFUSE
    return 0


if __name__ == "__main__":
    sys.exit(main())
