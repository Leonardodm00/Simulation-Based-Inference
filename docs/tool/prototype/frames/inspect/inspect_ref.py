"""The independent reference for the data inspector (Inspect.dc.html).

Reads inspect_cases.json (inspect_dump.js: the illustrative folder's recordings -- seeds, lengths, grid places,
planted spike trains -- the spans and the region cases) and computes, without the page's code:
  - the raw signal of each raw recording, from its seed and its planted trains, by a NumPy port of the page's
    generator (inspect_core.js h32 / z / sigmaOf / ampOf / shape); the port is checked against the page's own
    values at the probed samples (max_abs_probe);
  - the detection with the REAL code: sbitool.recordings.si.from_recording on a SpikeInterface NumpyRecording of
    that signal with sbitool.schema.DETECTION_DEFAULT (detect_peaks by_channel, noise levels on SpikeInterface's
    random chunks, seed si.NOISE_SEED); the noise levels with spikeinterface's get_noise_levels called as
    detect_peaks calls it (method mad, return_in_uV False, random_slices_kwargs seed 0); the peaks' amplitudes as
    by_channel.py records them, traces[sample, channel];
  - per span [t0, t1): n, n / (t1 - t0), scipy.stats.variation(np.diff(t)) for n >= 4 (sbitool.session's
    CV_MIN_SPIKES) and None otherwise, exactly as Session.statistics; the noise level; the median amplitude of the
    peaks in the span (numpy.median), None without a peak;
  - the signal's value at every detected peak (the trace's value where the page draws each spike's dot);
  - the regions with the REAL code: sbitool.windows.subregions(recording, extraction, exclude=...) given the
    electrodes excluded by hand and, as extra exclusions, those above the upper threshold (proposed), with the
    lower threshold as mfr_threshold_hz; a spike-train recording on its grid (48, 0, 60 um), a raw one through its
    probe positions (layout.as_grid), as the adapters give them.
Writes inspect_ref.json for inspect_check.js.  Usage: python3 inspect_ref.py
"""
import json
import os
import re
import sys

import numpy as np
from scipy.stats import variation

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, "/home/claude/tool")
os.environ.setdefault("SBIX_DIR", "/home/claude/sbix")
from sbitool import schema, session, windows  # noqa: E402
from sbitool.interfaces import Recording  # noqa: E402
from sbitool.recordings import si  # noqa: E402

M = 0xFFFFFFFF


def h32(a, b, c):
    """inspect_core.js h32 on uint32 bit patterns; c an array."""
    c = np.asarray(c, dtype=np.uint64)
    h = np.uint64((a ^ 0x9E3779B9) & M)
    h = ((h ^ np.uint64((b + 0x7F4A7C15) & M)) * np.uint64(0x85EBCA6B)) & np.uint64(M)
    h = h ^ (h >> np.uint64(13))
    h = ((h ^ ((c * np.uint64(0x27D4EB2F)) & np.uint64(M))) * np.uint64(0xC2B2AE35)) & np.uint64(M)
    h = h ^ (h >> np.uint64(16))
    h = ((h ^ np.uint64(0x165667B1)) * np.uint64(0x846CA68B)) & np.uint64(M)
    h = h ^ (h >> np.uint64(15))
    return h


def U(a, b, c):
    return (h32(a, b, c).astype(np.float64) + 0.5) / 4294967296.0


def signal(seed, e, n, planted, fs):
    k = np.arange(n, dtype=np.uint64)
    u1, u2 = U(seed, e, 2 * k), U(seed, e, 2 * k + 1)
    z = np.sqrt(-2.0 * np.log(u1)) * np.cos(2.0 * np.pi * u2)
    sigma = 6.0 + 8.0 * float(U(seed + 11, e, [0x7ffffff0])[0])
    a = sigma * z
    base = 40.0 + 80.0 * float(U(seed + 13, e, [0x7ffffff1])[0])
    wsup = int(np.ceil(0.0015 * fs))
    for j, s in enumerate(planted):
        A = base * (0.75 + 0.5 * float(U(seed + 17, e, [j])[0]))
        k0, k1 = max(0, s - wsup), min(n - 1, s + 2 * wsup)
        ms = (np.arange(k0, k1 + 1, dtype=np.float64) - s) / fs * 1000.0
        a[k0:k1 + 1] += A * (-np.exp(-(ms / 0.18) * (ms / 0.18)) + 0.3 * np.exp(-((ms - 0.55) / 0.35) * ((ms - 0.55) / 0.35)))
    return a


def detect(rec, fs, batch=24):
    """sbitool.recordings.si.from_recording on NumpyRecordings of the signal, `batch` channels at a time (the
    detection and the noise are per channel; the random chunks depend only on n_samples and the seed)."""
    from spikeinterface.core import NumpyRecording
    from spikeinterface.core.recording_tools import get_noise_levels
    ids, n = rec["ids"], rec["n_samples"]
    spikes, noise, amps, maxp = {}, {}, {}, 0.0
    probe = {p["e"]: p for p in rec.get("probe", [])}
    for b0 in range(0, len(ids), batch):
        sub = ids[b0:b0 + batch]
        tr = np.stack([signal(rec["seed"], e, n, rec["planted"][ids.index(e)], fs) for e in sub], axis=1)
        for ci, e in enumerate(sub):
            if e in probe:
                maxp = max(maxp, float(np.max(np.abs(tr[np.asarray(probe[e]["ks"]), ci] - np.asarray(probe[e]["v"])))))
        nr = NumpyRecording([tr], sampling_frequency=fs, channel_ids=list(sub))
        got = si.from_recording(nr, dict(schema.DETECTION_DEFAULT), name=rec["name"])
        nz = get_noise_levels(NumpyRecording([tr], sampling_frequency=fs, channel_ids=list(sub)), return_in_uV=False,
                              method="mad", random_slices_kwargs={"seed": si.NOISE_SEED}, **si.JOB_KWARGS)
        for ci, e in enumerate(sub):
            pk = np.asarray(got.spikes[e], dtype=np.int64)
            spikes[e], noise[e], amps[e] = pk, float(nz[ci]), tr[pk, ci].astype(np.float64)
    return spikes, noise, amps, maxp


def stats(spikes, noise, amps, fs, t0, t1):
    out = {}
    for e in spikes:
        t = spikes[e].astype(np.float64) / fs
        m = (t >= t0) & (t < t1)
        n = int(m.sum())
        cv = float(variation(np.diff(t[m]))) if n >= session.CV_MIN_SPIKES else None
        amp = None
        if amps is not None and n:
            amp = float(np.median(amps[e][m]))
        out[str(e)] = [n, n / (t1 - t0), cv, None if noise is None else noise[e], amp]
    return out


def refusal(msg):
    m = re.search(r"cannot complete subregion #(\d+) \(size E=(\d+)\) around centre (\d+): only (\d+) unassigned valid "
                  r"neighbour\(s\) available, need (\d+)\. \|V\|=(\d+), required C\*E=(\d+)\.", msg)
    if m:
        return {"kind": "complete", "index": int(m.group(1)), "E": int(m.group(2)), "centre_key": int(m.group(3)),
                "have": int(m.group(4)), "needNb": int(m.group(5)), "V": int(m.group(6)), "CE": int(m.group(7))}
    m = re.search(r"formed only (\d+) of (\d+) requested subregions \(size E=(\d+)\) from \|V\|=(\d+) valid electrodes; "
                  r"required C\*E=(\d+)\.", msg)
    if m:
        return {"kind": "formed", "formed": int(m.group(1)), "C": int(m.group(2)), "E": int(m.group(3)),
                "V": int(m.group(4)), "CE": int(m.group(5))}
    return {"kind": "other", "text": msg}


def main():
    cases = json.load(open(os.path.join(HERE, "inspect_cases.json")))
    fs, ext = float(cases["fs"]), dict(cases["extraction"])
    assert not schema.validate_extraction(ext), schema.validate_extraction(ext)
    out = {"recordings": [], "spans": [], "regions": [], "max_abs_probe": 0.0, "versions": {}}
    import scipy
    import spikeinterface
    out["versions"] = {"numpy": np.__version__, "scipy": scipy.__version__, "spikeinterface": spikeinterface.__version__}
    recs = {}
    for r in cases["recordings"]:
        n, ids = int(r["n_samples"]), [int(e) for e in r["ids"]]
        r["ids"] = ids
        r["planted"] = [np.asarray(p, dtype=np.int64) for p in r["planted"]]
        if r["kind"] == "raw":
            spikes, noise, amps, maxp = detect(r, fs)
            out["max_abs_probe"] = max(out["max_abs_probe"], maxp)
            pos = {e: (float(c[1]) * 60.0, float(c[0]) * 60.0) for e, c in zip(ids, r["coords"])}   # x = col * pitch, y = row * pitch
            rec = Recording(name=r["name"], spikes=spikes, fs_raw_hz=fs, n_samples=n, positions_um=pos, grid=None)
        else:
            spikes = dict(zip(ids, r["planted"]))
            noise = amps = None
            rec = Recording(name=r["name"], spikes=spikes, fs_raw_hz=fs, n_samples=n, grid=(48, 0, 60.0))
        assert not rec.check(), rec.check()
        recs[r["k"]] = (rec, spikes, noise, amps)
        out["recordings"].append({"k": r["k"], "kind": r["kind"], "spikes": {str(e): spikes[e].tolist() for e in ids},
                                  "noise": None if noise is None else {str(e): noise[e] for e in ids},
                                  "amps": None if amps is None else {str(e): amps[e].tolist() for e in ids}})
    for sp in cases["spans"]:
        rec, spikes, noise, amps = recs[sp["k"]]
        out["spans"].append({"k": sp["k"], "t0": sp["t0"], "t1": sp["t1"], "stats": stats(spikes, noise, amps, fs, sp["t0"], sp["t1"])})
    for c in cases["regions"]:
        rec, spikes, _n, _a = recs[c["k"]]
        T = rec.n_samples / rec.fs_raw_hz
        mfr = {e: spikes[e].size / T for e in spikes}
        above = sorted(e for e in spikes if c["max"] is not None and mfr[e] > c["max"])
        excl = sorted(set(int(e) for e in c["hand"]) | set(above))
        cfg = dict(ext, mfr_threshold_hz=float(c["theta"]))
        try:
            subs = windows.subregions(rec, cfg, exclude=excl)
            err = None
        except windows.WindowsError as exc:
            subs, err = [], str(exc)
        out["regions"].append({"k": c["k"], "theta": c["theta"], "max": c["max"], "hand": c["hand"], "above": above,
                               "below": sorted(e for e in spikes if mfr[e] < c["theta"]),
                               "kept": sorted(e for e in spikes if e not in excl and mfr[e] >= c["theta"]),
                               "subs": [[int(s.center), [int(m) for m in s.members]] for s in subs],
                               "err": err, "refusal": refusal(err) if err else None})
    json.dump(out, open(os.path.join(HERE, "inspect_ref.json"), "w"))
    print("reference written: %d recordings, %d spans, %d region cases (%d refused); port max |dv| at the probes %.3g"
          % (len(out["recordings"]), len(out["spans"]), len(out["regions"]), sum(1 for x in out["regions"] if x["err"]),
             out["max_abs_probe"]))


if __name__ == "__main__":
    main()
