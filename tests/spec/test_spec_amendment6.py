"""Spec-derived tests of amendment 6 (D-264): (P2') rule near_similar in W1, the config keys region_rule /
region_reach, W3 passing them through.  The reference below is an independent loop rewrite of (P1), (P2'),
(P3)-(P5) written from the spec text (not from the code)."""
import json, math, os, shutil, subprocess, sys, tempfile
import numpy as np
import pytest
from numpy.testing import assert_allclose, assert_array_equal
import _cohort as CO
import wt_common as WC
import wt_patches as WP
import latent_bank as LB

BANK = os.path.join(WC.HERE, "wt_bank.py")


def ref_select(ids, rows, cols, mfr, lo, hi, n_patches=3, size=9, reach=3):
    n = len(ids)
    valid = [i for i in range(n) if mfr[i] > 0 and mfr[i] >= lo and (hi is None or mfr[i] <= hi)]
    if not valid:
        return []
    med_well = float(np.median([mfr[i] for i in valid]))
    seeds = sorted(valid, key=lambda i: (rows[i], cols[i]))
    cands, seen = [], set()
    for e0 in seeds:
        N = [e for e in valid if e != e0 and max(abs(rows[e] - rows[e0]), abs(cols[e] - cols[e0])) <= reach]
        if len(N) < size - 1:
            continue
        N.sort(key=lambda e: (abs(math.log(mfr[e]) - math.log(mfr[e0])), rows[e], cols[e]))
        mem = frozenset([e0] + N[:size - 1])
        if mem in seen:
            continue
        seen.add(mem)
        cands.append((rows[e0], cols[e0], mem))
    el = []
    for r, c, mem in cands:
        l = [math.log(mfr[i]) for i in mem]
        L = sum(l) / len(l)
        u = math.sqrt(sum((x - L) ** 2 for x in l) / len(l))
        if float(np.median([mfr[i] for i in mem])) >= med_well:
            el.append((u, r, c, mem))
    el.sort(key=lambda t: (t[0], t[1], t[2]))
    taken, used = [], set()
    for u, r, c, mem in el:
        if len(taken) >= n_patches:
            break
        if used & mem:
            continue
        used |= mem
        taken.append((u, r, c, mem))
    return taken, len(cands), len(el)


def rand_well(rng, g=8):
    pos = [(r, c) for r in range(g) for c in range(g) if rng.random() > rng.choice([0.0, 0.2, 0.5])]
    if not pos:
        pos = [(0, 0)]
    n = len(pos)
    perm = rng.permutation(n)
    pos = [pos[i] for i in perm]
    rows = np.array([p[0] for p in pos]); cols = np.array([p[1] for p in pos])
    mfr = np.exp(rng.normal(np.log(3.0), 0.8, n))
    mfr[rng.random(n) < 0.1] = 0.0
    mfr[rng.random(n) < 0.05] = 80.0
    ids = rng.permutation(1000)[:n]
    return ids, rows, cols, mfr


def test_oracle_f_independent_rewrite_200_wells():
    rng = np.random.default_rng(6)
    for t in range(200):
        reach = int(rng.choice([1, 2, 3, 4]))
        ids, rows, cols, mfr = rand_well(rng)
        sel, info = WP.select_patches(ids, rows, cols, mfr, 0.1, 50.0, rule="near_similar", reach=reach)
        out = ref_select(ids, rows, cols, mfr, 0.1, 50.0, reach=reach)
        if out == []:
            assert sel == [] and info["n_valid"] == 0
            continue
        ref, nc, ne = out
        assert info["n_candidates"] == nc and info["n_eligible"] == ne, (t, info, nc, ne)
        assert len(sel) == len(ref), t
        for s, (u, r, c, mem) in zip(sel, ref):
            assert (s.r, s.c) == (r, c) and set(s.members) == set(mem), t
            # u is a float64 sum of 9 squares: 1e-12 abs is ample
            assert_allclose(s.u, u, rtol=0, atol=1e-12)
            # row-major member order
            rc = [(rows[i], cols[i]) for i in s.members]
            assert rc == sorted(rc)
            assert tuple(int(ids[i]) for i in s.members) == s.member_ids


def test_nine_equal_rates_scattered_first_u0():
    rng = np.random.default_rng(1)
    g = 7
    pos = [(r, c) for r in range(g) for c in range(g)]
    mfr = np.exp(rng.normal(np.log(3.0), 0.6, len(pos)))
    # nine scattered electrodes inside a 7x7 box (pairwise Chebyshev <= 6, all within reach 3 of the seed (3,3))
    chosen = [(3, 3), (0, 0), (0, 6), (6, 0), (6, 6), (1, 4), (5, 2), (2, 1), (4, 5)]
    for p in chosen:
        mfr[pos.index(p)] = 20.0
    # reach must cover them from seed (3,3): max cheb dist from (3,3) is 3 -> ok
    rows = np.array([p[0] for p in pos]); cols = np.array([p[1] for p in pos])
    sel, info = WP.select_patches(np.arange(len(pos)), rows, cols, mfr, 0.1, None, rule="near_similar", reach=3)
    assert sel[0].u == 0.0
    assert set(sel[0].member_ids) == {pos.index(p) for p in chosen}


def test_invariances_rate_factor_and_order():
    rng = np.random.default_rng(2)
    for t in range(20):
        ids, rows, cols, mfr = rand_well(rng)
        a, ia = WP.select_patches(ids, rows, cols, mfr, 0.1, None, rule="near_similar", reach=3)
        # common factor: 4.0 is a power of two, so ln-differences are exact up to rounding of ln; thresholds lo=0.4
        b, ib = WP.select_patches(ids, rows, cols, mfr * 4.0, 0.4, None, rule="near_similar", reach=3)
        assert [s.member_ids for s in a] == [s.member_ids for s in b]
        assert_allclose([s.u for s in a], [s.u for s in b], rtol=0, atol=1e-12)
        p = rng.permutation(len(ids))
        c, ic = WP.select_patches(ids[p], rows[p], cols[p], mfr[p], 0.1, None, rule="near_similar", reach=3)
        assert [sorted(s.member_ids) for s in a] == [sorted(s.member_ids) for s in c]
        assert [(s.r, s.c) for s in a] == [(s.r, s.c) for s in c]


def test_disjoint_floor_reach_size():
    rng = np.random.default_rng(3)
    for t in range(60):
        ids, rows, cols, mfr = rand_well(rng)
        reach = int(rng.choice([2, 3]))
        sel, info = WP.select_patches(ids, rows, cols, mfr, 0.1, None, rule="near_similar", reach=reach)
        seen = set()
        valid = (mfr > 0) & (mfr >= 0.1)
        med = np.median(mfr[valid]) if valid.any() else np.nan
        for s in sel:
            assert len(s.members) == 9 and len(set(s.members)) == 9
            assert not (seen & set(s.members)); seen |= set(s.members)
            assert s.median_mfr >= med
            # a member lies within reach of at least one member (the seed): the seed is the one at (r, c)
            seed = [i for i in s.members if (rows[i], cols[i]) == (s.r, s.c)]
            assert len(seed) == 1
            for i in s.members:
                assert max(abs(rows[i] - s.r), abs(cols[i] - s.c)) <= reach
                assert valid[i]


def test_checkerboard_no_square_patch_gets_3_regions():
    g = 14   # (P4)'s floor discards about half the candidates: a larger board so that 3 disjoint eligible regions exist
    pos = [(r, c) for r in range(g) for c in range(g) if (r + c) % 2 == 0]
    rows = np.array([p[0] for p in pos]); cols = np.array([p[1] for p in pos])
    rng = np.random.default_rng(4)
    mfr = np.exp(rng.normal(np.log(5.0), 0.2, len(pos)))
    sq, i1 = WP.select_patches(np.arange(len(pos)), rows, cols, mfr, 0.1, None, rule="square")
    assert sq == [] and i1["n_candidates"] == 0
    ns, i2 = WP.select_patches(np.arange(len(pos)), rows, cols, mfr, 0.1, None, rule="near_similar", reach=3)
    assert len(ns) == 3


def test_refusals_and_defaults():
    ids = np.arange(10); rows = np.arange(10); cols = np.zeros(10, int); mfr = np.ones(10)
    for kw in ({"rule": "other"},):
        with pytest.raises(ValueError):
            WP.select_patches(ids, rows, cols, mfr, 0.1, None, **kw)
    for kw in ({"size": 0}, {"reach": 0}, {"reach": -1}, {"size": -3}):
        with pytest.raises(ValueError):
            WP.candidate_regions(rows, cols, np.ones(10, bool), mfr, **kw)
    # reach < 1 via select_patches (spec: "another rule, or size or reach < 1: ValueError")
    with pytest.raises(ValueError):
        WP.select_patches(ids, rows, cols, mfr, 0.1, None, rule="near_similar", reach=0)
    # reach is irrelevant (and unchecked?) for rule square; record behaviour rather than assert
    # default rule is square and equals explicit square
    r1 = WP.select_patches(ids, rows, cols, mfr, 0.1, None)
    r2 = WP.select_patches(ids, rows, cols, mfr, 0.1, None, rule="square")
    assert r1 == r2


def test_square_rule_unchanged_vs_v1_on_random():
    # the square rule is v1: the reference (P2) loop
    rng = np.random.default_rng(5)
    for t in range(40):
        ids, rows, cols, mfr = rand_well(rng)
        sel, info = WP.select_patches(ids, rows, cols, mfr, 0.1, None, rule="square")
        at = {(r, c): i for i, (r, c) in enumerate(zip(rows, cols))}
        valid = (mfr > 0) & (mfr >= 0.1)
        cands = []
        for r in range(0, 8):
            for c in range(0, 8):
                mem = [at.get((r + a, c + b)) for a in range(3) for b in range(3)]
                if all(m is not None and valid[m] for m in mem):
                    cands.append((r, c, mem))
        assert info["n_candidates"] == len(cands)


# ------------------------------------------------------------ config
def _cfg(tmp, **over):
    root = tempfile.mkdtemp(prefix="wtc6_")
    c = CO.make(root)
    cfg = dict(c["cfg"]); cfg["out_root"] = os.path.join(root, "out"); cfg.update(over)
    cfg.pop("region_rule", None) if over.get("_drop_rule") else None
    cfg.pop("_drop_rule", None)
    p = os.path.join(root, "w.json"); json.dump(cfg, open(p, "w"))
    return root, c, p


def test_shipped_config_is_near_similar_v2():
    cfg = json.load(open(os.path.join(WC.HERE, "wt_config.json")))
    assert cfg["region_rule"] == "near_similar" and cfg["region_reach"] == 3
    assert cfg["out_root"].endswith("window_test_v2")      # spec: out_root .../window_test_v2
    WC.load(os.path.join(WC.HERE, "wt_config.json"))


def test_config_defaults_and_validation():
    root, c, p = _cfg(None)
    try:
        cfg = json.load(open(p)); cfg.pop("region_rule"); cfg.pop("region_reach", None)
        json.dump(cfg, open(p, "w"))
        wt = WC.load(p)
        assert wt["region_rule"] == "square" and wt["region_reach"] == 3     # spec: "square" when absent
        for bad in ({"region_rule": "nearsimilar"}, {"region_rule": 3}, {"region_reach": 0},
                    {"region_reach": 2.5}, {"region_reach": True}, {"region_reach": "3"}, {"region_reach": -1}):
            cfg2 = dict(cfg); cfg2.update(bad); q = p + ".bad"; json.dump(cfg2, open(q, "w"))
            with pytest.raises(WC.WtRefuse):
                WC.load(q)
    finally:
        shutil.rmtree(root, ignore_errors=True)


def test_region_reach_with_square_rule_unvalidated_not_a_crash():
    root, c, p = _cfg(None, region_rule="square", region_reach=1)
    try:
        assert WC.load(p)["region_reach"] == 1
    finally:
        shutil.rmtree(root, ignore_errors=True)


# ------------------------------------------------------------ W3 end to end
def _run(p, *extra):
    r = subprocess.run([sys.executable, "-W", "ignore", BANK, "--wt-config", p, "--ncpus", "1"] + list(extra),
                       capture_output=True, text=True)
    return r.returncode, r.stdout, r.stderr


@pytest.mark.parametrize("rule,reach", [("near_similar", 3), ("square", 3), ("near_similar", 2)])
def test_e2e_rule(rule, reach):
    root, c, p = _cfg(None, region_rule=rule, region_reach=reach)
    try:
        rc, out, err = _run(p)
        assert rc == 0 and out.strip().splitlines()[-1] == "WT BANK OK", out[-500:] + err[-500:]
        wt = WC.load(p)
        js = json.load(open(WC.variant_paths(wt, "R")["real_shard"][:-4] + ".json"))
        txt = json.dumps(js)
        if rule == "square":
            assert "uniform_3x3" in txt and "3 uniform 3x3 patches per well (D-257)" in txt
        else:
            assert ("near_similar_9_reach%d" % reach) in txt
            assert "uniform 3x3" not in txt          # the windows text must not claim 3x3 squares
        # patches.csv: members within reach of the seed (r, c); selected 9 members
        import csv
        rows = list(csv.DictReader(open(os.path.join(wt["out_root"], "patches.csv"))))
        assert rows
        mem = lambda s: [int(x) for x in s.replace(";", " ").replace(",", " ").replace("[", " ").replace("]", " ").split()]
        for r in rows:
            m = mem(r["member_ids"]); assert len(m) == 9 and len(set(m)) == 9
            if rule == "near_similar":
                for k in m:
                    kr, kc = divmod(k, CO.GRID)
                    assert max(abs(kr - int(r["r"])), abs(kc - int(r["c"]))) <= reach, r
    finally:
        shutil.rmtree(root, ignore_errors=True)


def test_e2e_deterministic_near_similar():
    root, c, p = _cfg(None, region_rule="near_similar")
    try:
        outs = []
        for tag in ("a", "b"):
            q = os.path.join(root, "w_%s.json" % tag)
            cfg = json.load(open(p)); cfg["out_root"] = os.path.join(root, "o_" + tag); json.dump(cfg, open(q, "w"))
            rc, out, err = _run(q)
            assert rc == 0, out[-400:] + err[-400:]
            wt = WC.load(q); outs.append(wt)
        for v in outs[0]["variants"]:
            a = LB.read_shard(WC.variant_paths(outs[0], v)["real_shard"])[0]
            b = LB.read_shard(WC.variant_paths(outs[1], v)["real_shard"])[0]
            assert set(a) == set(b)
            for k in a:
                assert_array_equal(a[k], b[k], err_msg=v + "/" + k)
            assert np.all(np.isfinite(a["x"])) and a["x"].dtype == np.float32
        for f in ("patches.csv", "windows.csv"):
            assert open(os.path.join(outs[0]["out_root"], f)).read() == open(os.path.join(outs[1]["out_root"], f)).read()
    finally:
        shutil.rmtree(root, ignore_errors=True)


def test_size_other_than_9_matches_reference():
    # spec: "near_similar, size side*side": side 2 -> size 4, side 4 -> size 16
    rng = np.random.default_rng(8)
    for side in (2, 4):
        for t in range(30):
            ids, rows, cols, mfr = rand_well(rng)
            sel, info = WP.select_patches(ids, rows, cols, mfr, 0.1, 50.0, side=side, rule="near_similar", reach=3)
            out = ref_select(ids, rows, cols, mfr, 0.1, 50.0, size=side * side, reach=3)
            ref = out[0] if out else []
            assert [(s.r, s.c, frozenset(s.members)) for s in sel] == [(r, c, m) for u, r, c, m in ref], (side, t)


def test_tie_in_exact_geometric_symmetry_goes_to_row_col_order():
    # spec (P2'): ties by (r_e, c_e).  Rates 2 and 8 are exactly equidistant (in ln) from the seed's 4.
    pos = [(0, c) for c in range(8)] + [(1, 0), (1, 1)]
    rows = np.array([p[0] for p in pos]); cols = np.array([p[1] for p in pos])
    for first, second in ((2.0, 8.0), (8.0, 2.0)):
        m = np.array([4.0] * 8 + [first, second])
        r0 = WP.candidate_regions(rows, cols, np.ones(10, bool), m, size=9, reach=7)[0]
        assert (r0.r, r0.c) == (0, 0)
        assert 8 in r0.members and 9 not in r0.members, (first, second, r0.members)   # (1,0) precedes (1,1)
