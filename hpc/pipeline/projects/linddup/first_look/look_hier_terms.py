#!/usr/bin/env python3
"""Block L4 of specs/LINDDUP_FIRST_LOOK.md sec. 7 (D-266): the terms of one
top-level node G of the hierarchy -- for every candidate c of G (the K_h
densest draws of each non-contaminated window of G, L1's order) and every
non-contaminated window i of G, T[c, i] = log q_E(u_c | x_i), (E1).

    python3 look_hier_terms.py --config <pipeline config> --eval-config <rec
        eval config> --look-config <look_config.json> (--group g | --list)
        [--ncpus N]

--group g writes <out_root>/hier/terms_g<gggg>.npz and .json (the json last);
pass line LOOK HIER TERMS OK: group <g>/<n_G> ... . --list prints the
top-level nodes (g, label, cls, windows, not contaminated) and LOOK HIER
LIST OK: <n_G> group(s); it needs neither the members nor L1's files. Exit 2
on the arguments, 3 on a refusal (REFUSE: <why>, nothing written).

The draws and their mixture densities under their own window come from
L1's shards; every other density from the evaluation's per-member
ev_sample.logq_draws_of, the members rebuilt by ev_models.rebuild. This
module selects rows, indexes, and takes (E1) in float64 (scipy logsumexp).
All on the unit box; log densities in nats.

Pure ASCII, LF only.
"""

import argparse
import hashlib
import json
import math
import os
import sys
import time

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import look_common as LC  # noqa: E402

LC.eval_imports()

import numpy as np  # noqa: E402
import torch  # noqa: E402
from scipy.special import logsumexp  # noqa: E402

import config as C  # noqa: E402  (the pipeline's, put first by _evalpath)
import ev_models  # noqa: E402
import ev_plan  # noqa: E402
import ev_rec_config  # noqa: E402
import ev_rec_data  # noqa: E402
import ev_rec_plan  # noqa: E402
import ev_sample  # noqa: E402
import look_sample as LS  # noqa: E402  (block L1: candidates(), L1's ranking of the draws)

SCHEMA = "linddup_look_hier_terms/1"
EXIT_ARGS, EXIT_REFUSE = LC.EXIT_ARGS, LC.EXIT_REFUSE

# the json's keys (Block L4, "and .json (written last)")
PROVENANCE_KEYS = (
    "schema", "ensemble", "bank", "group", "n_groups", "label", "level", "cls", "K_h", "M",
    "n_post", "p", "n_w", "n_c", "n_contaminated", "own_max_abs_nats", "nonfinite_terms",
    "axes", "shards", "config", "eval_config", "look_config", "seconds", "ncpus")

# the shard json's keys that must equal this run's (step 1)
SHARD_MATCH = ("n_post", "M", "ensemble", "bank")


# ---------------------------------------------------------------- loading

def _bank(lc, cfg_path, ecfg_path):
    """The evaluation's configuration, the view, the ensemble and its real
    bank, chosen as in L1's step 1 (`bank`, or the ensemble's only one)."""
    ecfg = ev_rec_config.load(ecfg_path)
    view = ev_rec_plan.load_view(cfg_path, ecfg)
    e = ev_rec_plan.find(view, lc["ensemble"])
    if lc["bank"] is None:
        if len(e.banks) != 1:
            raise LC.LookRefuse("ensemble %s has %d real banks (%s) and the look's bank is null: "
                                "name one" % (e.name, len(e.banks), ", ".join(e.banks)))
        bank = e.banks[0]
    else:
        bank = lc["bank"]
        if bank not in e.banks:
            raise LC.LookRefuse("bank %r is not one of ensemble %s's banks (%s)"
                                % (bank, e.name, ", ".join(e.banks)))
    rec = ev_rec_data.recording(view, bank)
    return ecfg, view, e, bank, rec


def tree(rec, levels):
    """look_common.hier_nodes on the bank's columns; LookRefuse on its
    ValueError (levels not nested, a node of two classes)."""
    ids = dict((k, np.asarray(rec[k], dtype=np.int64)) for k in ev_rec_data.RECORDING_IDS)
    try:
        return LC.hier_nodes(ids, levels)
    except ValueError as exc:
        raise LC.LookRefuse("the hierarchy: %s" % exc)


def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read_shards(lc, wells_g, bank_well, want, rows_needed):
    """Step 1's shard checks and step 2's reading: the L1 shards holding the
    wells `wells_g` (look_common.shard_of_wells over the bank's wells),
    each json's SHARD_MATCH keys equal to `want`. Returns (draws (n_w,
    n_post, p) float32, logq_draws (n_w, n_post) float32) of the bank rows
    `rows_needed` (in that order) and the provenance list of the files
    read. LookRefuse when a shard is missing, disagrees, or lacks a row."""
    of = LC.shard_of_wells(bank_well, lc["n_shards"])
    shards = sorted(set(of[int(w)] for w in wells_g))
    n_w = int(rows_needed.size)
    draws, logq, prov = None, None, []
    done = np.zeros(n_w, dtype=bool)
    for k in shards:
        npz, js = LC.sample_paths(lc, k)
        for path in (npz, js):
            if not os.path.isfile(path):
                raise LC.LookRefuse("L1's shard %d is missing: no %s" % (k, path))
        with open(js) as fh:
            sj = json.load(fh)
        for key in SHARD_MATCH:
            if sj.get(key) != want[key]:
                raise LC.LookRefuse("L1's shard %d (%s) has %s %r, this run %r"
                                    % (k, js, key, sj.get(key), want[key]))
        with np.load(npz) as z:
            srows = np.asarray(z["rows"], dtype=np.int64)                 # ascending (L1)
            pos = np.searchsorted(srows, rows_needed)
            mine = pos < srows.size
            mine[mine] = srows[pos[mine]] == rows_needed[mine]
            mine &= ~done
            if np.any(mine):
                d = z["draws"]
                lq = z["logq_draws"]
                if draws is None:
                    draws = np.empty((n_w,) + d.shape[1:], dtype=np.float32)
                    logq = np.empty((n_w, lq.shape[1]), dtype=np.float32)
                draws[mine] = d[pos[mine]]
                logq[mine] = lq[pos[mine]]
                done |= mine
        prov.append({"shard": k, "npz": npz, "npz_sha256": _sha256(npz), "json": js,
                     "json_sha256": _sha256(js), "config_sha256": sj.get("config_sha256")})
    if not np.all(done):
        raise LC.LookRefuse("bank row(s) %s of the group are in none of L1's shards %s"
                            % ([int(r) for r in rows_needed[~done]][:10], shards))
    return draws, logq, prov


# ---------------------------------------------------------------- model

def candidates(logq_draws, K_h):
    """Step 2, D_i: per window (the rows of logq_draws (n_w, n_post), in
    bank order) its K_h draws by L1's order (look_sample.candidates: highest
    first, ties to the lower draw index, a non-finite value last). Returns
    (cand_win, cand_draw, cand_rank), each (n_w K_h,) int64, ordered by
    window (bank row), then rank."""
    n_w = int(logq_draws.shape[0])
    if n_w == 0:
        z = np.zeros(0, dtype=np.int64)
        return z, z.copy(), z.copy()
    _cw, cwin, cdraw, crank, without = LS.candidates(
        np.arange(n_w, dtype=np.int64), np.zeros(n_w, dtype=bool), logq_draws, K_h)
    assert not without
    return cwin, cdraw, crank


def terms(models, x, cand_u, batch):
    """Step 3: T (n_c, n_w) float32, T[c, i] = log q_E(cand_u[c] | x[i]) by
    (E1) in float64 over each member's ev_sample.logq_draws_of; the windows
    taken `batch` at a time so that the repeated candidates ((B, n_c, p)
    float32) and the members' densities ((M, B, n_c) float64) are held for
    at most B = batch windows. Non-finite values kept as they are."""
    M = len(models)
    n_w, n_c = int(x.shape[0]), int(cand_u.shape[0])
    T = np.empty((n_c, n_w), dtype=np.float32)
    u = np.asarray(cand_u, dtype=np.float32)
    for a in range(0, n_w, int(batch)):
        b = min(n_w, a + int(batch))
        rep = np.broadcast_to(u[None, :, :], (b - a, n_c, u.shape[1]))  # (B, n_c, p) view
        xb = np.ascontiguousarray(x[a:b])
        lq = np.stack([ev_sample.logq_draws_of(m, rep, xb, batch) for m in models])  # (M, B, n_c)
        with np.errstate(invalid="ignore"):
            T[:, a:b] = (logsumexp(lq, axis=0) - math.log(M)).T                     # (E1)
    return T


def own_check(T, cand_win, cand_draw, logq_draws, tol):
    """Step 4: max |T[c, own window] - L1's logq_draws of that draw| over
    the pairs where both are finite (None when there is none); LookRefuse
    above `tol` (NaN included)."""
    if cand_win.size == 0:
        return None
    a = T[np.arange(cand_win.size), cand_win].astype(np.float64)
    b = logq_draws[cand_win, cand_draw].astype(np.float64)
    fin = np.isfinite(a) & np.isfinite(b)
    one = np.isfinite(a) != np.isfinite(b)
    if np.any(one):
        j = int(np.flatnonzero(one)[0])
        raise LC.LookRefuse(
            "own-term check: candidate %d is finite on one side only (T %r, L1's logq_draws %r; "
            "%d such candidate(s)): the members are not the ones L1 sampled from?"
            % (j, float(a[j]), float(b[j]), int(np.count_nonzero(one))))
    if not np.any(fin):
        return None
    d = np.abs(a[fin] - b[fin])
    mx = float(np.max(d))
    if not mx <= tol:
        j = int(np.flatnonzero(fin)[int(np.argmax(d))])
        raise LC.LookRefuse(
            "own-term check: T of candidate %d under its own window differs from L1's logq_draws "
            "by %.3g nats, above oracle_tol %.3g (the members are not the ones L1 sampled from?)"
            % (j, mx, tol))
    return mx


# ---------------------------------------------------------------- the job

def _compute(lc, cfg_path, ecfg_path, group, ncpus, log):
    """Steps 1-4; returns (arrays, provenance without `seconds`). Writes
    nothing."""
    h = LC.hier_of(lc)
    ecfg, view, e, bank, rec = _bank(lc, cfg_path, ecfg_path)
    ncpus = int(ncpus or ecfg.ncpus)
    torch.set_num_threads(max(1, ncpus))
    levels = tree(rec, h["levels"])
    top = levels[-1]
    n_G = len(top["keys"])
    if not 0 <= group < n_G:
        raise LC.LookRefuse("group %d outside 0..%d (%d top-level node(s) of level %s)"
                            % (group, n_G - 1, n_G, top["name"]))
    in_g = top["node"] == group
    contaminated = np.asarray(rec["contaminated"], dtype=bool)
    rows = np.flatnonzero(in_g & ~contaminated).astype(np.int64)                 # A_G
    n_w, n_con = int(rows.size), int(np.sum(in_g & contaminated))
    bank_well = np.asarray(rec["well"], dtype=np.int64)
    wells_g = np.unique(bank_well[in_g])

    index, _sim_paths = ev_rec_data.sim_index(view)
    models, infos = [], []
    for r in e.records:
        m, info = ev_models.rebuild(r, index)
        models.append(m)
        infos.append(info)
    M, n_post, K_h, batch = len(models), lc["n_post"], h["candidates_per_window"], lc["batch_rows"]
    p = int(np.asarray(index.theta).shape[1])
    if n_post % M:
        raise LC.LookRefuse("n_post %d is not a multiple of the %d members" % (n_post, M))
    if K_h > n_post:
        raise LC.LookRefuse("hier.candidates_per_window %d exceeds n_post %d" % (K_h, n_post))
    log("ensemble %s, bank %s: group %d/%d %s (level %s, cls %d): %d window(s), %d contaminated; "
        "M %d, n_post %d, K_h %d" % (e.name, bank, group, n_G, top["labels"][group], top["name"],
                                     int(top["cls"][group]), n_w, n_con, M, n_post, K_h))

    want = {"n_post": n_post, "M": M, "ensemble": e.name, "bank": bank}
    draws, logq, shards = read_shards(lc, wells_g, bank_well, want, rows)
    if draws is None:                                     # A_G empty
        draws = np.zeros((0, n_post, p), dtype=np.float32)
        logq = np.zeros((0, n_post), dtype=np.float32)
    if draws.shape[1:] != (n_post, p):
        raise LC.LookRefuse("L1's draws are (., %d, %d), this run's n_post %d and p %d"
                            % (draws.shape[1], draws.shape[2], n_post, p))

    cwin, cdraw, crank = candidates(logq, K_h)
    cand_u = np.asarray(draws[cwin, cdraw], dtype=np.float32)
    x = np.ascontiguousarray(np.asarray(rec["x"])[rows])
    T = terms(models, x, cand_u, batch) if n_w else np.zeros((0, 0), dtype=np.float32)
    own = own_check(T, cwin, cdraw, logq, lc["oracle_tol"])
    bad = int(np.sum(~np.isfinite(T)))
    if bad:
        log("  WARNING: %d non-finite term(s) of %d" % (bad, T.size))
    log("  %d candidate(s) x %d window(s) x %d member(s); own-term max %s nats"
        % (cwin.size, n_w, M, "n/a" if own is None else "%.3g" % own))

    arrays = {"rows": rows}
    for k in ev_rec_data.RECORDING_IDS:
        arrays[k] = np.asarray(rec[k], dtype=np.int64)[rows]
    arrays.update(cand_win=cwin, cand_draw=cdraw, cand_rank=crank, cand_u=cand_u, terms=T)

    names, bounds = ev_rec_data.axes_of(index.sidecar, p)
    prov = {"schema": SCHEMA, "ensemble": e.name, "bank": bank, "group": int(group),
            "n_groups": n_G, "label": top["labels"][group], "level": top["name"],
            "cls": int(top["cls"][group]), "K_h": int(K_h), "M": M, "n_post": n_post, "p": p,
            "n_w": n_w, "n_c": int(cwin.size), "n_contaminated": n_con,
            "own_max_abs_nats": own, "nonfinite_terms": bad,
            "axes": {"names": names, "bounds": None if bounds is None else bounds.tolist()},
            "shards": shards, "config": view.cfg.path, "eval_config": ecfg.path,
            "look_config": lc["_path"], "seconds": None, "ncpus": ncpus}
    return arrays, prov


def _refusing(fn, *args):
    """fn(*args), the evaluation's refusals turned into LC.LookRefuse."""
    try:
        return fn(*args)
    except (ev_plan.RefuseError, ev_rec_config.RecEvalConfigError, C.ConfigError) as exc:
        raise LC.LookRefuse(str(exc))
    except ValueError as exc:
        # a bank that breaks its contract (latent_bank.ContractError, a ValueError)
        if type(exc).__name__ != "ContractError":
            raise
        raise LC.LookRefuse("the bank breaks its contract: %s" % exc)


def run(cfg_path, ecfg_path, look_path, group, ncpus=None, log=print):
    """The terms of top-level node `group` per the Block L4 entry; returns
    the provenance dict written to the json. LC.LookRefuse on a refusal
    (g outside 0..n_G-1 included), nothing written."""
    t0 = time.time()
    lc = LC.load(look_path)
    arrays, prov = _refusing(_compute, lc, cfg_path, ecfg_path, int(group), ncpus, log)
    npz, js = LC.hier_terms_paths(lc, prov["group"])
    LC.write_npz_atomic(npz, arrays)
    prov["seconds"] = round(time.time() - t0, 1)
    LC.write_json_atomic(js, prov)
    own = prov["own_max_abs_nats"]
    log("LOOK HIER TERMS OK: group %d/%d %s: %d window(s), %d candidate(s), own-term max %s "
        "nats, %.1f s" % (prov["group"], prov["n_groups"], prov["label"], prov["n_w"],
                          prov["n_c"], "%.3g" % (float("nan") if own is None else own),
                          time.time() - t0))
    return prov


def _list(lc, cfg_path, ecfg_path):
    """--list: (lines, n_G) of the top-level nodes; no member, no L1 file."""
    h = LC.hier_of(lc)
    _ecfg, _view, _e, _bank_name, rec = _bank(lc, cfg_path, ecfg_path)
    top = tree(rec, h["levels"])[-1]
    con = np.asarray(rec["contaminated"], dtype=bool)
    lines = []
    for g, lab in enumerate(top["labels"]):
        sel = top["node"] == g
        lines.append("%d\t%s\t%d\t%d\t%d" % (g, lab, int(top["cls"][g]), int(np.sum(sel)),
                                             int(np.sum(sel & ~con))))
    return lines, len(top["labels"])


def list_groups(cfg_path, ecfg_path, look_path, log=print):
    """Prints the --list lines and the pass line; returns n_G."""
    lc = LC.load(look_path)
    lines, n_G = _refusing(_list, lc, cfg_path, ecfg_path)
    for line in lines:
        log(line)
    log("LOOK HIER LIST OK: %d group(s)" % n_G)
    return n_G


def main(argv=None):
    """The command line; returns the exit code (0, 2 or 3)."""
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", required=True, help="the pipeline's project file (<tag>.json)")
    ap.add_argument("--eval-config", required=True,
                    help="the recorded evaluation's file (<tag>_rec_eval.json)")
    ap.add_argument("--look-config", required=True, help="look_config.json (with a hier block)")
    which = ap.add_mutually_exclusive_group(required=True)
    which.add_argument("--group", type=int, default=None, help="g, 0 <= g < n_G")
    which.add_argument("--list", action="store_true", help="list the top-level nodes")
    ap.add_argument("--ncpus", type=int, default=None, help="default: the eval config's ncpus")
    try:
        args = ap.parse_args(argv)
    except SystemExit as exc:
        return EXIT_ARGS if exc.code else 0
    say = lambda t: print(t, flush=True)  # noqa: E731
    try:
        if args.list:
            list_groups(args.config, args.eval_config, args.look_config, log=say)
        else:
            run(args.config, args.eval_config, args.look_config, args.group, ncpus=args.ncpus,
                log=say)
    except LC.LookRefuse as exc:
        print("REFUSE: %s" % exc, flush=True)
        return EXIT_REFUSE
    return 0


if __name__ == "__main__":
    sys.exit(main())
