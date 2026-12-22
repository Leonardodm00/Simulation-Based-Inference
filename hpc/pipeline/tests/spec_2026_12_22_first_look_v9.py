#!/usr/bin/env python3
"""Specification tests for specs/LINDDUP_FIRST_LOOK.md, amendment v9 (D-316,
2026-12-22): pooled ANN campaigns (ann.pooled_roots) and the hierarchy without
a control class. Written by the integration tester from the specification.

    python3 hpc/pipeline/tests/spec_2026_12_22_first_look_v9.py [--no-fixture]

Reuses the synthetic worlds of test_smoke_look_hier.py (TH) and
test_smoke_look_vectors.py (TV); the launcher tests need the recorded fixture
of test_smoke_look_submit.py (trains small models; --no-fixture skips them).
The oracle (E5)-(E7) below uses the fixture's parameter table, not
look_vectors' functions. Tests named obs_* record behaviour the specification
leaves open; they print what happens and assert nothing about right or wrong.

Pure ASCII, LF only.
"""

import csv
import json
import math
import os
import shutil
import stat
import sys
import tempfile
import traceback

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PIPE = os.path.dirname(HERE)
LOOK = os.path.join(PIPE, "projects", "linddup", "first_look")
for _p in (HERE, LOOK):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import look_common as LC  # noqa: E402
import look_hier as LH  # noqa: E402
import look_vectors as LV  # noqa: E402
import test_smoke_look_hier as TH  # noqa: E402
import test_smoke_look_vectors as TV  # noqa: E402

COL = "outside_reference_box"
ATOL = 1e-9
REG = dict((r[0], r) for r in TV.REG)
NAMES = [r[0] for r in TV.REG]
FREE = [NAMES[i] for i in TV.ACTIVE]
FIXED = [n for n in NAMES if n not in FREE]
LOG = set(NAMES[i] for i in TV.LOGCOLS)
SCALE = dict((NAMES[i], v) for i, v in TV.S_SCALE.items())
BOX = dict((n, tuple(TV.PBT[NAMES.index(n)])) for n in NAMES)
LOG_FREE = [n for n in FREE if n in LOG]
LIN_FREE = [n for n in FREE if n not in LOG]
_TMP = []


def tmp():
    d = tempfile.mkdtemp(prefix="spec_v9_")
    _TMP.append(d)
    return d


def dump(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as fh:
        json.dump(obj, fh, indent=1)


def nominal(name):
    """The fixture's fixed theta of a parameter (test_smoke_look_vectors._iter_file)."""
    r, k = REG[name], NAMES.index(name)
    nat = TV.NOMINAL.get(k, math.sqrt(r[2] * r[3]) if name in LOG else 0.5 * (r[2] + r[3]))
    return math.log(nat) if name in LOG else float(nat)


def campaign(order=None, bounds=None, free=None, log=None, theta=None, params=None, scale=None,
             units=None, manifests=True, iters=True, iter_names=None, later=None, seed=1):
    """An ANN campaign folder written from names, in the column order `order`.
    bounds / theta / params / scale / units: {name: value} overrides; later:
    {name: factor} multiplies params of every iteration file but the first."""
    order = list(order or NAMES)
    free = list(FREE if free is None else free)
    log = set(LOG if log is None else log)
    bounds, theta, params = bounds or {}, theta or {}, params or {}
    scale = dict(SCALE, **(scale or {}))
    units = units or {}
    rng = np.random.default_rng(seed)
    root = tmp()
    first = True
    for s in range(2):
        sd = os.path.join(root, "sweep_%04d" % s)
        os.makedirs(sd)
        if manifests:
            dump(os.path.join(sd, "manifest.json"), {
                "n_dims": len(order), "param_names": order,
                "param_units": [units.get(n, REG[n][1] if n in REG else "1") for n in order],
                "param_bounds_theta": [list(bounds.get(n, BOX.get(n, (0.0, 1.0)))) for n in order],
                "log_param_indices": [i for i, n in enumerate(order) if n in log],
                "active_indices": [i for i, n in enumerate(order) if n in free]})
        if not iters:
            continue
        for it in range(2):
            th, pa = [], []
            for n in order:
                if n in free:
                    lo, hi = BOX.get(n, (0.0, 1.0))
                    t = float(rng.uniform(lo, hi))
                    if n in LOG and n not in log:
                        t = math.exp(t)
                else:
                    t = theta.get(n, nominal(n) if n in REG else 0.5)
                p = scale.get(n, 1.0) * (math.exp(t) if n in log else t)
                p = params.get(n, p)
                if later and not first:
                    p *= later.get(n, 1.0)
                th.append(t)
                pa.append(p)
            dump(os.path.join(sd, "topo_00000", "iter_%05d.json" % it),
                 {"theta": th, "params": pa, "param_names": iter_names or order})
            first = False
    return root


def narrowed(name, lo=None, hi=None):
    a, b = BOX[name]
    return (a if lo is None else lo, b if hi is None else hi)


def mid(name, f=0.5):
    a, b = BOX[name]
    return a + f * (b - a)


def look_with(w, **ann):
    with open(w["look"]) as fh:
        d = json.load(fh)
    d["ann"] = dict(d["ann"], **ann)
    p = os.path.join(tmp(), "look.json")
    dump(p, d)
    return p


def hier(w, ref, pooled, control=TH.CONTROL):
    lk = look_with(w, campaign_root=ref, pooled_roots=pooled)
    logs = []
    doc = LH.run(lk, w["eval"], control, log=logs.append)
    return doc, TH.tables(w), logs


def tree(root):
    out = {}
    for d, _s, fs in os.walk(root):
        for f in fs:
            p = os.path.join(d, f)
            with open(p, "rb") as fh:
                out[os.path.relpath(p, root)] = fh.read()
    return out


def refused(fn, *words):
    try:
        fn()
    except LC.LookRefuse as exc:
        for x in words:
            assert x in str(exc), "refusal lacks %r: %s" % (x, exc)
        return str(exc)
    raise AssertionError("no refusal (%s)" % (words,))


def oracle(row, n_dims_names):
    """(E5)-(E7) from u with the shards' bounds and the fixture's own table:
    (theta, params) by name for the reference's columns, and v by axis."""
    th, pa, v = {}, {}, {}
    for k, nm in enumerate(TV.AXES):
        lo, hi = float(TV.BOUNDS[k][0]), float(TV.BOUNDS[k][1])
        t = lo + float(row["u_" + nm]) * (hi - lo)
        if nm == "conn_prob":
            v[nm] = t
            continue
        th[nm] = t
        v[nm] = math.exp(t) if nm in LOG else t
        pa[nm] = SCALE.get(nm, 1.0) * v[nm]
    for nm in n_dims_names:
        if nm not in th:
            th[nm] = nominal(nm)
            pa[nm] = SCALE.get(nm, 1.0) * (math.exp(th[nm]) if nm in LOG else th[nm])
    return th, pa, v


def close(a, b, what):
    a, b = float(a), float(b)
    assert abs(a - b) <= 1e-12 * max(1e-300, abs(b)) or abs(a - b) <= 1e-15, (what, a, b)


def check_vectors(rows, header, ref_order):
    assert rows
    for r in rows:
        th, pa, v = oracle(r, ref_order)
        for i, nm in enumerate(ref_order):
            close(r["theta37_%d" % i], th[nm], "theta " + nm)
            assert abs(float(r["params37_%d" % i]) - pa[nm]) <= 1e-9 * abs(pa[nm]), nm
        for nm in TV.AXES:
            c = [h for h in header if h.startswith(nm + "_")
                 and not h.startswith(("u_", "theta37", "params37"))]
            # U_0_ar etc. do not prefix each other; one physical column per axis
            assert len(c) == 1, (nm, c)
            assert abs(float(r[c[0]]) - v[nm]) <= 1e-12 * abs(v[nm]), nm
    assert "theta37_%d" % len(ref_order) not in header


SHUFFLED = list(np.random.default_rng(5).permutation(NAMES))
SHUFFLED = [str(x) for x in SHUFFLED]


# ---------------------------------------------------------------- (a) mapping

def test_a_mapping_l5():
    """Reference in its own column order (not the fixture's), narrower than the box on a
    log and a linear axis; pooled with two campaigns in other orders, one shorter."""
    assert LOG_FREE and LIN_FREE
    w = TH.build_world()
    a, b = LOG_FREE[0], LIN_FREE[0]
    drop = FIXED[1]
    ref_order = NAMES[20:] + NAMES[:20]
    ref = campaign(ref_order, bounds={a: narrowed(a, hi=mid(a)), b: narrowed(b, lo=mid(b))})
    p1 = campaign([n for n in SHUFFLED if n != drop], bounds={b: narrowed(b, lo=mid(b, .3))},
                  seed=2)
    p2 = campaign(SHUFFLED[::-1], bounds={a: narrowed(a, hi=mid(a, .7))}, seed=3)
    doc, tab, _ = hier(w, ref, [p1, p2])
    h, rows = tab["sets"]
    check_vectors(rows, h, ref_order)
    assert h[-1] == COL and h.count(COL) == 1
    ap = doc["ann_pooled"]
    assert ap["roots"] == [p1, p2] and ap["reference"] == ref
    assert ap["reference_only"] == [], "p2 has every parameter"
    assert doc["ann_pooled"]["outside_reference_box"] == [r["set_id"] for r in rows if r[COL]]
    doc, tab, _ = hier(w, ref, [campaign([n for n in SHUFFLED if n != drop])])
    assert doc["ann_pooled"]["reference_only"] == [drop]
    check_vectors(tab["sets"][1], tab["sets"][0], ref_order)


def test_a_mapping_l2():
    w = TV.build_world()
    a = LOG_FREE[1]
    ref_order = NAMES[7:] + NAMES[:7]
    ref = campaign(ref_order, bounds={a: narrowed(a, lo=mid(a))})
    pool = campaign(SHUFFLED)
    LV.run(look_with(w, campaign_root=ref, pooled_roots=[pool]), TV.CONTROL, log=lambda t: None)
    with open(os.path.join(w["out"], "ann_parameter_sets.csv"), newline="") as fh:
        rd = csv.reader(fh)
        h = next(rd)
        rows = [dict(zip(h, r)) for r in rd]
    check_vectors(rows, h, ref_order)
    assert COL not in h, "the amendment adds the column to L5's file only"


def test_a_ref_bounds_returned():
    a = LOG_FREE[0]
    ref = campaign(bounds={a: narrowed(a, hi=mid(a))})
    pool = campaign(SHUFFLED)
    m, i = LV.ann_files(ref, 4)
    out = LV.ann_columns(m, i, TV.AXES, TV.BOUNDS, pooled=[(pool,) + LV.ann_files(pool, 1)])
    rb = np.asarray(out["ref_bounds"])
    assert rb.shape == (TV.P, 2)
    for k, nm in enumerate(TV.AXES):
        if nm == "conn_prob":
            assert np.all(np.isnan(rb[k]))
        else:
            assert rb[k].tolist() == list(narrowed(nm, hi=mid(nm)) if nm == a else BOX[nm]), nm
    full = campaign()
    m, i = LV.ann_files(full, 4)
    assert LV.ann_columns(m, i, TV.AXES, TV.BOUNDS)["pooled"] is None


# ---------------------------------------------------------------- (b) bounds

def cols_of(ref, pooled, bounds=None):
    m, i = LV.ann_files(ref, 4)
    return LV.ann_columns(m, i, TV.AXES, TV.BOUNDS if bounds is None else bounds,
                          pooled=[(p,) + LV.ann_files(p, 1) for p in pooled])


def test_b_union_every_axis():
    """For every free axis and either end, only one of two pooled campaigns reaches the
    box's end: accepted with both, refused (naming the axis) without that one."""
    other = campaign(SHUFFLED, bounds=dict((n, (mid(n, .2), mid(n, .8))) for n in FREE))
    for n in FREE:
        for kw in ({"lo": mid(n, .2)}, {"hi": mid(n, .8)}):
            ref = campaign(bounds={n: narrowed(n, **kw)})
            nb = dict((x, (mid(x, .4), mid(x, .6))) for x in FREE if x != n)
            wide = campaign([x for x in SHUFFLED if x != FIXED[0]], bounds=nb)
            cols_of(ref, [other, wide])
            cols_of(ref, [wide, other])
            refused(lambda: cols_of(ref, [other]), n)


def test_b_tolerance():
    for n in (LOG_FREE[0], LIN_FREE[0]):
        lo, hi = BOX[n]
        for side in (0, 1):
            for sign in (-1, 1):
                for d, ok in ((0.9e-9, True), (1.2e-9, False)):
                    e = [lo, hi]
                    e[side] += sign * d
                    ref = campaign(bounds={n: (mid(n, .3), mid(n, .7))})
                    pool = campaign(SHUFFLED, bounds={n: tuple(e)})
                    if ok:
                        cols_of(ref, [pool])
                    else:
                        refused(lambda: cols_of(ref, [pool]), n)


def test_b_shards_narrower_or_wider():
    ref, pool = campaign(), campaign(SHUFFLED)
    for k, n in enumerate(TV.AXES):
        for d in (-1e-6, 1e-6):
            b = np.array(TV.BOUNDS, dtype=float)
            b[k, 1] += d
            if n == "conn_prob":
                cols_of(ref, [pool], b)      # not a column of any campaign: only [0, 1]
            else:
                refused(lambda: cols_of(ref, [pool], b), n)


# ---------------------------------------------------------------- (c) refusals

def refusal_cases():
    f0, f1 = FIXED[0], [n for n in FIXED if n in LOG][0]
    flin = [n for n in FIXED if n not in LOG][0]
    a, lin = LOG_FREE[0], LIN_FREE[0]
    sh = SHUFFLED
    full = campaign()
    yield "extra parameter", full, campaign(sh + ["extra_par"]), "extra_par"
    yield "one more free", full, campaign(sh, free=FREE + [f0]), f0
    yield "one fewer free", full, campaign(sh, free=[n for n in FREE if n != a]), a
    yield "log status (free, log->lin)", full, campaign(sh, log=LOG - {a}), "log status"
    yield "log status (free, lin->log)", full, campaign(
        sh, log=LOG | {lin}, scale={lin: 1.0}), "log status"
    yield "fixed theta", full, campaign(sh, theta={flin: nominal(flin) * 1.001},
                                        params={flin: nominal(flin)}), flin
    yield "fixed params", full, campaign(sh, params={f1: math.exp(nominal(f1)) * 1.001}), f1
    yield "fixed, rel 2e-9", full, campaign(sh, params={flin: nominal(flin) * (1 + 2e-9)}), flin
    yield "scale ratio (log)", full, campaign(sh, scale={a: 1.001 * SCALE.get(a, 1.0)}), a
    yield "scale ratio (linear)", full, campaign(sh, scale={lin: 1.001}), lin
    yield "scale ratio, rel 2e-9", full, campaign(sh, scale={a: SCALE.get(a, 1.) * (1 + 2e-9)}), a
    yield "wider than the shards", full, campaign(sh, bounds={a: narrowed(a, hi=BOX[a][1] + .1)}), a
    yield "union short", campaign(bounds={a: narrowed(a, hi=mid(a))}), campaign(
        sh, bounds={a: narrowed(a, hi=mid(a, .9))}), a
    yield "no manifest", full, campaign(sh, manifests=False), ""
    yield "no iteration file", full, campaign(sh, iters=False), ""
    yield "missing folder", full, os.path.join(tmp(), "nowhere"), "nowhere"
    yield "iteration names", full, campaign(sh, iter_names=NAMES), "param_names"


def test_c_refusals_write_nothing():
    wh, wv = TH.build_world(), TV.build_world()
    out_h, out_v = (json.load(open(w["look"]))["out_root"] for w in (wh, wv))
    before = tree(out_h), tree(out_v)
    good = campaign(NAMES)
    for label, ref, pool, word in refusal_cases():
        for pooled in ([pool], [good, pool], [pool, good]):
            if label == "union short" and len(pooled) == 2:
                continue                      # good completes the union
            lk = look_with(wh, campaign_root=ref, pooled_roots=pooled)
            try:
                refused(lambda: LH.run(lk, wh["eval"], TH.CONTROL, log=lambda t: None), word)
                lk = look_with(wv, campaign_root=ref, pooled_roots=pooled)
                refused(lambda: LV.run(lk, TV.CONTROL, log=lambda t: None), word)
            except AssertionError as exc:
                raise AssertionError("%s: %s" % (label, exc))
        rc, out, err = TH.cli("--look-config", look_with(wh, campaign_root=ref,
                                                         pooled_roots=[pool]),
                              "--eval-config", wh["eval"])
        assert rc == 3 and "REFUSE: " in out and "Traceback" not in err, (label, rc, out, err)
        assert (tree(out_h), tree(out_v)) == before, "%s: something was written" % label


def test_c_accepts_within_tolerance():
    a, flin = LOG_FREE[0], [n for n in FIXED if n not in LOG][0]
    cols_of(campaign(), [campaign(SHUFFLED, params={flin: nominal(flin) * (1 + 5e-10)},
                                  scale={a: SCALE.get(a, 1.0) * (1 + 5e-10)})])


def test_c_zero_fixed():
    """A fixed parameter that is 0 in both is equal; 0 against non-zero is refused both ways."""
    f = [n for n in FIXED if n not in LOG][0]
    z = {"theta": {f: 0.0}, "params": {f: 0.0}}
    cols_of(campaign(**z), [campaign(SHUFFLED, **z)])
    refused(lambda: cols_of(campaign(**z), [campaign(SHUFFLED)]), f)
    refused(lambda: cols_of(campaign(), [campaign(SHUFFLED, **z)]), f)
    refused(lambda: cols_of(campaign(**z), [campaign(SHUFFLED, theta={f: 0.0},
                                                     params={f: 1e-12})]), f)


# ---------------------------------------------------------------- (d) the column

def test_d_outside_column():
    w = TH.build_world()
    wide = campaign(SHUFFLED)
    sets0 = hier(w, campaign(), [wide])[1]["sets"][1]
    assert all(r[COL] == "" for r in sets0)
    axes = [n for n in TV.AXES if n != "conn_prob"]
    # every free axis narrowed: each set is outside on several axes at once
    nb = dict((n, (mid(n, .25), mid(n, .7))) for n in FREE)
    doc, tab, logs = hier(w, campaign(bounds=nb), [wide])
    multi = 0
    for r in tab["sets"][1]:
        th = oracle(r, NAMES)[0]
        want = [n for n in axes if th[n] < nb[n][0] - ATOL or th[n] > nb[n][1] + ATOL]
        assert [x for x in r[COL].split(";") if x] == want, (r[COL], want)
        multi += len(want) > 1
        assert "conn_prob" not in r[COL]
    assert multi and doc["ann_pooled"]["outside_reference_box"] == [
        r["set_id"] for r in tab["sets"][1] if r[COL]]
    # the boundary: the reference's own bound put next to one set's theta
    r0 = sets0[0]
    for n in (LOG_FREE[0], LIN_FREE[0]):
        t = oracle(r0, NAMES)[0][n]
        for kw, out in (({"hi": t}, False), ({"hi": t - 0.9e-9}, False), ({"hi": t - 1.2e-9}, True),
                        ({"lo": t}, False), ({"lo": t + 0.9e-9}, False), ({"lo": t + 1.2e-9}, True)):
            rows = hier(w, campaign(bounds={n: narrowed(n, **kw)}), [wide])[1]["sets"][1]
            assert rows[0]["set_id"] == r0["set_id"]
            assert rows[0][COL] == (n if out else ""), (n, kw, rows[0][COL])


# ---------------------------------------------------------------- (e) no control class

def test_e_no_control():
    w = TH.build_world()
    d0, _l, t0 = TH.run_world(w)
    raw0 = tree(LC.hier_paths(w["cfg"])["dir"])
    rc, out, err = TH.cli("--look-config", w["look"], "--eval-config", w["eval"])
    assert rc == 0 and "LOOK HIER OK" in out, (rc, out, err)
    d1 = json.load(open(w["paths"]["json"]))
    t1 = TH.tables(w)
    assert d1["control_cls"] is None and "ann_pooled" in d1 and d1["ann_pooled"] is None
    for key in t0:
        assert t1[key][0] == t0[key][0] and len(t1[key][1]) == len(t0[key][1])
        for a, b in zip(t0[key][1], t1[key][1]):
            if "control" in b:
                assert b["control"] == "False"
            assert dict(a, control=0) == dict(b, control=0)
    assert set(r["level"] for r in t1["nodes"][1]) == {"window", "region", "well", "group"}
    drop = ("seconds", "control_cls")
    assert dict((k, v) for k, v in d1.items() if k not in drop) == dict(
        (k, v) for k, v in json.loads(json.dumps(d0)).items() if k not in drop)
    for c in (0, 1):
        rc, out, err = TH.cli("--look-config", w["look"], "--eval-config", w["eval"],
                              "--control-cls", str(c))
        assert rc == 0, (out, err)
        for r in TH.tables(w)["nodes"][1] + TH.tables(w)["sets"][1]:
            assert r["control"] == str(int(r["cls"]) == c)
        if c == TH.CONTROL:
            raw = tree(LC.hier_paths(w["cfg"])["dir"])
            assert all(raw[k] == raw0[k] for k in raw if k != "hier.json")
    rc, out, err = TH.cli("--look-config", w["look"], "--eval-config", w["eval"],
                          "--control-cls", "99")
    assert rc == 3 and "REFUSE" in out
    rc, out, err = TH.cli("--look-config", w["look"], "--eval-config", w["eval"], "--control-cls")
    assert rc == 2


# ---------------------------------------------------------------- (f) the launcher

def test_f_submit():
    import pbs
    import test_smoke_look_submit as TS
    F = TS._fixture()

    def run(look, *opts):
        return TS._run(TS._args(F, look) + list(opts))

    root = os.path.join(tmp(), "o")
    look = TS._hier_cfg(root)
    before = tree(root)
    for opts in (["--no-control"], ["--no-control", "--dry-run"], ["--samples-only", "--hier"],
                 ["--samples-only", "--hier", "--dry-run"], ["--hier"],
                 ["--no-control", "--samples-only"], ["--no-control", "--samples-only", "--hier"],
                 ["--no-control", "--control-cls", "0", "--hier"],
                 ["--no-control", "--inspect"], []):
        rc, out = run(look, *opts)
        assert rc == 2, (opts, rc, out)
    assert tree(root) == before, "a refusal wrote"
    rc, a = run(look, "--no-control", "--hier", "--dry-run")
    assert rc == 0
    rc, b = run(look, "--control-cls", "0", "--hier", "--dry-run")
    assert rc == 0
    assert "--control-cls" not in a
    assert b.replace(" --control-cls 0", "").replace("control cls 0", "no control class") == a
    assert tree(root) == before, "a dry run wrote"
    rc, out = run(TS._hier_cfg(os.path.join(tmp(), "o"), sampled=False),
                  "--no-control", "--hier", "--dry-run")
    assert rc == 3 and "not sampled" in out
    # a real submission through a fake qsub
    d = tmp()
    q = os.path.join(d, "qsub")
    with open(q, "w") as fh:
        fh.write("#!/bin/bash\necho x >> %s/n\necho $(wc -l < %s/n).srv\n" % (d, d))
    os.chmod(q, os.stat(q).st_mode | stat.S_IEXEC)
    old, pbs.QSUB = pbs.QSUB, q
    try:
        rc, out = run(look, "--no-control", "--hier")
    finally:
        pbs.QSUB = old
    assert rc == 0 and "LOOK HIER SUBMIT OK: 4 job(s) submitted" in out, out
    jd = os.path.join(root, "jobs")
    sub = json.load(open(os.path.join(jd, "submitted_hier.json")))
    assert sub["control_cls"] is None and sub["n"] == 4 and len(sub["terms_jobs"]) == 3
    argv = open(os.path.join(jd, "lk_hier.argv")).read().splitlines()
    assert "--control-cls" not in argv
    # the finish accepts exactly this argument list (it refuses the empty shards, not the args)
    rc = LH.main(argv[2:])
    assert rc == 3, rc


# ---------------------------------------------------------------- (g) load, files

def test_g_load():
    w = TV.build_world()
    root = w["cfg"]["ann"]["campaign_root"]
    assert "pooled_roots" not in LC.load(w["look"])["ann"]
    for ok in ([], ["/a"], ["/a", "/b"]):
        assert LC.load(look_with(w, pooled_roots=ok))["ann"]["pooled_roots"] == ok
    for bad in (None, "/a", {}, {"/a": 1}, 3, True, [""], [3], [None], [["/a"]], ["/a", "/a"],
                [root], ["/a", root]):
        refused(lambda: LC.load(look_with(w, pooled_roots=bad)), "pooled_roots")


def test_g_empty_list_is_no_pooling():
    w = TH.build_world()
    d0, _l, t0 = TH.run_world(w)
    d1 = LH.run(look_with(w, pooled_roots=[]), w["eval"], TH.CONTROL, log=lambda t: None)
    assert TH.tables(w) == t0 and d1["ann_pooled"] is None


def test_g_dup15_file():
    p = os.path.join(PIPE, "projects", "dup15div35", "dup15div35_look.json")
    d = LC.load(p)
    assert d["ann"]["campaign_root"].endswith("_n02")
    assert [os.path.basename(r)[-3:] for r in d["ann"]["pooled_roots"]] == ["n01"]
    assert [x["name"] for x in d["hier"]["levels"]] == ["region", "well"]
    reg = json.load(open(os.path.join(os.path.dirname(p), "dup15div35_regions.json")))
    assert d["n_shards"] == reg["look_n_shards"]


def test_g_ascii_lf():
    fs = [os.path.join(LOOK, f) for f in ("look_common.py", "look_vectors.py", "look_hier.py",
                                          "submit_look.py")]
    fs += [os.path.join(PIPE, "projects", "dup15div35", "dup15div35_look.json"),
           os.path.join(HERE, "test_smoke_look_hier.py"),
           os.path.join(HERE, "test_smoke_look_submit.py"), os.path.abspath(__file__)]
    for f in fs:
        b = open(f, "rb").read()
        assert b.isascii() and b"\r" not in b and b.endswith(b"\n"), f


# ---------------------------------------------------------------- observations

def obs_unspecified():
    a, f = LOG_FREE[0], [n for n in FIXED if n in LOG][0]
    full = campaign()

    def say(what, ref, pooled):
        try:
            cols_of(ref, pooled)
            res = "accepted"
        except LC.LookRefuse as exc:
            res = "refused: %s" % str(exc)[:150]
        print("  OBS %-62s %s" % (what, res))

    say("pooled: another unit label on a free axis", full, [campaign(SHUFFLED, units={a: "uS"})])
    say("pooled: another unit label on a fixed parameter", full,
        [campaign(SHUFFLED, units={f: "furlong"})])
    say("pooled: fixed parameter x1.5 in every file but the first", full,
        [campaign(SHUFFLED, later={f: 1.5})])
    say("reference: the same drift", campaign(later={f: 1.5}), [campaign(SHUFFLED)])
    say("pooled: scale ratio x1.5 in every file but the first", full,
        [campaign(SHUFFLED, later={a: 1.5})])
    say("pooled: log status of a FIXED parameter only", full,
        [campaign(SHUFFLED, log=LOG - {f}, theta={f: nominal(f)},
                  params={f: math.exp(nominal(f))})])
    w = TV.build_world()
    r = w["cfg"]["ann"]["campaign_root"]
    LC.load(look_with(w, pooled_roots=[r + "/"]))
    print("  OBS load: the reference with a trailing slash as pooled root      accepted")


TESTS = [v for k, v in list(globals().items()) if k.startswith(("test_", "obs_")) and callable(v)]


def main():
    rows, fails = [], []
    for t in TESTS:
        if t is test_f_submit and "--no-fixture" in sys.argv:
            rows.append((t.__name__, "SKIP"))
            continue
        try:
            t()
            rows.append((t.__name__, "PASS"))
        except Exception:
            rows.append((t.__name__, "FAIL"))
            fails.append((t.__name__, traceback.format_exc()))
    for d in _TMP:
        shutil.rmtree(d, ignore_errors=True)
    if "rec_fixture" in sys.modules:
        sys.modules["rec_fixture"].cleanup()
    for n, r in rows:
        print("%-36s %s" % (n, r))
    for n, tb in fails:
        print("\n--- %s\n%s" % (n, tb))
    n_pass = sum(r == "PASS" for _n, r in rows)
    print("%s: -- %d pass, %d fail, %d skip" % (os.path.basename(__file__), n_pass, len(fails),
                                               len(rows) - n_pass - len(fails)))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
