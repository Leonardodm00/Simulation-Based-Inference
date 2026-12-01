"""Spec tests of block 47 (`sbitool verify`: a bundle verified against the
evaluation it was exported from); specs/SPEC.md block 47, sec. 2.7 ("An
inference"), sec. 6. Integration tester, 2026-11-28_1330, incremental run on
85ca1b1.

Needs REC_FIXTURE, REC_SPEC_OUT and SBIX_CLONE, as test_spec_block41_45_bundle
(whose ctx() samples, evaluates and exports the fixture's two ensembles; it is
reused, not rebuilt). Expected values: the evaluation's own files read with
numpy and json (samples/<stem>_<r>.npz, metrics/<stem>_<r>.npz, the sample's
JSON), hashlib for digests, numpy.nextafter / numpy.spacing for one float
step, and the record's keys as the SPEC lists them (written out here, not
imported). The tests call verify only through its public API and its command.
"""

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys

import numpy as np
import pytest
from numpy.testing import assert_array_equal

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
import test_spec_block41_45_bundle as B  # noqa: E402

REPO = B.REPO
FIX = B.FIX
OUT = os.path.join(B.OUT, "verify")
pytestmark = pytest.mark.skipif(not (FIX and os.path.isdir(FIX)), reason="REC_FIXTURE not set")

# SPEC block 47, "Outputs" and "Rule", written out from the entry
SPEC_RECORD_KEYS = {"schema", "bundle", "project", "ensemble", "stem", "n_post", "batch_rows",
                    "torch_threads", "max_rows", "banks", "identical", "tolerance_gate",
                    "software", "seconds"}
SPEC_BANK_KEYS = {"n", "n_compared", "seed", "identical", "arrays"}
SPEC_ARRAY_KEYS = {"equal", "max_abs_diff", "shape", "dtype"}
SAMPLE_ARRAYS = ("draws", "draw_member", "logq_draws", "logq_draws_own", "z")     # block 35
SUMMARY_ARRAYS = ("mhat", "sigma", "q05", "q50", "q95", "contraction")            # block 36
GATE_ARRAYS = ("gate_t", "gate_r", "gate_p_member", "gate_T", "gate_p")           # 1e-12
FLAG_ARRAYS = ("gate_flag",)
ALL = SAMPLE_ARRAYS + SUMMARY_ARRAYS + GATE_ARRAYS + FLAG_ARRAYS
AXIS1 = ("z", "gate_t", "gate_r", "gate_p_member")      # the window axis is axis 1
GATE_TOL = 1e-12                                        # SPEC block 47: T45a's tolerance
PASS_RE = re.compile(r"^VERIFY OK: (\d+) bank\(s\), (\d+) window\(s\): the bundle reproduces "
                     r"the evaluation \(the sample's arrays and the summaries bit for bit, the "
                     r"gate within 1e-12\)$", re.M)


def _ctx():
    return B.ctx()


def _sample_json(out_root, stem):
    return os.path.join(out_root, "samples", "%s_sample.json" % stem)


def _verify(bundle, ecfg, ensemble, *extra, cfg=None, timeout=900):
    c = _ctx()
    return B._tool("verify", "--bundle", bundle, "--config", cfg or c["cfg"], "--eval-config",
                   ecfg, "--ensemble", ensemble, *extra, timeout=timeout)


def _eval_arrays(out_root, stem, bank):
    a = B._npz(os.path.join(out_root, "samples", "%s_%s.npz" % (stem, bank)))
    a.update(B._npz(os.path.join(out_root, "metrics", "%s_%s.npz" % (stem, bank))))
    return a


def _strict_json(path):
    """The file parsed strictly: no NaN / Infinity tokens, ASCII, and every
    object's keys in sorted order."""
    raw = open(path, "rb").read()
    raw.decode("ascii")

    def bad_const(tok):
        raise AssertionError("non-standard JSON token %s in %s" % (tok, path))

    def pairs(kv):
        keys = [k for k, _v in kv]
        assert keys == sorted(keys), ("keys not sorted", keys)
        return dict(kv)
    return json.loads(raw.decode("ascii"), parse_constant=bad_const, object_pairs_hook=pairs)


def _tree_digest(root):
    """The evaluation's files (samples/, metrics/, bundles/) by sha256; this file's own
    output folders, under the same root, are left out."""
    out = {}
    for dp, _dn, fn in [w for s in ("samples", "metrics", "bundles")
                        for w in os.walk(os.path.join(root, s))]:
        for f in fn:
            p = os.path.join(dp, f)
            out[os.path.relpath(p, root)] = hashlib.sha256(open(p, "rb").read()).hexdigest()
    return out


def _copy_eval(name):
    """A copy of the evaluated tree (samples, metrics) under its own out_root,
    with its own eval-config; the sample JSON's bytes unchanged."""
    c = _ctx()
    src = os.path.dirname(c["ecfg"])
    dst = os.path.join(OUT, name)
    shutil.rmtree(dst, ignore_errors=True)
    os.makedirs(dst)
    for sub in ("samples", "metrics"):
        shutil.copytree(os.path.join(src, sub), os.path.join(dst, sub))
    return dst, B._ecfg_file(dst)


# ---------------------------------------------------------------- T47a: the pass, the record

@pytest.mark.parametrize("ensemble", B.ENSEMBLES)
def test_t47a_both_ensembles_verify_and_the_record(ensemble):
    """O47.1-O47.3, O47.10-O47.11: exit 0 with the pass line, VERIFY.json with
    exactly the SPEC's keys, every array equal (0.0 bitwise, <= 1e-12 for the gate),
    shapes and dtypes those of the evaluation's files, seeds those of the sample's
    JSON, the evaluation's tree unchanged."""
    c = _ctx()
    out_root = os.path.dirname(c["ecfg"])
    stem = B._stem(ensemble)
    before = _tree_digest(out_root)
    od = os.path.join(OUT, "a_" + stem)
    shutil.rmtree(od, ignore_errors=True)
    rc, txt = _verify(c["bundles"][ensemble], c["ecfg"], ensemble, "--out", od)
    assert rc == 0, txt[-2000:]
    prov = json.load(open(_sample_json(out_root, stem)))
    rec_banks = sorted(k for k in prov["seeds"] if k not in ("sim", "gate"))
    m = PASS_RE.search(txt)
    assert m, txt[-800:]
    rec = _strict_json(os.path.join(od, "VERIFY.json"))
    assert set(rec) == SPEC_RECORD_KEYS
    assert rec["schema"] == "sbitool_verify/1"
    assert rec["bundle"]["sha256"] == hashlib.sha256(
        open(c["bundles"][ensemble], "rb").read()).hexdigest()
    man = json.loads(dict(B._zip(c["bundles"][ensemble]))["manifest.json"])
    assert rec["bundle"]["name"] == man["name"]
    assert rec["ensemble"] == ensemble and rec["stem"] == stem
    assert rec["n_post"] == prov["n_post"] == man["sample"]["n_post"]
    assert rec["batch_rows"] == man["sample"]["batch_rows"]
    assert rec["torch_threads"] == prov["torch_threads"]
    assert rec["max_rows"] is None
    assert rec["tolerance_gate"] == GATE_TOL
    from sbitool import schema as S
    assert set(rec["software"]) == set(S.SOFTWARE_KEYS)
    assert sorted(rec["banks"]) == rec_banks
    n_total = 0
    for r in rec_banks:
        bk = rec["banks"][r]
        ev = _eval_arrays(out_root, stem, r)
        n = ev["draws"].shape[0]
        assert set(bk) == SPEC_BANK_KEYS
        assert bk["n"] == n and bk["n_compared"] == n and bk["seed"] == prov["seeds"][r]
        assert bk["identical"] is True
        assert set(bk["arrays"]) == set(ALL), sorted(bk["arrays"])
        for name, a in bk["arrays"].items():
            assert set(a) == SPEC_ARRAY_KEYS
            assert a["equal"] is True, (r, name, a)
            assert a["shape"] == list(ev[name].shape), (name, a["shape"], ev[name].shape)
            assert a["dtype"] == str(ev[name].dtype), (name, a["dtype"], ev[name].dtype)
            if name in GATE_ARRAYS:
                assert 0.0 <= a["max_abs_diff"] <= GATE_TOL
            else:
                assert a["max_abs_diff"] == 0.0
        n_total += n
    assert rec["identical"] is True
    assert (int(m.group(1)), int(m.group(2))) == (len(rec_banks), n_total)
    assert _tree_digest(out_root) == before, "verify wrote into the evaluation's tree"


def test_t47a_reproducible_and_bank_named():
    """O47.12 and O47.9: two runs give the same record except `seconds`; `--bank real`
    gives the same bank's record as the default."""
    c = _ctx()
    ens = "S-A1:A1"
    recs = []
    for k, extra in enumerate(((), (), ("--bank", "real"))):
        od = os.path.join(OUT, "rep_%d" % k)
        shutil.rmtree(od, ignore_errors=True)
        rc, txt = _verify(c["bundles"][ens], c["ecfg"], ens, "--out", od, *extra)
        assert rc == 0, txt[-1500:]
        r = _strict_json(os.path.join(od, "VERIFY.json"))
        r.pop("seconds")
        recs.append(r)
    assert recs[0] == recs[1]
    assert recs[2]["banks"] == recs[0]["banks"]


def test_t47a_readme_t8_one_liner_reads_the_record():
    """Boundary 47 -> README (block 38's run sheet T8): the one-liner's keys are in the
    record; it runs on a record the command wrote."""
    c = _ctx()
    od = os.path.join(OUT, "t8")
    shutil.rmtree(od, ignore_errors=True)
    rc, txt = _verify(c["bundles"]["S-A1:A1"], c["ecfg"], "S-A1:A1", "--out", od,
                      "--max-rows", "16")
    assert rc == 0, txt[-1500:]
    readme = open(os.path.join(REPO, "hpc", "pipeline", "README.md")).read()
    line = [ln for ln in readme.splitlines() if "VERIFY.json" in ln and "python3 -c" in ln]
    assert len(line) == 1, line
    cmd = line[0].replace("/davinci-1/home/ldellamea/runs/synth/tool_check/verify_S-A1_A1",
                          od)
    r = subprocess.run(["bash", "-c", cmd], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    assert r.stdout.startswith("True 40 16 1 "), r.stdout


# ---------------------------------------------------------------- T47b: --max-rows

def test_t47b_max_rows_rounding_and_record():
    """O47.6: N' = floor(N / batch_rows) batch_rows windows compared, at most n; the record's
    max_rows is N; N < batch_rows is a refusal (exit 3, nothing written)."""
    c = _ctx()
    ens = "S-A1:A1"
    out_root = os.path.dirname(c["ecfg"])
    man = json.loads(dict(B._zip(c["bundles"][ens]))["manifest.json"])
    b = int(man["sample"]["batch_rows"])
    n = _eval_arrays(out_root, B._stem(ens), "real")["draws"].shape[0]
    assert b < n, (b, n)                 # the fixture has a partial last batch (24 = 16 + 8)
    for N in (b, b + 4, 2 * b - 1, 2 * b, 10 * n):
        od = os.path.join(OUT, "mr_%d" % N)
        shutil.rmtree(od, ignore_errors=True)
        rc, txt = _verify(c["bundles"][ens], c["ecfg"], ens, "--max-rows", str(N), "--out", od)
        assert rc == 0, (N, txt[-1500:])
        rec = _strict_json(os.path.join(od, "VERIFY.json"))
        want = min((N // b) * b, n)
        assert rec["max_rows"] == N
        assert rec["banks"]["real"]["n_compared"] == want, (N, rec["banks"]["real"])
        assert rec["banks"]["real"]["n"] == n
        assert rec["identical"] is True
        assert PASS_RE.search(txt).group(2) == str(want)
    for N in (1, b - 1):
        od = os.path.join(OUT, "mr_small_%d" % N)
        shutil.rmtree(od, ignore_errors=True)
        rc, txt = _verify(c["bundles"][ens], c["ecfg"], ens, "--max-rows", str(N), "--out", od)
        refused = [ln for ln in txt.splitlines() if ln.startswith("REFUSED:")]
        assert rc == 3 and len(refused) == 1 and "Traceback" not in txt, (N, rc, txt[-800:])
        assert not os.path.exists(os.path.join(od, "VERIFY.json"))


def test_t47b_max_rows_zero_is_a_refusal():
    """SPEC block 47: "N' = 0 is a refusal" (exit 3). --max-rows 0 gives N' = 0."""
    c = _ctx()
    od = os.path.join(OUT, "mr_0")
    shutil.rmtree(od, ignore_errors=True)
    rc, txt = _verify(c["bundles"]["S-A1:A1"], c["ecfg"], "S-A1:A1", "--max-rows", "0",
                      "--out", od)
    assert not os.path.exists(os.path.join(od, "VERIFY.json"))
    assert rc == 3, ("--max-rows 0 (N' = 0) exits %d, not 3 (a refusal): %s" % (rc, txt[-400:]))


def test_t47b_prefix_exactness_independent_of_verify():
    """The entry's claim that --max-rows is exact, tested without verify: infer.run on the
    first N' = batch_rows windows only, with the bank's seed, gives the evaluation's first
    N' rows bit for bit (the sample's arrays), within 1e-12 for the gate."""
    c = _ctx()
    ens = "S-A2-R0:A2"
    out_root = os.path.dirname(c["ecfg"])
    stem = B._stem(ens)
    prov = json.load(open(_sample_json(out_root, stem)))
    from sbitool import bundle as BU, infer as INF
    bd = BU.read(c["bundles"][ens])
    b = int(bd.manifest["sample"]["batch_rows"])
    sys.path.insert(0, B.EVAL)
    import _evalpath  # noqa: F401
    import ev_rec_config as RC
    import ev_rec_data as RD
    import ev_rec_plan as RP
    ec = RC.load(c["ecfg"])
    view = RP.load_view(c["cfg"], ec)
    x = np.asarray(RD.recording(view, "real")["x"])[:b]
    import torch
    old = torch.get_num_threads()
    torch.set_num_threads(int(prov["torch_threads"]))
    try:
        res = INF.run(bd, np.ascontiguousarray(x), seed=int(prov["seeds"]["real"]),
                      log=lambda *a, **k: None)["arrays"]
    finally:
        torch.set_num_threads(old)
    ev = _eval_arrays(out_root, stem, "real")
    for name in SAMPLE_ARRAYS + SUMMARY_ARRAYS:
        e = ev[name]
        if name == "draw_member":
            pass
        elif name in AXIS1:
            e = e[:, :b]
        else:
            e = e[:b]
        assert res[name].dtype == e.dtype and res[name].tobytes() == e.tobytes(), name
    for name in GATE_ARRAYS:
        assert np.max(np.abs(res[name] - ev[name][:, :b] if name in AXIS1
                             else res[name] - ev[name][:b])) <= GATE_TOL, name
    assert_array_equal(res["gate_flag"], ev["gate_flag"][:b])


# ---------------------------------------------------------------- T47c: compare, differences

def _pair():
    c = _ctx()
    ev = _eval_arrays(os.path.dirname(c["ecfg"]), "S-A1_A1", "real")
    return ev, dict((k, v.copy()) for k, v in ev.items())


def _cmp(arrays, ev, n=None):
    from sbitool import verify as V
    return V.compare(arrays, ev, n)


def _only(res, name):
    bad = sorted(k for k, v in res.items() if not v["equal"])
    return bad == [name], bad


def test_t47c_identical_and_one_float32_step():
    ev, a = _pair()
    res = _cmp(a, ev)
    assert set(res) == set(ALL) and all(v["equal"] for v in res.values())
    assert all(v["max_abs_diff"] == 0.0 for v in res.values())
    step = float(np.spacing(np.float32(a["draws"][0, 0, 0])))
    a["draws"][0, 0, 0] = np.nextafter(a["draws"][0, 0, 0], np.float32(np.inf))
    res = _cmp(a, ev)
    ok, bad = _only(res, "draws")
    assert ok, bad
    assert res["draws"]["max_abs_diff"] == step
    from sbitool import verify as V
    lines = V.differences({"banks": {"real": {"arrays": res}}})
    assert len(lines) == 1 and "real" in lines[0] and "draws" in lines[0], lines
    assert ("%.3g" % step) in lines[0], lines


def test_t47c_gate_tolerance_inclusive():
    """'at most 1e-12': a difference of exactly 1e-12 is equal, the next float above is not;
    1e-13 equal, 1e-9 not equal (on gate_p)."""
    ev, a = _pair()
    for delta, want in ((1e-13, True), (1e-9, False)):
        b = dict(a)
        b["gate_p"] = a["gate_p"].copy()
        b["gate_p"][0] = a["gate_p"][0] + delta
        res = _cmp(b, ev)
        assert res["gate_p"]["equal"] is want, (delta, res["gate_p"])
        assert all(v["equal"] for k, v in res.items() if k != "gate_p")
    # exactly at the tolerance, on arrays made for it (0 against 1e-12 and its successor)
    ev2 = dict(ev)
    for val, want in ((GATE_TOL, True), (np.nextafter(GATE_TOL, 1.0), False)):
        ev2["gate_T"] = np.zeros_like(ev["gate_T"])
        b = dict(a)
        b["gate_T"] = np.full_like(ev["gate_T"], val)
        res = _cmp(b, ev2)
        assert res["gate_T"]["equal"] is want, (val, res["gate_T"])


@pytest.mark.parametrize("case", ["flag", "nan_vs_number", "nan_vs_nan", "gate_nan",
                                  "inf_sign", "dtype_summary", "dtype_gate", "dtype_flag",
                                  "shape_sample", "shape_gate", "shape_flag", "member_order"])
def test_t47c_each_kind_of_difference(case):
    """The Rule's equality per kind of array: bitwise with shape and dtype for the sample's
    arrays and the summaries (NaN equal to NaN); shape and |diff| <= 1e-12 for the gate;
    elementwise for the flag. max_abs_diff: inf where NaN positions differ."""
    ev, a = _pair()
    if case == "flag":
        a["gate_flag"][0] = ~a["gate_flag"][0]
        ok, bad = _only(_cmp(a, ev), "gate_flag")
        assert ok, bad
    elif case == "nan_vs_number":
        a["mhat"][0, 0] = np.nan
        res = _cmp(a, ev)
        assert _only(res, "mhat")[0] and res["mhat"]["max_abs_diff"] == np.inf
    elif case == "nan_vs_nan":
        a["mhat"][0, 0] = np.nan
        ev = dict(ev)
        ev["mhat"] = ev["mhat"].copy()
        ev["mhat"][0, 0] = np.nan
        res = _cmp(a, ev)
        assert all(v["equal"] for v in res.values()), res["mhat"]
    elif case == "gate_nan":
        a["gate_p"][0] = np.nan
        res = _cmp(a, ev)
        assert _only(res, "gate_p")[0] and res["gate_p"]["max_abs_diff"] == np.inf
    elif case == "inf_sign":
        ev = dict(ev)
        ev["gate_T"] = ev["gate_T"].copy()
        ev["gate_T"][0] = np.inf
        a["gate_T"][0] = np.inf
        assert _cmp(a, ev)["gate_T"]["equal"] is True
        a["gate_T"][0] = -np.inf
        res = _cmp(a, ev)
        assert res["gate_T"]["equal"] is False and res["gate_T"]["max_abs_diff"] == np.inf
    elif case == "dtype_summary":
        a["sigma"] = a["sigma"].astype(np.float64)       # same values, another dtype
        assert _only(_cmp(a, ev), "sigma")[0]
    elif case == "dtype_gate":
        a["gate_p"] = a["gate_p"].astype(np.float32).astype(np.float64)
        res = _cmp(a, ev)
        # the gate is compared on shape and values only: equal iff within 1e-12
        d = float(np.max(np.abs(a["gate_p"] - ev["gate_p"])))
        assert res["gate_p"]["equal"] is (d <= GATE_TOL)
    elif case == "dtype_flag":
        a["gate_flag"] = a["gate_flag"].astype(np.int64)  # "equal elementwise"
        assert _cmp(a, ev)["gate_flag"]["equal"] is True
    elif case == "shape_sample":
        a["logq_draws"] = a["logq_draws"][:-1]
        res = _cmp(a, ev)
        assert _only(res, "logq_draws")[0]
    elif case == "shape_gate":
        a["gate_r"] = a["gate_r"][:, :-1]
        res = _cmp(a, ev)
        assert _only(res, "gate_r")[0]
    elif case == "shape_flag":
        a["gate_flag"] = a["gate_flag"][:-1]
        assert _only(_cmp(a, ev), "gate_flag")[0]
    elif case == "member_order":
        dm = a["draw_member"]
        assert np.unique(dm).size > 1
        a["draw_member"] = dm[::-1].copy()
        assert _only(_cmp(a, ev), "draw_member")[0]


def test_t47c_first_rows_axes():
    """n given: the evaluation's arrays restricted to their first n windows, axis 1 for z
    and the members' gate arrays, axis 0 for the others, and draw_member (n_post,) whole."""
    ev, a = _pair()
    n = 16
    cut = {}
    for k, v in a.items():
        if k == "draw_member":
            cut[k] = v
        elif k in AXIS1:
            cut[k] = v[:, :n]
        elif k in ALL:
            cut[k] = v[:n]
    res = _cmp(cut, ev, n)
    assert all(v["equal"] for v in res.values()), [k for k, v in res.items() if not v["equal"]]
    from sbitool import verify as V
    assert V.first_rows("z", ev["z"], n).shape == ev["z"][:, :n].shape
    assert V.first_rows("draws", ev["draws"], n).shape == ev["draws"][:n].shape
    assert V.first_rows("draw_member", ev["draw_member"], n).shape == ev["draw_member"].shape
    # draw_member is not cut even when n is smaller than n_post (40 > 16 here)
    assert ev["draw_member"].shape[0] > n


# ---------------------------------------------------------------- the command's exit 1

def test_t47c_command_on_a_changed_evaluation_exits_1():
    """A copy of the evaluated tree whose `draws` has one element moved by one float32 step
    (the sample's JSON unchanged, so the bundle's provenance holds): exit 1, a line naming
    the bank and `draws`, the FAILED line, VERIFY.json written with identical false; with a
    NaN planted in `mhat`, max_abs_diff is written as the string "inf" in valid JSON."""
    c = _ctx()
    ens = "S-A1:A1"
    root, ecfg = _copy_eval("changed")
    sp = os.path.join(root, "samples", "S-A1_A1_real.npz")
    arr = B._npz(sp)
    arr["draws"][3, 5, 2] = np.nextafter(arr["draws"][3, 5, 2], np.float32(np.inf))
    np.savez(sp[:-4], **arr)
    mp = os.path.join(root, "metrics", "S-A1_A1_real.npz")
    marr = B._npz(mp)
    marr["mhat"][0, 0] = np.nan
    np.savez(mp[:-4], **marr)
    od = os.path.join(OUT, "changed_out")
    shutil.rmtree(od, ignore_errors=True)
    rc, txt = _verify(c["bundles"][ens], ecfg, ens, "--out", od)
    assert rc == 1, (rc, txt[-1500:])
    assert re.search(r"^bank real: draws differs", txt, re.M), txt[-1500:]
    assert re.search(r"^bank real: mhat differs", txt, re.M), txt[-1500:]
    assert re.search(r"^VERIFY FAILED: ", txt, re.M) and "VERIFY OK" not in txt
    rec = _strict_json(os.path.join(od, "VERIFY.json"))
    assert rec["identical"] is False and rec["banks"]["real"]["identical"] is False
    arrs = rec["banks"]["real"]["arrays"]
    assert sorted(k for k, v in arrs.items() if not v["equal"]) == ["draws", "mhat"]
    assert arrs["mhat"]["max_abs_diff"] == "inf"
    assert arrs["draws"]["max_abs_diff"] == float(np.spacing(np.float32(
        B._npz(os.path.join(os.path.dirname(c["ecfg"]), "samples",
                            "S-A1_A1_real.npz"))["draws"][3, 5, 2])))


# ---------------------------------------------------------------- T47d: refusals

def _refused(rc, txt, od):
    refused = [ln for ln in txt.splitlines() if ln.startswith("REFUSED:")]
    return (rc == 3 and len(refused) == 1 and "Traceback" not in txt
            and not os.path.exists(os.path.join(od, "VERIFY.json"))), refused


def _bundle_with_manifest(name, edit):
    c = _ctx()
    ents = B._zip(c["bundles"]["S-A1:A1"])
    m = json.loads(dict(ents)["manifest.json"])
    edit(m)
    text = json.dumps(m, indent=1, sort_keys=True).encode("ascii") + b"\n"
    p = os.path.join(OUT, name)
    os.makedirs(OUT, exist_ok=True)
    B._rezip(p, [(n, text if n == "manifest.json" else b) for n, b in ents])
    rc, out = B._check(p)
    assert rc == 0, ("the edited bundle should pass its own check", out[-400:])
    return p


def test_t47d_refusals():
    """O47.7: each exit 3, one REFUSED: line, no traceback, no VERIFY.json."""
    c = _ctx()
    ens = "S-A1:A1"
    b = c["bundles"][ens]
    cases = {}
    cases["the other ensemble's bundle"] = ((c["bundles"]["S-A2-R0:A2"], c["ecfg"], ens, ()),
                                            "sample_json_sha256")
    cases["an unknown ensemble"] = ((b, c["ecfg"], "S-A9:A1", ()), "")
    cases["an unknown --bank"] = ((b, c["ecfg"], ens, ("--bank", "nope")), "nope")
    pn = _bundle_with_manifest("n_post80.sbibundle",
                               lambda m: m["sample"].__setitem__("n_post", 80))
    cases["manifest n_post 80"] = ((pn, c["ecfg"], ens, ()), "n_post")
    pb = _bundle_with_manifest("batch8.sbibundle",
                               lambda m: m["sample"].__setitem__("batch_rows", 8))
    cases["manifest batch_rows 8"] = ((pb, c["ecfg"], ens, ()), "batch_rows")
    root, ecfg = _copy_eval("no_sample_npz")
    os.remove(os.path.join(root, "samples", "S-A1_A1_real.npz"))
    cases["the sample's npz absent"] = ((b, ecfg, ens, ()), "")
    root, ecfg = _copy_eval("no_metrics_npz")
    os.remove(os.path.join(root, "metrics", "S-A1_A1_real.npz"))
    cases["the metrics' npz absent"] = ((b, ecfg, ens, ()), "")
    root, ecfg = _copy_eval("no_metrics_json")
    os.remove(os.path.join(root, "metrics", "METRICS.json"))
    cases["METRICS.json absent"] = ((b, ecfg, ens, ()), "")
    root = os.path.join(OUT, "other_values")
    shutil.rmtree(root, ignore_errors=True)
    src = os.path.dirname(c["ecfg"])
    for sub in ("samples", "metrics"):
        shutil.copytree(os.path.join(src, sub), os.path.join(root, sub))
    ecfg = B._ecfg_file(root, mutate=lambda d: d.__setitem__("n_post", 80))
    cases["a sample of other values (n_post)"] = ((b, ecfg, ens, ()), "")
    cases["an absent bundle file"] = ((os.path.join(OUT, "absent.sbibundle"), c["ecfg"], ens,
                                       ()), "")
    ents = B._zip(b)
    pt = os.path.join(OUT, "flipped.sbibundle")
    B._rezip(pt, [(n, (d[:len(d) // 2] + bytes([d[len(d) // 2] ^ 1]) + d[len(d) // 2 + 1:])
                   if n == "members/member_0.safetensors" else d) for n, d in ents])
    cases["a bundle that fails its check"] = ((pt, c["ecfg"], ens, ()), "member_0")
    bad = []
    for what, ((bf, ec, name, extra), word) in cases.items():
        od = os.path.join(OUT, "ref_" + re.sub(r"\W+", "_", what))
        shutil.rmtree(od, ignore_errors=True)
        rc, txt = _verify(bf, ec, name, "--out", od, *extra)
        ok, lines = _refused(rc, txt, od)
        if not ok or (word and word not in " ".join(lines)):
            bad.append((what, rc, txt[-500:]))
    assert not bad, bad


def test_t47d_arguments_and_absent_configurations():
    """Exit 2 for the arguments; an absent --config or --eval-config is a refusal or an
    argument error with one line, never a traceback (exit 1 is VERIFY FAILED)."""
    c = _ctx()
    b = c["bundles"]["S-A1:A1"]
    rc, txt = B._tool("verify", "--config", c["cfg"], "--eval-config", c["ecfg"],
                      "--ensemble", "S-A1:A1")
    assert rc == 2, txt[-300:]
    rc, txt = _verify(b, c["ecfg"], "S-A1:A1", "--max-rows", "x")
    assert rc == 2, txt[-300:]
    bad = []
    for what, (cfg, ecfg) in {"absent config": (os.path.join(OUT, "nope.json"), c["ecfg"]),
                              "absent eval-config": (c["cfg"], os.path.join(OUT, "nope.json"))
                              }.items():
        rc, txt = _verify(b, ecfg, "S-A1:A1", cfg=cfg)
        if rc not in (2, 3) or "Traceback" in txt:
            bad.append((what, rc, txt[-600:]))
    assert not bad, bad


def test_t47d_bank_windows_changed_is_refused_in_process():
    """The refusal for a bank whose number of windows is not the evaluation's (the entry's
    build note: covered by no check). The bank's reader is replaced for one call by one
    that returns one window fewer; nothing else changes."""
    c = _ctx()
    from sbitool import bundle as BU, verify as V, export as X
    P = X._pipeline()
    orig = P.ev_rec_data.recording

    def fewer(view, r):
        d = dict(orig(view, r))
        d["x"] = np.asarray(d["x"])[:-1]
        return d
    P.ev_rec_data.recording = fewer
    try:
        with pytest.raises(V.VerifyRefused) as ei:
            V.run(BU.read(c["bundles"]["S-A1:A1"]), c["cfg"], c["ecfg"], "S-A1:A1",
                  log=lambda *a, **k: None)
    finally:
        P.ev_rec_data.recording = orig
    assert "real" in str(ei.value)


# ---------------------------------------------------------------- the threads

def test_threads_set_to_the_evaluations_and_restored():
    """O47.8: the inference runs with torch's threads at the sample's torch_threads, and
    the previous number is restored after a pass and after a refusal raised mid-run."""
    import torch
    c = _ctx()
    from sbitool import bundle as BU, verify as V, infer as INF, export as X
    prov = json.load(open(_sample_json(os.path.dirname(c["ecfg"]), "S-A1_A1")))
    want = int(prov["torch_threads"])
    seen = []
    orig = INF.run

    def spy(*a, **k):
        seen.append(torch.get_num_threads())
        return orig(*a, **k)
    old = torch.get_num_threads()
    torch.set_num_threads(2 if want != 2 else 1)
    before = torch.get_num_threads()
    INF.run = spy
    try:
        rec = V.run(BU.read(c["bundles"]["S-A1:A1"]), c["cfg"], c["ecfg"], "S-A1:A1",
                    log=lambda *a, **k: None)
        assert rec["identical"] is True
        assert seen and all(s == want for s in seen), (seen, want)
        assert torch.get_num_threads() == before
        P = X._pipeline()
        orig_rec = P.ev_rec_data.recording
        P.ev_rec_data.recording = lambda view, r: {"x": np.asarray(orig_rec(view, r)["x"])[:-1]}
        try:
            with pytest.raises(V.VerifyRefused):
                V.run(BU.read(c["bundles"]["S-A1:A1"]), c["cfg"], c["ecfg"], "S-A1:A1",
                      log=lambda *a, **k: None)
        finally:
            P.ev_rec_data.recording = orig_rec
        assert torch.get_num_threads() == before
    finally:
        INF.run = orig
        torch.set_num_threads(old)


# ---------------------------------------------------------------- block 40: the dispatcher

def test_block40_dispatcher_lists_verify():
    rc, txt = B._tool()
    assert rc == 2 and "verify" in txt, txt[-600:]
    rc, txt = B._tool("-h")
    assert rc == 0 and "verify" in txt, txt[-600:]
    rc, txt = B._tool("verify")
    assert rc == 2, txt[-300:]
    rc, txt = B._tool("verify", "-h")
    assert rc == 0 and "--max-rows" in txt and "--bank" in txt and "--out" in txt, txt[-600:]


def test_f3_metrics_remade_after_the_export_is_a_refusal():
    """[2026-12-01, d226] The previous report's F3, settled as a refusal (block 47's fix round):
    the evaluation's current <stem>_sim.json is not the bundle's evaluation/sim.json."""
    c = _ctx()
    ens = "S-A1:A1"
    src = os.path.dirname(c["ecfg"])
    root = os.path.join(OUT, "f3")
    shutil.rmtree(root, ignore_errors=True)
    os.makedirs(root)
    shutil.copytree(os.path.join(src, "samples"), os.path.join(root, "samples"))
    ecfg = B._ecfg_file(root, mutate=lambda d: d["gate"].__setitem__("factors", [0.5, 1, 2]))
    rc, out = B._run([sys.executable, os.path.join(B.EVAL, "ev_rec_metrics.py"), "--config",
                      c["cfg"], "--eval-config", ecfg, "--ncpus", "1"])
    assert rc == 0 and "REC METRICS OK" in out, out[-1500:]
    od = os.path.join(OUT, "f3_out")
    shutil.rmtree(od, ignore_errors=True)
    rc, txt = _verify(c["bundles"][ens], ecfg, ens, "--out", od)
    ok, refused = _refused(rc, txt, od)
    assert ok, (rc, txt[-1500:])
    assert "sim.json" in refused[0], refused
