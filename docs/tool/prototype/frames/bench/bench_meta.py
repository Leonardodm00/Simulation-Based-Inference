"""The Metadata and State pages of the workbench, dumped from REAL SpikeInterface objects (D-218).

For every recording of the two illustrative folders the frame offers (bench_signal.js writes the frame's own seeded raw
voltage, bench_core voltageSpan, every electrode of the drawn 12 x 12 patch, float32, to a scratch file), this script:
  - wraps the signal in spikeinterface.core.NumpyRecording (a numpy.memmap of the file: nothing is copied), with the
    electrode ids as channel ids, a probeinterface Probe on the frame's grid and pitch (x = column x pitch,
    y = row x pitch [um]; square contacts of 30 um; the planar contour of create_auto_shape("rect"); device channel
    indices 0 .. C - 1) and the gains to microvolts 1.0, offsets 0.0 (the frame's signal is in microvolts);
  - dumps what the library returns: every get_* / has_* / is_* item of the recording, every property key with its
    per-channel values, every annotation, the probe's fields and annotations, to_dict() (arrays summarised by
    their shape and dtype);
  - builds the preprocessed versions the frame's settings stand for (spikeinterface.preprocessing.bandpass_filter
    with the frame's order, common_reference "global" with the frame's operator and one group per probe row, the
    electrodes the frame references together) and dumps their chain of steps from the objects (to_dict(), get_parent(),
    the annotation is_filtered) and the list the library's own reader makes of it
    (pipeline._make_pipeline_list_from_recording_dict), the form PreprocessingPipeline / apply_preprocessing_pipeline take;
  - checks on the first recording that apply_preprocessing_pipeline(raw, that list) gives the same traces as the chained
    calls, and what the dict form and the docstring's form do; and compares the frame's processed voltage
    (benchCore processSpan) with SpikeInterface's on a short span;
  - for a recording given as spike trains: the tool's own Recording (sbitool/interfaces.py) built from the frame's
    trains with the fields sbitool/recordings/ptrain.py read() gives (no SpikeInterface object exists for it).
Writes bench_meta.json, inlined by gen_bench.py.  Usage: python3 bench_meta.py   (a few minutes: 12 recordings)
"""
import json
import os
import subprocess
import sys
import warnings

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.environ.get("SBITOOL_TOOL", "/home/claude/tool"))
os.environ.setdefault("SBIX_DIR", "/home/claude/sbix")
import probeinterface  # noqa: E402
import spikeinterface  # noqa: E402
import spikeinterface.preprocessing as spre  # noqa: E402
from probeinterface import Probe  # noqa: E402
from spikeinterface.core import BinaryRecordingExtractor  # noqa: E402
from spikeinterface.preprocessing.pipeline import _make_pipeline_list_from_recording_dict  # noqa: E402

from sbitool.interfaces import Recording  # noqa: E402

DATA = os.path.join(HERE, "data")
PITCH, GRID_W, BASE, CONTACT_UM = 60.0, 48, 0, 30.0
BANDS = {"off": None, "300-3000": (300.0, 3000.0), "300-5000": (300.0, 5000.0)}
REFS = ("none", "median", "average")
# The recordings of the workbench (D-221, G3): two of the user's (the first with voltage, the second, shorter and from
# another seed, of spike trains) and the tutorial's two, each written by bench_signal.js from prep_core's folders.
RECS = [("culture_01", "illustrative", 0, "raw"), ("culture_03", "illustrative", 2, "trains"),
        ("tutorial_voltage", "synth", 0, "raw"), ("tutorial_trains", "synth", 1, "trains")]
TUTORIAL_PATH = "<sbitool>/tutorial/"


def fmt(v, depth=0):
    """The value as the page shows it: Python's repr of what the library returned; an array or a list longer than
    eight items by its type, shape and dtype (the page cannot show 43 million samples)."""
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
            inner = v[0]
            return "%s of %d (%s, ...)" % (type(v).__name__, len(v), fmt(inner, depth + 1))
        body = ", ".join(fmt(x, depth + 1) for x in v)
        return "[%s]" % body if isinstance(v, list) else "(%s%s)" % (body, "," if len(v) == 1 else "")
    if isinstance(v, dict):
        if len(v) > 8:
            return "dict of %d keys" % len(v)
        return "{%s}" % ", ".join("%r: %s" % (k, fmt(x, depth + 1)) for k, x in v.items())
    if hasattr(v, "get_num_channels") or hasattr(v, "get_contact_count"):
        return "<%s>" % type(v).__name__
    return repr(v)


def flat(d, prefix=""):
    """A nested dict as (dotted key, value) items, three levels deep; the rest by fmt."""
    out = []
    for k, v in d.items():
        key = prefix + str(k)
        if isinstance(v, dict) and v and prefix.count(".") < 3 and len(v) <= 40:
            out += flat(v, key + ".")
        else:
            out.append({"key": key, "value": fmt(v)})
    return out


def call(rec, name, *a, **kw):
    label = "%s(%s)" % (name, ", ".join([repr(x) for x in a] + ["%s=%r" % kv for kv in kw.items()]))
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            return {"key": label, "value": fmt(getattr(rec, name)(*a, **kw))}
    except Exception as exc:   # what the library does with the call, as it does it
        return {"key": label, "value": "raises %s: %s" % (type(exc).__name__, str(exc).splitlines()[0][:160])}


def probe_of(ids, coords):
    pr = Probe(ndim=2, si_units="um")   # the manufacturer and the model left unset (G3)
    pos = np.array([[c * PITCH, r * PITCH] for r, c in coords], dtype=np.float64)
    pr.set_contacts(positions=pos, shapes="square", shape_params={"width": CONTACT_UM})
    pr.set_device_channel_indices(np.arange(len(ids)))
    pr.create_auto_shape(probe_type="rect")
    return pr


def raw_recording(desc, path):
    C = len(desc["ids"])
    rec = BinaryRecordingExtractor(file_paths=[path], sampling_frequency=desc["fs"], dtype="float32", num_channels=C,
                                   channel_ids=np.asarray(desc["ids"], dtype=np.int64), time_axis=0)
    rec.set_probe(probe_of(desc["ids"], desc["coords"]))
    rec.set_channel_gains(1.0)
    rec.set_channel_offsets(0.0)
    rec.annotate(written_by="bench_signal.js")
    return rec


def recording_group(rec):
    items = [{"key": "type(recording).__name__", "value": repr(type(rec).__name__)}]
    for name, a, kw in (("get_num_channels", (), {}), ("get_num_segments", (), {}), ("get_num_samples", (), {"segment_index": 0}),
                        ("get_total_samples", (), {}), ("get_sampling_frequency", (), {}), ("get_duration", (), {"segment_index": 0}),
                        ("get_total_duration", (), {}), ("get_dtype", (), {}), ("get_shape", (), {"segment_index": 0}),
                        ("get_memory_size", (), {"segment_index": 0}), ("get_total_memory_size", (), {}),
                        ("get_sample_size_in_bytes", (), {}), ("has_scaleable_traces", (), {}), ("get_time_info", (), {"segment_index": 0}),
                        ("has_time_vector", (), {"segment_index": 0}), ("get_start_time", (), {"segment_index": 0}),
                        ("get_end_time", (), {"segment_index": 0}), ("get_times", (), {"segment_index": 0}),
                        ("is_filtered", (), {}), ("has_probe", (), {}), ("has_3d_locations", (), {}), ("get_parent", (), {}),
                        ("is_binary_compatible", (), {}), ("get_binary_description", (), {}), ("get_preferred_mp_context", (), {}),
                        ("get_annotation_keys", (), {}), ("get_property_keys", (), {})):
        if hasattr(rec, name):
            items.append(call(rec, name, *a, **kw))
    return items


def channels_group(rec):
    keys = list(rec.get_property_keys())
    loc = rec.get_channel_locations()
    cols = ["get_channel_ids()", "get_channel_locations()"] + ["get_property(%r)" % k for k in keys]
    vals = [rec.get_property(k) for k in keys]
    rows = []
    for i, cid in enumerate(rec.get_channel_ids()):
        rows.append([fmt(cid), fmt(loc[i].tolist())] + [fmt(v[i]) for v in vals])
    extra = [call(rec, "get_channel_gains"), call(rec, "get_channel_offsets"), call(rec, "get_channel_groups")]
    return {"columns": cols, "rows": rows, "property_keys": keys, "calls": extra}


def probe_group(rec):
    p = rec.get_probe()
    d = p.to_dict()
    items = [{"key": "type(get_probe()).__name__", "value": repr(type(p).__name__)},
             {"key": "get_probe().ndim", "value": fmt(p.ndim)}, {"key": "get_probe().si_units", "value": fmt(p.si_units)},
             {"key": "get_probe().get_contact_count()", "value": fmt(p.get_contact_count())}]
    for k, v in p.annotations.items():
        items.append({"key": "get_probe().annotations[%r]" % k, "value": fmt(v)})
    shapes = sorted(set(str(s) for s in d["contact_shapes"]))
    params = sorted(set(json.dumps(sp, sort_keys=True) for sp in d["contact_shape_params"]))
    items += [{"key": "get_probe().contact_shapes (distinct)", "value": fmt(shapes)},
              {"key": "get_probe().contact_shape_params (distinct)", "value": ", ".join(params)},
              {"key": "get_probe().probe_planar_contour", "value": fmt(np.asarray(d["probe_planar_contour"]).tolist())},
              {"key": "get_probe().device_channel_indices", "value": fmt(p.device_channel_indices)},
              {"key": "get_probe().device_channel_indices (first, last)",
               "value": fmt((p.device_channel_indices[0], p.device_channel_indices[-1]))},
              {"key": "get_probe().contact_ids", "value": fmt(p.contact_ids)},
              {"key": "get_probe().contact_annotations", "value": fmt(dict(p.contact_annotations))},
              {"key": "len(get_probes())", "value": fmt(len(rec.get_probes()))},
              {"key": "get_probegroup().to_dict() keys", "value": fmt(list(rec.get_probegroup().to_dict().keys()))}]
    return items


def annotations_group(rec):
    return [{"key": "get_annotation(%r)" % k, "value": fmt(rec.get_annotation(k))} for k in rec.get_annotation_keys()]


def chain_of(raw, band, ref, ids, coords, order):
    top = raw
    if band is not None:
        top = spre.bandpass_filter(top, freq_min=band[0], freq_max=band[1], filter_order=order)
    if ref != "none":
        rows = sorted(set(r for r, _ in coords))
        groups = [[int(e) for e, (r, _) in zip(ids, coords) if r == q] for q in rows]
        top = spre.common_reference(top, reference="global", operator=ref, groups=groups)
    objs, o = [], top
    while o is not None:
        objs.append(o)
        o = o.get_parent()
    steps = []
    for o in reversed(objs):
        d = o.to_dict(recursive=False)
        args = [{"key": k, "value": fmt(v)} for k, v in d["kwargs"].items() if k not in ("recording", "parent_recording")]
        steps.append({"class": d["class"], "version": d["version"], "args": args, "is_filtered": fmt(o.get_annotation("is_filtered")),
                      "parent": type(o.get_parent()).__name__ if o.get_parent() is not None else None})
    pl = _make_pipeline_list_from_recording_dict(top.to_dict(recursive=True))
    return top, {"steps": steps, "pipeline": json.dumps(pl, indent=1), "pipeline_obj": pl, "is_filtered": fmt(top.is_filtered())}


def verify(raw, chains_objs, proc):
    out = []
    a, b = int(round(4.0 * raw.get_sampling_frequency())), int(round(4.5 * raw.get_sampling_frequency()))
    for key, (top, ch) in chains_objs.items():
        if not ch["pipeline_obj"]:
            continue
        ref = top.get_traces(start_frame=a, end_frame=b)
        res = {"setting": key}
        got = spre.apply_preprocessing_pipeline(raw, json.loads(json.dumps(ch["pipeline_obj"])))
        res["list_form_max_abs_diff"] = float(np.max(np.abs(got.get_traces(start_frame=a, end_frame=b) - ref)))
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            got = spre.apply_preprocessing_pipeline(raw, {s["name"]: s["params"] for s in ch["pipeline_obj"]})
            res["dict_form_max_abs_diff"] = float(np.max(np.abs(got.get_traces(start_frame=a, end_frame=b) - ref)))
            res["dict_form_warning"] = [str(x.message).splitlines()[0] for x in w if issubclass(x.category, DeprecationWarning)][:1]
        try:
            got = spre.apply_preprocessing_pipeline(raw, [{"name": s["name"], "kwargs": s["params"]} for s in ch["pipeline_obj"]])
            res["docstring_form"] = "max |difference| %.3g" % float(np.max(np.abs(got.get_traces(start_frame=a, end_frame=b) - ref)))
        except Exception as exc:
            res["docstring_form"] = "raises %s: %s" % (type(exc).__name__, str(exc).splitlines()[0][:120])
        out.append(res)
    # the frame's processed voltage against SpikeInterface's, on the first probe row
    cmp = []
    for p in proc:
        key = ("off" if p["bp"] is None else "%d-%d" % tuple(p["bp"])) + "|" + p["ref"]
        top = chains_objs[key][0]
        cols = [list(raw.get_channel_ids()).index(e) for e in p["members"]]
        si_v = top.get_traces(start_frame=p["a"], end_frame=p["b"], return_in_uV=False)[:, cols].T.astype(np.float64)
        fr = np.asarray(p["v"], dtype=np.float64)
        cmp.append({"setting": key, "max_abs_diff_uV": float(np.max(np.abs(si_v - fr))), "max_abs_uV": float(np.max(np.abs(fr)))})
    return out, cmp


def trains_recording(name, folder, desc):
    spikes = {int(e): np.asarray(s, dtype=np.int64) for e, s in zip(desc["ids"], desc["spikes"])}
    pos = {int(e): (float(c * PITCH), float(r * PITCH)) for e, (r, c) in zip(desc["ids"], desc["coords"])}
    src = {"adapter": "ptrain", "path": folder + name, "written_by": "bench_signal.js",
           "options": {"fs_raw_hz": desc["fs"], "ptrain_format": "raster", "ptrain_varname": "ptrain", "ptrain_name_pattern": None,
                       "grid_width": GRID_W, "index_base": BASE, "pitch_um": PITCH}}
    r = Recording(name=name, spikes=spikes, fs_raw_hz=float(desc["fs"]), n_samples=int(desc["n_samples"]),
                  positions_um=pos, grid=(GRID_W, BASE, PITCH), source=src)
    probs = r.check()
    items = [{"key": "type(recording).__name__", "value": repr(type(r).__name__)}, {"key": "name", "value": fmt(r.name)},
             {"key": "fs_raw_hz", "value": fmt(r.fs_raw_hz)}, {"key": "n_samples", "value": fmt(r.n_samples)},
             {"key": "duration_s", "value": fmt(r.duration_s)}, {"key": "len(spikes)", "value": fmt(len(r.spikes))},
             {"key": "grid", "value": fmt(r.grid)}, {"key": "positions_um", "value": fmt(r.positions_um)},
             {"key": "check()", "value": fmt(probs)}]
    items += flat(r.source, "source.")
    return items, probs


def main():
    t_all = __import__("time").time()
    D = {"library": {"spikeinterface": spikeinterface.__version__, "probeinterface": probeinterface.__version__},
         "choices": {"contact": "square, width %g um" % CONTACT_UM, "gain_to_uV": 1.0, "offset_to_uV": 0.0, "pitch_um": PITCH,
                     "groups": "one per probe row (the electrodes the frame references together)"},
         "recs": {}, "verify": None, "frame_vs_si": None}
    from spikeinterface.core import set_global_job_kwargs
    set_global_job_kwargs(n_jobs=1, progress_bar=False)
    os.makedirs(DATA, exist_ok=True)
    for name, bank, k, kind in RECS:
        folder = DATA + "/" if bank == "illustrative" else TUTORIAL_PATH
        path = os.path.join(DATA, name + ".raw")
        proc_path = "/tmp/bench_meta_proc.json" if name == "culture_01" else None
        args = ["node", os.path.join(HERE, "bench_signal.js"), bank, str(k), path if kind == "raw" else "-"] + ([proc_path] if proc_path else [])
        desc = json.loads(subprocess.run(args, check=True, capture_output=True, text=True, cwd=HERE).stdout)
        entry = {"name": name, "kind": kind, "T": desc["T"]}
        if kind == "raw":
            assert os.path.getsize(path) == desc["n_samples"] * len(desc["ids"]) * 4
            raw = raw_recording(desc, path)
            entry["raw"] = {"recording": recording_group(raw), "channels": channels_group(raw), "annotations": annotations_group(raw),
                            "probe": probe_group(raw), "provenance": flat(raw.to_dict(recursive=False))}
            entry["chains"] = {}
            objs = {}
            for bk, band in BANDS.items():
                for ref in REFS:
                    top, ch = chain_of(raw, band, ref, desc["ids"], desc["coords"], desc["order"])
                    objs[bk + "|" + ref] = (top, ch)
                    entry["chains"][bk + "|" + ref] = {k2: v for k2, v in ch.items() if k2 != "pipeline_obj"}
            if proc_path:
                D["verify"], D["frame_vs_si"] = verify(raw, objs, json.load(open(proc_path)))
            del raw, objs
            os.remove(path)          # the file was read; it is not kept (the provenance names it)
        else:
            entry["trains"], probs = trains_recording(name, folder if bank == "synth" else DATA + "/", desc)
            assert probs == [], probs
        D["recs"][name] = entry
        print("%-17s %-6s %7.1f s  %d channels" % (name, kind, desc["T"], len(desc["ids"])), flush=True)
    for v in D["verify"]:
        print("apply_preprocessing_pipeline %-18s list form %.3g, dict form %.3g (%s), docstring form: %s"
              % (v["setting"], v["list_form_max_abs_diff"], v["dict_form_max_abs_diff"], "warns" if v["dict_form_warning"] else "no warning", v["docstring_form"]))
    for c in D["frame_vs_si"]:
        print("frame processSpan vs SpikeInterface %-18s max |diff| %.3g uV (max |v| %.1f uV)" % (c["setting"], c["max_abs_diff_uV"], c["max_abs_uV"]))
    json.dump(D, open(os.path.join(HERE, "bench_meta.json"), "w"))
    print("bench_meta.json written: %d recordings, %.0f s" % (len(D["recs"]), __import__("time").time() - t_all))


if __name__ == "__main__":
    main()
