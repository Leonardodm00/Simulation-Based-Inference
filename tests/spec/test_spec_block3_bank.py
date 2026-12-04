"""Spec-derived tests of W3 (Block W3) on a synthetic cohort, through the real entry point."""
import csv, json, os, subprocess, sys, tempfile, shutil
import numpy as np
import pytest
from numpy.testing import assert_allclose, assert_array_equal
import _cohort as CO
import wt_common as WC
import latent_bank as LB
from scipy.ndimage import gaussian_filter1d
import scipy.io as sio
from test_spec_block1_patches import naive

BANK = os.path.join(WC.HERE, "wt_bank.py")
ENV = dict(os.environ)


def run(args, **kw):
    p = subprocess.run([sys.executable, BANK] + args, capture_output=True, text=True, env=ENV, **kw)
    return p.returncode, p.stdout, p.stderr


@pytest.fixture(scope="module")
def ctx():
    root = tempfile.mkdtemp(prefix="wtspec_")
    c = CO.make(root)
    p1, o1 = CO.cfg_path(c, "one")
    rc, out, err = run(["--wt-config", p1])
    c.update(p1=p1, o1=o1, rc=rc, out=out, err=err)
    p2, o2 = CO.cfg_path(c, "two")
    rc2, out2, err2 = run(["--wt-config", p2, "--ncpus", "2"])
    c.update(p2=p2, o2=o2, rc2=rc2, out2=out2, err2=err2)
    yield c
    shutil.rmtree(root, ignore_errors=True)


def test_entry_ok(ctx):
    assert ctx["rc"] == 0, ctx["out"] + ctx["err"]
    assert ctx["out"].strip().splitlines()[-1] == "WT BANK OK"
    assert ctx["rc2"] == 0, ctx["out2"] + ctx["err2"]


def read(ctx, tag, v):
    wt = WC.load(ctx["p1"] if tag == "o1" else ctx["p2"])
    return LB.read_shard(WC.variant_paths(wt, v)["real_shard"])


def raw_well(ctx, wi):
    folder = os.path.join(ctx["raw_root"], "rec", CO.WELLS[wi][0])
    sp = {}
    for f in os.listdir(folder):
        k = int(f[len("ptrain_"):-4])
        r = sio.loadmat(os.path.join(folder, f))["ptrain"]
        sp[k] = np.flatnonzero(r[:, 0])
    return sp


def expected_for_well(ctx, wi):
    sp = raw_well(ctx, wi)
    T = CO.NS / CO.FS
    ids = sorted(sp)
    mfr = [len(sp[k]) / T for k in ids]
    rows = [k // CO.GRID for k in ids]; cols = [k % CO.GRID for k in ids]
    taken, nv, med, nc, ne = naive(ids, rows, cols, mfr, CO.MFR_LO, CO.MFR_HI)
    out = []
    for q, (r, c, mem, u) in enumerate(taken):
        out.append((q, r, c, [ids[i] for i in mem], [mfr[i] for i in mem], u))
    return sp, out, (nv, med, nc, ne)


def ref_windows(sp, members, pool):
    T = CO.NS / CO.FS; K = int(T / CO.DT)
    edges = np.arange(K + 1) * CO.DT
    cnt = np.array([np.histogram(sp[e] / CO.FS, bins=edges)[0] for e in members], float)
    sm = np.clip(gaussian_filter1d(cnt, CO.SIG / CO.DT, axis=1), 0, None)
    xs, kept = [], []
    nw = K // CO.W
    for j in range(nw):
        c = cnt[:, j*CO.W:(j+1)*CO.W]; s = sm[:, j*CO.W:(j+1)*CO.W]
        m = c.mean(axis=1); F = m > 0; mb = m.mean()
        kept.append(bool(F.any()))
        if not F.any():
            continue
        if pool == "R":
            xs.append(s.mean(axis=0))
        else:
            e = ((mb / m[F])[:, None] * s[F]).sum(axis=0) / F.sum()
            xs.append(e if pool == "E" else e / mb)
    return np.array(xs), kept


def test_ids_x_and_tables(ctx):
    included = [i for i, w in enumerate(CO.WELLS) if w[4] == "yes"]
    classes = CO.CLASSES
    roots = sorted({w[1].split("/")[1] for w in CO.WELLS})
    donors = sorted({CO.WELLS[i][2] for i in included}); groups = sorted({CO.WELLS[i][3] for i in included})
    exp = {k: [] for k in ("cls", "donor", "well", "batch", "subregion", "window_idx", "rep_group")}
    xs = {v: [] for v in ctx["cfg"]["variants"]}
    prow = []
    for wi in included:
        sp, sel, stats = expected_for_well(ctx, wi)
        assert len(sel) >= 1
        w = CO.WELLS[wi]
        for q, r, c, mem, mf, u in sel:
            prow.append((wi, q, r, c, mem, mf, u, stats))
            for v, spec in ctx["cfg"]["variants"].items():
                x, kept = ref_windows(sp, mem, spec["pool"])
                xs[v].append(spec["scale"] * x)
            x, kept = ref_windows(sp, mem, "R")
            for j, k in enumerate(kept):
                if k:
                    exp["cls"].append(classes.index(w[1].split("/")[0])); exp["donor"].append(donors.index(w[2]))
                    exp["well"].append(wi); exp["batch"].append(roots.index(w[1].split("/")[1]))
                    exp["subregion"].append(q); exp["window_idx"].append(j); exp["rep_group"].append(groups.index(w[3]))
    for tag in ("o1", "o2"):
        for v in ctx["cfg"]["variants"]:
            arr, sc = read(ctx, tag, v)
            n = len(exp["well"])
            for k, v_ in exp.items():
                assert_array_equal(arr[k], np.array(v_), err_msg="%s %s %s" % (tag, v, k))
            assert arr["x"].dtype == np.float32 and arr["x"].shape == (n, CO.W)
            assert_allclose(arr["x"], np.concatenate(xs[v]), rtol=2e-5, atol=2e-6)  # float32 path vs float64 ref
            assert arr["theta"].shape == (n, 0) and arr["theta"].dtype == np.float32
            assert arr["nu"].shape == (n, 5) and not arr["nu"].any() and arr["nu"].dtype == np.float32
            pass
            assert_array_equal(arr["realisation_id"], arr["well"].astype(np.uint64))
            assert arr["realisation_id"].dtype == np.uint64
            assert arr["contaminated"].dtype == bool and not arr["contaminated"].any()
            assert np.isfinite(arr["x"]).all()
            assert sc["arm"] == "R" and sc["coord"] == "unit_box"
            assert sc["provenance"]["window_test"]["variant"] == v and sc["provenance"]["window_test"]["pool"] == ctx["cfg"]["variants"][v]["pool"]
            assert sc["provenance"]["window_test"]["scale"] == ctx["cfg"]["variants"][v]["scale"]
            assert sc["provenance"]["window_test"]["rule"] == "uniform_3x3"
    # patches.csv
    rows = list(csv.DictReader(open(os.path.join(ctx["o1"], "patches.csv"))))
    assert len(rows) == len(prow)
    for r, (wi, q, rr, cc, mem, mf, u, stats) in zip(rows, prow):
        assert (int(r["well"]), int(r["rank"]), int(r["r"]), int(r["c"])) == (wi, q, rr, cc)
        assert r["member_ids"] == ";".join(map(str, mem))
        assert_allclose([float(t) for t in r["member_mfrs"].split(";")], mf, rtol=1e-12)
        assert_allclose(float(r["u"]), u, rtol=1e-12)
        assert int(r["n_valid"]) == stats[0] and int(r["n_candidates"]) == stats[2] and int(r["n_eligible"]) == stats[3]
        assert_allclose(float(r["well_median_mfr"]), stats[1], rtol=1e-12)
    # windows.csv: every window start of every patch
    wr = list(csv.DictReader(open(os.path.join(ctx["o1"], "windows.csv"))))
    assert len(wr) == len(prow) * (CO.NS // int(CO.W / 1) // 1 * 0 + (int(CO.NS / CO.FS / CO.DT) // CO.W))
    # reports
    rep = json.load(open(os.path.join(ctx["o1"], "bank_report.json")))
    assert rep["n_wells"] == len(included)


def test_determinism_pool_vs_serial(ctx):
    for v in ctx["cfg"]["variants"]:
        a, _ = read(ctx, "o1", v); b, _ = read(ctx, "o2", v)
        for k in a:
            assert_array_equal(a[k], b[k])
    for f in ("patches.csv", "windows.csv"):
        assert open(os.path.join(ctx["o1"], f)).read() == open(os.path.join(ctx["o2"], f)).read()


def test_configs_and_symlink(ctx):
    wt = WC.load(ctx["p1"])
    base = json.load(open(ctx["bp"])); lbase = json.load(open(ctx["lp"]))
    for v in wt["variants"]:
        vp = WC.variant_paths(wt, v)
        assert os.path.islink(vp["sim_link"]) and os.path.realpath(vp["sim_link"]) == os.path.realpath(os.path.join(ctx["banks"], "linddup_sim"))
        if v in wt["look_variants"]:
            pc = json.load(open(vp["pipeline_config"])); lc = json.load(open(vp["look_config"]))
            assert pc["paths"]["banks_root"] == vp["banks_root"]
            pc["paths"]["banks_root"] = base["paths"]["banks_root"]
            assert pc == base
            assert lc["out_root"] == vp["look_root"] and lc["n_shards"] == wt["look_n_shards"]
            lc["out_root"] = lbase["out_root"]; lc["n_shards"] = lbase["n_shards"]
            assert lc == lbase
        else:
            assert not os.path.exists(vp["pipeline_config"])


def test_refusals(ctx):
    # existing shard
    rc, out, _ = run(["--wt-config", ctx["p1"]])
    assert rc == 3 and out.strip().splitlines()[-1].startswith("REFUSED:") and "overwritten" in out
    # missing raw folder
    shutil.move(os.path.join(ctx["raw_root"], "rec", "A1"), os.path.join(ctx["root"], "A1_moved"))
    p, o = CO.cfg_path(ctx, "miss")
    rc, out, _ = run(["--wt-config", p]); assert rc == 3 and "missing" in out and not os.path.exists(os.path.join(o, "banks"))
    shutil.move(os.path.join(ctx["root"], "A1_moved"), os.path.join(ctx["raw_root"], "rec", "A1"))
    # file count mismatch
    rows = list(csv.reader(open(os.path.join(ctx["root"], "rmap.csv"))))
    rows[1][3] = str(int(rows[1][3]) + 1)
    bad = os.path.join(ctx["root"], "rmap_bad.csv"); csv.writer(open(bad, "w", newline="")).writerows(rows)
    p, o = CO.cfg_path(ctx, "cnt", recordings_map=bad)
    rc, out, _ = run(["--wt-config", p]); assert rc == 3 and "electrode file" in out
    assert not os.path.exists(os.path.join(o, "banks"))
    # digest mismatch
    p, o = CO.cfg_path(ctx, "dig", manifest_sha256_prefix="0123456789abcdef")
    rc, out, _ = run(["--wt-config", p]); assert rc == 3 and "sha256" in out
    # well without a row
    rows = list(csv.reader(open(os.path.join(ctx["root"], "rmap.csv")))); del rows[2]
    bad2 = os.path.join(ctx["root"], "rmap_bad2.csv"); csv.writer(open(bad2, "w", newline="")).writerows(rows)
    p, o = CO.cfg_path(ctx, "norow", recordings_map=bad2)
    rc, out, _ = run(["--wt-config", p]); assert rc == 3 and "recordings map" in out
    # bad args
    rc, out, _ = run(["--wt-config", ctx["p1"], "--wells", "a,b"]); assert rc == 2
    rc, out, _ = run([]); assert rc == 2
    # excluded well requested
    p, o = CO.cfg_path(ctx, "excl")
    rc, out, _ = run(["--wt-config", p, "--wells", "3"]); assert rc == 3


def test_check_against(ctx):
    arr, sc = read(ctx, "o1", "R")
    # the same ids -> OK (copy shard to a file readable by read_shard)
    good = os.path.join(ctx["o1"], "banks", "R", "linddup_real", "shard_0000.npz")
    p, o = CO.cfg_path(ctx, "chk")
    rc, out, err = run(["--wt-config", p, "--check-against", good]); assert rc == 0, out + err
    # altered donor ids -> refuse before writing
    d = dict(arr); d["donor"] = (d["donor"] + 1) % 4
    badp = os.path.join(ctx["root"], "badbank", "shard_0000.npz")
    LB.write_shard(badp, d, sc)
    p, o = CO.cfg_path(ctx, "chk2")
    rc, out, _ = run(["--wt-config", p, "--check-against", badp])
    assert rc == 3 and "ids differ" in out and not os.path.exists(os.path.join(o, "banks"))


def test_wells_subset(ctx):
    p, o = CO.cfg_path(ctx, "sub")
    rc, out, err = run(["--wt-config", p, "--wells", "2"]); assert rc == 0, out + err
    wt = WC.load(p)
    arr, _ = LB.read_shard(WC.variant_paths(wt, "R")["real_shard"])
    assert set(arr["well"].tolist()) == {2}
    # id of that well is as in the full bank (donor, batch from all wells)
    full, _ = read(ctx, "o1", "R")
    m = full["well"] == 2
    for k in ("cls", "donor", "batch", "rep_group"):
        assert_array_equal(np.unique(arr[k]), np.unique(full[k][m]))


def test_dry_run(ctx):
    p, o = CO.cfg_path(ctx, "dry")
    rc, out, err = run(["--wt-config", p, "--submit", "--dry-run"])
    print(out, err)
    assert rc == 0
    assert out.count("qsub") >= 1 and "eval_run.pbs" in out and "sbi_export" in out and "intel" in out
    assert "ncpus=48" in out and "mem=96gb" in out and "walltime=06:00:00" in out
    assert not os.path.exists(o)
