"""Builds the recordings the data-analysis layout (Analysis.dc.html) works on, with the REAL libraries, and dumps what
they return (D-221).  Usage: node an_planted.js; python3 an_build.py   (writes data/<name>.raw, data/<name>_preprocessed/
and an_data.json)

For each recording of data/planted.json -- culture_01 and culture_02 (the user's recordings of the prototype) and
tutorial (the recording bundled for the tutorials) -- this script:
1. writes the voltage: the data inspector's seeded signal (inspect/inspect_ref.py signal(): seeded Gaussian noise plus
   a biphasic waveform at each planted spike), float32 microvolts, to a binary file (the way a device's file holds a
   recording); the file's annotation says which script wrote it and from which seed;
2. reads it with SpikeInterface 0.106 (BinaryRecordingExtractor, gain 1.0, a probeinterface Probe of the 12 x 12
   patch: x = column * 60 um, y = row * 60 um, square contacts 30 um wide, manufacturer left unset) and applies the
   workbench's chain (contract C15; bench/bench_meta.py chain_of): bandpass_filter(300, 3000 Hz, filter_order=2),
   then common_reference(global, median, one group per probe row);
3. detects the spikes with the package (sbitool.recordings.si.from_recording, schema.DETECTION_DEFAULT) on the chain;
4. saves the preprocessed recording with SpikeInterface's own save (binary, chunks of 1 s): these are "the recording's
   own samples" the raw-traces view shows; embeds, frugally (the frame must stay under 2.5 MB), per electrode the
   minimum and maximum of ENV_COLS columns over the whole span and, for culture_01 and the tutorial recording, the
   samples of one window of WIN_S at full resolution (the deepest zoom), all as 16-bit integers with one scale per
   electrode, base64 (D-221 A2);
5. dumps the Metadata and the State of the chain, each value as Python prints it (contract C16), each key under the
   library's own name (the frame shows plain names from shared/meta_labels.json).
"""
import json
import os
import sys
import pprint
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, "/home/claude/tool")
os.environ.setdefault("SBIX_DIR", "/home/claude/sbix")
M = 0xFFFFFFFF
ENV_COLS = 560                  # columns of the embedded envelope over the whole span (the frame's size budget: 2.5 MB)
WIN_S = 0.06                    # s, the one stored window at full resolution (the deepest zoom)
WINDOW_RECS = ("culture_01", "tutorial")
ORDER = 2                       # the band-pass order (contract C15; the library's default is 5)
BAND = (300.0, 3000.0)          # Hz, the band-pass of the chain (illustrative choice; below Nyquist 5055 Hz)


def h32(a, b, c):               # inspect/inspect_ref.py h32 (inspect_core.js h32)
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


def signal(seed, e, n, planted, fs):   # inspect/inspect_ref.py signal()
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


def fmt(v, depth=0):
    """As the page shows a value (contract C16): Python's repr of what the library returned; a list longer than eight
    items by its type, length and first item; an array by its shape and dtype. The same rule as bench/bench_meta.py fmt."""
    if isinstance(v, np.ndarray):
        if v.size <= 8 and v.ndim <= 2:
            return "array(%s)" % fmt(v.tolist(), depth + 1)
        return "ndarray, shape %s, dtype %s" % (tuple(int(s) for s in v.shape), v.dtype)
    if isinstance(v, np.generic):
        return repr(v.item())
    if isinstance(v, np.dtype):
        return repr(v)
    if isinstance(v, (list, tuple)):
        if len(v) > 8:
            return "%s of %d (%s, ...)" % (type(v).__name__, len(v), fmt(v[0], depth + 1))
        body = ", ".join(fmt(x, depth + 1) for x in v)
        return "[%s]" % body if isinstance(v, list) else "(%s%s)" % (body, "," if len(v) == 1 else "")
    if isinstance(v, dict):
        if len(v) > 8:
            return "dict of %d keys" % len(v)
        return "{%s}" % ", ".join("%r: %s" % (k, fmt(x, depth + 1)) for k, x in v.items())
    if hasattr(v, "get_num_channels") or hasattr(v, "get_contact_count"):
        return "<%s>" % type(v).__name__
    return repr(v)


def plain(o, depth=0):
    """A value of the library as JSON: arrays as lists (long ones cut and said so), numpy scalars as numbers."""
    if isinstance(o, dict):
        return {str(k): plain(v, depth + 1) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [plain(v, depth + 1) for v in o]
    if isinstance(o, np.ndarray):
        if o.dtype == object:
            return [plain(v, depth + 1) for v in o.tolist()]
        return plain(o.tolist(), depth + 1)
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return float(o)
    if isinstance(o, (np.bool_,)):
        return bool(o)
    if isinstance(o, (str, int, float, bool)) or o is None:
        return o
    return str(o)


def build_one(P, spre, pi, BinaryRecordingExtractor, schema, sbsi):
    import base64
    from spikeinterface.preprocessing.pipeline import _make_pipeline_list_from_recording_dict
    name, fs, n, ids = P["name"], float(P["fs"]), int(P["n_samples"]), [int(e) for e in P["ids"]]
    raw_path = os.path.join(HERE, "data", name + ".raw")
    X = np.empty((n, len(ids)), dtype=np.float32)            # microvolts, float32, gain 1.0: the workbench's choices (bench_meta.py)
    for ci, e in enumerate(ids):
        X[:, ci] = signal(P["seed"], e, n, P["planted"][ci], fs).astype(np.float32)
    X.tofile(raw_path)
    del X
    rec = BinaryRecordingExtractor([raw_path], sampling_frequency=fs, dtype="float32", num_channels=len(ids),
                                   channel_ids=ids, gain_to_uV=1.0, offset_to_uV=0.0, time_axis=0, is_filtered=False)
    rec.annotate(written_by="an_build.py, generated from seed %d" % int(P["seed"]))
    probe = pi.Probe(ndim=2, si_units="um")
    pos = np.array([[float(c[1]) * P["pitch_um"], float(c[0]) * P["pitch_um"]] for c in P["coords"]])
    probe.set_contacts(positions=pos, shapes="square", shape_params={"width": 30.0})
    probe.create_auto_shape(probe_type="rect", margin=30.0)
    probe.set_device_channel_indices(np.arange(len(ids)))
    probe.set_contact_ids([str(e) for e in ids])
    rec.set_probe(probe)
    bp = spre.bandpass_filter(rec, freq_min=BAND[0], freq_max=BAND[1], filter_order=ORDER)
    rows = sorted(set(int(r) for r, _ in P["coords"]))
    groups = [[int(e) for e, (r, _) in zip(ids, P["coords"]) if r == q] for q in rows]
    cmr = spre.common_reference(bp, reference="global", operator="median", groups=groups)
    got = sbsi.from_recording(cmr, dict(schema.DETECTION_DEFAULT), name=name)
    assert not got.check(), got.check()
    spikes = [got.spikes[e].astype(int).tolist() for e in ids]
    # the preprocessed recording, saved by the library: the raw-traces view's samples, and their envelope
    folder = os.path.join(HERE, "data", name + "_preprocessed")
    saved = cmr.save(folder=folder, format="binary", chunk_duration="1s", n_jobs=1, progress_bar=False, overwrite=True)
    tr = saved.get_traces().astype(np.float32)                        # (n, channels): the recording's own samples
    # the envelope: ENV_COLS columns over the whole span, column j = samples [floor(j n / C), floor((j + 1) n / C)),
    # its minimum and maximum, as 16-bit integers with one scale per electrode (scale = max |v| / 32767)
    bnd = [(j * n) // ENV_COLS for j in range(ENV_COLS + 1)]
    env = np.empty((len(ids), ENV_COLS, 2), dtype=np.float32)
    for j in range(ENV_COLS):
        blk = tr[bnd[j]:bnd[j + 1]]
        env[:, j, 0], env[:, j, 1] = blk.min(axis=0), blk.max(axis=0)
    esc = np.maximum(np.abs(env.astype(np.float64)).max(axis=(1, 2)), 1e-12) / 32767.0   # float64 throughout (NumPy keeps float32 otherwise)
    envq = np.round(env.astype(np.float64) / esc[:, None, None]).astype("<i2")
    # the deepest zoom: full resolution only in one stored window of WIN_S around the culture's strongest burst
    win = None
    if name in WINDOW_RECS:
        allspk = np.concatenate([np.asarray(s_, dtype=np.int64) for s_ in spikes])
        cnt = np.bincount(allspk // int(0.02 * fs), minlength=n // int(0.02 * fs) + 1)
        centre = int((np.argmax(cnt) + 0.5) * int(0.02 * fs))
        L = int(round(WIN_S * fs))
        k0 = max(0, min(n - L, centre - L // 2))
        ws = tr[k0:k0 + L].T.astype(np.float64)                      # (channels, L)
        wsc = np.maximum(np.abs(ws).max(axis=1), 1e-12) / 32767.0
        wq = np.round(ws / wsc[:, None]).astype("<i2")
        win = {"k0": k0, "L": L, "scale": wsc.tolist(), "b64": base64.b64encode(wq.tobytes()).decode("ascii")}
    # R6: the noise level the detection used (detect_peaks' get_noise_levels, cached by SpikeInterface as the property
    # noise_level_mad_raw, in the recording's units: uV, the gain is 1) and the detection's threshold, for the map's c
    noise = [float(x) for x in cmr.get_property("noise_level_mad_raw")]
    assert [int(c) for c in cmr.get_channel_ids()] == ids and len(noise) == len(ids)
    env_d = {"cols": ENV_COLS, "bounds_rule": "floor(j n / C)", "scale": esc.tolist(), "b64": base64.b64encode(envq.tobytes()).decode("ascii"), "win": win, "folder": folder, "noise": noise, "thr": float(schema.DETECTION_DEFAULT["detect_threshold"])}
    del tr
    R = cmr
    kv = lambda pairs: [[k, fmt(v)] for k, v in pairs]
    keys = list(R.get_property_keys())
    locs = R.get_channel_locations()
    cols = ["get_channel_ids()", "get_channel_locations()"] + ["get_property(%r)" % k for k in keys]
    vals = [R.get_property(k) for k in keys]
    chan = {"cols": cols, "rows": [[fmt(cid), fmt(locs[i].tolist())] + [fmt(v[i]) for v in vals] for i, cid in enumerate(R.get_channel_ids())],
            "property_keys": keys, "calls": kv([("get_property_keys()", keys), ("get_channel_groups()", R.get_channel_groups()),
                                                 ("get_channel_gains()", R.get_channel_gains()), ("get_channel_offsets()", R.get_channel_offsets())])}
    pr = R.get_probe()
    probe_d = kv([("type(get_probe()).__name__", type(pr).__name__), ("get_probe().manufacturer", pr.manufacturer), ("get_probe().model_name", pr.model_name),
                  ("get_probe().si_units", pr.si_units), ("get_probe().ndim", pr.ndim), ("get_probe().get_contact_count()", pr.get_contact_count()),
                  ("get_probe().contact_shapes", sorted(set(str(x) for x in pr.contact_shapes))), ("get_probe().contact_shape_params", pr.contact_shape_params[0]),
                  ("get_probe().probe_planar_contour", pr.probe_planar_contour.tolist()), ("get_probe().device_channel_indices", pr.device_channel_indices),
                  ("get_probe().annotations", dict(pr.annotations))])
    recd = kv([("type(recording).__name__", type(R).__name__), ("get_num_channels()", R.get_num_channels()), ("get_num_segments()", R.get_num_segments()),
               ("get_num_samples()", R.get_num_samples()), ("get_sampling_frequency()", R.get_sampling_frequency()), ("get_total_duration()", R.get_total_duration()),
               ("get_dtype()", R.get_dtype()), ("get_total_memory_size()", R.get_total_memory_size()), ("has_scaleable_traces()", R.has_scaleable_traces()),
               ("get_start_time()", R.get_start_time()), ("has_time_vector()", R.has_time_vector()), ("is_filtered()", R.is_filtered())])
    ann = kv([("get_annotation(%r)" % k, R.get_annotation(k)) for k in R.get_annotation_keys()])

    def flat(o, pre, out):
        for k, v in o.items():
            key = pre + "." + k if pre else k
            if isinstance(v, dict) and v and len(v) <= 12 and not k.endswith("properties"):
                flat(v, key, out)
            else:
                out.append([key, fmt(v)])
        return out
    prov = flat(R.to_dict(include_annotations=True, include_properties=False, recursive=True, relative_to=None), "", [])
    chain, node = [], R
    while node is not None:
        d = node.to_dict(include_annotations=False, include_properties=False, recursive=False)
        chain.append({"class": type(node).__name__, "module": d["class"], "is_filtered": fmt(node.get_annotation("is_filtered"))})
        node = node.get_parent()
    chain.reverse()
    jpath = os.path.join(HERE, "data", name + "_chain.json")
    R.dump_to_json(jpath)
    pp = spre.get_preprocessing_list_from_file(jpath)
    assert json.dumps(plain(pp)) == json.dumps(plain(_make_pipeline_list_from_recording_dict(R.to_dict(recursive=True)))), "two readings of the chain differ"
    # contract C4: the list form, [{name, params}], innermost step first, as the library accepts it
    assert isinstance(pp, list) and [q["name"] for q in pp] == ["bandpass_filter", "common_reference"], pp
    assert all(set(q) == {"name", "params"} for q in pp), pp
    assert pp[0]["params"]["filter_order"] == ORDER and pp[1]["params"]["groups"] == groups and pp[1]["params"]["operator"] == "median"
    again = spre.apply_preprocessing_pipeline(rec, pp)
    a0, a1 = int(4.0 * fs), int(4.5 * fs)
    diff = float(np.max(np.abs(again.get_traces(start_frame=a0, end_frame=a1) - cmr.get_traces(start_frame=a0, end_frame=a1))))
    assert diff == 0.0, "the list form does not rebuild the chain: %g" % diff
    steps = [{"name": q["name"], "params": [[k, fmt(v)] for k, v in q["params"].items()]} for q in pp]
    return {"recording": {"name": name, "file": os.path.basename(raw_path), "path": os.path.dirname(raw_path), "seed": P["seed"], "fs": fs, "n_samples": n,
                          "T_rec": n / fs, "ids": ids, "coords": P["coords"], "spikes": spikes, "grid_width": P["grid_width"], "index_base": P["index_base"],
                          "pitch_um": P["pitch_um"], "P": P["P"], "kind": "voltage"},
            "env": env_d,
            "meta": {"recording": recd, "channels": chan, "annotations": ann, "probe": probe_d, "provenance": prov},
            "state": {"chain": chain, "steps": steps, "pipeline_list": plain(pp), "pipeline_repr": pprint.pformat(pp, width=110, compact=True, sort_dicts=False),
                      "rebuilt_by_apply_preprocessing_pipeline": diff == 0.0}}


def main():
    import probeinterface as pi
    import spikeinterface
    import spikeinterface.preprocessing as spre
    from spikeinterface.core import BinaryRecordingExtractor
    from sbitool import schema
    from sbitool.recordings import si as sbsi
    t_start = time.time()
    PL = json.load(open(os.path.join(HERE, "data", "planted.json")))
    recs = []
    for P in PL:
        r = build_one(P, spre, pi, BinaryRecordingExtractor, schema, sbsi)
        recs.append(r)
        w = r["env"]["win"]
        print("an_build: %s, %d electrodes, %d spikes detected on the chain %s (planted %d); envelope %d columns (int16); full resolution %s"
              % (r["recording"]["name"], len(r["recording"]["ids"]), sum(len(s) for s in r["recording"]["spikes"]), " -> ".join(c["class"] for c in r["state"]["chain"]),
                 sum(len(s) for s in P["planted"]), ENV_COLS, "samples %d to %d" % (w["k0"], w["k0"] + w["L"]) if w else "none"))
    out = {"recordings": recs, "detection": dict(schema.DETECTION_DEFAULT), "band_hz": list(BAND), "filter_order": ORDER, "gain_to_uV": 1.0,
           "versions": {"spikeinterface": spikeinterface.__version__, "probeinterface": pi.__version__, "numpy": np.__version__}}
    json.dump(out, open(os.path.join(HERE, "an_data.json"), "w"))
    print("an_data.json: %d recordings; %.1f s" % (len(recs), time.time() - t_start))


if __name__ == "__main__":
    main()
