"""The independent reference for the data-analysis layout (Analysis.dc.html).

Reads an_data.json (an_build.py: the spike trains the package detected) and an_cases.json (an_dump.js: the spans,
thresholds, edge-case trains, ISI parameters, electrode sets, map grids and well values) and computes, without the
page's code:
  - per span [t0, t1) and electrode, as sbitool.session.Session.statistics: n, n / (t1 - t0) and
    scipy.stats.variation(np.diff(t)) for n >= CV_MIN_SPIKES (None otherwise); the mean interval (s_n - s_1) / (n - 1)
    for n >= 2 (contract C7);
  - the bursts with the reference script docs/tool/checks/burst_definition_check.py: by_definition AND ref_port (the
    port of sjemea mi.find.bursts), and their count, rate per minute and share (its statistics());
  - the ISI views as spikeinterface 0.106 plot_isi_distribution computes them: np.histogram(np.diff(times_ms),
    bins=np.arange(0, window_ms, bin_ms), density=True), times_ms = train / fs * 1000.0, for all cases, and for a
    subset by CALLING the widget itself (backend matplotlib, Agg) on a NumpySorting of the span's spikes and reading
    the bars it draws;
  - the pooled trace with the REAL code: sbitool.windows.traces (the extractor's subregion_ifrs) on one subregion
    whose members are the given electrodes;
  - the map: scipy.interpolate.RegularGridInterpolator (method "linear") at the pixel centres, holes NaN; the
    smoothing scipy.ndimage.gaussian_filter (truncate 4.0, mode reflect) as G(v m) / G(m), holes put back;
  - the whole well: numpy.quantile 0.25, 0.5, 0.75 and np.histogram(values, bins=20).
Writes an_ref.json for an_check.js.  Usage: python3 an_ref.py
"""
import dataclasses
import json
import math
import os
import sys

import numpy as np
from scipy.interpolate import RegularGridInterpolator
from scipy.ndimage import gaussian_filter
from scipy.stats import variation

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, "/home/claude/tool")
sys.path.insert(0, "/home/claude/tool/docs/tool/checks")
os.environ.setdefault("SBIX_DIR", "/home/claude/sbix")
import burst_definition_check as BD  # noqa: E402
from sbitool import session, windows  # noqa: E402
from sbitool.interfaces import Recording  # noqa: E402


def nn(x):
    return None if x is None or (isinstance(x, float) and math.isnan(x)) else x


def burst_stats(t, th):
    a = dict(a=th["a"], b=th["b"], g=th["g"], dmin=th["dmin"], m=int(th["m"]))
    bd = [list(map(int, b)) for b in BD.by_definition(t, **a)]
    rp = [list(map(int, b)) for b in BD.ref_port(list(t), **a)[0]]
    return bd, rp


def main():
    D = json.load(open(os.path.join(HERE, "an_data.json")))
    C = json.load(open(os.path.join(HERE, "an_cases.json")))
    R = D["recording"]
    fs, ids = float(R["fs"]), [int(e) for e in R["ids"]]
    samples = {e: np.asarray(R["spikes"][i], dtype=np.int64) for i, e in enumerate(ids)}
    times = {e: samples[e].astype(np.float64) / fs for e in ids}        # session.py: sample / fs_raw_hz
    out = {"stats": [], "trains": [], "isi": [], "isi_widget": [], "traces": [], "maps": [], "wells": []}
    # ---------------------------------------------------------------- statistics and bursts of the recording
    agree = 0
    for t0, t1 in C["spans"]:
        for th in C["thresholds"]:
            rows = {}
            for e in ids:
                t = times[e]
                m = (t >= t0) & (t < t1)
                ts, idx = t[m], np.flatnonzero(m)
                n = int(ts.size)
                cv = float(variation(np.diff(ts))) if n >= session.CV_MIN_SPIKES else None
                misi = float((ts[-1] - ts[0]) / (n - 1)) if n >= 2 else None   # contract C7
                bd, rp = burst_stats(ts, th)
                agree += bd == rp
                k, rate, frac = BD.statistics(ts, [tuple(b) for b in bd], t0, t1)
                rows[str(e)] = {"n": n, "rate": n / (t1 - t0), "cv": cv, "misi": misi, "bd": [[int(idx[p]), int(idx[q])] for p, q in bd],
                                "rp": [[int(idx[p]), int(idx[q])] for p, q in rp], "K": k, "brate": rate, "share": nn(float(frac))}
            out["stats"].append({"t0": t0, "t1": t1, "th": th, "rows": rows})
    # ---------------------------------------------------------------- the edge-case trains
    for tr in C["trains"]:
        t = np.asarray(tr["t"], dtype=np.float64)
        t0, t1 = tr["span"]
        m = (t >= t0) & (t < t1)
        ts = t[m]
        res = []
        for th in C["thresholds"]:
            bd, rp = burst_stats(ts, th)
            k, rate, frac = BD.statistics(ts, [tuple(b) for b in bd], t0, t1)
            res.append({"bd": bd, "rp": rp, "K": k, "brate": rate, "share": nn(float(frac))})
        out["trains"].append({"name": tr["name"], "res": res, "n": int(ts.size)})
    # ---------------------------------------------------------------- ISI views
    for case in C["isi"]:
        t0, t1 = case["span"]
        bins = np.arange(0, case["window_ms"], case["bin_ms"])
        res = {}
        for e in case["ids"]:
            m = (times[e] >= t0) & (times[e] < t1)
            times_ms = samples[e][m] / fs * 1000.0
            isi = np.diff(times_ms)
            with np.errstate(invalid="ignore", divide="ignore"):
                dens, edges = np.histogram(isi, bins=bins, density=True)
                cnt, _ = np.histogram(isi, bins=bins)
            res[str(e)] = {"density": [nn(float(x)) for x in dens], "counts": cnt.astype(int).tolist()}
        out["isi"].append({"edges": bins.tolist(), "res": res})
    # the widget itself on a few electrodes and parameter sets
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from spikeinterface.core import NumpySorting
    from spikeinterface.widgets import plot_isi_distribution
    busy = sorted(ids, key=lambda e: -samples[e].size)[:6]
    for (t0, t1), (w, b) in zip([C["spans"][0], C["spans"][1], C["spans"][5]], [(100.0, 1.0), (50.0, 0.5), (200.0, 2.5)]):
        units = {}
        for e in busy:
            m = (times[e] >= t0) & (times[e] < t1)
            units[e] = samples[e][m]
        srt = NumpySorting.from_unit_dict([units], sampling_frequency=fs)
        wdg = plot_isi_distribution(srt, unit_ids=busy, window_ms=w, bin_ms=b, backend="matplotlib")
        bars = {}
        for k, e in enumerate(busy):
            ax = wdg.axes.flatten()[k]
            bars[str(e)] = {"x": [float(p.get_x()) for p in ax.patches], "h": [nn(float(p.get_height())) for p in ax.patches]}
        plt.close("all")
        out["isi_widget"].append({"span": [t0, t1], "window_ms": w, "bin_ms": b, "ids": busy, "bars": bars})
    # ---------------------------------------------------------------- the pooled trace with the real code
    ext = {"electrodes_per_subset": 9, "n_subsets": 9, "mfr_threshold_hz": 0.1, "w_size_s": 0.02, "gaussian_window_s": 0.04,
           "grid_width": int(R["grid_width"]), "index_base": int(R["index_base"]), "pitch_um": float(R["pitch_um"]), "fs_raw_hz": fs, "detection": None}
    rec = Recording(name=R["name"], spikes=samples, fs_raw_hz=fs, n_samples=int(R["n_samples"]), grid=(int(R["grid_width"]), int(R["index_base"]), float(R["pitch_um"])))
    assert not rec.check(), rec.check()
    proto = windows.subregions(rec, ext)[0]
    for members in C["traces"]:
        sub = dataclasses.replace(proto, center=int(members[0]), members=tuple(int(m) for m in members))
        x, fs_ifr = windows.traces(rec, [sub], ext)
        out["traces"].append({"x": [float(v) for v in x[0]], "fs_ifr": fs_ifr, "K": int(x.shape[1])})
    # ---------------------------------------------------------------- the map
    P, pitch, k = int(C["P"]), float(C["pitch"]), int(C["px_per_pitch"])
    ps, N = pitch / k, (P - 1) * k
    g = np.arange(P) * pitch
    centres = (np.arange(N) + 0.5) * ps
    YY, XX = np.meshgrid(centres, centres, indexing="ij")
    for mc in C["maps"]:
        V = np.array([[np.nan if v is None else v for v in row] for row in mc["V"]], dtype=np.float64)   # V[row][col], y = row * pitch
        rgi = RegularGridInterpolator((g, g), V, method="linear")
        img = rgi(np.stack([YY.ravel(), XX.ravel()], axis=1)).reshape(N, N)
        if mc["smooth_um"] > 0:
            sigma = mc["smooth_um"] / ps
            msk = (~np.isnan(img)).astype(np.float64)
            v0 = np.where(np.isnan(img), 0.0, img)
            Gv, Gm = gaussian_filter(v0, sigma, mode="reflect", truncate=4.0), gaussian_filter(msk, sigma, mode="reflect", truncate=4.0)
            with np.errstate(invalid="ignore", divide="ignore"):
                img = np.where((msk == 1) & (Gm >= 0.5), Gv / Gm, np.nan)          # contract C2
            out["maps"].append({"img": [[nn(float(v)) for v in row] for row in img], "Gv": Gv.tolist(), "Gm": Gm.tolist()})
            continue
        out["maps"].append({"img": [[nn(float(v)) for v in row] for row in img]})
    # ---------------------------------------------------------------- the whole well
    for wc in C["wells"]:
        v = np.asarray([x for x in wc["values"] if x is not None], dtype=np.float64)   # the electrodes where it is defined
        if v.size == 0:
            out["wells"].append(None)
            continue
        q = np.quantile(v, [0.25, 0.5, 0.75])   # contract C8: numpy.quantile, default linear
        cnt, edges = np.histogram(v, bins=20)
        out["wells"].append({"q": [float(x) for x in q], "counts": cnt.astype(int).tolist(), "edges": edges.tolist()})
    import scipy
    import spikeinterface
    out["versions"] = {"numpy": np.__version__, "scipy": scipy.__version__, "spikeinterface": spikeinterface.__version__, "matplotlib": matplotlib.__version__}
    out["agree"] = agree
    json.dump(out, open(os.path.join(HERE, "an_ref.json"), "w"))
    nb = sum(len(r["bd"]) for s in out["stats"] for r in s["rows"].values())
    print("reference written: %d span x threshold cases (%d bursts; by_definition == ref_port on %d of %d electrode cases), %d trains,"
          " %d ISI cases (+%d through the widget), %d traces, %d maps, %d wells"
          % (len(out["stats"]), nb, agree, len(out["stats"]) * len(ids), len(out["trains"]), len(out["isi"]), len(out["isi_widget"]),
             len(out["traces"]), len(out["maps"]), len(out["wells"])))


if __name__ == "__main__":
    main()
