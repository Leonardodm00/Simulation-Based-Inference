"""Oracle (b) of W3: the ids equal those bank_real.build_real gives the same cohort."""
import os, subprocess, sys, tempfile, shutil, types
import numpy as np
import _cohort as CO
import wt_common as WC
import latent_bank as LB
import bank_real as BR
import real_source as RS


def test_ids_equal_build_real():
    root = tempfile.mkdtemp(prefix="wtbr_")
    try:
        c = CO.make(root)
        p, o = CO.cfg_path(c, "i")
        r = subprocess.run([sys.executable, os.path.join(WC.HERE, "wt_bank.py"), "--wt-config", p],
                           capture_output=True, text=True)
        assert r.returncode == 0, r.stdout + r.stderr
        K = int(round(CO.NS / CO.FS / CO.DT))
        key = RS.TRACE_KEYS[0]
        for w in CO.WELLS:
            d = os.path.join(c["ext"], w[1]); os.makedirs(d, exist_ok=True)
            np.savez(os.path.join(d, "trace_subregion_00.npz"), **{key: np.full(K, 0.5, np.float32)}, fs_ifr=1.0 / CO.DT)
        cfg = types.SimpleNamespace(cohort_manifest_path=os.path.join(c["ext"], "cohort_manifest.json"),
                                    cohort_manifest_sha256_prefix=c["digest"][:16], n_e=9,
                                    cohort_map=os.path.join(root, "cmap.csv"), t_win_s=CO.TWIN,
                                    floor_hz=0.1, floor_rtol=0.0)
        ref, info = BR.build_real(cfg, log=lambda *a: None)
        wt = WC.load(p)
        arr, sc = LB.read_shard(WC.variant_paths(wt, "R")["real_shard"])
        wells_ref = sorted(set(ref["well"].tolist())); wells = sorted(set(arr["well"].tolist()))
        assert wells == wells_ref
        for wi in wells:
            for k in ("cls", "donor", "batch", "rep_group"):
                assert set(ref[k][ref["well"] == wi].tolist()) == set(arr[k][arr["well"] == wi].tolist()), (wi, k)
        for k, dt in (("cls", np.int64), ("donor", np.int64), ("well", np.int64), ("batch", np.int64), ("rep_group", np.int64),
                      ("realisation_id", np.uint64), ("subregion", np.int64), ("window_idx", np.int64), ("contaminated", bool)):
            assert ref[k].dtype == arr[k].dtype == dt, k
        assert ref["theta"].shape[1] == 0 and ref["nu"].shape[1] == 5 and ref["x"].dtype == arr["x"].dtype
        # the sidecar's fixed fields agree
        side_ref = {k: v for k, v in info.items()}
        assert sc["W"] == info["W"] and abs(sc["w_size"] - info["dt"]) < 1e-15
        assert sc["latent_spec"]["cohort_manifest_sha256"] == info["manifest_sha256"]
        assert sc["provenance"]["n_wells"] == info["n_wells"]
    finally:
        shutil.rmtree(root, ignore_errors=True)
