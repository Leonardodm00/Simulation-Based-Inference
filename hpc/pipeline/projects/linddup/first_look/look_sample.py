#!/usr/bin/env python3
"""Block L1 of specs/LINDDUP_FIRST_LOOK.md (D-252): the sampling of one shard
of LindDUP's real bank under A1's ensemble -- draws, mixture densities,
embeddings, the candidates of each well's joint MAP and their joint scores
(E1)-(E2), and (shard 0) the embeddings of held-out simulated rows.

    python3 look_sample.py --config <pipeline config> --eval-config <rec eval
        config> --look-config <look_config.json> --shard k [--ncpus N]

Writes <out_root>/samples/look_sample_s<k>.npz and .json (the json last).
Pass line: LOOK SAMPLE OK: shard <k>/<n_shards>: ...; exit 2 on the
arguments, 3 on a refusal (REFUSE: <why>, nothing written).

Every density, draw and embedding comes from the evaluation's per-member
functions (ev_sample: logq_at, logq_draws_of, embed, sample_set); this module
selects rows, indexes, and sums (E1)-(E2) in float64. All on the unit box;
log densities in nats.

Pure ASCII, LF only.
"""

import argparse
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
import run_joint_arms as R  # noqa: E402  (R._rows_x: simulated rows' windows, as ev_rec_sample)

SCHEMA = "linddup_look_sample/1"
EXIT_ARGS, EXIT_REFUSE = LC.EXIT_ARGS, LC.EXIT_REFUSE

# the json's keys (Block L1, "Output samples/look_sample_s<k>.json")
PROVENANCE_KEYS = (
    "schema", "ensemble", "bank", "shard", "n_shards", "wells", "M", "n_post", "p", "K",
    "axes", "members", "oracle", "seed", "seeds", "n", "n_c", "n_ref",
    "wells_without_windows", "config", "config_sha256", "eval_config", "look_config",
    "seconds", "ncpus")


# ---------------------------------------------------------------- loading

def _load(lc, cfg_path, ecfg_path, ncpus, log):
    """Step 1: the evaluation's configuration, the view, the ensemble, its
    real bank, the simulated index, the rebuilt members, their recorded
    per-row NLL and the report rows of their split. Refusals are the
    evaluation's exceptions (converted by run) or LC.LookRefuse."""
    ecfg = ev_rec_config.load(ecfg_path)
    ncpus = int(ncpus or ecfg.ncpus)
    torch.set_num_threads(max(1, ncpus))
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
    index, _sim_paths = ev_rec_data.sim_index(view)
    models, infos, nlls = [], [], []
    for r in e.records:
        m, info = ev_models.rebuild(r, index)
        models.append(m)
        infos.append(info)
        with np.load(info["record"][:-len(".json")] + "_perrow.npz") as z:
            nlls.append(np.asarray(z["nll"], dtype=np.float64))
        log("  member seed %d rebuilt (%s backbone, E %d)"
            % (info["seed"], info["backbone"], info["embedding_size"]))
    M = len(models)
    if lc["n_post"] % M:
        raise LC.LookRefuse("n_post %d is not a multiple of the %d members" % (lc["n_post"], M))
    with open(e.records[0]) as fh:
        rec0 = json.load(fh)
    report = np.asarray(ev_rec_data.report_rows(index, rec0["split_fracs"], rec0["split_seed"],
                                                rec0["split_hash"]), dtype=np.int64)
    return {"ecfg": ecfg, "ncpus": ncpus, "view": view, "e": e, "bank": bank, "rec": rec,
            "index": index, "models": models, "infos": infos, "nlls": nlls, "report": report}


def _sim_x(index, rows):
    """(len(rows), W) float32: the simulated bank's windows at `rows`."""
    rows = np.asarray(rows, dtype=np.int64)
    if rows.size == 0:
        return np.zeros((0, int(index.sidecar.get("W", 0))), dtype=np.float32)
    return np.ascontiguousarray(R._rows_x(index, rows).numpy(), dtype=np.float32)


# ---------------------------------------------------------------- model

def oracle_positions(theta_report, n_rows):
    """Step 2's rows: the positions (into the report rows, bank order) of
    the first `n_rows` whose theta is in the open box (0, 1)^p."""
    th = np.asarray(theta_report, dtype=np.float64)
    return np.flatnonzero(np.all((th > 0.0) & (th < 1.0), axis=1))[:int(n_rows)]


def oracle(models, infos, nlls, n_report, pos, theta, x, tol, batch):
    """Step 2: each member's log q_m at the oracle rows (`theta` (k, p) and
    `x` (k, W) at the positions `pos` of the report rows) against its
    recorded per-row NLL `nlls[m]` ((n_report,), indexed by the report
    rows' rank). Returns {max_abs_nats, mean_abs_nats} per member;
    LookRefuse above `tol` (or NaN)."""
    if pos.size == 0:
        raise LC.LookRefuse("no report row of the simulated bank has its theta in the open box: "
                            "the oracle has nothing to check")
    ones = np.ones(pos.size, dtype=bool)
    o_max, o_mean = [], []
    for m, info, nll in zip(models, infos, nlls):
        if nll.shape != (int(n_report),):
            raise LC.LookRefuse("member seed %d: its _perrow.npz has %d report rows, the split has "
                                "%d (%s)" % (info["seed"], nll.size, n_report, info["record"]))
        dif = np.abs(nll[pos] + ev_sample.logq_at(m, theta, x, ones, batch))
        o_max.append(float(np.max(dif)))
        o_mean.append(float(np.mean(dif)))
        if not o_max[-1] <= tol:
            raise LC.LookRefuse(
                "member seed %d does not reproduce its report-split NLL on %d row(s): largest "
                "difference %.3g nats, mean %.3g, above oracle_tol %.3g (%s)"
                % (info["seed"], pos.size, o_max[-1], o_mean[-1], tol, info["record"]))
    return {"max_abs_nats": o_max, "mean_abs_nats": o_mean}


def candidates(well, contaminated, logq_draws, K):
    """Step 4, the selection: per well (ascending), per window of I_w (bank
    order), the K draws with the highest logq_draws (ties: lower draw index
    first). A non-finite value (NaN, +inf or -inf) ranks as -inf, i.e. last
    (amendment 3, F1), so that (E4)'s S, the best finite value, is rank 0.
    Returns (cand_well, cand_win, cand_draw, cand_rank), each (n_c,) int64,
    and the list of wells whose I_w is empty."""
    K = int(K)
    parts = ([], [], [], [])
    without = []
    for w in np.unique(well):
        wins = np.flatnonzero((well == w) & ~contaminated)
        if wins.size == 0:
            without.append(int(w))
            continue
        for i in wins:
            lq = np.where(np.isfinite(logq_draws[i]), logq_draws[i], -np.inf)
            top = np.argsort(-lq, kind="stable")[:K]
            parts[0].append(np.full(K, w, dtype=np.int64))
            parts[1].append(np.full(K, i, dtype=np.int64))
            parts[2].append(top.astype(np.int64))
            parts[3].append(np.arange(K, dtype=np.int64))
    out = tuple(np.concatenate(a) if a else np.zeros(0, dtype=np.int64) for a in parts)
    return out + (without,)


def joint_scores(models, x, draws, well, contaminated, cand_well, cand_win, cand_draw, batch):
    """Step 4, (E2): J_w(u) = sum_{i in I_w} log q_E(u | x_i) for every
    candidate u of well w: each member's log q by ev_sample.logq_draws_of on
    the candidates repeated for each window of I_w ((|I_w|, |C_w|, p)), then
    (E1) and the sum over windows in float64. Returns (cand_joint (n_c,)
    float64, cand_nwin (n_c,) int64)."""
    M = len(models)
    joint = np.full(cand_well.size, np.nan, dtype=np.float64)
    nwin = np.zeros(cand_well.size, dtype=np.int64)
    for w in np.unique(cand_well):
        sel = np.flatnonzero(cand_well == w)
        wins = np.flatnonzero((well == w) & ~contaminated)
        u = draws[cand_win[sel], cand_draw[sel]]                              # (|C_w|, p) float32
        rep = np.repeat(u[None, :, :], wins.size, axis=0)                     # (|I_w|, |C_w|, p)
        xw = np.ascontiguousarray(x[wins])
        lq = np.stack([ev_sample.logq_draws_of(m, rep, xw, batch) for m in models])
        joint[sel] = np.sum(logsumexp(lq, axis=0) - math.log(M), axis=0)      # (E1), then (E2)
        nwin[sel] = wins.size
    return joint, nwin


def reference_rows(report, donor_report, per_network, max_rows):
    """Step 5's rows: the report rows in bank order, at most `per_network`
    per network (ev_rec_data.draw_rows on their donors), the first
    `max_rows` of them."""
    keep = np.asarray(ev_rec_data.draw_rows(donor_report, int(per_network)), dtype=bool)
    return np.asarray(report, dtype=np.int64)[keep][:int(max_rows)]


def embeddings(models, x, batch, d_z):
    """(M, n, d_z) float32: each member's embedding of the n windows `x`
    (ev_sample.embed); zero rows when n is 0."""
    if x.shape[0] == 0:
        return np.zeros((len(models), 0, int(d_z)), dtype=np.float32)
    return np.stack([ev_sample.embed(m, x, batch) for m in models]).astype(np.float32)


# ---------------------------------------------------------------- the job

def _compute(lc, cfg_path, ecfg_path, shard, ncpus, log):
    """Steps 1-5; returns (arrays, provenance without `seconds`). Writes
    nothing."""
    L = _load(lc, cfg_path, ecfg_path, ncpus, log)
    models, infos, index, rec, report = L["models"], L["infos"], L["index"], L["rec"], L["report"]
    M, n_post, K, batch = len(models), lc["n_post"], lc["candidates_per_window"], lc["batch_rows"]
    p = int(np.asarray(index.theta).shape[1])
    n_shards = lc["n_shards"]

    # ---- step 3's rows, chosen before any computation (a refusal writes nothing)
    of = LC.shard_of_wells(rec["well"], n_shards)
    wells = sorted(w for w, k_w in of.items() if k_w == shard)
    if not wells:
        raise LC.LookRefuse("shard %d of %d has no well: the bank has %d well(s)"
                            % (shard, n_shards, len(of)))
    rows = np.flatnonzero(np.isin(rec["well"], wells)).astype(np.int64)
    n = int(rows.size)
    log("ensemble %s, bank %s: shard %d/%d, %d window(s) of %d well(s); M %d, n_post %d, K %d"
        % (L["e"].name, L["bank"], shard, n_shards, n, len(wells), M, n_post, K))

    # ---- step 2: the oracle
    theta_all = np.asarray(index.theta, dtype=np.float64)
    donor_all = np.asarray(index.donor, dtype=np.int64)
    pos = oracle_positions(theta_all[report], lc["oracle_rows"])
    orc = oracle(models, infos, L["nlls"], report.size, pos, theta_all[report[pos]],
                 _sim_x(index, report[pos]), lc["oracle_tol"], batch)
    orc.update(rows=[int(r) for r in report[pos]], tol=float(lc["oracle_tol"]))
    log("  oracle on %d report row(s): max %s nats, mean %s"
        % (len(orc["rows"]), ", ".join("%.3g" % v for v in orc["max_abs_nats"]),
           ", ".join("%.3g" % v for v in orc["mean_abs_nats"])))

    # ---- step 3: the shard's windows under the ensemble (no row in the box)
    seed_k = ev_plan.seed_of(lc["seed"], "look", shard)
    x = np.ascontiguousarray(rec["x"][rows])
    s = ev_sample.sample_set(models, x, np.zeros((n, p), dtype=np.float64),
                             np.zeros(n, dtype=bool), n_post, seed_k, batch, log)
    arrays = {"rows": rows}
    for k in ev_rec_data.RECORDING_IDS:
        arrays[k] = np.asarray(rec[k], dtype=np.int64)[rows]
    arrays["contaminated"] = np.asarray(rec["contaminated"], dtype=bool)[rows]
    for k in ("draws", "draw_member", "logq_draws", "z"):
        arrays[k] = s[k]
    bad = int(np.sum(~np.isfinite(s["logq_draws"])))
    if bad:
        log("  WARNING: %d non-finite logq_draws value(s) in this shard" % bad)

    # ---- step 4: the candidates and their joint scores
    cw, cwin, cdraw, crank, without = candidates(arrays["well"], arrays["contaminated"],
                                                 s["logq_draws"], K)
    for w in without:
        log("  well %d: every window contaminated (I_w empty), no candidate" % w)
    joint, nwin = joint_scores(models, x, s["draws"], arrays["well"], arrays["contaminated"],
                               cw, cwin, cdraw, batch)
    arrays.update(cand_well=cw, cand_win=cwin, cand_draw=cdraw, cand_rank=crank,
                  cand_u=np.asarray(s["draws"][cwin, cdraw], dtype=np.float32),
                  cand_joint=joint, cand_nwin=nwin)
    log("  %d candidate(s) of %d well(s), each scored over its well's windows (E2)"
        % (cw.size, len(wells) - len(without)))

    # ---- step 5: the reference rows (shard 0 only; zero rows elsewhere)
    d_z = int(s["z"].shape[2])
    ref = (reference_rows(report, donor_all[report], lc["sim_ref_rows_per_network"],
                          lc["sim_ref_max_rows"]) if shard == 0 else np.zeros(0, dtype=np.int64))
    arrays.update(sim_rows=ref, sim_donor=donor_all[ref], sim_u=theta_all[ref],
                  z_sim=embeddings(models, _sim_x(index, ref), batch, d_z))

    names, bounds = ev_rec_data.axes_of(index.sidecar, p)
    view, ecfg = L["view"], L["ecfg"]
    prov = {"schema": SCHEMA, "ensemble": L["e"].name, "bank": L["bank"], "shard": shard,
            "n_shards": n_shards, "wells": [int(w) for w in wells], "M": M, "n_post": n_post,
            "p": p, "K": K,
            "axes": {"names": names, "bounds": None if bounds is None else bounds.tolist()},
            "members": infos, "oracle": orc, "seed": lc["seed"],
            "seeds": {"shard": seed_k, "member_draws": [seed_k + m for m in range(M)]},
            "n": n, "n_c": int(cw.size), "n_ref": int(ref.size),
            "wells_without_windows": without, "config": view.cfg.path,
            "config_sha256": view.cfg.sha256, "eval_config": ecfg.path,
            "look_config": lc["_path"], "seconds": None, "ncpus": L["ncpus"]}
    return arrays, prov


def run(cfg_path, ecfg_path, look_path, shard, ncpus=None, log=print):
    """Samples shard `shard` (0 <= shard < n_shards) per the Block L1 entry;
    returns the provenance dict written to the json. LC.LookRefuse on a
    refusal, nothing written; ValueError for a shard outside 0..n_shards-1
    (main checks it first: exit 2)."""
    t0 = time.time()
    lc = LC.load(look_path)
    shard = int(shard)
    if not 0 <= shard < lc["n_shards"]:
        raise ValueError("shard %d outside 0..%d" % (shard, lc["n_shards"] - 1))
    try:
        arrays, prov = _compute(lc, cfg_path, ecfg_path, shard, ncpus, log)
    except (ev_plan.RefuseError, ev_rec_config.RecEvalConfigError, C.ConfigError) as exc:
        raise LC.LookRefuse(str(exc))
    except ValueError as exc:
        # a bank that breaks its contract (latent_bank.ContractError, a ValueError)
        if type(exc).__name__ != "ContractError":
            raise
        raise LC.LookRefuse("the bank breaks its contract: %s" % exc)
    npz, js = LC.sample_paths(lc, shard)
    LC.write_npz_atomic(npz, arrays)
    prov["seconds"] = round(time.time() - t0, 1)
    LC.write_json_atomic(js, prov)
    log("LOOK SAMPLE OK: shard %d/%d: %d window(s) of %d well(s), %d candidate(s), %d reference "
        "row(s), oracle max %.3g nats, %.1f s"
        % (shard, prov["n_shards"], prov["n"], len(prov["wells"]), prov["n_c"], prov["n_ref"],
           max(prov["oracle"]["max_abs_nats"]), time.time() - t0))
    return prov


def main(argv=None):
    """The command line; returns the exit code (0, 2 or 3)."""
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", required=True, help="the pipeline's project file (<tag>.json)")
    ap.add_argument("--eval-config", required=True,
                    help="the recorded evaluation's file (<tag>_rec_eval.json)")
    ap.add_argument("--look-config", required=True, help="look_config.json")
    ap.add_argument("--shard", required=True, type=int, help="k, 0 <= k < n_shards")
    ap.add_argument("--ncpus", type=int, default=None, help="default: the eval config's ncpus")
    try:
        args = ap.parse_args(argv)
    except SystemExit as exc:
        return EXIT_ARGS if exc.code else 0
    try:
        n_shards = LC.load(args.look_config)["n_shards"]
    except LC.LookRefuse as exc:
        print("REFUSE: %s" % exc, flush=True)
        return EXIT_REFUSE
    if not 0 <= args.shard < n_shards:
        print("look_sample.py: error: --shard %d outside 0..%d (n_shards %d)"
              % (args.shard, n_shards - 1, n_shards), flush=True)
        return EXIT_ARGS
    try:
        run(args.config, args.eval_config, args.look_config, args.shard, ncpus=args.ncpus,
            log=lambda t: print(t, flush=True))
    except LC.LookRefuse as exc:
        print("REFUSE: %s" % exc, flush=True)
        return EXIT_REFUSE
    return 0


if __name__ == "__main__":
    sys.exit(main())
