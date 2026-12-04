"""W3 edge cases: a well without any 3x3 block, a window silent on every electrode,
the second variant order, ncpus > number of wells."""
import csv, json, os, shutil, subprocess, sys, tempfile
import numpy as np
import scipy.io as sio
import _cohort as CO
import wt_common as WC
import latent_bank as LB

BANK = os.path.join(WC.HERE, "wt_bank.py")


def run(args):
    p = subprocess.run([sys.executable, BANK] + args, capture_output=True, text=True)
    return p.returncode, p.stdout, p.stderr


def test_no_patch_well_and_silent_window():
    root = tempfile.mkdtemp(prefix="wtedge_")
    try:
        c = CO.make(root)
        # well 4 (E1): delete columns 2 and 5 -> no 3 contiguous columns -> no 3x3 block
        f4 = os.path.join(c["raw_root"], "rec", "E1")
        for fn in os.listdir(f4):
            k = int(fn[7:-4])
            if k % 8 in (2, 5):
                os.remove(os.path.join(f4, fn))
        n4 = len(os.listdir(f4))
        # well 0 (A1): silence all electrodes during samples 4000..5999 (window 2: bins 200..299)
        f0 = os.path.join(c["raw_root"], "rec", "A1")
        for fn in os.listdir(f0):
            m = sio.loadmat(os.path.join(f0, fn))["ptrain"]; m[4000:6000] = 0
            sio.savemat(os.path.join(f0, fn), {"ptrain": m})
        rows = list(csv.reader(open(os.path.join(root, "rmap.csv"))))
        for r in rows[1:]:
            if r[0] == "E1":
                r[3] = str(n4)
        csv.writer(open(os.path.join(root, "rmap.csv"), "w", newline="")).writerows(rows)
        p, o = CO.cfg_path(c, "e")
        rc, out, err = run(["--wt-config", p, "--ncpus", "8"])
        assert rc == 0, out + err
        wt = WC.load(p)
        arr, sc = LB.read_shard(WC.variant_paths(wt, "R")["real_shard"])
        assert 4 not in set(arr["well"].tolist())
        assert sc["provenance"]["wells_without_patches"] == ["pathological/RootC/ptrain_E1"]
        m0 = arr["well"] == 0
        assert m0.any()
        assert 2 not in set(arr["window_idx"][m0].tolist())
        assert set(arr["window_idx"][m0].tolist()) == {0, 1, 3, 4, 5}
        n_p0 = len(set(arr["subregion"][m0].tolist()))
        assert sc["provenance"]["windows_dropped"] == n_p0
        wr = list(csv.DictReader(open(os.path.join(o, "windows.csv"))))
        z = [r for r in wr if r["well"] == "0" and r["window_idx"] == "2"]
        assert len(z) == n_p0 and all(r["kept"] == "0" and r["n_fired"] == "0" for r in z)
        # all variants have the same ids
        for v in wt["variants"]:
            a2, _ = LB.read_shard(WC.variant_paths(wt, v)["real_shard"])
            for k in ("well", "window_idx", "subregion", "cls"):
                np.testing.assert_array_equal(a2[k], arr[k])
        pr = list(csv.DictReader(open(os.path.join(o, "patches.csv"))))
        assert all(r["well"] != "4" for r in pr)
    finally:
        shutil.rmtree(root, ignore_errors=True)


def test_all_wells_without_patch_refuses():
    root = tempfile.mkdtemp(prefix="wtedge2_")
    try:
        c = CO.make(root)
        rows = list(csv.reader(open(os.path.join(root, "rmap.csv"))))
        for r in rows[1:]:
            f = os.path.join(c["raw_root"], r[2])
            for fn in os.listdir(f):
                if int(fn[7:-4]) % 8 in (2, 5):
                    os.remove(os.path.join(f, fn))
            r[3] = str(len(os.listdir(f)))
        csv.writer(open(os.path.join(root, "rmap.csv"), "w", newline="")).writerows(rows)
        p, o = CO.cfg_path(c, "z")
        rc, out, err = run(["--wt-config", p])
        assert rc == 3 and "REFUSED" in out, out + err
        assert not os.path.exists(os.path.join(o, "banks"))
    finally:
        shutil.rmtree(root, ignore_errors=True)
