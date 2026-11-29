"""The independent reference for the preprocessing frame (Preprocess.dc.html).

Reads prep_cases.json (the frame's seeded signal, written by prep_dump.js from prep_core.js) and computes, per case:
  - with the REAL code: sbitool.windows.subregions / traces / cut (the extractor's partition_subregions,
    subregion_ifrs -> compute_ifr_trace, bank_real.windows_of) on a sbitool Recording; and
    sbitool.schema.validate_extraction;
  - independently, with NumPy / SciPy: the counts per bin by numpy.histogram on edges k Delta t, smoothed with
    scipy.ndimage.gaussian_filter1d (the kernel compute_ifr_trace uses), clipped, float32, divided by n_e;
  - the detection with SpikeInterface's own detect_peaks (method by_channel) on a NumpyRecording of the excerpt,
    given the noise levels computed here by NumPy as the MAD estimate (median |v - median v| / 0.6744897501960817).
Writes prep_ref.json for prep_check.js.  Usage: SBIX_DIR=/home/claude/sbix python3 prep_ref.py
"""
import json
import os
import sys

import numpy as np
from scipy.ndimage import gaussian_filter1d

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, "/home/claude/tool")
os.environ.setdefault("SBIX_DIR", "/home/claude/sbix")
from sbitool import schema, windows  # noqa: E402
from sbitool.interfaces import Recording  # noqa: E402


def independent_trace(spikes, members, fs, n_samples, w, g):
    T = n_samples / fs
    K = int(T / w)
    edges = np.arange(K + 1, dtype=np.float64) * w
    C = np.zeros(K, dtype=np.float64)
    for e in members:
        st = spikes[e].astype(np.float64) / fs
        if st.size:
            C += np.histogram(st, bins=edges)[0]
    R = np.clip(gaussian_filter1d(C, sigma=g / w), 0.0, None).astype(np.float32)
    return C, (R / float(len(members))).astype(np.float32)


def detection_ref(volt, det, fs):
    from spikeinterface.core import NumpyRecording
    from spikeinterface.sortingcomponents.peak_detection import detect_peaks
    tr = np.stack([np.asarray(c["v"], dtype=np.float64) for c in volt], axis=1)
    med = np.median(tr, axis=0, keepdims=True)
    noise = np.median(np.abs(tr - med), axis=0) / 0.6744897501960817
    rec = NumpyRecording([tr], sampling_frequency=fs)
    kw = {"peak_sign": det["peak_sign"], "detect_threshold": det["detect_threshold"],
          "exclude_sweep_ms": det["exclude_sweep_ms"], "noise_levels": noise}
    try:
        peaks = detect_peaks(rec, method=det["method"], method_kwargs=kw,
                             job_kwargs={"n_jobs": 1, "progress_bar": False})
        err = None
    except Exception as exc:  # recorded, compared by the check
        peaks, err = None, "%s: %s" % (type(exc).__name__, exc)
    out = []
    for i, c in enumerate(volt):
        p = [] if peaks is None else sorted(int(s) for s in peaks["sample_index"][peaks["channel_index"] == i])
        out.append({"id": c["id"], "noise": float(noise[i]), "peaks": p})
    return out, err


def main():
    cases = json.load(open(os.path.join(HERE, "prep_cases.json")))
    res = []
    for c in cases:
        cfg, fs, n = c["cfg"], float(c["cfg"]["fs_raw_hz"]), int(c["n_samples"])
        spikes = {int(e): np.asarray(s, dtype=np.int64) for e, s in c["spikes"]}
        rec = Recording(name=c["tag"], spikes=spikes, fs_raw_hz=fs, n_samples=n,
                        grid=(int(cfg["grid_width"]), int(cfg["index_base"]), float(cfg["pitch_um"])))
        r = {"tag": c["tag"], "probs": schema.validate_extraction(cfg), "K": int(n / fs / cfg["w_size_s"])}
        try:
            subs = windows.subregions(rec, cfg)
            r["refused"] = None
        except windows.WindowsError as exc:
            subs, r["refused"] = [], str(exc)
        r["subs"] = [{"center": int(s.center), "members": [int(m) for m in s.members],
                      "center_mfr": float(s.center_mfr), "mean_mfr": float(s.mean_mfr)} for s in subs]
        r["mfr"] = {str(e): spikes[e].size / (n / fs) for e in spikes}
        if subs:
            x, fs_ifr = windows.traces(rec, subs, cfg)
            wins, ids = windows.cut(x, int(c["W"]), fs_ifr)
            r["fs_ifr"], r["n_windows"], r["x_shape"] = fs_ifr, int(wins.shape[0]), list(x.shape)
            r["traces"] = {}
            for si in sorted({0, len(subs) - 1}):
                C, xi = independent_trace(spikes, subs[si].members, fs, n, cfg["w_size_s"], cfg["gaussian_window_s"])
                r["traces"][str(si)] = {"real": [float(v) for v in x[si]], "indep": [float(v) for v in xi],
                                        "counts": [int(v) for v in C]}
            r["window0"] = [float(v) for v in wins[0]] if wins.shape[0] else []
        r["detection"], r["detection_error"] = detection_ref(c["volt"], cfg["detection"], fs)
        res.append(r)
        print("%-45s subs %2d refused %-5s K %6d windows %s peaks %s" % (
            c["tag"], len(subs), r["refused"] is not None, r["K"], r.get("n_windows", "-"),
            [len(d["peaks"]) for d in r["detection"]]))
    # a planted tie: a flat-bottomed peak (two equal samples) and an isolated one, noise level given as 1
    from spikeinterface.core import NumpyRecording
    from spikeinterface.sortingcomponents.peak_detection import detect_peaks
    v = np.zeros(20)
    v[5] = v[6] = -10.0
    v[12] = -8.0
    v[0] = -9.0
    pk = detect_peaks(NumpyRecording([v[:, None]], sampling_frequency=1000.0), method="by_channel",
                      method_kwargs={"peak_sign": "neg", "detect_threshold": 5.0, "exclude_sweep_ms": 1.0,
                                     "noise_levels": np.array([1.0])},
                      job_kwargs={"n_jobs": 1, "progress_bar": False})
    res.append({"tag": "plateau", "v": v.tolist(), "peaks": sorted(int(i) for i in pk["sample_index"])})
    print("plateau peaks", res[-1]["peaks"])
    json.dump(res, open(os.path.join(HERE, "prep_ref.json"), "w"))
    print("reference written:", len(res), "cases")


if __name__ == "__main__":
    main()
