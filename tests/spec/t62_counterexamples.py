#!/usr/bin/env python3
"""Block 62's self-claim: "none changes what a configuration that is valid
today trains, in which order, or with which command line". Smallest inputs
that a231a68 accepted and ran, and that HEAD refuses or runs differently.

Run:  PYTHONDONTWRITEBYTECODE=1 python3 tests/spec/t62_counterexamples.py [BASE_ROOT]
"""
import importlib.util
import os
import sys

import numpy as np

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
BASE_ROOT = sys.argv[1] if len(sys.argv) > 1 else "/tmp/base62"
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(REPO, "hpc", "joint", "stage4"))


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


import joint_space as HEAD  # noqa: E402
BASE = load(os.path.join(BASE_ROOT, "hpc", "joint", "stage4", "joint_space.py"), "js_base")
from skopt import Optimizer  # noqa: E402
from skopt.space import Space  # noqa: E402

# CE-1: rule (ii) -- draws [60, 300] at d_theta 30 under S-A5-only
ov = {"n_posterior_draws": [60, 300]}
camp = "S-A5-only"
sb = BASE.default_joint_space(30, 64, 30, overrides=dict(ov))
dims = BASE.space_dimensions(sb, camp)
opt = Optimizer(dims, n_initial_points=100, random_state=0)
xs = Space(dims).rvs(n_samples=50, random_state=0)
told = 0
for x in xs:
    rx = BASE.point_from_config(BASE.config_from_point(x, camp, spec=sb), camp)
    opt.tell(rx, 1.0)
    told += 1
print("CE-1 a231a68: space_dimensions built %d dims; Optimizer.tell accepted %d/50 replays" %
      (len(dims), told))
sh = HEAD.default_joint_space(30, 64, 30, overrides=dict(ov))
try:
    HEAD.space_dimensions(sh, camp)
    print("CE-1 HEAD: built (no refusal)")
except ValueError as exc:
    print("CE-1 HEAD: refused: %s" % str(exc).splitlines()[1][:200])
rng = np.random.default_rng(0)
print("CE-1 rank of the sample covariance of S=60 draws in d_theta=30: %d (full rank 30)"
      % np.linalg.matrix_rank(np.cov(rng.normal(size=(60, 30)), rowvar=False)))
