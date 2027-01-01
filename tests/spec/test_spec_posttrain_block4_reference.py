"""Spec-derived tests of Block 4 of specs/POSTTRAIN.md and of the boundaries between Blocks 1, 2 and 3.

The reference test itself (two minutes per seed) is run from the command
line, not from here. ASCII, LF only.
"""
import re
import sys
from pathlib import Path

import numpy as np
import pytest
import torch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "hpc" / "posttrain"))
sys.path.insert(0, str(ROOT / "hpc" / "posttrain" / "tests"))
import _ptpath  # noqa: E402,F401
import need  # noqa: E402
import test_reference_toy as ref  # noqa: E402
import toy  # noqa: E402
import toy_net as tn  # noqa: E402


def test_sizes_and_bounds_are_those_of_the_entry():
    want = dict(seeds=(0, 1), n_train=20000, n_sel=4000, n_eval=240, n_post=256, n_node=60, n_pool=40000,
                n_bulk=2000, kl_prior_max=0.60, kl_gap_min=1.5, corner_p_max=0.005, corner_excess_min=0.05,
                prior_bound_max=0.05, prior_p_min=0.05, corner_share=(0.3, 0.8))
    assert {k: ref.CFG[k] for k in want} == want


@pytest.mark.parametrize("ok,status", [(True, 0), (False, 1)])
def test_exit_status(monkeypatch, ok, status):
    monkeypatch.setattr(ref, "run_seed", lambda seed, cfg: ("head", [("1", ok, "text")]))
    monkeypatch.setattr(sys, "argv", ["x", "--seeds", "0"])
    assert ref.main() == status


def chain(dim_x, dim_z, members, cfg):
    """Blocks 1 -> 2 -> 3 at small size with components other than the defaults."""
    g = torch.Generator().manual_seed(0)
    tc = toy.ToyConfig(dim_x=dim_x, sigma=0.5, grid=(24, 24, 12), kappa=0.9)
    sim = toy.Simulator(tc, g)
    th = toy.prior_draws(1500, g)
    x = sim.sample(th, g)
    pool = toy.prior_draws(1200, g)
    xp = sim.sample(pool, g)
    xn = sim.sample(toy.corner_draws(20, tc, g), g)
    nets = []
    for m in range(members):
        torch.manual_seed(m)
        nets.append(tn.ToyNet(tn.NetConfig(dim_x=dim_x, dim_z=dim_z, hidden=32, flow_hidden=32, transforms=2, bins=5)))
        tn.fit(nets[-1], th[:1200], x[:1200], th[1200:], x[1200:], tn.FitConfig(batch=100, epochs=3), g, True)
    with torch.no_grad():
        zn = np.stack([n.embed(xn).numpy() for n in nets])
        zp = np.stack([n.embed(xp).numpy() for n in nets])
        d, lp, w = sim.posterior_draws(xn[0], 64, g)
        lq = nets[0].log_q(d, torch.from_numpy(zn[0, :1]).expand(64, -1))
    kl, h = toy.kl_and_entropy(lp[None], lq[None], w[None])
    reg = need.region_rows(zn, zp, np.arange(1200) // 2, cfg.k)
    rest = np.setdiff1d(np.arange(0, 1200, 2), 2 * (reg["rows"] // 2))
    hr = tn.hpd(nets[0], xp[reg["rows"]], pool[reg["rows"]], 100, 1)
    hb = tn.hpd(nets[0], xp[rest], pool[rest], 100, 2)
    v = need.verdicts([need.node_need(hr, hb, cfg, np.random.default_rng(0))], cfg)[0]
    return reg, hr, kl, h, v


def test_boundaries_and_swapped_components():
    cfg = need.NeedConfig(k=4, levels=(0.25, 0.5, 0.75), n_null=299, n_min=10, alpha=0.1, delta=0.1)
    runs = [chain(9, 5, 2, cfg) for _ in range(2)]
    reg, hr, kl, h, v = runs[0]
    donors = reg["rows"] // 2
    assert len(set(donors.tolist())) == donors.size  # one row per donor
    assert hr.dtype == np.float64 and hr.shape == reg["rows"].shape and 0 <= hr.min() and hr.max() <= 1
    assert reg["radius"].max() <= 2  # both on the unit sphere
    assert kl.shape == h.shape == (1,) and np.isfinite([kl[0], h[0]]).all()
    assert v["verdict"] in (need.WORSE, need.AS_BULK, need.TOO_FEW) and 0 < v["p"] <= 1 and v["q"] == v["p"]
    assert v["p"] * 300 == pytest.approx(round(v["p"] * 300))
    assert runs[1][4] == v and np.array_equal(runs[1][1], hr)  # the same seeds, the same numbers


def test_the_printed_line_of_oracle_4_and_a_repeated_seed():
    """Amendment 5: the null's median and the excess are printed again, beside the sensitivity, the bulk's gap
    and the bound. The printed numbers satisfy (PT-NEED-02) up to the rounding of 3 or 4 printed values."""
    small = dict(ref.CFG, n_train=1024, n_sel=200, n_eval=3, n_post=32, n_node=10, n_pool=2000, n_bulk=800, hpd_draws=64)
    runs = [ref.run_seed(5, small)[1] for _ in range(2)]
    assert runs[0] == runs[1] and [c[0] for c in runs[0]] == list("12345")
    text = runs[0][3][2]
    v = {k: float(re.search(re.escape(k) + r" (-?\d+\.\d+)", text).group(1))
         for k in ("gap", "null median", "excess", "sensitivity", "bulk's gap", "bound")}
    assert abs(v["excess"] - (v["gap"] - v["null median"])) < 0.0016
    assert abs(v["bound"] - (v["gap"] + v["sensitivity"] - v["bulk's gap"])) < 0.0021
