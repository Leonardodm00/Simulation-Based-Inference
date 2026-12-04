"""Spec-derived tests of block L0 of specs/LINDDUP_FIRST_LOOK.md:
look_common (load, shard_of_wells, paths, sample_paths, the atomic writers),
look_config.json against sec. 4's table, the launcher submit_look.py
(--inspect, --dry-run, the refusals) and look_finish.py (exit codes).
Written by the independent integration tester from the spec.

    REC_FIXTURE=<dir> python3 -m pytest tests/spec/test_spec_blockL0_common.py -q

The launcher's checks need the recorded fixture (REC_FIXTURE); without it
they are skipped.

Pure ASCII, LF only.
"""

import copy
import json
import os
import re

import numpy as np
import numpy.testing as npt
import pytest

import _look_spec_helpers as H

H.look_import_path()
import look_common as LC  # noqa: E402  (the code under test)

FIX = os.environ.get("REC_FIXTURE", "").strip()
need_fixture = pytest.mark.skipif(not (FIX and os.path.isfile(os.path.join(FIX, "synth.json"))),
                                  reason="REC_FIXTURE not given")


def _cfg_paths():
    return os.path.join(FIX, "synth_rec.json"), os.path.join(FIX, "rec_eval.json")


# ---------------------------------------------------------------- load

def test_committed_config_matches_spec_table():
    """Sec. 4's table, value by value, against the committed
    look_config.json."""
    d = LC.load(os.path.join(H.LOOK_DIR, "look_config.json"))
    want = {"ensemble": "A1:A1", "bank": None,
            "out_root": "/davinci-1/home/ldellamea/runs/linddup/first_look", "seed": 5252,
            "n_post": 1000, "batch_rows": 64, "candidates_per_window": 100, "oracle_rows": 256,
            "sim_ref_max_rows": 1000, "sim_ref_rows_per_network": 3, "n_shards": 5}
    for k, v in want.items():
        assert d[k] == v, (k, d[k], v)
    assert d["ann"]["n_iter_files"] == 24
    assert d["ann"]["campaign_root"].endswith("LindaColloDUP/campaign_lcdup15_rho1300_neur_n01")
    assert d["jobs"]["queue"] == "intel"
    assert (d["jobs"]["sample"]["ncpus"], d["jobs"]["sample"]["mem"],
            d["jobs"]["sample"]["walltime"]) == (48, "96gb", "06:00:00")
    assert (d["jobs"]["finish"]["ncpus"], d["jobs"]["finish"]["mem"],
            d["jobs"]["finish"]["walltime"]) == (4, "32gb", "02:00:00")
    assert d["n_post"] % 10 == 0                          # a multiple of M = 10
    # spec sec. 4: oracle_tol 0.002 nats (D-251's evaluation's)
    assert d["oracle_tol"] == 0.002, "oracle_tol %r, the spec's table 0.002" % d["oracle_tol"]


def _write(tmp, d):
    return H.write_json(os.path.join(str(tmp), "lc.json"), d)


KEYS = ("ensemble", "bank", "out_root", "seed", "n_post", "batch_rows", "candidates_per_window",
        "oracle_rows", "oracle_tol", "sim_ref_max_rows", "sim_ref_rows_per_network", "n_shards",
        "ann", "jobs")


def test_load_returns_every_key(tmp_path):
    d = H.look_config_dict(str(tmp_path / "out"))
    got = LC.load(_write(tmp_path, d))
    for k in KEYS:
        assert got[k] == d[k], k


@pytest.mark.parametrize("key", KEYS)
def test_load_refuses_missing_key(tmp_path, key):
    d = H.look_config_dict(str(tmp_path / "out"))
    del d[key]
    with pytest.raises(LC.LookRefuse):
        LC.load(_write(tmp_path, d))


@pytest.mark.parametrize("key,value", [
    ("ensemble", 3), ("bank", 5), ("out_root", 7), ("seed", "1"), ("seed", 1.5),
    ("n_post", "20"), ("n_post", True), ("batch_rows", 2.0), ("candidates_per_window", None),
    ("oracle_rows", "8"), ("oracle_tol", "0.01"), ("oracle_tol", None),
    ("sim_ref_max_rows", 1.5), ("sim_ref_rows_per_network", "3"), ("n_shards", True),
    ("n_shards", 2.0), ("ann", "x"), ("jobs", [])])
def test_load_refuses_wrong_type(tmp_path, key, value):
    d = H.look_config_dict(str(tmp_path / "out"))
    d[key] = value
    with pytest.raises(LC.LookRefuse):
        LC.load(_write(tmp_path, d))


@pytest.mark.parametrize("edit", ["ann.n_iter_files", "ann.campaign_root", "jobs.sample",
                                  "jobs.finish", "jobs.sample.ncpus"])
def test_load_refuses_nested(tmp_path, edit):
    d = H.look_config_dict(str(tmp_path / "out"))
    if edit == "ann.n_iter_files":
        d["ann"]["n_iter_files"] = "24"
    elif edit == "ann.campaign_root":
        del d["ann"]["campaign_root"]
    elif edit == "jobs.sample":
        del d["jobs"]["sample"]
    elif edit == "jobs.finish":
        d["jobs"]["finish"] = "x"
    else:
        d["jobs"]["sample"]["ncpus"] = "48"
    with pytest.raises(LC.LookRefuse):
        LC.load(_write(tmp_path, d))


def test_load_refuses_nan_tol(tmp_path):
    """NaN must not slip past a comparison-based check."""
    p = os.path.join(str(tmp_path), "lc.json")
    d = H.look_config_dict(str(tmp_path / "out"))
    txt = json.dumps(d).replace('"oracle_tol": 0.01', '"oracle_tol": NaN')
    open(p, "w").write(txt)
    with pytest.raises(LC.LookRefuse):
        LC.load(p)


# ---------------------------------------------------------------- shard_of_wells

def test_shard_of_wells_brute_force():
    rng = np.random.default_rng(4)
    for trial in range(200):
        wells = rng.integers(-5, 40, size=int(rng.integers(1, 60)))       # unsorted, repeated
        n_sh = int(rng.integers(1, 7))
        got = LC.shard_of_wells(wells.tolist(), n_sh)
        want = H.shard_of(wells, n_sh)
        assert got == want, trial
        assert all(isinstance(k, int) and isinstance(v, int) for k, v in got.items())


# ---------------------------------------------------------------- paths and writers

def test_paths_and_sample_paths(tmp_path):
    cfg = {"out_root": str(tmp_path / "root")}
    P = LC.paths(cfg)
    assert P == dict((k, os.path.join(cfg["out_root"], k))
                     for k in ("samples", "ann", "figures", "jobs"))
    assert LC.sample_paths(cfg, 3) == (os.path.join(P["samples"], "look_sample_s3.npz"),
                                       os.path.join(P["samples"], "look_sample_s3.json"))


def test_atomic_writers(tmp_path):
    pj = str(tmp_path / "a" / "x.json")
    LC.write_json_atomic(pj, {"b": [1, 2.5], "a": "s"})
    assert json.load(open(pj)) == {"b": [1, 2.5], "a": "s"}
    raw = open(pj, "rb").read()
    assert raw.isascii() and b"\r" not in raw
    pz = str(tmp_path / "b" / "y.npz")
    arrs = {"i": np.arange(5, dtype=np.int64), "f": np.ones((2, 3), dtype=np.float32),
            "b": np.array([True, False])}
    LC.write_npz_atomic(pz, arrs)
    with np.load(pz) as z:
        for k, v in arrs.items():
            npt.assert_array_equal(z[k], v)
            assert z[k].dtype == v.dtype
    left = [f for d in (tmp_path / "a", tmp_path / "b") for f in os.listdir(d) if "tmp" in f]
    assert left == []


# ---------------------------------------------------------------- the launcher

def _launcher(argv):
    return H.run_cli("submit_look.py", argv)


def _bank_ids():
    z = np.load(os.path.join(FIX, "banks_root", "synth_real", "shard_0000.npz"))
    return dict((k, z[k]) for k in ("cls", "well", "batch", "donor", "contaminated"))


@need_fixture
def test_inspect_reports_per_class(tmp_path):
    cfg, ecfg = _cfg_paths()
    look = _write(tmp_path, H.look_config_dict(str(tmp_path / "out")))
    rc, out, err = _launcher(["--config", cfg, "--eval-config", ecfg, "--look-config", look,
                              "--inspect"])
    assert rc == 0, out + err
    assert out.rstrip().splitlines()[-1] == "LOOK INSPECT OK"
    b = _bank_ids()
    for c in np.unique(b["cls"]):
        s = b["cls"] == c
        ln = [x for x in out.splitlines() if re.match(r"\s*cls %d\b" % c, x)]
        assert len(ln) == 1, out
        ln = ln[0]
        assert "%d well" % np.unique(b["well"][s]).size in ln
        assert "%d window" % s.sum() in ln
        assert "%d contaminated" % b["contaminated"][s].sum() in ln
        assert str(np.unique(b["batch"][s]).tolist()) in ln
        assert str(np.unique(b["donor"][s]).tolist()) in ln
    assert "sidecar keys" in out
    of = H.shard_of(b["well"], 2)
    for k in range(2):
        wk = sorted(w for w, s in of.items() if s == k)
        assert str(wk) in out, (k, wk)
    assert H.tree_files(str(tmp_path / "out")) == []          # reads only


@need_fixture
def test_dry_run_writes_nothing(tmp_path):
    cfg, ecfg = _cfg_paths()
    look = _write(tmp_path, H.look_config_dict(str(tmp_path / "out"), n_shards=3))
    rc, out, err = _launcher(["--config", cfg, "--eval-config", ecfg, "--look-config", look,
                              "--control-cls", "0", "--dry-run"])
    assert rc == 0, out + err
    assert "LOOK DRY RUN: 4 job(s) would be submitted" in out
    fin = [ln for ln in out.splitlines() if "-N lk_finish" in ln]
    assert len(fin) == 1 and "depend=afterok:" in fin[0]
    for k in range(3):
        assert "-N lk_s%d " % k in out
    assert H.tree_files(str(tmp_path / "out")) == []


@need_fixture
def test_launcher_refusals(tmp_path):
    cfg, ecfg = _cfg_paths()
    out_root = str(tmp_path / "out")
    look = _write(tmp_path, H.look_config_dict(out_root))
    base = ["--config", cfg, "--eval-config", ecfg, "--look-config", look]
    # a control class of no window
    rc, out, _e = _launcher(base + ["--control-cls", "7", "--dry-run"])
    assert rc == 3 and "REFUSE:" in out
    # an existing shard json, without and with --force
    H.write_json(os.path.join(out_root, "samples", "look_sample_s1.json"), {})
    rc, out, _e = _launcher(base + ["--control-cls", "0", "--dry-run"])
    assert rc == 3 and "REFUSE:" in out
    rc, out, _e = _launcher(base + ["--control-cls", "0", "--dry-run", "--force"])
    assert rc == 0 and "LOOK DRY RUN: 3 job(s)" in out
    # bad arguments
    rc, _o, _e = _launcher(base)                                      # neither mode
    assert rc == 2
    rc, _o, _e = _launcher(base + ["--inspect", "--control-cls", "0"])
    assert rc == 2
    # a bank not of the ensemble
    look2 = H.write_json(str(tmp_path / "lc2.json"),
                         H.look_config_dict(out_root, bank="nope"))
    rc, out, _e = _launcher(["--config", cfg, "--eval-config", ecfg, "--look-config", look2,
                             "--inspect"])
    assert rc == 3 and "REFUSE:" in out
    # more shards than wells (12 wells)
    look3 = H.write_json(str(tmp_path / "lc3.json"),
                         H.look_config_dict(str(tmp_path / "o3"), n_shards=13))
    rc, out, _e = _launcher(["--config", cfg, "--eval-config", ecfg, "--look-config", look3,
                             "--control-cls", "0", "--dry-run"])
    assert rc == 3 and "REFUSE:" in out


# ---------------------------------------------------------------- look_finish

def _finish_setup(tmp, shard_kw=None):
    out_root = os.path.join(tmp, "out")
    camp = H.make_campaign(os.path.join(tmp, "campaign"))
    H.make_shards(out_root, n_shards=2, M=2, n_post=8, K=3, **(shard_kw or {}))
    look = H.write_json(os.path.join(tmp, "look_config.json"),
                        H.look_config_dict(out_root, camp["root"], n_post=8,
                                           candidates_per_window=3))
    return out_root, look


def _finish(look, control=H.CONTROL):
    return H.run_cli("look_finish.py", ["--config", "c.json", "--eval-config", "e.json",
                                        "--look-config", look, "--control-cls", str(control)])


def test_finish_both_ok(tmp_path):
    out_root, look = _finish_setup(str(tmp_path))
    rc, out, err = _finish(look)
    assert rc == 0, out + err
    assert "LOOK VECTORS OK" in out and "LOOK FIGURES OK" in out and "LOOK FINISH OK" in out
    assert out.index("LOOK VECTORS OK") < out.index("LOOK FIGURES OK")


def test_finish_stops_at_L2_refusal(tmp_path):
    out_root, look = _finish_setup(str(tmp_path))
    rc, out, err = _finish(look, control=9)
    assert rc == 3, out + err
    assert "LOOK FIGURES OK" not in out and "LOOK FINISH OK" not in out
    assert H.tree_files(os.path.join(out_root, "figures")) == []


def test_finish_returns_L3s_exit(tmp_path):
    def edit(k, a, js, stage):            # a z of the wrong M: read by L3 only
        if stage == "candidates" and k == 1:
            a["z"] = np.zeros((3,) + a["z"].shape[1:], dtype=np.float32)
    out_root, look = _finish_setup(str(tmp_path), shard_kw={"edit": edit})
    rc, out, err = _finish(look)
    assert rc == 3, out + err
    assert "LOOK VECTORS OK" in out and "LOOK FINISH OK" not in out


@need_fixture
def test_inspect_prints_named_sidecar_entries(tmp_path, monkeypatch, capsys):
    """--inspect prints the sidecar entries, top level and one level down,
    whose key names a class, cohort, donor, condition, label or group (the
    bank read in-process with extra sidecar entries)."""
    import submit_look as S
    orig = S.ev_rec_data.recording

    def patched(view, name):
        r = dict(orig(view, name))
        side = dict(r["sidecar"])
        side.update({"cohort_names": ["a", "b"], "Condition": "x", "zz_plain": 1,
                     "prov2": {"group_id": 7, "label_of_cls": {"0": "ctl"}, "other": 3},
                     "donor_map": {"inner_other": 1}})
        r["sidecar"] = side
        return r
    monkeypatch.setattr(S.ev_rec_data, "recording", patched)
    cfg, ecfg = _cfg_paths()
    look = _write(tmp_path, H.look_config_dict(str(tmp_path / "out")))
    rc = S.main(["--config", cfg, "--eval-config", ecfg, "--look-config", look, "--inspect"])
    out = capsys.readouterr().out
    assert rc == 0, out
    for key in ("cohort_names", "Condition", "group_id", "label_of_cls", "donor_map"):
        assert any(key in ln and ("=" in ln) for ln in out.splitlines()), (key, out)
    assert not any("other" in ln and "=" in ln and "inner_other" not in ln
                   and "donor_map" not in ln for ln in out.splitlines()), out
    assert not any("zz_plain" in ln and "=" in ln for ln in out.splitlines())


# ---------------------------------------------------------------- amendment 3 (tester 2026-12-04_1121)
#
# Spec v4 (amendment 3): oracle_tol 0.1 (D-253) in sec. 4's table; an npz is
# written through <base>.tmp.npz (sec. 5); --inspect lists each member's
# record relative to the ensemble's folder (L0). F4 of the 1036 report: the
# launcher's excepts narrowed to the evaluation's refusals.

test_committed_config_matches_spec_table = pytest.mark.skip(
    reason="obsolete after amendment 3 (spec v4): sec. 4's oracle_tol is 0.1 (D-253), not "
           "0.002; replaced by test_a3_committed_config_matches_spec_v4")(
    test_committed_config_matches_spec_table)


def test_a3_committed_config_matches_spec_v4():
    """Sec. 4's table (spec v4), value by value, against the committed
    look_config.json; oracle_tol 0.1 nats."""
    d = LC.load(os.path.join(H.LOOK_DIR, "look_config.json"))
    want = {"ensemble": "A1:A1", "bank": None,
            "out_root": "/davinci-1/home/ldellamea/runs/linddup/first_look", "seed": 5252,
            "n_post": 1000, "batch_rows": 64, "candidates_per_window": 100, "oracle_rows": 256,
            "oracle_tol": 0.1, "sim_ref_max_rows": 1000, "sim_ref_rows_per_network": 3,
            "n_shards": 5}
    for k, v in want.items():
        assert d[k] == v and type(d[k]) is type(v), (k, d[k], v)
    assert d["ann"]["n_iter_files"] == 24
    assert d["ann"]["campaign_root"].endswith("LindaColloDUP/campaign_lcdup15_rho1300_neur_n01")
    assert d["jobs"]["queue"] == "intel"
    assert (d["jobs"]["sample"]["ncpus"], d["jobs"]["sample"]["mem"],
            d["jobs"]["sample"]["walltime"]) == (48, "96gb", "06:00:00")
    assert (d["jobs"]["finish"]["ncpus"], d["jobs"]["finish"]["mem"],
            d["jobs"]["finish"]["walltime"]) == (4, "32gb", "02:00:00")
    assert d["n_post"] % 10 == 0                          # a multiple of M = 10


def test_a3_rec_eval_oracle_tol_matches():
    """Outside the listed scope but changed in the same range: the
    evaluation's linddup_rec_eval.json carries oracle_tol 0.1 too (D-253),
    so the look's oracle and D-251's evaluation use one tolerance."""
    p = os.path.join(H.REPO, "hpc", "pipeline", "projects", "linddup", "linddup_rec_eval.json")
    raw = open(p, "rb").read()
    assert raw.isascii() and b"\r" not in raw
    d = json.loads(raw.decode())
    assert d["oracle_tol"] == 0.1


def test_a3_npz_temp_name(tmp_path, monkeypatch):
    """Sec. 5 (amendment 3): an npz is written to <base>.tmp.npz and renamed;
    nothing is left; a path without .npz gets <path>.tmp.npz."""
    seen = []
    orig = np.savez

    def spy(file, *args, **kw):
        seen.append(file.name if hasattr(file, "name") else file)
        assert not os.path.exists(target[0])              # renamed only after the write
        return orig(file, *args, **kw)
    monkeypatch.setattr(LC.np, "savez", spy)
    target = [str(tmp_path / "d" / "look_sample_s0.npz")]
    LC.write_npz_atomic(target[0], {"a": np.arange(3)})
    assert seen == [str(tmp_path / "d" / "look_sample_s0.tmp.npz")]
    assert sorted(os.listdir(tmp_path / "d")) == ["look_sample_s0.npz"]
    target[0] = str(tmp_path / "e" / "plain")
    LC.write_npz_atomic(target[0], {"a": np.arange(3)})
    assert seen[-1] == target[0] + ".tmp.npz"
    assert sorted(os.listdir(tmp_path / "e")) == ["plain"]


@need_fixture
def test_a3_inspect_lists_members(tmp_path):
    """--inspect lists each member's record, relative to the ensemble's
    folder (amendment 3): one line per member, a relative path that joined
    to the folder is the record ev_rec_plan.find gives (the evaluation's
    module, the spec's data contract), before LOOK INSPECT OK; nothing
    written."""
    LC.eval_imports()
    import ev_rec_config
    import ev_rec_plan
    cfg, ecfg = _cfg_paths()
    e = ev_rec_plan.find(ev_rec_plan.load_view(cfg, ev_rec_config.load(ecfg)), "S-A1:A1")
    look = _write(tmp_path, H.look_config_dict(str(tmp_path / "out")))
    rc, out, err = _launcher(["--config", cfg, "--eval-config", ecfg, "--look-config", look,
                              "--inspect"])
    assert rc == 0, out + err
    lines = out.splitlines()
    mem = [ln.split("member", 1)[1].strip() for ln in lines
           if re.match(r"\s+member\s+\S", ln)]
    assert len(mem) == len(e.records) == 2, (mem, e.records)
    for rel, rec in zip(mem, e.records):
        assert not os.path.isabs(rel) and not rel.startswith(".."), rel
        assert os.path.normpath(os.path.join(e.folder, rel)) == os.path.normpath(rec)
        assert os.path.isfile(os.path.join(e.folder, rel))
    assert lines.index("LOOK INSPECT OK") > max(i for i, ln in enumerate(lines)
                                                if re.match(r"\s+member\s", ln))
    assert H.tree_files(str(tmp_path / "out")) == []


@need_fixture
def test_a3_F4_programming_error_keeps_traceback(tmp_path, monkeypatch, capsys):
    """F4 of the 1036 report, fixed in L0: a programming error (TypeError,
    a plain ValueError) in the view or bank code propagates; the
    evaluation's refusals (RefuseError, RecEvalConfigError, ConfigError, a
    latent_bank ContractError) are a REFUSE with exit 3."""
    import submit_look as S
    cfg, ecfg = _cfg_paths()
    look = _write(tmp_path, H.look_config_dict(str(tmp_path / "out")))
    argv = ["--config", cfg, "--eval-config", ecfg, "--look-config", look, "--inspect"]
    orig_find, orig_rec = S.ev_rec_plan.find, S.ev_rec_data.recording

    def raiser(exc):
        def f(*a, **k):
            raise exc
        return f
    monkeypatch.setattr(S.ev_rec_plan, "find", raiser(TypeError("bug")))
    with pytest.raises(TypeError):
        S.main(argv)
    for exc in (S.ev_plan.RefuseError("r"), S.ev_rec_config.RecEvalConfigError("c"),
                S.C.ConfigError("g")):
        monkeypatch.setattr(S.ev_rec_plan, "find", raiser(exc))
        capsys.readouterr()
        assert S.main(argv) == 3, exc
        assert "REFUSE: " in capsys.readouterr().out
    monkeypatch.setattr(S.ev_rec_plan, "find", orig_find)
    sys_path = list(__import__("sys").path)
    __import__("sys").path.insert(0, os.path.join(H.REPO, "hpc", "joint", "stage1"))
    try:
        import latent_bank
    finally:
        __import__("sys").path[:] = sys_path
    monkeypatch.setattr(S.ev_rec_data, "recording", raiser(latent_bank.ContractError("x")))
    capsys.readouterr()
    assert S.main(argv) == 3
    assert "breaks its contract" in capsys.readouterr().out
    monkeypatch.setattr(S.ev_rec_data, "recording", raiser(ValueError("plain")))
    with pytest.raises(ValueError):
        S.main(argv)
    monkeypatch.setattr(S.ev_rec_data, "recording", orig_rec)
    assert H.tree_files(str(tmp_path / "out")) == []


@need_fixture
@pytest.mark.xfail(strict=True, reason="NOTE (spec gap): since the F4 fix a missing --config / "
                   "--eval-config file is a FileNotFoundError traceback, exit 1, outside the "
                   "contracted codes 0 / 2 / 3 (it was REFUSE, exit 3, at 4ba4202)")
def test_a3_missing_config_file_is_a_contracted_exit(tmp_path):
    cfg, ecfg = _cfg_paths()
    look = _write(tmp_path, H.look_config_dict(str(tmp_path / "out")))
    rc, out, err = _launcher(["--config", cfg, "--eval-config", str(tmp_path / "nope.json"),
                              "--look-config", look, "--inspect"])
    assert rc in (2, 3), (rc, err.strip().splitlines()[-1:])
