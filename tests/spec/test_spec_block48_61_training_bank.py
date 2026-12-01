"""Spec tests for blocks 48 (the model's training in the bundle) and 61 (W
and the smoothing against the bank), written from their SPEC entries on the
bundles of block 41's spec test (ctx()). Oracles: the members' records read
with json; the search's trials folder listed with os; zipfile; hashlib.

Run: REC_FIXTURE=<tree> REC_SPEC_OUT=<dir> SBIX_CLONE=<sbix> python3 -m pytest -q \
     tests/spec/test_spec_block48_61_training_bank.py
"""

import glob
import hashlib
import json
import os
import shutil
import sys
import zipfile

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import test_spec_block41_45_bundle as T  # noqa: E402

pytestmark = T.pytestmark


def _zip(path):
    with zipfile.ZipFile(path) as z:
        return {n: z.read(n) for n in z.namelist()}


def _records(c, name):
    v, ec = T._view()
    from sbitool import export
    P = export._pipeline()
    return P, v


def test_t48a_curves_equal_records_and_search_summary():
    c = T.ctx()
    from sbitool import bundle as B
    for name in T.ENSEMBLES:
        ents = _zip(c["bundles"][name])
        man = json.loads(ents["manifest.json"])
        assert man["training"] is not None and man["training"]["members"] == man["M"]
        # the members' records: the best fit's member folders hold record JSONs with `history`
        seeds = [m["seed"] for m in man["members"]]
        recs = {}
        for p in glob.glob(os.path.join(T.FIX, "runs_root", "**", "*.json"), recursive=True):
            try:
                d = json.load(open(p))
            except Exception:
                continue
            if isinstance(d, dict) and "history" in d and d.get("seed") in seeds \
                    and isinstance(d["history"], list) and d["history"]:
                recs.setdefault(d["seed"], []).append((p, d))
        for k, seed in enumerate(seeds):
            got = json.loads(ents["training/member_%d.json" % k])
            assert got["seed"] == seed
            cands = recs.get(seed, [])
            match = False
            for _p, d in cands:
                exp = {key: [h.get(key) for h in d["history"]]
                       for key in ("epoch", "npe", "val_npe", "dsn", "rep")}
                if all(got[key] == [x if isinstance(x, (int, float)) and x == x
                                    and abs(x) != float("inf") else None for x in exp[key]]
                       for key in exp):
                    match = True
            assert match, (name, k, [p for p, _ in cands])
            assert len({len(got[key]) for key in ("epoch", "npe", "val_npe", "dsn", "rep")}) == 1
        if man["training"]["search"]:
            srch = json.loads(ents["training/search.json"])
            camp = srch["campaign"]
            tdirs = glob.glob(os.path.join(T.FIX, "tune_root", "*", camp, "trials")) + \
                glob.glob(os.path.join(T.FIX, "tune_root", camp, "trials"))
            assert tdirs, camp
            files = sorted(f for f in os.listdir(tdirs[0]) if f.endswith(".json"))
            assert srch["n_trials"] == len(files) == len(srch["trials"])
            ids = [t["trial_id"] for t in srch["trials"]]
            assert ids == sorted(ids)
            assert srch["chosen"] is None or srch["chosen"] in ids
            for t in srch["trials"]:
                assert not any(k.startswith("_") for k in t["config"])
            by_id = {}
            for f in files:
                d = json.load(open(os.path.join(tdirs[0], f)))
                by_id[d.get("trial_id", f[:-5])] = d
            for t in srch["trials"]:
                assert t["status"] == by_id[t["trial_id"]].get("status")
        tr = B.read(c["bundles"][name]).training()
        assert len(tr["members"]) == man["M"]


def _rewrite(src, dst, edit):
    ents = _zip(src)
    edit(ents)
    with zipfile.ZipFile(dst, "w") as z:
        for n, b in ents.items():
            z.writestr(n, b)


def test_t48b_integrity_and_unannounced(tmp_path):
    c = T.ctx()
    from sbitool import bundle as B
    b = c["bundles"][T.ENSEMBLES[0]]
    assert B.check(b) == []
    bad = str(tmp_path / "byte.sbibundle")

    def flip(e):
        x = bytearray(e["training/member_0.json"])
        i = x.index(b"[") + 2
        x[i] = ord("7") if x[i] != ord("7") else ord("8")
        e["training/member_0.json"] = bytes(x)
    _rewrite(b, bad, flip)
    probs = B.check(bad)
    assert probs and any("training/member_0.json" in p for p in probs)
    rc, out = T._tool("bundle-check", bad)
    assert rc == 3 and "training/member_0.json" in out
    extra = str(tmp_path / "extra.sbibundle")
    _rewrite(b, extra, lambda e: e.__setitem__("training/notes.json", b"{}"))
    assert B.check(extra)


def test_t48c_no_training_and_t61_manifest(tmp_path):
    c = T.ctx()
    from sbitool import bundle as B
    out = str(tmp_path / "nt.sbibundle")
    rc, log = T._tool("export", "--config", c["cfg"], "--eval-config", c["ecfg"], "--ensemble",
                      T.ENSEMBLES[0], "--out", out, "--extraction", c["ext"], "--no-training")
    assert rc == 0, log[-1500:]
    ents = _zip(out)
    man = json.loads(ents["manifest.json"])
    assert man["training"] is None and not any(n.startswith("training/") for n in ents)
    assert B.check(out) == [] and B.read(out).training() is None
    # block 61: what was compared (the fixture's sidecar holds w_size and W only)
    vb = man["provenance"]["extraction_vs_bank"]
    assert vb == {"w_size_s": "equal", "W": "equal",
                  "electrodes_per_subset": "not recorded by the bank",
                  "gaussian_window_s": "not recorded by the bank",
                  "mfr_threshold_hz": "not recorded by the bank",
                  "mfr_max_hz": "not recorded by the bank"}
    # without an extraction: no key
    out2 = str(tmp_path / "noext.sbibundle")
    rc, log = T._tool("export", "--config", c["cfg"], "--eval-config", c["ecfg"], "--ensemble",
                      T.ENSEMBLES[0], "--out", out2, "--no-training")
    assert rc == 0, log[-1500:]
    man2 = json.loads(_zip(out2)["manifest.json"])
    assert "extraction_vs_bank" not in man2["provenance"]


def test_t61_compare_with_bank_rules():
    from sbitool import export as E
    ext = dict(T.EXT, mfr_threshold_hz=0.1)
    side = {"w_size": 0.1, "W": 128}
    r = E.compare_with_bank(ext, side, W=128)
    assert r["problems"] == [] and r["outcomes"]["W"] == "equal"
    r = E.compare_with_bank(ext, side, W=64)
    assert r["outcomes"]["W"] == "differs" and len(r["problems"]) == 1
    assert "128" in r["problems"][0] and "64" in r["problems"][0]
    sm = dict(side, provenance={"extraction": {"gaussian_window_s": 0.2}})
    assert E.compare_with_bank(ext, sm)["outcomes"]["gaussian_window_s"] == "equal"
    sm = dict(side, provenance={"extraction": {"gaussian_window_s": 0.3}})
    assert E.compare_with_bank(ext, sm)["outcomes"]["gaussian_window_s"] == "differs"
    ap = dict(side, provenance={"extraction": {"rate_rule": "applied", "mfr_threshold_hz": 0.1,
                                               "mfr_max_hz": None}})
    r = E.compare_with_bank(ext, ap)
    assert r["problems"] == [] and r["outcomes"]["mfr_threshold_hz"] == "equal"
    ap2 = dict(side, provenance={"extraction": {"rate_rule": "applied", "mfr_threshold_hz": 0.2}})
    assert E.compare_with_bank(ext, ap2)["problems"]
    na = dict(side, provenance={"extraction": {"rate_rule": "recorded, not applied",
                                               "mfr_threshold_hz": 9.0, "mfr_max_hz": 1.0}})
    r = E.compare_with_bank(ext, na)
    assert r["problems"] == []
    assert r["outcomes"]["mfr_threshold_hz"] == "recorded by the bank, not applied to simulated data"
    odd = dict(side, provenance={"extraction": {"mfr_threshold_hz": 0.1}})
    assert E.compare_with_bank(ext, odd)["problems"]


def test_t48d_first_format_refused(tmp_path):
    c = T.ctx()
    from sbitool import bundle as B
    b = c["bundles"][T.ENSEMBLES[0]]
    old = str(tmp_path / "v1.sbibundle")

    def to_v1(e):
        m = json.loads(e["manifest.json"])
        m["schema"] = "sbitool_bundle/1"
        e["manifest.json"] = json.dumps(m, indent=1, sort_keys=True).encode()
    _rewrite(b, old, to_v1)
    probs = B.check(old)
    assert any("sbitool_bundle/1" in p and "sbitool_bundle/2" in p for p in probs), probs
