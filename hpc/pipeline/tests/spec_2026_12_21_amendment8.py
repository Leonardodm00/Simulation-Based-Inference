#!/usr/bin/env python3
"""Independent tests of commit 0646e1b, written from the specifications only:
specs/LINDDUP_WINDOW_TEST.md amendment 8 (2026-12-21; sec. 4's keys
dataset_tag, recordings_map_root, manifest_sha256_prefix "*") and
specs/LINDDUP_FIRST_LOOK.md v8 (submit_look.py --samples-only), plus the
cross-file consistency of the DUP15 DIV 35 configuration files.

    cd <checkout>
    WT_SBIX_DIR=<Sbi-extractor checkout> python3 hpc/pipeline/tests/spec_2026_12_21_amendment8.py

"Unchanged by default" is checked against the parent commit 7ab4f49: its
wt_common, wt_bank and submit_look are read with `git show` (read-only) and
executed as modules beside the new ones, on the same fixtures.

Reuses the fixtures of test_smoke_wt_bank.py (the synthetic cohort, the
fakes of W1/W2) and test_smoke_look_submit.py (the recorded fixture).
Prints one line per test and a summary line; exit 1 on a failure.

Pure ASCII, LF only. Written by the independent integration tester.
"""

import contextlib
import csv
import io
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import traceback
import types
import unittest

import numpy as np
from numpy.testing import assert_array_equal

HERE = os.path.dirname(os.path.abspath(__file__))
CHECKOUT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
WT_DIR = os.path.join(CHECKOUT, "hpc", "pipeline", "projects", "linddup", "window_test")
LOOK_DIR = os.path.join(CHECKOUT, "hpc", "pipeline", "projects", "linddup", "first_look")
DUP = os.path.join(CHECKOUT, "hpc", "pipeline", "projects", "dup15div35")
COHORT_CFG = os.path.join(CHECKOUT, "hpc", "dsn", "hpc", "Config",
                          "config_dup15div35_cohort.davinci.json")
PARENT = "7ab4f49"
for _p in (HERE, WT_DIR, LOOK_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import test_smoke_wt_bank as TB  # noqa: E402  (its fixtures; needs WT_SBIX_DIR)
import wt_common as WC  # noqa: E402
import wt_bank as WB  # noqa: E402
import latent_bank as LB  # noqa: E402

_TMP = []


def _tmp():
    d = tempfile.mkdtemp(prefix="spec_am8_")
    _TMP.append(d)
    return d


def _git_show(rel):
    return subprocess.run(["git", "-C", CHECKOUT, "show", "%s:%s" % (PARENT, rel)],
                          check=True, capture_output=True, text=True).stdout


def _old_module(name, rel, swap=None):
    """The parent commit's version of a module, executed with __file__ set to
    the real path (so its HERE-relative imports resolve); `swap` maps module
    names to stand-ins in sys.modules while it is imported."""
    mod = types.ModuleType(name)
    mod.__file__ = os.path.join(CHECKOUT, rel)
    saved = {}
    for k, v in (swap or {}).items():
        saved[k] = sys.modules.get(k)
        sys.modules[k] = v
    try:
        exec(compile(_git_show(rel), mod.__file__, "exec"), mod.__dict__)
    finally:
        for k, v in saved.items():
            if v is None:
                sys.modules.pop(k, None)
            else:
                sys.modules[k] = v
    return mod


def _wt_cfg(c, tag, drop=(), **over):
    """A window-test config on the smoke fixture, written to a file; keys in
    `drop` are removed (to test 'absent')."""
    cfg = dict(c["cfg"])
    cfg["out_root"] = os.path.join(c["root"], "am8_out_" + tag)
    cfg.update(over)
    for k in drop:
        cfg.pop(k, None)
    path = os.path.join(c["root"], "am8_wt_%s.json" % tag)
    with open(path, "w") as fh:
        json.dump(cfg, fh)
    return path


def _refused(fn, *words):
    try:
        fn()
    except WC.WtRefuse as exc:
        for w in words:
            assert w in str(exc), "refusal %r lacks %r" % (str(exc), w)
        return str(exc)
    raise AssertionError("no refusal (wanted %r)" % (words,))


def _quiet(*_a):
    return None


def _tree(root):
    """Every file under root, relative, sorted."""
    out = []
    for dp, dn, fn in os.walk(root):
        for f in fn + [d for d in dn if os.path.islink(os.path.join(dp, d))]:
            out.append(os.path.relpath(os.path.join(dp, f), root))
    return sorted(out)


# ================================================== amendment 8: wt_common

def test_defaults_when_absent():
    """Sec. 4 / amendment 8: absent keys = LindDUP's names."""
    c = TB.ctx()
    for k in ("dataset_tag", "recordings_map_root"):
        assert k not in c["cfg"], "the smoke fixture already sets %s" % k
    wt = WC.load(_wt_cfg(c, "def", drop=("dataset_tag", "recordings_map_root")))
    assert wt["dataset_tag"] == "linddup", wt["dataset_tag"]
    assert wt["recordings_map_root"] == "extracted_v2", wt["recordings_map_root"]
    assert WC.DEFAULT_DATASET_TAG == "linddup" and WC.DEFAULT_MAP_ROOT == "extracted_v2"
    assert WC.MANIFEST_ANY == "*"
    r = wt["out_root"]
    for v in wt["variants"]:
        vp = WC.variant_paths(wt, v)
        assert vp["real_shard"] == os.path.join(r, "banks", v, "linddup_real", "shard_0000.npz")
        assert vp["sim_link"] == os.path.join(r, "banks", v, "linddup_sim")
        assert vp["pipeline_config"] == os.path.join(r, "configs", v, "linddup.json")
        assert vp["look_config"] == os.path.join(r, "configs", v, "look_config.json")
    # variant_paths on a dict that never went through load (no key at all)
    raw = {"out_root": "/x"}
    assert WC.variant_paths(raw, "N")["sim_link"] == "/x/banks/N/linddup_sim"


def test_load_unchanged_vs_parent():
    """The parent's wt_common.load and the new one give the same dict on the
    shipped LindDUP wt_config.json, except the two new keys."""
    old = _old_module("wt_common_old", "hpc/pipeline/projects/linddup/window_test/wt_common.py")
    p = os.path.join(WT_DIR, "wt_config.json")
    a, b = old.load(p), WC.load(p)
    extra = set(b) - set(a)
    assert extra == {"dataset_tag", "recordings_map_root"}, extra
    for k in a:
        assert a[k] == b[k], (k, a[k], b[k])
    assert b["dataset_tag"] == "linddup" and b["recordings_map_root"] == "extracted_v2"
    for v in b["variants"]:
        assert old.variant_paths(a, v) == WC.variant_paths(b, v), v


def test_invalid_names_refused():
    """Each name is letters, digits and _ only (WtRefuse otherwise)."""
    c = TB.ctx()
    bads = ("a/b", "", "x y", "a-b", "a.b", "..", "tag\n", 5, None, ["x"], True)
    for k in ("dataset_tag", "recordings_map_root"):
        for bad in bads:
            _refused(lambda: WC.load(_wt_cfg(c, "bad", **{k: bad})), k)
        for good in ("linddupn", "extracted_dup15div35", "A_1", "_x", "X9"):
            wt = WC.load(_wt_cfg(c, "good", **{k: good}))
            assert wt[k] == good


def test_explicit_defaults_equal_absent():
    """Giving LindDUP's values explicitly builds what the absent keys build."""
    c = TB.ctx()
    with TB.fakes():
        wa = WC.load(_wt_cfg(c, "abs", drop=("dataset_tag", "recordings_map_root")))
        ra = WB.build(wa, log=_quiet)
        we = WC.load(_wt_cfg(c, "exp", dataset_tag="linddup",
                             recordings_map_root="extracted_v2"))
        re_ = WB.build(we, log=_quiet)
    assert _tree(wa["out_root"]) == _tree(we["out_root"])
    for v in wa["variants"]:
        a, _ = LB.read_shard(WC.variant_paths(wa, v)["real_shard"])
        e, _ = LB.read_shard(WC.variant_paths(we, v)["real_shard"])
        assert set(a) == set(e)
        for k in a:
            assert_array_equal(a[k], e[k])
    for k in ("n_rows", "n_wells", "per_class", "per_well", "manifest_sha256", "W", "dt"):
        assert ra[k] == re_[k], k


def test_build_unchanged_vs_parent():
    """With the three keys at LindDUP's (absent, pinned prefix), the new
    build writes what the parent's build writes: the same files, the same
    arrays, the same CSVs, the same configs, the same report (paths and
    times aside)."""
    c = TB.ctx()
    old_wc = _old_module("wt_common_old2", "hpc/pipeline/projects/linddup/window_test/wt_common.py")
    old_wb = _old_module("wt_bank_old", "hpc/pipeline/projects/linddup/window_test/wt_bank.py",
                         swap={"wt_common": old_wc})
    p_old = _wt_cfg(c, "parent", drop=("dataset_tag", "recordings_map_root"))
    p_new = _wt_cfg(c, "child", drop=("dataset_tag", "recordings_map_root"))
    with TB.fakes():
        wo = old_wc.load(p_old)
        ro = old_wb.build(wo, log=_quiet)
        wn = WC.load(p_new)
        rn = WB.build(wn, log=_quiet)
    to, tn = _tree(wo["out_root"]), _tree(wn["out_root"])
    assert to == tn, (to, tn)
    for v in wo["variants"]:
        a, sa = LB.read_shard(old_wc.variant_paths(wo, v)["real_shard"])
        b, sb = LB.read_shard(WC.variant_paths(wn, v)["real_shard"])
        for k in a:
            assert_array_equal(a[k], b[k])
        assert sa["contract_digest"] == sb["contract_digest"], v
        assert os.path.realpath(old_wc.variant_paths(wo, v)["sim_link"]) == \
            os.path.realpath(WC.variant_paths(wn, v)["sim_link"])
    for name in ("patches.csv", "windows.csv"):
        assert open(os.path.join(wo["out_root"], name)).read() == \
            open(os.path.join(wn["out_root"], name)).read(), name
    for rel in to:
        if rel.startswith("configs") and rel.endswith(".json"):
            ja = json.load(open(os.path.join(wo["out_root"], rel)))
            jb = json.load(open(os.path.join(wn["out_root"], rel)))
            sa_ = json.dumps(ja, sort_keys=True).replace(wo["out_root"], "<R>")
            sb_ = json.dumps(jb, sort_keys=True).replace(wn["out_root"], "<R>")
            assert sa_ == sb_, rel

    def norm(r, root):
        s = json.dumps({k: v for k, v in r.items() if k != "built"}, sort_keys=True)
        return s.replace(root, "<R>")
    assert norm(ro, wo["out_root"]) == norm(rn, wn["out_root"])


def test_other_dataset_end_to_end():
    """A non-default dataset_tag and recordings_map_root, manifest '*': the
    bank folders <tag>_real / <tag>_sim and the project file <tag>.json of
    every variant; the map keys under the new root; the digest still in
    bank_report.json and the sidecar; the numbers equal LindDUP-named ones."""
    c = TB.ctx()
    tag, mroot = "dup15div35x", "extracted_new"
    os.makedirs(os.path.join(c["banks_base"], tag + "_sim"), exist_ok=True)
    text = open(c["cfg"]["recordings_map"]).read()
    new_map = os.path.join(c["root"], "am8_map_new.csv")
    with open(new_map, "w") as fh:
        fh.write(text.replace("extracted_v2/", mroot + "/"))
    with TB.fakes():
        wt = WC.load(_wt_cfg(c, "other", dataset_tag=tag, recordings_map_root=mroot,
                             recordings_map=new_map, manifest_sha256_prefix="*"))
        rep = WB.build(wt, log=_quiet)
        w0 = WC.load(_wt_cfg(c, "other_ref"))
        rep0 = WB.build(w0, log=_quiet)
    files = _tree(wt["out_root"])
    assert not any("linddup" in f for f in files), [f for f in files if "linddup" in f]
    for v in wt["variants"]:
        vp = WC.variant_paths(wt, v)
        assert vp["real_shard"].endswith(os.path.join(v, tag + "_real", "shard_0000.npz"))
        assert os.path.isfile(vp["real_shard"])
        assert os.path.islink(vp["sim_link"]) and os.path.basename(vp["sim_link"]) == tag + "_sim"
        assert os.path.realpath(vp["sim_link"]) == \
            os.path.realpath(os.path.join(c["banks_base"], tag + "_sim"))
        if v in wt["look_variants"]:
            assert vp["pipeline_config"].endswith(os.path.join(v, tag + ".json"))
            pc = json.load(open(vp["pipeline_config"]))
            assert pc["paths"]["banks_root"] == vp["banks_root"]
            lc = json.load(open(vp["look_config"]))
            assert lc["out_root"] == vp["look_root"]
        a, side = LB.read_shard(vp["real_shard"])
        b, _ = LB.read_shard(WC.variant_paths(w0, v)["real_shard"])
        for k in a:
            assert_array_equal(a[k], b[k])
        sj = json.dumps(side, default=str)
        assert c["digest"] in sj, "the manifest digest is not in the sidecar"
    rj = json.load(open(WC.out_paths(wt)["report"]))
    assert rj["manifest_sha256"] == c["digest"] == rep["manifest_sha256"]
    assert rep["n_rows"] == rep0["n_rows"] and rep["per_class"] == rep0["per_class"]


def test_manifest_any_vs_pinned():
    """'*' pins no manifest; a wrong pinned prefix is refused before anything
    is written; '*' is not a glob (a '*'-led prefix is a prefix)."""
    c = TB.ctx()
    d = c["digest"]
    with TB.fakes():
        for tag, pref in (("star", "*"), ("full", d), ("short", d[:4])):
            wt = WC.load(_wt_cfg(c, "m_" + tag, manifest_sha256_prefix=pref))
            WB.build(wt, log=_quiet)
        wrong = ("0" if d[0] != "0" else "1") + d[1:16]
        for tag, pref in (("wrong", wrong), ("starpref", "*" + d[:4]), ("stars", "**"),
                          ("upper", d[:16].upper() if d[:16] != d[:16].upper() else "Z")):
            wt = WC.load(_wt_cfg(c, "m_" + tag, manifest_sha256_prefix=pref))
            _refused(lambda: WB.build(wt, log=_quiet), "the configuration expects")
            assert not os.path.exists(wt["out_root"]), "a refused build wrote %s" % wt["out_root"]


def test_map_root_mismatch_refused():
    """recordings_map_root names the first component of the keys: LindDUP's
    map under another root has no row."""
    c = TB.ctx()
    with TB.fakes():
        wt = WC.load(_wt_cfg(c, "mroot", recordings_map_root="nosuchroot"))
        _refused(lambda: WB.build(wt, log=_quiet), "no row for", "nosuchroot/")
        assert not os.path.exists(wt["out_root"])


def test_missing_tag_sim_refused():
    """<banks_root>/<tag>_sim must exist."""
    c = TB.ctx()
    with TB.fakes():
        wt = WC.load(_wt_cfg(c, "nosim", dataset_tag="nosimbank"))
        _refused(lambda: WB.build(wt, log=_quiet), "nosimbank_sim")
        assert not os.path.exists(wt["out_root"])


def test_tag_vs_base_dataset():
    """Amendment 8: dataset_tag 'is the `dataset` of the base pipeline config'.
    Observation only (the spec states no refusal): a tag that differs from the
    base's `dataset` is built without a word, and the view the evaluation
    reads (<banks_root>/<dataset>_real) then does not exist."""
    c = TB.ctx()
    assert "dataset" not in c["base"], "the fixture's base has a dataset key"
    os.makedirs(os.path.join(c["banks_base"], "othertag_sim"), exist_ok=True)
    base = dict(c["base"], dataset="linddup")
    bp = os.path.join(c["root"], "am8_base_ds.json")
    json.dump(base, open(bp, "w"))
    with TB.fakes():
        wt = WC.load(_wt_cfg(c, "tagds", dataset_tag="othertag", base_pipeline_config=bp))
        try:
            WB.build(wt, log=_quiet)
            accepted = True
        except WC.WtRefuse:
            accepted = False
    if accepted:
        vp = WC.variant_paths(wt, wt["look_variants"][0])
        pc = json.load(open(vp["pipeline_config"]))
        view_real = os.path.join(pc["paths"]["banks_root"], pc["dataset"] + "_real")
        print("    NOTE: dataset_tag 'othertag' with base dataset 'linddup' accepted; the "
              "view's real bank %s exists: %s" % (os.path.relpath(view_real, c["root"]),
                                                   os.path.isdir(view_real)))


# ================================================== first look v8: --samples-only

def _look():
    import test_smoke_look_submit as TL
    import rec_fixture
    rec_fixture.need_training_env()
    return TL


def test_samples_only_dry_run():
    TL = _look()
    F = TL._fixture()
    for n in (1, 3):
        root = os.path.join(_tmp(), "o")
        rc, out = TL._run(TL._args(F, TL._look_cfg(root, n_shards=n)) +
                          ["--samples-only", "--dry-run"])
        assert rc == 0, out
        assert ("LOOK DRY RUN: %d job(s) would be submitted" % n) in out, out
        assert out.count("look_sample.py") == n and "look_finish.py" not in out, out
        assert "lk_finish" not in out and "--control-cls" not in out, out
        assert "depend=" not in out, out
        for k in range(n):
            assert "--shard %d" % k in out
        assert not os.path.exists(root), "a dry run wrote %s" % root


def test_samples_only_exclusions():
    """A third choice beside --inspect and --control-cls (mutually exclusive);
    --samples-only --hier is exit 2; none of the three is exit 2."""
    TL = _look()
    F = TL._fixture()
    root = os.path.join(_tmp(), "o")
    look = TL._look_cfg(root)
    for extra in (["--samples-only", "--control-cls", "0"],
                  ["--samples-only", "--inspect"],
                  ["--samples-only", "--hier", "--dry-run"],
                  ["--samples-only", "--hier"],
                  ["--dry-run"], []):
        rc, out = TL._run(TL._args(F, look) + extra)
        assert rc == 2, (extra, rc, out)
    assert not os.path.exists(root)


def test_samples_only_refusals():
    """Refusals as the plain submit: an empty shard; existing samples without
    --force (accepted with it)."""
    TL = _look()
    import look_common as LC
    F = TL._fixture()
    root = os.path.join(_tmp(), "o")
    rc, out = TL._run(TL._args(F, TL._look_cfg(root, n_shards=13)) + ["--samples-only", "--dry-run"])
    assert rc == 3 and "no well" in out, out
    look = TL._look_cfg(root)
    _npz, js = LC.sample_paths(LC.load(look), 0)
    os.makedirs(os.path.dirname(js), exist_ok=True)
    open(js, "w").write("{}")
    rc, out = TL._run(TL._args(F, look) + ["--samples-only", "--dry-run"])
    assert rc == 3 and "already sampled" in out, out
    rc, out = TL._run(TL._args(F, look) + ["--samples-only", "--dry-run", "--force"])
    assert rc == 0 and "LOOK DRY RUN: 2 job(s)" in out, out


def test_samples_only_needs_no_finisher():
    """No finish job: the finisher need not exist for --samples-only, and is
    still required by --control-cls."""
    TL = _look()
    import submit_look as SL
    F = TL._fixture()
    old = SL.FINISHER
    SL.FINISHER = os.path.join(_tmp(), "no_finisher.py")
    try:
        rc, out = TL._run(TL._args(F, TL._look_cfg(os.path.join(_tmp(), "o"))) +
                          ["--samples-only", "--dry-run"])
        assert rc == 0, out
        rc, out = TL._run(TL._args(F, TL._look_cfg(os.path.join(_tmp(), "o"))) +
                          ["--control-cls", "0", "--dry-run"])
        assert rc == 3 and "missing in this checkout" in out, out
    finally:
        SL.FINISHER = old


def _fake_qsub(d):
    qsub = os.path.join(d, "qsub")
    record = os.path.join(d, "qsub_calls.txt")
    with open(qsub, "w") as fh:
        fh.write("#!/bin/bash\necho \"$@\" >> %s\nn=$(wc -l < %s)\necho \"100$n.pbsserver\"\n"
                 % (record, record))
    os.chmod(qsub, os.stat(qsub).st_mode | stat.S_IEXEC)
    return qsub, record


def test_samples_only_submit():
    TL = _look()
    import pbs
    F = TL._fixture()
    d = _tmp()
    root = os.path.join(d, "o")
    qsub, record = _fake_qsub(d)
    old = pbs.QSUB
    pbs.QSUB = qsub
    try:
        rc, out = TL._run(TL._args(F, TL._look_cfg(root, n_shards=3)) + ["--samples-only"])
    finally:
        pbs.QSUB = old
    assert rc == 0 and "LOOK SUBMIT OK: 3 job(s) submitted" in out, out
    calls = open(record).read().splitlines()
    assert len(calls) == 3 and not any("depend" in x for x in calls), calls
    sub = json.load(open(os.path.join(root, "jobs", "submitted.json")))
    assert sub["samples_only"] is True and sub["control_cls"] is None, sub
    assert sub["n"] == 3 and len(sub["sample_jobs"]) == 3, sub
    assert not os.path.exists(os.path.join(root, "jobs", "lk_finish.argv"))


def _run_mod(mod, argv):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = mod.main(argv)
    return rc, buf.getvalue()


def test_control_cls_unchanged_vs_parent():
    """--control-cls: the parent's submit_look and the new one print the same
    dry run, submit the same qsub lines and argv files; submitted.json differs
    only by the new samples_only key (false)."""
    TL = _look()
    import pbs
    old = _old_module("submit_look_old", "hpc/pipeline/projects/linddup/first_look/submit_look.py")
    import submit_look as SL
    F = TL._fixture()
    look = TL._look_cfg(os.path.join(_tmp(), "o"))
    ra, oa = _run_mod(old, TL._args(F, look) + ["--control-cls", "0", "--dry-run"])
    rb, ob = _run_mod(SL, TL._args(F, look) + ["--control-cls", "0", "--dry-run"])
    assert ra == rb == 0 and oa == ob, (oa, ob)
    for bad in (["--control-cls", "7", "--dry-run"], []):
        ra, oa = _run_mod(old, TL._args(F, look) + bad)
        rb, ob = _run_mod(SL, TL._args(F, look) + bad)
        assert ra == rb and (bad == [] or oa == ob), (bad, ra, rb, oa, ob)
    subs, argvs, calls = [], [], []
    for mod in (old, SL):
        d = _tmp()
        root = os.path.join(d, "o")
        lk = TL._look_cfg(root)
        qsub, record = _fake_qsub(d)
        keep = pbs.QSUB
        pbs.QSUB = qsub
        try:
            rc, out = _run_mod(mod, TL._args(F, lk) + ["--control-cls", "1"])
        finally:
            pbs.QSUB = keep
        assert rc == 0, out

        def norm(s):
            return s.replace(lk, "<LOOK>").replace(root, "<R>").replace(d, "<D>")
        jd = os.path.join(root, "jobs")
        subs.append(json.load(open(os.path.join(jd, "submitted.json"))))
        argvs.append({f: norm(open(os.path.join(jd, f)).read()) for f in sorted(os.listdir(jd))
                      if f.endswith(".argv")})
        calls.append([norm(x) for x in open(record).read().splitlines()])
    a_argv, b_argv = argvs
    assert sorted(a_argv) == sorted(b_argv) == ["lk_finish.argv", "lk_s0.argv", "lk_s1.argv"]
    assert a_argv == b_argv, (a_argv, b_argv)
    assert calls[0] == calls[1], calls
    extra = set(subs[1]) - set(subs[0])
    assert extra == {"samples_only"} and subs[1]["samples_only"] is False, subs
    assert all(subs[0][k] == subs[1][k] for k in subs[0]), subs


# ================================================== the DUP15 DIV 35 files

def test_dup15_configs_load():
    """The four new JSON files load with their loaders."""
    for p in (os.path.join(CHECKOUT, "hpc", "pipeline"),
              os.path.join(CHECKOUT, "hpc", "pipeline", "evaluation")):
        if p not in sys.path:
            sys.path.insert(0, p)
    import config as C
    import ev_rec_config as EV
    import look_common as LC
    base = C.load_config(os.path.join(DUP, "dup15div35_base.json"))
    ev = EV.load(os.path.join(DUP, "dup15div35_rec_eval.json"))
    look = LC.load(os.path.join(DUP, "dup15div35_look.json"))
    wt = WC.load(os.path.join(DUP, "dup15div35_regions.json"))
    # the cross-file agreements the files themselves state
    assert wt["dataset_tag"] == base.data["dataset"], (wt["dataset_tag"], base.data["dataset"])
    assert look["out_root"] == os.path.join(wt["out_root"], "looks", "N")
    assert look["n_shards"] == wt["look_n_shards"]
    assert wt["eval_sim_npz"] == look["hier"]["eval_sim_npz"]
    assert wt["eval_sim_npz"].startswith(ev.out_root + os.sep)
    assert os.path.normpath(wt["base_pipeline_config"]) == os.path.join(DUP, "dup15div35_base.json")
    cc = json.load(open(COHORT_CFG))["cohort"]
    assert base.data["real"]["extract_root"] == cc["extract_root"]
    assert os.path.basename(base.data["real"]["cohort_config"]) == os.path.basename(COHORT_CFG)
    assert base.data["real"]["cohort_config"].startswith(base.data["paths"]["sbi_dir"] + "/")
    assert os.path.basename(cc["extract_root"]) == wt["recordings_map_root"]
    for roots in cc["class_roots"].values():
        for r in roots:
            assert r.startswith(wt["raw_root"] + "/"), r
    rmap = WB.read_recordings_map(wt["recordings_map"])
    for key, (raw_rel, _n) in rmap.items():
        parts = key.split("/")
        assert parts[0] == wt["recordings_map_root"] and parts[1] in cc["class_names"], key


def _cohort_wells(tmp):
    """The wells the extraction would list from the cohort config, on a stand-in
    tree of the raw folders: those of the recordings map plus 1481/ptrain_A1,
    which is on disk (D-302/D-303, the user's paste)."""
    sys.path.insert(0, os.environ["WT_SBIX_DIR"])
    os.environ.setdefault("SBI_HPC_DIR", os.path.join(CHECKOUT, "hpc"))
    import cohort_config as CC
    wt = WC.load(os.path.join(DUP, "dup15div35_regions.json"))
    rmap = WB.read_recordings_map(wt["recordings_map"])
    rels = sorted({raw for raw, _n in rmap.values()} | {"Batch2/1481/ptrain_A1"})
    for rel in rels:
        os.makedirs(os.path.join(tmp, rel))
    data = json.load(open(COHORT_CFG))
    for k, roots in data["cohort"]["class_roots"].items():
        data["cohort"]["class_roots"][k] = [r.replace(wt["raw_root"], tmp) for r in roots]
    p = os.path.join(tmp, "cohort.json")
    json.dump(data, open(p, "w"))
    co = CC.load_cohort(p)
    keys = []
    for ci in range(co.n_classes()):
        cname = co.name_of_class(ci)
        for root in co.class_roots[str(ci)]:
            for well in CC.find_wells(root, co.well_glob, exclude=co.exclude_wells) or []:
                rel = CC.expand(co.extract_layout, ci, cname, CC.root_name_for(root), well)
                keys.append(wt["recordings_map_root"] + "/" + rel)
    return sorted(keys), sorted(rmap)


def test_dup15_cohort_matches_map():
    """D-303 (2): 1481/ptrain_A1 left out, 21 wells. The wells the cohort
    config makes the extraction list must be the 21 rows of the recordings
    map: wt_bank refuses a manifest well without a row (the base's
    cohort_map is null, so every manifest well is included)."""
    keys, mkeys = _cohort_wells(_tmp())
    extra = sorted(set(keys) - set(mkeys))
    missing = sorted(set(mkeys) - set(keys))
    assert not missing, missing
    assert not extra, ("the cohort config lists well(s) the recordings map has no row for "
                       "(wt_bank would refuse: 'no row for ...'): %s" % extra)


# ================================================== ASCII / LF

def test_ascii_lf():
    files = subprocess.run(["git", "-C", CHECKOUT, "diff", "--name-only", PARENT, "0646e1b"],
                           check=True, capture_output=True, text=True).stdout.split()
    files.append(os.path.relpath(os.path.abspath(__file__), CHECKOUT))
    bad = []
    for f in files:
        b = open(os.path.join(CHECKOUT, f), "rb").read()
        if any(x > 127 for x in b) or b"\r" in b or (b and not b.endswith(b"\n")):
            bad.append(f)
    assert not bad, bad


TESTS = [test_defaults_when_absent, test_load_unchanged_vs_parent, test_invalid_names_refused,
         test_explicit_defaults_equal_absent, test_build_unchanged_vs_parent,
         test_other_dataset_end_to_end, test_manifest_any_vs_pinned,
         test_map_root_mismatch_refused, test_missing_tag_sim_refused, test_tag_vs_base_dataset,
         test_samples_only_dry_run, test_samples_only_exclusions, test_samples_only_refusals,
         test_samples_only_needs_no_finisher, test_samples_only_submit,
         test_control_cls_unchanged_vs_parent, test_dup15_configs_load,
         test_dup15_cohort_matches_map, test_ascii_lf]


def main():
    rows, fails = [], []
    for t in TESTS:
        try:
            t()
            rows.append((t.__name__, "PASS"))
        except unittest.SkipTest as exc:
            rows.append((t.__name__, "SKIP (%s)" % exc))
        except Exception:
            rows.append((t.__name__, "FAIL"))
            fails.append((t.__name__, traceback.format_exc()))
    for name, res in rows:
        print("%-40s %s" % (name, res))
    for name, tb in fails:
        print("\n--- %s\n%s" % (name, tb))
    n_pass = sum(1 for _n, r in rows if r == "PASS")
    print("%s: -- %d pass, %d fail, %d skip" % (os.path.basename(__file__), n_pass, len(fails),
                                               len(rows) - n_pass - len(fails)))
    return 1 if fails else 0


if __name__ == "__main__":
    try:
        rc = main()
    finally:
        for _d in _TMP:
            shutil.rmtree(_d, ignore_errors=True)
        TB.cleanup()
    sys.exit(rc)
