#!/usr/bin/env python3
"""Independent tests of SPEC block 62a (override_problems, space_dimensions).

Written from specs/SPEC.md block 62's wording, not from the existing suites.
Expected values come from: a brute force over probe points of D(spec, c)
with membership decided by scikit-optimize dimensions built here from the
spec's ranges; skopt's Optimizer.tell; and the base commit a231a68's
space_dimensions (extracted to BASE_ROOT) for the "unchanged" statement.

Run:  PYTHONDONTWRITEBYTECODE=1 python3 tests/spec/t62a_space.py [BASE_ROOT]
"""
import copy
import itertools
import importlib.util
import os
import subprocess
import sys

import numpy as np

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
BASE_ROOT = sys.argv[1] if len(sys.argv) > 1 else "/tmp/base62"
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(REPO, "hpc", "joint", "stage4"))
import joint_space as JS  # noqa: E402


def load_base():
    path = os.path.join(BASE_ROOT, "hpc", "joint", "stage4", "joint_space.py")
    spec = importlib.util.spec_from_file_location("joint_space_base", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["joint_space_base"] = mod
    spec.loader.exec_module(mod)
    return mod


BASE = load_base()
from skopt.space import Categorical, Integer, Real, Space  # noqa: E402
from skopt import Optimizer  # noqa: E402

CAMPS = ("S-A1", "S-A2", "S-A5", "S-A2-only", "S-A5-only", "S-A25")
CATEG = {"block_family", "head_fusion", "head_pool_ops", "dsn_on", "rep_on",
         "batch_size_npe", "loss_type", "mining_strategy"}
INTS = {"depth_exponent", "embedding_size", "n_posterior_draws",
        "hidden_features", "num_transforms"}

RESULTS = []


def record(name, ok, detail=""):
    RESULTS.append((name, ok, detail))
    print("%s  %s  %s" % ("PASS" if ok else "FAIL", name, detail))


def snapshot(mod):
    return {k: (v.name, copy.deepcopy(v.pinned), v.note) for k, v in mod.CAMPAIGNS.items()}


def restore(mod, snap):
    mod.CAMPAIGNS.clear()
    for k, (n, p, note) in snap.items():
        mod.CAMPAIGNS[k] = mod.Campaign(name=n, pinned=copy.deepcopy(p), note=note)


SNAP_HEAD = snapshot(JS)
SNAP_BASE = snapshot(BASE)


def my_dim(axis, r):
    """A skopt dimension built here from the spec's range (membership oracle)."""
    if axis in ("dsn_on", "rep_on"):
        return Categorical([0, 1], name=axis)
    if axis in CATEG:
        return Categorical(list(r), name=axis)
    if axis in INTS:
        return Integer(int(r[0]), int(r[1]), name=axis)
    return Real(float(r[0]), float(r[1]), name=axis)


def free_and_pins(camp):
    c = JS.CAMPAIGNS[camp]
    free = [a for a in JS.JOINT_KNOB_ORDER if a not in c.pinned]
    return free, dict(c.pinned)


def probes(spec, camp, rng, n_rand=2):
    free, _ = free_and_pins(camp)
    cat = [a for a in free if a in CATEG]
    lev = [list(spec.range_of(a)) for a in cat]
    for combo in itertools.product(*lev):
        ch = dict(zip(cat, combo))
        for mode in ["lo", "hi"] + ["rand"] * n_rand:
            pt = []
            for a in free:
                if a in ch:
                    pt.append(ch[a])
                    continue
                r = spec.range_of(a)
                lo, hi = r[0], r[1]
                if mode == "lo":
                    v = lo
                elif mode == "hi":
                    v = hi
                elif a in INTS:
                    v = int(rng.integers(int(lo), int(hi) + 1))
                else:
                    v = float(rng.uniform(float(lo), float(hi)))
                pt.append(int(v) if a in INTS else float(v))
            yield pt


def brute_rule_i(spec, camp, rng):
    free, _ = free_and_pins(camp)
    dims = {a: my_dim(a, spec.range_of(a)) for a in free}
    bad = set()
    bad_points = []
    for pt in probes(spec, camp, rng):
        back = JS.point_from_config(JS.config_from_point(pt, camp, spec=spec), camp)
        out = [a for a, v in zip(free, back) if v not in dims[a]]
        if out:
            bad |= set(out)
            bad_points.append(back)
    return bad, bad_points, [dims[a] for a in free]


def expect_rule_ii(spec, camp):
    _, pins = free_and_pins(camp)
    free, _ = free_and_pins(camp)
    rep_can = ("rep_on" in free) or (pins.get("rep_on") == 1)
    d = spec.anchored_to.get("d_theta")
    if not rep_can or d is None:
        return False
    lo = pins["n_posterior_draws"] if ("n_posterior_draws" in pins and pins["n_posterior_draws"] is not None) \
        else spec.range_of("n_posterior_draws")[0]
    return int(lo) < 4 * int(d)


def gen_overrides(seed, d):
    rng = np.random.default_rng(1000 + seed)
    pool = {
        "margin": [[0.3, 0.6], [0.1, 0.5], [0.05, 1.5], [0.5, 0.5], [0.2, 0.2], [0.21, 0.9]],
        "angular_alpha_deg": [[2.0, 15.0], [5.0, 20.0], [18.0, 18.0], [10.0, 10.0]],
        "lambda_sep": [[0.2, 1.0], [1e-3, 0.5], [0.1, 0.1], [0.05, 0.09]],
        "log10_lambda_dsn": [[-3.0, -1.0], [-1.0, 1.0], [0.0, 0.0], [-2.0, -2.0]],
        "log10_lambda_rep": [[0.5, 1.0], [-3.0, 1.0], [0.0, 0.0]],
        "warmup_frac_rep": [[0.1, 0.5], [0.0, 0.3], [0.2, 0.2]],
        "n_posterior_draws": [[2 * d, 300], [4 * d, 400], [4 * d - 1, 400],
                              [3 * d, 3 * d], [5 * d, 5 * d], [4 * d, 4 * d]],
        "depth_exponent": [[3, 5], [4, 4]],
        "embedding_size": [[16, 64], [12, 12]],
        "dropout": [[0.0, 0.0], [0.1, 0.2]],
        "hidden_features": [[32, 300], [128, 128]],
        "loss_type": [list(s) for k in (1, 2, 3)
                      for s in itertools.combinations(("triplet", "joint", "joint_sep"), k)],
        "mining_strategy": [list(s) for k in (1, 2, 3)
                            for s in itertools.combinations(("hard", "easy_positive",
                                                             "easy_pos_semihard_neg"), k)],
        "block_family": [[0], [1], [0, 1]],
        "head_fusion": [[0], [1], [0, 1]],
        "head_pool_ops": [[0], [1], [0, 1]],
        "batch_size_npe": [[256], [512, 1024], [256, 512, 1024]],
    }
    axes = sorted(pool)
    k = int(rng.integers(1, 5))
    chosen = rng.choice(axes, size=k, replace=False)
    ov = {}
    for a in chosen:
        opts = pool[a]
        ov[str(a)] = copy.deepcopy(opts[int(rng.integers(0, len(opts)))])
    return ov


def main():
    n_cases = n_skip = 0
    mism = []
    raise_mism = []
    unchanged_mism = []
    tell_fail_ok = []          # no-problem cases where tell refused (bad)
    tell_problem_accept = []   # problem cases where every bad probe was accepted by tell (bad)
    order_bad = []
    msg_bad = []
    stats = {"rule_i": 0, "rule_ii": 0, "clean": 0}
    tell_checked = 0
    for seed in range(240):
        d = (10, 23, 30)[seed % 3]
        ov = gen_overrides(seed, d)
        for camp in CAMPS:
            restore(JS, SNAP_HEAD)
            restore(BASE, SNAP_BASE)
            try:
                spec = JS.default_joint_space(d, 64, d, overrides=copy.deepcopy(ov))
            except (ValueError, KeyError) as exc:
                n_skip += 1
                continue
            BASE_spec = BASE.default_joint_space(d, 64, d, overrides=copy.deepcopy(ov))
            n_cases += 1
            rng = np.random.default_rng(seed * 10 + CAMPS.index(camp))
            got = JS.override_problems(spec, camp)
            got_axes = set(a for a, _ in got)
            idx = [JS.JOINT_KNOB_ORDER.index(a) for a, _ in got]
            if idx != sorted(idx):
                order_bad.append((ov, camp, got))
            bad_i, bad_points, dims = brute_rule_i(spec, camp, rng)
            exp_ii = expect_rule_ii(spec, camp)
            exp = set(bad_i) | ({"n_posterior_draws"} if exp_ii else set())
            if got_axes != exp:
                mism.append((ov, d, camp, sorted(got_axes), sorted(exp)))
            if bad_i:
                stats["rule_i"] += 1
            if exp_ii:
                stats["rule_ii"] += 1
            if not exp:
                stats["clean"] += 1
            # messages: rule (ii) names the bound; rule (i) names the range
            for a, m in got:
                if a == "n_posterior_draws" and exp_ii and ("%d" % (4 * d)) not in m:
                    msg_bad.append((ov, camp, a, m))
                if a in bad_i and "outside" not in m:
                    msg_bad.append((ov, camp, a, m))
            # space_dimensions raises iff non-empty; message names each axis
            try:
                dims_head = JS.space_dimensions(spec, camp)
                raised = None
            except ValueError as exc:
                raised = str(exc)
            if bool(got) != (raised is not None):
                raise_mism.append((ov, camp, bool(got), raised))
            elif raised is not None:
                for a in got_axes:
                    if a not in raised:
                        raise_mism.append((ov, camp, "axis not named", a))
            else:
                dims_base = BASE.space_dimensions(BASE_spec, camp)
                if repr(dims_head) != repr(dims_base):
                    unchanged_mism.append((ov, camp))
            # skopt's tell: probes' r(x) accepted iff no rule-(i) problem
            if not bad_i and tell_checked < 400:
                tell_checked += 1
                opt = Optimizer(dims, n_initial_points=1000, random_state=seed)
                sp = Space(dims)
                xs = sp.rvs(n_samples=50, random_state=seed)
                for x in xs:
                    rx = JS.point_from_config(JS.config_from_point(x, camp, spec=spec), camp)
                    try:
                        opt.tell(rx, 1.0)
                    except ValueError as exc:
                        tell_fail_ok.append((ov, camp, rx, str(exc)[:80]))
                        break
            if bad_i:
                opt = Optimizer(dims, n_initial_points=1000, random_state=seed)
                refused = False
                try:
                    opt.tell(bad_points[0], 1.0)
                except ValueError:
                    refused = True
                if not refused:
                    tell_problem_accept.append((ov, camp, bad_points[0]))
    record("62a rule (i)+(ii) brute force: reported axes == expected",
           not mism, "%d cases (%d skipped as refused by apply_overrides), %d mismatches; "
           "cases with rule-(i) problems %d, rule-(ii) %d, clean %d"
           % (n_cases, n_skip, len(mism), stats["rule_i"], stats["rule_ii"], stats["clean"]))
    for m in mism[:10]:
        print("   mismatch:", m)
    record("62a items in JOINT_KNOB_ORDER's order", not order_bad, "%d bad" % len(order_bad))
    record("62a messages name the bound / say 'outside'", not msg_bad, "%d bad" % len(msg_bad))
    for m in msg_bad[:5]:
        print("   msg:", m)
    record("62a space_dimensions raises exactly when list non-empty, names each axis",
           not raise_mism, "%d bad" % len(raise_mism))
    for m in raise_mism[:5]:
        print("   raise:", m)
    record("62a space_dimensions unchanged vs a231a68 when list empty",
           not unchanged_mism, "%d bad" % len(unchanged_mism))
    record("62a skopt tell accepts r(x) for 50 x on clean cases", not tell_fail_ok,
           "%d cases checked, %d refused" % (tell_checked, len(tell_fail_ok)))
    for m in tell_fail_ok[:5]:
        print("   tell:", m)
    record("62a skopt tell refuses the offending r(x) on rule-(i) cases",
           not tell_problem_accept, "%d accepted wrongly" % len(tell_problem_accept))

    # ---- named cases (O2) and the default space (O3) -------------------
    def axes_of(ov, camp, d=30):
        restore(JS, SNAP_HEAD)
        spec = JS.default_joint_space(d, 64, d, overrides=copy.deepcopy(ov))
        return set(a for a, _ in JS.override_problems(spec, camp))
    named = [
        ({"margin": [0.3, 0.6]}, "S-A2", True),
        ({"margin": [0.3, 0.6]}, "S-A2-only", True),
        ({"margin": [0.3, 0.6], "loss_type": ["triplet"]}, "S-A2-only", False),
        ({"margin": [0.3, 0.6]}, "S-A1", False),
    ]
    ok = all(("margin" in axes_of(ov, c)) == e for ov, c, e in named)
    for c, e in (("S-A5-only", True), ("S-A5", True), ("S-A25", True),
                 ("S-A1", False), ("S-A2", False), ("S-A2-only", False)):
        ok = ok and (("n_posterior_draws" in axes_of({"n_posterior_draws": [60, 300]}, c)) == e)
    record("62a named cases (O2)", ok)
    ok = True
    for d in (10, 26, 40, 90):
        for c in CAMPS:
            ok = ok and axes_of(None, c, d) == set()
    record("62a default space is clean, d_theta 10/26/40/90 x 6 campaigns (O3)", ok)

    # ---- purity (O5) ---------------------------------------------------
    restore(JS, SNAP_HEAD)
    spec = JS.default_joint_space(30, 64, 30, overrides={"margin": [0.3, 0.6],
                                                          "n_posterior_draws": [60, 300]})
    before = (copy.deepcopy(spec.to_dict()), snapshot(JS))
    for c in CAMPS:
        JS.override_problems(spec, c)
    after = (copy.deepcopy(spec.to_dict()), snapshot(JS))
    record("62a override_problems mutates neither spec nor CAMPAIGNS", before == after)
    code = ("import sys; sys.dont_write_bytecode=True; sys.modules['skopt']=None; "
            "sys.modules['torch']=None; sys.path.insert(0, %r); import joint_space as JS; "
            "s=JS.default_joint_space(30,64,30,overrides={'margin':[0.3,0.6]}); "
            "print([len(JS.override_problems(s,c)) for c in %r])"
            % (os.path.join(REPO, "hpc", "joint", "stage4"), CAMPS))
    p = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
    record("62a override_problems runs with skopt and torch blocked", p.returncode == 0,
           (p.stdout.strip() or p.stderr.strip()[-200:]))

    # ---- axes treated as levels == axes skopt builds as Categorical ------
    restore(JS, SNAP_HEAD)
    spec = JS.default_joint_space(23, 64, 23)
    ok = True
    for c in CAMPS:
        for dim in JS.space_dimensions(spec, c):
            ok = ok and ((dim.name in CATEG) == isinstance(dim, Categorical))
    record("62a categorical set used here matches the skopt dims built by the code", ok)

    # ---- rule (ii) skipped for a spec without anchors --------------------
    restore(JS, SNAP_HEAD)
    s = JS.JointSpaceSpec(n_posterior_draws=(5, 400))
    record("62a spec without d_theta: rule (ii) not checked",
           JS.override_problems(s, "S-A5-only") == [])

    # ---- the rank fact behind rule (ii) at the named case ----------------
    rng = np.random.default_rng(0)
    ranks = {S: int(np.linalg.matrix_rank(np.cov(rng.normal(size=(S, 30)), rowvar=False)))
             for S in (30, 31, 60, 119)}
    print("INFO  sample-covariance rank at d_theta 30:", ranks)

    restore(JS, SNAP_HEAD)
    nfail = sum(1 for _, ok, _ in RESULTS if not ok)
    print("SUMMARY t62a: %d checks, %d failed" % (len(RESULTS), nfail))
    return 1 if nfail else 0


if __name__ == "__main__":
    sys.exit(main())
