"""Builds the recording the data-analysis layout (Analysis.dc.html) analyses, with the REAL libraries, and dumps what
they return.  Usage: node an_planted.js; python3 an_build.py   (writes data/culture_01.raw and an_data.json)

1. The raw voltage: the data inspector's illustrative signal of culture_01 (inspect/inspect_ref.py signal(): a NumPy
   port of inspect_core.js v / signal, seeded Gaussian noise plus a biphasic waveform at each planted spike), here
   written as int16 counts of 0.1 uV (round(v / 0.1)) to a binary file, the way a device's file holds a recording.
2. SpikeInterface 0.106: BinaryRecordingExtractor on that file (channel ids = the electrode ids, gain_to_uV 0.1),
   a probeinterface Probe of the 12 x 12 patch (x = column * 60 um, y = row * 60 um, square contacts 30 um wide),
   then the chain spikeinterface.preprocessing.bandpass_filter(300, 3000 Hz) -> common_reference(global, median).
   These two steps are PROPOSED for the tool (sbitool applies none; raw_bandpass_hz, raw_reference): here they are
   the preprocessing that produced what the analysis reads.
3. The spike trains: sbitool.recordings.si.from_recording(chain, schema.DETECTION_DEFAULT) -- the package's own
   detection (detect_peaks by_channel, noise on SpikeInterface's random chunks, seed NOISE_SEED) on the chain.
4. The Metadata page: what the chain's last recording exposes through SpikeInterface's API (recording, channels with
   get_property_keys(), annotations, probe, to_dict()); the State page: the chain read back with get_parent(), the
   annotation is_filtered at each level, and the list form of the chain (dump_to_json ->
   spikeinterface.preprocessing.get_preprocessing_list_from_file), checked by apply_preprocessing_pipeline on the raw
   recording giving the same chain.
"""
import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, "/home/claude/tool")
os.environ.setdefault("SBIX_DIR", "/home/claude/sbix")
M = 0xFFFFFFFF
NAME = "culture_01"
GAIN = 0.1                      # uV per count of the file (illustrative)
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


def main():
    import probeinterface as pi
    import spikeinterface
    import spikeinterface.preprocessing as spre
    from spikeinterface.core import BinaryRecordingExtractor
    from sbitool import schema
    from sbitool.recordings import si as sbsi
    t_start = time.time()
    P = json.load(open(os.path.join(HERE, "data", "planted.json")))
    fs, n, ids = float(P["fs"]), int(P["n_samples"]), [int(e) for e in P["ids"]]
    raw_path = os.path.join(HERE, "data", "culture_01.raw")
    X = np.empty((n, len(ids)), dtype=np.int16)
    for ci, e in enumerate(ids):
        v = signal(P["seed"], e, n, P["planted"][ci], fs)
        X[:, ci] = np.clip(np.round(v / GAIN), -32768, 32767).astype(np.int16)
    X.tofile(raw_path)
    rec = BinaryRecordingExtractor([raw_path], sampling_frequency=fs, dtype="int16", num_channels=len(ids),
                                   channel_ids=ids, gain_to_uV=GAIN, offset_to_uV=0.0, time_axis=0, is_filtered=False)
    probe = pi.Probe(ndim=2, si_units="um", manufacturer="illustrative", model_name="12 x 12 patch, pitch 60 um")
    pos = np.array([[float(c[1]) * P["pitch_um"], float(c[0]) * P["pitch_um"]] for c in P["coords"]])
    probe.set_contacts(positions=pos, shapes="square", shape_params={"width": 30.0})
    probe.create_auto_shape(probe_type="rect", margin=30.0)
    probe.set_device_channel_indices(np.arange(len(ids)))
    probe.set_contact_ids([str(e) for e in ids])
    probe.annotate(note="illustrative probe of the prototype")
    rec.set_probe(probe)
    bp = spre.bandpass_filter(rec, freq_min=BAND[0], freq_max=BAND[1])
    cmr = spre.common_reference(bp, reference="global", operator="median")
    got = sbsi.from_recording(cmr, dict(schema.DETECTION_DEFAULT), name=NAME)
    assert not got.check(), got.check()
    spikes = [got.spikes[e].astype(int).tolist() for e in ids]
    # ---------------------------------------------------------------- the Metadata page: what the object exposes
    R = cmr
    locs = R.get_channel_locations()
    chan = {"channel_ids": plain(R.get_channel_ids()), "property_keys": list(R.get_property_keys()),
            "properties": {k: plain(R.get_property(k)) for k in R.get_property_keys()},
            "location": plain(locs)}
    pr = R.get_probe()
    probe_d = {"class": type(pr).__name__, "manufacturer": pr.manufacturer, "model_name": pr.model_name, "si_units": pr.si_units,
               "ndim": pr.ndim, "get_contact_count()": int(pr.get_contact_count()), "contact_shapes": plain(np.unique(pr.contact_shapes)),
               "contact_shape_params": plain(pr.contact_shape_params[0]), "probe_planar_contour": plain(pr.probe_planar_contour),
               "device_channel_indices": plain(pr.device_channel_indices), "contact_ids": plain(pr.contact_ids),
               "annotations": plain(pr.annotations), "get_probegroup() probes": len(R.get_probegroup().probes)}
    recd = {"class": type(R).__name__, "get_num_channels()": int(R.get_num_channels()), "get_num_segments()": int(R.get_num_segments()),
            "get_num_samples()": int(R.get_num_samples()), "get_sampling_frequency()": float(R.get_sampling_frequency()),
            "get_total_duration()": float(R.get_total_duration()), "get_dtype()": str(R.get_dtype()),
            "get_total_memory_size()": int(R.get_total_memory_size()), "has_scaleable_traces()": bool(R.has_scaleable_traces()),
            "get_start_time()": float(R.get_start_time()), "has_time_vector()": bool(R.has_time_vector()),
            "has_probe()": bool(R.has_probe()), "is_binary_compatible()": bool(R.is_binary_compatible())}
    ann = {k: plain(R.get_annotation(k)) for k in R.get_annotation_keys()}
    prov = plain(R.to_dict(include_annotations=True, include_properties=False, recursive=True, relative_to=None))
    # ---------------------------------------------------------------- the State page: the chain, read from the object
    chain, node = [], R
    while node is not None:
        d = node.to_dict(include_annotations=False, include_properties=False, recursive=False)
        kw = {k: plain(v) for k, v in d["kwargs"].items() if k not in ("recording", "parent_recording")}
        chain.append({"class": type(node).__name__, "module": d["class"], "kwargs": kw, "is_filtered": bool(node.get_annotation("is_filtered"))})
        node = node.get_parent()
    chain.reverse()
    jpath = os.path.join(HERE, "data", "chain.json")
    R.dump_to_json(jpath)
    pp = spre.get_preprocessing_list_from_file(jpath)
    # contract C4: the list form, [{name, params}], innermost step first, as the library accepts it
    assert isinstance(pp, list) and [q["name"] for q in pp] == ["bandpass_filter", "common_reference"], pp
    assert all(set(q) == {"name", "params"} for q in pp), pp
    again = spre.apply_preprocessing_pipeline(rec, pp)
    same = [n2.to_dict(recursive=False)["kwargs"] for n2 in (again, again.get_parent())]
    want = [n2.to_dict(recursive=False)["kwargs"] for n2 in (cmr, bp)]
    strip = lambda kw: json.dumps({k: plain(v) for k, v in kw.items() if k != "recording"}, sort_keys=True)
    assert [strip(a) for a in same] == [strip(b) for b in want], "the list form does not rebuild the chain"
    out = {"recording": {"name": NAME, "file": os.path.basename(raw_path), "seed": P["seed"], "fs": fs, "n_samples": n, "T_rec": n / fs, "ids": ids,
                         "coords": P["coords"], "spikes": spikes, "grid_width": P["grid_width"], "index_base": P["index_base"],
                         "pitch_um": P["pitch_um"], "P": P["P"], "source": plain(got.source)},
           "detection": dict(schema.DETECTION_DEFAULT), "band_hz": list(BAND), "gain_to_uV": GAIN,
           "meta": {"recording": recd, "channels": chan, "annotations": ann, "probe": probe_d, "provenance": prov},
           "state": {"chain": chain, "pipeline_list": plain(pp), "rebuilt_by_apply_preprocessing_pipeline": True},
           "versions": {"spikeinterface": spikeinterface.__version__, "probeinterface": pi.__version__, "numpy": np.__version__},
           "raw_path": raw_path}
    json.dump(out, open(os.path.join(HERE, "an_data.json"), "w"))
    print("an_data.json: %s, %d electrodes, %d spikes detected on the chain %s (planted %d); %.1f s"
          % (NAME, len(ids), sum(len(s) for s in spikes), " -> ".join(c["class"] for c in chain),
             sum(len(s) for s in P["planted"]), time.time() - t_start))


if __name__ == "__main__":
    main()
