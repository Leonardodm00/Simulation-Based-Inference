"""The independent reference for the preprocessing workbench (PrepBench.dc.html), in the manner of
../prep/prep_ref.py. Reads bench_cases.json (bench_dump.js: the frame's own computations on its seeded signal) and
computes, per case, with the real libraries and the real code:
  - the band-pass: scipy.signal.butter(N, [lo, hi], btype="band", fs=fs, output="sos") and sosfiltfilt on the same
    raw signal; the product polynomials of the sections (the transfer function);
  - the reference: numpy median / mean across the electrodes at each sample;
  - the processing of a span (band-pass, then reference, on the generated raw voltage) recomputed with scipy and
    numpy from the raw dumped by the frame; the detection with SpikeInterface's detect_peaks (method by_channel)
    on a NumpyRecording of the frame's processed span, given the frame's noise levels; the MAD of a noise chunk;
  - the traces of a span: numpy.histogram on the code's edges k Delta t over the whole recording, then
    scipy.ndimage.gaussian_filter1d (truncate 4, mode reflect), clipped, float32, / n_e, sliced; and, for spike
    trains as given, the real sbitool.windows.subregions / traces;
  - the partition with the upper threshold: the real sbitool.windows.subregions(recording, extraction,
    exclude=<the electrodes above it>);
  - the windows' starts: the real bank's windows_of (export_windows/bank_real.py through sbitool.windows);
  - the comparison with the bank: the real sbitool.export._extraction_vs_bank, its message or None.
Writes bench_ref.json for bench_check.js.  Usage: SBIX_DIR=/home/claude/sbix python3 bench_ref.py
"""
import json
import os
import sys

import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.signal import butter, sosfiltfilt

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, "/home/claude/tool")
os.environ.setdefault("SBIX_DIR", "/home/claude/sbix")
from sbitool import export, windows  # noqa: E402
from sbitool.interfaces import Recording  # noqa: E402


def polyprod(sos):
    b, a = np.array([1.0]), np.array([1.0])
    for s in np.asarray(sos, dtype=np.float64):
        b, a = np.polymul(b, s[:3]), np.polymul(a, s[3:])
    return b, a


def rel(x, y):
    x, y = np.asarray(x, dtype=np.float64), np.asarray(y, dtype=np.float64)
    if x.shape != y.shape:
        return float("inf")
    return float(np.max(np.abs(x - y)) / max(np.max(np.abs(y)), 1e-300)) if y.size else 0.0


def si_peaks(v, fs, det, noise):
    from spikeinterface.core import NumpyRecording
    from spikeinterface.sortingcomponents.peak_detection import detect_peaks
    tr = np.stack([np.asarray(c, dtype=np.float64) for c in v], axis=1)
    rec = NumpyRecording([tr], sampling_frequency=fs)
    kw = {"peak_sign": det["peak_sign"], "detect_threshold": det["detect_threshold"],
          "exclude_sweep_ms": det["exclude_sweep_ms"], "noise_levels": np.asarray(noise, dtype=np.float64)}
    pk = detect_peaks(rec, method=det["method"], method_kwargs=kw, job_kwargs={"n_jobs": 1, "progress_bar": False})
    return [sorted(int(s) for s in pk["sample_index"][pk["channel_index"] == i]) for i in range(len(v))]


def process(raw, fs, bp, ref, N):
    x = np.asarray(raw, dtype=np.float64)
    if bp:
        x = sosfiltfilt(butter(N, list(bp), btype="band", fs=fs, output="sos"), x, axis=1)
    if ref == "median":
        x = x - np.median(x, axis=0, keepdims=True)
    elif ref == "average":
        x = x - np.mean(x, axis=0, keepdims=True)
    return x


def recording_of(p):
    cfg = p["cfg"]
    spikes = {int(e): np.asarray(s, dtype=np.int64) for e, s in p["spikes"]}
    return Recording(name=p["tag"], spikes=spikes, fs_raw_hz=float(cfg["fs_raw_hz"]), n_samples=int(p["n_samples"]),
                     grid=(int(cfg["grid_width"]), int(cfg["index_base"]), float(cfg["pitch_um"]))), spikes


def main():
    C = json.load(open(os.path.join(HERE, "bench_cases.json")))
    R = {"filters": [], "refs": [], "detect": [], "traces": [], "parts": [], "windows": [], "vs": []}
    for f in C["filters"]:
        sos = butter(f["N"], [f["lo"], f["hi"]], btype="band", fs=f["fs"], output="sos")
        y = sosfiltfilt(sos, np.asarray(f["x"], dtype=np.float64))
        bj, aj = polyprod(f["sos"])
        bs, as_ = polyprod(sos)
        R["filters"].append({"rel": rel(f["y"], y), "b_rel": rel(bj, bs), "a_rel": rel(aj, as_), "n": len(f["x"]),
                             "peak_abs": float(np.max(np.abs(y)))})
        print("band-pass %4d-%4d Hz, %6d samples: max |frame - scipy| / max |scipy| = %.2e; b %.1e, a %.1e"
              % (f["lo"], f["hi"], len(f["x"]), R["filters"][-1]["rel"], R["filters"][-1]["b_rel"], R["filters"][-1]["a_rel"]))
    for r in C["refs"]:
        x = np.asarray(r["x"], dtype=np.float64)
        y = x - (np.median(x, axis=0, keepdims=True) if r["kind"] == "median" else np.mean(x, axis=0, keepdims=True))
        R["refs"].append({"rel": rel(r["y"], y)})
    print("reference: max relative difference %.2e over %d cases" % (max(q["rel"] for q in R["refs"]), len(R["refs"])))
    for d in C["detect"]:
        fs = d["fs"]
        full = process(d["raw"], fs, d["bp"], d["ref"], d["N"])
        lo = d["procA"] - d["rawA"]
        proc = full[:, lo:lo + len(d["proc"][0])]
        sweep = int(d["det"]["exclude_sweep_ms"] * fs / 1000.0)
        pk = si_peaks(d["proc"], fs, d["det"], d["noise"])
        kept = [[q + d["procA"] for q in p if d["a"] <= q + d["procA"] < d["b"]] for p in pk]
        ch = np.asarray(d["chunk0"]["v"], dtype=np.float64)
        mad = np.median(np.abs(ch - np.median(ch, axis=1, keepdims=True)), axis=1) / 0.6744897501960817
        # the voltage at each peak, from scipy + numpy's own processing (the dots are drawn there)
        vals = [[float(proc[c][q - d["procA"]]) for q in kept[c]] for c in range(len(kept))]
        R["detect"].append({"tag": d["tag"], "proc_rel": rel(d["proc"], proc), "peaks": kept, "sweep": sweep,
                            "mad_rel": rel(d["chunkMAD"], mad), "peak_values": vals})
        print("%-42s processing %.2e, peaks %s (frame %s), chunk MAD %.1e" % (
            d["tag"], R["detect"][-1]["proc_rel"], [len(p) for p in kept], [len(p) for p in d["peaks"]], R["detect"][-1]["mad_rel"]))
    for p in C["parts"]:
        rec, spikes = recording_of(p)
        try:
            subs = windows.subregions(rec, p["cfg"], exclude=p["excluded"])
            err = None
        except windows.WindowsError as exc:
            subs, err = [], str(exc)
        out = {"tag": p["tag"], "refused": err, "subs": [{"center": int(s.center), "members": [int(m) for m in s.members]} for s in subs]}
        if subs:
            x, fs_ifr = windows.traces(rec, subs, p["cfg"])
            out["x"] = x
        R["parts"].append(out)
        print("%-46s excluded above the upper threshold %3d, regions %d, refused %s" % (p["tag"], len(p["excluded"]), len(subs), err is not None))
    for t in C["traces"]:
        p = C["parts"][t["part"]]
        cfg, fs, n = p["cfg"], float(p["cfg"]["fs_raw_hz"]), int(p["n_samples"])
        w, g = cfg["w_size_s"], cfg["gaussian_window_s"]
        K = int(n / fs / w)
        edges = np.arange(K + 1, dtype=np.float64) * w
        Cn = np.zeros(K, dtype=np.float64)
        for tr in t["trains"]:
            st = np.asarray(tr, dtype=np.float64) / fs
            if st.size:
                Cn += np.histogram(st, bins=edges)[0]
        xi = (np.clip(gaussian_filter1d(Cn, sigma=g / w), 0.0, None).astype(np.float32) / np.float32(t["ne"])).astype(np.float32)
        o = {"tag": t["tag"], "K": K, "indep_x": [float(v) for v in xi[t["k0"]:t["k1"]]], "indep_counts": [int(v) for v in Cn[t["k0"]:t["k1"]]]}
        real = R["parts"][t["part"]].get("x")
        if real is not None and not t["raw"]:
            o["real_x"] = [float(v) for v in real[t["sub"]][t["k0"]:t["k1"]]]
        R["traces"].append(o)
    for p in R["parts"]:
        p.pop("x", None)
    wo = windows._windows_of()
    for c in C["windows"]:
        R["windows"].append({"K": c["K"], "W": c["W"], "starts": [int(s) for s in wo(c["K"], c["W"])]})
    for c in C["vs"]:
        try:
            export._extraction_vs_bank(c["ext"], c["sidecar"], "x.json")
            msg = None
        except export.ExportRefused as exc:
            msg = str(exc)
        R["vs"].append({"i": c["i"], "py": msg})
        print("bank comparison %2d: %s" % (c["i"], "passes" if msg is None else "refused: " + msg[:110]))
    json.dump(R, open(os.path.join(HERE, "bench_ref.json"), "w"))
    print("reference written: filters %d, refs %d, detect %d, traces %d, partitions %d, windows %d, bank comparisons %d"
          % tuple(len(R[k]) for k in ("filters", "refs", "detect", "traces", "parts", "windows", "vs")))


if __name__ == "__main__":
    main()
