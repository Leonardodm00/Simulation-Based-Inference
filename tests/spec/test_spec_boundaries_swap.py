"""Boundaries W3 -> first look (arm-R contract as ev_rec_data.recording reads it, without torch),
and swappability through the configuration."""
import json, os, re, subprocess, sys, tempfile, shutil
import numpy as np
import pytest
from numpy.testing import assert_array_equal
import _cohort as CO
import wt_common as WC
import latent_bank as LB
import look_common as LC

BANK = os.path.join(WC.HERE, "wt_bank.py")


def run(args):
    p = subprocess.run([sys.executable, BANK] + args, capture_output=True, text=True)
    return p.returncode, p.stdout, p.stderr


@pytest.fixture(scope="module")
def built():
    root = tempfile.mkdtemp(prefix="wtbd_")
    c = CO.make(root)
    p, o = CO.cfg_path(c, "b")
    rc, out, err = run(["--wt-config", p, "--ncpus", "2"])
    assert rc == 0, out + err
    yield c, p, o
    shutil.rmtree(root, ignore_errors=True)


def test_ev_rec_data_reading_without_torch(built):
    """what ev_rec_data.recording does: concat_shards, arm check, RECORDING_IDS as int64."""
    c, p, o = built
    src = open(os.path.join(WC.EVALUATION, "ev_rec_data.py")).read()
    ids = re.search(r"RECORDING_IDS = \(([^)]*)\)", src).group(1)
    ids = [s.strip().strip('"') for s in ids.split(",")]
    wt = WC.load(p)
    for v in wt["variants"]:
        path = WC.variant_paths(wt, v)["real_shard"]
        arrays, sc = LB.concat_shards([path])
        assert sc["arm"] == "R"
        meta = json.load(open(os.path.splitext(path)[0] + ".json"))
        assert meta["arm"] == "R"
        n = arrays["x"].shape[0]
        for k in ids:
            assert k in arrays and arrays[k].shape == (n,)
            np.asarray(arrays[k], dtype=np.int64)
        assert arrays["contaminated"].dtype == bool
        # the look's sharding by well works and covers every row
        of = LC.shard_of_wells(arrays["well"], 2)
        assert set(of) == set(np.unique(arrays["well"]).tolist())
    # sim symlink resolves for the first look's glob
    assert os.path.isdir(os.path.join(WC.variant_paths(wt, "R")["banks_root"], "linddup_sim"))


def test_same_contract_across_variants(built):
    c, p, o = built
    wt = WC.load(p)
    digs = {LB.read_shard(WC.variant_paths(wt, v)["real_shard"])[1]["contract_digest"] for v in wt["variants"]}
    print(len(digs), "distinct contract digests across variants")
    assert len(digs) == 1


def test_swap_config(built):
    """n_patches 2, patch_side 2, an extra variant: the rest still runs; metadata follows the config?"""
    c, p, o = built
    cfg = json.load(open(p))
    cfg["n_patches"] = 2; cfg["patch_side"] = 2; cfg["out_root"] = o + "_swap"
    cfg["variants"] = {"R": {"pool": "R", "scale": 1.0}, "E3": {"pool": "E", "scale": 3.0}}
    cfg["look_variants"] = ["R", "E3"]
    sp = o + "_swap.json"; json.dump(cfg, open(sp, "w"))
    rc, out, err = run(["--wt-config", sp])
    assert rc == 0, out + err
    wt = WC.load(sp)
    a, sc = LB.read_shard(WC.variant_paths(wt, "E3")["real_shard"])
    assert set(a["subregion"].tolist()) <= {0, 1}
    stale = sc["latent_spec"]["windows"]
    print("latent_spec.windows =", stale, "| n_e =", sc["latent_spec"]["n_e"], "| rule =", sc["provenance"]["window_test"]["rule"])
    assert "2x2" in stale or "3 uniform 3x3" not in stale, "latent_spec text is hard-coded to 3 patches of 3x3"


def test_help_and_exit_codes(built):
    rc, out, err = run(["--help"]); assert rc == 0
    rc, out, err = run(["--wt-config", "/nonexistent.json"]); print(rc, out, err[-200:])
    assert rc in (2, 3), "exit %d" % rc
