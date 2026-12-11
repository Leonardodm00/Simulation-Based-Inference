"""W3: refusals inside worker processes, T_rec mismatch, threshold 0."""
import csv, json, os, shutil, subprocess, sys, tempfile
import _cohort as CO
import wt_common as WC
import cohort_manifest as CM

BANK = os.path.join(WC.HERE, "wt_bank.py")


def run(args):
    p = subprocess.run([sys.executable, BANK] + args, capture_output=True, text=True)
    return p.returncode, p.stdout, p.stderr


def test_worker_refusal_is_exit3():
    root = tempfile.mkdtemp(prefix="wtref_")
    try:
        c = CO.make(root)
        rows = list(csv.reader(open(os.path.join(root, "rmap.csv"))))
        rows[1][3] = "7"
        csv.writer(open(os.path.join(root, "rmap.csv"), "w", newline="")).writerows(rows)
        p, o = CO.cfg_path(c, "w")
        for n in ("1", "3"):
            rc, out, err = run(["--wt-config", p, "--ncpus", n])
            assert rc == 3 and out.strip().splitlines()[-1].startswith("REFUSED:"), (n, rc, out, err[-400:])
    finally:
        shutil.rmtree(root, ignore_errors=True)


def test_trec_mismatch_refused():
    root = tempfile.mkdtemp(prefix="wttrec_")
    try:
        c = CO.make(root)
        mp = os.path.join(c["ext"], "cohort_manifest.json")
        doc = json.load(open(mp)); doc["wells"][0]["T_rec"] = 13.0
        dig = CM.write_manifest(doc, mp)
        p, o = CO.cfg_path(c, "t", manifest_sha256_prefix=dig[:16])
        rc, out, err = run(["--wt-config", p, "--wells", "0"])
        assert rc == 3 and "T_rec" in out, out + err
    finally:
        shutil.rmtree(root, ignore_errors=True)


def test_threshold_zero_no_traceback():
    """spec (P1) allows theta_lo = 0, which makes a silent electrode valid; (P3) takes ln 0."""
    root = tempfile.mkdtemp(prefix="wtzero_")
    try:
        c = CO.make(root)
        mp = os.path.join(c["ext"], "cohort_manifest.json")
        doc = json.load(open(mp)); doc["preprocessing"]["mfr_threshold"] = 0.0
        dig = CM.write_manifest(doc, mp)
        # silence electrode 0 of well 0 completely (a valid electrode at lo = 0, MFR = 0)
        import scipy.io as sio, numpy as np
        f = os.path.join(c["raw_root"], "rec", "A1", "ptrain_0.mat")
        sio.savemat(f, {"ptrain": np.zeros((CO.NS, 1), dtype=np.uint8)})
        p, o = CO.cfg_path(c, "z", manifest_sha256_prefix=dig[:16])
        rc, out, err = run(["--wt-config", p, "--wells", "0"])
        print(rc, out[-200:], err[-300:])
        assert rc in (0, 3), "uncaught exception, exit %d: %s" % (rc, err[-300:])
    finally:
        shutil.rmtree(root, ignore_errors=True)
