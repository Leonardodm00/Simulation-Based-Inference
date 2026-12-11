"""Spec-derived tests of amendment 3 (D-262) of W3: the sidecar's scale_convention is
wt_common.SCALE_CONVENTIONS[pool] per variant (R and R x a: per_electrode_mean; E: per_electrode_equalised;
N: per_electrode_normalised), the factor only in the provenance.  Strings are those of the spec text."""
import json, os, shutil, subprocess, sys, tempfile
import numpy as np
import pytest
from numpy.testing import assert_allclose
import _cohort as CO
import wt_common as WC
import latent_bank as LB

BANK = os.path.join(WC.HERE, "wt_bank.py")
EXPECT = {"R": "per_electrode_mean", "R_x0p5": "per_electrode_mean", "R_x2": "per_electrode_mean",
          "E": "per_electrode_equalised", "N": "per_electrode_normalised"}


@pytest.fixture(scope="module")
def built():
    root = tempfile.mkdtemp(prefix="wta3_")
    c = CO.make(root)
    p, o = CO.cfg_path(c, "a3")
    r = subprocess.run([sys.executable, BANK, "--wt-config", p, "--ncpus", "2"], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    yield WC.load(p), p
    shutil.rmtree(root, ignore_errors=True)


def test_constants_are_the_spec_strings():
    assert WC.SCALE_CONVENTIONS == {"R": "per_electrode_mean", "E": "per_electrode_equalised",
                                    "N": "per_electrode_normalised"}


def test_sidecar_scale_convention_per_variant(built):
    wt, p = built
    digs = {}
    for v, spec in wt["variants"].items():
        path = WC.variant_paths(wt, v)["real_shard"]
        _, sc = LB.read_shard(path)                       # also verifies the digest against the contract fields
        side = json.load(open(os.path.splitext(path)[0] + ".json"))
        assert sc["scale_convention"] == side["scale_convention"] == EXPECT[v], v
        w = sc["provenance"]["window_test"]
        assert w["pool"] == spec["pool"] and w["scale"] == spec["scale"]
        digs[v] = sc["contract_digest"]
    # same pooling -> same digest (factor not in the contract); different pooling -> different digest
    assert digs["R"] == digs["R_x0p5"] == digs["R_x2"]
    assert len({digs["R"], digs["E"], digs["N"]}) == 3


def test_N_bank_windows_have_unit_mean(built):
    """boundary W2 -> W3 -> shard: the N variant's x is dimensionless with mean ~1 per window (spec W8)."""
    wt, p = built
    a, _ = LB.read_shard(WC.variant_paths(wt, "N")["real_shard"])
    m = a["x"].astype(np.float64).mean(axis=1)
    assert_allclose(m, 1.0, atol=0.05)   # leakage of the smoothing at the window ends only; 2 s windows, sigma 0.04 s
    r, _ = LB.read_shard(WC.variant_paths(wt, "R")["real_shard"])
    x2, _ = LB.read_shard(WC.variant_paths(wt, "R_x2")["real_shard"])
    assert_allclose(x2["x"], 2.0 * r["x"], rtol=1e-6)


def test_E_and_R_differ_only_in_label_and_values(built):
    wt, p = built
    e, se = LB.read_shard(WC.variant_paths(wt, "E")["real_shard"])
    r, sr = LB.read_shard(WC.variant_paths(wt, "R")["real_shard"])
    for k in ("well", "cls", "subregion", "window_idx", "donor", "batch", "rep_group"):
        assert np.array_equal(e[k], r[k]), k
    assert se["W"] == sr["W"] and se["fs"] == sr["fs"]
