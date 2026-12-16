"""Spec tests of Amendment 2 of specs/POSTERIOR_CHECKS.md (2026-12-14):
(M1) with the absolute tolerance 1e-10 on the running sum (pc_marginals.
QUANTILE_TOL), N4's `logdens_a` = a_s of (X5), a finite `ess_min`; and the
two checks configurations added since c0267b6 (sec. 3). Integration tester,
2026-12-16. Expected values come from the spec, exact rational arithmetic
(fractions, decimal) or numpy, never from the code under test.

Run: REC_FIXTURE=<dir> PC_FIXTURE=<dir> python3 -m pytest -q hpc/pipeline/tests/spec/test_spec_amendment2.py
Pure ASCII.
"""
import copy
import decimal
import fractions
import json
import math
import os
import subprocess
import sys
import tempfile

import numpy as np
import numpy.testing as npt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import spec_pc_world as SW  # noqa: E402
import pc_common as PC  # noqa: E402
import pc_marginals as PMG  # noqa: E402

REPO = os.path.dirname(os.path.dirname(SW.PIPE))
TOL = 1e-10          # the amendment's absolute tolerance on W (stated in the spec)


# ------------------------------------------------------------ (M1), pure

def _ceil_qN(q, N):
    """ceil(q N) with q the decimal number as written (0.05, not its binary
    neighbour): the order statistic the amendment names, 1-based."""
    return int((decimal.Decimal(repr(q)) * N).to_integral_value(rounding=decimal.ROUND_CEILING))


def test_m1_equal_weights_give_order_statistic_ceil_qN():
    # Amendment 2: "N equal weights give the order statistic ceil(q N) exactly".
    # Every N from 1 to 400 and the default max_pool 20000, the configured
    # quantiles and a few with qN integer; unequal scale of the weights (3.7) to
    # exercise the normalisation. Exact equality: an order statistic is returned.
    rng = np.random.default_rng(0)
    qs = [0.05, 0.1, 0.25, 0.5, 0.75, 0.9, 0.95]
    for N in list(range(1, 401)) + [1000, 20000]:
        u = rng.random(N)
        us = np.sort(u)
        got = PMG.wquantile(u, np.full(N, 3.7), qs)
        exp = [us[max(_ceil_qN(q, N), 1) - 1] for q in qs]
        npt.assert_array_equal(got, exp, err_msg="N=%d" % N)


def test_m1_general_weights_against_exact_fractions():
    # Weights k_c / K with small integers: the running sums are exact rationals;
    # (M1) evaluated in Fractions (first W >= q, q as a decimal) is the oracle.
    # Cases where an exact running sum lies within 1e-10 of q without equalling
    # it cannot occur here (denominators <= 1e4), so the tolerance cannot
    # change the answer and agreement must be exact.
    rng = np.random.default_rng(1)
    for trial in range(300):
        N = int(rng.integers(1, 60))
        k = rng.integers(0, 6, N)
        if k.sum() == 0:
            k[0] = 1
        u = rng.permutation(N).astype(np.float64)      # distinct, so sort order is unique
        order = np.argsort(u)
        K = int(k.sum())
        for q in (0.05, 0.2, 0.5, 0.8, 0.95):
            qf = fractions.Fraction(decimal.Decimal(repr(q)))
            W = fractions.Fraction(0)
            ans = None
            for c in order:
                W += fractions.Fraction(int(k[c]), K)
                if W >= qf:
                    ans = u[c]
                    break
            got = PMG.wquantile(u, k.astype(np.float64), q)
            assert got == ans, (trial, q, got, ans, k.tolist())


def test_m1_tolerance_band_edges():
    # The band is 1e-10 on the running sum: a sum 1e-11 below q counts as
    # reaching q (amendment 2); a sum 1e-8 below q does not ((M1) literal).
    u = np.array([0.0, 1.0, 2.0])
    assert PMG.wquantile(u, np.array([0.5 - 1e-11, 1e-11, 0.5]), 0.5) == 0.0
    assert PMG.wquantile(u, np.array([0.5 - 1e-8, 1e-8, 0.5]), 0.5) == 1.0
    assert PMG.QUANTILE_TOL == TOL


def test_m1_scale_invariance_and_zero_weights():
    # (P3) normalises the weights: wquantile must not depend on their scale
    # (1e-200 to 1e200); zero-weight points are never chosen for q in (0, 1)
    # unless a positive-weight point reached q within the band before them.
    rng = np.random.default_rng(2)
    for _ in range(50):
        N = 200
        u = rng.random(N)
        w = rng.random(N) * (rng.random(N) < 0.6)
        if w.sum() == 0:
            w[0] = 1.0
        ref = PMG.wquantile(u, w, [0.05, 0.5, 0.95])
        for s in (1e-200, 1e200):
            npt.assert_array_equal(PMG.wquantile(u, w * s, [0.05, 0.5, 0.95]), ref)
        pos = set(u[w > 0].tolist())
        assert all(x in pos for x in ref)


# ------------------------------------------------------------ (M1), real files

def test_m1_marginals_files_exact():
    # The nodes CSV's q<..>_u columns and the hist npz's median_u recomputed
    # with (M1) in float64 (with the amendment's band) from the node files.
    W = SW.world()
    rows = SW.read_csv(os.path.join(W["out"], "marginals", "marginals_nodes.csv"))
    z = np.load(os.path.join(W["out"], "marginals", "marginals_hist.npz"))
    mj = json.load(open(os.path.join(W["out"], "marginals", "marginals.json")))
    names = mj["axes"]["names"]
    bad = 0
    n = 0
    for r in rows:
        a, js = SW.node_files(r["node"])
        m = int(r["member"])
        k = names.index(r["axis"])
        if m < 0:
            sel = np.ones(a["pool_u"].shape[0], bool)
            w = SW.wbar(a["logw"])
        else:
            sel = a["pool_member"] == m
            w = SW.wbar(a["logw_member"][sel])
        u = a["pool_u"][sel, k].astype(np.float64)
        order = np.argsort(u, kind="mergesort")
        Wc = np.cumsum(w[order])
        for q in mj["quantiles"]:
            i = int(np.argmax(Wc >= q - TOL))
            col = "q%g_u" % (100 * q)
            n += 1
            if float(r[col]) != u[order][i]:
                bad += 1
        if True:
            i = int(np.argmax(Wc >= 0.5 - TOL))
            ni = mj["nodes"].index(r["node"])
            assert z["median_u"][ni, m + 1, k] == u[order][i]
    assert n > 0 and bad == 0, "%d of %d quantile cells differ from (M1)" % (bad, n)


# ------------------------------------------------------------ (X5): logdens_a = a_s

def test_x5_logdens_a_is_a_s_and_support_consistent():
    # Amendment 2: `logdens_a` = a_s = log pi_A(theta^(s)) / |I_A|. Oracle:
    # log pi_A recomputed with numpy from member densities is not available
    # without torch, so (i) for each pair, the stored support e_s recomputed by
    # (X5) with amendment 1's band from the stored logdens_a and A's node file
    # must equal the stored support (float32: 1e-6), which holds only if
    # logdens_a is a_s on the scale of J_A / |I_A|; (ii) the brute-force value
    # (existing test test_cross_logdens_a_is_a_s) is run in the same suite.
    W = SW.world()
    for A, B in SW.PAIRS:
        f = os.path.join(W["out"], "cross", "cross_%s__vs__%s" % (PC.slug(A), PC.slug(B)))
        z = np.load(f + ".npz")
        js = json.load(open(f + ".json"))
        a, ajs = SW.node_files(A)
        nI = ajs["n_used"]
        assert js["n_used_a"] == nI
        wb = SW.wbar(a["logw"])
        jo = a["joint"].astype(np.float64) / nI
        for s, a_s in enumerate(z["logdens_a"].astype(np.float64)):
            band = a_s + 1e-5 * (1 + abs(a_s))
            e = wb[np.isfinite(jo) & (jo <= band)].sum()
            assert abs(e - float(z["support"][s])) <= 1e-6, (A, B, s, e, z["support"][s])
        assert z["logdens_a"].dtype == np.float32 and z["logdens_a"].shape == z["support"].shape
        # the json's summaries of the support follow from the array
        sup = z["support"].astype(np.float64)
        npt.assert_allclose(js["support_mean"], sup.mean(), rtol=1e-6)
        npt.assert_allclose(js["support_min"], sup.min(), rtol=1e-6)
        npt.assert_allclose(js["support_share_below_0.01"], np.mean(sup < 0.01), atol=1e-12)


# ------------------------------------------------------------ ess_min finite

def _cfg_with(mod_text):
    d = tempfile.mkdtemp(prefix="spec_pc_a2_")
    p = SW.make_checks(d)
    txt = open(p).read()
    c = json.loads(txt)
    c["ess_min"] = "__ESS__"
    txt = json.dumps(c).replace('"__ESS__"', mod_text)
    open(p, "w").write(txt)
    return p


def _load_outcome(p):
    try:
        PC.load(p)
        return "accepted"
    except PC.PCRefuse:
        return "refused"
    except Exception as exc:        # anything else is a crash, not a refusal
        return "crash:%s" % type(exc).__name__


def test_ess_min_finite_numbers_only():
    # Sec. 3 + amendment 2: ess_min a finite number; the code's floor 1 (from
    # "Kish ESS is between 1 and N", (P4)). JSON tokens NaN / Infinity are read
    # by Python's json and must be refused (PCRefuse), not crash.
    for tok in ("NaN", "Infinity", "-Infinity", "0.5", "-3", "true", "\"50\""):
        assert _load_outcome(_cfg_with(tok)) == "refused", tok
    for tok in ("1", "1.0", "50", "49.5"):
        assert _load_outcome(_cfg_with(tok)) == "accepted", tok


def test_ess_min_huge_integer_is_a_refusal_not_a_crash():
    # JSON integers are unbounded in Python; 1e400 as an integer literal is
    # finite as a number but overflows float. Sec. 4: a bad configuration is a
    # refusal (exit 3), never a traceback.
    out = _load_outcome(_cfg_with("1" + "0" * 400))
    assert out in ("accepted", "refused"), out


def test_ess_min_nan_cli_exit_3_nothing_written():
    # Sec. 4 conventions: exit 3, "REFUSE:" on stdout, nothing written.
    p = _cfg_with("NaN")
    out_root = json.load(open(p))["out_root"]
    r = subprocess.run([sys.executable, os.path.join(SW.PCDIR, "pc_marginals.py"), "--checks", p],
                       capture_output=True, text=True)
    assert r.returncode == 3, (r.returncode, r.stdout, r.stderr)
    assert "REFUSE:" in r.stdout
    assert not os.path.exists(os.path.join(out_root, "marginals"))


# ------------------------------------------------------------ the new checks configurations

def _project_cfg(rel):
    """The project's checks file with its davinci paths replaced by the
    fixture's (look_config, out_root, eval_sim_npz); every other key kept."""
    F = SW.PF.fixture()
    c = json.load(open(os.path.join(REPO, rel)))
    c2 = copy.deepcopy(c)
    d = tempfile.mkdtemp(prefix="spec_pc_proj_")
    c2["look_config"] = F["look"]
    c2["out_root"] = os.path.join(d, "out")
    c2["eval_sim_npz"] = F["gate_npz"]
    p = os.path.join(d, "checks.json")
    open(p, "w").write(json.dumps(c2))
    return c, p


def test_project_checks_configs_valid():
    # Sec. 3: the configurations added since c0267b6 must pass `load` (keys,
    # levels, labels of those levels, pairs within nodes, jobs with all five
    # kinds the launcher requires), with absolute davinci paths.
    for rel in ("hpc/pipeline/projects/linddup/linddup_checks.json",
                "hpc/pipeline/projects/linddupcoarse/linddupcoarse_checks.json"):
        c, p = _project_cfg(rel)
        for k in ("look_config", "out_root", "eval_sim_npz"):
            assert os.path.isabs(c[k]), (rel, k)
        d = PC.load(p)
        assert set(d["jobs"]) == {"nodes", "marginals", "conditional", "cross", "figures"}, rel
        names = [e["name"] for e in d["levels"]]
        for lab in d["nodes"]:
            lev = lab.split(":")[0]
            assert lev in names + ["window"], (rel, lab)
        assert all(a in d["nodes"] and b in d["nodes"] for a, b in d["pairs"])
        # the file is pure ASCII (sec. 4)
        open(os.path.join(REPO, rel), "rb").read().decode("ascii")
