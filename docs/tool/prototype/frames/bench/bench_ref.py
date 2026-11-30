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
from sbitool import export, session, windows  # noqa: E402
from scipy.interpolate import RegularGridInterpolator  # noqa: E402
from scipy.ndimage import gaussian_filter  # noqa: E402
sys.path.insert(0, "/home/claude/tool/docs/tool/checks")
import burst_definition_check as BDC  # noqa: E402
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


# G4b: a dumped value as a person would write it (guided and standard layers). Written here independently of the
# frame, from Python's own reading of the value (ast.literal_eval), so that the check compares two derivations.
THIN = "\u2009"
DT = {"<f4": "float32", "<f8": "float64", "<f2": "float16", "<i2": "int16", "<i4": "int32", "<i8": "int64", "<u2": "uint16", "<u4": "uint32", "|u1": "uint8", "|i1": "int8"}


def pnum(x):
    if isinstance(x, bool):
        return "yes" if x else "no"
    if isinstance(x, int):
        return "{:,}".format(x).replace(",", THIN) if abs(x) >= 1000 else str(x)
    if float("%.6g" % x) == x:
        r = repr(x)
        return r[:-2] if r.endswith(".0") else r
    return "%#.6g" % x


def is_path(v):
    return isinstance(v, str) and (v.startswith("/") or v.startswith("<sbitool>")) and "/" in v


def pscalar(v):
    if v is None:
        return "—"
    if isinstance(v, (bool, int, float)):
        return pnum(v)
    if isinstance(v, tuple) and len(v) == 2 and v[0] == "__dtype__":
        return v[1]
    if isinstance(v, str):
        if v in DT:
            return DT[v]
        if v.startswith("<U"):
            return "text"
        return v
    return None


def plain_value(key, raw):
    """{'t': text} or {'path': path} or {'rows': [[key, text], ...]}"""
    import ast
    import re
    m = re.match(r"^ndarray, shape \((\d+),\), dtype (\S+)$", raw)
    if m:
        return {"t": pnum(int(m.group(1))) + (" times" if "times" in key else " values")}
    m = re.match(r"^list of (\d+) \(list of (\d+) ", raw)
    if m:
        return {"t": "%s lists of %s values" % (m.group(1), m.group(2))}
    m = re.match(r"^dict of (\d+) keys$", raw)
    if m:
        return {"t": pnum(int(m.group(1))) + " entries"}
    m = re.match(r"^\[dict of (\d+) keys\]$", raw)
    if m:
        return {"t": "1 entry of %s fields" % m.group(1)}
    v = ast.literal_eval(re.sub(r"dtype\('([^']*)'\)", r"('__dtype__', '\1')", raw))

    def inner(x):
        s1 = pscalar(x)
        if s1 is not None:
            return s1
        if isinstance(x, (list, tuple)):
            if not x:
                return "—"
            if all(pscalar(y) is not None for y in x) and len(x) <= 4:
                return ", ".join(pscalar(y) for y in x)
            if all(isinstance(y, (list, tuple)) for y in x):
                return "%s points" % pnum(len(x))
            return "%s values" % pnum(len(x))
        if isinstance(x, dict):
            return "—" if not x else "%s entries" % pnum(len(x))
        raise ValueError(raw)
    if is_path(v):
        return {"path": v}
    if isinstance(v, (list, tuple)) and len(v) == 1 and is_path(v[0]):
        return {"path": v[0]}
    if isinstance(v, dict) and v:
        return {"rows": [[str(k), inner(x)] for k, x in v.items()]}
    if isinstance(v, tuple) and "shape" in key and v and v[0] != "__dtype__":
        return {"t": " × ".join(pscalar(y) for y in v)}
    return {"t": inner(v)}


def plain_table(M):
    out = {}
    for name, r in M["recs"].items():
        T = out[name] = {"items": {}, "args": {}}
        if r["kind"] == "raw":
            for g in ("recording", "annotations", "probe", "provenance"):
                for it in r["raw"][g]:
                    T["items"][g + "|" + it["key"]] = plain_value(it["key"], it["value"])
            for it in r["raw"]["channels"]["calls"]:
                T["items"]["channels|" + it["key"]] = plain_value(it["key"], it["value"])
            for ch in r["chains"].values():
                for st in ch["steps"]:
                    for a in st["args"]:
                        T["args"][a["key"] + "|" + a["value"]] = plain_value(a["key"], a["value"])
        else:
            for it in r["trains"]:
                T["items"]["recording|" + it["key"]] = plain_value(it["key"], it["value"])
    return out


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

    # the statistics: the real Session.statistics (its method on a session holding the frame's trains), the mean ISI,
    # the bursts by the definition and by the port of sjemea's mi.find.bursts (burst_definition_check.py)
    R["stats"] = []
    for S in C.get("stats", []):
        ses = session.Session.__new__(session.Session)
        ses._fs, ses._duration = float(S["fs"]), float(S["T"])
        ses._ids = sorted(int(e) for e in S["ids"])
        ses._times = {int(e): np.asarray(t, dtype=np.float64) / ses._fs for e, t in zip(S["ids"], S["trains"])}
        st = ses.statistics(S["t0"], S["t1"])
        par = S["par"]
        worst, bad_bursts, n_bursts, n_ref = 0.0, 0, 0, 0
        for e, js in zip(S["ids"], S["js"]):
            py = st[int(e)]
            t = ses._in_span(int(e), S["t0"], S["t1"])
            if py["n"] != js["n"]:
                worst = float("inf")
            worst = max(worst, abs(py["rate_hz"] - js["rate"]) / max(abs(py["rate_hz"]), 1e-300))
            if (py["isi_cv"] is None) != (js["cv"] is None):
                worst = float("inf")
            elif py["isi_cv"] is not None:
                worst = max(worst, abs(py["isi_cv"] - js["cv"]) / max(abs(py["isi_cv"]), 1e-300))
            mi = float((t[-1] - t[0]) / (t.size - 1)) if t.size >= 2 else None   # contract C7
            if (mi is None) != (js["meanIsi"] is None):
                worst = float("inf")
            elif mi is not None:
                worst = max(worst, abs(mi - js["meanIsi"]) / mi)
            bd = [list(b) for b in BDC.by_definition(t, par["a"], par["b"], par["g"], par["dmin"], par["m"])]
            rp = [list(b) for b in BDC.ref_port(list(t), par["a"], par["b"], par["g"], par["dmin"], par["m"])[0]]
            bad_bursts += int(bd != js["bursts"]) + int(rp != js["bursts"])
            n_bursts += len(bd)
            k, rate, frac = BDC.statistics(t, bd, S["t0"], S["t1"])
            if k != js["burstCount"] or abs(rate - js["burstRate"]) > 1e-12 * max(1.0, rate):
                worst = float("inf")
            if (js["burstFrac"] is None) != (t.size == 0) or (t.size and abs(frac - js["burstFrac"]) > 1e-12):
                worst = float("inf")
        R["stats"].append({"tag": S["tag"], "worst_rel": worst, "burst_mismatch": bad_bursts, "bursts": n_bursts, "electrodes": len(S["ids"])})
        print("%-58s %3d electrodes: statistics rel %.1e; bursts %d, mismatches vs by_definition and ref_port %d"
              % (S["tag"], len(S["ids"]), worst, n_bursts, bad_bursts))
    # the maps: scipy's RegularGridInterpolator (linear) on the grid, gaussian_filter as the normalised convolution
    R["maps"] = []
    for M in C.get("maps", []):
        P, sub = M["P"], M["sub"]
        G = np.array([[np.nan if v is None else v for v in row] for row in M["G"]], dtype=np.float64)
        N = (P - 1) * sub + 1
        ax = np.arange(P, dtype=np.float64)
        pts = np.stack(np.meshgrid(np.arange(N) / sub, np.arange(N) / sub, indexing="ij"), axis=-1).reshape(-1, 2)
        img = RegularGridInterpolator((ax, ax), G, method="linear")(pts).reshape(N, N)
        js = np.array([[np.nan if v is None else v for v in row] for row in M["img"]], dtype=np.float64)
        same_holes = bool(np.array_equal(np.isnan(img), np.isnan(js)))
        ok = ~np.isnan(img)
        rel_i = float(np.max(np.abs(img[ok] - js[ok]) / np.maximum(np.abs(img[ok]), 1e-300))) if ok.any() else 0.0
        rel_s, holes_s, rel_g = 0.0, True, 0.0
        if M["sm"] is not None:
            V, Mk = np.where(ok, img, 0.0), ok.astype(np.float64)
            GV = gaussian_filter(V, M["sigma"], mode="reflect", truncate=4.0)
            GM = gaussian_filter(Mk, M["sigma"], mode="reflect", truncate=4.0)
            jv, jm = np.array(M["GV"], dtype=np.float64), np.array(M["GM"], dtype=np.float64)
            rel_g = max(float(np.max(np.abs(GV - jv)) / max(np.max(np.abs(GV)), 1e-300)), float(np.max(np.abs(GM - jm)) / max(np.max(np.abs(GM)), 1e-300)))
            with np.errstate(invalid="ignore", divide="ignore"):
                sm = np.where(ok & (GM >= 0.5), GV / GM, np.nan)   # contract C2
            jss = np.array([[np.nan if v is None else v for v in row] for row in M["sm"]], dtype=np.float64)
            holes_s = bool(np.array_equal(np.isnan(sm), np.isnan(jss)))
            o2 = ~np.isnan(sm)
            rel_s = float(np.max(np.abs(sm[o2] - jss[o2]) / np.maximum(np.abs(sm[o2]), 1e-300))) if o2.any() else 0.0
        R["maps"].append({"tag": M["tag"], "interp_rel": rel_i, "holes": same_holes and holes_s,
                          "n_holes": int(np.isnan(img).sum()), "n": int(img.size)})
    print("maps: %d cases, interpolation vs RegularGridInterpolator max rel %.2e, holes identical in all: %s"
          % (len(R["maps"]), max(m["interp_rel"] for m in R["maps"]), all(m["holes"] for m in R["maps"])))
    R["quant"] = []
    for Q in C.get("quant", []):
        v = np.array([x for x in Q["vals"] if x is not None], dtype=np.float64)
        q = np.percentile(v, [25, 50, 75]) if v.size else [None] * 3
        R["quant"].append({"n": int(v.size), "rel": max(abs(a - b) / max(abs(a), 1e-300) for a, b in zip(q, (Q["q1"], Q["med"], Q["q3"]))) if v.size else 0.0})

    # the map across removed electrodes: the fill against numpy.linalg.solve of the linear system, the bilinear colour
    # and opacity fields against RegularGridInterpolator, the smoothed ones against gaussian_filter
    R["fills"] = []
    for F in C.get("fills", []):
        P, sub = F["P"], F["sub"]
        G = np.array([[np.nan if v is None else v for v in row] for row in F["G"]], dtype=np.float64)
        rem = [(r, c) for r in range(P) for c in range(P) if np.isnan(G[r, c])]
        ix = {q: i for i, q in enumerate(rem)}
        A = np.zeros((len(rem), len(rem))); b = np.zeros(len(rem))
        for (r, c), i in ix.items():
            for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                y, x = r + dr, c + dc
                if 0 <= y < P and 0 <= x < P:
                    A[i, i] += 1
                    if np.isnan(G[y, x]):
                        A[i, ix[(y, x)]] -= 1
                    else:
                        b[i] += G[y, x]
        V = G.copy()
        if rem:
            sol = np.linalg.solve(A, b)
            for (r, c), i in ix.items():
                V[r, c] = sol[i]
        M = (~np.isnan(G)).astype(np.float64)
        ax = np.arange(P, dtype=np.float64); N = (P - 1) * sub + 1
        pts = np.stack(np.meshgrid(np.arange(N) / sub, np.arange(N) / sub, indexing="ij"), axis=-1).reshape(-1, 2)
        col = RegularGridInterpolator((ax, ax), V, method="linear")(pts).reshape(N, N)
        alp = RegularGridInterpolator((ax, ax), M, method="linear")(pts).reshape(N, N)
        if F["sigma"] > 0:
            col = gaussian_filter(col, F["sigma"])   # round 3, R1: the opacity is never smoothed
        jsV, jsC, jsA = (np.array(F[k], dtype=np.float64) for k in ("V", "color", "alpha"))
        rr = lambda a, b2: float(np.max(np.abs(a - b2)) / max(np.max(np.abs(b2)), 1e-300))
        R["fills"].append({"tag": F["tag"], "fill_rel": rr(jsV, V), "color_rel": rr(jsC, col), "alpha_rel": rr(jsA, alp), "removed": len(rem),
                           "within": bool(np.all(V[np.isnan(G)] >= np.nanmin(G) - 1e-12) and np.all(V[np.isnan(G)] <= np.nanmax(G) + 1e-12)) if rem else True})
    print("fills: %d cases, fill vs numpy.linalg.solve max rel %.2e, colour field %.2e, opacity field %.2e"
          % (len(R["fills"]), max(f["fill_rel"] for f in R["fills"]), max(f["color_rel"] for f in R["fills"]), max(f["alpha_rel"] for f in R["fills"])))
    # the density against scipy.stats.gaussian_kde; the histogram against numpy.histogram (sturges); the box plots
    # against numpy.quantile and matplotlib.cbook.boxplot_stats
    from scipy.stats import gaussian_kde
    R["kdes"] = []
    for K in C.get("kdes", []):
        x = np.asarray(K["x"], dtype=np.float64); out = {"n": int(x.size)}
        if K["f"] is None:
            out["ok"] = x.size < 2 or np.unique(x).size < 2
        else:
            f = gaussian_kde(x, bw_method=K["c"] * x.size ** (-1 / 5))(np.asarray(K["ts"]))
            out["rel"] = float(np.max(np.abs(f - np.asarray(K["f"]))) / max(np.max(np.abs(f)), 1e-300)); out["ok"] = out["rel"] <= 1e-9
        if x.size:
            h = np.histogram(x, bins="sturges")[0].tolist()
            out["hist_ok"] = h == K["counts"]
        R["kdes"].append(out)
    try:
        from matplotlib.cbook import boxplot_stats
        mpl = True
    except ImportError:
        mpl = False
    R["boxes"] = []
    for Bx in C.get("boxes", []):
        x = np.asarray(Bx["x"], dtype=np.float64); b = Bx["box"]; q1, med, q3 = np.quantile(x, [0.25, 0.5, 0.75])
        ok = abs(q1 - b["q1"]) <= 1e-12 * max(1, abs(q1)) and abs(med - b["med"]) <= 1e-12 * max(1, abs(med)) and abs(q3 - b["q3"]) <= 1e-12 * max(1, abs(q3))
        if mpl:
            s = boxplot_stats(x, whis=1.5)[0]
            ok = ok and abs(s["whislo"] - b["whislo"]) <= 1e-12 * max(1, abs(s["whislo"])) and abs(s["whishi"] - b["whishi"]) <= 1e-12 * max(1, abs(s["whishi"])) \
                and sorted(np.asarray(s["fliers"]).tolist()) == sorted(b["fliers"]) and abs(s["med"] - b["med"]) <= 1e-12 * max(1, abs(med))
        R["boxes"].append({"ok": bool(ok), "n": int(x.size)})
    R["matplotlib"] = mpl
    print("densities %d (all within 1e-9 of gaussian_kde: %s; histograms equal numpy's: %s); box plots %d equal numpy%s: %s"
          % (len(R["kdes"]), all(k["ok"] for k in R["kdes"]), all(k.get("hist_ok", True) for k in R["kdes"]), len(R["boxes"]), " and matplotlib.cbook.boxplot_stats" if mpl else "", all(b["ok"] for b in R["boxes"])))
    # R6a: the raw-trace map's cells: the mid-range (min + max) / 2 of the envelope buckets each pixel column covers
    R["mids"] = []
    for Q in C.get("mids", []):
        env, fs2, ta, tl, cols = Q["env"], Q["fs"], Q["ta"], Q["tl"], Q["cols"]
        mn, mx = np.array(env["min"], dtype=np.float64), np.array(env["max"], dtype=np.float64)
        ref = []
        for c in range(cols):
            ja = int(np.floor(((ta + c / cols * tl) * fs2 - env["s0"]) / env["bk"]))
            jb = max(ja + 1, int(np.floor(((ta + (c + 1) / cols * tl) * fs2 - env["s0"]) / env["bk"])))
            a, b = max(0, ja), min(len(mn), jb)
            ref.append((mn[a:b].min() + mx[a:b].max()) / 2 if b > a else None)
        js = Q["u"]
        same_holes = all((x is None) == (y is None) for x, y in zip(ref, js))
        err = max([abs(x - y) / max(abs(x), 1e-300) for x, y in zip(ref, js) if x is not None and y is not None] or [0.0])
        R["mids"].append({"n": cols, "rel": err, "holes": same_holes, "multi": bool(tl * fs2 / cols > env["bk"])})
    modes_ok = all(m["auto"] == ("line" if m["n"] <= 64 else "map") and m["line"] == "line" and m["map"] == "map" for m in C.get("modes", []))
    R["modes_ok"] = modes_ok
    print("map cells (R6a): %d rows, mid-range vs numpy max rel %.2e, holes identical: %s; the mode by SpikeInterface's rule (<= 64 lines): %s"
          % (len(R["mids"]), max([m["rel"] for m in R["mids"]] or [0]), all(m["holes"] for m in R["mids"]), modes_ok))
    R["plain"] = plain_table(json.load(open(os.path.join(HERE, "bench_meta.json"))))
    print("plain values (G4b): %d items and %d arguments read with ast.literal_eval" % (sum(len(t["items"]) for t in R["plain"].values()), sum(len(t["args"]) for t in R["plain"].values())))
    json.dump(R, open(os.path.join(HERE, "bench_ref.json"), "w"))
    print("reference written: filters %d, refs %d, detect %d, traces %d, partitions %d, windows %d, bank comparisons %d"
          % tuple(len(R[k]) for k in ("filters", "refs", "detect", "traces", "parts", "windows", "vs")))


if __name__ == "__main__":
    main()
