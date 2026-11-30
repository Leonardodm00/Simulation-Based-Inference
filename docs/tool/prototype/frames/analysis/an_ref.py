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
    R = D["recordings"][0]["recording"]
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
    # ---------------------------------------------------------------- V6d: the second culture's statistics (compared beside the open one)
    out["stats_cmp"] = []
    R2 = D["recordings"][1]["recording"]; fs2, ids2 = float(R2["fs"]), [int(e) for e in R2["ids"]]
    times2 = {e: np.asarray(R2["spikes"][i], dtype=np.int64).astype(np.float64) / fs2 for i, e in enumerate(ids2)}
    T2 = int(R2["n_samples"]) / fs2
    # S4: over the open recording's spans, each clipped to culture_02's length: [t0, min(t1, T2)); a span starting at or after T2 leaves it out
    for (s0, s1), th in [(sp_, th_) for sp_ in C["spans"] for th_ in C["thresholds"]]:
        if T2 <= s0:
            out["stats_cmp"].append({"rec": R2["name"], "t0": s0, "t1": None, "th": th, "rows": None}); continue
        c0, c1 = float(s0), float(min(s1, T2))
        rows = {}
        for e in ids2:
            t = times2[e]; m = (t >= c0) & (t < c1); ts, idx = t[m], np.flatnonzero(m); n = int(ts.size)
            cv = float(variation(np.diff(ts))) if n >= session.CV_MIN_SPIKES else None
            misi = float((ts[-1] - ts[0]) / (n - 1)) if n >= 2 else None
            bd, rp = burst_stats(ts, th)
            k, rate, frac = BD.statistics(ts, [tuple(b) for b in bd], c0, c1)
            rows[str(e)] = {"n": n, "rate": n / (c1 - c0), "cv": cv, "misi": misi, "bd": [[int(idx[p]), int(idx[q])] for p, q in bd], "K": k, "brate": rate, "share": nn(float(frac))}
        out["stats_cmp"].append({"rec": R2["name"], "t0": c0, "t1": c1, "th": th, "rows": rows})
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
    # ---------------------------------------------------------------- the map (D-221): the harmonic fill with numpy.linalg.solve,
    # the bilinear fields of V* and M with RegularGridInterpolator, the smoothed fields with gaussian_filter
    P, pitch, k = int(C["P"]), float(C["pitch"]), int(C["px_per_pitch"])
    ps, N = pitch / k, (P - 1) * k
    g = np.arange(P) * pitch
    centres = (np.arange(N) + 0.5) * ps
    YY, XX = np.meshgrid(centres, centres, indexing="ij")
    pts = np.stack([YY.ravel(), XX.ravel()], axis=1)
    for mc in C["maps"]:
        V, M = np.array(mc["V"], dtype=np.float64), np.array(mc["M"], dtype=np.float64)
        if M.sum() == 0:
            out["maps"].append(None)
            continue
        unk = [(r, c) for r in range(P) for c in range(P) if M[r, c] != 1]
        idx = {q: i for i, q in enumerate(unk)}
        A = np.zeros((len(unk), len(unk)))
        b = np.zeros(len(unk))
        for i, (r, c) in enumerate(unk):
            for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                rr, cc = r + dr, c + dc
                if 0 <= rr < P and 0 <= cc < P:
                    A[i, i] += 1
                    if M[rr, cc] == 1:
                        b[i] += V[rr, cc]
                    else:
                        A[i, idx[(rr, cc)]] -= 1
        Vs = V.copy()
        if unk:
            x = np.linalg.solve(A, b)
            for i, q in enumerate(unk):
                Vs[q] = x[i]
        bV = RegularGridInterpolator((g, g), Vs, method="linear")(pts).reshape(N, N)
        bM = RegularGridInterpolator((g, g), M, method="linear")(pts).reshape(N, N)
        rec_ = {"Vs": Vs.tolist(), "bV": bV.tolist(), "bM": bM.tolist()}
        if mc["smooth_um"] > 0:
            sigma = mc["smooth_um"] / ps
            rec_["gV"] = gaussian_filter(bV, sigma, mode="reflect", truncate=4.0).tolist()
        out["maps"].append(rec_)
    # ---------------------------------------------------------------- the whole well
    for wc in C["wells"]:
        v = np.asarray([x for x in wc["values"] if x is not None], dtype=np.float64)   # the electrodes where it is defined
        if v.size == 0:
            out["wells"].append(None)
            continue
        q = np.quantile(v, [0.25, 0.5, 0.75])   # contract C8: numpy.quantile, default linear
        cnt, edges = np.histogram(v, bins=20)
        out["wells"].append({"q": [float(x) for x in q], "counts": cnt.astype(int).tolist(), "edges": edges.tolist()})
    # ---------------------------------------------------------------- the kernel density (A4) and the box plots (A7)
    from scipy.stats import gaussian_kde
    from matplotlib.cbook import boxplot_stats
    out["kde"], out["boxes"], out["env"] = [], [], []
    for kc in C["kde"]:
        v = np.asarray([x for x in kc["values"] if x is not None], dtype=np.float64)
        if v.size < 2 or np.unique(v).size < 2:
            out["kde"].append(None)
            continue
        kd = gaussian_kde(v, bw_method=kc["c"] * v.size ** (-1 / 5))
        xs = np.linspace(v.min(), v.max(), 31)
        out["kde"].append({"xs": xs.tolist(), "f": kd(xs).tolist(), "h": float(np.sqrt(kd.covariance[0, 0]))})
    for bc in C["boxes"]:
        v = np.asarray([x for x in bc["values"] if x is not None], dtype=np.float64)
        if v.size == 0:
            out["boxes"].append(None)
            continue
        q1, med, q3 = np.quantile(v, [0.25, 0.5, 0.75])
        st_ = boxplot_stats(v, whis=1.5)[0]
        out["boxes"].append({"numpy": [float(q1), float(med), float(q3)], "mpl": {k2: (float(st_[k2]) if np.ndim(st_[k2]) == 0 else [float(x) for x in st_[k2]])
                                                                                 for k2 in ("q1", "med", "q3", "whislo", "whishi", "fliers", "iqr")}})
    # ---------------------------------------------------------------- the envelope (A2): the saved preprocessed recordings, read back
    import spikeinterface.core as sic
    for ec in C["env"]:
        rd = D["recordings"][ec["rec"]]
        sv = sic.load(rd["env"]["folder"])
        n, Cc = int(rd["recording"]["n_samples"]), int(ec["cols"])
        tr = sv.get_traces().astype(np.float32)
        bnd = [(j * n) // Cc for j in range(Cc + 1)]
        env = np.stack([np.stack([tr[bnd[j]:bnd[j + 1]].min(axis=0), tr[bnd[j]:bnd[j + 1]].max(axis=0)], axis=1) for j in range(Cc)], axis=1)   # (channels, C, 2)
        w = ec["win"]
        out["env"].append({"env": env.astype(np.float64).tolist(), "win": tr[w["k0"]:w["k0"] + w["L"]].T.astype(np.float64).tolist() if w else None})
        del tr
    # ---------------------------------------------------------------- R6: the raw traces as a map, from the STORED envelope and samples
    import base64, math, bisect
    out["rawmap"] = []
    for mc in C["rawmap"]:
        rd = D["recordings"][mc["rec"]]; E = rd["env"]; fs = float(rd["recording"]["fs"]); n = int(rd["recording"]["n_samples"]); ids = [int(e) for e in rd["recording"]["ids"]]
        Cc = int(E["cols"]); q = np.frombuffer(base64.b64decode(E["b64"]), dtype="<i2").reshape(len(ids), Cc, 2); sc = [float(x) for x in E["scale"]]
        bnd = [(j * n) // Cc for j in range(Cc + 1)]; W = E["win"]
        if W:
            wq = np.frombuffer(base64.b64decode(W["b64"]), dtype="<i2").reshape(len(ids), int(W["L"])); wsc = [float(x) for x in W["scale"]]
        v0, v1, nc = float(mc["v0"]), float(mc["v1"]), int(mc["ncol"])
        inside = bool(W) and v0 * fs >= W["k0"] - 0.5 and v1 * fs <= W["k0"] + W["L"] + 0.5
        cells = []
        for ci in range(len(ids)):
            row = []
            for j in range(nc):
                if inside:
                    k = math.floor((v0 + (v1 - v0) * (j + 0.5) / nc) * fs + 0.5); k = max(W["k0"], min(W["k0"] + W["L"] - 1, k))
                    row.append(int(wq[ci, k - W["k0"]]) * wsc[ci]); continue
                sa = math.floor((v0 + (v1 - v0) * j / nc) * fs); sb = max(sa + 1, math.floor((v0 + (v1 - v0) * (j + 1) / nc) * fs))
                sa = max(0, min(n - 1, sa)); sb = max(sa + 1, min(n, sb))
                c0 = min(Cc - 1, bisect.bisect_right(bnd, sa) - 1); c1 = max(c0, min(Cc - 1, bisect.bisect_left(bnd, sb) - 1))   # the last column starting at or before sa; the last starting before sb
                mn = min(int(q[ci, k, 0]) * sc[ci] for k in range(c0, c1 + 1)); mx = max(int(q[ci, k, 1]) * sc[ci] for k in range(c0, c1 + 1))
                row.append((mn + mx) / 2)   # R6a: the mid-range
            cells.append(row)
        noise = [float(x) for x in E["noise"]]
        def cl(us):
            s_ = 0.0
            for e in us:
                s_ += noise[ids.index(int(e))]
            return float(E["thr"]) * (s_ / len(us))
        # R6b: A, the largest |voltage| the lines draw for the few electrodes (per pixel column the minimum and the
        # maximum: of the stored samples when the column lies in the window, else of the envelope columns it covers)
        A = 0.0
        for e in mc["few"]:
            ci = ids.index(int(e))
            for j in range(nc):
                sa = math.floor((v0 + (v1 - v0) * j / nc) * fs); sb = max(sa + 1, math.floor((v0 + (v1 - v0) * (j + 1) / nc) * fs))
                sa = max(0, min(n - 1, sa)); sb = max(sa + 1, min(n, sb))
                if W and sa >= W["k0"] and sb <= W["k0"] + W["L"]:
                    vals = [int(wq[ci, k - W["k0"]]) * wsc[ci] for k in range(sa, sb)]
                else:
                    c0 = min(Cc - 1, bisect.bisect_right(bnd, sa) - 1); c1 = max(c0, min(Cc - 1, bisect.bisect_left(bnd, sb) - 1))
                    vals = [int(q[ci, k, 0]) * sc[ci] for k in range(c0, c1 + 1)] + [int(q[ci, k, 1]) * sc[ci] for k in range(c0, c1 + 1)]
                A = max(A, max(abs(x) for x in vals))
        out["rawmap"].append({"inside": inside, "cells": cells, "c_all": cl(ids), "c_few": cl(mc["few"]), "A_few": A})
    import scipy
    import spikeinterface
    out["versions"] = {"numpy": np.__version__, "scipy": scipy.__version__, "spikeinterface": spikeinterface.__version__, "matplotlib": matplotlib.__version__}
    out["agree"] = agree
    json.dump(out, open(os.path.join(HERE, "an_ref.json"), "w"))
    nb = sum(len(r["bd"]) for s in out["stats"] for r in s["rows"].values())
    print("references: maps %d, densities %d, box plots %d (matplotlib %s), raw traces of %d recordings (the whole envelope and the stored windows)" % (len(out["maps"]), len(out["kde"]), len(out["boxes"]), matplotlib.__version__, len(out["env"])))
    print("reference written: %d span x threshold cases (%d bursts; by_definition == ref_port on %d of %d electrode cases), %d trains,"
          " %d ISI cases (+%d through the widget), %d traces, %d maps, %d wells"
          % (len(out["stats"]), nb, agree, len(out["stats"]) * len(ids), len(out["trains"]), len(out["isi"]), len(out["isi_widget"]),
             len(out["traces"]), len(out["maps"]), len(out["wells"])))


if __name__ == "__main__":
    main()
