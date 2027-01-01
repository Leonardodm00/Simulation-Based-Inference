"""Reference test of steps S1 and S2 on the toy -- Block 4 of specs/POSTTRAIN.md.

Blocks 1 to 3 together at the toy's reference size, against the numbers of
specs/POSTTRAIN.md sec. 4: the simulator with its exact posterior (toy.py),
the small estimator trained jointly (toy_net.py), and the rule of need
(need.py) for two nodes, one of windows from the corner of the prior, where
simulated windows are sparse, and one of windows from the prior.

Oracles, each for every seed (the bounds and what was observed are in CFG)
    1  the estimator learned the bulk: mean KL_hat over prior windows
    2  the corner is where it fails: mean KL_hat, corner minus prior windows
    3  the rule finds the corner node: p, excess, verdict "worse than the bulk"
    4  the rule leaves a node of prior windows alone: its bound g_R + s - g_B,
       p, verdict "as the bulk"
    5  the corner node's region is not the corner: share of its rows whose
       theta lies in the corner (nearness is in the embedding)

It exercises (PT-TOY-CFG-01), (PT-TOY-PRIOR-01), (PT-TOY-SIG-01),
(PT-TOY-SIM-01), (PT-TOY-POST-01), (PT-TOY-ERR-01), (PT-TOY-NETCFG-01),
(PT-TOY-ENC-01), (PT-TOY-FLOW-01), (PT-TOY-FIT-01), (PT-TOY-HPD-01),
(PT-NEED-CFG-01), (PT-REGION-01), (PT-GAP-01), (PT-NULL-01), (PT-NEED-02)
and (PT-VERDICT-02).

Run (slow: about two minutes per seed on one core; not part of the smoke tests)
    OMP_NUM_THREADS=1 python3 hpc/posttrain/tests/test_reference_toy.py
    OMP_NUM_THREADS=1 python3 hpc/posttrain/tests/test_reference_toy.py --seeds 0
        Prints, per seed, each measured value beside its bound and PASS or
        FAIL; exit code 1 if any oracle failed.

A bound that fails is an issue to report, never a number to re-tune.

Pure ASCII, LF only.
"""

import argparse
import sys
import time
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import _ptpath  # noqa: E402,F401
import need  # noqa: E402
import toy  # noqa: E402
import toy_net  # noqa: E402

CFG = dict(
    seeds=(0, 1),
    n_train=20000,        # training pairs from the prior
    n_sel=4000,           # selection pairs from the prior (early stopping)
    n_eval=240,           # windows per group whose exact posterior is drawn
    n_post=256,           # draws of each exact posterior
    n_node=60,            # windows of each node
    n_pool=40000,         # held-out pairs from the prior: the pool of the regions
    n_bulk=2000,          # pool rows outside the region: the bulk
    hpd_draws=256,        # draws of the flow per HPD value
    # bounds (specs/POSTTRAIN.md, Block 4), with what this test measured at seeds 0 to 3 (D-363)
    kl_prior_max=0.60,    # oracle 1: observed 0.28 to 0.37 nats
    kl_gap_min=1.5,       # oracle 2: observed 1.90 to 2.37 nats
    corner_p_max=0.005,   # oracle 3: observed 0.0005, the smallest 2,000 draws allow
    corner_excess_min=0.05,   # oracle 3: delta, the excess the rule treats as mattering; observed 0.086 to 0.156
    prior_bound_max=0.05,     # oracle 4: the bound g_R + s - g_B, observed 0.024 to 0.040
    prior_p_min=0.05,         # oracle 4: observed 0.10 to 0.42
    corner_share=(0.3, 0.8),  # oracle 5: observed 0.50 to 0.59
)


def mean_kl(sim, net, x, n_post, gen):
    """Mean over the windows x (n, dim_x) of KL_hat(p(. | x) || q(. | x)), nats."""
    log_p, log_q, w = [], [], []
    with torch.no_grad():
        z = net.embed(x)
        for i in range(x.shape[0]):
            theta, lp, ws = sim.posterior_draws(x[i], n_post, gen)
            log_p.append(lp.numpy())
            w.append(ws.numpy())
            log_q.append(net.log_q(theta, z[i].expand(n_post, -1)).double().numpy())
    kl, _entropy = toy.kl_and_entropy(np.stack(log_p), np.stack(log_q), np.stack(w))
    return float(kl.mean())


def node_check(net, x_node, theta_pool, x_pool, z_pool, cfg, need_cfg, seed, rng):
    """The rule of need for one node, alone in its family: the verdict's dict,
    and the region's rows (indices into the pool)."""
    with torch.no_grad():
        z_node = net.embed(x_node).numpy()[None]                       # (1, n_node, dim_z)
    region = need.region_rows(z_node, z_pool, np.arange(cfg["n_pool"]), need_cfg.k)["rows"]
    rest = np.setdiff1d(np.arange(cfg["n_pool"]), region)
    bulk = np.sort(rng.choice(rest, cfg["n_bulk"], replace=False))
    hpd_region = toy_net.hpd(net, x_pool[region], theta_pool[region], cfg["hpd_draws"], seed)
    hpd_bulk = toy_net.hpd(net, x_pool[bulk], theta_pool[bulk], cfg["hpd_draws"], seed + 1)
    verdict = need.verdicts([need.node_need(hpd_region, hpd_bulk, need_cfg, rng)], need_cfg)[0]
    return verdict, region


def run_seed(seed, cfg):
    """The measured values of one seed and its list of (oracle, passed, text)."""
    t0 = time.time()
    toy_cfg, need_cfg = toy.ToyConfig(), need.NeedConfig()
    gen = torch.Generator().manual_seed(seed)
    rng = np.random.default_rng(seed)
    torch.manual_seed(seed)                                            # the net's initial weights
    sim = toy.Simulator(toy_cfg, gen)
    theta = toy.prior_draws(cfg["n_train"], gen)
    x = sim.sample(theta, gen)
    theta_sel = toy.prior_draws(cfg["n_sel"], gen)
    x_sel = sim.sample(theta_sel, gen)
    net = toy_net.ToyNet(toy_net.NetConfig(dim_x=toy_cfg.dim_x))
    fit = toy_net.fit(net, theta, x, theta_sel, x_sel, toy_net.FitConfig(), gen, train_encoder=True)
    t_fit = time.time() - t0

    x_corner = sim.sample(toy.corner_draws(cfg["n_eval"], toy_cfg, gen), gen)
    x_prior = sim.sample(toy.prior_draws(cfg["n_eval"], gen), gen)
    kl_corner = mean_kl(sim, net, x_corner, cfg["n_post"], gen)
    kl_prior = mean_kl(sim, net, x_prior, cfg["n_post"], gen)

    theta_pool = toy.prior_draws(cfg["n_pool"], gen)
    x_pool = sim.sample(theta_pool, gen)
    with torch.no_grad():
        z_pool = net.embed(x_pool).numpy()[None]                       # (1, n_pool, dim_z)
    node_corner = sim.sample(toy.corner_draws(cfg["n_node"], toy_cfg, gen), gen)
    node_prior = sim.sample(toy.prior_draws(cfg["n_node"], gen), gen)
    v_corner, rows_corner = node_check(net, node_corner, theta_pool, x_pool, z_pool, cfg, need_cfg, seed, rng)
    v_prior, _rows_prior = node_check(net, node_prior, theta_pool, x_pool, z_pool, cfg, need_cfg, seed + 10, rng)
    share = float(toy.in_corner(theta_pool[rows_corner], toy_cfg).double().mean())
    bound_prior = v_prior["bound"]

    checks = [
        ("1", kl_prior <= cfg["kl_prior_max"],
         "mean KL_hat, prior windows %.3f <= %.2f nats" % (kl_prior, cfg["kl_prior_max"])),
        ("2", kl_corner - kl_prior >= cfg["kl_gap_min"],
         "mean KL_hat, corner minus prior %.3f - %.3f = %.3f >= %.1f nats"
         % (kl_corner, kl_prior, kl_corner - kl_prior, cfg["kl_gap_min"])),
        ("3", v_corner["p"] <= cfg["corner_p_max"] and v_corner["excess"] >= cfg["corner_excess_min"]
         and v_corner["verdict"] == need.WORSE,
         "corner node: %d region rows, gap %.3f, null median %.3f, p %.4f <= %.3f, excess %.3f >= %.2f, "
         "verdict '%s'" % (v_corner["n_region"], v_corner["gap_region"], v_corner["null_median"], v_corner["p"],
                           cfg["corner_p_max"], v_corner["excess"], cfg["corner_excess_min"], v_corner["verdict"])),
        ("4", bound_prior <= cfg["prior_bound_max"] and v_prior["p"] > cfg["prior_p_min"]
         and v_prior["verdict"] == need.AS_BULK,
         "prior node: %d region rows, gap %.3f, null median %.3f, excess %.3f, sensitivity %.3f, "
         "bulk's gap %.3f, bound %.3f <= %.2f, p %.3f > %.2f, verdict '%s'"
         % (v_prior["n_region"], v_prior["gap_region"], v_prior["null_median"], v_prior["excess"],
            v_prior["sensitivity"], v_prior["gap_bulk"], bound_prior, cfg["prior_bound_max"], v_prior["p"],
            cfg["prior_p_min"], v_prior["verdict"])),
        ("5", cfg["corner_share"][0] <= share <= cfg["corner_share"][1],
         "share of the corner node's region rows with theta in the corner %.2f in [%.1f, %.1f]"
         % (share, cfg["corner_share"][0], cfg["corner_share"][1])),
    ]
    head = ("seed %d: fit %d epochs (best %d, selection loss %.3f) in %.0f s; all in %.0f s"
            % (seed, fit["epochs"], fit["best_epoch"], fit["sel_best"], t_fit, time.time() - t0))
    return head, checks


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--seeds", type=int, nargs="+", default=list(CFG["seeds"]))
    args = parser.parse_args()
    print("== test_reference_toy.py | python %s | numpy %s | torch %s | threads %d"
          % (sys.version.split()[0], np.__version__, torch.__version__, torch.get_num_threads()))
    failed = 0
    for seed in args.seeds:
        head, checks = run_seed(seed, CFG)
        print(head)
        for name, ok, text in checks:
            failed += not ok
            print("  %s  oracle %s  %s" % ("PASS" if ok else "FAIL", name, text))
        sys.stdout.flush()
    print("-- %d seed(s), %d oracle(s) failed" % (len(args.seeds), failed))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
